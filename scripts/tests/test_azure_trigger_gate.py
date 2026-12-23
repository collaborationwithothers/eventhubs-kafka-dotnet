#!/usr/bin/env python3
"""Tests for scripts/azure-trigger-gate.py (hard safety rule 9)."""

import sys
if sys.platform == 'darwin':
    sys.exit('scripts/tests/test_azure_trigger_gate.py: not supported on macOS; run ./scripts/mac-checks.sh --python scripts/tests/test_azure_trigger_gate.py')
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

REPO = pathlib.Path(__file__).resolve().parents[2]
SCRIPT = REPO / "scripts" / "azure-trigger-gate.py"
PREFIX = "azure-trigger-gate: "
LOGIN = "      - uses: azure/login@v2\n"


def workflow(on, top="", job_extra="", steps="      - run: 'true'\n", more_jobs=""):
    """The plan's `W` with the named change: one job `run` on ubuntu-24.04."""
    return (
        f"on: {on}\n{top}jobs:\n  run:\n    runs-on: ubuntu-24.04\n{job_extra}"
        f"    steps:\n{steps}{more_jobs}"
    )


RULE_9 = 'AGENTS.md "Hard safety rules" rule 9'
FIXES = {
    "forbidden-trigger": "undo this pull request's change to that workflow: remove the trigger or the Azure marker "
                         'it added, which the markers after "with" name; an agent never changes an existing '
                         "workflow's triggers (rule 8)",
    "unreadable": "make the workflow plain YAML the gate can read: no duplicate keys, no << merge keys, and on, jobs, "
                  "steps, environment, permissions, uses and runs-on of the types it accepts",
    "error": "run from the repository root, or pass --root, with PyYAML installed as the workflow step installs it",
}


def pointers(codes):
    """The rule pointer lines of each distinct code, in order of first appearance."""
    lines = []
    for code in dict.fromkeys(codes):
        lines += [f"{PREFIX}rule {code}: {RULE_9}", f"{PREFIX}fix {code}: {FIXES[code]}"]
    return lines


def finding(path, event, markers):
    return f"{PREFIX}forbidden-trigger: .github/workflows/{path}: {event} with {markers}"


