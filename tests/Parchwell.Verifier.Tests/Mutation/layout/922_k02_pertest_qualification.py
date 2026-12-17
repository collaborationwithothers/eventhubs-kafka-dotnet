#!/usr/bin/env python3
"""Layout script of the K02 verifier mutation route (issue 922, items/922/plan-k02-run.md 3D.5 M1a, M2 and M3).

Two commands. Both read the target sources from git objects at the commit they name; `TARGETS` and `SHARDS` come from the working tree's `c5_workflow`, which the checkout's clean state makes the commit's own:

  rows   Print the sizing rows of M2: the 17 shards of `consumer-judgement`, `consumer-phase-evidence` and
         `consumer-k02`, in SHARDS order, each with its target and the target's SHA-256 at the commit.
  pins   Print, and with --write apply, the cohort pins of M1a for the new `ConsumerPhaseEvidence.cs`: the new
         file's SHA-256 as `source_sha256` and the native inventory digest of a bootstrap report as
         `inventory_sha256` of the three typed cohorts, the pair in `NATIVE_INVENTORIES` of
         `test_c5_cohort_source_pins.py`, and both hashes in `test_c5_workflow.py`. The report comes from the
         cohort shard's bootstrap invocation, which is the first isolated invocation that
         `c5_runtime.py local-shard --shard consumer-phase-evidence-p1-a` writes (it then stops at
         "cohort native geometry mismatch" because the pins are not yet updated); pass its mutation-report.json.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

MUTATION_DIR = Path(__file__).resolve().parents[1]
REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(MUTATION_DIR))

import c5_workflow as workflow  # noqa: E402

TARGET_ROOT = "src/Parchwell.Verifier/"
EVIDENCE_TARGET = "Judge/ConsumerPhaseEvidence.cs"
K02_TARGET_KEYS = ("consumer-judgement", "consumer-phase-evidence", "consumer-k02")
OLD_SOURCE_SHA256 = "40fc98fe27b0ed8487feff809a1779712e65f6c31a25e5a13161546b65a02019"
OLD_INVENTORY_SHA256 = "bcb22419476f72383f23a2ec7277e7de9353e47fda6845f186a90e555d8b099b"
WORKFLOW_FILE = MUTATION_DIR / "c5_workflow.py"
PINS_TEST = MUTATION_DIR / "test_c5_cohort_source_pins.py"
WORKFLOW_TEST = MUTATION_DIR / "test_c5_workflow.py"
ROWS_FILE = MUTATION_DIR / "c5-sizing-rows.json"


def blob(commit: str, path: str) -> bytes:
    return subprocess.run(["git", "-C", str(REPO), "show", f"{commit}:{path}"], check=True, capture_output=True).stdout


def sizing_rows(commit: str) -> list[dict]:
    """The rows of M2, in SHARDS order, with the SHA-256 each target has at `commit`."""
    targets = {workflow.TARGETS[key][0] for key in K02_TARGET_KEYS}
    rows = []
    for shard, target in workflow.SHARDS.items():
        if target in targets:
            rows.append({"shard": shard, "target": target,
                         "target_sha256": hashlib.sha256(blob(commit, TARGET_ROOT + target)).hexdigest()})
    return rows


def inventory_digest(report_path: Path, source: bytes) -> tuple[str, int]:
    report = json.loads(report_path.read_bytes())
    rows = workflow.report_records(report, EVIDENCE_TARGET, source_sha256=hashlib.sha256(source).hexdigest(), allow_empty=True)
    identities = sorted(workflow.identity_json(row) for row in rows)
    return hashlib.sha256(("[" + ",".join(identities) + "]").encode()).hexdigest(), len(rows)


def replace_once_per_cohort(text: str, old: str, new: str, count: int) -> str:
    if text.count(old) != count:
        raise ValueError(f"expected {count} occurrence(s) of {old!r}, found {text.count(old)}")
    return text.replace(old, new)


def apply_pins(source_sha256: str, inventory_sha256: str) -> None:
    """Writes the new pair as M1a lists: nothing else in these three files changes."""
    text = WORKFLOW_FILE.read_text(encoding="utf-8")
    text = replace_once_per_cohort(text, f'"source_sha256": "{OLD_SOURCE_SHA256}"', f'"source_sha256": "{source_sha256}"', 3)
    text = replace_once_per_cohort(text, f'"inventory_sha256": "{OLD_INVENTORY_SHA256}"', f'"inventory_sha256": "{inventory_sha256}"', 3)
    WORKFLOW_FILE.write_text(text, encoding="utf-8")
    pins = PINS_TEST.read_text(encoding="utf-8")
    marker = "}\n\n\ndef native_inventory_digest"
    addition = (f"    # K02 verifier (issue 922): the new file's bootstrap report on Stryker 5.2.0 (items/922/plan-k02-run.md 3D.5 M1a).\n"
                f"    '{source_sha256}':\n        '{inventory_sha256}',\n")
    pins = replace_once_per_cohort(pins, marker, addition + marker, 1)
    PINS_TEST.write_text(pins, encoding="utf-8")
    test = WORKFLOW_TEST.read_text(encoding="utf-8")
    test = replace_once_per_cohort(test, f'source_hash = "{OLD_SOURCE_SHA256}"', f'source_hash = "{source_sha256}"', 1)
    test = replace_once_per_cohort(test, f'inventory_hash = "{OLD_INVENTORY_SHA256}"', f'inventory_hash = "{inventory_sha256}"', 1)
    WORKFLOW_TEST.write_text(test, encoding="utf-8")


def require_checkout_at(commit: str) -> None:
    """`TARGETS` and `SHARDS` come from this checkout's c5_workflow, so the checkout must be clean and at the named commit."""
    head = subprocess.run(["git", "-C", str(REPO), "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()
    named = subprocess.run(["git", "-C", str(REPO), "rev-parse", "--verify", commit + "^{commit}"], check=True, capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(["git", "-C", str(REPO), "status", "--porcelain", "--untracked-files=no"], check=True, capture_output=True, text=True).stdout.strip()
    if head != named or dirty:
        raise SystemExit("the checkout must be clean and at the named commit")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    rows = commands.add_parser("rows")
    rows.add_argument("--commit", default="HEAD")
    rows.add_argument("--write", action="store_true", help="write c5-sizing-rows.json")
    pins = commands.add_parser("pins")
    pins.add_argument("--commit", default="HEAD")
    pins.add_argument("--report", type=Path, required=True)
    pins.add_argument("--command", required=True, help="the command line that produced the report, printed with the pins")
    pins.add_argument("--write", action="store_true")
    args = parser.parse_args()
    require_checkout_at(args.commit)
    if args.command == "rows":
        rendered = json.dumps({"rows": sizing_rows(args.commit)}, indent=2) + "\n"
        if args.write:
            ROWS_FILE.write_text(rendered, encoding="utf-8")
        sys.stdout.write(rendered)
        return 0
    source = blob(args.commit, TARGET_ROOT + EVIDENCE_TARGET)
    source_sha256 = hashlib.sha256(source).hexdigest()
    inventory_sha256, count = inventory_digest(args.report, source)
    sys.stdout.write(json.dumps({"source_sha256": source_sha256, "inventory_sha256": inventory_sha256, "native_mutants": count,
                                 "commit": args.commit, "report_command": args.command, "report": str(args.report), "report_sha256": hashlib.sha256(args.report.read_bytes()).hexdigest()}, indent=2) + "\n")
    if args.write:
        apply_pins(source_sha256, inventory_sha256)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
