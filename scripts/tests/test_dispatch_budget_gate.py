"""Unit tests for scripts/dispatch-budget-gate.py."""

import base64
import contextlib
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
import urllib.error


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts/dispatch-budget-gate.py"
PHASE_SCRIPT = ROOT / "infra/scripts/phase/phase.py"

SPEC = importlib.util.spec_from_file_location("dispatch_budget_gate", SCRIPT)
GATE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
sys.modules[SPEC.name] = GATE
SPEC.loader.exec_module(GATE)

REPO = GATE.REPOSITORY
OWNER = GATE.OWNER_LOGIN
AGENT = GATE.AGENT_LOGIN
SHA = "a" * 40


def make_env(workflow="scenario.yml", **overrides):
    env = {
        "GITHUB_REPOSITORY": REPO,
        "GITHUB_REF": "refs/heads/main",
        "GITHUB_EVENT_NAME": "workflow_dispatch",
        "GITHUB_SHA": SHA,
        "GITHUB_RUN_ID": "200",
        "GITHUB_RUN_ATTEMPT": "1",
        "GITHUB_WORKFLOW_REF": f"{REPO}/.github/workflows/{workflow}@refs/heads/main",
        "GITHUB_TOKEN": "ghs_secret_sentinel",
    }
    env.update(overrides)
    return env


def make_issue(number=100, *, state="open", body="Outcome\nTest", labels=("ready-for-agent",), pull_request=False):
    data = {
        "number": number,
        "state": state,
        "body": body,
        "labels": [{"name": name} for name in labels],
    }
    if pull_request:
        data["pull_request"] = {"url": f"https://api.github.com/repos/{REPO}/pulls/{number}"}
    return data


def make_event(event_id, event_type, created_at, actor=OWNER, label="ready-for-agent"):
    return {
        "id": event_id,
        "event": event_type,
        "created_at": created_at,
        "actor": {"login": actor},
        "label": {"name": label},
    }


def make_comment(
    comment_id,
    body,
    *,
    author=AGENT,
    association="MEMBER",
    created_at="2026-12-30T09:50:00Z",
    updated_at="2026-12-30T09:59:59Z",
):
    return {
        "id": comment_id,
        "user": {"login": author},
        "author_association": association,
        "created_at": created_at,
        "updated_at": updated_at,
        "body": body,
    }


def make_reaction(login=OWNER, content="+1", created_at="2026-12-30T10:05:00Z"):
    return {
        "user": {"login": login},
        "content": content,
        "created_at": created_at,
    }


def make_run(
    run_id,
    workflow="scenario.yml",
    *,
    display_title="Scenario H02 (smoke) issue #100",
    created_at="2026-12-30T10:10:00Z",
    head_branch="main",
    head_sha=SHA,
    conclusion="success",
    run_attempt=1,
    path=None,
):
    return {
        "id": run_id,
        "head_branch": head_branch,
        "head_sha": head_sha,
        "path": path or f".github/workflows/{workflow}",
        "created_at": created_at,
        "conclusion": conclusion,
        "display_title": display_title,
        "run_attempt": run_attempt,
    }


def make_job(name, status="completed", conclusion="success"):
    return {"name": name, "status": status, "conclusion": conclusion}


class FakeGitHubClient(GATE.GitHubClient):
    """In-memory stub overriding get_json while keeping pagination and caps live."""

    def __init__(self, routes):
        super().__init__(token="ghs_secret_sentinel", offline_dir=None)
        self.routes = routes

    def get_json(self, route_path, *, query=None, page=None):
        key = (route_path, page)
        if key in self.routes:
            value = self.routes[key]
        elif route_path in self.routes:
            value = self.routes[route_path]
        else:
            raise AssertionError(f"unexpected route: {route_path} page={page} query={query}")
        if isinstance(value, Exception):
            raise value
        return value


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data), encoding="utf-8")