class Case(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = pathlib.Path(self.temp.name)
        (self.root / ".github" / "workflows").mkdir(parents=True)

    def put(self, name, text):
        path = self.root / ".github" / "workflows" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def run_gate(self, *args, root=None):
        result = subprocess.run(
            [sys.executable, "-I", str(SCRIPT), *(args or ("--root", str(root or self.root)))],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=False,
        )
        return result.returncode, result.stdout, result.stderr

    def expect_findings(self, text, *lines, name="a.yml"):
        self.put(name, text)
        code, out, err = self.run_gate()
        self.assertEqual((code, out), (1, ""), err)
        codes = [line[len(PREFIX):].split(":", 1)[0] for line in lines]
        self.assertEqual(err, "".join(line + "\n" for line in list(lines) + pointers(codes)))

    def expect_pass(self, text, count=1, name="a.yml"):
        self.put(name, text)
        code, out, err = self.run_gate()
        self.assertEqual((code, err), (0, ""), out)
        self.assertEqual(out, f"{PREFIX}pass: {count} workflow files checked\n")


class CommittedTree(Case):
    def test_t01_committed_tree(self):
        expected = sum(
            1
            for directory, _, names in os.walk(REPO / ".github" / "workflows")
            for name in names
            if name.lower().endswith((".yml", ".yaml"))
        )
        code, out, err = self.run_gate("--root", str(REPO))
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(out, f"{PREFIX}pass: {expected} workflow files checked\n")


class MarkerTests(Case):
    def test_t02_environment(self):
        self.expect_findings(
            workflow("pull_request", job_extra="    environment: parchwell-scenarios\n"),
            finding("a.yml", "pull_request", "environment:parchwell-scenarios"),
        )

    def test_t03_environment_mapping_and_case(self):
        self.expect_findings(
            workflow("[merge_group]", job_extra="    environment: {name: Parchwell-Sweeper}\n"),
            finding("a.yml", "merge_group", "environment:parchwell-sweeper"),
        )

    def test_t04_environment_expression(self):
        self.expect_findings(
            workflow("{pull_request_target: {}}", job_extra="    environment: '${{ inputs.target }}'\n"),
            finding("a.yml", "pull_request_target", "environment:expression"),
        )

    def test_t05_other_environment_passes(self):
        self.expect_pass(workflow("pull_request", job_extra="    environment: parchwell-wait-timer-test\n"))

    def test_t06_workflow_id_token(self):
        self.expect_findings(
            workflow("pull_request", top="permissions: {id-token: write}\n"),
            finding("a.yml", "pull_request", "id-token:write"),
        )

    def test_t07_job_id_token(self):
        self.expect_findings(
            workflow("pull_request", job_extra="    permissions: {id-token: WRITE}\n"),
            finding("a.yml", "pull_request", "id-token:write"),
        )

    def test_t08_write_all(self):
        for top, job in (("permissions: write-all\n", ""), ("", "    permissions: Write-All\n")):
            with self.subTest(top=top, job=job):
                self.expect_findings(
                    workflow("pull_request", top=top, job_extra=job),
                    finding("a.yml", "pull_request", "id-token:write"),
                )

    def test_t09_id_token_none_and_read_all_pass(self):
        for top in ("permissions: {id-token: none}\n", "permissions: read-all\n"):
            with self.subTest(top=top):
                self.expect_pass(workflow("pull_request", top=top))

    def test_t10_azure_login(self):
        for uses in ("azure/login@v2", "Azure/Login@7184910d9eb2b1c5e48f7073824a90609bb9b6d6", "azure/login"):
            with self.subTest(uses=uses):
                self.expect_findings(
                    workflow("pull_request", steps=f"      - uses: {uses}\n"),
                    finding("a.yml", "pull_request", "azure/login"),
                )

    def test_t11_lookalike_action_passes(self):
        self.expect_pass(workflow("pull_request", steps="      - uses: azure/login-helper@v1\n"))

    def test_t12_secrets(self):
        for value in ("${{ secrets.AZURE_CLIENT_ID }}", "${{ secrets [ 'arm_tenant_id' ] }}"):
            with self.subTest(value=value):
                self.expect_findings(
                    workflow("pull_request", steps=f"      - run: 'true'\n        env:\n          X: \"{value}\"\n"),
                    finding("a.yml", "pull_request", "secrets:azure"),
                )

    def test_t13_other_secret_passes(self):
        steps = (
            "      - run: 'true'\n        env:\n"
            "          A: ${{ secrets.GITHUB_TOKEN }}\n          B: ${{ secrets.AZUREISH }}\n"
        )
        self.expect_pass(workflow("pull_request", steps=steps))


class ReusableTests(Case):
    CALLER = workflow("pull_request", steps="      - run: 'true'\n", more_jobs="  call:\n    uses: ./.github/workflows/b.yml\n")
    CALL_LINE = finding("a.yml", "pull_request", "reusable:./.github/workflows/b.yml")

    def test_t14_local_reusable_reaching_azure(self):
        self.put("b.yml", workflow("workflow_call", steps=LOGIN))
        self.expect_findings(self.CALLER, self.CALL_LINE)

    def test_t15_local_reusable_without_markers_passes(self):
        self.put("b.yml", workflow("workflow_call"))
        self.expect_pass(self.CALLER, count=2)

    def test_t16_missing_callee(self):
        self.expect_findings(self.CALLER, self.CALL_LINE)

    def test_t17_loop(self):
        self.put("b.yml", "on: workflow_call\njobs:\n  call:\n    uses: ./.github/workflows/a.yml\n")
        self.expect_findings(self.CALLER, self.CALL_LINE)

    def test_t18_other_repository_and_other_forms(self):
        for uses in (
            "octo-org/repo/.github/workflows/x.yml@v1",
            "./.github/workflows/../x.yml",
            "./.github/workflows/sub/x.yml",
        ):
            with self.subTest(uses=uses):
                self.expect_findings(
                    workflow("pull_request", more_jobs=f"  call:\n    uses: {uses}\n"),
                    finding("a.yml", "pull_request", f"reusable:{uses}"),
                )

    def test_t26_unreadable_callee(self):
        self.put("b.yml", "on: [\n")
        self.put("a.yml", self.CALLER)
        code, out, err = self.run_gate()
        self.assertEqual((code, out), (1, ""))
        lines = err.splitlines()
        self.assertEqual(len(lines), 6, err)
        self.assertEqual(lines[0], self.CALL_LINE)
        self.assertTrue(lines[1].startswith(f"{PREFIX}unreadable: .github/workflows/b.yml: "), lines[1])
        self.assertEqual(lines[2:], pointers(["forbidden-trigger", "unreadable"]))


class TriggerAndOrderTests(Case):
    def test_t19_trigger_forms(self):
        cases = (
            ("merge_group", "merge_group"),
            ("[push, Pull_Request_Target]", "pull_request_target"),
            ("{pull_request: {types: [opened]}, workflow_dispatch: {}}", "pull_request"),
        )
        for on, event in cases:
            with self.subTest(on=on):
                self.expect_findings(workflow(on, steps=LOGIN), finding("a.yml", event, "azure/login"))

    def test_t20_allowed_triggers_pass(self):
        on = "{workflow_dispatch: {}, schedule: [{cron: '0 0 * * *'}], push: {branches: [main]}}"
        steps = LOGIN + "      - run: 'true'\n        env:\n          X: ${{ secrets.AZURE_X }}\n"
        self.expect_pass(
            workflow(
                on,
                top="permissions: {id-token: write}\n",
                job_extra="    environment: parchwell-scenarios\n",
                steps=steps,
                more_jobs=(
                    "  sweeper:\n    runs-on: ubuntu-24.04\n    environment: parchwell-sweeper\n"
                    "    steps:\n      - run: 'true'\n"
                    "  dynamic:\n    runs-on: ubuntu-24.04\n    environment: '${{ inputs.x }}'\n"
                    "    steps:\n      - run: 'true'\n"
                ),
            )
        )

    def test_t21_no_marker_passes(self):
        self.expect_pass(workflow("[pull_request, pull_request_target, merge_group]"))

    def test_t22_several_events_and_markers(self):
        text = (
            "on: [merge_group, pull_request]\n"
            "jobs:\n"
            "  x:\n    runs-on: ubuntu-24.04\n    environment: parchwell-sweeper\n"
            "    permissions: {id-token: write}\n    steps:\n      - run: 'true'\n"
            "  y:\n    runs-on: ubuntu-24.04\n    environment: parchwell-scenarios\n"
            "    steps:\n      - uses: azure/login@v2\n"
            "      - run: 'true'\n        env:\n          X: ${{ secrets.AZURE_X }}\n"
            "  z:\n    uses: ./.github/workflows/c.yml\n"
        )
        markers = (
            "environment:parchwell-sweeper,environment:parchwell-scenarios,id-token:write,"
            "azure/login,secrets:azure,reusable:./.github/workflows/c.yml"
        )
        self.expect_findings(
            text,
            finding("a.yml", "pull_request", markers),
            finding("a.yml", "merge_group", markers),
        )

    def test_pointer_block_after_findings(self):
        self.put("a.yml", "on: [merge_group, pull_request]\njobs:\n  y:\n    runs-on: ubuntu-24.04\n"
                          "    steps:\n      - uses: azure/login@v2\n")
        code, out, err = self.run_gate()
        self.assertEqual((code, out), (1, ""))
        self.assertEqual(err.splitlines(), [
            finding("a.yml", "pull_request", "azure/login"),
            finding("a.yml", "merge_group", "azure/login"),
            f'{PREFIX}rule forbidden-trigger: AGENTS.md "Hard safety rules" rule 9',
            f"{PREFIX}fix forbidden-trigger: {FIXES['forbidden-trigger']}",
        ])

    def test_t23_file_order_and_extensions(self):
        text = workflow("pull_request", steps=LOGIN)
        for name in ("b.yaml", "A.YML", "sub/c.yml", "d.txt"):
            self.put(name, text)
        code, out, err = self.run_gate()
        self.assertEqual((code, out), (1, ""))
        self.assertEqual(
            err,
            "".join(
                finding(name, "pull_request", "azure/login") + "\n"
                for name in ("A.YML", "b.yaml", "sub/c.yml")
            )
            + "".join(line + "\n" for line in pointers(["forbidden-trigger"])),
        )

    def test_t24_ignored_files_pass(self):
        self.put("d.txt", workflow("pull_request", steps=LOGIN))
        code, out, err = self.run_gate()
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(out, f"{PREFIX}pass: 0 workflow files checked\n")


class UnreadableTests(Case):
    def test_t25_unreadable(self):
        cases = {
            "invalid yaml": "on: [\n",
            "duplicate on": "on: pull_request\non: push\njobs: {}\n",
            "merge key": "x: &x {a: b}\non: pull_request\njobs:\n  run:\n    <<: *x\n    runs-on: u\n",
            "top-level list": "- a\n- b\n",
            "no on": "jobs:\n  run:\n    runs-on: u\n",
            "on list item not a string": "on: [{a: b}]\njobs: {}\n",
            "no jobs": "on: pull_request\n",
            "jobs list": "on: pull_request\njobs: [a]\n",
            "job list": "on: pull_request\njobs:\n  run: [a]\n",
            "steps mapping": "on: pull_request\njobs:\n  run:\n    steps: {a: b}\n",
            "steps list of strings": "on: pull_request\njobs:\n  run:\n    steps: [a]\n",
            "environment without name": "on: pull_request\njobs:\n  run:\n    environment: {url: x}\n    steps: []\n",
            "permissions list": "on: pull_request\npermissions: [a]\njobs:\n  run:\n    steps: []\n",
            "job uses list": "on: pull_request\njobs:\n  run:\n    uses: [a]\n",
        }
        for label, text in cases.items():
            with self.subTest(label):
                self.put("a.yml", text)
                code, out, err = self.run_gate()
                self.assertEqual((code, out), (1, ""), err)
                prefix = f"{PREFIX}unreadable: .github/workflows/a.yml: "
                lines = err.splitlines()
                self.assertEqual(len(lines), 3, err)
                self.assertTrue(lines[0].startswith(prefix), lines[0])
                self.assertEqual(lines[1:], pointers(["unreadable"]))
                self.assertTrue(lines[0][len(prefix):].strip(), lines[0])


class CommandLineTests(Case):
    def test_t27_no_workflow_directory(self):
        with tempfile.TemporaryDirectory() as empty:
            code, out, err = self.run_gate(root=empty)
        self.assertEqual((code, out), (2, ""))
        self.assertEqual(err, f"{PREFIX}error: no workflow directory\n" + "".join(l + "\n" for l in pointers(["error"])))

    def test_error_has_pointer(self):
        with tempfile.TemporaryDirectory() as empty:
            code, out, err = self.run_gate(root=empty)
        self.assertEqual((code, out), (2, ""))
        self.assertEqual(err.splitlines(), [f"{PREFIX}error: no workflow directory"] + pointers(["error"]))
        self.assertEqual(err.splitlines()[1], f'{PREFIX}rule error: AGENTS.md "Hard safety rules" rule 9')

    def test_t28_usage_error(self):
        code, out, err = self.run_gate("--unknown")
        self.assertEqual((code, out), (2, ""))
        self.assertEqual(err.splitlines()[1:], pointers(["error"]))


HOSTED = (
    "ubuntu-slim ubuntu-latest ubuntu-24.04 ubuntu-22.04 ubuntu-26.04 windows-latest windows-2025 "
    "windows-2025-vs2026 windows-2022 ubuntu-24.04-arm ubuntu-22.04-arm ubuntu-26.04-arm windows-11-arm "
    "windows-11-vs2026-arm macos-15-intel macos-26-intel macos-latest macos-15 macos-26 xcode-27"
).split()


def runner_workflow(runs_on, on="pull_request"):
    """The plan's `W` with job `run`'s `runs-on` replaced by the given YAML value."""
    return f"on: {on}\njobs:\n  run:\n    runs-on: {runs_on}\n    steps:\n      - run: 'true'\n"


class RunnerTests(Case):
    def expect_runner(self, runs_on, marker):
        with self.subTest(runs_on=runs_on):
            self.expect_findings(runner_workflow(runs_on), finding("a.yml", "pull_request", marker))

    def test_t30_private_network_runner(self):
        for runs_on in (
            "'${{ vars.PARCHWELL_RUNNER_LABEL }}'",
            "'${{vars.parchwell_runner_label}}'",
            "\"${{ vars['PARCHWELL_RUNNER_LABEL'] }}\"",
            "['${{ vars.PARCHWELL_RUNNER_LABEL }}']",
        ):
            self.expect_runner(runs_on, "runs-on:parchwell-runner")

    def test_t31_other_expressions(self):
        for runs_on in ("'${{ matrix.os }}'", "'${{ vars.PARCHWELL_RUNNER_LABEL_2 }}'", "'${{ inputs.runner }}'"):
            self.expect_runner(runs_on, "runs-on:expression")

    def test_t32_mapping(self):
        for runs_on in ("{group: build-runners}", "{labels: ubuntu-24.04}", "{group: g, labels: [ubuntu-24.04]}"):
            self.expect_runner(runs_on, "runs-on:mapping")

    def test_t33_unknown_labels(self):
        for runs_on in ("self-hosted", "Ubuntu-24.04", "ubuntu-20.04", "[ubuntu-24.04, gpu]", "'ubuntu-24.04 '"):
            self.expect_runner(runs_on, "runs-on:label")

    def test_t34_hosted_labels_pass(self):
        self.assertEqual(len(HOSTED), 20)
        for runs_on in (*HOSTED, "[ubuntu-24.04]", "[ubuntu-latest, ubuntu-latest]"):
            with self.subTest(runs_on=runs_on):
                self.expect_pass(runner_workflow(runs_on))

    def test_t35_missing_runner(self):
        self.expect_findings(
            "on: pull_request\njobs:\n  run:\n    steps:\n      - run: 'true'\n",
            finding("a.yml", "pull_request", "runs-on:missing"),
        )

    def test_t36_runner_marker_order(self):
        steps = "    steps:\n      - run: 'true'\n"
        text = (
            "on: pull_request\njobs:\n"
            f"  a:\n    runs-on: self-hosted\n{steps}"
            f"  b:\n{steps}"
            f"  c:\n    runs-on: {{group: g}}\n{steps}"
            f"  d:\n    runs-on: '${{{{ matrix.os }}}}'\n{steps}"
            f"  e:\n    runs-on: '${{{{ vars.PARCHWELL_RUNNER_LABEL }}}}'\n{steps}"
            f"  f:\n    runs-on: [self-hosted, linux]\n{steps}"
        )
        self.expect_findings(
            text,
            finding(
                "a.yml",
                "pull_request",
                "runs-on:parchwell-runner,runs-on:expression,runs-on:mapping,runs-on:label,runs-on:missing",
            ),
        )

    def test_t37_runner_in_a_called_workflow(self):
        self.put("b.yml", runner_workflow("'${{ vars.PARCHWELL_RUNNER_LABEL }}'", on="workflow_call"))
        self.expect_findings(
            "on: pull_request\njobs:\n  call:\n    uses: ./.github/workflows/b.yml\n",
            finding("a.yml", "pull_request", "reusable:./.github/workflows/b.yml"),
        )

    def test_t38_private_runner_without_forbidden_trigger_passes(self):
        on = "{workflow_dispatch: {}, schedule: [{cron: '0 0 * * *'}]}"
        self.expect_pass(runner_workflow("'${{ vars.PARCHWELL_RUNNER_LABEL }}'", on=on))

    def test_t39_unreadable_runner(self):
        for runs_on in ("[]", "[[a]]", "[{a: b}]", "{}"):
            with self.subTest(runs_on=runs_on):
                self.put("a.yml", runner_workflow(runs_on))
                code, out, err = self.run_gate()
                self.assertEqual((code, out), (1, ""), err)
                prefix = f"{PREFIX}unreadable: .github/workflows/a.yml: "
                self.assertEqual(len(err.splitlines()), 3, err)
                self.assertEqual(err.splitlines()[1:], pointers(["unreadable"]))
                self.assertTrue(err.startswith(prefix) and err[len(prefix):].strip(), err)


R10_BLOCK = """\
      - name: Check Azure workflow triggers
        if: ${{ !cancelled() }}
        shell: bash
        run: |
          set -euo pipefail
          wheel_name=pyyaml-6.0.3-cp312-cp312-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl
          mkdir -p "$RUNNER_TEMP/azure-trigger-gate-wheel"
          wheel="$RUNNER_TEMP/azure-trigger-gate-wheel/$wheel_name"
          curl --fail --silent --show-error --location --proto '=https' --output "$wheel" "https://files.pythonhosted.org/packages/8b/9d/b3589d3877982d4f2329302ef98a8026e7f4443c765c46cfecc8858c6b4b/$wheel_name"
          printf '%s  %s\\n' ba1cc08a7ccde2d2ec775841541641e4548226580ab850948cbfda66a1befcdc "$wheel" | sha256sum --check --strict
          python3 -I -m venv "$RUNNER_TEMP/azure-trigger-gate"
          "$RUNNER_TEMP/azure-trigger-gate/bin/python" -I -m pip install --no-index --no-deps --disable-pip-version-check "$wheel"
          "$RUNNER_TEMP/azure-trigger-gate/bin/python" -I scripts/azure-trigger-gate.py
      - name: Test the Azure trigger gate
        if: ${{ !cancelled() }}
        run: |
          "$RUNNER_TEMP/azure-trigger-gate/bin/python" -I -m unittest discover -s scripts/tests -p test_azure_trigger_gate.py -v
"""


class ExtraContractTests(Case):
    def test_reusable_markers_are_listed_once(self):
        self.put("b.yml", workflow("workflow_call", steps=LOGIN))
        text = workflow(
            "pull_request",
            more_jobs="  one:\n    uses: ./.github/workflows/b.yml\n  two:\n    uses: ./.github/workflows/b.yml\n",
        )
        self.expect_findings(text, finding("a.yml", "pull_request", "reusable:./.github/workflows/b.yml"))

    def test_help_is_a_usage_error(self):
        code, out, _ = self.run_gate("-h")
        self.assertEqual((code, out), (2, ""))

    def test_deep_nesting_is_unreadable(self):
        self.put("a.yml", "on: " + "[" * 5000 + "\n")
        code, out, err = self.run_gate()
        self.assertEqual((code, out), (1, ""))
        self.assertTrue(err.startswith(f"{PREFIX}unreadable: .github/workflows/a.yml: "), err)
        self.assertEqual(len(err.splitlines()), 3)
        self.assertEqual(err.splitlines()[1:], pointers(["unreadable"]))


class WiringTests(unittest.TestCase):
    def test_t29_wiring(self):
        text = (REPO / ".github" / "workflows" / "dotnet-verification.yml").read_text(encoding="utf-8")
        self.assertEqual(text.count(R10_BLOCK), 1)
        self.assertEqual(text.count("      - name: Check Azure workflow triggers\n"), 1)
        start = text.index(R10_BLOCK)
        end_marker = "      - name: Test the verifier test gate\n"
        self.assertEqual(text[start + len(R10_BLOCK):].index(end_marker), 0)
        job = text.index("  dotnet-verification:\n")
        next_job = text.index("  lifecycle-verification:\n")
        self.assertTrue(job < start < next_job)
        before = text[job:start].rstrip("\n").split("\n      - name: ")[-1]
        self.assertTrue(before.startswith("Check every test project passed"), before[:60])
        for forbidden in ("GH_TOKEN", "secrets.", "env:"):
            self.assertNotIn(forbidden, R10_BLOCK)


if __name__ == "__main__":
    unittest.main()
