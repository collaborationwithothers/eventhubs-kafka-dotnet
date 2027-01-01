"""Unit and onboarding tests for charts/parchwell/scenario-registry.json and registry-driven phase commands."""

import copy
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

REPO = Path(__file__).resolve().parents[4]


def _load(name, relative):
    spec = importlib.util.spec_from_file_location(name, REPO / relative)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


registry = _load("test_reg_registry", "infra/scripts/phase/registry.py")
phase = _load("test_reg_phase", "infra/scripts/phase/phase.py")
rehearsal = _load("test_reg_rehearsal", "infra/scripts/phase/rehearsal.py")
archive = _load("test_reg_archive", "infra/scripts/phase/archive.py")
probe_v2 = _load("test_reg_probe_v2", "infra/scripts/phase/probe_v2.py")


def _write_registry(root, data):
    target = Path(root) / registry.REGISTRY_RELATIVE_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def _make_scratch_repo(directory, data=None):
    root = Path(directory)
    if data is None:
        data = registry.load_registry(REPO)
    _write_registry(root, data)
    for scenario_dir in (REPO / "scenarios").iterdir():
        if scenario_dir.is_dir() and (scenario_dir / "scenario.yaml").is_file():
            dst = root / "scenarios" / scenario_dir.name
            dst.mkdir(parents=True, exist_ok=True)
            shutil.copy2(scenario_dir / "scenario.yaml", dst / "scenario.yaml")
    phase_dir = root / "infra/scripts/phase"
    phase_dir.mkdir(parents=True, exist_ok=True)
    for entry in data["smokes"].values():
        src = REPO / "infra/scripts/phase" / entry["module"]
        if src.is_file():
            shutil.copy2(src, phase_dir / entry["module"])
    return root


