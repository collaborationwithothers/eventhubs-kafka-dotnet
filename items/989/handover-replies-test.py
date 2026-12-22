"""Runs handover-replies.py on made-up logs and the real C04 records. Usage:
python3 -I handover-replies-test.py ARCHIVE C0-MANIFEST-ZIP C1-MANIFEST-ZIP EMPTY-WORK-DIR"""
import json
import pathlib
import re
import subprocess
import sys
import zipfile
from datetime import datetime

archive, first, second, work = sys.argv[1:]
work = pathlib.Path(work)
turns = {}
with zipfile.ZipFile(archive) as source:
    for name in source.namelist():
        member = re.search(r"/consumer/([^/]+)/record/[^/]+\.jsonl$", name)
        if not member:
            continue
        for row in map(json.loads, source.read(name).splitlines()):
            if row["kind"] == "partition_event" and row["event"] == "assigned":
                stamp = datetime.fromisoformat(row["event_utc"][:26] + "+00:00").timestamp()
                for partition in row["partitions"]:
                    turns.setdefault(member[1], {}).setdefault(partition, []).append(stamp)


def run(label, wanted, make):
    path = work / f"{label}.zip"
    with zipfile.ZipFile(path, "w") as out:
        for member, partitions in turns.items():
            lines = []
            for partition, stamps in partitions.items():
                for stamp, offset in make(sorted(stamps)):
                    lines.append((stamp, f"%7|{stamp:.3f}|OFFSETFETCH|{member}#consumer-1| [thrd:main]: Adding document-events [{partition}] back to pending list with offset {offset}\n"))
            out.writestr(f"{member}/{member}.containers.enrichment-consumer.log", "".join(text for _, text in sorted(lines)))
    done = subprocess.run([sys.executable, "-I", str(pathlib.Path(__file__).with_name("handover-replies.py")), "--archive", archive,
                           "--manifest", first, "--manifest", second, "--pods", str(path)], capture_output=True, text=True)
    total = next(line for line in done.stdout.splitlines() if line.startswith("total "))
    result = (done.returncode, total, done.stdout.splitlines()[-1])
    print("PASS" if result == wanted else f"FAIL {result}", label)
    return result == wanted


HELD = "taker held the partition before 540"
good = [
    run("every-turn", (0, f"total messages 1941, invalid 1941, offset 0, no reply 0, {HELD}", "RESULT PASS"),
        lambda stamps: [(s + 0.05, "INVALID") for s in stamps]),
    run("first-turn-only", (1, f"total messages 1941, invalid 1401, offset 0, no reply 540, {HELD}", "RESULT FAIL"),
        lambda stamps: [(stamps[0] + 0.05, "INVALID")]),
    run("numeric-offset", (1, f"total messages 1941, invalid 0, offset 1941, no reply 0, {HELD}", "RESULT FAIL"),
        lambda stamps: [(s + 0.05, "7") for s in stamps]),
    run("before-the-handover", (1, f"total messages 1941, invalid 0, offset 0, no reply 1941, {HELD}", "RESULT FAIL"),
        lambda stamps: [(s - 0.05, "INVALID") for s in stamps]),
]
sys.exit(0 if all(good) else 1)
