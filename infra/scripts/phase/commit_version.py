"""The OffsetCommit version that each C09 member used, read from a downloaded `c09-*-pods` artifact (plan c09-run of issue 1066, 3D.2).

Usage: python3 infra/scripts/phase/commit_version.py <directory>

The command reads every `*.log` file of each member Job's directory and prints one JSON object: Job name to
{"broker_min", "broker_max", "used"} or null. It prints no log line and no host name, because the logs hold the namespace host name.
The scenario rehearsal of C09 reads the same versions from its own artifact directory.
"""
import json
import re
import sys
from pathlib import Path

# The highest OffsetCommit version librdkafka 2.16.0 can use (ADR-022 Amendment 4, "Context"; rdkafka_request.c).
CLIENT_MAXIMUM_VERSION = 9
# librdkafka prints one such line per API for each connection, after the handle's log name (plan c09-commit-smoke 3B.4).
VERSION_LINE = re.compile(r"(\S+):\s+ApiKey OffsetCommit \(8\) Versions ([0-9]+)\.\.([0-9]+)")
COORDINATOR = re.compile(r"GroupCoordinator(/-?[0-9]+)?")
MEMBER_JOB = re.compile(r".+-r[0-9]+-consumer-(subject|witness)")


def offset_commit_version(texts):
    """{broker_min, broker_max, used} from the coordinator handle's version lines in a member's log files, or None.

    The version is read from what the broker offers and the client's source, not from a request on the wire. None when no such line
    exists or two lines differ.
    """
    ranges = {(int(found.group(2)), int(found.group(3))) for text in texts for found in VERSION_LINE.finditer(text)
              if COORDINATOR.fullmatch(found.group(1))}
    if len(ranges) != 1:
        return None
    lowest, highest = ranges.pop()
    return {"broker_min": lowest, "broker_max": highest, "used": min(CLIENT_MAXIMUM_VERSION, highest)}


def versions(directory):
    """Job name to its version or None, for every member Job's directory directly under `directory`."""
    found = {}
    for job in sorted(Path(directory).iterdir()):
        if job.is_dir() and MEMBER_JOB.fullmatch(job.name):
            found[job.name] = offset_commit_version([path.read_bytes().decode("utf-8", errors="replace") for path in sorted(job.glob("*.log"))])
    return found


def main(argv):
    if len(argv) != 1 or not Path(argv[0]).is_dir():
        print("usage: commit_version.py <directory of a downloaded c09 pods artifact>", file=sys.stderr)
        return 2
    found = versions(argv[0])
    print(json.dumps(found, sort_keys=True))
    if not found:
        print("no member Job directory found", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