class RegistryValidationTests(unittest.TestCase):
    def test_committed_registry_passes(self):
        proc = subprocess.run(
            [sys.executable, "-I", str(REPO / "infra/scripts/phase/registry.py"), "validate"],
            capture_output=True,
            text=True,
            timeout=30,
        )
        self.assertEqual(0, proc.returncode, proc.stderr)
        self.assertEqual("scenario-registry: pass (37 scenarios, 5 batches, 7 smokes)\n", proc.stdout)

    def test_each_enforced_check_rejects_invalid_registry(self):
        base = registry.load_registry(REPO)

        def duplicate_key(root, _data):
            target = root / registry.REGISTRY_RELATIVE_PATH
            target.write_text('{"schema_version": 1, "schema_version": 1, "scenarios": {}, "batches": {}, "smokes": {}}\n', encoding="utf-8")

        def missing_file(root, _data):
            (root / registry.REGISTRY_RELATIVE_PATH).unlink()

        def malformed_json(root, _data):
            (root / registry.REGISTRY_RELATIVE_PATH).write_text("{broken json\n", encoding="utf-8")

        def wrong_schema_version(_root, data):
            data["schema_version"] = 2
            return data

        def extra_top_key(_root, data):
            data["extra"] = {}
            return data

        def bad_scenario_id(_root, data):
            data["scenarios"]["c01"] = copy.deepcopy(data["scenarios"]["C01"])
            return data

        def consumer_mismatch(_root, data):
            data["scenarios"]["C01"]["consumer"] = False
            return data

        def missing_probe_phase(_root, data):
            data["scenarios"]["A01"]["workflow"]["probe_phase"] = "C3"
            return data

        def probe_phase_absent_in_phases(_root, data):
            data["scenarios"]["C01"]["workflow"]["probe_phase"] = "probe"
            return data

        def batch_item_orphan(_root, data):
            data["batches"]["probe-batch"]["items"].append("A01")
            return data

        def duplicate_smoke_command(_root, data):
            data["smokes"]["c06-static-smoke"]["commands"]["prepare"] = "prepare-c18-stop-smoke"
            return data

        def missing_smoke_module(root, data):
            (root / "infra/scripts/phase" / data["smokes"]["c18-stop-smoke"]["module"]).unlink()
            return data

        def missing_scenario_yaml(root, data):
            (root / "scenarios/C01/scenario.yaml").unlink()
            return data

        def legacy_log_format_outside_h02(_root, data):
            data["scenarios"]["C01"]["workflow"]["infra_flags"]["eventhubs_legacy_log_format_enabled"] = True
            return data

        def artifact_subpath_traversal(_root, data):
            data["smokes"]["c18-stop-smoke"]["artifact_subpath"] = "../escape"
            return data

        def bool_schema_version(_root, data):
            data["schema_version"] = True
            return data

        def empty_scenarios(_root, data):
            data["scenarios"] = {}
            return data

        def empty_batches(_root, data):
            data["batches"] = {}
            return data

        def empty_smokes(_root, data):
            data["smokes"] = {}
            return data

        def missing_dispatch_mode_a01(_root, data):
            del data["scenarios"]["A01"]["dispatch_mode"]
            return data

        def missing_dispatch_mode_b01(_root, data):
            del data["scenarios"]["B01"]["dispatch_mode"]
            return data

        def non_object_scenario(_root, data):
            data["scenarios"]["A01"] = []
            return data

        def unhashable_probe_phase(_root, data):
            data["scenarios"]["A01"]["workflow"]["probe_phase"] = ["probe"]
            return data

        def unhashable_dispatch_mode(_root, data):
            data["scenarios"]["A01"]["dispatch_mode"] = {"mode": "standard"}
            return data

        def unhashable_selection_mode(_root, data):
            data["batches"]["probe-batch"]["selection_mode"] = ["ordered_subset"]
            return data

        def unhashable_full_c3_phase(_root, data):
            data["scenarios"]["A01"]["workflow"]["full_c3_phase"] = ["C3"]
            return data

        def unhashable_final_mode(_root, data):
            data["scenarios"]["A01"]["workflow"]["final_workload_mode"] = {"mode": "allow-c3"}
            return data

        def unhashable_chart_kind(_root, data):
            data["scenarios"]["A01"]["chart_kind"] = ["standard"]
            return data

        def unhashable_config_id(_root, data):
            data["scenarios"]["A01"]["phases"]["C0"] = ["C0"]
            return data

        def unhashable_smoke_phase(_root, data):
            data["smokes"]["c18-stop-smoke"]["phase"] = ["C0"]
            return data

        def unhashable_smoke_configuration(_root, data):
            data["smokes"]["c18-stop-smoke"]["configuration"] = ["C0"]
            return data

        def leftover_prefix_when_disabled(_root, data):
            data["scenarios"]["A01"]["workflow"]["leftover_policy_run_prefix"] = "unexpected"
            return data

        def leftover_prefix_missing_when_enabled(_root, data):
            data["scenarios"]["K03-producer"]["workflow"]["leftover_policy_run_prefix"] = None
            return data

        def run_id_prefix_when_no_cleanup(_root, data):
            data["smokes"]["c18-stop-smoke"]["run_id_prefix"] = "unexpected"
            return data

        def run_id_prefix_missing_with_cleanup(_root, data):
            data["smokes"]["k03-producer-smoke"]["run_id_prefix"] = None
            return data

        def batch_rehearsal_true(_root, data):
            data["scenarios"]["B01"]["rehearsal"] = True
            return data

        def batch_nonempty_phases(_root, data):
            data["scenarios"]["B01"]["phases"] = {"C0": "C0"}
            return data

        def reverse_orphan_batch_item(_root, data):
            data["scenarios"]["Z98"] = copy.deepcopy(data["scenarios"]["B01"])
            return data

        def rehearsal_scenario_not_gated(_root, data):
            data["smokes"]["c18-stop-smoke"]["rehearsal_scenario"] = "A01"
            return data

        cases = [
            ("duplicate_key", duplicate_key),
            ("missing_file", missing_file),
            ("malformed_json", malformed_json),
            ("wrong_schema_version", wrong_schema_version),
            ("bool_schema_version", bool_schema_version),
            ("extra_top_key", extra_top_key),
            ("empty_scenarios", empty_scenarios),
            ("empty_batches", empty_batches),
            ("empty_smokes", empty_smokes),
            ("bad_scenario_id", bad_scenario_id),
            ("missing_dispatch_mode_a01", missing_dispatch_mode_a01),
            ("missing_dispatch_mode_b01", missing_dispatch_mode_b01),
            ("non_object_scenario", non_object_scenario),
            ("unhashable_probe_phase", unhashable_probe_phase),
            ("unhashable_full_c3_phase", unhashable_full_c3_phase),
            ("unhashable_final_mode", unhashable_final_mode),
            ("unhashable_dispatch_mode", unhashable_dispatch_mode),
            ("unhashable_chart_kind", unhashable_chart_kind),
            ("unhashable_config_id", unhashable_config_id),
            ("unhashable_selection_mode", unhashable_selection_mode),
            ("unhashable_smoke_phase", unhashable_smoke_phase),
            ("unhashable_smoke_configuration", unhashable_smoke_configuration),
            ("consumer_mismatch", consumer_mismatch),
            ("missing_probe_phase", missing_probe_phase),
            ("probe_phase_absent_in_phases", probe_phase_absent_in_phases),
            ("leftover_prefix_when_disabled", leftover_prefix_when_disabled),
            ("leftover_prefix_missing_when_enabled", leftover_prefix_missing_when_enabled),
            ("batch_rehearsal_true", batch_rehearsal_true),
            ("batch_nonempty_phases", batch_nonempty_phases),
            ("batch_item_orphan", batch_item_orphan),
            ("reverse_orphan_batch_item", reverse_orphan_batch_item),
            ("duplicate_smoke_command", duplicate_smoke_command),
            ("missing_smoke_module", missing_smoke_module),
            ("run_id_prefix_when_no_cleanup", run_id_prefix_when_no_cleanup),
            ("run_id_prefix_missing_with_cleanup", run_id_prefix_missing_with_cleanup),
            ("rehearsal_scenario_not_gated", rehearsal_scenario_not_gated),
            ("missing_scenario_yaml", missing_scenario_yaml),
            ("legacy_log_format_outside_h02", legacy_log_format_outside_h02),
            ("artifact_subpath_traversal", artifact_subpath_traversal),
        ]
        for label, mutate in cases:
            with self.subTest(case=label), tempfile.TemporaryDirectory() as tmp:
                data = copy.deepcopy(base)
                root = _make_scratch_repo(tmp, data)
                updated = mutate(root, data)
                if updated is not None:
                    _write_registry(root, updated)
                with self.assertRaises(registry.RegistryError):
                    registry.validate_registry(root)
                proc = subprocess.run(
                    [sys.executable, "-I", str(REPO / "infra/scripts/phase/registry.py"), "validate", "--repo", str(root)],
                    capture_output=True,
                    text=True,
                    timeout=30,
                )
                self.assertEqual(1, proc.returncode, (label, proc.stdout, proc.stderr))
                self.assertTrue(proc.stderr.startswith("scenario-registry: error:"), proc.stderr)

    def test_only_d03_may_have_no_definition(self):
        for scenario_id, valid in (("D03", True), ("D01", False), ("A05", False), (None, True)):
            with self.subTest(scenario_id=scenario_id), tempfile.TemporaryDirectory() as tmp:
                root = _make_scratch_repo(tmp)
                if scenario_id is not None:
                    directory = root / "scenarios" / scenario_id
                    shutil.rmtree(directory, ignore_errors=True)
                    directory.mkdir(parents=True)
                    (directory / "expected.yaml").write_text("synthetic\n")
                else:
                    self.assertFalse((root / "scenarios/D03").exists())
                if valid:
                    registry.validate_registry(root)
                else:
                    with self.assertRaisesRegex(registry.RegistryError, f"missing scenarios/{scenario_id}/scenario.yaml"):
                        registry.validate_registry(root)
        with self.subTest("D03 with neither file"), tempfile.TemporaryDirectory() as tmp:
            root = _make_scratch_repo(tmp)
            (root / "scenarios/D03").mkdir(parents=True)
            with self.assertRaisesRegex(registry.RegistryError, "missing scenarios/D03/scenario.yaml"):
                registry.validate_registry(root)


