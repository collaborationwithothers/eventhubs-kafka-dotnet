"""Numbers of plan c09-run (issue 1066). Standard library only. Run from a checkout of the plan's base commit's scripts:

    python3 items/1066/c09-run-estimates.py <repository root at the base commit>

It prints the load split, the backlog and drain sums, the budget and time estimates, and the state that the smoke module's own rules
(infra/scripts/phase/c09_commit_smoke.py) give for the test cases of the plan's section 6.
"""
import importlib.util
import math
import sys
import zlib
from datetime import datetime, timedelta, timezone
from pathlib import Path

root = Path(sys.argv[1]).resolve() / "infra/scripts/phase"


def load(name):
    spec = importlib.util.spec_from_file_location("estimates_" + name, root / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# -- load ------------------------------------------------------------------------------------------------------------
RATE, DURATION, WINDOW, STOP = 44, 30, 900, 60
messages = RATE * DURATION
split, first = {0: 0, 16: 0}, {}
for ordinal in range(messages):
    partition = (0, 16)[zlib.crc32(f"tenant01-d{ordinal // 5}".encode()) % 2]
    split[partition] += 1
    first.setdefault(partition, ordinal * 1_000_000 // RATE)
last = (DURATION - 1) * 1_000_000 + (RATE - 1) * 1_000_000 // RATE
print("messages", messages, "split", split, "first due us", first, "last due us", last)

# Read from pod-stop.json and pods.json of run 46239450604 (C18): seconds from the start of the load generator container to the pod delete.
# Read from pods.json of that run and of 51993562432 (K04): seconds from the start of the subject container to that of the load generator.
LOAD_TO_STOP, MEMBER_TO_LOAD = (56.0, 59.1), (22, 34)
# Smoke run 52369573744: the median cycle, the median commit call and the 100 ms processing delay, in ms.
# The shortest processing of one message in that artifact is 98.507 ms. The backlog is taken at a full 60 s, above every measured value.
CYCLE, COMMIT, DELAY, SHORTEST = (117.272, 118.559), (5.499, 6.480), 100.0, 98.507
consuming = (LOAD_TO_STOP[0], STOP)
fewest = min(split.values())
print("backlog C1 at the stop, at least", fewest - math.ceil(consuming[1] * 1000 / CYCLE[0]))
print("backlog C0 at the stop, at least (a cycle of the shortest processing)", fewest - math.ceil(consuming[1] * 1000 / SHORTEST))
overhead = CYCLE[1] - DELAY - COMMIT[0]
slow = DELAY + 500 + overhead
print("slow cycle ms", round(slow, 1))
subject = math.floor(consuming[0] * 1000 / slow)
drain = (messages - subject) * slow / 1000
print("slow case: subject processes", subject, "witness drains the rest in s", round(drain), "ends s after its start", round(MEMBER_TO_LOAD[1] + drain),
      "margin s", round(WINDOW - MEMBER_TO_LOAD[1] - drain))
print("slow case at the smoke's 480 s window: margin s", round(480 - MEMBER_TO_LOAD[1] - drain))
print("witness: s to commit the messages of its own partition, at least", round(min(split.values()) * CYCLE[0] / 1000))

# -- budget and time ---------------------------------------------------------------------------------------------------
repeat = load("consumer_repeat")
repeat.STOP_SCENARIOS += ("C09",)
repeat.STOP_AFTER_START_LINE_SECONDS["C09"] = STOP
print("worst_case_seconds C09", repeat.worst_case_seconds("C09"), "budget", 5100 + 4 * 1000)
# C18 run 46239450604: window 360 s; job seconds 3994 and 3631; 1205 s between the jobs; repeats start 385 to 390 s apart. K04: 480 s, 512 to 528 s.
fixed = 3994 + 3631 - 10 * 387 + 1205
print("dispatch hours", [round((fixed + 10 * (WINDOW + extra)) / 3600, 1) for extra in (27, 48)])

# -- test cases ----------------------------------------------------------------------------------------------------------
smoke = load("c09_commit_smoke")
T0 = datetime(2026, 12, 28, 12, 0, 0, tzinfo=timezone.utc)


def calls(steps, partition=0, failed=()):
    """steps: (start in us, duration in us). One member's calls for one partition."""
    return [{"row_sequence": start, "partition": partition, "started": T0 + timedelta(microseconds=start),
             "ended": T0 + timedelta(microseconds=start + length), "successful": index not in failed, "error_code": 0}
            for index, (start, length) in enumerate(steps)]


def spaced(count, step, length, origin=0):
    return [(origin + index * step, length) for index in range(count)]


def record(own, reports=()):
    return {"calls": own, "statistics": [{"report_time": time, "offset_commit_requests": 1, "throttle_max_ms": top, "throttle_count": count}
                                         for time, top, count in reports]}


def state(*members):
    return smoke.rate_fields([record(member) for member in members] + [record([])] * (2 - len(members)))[0]


edge = spaced(20, 499_500, 10_000) + [(9_990_000, 10_000)]
late = spaced(20, 499_500, 10_000) + [(9_990_001, 10_000)]
other = [(start + 20_000, 500_000) for start, _ in spaced(5, 610_000, 10_000)]
cases = {
    "R1 last call ends at 10.000000 s": state(calls(edge)),
    "R2 last call ends at 10.000001 s": state(calls(late)),
    "R3 21 calls of 10 ms, 600 ms between them": state(calls(spaced(21, 610_000, 10_000))),
    "R4 R3 with a 500 ms call for partition 16 in 5 gaps": state(calls(spaced(21, 610_000, 10_000)) + calls(other, 16)),
    "R5 20 calls in 1 s": state(calls(spaced(20, 50_000, 10_000))),
    "R6 21 calls in 1 s, one failed": state(calls(spaced(21, 50_000, 10_000), failed=(7,))),
    "R7 21 calls split over two members": state(calls(spaced(11, 50_000, 10_000)), calls(spaced(10, 50_000, 10_000, 550_000))),
    "R8 21 calls split over two partitions": state(calls(spaced(11, 100_000, 10_000)) + calls(spaced(10, 100_000, 10_000, 50_000), 16)),
    "R9 21 calls of 500 ms, 100 ms between them": state(calls(spaced(21, 600_000, 500_000))),
}
for name, value in cases.items():
    print(name, "->", value)
print("R10 maximum for 30 calls of 10 ms every 0.5 s", smoke.most_successful(calls(spaced(30, 500_000, 10_000))))

second = int(T0.timestamp())
exact, over = calls(spaced(20, 50_000, 10_000) + [(1_990_000, 10_000)]), calls(spaced(20, 50_000, 10_000) + [(1_990_001, 10_000)])
long = calls(spaced(200, 100_000, 10_000))


def throttle(*members):
    records = [record(*member) for member in members] + [record([])] * (2 - len(members))
    return smoke.throttle_time(records, smoke.rate_fields(records)[2])


print("T1 report in the second the first set ends", throttle((exact, [(second + 2, 0, 0)])))
print("T2 first set ends 1 us after that second", throttle((over, [(second + 2, 0, 0)])))
print("T3 200 calls, a report 3 s in, none later", throttle((long, [(second + 3, 0, 0)])))
print("T4 two members with sets, one covered", throttle((exact, [(second + 2, 0, 0)]), (exact, [(second + 1, 0, 0)])))
print("T5 the member without a set has no report", throttle((exact, [(second + 2, 0, 0)]), (calls(spaced(3, 50_000, 10_000)), [])))
print("T6 the covering row has nulls", throttle((exact, [(second + 2, None, None)])))
print("T7 120 ms in the member without a set, before the calls", throttle((exact, [(second + 2, 0, 0)]), ([], [(second - 9, 120, 2)])))
