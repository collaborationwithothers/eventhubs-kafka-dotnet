#!/usr/bin/env python3
"""Layout script of the K04 verifier mutation route (issue 1023, items/1023/plan-k04-run.md 3C.6).

Four commands. `rows` and `pins` read the target sources from git objects at the commit they name; `records` and `constants` read the sizing run's artifacts. `TARGETS` and `SHARDS` come from the working tree's `c5_workflow`, which the checkout's clean state makes the commit's own:

  rows   Print the sizing rows: the shards of `consumer-judgement`, `consumer-phase-evidence`, `consumer-k02`,
         `consumer-k03`, `producer-subject` and `consumer-k04`, in SHARDS order, each with its target and the target's SHA-256 at the commit.
  pins   Print, and with --write apply, the cohort pins of the new `ConsumerPhaseEvidence.cs`: the new
         file's SHA-256 as `source_sha256` and the native inventory digest of a bootstrap report as
         `inventory_sha256` of the three typed cohorts, the pair in `NATIVE_INVENTORIES` of
         `test_c5_cohort_source_pins.py`, and both hashes in `test_c5_workflow.py`. The report comes from the
         cohort shard's bootstrap invocation, which is the first isolated invocation that
         `c5_workflow.py run-shard --shard consumer-phase-evidence-p1-a` makes (it then stops at
         "cohort native geometry mismatch" because the pins are not yet updated); pass its mutation-report.json.
  records  From the sizing run's artifacts in a directory (artifacts-index.json and one zip per artifact, each checked
         against the SHA-256 GitHub lists), print the qualification with the K04 records and timing evidence.
         Each estimate is its receipt's elapsed seconds, rounded up. The other shards keep their records.
  constants  Print, and with --write apply, K04_S, K04_RECEIPTS and K04_SHARED_PINS of `c5_runtime.py`.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import zipfile

MUTATION_DIR = Path(__file__).resolve().parents[1]
REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(MUTATION_DIR))

import c5_runtime as runtime  # noqa: E402
import c5_workflow as workflow  # noqa: E402

TARGET_ROOT = "src/Parchwell.Verifier/"
K04_TARGET_KEYS = ("consumer-judgement", "consumer-phase-evidence", "consumer-k02", "consumer-k03", "producer-subject", "consumer-k04")
EVIDENCE_TARGET = "Judge/ConsumerPhaseEvidence.cs"
OLD_SOURCE_SHA256 = "3b613a68f0f71abc1b597647de46284c43f400452903d764242e6eac6488e52e"
OLD_INVENTORY_SHA256 = "74955e28393c13d43bf487edfc2fe999b686e2502c2ff69d0583a17a2e56f97e"
WORKFLOW_FILE = MUTATION_DIR / "c5_workflow.py"
PINS_TEST = MUTATION_DIR / "test_c5_cohort_source_pins.py"
WORKFLOW_TEST = MUTATION_DIR / "test_c5_workflow.py"
ROWS_FILE = MUTATION_DIR / "c5-sizing-rows.json"
RUNTIME_FILE = MUTATION_DIR / "c5_runtime.py"
QUALIFICATION_FILE = MUTATION_DIR / "c5-runtime-qualification.json"
REPO_SLUG = "collaborationwithothers/eventhubs-kafka-dotnet"
OBSERVED_WORKERS = 2
BASIS = ("K04 verifier (issue 1023, items/1023/plan-k04-run.md 3C.6): shared inputs only; "
         "the six targets are measured at K04_S.")


def blob(commit: str, path: str) -> bytes:
    return subprocess.run(["git", "-C", str(REPO), "show", f"{commit}:{path}"], check=True, capture_output=True).stdout


def sizing_rows(commit: str) -> list[dict]:
    """The sizing rows, in SHARDS order, with the SHA-256 each target has at `commit`."""
    targets = {workflow.TARGETS[key][0] for key in K04_TARGET_KEYS}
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


def apply_pins(source_sha256: str, inventory_sha256: str, count: int, report_sha256: str) -> None:
    """Writes the new pair as M1a of plan k04-run 3C.6 lists: nothing else in these three files changes."""
    text = WORKFLOW_FILE.read_text(encoding="utf-8")
    text = replace_once_per_cohort(text, f'"source_sha256": "{OLD_SOURCE_SHA256}"', f'"source_sha256": "{source_sha256}"', 3)
    text = replace_once_per_cohort(text, f'"inventory_sha256": "{OLD_INVENTORY_SHA256}"', f'"inventory_sha256": "{inventory_sha256}"', 3)
    WORKFLOW_FILE.write_text(text, encoding="utf-8")
    pins = PINS_TEST.read_text(encoding="utf-8")
    marker = "}\n\n\ndef native_inventory_digest"
    addition = (f"    # K04 verifier (issue 1023): local bootstrap run on Stryker 5.2.0 (source byte-identical to this pair's file), {count} native mutants, report SHA-256 {report_sha256} (items/1023/plan-k04-run.md 3C.6).\n"
                f"    '{source_sha256}':\n        '{inventory_sha256}',\n")
    pins = replace_once_per_cohort(pins, marker, addition + marker, 1)
    PINS_TEST.write_text(pins, encoding="utf-8")
    test = WORKFLOW_TEST.read_text(encoding="utf-8")
    test = replace_once_per_cohort(test, f'source_hash = "{OLD_SOURCE_SHA256}"', f'source_hash = "{source_sha256}"', 1)
    test = replace_once_per_cohort(test, f'inventory_hash = "{OLD_INVENTORY_SHA256}"', f'inventory_hash = "{inventory_sha256}"', 1)
    WORKFLOW_TEST.write_text(test, encoding="utf-8")


def load_receipts(run_dir: Path, run_id: int, commit: str) -> dict[str, dict]:
    """One entry per shard of the sizing run: the artifact, its receipt, report and log, each checked as GitHub lists them."""
    index = json.loads((run_dir / "artifacts-index.json").read_text(encoding="utf-8"))
    prefix = f"c5-sizing-{run_id}-1-"
    entries: dict[str, dict] = {}
    for item in index:
        name = item["name"]
        if not name.startswith(prefix):
            continue
        sha256 = item["digest"].split(":", 1)[1]
        zip_path = run_dir / f"{name}.zip"
        if hashlib.sha256(zip_path.read_bytes()).hexdigest() != sha256:
            raise ValueError(f"sha256 mismatch for {name}.zip")
        shard = name[len(prefix):]
        with zipfile.ZipFile(zip_path) as archive:
            receipt = json.loads(archive.read("shard/local-shard-receipt.json").decode("utf-8"))
            if receipt.get("shard") != shard or receipt.get("commit") != commit:
                raise ValueError(f"shard or commit mismatch inside {name}.zip")
            if receipt.get("isolation_error") is not None or receipt.get("status") != "completed_unverified" or receipt.get("child_exit_code") not in (0, None) or not receipt.get("projection_valid"):
                raise ValueError(f"{name}.zip is not a completed receipt")
            config_bytes = archive.read("shard/shard-config.json")
            for key in ("config_sha256_before", "config_sha256_after"):
                if hashlib.sha256(config_bytes).hexdigest() != receipt[key]:
                    raise ValueError(f"{name}: {key} mismatch")
            report_bytes, log = b"", b""
            if receipt.get("report_sha256"):
                report_bytes = archive.read("shard/stryker/reports/mutation-report.json")
                if hashlib.sha256(report_bytes).hexdigest() != receipt["report_sha256"]:
                    raise ValueError(f"{name}: report mismatch")
            if receipt.get("command_log_sha256"):
                log = archive.read("shard/command.log")
                if hashlib.sha256(log).hexdigest() != receipt["command_log_sha256"]:
                    raise ValueError(f"{name}: command log mismatch")
        entries[shard] = {"artifact_id": item["id"], "artifact_sha256": sha256, "receipt": receipt, "report": report_bytes, "log": log.decode("utf-8", "replace")}
    return entries


def mutant_testing_seconds(entry: dict, main_wall: float) -> float:
    """From the first "Mutant N will be tested" line of the command log to the command's end, bounded by the main wall time."""
    receipt = entry["receipt"]
    if not entry["log"]:
        return 1.0
    match = re.search(r"^\[(\d\d):(\d\d):(\d\d) DBG\] Mutant \d+ will be tested", entry["log"], re.M)
    finished = receipt["command_finished_at_utc"][11:19]
    if match is None:
        return 1.0
    first = int(match[1]) * 3600 + int(match[2]) * 60 + int(match[3])
    end = int(finished[0:2]) * 3600 + int(finished[3:5]) * 60 + int(finished[6:8])
    seconds = float((end - first) % 86400)
    return seconds if 1.0 <= seconds < main_wall else max(1.0, main_wall * 0.5)