class RegistryLoaderParityTests(unittest.TestCase):
    def test_derived_sets_preserve_exact_order_and_membership(self):
        expected_consumers = ("C01", "C02", "C03", "C04", "C06", "C07", "C10", "C14", "C18", "K02", "K03", "K04", "C09", "H02")
        self.assertEqual(expected_consumers, phase.CONSUMER_SCENARIOS)
        self.assertEqual(expected_consumers, archive.CONSUMER_SCENARIOS)
        self.assertEqual(("K03-producer", "K04", "K03-heap-limit", "C09", "H02"), phase.REHEARSAL_GATED[-5:])
        self.assertEqual(("K03-producer", "K04", "K03-heap-limit", "C09", "H02"), rehearsal.SUPPORTED[-5:])
        self.assertEqual(("K03-producer", "K03-heap-limit"), archive.PRODUCER_SCENARIOS)
        self.assertEqual(("K03-producer", "K03-heap-limit"), rehearsal.PRODUCER_SCENARIOS)
        self.assertEqual(("B01", "B03", "B05", "C08", "C12", "F04"), phase.SINGLE_ACTION_ITEMS)
        self.assertEqual(("A02", "A03", "A04"), phase.IDLE_ITEMS)
        self.assertEqual(("B06", "B07"), phase.LEDGER_ITEMS)
        self.assertEqual(("probe-batch-2", "probe-batch-3"), phase.V2_BATCHES)
        self.assertEqual(("A05", "A06", "A05,A06", "D01", "D03", "D01,D03"), probe_v2.BATCH_3_SELECTIONS)
        self.assertEqual(("A05", "A06", "A05,A06", "D01", "D03", "D01,D03"), archive.BATCH_3_SELECTIONS)
        self.assertEqual(19, len(phase.SCENARIOS))


