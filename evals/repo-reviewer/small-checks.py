#!/usr/bin/env python3
"""Numbers behind evals/repo-reviewer/eval-design.md. Standard library only.

The rule: run all cases once with the new version, and compare with one earlier run of
the old version. Where the two differ, run that case 3 more times with both. A loss is
confirmed when the old version catches it at least twice in 3 and the new one at most
once. A gain is the reverse.

Assumed, not measured: how reliably each case is caught. "any severity" matches 41 of 49
and "P0 or P1" matches 34 of 49, the results of issue 1053. Costs are list-price means
from issue 1053, estimated 2026-12-27. WEEK is the estimated list value of one week of an
Ultra plan's allowance, worked out from logged use on 2026-12-27. Until 2027-01-03 a
promotion counts use at half, which doubles it; afterwards it is half as large:
https://support.claude.com/en/articles/19096155-holiday-2026-usage-promotion
"""
import random
from collections import Counter

SPREADS = {"any severity": ((0.95, 41), (0.30, 8)), "P0 or P1": ((0.95, 29), (0.32, 20))}
TRIALS = 20000
WEEK = {"until 2027-01-03": (1100, 2100), "after it": (550, 1050)}
rng = random.Random(1056)


def caught(p, runs):
    return sum(rng.random() < p for _ in range(runs))


def compare(cases):
    """cases: (old chance, new chance). Returns losses, gains and cases run again."""
    lost = gained = again = 0
    for old, new in cases:
        if caught(old, 1) == caught(new, 1):
            continue
        again += 1
        o, n = caught(old, 3), caught(new, 3)
        lost += o >= 2 and n <= 1
        gained += n >= 2 and o <= 1
    return lost, gained, again


def simulate():
    for name, spread in SPREADS.items():
        base = [p for p, count in spread for _ in range(count)]
        print(f"{name}: average chance {sum(base) / 49:.2f}")
        for label, change, drop in (("identical copy", 0, 0), ("4 reliable cases broken", 4, 0), ("8 reliable cases broken", 8, 0),
                                    ("all cases 10 in 100 worse", 0, 0.1), ("all cases 20 in 100 worse", 0, 0.2)):
            cases = [(p, 0.05 if i < change else p - drop) for i, p in enumerate(base)]
            seen, again, net = Counter(), 0, 0
            for _ in range(TRIALS):
                lost, gained, reruns = compare(cases)
                seen[lost] += 1
                again += reruns
                net += lost - gained >= 3
            least = "  ".join(f"{k} or more: {sum(v for n, v in seen.items() if n >= k) / TRIALS:.0%}" for k in (1, 2, 3, 4))
            print(f"  {label:25s} confirmed losses {least}  net 3 or more: {net / TRIALS:.0%}  cases run again {again / TRIALS:.1f}")


def weakened():
    """First score: a case is lost when both ordinary rounds catch it and the third round does not."""
    for name, spread in SPREADS.items():
        base = [p for p, count in spread for _ in range(count)]
        for label, change in (("identical copy", 0), ("8 reliable cases broken", 8), ("12 reliable cases broken", 12)):
            seen = Counter(sum(caught(p, 2) == 2 and not caught(0.05 if i < change else p, 1) for i, p in enumerate(base))
                           for _ in range(TRIALS))
            print(f"weakened round, {name}, {label}: " + "  ".join(
                f"{k} or more: {sum(v for n, v in seen.items() if n >= k) / TRIALS:.1%}" for k in (4, 5, 6, 7, 8)))


def cost():
    for label, runs in (("one round: 49 + 20", 69), ("first score: 2 rounds and one weakened version", 207),
                        ("what is left of it, reusing the 49 reviews of issue 1053", 158),
                        ("one comparison: a round, and 3 more runs of 10 cases with both", 129)):
        lo, hi = runs * 0.65, runs * 2.17
        print(f"{label}: {runs} reviews, ${lo:.0f} to ${hi:.0f} at list price, " + ", ".join(f"{lo / b:.0%} to {hi / a:.0%} of a week {when}" for when, (a, b) in WEEK.items()))


if __name__ == "__main__":
    simulate()
    weakened()
    cost()
