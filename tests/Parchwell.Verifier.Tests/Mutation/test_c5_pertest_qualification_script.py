import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
import zipfile


SCRIPT_PATH = Path(__file__).resolve().parent / "layout" / "914_c5_pertest_qualification.py"
SPEC = importlib.util.spec_from_file_location("qual_914", SCRIPT_PATH)
QUAL = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(QUAL)


def build_artifact_zip(
    zip_path: Path,
    *,
    shard: str = "a01",
    commit: str = "1b3dd169d8de86462c847782993cd7c923e17636",
    elapsed_seconds: float = 120.5,
    report_payload: dict | None = None,
    tamper_config: bool = False,
) -> str:
    config_bytes = b'{"stryker-config":{}}'
    projection_bytes = b'{"projection":1}'
    log_bytes = b'ok\n'
    report_bytes = json.dumps(
        report_payload
        or {"files": {"VerifyRun/A01/A01EvidenceRecorder.cs": {"mutants": [{"status": "Killed"}]}}}
    ).encode("utf-8")

    summary = {"shard": shard, "suite": "fast", "launcher_exit_code": 0, "mutant_testing_seconds": 10.0}
    receipt = {
        "shard": shard,
        "commit": commit,
        "elapsed_seconds": elapsed_seconds,
        "isolation_error": None,
        "config_sha256_before": hashlib.sha256(config_bytes).hexdigest(),
        "config_sha256_after": hashlib.sha256(config_bytes).hexdigest(),
        "projection_manifest_sha256": hashlib.sha256(projection_bytes).hexdigest(),
        "command_log_sha256": hashlib.sha256(log_bytes).hexdigest(),
        "report_sha256": hashlib.sha256(report_bytes).hexdigest(),
        "isolated": [],
    }
    with zipfile.ZipFile(zip_path, "w") as archive:
        archive.writestr("meta/trial-summary.json", json.dumps(summary))
        archive.writestr("shard/local-shard-receipt.json", json.dumps(receipt))
        archive.writestr("shard/shard-config.json", b"tampered" if tamper_config else config_bytes)
        archive.writestr("shard/projection.json", projection_bytes)
        archive.writestr("shard/command.log", log_bytes)
        archive.writestr("shard/stryker/reports/mutation-report.json", report_bytes)
    return hashlib.sha256(zip_path.read_bytes()).hexdigest()


def write_extracted_folder(folder: Path, *, elapsed_seconds: float = 999.0) -> None:
    (folder / "meta").mkdir(parents=True, exist_ok=True)
    (folder / "shard/stryker/reports").mkdir(parents=True, exist_ok=True)
    config_bytes = b'{"stryker-config":{}}'
    projection_bytes = b'{"projection":1}'
    log_bytes = b'ok\n'
    report_bytes = b'{"files":{}}'
    (folder / "meta/trial-summary.json").write_text(
        json.dumps({"shard": "a01", "suite": "fast", "launcher_exit_code": 0}),
        encoding="utf-8",
    )
    (folder / "shard/local-shard-receipt.json").write_text(
        json.dumps({
            "shard": "a01",
            "commit": "1b3dd169d8de86462c847782993cd7c923e17636",
            "elapsed_seconds": elapsed_seconds,
            "isolation_error": None,
            "config_sha256_before": hashlib.sha256(config_bytes).hexdigest(),
            "config_sha256_after": hashlib.sha256(config_bytes).hexdigest(),
            "projection_manifest_sha256": hashlib.sha256(projection_bytes).hexdigest(),
            "command_log_sha256": hashlib.sha256(log_bytes).hexdigest(),
            "report_sha256": hashlib.sha256(report_bytes).hexdigest(),
            "isolated": [],
        }),
        encoding="utf-8",
    )
    (folder / "shard/shard-config.json").write_bytes(config_bytes)
    (folder / "shard/projection.json").write_bytes(projection_bytes)
    (folder / "shard/command.log").write_bytes(log_bytes)
    (folder / "shard/stryker/reports/mutation-report.json").write_bytes(report_bytes)


class QualificationArchiveVerificationTests(unittest.TestCase):
    def test_missing_zip_is_rejected_even_when_extracted_folder_exists(self):
        name = "c5-pertest-measure-49737864170-1-a01"
        with tempfile.TemporaryDirectory() as tmp:
            run_dir = Path(tmp)
            write_extracted_folder(run_dir / name)
            (run_dir / "artifacts-index.json").write_text(
                json.dumps([{"id": 1, "name": name, "digest": "sha256:" + ("a" * 64)}]),
                encoding="utf-8",
            )
            with self.assertRaises(FileNotFoundError):
                QUAL.load_artifacts(run_dir, 49737864170, "1b3dd169d8de86462c847782993cd7c923e17636")

    def test_zip_digest_mismatch_is_rejected(self):
        name = "c5-pertest-measure-49737864170-1-a01"
        with tempfile.TemporaryDirectory() as tmp:
            run_dir = Path(tmp)
            build_artifact_zip(run_dir / f"{name}.zip")
            (run_dir / "artifacts-index.json").write_text(
                json.dumps([{"id": 1, "name": name, "digest": "sha256:" + ("0" * 64)}]),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "sha256 mismatch"):
                QUAL.load_artifacts(run_dir, 49737864170, "1b3dd169d8de86462c847782993cd7c923e17636")

    def test_verified_zip_takes_precedence_over_tampered_extracted_folder(self):
        name = "c5-pertest-measure-49737864170-1-a01"
        with tempfile.TemporaryDirectory() as tmp:
            run_dir = Path(tmp)
            digest = build_artifact_zip(run_dir / f"{name}.zip", elapsed_seconds=123.4)
            write_extracted_folder(run_dir / name, elapsed_seconds=9999.0)
            (run_dir / "artifacts-index.json").write_text(
                json.dumps([{"id": 1, "name": name, "digest": "sha256:" + digest}]),
                encoding="utf-8",
            )
            entries = QUAL.load_artifacts(run_dir, 49737864170, "1b3dd169d8de86462c847782993cd7c923e17636")
            self.assertEqual(entries["a01"]["receipt"]["elapsed_seconds"], 123.4)
            self.assertEqual(
                QUAL.count_main_tested(entries["a01"]["report_bytes"], "VerifyRun/A01/A01EvidenceRecorder.cs"),
                1,
            )

    def test_member_digest_mismatch_inside_zip_is_rejected(self):
        name = "c5-pertest-measure-49737864170-1-a01"
        with tempfile.TemporaryDirectory() as tmp:
            run_dir = Path(tmp)
            digest = build_artifact_zip(run_dir / f"{name}.zip", tamper_config=True)
            (run_dir / "artifacts-index.json").write_text(
                json.dumps([{"id": 1, "name": name, "digest": "sha256:" + digest}]),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "config_before"):
                QUAL.load_artifacts(run_dir, 49737864170, "1b3dd169d8de86462c847782993cd7c923e17636")


if __name__ == "__main__":
    unittest.main()
