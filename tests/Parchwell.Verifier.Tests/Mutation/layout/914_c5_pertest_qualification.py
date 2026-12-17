#!/usr/bin/env python3
"""Generate schema v2 c5-runtime-qualification.json from hosted issue #914 perTest measurements."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import sys
import zipfile

MUTATION_DIR = Path(__file__).resolve().parents[1]
REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(MUTATION_DIR))

import c5_runtime as runtime  # noqa: E402
import c5_workflow as workflow  # noqa: E402

REPO_SLUG = "collaborationwithothers/eventhubs-kafka-dotnet"
RUN1_ID = 49737864170
RUN1_COMMIT = "1b3dd169d8de86462c847782993cd7c923e17636"
RUN2_ID = 49815758276
RUN2_COMMIT = "2eaba6a8a337c24afa2c0e272eee2148260f94b4"
BUDGET_SECONDS = 4500
OBSERVED_WORKERS = 2

BASIS_914 = (
    "Issue #914 single-workflow perTest migration (items/914/plan-c5-pertest-migration.md "
    "Revision 3, commit 8eec93594ee5d8add3d3b2ebe3158c38771aa4bd; approval comment 7760364104; "
    "budget_seconds=4500 approved 2026-12-16): retires companion workflows and updates "
    "coordinator workflow/runner/campaign validator without altering shard execution behavior."
)
BASIS_922 = (
    "K02 member (issue #922, items/922/plan-k02-cpu-smoke.md, PR #925 commit 573d8eb1): "
    "shared scenario contract/loader inputs only; no verifier mutation target changed."
)
BASIS_914_STATIC_CODEC_FIX = (
    "Issue #914 post-merge acceptance run 49988772182 fix: remove VerifierResultCodec.OptionalRootFields "
    "static field (line 21) and call BuildOptionalRootFields() directly at line 117 so Stryker 5.2.0 "
    "perTest coverage analysis does not mark BuildOptionalRootFields() mutants static; verified 22/23 Killed "
    "(1 Ignored), static=False under Stryker 5.2.0 perTest."
)


def verify_sha256(path: Path, expected: str, label: str) -> None:
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != expected:
        raise ValueError(f"sha256 mismatch for {label} ({path}): {digest} != {expected}")


def verify_bytes_sha256(data: bytes, expected: str, label: str) -> None:
    digest = hashlib.sha256(data).hexdigest()
    if digest != expected:
        raise ValueError(f"sha256 mismatch for {label}: {digest} != {expected}")


def load_artifacts(run_dir: Path, run_id: int, source_commit: str) -> dict[str, dict]:
    index = json.loads((run_dir / "artifacts-index.json").read_text(encoding="utf-8"))
    prefix = f"c5-pertest-measure-{run_id}-1-"
    entries: dict[str, dict] = {}
    for item in index:
        name = item["name"]
        if not name.startswith(prefix):
            continue
        digest_raw = item["digest"]
        if not digest_raw.startswith("sha256:"):
            raise ValueError(f"unexpected digest format for {name}: {digest_raw}")
        sha256 = digest_raw.split(":", 1)[1]
        zip_path = run_dir / f"{name}.zip"
        if not zip_path.is_file():
            raise FileNotFoundError(f"missing verified artifact archive: {zip_path}")
        verify_sha256(zip_path, sha256, f"{name}.zip")
        expected_name = name[len(prefix):]
        with zipfile.ZipFile(zip_path) as archive:
            summary = json.loads(archive.read("meta/trial-summary.json").decode("utf-8"))
            receipt = json.loads(archive.read("shard/local-shard-receipt.json").decode("utf-8"))
            expected_shard = (
                expected_name[:-len("-full-probe")]
                if summary.get("suite") == "full" and expected_name.endswith("-full-probe")
                else expected_name
            )
            if summary.get("shard") != expected_shard or receipt.get("shard") != expected_shard:
                raise ValueError(f"shard mismatch inside {name}.zip: {summary.get('shard')!r} / {receipt.get('shard')!r}")
            if receipt.get("commit") != source_commit:
                raise ValueError(f"commit mismatch inside {name}.zip: {receipt.get('commit')!r} != {source_commit!r}")
            config_bytes = archive.read("shard/shard-config.json")
            verify_bytes_sha256(config_bytes, receipt["config_sha256_before"], f"{name}:config_before")
            verify_bytes_sha256(config_bytes, receipt["config_sha256_after"], f"{name}:config_after")
            if receipt.get("projection_manifest_sha256"):
                verify_bytes_sha256(
                    archive.read("shard/projection.json"),
                    receipt["projection_manifest_sha256"],
                    f"{name}:projection",
                )
            if receipt.get("command_log_sha256"):
                verify_bytes_sha256(
                    archive.read("shard/command.log"),
                    receipt["command_log_sha256"],
                    f"{name}:command_log",
                )
            report_bytes = None
            if receipt.get("report_sha256"):
                report_bytes = archive.read("shard/stryker/reports/mutation-report.json")
                verify_bytes_sha256(report_bytes, receipt["report_sha256"], f"{name}:report")
        if summary.get("suite") != "fast":
            continue
        if summary.get("launcher_exit_code") != 0 or receipt.get("isolation_error") is not None:
            continue
        entries[summary["shard"]] = {
            "run_id": run_id,
            "source_commit": source_commit,
            "artifact_id": item["id"],
            "artifact_sha256": sha256,
            "report_bytes": report_bytes,
            "summary": summary,
            "receipt": receipt,
        }
    return entries


def count_main_tested(report_bytes: bytes | None, target: str) -> int:
    if not report_bytes:
        return 0
    report = json.loads(report_bytes.decode("utf-8"))
    tested = 0
    for fpath, fdata in report.get("files", {}).items():
        norm = fpath.replace("\\", "/")
        if norm == target or norm.endswith("/" + target):
            tested += sum(1 for m in fdata.get("mutants", []) if m.get("status") in workflow.TESTED)
    return tested


def build_basis(path: str) -> list[str]:
    if path in runtime.PERTEST_MIGRATION_SHARED_PINS:
        return [BASIS_914]
    if path.startswith("src/Parchwell.Scenarios/"):
        return [
            BASIS_922,
            "K02 subject limit (issue 922, items/922/plan-k02-run.md): shared inputs only; no consumer target changes.",
        ]
    if path == runtime.VERIFIER_RESULT_CODEC_TARGET:
        return [BASIS_914_STATIC_CODEC_FIX]
    return [BASIS_914]


def build_qualification(head: str, run1_dir: Path, run2_dir: Path) -> dict:
    head_commit = runtime.git("rev-parse", "--verify", head + "^{commit}").decode().strip()
    head_shared, head_targets = runtime.input_maps(head_commit)

    run1 = load_artifacts(run1_dir, RUN1_ID, RUN1_COMMIT)
    run2 = load_artifacts(run2_dir, RUN2_ID, RUN2_COMMIT)

    selected: dict[str, dict] = {}
    for shard in workflow.SHARDS:
        if shard in run2:
            selected[shard] = run2[shard]
        elif shard in run1:
            selected[shard] = run1[shard]
        else:
            raise ValueError(f"missing hosted measurement for shard {shard}")

    contexts: dict[str, dict] = {}
    commit_bindings: dict[str, str] = {}
    for source_commit in (RUN1_COMMIT, RUN2_COMMIT):
        meas_shared, meas_targets = runtime.proof_tree(source_commit)[2]
        binding = runtime.digest(runtime.canonical({
            "shared_inputs": meas_shared,
            "target_sources": meas_targets,
        }))
        commit_bindings[source_commit] = binding
        shared_assessments = {}
        for path in sorted(set(meas_shared) | set(head_shared)):
            if meas_shared.get(path) != head_shared.get(path):
                shared_assessments[path] = {
                    "current_sha256": head_shared.get(path),
                    "basis": build_basis(path),
                }
        target_assessments = {}
        for path in sorted(set(meas_targets) | set(head_targets)):
            if meas_targets.get(path) != head_targets.get(path):
                target_assessments[path] = {
                    "current_sha256": head_targets.get(path),
                    "basis": build_basis(path),
                }
        contexts[binding] = {
            "source_commit": source_commit,
            "shared_inputs": meas_shared,
            "target_sources": meas_targets,
            "assessments": {
                "shared_inputs": shared_assessments,
                "target_sources": target_assessments,
            },
        }

    targets_doc: dict[str, dict] = {}
    timing_evidence: dict[str, dict] = {}
    used_bindings: set[str] = set()

    for target in sorted(head_targets):
        source_bytes = runtime.blob(head_commit, "src/Parchwell.Verifier/" + target)
        shard_names = [s for s, t in workflow.SHARDS.items() if t == target]
        evidence_list = []
        shards_doc = {}
        for shard in sorted(shard_names):
            entry = selected[shard]
            source_commit = entry["source_commit"]
            binding = commit_bindings[source_commit]
            used_bindings.add(binding)
            receipt = entry["receipt"]
            summary = entry["summary"]
            elapsed = float(receipt["elapsed_seconds"])
            isolated_seconds = round(sum(float(e["elapsed_seconds"]) for e in receipt.get("isolated", [])), 3)
            main_wall = max(0.0, elapsed - isolated_seconds)
            main_mutants = 0 if shard in workflow.COHORTS else count_main_tested(entry["report_bytes"], target)

            if main_mutants > 0:
                raw_mut = summary.get("mutant_testing_seconds")
                mut_wall = float(raw_mut) if isinstance(raw_mut, (int, float)) and raw_mut > 0 else 1.0
                if mut_wall >= main_wall:
                    mut_wall = max(1.0, main_wall * 0.5)
                setup_seconds = round(max(1.0, main_wall - mut_wall), 3)
                main_work_seconds = round(max(1.0, mut_wall) * OBSERVED_WORKERS, 3)
            else:
                setup_seconds = round(main_wall, 3)
                main_work_seconds = 0.0

            estimated_seconds = math.ceil(
                setup_seconds + main_work_seconds / OBSERVED_WORKERS + isolated_seconds
            )
            selection_sha256 = runtime.digest(runtime.canonical(workflow.shard_config(shard, source_bytes)))
            locator = (
                f"https://github.com/{REPO_SLUG}/actions/runs/{entry['run_id']}"
                f"/artifacts/{entry['artifact_id']}"
            )
            evidence_list.append({
                "source_commit": source_commit,
                "locator": locator,
                "sha256": entry["artifact_sha256"],
                "kind": "hosted_complete",
                "note": (
                    f"Hosted perTest measurement shard {shard} "
                    f"(run {entry['run_id']}, elapsed {elapsed:.1f}s, observed_workers={OBSERVED_WORKERS})."
                ),
            })
            shards_doc[shard] = {
                "selection_sha256": selection_sha256,
                "timing_inputs_sha256": binding,
                "main_mutants": main_mutants,
                "main_work_seconds": main_work_seconds,
                "parallelism": OBSERVED_WORKERS,
                "setup_seconds": setup_seconds,
                "isolated_seconds": isolated_seconds,
                "estimated_seconds": estimated_seconds,
                "basis": (
                    f"Hosted perTest measurement run {entry['run_id']} on {source_commit[:12]} "
                    f"({elapsed:.1f}s wall, observed_workers={OBSERVED_WORKERS})."
                ),
            }
            timing_evidence[shard] = {
                "kind": "measured",
                "source_commit": source_commit,
                "artifact_sha256": entry["artifact_sha256"],
                "timing_inputs_sha256": binding,
                "observed_workers": OBSERVED_WORKERS,
                "observed_seconds": round(elapsed, 3),
                "method": (
                    f"Hosted verifier-c5-coverage-trial.yml run {entry['run_id']} "
                    f"local-shard measurement on ubuntu-24.04"
                ),
            }
        targets_doc[target] = {
            "source_sha256": head_targets[target],
            "evidence": evidence_list,
            "shards": shards_doc,
        }

    timing_inputs = {k: v for k, v in sorted(contexts.items()) if k in used_bindings}
    return {
        "schema_version": 2,
        "budget_seconds": BUDGET_SECONDS,
        "shared_inputs": dict(sorted(head_shared.items())),
        "targets": targets_doc,
        "timing_inputs": timing_inputs,
        "timing_evidence": dict(sorted(timing_evidence.items())),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--head", default="HEAD")
    parser.add_argument("--run1", type=Path, required=True)
    parser.add_argument("--run2", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    document = build_qualification(args.head, args.run1, args.run2)
    rendered = json.dumps(document, indent=2, sort_keys=True) + "\n"
    if args.output is not None:
        args.output.write_text(rendered, encoding="utf-8")
    else:
        sys.stdout.write(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
