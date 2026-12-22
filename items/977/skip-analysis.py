"""Offline analysis for issue 977: why a group's position passed messages no member processed.

Reads evidence already downloaded. It opens no network connection and writes no file.

  python3 -I skip-analysis.py --manifest FILE [--manifest FILE ...] \
      --objects DIR [--objects DIR ...] [--pods DIR ...]

--manifest  archive-manifest.json of a public archive artifact; the only source of expected hashes.
--objects   folder that holds downloaded archive objects (searched for C0/objects/... and C1/objects/...).
--pods      unpacked pods artifact; C04 members log librdkafka's cgrp debug context there.

Exit 0: every object matched a manifest hash and every skipped offset is explained. Exit 1: otherwise.
"""
import argparse
import datetime
import hashlib
import json
import pathlib
import re
import sys

UTC = datetime.timezone.utc
# offered_attempts_per_second and total attempts, from scenarios/profiles/k03-consumer.yaml and c04-consumer.yaml
LOAD = {"K03": (20, 1800), "C04": (4, 1320)}
REPLY = re.compile(r"^%7\|(\d+\.\d+)\|OFFSETFETCH\|(\S+?)#\S+ .*Adding document-events \[(\d+)\] back to pending list with offset (\S+)")


def when(text):
    return datetime.datetime.fromisoformat(text[:26]).replace(tzinfo=UTC).timestamp()


def clock(stamp):
    return datetime.datetime.fromtimestamp(stamp, UTC).strftime("%H:%M:%S.%f")[:-3]


def load_objects(manifests, folders):
    expected = {}
    for path in manifests:
        for entry in json.loads(pathlib.Path(path).read_text())["objects"]:
            if entry["state"] == "verified":
                expected[entry["destination_name"].split("/", 5)[5]] = entry["sha256"]
    found, bad = {}, []
    for folder in folders:
        for path in sorted(pathlib.Path(folder).rglob("*")):
            match = re.search(r"/(C[01]/objects/.+)$", path.as_posix())
            if not path.is_file() or path.is_symlink() or not match:
                continue
            data = path.read_bytes()
            if expected.get(match[1]) == hashlib.sha256(data).hexdigest():
                found[match[1]] = data
            else:
                bad.append(match[1])
    return found, bad


