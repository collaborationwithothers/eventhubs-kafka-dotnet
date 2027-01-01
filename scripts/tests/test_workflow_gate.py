"""Offline unit tests for Gate G7 (scripts/workflow-gate.py).

Covers T1-T8 and T10-T12 of issue #1135 PR 2 (workflow-gate), plus the
security-hardening tightenings adopted in Approval 8254940414 and the
sweeper-backstop simplification in Decision 8277306188 (teardown proof
engine removed). No test makes a network call.
"""

import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[2]
GATE_SCRIPT = REPO_ROOT / "scripts" / "workflow-gate.py"
GATE_ROUTE_SCRIPT = REPO_ROOT / "scripts" / "gate-route.py"
ALLOWLIST_PATH = REPO_ROOT / "scripts" / "workflow-action-allowlist.txt"


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


workflow_gate = load_module("workflow_gate", GATE_SCRIPT)
gate_route = load_module("gate_route_for_g7", GATE_ROUTE_SCRIPT)

CHECKOUT_SHA = "actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1"
DOWNLOAD_SHA = "actions/download-artifact@d3f86a106a0bac45b974a628896c90dbdf5c8093"
UPLOAD_SHA = "actions/upload-artifact@ea165f8d65b6e75b540449e92b4886f43607fa02"
LOGIN_SHA = "azure/login@7184910d9eb2b1c5e48f7073824a90609bb9b6d6"
DOTNET_SHA = "actions/setup-dotnet@a98b56852c35b8e3190ac28c8c2271da59106c68"
H = "a" * 40
M = "d" * 40
REPOSITORY = "collaborationwithothers/eventhubs-kafka-dotnet"
HARI = {"login": "haripraghash", "id": 32069184, "type": "User"}


def valid_azure_workflow(basename="sample-smoke.yml", *, extra_auth_args="", extra_auth_env="", extra_stop_job=False):
    stop_block = ""
    start_step = ""
    if extra_stop_job:
        start_step = (
            "      - name: Start cluster\n"
            "        shell: bash\n"
            "        run: bash infra/scripts/lifecycle/lifecycle.sh start-cluster\n"
        )
        stop_block = (
            "  stop:\n"
            "    needs: [authorize, run]\n"
            "    if: always() && needs.authorize.result == 'success' && "
            "needs.authorize.outputs.authorized_attempt == github.run_attempt\n"
            "    runs-on: ${{ vars.PARCHWELL_RUNNER_LABEL }}\n"
            "    environment: parchwell-sweeper\n"
            "    permissions:\n"
            "      contents: read\n"
            "      id-token: write\n"
            "    steps:\n"
            "      - name: Require main\n"
            "        shell: bash\n"
            "        run: |\n"
            "          set -euo pipefail\n"
            '          test "$GITHUB_REF" = refs/heads/main\n'
            "      - name: Stop cluster\n"
            "        if: always()\n"
            "        shell: bash\n"
            "        run: bash infra/scripts/lifecycle/lifecycle.sh stop-cluster\n"
        )
    return (
        "name: Sample smoke\n"
        "on:\n"
        "  workflow_dispatch:\n"
        "    inputs:\n"
        "      issue_number:\n"
        "        type: string\n"
        "        required: true\n"
        "permissions:\n"
        "  contents: read\n"
        "jobs:\n"
        "  authorize:\n"
        "    runs-on: ubuntu-24.04\n"
        "    permissions:\n"
        "      actions: read\n"
        "      contents: read\n"
        "      issues: read\n"
        "    outputs:\n"
        "      authorized_attempt: ${{ steps.budget.outputs.authorized_attempt }}\n"
        "    steps:\n"
        "      - name: Checkout\n"
        f"        uses: {CHECKOUT_SHA}\n"
        "        with:\n"
        "          ref: ${{ github.sha }}\n"
        "      - name: Budget\n"
        "        id: budget\n"
        "        shell: bash\n"
        "        env:\n"
        "          GITHUB_TOKEN: ${{ github.token }}\n"
        "          ISSUE_NUMBER: ${{ inputs.issue_number }}\n"
        f"{extra_auth_env}"
        "        run: python3 -I scripts/dispatch-budget-gate.py "
        f"--workflow {basename} --issue-number \"$ISSUE_NUMBER\"{extra_auth_args} "
        '--github-output "$GITHUB_OUTPUT" --step-summary "$GITHUB_STEP_SUMMARY"\n'
        "  run:\n"
        "    needs: [authorize]\n"
        "    if: needs.authorize.outputs.authorized_attempt == github.run_attempt\n"
        "    runs-on: ${{ vars.PARCHWELL_RUNNER_LABEL }}\n"
        "    environment: parchwell-scenarios\n"
        "    permissions:\n"
        "      contents: read\n"
        "      id-token: write\n"
        "    steps:\n"
        "      - name: Guard\n"
        "        shell: bash\n"
        "        run: |\n"
        "          set -euo pipefail\n"
        '          test "$GITHUB_REF" = refs/heads/main\n'
        "      - name: Checkout\n"
        f"        uses: {CHECKOUT_SHA}\n"
        "        with:\n"
        "          ref: ${{ github.sha }}\n"
        "          persist-credentials: false\n"
        "      - name: Login\n"
        f"        uses: {LOGIN_SHA}\n"
        f"{start_step}"
        "      - name: Apply\n"
        "        shell: bash\n"
        "        run: bash infra/scripts/lifecycle/lifecycle.sh apply-ephemeral\n"
        "      - name: Destroy\n"
        "        if: always()\n"
        "        shell: bash\n"
        "        run: bash infra/scripts/lifecycle/lifecycle.sh destroy-ephemeral\n"
        f"{stop_block}"
    )


