#!/usr/bin/env python3
"""Print every derived figure of plan-k03-producer-run.md from the producer smoke's evidence file.

Usage: python3 -I items/982/k03-producer-estimates.py <k03-producer-smoke.json of run 51425270495>
The smoke job's start and end are read from GET /actions/runs/51425270495/jobs and written below as constants.
"""
import hashlib
import json
import sys
from datetime import datetime

SHA256 = "f229063566a389a9062ba2b6e329e9e6124d3801d49a5a071d493fdcede8cba9"
JOB_START, JOB_END = "2026-12-23T20:19:58Z", "2026-12-23T20:51:00Z"
PAYLOAD, RATE, WINDOW, CAP_KB, CAP_MESSAGES, MIB = 65536, 200, 120, 1048576, 100000, 1048576


def at(text):
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def seconds(first, last):
    return (at(last) - at(first)).total_seconds()


raw = open(sys.argv[1], "rb").read()
assert hashlib.sha256(raw).hexdigest() == SHA256, "not the evidence file of run 51425270495"
trials = {trial["trial"]: trial for trial in json.loads(raw)["trials"]}
full = CAP_KB * 1024 // PAYLOAD
print("messages that fill queue.buffering.max.kbytes:", full, "at", full / RATE, "s; below the message cap:", full < CAP_MESSAGES)
print("messages offered in the window:", RATE * WINDOW, "; calls left after the cap:", RATE * WINDOW - full)
for number, trial in trials.items():
    memory, produce = trial["memory"], trial["produce"]
    print(f"trial {number} {trial['stall_mode']} {trial['memory_limit_mib']} MiB: ending {trial['ending']}; accepted {produce['accepted']}"
          f" = {produce['accepted'] * PAYLOAD / MIB:.2f} MiB of payload, {100 * produce['accepted'] / full:.1f}% of the cap;"
          f" highest sampled memory_peak {memory['maximum']['memory_peak'] / MIB:.1f} MiB;"
          f" peak less payload {memory['maximum']['memory_peak'] / MIB - produce['accepted'] * PAYLOAD / MIB:.1f} MiB;"
          f" journal {trial['publication']['journal_bytes']} bytes, {trial['journal']['records']} records")
lengths = {number: seconds(trials[number - 1]["policy"]["deleted_utc"], trials[number]["policy"]["deleted_utc"]) for number in (2, 3, 4)}
print("trial length, policy delete to policy delete (s):", lengths)
between = seconds(trials[1]["policy"]["applied_utc"], trials[4]["policy"]["deleted_utc"])
overhead = seconds(JOB_START, JOB_END) - between
phases = {"C0": overhead + 5 * lengths[3], "C1": overhead + 5 * lengths[4]}
print("smoke job outside its trials (s):", round(overhead), "; phase jobs without judge and archive (s):", {k: round(v) for k, v in phases.items()})
print("both phase jobs without judge and archive (h):", round(sum(phases.values()) / 3600, 2))
print("the same with a 600 s grant wait in each phase (h):", round((sum(phases.values()) + 1200) / 3600, 2))
print("worst case of five repeats (s):", 5 * 2370, "of a 12000 s budget")
