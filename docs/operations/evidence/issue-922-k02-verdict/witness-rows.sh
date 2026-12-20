#!/usr/bin/env bash
# Lists when the K02 witness's partition callbacks and statistics rows happened in C1 repeats 2 to 5,
# run 50249211496 (plan k02-verdict, section 3.4 (B)).
# Run in Azure Cloud Shell (Bash), signed in as an account that can read blobs in the
# run-evidence container (Storage Blob Data Reader or higher).
# It only reads. It downloads the witness's consumer record files and each repeat's
# consumer-start.json, prints the rows below and writes k02-witness-rows.json.
# Paste the printed output, or upload that JSON file, to the Claude session. Nothing else is needed.
# The storage account name is the argument. It is the account in the run archive manifest:
# archive-manifest.json, destination.account_host (the part before ".blob.core.windows.net"),
# in the k02-C1-archive artifact of the run.
set -euo pipefail

ACCOUNT="${1:?usage: witness-rows.sh <archive storage account name>}"
CONTAINER=run-evidence
BASE='v1/05cca2dd74dcaf2553fcff49819e0a5553e1059e/50249211496/1/k02-50249211496-1/C1/objects'
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

az storage blob download-batch \
  --account-name "$ACCOUNT" --auth-mode login \
  --source "$CONTAINER" --destination "$WORK" \
  --pattern "$BASE/consumer-record/k02-50249211496-1/C1/r[2-5]/consumer/*witness*/record/*.jsonl" \
  --only-show-errors --output none

az storage blob download-batch \
  --account-name "$ACCOUNT" --auth-mode login \
  --source "$CONTAINER" --destination "$WORK" \
  --pattern "$BASE/verifier/k02-50249211496-1/C1/r[2-5]/consumer-start.json" \
  --only-show-errors --output none

python3 -I - "$WORK/$BASE" <<'PY'
import json, os, re, sys
root = sys.argv[1]
out = {"run": 50249211496, "configuration": "C1", "repeats": {}}
for rep in range(2, 6):
    start_path = os.path.join(root, "verifier", "k02-50249211496-1", "C1", f"r{rep}", "consumer-start.json")
    with open(start_path, encoding="utf-8") as f:
        start = json.load(f)
    rec_dir = os.path.join(root, "consumer-record", "k02-50249211496-1", "C1", f"r{rep}", "consumer")
    pods = [p for p in sorted(os.listdir(rec_dir)) if "witness" in p]
    if len(pods) != 1:
        sys.exit(f"repeat {rep}: expected one witness pod directory, found {pods}")
    pod = pods[0]
    snap = [m for m in start["members"] if m["instance_id"] == pod]
    if len(snap) != 1:
        sys.exit(f"repeat {rep}: consumer-start.json has no single member {pod}")
    rows = []
    record_dir = os.path.join(rec_dir, pod, "record")
    for name in sorted(os.listdir(record_dir)):
        if not name.endswith(".jsonl"):
            continue
        with open(os.path.join(record_dir, name), encoding="utf-8") as f:
            for line in f:
                r = json.loads(line)
                if r.get("kind") == "partition_event":
                    rows.append({"row_sequence": r["row_sequence"], "kind": "partition_event",
                                 "event_utc": r["event_utc"], "event": r["event"], "partitions": r["partitions"]})
                elif r.get("kind") == "statistics":
                    rows.append({"row_sequence": r["row_sequence"], "kind": "statistics",
                                 "event_utc": r["event_utc"], "cgrp_rebalance_cnt": r["cgrp_rebalance_cnt"]})
    rows.sort(key=lambda x: x["row_sequence"])
    out["repeats"][rep] = {
        "witness_pod": pod,
        "first_read_last_row_sequence": snap[0]["first_read_last_row_sequence"],
        "second_read_last_row_sequence": snap[0]["second_read_last_row_sequence"],
        "rows": rows,
    }
    print(f"repeat {rep} witness {pod}")
    print(f"  start snapshot: first_read_last_row_sequence {snap[0]['first_read_last_row_sequence']}, "
          f"second_read_last_row_sequence {snap[0]['second_read_last_row_sequence']}")
    for r in rows:
        if r["kind"] == "partition_event":
            print(f"  row_sequence {r['row_sequence']} event_utc {r['event_utc']} partition_event {r['event']} {r['partitions']}")
        else:
            print(f"  row_sequence {r['row_sequence']} event_utc {r['event_utc']} statistics cgrp_rebalance_cnt {r['cgrp_rebalance_cnt']}")
with open("k02-witness-rows.json", "w", encoding="utf-8") as f:
    json.dump(out, f, indent=1)
print("wrote", os.path.abspath("k02-witness-rows.json"))
PY
