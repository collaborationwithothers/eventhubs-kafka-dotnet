"""Validate the shard rows of a C5 sizing campaign and print the workflow matrix.

A sizing campaign lists its selections in `c5-sizing-rows.json` in the source
commit it measures. The sizing workflow runs this file from its own commit on
`main`, never from the source commit, so the source cannot change the checks.
The source's `c5_workflow.py` still runs in a child process that inherits the
step's environment, `GITHUB_OUTPUT` included, so this validator does not make
the matrix values safe to use in a shell script.
The hash of each target is read from the same commit as the target. It shows
that the rows file matches its targets, not that the commit may be measured.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import subprocess
import sys
from pathlib import Path

ROWS_FILE = "tests/Parchwell.Verifier.Tests/Mutation/c5-sizing-rows.json"
WORKFLOW_DIR = "tests/Parchwell.Verifier.Tests/Mutation"
TARGET_ROOT = "src/Parchwell.Verifier"
MAX_ROWS = 256
ROW_KEYS = {"shard", "target", "target_sha256"}
SHARD_PATTERN = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
TARGET_CHARACTERS = re.compile(r"[A-Za-z0-9_./-]+")
HASH_PATTERN = re.compile(r"[0-9a-f]{64}")
SHARDS_TIMEOUT_SECONDS = 60

# Runs in a child process so that nothing from the source commit is imported
# into this process. The directory comes from argv, never from the environment.
SHARDS_PROGRAM = (
    "import json, sys\n"
    "sys.path.insert(0, sys.argv[1])\n"
    "import c5_workflow\n"
    "sys.stdout.write(json.dumps(c5_workflow.SHARDS))\n"
)


class SizingRowsError(Exception):
    """A failure with the name the workflow prints."""


def _no_duplicates(pairs):
    keys = [key for key, _ in pairs]
    if len(keys) != len(set(keys)):
        raise ValueError("duplicate key")
    return dict(pairs)


def _non_finite(_text):
    raise ValueError("non-finite number")


def _finite_float(text):
    value = float(text)
    if not math.isfinite(value):
        raise ValueError("non-finite number")
    return value


def read_rows(source: Path) -> list:
    path = source / ROWS_FILE
    if not path.is_file():
        raise SizingRowsError("sizing rows missing")
    try:
        data = json.loads(
            path.read_bytes().decode("utf-8"),
            object_pairs_hook=_no_duplicates,
            parse_constant=_non_finite,
            parse_float=_finite_float,
        )
    except (UnicodeDecodeError, ValueError, RecursionError, OSError):
        raise SizingRowsError("sizing rows malformed") from None
    if not isinstance(data, dict) or set(data) != {"rows"} or not isinstance(data["rows"], list):
        raise SizingRowsError("sizing rows malformed")
    rows = data["rows"]
    if not 1 <= len(rows) <= MAX_ROWS:
        raise SizingRowsError("sizing rows count")
    return rows


def read_shards(source: Path) -> dict:
    environment = {key: value for key, value in os.environ.items() if not key.startswith("PYTHON")}
    environment["PYTHONDONTWRITEBYTECODE"] = "1"
    try:
        result = subprocess.run(
            [sys.executable, "-I", "-c", SHARDS_PROGRAM, str(source / WORKFLOW_DIR)],
            capture_output=True,
            check=False,
            env=environment,
            timeout=SHARDS_TIMEOUT_SECONDS,
        )
        if result.returncode != 0:
            raise ValueError("child failed")
        shards = json.loads(result.stdout.decode("utf-8"))
    except (OSError, ValueError, RecursionError, subprocess.SubprocessError):
        raise SizingRowsError("sizing shards unavailable") from None
    if not isinstance(shards, dict) or not all(
        isinstance(key, str) and isinstance(value, str) for key, value in shards.items()
    ):
        raise SizingRowsError("sizing shards unavailable")
    return shards


def target_is_valid(target: str) -> bool:
    if not TARGET_CHARACTERS.fullmatch(target):
        return False
    return all(segment not in ("", ".", "..") for segment in target.split("/"))


def check_row(row, seen: set, shards: dict, source: Path) -> dict:
    if (
        not isinstance(row, dict)
        or set(row) != ROW_KEYS
        or not all(isinstance(value, str) for value in row.values())
    ):
        raise SizingRowsError("sizing row malformed")
    shard, target, digest = row["shard"], row["target"], row["target_sha256"]
    if not SHARD_PATTERN.fullmatch(shard):
        raise SizingRowsError("sizing row shard invalid")
    if shard in seen:
        raise SizingRowsError("sizing row shard duplicate")
    if shard not in shards:
        raise SizingRowsError("sizing row unknown shard")
    if target != shards[shard]:
        raise SizingRowsError("sizing row target mismatch")
    if not target_is_valid(target):
        raise SizingRowsError("sizing row target invalid")
    if not HASH_PATTERN.fullmatch(digest):
        raise SizingRowsError("sizing row hash invalid")
    path = source / TARGET_ROOT / target
    if not path.is_file():
        raise SizingRowsError("sizing row target missing")
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise SizingRowsError("sizing row target hash mismatch")
    seen.add(shard)
    return {"shard": shard, "target": target, "target_sha256": digest}


def build_matrix(source: Path) -> str:
    rows = read_rows(source)
    shards = read_shards(source)
    seen: set = set()
    include = [check_row(row, seen, shards, source) for row in rows]
    return "matrix=" + json.dumps({"include": include}, separators=(",", ":"))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--source", required=True, type=Path)
    arguments = parser.parse_args(argv)
    try:
        line = build_matrix(arguments.source)
    except SizingRowsError as error:
        sys.stderr.write(f"c5 sizing rows: {error}\n")
        return 1
    sys.stdout.write(line + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
