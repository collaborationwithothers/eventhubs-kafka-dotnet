"""Print the figures of items/1023/plan-k04-run.md from the K04 DNS smoke's evidence file.

Usage: python3 -I items/1023/k04-run-estimates.py <k04-dns-smoke.json of run 51834961946>
"""
import json
import sys

document = json.load(open(sys.argv[1], encoding="utf-8"))
print("run", document["run_id"], "commit", document["source_commit"], "log_bytes", document["coredns"]["log_bytes"])
print("trial role ttl idle handles connects reconnects closed_at_last_report resolutions event_hubs per_resolution resolutions-connects-1")
starts = []
for trial in document["trials"]:
    starts.append(trial["loadgen"]["started_at"])
    for role in ("subject", "witness"):
        member = trial["members"][role]
        handles = member["connections"]["handles"]
        connects = sum(item["connects"] for item in handles)
        reconnects = sum(item["reconnects"] for item in handles)
        closed = sum(item["last_state"] == "INIT" for item in handles)
        counts = {}
        for row in member["dns"]["rows"]:
            counts[row["class"], row["type"]] = counts.get((row["class"], row["type"]), 0) + row["count"]
        resolutions = counts["absolute", "A"]
        search = member["registration"]["resolv_search_count"]
        assert counts["absolute", "AAAA"] == resolutions
        assert counts["search", "A"] == counts["search", "AAAA"] == search * resolutions
        assert member["dns"]["distinct_search_names"] == search and member["dns"]["unparsed"] == 0
        assert connects == len(handles) + reconnects
        print(trial["trial"], role, member["settings"]["broker_address_ttl"], member["settings"]["connections_max_idle"], len(handles),
              connects, reconnects, closed, resolutions, member["dns"]["event_hubs"], member["dns"]["event_hubs"] / resolutions,
              resolutions - connects - 1)


def seconds(stamp):
    hour, minute, second = stamp[11:19].split(":")
    return int(hour) * 3600 + int(minute) * 60 + int(second)


print("seconds between load starts:", [seconds(b) - seconds(a) for a, b in zip(starts, starts[1:])])
# Policy bounds of plan sections 1a and 3C.3, not measurements.
c01, start_read, addresses, evidence = 5042, 120, 60, 150
worst = c01 + start_read + addresses + evidence
reserve = 5400
print("worst case of one repeat:", worst, "reserve:", reserve, "phase budget:", reserve + 4 * 600)
# Estimate: K02 run 50249211496 job durations (4601 s and 4189 s, plan k03-run Q7), plus per phase 120 s of CoreDNS steps and 5 x 35 s.
estimate = 4601 + 4189 + 2 * (120 + 5 * 35)
print("scenario environment time, estimate:", estimate, "s =", round(estimate / 3600, 2), "h")