class DispatchBudgetGateTests(unittest.TestCase):
    def invoke_with_client(self, argv, env, client):
        stdout = io.StringIO()
        stderr = io.StringIO()
        with mock.patch.object(GATE, "GitHubClient", return_value=client):
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                code = GATE.run_cli(argv, environ=env)
        return code, stdout.getvalue(), stderr.getvalue()

    def check_smoke(self, plan, target="c18-stop-smoke", *, workflow="scenario-smoke.yml",
                    flags=(), reason=None, usage=False, parents=(), extra=None, confirmed=True,
                    prior=None, rejected=False, attempt=1, standard=1, bonus=0, used=0, actions="false"):
        """Run the real CLI against synthetic issue, approval and workflow history."""
        approved = "2026-12-30T10:05:00Z"
        planned = "2026-12-30T10:00:00Z"
        runs = [prior] if prior is not None else []
        routes = {f"actions/workflows/{workflow}/runs": {"total_count": len(runs), "workflow_runs": runs}}
        for number, body in enumerate((plan, *parents), 100):
            routes[f"issues/{number}"] = make_issue(number)
            routes[f"issues/{number}/events"] = [make_event(number, "labeled", approved)]
            routes[f"issues/{number}/comments"] = [
                make_comment(number, body, created_at=planned, updated_at=planned)
            ]
        if parents:
            routes["issues/100"]["body"] = "Parent items: #101, #102\n"
        if extra is not None:
            decision = f"## Decision\nDispatch extra budget: {extra}\nConfirmation: thumbs-up required"
            routes["issues/100/comments"].append(
                make_comment(14, decision, created_at=approved, updated_at=approved)
            )
            routes["issues/comments/14/reactions"] = [make_reaction()] if confirmed else []
        if prior is not None or attempt == 2:
            jobs = [make_job("Authorize dispatch")]
            if rejected:
                jobs = [make_job("Authorize dispatch", conclusion="failure"), make_job("smoke", conclusion="skipped")]
            run_id = prior["id"] if prior is not None else 200
            routes[f"actions/runs/{run_id}/attempts/1/jobs"] = {"total_count": len(jobs), "jobs": jobs}

        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "out"
            argv = ["--workflow", workflow, "--issue-number", "100", "--github-output", str(output)]
            if target is not None:
                argv.extend(["--target", target])
            argv.extend(flags)
            env = make_env(workflow, GITHUB_RUN_ATTEMPT=str(attempt), GITHUB_ACTIONS=actions)
            client = FakeGitHubClient(routes)
            if usage:
                with self.assertRaises(SystemExit) as error:
                    self.invoke_with_client(argv, env, client)
                self.assertEqual(error.exception.code, 2)
                self.assertFalse(output.exists())
                return
            code, out, err = self.invoke_with_client(argv, env, client)
            if reason:
                self.assertEqual(code, 1, out + err)
                counts = " allowed=1 used=1" if reason == "budget_exhausted" else ""
                self.assertEqual(out, f"dispatch_budget_gate=fail reason={reason} workflow={workflow} issue=100{counts}\n")
                self.assertFalse(output.exists())
                return
            self.assertEqual(code, 0, out + err)
            key = workflow if target is None else f"{workflow}:{target}"
            self.assertEqual(
                out,
                f"dispatch_budget_gate=pass workflow={workflow} issue=100 target={key} "
                f"standard={standard} extra={bonus} used={used} attempt={attempt} rehearsal=not_applicable\n",
            )
            expected = (
                f"authorized=true\nauthorized_attempt={attempt}\nbudget_allowed={standard + bonus}\n"
                f"budget_used={used + 1}\nissue_number=100\n"
            )
            if target is not None:
                expected += f"authorized_target={target}\n"
            self.assertEqual(output.read_bytes(), expected.encode())

    def test_actions_unmigrated_workflow_keeps_single_gate(self):
        self.check_smoke("Dispatch budget: workflow=cluster-smoke.yml runs=1",
                         target=None, workflow="cluster-smoke.yml", actions="true")

    def test_smoke_cli(self):
        plan = "Dispatch budget: workflow=scenario-smoke.yml target=c18-stop-smoke runs=1"
        self.check_smoke(plan)
        for target in (None, "", "C18-stop-smoke", "c18-stop-smoke ", "unknown-smoke"):
            with self.subTest(target=target):
                grant = plan.replace("c18-stop-smoke", target) if target == "unknown-smoke" else plan
                self.check_smoke(grant, target, reason="invalid_target")
        with mock.patch.object(GATE, "SMOKE_TARGETS", {"C18-stop-smoke"}):
            self.check_smoke(plan, "C18-stop-smoke", reason="invalid_target")
        for workflow, flags in (
            ("scenario-smoke.yml", ("--scenario", "C03")),
            ("scenario-smoke.yml", ("--run-kind", "smoke")),
            ("scenario.yml", ("--scenario", "H02")),
            ("cluster-smoke.yml", ()),
        ):
            with self.subTest(workflow=workflow, flags=flags):
                self.check_smoke(plan, workflow=workflow, flags=flags, reason="invalid_target")
        self.check_smoke(plan, flags=("--target", "c06-static-smoke"), usage=True)
        self.check_smoke(plan, target=None, flags=("--target",), usage=True)

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "registry.json"
            registry = json.loads(GATE.REGISTRY_FILE.read_bytes())
            del registry["smokes"]
            for copy in (registry, dict(registry, smokes=[])):
                write_json(path, copy)
                with mock.patch.object(GATE, "SMOKE_TARGETS", GATE.load_registry(path)[1]):
                    self.check_smoke(plan, reason="invalid_target")

    def test_smoke_lines(self):
        plan = "Dispatch budget: workflow=scenario-smoke.yml target=c18-stop-smoke runs=1"
        legacy = "Dispatch budget: workflow=scenario-smoke.yml runs=1"
        self.check_smoke(plan, "c06-static-smoke", reason="no_approved_budget")
        self.check_smoke(legacy, reason="no_approved_budget")
        self.check_smoke(f"{legacy}\n{plan}")
        self.check_smoke(plan + "\n" + plan.replace("c18-stop-smoke", "retired-smoke"))
        self.check_smoke(f"{legacy}\nDispatch budget: workflow=cluster-smoke.yml runs=1",
                         target=None, workflow="cluster-smoke.yml")
        self.check_smoke(f"{plan}\n{plan}", reason="duplicate_budget_entry")
        for line in (
            "workflow=scenario-smoke.yml target= runs=1",
            "workflow=scenario-smoke.yml target=C18-stop-smoke runs=1",
            "workflow=scenario-smoke.yml target=c18-stop-smoke scenario=C03 runs=1",
            "workflow=scenario-smoke.yml target=c18-stop-smoke runs=0",
            "workflow=scenario-smoke.yml runs=1 target=c18-stop-smoke",
            "workflow=cluster-smoke.yml target=c18-stop-smoke runs=1",
        ):
            with self.subTest(line=line):
                self.check_smoke(f"Dispatch budget: {line}", reason="malformed_budget_line")
                self.check_smoke(plan, extra=line, reason="malformed_budget_line")

    def test_smoke_sources(self):
        a = "Dispatch budget: workflow=scenario-smoke.yml target=c18-stop-smoke runs=1"
        b = "Dispatch budget: workflow=scenario-smoke.yml target=c06-static-smoke runs=1"
        none = "Dispatch budget: none"
        self.check_smoke(none, parents=(a, b))
        self.check_smoke(none, "c06-static-smoke", parents=(a, b))
        self.check_smoke(none, parents=(a, a), reason="ambiguous_parent_budget")
        extra = "workflow=scenario-smoke.yml target=c18-stop-smoke runs=1"
        self.check_smoke(none, extra=extra, standard=0, bonus=1)
        self.check_smoke(a, extra=extra, bonus=1)
        self.check_smoke(b, "c06-static-smoke", extra=extra)
        self.check_smoke(none, "c06-static-smoke", extra=extra, reason="no_approved_budget")
        self.check_smoke(none, extra=extra, confirmed=False, reason="no_approved_budget")

    def test_smoke_history(self):
        a, b = "c18-stop-smoke", "c06-static-smoke"
        plan = (f"Dispatch budget: workflow=scenario-smoke.yml target={a} runs=1\n"
                f"Dispatch budget: workflow=scenario-smoke.yml target={b} runs=1")

        def prior(title, **kwargs):
            return make_run(199, "scenario-smoke.yml", display_title=title, **kwargs)

        for spent, available in ((a, b), (b, a)):
            run = prior(f"Scenario smoke ({spent}) issue #100")
            self.check_smoke(plan, spent, prior=run, reason="budget_exhausted")
            self.check_smoke(plan, available, prior=run)

        title = f"Scenario smoke ({a}) issue #100"
        missing = prior(title)
        del missing["display_title"]
        self.check_smoke(plan, prior=missing, reason="budget_exhausted")
        for value in (f"Scenario smoke ({a}) issue #101", None, 7, "",
                      f"Scenario smoke ({b}) issue #100 text", f"Scenario smoke ({b}) issue #0"):
            with self.subTest(title=value):
                self.check_smoke(plan, prior=prior(value), reason="budget_exhausted")
        self.check_smoke(plan, prior=prior(title, created_at="2026-12-30T10:05:00Z"), reason="budget_exhausted")
        self.check_smoke(plan, prior=prior(title, created_at="2026-12-30T10:04:59Z"))
        self.check_smoke(plan, prior=prior(title, conclusion="failure"), rejected=True)
        self.check_smoke(plan, attempt=2, reason="budget_exhausted")
        self.check_smoke(plan.replace("runs=1", "runs=2", 1), prior=prior(title), standard=2, used=1)

    def test_pass_standard_budget_standalone_and_batch(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            output_file = tmp_path / "out.txt"
            summary_file = tmp_path / "summary.txt"
            plan_body = (
                "## Item plan\n"
                "Dispatch budget: workflow=scenario.yml scenario=H02 runs=1\n"
                "Dispatch budget: workflow=scenario.yml scenario=probe-batch-3 run_kind=smoke runs=1\n"
            )
            routes = {
                "issues/100": make_issue(100),
                ("issues/100/events", 1): [make_event(1, "labeled", "2026-12-30T10:00:00Z")],
                ("issues/100/comments", 1): [
                    make_comment(11, plan_body, updated_at="2026-12-30T10:00:00Z"),
                ],
                ("actions/workflows/scenario-rehearsal.yml/runs", 1): {
                    "total_count": 1,
                    "workflow_runs": [
                        make_run(
                            50,
                            "scenario-rehearsal.yml",
                            display_title="Rehearsal H02",
                            path=GATE.REHEARSAL_WORKFLOW_PATH,
                        )
                    ],
                },
                ("actions/workflows/scenario.yml/runs", 1): {"total_count": 0, "workflow_runs": []},
            }
            code, out, err = self.invoke_with_client(
                [
                    "--workflow", "scenario.yml",
                    "--issue-number", "100",
                    "--scenario", "H02",
                    "--github-output", str(output_file),
                    "--step-summary", str(summary_file),
                ],
                make_env(),
                FakeGitHubClient(routes),
            )
            self.assertEqual(code, 0, out + err)
            self.assertIn("dispatch_budget_gate=pass workflow=scenario.yml issue=100 target=scenario.yml:H02", out)
            self.assertIn("standard=1 extra=0 used=0 attempt=1 rehearsal=pass:50", out)
            self.assertEqual(
                output_file.read_text(encoding="utf-8"),
                "authorized=true\nauthorized_attempt=1\nbudget_allowed=1\nbudget_used=1\nissue_number=100\n",
            )
            self.assertEqual(summary_file.read_text(encoding="utf-8"), out)

            # Non-batch scenario accepts valid --run-kind and omits it from target key.
            code_nb, out_nb, err_nb = self.invoke_with_client(
                [
                    "--workflow", "scenario.yml",
                    "--issue-number", "100",
                    "--scenario", "H02",
                    "--run-kind", "smoke",
                ],
                make_env(),
                FakeGitHubClient(routes),
            )
            self.assertEqual(code_nb, 0, out_nb + err_nb)
            self.assertIn("target=scenario.yml:H02 standard=1 extra=0 used=0 attempt=1 rehearsal=pass:50", out_nb)

            # Batch scenario with updated_at < T_approved and offline directory mode.
            offline = tmp_path / "offline"
            write_json(offline / "issues/100.json", make_issue(100))
            write_json(offline / "issues/100/events.json", [make_event(1, "labeled", "2026-12-30T10:00:00Z")])
            write_json(
                offline / "issues/100/comments.json",
                [make_comment(11, plan_body, updated_at="2026-12-30T09:59:59Z")],
            )
            write_json(offline / "actions/workflows/scenario.yml/runs.json", {"total_count": 0, "workflow_runs": []})
            out2 = tmp_path / "out2.txt"
            buf = io.StringIO()
            env = make_env()
            env.pop("GITHUB_TOKEN")
            with contextlib.redirect_stdout(buf):
                code2 = GATE.run_cli(
                    [
                        "--workflow", "scenario.yml",
                        "--issue-number", "100",
                        "--scenario", "probe-batch-3",
                        "--run-kind", "smoke",
                        "--github-output", str(out2),
                        "--offline", str(offline),
                    ],
                    environ=env,
                )
            self.assertEqual(code2, 0, buf.getvalue())
            self.assertIn("target=scenario.yml:probe-batch-3:smoke standard=1 extra=0 used=0 attempt=1 rehearsal=not_applicable", buf.getvalue())
            self.assertIn("authorized_attempt=1", out2.read_text(encoding="utf-8"))

    def test_rejects_non_main_wrong_event_wrong_repo_and_workflow_ref_mismatch(self):
        cases = [
            (["--workflow", "scenario.yml", "--issue-number", "100", "--scenario", "A01"], make_env(GITHUB_REF="refs/heads/feature"), "non_main_ref"),
            (["--workflow", "scenario.yml", "--issue-number", "100", "--scenario", "A01"], make_env(GITHUB_EVENT_NAME="pull_request"), "invalid_event"),
            (["--workflow", "scenario.yml", "--issue-number", "100", "--scenario", "A01"], make_env(GITHUB_REPOSITORY="other/repo"), "invalid_environment"),
            (["--workflow", "scenario.yml", "--issue-number", "100", "--scenario", "A01"], make_env(GITHUB_WORKFLOW_REF=f"{REPO}/.github/workflows/other.yml@refs/heads/main"), "workflow_ref_mismatch"),
            (["--workflow", "scenario.yml", "--issue-number", "100", "--scenario", "A01"], make_env(GITHUB_SHA="not-a-sha"), "invalid_environment"),
            (["--workflow", "scenario.yml", "--issue-number", "100", "--scenario", "A01"], make_env(GITHUB_RUN_ID="0"), "invalid_environment"),
            (["--workflow", "scenario.yml", "--issue-number", "100", "--scenario", "A01"], make_env(GITHUB_RUN_ATTEMPT="0"), "invalid_environment"),
            (["--workflow", "scenario.yml", "--issue-number", "100", "--scenario", "A01"], make_env(GITHUB_TOKEN=""), "invalid_environment"),
            (["--workflow", "bad.txt", "--issue-number", "100"], make_env(), "invalid_target"),
            (["--workflow", "scenario.yml", "--issue-number", "0", "--scenario", "A01"], make_env(), "invalid_issue_number"),
            (["--workflow", "scenario.yml", "--issue-number", "abc", "--scenario", "A01"], make_env(), "invalid_issue_number"),
            (["--workflow", "scenario.yml", "--issue-number", "100"], make_env(), "invalid_target"),
            (["--workflow", "scenario.yml", "--issue-number", "100", "--scenario", "bad!"], make_env(), "invalid_target"),
            (["--workflow", "scenario.yml", "--issue-number", "100", "--scenario", "probe-batch-3"], make_env(), "invalid_target"),
            (["--workflow", "scenario.yml", "--issue-number", "100", "--scenario", "probe-batch-3", "--run-kind", "other"], make_env(), "invalid_target"),
            (["--workflow", "scenario.yml", "--issue-number", "100", "--scenario", "A01", "--run-kind", "other"], make_env(), "invalid_target"),
            (["--workflow", "k02-cpu-smoke.yml", "--issue-number", "100", "--scenario", "K02"], make_env(workflow="k02-cpu-smoke.yml"), "invalid_target"),
            (["--workflow", "k02-cpu-smoke.yml", "--issue-number", "100", "--run-kind", "smoke"], make_env(workflow="k02-cpu-smoke.yml"), "invalid_target"),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            output_file = Path(tmp) / "out.txt"
            summary_file = Path(tmp) / "summary.txt"
            for argv, env, expected_reason in cases:
                with self.subTest(argv=argv, reason=expected_reason):
                    client = FakeGitHubClient({})
                    summary_file.unlink(missing_ok=True)
                    code, out, _err = self.invoke_with_client(
                        argv + ["--github-output", str(output_file), "--step-summary", str(summary_file)],
                        env,
                        client,
                    )
                    self.assertEqual(code, 1)
                    self.assertIn(f"reason={expected_reason}", out)
                    self.assertFalse(output_file.exists())
                    self.assertEqual(summary_file.read_text(encoding="utf-8"), out)

    def test_rejects_closed_issue_pr_unlabeled_and_bot_labeled(self):
        plan_comment = make_comment(11, "Dispatch budget: workflow=scenario.yml scenario=A01 runs=1", updated_at="2026-12-30T09:00:00Z")
        cases = [
            ("closed", make_issue(100, state="closed"), [], [], "issue_not_open"),
            ("pull_request", make_issue(100, pull_request=True), [], [], "issue_not_open"),
            (
                "unlabeled_by_bot",
                make_issue(100, labels=()),
                [
                    make_event(1, "labeled", "2026-12-30T10:00:00Z", actor=OWNER),
                    make_event(2, "unlabeled", "2026-12-30T10:01:00Z", actor=AGENT),
                ],
                [plan_comment],
                "no_approved_budget",
            ),
            (
                "labeled_only_by_bot",
                make_issue(100, labels=("ready-for-agent",)),
                [make_event(1, "labeled", "2026-12-30T10:00:00Z", actor=AGENT)],
                [plan_comment],
                "no_approved_budget",
            ),
            (
                "missing_label",
                make_issue(100, labels=()),
                [],
                [plan_comment],
                "no_approved_budget",
            ),
        ]
        for label, issue, events, comments, expected_reason in cases:
            with self.subTest(case=label):
                routes = {
                    "issues/100": issue,
                    ("issues/100/events", 1): events,
                    ("issues/100/comments", 1): comments,
                }
                code, out, _err = self.invoke_with_client(
                    ["--workflow", "scenario.yml", "--issue-number", "100", "--scenario", "A01"],
                    make_env(),
                    FakeGitHubClient(routes),
                )
                self.assertEqual(code, 1)
                self.assertIn(f"reason={expected_reason}", out)

    def test_rejects_item_plan_edited_after_approval_without_fallback(self):
        routes = {
            "issues/100": make_issue(100),
            ("issues/100/events", 1): [make_event(1, "labeled", "2026-12-30T10:00:00Z")],
            ("issues/100/comments", 1): [
                make_comment(11, "Dispatch budget: workflow=scenario.yml scenario=A01 runs=1", created_at="2026-12-30T09:00:00Z", updated_at="2026-12-30T09:00:00Z"),
                make_comment(12, "Dispatch budget: workflow=scenario.yml scenario=A01 runs=5", created_at="2026-12-30T09:30:00Z", updated_at="2026-12-30T10:00:01Z"),
            ],
        }
        code, out, _err = self.invoke_with_client(
            ["--workflow", "scenario.yml", "--issue-number", "100", "--scenario", "A01"],
            make_env(),
            FakeGitHubClient(routes),
        )
        self.assertEqual(code, 1)
        self.assertIn("reason=item_plan_edited_after_approval", out)

    def test_rejects_malformed_duplicate_and_ambiguous_parent_budgets(self):
        bad_lines = [
            ("runs_zero", "Dispatch budget: workflow=scenario.yml scenario=A01 runs=0"),
            ("runs_alpha", "Dispatch budget: workflow=scenario.yml scenario=A01 runs=abc"),
            ("extra_token", "Dispatch budget: workflow=scenario.yml scenario=A01 runs=1 foo=bar"),
            ("missing_run_kind", "Dispatch budget: workflow=scenario.yml scenario=probe-batch-3 runs=1"),
            ("forbidden_run_kind", "Dispatch budget: workflow=scenario.yml scenario=H02 run_kind=smoke runs=1"),
            ("none_mixed", "Dispatch budget: none\nDispatch budget: workflow=scenario.yml scenario=A01 runs=1"),
            ("double_none", "Dispatch budget: none\nDispatch budget: none"),
        ]
        for label, body in bad_lines:
            with self.subTest(case=label):
                routes = {
                    "issues/100": make_issue(100),
                    ("issues/100/events", 1): [make_event(1, "labeled", "2026-12-30T10:00:00Z")],
                    ("issues/100/comments", 1): [make_comment(11, body, updated_at="2026-12-30T09:50:00Z")],
                }
                code, out, _err = self.invoke_with_client(
                    ["--workflow", "scenario.yml", "--issue-number", "100", "--scenario", "A01"],
                    make_env(),
                    FakeGitHubClient(routes),
                )
                self.assertEqual(code, 1)
                self.assertIn("reason=malformed_budget_line", out)

        # Dispatch extra budget: none must fail closed as malformed_budget_line.
        extra_none = {
            "issues/100": make_issue(100),
            ("issues/100/events", 1): [make_event(1, "labeled", "2026-12-30T10:00:00Z")],
            ("issues/100/comments", 1): [
                make_comment(11, "Dispatch budget: none", updated_at="2026-12-30T09:50:00Z"),
                make_comment(12, "## Decision\nDispatch extra budget: none\nConfirmation: thumbs-up required", updated_at="2026-12-30T10:05:00Z"),
            ],
        }
        code, out, _err = self.invoke_with_client(
            ["--workflow", "scenario.yml", "--issue-number", "100", "--scenario", "A01"],
            make_env(),
            FakeGitHubClient(extra_none),
        )
        self.assertEqual(code, 1)
        self.assertIn("reason=malformed_budget_line", out)

        # Duplicate target in one comment.
        dup = {
            "issues/100": make_issue(100),
            ("issues/100/events", 1): [make_event(1, "labeled", "2026-12-30T10:00:00Z")],
            ("issues/100/comments", 1): [
                make_comment(
                    11,
                    "Dispatch budget: workflow=scenario.yml scenario=A01 runs=1\nDispatch budget: workflow=scenario.yml scenario=A01 runs=2",
                    updated_at="2026-12-30T09:50:00Z",
                )
            ],
        }
        code, out, _err = self.invoke_with_client(
            ["--workflow", "scenario.yml", "--issue-number", "100", "--scenario", "A01"],
            make_env(),
            FakeGitHubClient(dup),
        )
        self.assertEqual(code, 1)
        self.assertIn("reason=duplicate_budget_entry", out)

        # Two parents declaring budget for the same target.
        ambig = {
            "issues/100": make_issue(100, body="Parent items: #10, #11\n"),
            ("issues/100/comments", 1): [],
            "issues/10": make_issue(10),
            ("issues/10/events", 1): [make_event(1, "labeled", "2026-12-30T10:00:00Z")],
            ("issues/10/comments", 1): [make_comment(21, "Dispatch budget: workflow=scenario.yml scenario=A01 runs=1", updated_at="2026-12-30T09:50:00Z")],
            "issues/11": make_issue(11),
            ("issues/11/events", 1): [make_event(2, "labeled", "2026-12-30T10:00:00Z")],
            ("issues/11/comments", 1): [make_comment(22, "Dispatch budget: workflow=scenario.yml scenario=A01 runs=1", updated_at="2026-12-30T09:50:00Z")],
        }
        code, out, _err = self.invoke_with_client(
            ["--workflow", "scenario.yml", "--issue-number", "100", "--scenario", "A01"],
            make_env(),
            FakeGitHubClient(ambig),
        )
        self.assertEqual(code, 1)
        self.assertIn("reason=ambiguous_parent_budget", out)

        # Dispatch budget: none alone -> no_approved_budget (not malformed_budget_line).
        none_only = {
            "issues/100": make_issue(100),
            ("issues/100/events", 1): [make_event(1, "labeled", "2026-12-30T10:00:00Z")],
            ("issues/100/comments", 1): [make_comment(11, "Dispatch budget: none", updated_at="2026-12-30T09:50:00Z")],
        }
        code, out, _err = self.invoke_with_client(
            ["--workflow", "scenario.yml", "--issue-number", "100", "--scenario", "A01"],
            make_env(),
            FakeGitHubClient(none_only),
        )
        self.assertEqual(code, 1)
        self.assertIn("reason=no_approved_budget", out)

        # Dispatch budget: none + confirmed extra decision -> PASS, ignoring fenced & non-item-plan lines.
        none_plus_extra = {
            "issues/100": make_issue(100),
            ("issues/100/events", 1): [make_event(1, "labeled", "2026-12-30T10:00:00Z")],
            ("issues/100/comments", 1): [
                make_comment(
                    11,
                    "Dispatch budget: none\n```text\nDispatch budget: bad syntax\n```\n~~~\nDispatch budget: also bad\n~~~",
                    updated_at="2026-12-30T09:50:00Z",
                ),
                make_comment(12, "## Plan check\nDispatch budget: bad syntax", updated_at="2026-12-30T09:55:00Z"),
                make_comment(13, "## Control action\nDispatch budget: bad syntax", updated_at="2026-12-30T09:56:00Z"),
                make_comment(
                    14,
                    "## Decision\nDispatch extra budget: workflow=scenario.yml scenario=A01 runs=1\nConfirmation: thumbs-up required",
                    created_at="2026-12-30T10:05:00Z",
                    updated_at="2026-12-30T10:05:00Z",
                ),
            ],
            ("issues/comments/14/reactions", 1): [make_reaction(created_at="2026-12-30T10:05:00Z")],
            ("actions/workflows/scenario.yml/runs", 1): {"total_count": 0, "workflow_runs": []},
        }
        code, out, err = self.invoke_with_client(
            ["--workflow", "scenario.yml", "--issue-number", "100", "--scenario", "A01"],
            make_env(),
            FakeGitHubClient(none_plus_extra),
        )
        self.assertEqual(code, 0, out + err)
        self.assertIn("standard=0 extra=1 used=0", out)

    def test_budget_counting_retries_reruns_concurrent_and_gate_rejected_exclusion(self):
        base_comments = [
            make_comment(11, "Dispatch budget: workflow=scenario.yml scenario=A01 runs=1", updated_at="2026-12-30T09:50:00Z")
        ]
        batch_comments = [
            make_comment(11, "Dispatch budget: workflow=scenario.yml scenario=probe-batch-3 run_kind=smoke runs=1", updated_at="2026-12-30T09:50:00Z")
        ]

        def run_case(scenario, run_kind, comments, runs, job_routes, env_overrides=None):
            routes = {
                "issues/100": make_issue(100),
                ("issues/100/events", 1): [make_event(1, "labeled", "2026-12-30T10:00:00Z")],
                ("issues/100/comments", 1): comments,
                ("actions/workflows/scenario.yml/runs", 1): {"total_count": len(runs), "workflow_runs": runs},
            }
            routes.update(job_routes)
            argv = ["--workflow", "scenario.yml", "--issue-number", "100", "--scenario", scenario]
            if run_kind is not None:
                argv += ["--run-kind", run_kind]
            return self.invoke_with_client(argv, make_env(**(env_overrides or {})), FakeGitHubClient(routes))

        # (a) 1 completed prior run -> budget_exhausted
        code, out, _ = run_case(
            "A01", None, base_comments,
            [make_run(100, display_title="Scenario A01 (smoke) issue #100")],
            {("actions/runs/100/attempts/1/jobs", 1): {"total_count": 2, "jobs": [make_job(GATE.AUTHORIZE_JOB_NAME), make_job("probe", conclusion="failure")]}},
        )
        self.assertEqual(code, 1)
        self.assertIn("reason=budget_exhausted", out)
        self.assertIn("allowed=1 used=1", out)

        # (b) run_attempt=2 with non-rejected attempt 1 -> budget_exhausted
        code, out, _ = run_case(
            "A01", None, base_comments, [],
            {("actions/runs/200/attempts/1/jobs", 1): {"total_count": 2, "jobs": [make_job(GATE.AUTHORIZE_JOB_NAME), make_job("probe", conclusion="failure")]}},
            env_overrides={"GITHUB_RUN_ATTEMPT": "2"},
        )
        self.assertEqual(code, 1)
        self.assertIn("reason=budget_exhausted", out)

        # (c) concurrent earlier queued run -> budget_exhausted
        code, out, _ = run_case(
            "A01", None, base_comments,
            [make_run(199, display_title="Scenario A01 (smoke) issue #100", conclusion=None)],
            {("actions/runs/199/attempts/1/jobs", 1): {"total_count": 1, "jobs": [make_job(GATE.AUTHORIZE_JOB_NAME, status="queued", conclusion=None)]}},
        )
        self.assertEqual(code, 1)
        self.assertIn("reason=budget_exhausted", out)

        # (d) gate-rejected prior run -> excluded (used=0, PASS)
        code, out, _ = run_case(
            "A01", None, base_comments,
            [make_run(101, display_title="Scenario A01 (smoke) issue #100", conclusion="failure")],
            {("actions/runs/101/attempts/1/jobs", 1): {"total_count": 2, "jobs": [make_job(GATE.AUTHORIZE_JOB_NAME, conclusion="failure"), make_job("probe", conclusion="skipped")]}},
        )
        self.assertEqual(code, 0, out)
        self.assertIn("used=0", out)

        # (e) authorize failed but stop ran -> counted (budget_exhausted)
        code, out, _ = run_case(
            "A01", None, base_comments,
            [make_run(102, display_title="Scenario A01 (smoke) issue #100", conclusion="failure")],
            {("actions/runs/102/attempts/1/jobs", 1): {"total_count": 3, "jobs": [make_job(GATE.AUTHORIZE_JOB_NAME, conclusion="failure"), make_job("probe", conclusion="skipped"), make_job("stop", conclusion="success")]}},
        )
        self.assertEqual(code, 1)
        self.assertIn("reason=budget_exhausted", out)

        # (f) legacy unparseable title after T_window -> counted (budget_exhausted)
        code, out, _ = run_case(
            "A01", None, base_comments,
            [make_run(103, display_title="Scenario", conclusion="success")],
            {("actions/runs/103/attempts/1/jobs", 1): {"total_count": 1, "jobs": [make_job("probe", conclusion="success")]}},
        )
        self.assertEqual(code, 1)
        self.assertIn("reason=budget_exhausted", out)

        # (g) prior run before T_window -> ignored (PASS)
        code, out, _ = run_case(
            "A01", None, base_comments,
            [make_run(104, display_title="Scenario A01 (smoke) issue #100", created_at="2026-12-30T09:59:59Z")],
            {},
        )
        self.assertEqual(code, 0, out)
        self.assertIn("used=0", out)

        # (h) different scenario -> ignored (PASS)
        code, out, _ = run_case(
            "A01", None, base_comments,
            [make_run(105, display_title="Scenario C09 (smoke) issue #100")],
            {},
        )
        self.assertEqual(code, 0, out)
        self.assertIn("used=0", out)

        # (i) batch smoke vs batch isolated
        code, out, _ = run_case(
            "probe-batch-3", "smoke", batch_comments,
            [make_run(106, display_title="Scenario probe-batch-3 (batch) issue #100")],
            {},
        )
        self.assertEqual(code, 0, out)
        self.assertIn("used=0", out)

        # (j) cancelled authorize job with skipped downstream excluded (used=0, PASS)
        code, out, _ = run_case(
            "A01", None, base_comments,
            [make_run(107, display_title="Scenario A01 (smoke) issue #100", conclusion="cancelled")],
            {("actions/runs/107/attempts/1/jobs", 1): {"total_count": 2, "jobs": [make_job(GATE.AUTHORIZE_JOB_NAME, conclusion="cancelled"), make_job("probe", conclusion="skipped")]}},
        )
        self.assertEqual(code, 0, out)
        self.assertIn("used=0", out)

        # (k) empty jobs list is not gate-rejected -> counted (budget_exhausted)
        code, out, _ = run_case(
            "A01", None, base_comments,
            [make_run(108, display_title="Scenario A01 (smoke) issue #100", conclusion="failure")],
            {("actions/runs/108/attempts/1/jobs", 1): {"total_count": 0, "jobs": []}},
        )
        self.assertEqual(code, 1)
        self.assertIn("reason=budget_exhausted", out)

        # (l) created_at == T_window counts; run_id > current_run_id, non-main, wrong path ignored
        code, out, _ = run_case(
            "A01", None, base_comments,
            [make_run(109, display_title="Scenario A01 (smoke) issue #100", created_at="2026-12-30T10:00:00Z")],
            {("actions/runs/109/attempts/1/jobs", 1): {"total_count": 1, "jobs": [make_job("probe")]}},
        )
        self.assertEqual(code, 1)
        self.assertIn("reason=budget_exhausted", out)

        code, out, _ = run_case(
            "A01", None, base_comments,
            [
                make_run(201, display_title="Scenario A01 (smoke) issue #100"),
                make_run(110, display_title="Scenario A01 (smoke) issue #100", head_branch="feature"),
                make_run(111, display_title="Scenario A01 (smoke) issue #100", path=".github/workflows/other.yml"),
            ],
            {},
        )
        self.assertEqual(code, 0, out)
        self.assertIn("used=0", out)

        # (m) prior run with run_attempt=2 where attempt 1 was gate-rejected and attempt 2 ran -> counted
        code, out, _ = run_case(
            "A01", None, base_comments,
            [make_run(112, display_title="Scenario A01 (smoke) issue #100", run_attempt=2)],
            {
                ("actions/runs/112/attempts/1/jobs", 1): {"total_count": 2, "jobs": [make_job(GATE.AUTHORIZE_JOB_NAME, conclusion="failure"), make_job("probe", conclusion="skipped")]},
                ("actions/runs/112/attempts/2/jobs", 1): {"total_count": 2, "jobs": [make_job(GATE.AUTHORIZE_JOB_NAME), make_job("probe", conclusion="failure")]},
            },
        )
        self.assertEqual(code, 1)
        self.assertIn("reason=budget_exhausted", out)

    def test_child_issue_cannot_double_spend_or_spoof_parent_budget(self):
        base_routes = {
            "issues/1061": make_issue(1061),
            ("issues/1061/events", 1): [make_event(1, "labeled", "2026-12-30T10:00:00Z")],
            ("issues/1061/comments", 1): [
                make_comment(11, "Dispatch budget: workflow=scenario.yml scenario=A01 runs=1", updated_at="2026-12-30T09:50:00Z")
            ],
            "issues/1078": make_issue(1078, body="Parent items: #1061\n"),
            ("issues/1078/comments", 1): [],
            "issues/9999": make_issue(9999, body="Parent items: #1061\n"),
            ("issues/9999/comments", 1): [],
            ("actions/workflows/scenario.yml/runs", 1): {"total_count": 0, "workflow_runs": []},
        }
        code, out, err = self.invoke_with_client(
            ["--workflow", "scenario.yml", "--issue-number", "1078", "--scenario", "A01"],
            make_env(),
            FakeGitHubClient(base_routes),
        )
        self.assertEqual(code, 0, out + err)

        # Second child sees first child's run after parent's T_approved -> budget_exhausted.
        second_routes = dict(base_routes)
        second_routes[("actions/workflows/scenario.yml/runs", 1)] = {
            "total_count": 1,
            "workflow_runs": [make_run(150, display_title="Scenario A01 (smoke) issue #1078")],
        }
        second_routes[("actions/runs/150/attempts/1/jobs", 1)] = {
            "total_count": 2,
            "jobs": [make_job(GATE.AUTHORIZE_JOB_NAME), make_job("probe")],
        }
        code, out, _ = self.invoke_with_client(
            ["--workflow", "scenario.yml", "--issue-number", "9999", "--scenario", "A01"],
            make_env(),
            FakeGitHubClient(second_routes),
        )
        self.assertEqual(code, 1)
        self.assertIn("reason=budget_exhausted", out)

        # Unbudgeted target on child -> no_approved_budget.
        code, out, _ = self.invoke_with_client(
            ["--workflow", "scenario.yml", "--issue-number", "1078", "--scenario", "B04"],
            make_env(),
            FakeGitHubClient(base_routes),
        )
        self.assertEqual(code, 1)
        self.assertIn("reason=no_approved_budget", out)

        # Nested grandparent (valid and malformed Parent items line on parent) -> nested_parent_not_supported.
        for label, parent_body in [
            ("valid_nested", "Parent items: #500\n"),
            ("malformed_nested", "Parent items: not-an-id\n"),
        ]:
            with self.subTest(case=label):
                nested_routes = {
                    "issues/1078": make_issue(1078, body="Parent items: #1061\n"),
                    ("issues/1078/comments", 1): [],
                    "issues/1061": make_issue(1061, body=parent_body),
                }
                code, out, _ = self.invoke_with_client(
                    ["--workflow", "scenario.yml", "--issue-number", "1078", "--scenario", "A01"],
                    make_env(),
                    FakeGitHubClient(nested_routes),
                )
                self.assertEqual(code, 1)
                self.assertIn("reason=nested_parent_not_supported", out)

        # Parent closed or pull request -> parent_not_open.
        for label, parent_issue in [
            ("closed_parent", make_issue(1061, state="closed")),
            ("pr_parent", make_issue(1061, pull_request=True)),
        ]:
            with self.subTest(case=label):
                routes = {
                    "issues/1078": make_issue(1078, body="Parent items: #1061\n"),
                    ("issues/1078/comments", 1): [],
                    "issues/1061": parent_issue,
                }
                code, out, _ = self.invoke_with_client(
                    ["--workflow", "scenario.yml", "--issue-number", "1078", "--scenario", "A01"],
                    make_env(),
                    FakeGitHubClient(routes),
                )
                self.assertEqual(code, 1)
                self.assertIn("reason=parent_not_open", out)

        # Unauthorized parent fails even when child carries confirmed extra budget -> parent_not_authorized.
        unauth_parent_routes = {
            "issues/1078": make_issue(1078, body="Parent items: #1061\n"),
            ("issues/1078/comments", 1): [
                make_comment(
                    12,
                    "## Decision\nDispatch extra budget: workflow=scenario.yml scenario=A01 runs=1\nConfirmation: thumbs-up required",
                    created_at="2026-12-30T10:05:00Z",
                    updated_at="2026-12-30T10:05:00Z",
                )
            ],
            "issues/1061": make_issue(1061, labels=()),
            ("issues/1061/events", 1): [],
        }
        code, out, _ = self.invoke_with_client(
            ["--workflow", "scenario.yml", "--issue-number", "1078", "--scenario", "A01"],
            make_env(),
            FakeGitHubClient(unauth_parent_routes),
        )
        self.assertEqual(code, 1)
        self.assertIn("reason=parent_not_authorized", out)

        # Invalid Parent items lines -> invalid_parent_items.
        too_many = ", ".join(f"#{i}" for i in range(1, GATE.MAX_PARENTS + 2))
        for label, body in [
            ("multiple_lines", "Parent items: #1\nParent items: #2\n"),
            ("bad_token", "Parent items: #1, abc\n"),
            ("duplicate", "Parent items: #1, #1\n"),
            ("self_ref", "Parent items: #1078\n"),
            ("too_many", f"Parent items: {too_many}\n"),
        ]:
            with self.subTest(case=label):
                routes = {
                    "issues/1078": make_issue(1078, body=body),
                }
                code, out, _ = self.invoke_with_client(
                    ["--workflow", "scenario.yml", "--issue-number", "1078", "--scenario", "A01"],
                    make_env(),
                    FakeGitHubClient(routes),
                )
                self.assertEqual(code, 1)
                self.assertIn("reason=invalid_parent_items", out)

    def test_extra_budget_requires_marker_owner_and_post_edit_thumbs_up(self):
        standard_comment = make_comment(11, "Dispatch budget: workflow=scenario.yml scenario=A01 runs=1", updated_at="2026-12-30T09:50:00Z")
        prior_run = make_run(150, display_title="Scenario A01 (smoke) issue #100")
        prior_jobs = {"total_count": 2, "jobs": [make_job(GATE.AUTHORIZE_JOB_NAME), make_job("probe", conclusion="failure")]}

        cases = [
            (
                "valid_owner_reaction_at_updated_at",
                make_comment(12, "## Decision\nDispatch extra budget: workflow=scenario.yml scenario=A01 runs=1\nConfirmation: thumbs-up required", updated_at="2026-12-30T10:05:00Z"),
                [make_reaction(login=OWNER, created_at="2026-12-30T10:05:00Z")],
                0,
                "extra=1",
            ),
            (
                "stale_reaction_one_second_before_edit",
                make_comment(12, "## Decision\nDispatch extra budget: workflow=scenario.yml scenario=A01 runs=1\nConfirmation: thumbs-up required", updated_at="2026-12-30T10:05:00Z"),
                [make_reaction(login=OWNER, created_at="2026-12-30T10:04:59Z")],
                1,
                "reason=budget_exhausted",
            ),
            (
                "bot_reaction_ignored",
                make_comment(12, "## Decision\nDispatch extra budget: workflow=scenario.yml scenario=A01 runs=1\nConfirmation: thumbs-up required", updated_at="2026-12-30T10:05:00Z"),
                [make_reaction(login=AGENT, created_at="2026-12-30T10:06:00Z")],
                1,
                "reason=budget_exhausted",
            ),
            (
                "missing_confirmation_marker",
                make_comment(12, "## Decision\nDispatch extra budget: workflow=scenario.yml scenario=A01 runs=1", updated_at="2026-12-30T10:05:00Z"),
                [make_reaction(login=OWNER, created_at="2026-12-30T10:06:00Z")],
                1,
                "reason=budget_exhausted",
            ),
            (
                "untrusted_author",
                make_comment(12, "## Decision\nDispatch extra budget: workflow=scenario.yml scenario=A01 runs=1\nConfirmation: thumbs-up required", association="NONE", updated_at="2026-12-30T10:05:00Z"),
                [make_reaction(login=OWNER, created_at="2026-12-30T10:06:00Z")],
                1,
                "reason=budget_exhausted",
            ),
            (
                "control_action_heading_ignored",
                make_comment(12, "## Control action\nDispatch extra budget: workflow=scenario.yml scenario=A01 runs=1\nConfirmation: thumbs-up required", updated_at="2026-12-30T10:05:00Z"),
                [make_reaction(login=OWNER, created_at="2026-12-30T10:06:00Z")],
                1,
                "reason=budget_exhausted",
            ),
        ]
        for label, extra_comment, reactions, expected_code, expected_text in cases:
            with self.subTest(case=label):
                routes = {
                    "issues/100": make_issue(100),
                    ("issues/100/events", 1): [make_event(1, "labeled", "2026-12-30T10:00:00Z")],
                    ("issues/100/comments", 1): [standard_comment, extra_comment],
                    ("issues/comments/12/reactions", 1): reactions,
                    ("actions/workflows/scenario.yml/runs", 1): {"total_count": 1, "workflow_runs": [prior_run]},
                    ("actions/runs/150/attempts/1/jobs", 1): prior_jobs,
                }
                code, out, _ = self.invoke_with_client(
                    ["--workflow", "scenario.yml", "--issue-number", "100", "--scenario", "A01"],
                    make_env(),
                    FakeGitHubClient(routes),
                )
                self.assertEqual(code, expected_code, out)
                self.assertIn(expected_text, out)

    def test_rehearsal_gate_enforced_and_matches_phase_py(self):
        phase_spec = importlib.util.spec_from_file_location("parchwell_phase", PHASE_SCRIPT)
        phase_mod = importlib.util.module_from_spec(phase_spec)
        assert phase_spec.loader is not None
        phase_spec.loader.exec_module(phase_mod)
        self.assertEqual(GATE.REHEARSAL_GATED, phase_mod.REHEARSAL_GATED)

        def run_rehearsal_case(workflow, scenario, budget_line, rehearsal_runs):
            argv = ["--workflow", workflow, "--issue-number", "100"]
            if scenario is not None:
                argv += ["--scenario", scenario]
            routes = {
                "issues/100": make_issue(100),
                ("issues/100/events", 1): [make_event(1, "labeled", "2026-12-30T10:00:00Z")],
                ("issues/100/comments", 1): [make_comment(11, budget_line, updated_at="2026-12-30T09:50:00Z")],
                ("actions/workflows/scenario-rehearsal.yml/runs", 1): {"total_count": len(rehearsal_runs), "workflow_runs": rehearsal_runs},
                (f"actions/workflows/{workflow}/runs", 1): {"total_count": 0, "workflow_runs": []},
            }
            return self.invoke_with_client(argv, make_env(workflow=workflow), FakeGitHubClient(routes))

        bad_runs = [
            ("missing", []),
            ("failed", [make_run(10, "scenario-rehearsal.yml", display_title="Rehearsal H02", path=GATE.REHEARSAL_WORKFLOW_PATH, conclusion="failure")]),
            ("wrong_sha", [make_run(11, "scenario-rehearsal.yml", display_title="Rehearsal H02", path=GATE.REHEARSAL_WORKFLOW_PATH, head_sha="b" * 40)]),
            ("wrong_branch", [make_run(12, "scenario-rehearsal.yml", display_title="Rehearsal H02", path=GATE.REHEARSAL_WORKFLOW_PATH, head_branch="feature")]),
            ("wrong_title", [make_run(13, "scenario-rehearsal.yml", display_title="Rehearsal C09", path=GATE.REHEARSAL_WORKFLOW_PATH)]),
        ]
        for label, runs in bad_runs:
            with self.subTest(case=label):
                code, out, _ = run_rehearsal_case("scenario.yml", "H02", "Dispatch budget: workflow=scenario.yml scenario=H02 runs=1", runs)
                self.assertEqual(code, 1)
                self.assertIn("reason=rehearsal_missing", out)

        code, out, _ = run_rehearsal_case(
            "k02-cpu-smoke.yml",
            None,
            "Dispatch budget: workflow=k02-cpu-smoke.yml runs=1",
            [make_run(77, "scenario-rehearsal.yml", display_title="Rehearsal K02", path=GATE.REHEARSAL_WORKFLOW_PATH)],
        )
        self.assertEqual(code, 0, out)
        self.assertIn("rehearsal=pass:77", out)

        code, out, _ = run_rehearsal_case(
            "k02-cpu-smoke.yml",
            None,
            "Dispatch budget: workflow=k02-cpu-smoke.yml runs=1",
            [],
        )
        self.assertEqual(code, 1)
        self.assertIn("reason=rehearsal_missing", out)

        code, out, _ = run_rehearsal_case(
            "scenario.yml",
            "A01",
            "Dispatch budget: workflow=scenario.yml scenario=A01 runs=1",
            [],
        )
        self.assertEqual(code, 0, out)
        self.assertIn("rehearsal=not_applicable", out)

    def test_fail_closed_on_api_errors_redirects_caps_and_no_token_leak(self):
        sentinel = "ghs_secret_sentinel"
        comment = make_comment(11, "Dispatch budget: workflow=scenario.yml scenario=A01 runs=1", updated_at="2026-12-30T09:50:00Z")

        # HTTP 500, 403, 302 redirect, malformed JSON, response > 4 MiB via GitHubClient.
        class FakeResponse:
            def __init__(self, payload, status=200):
                self.payload = payload
                self.status = status

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def read(self, limit=-1):
                return self.payload[:limit] if limit >= 0 else self.payload

        with tempfile.TemporaryDirectory() as tmp:
            output_file = Path(tmp) / "out.txt"
            summary_file = Path(tmp) / "summary.txt"

            def run_with_opener(side_effect):
                client = GATE.GitHubClient(sentinel)
                output_file.unlink(missing_ok=True)
                summary_file.unlink(missing_ok=True)
                stdout = io.StringIO()
                stderr = io.StringIO()
                with mock.patch.object(client.opener, "open", side_effect=side_effect):
                    with mock.patch.object(GATE, "GitHubClient", return_value=client):
                        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                            code = GATE.run_cli(
                                [
                                    "--workflow", "scenario.yml",
                                    "--issue-number", "100",
                                    "--scenario", "A01",
                                    "--github-output", str(output_file),
                                    "--step-summary", str(summary_file),
                                ],
                                environ=make_env(),
                            )
                self.assertFalse(output_file.exists())
                summary_text = summary_file.read_text(encoding="utf-8")
                self.assertNotIn(sentinel, stdout.getvalue())
                self.assertNotIn(sentinel, stderr.getvalue())
                self.assertNotIn(sentinel, summary_text)
                self.assertEqual(summary_text, stdout.getvalue())
                return code, stdout.getvalue()

            def make_http_error(status):
                return urllib.error.HTTPError("https://api.github.com", status, f"err {sentinel}", {}, io.BytesIO(b""))

            for label, effect, expected in [
                ("http_500", lambda *args, **kwargs: (_ for _ in ()).throw(make_http_error(500)), "api_unavailable"),
                ("http_403", lambda *args, **kwargs: (_ for _ in ()).throw(make_http_error(403)), "api_unavailable"),
                ("redirect_302", GATE.GateError("api_unavailable"), "api_unavailable"),
                ("malformed_json", FakeResponse(b"{bad json"), "invalid_api_response"),
                ("oversize", FakeResponse(b"x" * (GATE.MAX_RESPONSE_BYTES + 1)), "api_unavailable"),
            ]:
                with self.subTest(case=label):
                    if isinstance(effect, FakeResponse):
                        code, out = run_with_opener(lambda *args, resp=effect, **kwargs: resp)
                    else:
                        code, out = run_with_opener(effect)
                    self.assertEqual(code, 1)
                    self.assertIn(f"reason={expected}", out)

            # Redirect handler refuses redirects directly.
            handler = GATE.NoRedirectHandler()
            with self.assertRaises(GATE.GateError) as ctx:
                handler.redirect_request(None, None, 302, "Found", {}, "https://evil.example/")
            self.assertEqual(ctx.exception.code, "api_unavailable")

            def assert_cap_case(routes, expected_reason):
                output_file.unlink(missing_ok=True)
                summary_file.unlink(missing_ok=True)
                code, out, err = self.invoke_with_client(
                    [
                        "--workflow", "scenario.yml",
                        "--issue-number", "100",
                        "--scenario", "A01",
                        "--github-output", str(output_file),
                        "--step-summary", str(summary_file),
                    ],
                    make_env(),
                    FakeGitHubClient(routes),
                )
                self.assertEqual(code, 1)
                self.assertIn(f"reason={expected_reason}", out)
                self.assertFalse(output_file.exists())
                summary_text = summary_file.read_text(encoding="utf-8")
                self.assertNotIn(sentinel, out + err + summary_text)
                self.assertEqual(summary_text, out)

            # > MAX_ISSUE_PAGES fails pagination_limit_exceeded.
            full_events = [make_event(i, "mentioned", "2026-12-30T09:00:00Z") for i in range(GATE.PAGE_SIZE)]
            issue_cap_routes = {"issues/100": make_issue(100), ("issues/100/comments", 1): []}
            for page in range(1, GATE.MAX_ISSUE_PAGES + 1):
                issue_cap_routes[("issues/100/events", page)] = full_events
            assert_cap_case(issue_cap_routes, "pagination_limit_exceeded")

            # > MAX_RUN_PAGES fails pagination_limit_exceeded.
            full_runs = {
                "total_count": GATE.PAGE_SIZE * (GATE.MAX_RUN_PAGES + 1),
                "workflow_runs": [make_run(i, display_title="Scenario C09 (smoke) issue #100") for i in range(1, GATE.PAGE_SIZE + 1)],
            }
            run_cap_routes = {
                "issues/100": make_issue(100),
                ("issues/100/events", 1): [make_event(1, "labeled", "2026-12-30T10:00:00Z")],
                ("issues/100/comments", 1): [comment],
            }
            for page in range(1, GATE.MAX_RUN_PAGES + 1):
                run_cap_routes[("actions/workflows/scenario.yml/runs", page)] = full_runs
            assert_cap_case(run_cap_routes, "pagination_limit_exceeded")

            # > MAX_JOB_CHECKS fails run_inspection_cap_exceeded.
            many_runs = [make_run(i, display_title="Scenario A01 (smoke) issue #100", conclusion="failure") for i in range(1, GATE.MAX_JOB_CHECKS + 2)]
            job_cap_routes = {
                "issues/100": make_issue(100),
                ("issues/100/events", 1): [make_event(1, "labeled", "2026-12-30T10:00:00Z")],
                ("issues/100/comments", 1): [comment],
                ("actions/workflows/scenario.yml/runs", 1): {"total_count": len(many_runs), "workflow_runs": many_runs},
            }
            for i in range(1, GATE.MAX_JOB_CHECKS + 2):
                job_cap_routes[(f"actions/runs/{i}/attempts/1/jobs", 1)] = {
                    "total_count": 2,
                    "jobs": [make_job(GATE.AUTHORIZE_JOB_NAME, conclusion="failure"), make_job("probe", conclusion="skipped")],
                }
            assert_cap_case(job_cap_routes, "run_inspection_cap_exceeded")

    def test_load_rehearsal_gated_from_registry_and_fail_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            registry_path = Path(tmp) / "scenario-registry.json"

            # Missing temp file fails closed with exit 2 and prints the temp path label.
            err_buf = io.StringIO()
            with contextlib.redirect_stderr(err_buf):
                with self.assertRaises(SystemExit) as exit_info:
                    GATE.load_rehearsal_gated(registry_path)
            self.assertEqual(exit_info.exception.code, 2)
            self.assertIn(f"dispatch-budget-gate: error: {registry_path}: file is missing", err_buf.getvalue())

            # Default REGISTRY_FILE path failure prints the relative registry label.
            err_buf = io.StringIO()
            with mock.patch.object(Path, "read_bytes", side_effect=FileNotFoundError):
                with contextlib.redirect_stderr(err_buf):
                    with self.assertRaises(SystemExit) as exit_info:
                        GATE.load_rehearsal_gated()
            self.assertEqual(exit_info.exception.code, 2)
            self.assertIn(
                f"dispatch-budget-gate: error: {GATE.REGISTRY_RELATIVE_PATH}: file is missing",
                err_buf.getvalue(),
            )
            self.assertNotIn(str(GATE.REGISTRY_FILE), err_buf.getvalue())

            # Directory path exercises non-FileNotFoundError OSError handling.
            dir_path = Path(tmp)
            err_buf = io.StringIO()
            with contextlib.redirect_stderr(err_buf):
                with self.assertRaises(SystemExit) as exit_info:
                    GATE.load_rehearsal_gated(dir_path)
            self.assertEqual(exit_info.exception.code, 2)
            self.assertIn(f"dispatch-budget-gate: error: {dir_path}: file cannot be read", err_buf.getvalue())

            # Valid registry returns only entries with boolean rehearsal == true, in file order.
            valid = {
                "schema_version": 1,
                "scenarios": {
                    "A01": {"rehearsal": False},
                    "C01": {"rehearsal": True},
                    "C02": {"rehearsal": True},
                    "C06": {"rehearsal": False},
                },
            }
            registry_path.write_text(json.dumps(valid), encoding="utf-8")
            self.assertEqual(GATE.load_rehearsal_gated(registry_path), ("C01", "C02"))

            # Malformed payloads fail closed with exact error reasons and temp path label.
            bad_payloads = [
                ("invalid_utf8", b"\xff\xfe", "file cannot be read"),
                ("invalid_json", b"{not json", "file is not valid JSON"),
                ("deeply_nested_json", b"[" * 100_000, "file is not valid JSON"),
                ("root_list", b"[]", "expected a JSON object"),
                (
                    "wrong_schema_version",
                    json.dumps({"schema_version": 2, "scenarios": {"A01": {"rehearsal": False}}}).encode(),
                    "expected schema_version 1",
                ),
                (
                    "bool_schema_version",
                    json.dumps({"schema_version": True, "scenarios": {"A01": {"rehearsal": False}}}).encode(),
                    "expected schema_version 1",
                ),
                ("missing_scenarios", json.dumps({"schema_version": 1}).encode(), "expected a non-empty scenarios object"),
                ("empty_scenarios", json.dumps({"schema_version": 1, "scenarios": {}}).encode(), "expected a non-empty scenarios object"),
                ("non_dict_scenarios", json.dumps({"schema_version": 1, "scenarios": ["A01"]}).encode(), "expected a non-empty scenarios object"),
                ("empty_name", json.dumps({"schema_version": 1, "scenarios": {"": {"rehearsal": True}}}).encode(), "scenario name must be a non-empty string"),
                ("non_dict_entry", json.dumps({"schema_version": 1, "scenarios": {"A01": 1}}).encode(), "scenario A01 must be an object"),
                ("missing_rehearsal", json.dumps({"schema_version": 1, "scenarios": {"A01": {}}}).encode(), "scenario A01 must define boolean rehearsal"),
                ("int_rehearsal", json.dumps({"schema_version": 1, "scenarios": {"A01": {"rehearsal": 1}}}).encode(), "scenario A01 must define boolean rehearsal"),
                ("str_rehearsal", json.dumps({"schema_version": 1, "scenarios": {"A01": {"rehearsal": "true"}}}).encode(), "scenario A01 must define boolean rehearsal"),
                ("none_rehearsal", json.dumps({"schema_version": 1, "scenarios": {"A01": {"rehearsal": None}}}).encode(), "scenario A01 must define boolean rehearsal"),
            ]
            for label, payload, expected_reason in bad_payloads:
                with self.subTest(case=label):
                    registry_path.write_bytes(payload)
                    err_buf = io.StringIO()
                    with contextlib.redirect_stderr(err_buf):
                        with self.assertRaises(SystemExit) as exit_info:
                            GATE.load_rehearsal_gated(registry_path)
                    self.assertEqual(exit_info.exception.code, 2)
                    self.assertIn(
                        f"dispatch-budget-gate: error: {registry_path}: {expected_reason}",
                        err_buf.getvalue(),
                    )


# Synthetic dispatches, with independently enumerated expectations from the
# registry at 072de1c9. Keep the implementation's resolver out of the oracle.
GATED = "C01 C02 C03 C04 C07 C10 C14 K02 K03 K03-producer K04 K03-heap-limit C09 H02".split()
DIRECT = "A01 B04 B10 C06 C18".split()
BATCH_ONLY = "B01 B03 B05 C08 C12 F04 B08 E01 F06 A02 A03 A04 B06 B07 A05 A06 D01 D03".split()
BATCHES = "probe-batch probe-batch-2 probe-batch-3 idle-observation ledger-batch".split()
SMOKES = {
    "c18-stop-smoke": ("C03", None),
    "c06-static-smoke": ("C06", None),
    "c14-fencing-smoke": ("C06", "C14"),
    "k02-cpu-smoke": ("K02", "K02"),
    "k03-memory-smoke": ("K03", "K03"),
    "k03-producer-smoke": ("K03-producer", "K03-producer"),
    "k03-heap-cluster-trial": ("K03-heap-limit", "K03-heap-limit"),
}
DEDICATED = {
    "c14-fencing-smoke": ("C14 fencing smoke", "confirm_fencing_smoke"),
    "k02-cpu-smoke": ("K02 CPU smoke", "confirm_cpu_smoke"),
    "k03-memory-smoke": ("K03 memory smoke", "confirm_memory_smoke"),
    "k03-producer-smoke": ("K03 producer smoke", "confirm_producer_smoke"),
    "k03-heap-cluster-trial": ("K03 heap-limit cluster trial", "confirm_heap_cluster_trial"),
}
BEFORE = "2026-12-30T09:59:59Z"
WINDOW = "2026-12-30T10:00:00Z"
AFTER = "2026-12-30T10:00:01Z"


def fingerprint(value):
    return hashlib.sha256(json.dumps(value, separators=(",", ":"), sort_keys=True).encode()).hexdigest()


class StagedDispatchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()

    def dispatch(self, key="C06", *, number=42, dedicated=False):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.proof = self.root / "qualification"
        inputs = {"issue_number": "100"}
        args = ["--issue-number", "100"]
        if key in SMOKES:
            scenario, rehearsal = SMOKES[key]
            if dedicated:
                workflow = key + ".yml"
                title, confirm = DEDICATED[key]
                inputs[confirm] = True
                fields = f"workflow={workflow}"
            else:
                workflow = "scenario-smoke.yml"
                inputs.update(target=key, confirm_smoke=True)
                args += ["--target", key]
                title = f"Scenario smoke ({key})"
                fields = f"workflow={workflow} target={key}"
        else:
            scenario = key
            rehearsal = key if key in GATED or key == "C99" else None
            workflow = "scenario.yml"
            kind = "batch" if key in BATCHES else "smoke"
            inputs.update(scenario=key, run_kind=kind, items="A05,A06" if key == "probe-batch-3" else "all",
                          capture_authentication_metadata=False, test_handler_refresh_path=False,
                          test_native_authentication=False)
            args += ["--scenario", key, "--run-kind", kind]
            title = f"Scenario {key} ({kind})"
            fields = f"workflow={workflow} scenario={key}"
            if key in BATCHES:
                fields += f" run_kind={kind}"
        self.workflow = workflow
        self.title = f"V2 {title} issue #100"
        self.fields = fields
        self.args = ["--workflow", workflow, *args, "--github-output", str(self.root / "out"),
                     "--step-summary", str(self.root / "summary")]
        event_inputs = {k: str(v).lower() if isinstance(v, bool) else v for k, v in inputs.items()}
        write_json(self.root / "event", {"inputs": event_inputs, "ref": "main"})
        self.env = make_env(workflow, GITHUB_ACTIONS="true", GITHUB_EVENT_PATH=str(self.root / "event"), DISPATCH_INPUTS=json.dumps(inputs),
                            GITHUB_RUN_ID=str(1000 + number), GITHUB_RUN_NUMBER=str(number), GITHUB_SHA=self.sha,
                            PROOF_DIR=str(self.proof))
        self.route = dict(repository=REPO, workflow=workflow, issue=100, inputs=inputs, scenario=scenario,
                          rehearsal_scenario=rehearsal, source_commit=self.sha, run_id=1000 + number, attempt=1)
        self.grants = [[100, 11, BEFORE, 1, WINDOW, WINDOW]]
        self.comments = [make_comment(11, f"Dispatch budget: {fields} runs=1")]
        self.listing = {"total_count": 0, "workflow_runs": []}
        self.routes = {
            "issues/100": make_issue(),
            "issues/100/events": [make_event(1, "labeled", WINDOW)],
            "issues/100/comments": self.comments,
            f"actions/workflows/{workflow}/runs": self.listing,
        }
        self.record(number, status="in_progress")
        if number > 40:
            self.record(40)
        if number > 41:
            self.record(41, admitted=False)
        self.qualification = {"result": "success", "outputs": self.preflight()}
        self.encoded = "none"

    def preflight(self):
        rehearsal = self.route["rehearsal_scenario"]
        return dict(checked_attempt="1", required=str(bool(rehearsal)).lower(), rehearsal_scenario=rehearsal or "",
                    route_sha256=fingerprint(self.route), grant_sha256=fingerprint(self.grants))

    def record(self, number, *, status="completed", admitted=True, attempt=1, title=None):
        run_id = 1000 + number
        path = f"actions/runs/{run_id}"
        when = BEFORE if number < 41 else WINDOW if number == 41 else AFTER
        run = make_run(run_id, self.workflow, head_sha=self.sha, display_title=title or self.title, created_at=when,
                       run_attempt=attempt, conclusion=("success" if admitted else "failure") if status == "completed" else None)
        run.update(run_number=number, status=status, event="workflow_dispatch")
        rows = self.listing["workflow_runs"]
        rows[:] = [r for r in rows if r["id"] != run_id] + [run]
        self.listing["total_count"] = len(rows)
        self.routes[path] = run.copy()
        self.routes[f"{path}/attempts/{attempt}"] = run.copy()
        if status != "completed":
            return
        names = ["Qualify dispatch", "Authorize dispatch", "resolve"]
        if self.workflow not in ("scenario.yml", "scenario-smoke.yml"):
            names.remove("resolve")
        names += (["probe", "full-C0", "full-C3", "batch", "batch-stop"] if self.workflow == "scenario.yml"
                  else ["smoke", "stop"])
        if not run["display_title"].startswith("V2 "):
            names.remove("Qualify dispatch")
        jobs = []
        for index, name in enumerate(names):
            if not admitted:
                conclusion = "failure" if index == 0 else "skipped"
            elif name in ("probe", "full-C0", "full-C3", "batch", "batch-stop"):
                batch = self.route["scenario"] in BATCHES
                conclusion = "success" if batch == name.startswith("batch") else "skipped"
            else:
                conclusion = "success"
            jobs.append(dict(make_job(name, conclusion=conclusion), id=run_id*10000 + attempt*10 + index,
                             run_id=run_id, run_attempt=attempt, started_at="2026-12-31T07:50:32Z",
                             completed_at="2026-12-31T07:50:32Z"))
        self.routes[f"{path}/attempts/{attempt}/jobs"] = {"total_count": len(jobs), "jobs": jobs}
        return jobs

    def extra(self, at=WINDOW, confirmation=WINDOW):
        body = f"## Decision\nConfirmation: thumbs-up required\nDispatch extra budget: {self.fields} runs=1"
        self.comments.append(make_comment(12, body, created_at=at, updated_at=at))
        self.routes["issues/comments/12/reactions"] = [make_reaction(created_at=confirmation)]
        if confirmation >= at:
            self.grants.append([100, 12, at, 1, at, confirmation])

    def check(self, reason=None, *, stage="preflight", used=0, client=None, script=None):
        out, summary = self.root / "out", self.root / "summary"
        out.write_text("")
        summary.write_text("")
        env = dict(self.env, QUALIFICATION=json.dumps(self.qualification))
        args = self.args + ["--stage", stage]
        if script:
            offline = self.root / "offline"
            for path, response in self.routes.items():
                write_json(offline / (path + ".json"), response)
            result = subprocess.run([sys.executable, "-I", str(script), *args, "--offline", str(offline)],
                                    capture_output=True, text=True, env=env, timeout=30)
            code, stdout, stderr = result.returncode, result.stdout, result.stderr
        else:
            code, stdout, stderr = DispatchBudgetGateTests.invoke_with_client(
                self, args, env, client or FakeGitHubClient(self.routes))
        audit = json.loads(stderr)
        self.assertEqual((audit["stage"], audit["outcome"], audit.get("reason")),
                         (stage, "fail" if reason else "pass", reason))
        self.assertNotIn(env["GITHUB_TOKEN"], stdout + stderr)
        self.assertNotIn(env["DISPATCH_INPUTS"], stdout + stderr)
        total = sum(row[3] for row in self.grants)
        if reason:
            self.assertEqual(code, 1, stdout + stderr)
            expected = f"dispatch_budget_gate=fail reason={reason} workflow={self.workflow} issue=100"
            if reason == "budget_exhausted":
                expected += f" allowed={total} used={used}"
            self.assertEqual(stdout, expected + "\n")
            self.assertEqual(summary.read_text(), stdout)
            self.assertEqual(out.read_text(), "")
            return
        self.assertEqual(code, 0, stdout + stderr)
        key = ":".join(field.split("=", 1)[1] for field in self.fields.split())
        extra = sum(row[3] for row in self.grants if f"issues/comments/{row[1]}/reactions" in self.routes)
        self.assertEqual((audit["run"], audit["attempt"], audit["commit"], audit["key"]),
                         (self.route["run_id"], self.route["attempt"], self.sha, key))
        self.assertEqual(audit["comments"], [row[1] for row in self.grants])
        self.assertEqual((audit["standard"], audit["extra"], audit["remaining"]), (total - extra, extra, total - used))
        if stage == "authorize" and self.route["rehearsal_scenario"]:
            self.assertEqual(audit["artifact_id"], self.qualification["outputs"]["artifact_id"])
            self.assertEqual(audit["binding_sha256"], hashlib.sha256((self.proof / "binding.json").read_bytes()).hexdigest())
        self.assertEqual((audit["used"], audit["window"], audit["grant_sha256"]),
                         (used, min(row[4] for row in self.grants), fingerprint(self.grants)))
        if stage == "authorize" and self.route["rehearsal_scenario"]:
            report = (self.proof / "rehearsal-report.json").read_bytes()
            self.assertEqual(audit["report_sha256"], hashlib.sha256(report).hexdigest())
        expected = self.preflight() if stage == "preflight" else dict(
            authorized="true", authorized_attempt="1", budget_allowed=str(total), budget_used=str(used + 1),
            issue_number="100", proof=self.encoded, route_sha256=fingerprint(self.route))
        if stage == "authorize" and self.workflow == "scenario-smoke.yml":
            expected["authorized_target"] = self.route["inputs"]["target"]
        self.assertCountEqual(out.read_text().splitlines(), [f"{k}={v}" for k, v in expected.items()])
        if stage == "preflight":
            self.qualification["outputs"].update(expected)

    def test_actions_requires_stage_before_any_lookup(self):
        for key, dedicated in [("H02", False), ("c18-stop-smoke", False), *((k, True) for k in DEDICATED)]:
            with self.subTest(key=key):
                self.dispatch(key, dedicated=dedicated)
                env = dict(self.env, GITHUB_ACTIONS="true")
                code, stdout, _ = DispatchBudgetGateTests.invoke_with_client(self, self.args, env, FakeGitHubClient({}))
                self.assertEqual(code, 1)
                self.assertEqual(stdout, f"dispatch_budget_gate=fail reason=invalid_environment workflow={self.workflow} issue=100\n")
                self.assertFalse((self.root / "out").exists())

    def both(self, reason=None, **kwargs):
        for stage in ("preflight", "authorize"):
            with self.subTest(stage=stage):
                self.check(reason, stage=stage, **kwargs)

    def test_effective_route(self):
        data = json.loads(GATE.REGISTRY_FILE.read_bytes())
        self.assertCountEqual(data["scenarios"], GATED + DIRECT + BATCH_ONLY)
        self.assertCountEqual(data["smokes"], SMOKES)
        self.assertCountEqual(data["batches"], BATCHES)
        for key in [*data["scenarios"], *BATCHES, *SMOKES]:
            with self.subTest(key=key):
                self.dispatch(key)
                self.check("invalid_target" if key in BATCH_ONLY else None)
        for key in DEDICATED:
            with self.subTest(dedicated=key):
                self.dispatch(key, dedicated=True)
                self.check()
        self.dispatch("k02-cpu-smoke")
        original = self.env["DISPATCH_INPUTS"]
        for invalid in (original.replace("true", "false"), original.replace("k02", "K02"),
                        original.replace("100", "101"), '{"target":"k02-cpu-smoke",' + original[1:],
                        original.replace("true", '"true"'), original.replace("{", '{"ref":"main",')):
            self.env["DISPATCH_INPUTS"] = invalid
            self.check("invalid_target")
        self.env["DISPATCH_INPUTS"] = original
        self.args[5] = "c18-stop-smoke"
        self.check("invalid_target")
        del self.args[4:6]
        self.check("invalid_target")
        self.dispatch()
        original = {"issue_number": "100", "scenario": "C06", "run_kind": "smoke"}
        write_json(self.root / "event", {"inputs": original})
        self.check()
        write_json(self.root / "event", {"inputs": dict(original, scenario="C01")})
        self.check("invalid_target")
        self.dispatch("X99")
        self.check("invalid_target")
        self.dispatch("C99")
        scratch = self.root / "repo"
        script = scratch / SCRIPT.relative_to(ROOT)
        script.parent.mkdir(parents=True)
        for name in (SCRIPT.name, "repository-settings.py", "repository.json"):
            shutil.copy2(SCRIPT.parent / name, script.parent)
        for path in ("scenarios", "infra/scripts/phase"):
            shutil.copytree(ROOT / path, scratch / path)
        shutil.copytree(scratch / "scenarios/C01", scratch / "scenarios/C99")
        registry = scratch / GATE.REGISTRY_RELATIVE_PATH
        data["scenarios"]["C99"] = data["scenarios"]["C01"]
        write_json(registry, data)
        self.check(script=script)
        registry.write_text('{"schema_version":1,' + registry.read_text()[1:])
        self.check("invalid_registry", script=script)
        # A duplicate map can hide a valid target from the import-time reader.
        # Both stages must diagnose the registry before consulting that map.
        remaining = {"c18-stop-smoke": data["smokes"]["c18-stop-smoke"]}
        registry.write_text(json.dumps(data)[:-1] + ', "smokes": ' + json.dumps(remaining) + '}')
        for key in ("k02-cpu-smoke", "c14-fencing-smoke"):
            self.dispatch(key)
            self.both("invalid_registry", script=script)
        self.dispatch("C99")
        data["smokes"]["c14-fencing-smoke"]["rehearsal_scenario"] = "X99"
        write_json(registry, data)
        self.check("invalid_registry", script=script)
        data["scenarios"]["H02"]["rehearsal"] = 1
        write_json(registry, data)
        proc = subprocess.run([sys.executable, "-I", str(script), *self.args, "--stage", "preflight"],
                              capture_output=True, text=True, env=self.env, timeout=30)
        self.assertEqual((proc.returncode, proc.stdout, (self.root / "out").read_text()), (2, "", ""))
        self.assertEqual(proc.stderr, "dispatch-budget-gate: error: charts/parchwell/scenario-registry.json: "
                         "scenario H02 must define boolean rehearsal\n")

    def test_scoped_grants(self):
        key = "k02-cpu-smoke"
        self.dispatch(key)
        self.check()
        unscoped = "Dispatch budget: workflow=scenario-smoke.yml runs=1"
        scoped = self.comments[0]["body"]
        for body in (unscoped, "Dispatch budget: workflow=k02-cpu-smoke.yml runs=1",
                     scoped.replace(key, "k03-memory-smoke")):
            self.comments[0]["body"] = body
            self.check("no_approved_budget")
        self.comments[0]["body"] = unscoped + "\n" + scoped
        self.check()
        retired = scoped.replace(key, "retired-smoke")
        self.comments[0]["body"] = scoped + "\n" + retired
        self.check("malformed_budget_line")
        self.comments[0]["body"] = scoped + "\n" + scoped
        self.check("duplicate_budget_entry")
        self.comments[0]["body"] = scoped
        self.routes["issues/100"] = make_issue(body="Parent items: #10, #11")
        for parent in (10, 11):
            self.routes[f"issues/{parent}"] = make_issue(parent)
            self.routes[f"issues/{parent}/events"] = [make_event(parent, "labeled", WINDOW)]
            self.routes[f"issues/{parent}/comments"] = [make_comment(parent + 100, scoped)]
        self.check("ambiguous_parent_budget")

        self.dispatch(key)
        self.extra(confirmation=BEFORE)
        self.check()
        self.dispatch(key)
        self.extra()
        self.routes["issues/comments/12/reactions"].insert(0, make_reaction())
        self.check()
        self.comments.pop()
        self.grants.pop()
        self.seal(self.report("K02", ["C0", "C1"]))
        self.check("grant_changed", stage="authorize")
        self.check()
        self.comments[0]["id"] = 99
        self.check("grant_changed", stage="authorize")
        self.comments[0]["id"] = 11
        del self.qualification["outputs"]["grant_sha256"]
        self.check("grant_changed", stage="authorize")
        self.check()
        self.routes["issues/100"] = make_issue(labels=())
        self.routes["issues/100/events"].append(make_event(2, "unlabeled", AFTER))
        self.check("no_approved_budget", stage="authorize")

    def test_dispatch_identity_and_ownership(self):
        self.dispatch()
        for field in ("GITHUB_RUN_ATTEMPT", "GITHUB_RUN_NUMBER"):
            for invalid in ("", "0", "1.0"):
                with self.subTest(field=field, value=invalid), mock.patch.dict(self.env, {field: invalid}):
                    self.both("invalid_environment")
        current = self.routes["actions/runs/1042"]
        for key, value in (("display_title", "V2 Scenario C06 (smoke) issue #99"),
                           ("head_branch", "other"), ("head_sha", SHA), ("run_number", 43),
                           ("status", "queued"), ("event", "push"), ("id", 1041)):
            with self.subTest(key=key), mock.patch.dict(current, {key: value}):
                self.check("history_unknown")
        attempt = self.routes["actions/runs/1042/attempts/1"]
        with mock.patch.dict(attempt, created_at=BEFORE):
            self.check()
        with mock.patch.dict(attempt, status="completed"):
            self.check("history_unknown")
        self.record(43, status="queued", attempt=2)
        self.check("history_unknown")
        self.record(43, status="queued")
        self.routes["actions/runs/1043"]["status"] = "in_progress"
        self.check("history_unknown")

        self.dispatch()
        self.record(41, title="V2 Scenario H02 (smoke) issue #91")
        self.check()
        self.record(41, title="V2 V2 Scenario H02 (smoke) issue #91")
        self.check("budget_exhausted", used=1)
        jobs = self.record(41, admitted=False)
        for changes in (dict(name="unknown"), dict(run_attempt=2), dict(run_id=1042),
                        dict(status="in_progress"), dict(conclusion="success")):
            with self.subTest(changes=changes), mock.patch.dict(jobs[-1], changes):
                self.check("history_unknown")
        with mock.patch.dict(jobs[-1], completed_at="2026-02-30T07:50:31Z"):
            self.check("invalid_api_response")
        self.routes["actions/runs/1041/attempts/1"] = GATE.GateError("api_unavailable")
        self.check("api_unavailable")

    def test_direct_qualification(self):
        for key in ("C06", "probe-batch-3", "c18-stop-smoke"):
            with self.subTest(key=key):
                self.dispatch(key)
                outputs = self.qualification["outputs"]
                del outputs["rehearsal_scenario"]
                self.check(stage="authorize")
                for field, value in (("required", "true"), ("rehearsal_scenario", "H02"),
                                     ("artifact_id", "1"), ("binding_sha256", "a" * 64)):
                    with mock.patch.dict(outputs, {field: value}):
                        self.check("rehearsal_invalid", stage="authorize")
                self.proof.mkdir()
                (self.proof / "binding.json").touch()
                self.check("rehearsal_invalid", stage="authorize")
        self.dispatch("H02")
        self.seal(self.report("H02", ["C0"]))
        outputs = self.qualification["outputs"]
        for field, value in (("required", "false"), ("rehearsal_scenario", "C01")):
            with mock.patch.dict(outputs, {field: value}):
                self.check("rehearsal_invalid", stage="authorize")
        del outputs["rehearsal_scenario"]
        self.check("rehearsal_invalid", stage="authorize")

    def test_history_continuity(self):
        self.dispatch()
        current, oldest, prior = self.listing["workflow_runs"]
        with mock.patch.dict(current, head_sha=SHA):
            self.check("history_unknown")
        with mock.patch.dict(oldest, id=prior["id"]):
            self.check("history_unknown")
        with mock.patch.dict(self.listing, total_count=4, workflow_runs=[current, oldest, prior, dict(oldest, id=1039)]):
            self.check("history_unknown")
        earlier = dict(oldest, id=1039, run_number=39)
        with mock.patch.dict(self.listing, total_count=4, workflow_runs=[earlier, current, oldest, prior]), \
                mock.patch.dict(oldest, created_at="2026-12-30T09:59:58Z"):
            self.check("history_unknown")
        with mock.patch.dict(self.listing, total_count=2, workflow_runs=[prior, current]):
            self.check("history_unknown")
        with mock.patch.dict(prior, head_branch="other"):
            client = FakeGitHubClient(self.routes)
            with mock.patch.object(client, "get_json", wraps=client.get_json) as read:
                self.check(client=client)
                self.assertFalse(any("runs/1041" in call.args[0] for call in read.call_args_list))
        listing = "actions/workflows/scenario.yml/runs"
        with mock.patch.object(GATE, "PAGE_SIZE", 2):
            self.routes[listing, 1] = dict(total_count=4, workflow_runs=[current, oldest])
            self.routes[listing, 2] = dict(total_count=3, workflow_runs=[dict(prior, head_branch="other")])
            self.check("history_unknown")
            del self.routes[listing, 2]["total_count"]
            self.check("invalid_api_response")

        self.dispatch()
        path = "actions/runs/1041/attempts/"
        latest = self.record(41, attempt=2, admitted=False)
        with mock.patch.dict(self.routes[path + "2"], run_attempt=1):
            self.check("history_unknown")
        with mock.patch.dict(self.routes[path + "2/jobs"], jobs=latest[:-1], total_count=len(latest)-1):
            self.check("history_unknown")
        self.record(43, admitted=False)
        client = FakeGitHubClient(self.routes)
        with mock.patch.object(client, "get_json", wraps=client.get_json) as read:
            self.check(client=client)
            self.assertEqual([c.args[0] for c in read.call_args_list if c.args[0].endswith("/jobs")],
                             [path + "1/jobs", path + "2/jobs", "actions/runs/1043/attempts/1/jobs"])
        self.routes[path + "1"] = GATE.GateError("api_unavailable")
        self.check("api_unavailable")

    def test_attempt_ledger(self):
        for extra_only in (False, True):
            for number in (40, 41, 42):
                with self.subTest(extra_only=extra_only, number=number):
                    self.dispatch(number=number)
                    if extra_only:
                        self.comments.clear()
                        self.grants.clear()
                        self.extra()
                        self.qualification["outputs"] = self.preflight()
                    if number == 40:
                        self.both("grant_after_dispatch")
                    elif number == 41:
                        self.record(42, status="queued")
                        self.both()
                    else:
                        self.record(41)
                        self.both("budget_exhausted", used=1)
        self.dispatch(number=41)
        self.extra(at=BEFORE, confirmation=AFTER)
        self.qualification["outputs"] = self.preflight()
        self.both("grant_after_dispatch")
        self.dispatch()
        self.record(41)
        self.extra(at=AFTER, confirmation=AFTER)
        self.both(used=1)
        self.dispatch()
        self.record(41)
        self.record(43)
        self.both("budget_exhausted", used=2)

        for key in ("C06", "H02", "c18-stop-smoke", "k02-cpu-smoke"):
            for number in (40, 41):
                with self.subTest(key=key, number=number):
                    self.dispatch(key, number=number)
                    self.env["GITHUB_RUN_ATTEMPT"] = "2"
                    self.record(number, attempt=2, status="in_progress")
                    if self.route["rehearsal_scenario"]:
                        self.seal(self.report(self.route["rehearsal_scenario"], ["C0"] if key == "H02" else ["C0", "C1"]))
                    client = FakeGitHubClient(self.routes)
                    with mock.patch.object(client, "get_json") as get:
                        self.both("rerun_forbidden", client=client)
                        self.extra()
                        self.both("rerun_forbidden", client=client)
                        get.assert_not_called()
            self.dispatch(key, number=43)
            self.record(42)
            self.check("budget_exhausted", used=1)

        jobs_path = "actions/runs/1041/attempts/1/jobs"
        self.dispatch()
        self.both()
        for status in ("pending", "in_progress"):
            self.record(41, status=status)
            self.check("history_unknown")
        self.dispatch()
        self.record(43, status="in_progress")
        self.check("history_unknown")
        for missing in (41, 42):
            self.dispatch()
            rows = self.listing["workflow_runs"]
            rows.remove(next(r for r in rows if r["run_number"] == missing))
            self.listing["total_count"] -= 1
            self.check("history_unknown")
        self.dispatch()
        self.listing["total_count"] += 1
        self.check("history_unknown")
        self.listing["workflow_runs"].append(self.routes["actions/runs/1041"])
        self.check("history_unknown")
        self.dispatch()
        self.routes["actions/runs/1041/attempts/1"]["head_sha"] = SHA
        self.check("history_unknown")
        self.dispatch()
        self.routes["actions/runs/1041"]["run_attempt"] = 2
        self.check("history_unknown")
        self.dispatch()
        jobs = self.routes[jobs_path]["jobs"]
        jobs.pop()
        self.check("history_unknown")
        self.routes[jobs_path]["total_count"] -= 1
        self.check("history_unknown")
        jobs = self.record(41)
        jobs[1]["id"] = jobs[0]["id"]
        self.check("history_unknown")
        self.record(41)
        jobs = self.record(41, attempt=2, admitted=False)
        self.both("budget_exhausted", used=1)
        self.routes["actions/runs/1041/attempts/2/jobs"].update(jobs=jobs[:1], total_count=1)
        self.check("history_unknown")
        self.dispatch()
        self.listing["workflow_runs"][-1]["run_number"] = "41"
        self.check("invalid_api_response")
        self.dispatch()
        for error in (TimeoutError(), urllib.error.HTTPError("https://example.org", 302, "redirect", {}, None)):
            client = GATE.GitHubClient("fake")
            with mock.patch.object(client.opener, "open", side_effect=error):
                self.check("api_unavailable", client=client)
        with mock.patch.object(GATE, "MAX_RUN_PAGES", 1), mock.patch.object(GATE, "PAGE_SIZE", 3):
            self.check("pagination_limit_exceeded")
        self.dispatch()
        for attempt in range(1, 51):
            self.record(41, attempt=attempt, admitted=False)
        self.check()
        self.record(41, attempt=51, admitted=False)
        client = FakeGitHubClient(self.routes)
        with mock.patch.object(client, "get_json", wraps=client.get_json) as read:
            self.check("run_inspection_cap_exceeded", client=client)
            self.assertFalse(any("/attempts/51" in c.args[0] for c in read.call_args_list))

        self.dispatch()
        legacy = "Scenario C06 (smoke) issue #99"
        self.record(41, title=legacy)
        self.record(41, title=legacy, admitted=False, attempt=2)
        self.check("budget_exhausted", used=1)
        self.dispatch("c18-stop-smoke")
        self.record(40, title="old title")
        self.record(41, title="Scenario smoke (k02-cpu-smoke) issue #99")
        self.check()
        self.record(41, title="Scenario smoke (k02-cpu-smoke) issue #?")
        self.check("budget_exhausted", used=1)

        self.dispatch("probe-batch-3")
        for admitted in (False, True):
            jobs = self.record(41, admitted=admitted)
            self.assertEqual((jobs[3]["name"], jobs[3]["conclusion"]), ("probe", "skipped"))
            jobs[3]["completed_at"] = "2026-12-31T07:50:31Z"
            if admitted:
                self.both("budget_exhausted", used=1)
            else:
                self.both()
                jobs[0]["completed_at"] = jobs[3]["completed_at"]
                self.both("history_unknown")
        for admitted in (True, False):
            jobs = self.record(41, admitted=admitted)
            for path in ("actions/runs/1041", "actions/runs/1041/attempts/1"):
                self.routes[path]["conclusion"] = "cancelled"
            self.listing["workflow_runs"][-1]["conclusion"] = "cancelled"
            jobs[0]["conclusion"] = "success"
            jobs[1]["conclusion"] = "success" if admitted else "cancelled"
            for job in jobs[2:]:
                job["conclusion"] = "skipped"
            self.both("budget_exhausted" if admitted else None, used=int(admitted))

    def report(self, scenario, phases, producer=False):
        status = None if producer else "complete_valid"
        entries = [dict(configuration=phase, outcome="counted", verify_wait=None if producer else 0,
                        root_status=status, consumer_status=status, reasons=None if producer else []) for phase in phases]
        return dict(schema_version=1, scenario=scenario, source_commit=self.sha, result="pass",
                    failure=None, configurations=entries)

    def seal(self, report, *, route=None, pad=0):
        self.proof.mkdir(exist_ok=True)
        raw = report if isinstance(report, bytes) else json.dumps(report).encode()
        raw = raw.ljust(pad)
        (self.proof / "rehearsal-report.json").write_bytes(raw)
        binding = dict(schema_version=1, route_sha256=fingerprint(route or self.route),
                       report_sha256=hashlib.sha256(raw).hexdigest())
        encoded = json.dumps(binding).encode()
        (self.proof / "binding.json").write_bytes(encoded)
        self.encoded = base64.b64encode(encoded).decode()
        self.qualification["outputs"].update(artifact_id="15", binding_sha256=hashlib.sha256(encoded).hexdigest())

    def test_verified_report(self):
        for key in ("C01", "K03-producer"):
            self.dispatch(key)
            producer = key == "K03-producer"
            self.seal(self.report(key, ["C0", "C1"], producer))
            self.both()
            self.seal(self.report(key, ["C0", "C1"], not producer))
            self.check("rehearsal_invalid", stage="authorize")
            for phases in ([], ["C0"], ["C0", "C0"], ["C1", "C0"], ["C0", "C1", "C2"]):
                self.seal(self.report(key, phases, producer))
                self.check("rehearsal_invalid", stage="authorize")

        self.dispatch("H02")
        valid = self.report("H02", ["C0"])
        self.check("rehearsal_missing", stage="authorize")
        self.seal(valid, pad=65536)
        self.both()
        self.seal(valid, pad=65537)
        self.check("rehearsal_invalid", stage="authorize")
        for patch in (dict(outcome="not_counted"), dict(outcome="not_run"), dict(verify_wait=1),
                      dict(verify_wait=False), dict(root_status="invalid"), dict(consumer_status=None),
                      dict(reasons=[1])):
            report = self.report("H02", ["C0"])
            report["configurations"][0].update(patch)
            self.seal(report)
            self.check("rehearsal_invalid", stage="authorize")
        for report in (b"{", b"\xff", dict(valid, failure="bad"), dict(valid, result="fail"),
                       dict(valid, schema_version=True), dict(valid, scenario="C01"), dict(valid, source_commit=SHA),
                       dict(valid, failure=float("nan")), dict(valid, extra=True), b'{"result":"pass",' + json.dumps(valid).encode()[1:]):
            self.seal(report)
            self.check("rehearsal_invalid", stage="authorize")
        for field, value in dict(repository="other/repo", workflow="scenario-rehearsal.yml", issue=101,
                                 inputs=dict(self.route["inputs"], run_kind="batch"), scenario="C01",
                                 rehearsal_scenario="C01", source_commit=SHA, run_id=1041, attempt=2).items():
            with self.subTest(field=field):
                self.seal(valid, route={**self.route, field: value})
                self.check("rehearsal_invalid", stage="authorize")
        self.seal(valid)
        self.qualification["result"] = "failure"
        self.check("rehearsal_invalid", stage="authorize")
        self.qualification["result"] = "success"
        for field, value in (("artifact_id", "0"), ("binding_sha256", "0"*64), ("checked_attempt", "2")):
            with mock.patch.dict(self.qualification["outputs"], {field: value}):
                self.check("rehearsal_invalid", stage="authorize")
        (self.proof / "rehearsal-report.json").write_text(json.dumps(valid) + " ")
        self.check("rehearsal_invalid", stage="authorize")
        self.seal(valid)
        (self.proof / "extra").touch()
        self.check("rehearsal_invalid", stage="authorize")
        (self.proof / "extra").unlink()
        path = self.proof / "binding.json"
        path.rename(self.root / "link-target")
        path.symlink_to(self.root / "link-target")
        self.check("rehearsal_invalid", stage="authorize")
        self.env["GITHUB_REF"] = "refs/heads/other"
        self.check("non_main_ref", stage="authorize")
        self.dispatch()
        self.qualification["outputs"]["route_sha256"] = "0"*64
        self.check("rehearsal_invalid", stage="authorize")

    def test_seal_and_protected_job(self):
        def require(expected, **changes):
            env = dict(self.env, QUALIFIED_ROUTE=fingerprint(self.route), QUALIFIED_PROOF=self.encoded,
                       PARCHWELL_SCENARIO=self.route["rehearsal_scenario"] or self.route["scenario"])
            env.update(changes)
            with contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(GATE.combined().require_combined(env), int(expected == "fail"))
            self.assertEqual(out.getvalue(), f"rehearsal_gate={expected}\n")

        self.dispatch("H02")
        self.check()
        directory = self.root / "rehearsal"
        write_json(directory / "rehearsal-report.json", self.report("H02", ["C0"]))
        output = self.root / "sealed"
        subprocess.run([sys.executable, "-I", PHASE_SCRIPT.with_name("combined.py"), "seal"],
                       env=dict(RUNNER_TEMP=str(self.root), ROUTE_SHA256=fingerprint(self.route),
                                GITHUB_OUTPUT=str(output)), check=True, timeout=30)
        raw = (directory / "binding.json").read_bytes()
        seal = hashlib.sha256(raw).hexdigest()
        self.assertEqual(output.read_text(), f"binding_sha256={seal}\n")
        self.qualification["outputs"].update(binding_sha256=seal, artifact_id="11")
        directory.rename(self.proof)
        self.encoded = base64.b64encode(raw).decode()
        self.check(stage="authorize")
        require("pass")
        require("fail", GITHUB_REF="refs/heads/other")
        require("fail", GITHUB_RUN_NUMBER="0")
        require("fail", GITHUB_WORKFLOW_REF="scenario.yml")
        require("fail", QUALIFIED_PROOF="none")
        require("fail", GITHUB_RUN_ATTEMPT="2")
        require("fail", QUALIFIED_ROUTE="0"*64)
        require("fail", GITHUB_RUN_ID="1023")
        self.dispatch("c14-fencing-smoke", dedicated=True)
        self.seal(self.report("C14", ["C0", "C1"]))
        require("pass")
        require("fail", PARCHWELL_SCENARIO="C06")
        previous = self.encoded
        self.dispatch()
        require("not_applicable")
        require("fail", QUALIFIED_PROOF=previous)

    def test_grant_response_identity(self):
        self.dispatch()
        withdrawn = make_comment(22, "Dispatch budget: none", association="NONE")
        self.comments.append(withdrawn)
        self.check()
        for bad in (None, [], {}, 1, False):
            with self.subTest(association=bad), mock.patch.dict(withdrawn, author_association=bad):
                self.check("invalid_api_response")
        del withdrawn["author_association"]
        self.check("invalid_api_response")
        self.comments.pop()
        issue = self.routes["issues/100"]
        for value in (100.0, 101):
            with mock.patch.dict(issue, number=value):
                self.check("invalid_api_response")
        del issue["number"]
        self.check("invalid_api_response")
        self.dispatch()
        with mock.patch.dict(self.routes["issues/100/events"][0], id=0):
            self.check("invalid_api_response")
        self.extra()
        self.comments.append(self.comments[-1].copy())
        self.check("invalid_api_response")

    def test_independent_evidence(self):
        self.dispatch("H02")
        self.seal(self.report("H02", ["C0"]))
        with mock.patch.object(subprocess, "check_output", return_value=SHA):
            self.check("rehearsal_invalid", stage="authorize")
        with mock.patch.dict(self.qualification, unknown="extra"):
            self.check("rehearsal_invalid", stage="authorize")
        with mock.patch.dict(self.qualification["outputs"], unknown="extra"):
            self.check("rehearsal_invalid", stage="authorize")
        with self.assertRaisesRegex(ValueError, "rehearsal_missing"):
            GATE.combined().verify(self.route, self.env)
        self.proof.rename(self.root / "real")
        self.proof.symlink_to(self.root / "real", target_is_directory=True)
        self.check("rehearsal_invalid", stage="authorize")
        for invalid in ("NaN", "Infinity", "-Infinity", "1e999"):
            with self.subTest(number=invalid), self.assertRaises(ValueError):
                GATE.combined().loads(invalid)

    def test_uncertain_history(self):
        for key, title in (("C06", "V2 Scenario X99 (smoke) issue #100"),
                           ("c18-stop-smoke", "V2 Scenario smoke (unknown-smoke) issue #100")):
            self.dispatch(key)
            self.record(41, title=title)
            self.check("budget_exhausted", used=1)
        self.dispatch()
        jobs = self.record(41)
        jobs[-1]["conclusion"] = "unknown"
        self.check("history_unknown")
        jobs = self.record(41, admitted=False)
        jobs[0]["conclusion"] = "success"
        jobs[1]["conclusion"] = "timed_out"
        self.check("history_unknown")
        self.record(41, admitted=False)
        for row in (self.listing["workflow_runs"][-1], self.routes["actions/runs/1041"],
                    self.routes["actions/runs/1041/attempts/1"]):
            row["display_title"] = self.title.removeprefix("V2 ")
        self.check("history_unknown")

    def test_consistent_invalid_inputs(self):
        # Change both sources together so agreement alone cannot pass validation.
        for key, patch in (
            ("k02-cpu-smoke", {"confirm_smoke": False}),
            ("k02-cpu-smoke", {"target": "K02-cpu-smoke"}),
            ("C06", {"ref": "main"}),
            ("C06", {"items": 1}),
            ("C06", {"issue_number": "101"}),
            ("C06", {"issue_number": 100}),
            ("C06", {"test_native_authentication": 0}),
            ("C06", {"capture_authentication_metadata": True}),
            ("probe-batch", {"items": "Z99"}),
            ("probe-batch", {"test_handler_refresh_path": True}),
            ("probe-batch", {"test_native_authentication": True}),
        ):
            with self.subTest(key=key, change=patch):
                self.dispatch(key)
                inputs = dict(self.route["inputs"], **patch)
                self.env["DISPATCH_INPUTS"] = json.dumps(inputs)
                write_json(self.root / "event", {"inputs": inputs, "ref": "main"})
                if "target" in patch:
                    self.args[self.args.index("--target") + 1] = patch["target"]
                if "items" in patch and not isinstance(patch["items"], str):
                    with self.assertRaises(ValueError):
                        GATE.combined()._inputs(self.env, self.workflow)
                self.check("invalid_target")

        self.dispatch()
        write_json(self.root / "event", {"inputs": self.route["inputs"], "ref": "refs/heads/other"})
        self.check("invalid_target")

        # Integer zero compares equal to False. Check each source independently.
        for typed, event in ((0, False), (False, 0)):
            self.dispatch()
            inputs = self.route["inputs"]
            self.env["DISPATCH_INPUTS"] = json.dumps(dict(inputs, test_native_authentication=typed))
            write_json(self.root / "event", {"inputs": dict(inputs, test_native_authentication=event)})
            with mock.patch.object(GATE.combined(), "_resolve", wraps=GATE.combined()._resolve) as resolve:
                self.check("invalid_target")
                resolve.assert_not_called()

        self.dispatch("c14-fencing-smoke", dedicated=True)
        workflow = ROOT / ".github/workflows" / self.workflow
        original = Path.read_text
        text = original(workflow)

        def read_text(path, *args, **kwargs):
            return changed if path == workflow else original(path, *args, **kwargs)

        for old, new in (("PARCHWELL_SCENARIO: C06", "PARCHWELL_SCENARIO: C03"),
                         ("PARCHWELL_SCENARIO: C14", "PARCHWELL_SCENARIO: C01"),
                         ("PARCHWELL_SCENARIO: C06", 'PARCHWELL_SCENARIO: C06\n      TF_VAR_k03_producer_topic_enabled: "true"')):
            changed = text.replace(old, new, 1)
            self.assertNotEqual(changed, text)
            with mock.patch.object(Path, "read_text", read_text):
                self.check("invalid_registry")

    def test_parent_and_ordered_contributions(self):
        self.dispatch("c18-stop-smoke")
        self.routes["issues/100"] = make_issue(body="Parent items: #20")
        self.routes["issues/20"] = make_issue(20)
        self.routes["issues/20/events"] = [make_event(2, "labeled", AFTER)]
        self.routes["issues/20/comments"] = [make_comment(22, self.comments.pop()["body"])]
        self.grants = [[20, 22, BEFORE, 1, AFTER, AFTER]]
        self.both()
        parent = self.routes["issues/20/comments"][0]
        retired = parent["body"].replace("c18-stop-smoke", "retired-smoke")
        with mock.patch.dict(parent, body=parent["body"] + "\n" + retired):
            self.both("malformed_budget_line")
        self.extra()
        self.comments.append(dict(self.comments[-1], id=9))
        self.routes["issues/comments/9/reactions"] = [make_reaction(created_at=WINDOW)]
        self.grants.insert(1, [100, 9, WINDOW, 1, WINDOW, WINDOW])
        self.both()
        self.comments[-1]["body"] = self.comments[-1]["body"].replace("c18-stop-smoke", "unknown-smoke")
        self.check("malformed_budget_line")

    def test_admission_contradictions(self):
        self.dispatch()
        jobs = self.record(41, admitted=False)
        jobs[0]["conclusion"] = "success"
        jobs[1]["conclusion"] = "failure"
        self.both()
        jobs = self.record(41)
        jobs[0]["conclusion"] = "failure"
        self.both("history_unknown")

    def test_binding_schema_and_links(self):
        self.dispatch("H02")
        report = self.report("H02", ["C0"])
        self.seal(report)
        path = self.proof / "binding.json"
        (self.root / "alias").hardlink_to(path)
        self.check("rehearsal_invalid", stage="authorize")
        (self.root / "alias").unlink()
        original = json.loads(path.read_bytes())
        for change in (dict(schema_version=True), dict(schema_version=2), dict(extra=True)):
            write_json(path, dict(original, **change))
            raw = path.read_bytes()
            self.qualification["outputs"]["binding_sha256"] = hashlib.sha256(raw).hexdigest()
            self.check("rehearsal_invalid", stage="authorize")

        for change in (dict(report_sha256="xyz"), dict(route_sha256="0"*64)):
            encoded = base64.b64encode(json.dumps(dict(original, **change)).encode()).decode()
            env = dict(self.env, PARCHWELL_SCENARIO="H02", QUALIFIED_ROUTE=fingerprint(self.route),
                       QUALIFIED_PROOF=encoded)
            with contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(GATE.combined().require_combined(env), 1)
            self.assertEqual(out.getvalue(), "rehearsal_gate=fail\n")

        directory = self.root / "rehearsal"
        write_json(directory / "rehearsal-report.json", report)
        output = self.root / "seal-output"
        output.touch()
        proc = subprocess.run([sys.executable, "-I", PHASE_SCRIPT.with_name("combined.py"), "seal"],
                              env=dict(RUNNER_TEMP=str(self.root), ROUTE_SHA256="bad", GITHUB_OUTPUT=str(output)),
                              capture_output=True, text=True, timeout=30)
        self.assertEqual((proc.returncode, proc.stdout, output.read_text()), (1, "", ""))
        self.assertFalse((directory / "binding.json").exists())

    def test_response_validation(self):
        self.dispatch()
        valid = json.dumps(make_issue()).encode()
        for reason in ("invalid_api_response", "api_unavailable"):
            client = GATE.GitHubClient("fake")
            response = mock.MagicMock()
            response.status = 200
            response.read.return_value = b'{"number":100,' + valid[1:]
            if reason == "api_unavailable":
                response.read.return_value = valid
            with mock.patch.object(client.opener, "open") as opened, mock.patch.object(GATE.time, "monotonic") as clock:
                opened.return_value.__enter__.return_value = response
                clock.return_value = client.started_at

                def read(_limit):
                    if reason == "api_unavailable":
                        clock.return_value += GATE.TOTAL_DEADLINE_SECONDS + 1
                    return response.read.return_value

                response.read.side_effect = read
                with self.assertRaises(GATE.GateError) as raised:
                    client.get_json("issues/100")
                self.assertEqual(raised.exception.code, reason)
                opened.assert_called_once()
                response.read.assert_called_once()


if __name__ == "__main__":
    unittest.main()
