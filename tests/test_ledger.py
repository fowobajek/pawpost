"""Synthetic tests only. Standard library. No provider or network."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
import hmac
import secrets
import tempfile
import unittest
from pathlib import Path
from settlement.ledger import Ledger, Totals, Conflict, Busy, AMOUNTS, MERCHANTS, PER_ACTOR, GLOBAL
from settlement.simulate import compare, example


class Reconcile(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.file = Path(folder.name)/"test.sqlite"
        self.key = secrets.token_bytes(32)
        self.clock = 100
        self.db = Ledger(self.file, self.key, lambda: self.clock)
        self.new = lambda: self.db.open("demo", "one", "kopi", 2000)
        self.zero = Totals(0, 0, 0, 0, 0)

    def test_allowed_choices_and_merchant_isolation(self):
        for cause in MERCHANTS:
            for amount in AMOUNTS:
                order = self.db.open(cause, str(amount), cause, amount)
                self.db.apply(*example(self.key, order, cause+str(amount)))
            self.assertEqual(self.db.totals(cause), Totals(4, 11500, 540, 0, 0))
        self.assertEqual(self.db.totals().net, 21920)

    def test_input_validation(self):
        for number in [-1, 2000., True, "2000", None, 10000000]:
            with self.assertRaises(ValueError):
                self.db.open("x", "key", "kopi", number)
        for recipient in ("", "bunga ", "unlisted", "example-food", "https://example.org", "x"*81):
            with self.assertRaises(ValueError):
                self.db.open("x", "key", recipient, 2000)
        self.assertEqual(self.db.totals(), self.zero)

    def test_same_request_and_changed_terms(self):
        a = self.new()
        self.assertEqual(a, self.new())
        with self.assertRaises(Conflict):
            self.db.open("demo", "one", "kopi", 1000)
        with self.assertRaises(Conflict):
            self.db.open("demo", "one", "bunga", 2000)
        self.assertNotEqual(a.id, self.db.open("different", "one", "kopi", 2000).id)
        self.assertEqual(self.db.totals(), self.zero)

    def test_signature_and_schema(self):
        a = self.new()
        body, signature = example(self.key, a, "e")
        invalid = [(body, ""), (body, "x"), (body, "❤"), (body + b" ", signature),
                   example(secrets.token_bytes(32), a, "e"),
                   (b"{}", hmac.new(self.key,b"{}", "sha256").hexdigest()),
                   (b"x"*1025, signature)]
        for change in ({"merchant":"example-vet"}, {"amount": 1999}, {"amount": 2000.0},
                       {"currency":"USD"}, {"action":"return"}, {"extra":1}, {"id":123}):
            invalid.append(example(self.key, a, "e", **change))
        invalid.append(example(self.key, replace(a,id="unbound"), "e"))
        for bad in invalid:
            with self.assertRaises(ValueError):
                self.db.apply(*bad)
        self.assertEqual(self.db.totals(), self.zero)
        self.assertEqual(self.db.apply(body,signature).state, "paid")

    def test_duplicate_delivery_and_persistent_refund(self):
        a = self.new()
        pay = example(self.key, a, "event")
        for _ in range(100):
            self.assertEqual(self.db.apply(*pay).state,"paid")
        self.db.apply(*example(self.key, a, "another"))
        self.assertEqual(self.db.totals().net, 1865)
        with self.assertRaises(Conflict):
            self.db.apply(*example(self.key, a, "event", "refunded"))
        self.assertEqual(self.db.apply(*example(self.key, a, "undo", "refunded")).state,"refunded")
        after = Ledger(self.file, self.key)
        self.assertEqual(after.apply(*pay).state,"refunded")
        self.assertEqual(after.apply(*example(self.key, a, "late")).state,"refunded")
        self.assertEqual(after.totals(), Totals(0, 2000, 135, 2000, 0))

    def test_reversal_arrives_first(self):
        a = self.new()
        self.assertEqual(self.db.apply(*example(self.key, a, "undo", "refunded")).state,"hold")
        self.assertEqual(self.db.totals(), Totals(0, 0, 0, 0, 1))
        self.assertEqual(self.db.apply(*example(self.key, a, "ok")).state,"refunded")
        self.assertEqual(self.db.totals().net, -135)

    def test_no_payment_or_event_reuse(self):
        a = self.new()
        b = self.db.open("other", "two", "kopi", 2000)
        self.db.apply(*example(self.key, a, "e", payment="transfer"))
        for item, name, txn in ((b,"e","alt"),(a,"b","other"),(b,"c","transfer")):
            with self.assertRaises(Conflict):
                self.db.apply(*example(self.key, item, name, payment=txn))
        self.assertEqual(self.db.totals().net,1865)

    def test_budget_guards(self):
        for i in range(GLOBAL):
            self.db.open(str(i//PER_ACTOR), str(i), "bunga", 1000)
            if i+1 == PER_ACTOR:
                with self.assertRaises(Busy):
                    self.db.open("0", "overflow", "bunga", 1000)
        with self.assertRaises(Busy):
            self.new()
        self.clock += 59
        a = self.db.open("0","0","bunga",1000)
        self.db.apply(*example(self.key,a,"late"))
        self.assertEqual(self.db.totals().net,865)
        with self.assertRaises(Busy):
            self.new()
        self.clock += 1
        self.assertEqual(self.new().state,"pending")

    def test_racing_orders_and_callbacks(self):
        with ThreadPoolExecutor(max_workers=8) as pool:
            orders = list(pool.map(lambda i:self.new(), range(32)))
            self.assertEqual(len(set(orders)),1)
            events = [example(self.key,orders[0],"pay"+str(i%8)) for i in range(64)]
            list(pool.map(lambda event:self.db.apply(*event), events))
            self.assertEqual(self.db.totals().net,1865)
            events += [example(self.key,orders[0],"r"+str(i),"refunded") for i in range(8)]
            list(pool.map(lambda event:self.db.apply(*event), events))
            self.assertEqual(self.db.totals(), Totals(0,2000,135,2000,0))

    def test_notebook_scenarios(self):
        compare()


if __name__ == "__main__":
    unittest.main()
