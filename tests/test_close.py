"""Verify that independent fictional bank and fee balances reconcile by shelter."""
from dataclasses import replace
from pathlib import Path
import json
import secrets
import tempfile
import unittest

from settlement.ledger import Ledger, Totals
from settlement.close import cases, check_batch, close_batch, statements, Statement
from settlement.simulate import example

ROOT=Path(__file__).resolve().parents[1]


class CloseBatch(unittest.TestCase):
    def test_six_cases_and_export(self):
        actual=cases()
        self.assertEqual(actual,json.loads((ROOT/'evidence'/'settlement.json').read_text()))
        self.assertEqual(len(actual),6)
        for item in actual:
            result=item['result']
            self.assertEqual(result['net'],16650 if item['refunded'] else 18650)
            self.assertEqual(result['bank'],8000 if item['refunded'] else 10000)
            self.assertEqual(result['ok'],item['scenario']=='clean')
            if item['scenario']=='shift':
                self.assertEqual(result['bank']+result['delta'],result['net'])
                self.assertEqual([r['bankGap'] for r in result['entries']],[-100,100])
                self.assertFalse(any(r['ok'] for r in result['entries']))
            if item['scenario']=='credit':
                self.assertEqual(result['delta'],8550)
                self.assertEqual([r['creditGap'] for r in result['entries']],[0,-100])

    def test_offsetting_errors_within_one_account(self):
        totals=Totals(6,12000,810,0,0)
        valid=statements('clean')[0]
        self.assertTrue(check_batch('kopi',totals,valid)['ok'])
        for delta in (-1,1,100):
            line=replace(valid,bank=valid.bank+delta,closing=valid.closing-delta)
            r=check_batch('kopi',totals,line)
            self.assertEqual(r['bank']+r['delta'],totals.net)
            self.assertFalse(r['ok'])

    def test_identity_types_and_early_refund(self):
        a,b=statements('clean')
        totals=Totals(6,12000,810,0,0)
        for invalid in [b,replace(a,bank=True),replace(a,opening=-1),replace(a,closing=10190.0)]:
            with self.assertRaises(ValueError):
                check_batch('kopi',totals,invalid)
        with tempfile.TemporaryDirectory() as d:
            k=secrets.token_bytes(32)
            db=Ledger(Path(d)/'fake.sqlite',k)
            for bundle in [(a,), (b,b), (a,b,b)]:
                with self.assertRaises(ValueError):
                    close_batch(db,bundle)
            rows=[Statement(m,1000,0,0,1000) for m in ['example-vet','example-food']]
            self.assertTrue(close_batch(db,rows)['ok'])
            bill=db.open('visitor','demo','kopi',2000)
            db.apply(*example(k,bill,'early','refunded'))
            self.assertFalse(close_batch(db,rows)['ok'])
            db.apply(*example(k,bill,'late','paid'))
            self.assertFalse(close_batch(db,rows)['ok'])
            rows[1]=replace(rows[1],closing=865)
            self.assertTrue(close_batch(db,rows)['ok'])
