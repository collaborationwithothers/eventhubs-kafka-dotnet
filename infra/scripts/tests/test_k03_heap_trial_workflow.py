"""Offline checks of the manual K03 heap-limit trial workflow (plan k03-heap-limit-trial, requirement T5)."""
import importlib.util
import os
from pathlib import Path
import subprocess
import unittest

import yaml

ROOT = Path(__file__).resolve().parents[3]
TEXT = (ROOT / ".github/workflows/k03-heap-trial.yml").read_text()
spec = importlib.util.spec_from_file_location("parchwell_k03_heap_trial_groups", ROOT / "infra/scripts/phase/k03_heap_trial.py")
trial = importlib.util.module_from_spec(spec)
spec.loader.exec_module(trial)


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.document = yaml.load(TEXT, Loader=yaml.BaseLoader)
        self.job = self.document["jobs"]["trial"]
        self.steps = {step["id"]: step for step in self.job["steps"]}

    # T5: the trial must not be able to reach Azure, whatever a later edit of the steps adds.
    def test_manual_only_and_reaches_no_azure(self):
        self.assertEqual({"workflow_dispatch": ""}, self.document["on"])
        self.assertEqual({"contents": "read"}, self.document["permissions"])
        self.assertEqual(["trial"], list(self.document["jobs"]))
        for absent in ("environment", "permissions"):
            self.assertNotIn(absent, self.job)
        for absent in ("secrets.", "azure/", "id-token", "vars."):
            self.assertNotIn(absent, TEXT)

    # T5: every group of the script runs, side by side, and one failed group does not stop the others.
    def test_matrix_and_steps(self):
        self.assertEqual(list(trial.GROUPS), self.job["strategy"]["matrix"]["group"])
        self.assertEqual("false", self.job["strategy"]["fail-fast"])
        self.assertEqual(("ubuntu-24.04", "60"), (self.job["runs-on"], self.job["timeout-minutes"]))
        self.assertEqual(["guard", "checkout", "sdk", "image", "trial", "upload"],
                         [step.get("id") for step in self.job["steps"]])
        self.assertEqual({"ref": "${{ github.sha }}", "persist-credentials": "false"}, self.steps["checkout"]["with"])
        upload = self.steps["upload"]
        self.assertEqual("always()", upload["if"])
        self.assertEqual({"name": "k03-heap-trial-${{ matrix.group }}-${{ github.run_id }}-${{ github.run_attempt }}",
                          "path": "${{ runner.temp }}/k03-heap-trial", "retention-days": "90", "if-no-files-found": "error"},
                         upload["with"])

    # T5: only main's reviewed code runs.
    def test_guard_refuses_another_ref(self):
        def run(ref):
            return subprocess.run(["bash", "-c", self.steps["guard"]["run"]], env={"PATH": os.environ["PATH"], "GITHUB_REF": ref},
                                  capture_output=True).returncode

        self.assertEqual(0, run("refs/heads/main"))
        self.assertNotEqual(0, run("refs/heads/x"))


if __name__ == "__main__":
    unittest.main()