def load_replies(folders):
    replies = {}
    for folder in folders:
        for path in sorted(pathlib.Path(folder).rglob("*enrichment-consumer.log")):
            for line in path.read_text(errors="replace").splitlines():
                match = REPLY.match(line)
                if match:
                    offset = None if match[4] == "INVALID" else int(match[4])
                    replies.setdefault((match[2], int(match[3])), []).append((float(match[1]), offset))
    return replies


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", action="append", required=True)
    parser.add_argument("--objects", action="append", required=True)
    parser.add_argument("--pods", action="append", default=[])
    args = parser.parse_args()
    objects, bad = load_objects(args.manifest, args.objects)
    replies = load_replies(args.pods)
    print(f"objects matched {len(objects)} mismatched {len(bad)}")
    failed = False
    if bad or not objects:
        for name in bad:
            print("hash mismatch", name)
        print("RESULT FAIL")
        return 1

    repeats = {}
    for name, data in objects.items():
        parts = name.split("/")
        key = (parts[3], parts[4], parts[5])
        entry = repeats.setdefault(key, {"members": {}})
        if name.endswith("/result.json"):
            entry["result"] = json.loads(data)["consumer"]
        elif name.endswith(".jsonl"):
            entry["members"].setdefault(parts[7], {})["rows"] = [json.loads(line) for line in data.splitlines()]
        elif name.endswith("/registration.json"):
            entry["members"].setdefault(parts[7], {})["registration"] = json.loads(data)

    # Pass 1: the schedule position (ordinal) of each partition offset, which must agree across repeats.
    ordinals, conflicts = {}, 0
    for key, entry in repeats.items():
        entry["window"] = {p["partition"]: (p["start"], p["end"]) for p in entry["result"]["partitions"]}
        for member in entry["members"].values():
            member["scenario"] = member["registration"]["scenario_id"]
            for row in member["rows"]:
                if row["kind"] == "processed":
                    row["ordinal"] = int(row["attempt_id"].rsplit("-", 1)[1])
                    slot = (member["scenario"], row["partition"], row["offset"] - entry["window"][row["partition"]][0])
                    conflicts += ordinals.setdefault(slot, row["ordinal"]) != row["ordinal"]
    print(f"schedule conflicts across repeats {conflicts}")

    totals = {"skipped": 0, "no_commit": 0, "invalid_reply": 0, "with_log": 0}
    for key in sorted(repeats):
        entry = repeats[key]
        members, window = entry["members"], entry["window"]
        scenario = next(iter(members.values()))["scenario"]
        rate, planned = LOAD[scenario]
        done, commits, assigned = {}, [], []
        over = errors = 0
        for name, member in members.items():
            settings = member["registration"]["effective_settings"]
            if (settings["auto.offset.reset"], settings["enable.auto.commit"], settings["enable.auto.offset.store"], settings["auto.commit.interval.ms"]) != ("latest", "true", "false", "5000"):
                print("settings differ", name)
                failed = True
            last = {}
            for row in member["rows"]:
                if row["kind"] == "processed":
                    last[row["partition"]] = max(last.get(row["partition"], -1), row["offset"])
                    done.setdefault((row["partition"], row["offset"]), []).append((when(row["processing_started_utc"]), when(row["processing_ended_utc"]), name, row["ordinal"]))
                elif row["kind"] == "partition_event" and row["event"] == "assigned":
                    assigned += [(when(row["event_utc"]), p, name) for p in row["partitions"]]
                elif row["kind"] == "commit":
                    errors += row["error_code"] != 0
                    for item in row["offsets"]:
                        errors += item["error_code"] != 0
                        if item["offset"] >= 0:
                            commits.append((when(row["event_utc"]), item["partition"], item["offset"], name))
                            over += item["offset"] > last.get(item["partition"], -2) + 1
        # The latest possible load start: no message is processed before its scheduled time.
        origin = min(started - ordinal / rate for rows in done.values() for started, _, _, ordinal in rows)
        skipped = [(p, o) for p, (start, end) in sorted(window.items()) for o in range(start, end) if (p, o) not in done]
        counted = entry["result"]["counts"]["committed_never_processed"]
        no_commit = invalid = with_log = 0
        runs = []
        for p, o in skipped:
            later = [n for q, n in done if q == p and n > o]
            if not later:
                print("unexplained: nothing later was processed", key, p, o)
                continue
            following = min(later)
            started, _, taker, ordinal = min(done[(p, following)])
            taken = max(t for t, q, n in assigned if q == p and n == taker and t <= started)
            if any(q == p and t <= taken for t, q, _, _ in commits):
                print("unexplained: committed before the handover", key, p, o)
            else:
                no_commit += 1
            log = [r for r in replies.get((taker, p), []) if r[0] <= started]
            if log:
                with_log += 1
                invalid += max(log)[1] is None
            if not runs or runs[-1][0] != p or runs[-1][2] != o - 1:
                runs.append([p, o, o, following, ordinal, taken, taker])
            runs[-1][2] = o
        failed |= counted != len(skipped) or no_commit != len(skipped) or over > 0 or errors > 0 or conflicts > 0 or invalid != with_log
        totals["skipped"] += len(skipped)
        totals["no_commit"] += no_commit
        totals["with_log"] += with_log
        totals["invalid_reply"] += invalid
        print(f"\n== {scenario} {key[1]} {key[2]}: skipped {len(skipped)} verifier {counted} no_commit_before_handover {no_commit} invalid_reply {invalid} of {with_log} commit_errors {errors} commits_past_processed {over}")
        if len(runs) <= 3:
            for p, first, final, following, ordinal, taken, taker in runs:
                before = ordinals.get((scenario, p, final - window[p][0]))
                print(f"   p{p} skipped {first} to {final}; {taker.split('consumer-')[1]} assigned {clock(taken)} = {taken - origin:.2f} s; last skipped due {'unknown' if before is None else f'{before / rate:.2f} s'}; next offset {following} due {ordinal / rate:.2f} s")
        if scenario != "K03":
            continue
        subject = next(n for n in members if "-subject-" in n)
        witness = next(n for n in members if "-witness-" in n)
        rows = [r for r in members[subject]["rows"] if r["kind"] == "processed"]
        final_row = members[subject]["rows"][-1]
        ended = when(final_row.get("event_utc") or final_row["processing_ended_utc"])
        taken = max(t for t, p, n in assigned if n == witness and p == 12)
        firsts = {}
        for index, row in enumerate(rows, 1):
            firsts.setdefault(row["partition"], (index, row["ordinal"], when(row["processing_ended_utc"])))
        control = 0
        others = [p for p in firsts if p != 12]
        for p in others:
            known = [o for t, q, o, n in commits if q == p and n == subject and t <= taken]
            starts = [o for (q, o), seen in done.items() if q == p and any(n == witness for _, _, n, _ in seen)]
            control += bool(known) and bool(starts) and max(known) == min(starts)
        mine = [(t, o) for t, q, o, n in commits if q == 12 and n == subject]
        last_commit = max(when(r["event_utc"]) for r in members[subject]["rows"] if r["kind"] == "commit")
        missing = sorted(set(range(planned)) - {r[3] for seen in done.values() for r in seen})
        starts = [o for (q, o), seen in done.items() if q == 12 and any(n == witness for _, _, n, _ in seen)]
        print(f"   subject processed {len(rows)} rows on {len(firsts)} partitions; first p12 row is {'none' if 12 not in firsts else f'number {firsts[12][0]}, ordinal {firsts[12][1]}'}; largest first ordinal elsewhere {max(firsts[p][1] for p in others)}")
        print(f"   subject last commit row {clock(last_commit)}; first p12 row {clock(firsts[12][2]) if 12 in firsts else 'none'}; last row {clock(ended)}; p12 commits by subject {[(clock(t), o) for t, o in mine]}")
        print(f"   other partitions where the witness starts at the subject's last commit: {control} of {len(others)}; witness starts p12 at {min(starts)}, window start {window[12][0]}")
        if skipped:
            reason = "no commit on p12 before the handover"
        elif mine and max(mine)[1] == min(starts):
            reason = "p12 committed before the kill"
        else:
            reason = "UNEXPLAINED"
            failed = True
        print(f"   p12 class: {reason}")
        print(f"   schedule positions never processed: {len(missing)}, first {missing[:1]}, last {missing[-1:]}; due before the subject's last row {sum(m / rate < ended - origin for m in missing)}")
    print("\ntotals", totals)
    if replies:
        flat = [offset for items in replies.values() for _, offset in items]
        print(f"committed-offset replies in logs {len(flat)}, INVALID {sum(o is None for o in flat)}")
        for (name, p), items in sorted(replies.items()):
            if p == 12 and "-c1-r5-" in name:
                print("  ", name.split("consumer-")[1], [(clock(t), "INVALID" if o is None else o) for t, o in items])
    print("RESULT", "FAIL" if failed else "PASS")
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
