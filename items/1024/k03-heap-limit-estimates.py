"""Print the derived figures of plan k03-heap-limit-run (issue 1024).

Usage: python3 -I k03-heap-limit-estimates.py k03-heap-cluster-trial.json
The argument is the JSON file of artifact k03-heap-cluster-trial-51916273839-1. The job times below were read from
the GitHub jobs API for scenario run 51756467980 on 2026-12-26.
"""
import json
import sys
from datetime import datetime

MIB = 1048576


def at(text):
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


trials = json.load(open(sys.argv[1], encoding="utf-8"))["trials"]
spans, previous = {}, None
for trial in trials:
    deleted = at(trial["policy"]["deleted_utc"])
    if previous:
        spans.setdefault(trial["case"], []).append((deleted - previous).total_seconds())
    previous = deleted
for case in ("q212-default", "q212-h47"):
    mine = [trial for trial in trials if trial["case"] == case]
    print(case, "seconds from one policy deletion to the next:", spans[case])
    print("  greatest memory_peak MiB:", [round(trial["memory"]["maximum"]["memory_peak"] / MIB, 1) for trial in mine])
    print("  first queue full ms:", [trial["first_queue_full_ms"] for trial in mine], "last record ms:", [trial["last_record_ms"] for trial in mine])
    print("  runtime heap limit bytes:", sorted({trial["registration"]["gc_total_available_memory_bytes"] for trial in mine}))
    print("  rejected:", [trial["rejections"] for trial in mine])
queue = 217088 * 1024
print("messages that fill the queue:", queue // 65536, "seconds:", queue / 65536 / 200, "offered:", 200 * 120)
print("47 percent of 512 MiB:", 512 * 47 / 100, "75 percent:", 512 * 75 / 100, "queue MiB:", queue / MIB)
# Scenario run 51756467980: C0 repeats lasted the whole window and C1 repeats ended in a kill, as trials 3 and 4 of smoke run
# 51425270495 did (293.03 s and 207.331 s from one policy deletion to the next, plan k03-producer-run section 1a).
c0 = (at("2026-12-25T09:51:00Z") - at("2026-12-25T08:57:10Z")).total_seconds()
c1 = (at("2026-12-25T10:50:58Z") - at("2026-12-25T10:11:04Z")).total_seconds()
wait = (at("2026-12-25T10:11:04Z") - at("2026-12-25T09:51:00Z")).total_seconds()
rest = (c0 - 5 * 293.03) + (c1 - 5 * 207.331)
total = rest + 5 * max(spans["q212-default"]) + 5 * max(spans["q212-h47"])
print("run 51756467980 job seconds:", c0, c1, "wait between the jobs:", wait)
print("estimate for both jobs, hours:", round(total / 3600, 2), "with the wait between them:", round((total + wait) / 3600, 2))
print("name lengths:", len("k03-heap-limit-51916273839-1"), len("k03-heap-limit-51916273839-1-c0-r1-producer-subject-stall"))
