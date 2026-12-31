"""Unit tests for scripts/dispatch-budget-gate.py."""

import contextlib
import importlib.util
import io
import json
from pathlib import Path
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
                    prior=None, rejected=False, attempt=1, standard=1, bonus=0, used=0):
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
            env = make_env(workflow, GITHUB_RUN_ATTEMPT=str(attempt))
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


if __name__ == "__main__":
    unittest.main()