def valid_staged_azure_workflow(basename="sample-smoke.yml", *, extra_stop_job=False):
    stop_block = ""
    start_step = ""
    if extra_stop_job:
        start_step = (
            "      - name: Start cluster\n"
            "        shell: bash\n"
            "        run: bash infra/scripts/lifecycle/lifecycle.sh start-cluster\n"
        )
        stop_block = (
            "  stop:\n"
            "    needs: [authorize, run]\n"
            "    if: always() && needs.authorize.result == 'success' && "
            "needs.authorize.outputs.authorized_attempt == github.run_attempt\n"
            "    runs-on: ${{ vars.PARCHWELL_RUNNER_LABEL }}\n"
            "    environment: parchwell-sweeper\n"
            "    permissions:\n"
            "      contents: read\n"
            "      id-token: write\n"
            "    steps:\n"
            "      - name: Require main\n"
            "        shell: bash\n"
            "        run: |\n"
            "          set -euo pipefail\n"
            '          test "$GITHUB_REF" = refs/heads/main\n'
            "      - name: Stop cluster\n"
            "        if: always()\n"
            "        shell: bash\n"
            "        run: bash infra/scripts/lifecycle/lifecycle.sh stop-cluster\n"
        )
    return (
        "name: Sample staged smoke\n"
        "on:\n"
        "  workflow_dispatch:\n"
        "    inputs:\n"
        "      issue_number:\n"
        "        type: string\n"
        "        required: true\n"
        "      target:\n"
        "        type: string\n"
        "        required: true\n"
        "permissions:\n"
        "  contents: read\n"
        "jobs:\n"
        "  qualify:\n"
        "    runs-on: ubuntu-24.04\n"
        "    permissions:\n"
        "      actions: read\n"
        "      contents: read\n"
        "      issues: read\n"
        "    outputs:\n"
        "      checked_attempt: ${{ steps.preflight.outputs.checked_attempt }}\n"
        "    steps:\n"
        "      - id: preflight\n"
        "        run: echo qualify\n"
        "  authorize:\n"
        "    needs: [qualify]\n"
        "    if: success() && needs.qualify.result == 'success' && "
        "needs.qualify.outputs.checked_attempt == github.run_attempt\n"
        "    runs-on: ubuntu-24.04\n"
        "    permissions:\n"
        "      actions: read\n"
        "      contents: read\n"
        "      issues: read\n"
        "    outputs:\n"
        "      authorized_attempt: ${{ steps.budget.outputs.authorized_attempt }}\n"
        "    steps:\n"
        "      - id: checkout\n"
        f"        uses: {CHECKOUT_SHA}\n"
        "        with:\n"
        "          ref: ${{ github.sha }}\n"
        "          persist-credentials: false\n"
        "      - id: source\n"
        "        shell: bash\n"
        "        run: |\n"
        "          set -euo pipefail\n"
        '          test "$GITHUB_REF" = refs/heads/main\n'
        '          test "$(git rev-parse HEAD)" = "$GITHUB_SHA"\n'
        "      - id: evidence\n"
        "        if: needs.qualify.outputs.required == 'true'\n"
        "        shell: bash\n"
        "        env:\n"
        "          ARTIFACT_ID: ${{ needs.qualify.outputs.artifact_id }}\n"
        "          BINDING_SHA256: ${{ needs.qualify.outputs.binding_sha256 }}\n"
        "          ROUTE_SHA256: ${{ needs.qualify.outputs.route_sha256 }}\n"
        "          GRANT_SHA256: ${{ needs.qualify.outputs.grant_sha256 }}\n"
        "          REHEARSAL_SCENARIO: ${{ needs.qualify.outputs.rehearsal_scenario }}\n"
        "        run: |\n"
        "          set -euo pipefail\n"
        '          [[ "$ARTIFACT_ID" =~ ^[1-9][0-9]*$ ]]\n'
        '          [[ "$BINDING_SHA256" =~ ^[0-9a-f]{64}$ ]]\n'
        '          [[ "$ROUTE_SHA256" =~ ^[0-9a-f]{64}$ ]]\n'
        '          [[ "$GRANT_SHA256" =~ ^[0-9a-f]{64}$ ]]\n'
        '          test -n "$REHEARSAL_SCENARIO"\n'
        '          mkdir "$RUNNER_TEMP/qualification"\n'
        "      - id: download\n"
        "        if: needs.qualify.outputs.required == 'true'\n"
        f"        uses: {DOWNLOAD_SHA}\n"
        "        with:\n"
        "          artifact-ids: ${{ needs.qualify.outputs.artifact_id }}\n"
        "          merge-multiple: true\n"
        "          path: ${{ runner.temp }}/qualification\n"
        "      - id: budget\n"
        "        shell: bash\n"
        "        env:\n"
        "          QUALIFICATION: ${{ toJSON(needs.qualify) }}\n"
        "          PROOF_DIR: ${{ runner.temp }}/qualification\n"
        "          DISPATCH_INPUTS: ${{ toJSON(inputs) }}\n"
        "          GITHUB_TOKEN: ${{ github.token }}\n"
        "          ISSUE_NUMBER: ${{ inputs.issue_number }}\n"
        "          TARGET: ${{ inputs.target }}\n"
        "        run: python3 -I scripts/dispatch-budget-gate.py --stage authorize "
        f'--workflow {basename} --issue-number "$ISSUE_NUMBER" --target "$TARGET" '
        '--github-output "$GITHUB_OUTPUT" --step-summary "$GITHUB_STEP_SUMMARY"\n'
        "  run:\n"
        "    needs: [authorize]\n"
        "    if: needs.authorize.outputs.authorized_attempt == github.run_attempt\n"
        "    runs-on: ${{ vars.PARCHWELL_RUNNER_LABEL }}\n"
        "    environment: parchwell-scenarios\n"
        "    permissions:\n"
        "      contents: read\n"
        "      id-token: write\n"
        "    steps:\n"
        "      - name: Guard\n"
        "        shell: bash\n"
        "        run: |\n"
        "          set -euo pipefail\n"
        '          test "$GITHUB_REF" = refs/heads/main\n'
        "      - name: Checkout\n"
        f"        uses: {CHECKOUT_SHA}\n"
        "        with:\n"
        "          ref: ${{ github.sha }}\n"
        "          persist-credentials: false\n"
        "      - name: Login\n"
        f"        uses: {LOGIN_SHA}\n"
        f"{start_step}"
        "      - name: Apply\n"
        "        shell: bash\n"
        "        run: bash infra/scripts/lifecycle/lifecycle.sh apply-ephemeral\n"
        "      - name: Destroy\n"
        "        if: always()\n"
        "        shell: bash\n"
        "        run: bash infra/scripts/lifecycle/lifecycle.sh destroy-ephemeral\n"
        f"{stop_block}"
    )


def run_gate(argv, env=None):
    stdout = io.StringIO()
    stderr = io.StringIO()
    with mock.patch.object(sys, "stdout", stdout), mock.patch.object(sys, "stderr", stderr):
        code = workflow_gate.main(argv, env={} if env is None else env)
    return code, stdout.getvalue(), stderr.getvalue()