class ResolveDispatchTests(unittest.TestCase):
    def _run(self, env_vars, patch_batch3=False):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out"
            out.touch()
            env = dict(os.environ)
            for key in (
                "PARCHWELL_SCENARIO",
                "PARCHWELL_RUN_KIND",
                "PARCHWELL_BATCH_ITEMS",
                "PARCHWELL_CAPTURE_AUTHENTICATION_METADATA",
                "PARCHWELL_TEST_HANDLER_REFRESH_PATH",
                "PARCHWELL_TEST_NATIVE_AUTHENTICATION",
                "PARCHWELL_REPOSITORY",
            ):
                env.pop(key, None)
            env.update(env_vars)
            with mock.patch.dict(os.environ, env, clear=True):
                if patch_batch3:
                    patched = copy.deepcopy(phase.probe_v2_module().BATCHES)
                    patched["probe-batch-3"] = {
                        "A05": {"C0": "synthetic"},
                        "A06": {"C0": "synthetic"},
                        "D01": {"C0": "synthetic"},
                        "D03": {"C0": "synthetic"},
                    }
                    with mock.patch.object(phase.probe_v2_module(), "BATCHES", patched):
                        code = phase.main(["resolve-dispatch", "--github-output", str(out)])
                else:
                    code = phase.main(["resolve-dispatch", "--github-output", str(out)])
            return code, out.read_text(encoding="utf-8")

    def test_standard_scenarios_resolve_exact_outputs(self):
        cases = {
            "A01": {
                "run_full_c0": "true", "probe_phase": "probe", "full_c3_phase": "C3",
                "probe_artifact_prefix": "a01-probe", "full_c0_artifact_prefix": "a01-C0", "full_c3_artifact_prefix": "a01-C3",
                "tf_var_k03_producer_topic_enabled": "false", "legacy_log_format": "false",
                "cleanup_leftover_credentials": "false", "cleanup_leftover_policies": "false",
                "cleanup_disable_dns_logging": "false", "leftover_policy_run_prefix": "",
            },
            "B04": {
                "run_full_c0": "false", "probe_phase": "C0", "full_c3_phase": "C1",
                "probe_artifact_prefix": "b04-C0", "full_c0_artifact_prefix": "", "full_c3_artifact_prefix": "b04-C1",
                "tf_var_k03_producer_topic_enabled": "false", "legacy_log_format": "false",
                "cleanup_leftover_credentials": "false", "cleanup_leftover_policies": "false",
                "cleanup_disable_dns_logging": "false", "leftover_policy_run_prefix": "",
            },
            "B10": {
                "run_full_c0": "false", "probe_phase": "C0", "full_c3_phase": "C1",
                "probe_artifact_prefix": "b10-C0", "full_c0_artifact_prefix": "", "full_c3_artifact_prefix": "b10-C1",
                "tf_var_k03_producer_topic_enabled": "false", "legacy_log_format": "false",
                "cleanup_leftover_credentials": "false", "cleanup_leftover_policies": "false",
                "cleanup_disable_dns_logging": "false", "leftover_policy_run_prefix": "",
            },
            "C01": {
                "run_full_c0": "false", "probe_phase": "C0", "full_c3_phase": "C1",
                "probe_artifact_prefix": "c01-C0", "full_c0_artifact_prefix": "", "full_c3_artifact_prefix": "c01-C1",
                "tf_var_k03_producer_topic_enabled": "false", "legacy_log_format": "false",
                "cleanup_leftover_credentials": "false", "cleanup_leftover_policies": "false",
                "cleanup_disable_dns_logging": "false", "leftover_policy_run_prefix": "",
            },
            "C09": {
                "run_full_c0": "false", "probe_phase": "C0", "full_c3_phase": "C1",
                "probe_artifact_prefix": "c09-C0", "full_c0_artifact_prefix": "", "full_c3_artifact_prefix": "c09-C1",
                "tf_var_k03_producer_topic_enabled": "false", "legacy_log_format": "false",
                "cleanup_leftover_credentials": "false", "cleanup_leftover_policies": "false",
                "cleanup_disable_dns_logging": "false", "leftover_policy_run_prefix": "",
            },
            "K04": {
                "run_full_c0": "false", "probe_phase": "C0", "full_c3_phase": "C1",
                "probe_artifact_prefix": "k04-C0", "full_c0_artifact_prefix": "", "full_c3_artifact_prefix": "k04-C1",
                "tf_var_k03_producer_topic_enabled": "false", "legacy_log_format": "false",
                "cleanup_leftover_credentials": "true", "cleanup_leftover_policies": "false",
                "cleanup_disable_dns_logging": "true", "leftover_policy_run_prefix": "",
            },
            "K03-producer": {
                "run_full_c0": "false", "probe_phase": "C0", "full_c3_phase": "C1",
                "probe_artifact_prefix": "k03-producer-C0", "full_c0_artifact_prefix": "", "full_c3_artifact_prefix": "k03-producer-C1",
                "tf_var_k03_producer_topic_enabled": "true", "legacy_log_format": "false",
                "cleanup_leftover_credentials": "true", "cleanup_leftover_policies": "true",
                "cleanup_disable_dns_logging": "false", "leftover_policy_run_prefix": "k03-producer",
            },
            "K03-heap-limit": {
                "run_full_c0": "false", "probe_phase": "C0", "full_c3_phase": "C1",
                "probe_artifact_prefix": "k03-heap-limit-C0", "full_c0_artifact_prefix": "", "full_c3_artifact_prefix": "k03-heap-limit-C1",
                "tf_var_k03_producer_topic_enabled": "true", "legacy_log_format": "false",
                "cleanup_leftover_credentials": "true", "cleanup_leftover_policies": "true",
                "cleanup_disable_dns_logging": "false", "leftover_policy_run_prefix": "k03-heap-limit",
            },
            "H02": {
                "run_full_c0": "false", "probe_phase": "C0", "full_c3_phase": "C3",
                "probe_artifact_prefix": "h02-C0", "full_c0_artifact_prefix": "", "full_c3_artifact_prefix": "",
                "tf_var_k03_producer_topic_enabled": "false", "legacy_log_format": "true",
                "cleanup_leftover_credentials": "false", "cleanup_leftover_policies": "false",
                "cleanup_disable_dns_logging": "false", "leftover_policy_run_prefix": "",
            },
        }
        for scenario_id, expected_subset in cases.items():
            with self.subTest(scenario=scenario_id):
                code, text = self._run({"PARCHWELL_SCENARIO": scenario_id})
                self.assertEqual(0, code)
                parsed = dict(line.split("=", 1) for line in text.splitlines())
                self.assertEqual(20, len(parsed))
                expected = {
                    "scenario": scenario_id,
                    "is_batch": "false",
                    "run_probe": "true",
                    "run_full_c3": "true",
                    "run_batch": "false",
                    "run_batch_stop": "false",
                    "batch_artifact_prefix": "",
                    "use_probe_v2_effective_scope": "false",
                    **expected_subset,
                }
                self.assertEqual(expected, parsed)

    def test_batches_and_auth_controls_resolve_exact_outputs(self):
        cases = [
            ({"PARCHWELL_SCENARIO": "probe-batch", "PARCHWELL_RUN_KIND": "smoke"}, "probe-batch", "false", False),
            ({"PARCHWELL_SCENARIO": "probe-batch", "PARCHWELL_RUN_KIND": "batch"}, "probe-batch", "false", False),
            ({"PARCHWELL_SCENARIO": "probe-batch-2", "PARCHWELL_RUN_KIND": "smoke"}, "probe-batch", "true", False),
            ({"PARCHWELL_SCENARIO": "probe-batch-2", "PARCHWELL_RUN_KIND": "batch"}, "probe-batch", "false", False),
            ({"PARCHWELL_SCENARIO": "probe-batch-2", "PARCHWELL_RUN_KIND": "smoke", "PARCHWELL_BATCH_ITEMS": "authentication-controls",
              "PARCHWELL_CAPTURE_AUTHENTICATION_METADATA": "true"}, "probe-batch", "true", False),
            ({"PARCHWELL_SCENARIO": "probe-batch-2", "PARCHWELL_RUN_KIND": "smoke", "PARCHWELL_BATCH_ITEMS": "authentication-controls",
              "PARCHWELL_CAPTURE_AUTHENTICATION_METADATA": "true", "PARCHWELL_TEST_HANDLER_REFRESH_PATH": "true"}, "probe-batch", "true", False),
            ({"PARCHWELL_SCENARIO": "probe-batch-2", "PARCHWELL_RUN_KIND": "smoke", "PARCHWELL_BATCH_ITEMS": "authentication-controls",
              "PARCHWELL_CAPTURE_AUTHENTICATION_METADATA": "true", "PARCHWELL_TEST_NATIVE_AUTHENTICATION": "true"}, "probe-batch", "true", False),
            ({"PARCHWELL_SCENARIO": "idle-observation", "PARCHWELL_RUN_KIND": "smoke"}, "idle-observation", "false", False),
            ({"PARCHWELL_SCENARIO": "idle-observation", "PARCHWELL_RUN_KIND": "batch", "PARCHWELL_BATCH_ITEMS": "A02,A04"}, "idle-observation", "false", False),
            ({"PARCHWELL_SCENARIO": "ledger-batch", "PARCHWELL_RUN_KIND": "smoke"}, "ledger-batch", "false", False),
            ({"PARCHWELL_SCENARIO": "ledger-batch", "PARCHWELL_RUN_KIND": "batch"}, "ledger-batch", "false", False),
            ({"PARCHWELL_SCENARIO": "probe-batch-3", "PARCHWELL_RUN_KIND": "smoke", "PARCHWELL_BATCH_ITEMS": "A05,A06"}, "probe-batch", "false", True),
        ]
        for env_vars, prefix, scope, patch_b3 in cases:
            with self.subTest(env=env_vars):
                code, text = self._run(env_vars, patch_batch3=patch_b3)
                self.assertEqual(0, code)
                parsed = dict(line.split("=", 1) for line in text.splitlines())
                self.assertEqual(20, len(parsed))
                self.assertEqual(env_vars["PARCHWELL_SCENARIO"], parsed["scenario"])
                self.assertEqual("true", parsed["is_batch"])
                self.assertEqual("true", parsed["run_batch"])
                self.assertEqual("true", parsed["run_batch_stop"])
                self.assertEqual("false", parsed["run_probe"])
                self.assertEqual("false", parsed["run_full_c0"])
                self.assertEqual("false", parsed["run_full_c3"])
                self.assertEqual(prefix, parsed["batch_artifact_prefix"])
                self.assertEqual(scope, parsed["use_probe_v2_effective_scope"])

    def test_invalid_inputs_fail_closed_without_writing_output(self):
        cases = [
            {"PARCHWELL_SCENARIO": ""},
            {"PARCHWELL_SCENARIO": "UNKNOWN"},
            {"PARCHWELL_SCENARIO": "probe-batch-3", "PARCHWELL_RUN_KIND": "batch", "PARCHWELL_BATCH_ITEMS": "A05,D01"},
            {"PARCHWELL_SCENARIO": "probe-batch", "PARCHWELL_RUN_KIND": "invalid"},
            {"PARCHWELL_SCENARIO": "probe-batch", "PARCHWELL_BATCH_ITEMS": "Z99"},
            {"PARCHWELL_SCENARIO": "probe-batch-2", "PARCHWELL_CAPTURE_AUTHENTICATION_METADATA": "maybe"},
            {"PARCHWELL_SCENARIO": "probe-batch", "PARCHWELL_TEST_HANDLER_REFRESH_PATH": "true"},
            {"PARCHWELL_SCENARIO": "probe-batch-2", "PARCHWELL_RUN_KIND": "smoke", "PARCHWELL_BATCH_ITEMS": "authentication-controls",
             "PARCHWELL_CAPTURE_AUTHENTICATION_METADATA": "true", "PARCHWELL_TEST_HANDLER_REFRESH_PATH": "true",
             "PARCHWELL_TEST_NATIVE_AUTHENTICATION": "true"},
            {"PARCHWELL_SCENARIO": "A01", "PARCHWELL_CAPTURE_AUTHENTICATION_METADATA": "true"},
            {"PARCHWELL_SCENARIO": "A01", "PARCHWELL_TEST_HANDLER_REFRESH_PATH": "true"},
            {"PARCHWELL_SCENARIO": "A01", "PARCHWELL_TEST_NATIVE_AUTHENTICATION": "true"},
        ]
        for env_vars in cases:
            with self.subTest(env=env_vars):
                code, text = self._run(env_vars)
                self.assertEqual(2, code, env_vars)
                self.assertEqual("", text)
        # D01 is admitted for both run kinds since issue 1104.
        for kind in ("smoke", "batch"):
            code, text = self._run({"PARCHWELL_SCENARIO": "probe-batch-3", "PARCHWELL_RUN_KIND": kind,
                                    "PARCHWELL_BATCH_ITEMS": "D01"})
            self.assertEqual(0, code)
            self.assertIn("run_batch=true\n", text)


