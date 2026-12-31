"""Replay all 1,000-user scenarios from the notebook through the offline ledger."""
import csv
import hmac
import json
import secrets
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory
from .ledger import Ledger


def example(secret, bill, event_id, action="paid", **changes):
    """Simulate the provider side of a callback. Only for local tests."""
    e = dict(id=event_id, bill=bill.id, payment="payment_" + bill.id, merchant=bill.merchant,
             currency="MYR", amount=bill.amount, action=action)
    e.update(changes)
    body = json.dumps(e, sort_keys=True, separators=(",", ":")).encode("ascii")
    return body, hmac.new(secret, body, "sha256").hexdigest()


def simulate(users, gifts, refunds):
    assert 0 <= refunds <= gifts <= users
    key = secrets.token_bytes(32)
    with TemporaryDirectory() as d:
        db = Ledger(Path(d)/"ledger.sqlite", key)
        for i in range(users):
            # Non-converters leave no row, personal information or image.
            if i >= gifts:
                continue
            order = db.open(f"guest-{i}", "card", ("kopi", "bunga")[i%2], 2000)
            event = example(key, order, f"paid-{i}")
            for _ in range(3):
                db.apply(*event)
            if i < refunds:
                db.apply(*example(key, order, f"reversed-{i}", "refunded"))
        result = db.totals()
        assert result.held == 0 and result.paid == gifts - refunds
        assert db.totals("kopi").net + db.totals("bunga").net == result.net
        return result


def compare():
    with (Path(__file__).resolve().parents[1]/"evidence"/"costs.csv").open() as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 5
    for row in rows:
        users, gifts, refunds = (int(row[k]) for k in ("users", "gifts", "refunded"))
        assert users == 1000 and Decimal(row["conversion"])*users == gifts
        r = simulate(users, gifts, refunds)
        measured = dict(gross=r.gross, fees=r.fees, shelter_net=r.net, hosting_inference=0,
                        after_support=r.net-2000, after_support_and_fallback=r.net-4500)
        for k, sen in measured.items():
            assert round(Decimal(row[k])*100) == sen, (k, row[k], sen)
        print(f"{users} users | {gifts:2d} gifts | {refunds} refunded | shelter RM{r.net/100:.2f} | after RM45 {(r.net-4500)/100:.2f}")
    print("All five scenarios agree with the notebook. No money or external traffic.")


if __name__ == "__main__":
    compare()