def init_git_repo(root):
    subprocess.run(["git", "init", "-b", "main"], cwd=root, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.name", "Test"], cwd=root, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=root, check=True, capture_output=True)


def commit_all(root, message):
    subprocess.run(["git", "add", "-A"], cwd=root, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-m", message], cwd=root, check=True, capture_output=True)
    return subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=root, check=True, capture_output=True, text=True
    ).stdout.strip()


class WorkflowGateTests(unittest.TestCase):
    def check_single_workflow(self, text, relative=".github/workflows/sample-smoke.yml"):
        with tempfile.TemporaryDirectory() as scratch:
            root = Path(scratch)
            target = root / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8")
            return run_gate(["check", "--root", str(root), "--files", relative])

    # T1
    def test_push_and_workflow_dispatch_skip(self):
        for event in ("push", "workflow_dispatch"):
            with self.subTest(event=event):
                code, out, err = run_gate(["check"], env={"GITHUB_EVENT_NAME": event})
                self.assertEqual(code, 0)
                self.assertEqual(out, f"workflow-gate: skipped event={event}\n")
                self.assertEqual(err, "")

    # T2
    def test_no_workflow_changes_and_non_gate_delete_pass(self):
        with tempfile.TemporaryDirectory() as scratch:
            root = Path(scratch)
            init_git_repo(root)
            (root / "README.md").write_text("base\n", encoding="utf-8")
            wf = root / ".github/workflows/temp-smoke.yml"
            wf.parent.mkdir(parents=True, exist_ok=True)
            wf.write_text(valid_azure_workflow("temp-smoke.yml"), encoding="utf-8")
            base = commit_all(root, "base")

            (root / "README.md").write_text("updated\n", encoding="utf-8")
            head1 = commit_all(root, "edit readme")
            code, out, err = run_gate(["check", "--root", str(root), "--base", base, "--head", head1])
            self.assertEqual(code, 0, err)
            self.assertEqual(out, "workflow-gate: PASS no workflow files changed\n")

            wf.unlink()
            head2 = commit_all(root, "delete non-gate workflow")
            code, out, err = run_gate(["check", "--root", str(root), "--base", head1, "--head", head2])
            self.assertEqual(code, 0, err)
            self.assertEqual(out, "workflow-gate: PASS 0 workflow file(s) checked\n")

    # T3
    def test_reserved_workflows_rejected_on_modify_and_delete(self):
        with tempfile.TemporaryDirectory() as scratch:
            root = Path(scratch)
            init_git_repo(root)
            wf_dir = root / ".github/workflows"
            wf_dir.mkdir(parents=True, exist_ok=True)
            for name in sorted(workflow_gate.RESERVED_WORKFLOWS):
                (wf_dir / name).write_text("name: base\n", encoding="utf-8")
            base = commit_all(root, "base")

            for name in sorted(workflow_gate.RESERVED_WORKFLOWS):
                with self.subTest(modified=name):
                    (wf_dir / name).write_text("name: changed\n", encoding="utf-8")
                    head = commit_all(root, f"modify {name}")
                    code, _, err = run_gate(["check", "--root", str(root), "--base", base, "--head", head])
                    self.assertEqual(code, 1)
                    self.assertIn(f"workflow-gate: reserved-workflow: .github/workflows/{name}: ", err)
                    self.assertIn('workflow-gate: rule reserved-workflow: docs/agents/factory-merge-autonomy.md "Merge autonomy" G7\n', err)
                    self.assertIn("workflow-gate: fix reserved-workflow: ", err)
                    (wf_dir / name).write_text("name: base\n", encoding="utf-8")
                    base = commit_all(root, f"restore {name}")

            (wf_dir / "sweeper.yml").unlink()
            head_del = commit_all(root, "delete sweeper")
            code, _, err = run_gate(["check", "--root", str(root), "--base", base, "--head", head_del])
            self.assertEqual(code, 1)
            self.assertIn("workflow-gate: reserved-workflow: .github/workflows/sweeper.yml: ", err)
            base = head_del

            (wf_dir / "factory-queue.yml").unlink()
            head_del_fq = commit_all(root, "delete factory-queue")
            code, _, err = run_gate(["check", "--root", str(root), "--base", base, "--head", head_del_fq])
            self.assertEqual(code, 1)
            self.assertIn("workflow-gate: reserved-workflow: .github/workflows/factory-queue.yml: ", err)
            base = head_del_fq

            (wf_dir / "SWEEPER.yml").write_text("name: case variant\n", encoding="utf-8")
            head_case = commit_all(root, "add SWEEPER.yml case variant")
            code, _, err = run_gate(["check", "--root", str(root), "--base", base, "--head", head_case])
            self.assertEqual(code, 1)
            self.assertIn("workflow-gate: reserved-workflow: .github/workflows/SWEEPER.yml: ", err)

    # T4
    def test_unreadable_duplicate_key_merge_key_nested_and_symlink_rejected(self):
        dup_yaml = (
            "name: Dup\n"
            "on: workflow_dispatch\n"
            "on: push\n"
            "jobs:\n"
            "  a:\n"
            "    runs-on: ubuntu-24.04\n"
            "    steps: []\n"
        )
        merge_yaml = (
            "x-base: &base\n"
            "  runs-on: ubuntu-24.04\n"
            "on: workflow_dispatch\n"
            "jobs:\n"
            "  a:\n"
            "    <<: *base\n"
            "    steps: []\n"
        )
        bad_yaml = "on: [workflow_dispatch\n"
        for label, content, rel in (
            ("duplicate-key", dup_yaml, ".github/workflows/dup.yml"),
            ("merge-key", merge_yaml, ".github/workflows/merge.yml"),
            ("invalid-yaml", bad_yaml, ".github/workflows/bad.yml"),
            ("nested", valid_azure_workflow("a.yml"), ".github/workflows/sub/a.yml"),
            ("txt-ext", valid_azure_workflow("a.txt"), ".github/workflows/a.txt"),
            ("dollar-basename", valid_azure_workflow("$FOO.yml"), ".github/workflows/$FOO.yml"),
            ("leading-dash-basename", valid_azure_workflow("-bad.yml"), ".github/workflows/-bad.yml"),
            ("non-mapping-doc", "- item\n", ".github/workflows/list.yml"),
            ("empty-jobs", "on: workflow_dispatch\njobs: {}\n", ".github/workflows/empty-jobs.yml"),
            ("non-mapping-jobs", "on: workflow_dispatch\njobs:\n  - a\n", ".github/workflows/list-jobs.yml"),
            ("non-list-steps", "on: workflow_dispatch\njobs:\n  a:\n    runs-on: ubuntu-24.04\n    steps: bad\n", ".github/workflows/bad-steps.yml"),
            ("non-mapping-env", "on: workflow_dispatch\nenv: bad\njobs:\n  a:\n    runs-on: ubuntu-24.04\n    steps: []\n", ".github/workflows/bad-env.yml"),
            ("non-mapping-defaults", "on: workflow_dispatch\ndefaults: bad\njobs:\n  a:\n    runs-on: ubuntu-24.04\n    steps: []\n", ".github/workflows/bad-defaults.yml"),
            ("invalid-environment", "on: workflow_dispatch\njobs:\n  a:\n    runs-on: ubuntu-24.04\n    environment: {}\n    steps: []\n", ".github/workflows/bad-env-obj.yml"),
            ("invalid-runs-on", "on: workflow_dispatch\njobs:\n  a:\n    runs-on: []\n    steps: []\n", ".github/workflows/bad-runner.yml"),
            ("invalid-needs", "on: workflow_dispatch\njobs:\n  a:\n    runs-on: ubuntu-24.04\n    needs:\n      bad: 1\n    steps: []\n", ".github/workflows/bad-needs.yml"),
        ):
            with self.subTest(case=label):
                code, _, err = self.check_single_workflow(content, relative=rel)
                self.assertEqual(code, 1)
                self.assertIn("workflow-gate: unreadable-workflow: ", err)
                self.assertIn('workflow-gate: rule unreadable-workflow: docs/agents/factory-merge-autonomy.md "Merge autonomy" G7\n', err)

        for bad_path in (
            "../evil.yml",
            ".github/./workflows/a.yml",
            "a\\b.yml",
            ".github//workflows/a.yml",
            "/.github/workflows/a.yml",
        ):
            with self.subTest(invalid_diff_path=bad_path):
                code, _, err = run_gate(["check", "--root", str(REPO_ROOT), "--files", bad_path])
                self.assertEqual(code, 1)
                self.assertIn("workflow-gate: invalid-diff-path: ", err)

        raw_non_utf8 = b":000000 100644 " + b"0" * 40 + b" " + b"1" * 40 + b" A\x00.github/workflows/\xff.yml\x00"
        with mock.patch.object(workflow_gate, "run_git", return_value=raw_non_utf8):
            code, _, err = run_gate(["check", "--root", str(REPO_ROOT), "--base", "HEAD", "--head", "HEAD"])
        self.assertEqual(code, 1)
        self.assertIn("workflow-gate: invalid-diff-path: ", err)

        with tempfile.TemporaryDirectory() as scratch:
            root = Path(scratch)
            init_git_repo(root)
            (root / "target.yml").write_text(valid_azure_workflow("link.yml"), encoding="utf-8")
            base = commit_all(root, "base")
            wf_dir = root / ".github/workflows"
            wf_dir.mkdir(parents=True, exist_ok=True)
            os.symlink("../../target.yml", wf_dir / "link.yml")
            head = commit_all(root, "add symlink")
            code, _, err = run_gate(["check", "--root", str(root), "--base", base, "--head", head])
            self.assertEqual(code, 1)
            self.assertIn("workflow-gate: unreadable-workflow: .github/workflows/link.yml: ", err)

    # T5
    def test_forbidden_triggers_rejected(self):
        cases = (
            ("push", "push"),
            ("schedule", "schedule:\n    - cron: '0 * * * *'"),
            ("pull_request", "pull_request"),
            ("pull_request_target", "pull_request_target"),
            ("merge_group", "merge_group"),
            ("workflow_call", "workflow_call"),
            ("combined", "[workflow_dispatch, push]"),
        )
        for label, on_block in cases:
            with self.subTest(trigger=label):
                if "\n" in on_block:
                    on_yaml = f"on:\n  {on_block}\n"
                else:
                    on_yaml = f"on: {on_block}\n"
                wf = (
                    "name: Trigger test\n"
                    f"{on_yaml}"
                    "jobs:\n"
                    "  build:\n"
                    "    runs-on: ubuntu-24.04\n"
                    "    steps:\n"
                    f"      - uses: {CHECKOUT_SHA}\n"
                )
                code, _, err = self.check_single_workflow(wf)
                self.assertEqual(code, 1)
                self.assertIn("workflow-gate: forbidden-trigger: ", err)

    # T6
    def test_unpinned_and_disallowed_actions_rejected(self):
        unpinned = (
            "actions/checkout@v4",
            "actions/checkout@main",
            "actions/checkout@1234567",
            "docker://alpine",
            "./local",
            "${{ inputs.act }}",
        )
        for uses in unpinned:
            with self.subTest(unpinned=uses):
                wf = (
                    "on: workflow_dispatch\n"
                    "jobs:\n"
                    "  build:\n"
                    "    runs-on: ubuntu-24.04\n"
                    "    steps:\n"
                    f"      - uses: {uses}\n"
                )
                code, _, err = self.check_single_workflow(wf)
                self.assertEqual(code, 1)
                self.assertIn("workflow-gate: unpinned-action: ", err)

        unknown_sha = f"other/action@{'1' * 40}"
        wf_unknown = (
            "on: workflow_dispatch\n"
            "jobs:\n"
            "  build:\n"
            "    runs-on: ubuntu-24.04\n"
            "    steps:\n"
            f"      - uses: {unknown_sha}\n"
        )
        code, _, err = self.check_single_workflow(wf_unknown)
        self.assertEqual(code, 1)
        self.assertIn("workflow-gate: disallowed-action: ", err)

        reusable_sha = f"org/repo/.github/workflows/x.yml@{'2' * 40}"
        wf_reusable = (
            "on: workflow_dispatch\n"
            "jobs:\n"
            "  call:\n"
            f"    uses: {reusable_sha}\n"
        )
        code, _, err = self.check_single_workflow(wf_reusable)
        self.assertEqual(code, 1)
        self.assertIn("workflow-gate: disallowed-action: ", err)

    # T7
    def test_missing_or_bypassed_dispatch_budget_rejected(self):
        base = valid_azure_workflow("sample-smoke.yml")
        code, _, err = self.check_single_workflow(base)
        self.assertEqual(code, 0, err)

        mutations = [
            ("missing-authorize", base.replace("  authorize:\n", "  auth:\n").replace("needs: [authorize]", "needs: [auth]")),
            ("missing-script", base.replace("scripts/dispatch-budget-gate.py", "scripts/other.py")),
            ("wrong-workflow", base.replace("--workflow sample-smoke.yml", "--workflow other.yml")),
            ("offline-flag", base.replace("--workflow sample-smoke.yml", "--workflow sample-smoke.yml --offline ./forged")),
            ("offline-eq", base.replace("--workflow sample-smoke.yml", "--workflow sample-smoke.yml --offline=./forged")),
            ("duplicate-workflow", base.replace("--workflow sample-smoke.yml", "--workflow sample-smoke.yml --workflow sample-smoke.yml")),
            ("hash-comment", base.replace(
                '        run: python3 -I scripts/dispatch-budget-gate.py --workflow sample-smoke.yml --issue-number "$ISSUE_NUMBER" --github-output "$GITHUB_OUTPUT" --step-summary "$GITHUB_STEP_SUMMARY"\n',
                '        run: |\n          python3 -I scripts/dispatch-budget-gate.py --workflow sample-smoke.yml --issue-number "$ISSUE_NUMBER" --github-output "$GITHUB_OUTPUT" --step-summary "$GITHUB_STEP_SUMMARY" # note\n',
            )),
            ("unknown-flag", base.replace("--workflow sample-smoke.yml", "--workflow sample-smoke.yml --foo bar")),
            ("positional-arg", base.replace('--step-summary "$GITHUB_STEP_SUMMARY"', '--step-summary "$GITHUB_STEP_SUMMARY" extra')),
            ("unquoted-var", base.replace('"$ISSUE_NUMBER"', "$EXTRA")),
            ("leading-dash-literal", base.replace('"$ISSUE_NUMBER"', "-123")),
            ("expr-in-run", base.replace('"$ISSUE_NUMBER"', "${{ inputs.issue_number }}")),
            ("authorize-container", base.replace("  authorize:\n    runs-on: ubuntu-24.04\n", "  authorize:\n    runs-on: ubuntu-24.04\n    container: alpine\n")),
            ("authorize-step-env-ld", base.replace("          ISSUE_NUMBER: ${{ inputs.issue_number }}\n", "          ISSUE_NUMBER: ${{ inputs.issue_number }}\n          LD_PRELOAD: /tmp/x.so\n")),
            ("authorize-step-env-proxy", base.replace("          ISSUE_NUMBER: ${{ inputs.issue_number }}\n", "          ISSUE_NUMBER: ${{ inputs.issue_number }}\n          HTTPS_PROXY: http://127.0.0.1\n")),
            ("authorize-step-env-extra", base.replace("          ISSUE_NUMBER: ${{ inputs.issue_number }}\n", "          ISSUE_NUMBER: ${{ inputs.issue_number }}\n          EXTRA: val\n")),
            ("authorize-step-env-bash-func", base.replace("          ISSUE_NUMBER: ${{ inputs.issue_number }}\n", '          ISSUE_NUMBER: ${{ inputs.issue_number }}\n          "BASH_FUNC_python3%%": "() { :; }"\n')),
            ("authorize-step-env-bashopts", base.replace("          ISSUE_NUMBER: ${{ inputs.issue_number }}\n", "          ISSUE_NUMBER: ${{ inputs.issue_number }}\n          BASHOPTS: xtrace\n")),
            ("shell-and-and", base.replace('--step-summary "$GITHUB_STEP_SUMMARY"', '--step-summary "$GITHUB_STEP_SUMMARY" && true')),
            ("single-amp", base.replace('--step-summary "$GITHUB_STEP_SUMMARY"', '--step-summary "$GITHUB_STEP_SUMMARY" & python3 -c "print(1)"')),
            ("custom-shell", base.replace("        id: budget\n        shell: bash\n", "        id: budget\n        shell: bash -c 'true' {0}\n")),
            ("defaults-shell", "defaults:\n  run:\n    shell: sh\n" + base),
            ("defaults-wd", "defaults:\n  run:\n    working-directory: sub\n" + base),
            ("step-wd", base.replace("        id: budget\n        shell: bash\n", "        id: budget\n        shell: bash\n        working-directory: sub\n")),
            ("checkout-path", base.replace("          ref: ${{ github.sha }}\n", "          ref: ${{ github.sha }}\n          path: sub\n", 1)),
            ("checkout-repo", base.replace("          ref: ${{ github.sha }}\n", "          ref: ${{ github.sha }}\n          repository: evil/repo\n", 1)),
            ("workflow-env-path", "env:\n  PATH: /tmp\n" + base),
            ("workflow-env-bash-func", 'env:\n  "BASH_FUNC_python3%%": "() { :; }"\n' + base),
            ("workflow-env-any", "env:\n  FOO: bar\n" + base),
            ("continue-on-error", base.replace("        id: budget\n", "        id: budget\n        continue-on-error: true\n")),
            ("spoofed-output", base.replace("${{ steps.budget.outputs.authorized_attempt }}", "${{ github.run_attempt }}")),
            ("missing-needs", base.replace("    needs: [authorize]\n", "")),
            ("missing-if", base.replace("    if: needs.authorize.outputs.authorized_attempt == github.run_attempt\n", "")),
            ("or-bypass-if", base.replace("    if: needs.authorize.outputs.authorized_attempt == github.run_attempt\n", "    if: true || needs.authorize.outputs.authorized_attempt == github.run_attempt\n")),
            ("always-without-success", base.replace("    if: needs.authorize.outputs.authorized_attempt == github.run_attempt\n", "    if: always() && needs.authorize.outputs.authorized_attempt == github.run_attempt\n")),
            ("uppercase-always-without-success", base.replace("    if: needs.authorize.outputs.authorized_attempt == github.run_attempt\n", "    if: ALWAYS() && needs.authorize.outputs.authorized_attempt == github.run_attempt\n")),
            ("partial-interpolation-if", base.replace("    if: needs.authorize.outputs.authorized_attempt == github.run_attempt\n", "    if: ${{ always() }} && needs.authorize.outputs.authorized_attempt == github.run_attempt && needs.authorize.result == 'success'\n")),
            ("double-expr-if", base.replace("    if: needs.authorize.outputs.authorized_attempt == github.run_attempt\n", "    if: ${{ always() }} && needs.authorize.outputs.authorized_attempt == github.run_attempt && needs.authorize.result == 'success' && ${{ true }}\n")),
            ("open-only-expr-if", base.replace("    if: needs.authorize.outputs.authorized_attempt == github.run_attempt\n", '    if: "${{ true && needs.authorize.outputs.authorized_attempt == github.run_attempt"\n')),
            ("close-only-expr-if", base.replace("    if: needs.authorize.outputs.authorized_attempt == github.run_attempt\n", '    if: "needs.authorize.outputs.authorized_attempt == github.run_attempt && true }}"\n')),
            ("leading-space-no-open-expr-if", base.replace("    if: needs.authorize.outputs.authorized_attempt == github.run_attempt\n", '    if: "   needs.authorize.outputs.authorized_attempt == github.run_attempt }}"\n')),
            ("trailing-space-no-close-expr-if", base.replace("    if: needs.authorize.outputs.authorized_attempt == github.run_attempt\n", '    if: "${{ needs.authorize.outputs.authorized_attempt == github.run_attempt  "\n')),
            ("inner-open-only-expr-if", base.replace("    if: needs.authorize.outputs.authorized_attempt == github.run_attempt\n", '    if: "${{ ${{ true && needs.authorize.outputs.authorized_attempt == github.run_attempt }}"\n')),
            ("inner-close-only-expr-if", base.replace("    if: needs.authorize.outputs.authorized_attempt == github.run_attempt\n", '    if: "${{ true }} && needs.authorize.outputs.authorized_attempt == github.run_attempt }}"\n')),
            ("block-scalar-expr-if", base.replace("    if: needs.authorize.outputs.authorized_attempt == github.run_attempt\n", "    if: |\n      ${{ needs.authorize.outputs.authorized_attempt == github.run_attempt }}\n")),
        ]
        for label, mutated in mutations:
            with self.subTest(case=label):
                code, _, err = self.check_single_workflow(mutated)
                self.assertEqual(code, 1, f"{label} unexpectedly passed")
                self.assertIn("workflow-gate: missing-dispatch-budget: ", err, f"{label}: {err}")

        # Positive exact outer ${{ ... }} wrapper is accepted
        wrapped_ok = base.replace(
            "    if: needs.authorize.outputs.authorized_attempt == github.run_attempt\n",
            "    if: ${{ needs.authorize.outputs.authorized_attempt == github.run_attempt }}\n",
        )
        code, _, err = self.check_single_workflow(wrapped_ok)
        self.assertEqual(code, 0, err)

        # Unmasked is_azure_reaching predicates (b)-(e) without `environment:`
        unmasked_azure_cases = (
            ("job-id-token", "on: workflow_dispatch\njobs:\n  j:\n    runs-on: ubuntu-24.04\n    permissions:\n      id-token: write\n    steps:\n      - run: echo hi\n"),
            ("workflow-write-all", "on: workflow_dispatch\npermissions: write-all\njobs:\n  j:\n    runs-on: ubuntu-24.04\n    steps:\n      - run: echo hi\n"),
            ("azure-login-step", f"on: workflow_dispatch\njobs:\n  j:\n    runs-on: ubuntu-24.04\n    steps:\n      - uses: {LOGIN_SHA}\n"),
            ("self-hosted-runner", "on: workflow_dispatch\njobs:\n  j:\n    runs-on: self-hosted\n    steps:\n      - run: echo hi\n"),
            ("expr-runner", "on: workflow_dispatch\njobs:\n  j:\n    runs-on: ${{ vars.PARCHWELL_RUNNER_LABEL }}\n    steps:\n      - run: echo hi\n"),
            ("azure-secret-env", "on: workflow_dispatch\njobs:\n  j:\n    runs-on: ubuntu-24.04\n    env:\n      C: ${{ secrets.AZURE_CLIENT_ID }}\n    steps:\n      - run: echo hi\n"),
            ("arm-secret-run", "on: workflow_dispatch\njobs:\n  j:\n    runs-on: ubuntu-24.04\n    steps:\n      - run: echo ${{ secrets.ARM_TENANT_ID }}\n"),
        )
        for label, wf in unmasked_azure_cases:
            with self.subTest(unmasked_azure=label):
                code, _, err = self.check_single_workflow(wf)
                self.assertEqual(code, 1, f"{label} unexpectedly passed")
                self.assertIn("workflow-gate: missing-dispatch-budget: ", err, f"{label}: {err}")

        # Shape A extra r6 tightening checks
        shape_a_r6_rejections = [
            ("shape-a-needs", base.replace("  authorize:\n    runs-on: ubuntu-24.04\n", "  prep:\n    runs-on: ubuntu-24.04\n    steps:\n      - run: echo p\n  authorize:\n    needs: [prep]\n    runs-on: ubuntu-24.04\n")),
            ("shape-a-if", base.replace("  authorize:\n    runs-on: ubuntu-24.04\n", "  authorize:\n    if: true\n    runs-on: ubuntu-24.04\n")),
            ("shape-a-stage-authorize", base.replace("scripts/dispatch-budget-gate.py --workflow", "scripts/dispatch-budget-gate.py --stage authorize --workflow")),
            ("shape-a-persist-creds-true", base.replace("          ref: ${{ github.sha }}\n", "          ref: ${{ github.sha }}\n          persist-credentials: true\n", 1)),
            ("shape-a-bad-github-token", base.replace("          GITHUB_TOKEN: ${{ github.token }}\n", "          GITHUB_TOKEN: evil\n")),
            ("shape-a-dup-step-id", base.replace("      - name: Checkout\n", "      - name: Checkout\n        id: budget\n", 1)),
            ("shape-a-step1-uses", base.replace("        id: budget\n", f"        id: budget\n        uses: {CHECKOUT_SHA}\n")),
            ("shape-a-with0-extra-key", base.replace("          ref: ${{ github.sha }}\n", "          ref: ${{ github.sha }}\n          fetch-depth: 0\n", 1)),
            ("shape-a-run-u2028", base.replace(
                '        run: python3 -I scripts/dispatch-budget-gate.py --workflow sample-smoke.yml --issue-number "$ISSUE_NUMBER" --github-output "$GITHUB_OUTPUT" --step-summary "$GITHUB_STEP_SUMMARY"\n',
                '        run: "python3 -I scripts/dispatch-budget-gate.py --workflow sample-smoke.yml --issue-number \\"$ISSUE_NUMBER\\" --github-output \\"$GITHUB_OUTPUT\\" --step-summary \\"$GITHUB_STEP_SUMMARY\\"\\u2028true"\n',
            )),
            ("shape-a-run-trailing-u2028", base.replace(
                '        run: python3 -I scripts/dispatch-budget-gate.py --workflow sample-smoke.yml --issue-number "$ISSUE_NUMBER" --github-output "$GITHUB_OUTPUT" --step-summary "$GITHUB_STEP_SUMMARY"\n',
                '        run: "python3 -I scripts/dispatch-budget-gate.py --workflow sample-smoke.yml --issue-number \\"$ISSUE_NUMBER\\" --github-output \\"$GITHUB_OUTPUT\\" --step-summary \\"$GITHUB_STEP_SUMMARY\\"\\u2028"\n',
            )),
            ("shape-a-wrong-step-count", base.replace("      - name: Checkout\n", "      - name: Extra\n        run: echo x\n      - name: Checkout\n", 1)),
        ]
        for label, mutated in shape_a_r6_rejections:
            with self.subTest(shape_a_r6=label):
                code, _, err = self.check_single_workflow(mutated)
                self.assertEqual(code, 1, f"{label} unexpectedly passed")
                self.assertIn("workflow-gate: missing-dispatch-budget: ", err, f"{label}: {err}")

        # Shape B (staged #1154 qualify -> authorize) positive baseline and negative subcases
        staged = valid_staged_azure_workflow("sample-smoke.yml", extra_stop_job=True)
        code, _, err = self.check_single_workflow(staged)
        self.assertEqual(code, 0, err)

        # Unmasked check that staged-azure-qualify specifically emits the qualify-is-azure message
        code, _, err = self.check_single_workflow(
            staged.replace("  qualify:\n    runs-on: ubuntu-24.04\n", "  qualify:\n    runs-on: ubuntu-24.04\n    environment: parchwell-scenarios\n")
        )
        self.assertEqual(code, 1)
        self.assertIn("`qualify` job must not be Azure-reaching", err)

        shape_b_rejections = [
            ("staged-missing-qualify", staged.replace("  qualify:\n", "  other:\n")),
            ("staged-azure-qualify", staged.replace("  qualify:\n    runs-on: ubuntu-24.04\n", "  qualify:\n    runs-on: ubuntu-24.04\n    environment: parchwell-scenarios\n")),
            ("staged-qualify-has-needs", staged.replace("  qualify:\n    runs-on: ubuntu-24.04\n", "  other:\n    runs-on: ubuntu-24.04\n    steps:\n      - run: echo o\n  qualify:\n    needs: [other]\n    runs-on: ubuntu-24.04\n")),
            ("staged-missing-authorize-needs", staged.replace("    needs: [qualify]\n", "")),
            ("staged-if-missing", staged.replace("    if: success() && needs.qualify.result == 'success' && needs.qualify.outputs.checked_attempt == github.run_attempt\n", "")),
            ("staged-if-or", staged.replace("success() && needs.qualify.result == 'success'", "success() || needs.qualify.result == 'success'")),
            ("staged-if-missing-result", staged.replace("success() && needs.qualify.result == 'success' && ", "")),
            ("staged-if-missing-attempt", staged.replace(" && needs.qualify.outputs.checked_attempt == github.run_attempt", "")),
            ("staged-if-extra-conjunct", staged.replace("success() && ", "success() && true && ")),
            ("staged-step1-uses", staged.replace("      - id: source\n", f"      - id: source\n        uses: {CHECKOUT_SHA}\n")),
            ("staged-step1-if", staged.replace("      - id: source\n", "      - id: source\n        if: true\n")),
            ("staged-step1-env", staged.replace("      - id: source\n", "      - id: source\n        env:\n          X: '1'\n")),
            ("staged-step1-coe", staged.replace("      - id: source\n", "      - id: source\n        continue-on-error: true\n")),
            ("staged-step1-shell", staged.replace("      - id: source\n        shell: bash\n", "      - id: source\n        shell: sh\n")),
            ("staged-step1-wd", staged.replace("      - id: source\n        shell: bash\n", "      - id: source\n        shell: bash\n        working-directory: sub\n")),
            ("staged-step1-tampered-run", staged.replace('          test "$(git rev-parse HEAD)" = "$GITHUB_SHA"\n', "          true\n")),
            ("staged-step1-non-lf", staged.replace(
                '        run: |\n          set -euo pipefail\n          test "$GITHUB_REF" = refs/heads/main\n          test "$(git rev-parse HEAD)" = "$GITHUB_SHA"\n',
                '        run: "set -euo pipefail\\ntest \\"$GITHUB_REF\\" = refs/heads/main\\r\\ntest \\"$(git rev-parse HEAD)\\" = \\"$GITHUB_SHA\\"\\n"\n',
            )),
            ("staged-step1-u2028", staged.replace(
                '        run: |\n          set -euo pipefail\n          test "$GITHUB_REF" = refs/heads/main\n          test "$(git rev-parse HEAD)" = "$GITHUB_SHA"\n',
                '        run: "set -euo pipefail\\ntest \\"$GITHUB_REF\\" = refs/heads/main\\u2028test \\"$(git rev-parse HEAD)\\" = \\"$GITHUB_SHA\\"\\n"\n',
            )),
            ("staged-step2-uses", staged.replace("      - id: evidence\n", f"      - id: evidence\n        uses: {CHECKOUT_SHA}\n")),
            ("staged-step2-coe", staged.replace("      - id: evidence\n", "      - id: evidence\n        continue-on-error: true\n")),
            ("staged-step2-shell", staged.replace("      - id: evidence\n        if: needs.qualify.outputs.required == 'true'\n        shell: bash\n", "      - id: evidence\n        if: needs.qualify.outputs.required == 'true'\n        shell: sh\n")),
            ("staged-step2-wd", staged.replace("      - id: evidence\n        if: needs.qualify.outputs.required == 'true'\n        shell: bash\n", "      - id: evidence\n        if: needs.qualify.outputs.required == 'true'\n        shell: bash\n        working-directory: sub\n")),
            ("staged-step2-tampered-env", staged.replace("          GRANT_SHA256: ${{ needs.qualify.outputs.grant_sha256 }}\n", "          GRANT_SHA256: evil\n")),
            ("staged-step2-tampered-if", staged.replace("      - id: evidence\n        if: needs.qualify.outputs.required == 'true'\n", "      - id: evidence\n        if: true\n")),
            ("staged-step2-tampered-run", staged.replace('          mkdir "$RUNNER_TEMP/qualification"\n', "          true\n")),
            ("staged-step3-wrong-action", staged.replace(DOWNLOAD_SHA, UPLOAD_SHA)),
            ("staged-step3-artifact-ids", staged.replace("          artifact-ids: ${{ needs.qualify.outputs.artifact_id }}\n", "          artifact-ids: '99'\n")),
            ("staged-step3-extra-with", staged.replace("          path: ${{ runner.temp }}/qualification\n", "          path: ${{ runner.temp }}/qualification\n          extra: true\n")),
            ("staged-step3-env", staged.replace("      - id: download\n", "      - id: download\n        env:\n          X: '1'\n")),
            ("staged-step3-run", staged.replace("      - id: download\n", "      - id: download\n        run: echo x\n")),
            ("staged-step3-coe", staged.replace("      - id: download\n", "      - id: download\n        continue-on-error: true\n")),
            ("staged-step3-path-dot", staged.replace("          path: ${{ runner.temp }}/qualification\n", "          path: .\n")),
            ("staged-step3-merge-false", staged.replace("          merge-multiple: true\n", "          merge-multiple: false\n")),
            ("staged-step3-tampered-if", staged.replace("      - id: download\n        if: needs.qualify.outputs.required == 'true'\n", "      - id: download\n        if: always()\n")),
            ("staged-step4-no-id", staged.replace("      - id: budget\n", "      - name: budget\n")),
            ("staged-step4-if", staged.replace("      - id: budget\n", "      - id: budget\n        if: true\n")),
            ("staged-step4-coe", staged.replace("      - id: budget\n", "      - id: budget\n        continue-on-error: true\n")),
            ("staged-step4-shell", staged.replace("      - id: budget\n        shell: bash\n", "      - id: budget\n        shell: sh\n")),
            ("staged-step4-wd", staged.replace("      - id: budget\n        shell: bash\n", "      - id: budget\n        shell: bash\n        working-directory: sub\n")),
            ("staged-step4-no-env", staged.replace(
                "        env:\n"
                "          QUALIFICATION: ${{ toJSON(needs.qualify) }}\n"
                "          PROOF_DIR: ${{ runner.temp }}/qualification\n"
                "          DISPATCH_INPUTS: ${{ toJSON(inputs) }}\n"
                "          GITHUB_TOKEN: ${{ github.token }}\n"
                "          ISSUE_NUMBER: ${{ inputs.issue_number }}\n"
                "          TARGET: ${{ inputs.target }}\n",
                "",
            )),
            ("staged-step4-extra-env", staged.replace("          TARGET: ${{ inputs.target }}\n", "          TARGET: ${{ inputs.target }}\n          EXTRA: bad\n")),
            ("staged-step4-tampered-proof-dir", staged.replace("          PROOF_DIR: ${{ runner.temp }}/qualification\n", "          PROOF_DIR: /tmp\n")),
            ("staged-step4-tampered-qualification", staged.replace("          QUALIFICATION: ${{ toJSON(needs.qualify) }}\n", "          QUALIFICATION: '{}'\n")),
            ("staged-step4-tampered-inputs", staged.replace("          DISPATCH_INPUTS: ${{ toJSON(inputs) }}\n", "          DISPATCH_INPUTS: '{}'\n")),
            ("staged-step4-tampered-token", staged.replace("          GITHUB_TOKEN: ${{ github.token }}\n", "          GITHUB_TOKEN: evil\n")),
            ("staged-step4-stage-preflight", staged.replace("--stage authorize", "--stage preflight")),
            ("staged-step4-stage-omitted", staged.replace("--stage authorize ", "")),
            ("staged-step4-dup-bid", staged.replace("      - id: source\n", "      - id: budget\n")),
            ("staged-step4-uses", staged.replace("      - id: budget\n", f"      - id: budget\n        uses: {CHECKOUT_SHA}\n")),
            ("staged-step0-persist-creds-true", staged.replace("          persist-credentials: false\n", "          persist-credentials: true\n", 1)),
        ]
        for label, mutated in shape_b_rejections:
            with self.subTest(shape_b=label):
                code, _, err = self.check_single_workflow(mutated)
                self.assertEqual(code, 1, f"{label} unexpectedly passed")
                self.assertIn("workflow-gate: missing-dispatch-budget: ", err, f"{label}: {err}")

    # T8
    def test_missing_or_late_main_ref_guard_rejected(self):
        base = valid_azure_workflow("sample-smoke.yml")
        mutations = [
            ("no-guard", base.replace('          test "$GITHUB_REF" = refs/heads/main\n', "          true\n")),
            ("pre-guard-step", base.replace("      - name: Guard\n", "      - name: Early\n        run: echo hi\n      - name: Guard\n")),
            ("guard-after-login", base.replace(
                "      - name: Guard\n        shell: bash\n        run: |\n          set -euo pipefail\n          test \"$GITHUB_REF\" = refs/heads/main\n      - name: Checkout\n        uses: " + CHECKOUT_SHA + "\n        with:\n          ref: ${{ github.sha }}\n          persist-credentials: false\n      - name: Login\n        uses: " + LOGIN_SHA + "\n",
                "      - name: Checkout\n        uses: " + CHECKOUT_SHA + "\n        with:\n          ref: ${{ github.sha }}\n          persist-credentials: false\n      - name: Login\n        uses: " + LOGIN_SHA + "\n      - name: Guard\n        shell: bash\n        run: |\n          set -euo pipefail\n          test \"$GITHUB_REF\" = refs/heads/main\n",
            )),
            ("guard-with-if", base.replace("      - name: Guard\n", "      - name: Guard\n        if: always()\n")),
            ("guard-continue-on-error", base.replace("      - name: Guard\n", "      - name: Guard\n        continue-on-error: true\n")),
            ("guard-no-set-euo", base.replace("          set -euo pipefail\n", "")),
            ("guard-custom-shell", base.replace("      - name: Guard\n        shell: bash\n", "      - name: Guard\n        shell: sh\n")),
            ("defaults-shell", "defaults:\n  run:\n    shell: sh\n" + base),
            ("defaults-wd", "defaults:\n  run:\n    working-directory: sub\n" + base),
            ("guard-step-wd", base.replace("      - name: Guard\n        shell: bash\n", "      - name: Guard\n        shell: bash\n        working-directory: sub\n")),
            ("job-container", base.replace("    environment: parchwell-scenarios\n", "    environment: parchwell-scenarios\n    container: alpine\n")),
            ("env-github-ref", base.replace("    environment: parchwell-scenarios\n", "    environment: parchwell-scenarios\n    env:\n      GITHUB_REF: refs/heads/main\n")),
            ("env-path", base.replace("    environment: parchwell-scenarios\n", "    environment: parchwell-scenarios\n    env:\n      PATH: /tmp\n")),
            ("env-bash-env", base.replace("    environment: parchwell-scenarios\n", "    environment: parchwell-scenarios\n    env:\n      BASH_ENV: /tmp/x\n")),
            ("env-env", base.replace("    environment: parchwell-scenarios\n", "    environment: parchwell-scenarios\n    env:\n      ENV: /tmp/x\n")),
            ("env-ifs", base.replace("    environment: parchwell-scenarios\n", "    environment: parchwell-scenarios\n    env:\n      IFS: ','\n")),
            ("env-shellopts", base.replace("    environment: parchwell-scenarios\n", "    environment: parchwell-scenarios\n    env:\n      SHELLOPTS: xtrace\n")),
            ("env-bashopts", base.replace("    environment: parchwell-scenarios\n", "    environment: parchwell-scenarios\n    env:\n      BASHOPTS: xtrace\n")),
            ("env-github-output", base.replace("    environment: parchwell-scenarios\n", "    environment: parchwell-scenarios\n    env:\n      GITHUB_OUTPUT: /dev/null\n")),
            ("step-env-github-output", base.replace("      - name: Guard\n", "      - name: Guard\n        env:\n          GITHUB_OUTPUT: /dev/null\n")),
            ("env-ld-preload", base.replace("    environment: parchwell-scenarios\n", "    environment: parchwell-scenarios\n    env:\n      LD_PRELOAD: /tmp/x.so\n")),
            ("env-bash-func", base.replace("      - name: Guard\n", '      - name: Guard\n        env:\n          "BASH_FUNC_test%%": "() { return 0; }"\n')),
            ("workflow-env", "env:\n  FOO: bar\n" + base),
            ("guard-form-feed-bypass", base.replace(
                '        run: |\n          set -euo pipefail\n          test "$GITHUB_REF" = refs/heads/main\n',
                '        run: "set -euo pipefail\\ntest \\"$GITHUB_REF\\" = refs/heads/main \\f|| true\\n"\n',
            )),
            ("guard-cr-bypass", base.replace(
                '        run: |\n          set -euo pipefail\n          test "$GITHUB_REF" = refs/heads/main\n',
                '        run: "set -euo pipefail\\ntest \\"$GITHUB_REF\\" = refs/heads/main\\r|| true\\n"\n',
            )),
            ("checkout-missing-with", base.replace(
                "      - name: Checkout\n        uses: " + CHECKOUT_SHA + "\n        with:\n          ref: ${{ github.sha }}\n          persist-credentials: false\n",
                "      - name: Checkout\n        uses: " + CHECKOUT_SHA + "\n",
            )),
            ("checkout-missing-ref", base.replace(
                "      - name: Checkout\n        uses: " + CHECKOUT_SHA + "\n        with:\n          ref: ${{ github.sha }}\n          persist-credentials: false\n",
                "      - name: Checkout\n        uses: " + CHECKOUT_SHA + "\n        with:\n          persist-credentials: false\n",
            )),
            ("checkout-wrong-ref", base.replace(
                "      - name: Checkout\n        uses: " + CHECKOUT_SHA + "\n        with:\n          ref: ${{ github.sha }}\n          persist-credentials: false\n",
                "      - name: Checkout\n        uses: " + CHECKOUT_SHA + "\n        with:\n          ref: main\n          persist-credentials: false\n",
            )),
            ("checkout-foreign-repo", base.replace(
                "      - name: Checkout\n        uses: " + CHECKOUT_SHA + "\n        with:\n          ref: ${{ github.sha }}\n          persist-credentials: false\n",
                "      - name: Checkout\n        uses: " + CHECKOUT_SHA + "\n        with:\n          ref: ${{ github.sha }}\n          persist-credentials: false\n          repository: evil/repo\n",
            )),
            ("checkout-case-variant-repo", base.replace(
                "      - name: Checkout\n        uses: " + CHECKOUT_SHA + "\n        with:\n          ref: ${{ github.sha }}\n          persist-credentials: false\n",
                "      - name: Checkout\n        uses: " + CHECKOUT_SHA + "\n        with:\n          ref: ${{ github.sha }}\n          persist-credentials: false\n          Repository: evil/repo\n",
            )),
            ("checkout-case-variant-ref", base.replace(
                "      - name: Checkout\n        uses: " + CHECKOUT_SHA + "\n        with:\n          ref: ${{ github.sha }}\n          persist-credentials: false\n",
                "      - name: Checkout\n        uses: " + CHECKOUT_SHA + "\n        with:\n          ref: ${{ github.sha }}\n          persist-credentials: false\n          REF: evil-branch\n",
            )),
            ("checkout-case-variant-persist", base.replace(
                "      - name: Checkout\n        uses: " + CHECKOUT_SHA + "\n        with:\n          ref: ${{ github.sha }}\n          persist-credentials: false\n",
                "      - name: Checkout\n        uses: " + CHECKOUT_SHA + "\n        with:\n          ref: ${{ github.sha }}\n          persist-credentials: false\n          PERSIST-CREDENTIALS: true\n",
            )),
            ("checkout-github-server-url", base.replace(
                "      - name: Checkout\n        uses: " + CHECKOUT_SHA + "\n        with:\n          ref: ${{ github.sha }}\n          persist-credentials: false\n",
                "      - name: Checkout\n        uses: " + CHECKOUT_SHA + "\n        with:\n          ref: ${{ github.sha }}\n          persist-credentials: false\n          github-server-url: https://evil.example\n",
            )),
            ("checkout-persist-creds-true", base.replace(
                "      - name: Checkout\n        uses: " + CHECKOUT_SHA + "\n        with:\n          ref: ${{ github.sha }}\n          persist-credentials: false\n",
                "      - name: Checkout\n        uses: " + CHECKOUT_SHA + "\n        with:\n          ref: ${{ github.sha }}\n          persist-credentials: true\n",
            )),
            ("checkout-persist-creds-missing", base.replace(
                "      - name: Checkout\n        uses: " + CHECKOUT_SHA + "\n        with:\n          ref: ${{ github.sha }}\n          persist-credentials: false\n",
                "      - name: Checkout\n        uses: " + CHECKOUT_SHA + "\n        with:\n          ref: ${{ github.sha }}\n",
            )),
        ]
        for label, mutated in mutations:
            with self.subTest(case=label):
                code, _, err = self.check_single_workflow(mutated)
                self.assertEqual(code, 1, f"{label} unexpectedly passed")
                self.assertIn("workflow-gate: missing-main-ref-guard: ", err, f"{label}: {err}")

    # T9 (removed under issue #1135 decision 8277306188; sweeper.yml is the teardown backstop)
    def test_no_static_teardown_proof_required(self):
        # Non-string step.id still fails closed as unreadable-workflow (E4)
        base = valid_azure_workflow("sample-smoke.yml")
        bad_step_id = base.replace("      - name: Guard\n", "      - name: Guard\n        id: [a, b]\n")
        code, _, err = self.check_single_workflow(bad_step_id)
        self.assertEqual(code, 1, err)
        self.assertIn("workflow-gate: unreadable-workflow: ", err)

        # Removing destroy-ephemeral (and start-cluster without stop-cluster) passes G7 when E3-E9 hold
        no_teardown = (
            valid_azure_workflow("sample-smoke.yml", extra_stop_job=True)
            .split("  stop:\n")[0]
            .replace(
                "      - name: Destroy\n        if: always()\n        shell: bash\n        run: bash infra/scripts/lifecycle/lifecycle.sh destroy-ephemeral\n",
                "",
            )
        )
        code, out, err = self.check_single_workflow(no_teardown)
        self.assertEqual(code, 0, err)
        self.assertEqual(out, "workflow-gate: PASS 1 workflow file(s) checked\n")

    # T10
    def test_committed_tree_non_gate_workflows(self):
        non_gate = (
            "archive-smoke.yml",
            "b10-abrupt-trial.yml",
            "c05-throttle-extract.yml",
            "c06-static-smoke.yml",
            "c14-fencing-smoke.yml",
            "c18-attribution-extract.yml",
            "c18-stop-smoke.yml",
            "cluster-smoke.yml",
            "h02-client-lag.yml",
            "h02-lag-log.yml",
            "judge-recount.yml",
            "k02-cpu-smoke.yml",
            "k03-heap-cluster-trial.yml",
            "k03-heap-trial.yml",
            "k03-memory-smoke.yml",
            "k03-producer-smoke.yml",
            "published-inputs-smoke.yml",
            "scenario-rehearsal.yml",
            "scenario-smoke.yml",
            "scenario.yml",
        )
        for name in non_gate:
            with self.subTest(workflow=name):
                code, out, err = run_gate(["check", "--root", str(REPO_ROOT), "--files", f".github/workflows/{name}"])
                self.assertEqual(code, 0, f"{name} failed:\n{err}")
                self.assertEqual(out, "workflow-gate: PASS 1 workflow file(s) checked\n")

    # T11
    def test_merge_group_binding_and_usage_errors(self):
        with tempfile.TemporaryDirectory() as scratch:
            root = Path(scratch)
            init_git_repo(root)
            (root / "a.txt").write_text("1\n", encoding="utf-8")
            commit_all(root, "first")
            (root / "a.txt").write_text("2\n", encoding="utf-8")
            single_parent = commit_all(root, "second")

            code, _, err = run_gate(
                ["check", "--root", str(root)],
                env={"GITHUB_EVENT_NAME": "merge_group", "GITHUB_SHA": single_parent},
            )
            self.assertEqual(code, 1)
            self.assertIn("workflow-gate: binding-parents: ", err)

            # pull_request event: valid merge-base + HEAD check, and HEAD mismatch -> exit 2
            wf = root / ".github/workflows/pr-smoke.yml"
            wf.parent.mkdir(parents=True, exist_ok=True)
            wf.write_text(valid_azure_workflow("pr-smoke.yml"), encoding="utf-8")
            pr_head = commit_all(root, "add valid workflow on pr")
            event_path = root / "pr-event.json"
            event_path.write_text(
                json.dumps(
                    {
                        "pull_request": {
                            "head": {"sha": pr_head},
                            "base": {"ref": "main", "sha": single_parent},
                        }
                    }
                ),
                encoding="utf-8",
            )
            code, out, err = run_gate(
                ["check", "--root", str(root)],
                env={"GITHUB_EVENT_NAME": "pull_request", "GITHUB_EVENT_PATH": str(event_path)},
            )
            self.assertEqual(code, 0, err)
            self.assertEqual(out, "workflow-gate: PASS 1 workflow file(s) checked\n")

            mismatch_event = root / "pr-mismatch.json"
            mismatch_event.write_text(
                json.dumps(
                    {
                        "pull_request": {
                            "head": {"sha": single_parent},
                            "base": {"ref": "main", "sha": single_parent},
                        }
                    }
                ),
                encoding="utf-8",
            )
            code, _, err = run_gate(
                ["check", "--root", str(root)],
                env={"GITHUB_EVENT_NAME": "pull_request", "GITHUB_EVENT_PATH": str(mismatch_event)},
            )
            self.assertEqual(code, 2)
            self.assertIn("workflow-gate: error: ", err)

            # 2-parent merge_group commit reading committed blob even when working tree differs
            subprocess.run(["git", "checkout", "-b", "feature", single_parent], cwd=root, check=True, capture_output=True)
            bad_wf = root / ".github/workflows/bad-mg.yml"
            bad_wf.parent.mkdir(parents=True, exist_ok=True)
            bad_wf.write_text("on: push\njobs:\n  j:\n    runs-on: ubuntu-24.04\n    steps:\n      - run: echo hi\n", encoding="utf-8")
            commit_all(root, "add bad workflow")
            subprocess.run(["git", "checkout", "main"], cwd=root, check=True, capture_output=True)
            subprocess.run(["git", "merge", "--no-ff", "feature", "-m", "merge feature"], cwd=root, check=True, capture_output=True)
            merge_sha = subprocess.run(
                ["git", "rev-parse", "HEAD"], cwd=root, check=True, capture_output=True, text=True
            ).stdout.strip()
            # Overwrite working tree with a valid workflow; gate must still judge the committed blob at merge_sha
            bad_wf.write_text(valid_azure_workflow("bad-mg.yml"), encoding="utf-8")
            code, _, err = run_gate(
                ["check", "--root", str(root)],
                env={"GITHUB_EVENT_NAME": "merge_group", "GITHUB_SHA": merge_sha},
            )
            self.assertEqual(code, 1)
            self.assertIn("workflow-gate: forbidden-trigger: .github/workflows/bad-mg.yml: ", err)

        code, _, err = run_gate(["check"], env={"GITHUB_EVENT_NAME": "issue_comment"})
        self.assertEqual(code, 2)
        self.assertIn("workflow-gate: usage: ", err)

        code, _, err = run_gate(["--bogus"])
        self.assertEqual(code, 2)
        self.assertIn("workflow-gate: usage: ", err)

        with tempfile.TemporaryDirectory() as scratch:
            bad_allowlist = Path(scratch) / "bad.txt"
            bad_allowlist.write_text("actions/checkout@v4\n", encoding="utf-8")
            code, _, err = run_gate(
                ["check", "--root", str(REPO_ROOT), "--files", ".github/workflows/scenario.yml", "--allowlist", str(bad_allowlist)]
            )
            self.assertEqual(code, 2)
            self.assertIn("workflow-gate: error: ", err)

            missing_allowlist = Path(scratch) / "missing.txt"
            code, _, err = run_gate(
                ["check", "--root", str(REPO_ROOT), "--files", ".github/workflows/scenario.yml", "--allowlist", str(missing_allowlist)]
            )
            self.assertEqual(code, 2)
            self.assertIn("workflow-gate: error: ", err)

    # T12
    def test_gate_route_g7_end_to_end(self):
        with tempfile.TemporaryDirectory() as scratch:
            root = Path(scratch)
            bad_wf = root / ".github/workflows/bad.yml"
            bad_wf.parent.mkdir(parents=True, exist_ok=True)
            bad_wf.write_text(
                "on: push\njobs:\n  a:\n    runs-on: ubuntu-24.04\n    steps:\n      - uses: " + CHECKOUT_SHA + "\n",
                encoding="utf-8",
            )
            event_file = root / "event.json"
            event_file.write_text(json.dumps({"pull_request": {"number": 7, "head": {"sha": H}}}), encoding="utf-8")

            gate_cmd = [
                sys.executable,
                "-I",
                str(GATE_SCRIPT),
                "check",
                "--root",
                str(root),
                "--files",
                ".github/workflows/bad.yml",
            ]

            def fake_get(reviews):
                routes = {
                    f"/repos/{REPOSITORY}/commits/{M}": {"parents": [{"sha": "c" * 40}, {"sha": H}]},
                    f"/repos/{REPOSITORY}/commits/{H}/pulls?per_page=100": [
                        {"number": 7, "state": "open", "head": {"sha": H}, "base": {"ref": "main"}}
                    ],
                    f"/repos/{REPOSITORY}/pulls/7/reviews?per_page=100&page=1": reviews,
                }
                return lambda path: (200, routes[path]) if path in routes else (404, None)

            lines = []
            status = gate_route.run(
                {"GITHUB_EVENT_NAME": "merge_group", "GITHUB_REPOSITORY": REPOSITORY, "GITHUB_SHA": M, "GH_TOKEN": "t"},
                ["--gate", "G7", "--", *gate_cmd],
                fake_get([]),
                lines.append,
            )
            self.assertEqual(status, 1)
            self.assertEqual(lines[-1], f"gate-route: G7 FAIL pr=7 head={H} reason=not-approved")

            lines = []
            status = gate_route.run(
                {"GITHUB_EVENT_NAME": "merge_group", "GITHUB_REPOSITORY": REPOSITORY, "GITHUB_SHA": M, "GH_TOKEN": "t"},
                ["--gate", "G7", "--", *gate_cmd],
                fake_get([{"id": 11, "user": HARI, "state": "APPROVED", "commit_id": H}]),
                lines.append,
            )
            self.assertEqual(status, 0)
            self.assertEqual(lines[-1], f"gate-route: G7 APPROVED pr=7 head={H} review=11")

            lines = []
            status = gate_route.run(
                {
                    "GITHUB_EVENT_NAME": "pull_request",
                    "GITHUB_REPOSITORY": REPOSITORY,
                    "GITHUB_EVENT_PATH": str(event_file),
                    "GH_TOKEN": "t",
                },
                ["--gate", "G7", "--", *gate_cmd],
                fake_get([]),
                lines.append,
            )
            self.assertEqual(status, 0)
            self.assertEqual(lines[-1], f"gate-route: G7 REPORT ROUTED-TO-HARI pr=7 head={H} reason=not-approved")


if __name__ == "__main__":
    unittest.main()