def tested_in_target(report: bytes, target: str) -> int:
    total = 0
    if not report:
        return 0
    for name, data in json.loads(report.decode("utf-8")).get("files", {}).items():
        norm = name.replace("\\", "/")
        if norm == target or norm.endswith("/" + target):
            total += sum(1 for mutant in data.get("mutants", []) if mutant.get("status") in workflow.TESTED)
    return total


def build_records(commit: str, run_id: int, run_dir: Path, existing: dict, head: str) -> dict:
    """The qualification at `head` with the shards of the six targets re-measured at `commit`."""
    entries = load_receipts(run_dir, run_id, commit)
    k04_shards = {shard: target for shard, target in workflow.SHARDS.items() if target in {workflow.TARGETS[key][0] for key in K04_TARGET_KEYS}}
    if set(entries) != set(k04_shards):
        raise ValueError(f"expected the {len(k04_shards)} K04 shards, found {sorted(entries)}")
    head_commit = runtime.git("rev-parse", "--verify", head + "^{commit}").decode().strip()
    head_shared, head_targets = runtime.input_maps(head_commit)
    meas_shared, meas_targets = runtime.proof_tree(commit)[2]
    binding = runtime.digest(runtime.canonical({"shared_inputs": meas_shared, "target_sources": meas_targets}))
    context = {"source_commit": commit, "shared_inputs": meas_shared, "target_sources": meas_targets,
               "assessments": {"shared_inputs": {path: {"current_sha256": head_shared.get(path), "basis": [BASIS]}
                                                 for path in sorted(set(meas_shared) | set(head_shared)) if meas_shared.get(path) != head_shared.get(path)},
                               "target_sources": {path: {"current_sha256": head_targets.get(path), "basis": [BASIS]}
                                                  for path in sorted(set(meas_targets) | set(head_targets)) if meas_targets.get(path) != head_targets.get(path)}}}
    document = json.loads(json.dumps(existing))
    for target in {f"{TARGET_ROOT}{workflow.TARGETS[key][0]}" for key in K04_TARGET_KEYS}:
        document["targets"].pop(target[len(TARGET_ROOT):], None)
    for shard in k04_shards:
        document["timing_evidence"].pop(shard, None)
    for target in sorted({k04_shards[s] for s in k04_shards}):
        source_bytes = runtime.blob(head_commit, TARGET_ROOT + target)
        evidence, shards_doc = [], {}
        for shard in sorted(s for s, t in k04_shards.items() if t == target):
            entry, receipt = entries[shard], entries[shard]["receipt"]
            elapsed = float(receipt["elapsed_seconds"])
            isolated = round(sum(float(e["elapsed_seconds"]) for e in receipt.get("isolated", [])), 3)
            main_wall = max(0.0, elapsed - isolated)
            main_mutants = 0 if shard in workflow.COHORTS else tested_in_target(entry["report"], target)
            if main_mutants > 0:
                mutant_wall = mutant_testing_seconds(entry, main_wall)
                setup, work = round(max(1.0, main_wall - mutant_wall), 3), round(mutant_wall * OBSERVED_WORKERS, 3)
            else:
                setup, work = round(main_wall, 3), 0.0
            locator = f"https://github.com/{REPO_SLUG}/actions/runs/{run_id}/artifacts/{entry['artifact_id']}"
            evidence.append({"source_commit": commit, "locator": locator, "sha256": entry["artifact_sha256"], "kind": "hosted_complete",
                             "note": f"Hosted perTest sizing shard {shard} (run {run_id}, elapsed {elapsed:.1f}s, observed_workers={OBSERVED_WORKERS})."})
            shards_doc[shard] = {"selection_sha256": runtime.digest(runtime.canonical(workflow.shard_config(shard, source_bytes))),
                                 "timing_inputs_sha256": binding, "main_mutants": main_mutants, "main_work_seconds": work,
                                 "parallelism": OBSERVED_WORKERS, "setup_seconds": setup, "isolated_seconds": isolated,
                                 "estimated_seconds": math.ceil(setup + work / OBSERVED_WORKERS + isolated),
                                 "basis": f"Hosted sizing run {run_id} on {commit[:12]} ({elapsed:.1f}s wall, observed_workers={OBSERVED_WORKERS})."}
            document["timing_evidence"][shard] = {"kind": "measured", "source_commit": commit, "artifact_sha256": entry["artifact_sha256"],
                                                  "timing_inputs_sha256": binding, "observed_workers": OBSERVED_WORKERS,
                                                  "observed_seconds": round(elapsed, 3),
                                                  "method": f"Hosted verifier-c5-sizing.yml run {run_id} local-shard measurement on ubuntu-24.04"}
        document["targets"][target] = {"source_sha256": head_targets[target], "evidence": evidence, "shards": shards_doc}
    document["timing_inputs"][binding] = context
    used = {item["timing_inputs_sha256"] for record in document["targets"].values() for item in record["shards"].values()}
    document["timing_inputs"] = {key: value for key, value in sorted(document["timing_inputs"].items()) if key in used}
    document["timing_evidence"] = dict(sorted(document["timing_evidence"].items()))
    document["targets"] = dict(sorted(document["targets"].items()))
    return document


