#!/usr/bin/env python3
"""Numbers behind evals/repo-reviewer/eval-design.md. Standard library only.

The rule: run all cases once with the new version, and compare with one earlier run of
the old version. Where the two differ, run that case 3 more times with both. A loss is
confirmed when the old version catches it at least twice in 3 and the new one at most
once. A gain is the reverse.

simulate() starts from real rounds. HIGH and MEDIUM hold how often each of the 49 mistakes was
caught when the same reviewer ran more than once: high effort twice, medium effort three times.
Results: https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1056#issuecomment-8142043135
and https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1056#issuecomment-8156264062
Two or three rounds do not fix the chance of a case, so each trial draws it anew from a beta
distribution fitted to the counts. The repeats of an unchanged reviewer never ran, so the odds
are still a simulation. weakened() keeps the assumed chances (SPREADS) that set the pass mark
of the first score: "any severity" matches 41 of 49 and "P0 or P1" matches 34 of 49, the
results of issue 1053.

Costs are list-price means from issue 1053, estimated 2026-12-27. WEEK is the estimated list value of one week of an
Ultra plan's allowance, worked out from logged use on 2026-12-27. Until 2027-01-03 a
promotion counts use at half, which doubles it; afterwards it is half as large:
https://support.claude.com/en/articles/19096155-holiday-2026-usage-promotion
"""
import math
import random
from collections import Counter

HIGH = (2, {2: 35, 1: 7, 0: 7})  # rounds, and {times caught: cases}
MEDIUM = (3, {3: 33, 2: 4, 1: 4, 0: 8})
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


def fit(rounds, counts):
    """The beta distribution, from a grid, that best explains how often the cases were caught."""
    lbeta = lambda a, b: math.lgamma(a) + math.lgamma(b) - math.lgamma(a + b)
    grid = [math.exp(step / 6) for step in range(-24, 19)]
    return max(((a, b) for a in grid for b in grid), key=lambda ab: sum(
        cases * (lbeta(k + ab[0], rounds - k + ab[1]) - lbeta(*ab)) for k, cases in counts.items()))


def simulate():
    """Broken: the most reliable cases fall to 0.05. Worse or better: every case moves by that much."""
    for name, (rounds, counts) in (("high effort, 2 rounds", HIGH), ("medium effort, 3 rounds", MEDIUM)):
        a, b = fit(rounds, counts)
        print(f"{name}: beta({a:.2f}, {b:.2f})")
        for label, broken, move in (("unchanged", 0, 0), ("1 reliable case broken", 1, 0), ("2 reliable cases broken", 2, 0),
                                    ("3 reliable cases broken", 3, 0), ("4 reliable cases broken", 4, 0),
                                    ("all cases 10 in 100 worse", 0, -0.1), ("all cases 20 in 100 worse", 0, -0.2),
                                    ("all cases 30 in 100 worse", 0, -0.3), ("all cases 20 in 100 better", 0, 0.2),
                                    ("all cases 30 in 100 better", 0, 0.3)):
            losses, gains, again = Counter(), Counter(), 0
            for _ in range(TRIALS):
                old = sorted((rng.betavariate(k + a, rounds - k + b) for k, cases in counts.items() for _ in range(cases)), reverse=True)
                new = [0.05 if i < broken else min(max(p, 0.97), max(0, p + move)) for i, p in enumerate(old)]
                lost, gained, reruns = compare(zip(old, new))
                losses[lost] += 1
                gains[gained] += 1
                again += reruns
            least = lambda seen, k: f"{sum(v for n, v in seen.items() if n >= k) / TRIALS:.0%}"
            print(f"  {label:27s} confirmed losses 1 or more: {least(losses, 1)}  3 or more: {least(losses, 3)}"
                  f"  confirmed gains 3 or more: {least(gains, 3)}  cases run again {again / TRIALS:.1f}")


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