class AllowFinalTests(unittest.TestCase):
    def _run(self, env_vars):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out"
            out.touch()
            env = dict(os.environ, GITHUB_OUTPUT=str(out))
            env.pop("PARCHWELL_REPOSITORY", None)
            env.update(env_vars)
            with mock.patch.dict(os.environ, env, clear=True):
                code = phase.main(["allow-final"])
            return code, out.read_text(encoding="utf-8")

    def test_allow_final_modes(self):
        code, text = self._run({"PARCHWELL_SCENARIO": "A01", "PROBE_RESULT": "success", "FULL_ALLOWED": "true", "FULL_C0_RESULT": "success"})
        self.assertEqual((0, "workload=true\n"), (code, text))
        code, text = self._run({"PARCHWELL_SCENARIO": "A01", "PROBE_RESULT": "success", "FULL_ALLOWED": "false", "FULL_C0_RESULT": "success"})
        self.assertEqual((0, "workload=false\n"), (code, text))
        digest = "sha256:" + "a" * 64
        code, text = self._run({"PARCHWELL_SCENARIO": "C09", "LOADGEN_DIGEST": digest, "VERIFIER_DIGEST": digest, "ENRICHMENT_DIGEST": digest})
        self.assertEqual((0, "workload=true\n"), (code, text))
        code, text = self._run({"PARCHWELL_SCENARIO": "C09", "LOADGEN_DIGEST": digest, "VERIFIER_DIGEST": digest})
        self.assertEqual((0, "workload=false\n"), (code, text))
        code, text = self._run({"PARCHWELL_SCENARIO": "H02"})
        self.assertEqual((0, "workload=false\n"), (code, text))
        for bad in ("UNKNOWN", "probe-batch"):
            code, text = self._run({"PARCHWELL_SCENARIO": bad})
            self.assertEqual((2, ""), (code, text))


