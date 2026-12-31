"""Reconcile a closed, fictional batch. Standard library only, no payment service.

All quantities are integer Malaysian sen. Each statement covers the full life of
its dedicated demonstration ledger. A real settlement adapter must separately
validate cutoff dates, carry-forwards, merchant identity and authentic records.
"""
from dataclasses import dataclass, replace
import json
from pathlib import Path
import secrets
from tempfile import TemporaryDirectory
from .ledger import Ledger, MERCHANTS, Totals, FEE
from .simulate import example


@dataclass(frozen=True)
class Statement:
    merchant: str
    opening: int       # prepaid fee balance before the batch
    reload: int        # transfer from collections to the fee balance
    bank: int          # bank movement, net of refunds and reload
    closing: int       # independent provider balance at the end


def check_batch(cause: str, totals: Totals, statement: Statement):
    if cause not in MERCHANTS or statement.merchant != MERCHANTS[cause]:
        raise ValueError("Check recipient")
    values = (statement.opening, statement.reload, statement.closing, totals.gross,
              totals.refunds, totals.fees, totals.paid, totals.held, statement.bank)
    if (any(type(x)!=int or abs(x)>1_000_000_000 for x in values)
            or min(values[:-1])<0 or max(totals.fees,totals.refunds)>totals.gross):
        raise ValueError("Invalid statement")
    bank_gap = statement.bank + statement.reload - totals.gross + totals.refunds
    credit_gap = statement.closing - statement.opening + totals.fees - statement.reload
    return dict(cause=cause, gross=totals.gross, fees=totals.fees, refunds=totals.refunds,
                opening=statement.opening, reload=statement.reload, closing=statement.closing,
                bank=statement.bank, bankGap=bank_gap, creditGap=credit_gap,
                delta=statement.closing-statement.opening, net=totals.net,
                ok=(not totals.held and bank_gap==0 and credit_gap==0))


def close_batch(db, lines):
    """Single read snapshot. Never offset a deficit against another shelter."""
    if len(lines)!=len(MERCHANTS) or {s.merchant for s in lines}!=set(MERCHANTS.values()):
        raise ValueError("One statement per merchant is required")
    with db.db() as cx:
        rows=cx.execute("""SELECT merchant, paid, reversed, amount FROM bills""").fetchall()
    if any(row['merchant'] not in MERCHANTS.values() for row in rows):
        raise ValueError("Unrecognized bill recipient")
    # Independent aggregation at the bill level. A retried callback never
    # creates an extra settlement. An unresolved early refund stops the close.
    checked=[]
    for cause,merchant in MERCHANTS.items():
        subset=[r for r in rows if r['merchant']==merchant]
        paid=[r for r in subset if r['paid']]
        totals=Totals(paid=sum(not r['reversed'] for r in paid),
                      gross=sum(r['amount'] for r in paid), fees=FEE*len(paid),
                      refunds=sum(r['amount'] for r in paid if r['reversed']),
                      held=sum(r['reversed'] and not r['paid'] for r in subset))
        checked.append(check_batch(cause,totals,next(s for s in lines if s.merchant==merchant)))
    return dict(entries=checked,bank=sum(r['bank'] for r in checked),
                delta=sum(r['delta'] for r in checked),net=sum(r['net'] for r in checked),
                ok=all(r['ok'] for r in checked))


def statements(case, refunded=False):
    """Invented observations. No assumption about a provider's actual reload trigger."""
    if type(refunded)!=bool or case not in ('clean','shift','credit'):
        raise ValueError("Unknown statement")
    food=Statement("example-food",1000,10000,2000,10190)
    vet=Statement("example-vet",12000,0,6000 if refunded else 8000,11460)
    if case=='shift':
        food=replace(food,bank=1900)
        vet=replace(vet,bank=vet.bank+100)
    elif case=='credit':
        vet=replace(vet,closing=11360)
    return food,vet


def cases():
    with TemporaryDirectory() as d:
        key=secrets.token_bytes(32)
        db=Ledger(Path(d)/'fictional.sqlite',key)
        for i in range(10):
            order=db.open(f'guest-{i}','attempt','kopi' if i<6 else 'bunga',2000)
            event=example(key,order,f'paid-{i}')
            db.apply(*event)
            db.apply(*event)
        results=[]
        for refunded in (False,True):
            if refunded:
                db.apply(*example(key,order,'return-9','refunded'))
            for name in ('clean','shift','credit'):
                result=close_batch(db,statements(name,refunded))
                assert result['ok']==(name=='clean')
                assert result['net']==db.totals().net
                results.append(dict(scenario=name,refunded=refunded,result=result))
        return results


if __name__=='__main__':
    print(json.dumps(cases(),ensure_ascii=False,indent=2))
