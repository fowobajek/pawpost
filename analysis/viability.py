"""Transparent planning scenarios, separate from the fitted photo model.

No observed donations. Monthly counts use independent equal-probability
visitors who can each give at most once. The direct-appeal comparison is a
deterministic sensitivity calculation and does not model a causal effect.
"""
from pathlib import Path
import math
import csv

ROOT = Path(__file__).resolve().parents[1]
FEE = 135
VISITORS = 1000


def loss_risk(p, gifts_needed):
    """Pr[Binomial(1000,p) < gifts_needed], computed from the lower tail."""
    assert 0 <= p <= 1 and 0 <= gifts_needed <= VISITORS
    return math.fsum(math.comb(VISITORS, i) * p**i * (1-p)**(VISITORS-i)
                     for i in range(gifts_needed))


def coverage_probability(minimum, target=0.95):
    """Required giving probability to have at least target chance of covering costs."""
    lo, hi = 0., 1.
    for _ in range(60):
        x = (lo+hi)/2
        if 1-loss_risk(x, minimum) < target:
            lo=x
        else:
            hi=x
    return hi


def monthly():
    for gift in (1000, 2000, 3500, 5000):
        for minutes in (30, 120, 240):
            support = 4000 * minutes // 60
            for hosting in (0, 2500):
                burden = support + hosting
                retained = gift - FEE
                needed = math.ceil(burden / retained)
                for prob in (0.002, 0.01, 0.03):
                    yield dict(users=VISITORS, gift_myr=gift/100, support_minutes=minutes,
                               hosting_myr=hosting/100, probability=prob, gifts_to_cover=needed,
                               expected_after_cost_myr=round((retained*prob*VISITORS-burden)/100, 2),
                               probability_of_loss=round(loss_risk(prob, needed), 10),
                               p_for_95pct_cost_coverage=round(coverage_probability(needed), 10))


def direct():
    for gift in (1000, 2000, 3500, 5000):
        for card in (0,2,10,30):
            for refunds in range(min(1, card)+1):
                for existing in range(31):
                    for minutes in (30,120,240):
                        for hosting in (0,2500):
                            burden=4000*minutes//60+hosting
                            retained = gift-FEE
                            net = retained*card-gift*refunds-burden
                            baseline = retained*existing
                            needed = (baseline+burden+gift*refunds)//retained+1
                            yield dict(users=VISITORS,gift_myr=gift/100,support_minutes=minutes,
                                       hosting_myr=hosting/100,card_gifts=card,card_refunds=refunds,
                                       direct_gifts=existing,direct_net_myr=baseline/100,card_net_myr=net/100,
                                       difference_myr=(net-baseline)/100,card_gifts_to_beat=needed)


def write(path, source):
    rows = list(source)
    with path.open('w',newline='',encoding='utf-8') as f:
        writer=csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(path.name,len(rows),'scenarios')


if __name__ == '__main__':
    write(ROOT/'evidence'/'viability.csv', monthly())
    write(ROOT/'evidence'/'direct.csv', direct())
