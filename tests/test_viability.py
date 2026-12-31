import math
import unittest
from analysis.viability import loss_risk, coverage_probability, monthly, direct


class Planning(unittest.TestCase):
    def test_tail(self):
        for p in (0,0.002,0.01,0.03,1):
            self.assertAlmostEqual(loss_risk(p,1),(1-p)**1000)
            q=1-p
            self.assertAlmostEqual(loss_risk(p,3),q**1000+1000*p*q**999+499500*p*p*q**998)
        for k in (1,3,7,22):
            p=coverage_probability(k)
            self.assertAlmostEqual(loss_risk(p,k),0.05,places=10)

    def test_burden(self):
        rows=list(monthly())
        self.assertEqual(len(rows),72)
        selected=[r for r in rows if r['gift_myr']==20 and r['support_minutes']==30 and r['hosting_myr']==25]
        self.assertEqual([r['expected_after_cost_myr'] for r in selected],[-7.7,141.5,514.5])
        self.assertEqual({r['gifts_to_cover'] for r in selected},{3})

    def test_direct(self):
        rows=list(direct())
        self.assertEqual(len(rows),5208)
        for row in rows:
            net=round(row['gift_myr']*100)-135
            cost=round((40*row['support_minutes']/60+row['hosting_myr'])*100)+round(row['gift_myr']*100)*row['card_refunds']
            direct_net=row['direct_gifts']*net
            minimum=row['card_gifts_to_beat']
            self.assertLessEqual((minimum-1)*net-cost,direct_net)
            self.assertGreater(minimum*net-cost,direct_net)
            self.assertEqual(round(row['difference_myr']*100),net*row['card_gifts']-cost-direct_net)


if __name__ == '__main__':
    unittest.main()