class ResolveSmokeTests(unittest.TestCase):
    def _run(self, target, confirm):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out"
            out.touch()
            env = {"PATH": os.environ["PATH"]}
            if target is not None:
                env["PARCHWELL_SMOKE_TARGET"] = target
            if confirm is not None:
                env["PARCHWELL_CONFIRM_SMOKE"] = confirm
            with mock.patch.dict(os.environ, env, clear=True):
                code = phase.main(["resolve-smoke", "--github-output", str(out)])
            return code, out.read_text(encoding="utf-8")

    def test_smoke_targets_and_rejections(self):
        no_rehearsal_required = "guard checkout tools prepare azure_session"
        rehearsal_required = "guard checkout rehearsal tools prepare azure_session"
        workload_no_cleanup = (
            "images cluster_init start cluster_plan cluster_apply ephemeral_init ephemeral_plan ephemeral_apply "
            "dns credentials namespace smoke_run collect upload_smoke delete_workload destroy"
        )
        workload_with_cleanup = (
            "images cluster_init start cluster_plan cluster_apply ephemeral_init ephemeral_plan ephemeral_apply "
            "dns credentials namespace smoke_run collect upload_smoke delete_policies delete_workload destroy"
        )
        stop_no_cleanup = "guard checkout stop_prepare azure_session stop"
        stop_with_cleanup = "guard checkout stop_prepare azure_session tools credentials delete_policies stop"
        expected_targets = {
            "c18-stop-smoke": {
                "target": "c18-stop-smoke", "scenario": "C03", "rehearsal_scenario": "", "phase": "C0",
                "configuration": "C0", "purpose": "c18_stop_smoke", "prepare_cmd": "prepare-c18-stop-smoke",
                "run_cmd": "run-c18-stop-smoke", "collect_cmd": "collect-c18-stop-smoke", "cleanup_cmd": "",
                "has_cleanup": "false", "run_id_prefix": "", "artifact_subpath": "c18-stop-smoke",
                "artifact_prefix": "c18-stop-smoke", "tf_var_k03_producer_topic_enabled": "false",
                "smoke_required_steps": no_rehearsal_required, "smoke_workload_steps": workload_no_cleanup,
                "stop_required_steps": stop_no_cleanup,
            },
            "c06-static-smoke": {
                "target": "c06-static-smoke", "scenario": "C06", "rehearsal_scenario": "", "phase": "C1",
                "configuration": "C1", "purpose": "c06_static_smoke", "prepare_cmd": "prepare-c06-static-smoke",
                "run_cmd": "run-c06-static-smoke", "collect_cmd": "collect-c06-static-smoke", "cleanup_cmd": "",
                "has_cleanup": "false", "run_id_prefix": "", "artifact_subpath": "c06-static-smoke",
                "artifact_prefix": "c06-static-smoke", "tf_var_k03_producer_topic_enabled": "false",
                "smoke_required_steps": no_rehearsal_required, "smoke_workload_steps": workload_no_cleanup,
                "stop_required_steps": stop_no_cleanup,
            },
            "c14-fencing-smoke": {
                "target": "c14-fencing-smoke", "scenario": "C06", "rehearsal_scenario": "C14", "phase": "C1",
                "configuration": "C1", "purpose": "c14_fencing_smoke", "prepare_cmd": "prepare-c14-fencing-smoke",
                "run_cmd": "run-c14-fencing-smoke", "collect_cmd": "collect-c14-fencing-smoke", "cleanup_cmd": "",
                "has_cleanup": "false", "run_id_prefix": "", "artifact_subpath": "c14-fencing-smoke",
                "artifact_prefix": "c14-fencing-smoke", "tf_var_k03_producer_topic_enabled": "false",
                "smoke_required_steps": rehearsal_required, "smoke_workload_steps": workload_no_cleanup,
                "stop_required_steps": stop_no_cleanup,
            },
            "k02-cpu-smoke": {
                "target": "k02-cpu-smoke", "scenario": "K02", "rehearsal_scenario": "K02", "phase": "C0",
                "configuration": "C0", "purpose": "k02_cpu_smoke", "prepare_cmd": "prepare-k02-cpu-smoke",
                "run_cmd": "run-k02-cpu-smoke", "collect_cmd": "collect-k02-cpu-smoke", "cleanup_cmd": "",
                "has_cleanup": "false", "run_id_prefix": "", "artifact_subpath": "k02-cpu-smoke",
                "artifact_prefix": "k02-cpu-smoke", "tf_var_k03_producer_topic_enabled": "false",
                "smoke_required_steps": rehearsal_required, "smoke_workload_steps": workload_no_cleanup,
                "stop_required_steps": stop_no_cleanup,
            },
            "k03-memory-smoke": {
                "target": "k03-memory-smoke", "scenario": "K03", "rehearsal_scenario": "K03", "phase": "C0",
                "configuration": "C0", "purpose": "k03_memory_smoke", "prepare_cmd": "prepare-k03-memory-smoke",
                "run_cmd": "run-k03-memory-smoke", "collect_cmd": "collect-k03-memory-smoke", "cleanup_cmd": "",
                "has_cleanup": "false", "run_id_prefix": "", "artifact_subpath": "k03-memory-smoke",
                "artifact_prefix": "k03-memory-smoke", "tf_var_k03_producer_topic_enabled": "false",
                "smoke_required_steps": rehearsal_required, "smoke_workload_steps": workload_no_cleanup,
                "stop_required_steps": stop_no_cleanup,
            },
            "k03-producer-smoke": {
                "target": "k03-producer-smoke", "scenario": "K03-producer", "rehearsal_scenario": "K03-producer", "phase": "C0",
                "configuration": "C0", "purpose": "k03_producer_smoke", "prepare_cmd": "prepare-k03-producer-smoke",
                "run_cmd": "run-k03-producer-smoke", "collect_cmd": "collect-k03-producer-smoke", "cleanup_cmd": "cleanup-k03-producer-smoke",
                "has_cleanup": "true", "run_id_prefix": "k03p", "artifact_subpath": "k03-producer-smoke",
                "artifact_prefix": "k03-producer-smoke", "tf_var_k03_producer_topic_enabled": "true",
                "smoke_required_steps": rehearsal_required, "smoke_workload_steps": workload_with_cleanup,
                "stop_required_steps": stop_with_cleanup,
            },
            "k03-heap-cluster-trial": {
                "target": "k03-heap-cluster-trial", "scenario": "K03-heap-limit", "rehearsal_scenario": "K03-heap-limit", "phase": "C0",
                "configuration": "C0", "purpose": "k03_heap_cluster_trial", "prepare_cmd": "prepare-k03-heap-cluster-trial",
                "run_cmd": "run-k03-heap-cluster-trial", "collect_cmd": "collect-k03-heap-cluster-trial", "cleanup_cmd": "cleanup-k03-heap-cluster-trial",
                "has_cleanup": "true", "run_id_prefix": "k03h", "artifact_subpath": "k03-heap-cluster-trial",
                "artifact_prefix": "k03-heap-cluster-trial", "tf_var_k03_producer_topic_enabled": "true",
                "smoke_required_steps": rehearsal_required, "smoke_workload_steps": workload_with_cleanup,
                "stop_required_steps": stop_with_cleanup,
            },
        }
        for target, expected in expected_targets.items():
            with self.subTest(target=target):
                code, text = self._run(target, "true")
                self.assertEqual(0, code)
                parsed = dict(line.split("=", 1) for line in text.splitlines())
                self.assertEqual(expected, parsed)
        for target, confirm in (("c18-stop-smoke", "false"), ("c18-stop-smoke", None), ("unknown-smoke", "true"), ("", "true")):
            with self.subTest(target=target, confirm=confirm):
                code, text = self._run(target, confirm)
                self.assertEqual((2, ""), (code, text))


