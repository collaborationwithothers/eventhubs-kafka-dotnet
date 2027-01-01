"""Offline unit tests for Gate G7 (scripts/workflow-gate.py).

Covers T1 through T12 of the approved issue #1135 PR 2 (workflow-gate) plan
plus the security-hardening tightenings adopted in Approval 8254940414.
No test makes a network call.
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
            ("checkout-path", base.replace("          ref: ${{ github.sha }}\n", "          ref: ${{ github.sha }}\n          path: sub\n")),
            ("checkout-repo", base.replace("          ref: ${{ github.sha }}\n", "          ref: ${{ github.sha }}\n          repository: evil/repo\n")),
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
            ("shape-a-persist-creds-true", base.replace("          ref: ${{ github.sha }}\n", "          ref: ${{ github.sha }}\n          persist-credentials: true\n")),
            ("shape-a-bad-github-token", base.replace("          GITHUB_TOKEN: ${{ github.token }}\n", "          GITHUB_TOKEN: evil\n")),
            ("shape-a-dup-step-id", base.replace("      - name: Checkout\n", "      - name: Checkout\n        id: budget\n")),
            ("shape-a-step1-uses", base.replace("        id: budget\n", f"        id: budget\n        uses: {CHECKOUT_SHA}\n")),
            ("shape-a-with0-extra-key", base.replace("          ref: ${{ github.sha }}\n", "          ref: ${{ github.sha }}\n          fetch-depth: 0\n")),
            ("shape-a-run-u2028", base.replace(
                '        run: python3 -I scripts/dispatch-budget-gate.py --workflow sample-smoke.yml --issue-number "$ISSUE_NUMBER" --github-output "$GITHUB_OUTPUT" --step-summary "$GITHUB_STEP_SUMMARY"\n',
                '        run: "python3 -I scripts/dispatch-budget-gate.py --workflow sample-smoke.yml --issue-number \\"$ISSUE_NUMBER\\" --github-output \\"$GITHUB_OUTPUT\\" --step-summary \\"$GITHUB_STEP_SUMMARY\\"\\u2028true"\n',
            )),
            ("shape-a-run-trailing-u2028", base.replace(
                '        run: python3 -I scripts/dispatch-budget-gate.py --workflow sample-smoke.yml --issue-number "$ISSUE_NUMBER" --github-output "$GITHUB_OUTPUT" --step-summary "$GITHUB_STEP_SUMMARY"\n',
                '        run: "python3 -I scripts/dispatch-budget-gate.py --workflow sample-smoke.yml --issue-number \\"$ISSUE_NUMBER\\" --github-output \\"$GITHUB_OUTPUT\\" --step-summary \\"$GITHUB_STEP_SUMMARY\\"\\u2028"\n',
            )),
            ("shape-a-wrong-step-count", base.replace("      - name: Checkout\n", "      - name: Extra\n        run: echo x\n      - name: Checkout\n")),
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
            ("staged-step0-persist-creds-true", staged.replace("          persist-credentials: false\n", "          persist-credentials: true\n")),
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
                "      - name: Guard\n        shell: bash\n        run: |\n          set -euo pipefail\n          test \"$GITHUB_REF\" = refs/heads/main\n      - name: Checkout\n        uses: " + CHECKOUT_SHA + "\n      - name: Login\n        uses: " + LOGIN_SHA + "\n",
                "      - name: Checkout\n        uses: " + CHECKOUT_SHA + "\n      - name: Login\n        uses: " + LOGIN_SHA + "\n      - name: Guard\n        shell: bash\n        run: |\n          set -euo pipefail\n          test \"$GITHUB_REF\" = refs/heads/main\n",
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
        ]
        for label, mutated in mutations:
            with self.subTest(case=label):
                code, _, err = self.check_single_workflow(mutated)
                self.assertEqual(code, 1, f"{label} unexpectedly passed")
                self.assertIn("workflow-gate: missing-main-ref-guard: ", err, f"{label}: {err}")

    # T9
    def test_missing_or_weakened_teardown_guard_rejected(self):
        base = valid_azure_workflow("sample-smoke.yml", extra_stop_job=True)
        code, _, err = self.check_single_workflow(base)
        self.assertEqual(code, 0, err)

        mutations = [
            ("no-destroy", base.replace("      - name: Destroy\n        if: always()\n        shell: bash\n        run: bash infra/scripts/lifecycle/lifecycle.sh destroy-ephemeral\n", "")),
            ("destroy-no-always", base.replace("      - name: Destroy\n        if: always()\n", "      - name: Destroy\n        if: success()\n")),
            ("destroy-false-and-always", base.replace("      - name: Destroy\n        if: always()\n", "      - name: Destroy\n        if: false && always()\n")),
            ("destroy-paren-false-and-always", base.replace("      - name: Destroy\n        if: always()\n", "      - name: Destroy\n        if: (false) && always()\n")),
            ("destroy-not-always", base.replace("      - name: Destroy\n        if: always()\n", "      - name: Destroy\n        if: '!always()'\n")),
            ("destroy-always-eq-false", base.replace("      - name: Destroy\n        if: always()\n", "      - name: Destroy\n        if: always() == false\n")),
            ("destroy-quoted-always", base.replace("      - name: Destroy\n        if: always()\n", "      - name: Destroy\n        if: \"'always()' == 'never'\"\n")),
            ("destroy-always-and-success", base.replace("      - name: Destroy\n        if: always()\n", "      - name: Destroy\n        if: always() && success()\n")),
            ("destroy-always-and-failure", base.replace("      - name: Destroy\n        if: always()\n", "      - name: Destroy\n        if: always() && failure()\n")),
            ("destroy-always-and-cancelled", base.replace("      - name: Destroy\n        if: always()\n", "      - name: Destroy\n        if: always() && cancelled()\n")),
            ("destroy-always-and-workload-outcome", base.replace(
                "      - name: Apply\n",
                "      - name: Apply\n        id: apply\n",
            ).replace("      - name: Destroy\n        if: always()\n", "      - name: Destroy\n        if: always() && steps.apply.outcome == 'success'\n")),
            ("destroy-always-and-unknown-step-outcome", base.replace("      - name: Destroy\n        if: always()\n", "      - name: Destroy\n        if: always() && steps.nope.outcome == 'success'\n")),
            ("destroy-always-and-arbitrary-expr", base.replace("      - name: Destroy\n        if: always()\n", "      - name: Destroy\n        if: always() && env.SKIP != 'true'\n")),
            ("destroy-always-or-false", base.replace("      - name: Destroy\n        if: always()\n", "      - name: Destroy\n        if: always() || false\n")),
            ("destroy-continue-on-error", base.replace("      - name: Destroy\n        if: always()\n", "      - name: Destroy\n        if: always()\n        continue-on-error: true\n")),
            ("destroy-custom-shell", base.replace("      - name: Destroy\n        if: always()\n        shell: bash\n", "      - name: Destroy\n        if: always()\n        shell: sh\n")),
            ("defaults-shell", "defaults:\n  run:\n    shell: sh\n" + base),
            ("defaults-wd", "defaults:\n  run:\n    working-directory: sub\n" + base),
            ("destroy-step-wd", base.replace("      - name: Destroy\n        if: always()\n        shell: bash\n", "      - name: Destroy\n        if: always()\n        shell: bash\n        working-directory: sub\n")),
            ("job-container", base.replace("    environment: parchwell-scenarios\n", "    environment: parchwell-scenarios\n    container: alpine\n")),
            ("env-path", base.replace("    environment: parchwell-scenarios\n", "    environment: parchwell-scenarios\n    env:\n      PATH: /tmp\n")),
            ("env-bashopts", base.replace("    environment: parchwell-scenarios\n", "    environment: parchwell-scenarios\n    env:\n      BASHOPTS: xtrace\n")),
            ("env-bash-func", base.replace("      - name: Destroy\n", '      - name: Destroy\n        env:\n          "BASH_FUNC_bash%%": "() { return 0; }"\n')),
            ("workflow-env", "env:\n  FOO: bar\n" + base),
            ("destroy-before-apply", base.replace(
                "      - name: Apply\n        shell: bash\n        run: bash infra/scripts/lifecycle/lifecycle.sh apply-ephemeral\n      - name: Destroy\n        if: always()\n        shell: bash\n        run: bash infra/scripts/lifecycle/lifecycle.sh destroy-ephemeral\n",
                "      - name: Destroy\n        if: always()\n        shell: bash\n        run: bash infra/scripts/lifecycle/lifecycle.sh destroy-ephemeral\n      - name: Apply\n        shell: bash\n        run: bash infra/scripts/lifecycle/lifecycle.sh apply-ephemeral\n",
            )),
            ("start-without-stop", base.split("  stop:\n")[0]),
            ("stop-job-false-if", base.replace("    if: always() && needs.authorize.result == 'success'", "    if: always() && false && needs.authorize.result == 'success'")),
            ("stop-job-always-and-success", base.replace("    if: always() && needs.authorize.result == 'success'", "    if: always() && success() && needs.authorize.result == 'success'")),
            ("stop-job-always-and-azure-needs-result", base.replace("    if: always() && needs.authorize.result == 'success'", "    if: always() && needs.run.result == 'success' && needs.authorize.result == 'success'")),
            ("stop-job-always-and-unknown-needs-result", base.replace("    if: always() && needs.authorize.result == 'success'", "    if: always() && needs.nope.result == 'success' && needs.authorize.result == 'success'")),
            ("stop-job-always-and-arbitrary-expr", base.replace("    if: always() && needs.authorize.result == 'success'", "    if: always() && env.SKIP != 'true' && needs.authorize.result == 'success'")),
            ("stop-job-no-always", base.replace("    if: always() && needs.authorize.result == 'success'", "    if: needs.authorize.result == 'success'")),
            ("stop-job-no-stop-step", base.replace("bash infra/scripts/lifecycle/lifecycle.sh stop-cluster", "echo nope")),
            ("stop-job-custom-shell", base.replace("      - name: Stop cluster\n        if: always()\n        shell: bash\n", "      - name: Stop cluster\n        if: always()\n        shell: sh\n")),
            ("stop-job-step-wd", base.replace("      - name: Stop cluster\n        if: always()\n        shell: bash\n", "      - name: Stop cluster\n        if: always()\n        shell: bash\n        working-directory: sub\n")),
            ("stop-job-container", base.replace("    environment: parchwell-sweeper\n", "    environment: parchwell-sweeper\n    container: alpine\n")),
            ("stop-job-apply-ephemeral", base.replace("      - name: Stop cluster\n", "      - name: Bad apply\n        shell: bash\n        run: bash infra/scripts/lifecycle/lifecycle.sh apply-ephemeral\n      - name: Stop cluster\n")),
            ("workload-phase-after-destroy", base.replace(
                "        run: bash infra/scripts/lifecycle/lifecycle.sh destroy-ephemeral\n",
                "        run: bash infra/scripts/lifecycle/lifecycle.sh destroy-ephemeral\n      - name: Late workload\n        shell: bash\n        run: bash infra/scripts/phase/phase.sh run\n",
            )),
        ]
        for label, mutated in mutations:
            with self.subTest(case=label):
                code, _, err = self.check_single_workflow(mutated)
                self.assertEqual(code, 1, f"{label} unexpectedly passed")
                self.assertIn("workflow-gate: missing-teardown-guard: ", err, f"{label}: {err}")

        # Post-destroy report and cleanup-* phase.sh subcommands remain allowed after destroy-ephemeral
        post_destroy_ok = base.replace(
            "        run: bash infra/scripts/lifecycle/lifecycle.sh destroy-ephemeral\n",
            "        run: bash infra/scripts/lifecycle/lifecycle.sh destroy-ephemeral\n"
            "      - name: Report\n"
            "        shell: bash\n"
            "        run: bash infra/scripts/phase/phase.sh report\n"
            "      - name: Cleanup\n"
            "        shell: bash\n"
            "        run: bash infra/scripts/phase/phase.sh cleanup-extra\n",
        )
        code, _, err = self.check_single_workflow(post_destroy_ok)
        self.assertEqual(code, 0, err)

        # Additional unmasked teardown-predicate tests covering Round 5 P1 #1-#4:
        no_start_base = valid_azure_workflow("sample-smoke.yml", extra_stop_job=False)
        same_job_stop_base = no_start_base.replace(
            "      - name: Apply\n",
            "      - name: Start\n"
            "        id: start\n"
            "        shell: bash\n"
            "        run: |\n"
            "          set -euo pipefail\n"
            "          printf 'attempted=true\\n' >> \"$GITHUB_OUTPUT\"\n"
            "          bash infra/scripts/lifecycle/lifecycle.sh start-cluster\n"
            "      - name: Apply\n",
        ).replace(
            "        run: bash infra/scripts/lifecycle/lifecycle.sh destroy-ephemeral\n",
            "        run: bash infra/scripts/lifecycle/lifecycle.sh destroy-ephemeral\n"
            "      - name: Stop\n"
            "        id: stop_step\n"
            "        if: always() && (steps.start.outputs.attempted == 'true')\n"
            "        shell: bash\n"
            "        run: bash infra/scripts/lifecycle/lifecycle.sh stop-cluster\n",
        )
        code, _, err = self.check_single_workflow(same_job_stop_base)
        self.assertEqual(code, 0, err)

        # Positive: sweeper stop job needing only authorize (unmasks job_id != "authorize")
        sweeper_authorize_only = base.replace(
            "      - name: Start cluster\n        shell: bash\n        run: bash infra/scripts/lifecycle/lifecycle.sh start-cluster\n",
            "",
        ).replace("  stop:\n    needs: [authorize, run]\n", "  stop:\n    needs: [authorize]\n")
        code, _, err = self.check_single_workflow(sweeper_authorize_only)
        self.assertEqual(code, 0, err)

        # Downstream non-sweeper stop job (exercises check_teardown_guard downstream path directly)
        downstream_non_sweeper_base = base.replace("    environment: parchwell-sweeper\n", "").replace(
            "      - name: Stop cluster\n",
            "      - name: Destroy stop job\n"
            "        if: always()\n"
            "        shell: bash\n"
            "        run: bash infra/scripts/lifecycle/lifecycle.sh destroy-ephemeral\n"
            "      - name: Stop cluster\n",
        )
        code, _, err = self.check_single_workflow(downstream_non_sweeper_base)
        self.assertEqual(code, 0, err)

        extra_teardown_rejections = [
            # pre_workload_step_ids: apply-ephemeral alone (no start-cluster)
            ("apply-only-workload-outcome", no_start_base.replace(
                "      - name: Apply\n",
                "      - name: Apply\n        id: apply\n",
            ).replace("      - name: Destroy\n        if: always()\n", "      - name: Destroy\n        if: always() && steps.apply.outcome == 'success'\n")),
            # pre_workload_step_ids: start-cluster alone (before apply-ephemeral)
            ("start-cluster-outcome-on-destroy", base.replace(
                "      - name: Start cluster\n",
                "      - name: Start cluster\n        id: start\n",
            ).replace("      - name: Destroy\n        if: always()\n", "      - name: Destroy\n        if: always() && steps.start.outcome == 'success'\n")),
            # pre_workload_step_ids: duplicate step id shadowed after apply-ephemeral
            ("duplicate-step-id-shadow", no_start_base.replace(
                "      - name: Guard\n",
                "      - name: Guard\n        id: dup\n",
            ).replace(
                "      - name: Destroy\n        if: always()\n",
                "      - name: Work\n        id: dup\n        run: exit 1\n      - name: Destroy\n        if: always() && steps.dup.outcome == 'success'\n",
            )),
            # pre_workload_step_ids: pre-workload step with continue-on-error: true
            ("pre-step-continue-on-error", no_start_base.replace(
                "      - name: Apply\n",
                "      - name: Pre\n        id: pre\n        continue-on-error: true\n        run: exit 1\n      - name: Apply\n",
            ).replace("      - name: Destroy\n        if: always()\n", "      - name: Destroy\n        if: always() && steps.pre.outcome == 'success'\n")),
            # pre_workload_step_ids: pre-workload step with mismatched if
            ("pre-step-mismatched-if", no_start_base.replace(
                "      - name: Apply\n",
                "      - name: Pre\n        id: pre\n        if: false\n        run: echo skip\n      - name: Apply\n",
            ).replace("      - name: Destroy\n        if: always()\n", "      - name: Destroy\n        if: always() && steps.pre.outcome == 'success'\n")),
            # pre_workload_step_ids: apply-ephemeral with if: always()
            ("apply-with-always-if", no_start_base.replace(
                "      - name: Guard\n",
                "      - name: Guard\n        id: guard\n",
            ).replace(
                "      - name: Apply\n",
                "      - name: Apply\n        if: always()\n",
            ).replace("      - name: Destroy\n        if: always()\n", "      - name: Destroy\n        if: always() && steps.guard.outcome == 'success'\n")),
            # allow_attempted_flags=False on destroy-ephemeral
            ("attempted-flag-on-destroy", same_job_stop_base.replace(
                "      - name: Destroy\n        if: always()\n",
                "      - name: Destroy\n        if: always() && (steps.start.outputs.attempted == 'true')\n",
            )),
            # allow_attempted_flags=False on parchwell-sweeper stop job
            ("attempted-flag-on-sweeper-stop", base.replace(
                "      - name: Stop cluster\n        if: always()\n",
                "      - name: Stop cluster\n        id: stop_s\n        if: always() && (steps.stop_s.outputs.attempted == 'true')\n",
            )),
            # is_valid_attempted_flag_group: empty parens
            ("attempted-flag-empty-parens", same_job_stop_base.replace(
                "if: always() && (steps.start.outputs.attempted == 'true')",
                "if: always() && ()",
            )),
            # is_valid_attempted_flag_group: non-outputting guard step
            ("attempted-flag-non-outputting-step", same_job_stop_base.replace(
                "      - name: Guard\n",
                "      - name: Guard\n        id: guard\n",
            ).replace(
                "if: always() && (steps.start.outputs.attempted == 'true')",
                "if: always() && (steps.guard.outputs.attempted == 'true')",
            )),
            # is_valid_attempted_flag_group: self-referencing stop step
            ("attempted-flag-self-step", same_job_stop_base.replace(
                "if: always() && (steps.start.outputs.attempted == 'true')",
                "if: always() && (steps.stop_step.outputs.attempted == 'true')",
            )),
            # stop_after ordering: apply-cluster step placed after same-job stop-cluster
            ("attempted-flag-later-step", same_job_stop_base.replace(
                "if: always() && (steps.start.outputs.attempted == 'true')",
                "if: always() && (steps.start.outputs.attempted == 'true' || steps.later.outputs.attempted == 'true')",
            ) + (
                "      - name: Later\n"
                "        id: later\n"
                "        shell: bash\n"
                "        run: |\n"
                "          set -euo pipefail\n"
                "          printf 'attempted=true\\n' >> \"$GITHUB_OUTPUT\"\n"
                "          bash infra/scripts/lifecycle/lifecycle.sh apply-cluster\n"
            )),
            # step_writes_attempted_before_lifecycle: bash if false control flow
            ("attempted-flag-if-false-control-flow", same_job_stop_base.replace(
                "          set -euo pipefail\n          printf 'attempted=true\\n' >> \"$GITHUB_OUTPUT\"\n          bash infra/scripts/lifecycle/lifecycle.sh start-cluster\n",
                "          set -euo pipefail\n          if false; then\n            printf 'attempted=true\\n' >> \"$GITHUB_OUTPUT\"\n          fi\n          bash infra/scripts/lifecycle/lifecycle.sh start-cluster\n",
            )),
            # step_writes_attempted_before_lifecycle: GITHUB_OUTPUT=/dev/null in run
            ("attempted-flag-github-output-devnull-run", same_job_stop_base.replace(
                "          set -euo pipefail\n",
                "          set -euo pipefail\n          GITHUB_OUTPUT=/dev/null\n",
            )),
            # check_teardown_guard: GITHUB_OUTPUT in env
            ("attempted-flag-github-output-env", same_job_stop_base.replace(
                "      - name: Start\n",
                "      - name: Start\n        env:\n          GITHUB_OUTPUT: /dev/null\n",
            )),
            # step_writes_attempted_before_lifecycle: mid-line CR in run
            ("attempted-flag-cr-run", same_job_stop_base.replace(
                "        run: |\n          set -euo pipefail\n          printf 'attempted=true\\n' >> \"$GITHUB_OUTPUT\"\n          bash infra/scripts/lifecycle/lifecycle.sh start-cluster\n",
                '        run: "set -euo pipefail\\nprintf \'attempted=true\\\\n\' >> \\"$GITHUB_OUTPUT\\"\\r\\nbash infra/scripts/lifecycle/lifecycle.sh start-cluster\\n"\n',
            )),
            # step_writes_attempted_before_lifecycle: trailing CR at end of run (unmasks strip(" \t\n"))
            ("attempted-flag-trailing-cr-run", same_job_stop_base.replace(
                "        run: |\n          set -euo pipefail\n          printf 'attempted=true\\n' >> \"$GITHUB_OUTPUT\"\n          bash infra/scripts/lifecycle/lifecycle.sh start-cluster\n",
                '        run: "set -euo pipefail\\nprintf \'attempted=true\\\\n\' >> \\"$GITHUB_OUTPUT\\"\\nbash infra/scripts/lifecycle/lifecycle.sh start-cluster\\r"\n',
            )),
            # check_teardown_guard: job-level GITHUB_OUTPUT in env
            ("job-level-github-output-env", same_job_stop_base.replace(
                "    environment: parchwell-scenarios\n",
                "    environment: parchwell-scenarios\n    env:\n      GITHUB_OUTPUT: /dev/null\n",
            )),
            # pre_workload_step_ids: apply-ephemeral with failure() / cancelled() in if
            ("apply-with-failure-if", no_start_base.replace(
                "      - name: Guard\n",
                "      - name: Guard\n        id: guard\n",
            ).replace(
                "      - name: Apply\n",
                "      - name: Apply\n        if: failure()\n",
            ).replace("      - name: Destroy\n        if: always()\n", "      - name: Destroy\n        if: always() && steps.guard.outcome == 'success'\n")),
            ("apply-with-cancelled-if", no_start_base.replace(
                "      - name: Guard\n",
                "      - name: Guard\n        id: guard\n",
            ).replace(
                "      - name: Apply\n",
                "      - name: Apply\n        if: cancelled()\n",
            ).replace("      - name: Destroy\n        if: always()\n", "      - name: Destroy\n        if: always() && steps.guard.outcome == 'success'\n")),
            # pre_workload_step_ids: workload phase.sh before dummy apply-ephemeral
            ("phase-run-before-dummy-apply", no_start_base.replace(
                "      - name: Apply\n",
                "      - name: Work\n        id: work\n        shell: bash\n        run: bash infra/scripts/phase/phase.sh run\n      - name: Apply\n        if: false\n",
            ).replace("      - name: Destroy\n        if: always()\n", "      - name: Destroy\n        if: always() && steps.work.outcome == 'success'\n")),
            # pre_workload_step_ids: workload phase.sh with if: always() after apply-ephemeral
            ("phase-run-always-after-apply", no_start_base.replace(
                "      - name: Guard\n",
                "      - name: Guard\n        id: guard\n",
            ).replace(
                "      - name: Destroy\n        if: always()\n",
                "      - name: Work\n        if: always()\n        shell: bash\n        run: bash infra/scripts/phase/phase.sh run\n      - name: Destroy\n        if: always() && steps.guard.outcome == 'success'\n",
            )),
            # pre_workload_step_ids: apply-cluster with if: always() (uses base so downstream stop covers apply-cluster)
            ("apply-cluster-with-always-if", base.replace(
                "      - name: Guard\n",
                "      - name: Guard\n        id: guard\n",
            ).replace(
                "      - name: Apply\n",
                "      - name: ApplyCluster\n        if: always()\n        shell: bash\n        run: bash infra/scripts/lifecycle/lifecycle.sh apply-cluster\n      - name: Apply\n",
            ).replace("      - name: Destroy\n        if: always()\n", "      - name: Destroy\n        if: always() && steps.guard.outcome == 'success'\n")),
            # job_has_matching_output_gate: forged helper trying run_batch_stop / run_full_c3 alias without resolve-dispatch
            ("forged-helper-batch-stop-alias", base.replace(
                "  run:\n    needs: [authorize]\n    if: needs.authorize.outputs.authorized_attempt == github.run_attempt\n",
                "  helper:\n    needs: [authorize]\n    runs-on: ubuntu-24.04\n    outputs:\n      run_batch: 'true'\n      run_batch_stop: 'false'\n    steps:\n      - run: echo forged\n"
                "  run:\n    needs: [authorize, helper]\n    if: needs.authorize.outputs.authorized_attempt == github.run_attempt && needs.helper.outputs.run_batch == 'true'\n",
            ).replace(
                "  stop:\n    needs: [authorize, run]\n    if: always() && needs.authorize.result == 'success'",
                "  stop:\n    needs: [authorize, helper, run]\n    if: always() && needs.helper.outputs.run_batch_stop == 'true' && needs.authorize.result == 'success'",
            )),
            ("forged-helper-full-c3-alias", base.replace(
                "  run:\n    needs: [authorize]\n    if: needs.authorize.outputs.authorized_attempt == github.run_attempt\n",
                "  helper:\n    needs: [authorize]\n    runs-on: ubuntu-24.04\n    outputs:\n      run_probe: 'true'\n      run_full_c3: 'false'\n    steps:\n      - run: echo forged\n"
                "  run:\n    needs: [authorize, helper]\n    if: needs.authorize.outputs.authorized_attempt == github.run_attempt && needs.helper.outputs.run_probe == 'true'\n",
            ).replace(
                "  stop:\n    needs: [authorize, run]\n    if: always() && needs.authorize.result == 'success'",
                "  stop:\n    needs: [authorize, helper, run]\n    if: always() && needs.helper.outputs.run_full_c3 == 'true' && needs.authorize.result == 'success'",
            )),
            # is_unskippable_non_azure_prereq: empty azure_needed_by_stop with helper.result == 'success'
            ("stop-job-empty-azure-needed-helper-result", base.replace(
                "      - name: Start cluster\n        shell: bash\n        run: bash infra/scripts/lifecycle/lifecycle.sh start-cluster\n",
                "",
            ).replace(
                "  stop:\n    needs: [authorize, run]\n    if: always() && needs.authorize.result == 'success'",
                "  helper:\n    needs: [authorize]\n    runs-on: ubuntu-24.04\n    steps:\n      - run: echo hi\n"
                "  stop:\n    needs: [authorize, helper]\n    if: always() && needs.helper.result == 'success' && needs.authorize.result == 'success'",
            )),
            # is_valid_stop_job_if: jid != "authorize" in output branch (unmasks jid != "authorize")
            ("stop-job-authorize-literal-output-gate", sweeper_authorize_only.replace(
                "    if: always() && needs.authorize.result == 'success'",
                "    if: always() && needs.authorize.outputs.authorized_attempt == '1' && needs.authorize.result == 'success'",
            )),
            # STATUS_OVERRIDE_FUNC_RE: !success() on apply-ephemeral and on covered Azure job
            ("apply-with-not-success-if", no_start_base.replace(
                "      - name: Guard\n",
                "      - name: Guard\n        id: guard\n",
            ).replace(
                "      - name: Apply\n",
                "      - name: Apply\n        if: '!success()'\n",
            ).replace("      - name: Destroy\n        if: always()\n", "      - name: Destroy\n        if: always() && steps.guard.outcome == 'success'\n")),
            ("stop-job-run-not-success-if", base.replace(
                "  run:\n    needs: [authorize]\n    if: needs.authorize.outputs.authorized_attempt == github.run_attempt\n",
                "  helper:\n    needs: [authorize]\n    runs-on: ubuntu-24.04\n    steps:\n      - run: exit 1\n"
                "  run:\n    needs: [authorize, helper]\n    if: (!success() || true) && needs.authorize.outputs.authorized_attempt == github.run_attempt\n",
            ).replace(
                "  stop:\n    needs: [authorize, run]\n    if: always() && needs.authorize.result == 'success'",
                "  stop:\n    needs: [authorize, run, helper]\n    if: always() && needs.helper.result == 'success' && needs.authorize.result == 'success'",
            )),
            # pre_workload_step_ids: unconditional phase.sh run alongside conditional pre + apply-ephemeral
            ("unconditional-phase-run-with-conditional-apply", no_start_base.replace(
                "      - name: Guard\n",
                "      - name: Guard\n        id: guard\n",
            ).replace(
                "      - name: Apply\n",
                "      - name: Pre\n        id: pre\n        if: steps.guard.outputs.go == 'true'\n        run: echo pre\n"
                "      - name: Apply\n        if: steps.guard.outputs.go == 'true'\n",
            ).replace(
                "      - name: Destroy\n        if: always()\n",
                "      - name: UncondWork\n        shell: bash\n        run: bash infra/scripts/phase/phase.sh run\n"
                "      - name: Destroy\n        if: always() && steps.pre.outcome == 'success'\n",
            )),
            # resolve_dispatch_step_id: forged 3-step resolve with hardcoded outputs or if: false
            ("forged-resolve-hardcoded-outputs", base.replace(
                "  run:\n    needs: [authorize]\n    if: needs.authorize.outputs.authorized_attempt == github.run_attempt\n",
                "  resolve:\n    needs: [authorize]\n    runs-on: ubuntu-24.04\n    outputs:\n      run_batch: 'true'\n      run_batch_stop: 'false'\n    steps:\n      - run: echo guard\n"
                f"      - uses: {CHECKOUT_SHA}\n        with:\n          ref: ${{{{ github.sha }}}}\n"
                "      - id: dispatch\n        shell: bash\n        run: python3 -I infra/scripts/phase/phase.py resolve-dispatch --github-output \"$GITHUB_OUTPUT\"\n"
                "  run:\n    needs: [authorize, resolve]\n    if: needs.authorize.outputs.authorized_attempt == github.run_attempt && needs.resolve.outputs.run_batch == 'true'\n",
            ).replace(
                "  stop:\n    needs: [authorize, run]\n    if: always() && needs.authorize.result == 'success'",
                "  stop:\n    needs: [authorize, resolve, run]\n    if: always() && needs.resolve.outputs.run_batch_stop == 'true' && needs.authorize.result == 'success'",
            )),
            ("forged-resolve-step-if-false", base.replace(
                "  run:\n    needs: [authorize]\n    if: needs.authorize.outputs.authorized_attempt == github.run_attempt\n",
                "  resolve:\n    needs: [authorize]\n    runs-on: ubuntu-24.04\n    outputs:\n      run_batch: ${{ steps.dispatch.outputs.run_batch }}\n      run_batch_stop: ${{ steps.dispatch.outputs.run_batch_stop }}\n    steps:\n      - run: echo guard\n"
                f"      - uses: {CHECKOUT_SHA}\n        with:\n          ref: ${{{{ github.sha }}}}\n"
                "      - id: dispatch\n        if: false\n        shell: bash\n        run: python3 -I infra/scripts/phase/phase.py resolve-dispatch --github-output \"$GITHUB_OUTPUT\"\n"
                "  run:\n    needs: [authorize, resolve]\n    if: needs.authorize.outputs.authorized_attempt == github.run_attempt && needs.resolve.outputs.run_batch == 'true'\n",
            ).replace(
                "  stop:\n    needs: [authorize, run]\n    if: always() && needs.authorize.result == 'success'",
                "  stop:\n    needs: [authorize, resolve, run]\n    if: always() && needs.resolve.outputs.run_batch_stop == 'true' && needs.authorize.result == 'success'",
            )),
            # is_unskippable_non_azure_prereq: authorize itself is Azure-reaching (unmasks job_id in azure_set)
            ("stop-job-azure-authorize-job", sweeper_authorize_only.replace(
                "  authorize:\n    runs-on: ubuntu-24.04\n",
                "  authorize:\n    runs-on: ubuntu-24.04\n    environment: parchwell-scenarios\n",
            )),
            # step_writes_attempted_before_lifecycle: custom shell on start step
            ("attempted-flag-custom-shell", same_job_stop_base.replace(
                "      - name: Start\n        id: start\n        shell: bash\n",
                "      - name: Start\n        id: start\n        shell: sh\n",
            )),
            # step_writes_attempted_before_lifecycle: non-run checkout step referenced
            ("attempted-flag-non-run-step", same_job_stop_base.replace(
                "      - name: Checkout\n",
                "      - name: Checkout\n        id: co\n",
            ).replace(
                "if: always() && (steps.start.outputs.attempted == 'true')",
                "if: always() && (steps.start.outputs.attempted == 'true' || steps.co.outputs.attempted == 'true')",
            )),
            # pre_workload_step_ids: workload phase.sh without apply-ephemeral/start-cluster
            ("workload-phase-no-apply-outcome", no_start_base.replace(
                "      - name: Apply\n        shell: bash\n        run: bash infra/scripts/lifecycle/lifecycle.sh apply-ephemeral\n",
                "      - name: Workload\n        id: workload\n        shell: bash\n        run: bash infra/scripts/phase/phase.sh run\n",
            ).replace("      - name: Destroy\n        if: always()\n", "      - name: Destroy\n        if: always() && steps.workload.outcome == 'success'\n")),
            # pre_workload_step_ids: self-referencing step gate (gate_idx == idx boundary)
            ("pre-step-self-gate-boundary", no_start_base.replace(
                "      - name: Apply\n",
                "      - name: Pre\n        id: pre\n        if: steps.pre.outputs.go == 'true'\n        run: echo pre\n"
                "      - name: Apply\n        if: steps.pre.outputs.go == 'true'\n",
            ).replace("      - name: Destroy\n        if: always()\n", "      - name: Destroy\n        if: always() && steps.pre.outcome == 'success'\n")),
            # pre_workload_step_ids: unknown gate step id (gate_idx is None)
            ("pre-step-unknown-gate-id", no_start_base.replace(
                "      - name: Apply\n",
                "      - name: Pre\n        id: pre\n        if: steps.missing.outputs.go == 'true'\n        run: echo pre\n"
                "      - name: Apply\n        if: steps.missing.outputs.go == 'true'\n",
            ).replace("      - name: Destroy\n        if: always()\n", "      - name: Destroy\n        if: always() && steps.pre.outcome == 'success'\n")),
            # is_unskippable_non_azure_prereq: covered Azure job has always() in if
            ("stop-job-run-always-helper-fail", base.replace(
                "  run:\n    needs: [authorize]\n    if: needs.authorize.outputs.authorized_attempt == github.run_attempt\n",
                "  helper:\n    needs: [authorize]\n    runs-on: ubuntu-24.04\n    steps:\n      - run: exit 1\n"
                "  run:\n    needs: [authorize, helper]\n    if: always() && needs.authorize.result == 'success' && needs.authorize.outputs.authorized_attempt == github.run_attempt\n",
            ).replace(
                "  stop:\n    needs: [authorize, run]\n    if: always() && needs.authorize.result == 'success'",
                "  stop:\n    needs: [authorize, run, helper]\n    if: always() && needs.helper.result == 'success' && needs.authorize.result == 'success'",
            )),
            # is_valid_stop_job_if: mismatched output key between run and stop
            ("stop-job-mismatched-output-key", base.replace(
                "  run:\n    needs: [authorize]\n    if: needs.authorize.outputs.authorized_attempt == github.run_attempt\n",
                "  resolve:\n    needs: [authorize]\n    if: needs.authorize.outputs.authorized_attempt == github.run_attempt\n    runs-on: ubuntu-24.04\n    outputs:\n      run_ok: 'true'\n      never_stop: 'false'\n    steps:\n      - run: echo hi\n"
                "  run:\n    needs: [authorize, resolve]\n    if: needs.authorize.outputs.authorized_attempt == github.run_attempt && needs.resolve.outputs.run_ok == 'true'\n",
            ).replace(
                "  stop:\n    needs: [authorize, run]\n    if: always() && needs.authorize.result == 'success'",
                "  stop:\n    needs: [authorize, resolve, run]\n    if: always() && needs.resolve.outputs.never_stop == 'true' && needs.authorize.result == 'success'",
            )),
            # is_valid_stop_job_if: inverted output value between run and stop
            ("stop-job-inverted-output-val", base.replace(
                "  run:\n    needs: [authorize]\n    if: needs.authorize.outputs.authorized_attempt == github.run_attempt\n",
                "  resolve:\n    needs: [authorize]\n    if: needs.authorize.outputs.authorized_attempt == github.run_attempt\n    runs-on: ubuntu-24.04\n    outputs:\n      run_ok: 'true'\n    steps:\n      - run: echo hi\n"
                "  run:\n    needs: [authorize, resolve]\n    if: needs.authorize.outputs.authorized_attempt == github.run_attempt && needs.resolve.outputs.run_ok == 'true'\n",
            ).replace(
                "  stop:\n    needs: [authorize, run]\n    if: always() && needs.authorize.result == 'success'",
                "  stop:\n    needs: [authorize, resolve, run]\n    if: always() && needs.resolve.outputs.run_ok == 'false' && needs.authorize.result == 'success'",
            )),
            # is_valid_stop_job_if: stop job with empty azure_needed_by_stop gating on helper output
            ("stop-job-empty-azure-needed-helper", base.replace(
                "      - name: Start cluster\n        shell: bash\n        run: bash infra/scripts/lifecycle/lifecycle.sh start-cluster\n",
                "",
            ).replace(
                "  stop:\n    needs: [authorize, run]\n    if: always() && needs.authorize.result == 'success'",
                "  helper:\n    needs: [authorize]\n    runs-on: ubuntu-24.04\n    outputs:\n      ok: 'false'\n    steps:\n      - run: echo hi\n"
                "  stop:\n    needs: [authorize, helper]\n    if: always() && needs.helper.outputs.ok == 'true' && needs.authorize.result == 'success'",
            )),
            # job_has_matching_output_gate: run gated on another prereq's same-named output (unmasks match.group(1) == prereq_id)
            ("stop-job-other-prereq-same-output-key", base.replace(
                "  run:\n    needs: [authorize]\n    if: needs.authorize.outputs.authorized_attempt == github.run_attempt\n",
                "  p1:\n    needs: [authorize]\n    runs-on: ubuntu-24.04\n    outputs:\n      ok: 'true'\n    steps:\n      - run: echo p1\n"
                "  p2:\n    needs: [authorize]\n    runs-on: ubuntu-24.04\n    outputs:\n      ok: 'false'\n    steps:\n      - run: echo p2\n"
                "  run:\n    needs: [authorize, p1, p2]\n    if: needs.authorize.outputs.authorized_attempt == github.run_attempt && needs.p1.outputs.ok == 'true'\n",
            ).replace(
                "  stop:\n    needs: [authorize, run]\n    if: always() && needs.authorize.result == 'success'",
                "  stop:\n    needs: [authorize, run, p1, p2]\n    if: always() && needs.p2.outputs.ok == 'true' && needs.authorize.result == 'success'",
            )),
            # is_unskippable_non_azure_prereq: unknown job in stop.needs (unmasks job_id not in jobs)
            ("stop-job-unknown-needed-job", base.replace(
                "  stop:\n    needs: [authorize, run]\n    if: always() && needs.authorize.result == 'success'",
                "  stop:\n    needs: [authorize, run, ghost]\n    if: always() && needs.ghost.result == 'success' && needs.authorize.result == 'success'",
            )),
            # is_valid_attempted_flag_group: commented-out attempted write
            ("attempted-flag-commented", same_job_stop_base.replace(
                "          printf 'attempted=true\\n' >> \"$GITHUB_OUTPUT\"\n",
                "          # printf 'attempted=true\\n' >> \"$GITHUB_OUTPUT\"\n",
            )),
            # is_valid_attempted_flag_group: echo without redirect
            ("attempted-flag-echo-no-redirect", same_job_stop_base.replace(
                "          printf 'attempted=true\\n' >> \"$GITHUB_OUTPUT\"\n",
                "          echo 'attempted=true' \"$GITHUB_OUTPUT\"\n",
            )),
            # is_valid_attempted_flag_group: self-referencing stop step (unmasked: start covered too)
            ("attempted-flag-self-unmasked", same_job_stop_base.replace(
                "if: always() && (steps.start.outputs.attempted == 'true')",
                "if: always() && (steps.start.outputs.attempted == 'true' || steps.stop_step.outputs.attempted == 'true')",
            )),
            # is_valid_attempted_flag_group: non-lifecycle step after start covered
            ("attempted-flag-non-lifecycle-step", same_job_stop_base.replace(
                "      - name: Guard\n",
                "      - name: Guard\n        id: guard\n",
            ).replace(
                "if: always() && (steps.start.outputs.attempted == 'true')",
                "if: always() && (steps.start.outputs.attempted == 'true' || steps.guard.outputs.attempted == 'true')",
            )),
            # is_valid_attempted_flag_group: unknown step id while start covered
            ("attempted-flag-unknown-id", same_job_stop_base.replace(
                "if: always() && (steps.start.outputs.attempted == 'true')",
                "if: always() && (steps.start.outputs.attempted == 'true' || steps.ghost.outputs.attempted == 'true')",
            )),
            # pre_workload_step_ids: matching env.X if mutated between pre and apply
            ("pre-step-matching-env-if", no_start_base.replace(
                "      - name: Apply\n",
                "      - name: Pre\n        id: pre\n        if: env.X == '1'\n        run: echo pre\n"
                "      - name: Mutate\n        run: echo X=1 >> \"$GITHUB_ENV\"\n"
                "      - name: Apply\n        if: env.X == '1'\n",
            ).replace("      - name: Destroy\n        if: always()\n", "      - name: Destroy\n        if: always() && steps.pre.outcome == 'success'\n")),
            # pre_workload_step_ids: matching if referencing step between pre and apply
            ("pre-step-matching-mid-step-output", no_start_base.replace(
                "      - name: Apply\n",
                "      - name: Pre\n        id: pre\n        if: steps.mid.outputs.go == 'true'\n        run: echo pre\n"
                "      - name: Mid\n        id: mid\n        run: echo go=true >> \"$GITHUB_OUTPUT\"\n"
                "      - name: Apply\n        if: steps.mid.outputs.go == 'true'\n",
            ).replace("      - name: Destroy\n        if: always()\n", "      - name: Destroy\n        if: always() && steps.pre.outcome == 'success'\n")),
            # is_valid_stop_job_if: unrelated helper job not needed by run
            ("stop-job-unrelated-helper-result", base.replace(
                "  stop:\n    needs: [authorize, run]\n    if: always() && needs.authorize.result == 'success'",
                "  helper:\n    needs: [authorize]\n    runs-on: ubuntu-24.04\n    outputs:\n      ok: 'true'\n    steps:\n      - run: exit 1\n"
                "  stop:\n    needs: [authorize, run, helper]\n    if: always() && needs.helper.result == 'success' && needs.authorize.result == 'success'",
            )),
            # is_valid_stop_job_if: helper job needed by run but not gating run via outputs
            ("stop-job-helper-output-not-gating-run", base.replace(
                "  run:\n    needs: [authorize]\n",
                "  helper:\n    needs: [authorize]\n    runs-on: ubuntu-24.04\n    outputs:\n      ok: 'true'\n    steps:\n      - run: echo ok\n"
                "  run:\n    needs: [authorize, helper]\n",
            ).replace(
                "  stop:\n    needs: [authorize, run]\n    if: always() && needs.authorize.result == 'success'",
                "  stop:\n    needs: [authorize, run, helper]\n    if: always() && needs.helper.outputs.ok == 'true' && needs.authorize.result == 'success'",
            )),
            # is_valid_stop_job_if: transitively skipped helper (depends on outer with if: false)
            ("stop-job-transitively-skipped-helper", base.replace(
                "  run:\n    needs: [authorize]\n",
                "  outer:\n    if: false\n    runs-on: ubuntu-24.04\n    steps:\n      - run: echo no\n"
                "  helper:\n    needs: [outer]\n    runs-on: ubuntu-24.04\n    steps:\n      - run: echo ok\n"
                "  run:\n    needs: [authorize, helper]\n",
            ).replace(
                "  stop:\n    needs: [authorize, run]\n    if: always() && needs.authorize.result == 'success'",
                "  stop:\n    needs: [authorize, run, helper]\n    if: always() && needs.helper.result == 'success' && needs.authorize.result == 'success'",
            )),
            # is_valid_stop_job_if: Azure job declares outputs but is still ineligible
            ("stop-job-azure-declared-output", base.replace(
                "  run:\n    needs: [authorize]\n",
                "  run:\n    needs: [authorize]\n    outputs:\n      x: 'true'\n",
            ).replace(
                "    if: always() && needs.authorize.result == 'success'",
                "    if: always() && needs.run.outputs.x == 'true' && needs.authorize.result == 'success'",
            )),
            # sweeper stop job without start-cluster in run (unmasks L1075 sweeper is_valid_stop_job_if)
            ("sweeper-only-bad-if-no-start-cluster", base.replace(
                "      - name: Start cluster\n        shell: bash\n        run: bash infra/scripts/lifecycle/lifecycle.sh start-cluster\n",
                "",
            ).replace(
                "    if: always() && needs.authorize.result == 'success'",
                "    if: always() && success() && needs.authorize.result == 'success'",
            )),
            # is_unskippable_non_azure_prereq: helper with OR in if (conjuncts is None)
            ("stop-job-helper-or-if", base.replace(
                "  run:\n    needs: [authorize]\n",
                "  helper:\n    if: true || false\n    runs-on: ubuntu-24.04\n    steps:\n      - run: echo hi\n"
                "  run:\n    needs: [authorize, helper]\n",
            ).replace(
                "  stop:\n    needs: [authorize, run]\n    if: always() && needs.authorize.result == 'success'",
                "  stop:\n    needs: [authorize, run, helper]\n    if: always() && needs.helper.result == 'success' && needs.authorize.result == 'success'",
            )),
            # pre_workload_step_ids: pre-workload step with output if not matching apply's if (unmasks infra_ifs == {step_if})
            ("pre-step-output-if-not-on-apply", no_start_base.replace(
                "      - name: Guard\n",
                "      - name: Guard\n        id: guard\n",
            ).replace(
                "      - name: Apply\n",
                "      - name: Pre\n        id: pre\n        if: steps.guard.outputs.ok == 'true'\n        run: echo pre\n      - name: Apply\n",
            ).replace("      - name: Destroy\n        if: always()\n", "      - name: Destroy\n        if: always() && steps.pre.outcome == 'success'\n")),
            # is_unskippable_non_azure_prereq: skippable helper needed by both run and stop (unmasks normalized == [...])
            ("stop-job-skippable-needed-by-run", base.replace(
                "  run:\n    needs: [authorize]\n",
                "  helper:\n    if: false\n    runs-on: ubuntu-24.04\n    steps:\n      - run: echo hi\n"
                "  run:\n    needs: [authorize, helper]\n",
            ).replace(
                "  stop:\n    needs: [authorize, run]\n    if: always() && needs.authorize.result == 'success'",
                "  stop:\n    needs: [authorize, run, helper]\n    if: always() && needs.helper.result == 'success' && needs.authorize.result == 'success'",
            )),
            # is_valid_stop_job_if: ineligible helper with declared output referenced by both run and stop (unmasks jid in eligible_prereqs)
            ("stop-job-ineligible-helper-output-gated", base.replace(
                "  run:\n    needs: [authorize]\n    if: needs.authorize.outputs.authorized_attempt == github.run_attempt\n",
                "  helper:\n    if: false\n    runs-on: ubuntu-24.04\n    outputs:\n      ok: 'true'\n    steps:\n      - run: echo hi\n"
                "  run:\n    needs: [authorize, helper]\n    if: needs.authorize.outputs.authorized_attempt == github.run_attempt && needs.helper.outputs.ok == 'true'\n",
            ).replace(
                "  stop:\n    needs: [authorize, run]\n    if: always() && needs.authorize.result == 'success'",
                "  stop:\n    needs: [authorize, run, helper]\n    if: always() && needs.helper.outputs.ok == 'true' && needs.authorize.result == 'success'",
            )),
            # is_valid_stop_job_if: eligible resolve job gating run on undeclared output (unmasks out_key in outputs)
            ("stop-job-eligible-undeclared-output", base.replace(
                "  run:\n    needs: [authorize]\n    if: needs.authorize.outputs.authorized_attempt == github.run_attempt\n",
                "  resolve:\n    needs: [authorize]\n    if: needs.authorize.outputs.authorized_attempt == github.run_attempt\n    runs-on: ubuntu-24.04\n    outputs:\n      run_ok: 'true'\n    steps:\n      - run: echo hi\n"
                "  run:\n    needs: [authorize, resolve]\n    if: needs.authorize.outputs.authorized_attempt == github.run_attempt && needs.resolve.outputs.undeclared == 'true'\n",
            ).replace(
                "  stop:\n    needs: [authorize, run]\n    if: always() && needs.authorize.result == 'success'",
                "  stop:\n    needs: [authorize, resolve, run]\n    if: always() && needs.resolve.outputs.undeclared == 'true' && needs.authorize.result == 'success'",
            )),
            # is_valid_attempted_flag_group: missing start-cluster coverage
            ("attempted-flag-missing-start-coverage", same_job_stop_base.replace(
                "      - name: Apply\n",
                "      - name: Start2\n        id: start2\n        shell: bash\n        run: bash infra/scripts/lifecycle/lifecycle.sh start-cluster\n      - name: Apply\n",
            )),
            # is_valid_attempted_flag_group: attempted written AFTER lifecycle.sh
            ("attempted-flag-written-after-lifecycle", same_job_stop_base.replace(
                "          printf 'attempted=true\\n' >> \"$GITHUB_OUTPUT\"\n          bash infra/scripts/lifecycle/lifecycle.sh start-cluster\n",
                "          bash infra/scripts/lifecycle/lifecycle.sh start-cluster\n          printf 'attempted=true\\n' >> \"$GITHUB_OUTPUT\"\n",
            )),
            # is_valid_stop_job_if: non-Azure job that depends on Azure job `run`
            ("stop-job-transitive-azure-dep", base.replace(
                "  stop:\n    needs: [authorize, run]\n    if: always() && needs.authorize.result == 'success'",
                "  after_run:\n    needs: [run]\n    runs-on: ubuntu-24.04\n    outputs:\n      ok: 'true'\n    steps:\n      - run: echo ok\n"
                "  stop:\n    needs: [authorize, run, after_run]\n    if: always() && needs.after_run.result == 'success' && needs.authorize.result == 'success'",
            )),
            # is_valid_stop_job_if: undeclared output on authorize
            ("stop-job-undeclared-output", base.replace(
                "    if: always() && needs.authorize.result == 'success'",
                "    if: always() && needs.authorize.outputs.never_set == 'true' && needs.authorize.result == 'success'",
            )),
            # is_valid_stop_job_if: un-needed non-Azure job
            ("stop-job-unneeded-job", base.replace(
                "  stop:\n    needs: [authorize, run]\n    if: always() && needs.authorize.result == 'success'",
                "  helper:\n    runs-on: ubuntu-24.04\n    steps:\n      - run: echo hi\n"
                "  stop:\n    needs: [authorize, run]\n    if: always() && needs.helper.result == 'success' && needs.authorize.result == 'success'",
            )),
            # is_valid_stop_job_if: skippable non-Azure job with if: false
            ("stop-job-skippable-non-azure", base.replace(
                "  stop:\n    needs: [authorize, run]\n    if: always() && needs.authorize.result == 'success'",
                "  helper:\n    if: false\n    runs-on: ubuntu-24.04\n    steps:\n      - run: echo hi\n"
                "  stop:\n    needs: [authorize, run, helper]\n    if: always() && needs.helper.result == 'success' && needs.authorize.result == 'success'",
            )),
            # is_valid_stop_job_if: Azure job output referenced
            ("stop-job-azure-output", base.replace(
                "    if: always() && needs.authorize.result == 'success'",
                "    if: always() && needs.run.outputs.x == 'true' && needs.authorize.result == 'success'",
            )),
            # Downstream non-sweeper stop job with workload-success if
            ("downstream-non-sweeper-bad-if", downstream_non_sweeper_base.replace(
                "    if: always() && needs.authorize.result == 'success'",
                "    if: always() && needs.run.result == 'success' && needs.authorize.result == 'success'",
            )),
            # is_valid_always_step: pre-workload outcome without always()
            ("destroy-pre-outcome-no-always", no_start_base.replace(
                "      - name: Guard\n",
                "      - name: Guard\n        id: guard\n",
            ).replace(
                "      - name: Destroy\n        if: always()\n",
                "      - name: Destroy\n        if: steps.guard.outcome == 'success'\n",
            )),
            # job_has_matching_output_gate: run job has OR if (conjuncts is None)
            ("stop-job-run-or-if-with-output-gate", base.replace(
                "  run:\n    needs: [authorize]\n    if: needs.authorize.outputs.authorized_attempt == github.run_attempt\n",
                "  resolve:\n    needs: [authorize]\n    runs-on: ubuntu-24.04\n    outputs:\n      run_ok: 'true'\n    steps:\n      - run: echo ok\n"
                "  run:\n    needs: [authorize, resolve]\n    if: needs.authorize.outputs.authorized_attempt == github.run_attempt || needs.resolve.outputs.run_ok == 'true'\n",
            ).replace(
                "  stop:\n    needs: [authorize, run]\n    if: always() && needs.authorize.result == 'success'",
                "  stop:\n    needs: [authorize, resolve, run]\n    if: always() && needs.resolve.outputs.run_ok == 'true' && needs.authorize.result == 'success'",
            )),
            # is_valid_stop_job_if: eligible prereq omits outputs entirely (outputs is None)
            ("stop-job-no-outputs", base.replace(
                "  run:\n    needs: [authorize]\n",
                "  helper:\n    needs: [authorize]\n    runs-on: ubuntu-24.04\n    steps:\n      - run: echo ok\n"
                "  run:\n    needs: [authorize, helper]\n",
            ).replace(
                "  stop:\n    needs: [authorize, run]\n    if: always() && needs.authorize.result == 'success'",
                "  stop:\n    needs: [authorize, helper, run]\n    if: always() && needs.helper.outputs.ok == 'true' && needs.authorize.result == 'success'",
            )),
        ]
        # Exact 3-step resolve-dispatch baseline and single-predicate mutations
        valid_resolve_base = base.replace(
            "  run:\n    needs: [authorize]\n    if: needs.authorize.outputs.authorized_attempt == github.run_attempt\n",
            "  resolve:\n    needs: [authorize]\n    runs-on: ubuntu-24.04\n    outputs:\n"
            "      run_batch: ${{ steps.dispatch.outputs.run_batch }}\n"
            "      run_batch_stop: ${{ steps.dispatch.outputs.run_batch_stop }}\n"
            "      run_probe: ${{ steps.dispatch.outputs.run_probe }}\n"
            "      run_full_c0: ${{ steps.dispatch.outputs.run_full_c0 }}\n"
            "      run_full_c3: ${{ steps.dispatch.outputs.run_full_c3 }}\n"
            "    steps:\n"
            "      - id: guard\n"
            "        shell: bash\n"
            "        run: |\n"
            "          set -euo pipefail\n"
            "          test \"$GITHUB_REF\" = refs/heads/main\n"
            f"      - uses: {CHECKOUT_SHA}\n"
            "        with:\n"
            "          ref: ${{ github.sha }}\n"
            "      - id: dispatch\n"
            "        shell: bash\n"
            "        run: python3 -I infra/scripts/phase/phase.py resolve-dispatch --github-output \"$GITHUB_OUTPUT\"\n"
            "  run:\n    needs: [authorize, resolve]\n"
            "    if: needs.authorize.outputs.authorized_attempt == github.run_attempt && needs.resolve.outputs.run_batch == 'true'\n",
        ).replace(
            "  stop:\n    needs: [authorize, run]\n    if: always() && needs.authorize.result == 'success'",
            "  stop:\n    needs: [authorize, resolve, run]\n    if: always() && needs.resolve.outputs.run_batch_stop == 'true' && needs.authorize.result == 'success'",
        )
        code, _, err = self.check_single_workflow(valid_resolve_base)
        self.assertEqual(code, 0, err)
        valid_resolve_c3_probe = valid_resolve_base.replace(
            "needs.resolve.outputs.run_batch == 'true'", "needs.resolve.outputs.run_probe == 'true'"
        ).replace(
            "needs.resolve.outputs.run_batch_stop == 'true'", "needs.resolve.outputs.run_full_c3 == 'true'"
        )
        valid_resolve_c3_c0 = valid_resolve_base.replace(
            "needs.resolve.outputs.run_batch == 'true'", "needs.resolve.outputs.run_full_c0 == 'true'"
        ).replace(
            "needs.resolve.outputs.run_batch_stop == 'true'", "needs.resolve.outputs.run_full_c3 == 'true'"
        )
        extra_teardown_rejections.extend([
            ("forged-resolve-extra-step", valid_resolve_base.replace("      - id: guard\n", "      - run: echo extra\n      - id: guard\n")),
            ("forged-resolve-step0-uses", valid_resolve_base.replace("      - id: guard\n        shell: bash\n", f"      - id: guard\n        uses: {CHECKOUT_SHA}\n        shell: bash\n")),
            ("forged-resolve-step0-custom-shell", valid_resolve_base.replace("      - id: guard\n        shell: bash\n", "      - id: guard\n        shell: sh\n")),
            ("forged-resolve-step0-no-run", valid_resolve_base.replace("      - id: guard\n        shell: bash\n        run: |\n          set -euo pipefail\n          test \"$GITHUB_REF\" = refs/heads/main\n", "      - id: guard\n        shell: bash\n")),
            ("forged-resolve-step0-github-path", valid_resolve_base.replace("          test \"$GITHUB_REF\" = refs/heads/main\n", "          echo /tmp/fake >> \"$GITHUB_PATH\"\n", 1)),
            ("forged-resolve-step1-with-run", valid_resolve_base.replace(f"      - uses: {CHECKOUT_SHA}\n", f"      - uses: {CHECKOUT_SHA}\n        run: echo forged\n")),
            ("forged-resolve-dup-step-id", valid_resolve_base.replace("      - id: guard\n", "      - id: dispatch\n")),
            ("forged-resolve-container", valid_resolve_base.replace("  resolve:\n    needs: [authorize]\n", "  resolve:\n    needs: [authorize]\n    container: ubuntu:24.04\n")),
            ("forged-resolve-defaults-shell", valid_resolve_base.replace("  resolve:\n    needs: [authorize]\n", "  resolve:\n    needs: [authorize]\n    defaults:\n      run:\n        shell: sh\n")),
            ("forged-resolve-job-env", valid_resolve_base.replace("  resolve:\n    needs: [authorize]\n", "  resolve:\n    needs: [authorize]\n    env:\n      GITHUB_OUTPUT: /dev/null\n")),
            ("forged-resolve-step-if-false-unmasked", valid_resolve_base.replace("      - id: dispatch\n", "      - id: dispatch\n        if: false\n")),
            ("forged-resolve-step-continue-on-error", valid_resolve_base.replace("      - id: dispatch\n", "      - id: dispatch\n        continue-on-error: true\n")),
            ("forged-resolve-step-env", valid_resolve_base.replace("      - id: dispatch\n", "      - id: dispatch\n        env:\n          GITHUB_OUTPUT: /dev/null\n")),
            ("forged-resolve-step1-no-uses", valid_resolve_base.replace(f"      - uses: {CHECKOUT_SHA}\n", "      - name: no-uses\n", 1)),
            ("forged-helper-steps-none-outputs", base.replace(
                "  run:\n    needs: [authorize]\n    if: needs.authorize.outputs.authorized_attempt == github.run_attempt\n",
                "  helper:\n    needs: [authorize]\n    runs-on: ubuntu-24.04\n    outputs:\n"
                "      run_batch: ${{ steps.None.outputs.run_batch }}\n"
                "      run_batch_stop: ${{ steps.None.outputs.run_batch_stop }}\n"
                "    steps:\n      - run: echo forged\n"
                "  run:\n    needs: [authorize, helper]\n"
                "    if: needs.authorize.outputs.authorized_attempt == github.run_attempt && needs.helper.outputs.run_batch == 'true'\n",
            ).replace(
                "  stop:\n    needs: [authorize, run]\n    if: always() && needs.authorize.result == 'success'",
                "  stop:\n    needs: [authorize, helper, run]\n    if: always() && needs.helper.outputs.run_batch_stop == 'true' && needs.authorize.result == 'success'",
            )),
            ("forged-resolve-step1-wrong-action", valid_resolve_base.replace(f"      - uses: {CHECKOUT_SHA}\n", f"      - uses: other/action@{'a' * 40}\n")),
            ("forged-resolve-step1-no-with", valid_resolve_base.replace("        with:\n          ref: ${{ github.sha }}\n", "")),
            ("forged-resolve-step1-wrong-ref", valid_resolve_base.replace("          ref: ${{ github.sha }}\n", "          ref: main\n")),
            ("forged-resolve-step1-path", valid_resolve_base.replace("          ref: ${{ github.sha }}\n", "          ref: ${{ github.sha }}\n          path: sub\n")),
            ("forged-resolve-step1-repository", valid_resolve_base.replace("          ref: ${{ github.sha }}\n", "          ref: ${{ github.sha }}\n          repository: other/repo\n")),
            ("forged-resolve-step2-no-id", valid_resolve_base.replace("      - id: dispatch\n", "      - name: dispatch\n")),
            ("forged-resolve-step2-blank-id", valid_resolve_base.replace("      - id: dispatch\n", "      - id: '   '\n").replace("steps.dispatch.outputs.", "steps..outputs.")),
            ("forged-resolve-step2-custom-shell", valid_resolve_base.replace("      - id: dispatch\n        shell: bash\n", "      - id: dispatch\n        shell: sh\n")),
            ("forged-resolve-step2-no-run", valid_resolve_base.replace('        shell: bash\n        run: python3 -I infra/scripts/phase/phase.py resolve-dispatch --github-output "$GITHUB_OUTPUT"\n', f"        uses: {CHECKOUT_SHA}\n")),
            ("forged-resolve-step2-wrong-run", valid_resolve_base.replace('        run: python3 -I infra/scripts/phase/phase.py resolve-dispatch --github-output "$GITHUB_OUTPUT"\n', "        run: echo forged\n")),
            ("forged-resolve-missing-run-batch-output", valid_resolve_base.replace("      run_batch: ${{ steps.dispatch.outputs.run_batch }}\n", "")),
            ("forged-resolve-unbound-out-key", valid_resolve_base.replace("      run_batch_stop: ${{ steps.dispatch.outputs.run_batch_stop }}\n", "      run_batch_stop: 'true'\n")),
            ("forged-resolve-unbound-run-batch", valid_resolve_base.replace("      run_batch: ${{ steps.dispatch.outputs.run_batch }}\n", "      run_batch: 'true'\n")),
            ("forged-resolve-unbound-run-probe", valid_resolve_c3_probe.replace("      run_probe: ${{ steps.dispatch.outputs.run_probe }}\n", "      run_probe: 'true'\n")),
            ("forged-resolve-unbound-run-full-c0", valid_resolve_c3_c0.replace("      run_full_c0: ${{ steps.dispatch.outputs.run_full_c0 }}\n", "      run_full_c0: 'true'\n")),
            # Codex P1 5111405421: apply-cluster without stop-cluster step or downstream stop job
            ("apply-cluster-without-stop", no_start_base.replace(
                "      - name: Apply\n",
                "      - name: ApplyCluster\n        shell: bash\n        run: bash infra/scripts/lifecycle/lifecycle.sh apply-cluster\n      - name: Apply\n",
            )),
            # Codex P1 5111405426: same-job stop-cluster placed before destroy-ephemeral
            ("same-job-stop-before-destroy", no_start_base.replace(
                "      - name: Apply\n",
                "      - name: Start\n"
                "        id: start\n"
                "        shell: bash\n"
                "        run: |\n"
                "          set -euo pipefail\n"
                "          printf 'attempted=true\\n' >> \"$GITHUB_OUTPUT\"\n"
                "          bash infra/scripts/lifecycle/lifecycle.sh start-cluster\n"
                "      - name: EarlyStop\n"
                "        if: always() && (steps.start.outputs.attempted == 'true')\n"
                "        shell: bash\n"
                "        run: bash infra/scripts/lifecycle/lifecycle.sh stop-cluster\n"
                "      - name: Apply\n",
            )),
            # Codex P1 5111405426: same-job stop-cluster placed after destroy-ephemeral but before late start-cluster
            ("same-job-stop-before-late-start", no_start_base.replace(
                "        run: bash infra/scripts/lifecycle/lifecycle.sh destroy-ephemeral\n",
                "        run: bash infra/scripts/lifecycle/lifecycle.sh destroy-ephemeral\n"
                "      - name: EarlyStop\n"
                "        if: always()\n"
                "        shell: bash\n"
                "        run: bash infra/scripts/lifecycle/lifecycle.sh stop-cluster\n"
                "      - name: LateStart\n"
                "        shell: bash\n"
                "        run: bash infra/scripts/lifecycle/lifecycle.sh start-cluster\n",
            )),
        ])
        for label, mutated in extra_teardown_rejections:
            with self.subTest(extra_teardown=label):
                code, _, err = self.check_single_workflow(mutated)
                self.assertEqual(code, 1, f"{label} unexpectedly passed")
                self.assertIn("workflow-gate: missing-teardown-guard: ", err, f"{label}: {err}")

        # Non-string step.id must fail cleanly as unreadable-workflow (never TypeError)
        bad_step_id = no_start_base.replace("      - name: Guard\n", "      - name: Guard\n        id: [a, b]\n")
        code, _, err = self.check_single_workflow(bad_step_id)
        self.assertEqual(code, 1, err)
        self.assertIn("workflow-gate: unreadable-workflow: ", err)

        # Direct unit assertion for is_valid_attempted_flag_group idx >= stop_index
        self.assertFalse(
            workflow_gate.is_valid_attempted_flag_group(
                "(steps.start.outputs.attempted == 'true' || steps.later.outputs.attempted == 'true')",
                [
                    {
                        "id": "start",
                        "shell": "bash",
                        "run": 'set -euo pipefail\nprintf \'attempted=true\\n\' >> "$GITHUB_OUTPUT"\nbash infra/scripts/lifecycle/lifecycle.sh start-cluster',
                    },
                    {"id": "stop_step", "shell": "bash", "run": "bash infra/scripts/lifecycle/lifecycle.sh stop-cluster"},
                    {
                        "id": "later",
                        "shell": "bash",
                        "run": 'set -euo pipefail\nprintf \'attempted=true\\n\' >> "$GITHUB_OUTPUT"\nbash infra/scripts/lifecycle/lifecycle.sh apply-cluster',
                    },
                ],
                stop_index=1,
                start_indices=(0,),
            )
        )

        # Direct unit assertion for job_id in azure_set when authorize itself is Azure-reaching
        self.assertFalse(
            workflow_gate.is_unskippable_non_azure_prereq(
                "authorize",
                {"authorize": {"runs-on": "ubuntu-24.04", "steps": []}},
                frozenset(("authorize",)),
                frozenset(),
                True,
            )
        )

        # r6 E10: resolve-smoke dynamic phase.sh provenance, status-checked set, and terminal stop-cluster
        resolve_smoke_base = base.replace(
            "  run:\n    needs: [authorize]\n",
            "  resolve:\n"
            "    needs: [authorize]\n"
            "    runs-on: ubuntu-24.04\n"
            "    env:\n"
            "      PARCHWELL_SMOKE_TARGET: ${{ needs.authorize.outputs.authorized_target }}\n"
            "      REQUESTED_TARGET: smoke\n"
            "      PARCHWELL_CONFIRM_SMOKE: 'true'\n"
            "    outputs:\n"
            "      prepare_cmd: ${{ steps.dispatch.outputs.prepare_cmd }}\n"
            "      run_cmd: ${{ steps.dispatch.outputs.run_cmd }}\n"
            "      collect_cmd: ${{ steps.dispatch.outputs.collect_cmd }}\n"
            "      cleanup_cmd: ${{ steps.dispatch.outputs.cleanup_cmd }}\n"
            "    steps:\n"
            "      - id: guard\n"
            "        shell: bash\n"
            "        run: |\n"
            "          set -euo pipefail\n"
            '          test "$GITHUB_REF" = refs/heads/main\n'
            '          test "$PARCHWELL_CONFIRM_SMOKE" = true\n'
            '          test -n "$PARCHWELL_SMOKE_TARGET"\n'
            '          test "$PARCHWELL_SMOKE_TARGET" = "$REQUESTED_TARGET"\n'
            f"      - uses: {CHECKOUT_SHA}\n"
            "        with:\n"
            "          ref: ${{ github.sha }}\n"
            "      - id: dispatch\n"
            "        shell: bash\n"
            '        run: python3 -I infra/scripts/phase/phase.py resolve-smoke --github-output "$GITHUB_OUTPUT"\n'
            "  run:\n    needs: [authorize, resolve]\n",
        ).replace(
            "      - name: Start cluster\n",
            "      - name: Prepare\n"
            "        id: prepare\n"
            "        shell: bash\n"
            "        env:\n"
            "          PREPARE_CMD: ${{ needs.resolve.outputs.prepare_cmd }}\n"
            '        run: bash infra/scripts/phase/phase.sh "$PREPARE_CMD"\n'
            "      - name: Start cluster\n",
        ).replace(
            "      - name: Destroy\n        if: always()\n",
            "      - name: SmokeRun\n"
            "        shell: bash\n"
            "        env:\n"
            "          RUN_CMD: ${{ needs.resolve.outputs.run_cmd }}\n"
            '        run: bash infra/scripts/phase/phase.sh "$RUN_CMD"\n'
            "      - name: Collect\n"
            "        if: always() && steps.prepare.outcome == 'success'\n"
            "        shell: bash\n"
            "        env:\n"
            "          COLLECT_CMD: ${{ needs.resolve.outputs.collect_cmd }}\n"
            '        run: bash infra/scripts/phase/phase.sh "$COLLECT_CMD"\n'
            "      - name: Cleanup\n"
            "        if: always() && steps.prepare.outcome == 'success'\n"
            "        shell: bash\n"
            "        env:\n"
            "          CLEANUP_CMD: ${{ needs.resolve.outputs.cleanup_cmd }}\n"
            '        run: bash infra/scripts/phase/phase.sh "$CLEANUP_CMD"\n'
            "      - name: Destroy\n"
            "        if: always() && steps.prepare.outcome == 'success'\n",
        )
        code, _, err = self.check_single_workflow(resolve_smoke_base)
        self.assertEqual(code, 0, err)

        # Positive: conditional setup step passes when primary infra and primary workload share gate,
        # while always()-eligible post-workload steps (judge, collect-*, verified $COLLECT_CMD) use if: always()
        cond_setup_ok = resolve_smoke_base.replace(
            "      - name: Guard\n",
            "      - name: Guard\n        id: guard\n",
        ).replace(
            "      - name: Prepare\n        id: prepare\n",
            "      - name: Prepare\n        id: prepare\n        if: steps.guard.outputs.workload == 'true'\n",
        ).replace(
            "      - name: Start cluster\n",
            "      - name: Start cluster\n        if: steps.guard.outputs.workload == 'true'\n",
        ).replace(
            "      - name: Apply\n",
            "      - name: Apply\n        if: steps.guard.outputs.workload == 'true'\n",
        ).replace(
            "      - name: SmokeRun\n",
            "      - name: SmokeRun\n        if: steps.guard.outputs.workload == 'true'\n",
        )
        code, _, err = self.check_single_workflow(cond_setup_ok)
        self.assertEqual(code, 0, err)

        # Positive: sweeper stop job with terminal report + upload-artifact after stop-cluster
        sweeper_terminal_ok = base + (
            "      - name: Report\n"
            "        if: always()\n"
            "        shell: bash\n"
            "        run: bash infra/scripts/phase/phase.sh report\n"
            "      - name: Upload\n"
            "        if: always()\n"
            f"        uses: {UPLOAD_SHA}\n"
            "        with:\n"
            "          name: r\n"
            "          path: p\n"
        )
        code, _, err = self.check_single_workflow(sweeper_terminal_ok)
        self.assertEqual(code, 0, err)

        # Positive: verified "$CLEANUP_CMD" post-destroy step allowed after destroy-ephemeral
        cleanup_after_destroy_ok = resolve_smoke_base.replace(
            "      - name: Cleanup\n"
            "        if: always() && steps.prepare.outcome == 'success'\n"
            "        shell: bash\n"
            "        env:\n"
            "          CLEANUP_CMD: ${{ needs.resolve.outputs.cleanup_cmd }}\n"
            '        run: bash infra/scripts/phase/phase.sh "$CLEANUP_CMD"\n',
            "",
        ).replace(
            "      - name: Destroy\n"
            "        if: always() && steps.prepare.outcome == 'success'\n"
            "        shell: bash\n"
            "        run: bash infra/scripts/lifecycle/lifecycle.sh destroy-ephemeral\n",
            "      - name: Destroy\n"
            "        if: always() && steps.prepare.outcome == 'success'\n"
            "        shell: bash\n"
            "        run: bash infra/scripts/lifecycle/lifecycle.sh destroy-ephemeral\n"
            "      - name: Cleanup\n"
            "        if: always() && steps.prepare.outcome == 'success'\n"
            "        shell: bash\n"
            "        env:\n"
            "          CLEANUP_CMD: ${{ needs.resolve.outputs.cleanup_cmd }}\n"
            '        run: bash infra/scripts/phase/phase.sh "$CLEANUP_CMD"\n',
        )
        code, _, err = self.check_single_workflow(cleanup_after_destroy_ok)
        self.assertEqual(code, 0, err)

        r6_teardown_rejections = [
            # Unbound dynamic $PREPARE_CMD (no verified resolve-smoke job)
            ("unbound-dynamic-prepare-cmd", no_start_base.replace(
                "      - name: Apply\n",
                "      - name: Prepare\n"
                "        id: prepare\n"
                "        shell: bash\n"
                '        run: bash infra/scripts/phase/phase.sh "$PREPARE_CMD"\n'
                "      - name: Apply\n",
            ).replace(
                "      - name: Destroy\n        if: always()\n",
                "      - name: Destroy\n        if: always() && steps.prepare.outcome == 'success'\n",
            )),
            # resolve_smoke_step_id individual predicate failures
            ("resolve-smoke-container", resolve_smoke_base.replace("  resolve:\n    needs: [authorize]\n", "  resolve:\n    needs: [authorize]\n    container: alpine\n")),
            ("resolve-smoke-defaults-shell", resolve_smoke_base.replace("  resolve:\n    needs: [authorize]\n", "  resolve:\n    needs: [authorize]\n    defaults:\n      run:\n        shell: sh\n")),
            ("resolve-smoke-defaults-wd", resolve_smoke_base.replace("  resolve:\n    needs: [authorize]\n", "  resolve:\n    needs: [authorize]\n    defaults:\n      run:\n        working-directory: sub\n")),
            ("resolve-smoke-job-env", resolve_smoke_base.replace("      PARCHWELL_CONFIRM_SMOKE: 'true'\n", "      PARCHWELL_CONFIRM_SMOKE: 'true'\n      GITHUB_REF: refs/heads/main\n")),
            ("resolve-smoke-step-env", resolve_smoke_base.replace("      - id: dispatch\n", "      - id: dispatch\n        env:\n          GITHUB_OUTPUT: /dev/null\n")),
            ("resolve-smoke-extra-step", resolve_smoke_base.replace("      - id: guard\n", "      - run: echo extra\n      - id: guard\n", 1)),
            ("resolve-smoke-step-if", resolve_smoke_base.replace("      - id: dispatch\n", "      - id: dispatch\n        if: false\n")),
            ("resolve-smoke-step-coe", resolve_smoke_base.replace("      - id: dispatch\n", "      - id: dispatch\n        continue-on-error: true\n")),
            ("resolve-smoke-step0-uses", resolve_smoke_base.replace("      - id: guard\n", f"      - id: guard\n        uses: {CHECKOUT_SHA}\n", 1)),
            ("resolve-smoke-step0-shell", resolve_smoke_base.replace("      - id: guard\n        shell: bash\n", "      - id: guard\n        shell: sh\n", 1)),
            ("resolve-smoke-step0-wd", resolve_smoke_base.replace("      - id: guard\n        shell: bash\n", "      - id: guard\n        shell: bash\n        working-directory: sub\n", 1)),
            ("resolve-smoke-step1-wrong-action", resolve_smoke_base.replace(f"      - uses: {CHECKOUT_SHA}\n", f"      - uses: {UPLOAD_SHA}\n", 1)),
            ("resolve-smoke-step1-run", resolve_smoke_base.replace(f"      - uses: {CHECKOUT_SHA}\n", f"      - uses: {CHECKOUT_SHA}\n        run: echo x\n", 1)),
            ("resolve-smoke-step1-wrong-ref", resolve_smoke_base.replace(f"      - uses: {CHECKOUT_SHA}\n        with:\n          ref: ${{{{ github.sha }}}}\n", f"      - uses: {CHECKOUT_SHA}\n        with:\n          ref: main\n", 1)),
            ("resolve-smoke-step1-path", resolve_smoke_base.replace(f"      - uses: {CHECKOUT_SHA}\n        with:\n          ref: ${{{{ github.sha }}}}\n", f"      - uses: {CHECKOUT_SHA}\n        with:\n          ref: ${{{{ github.sha }}}}\n          path: sub\n", 1)),
            ("resolve-smoke-step1-repo", resolve_smoke_base.replace(f"      - uses: {CHECKOUT_SHA}\n        with:\n          ref: ${{{{ github.sha }}}}\n", f"      - uses: {CHECKOUT_SHA}\n        with:\n          ref: ${{{{ github.sha }}}}\n          repository: evil/repo\n", 1)),
            ("resolve-smoke-step2-no-id", resolve_smoke_base.replace("      - id: dispatch\n", "      - name: dispatch\n")),
            ("resolve-smoke-step2-dup-id", resolve_smoke_base.replace("      - id: guard\n", "      - id: dispatch\n", 1)),
            ("resolve-smoke-step2-shell", resolve_smoke_base.replace("      - id: dispatch\n        shell: bash\n", "      - id: dispatch\n        shell: sh\n")),
            ("resolve-smoke-step2-wd", resolve_smoke_base.replace("      - id: dispatch\n        shell: bash\n", "      - id: dispatch\n        shell: bash\n        working-directory: sub\n")),
            ("resolve-smoke-step2-wrong-run", resolve_smoke_base.replace('        run: python3 -I infra/scripts/phase/phase.py resolve-smoke --github-output "$GITHUB_OUTPUT"\n', "        run: echo forged\n")),
            # bound_resolve_smoke_cmd individual predicate failures
            ("bound-smoke-non-lf", resolve_smoke_base.replace(
                '        run: bash infra/scripts/phase/phase.sh "$PREPARE_CMD"\n',
                '        run: "bash infra/scripts/phase/phase.sh \\"$PREPARE_CMD\\"\\u2028"\n',
            )),
            ("bound-smoke-multi-cmd", resolve_smoke_base.replace(
                '        run: bash infra/scripts/phase/phase.sh "$PREPARE_CMD"\n',
                '        run: "bash infra/scripts/phase/phase.sh \\"$PREPARE_CMD\\" && echo extra"\n',
            )),
            ("bound-smoke-wrong-output", resolve_smoke_base.replace(
                "          PREPARE_CMD: ${{ needs.resolve.outputs.prepare_cmd }}\n",
                "          PREPARE_CMD: ${{ needs.resolve.outputs.run_cmd }}\n",
            )),
            ("bound-smoke-missing-needs", resolve_smoke_base.replace(
                "  run:\n    needs: [authorize, resolve]\n",
                "  run:\n    needs: [authorize]\n",
            )),
            # Spoofed resolve-smoke job (guard line tampered)
            ("spoofed-resolve-smoke-guard", resolve_smoke_base.replace(
                '          test "$PARCHWELL_CONFIRM_SMOKE" = true\n',
                "          true\n",
            )),
            # Spoofed resolve-smoke job (unbound output)
            ("spoofed-resolve-smoke-unbound-output", resolve_smoke_base.replace(
                "      prepare_cmd: ${{ steps.dispatch.outputs.prepare_cmd }}\n",
                "      prepare_cmd: prepare-foo\n",
            )),
            # Conditional setup step referenced by destroy when primary workload step omits gate
            ("cond-setup-primary-workload-ungated", cond_setup_ok.replace(
                "      - name: SmokeRun\n        if: steps.guard.outputs.workload == 'true'\n",
                "      - name: SmokeRun\n",
            )),
            # Conditional setup step referenced by destroy when primary workload step adds always()
            ("cond-setup-primary-workload-always", cond_setup_ok.replace(
                "      - name: SmokeRun\n        if: steps.guard.outputs.workload == 'true'\n",
                "      - name: SmokeRun\n        if: always()\n",
            )),
            # Sweeper stop job with start-cluster after stop-cluster (Codex Security P2 5111715045)
            ("sweeper-start-after-stop", base + (
                "      - name: Restart\n"
                "        if: always()\n"
                "        shell: bash\n"
                "        run: bash infra/scripts/lifecycle/lifecycle.sh start-cluster\n"
            )),
            # Sweeper stop job with apply-cluster before stop-cluster
            ("sweeper-apply-cluster-before-stop", base.replace(
                "      - name: Stop cluster\n",
                "      - name: BadApplyCluster\n"
                "        shell: bash\n"
                "        run: bash infra/scripts/lifecycle/lifecycle.sh apply-cluster\n"
                "      - name: Stop cluster\n",
            )),
            # Sweeper stop job with non-reporting step after stop-cluster
            ("sweeper-non-report-after-stop", base + (
                "      - name: Extra\n"
                "        if: always()\n"
                "        shell: bash\n"
                "        run: echo after\n"
            )),
            # Sweeper stop job with non-upload-artifact allowlisted uses after stop-cluster
            ("sweeper-checkout-after-stop", base + (
                "      - name: CheckoutAfter\n"
                "        if: always()\n"
                f"        uses: {CHECKOUT_SHA}\n"
            )),
            # Sweeper stop job with report step using custom shell or working-directory after stop-cluster
            ("sweeper-report-custom-shell-after-stop", base + (
                "      - name: Report\n"
                "        if: always()\n"
                "        shell: sh\n"
                "        run: bash infra/scripts/phase/phase.sh report\n"
            )),
            ("sweeper-report-wd-after-stop", base + (
                "      - name: Report\n"
                "        if: always()\n"
                "        shell: bash\n"
                "        working-directory: sub\n"
                "        run: bash infra/scripts/phase/phase.sh report\n"
            )),
            # Sweeper stop job with upload-artifact step that also defines run
            ("sweeper-upload-with-run-after-stop", base + (
                "      - name: UploadAndRun\n"
                "        if: always()\n"
                f"        uses: {UPLOAD_SHA}\n"
                "        run: echo sneak\n"
            )),
            # Downstream non-sweeper stop job with stop-cluster before its own destroy-ephemeral
            ("downstream-non-sweeper-stop-before-destroy", base.replace(
                "    environment: parchwell-sweeper\n", ""
            ).replace(
                "      - name: Stop cluster\n"
                "        if: always()\n"
                "        shell: bash\n"
                "        run: bash infra/scripts/lifecycle/lifecycle.sh stop-cluster\n",
                "      - name: Stop cluster\n"
                "        if: always()\n"
                "        shell: bash\n"
                "        run: bash infra/scripts/lifecycle/lifecycle.sh stop-cluster\n"
                "      - name: Destroy stop job\n"
                "        if: always()\n"
                "        shell: bash\n"
                "        run: bash infra/scripts/lifecycle/lifecycle.sh destroy-ephemeral\n",
            )),
            # Invalid authorize job causes sweeper stop-job needs.authorize.result == 'success' to fail
            ("sweeper-stop-invalid-staged-authorize", valid_staged_azure_workflow("sample-smoke.yml", extra_stop_job=True).replace(
                "--stage authorize", "--stage preflight"
            )),
        ]
        for label, mutated in r6_teardown_rejections:
            with self.subTest(r6_teardown=label):
                code, _, err = self.check_single_workflow(mutated)
                self.assertEqual(code, 1, f"{label} unexpectedly passed")
                self.assertIn("workflow-gate: missing-teardown-guard: ", err, f"{label}: {err}")
                if label != "sweeper-stop-invalid-staged-authorize":
                    self.assertNotIn("workflow-gate: missing-dispatch-budget: ", err, f"{label}: {err}")

    # T10
    def test_committed_tree_non_gate_workflows(self):
        standard = (
            "archive-smoke.yml",
            "b10-abrupt-trial.yml",
            "c06-static-smoke.yml",
            "c14-fencing-smoke.yml",
            "c18-stop-smoke.yml",
            "cluster-smoke.yml",
            "k02-cpu-smoke.yml",
            "k03-heap-cluster-trial.yml",
            "k03-heap-trial.yml",
            "k03-memory-smoke.yml",
            "k03-producer-smoke.yml",
            "scenario-rehearsal.yml",
            "scenario-smoke.yml",
            "scenario.yml",
        )
        extract = (
            "c05-throttle-extract.yml",
            "c18-attribution-extract.yml",
            "h02-client-lag.yml",
            "h02-lag-log.yml",
            "judge-recount.yml",
            "published-inputs-smoke.yml",
        )
        for name in standard:
            with self.subTest(standard=name):
                code, out, err = run_gate(["check", "--root", str(REPO_ROOT), "--files", f".github/workflows/{name}"])
                self.assertEqual(code, 0, f"{name} failed:\n{err}")
                self.assertEqual(out, "workflow-gate: PASS 1 workflow file(s) checked\n")
        for name in extract:
            with self.subTest(extract=name):
                code, _, err = run_gate(["check", "--root", str(REPO_ROOT), "--files", f".github/workflows/{name}"])
                self.assertEqual(code, 1, f"{name} unexpectedly passed")
                finding_codes = [
                    line[len("workflow-gate: ") :].split(":", 1)[0]
                    for line in err.splitlines()
                    if line.startswith("workflow-gate: ") and not line.startswith(("workflow-gate: rule ", "workflow-gate: fix "))
                ]
                self.assertTrue(finding_codes, err)
                self.assertEqual(set(finding_codes), {"missing-teardown-guard"}, f"{name}: {err}")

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
