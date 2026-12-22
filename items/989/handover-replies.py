"""Second reading of the C04 consumer logs for issue 989.

For every message that was marked done without being processed, it finds the member that took the partition
over, and the replies that this member's log holds between the handover and the first message it then
processed. A reply from an earlier turn of the same member on the same partition does not count.
It shares no code with items/977/skip-analysis.py. It opens no network connection and writes no file.

  python3 -I handover-replies.py --archive c04-archive.zip --manifest C0.zip --manifest C1.zip [--pods C0.zip --pods C1.zip]

--archive   ZIP of the downloaded archive objects (consumer records, registrations, verifier results).
--manifest  public archive artifact ZIP that holds archive-manifest.json, the only source of object hashes.
--pods      public pods artifact ZIP that holds the consumer container logs. Without it no reply is counted.

Exit 0 and `RESULT PASS` only when all 1941 messages have at least one reply in that interval and every reply
in it is INVALID. Without --pods the result is `RESULT NO LOGS`, exit 2. Anything else is `RESULT FAIL`, exit 1.
"""
import argparse
import hashlib
import json
import re
import sys
import zipfile
from collections import Counter, defaultdict
from datetime import datetime, timezone

EXPECTED_MESSAGES = 1941
CAP = 1048576  # infra/scripts/lifecycle/lifecycle.sh lines 18 and 354: a longer log keeps its first 1048576 bytes
SUFFIX = ".containers.enrichment-consumer.log"
REPLY = re.compile(r"Adding \S+ \[(\d+)\] back to pending list with offset (\S+)")


def seconds(stamp):
    base, _, rest = stamp.partition(".")
    digits = re.match(r"\d*", rest).group()
    whole = datetime.strptime(base[:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc).timestamp()
    return whole + (int(digits) / 10 ** len(digits) if digits else 0)


def read_objects(archive, manifests):
    hashes = {}
    for path in manifests:
        listed = json.loads(zipfile.ZipFile(path).read("archive-manifest.json"))
        for item in listed["objects"]:
            if item["state"] == "verified":
                hashes[item["destination_name"].split("/", 5)[5]] = item["sha256"]
    objects = {}
    with zipfile.ZipFile(archive) as source:
        for name in source.namelist():
            at = re.search(r"(?:^|/)(C[01]/objects/.+[^/])$", name)
            if not at:
                continue
            data = source.read(name)
            if hashlib.sha256(data).hexdigest() != hashes.get(at[1]):
                raise SystemExit(f"hash mismatch {at[1]}\nRESULT FAIL")
            objects[at[1]] = data
    return objects


def read_logs(paths):
    """Pod name -> (size, time of the last whole line that carries one, {partition: [(time, offset text)]})."""
    logs = {}
    for path in paths:
        with zipfile.ZipFile(path) as source:
            for name in source.namelist():
                if not name.endswith(SUFFIX):
                    continue
                data, replies, last = source.read(name), defaultdict(list), None
                for line in data.decode("utf-8", "replace").split("\n")[:-1]:
                    fields = line.split("|", 4)
                    if len(fields) < 5 or not re.fullmatch(r"\d+\.\d{3}", fields[1]):
                        continue
                    last = float(fields[1])
                    found = REPLY.search(fields[4]) if fields[2] == "OFFSETFETCH" else None
                    if found:
                        replies[int(found[1])].append((last, found[2]))
                logs[name.rsplit("/", 1)[1][:-len(SUFFIX)]] = (len(data), last, replies)
    return logs


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--archive", required=True)
    parser.add_argument("--manifest", action="append", required=True)
    parser.add_argument("--pods", action="append", default=[])
    args = parser.parse_args()
    objects = read_objects(args.archive, args.manifest)
    logs = read_logs(args.pods)
    print(f"objects matched {len(objects)}; logs read {len(logs)}")

    repeats = defaultdict(lambda: {"rows": defaultdict(list)})
    for name, data in objects.items():
        part = name.split("/")
        repeat = repeats[part[4], part[5]]
        if name.endswith("/result.json"):
            repeat["result"] = json.loads(data)["consumer"]
        elif name.endswith(".jsonl"):
            repeat["rows"][part[7]] += [json.loads(line) for line in data.splitlines()]

    total, count_error = Counter(), False
    for key in sorted(repeats):
        processed, turns = defaultdict(list), defaultdict(list)
        for member, rows in repeats[key]["rows"].items():
            for row in rows:
                if row["kind"] == "processed":
                    processed[row["partition"]].append((row["offset"], seconds(row["processing_started_utc"]), member))
                elif row["kind"] == "partition_event" and row["event"] == "assigned":
                    for partition in row["partitions"]:
                        turns[member, partition].append(seconds(row["event_utc"]))
        tally, handovers = Counter(), {}
        for window in repeats[key]["result"]["partitions"]:
            partition = window["partition"]
            seen = {offset for offset, _, _ in processed[partition]}
            for offset in range(window["start"], window["end"]):
                if offset in seen:
                    continue
                tally["messages"] += 1
                after = min(o for o in seen if o > offset)
                started, taker = min((s, m) for o, s, m in processed[partition] if o == after)
                earlier = sorted(t for t in turns[taker, partition] if t <= started)
                size, last, replies = logs.get(taker, (0, None, {}))
                inside = [v for t, v in replies.get(partition, []) if earlier[-1] <= t <= started]
                verdict = "no reply" if not inside else "invalid" if set(inside) == {"INVALID"} else "offset"
                tally[verdict] += 1
                tally["taker held the partition before"] += len(earlier) > 1
                handovers.setdefault((partition, taker, earlier[-1]), [offset, verdict, len(earlier), size, last, started])
        counted = repeats[key]["result"]["counts"]["committed_never_processed"]
        count_error |= counted != tally["messages"]
        total += tally
        print(f"{key[0]} {key[1]}: verifier {counted}, " + ", ".join(f"{k} {v}" for k, v in sorted(tally.items()) if v))
        for (partition, taker, taken), (offset, verdict, turn, size, last, started) in sorted(handovers.items()):
            if logs and verdict != "invalid":
                where = "log cut before it" if size >= CAP and last is not None and last < started else "log covers it"
                print(f"   p{partition} from offset {offset}: {verdict}; {taker} turn {turn}; {where}")
    print("total " + ", ".join(f"{k} {total[k]}" for k in ("messages", "invalid", "offset", "no reply", "taker held the partition before")))
    if not logs:
        print("RESULT NO LOGS")
        return 2
    good = not count_error and total["messages"] == total["invalid"] == EXPECTED_MESSAGES
    print("RESULT", "PASS" if good else "FAIL")
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main())