def receipt_digests(commit: str, run_id: int, run_dir: Path) -> dict[str, str]:
    return {shard: entry["artifact_sha256"] for shard, entry in sorted(load_receipts(run_dir, run_id, commit).items())}


def shared_pins(commit: str) -> dict[str, str]:
    """The values `input_maps` gives the runner, the workflow and the configuration at `commit`, as the checker compares them."""
    shared, _ = runtime.input_maps(runtime.git("rev-parse", "--verify", commit + "^{commit}").decode().strip())
    return {path: shared[path] for path in (runtime.RUNNER, runtime.WORKFLOW, runtime.CONFIG_PATH)}


def apply_constants(commit: str, receipts: dict[str, str], pins: dict[str, str]) -> None:
    text = RUNTIME_FILE.read_text(encoding="utf-8")
    pin_lines = "".join(f"    {name}: {pins[path]!r},\n" for name, path in (("RUNNER", runtime.RUNNER), ("WORKFLOW", runtime.WORKFLOW), ("CONFIG_PATH", runtime.CONFIG_PATH)))
    receipt_lines = "".join(f"    {shard!r}: {digest!r},\n" for shard, digest in receipts.items())
    for name, value in (("K04_S", f"{commit!r}\n"), ("K04_RECEIPTS", "{\n" + receipt_lines + "}\n"), ("K04_SHARED_PINS", "{\n" + pin_lines + "}\n")):
        text, count = re.subn(rf"^{name} = (?:None|\{{.*?^\}}|'[0-9a-f]{{40}}')\n", lambda _: f"{name} = {value}", text, count=1, flags=re.M | re.S)
        if count != 1:
            raise ValueError(f"{name} not found in c5_runtime.py")
    RUNTIME_FILE.write_text(text, encoding="utf-8")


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
    pins.add_argument("--command", dest="report_command", required=True, help="the command line that produced the report, printed with the pins")
    pins.add_argument("--write", action="store_true")
    records = commands.add_parser("records")
    constants = commands.add_parser("constants")
    for sub in (records, constants):
        sub.add_argument("--commit", required=True, help="K04_S")
        sub.add_argument("--run-id", type=int, required=True)
        sub.add_argument("--artifacts", type=Path, required=True, help="directory with artifacts-index.json and the zips")
    records.add_argument("--head", default="HEAD")
    records.add_argument("--write", action="store_true")
    constants.add_argument("--write", action="store_true")
    args = parser.parse_args()
    if args.command == "records":
        document = build_records(args.commit, args.run_id, args.artifacts, json.loads(QUALIFICATION_FILE.read_text(encoding="utf-8")), args.head)
        rendered = json.dumps(document, indent=2, sort_keys=True) + "\n"
        if args.write:
            QUALIFICATION_FILE.write_text(rendered, encoding="utf-8")
        sys.stdout.write(rendered if not args.write else f"wrote {QUALIFICATION_FILE.name}\n")
        return 0
    if args.command == "constants":
        receipts = receipt_digests(args.commit, args.run_id, args.artifacts)
        pins = shared_pins(args.commit)
        sys.stdout.write(json.dumps({"K04_S": args.commit, "K04_RECEIPTS": receipts, "K04_SHARED_PINS": pins}, indent=2) + "\n")
        if args.write:
            apply_constants(args.commit, receipts, pins)
        return 0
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
    report_sha256 = hashlib.sha256(args.report.read_bytes()).hexdigest()
    sys.stdout.write(json.dumps({"source_sha256": source_sha256, "inventory_sha256": inventory_sha256, "native_mutants": count,
                                 "commit": args.commit, "report_command": args.report_command, "report": str(args.report), "report_sha256": report_sha256}, indent=2) + "\n")
    if args.write:
        apply_pins(source_sha256, inventory_sha256, count, report_sha256)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
