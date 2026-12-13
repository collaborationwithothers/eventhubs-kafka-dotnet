#!/usr/bin/env bash
# Finds which partitions and offsets were processed twice in C14 C1, run 49096081010.
# Run in Azure Cloud Shell (Bash), signed in as an account that can read blobs in the
# run-evidence container (Storage Blob Data Reader or higher).
# It only reads. It downloads the consumer record files of the five C1 repeats,
# groups the "processed" rows by partition and offset, and writes c14-double-processed.json.
# Upload that JSON file to the Claude session. Nothing else is needed.
# The storage account name is the argument. It is the account in the run archive manifest:
# archive-manifest.json, destination.account_host, in the c14-C1-archive artifact of the run.
set -euo pipefail

ACCOUNT="${1:?usage: double-processed-partitions.sh <archive storage account name>}"
CONTAINER=run-evidence
PREFIX='v1/6e86c9779601b833f6cdada347bc56225400eb28/49096081010/1/c14-49096081010-1/C1/objects/consumer-record/c14-49096081010-1/C1'
WORK="$(mktemp -d)"

az storage blob download-batch \
  --account-name "$ACCOUNT" --auth-mode login \
  --source "$CONTAINER" --destination "$WORK" \
  --pattern "$PREFIX/*/record/*.jsonl" --only-show-errors --output none

python3 - "$WORK" <<'PY'
import json, os, re, sys, collections
root = sys.argv[1]
expected = {1: 1, 2: 10, 3: 11, 4: 12, 5: 10}  # counts.processed_again from the C1 candidate
rows = collections.defaultdict(list)          # (repeat, partition, offset) -> processed rows
files = 0
for d, _, names in os.walk(root):
    for n in names:
        if not n.endswith(".jsonl"):
            continue
        path = os.path.join(d, n)
        m = re.search(r"/C1/r(\d)/consumer/([^/]+)/record/", path.replace(os.sep, "/"))
        if not m:
            continue
        files += 1
        repeat, pod = int(m.group(1)), m.group(2)
        role = pod.rsplit("-", 1)[0].rsplit("-", 1)[-1]   # overlap, subject or witness
        with open(path, encoding="utf-8") as f:
            for line in f:
                r = json.loads(line)
                if r.get("kind") == "processed":
                    rows[(repeat, r["partition"], r["offset"])].append(
                        {"role": role, "started": r["processing_started_utc"], "ended": r["processing_ended_utc"]})
out = {"files_read": files, "repeats": {}}
for rep in range(1, 6):
    dup = [{"partition": p, "offset": o, "rows": sorted(v, key=lambda x: x["started"])}
           for (r, p, o), v in sorted(rows.items()) if r == rep and len(v) > 1]
    out["repeats"][rep] = {
        "processed_again": len(dup),
        "matches_candidate": len(dup) == expected[rep],
        "partitions": sorted({d["partition"] for d in dup}),
        "messages": dup,
    }
json.dump(out, open("c14-double-processed.json", "w"), indent=1)
print("files read:", files)
for rep, v in out["repeats"].items():
    print(f"repeat {rep}: {v['processed_again']} processed twice, matches candidate: {v['matches_candidate']}, partitions {v['partitions']}")
print("wrote", os.path.abspath("c14-double-processed.json"))
PY
rm -rf "$WORK"