class OnboardingProofTests(unittest.TestCase):
    def test_adding_standard_consumer_scenario_needs_only_registry_entry(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = registry.load_registry(REPO)
            data["scenarios"]["C99"] = copy.deepcopy(data["scenarios"]["C09"])
            root = _make_scratch_repo(tmp, data)
            (root / "scenarios/C99").mkdir(parents=True)
            shutil.copy2(root / "scenarios/C09/scenario.yaml", root / "scenarios/C99/scenario.yaml")
            registry.validate_registry(root)
            self.assertIn("C99", registry.consumer_scenarios(root))
            self.assertIn("C99", registry.rehearsal_gated(root))

            out = root / "dispatch.out"
            out.touch()
            with mock.patch.dict(os.environ, {"PARCHWELL_REPOSITORY": str(root), "PARCHWELL_SCENARIO": "C99"}, clear=True):
                code = phase.main(["resolve-dispatch", "--github-output", str(out)])
            self.assertEqual(0, code)
            parsed = dict(line.split("=", 1) for line in out.read_text(encoding="utf-8").splitlines())
            self.assertEqual("true", parsed["run_probe"])
            self.assertEqual("C0", parsed["probe_phase"])
            self.assertEqual("C1", parsed["full_c3_phase"])
            self.assertEqual("c99-C0", parsed["probe_artifact_prefix"])

            allow_out = root / "allow.out"
            allow_out.touch()
            digest = "sha256:" + "b" * 64
            with mock.patch.dict(os.environ, {
                "PARCHWELL_REPOSITORY": str(root),
                "PARCHWELL_SCENARIO": "C99",
                "GITHUB_OUTPUT": str(allow_out),
                "LOADGEN_DIGEST": digest,
                "VERIFIER_DIGEST": digest,
                "ENRICHMENT_DIGEST": digest,
            }, clear=True):
                self.assertEqual(0, phase.main(["allow-final"]))
            self.assertEqual("workload=true\n", allow_out.read_text(encoding="utf-8"))

            with mock.patch.dict(os.environ, {"PARCHWELL_REPOSITORY": str(root), "PARCHWELL_SCENARIO": "C99"}, clear=True):
                # Without token/repo it returns 1 ("unavailable"), proving C99 entered the rehearsal gate.
                self.assertEqual(1, phase.require_rehearsal())

            shutil.copy2(REPO / "infra/scripts/phase/registry.py", root / "infra/scripts/phase/registry.py")
            shutil.copy2(REPO / "infra/scripts/phase/rehearsal.py", root / "infra/scripts/phase/rehearsal.py")
            scratch_spec = importlib.util.spec_from_file_location("scratch_rehearsal_c99", root / "infra/scripts/phase/rehearsal.py")
            scratch_rehearsal = importlib.util.module_from_spec(scratch_spec)
            scratch_spec.loader.exec_module(scratch_rehearsal)
            self.assertIn("C99", scratch_rehearsal.SUPPORTED)

    def test_adding_smoke_target_needs_only_registry_entry(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = registry.load_registry(REPO)
            data["smokes"]["c99-smoke"] = {
                "scenario": "C09",
                "rehearsal_scenario": "C09",
                "phase": "C0",
                "configuration": "C0",
                "purpose": "c99_smoke",
                "module": "c18_stop_smoke.py",
                "commands": {
                    "prepare": "prepare-c99-smoke",
                    "run": "run-c99-smoke",
                    "collect": "collect-c99-smoke",
                    "cleanup": None,
                },
                "run_id_prefix": None,
                "artifact_subpath": "c99-smoke",
                "artifact_prefix": "c99-smoke",
                "infra_flags": {"k03_producer_topic_enabled": False},
            }
            root = _make_scratch_repo(tmp, data)
            registry.validate_registry(root)
            cmds = registry.smoke_commands(root)
            self.assertEqual(("c18_stop_smoke.py", "prepare"), cmds["prepare-c99-smoke"])
            out = root / "smoke.out"
            out.touch()
            with mock.patch.dict(os.environ, {
                "PARCHWELL_REPOSITORY": str(root),
                "PARCHWELL_SMOKE_TARGET": "c99-smoke",
                "PARCHWELL_CONFIRM_SMOKE": "true",
            }, clear=True):
                code = phase.main(["resolve-smoke", "--github-output", str(out)])
            self.assertEqual(0, code)
            parsed = dict(line.split("=", 1) for line in out.read_text(encoding="utf-8").splitlines())
            self.assertEqual(18, len(parsed))
            self.assertEqual("c99-smoke", parsed["target"])
            self.assertEqual("C09", parsed["scenario"])
            self.assertEqual("prepare-c99-smoke", parsed["prepare_cmd"])


if __name__ == "__main__":
    unittest.main()
