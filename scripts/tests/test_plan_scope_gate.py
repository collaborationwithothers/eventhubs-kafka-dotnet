"""Exercise scripts/plan-scope-gate.py offline against in-memory fakes.

No test makes a network call. Every requirement R1 to R14 in section 7 of
items/1133/plan-gated-class-admission.md is covered, including an end-to-end
rejection and approval route through scripts/gate-route.py --gate G6.
"""
import base64
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT_PATH = REPO_ROOT / "scripts" / "plan-scope-gate.py"
GATE_ROUTE_PATH = REPO_ROOT / "scripts" / "gate-route.py"

SPEC = importlib.util.spec_from_file_location("plan_scope_gate", SCRIPT_PATH)
psg = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(psg)

ROUTE_SPEC = importlib.util.spec_from_file_location("gate_route_for_psg_test", GATE_ROUTE_PATH)
gate_route = importlib.util.module_from_spec(ROUTE_SPEC)
ROUTE_SPEC.loader.exec_module(gate_route)

REPOSITORY = "collaborationwithothers/eventhubs-kafka-dotnet"
ISSUE = 1133
PARENT_A = 1001
PARENT_B = 1002
PR_NUMBER = 7
PLAN_COMMENT_ID = 5001
CHECK_COMMENT_ID = 5002
APPROVAL_COMMENT_ID = 5003
CONTROL_COMMENT_ID = 5004

BASE_SHA = "1" * 40
HEAD_SHA = "2" * 40
MERGE_SHA = "3" * 40
PLAN_SHA = "4" * 40
OLD_PLAN_SHA = "5" * 40
OTHER_SHA = "6" * 40

PLAN_PATH = "items/1133/plan-gated-test.md"
HARI = {"login": "haripraghash", "id": 32069184, "type": "User"}
BOT = {"login": "haripraghash-bot", "id": 303996504, "type": "User"}
CODEX = {"login": "chatgpt-codex-connector[bot]", "id": 199175422, "type": "Bot"}
OUTSIDER = {"login": "outsider", "id": 999999, "type": "User"}


def make_plan_text(
    change_paths=("tests/Parchwell.Verifier.Tests/PlannedTests.cs",),
    open_questions="None",
    base=BASE_SHA,
    extra_block="",
):
    changes = "\n".join(f"change {p}" for p in change_paths)
    return (
        f"# Plan: gated-test\n\n"
        f"## Reading list\n\n"
        f"```reading-list\n"
        f"base {base}\n"
        f"{changes}\n"
        f"```\n\n"
        f"{extra_block}"
        f"## Open questions for Hari\n\n"
        f"{open_questions}\n"
    )


def make_pr_body(plan_sha=PLAN_SHA, plan_path=PLAN_PATH, issue=ISSUE, comment_id=PLAN_COMMENT_ID):
    return (
        "Summary of change.\n\n"
        f"**Approved plan/specification:** "
        f"[plan](https://github.com/{REPOSITORY}/blob/{plan_sha}/{plan_path}) "
        f"(comment [{comment_id}](https://github.com/{REPOSITORY}/issues/{issue}#issuecomment-{comment_id}))\n"
    )


def make_plan_comment(
    comment_id=PLAN_COMMENT_ID,
    plan_sha=PLAN_SHA,
    plan_path=PLAN_PATH,
    association="MEMBER",
    user=None,
    created_at="2026-12-30T10:00:00Z",
    heading="## gated-test contract-grade plan",
):
    return {
        "id": comment_id,
        "author_association": association,
        "user": dict(BOT if user is None else user),
        "created_at": created_at,
        "updated_at": created_at,
        "body": f"{heading}\n\n- Link: https://github.com/{REPOSITORY}/blob/{plan_sha}/{plan_path}\n",
    }


def make_check_comment(
    comment_id=CHECK_COMMENT_ID,
    plan_comment_id=PLAN_COMMENT_ID,
    plan_path=PLAN_PATH,
    plan_sha=PLAN_SHA,
    blocking_line="Blocking findings: none",
    standing=False,
    created_at="2026-12-30T10:05:00Z",
    user=None,
    association="MEMBER",
    extra="",
):
    standing_text = "\nPrompt included: standing approval\n" if standing else ""
    return {
        "id": comment_id,
        "author_association": association,
        "user": dict(BOT if user is None else user),
        "created_at": created_at,
        "updated_at": created_at,
        "body": (
            f"## Plan check\n\n"
            f"- Plan comment: https://github.com/{REPOSITORY}/issues/{ISSUE}#issuecomment-{plan_comment_id}\n"
            f"- Plan file: `{plan_path}`\n"
            f"- Commit SHA: `{plan_sha}`\n"
            f"- Base commit checked (`main`): `{BASE_SHA}`\n"
            f"{standing_text}{extra}\n"
            f"{blocking_line}\n"
        ),
    }


def make_approval_comment(
    comment_id=APPROVAL_COMMENT_ID,
    plan_comment_id=PLAN_COMMENT_ID,
    plan_sha=PLAN_SHA,
    issue=ISSUE,
    thumbs_required=False,
    created_at="2026-12-30T10:10:00Z",
    updated_at=None,
    user=None,
    association="MEMBER",
):
    updated = created_at if updated_at is None else updated_at
    confirm = "\nConfirmation: thumbs-up required\n" if thumbs_required else ""
    return {
        "id": comment_id,
        "author_association": association,
        "user": dict(HARI if user is None else user),
        "created_at": created_at,
        "updated_at": updated,
        "body": (
            f"## Approval\n\n"
            f"Approving https://github.com/{REPOSITORY}/issues/{issue}#issuecomment-{plan_comment_id} "
            f"at commit `{plan_sha}`.{confirm}\n"
        ),
    }


def make_control_action_comment(
    comment_id=CONTROL_COMMENT_ID,
    plan_comment_id=PLAN_COMMENT_ID,
    check_comment_id=CHECK_COMMENT_ID,
    plan_sha=PLAN_SHA,
    issue=ISSUE,
    created_at="2026-12-30T10:10:00Z",
    marker="Plan approval: decided by the control session",
    extra_line="",
):
    return {
        "id": comment_id,
        "author_association": "MEMBER",
        "user": dict(BOT),
        "created_at": created_at,
        "updated_at": created_at,
        "body": (
            f"## Control action\n\n"
            f"{marker}\n"
            f"{extra_line}"
            f"Plan comment: https://github.com/{REPOSITORY}/issues/{issue}#issuecomment-{plan_comment_id}\n"
            f"Check comment: https://github.com/{REPOSITORY}/issues/{issue}#issuecomment-{check_comment_id}\n"
            f"Commit SHA: `{plan_sha}`\n"
        ),
    }


def make_commit(sha=HEAD_SHA, message="change (#1133)\n\nCo-Authored-By: Claude Test <noreply@anthropic.com>\n",
                author=None, parents=("p1",)):
    return {
        "sha": sha,
        "parents": [{"sha": p} for p in parents],
        "commit": {"message": message},
        "author": dict(BOT if author is None else author),
    }


def make_codex_summary(head=HEAD_SHA, code_status="completed", sec_status="completed", unresolved=False):
    state = {
        "version": 1,
        "code_review": {
            "status": code_status,
            "commit_sha": head,
            "has_any_findings": False,
            "has_unresolved_findings": unresolved,
        },
        "security_review": {
            "status": sec_status,
            "commit_sha": head,
            "has_any_findings": False,
            "has_unresolved_findings": unresolved,
        },
    }
    return {
        "id": 9001,
        "node_id": "IC_summary",
        "author_association": "NONE",
        "user": dict(CODEX),
        "created_at": "2026-12-30T11:00:00Z",
        "updated_at": "2026-12-30T11:00:00Z",
        "body": f"Summary\n<!-- codex-review-state:v1 {json.dumps(state)} -->\n",
    }


class FakeGit:
    """In-memory git runner for unit tests."""

    def __init__(self, diff_bytes=b"", head=HEAD_SHA, merge_base=BASE_SHA, parents=(BASE_SHA, HEAD_SHA)):
        self.diff_bytes = diff_bytes
        self.head = head
        self.merge_base = merge_base
        self.parents = list(parents)
        self.calls = []

    def __call__(self, args):
        self.calls.append(list(args))
        if args[0] == "rev-parse":
            target = args[-1]
            if target == "HEAD^{commit}":
                return 0, (self.head + "\n").encode("ascii"), b""
            if target == "refs/remotes/origin/main^{commit}":
                return 0, (BASE_SHA + "\n").encode("ascii"), b""
            return 1, b"", b""
        if args[0] == "merge-base":
            return 0, (self.merge_base + "\n").encode("ascii"), b""
        if args[0] == "rev-list":
            return 0, (" ".join([args[-1]] + self.parents) + "\n").encode("ascii"), b""
        if "-c" in args and "diff" in args:
            return 0, self.diff_bytes, b""
        return 1, b"", b"unexpected git command"


def diff_payload(*entries):
    """Build NUL-delimited --name-status --no-renames -z output from (status, path) pairs."""
    out = b""
    for status, path in entries:
        sb = status.encode("ascii") if isinstance(status, str) else status
        pb = path.encode("utf-8") if isinstance(path, str) else path
        out += sb + b"\0" + pb + b"\0"
    return out


class FakeGitHub:
    """Minimal in-memory fake for REST and GraphQL routes used by plan-scope-gate and codex-review-gate."""

    def __init__(self, plan_text=None, pr_body=None, pr_labels=(), issue_comments=None, commits=None,
                 issue_events=None, issue_labels=("ready-for-agent",), issue_body="",
                 extra_issues=None, reactions=None, compare_statuses=None,
                 codex_clean=True, codex_summary=None, pr_reviews=None, pr_review_comments=None,
                 merge_parents=(BASE_SHA, HEAD_SHA), head_pulls=None, plan_file_status=200,
                 override=None, is_pr_issue=False, merge_sha=MERGE_SHA, head_sha=HEAD_SHA):
        self.plan_text = make_plan_text() if plan_text is None else plan_text
        self.pr_body = make_pr_body() if pr_body is None else pr_body
        self.pr_labels = list(pr_labels)
        self.issue_comments = list(
            [make_plan_comment(), make_approval_comment()] if issue_comments is None else issue_comments
        )
        self.commits = list([make_commit()] if commits is None else commits)
        self.issue_events = list(
            [{"event": "labeled", "label": {"name": "ready-for-agent"}, "actor": dict(HARI)}]
            if issue_events is None
            else issue_events
        )
        self.issue_labels = list(issue_labels)
        self.issue_body = issue_body
        self.extra_issues = dict(extra_issues or {})
        self.reactions = dict(reactions or {})
        self.compare_statuses = dict({"claude/1133-plan": "identical"} if compare_statuses is None else compare_statuses)
        self.codex_summary = (
            make_codex_summary(HEAD_SHA) if (codex_summary is None and codex_clean) else codex_summary
        )
        self.pr_reviews = list(pr_reviews or [])
        self.pr_review_comments = list(pr_review_comments or [])
        self.merge_parents = list(merge_parents)
        self.merge_sha = merge_sha
        self.head_sha = head_sha
        self.head_pulls = (
            [{"number": PR_NUMBER, "state": "open", "head": {"sha": HEAD_SHA}, "base": {"ref": "main"}}]
            if head_pulls is None
            else list(head_pulls)
        )
        self.plan_file_status = plan_file_status
        self.override = override
        self.is_pr_issue = is_pr_issue
        self.requests = []

    def _paginate(self, items, path):
        m = re.search(r"[?&]page=(\d+)", path)
        page = int(m.group(1)) if m else 1
        return 200, items[(page - 1) * 100 : page * 100]

    def get(self, path):
        self.requests.append(path)
        if self.override is not None:
            overridden = self.override(path)
            if overridden is not None:
                return overridden
        bare = path.split("?")[0]
        if bare == f"/repos/{REPOSITORY}/commits/{self.merge_sha}":
            return 200, {"parents": [{"sha": sha} for sha in self.merge_parents]}
        if bare == f"/repos/{REPOSITORY}/commits/{self.head_sha}/pulls":
            return 200, self.head_pulls
        if bare == f"/repos/{REPOSITORY}/pulls/{PR_NUMBER}":
            return 200, {
                "number": PR_NUMBER,
                "body": self.pr_body,
                "labels": [{"name": name} for name in self.pr_labels],
            }
        if bare == f"/repos/{REPOSITORY}/pulls/{PR_NUMBER}/commits":
            return self._paginate(self.commits, path)
        if bare == f"/repos/{REPOSITORY}/pulls/{PR_NUMBER}/reviews":
            return self._paginate(self.pr_reviews, path)
        if bare == f"/repos/{REPOSITORY}/pulls/{PR_NUMBER}/comments":
            return self._paginate(self.pr_review_comments, path)
        if bare == f"/repos/{REPOSITORY}/issues/{PR_NUMBER}/comments":
            comments = [self.codex_summary] if self.codex_summary is not None else []
            return self._paginate(comments, path)
        if bare == f"/repos/{REPOSITORY}/issues/{ISSUE}":
            obj = {
                "number": ISSUE,
                "body": self.issue_body,
                "labels": [{"name": name} for name in self.issue_labels],
            }
            if self.is_pr_issue:
                obj["pull_request"] = {}
            return 200, obj
        if bare == f"/repos/{REPOSITORY}/issues/{ISSUE}/events":
            return self._paginate(self.issue_events, path)
        if bare == f"/repos/{REPOSITORY}/issues/{ISSUE}/comments":
            return self._paginate(self.issue_comments, path)
        for num, info in self.extra_issues.items():
            if bare == f"/repos/{REPOSITORY}/issues/{num}":
                obj = {"number": num, "body": info.get("body", ""), "labels": [{"name": n} for n in info.get("labels", [])]}
                if info.get("is_pr"):
                    obj["pull_request"] = {}
                return 200, obj
            if bare == f"/repos/{REPOSITORY}/issues/{num}/events":
                return self._paginate(info.get("events", []), path)
            if bare == f"/repos/{REPOSITORY}/issues/{num}/comments":
                return self._paginate(info.get("comments", []), path)
        m_react = re.fullmatch(rf"/repos/{REPOSITORY}/issues/comments/(\d+)/reactions", bare)
        if m_react:
            cid = int(m_react.group(1))
            return self._paginate(self.reactions.get(cid, []), path)
        if bare == f"/repos/{REPOSITORY}/commits/{PLAN_SHA}":
            return 200, {"sha": PLAN_SHA}
        if bare == f"/repos/{REPOSITORY}/contents/{PLAN_PATH}":
            if self.plan_file_status != 200:
                return self.plan_file_status, None
            encoded = base64.b64encode(self.plan_text.encode("utf-8")).decode("ascii")
            return 200, {"type": "file", "encoding": "base64", "content": encoded}
        m_cmp = re.fullmatch(rf"/repos/{REPOSITORY}/compare/([0-9a-f]{{40}})\.\.\.(.+)", bare)
        if m_cmp:
            branch = m_cmp.group(2)
            status = self.compare_statuses.get(branch)
            if status is None:
                return 404, None
            return 200, {"status": status}
        return 404, None

    def post(self, query, variables):
        if "EDITS_QUERY" in query or "userContentEdits" in query:
            return 200, {
                "data": {
                    "node": {
                        "lastEditedAt": None,
                        "userContentEdits": {"nodes": [], "pageInfo": {"hasNextPage": False, "endCursor": None}},
                    }
                }
            }
        return 200, {"data": {}}


class PlanScopeGateTestCase(unittest.TestCase):
    def event_file(self, payload):
        handle = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False)
        self.addCleanup(os.unlink, handle.name)
        with handle:
            json.dump(payload, handle)
        return handle.name

    def run_gate(self, event="pull_request", diff_bytes=None, fake=None, git_runner=None,
                 argv=("check",), extra_env=None, event_payload=None):
        fake = fake or FakeGitHub()
        if diff_bytes is None:
            diff_bytes = diff_payload(("M", "tests/Parchwell.Verifier.Tests/PlannedTests.cs"))
        git_runner = git_runner or FakeGit(diff_bytes=diff_bytes)
        env = {
            "GITHUB_EVENT_NAME": event,
            "GITHUB_REPOSITORY": REPOSITORY,
            "GITHUB_SHA": MERGE_SHA,
            "GH_TOKEN": "token",
        }
        if event == "pull_request":
            payload = event_payload or {
                "pull_request": {
                    "number": PR_NUMBER,
                    "head": {"sha": HEAD_SHA},
                    "base": {"ref": "main", "sha": BASE_SHA},
                }
            }
            env["GITHUB_EVENT_PATH"] = self.event_file(payload)
        env.update(extra_env or {})
        env = {k: v for k, v in env.items() if v is not None}
        lines = []
        rc = psg.run(env, list(argv), get=fake.get, post=fake.post, out=lines.append, git_runner=git_runner)
        return rc, lines, fake

    def assertFailCode(self, rc, lines, code):
        self.assertEqual(rc, 1, lines)
        self.assertTrue(any(line.startswith(f"plan-scope-gate: FAIL {code}: ") for line in lines), lines)
        self.assertTrue(any(line.startswith(f"plan-scope-gate: rule {code}: ") for line in lines), lines)
        self.assertTrue(any(line.startswith(f"plan-scope-gate: fix {code}: ") for line in lines), lines)
        self.assertTrue(lines[-1].startswith("plan-scope-gate: rejected: findings "), lines)


class PlanScopeGateTests(PlanScopeGateTestCase):
    def test_skip_push_and_workflow_dispatch(self):
        for event in ("push", "workflow_dispatch"):
            with self.subTest(event=event):
                fake = FakeGitHub()
                lines = []
                rc = psg.run({"GITHUB_EVENT_NAME": event}, ["check"], get=fake.get, post=fake.post, out=lines.append)
                self.assertEqual(rc, 0)
                self.assertEqual(lines, [f"plan-scope-gate: skipped event={event}"])
                self.assertEqual(fake.requests, [])

    def test_usage_errors(self):
        cases = {
            "unset event": dict(extra_env={"GITHUB_EVENT_NAME": None}),
            "unsupported event": dict(extra_env={"GITHUB_EVENT_NAME": "issue_comment"}),
            "missing GH_TOKEN": dict(extra_env={"GH_TOKEN": None}),
            "missing GITHUB_EVENT_PATH": dict(event="pull_request", extra_env={"GITHUB_EVENT_PATH": None}),
            "missing subcommand": dict(argv=()),
        }
        for name, kwargs in cases.items():
            with self.subTest(name):
                event = kwargs.pop("event", "merge_group")
                argv = kwargs.pop("argv", ("check",))
                extra = kwargs.pop("extra_env", {})
                env = {
                    "GITHUB_EVENT_NAME": event,
                    "GITHUB_REPOSITORY": REPOSITORY,
                    "GITHUB_SHA": MERGE_SHA,
                    "GH_TOKEN": "token",
                    "GITHUB_EVENT_PATH": self.event_file({"pull_request": {
                        "number": PR_NUMBER,
                        "head": {"sha": HEAD_SHA},
                        "base": {"ref": "main", "sha": BASE_SHA},
                    }}),
                }
                env.update(extra)
                env = {k: v for k, v in env.items() if v is not None}
                lines = []
                rc = psg.run(env, list(argv), out=lines.append)
                self.assertEqual(rc, 2, lines)
                self.assertEqual(len(lines), 3, lines)
                self.assertTrue(lines[0].startswith("plan-scope-gate: rule usage: "), lines)
                self.assertTrue(lines[1].startswith("plan-scope-gate: fix usage: "), lines)
                self.assertTrue(lines[2].startswith("plan-scope-gate: error: "), lines)

    def test_no_admitted_paths_passes_without_api(self):
        diff = diff_payload(
            ("M", "src/Parchwell.LoadGen/A.cs"),
            ("M", "docs/operations/x.md"),
            ("M", "results/run.json"),
            ("M", "scripts/helper.py"),
            ("M", "infra/persistent/main.tf"),
            ("M", "src/Parchwell.Verifier/Parchwell.Verifier.csproj"),
            ("M", "src/Parchwell.Verifier/packages.lock.json"),
        )
        rc, lines, fake = self.run_gate(diff_bytes=diff)
        self.assertEqual(rc, 0)
        self.assertEqual(lines, ["plan-scope-gate: PASS no admitted gated paths changed"])
        self.assertEqual(fake.requests, [])

    def test_admitted_classes_and_invalid_path(self):
        cases = [
            ("A1", "src/Parchwell.LoadGen/Parchwell.LoadGen.csproj"),
            ("A1", "Parchwell.slnx"),
            ("A1", "src/Parchwell.LoadGen/packages.lock.json"),
            ("A1", "src/Parchwell.LoadGen/Packages.Linux-X64.Lock.JSON"),
            ("A2", "tests/Parchwell.Verifier.Tests/Mutation/stryker-c5-config.json"),
            ("A3", "tests/Parchwell.Verifier.Tests/PlannedTests.cs"),
            ("A4", "docs/networking/a.md"),
            ("A4", "CONTEXT.md"),
        ]
        for expected_cls, path in cases:
            with self.subTest(path=path):
                self.assertEqual(psg.classify_path(path), expected_cls)
                fake = FakeGitHub(plan_text=make_plan_text(change_paths=(path,)))
                rc, lines, _ = self.run_gate(diff_bytes=diff_payload(("M", path)), fake=fake)
                self.assertEqual(rc, 0, lines)
                self.assertTrue(lines[-1].startswith("plan-scope-gate: PASS "), lines)

        human_cases = [
            ("H1", "results/run.json"),
            ("H1", "docs/traces/trace.md"),
            ("H1", "docs/research/notes.md"),
            ("H1", "scenarios/A01/expected.yaml"),
            ("H1", "README.md"),
            ("H2", "AGENTS.md"),
            ("H2", "CLAUDE.md"),
            ("H2", "docs/blueprint.md"),
            ("H2", "skills-lock.json"),
            ("H2", "docs/agents/factory.md"),
            ("H2", "docs/engineering/dotnet.md"),
            ("H2", "docs/adr/ADR-001.md"),
            ("H2", "scripts/Foo.csproj"),
            ("H2", ".github/packages.lock.json"),
            ("H2", "src/Sub/Directory.Build.props"),
            ("H2", "Directory.Build.targets"),
            ("H2", "Directory.Packages.props"),
            ("H3", "infra/persistent/main.tf"),
            ("H3", "infra/ephemeral/identity.tf"),
            ("H3", "infra/ephemeral/network-peering.tf"),
            ("H4", "src/Parchwell.Verifier/Parchwell.Verifier.csproj"),
            ("H4", "src/Parchwell.Verifier/packages.lock.json"),
            ("H-unmatched", "docs/threat-model.md"),
            ("H-unmatched", "SECURITY.md"),
        ]
        for expected_cls, path in human_cases:
            with self.subTest(human_path=path):
                self.assertEqual(psg.classify_path(path), expected_cls)

        for bad in (diff_payload(("M", "../x")), diff_payload(("M", b"bad/\xff.cs"))):
            with self.subTest(bad=bad):
                rc, lines, _ = self.run_gate(diff_bytes=bad)
                self.assertFailCode(rc, lines, "invalid-diff-path")

    def test_merge_group_binding_errors(self):
        rc, lines, _ = self.run_gate(
            event="merge_group",
            git_runner=FakeGit(diff_bytes=diff_payload(("M", "CONTEXT.md")), parents=(BASE_SHA,)),
        )
        self.assertFailCode(rc, lines, "binding-parents")

        # GitHub API commit returns 1 parent or mismatched parent SHA while local git has 2.
        rc_api1, lines_api1, _ = self.run_gate(
            event="merge_group",
            fake=FakeGitHub(merge_parents=(BASE_SHA,)),
        )
        self.assertFailCode(rc_api1, lines_api1, "binding-parents")

        rc_mismatch, lines_mismatch, _ = self.run_gate(
            event="merge_group",
            fake=FakeGitHub(merge_parents=(OTHER_SHA, HEAD_SHA)),
        )
        self.assertFailCode(rc_mismatch, lines_mismatch, "binding-parents")

        bad_pull_sets = [
            [],
            [{"number": 7, "state": "closed", "head": {"sha": HEAD_SHA}, "base": {"ref": "main"}}],
            [{"number": 7, "state": "open", "head": {"sha": HEAD_SHA}, "base": {"ref": "develop"}}],
            [
                {"number": 7, "state": "open", "head": {"sha": HEAD_SHA}, "base": {"ref": "main"}},
                {"number": 8, "state": "open", "head": {"sha": HEAD_SHA}, "base": {"ref": "main"}},
            ],
        ]
        for idx, pulls in enumerate(bad_pull_sets):
            with self.subTest(case=idx):
                fake = FakeGitHub(head_pulls=pulls)
                rc, lines, _ = self.run_gate(event="merge_group", fake=fake)
                self.assertFailCode(rc, lines, "binding-pull-request")

    def test_git_error_exits_two(self):
        def failing_git(args):
            if "-c" in args and "diff" in args:
                return 128, b"", b"fatal: bad object"
            if args[0] == "rev-parse":
                return 0, (HEAD_SHA + "\n").encode("ascii"), b""
            if args[0] == "merge-base":
                return 0, (BASE_SHA + "\n").encode("ascii"), b""
            return 1, b"", b"unexpected"

        rc, lines, _ = self.run_gate(git_runner=failing_git)
        self.assertEqual(rc, 2, lines)
        self.assertTrue(lines[0].startswith("plan-scope-gate: rule error: "), lines)
        self.assertTrue(lines[1].startswith("plan-scope-gate: fix error: "), lines)
        self.assertTrue(lines[2].startswith("plan-scope-gate: error: git diff failed"), lines)

    def test_plan_link_parsing_rejections(self):
        bad_bodies = {
            "missing line": "no link here\n",
            "two lines": make_pr_body() + make_pr_body(),
            "two blob links": (
                f"**Approved plan/specification:** "
                f"https://github.com/{REPOSITORY}/blob/{PLAN_SHA}/{PLAN_PATH} "
                f"https://github.com/{REPOSITORY}/blob/{OTHER_SHA}/items/{ISSUE}/plan-other.md "
                f"https://github.com/{REPOSITORY}/issues/{ISSUE}#issuecomment-{PLAN_COMMENT_ID}\n"
            ),
            "blob without comment": (
                f"**Approved plan/specification:** "
                f"https://github.com/{REPOSITORY}/blob/{PLAN_SHA}/{PLAN_PATH}\n"
            ),
            "comment on wrong issue": (
                f"**Approved plan/specification:** "
                f"https://github.com/{REPOSITORY}/blob/{PLAN_SHA}/{PLAN_PATH} "
                f"https://github.com/{REPOSITORY}/issues/9999#issuecomment-{PLAN_COMMENT_ID}\n"
            ),
            "nonexistent comment": (
                f"**Approved plan/specification:** "
                f"https://github.com/{REPOSITORY}/blob/{PLAN_SHA}/{PLAN_PATH} "
                f"https://github.com/{REPOSITORY}/issues/{ISSUE}#issuecomment-99999\n"
            ),
            "two linked plan comments": (
                f"**Approved plan/specification:** "
                f"https://github.com/{REPOSITORY}/blob/{PLAN_SHA}/{PLAN_PATH} "
                f"https://github.com/{REPOSITORY}/issues/{ISSUE}#issuecomment-{PLAN_COMMENT_ID} "
                f"https://github.com/{REPOSITORY}/issues/{ISSUE}#issuecomment-5099\n"
            ),
        }
        for name, body in bad_bodies.items():
            with self.subTest(name):
                extra_comments = [make_plan_comment(), make_approval_comment()]
                if name == "two linked plan comments":
                    extra_comments.insert(1, make_plan_comment(comment_id=5099, created_at="2026-12-30T10:01:00Z"))
                rc, lines, _ = self.run_gate(fake=FakeGitHub(pr_body=body, issue_comments=extra_comments))
                self.assertFailCode(rc, lines, "plan-link-missing")

    def test_issue_authorization_and_child_parents(self):
        rc, lines, _ = self.run_gate(fake=FakeGitHub())
        self.assertEqual(rc, 0, lines)

        cases = {
            "labeled by bot": FakeGitHub(
                issue_events=[{"event": "labeled", "label": {"name": "ready-for-agent"}, "actor": dict(BOT)}]
            ),
            "unlabeled by hari": FakeGitHub(issue_events=[
                {"event": "labeled", "label": {"name": "ready-for-agent"}, "actor": dict(HARI)},
                {"event": "unlabeled", "label": {"name": "ready-for-agent"}, "actor": dict(HARI)},
            ]),
            "label absent": FakeGitHub(issue_labels=()),
            "pr as issue": FakeGitHub(is_pr_issue=True),
            "empty parent items": FakeGitHub(issue_body="Parent items:\n"),
            "child one parent unauthorized": FakeGitHub(
                issue_body=f"Parent items: #{PARENT_A}, #{PARENT_B}\n",
                extra_issues={
                    PARENT_A: {
                        "labels": ["ready-for-agent"],
                        "events": [{"event": "labeled", "label": {"name": "ready-for-agent"}, "actor": dict(HARI)}],
                    },
                    PARENT_B: {"labels": [], "events": []},
                },
            ),
        }
        for name, fake in cases.items():
            with self.subTest(name):
                rc, lines, _ = self.run_gate(fake=fake)
                self.assertFailCode(rc, lines, "issue-not-authorized")

        both_ok = FakeGitHub(
            issue_body=f"Parent items: #{PARENT_A}, #{PARENT_B}\n",
            extra_issues={
                PARENT_A: {
                    "labels": ["ready-for-agent"],
                    "events": [{"event": "labeled", "label": {"name": "ready-for-agent"}, "actor": dict(HARI)}],
                },
                PARENT_B: {
                    "labels": ["ready-for-agent"],
                    "events": [{"event": "labeled", "label": {"name": "ready-for-agent"}, "actor": dict(HARI)}],
                },
            },
        )
        rc, lines, _ = self.run_gate(fake=both_ok)
        self.assertEqual(rc, 0, lines)

        # Boundary tests for MAX_PARENTS = 20: 20 passes, 21 fails.
        auth_event = [{"event": "labeled", "label": {"name": "ready-for-agent"}, "actor": dict(HARI)}]
        parents_20 = {num: {"labels": ["ready-for-agent"], "events": auth_event} for num in range(2001, 2021)}
        rc_20, lines_20, _ = self.run_gate(fake=FakeGitHub(
            issue_body="Parent items: " + ", ".join(f"#{n}" for n in range(2001, 2021)) + "\n",
            extra_issues=parents_20,
        ))
        self.assertEqual(rc_20, 0, lines_20)

        parents_21 = dict(parents_20)
        parents_21[2021] = {"labels": ["ready-for-agent"], "events": auth_event}
        rc_21, lines_21, _ = self.run_gate(fake=FakeGitHub(
            issue_body="Parent items: " + ", ".join(f"#{n}" for n in range(2001, 2022)) + "\n",
            extra_issues=parents_21,
        ))
        self.assertFailCode(rc_21, lines_21, "issue-not-authorized")

    def test_child_issue_parent_link_authentication(self):
        auth_event = [{"event": "labeled", "label": {"name": "ready-for-agent"}, "actor": dict(HARI)}]

        def auth_parent(comments=()):
            return {"labels": ["ready-for-agent"], "events": auth_event, "comments": list(comments)}

        def make_parent_comment(body, user=None, comment_id=9001, association="MEMBER"):
            return {
                "id": comment_id,
                "author_association": association,
                "user": dict(HARI if user is None else user),
                "created_at": "2026-12-30T09:00:00Z",
                "updated_at": "2026-12-30T09:00:00Z",
                "body": body,
            }

        # Unlabeled child naming unrelated authorized parent fails closed with pointers.
        unlabeled = FakeGitHub(
            issue_body=f"Parent items: #{PARENT_A}\n",
            issue_labels=(),
            issue_events=[],
            extra_issues={PARENT_A: auth_parent()},
        )
        rc, lines, _ = self.run_gate(fake=unlabeled)
        self.assertFailCode(rc, lines, "issue-not-authorized")
        self.assertTrue(any(line.startswith("plan-scope-gate: rule issue-not-authorized:") for line in lines), lines)
        self.assertTrue(any(line.startswith("plan-scope-gate: fix issue-not-authorized:") for line in lines), lines)
        self.assertEqual(lines[-1], "plan-scope-gate: rejected: findings 1")

        # Bot-labeled child or Hari-unlabeled child naming unrelated authorized parent fails closed.
        child_auth_rejections = {
            "bot-labeled child": FakeGitHub(
                issue_body=f"Parent items: #{PARENT_A}\n",
                issue_labels=("ready-for-agent",),
                issue_events=[{"event": "labeled", "label": {"name": "ready-for-agent"}, "actor": dict(BOT)}],
                extra_issues={PARENT_A: auth_parent()},
            ),
            "hari-unlabeled child": FakeGitHub(
                issue_body=f"Parent items: #{PARENT_A}\n",
                issue_labels=("ready-for-agent",),
                issue_events=[
                    {"event": "labeled", "label": {"name": "ready-for-agent"}, "actor": dict(HARI)},
                    {"event": "unlabeled", "label": {"name": "ready-for-agent"}, "actor": dict(HARI)},
                ],
                extra_issues={PARENT_A: auth_parent()},
            ),
        }
        for name, fake in child_auth_rejections.items():
            with self.subTest(name):
                rc, lines, _ = self.run_gate(fake=fake)
                self.assertFailCode(rc, lines, "issue-not-authorized")

        # Unlabeled child with qualifying Hari-authored Authorized child: line on authorized parent passes.
        valid_links = {
            "shorthand link": f"Authorized child: #{ISSUE}",
            "full issue url": f"Authorized child: https://github.com/{REPOSITORY}/issues/{ISSUE}",
            "full issue url with fragment": (
                f"Authorized child: https://github.com/{REPOSITORY}/issues/{ISSUE}#issuecomment-99"
            ),
            "multiple children on line": f"Authorized child: #1099, #{ISSUE}",
        }
        for name, body in valid_links.items():
            with self.subTest(name):
                fake = FakeGitHub(
                    issue_body=f"Parent items: #{PARENT_A}\n",
                    issue_labels=(),
                    issue_events=[],
                    extra_issues={PARENT_A: auth_parent([make_parent_comment(body)])},
                )
                rc, lines, _ = self.run_gate(fake=fake)
                self.assertEqual(rc, 0, lines)
                self.assertTrue(lines[-1].startswith("plan-scope-gate: PASS "), lines)

        # Two authorized parents, link on second parent passes.
        second_parent_links = FakeGitHub(
            issue_body=f"Parent items: #{PARENT_A}, #{PARENT_B}\n",
            issue_labels=(),
            issue_events=[],
            extra_issues={
                PARENT_A: auth_parent([]),
                PARENT_B: auth_parent([make_parent_comment(f"Authorized child: #{ISSUE}")]),
            },
        )
        rc, lines, _ = self.run_gate(fake=second_parent_links)
        self.assertEqual(rc, 0, lines)
        self.assertTrue(lines[-1].startswith("plan-scope-gate: PASS "), lines)

        # Two parents where first links child and second is unauthorized fails closed.
        second_unauth = FakeGitHub(
            issue_body=f"Parent items: #{PARENT_A}, #{PARENT_B}\n",
            issue_labels=(),
            issue_events=[],
            extra_issues={
                PARENT_A: auth_parent([make_parent_comment(f"Authorized child: #{ISSUE}")]),
                PARENT_B: {"labels": [], "events": []},
            },
        )
        rc, lines, _ = self.run_gate(fake=second_unauth)
        self.assertFailCode(rc, lines, "issue-not-authorized")

        # Hari-labeled child with one unauthorized parent fails closed.
        child_ok_parent_bad = FakeGitHub(
            issue_body=f"Parent items: #{PARENT_A}\n",
            extra_issues={PARENT_A: {"labels": [], "events": []}},
        )
        rc, lines, _ = self.run_gate(fake=child_ok_parent_bad)
        self.assertFailCode(rc, lines, "issue-not-authorized")

        # Hari-labeled child with authorized parent passes and skips parent comment fetch.
        child_ok_parent_ok = FakeGitHub(
            issue_body=f"Parent items: #{PARENT_A}\n",
            extra_issues={PARENT_A: {"labels": ["ready-for-agent"], "events": auth_event}},
        )
        rc, lines, _ = self.run_gate(fake=child_ok_parent_ok)
        self.assertEqual(rc, 0, lines)
        parent_comment_calls = [
            req for req in child_ok_parent_ok.requests
            if req.startswith(f"/repos/{REPOSITORY}/issues/{PARENT_A}/comments")
        ]
        self.assertEqual(parent_comment_calls, [], child_ok_parent_ok.requests)

        # Non-Hari or spoofed parent comment authors fail closed.
        bad_authors = {
            "bot": (BOT, "MEMBER"),
            "collaborator": ({"login": "collaborator", "id": 888888, "type": "User"}, "COLLABORATOR"),
            "spoofed login": ({"login": "haripraghash", "id": 999999, "type": "User"}, "NONE"),
            "hari id as bot": ({"login": "haripraghash", "id": 32069184, "type": "Bot"}, "MEMBER"),
        }
        for name, (user, association) in bad_authors.items():
            with self.subTest(f"author:{name}"):
                fake = FakeGitHub(
                    issue_body=f"Parent items: #{PARENT_A}\n",
                    issue_labels=(),
                    issue_events=[],
                    extra_issues={
                        PARENT_A: auth_parent([make_parent_comment(f"Authorized child: #{ISSUE}", user=user, association=association)])
                    },
                )
                rc, lines, _ = self.run_gate(fake=fake)
                self.assertFailCode(rc, lines, "issue-not-authorized")

        # Non-matching, unprefixed, quoted, or commented link forms in Hari comment fail closed.
        bad_links = {
            "unprefixed mention": f"Created child #{ISSUE}.",
            "explicit denial": f"Do not authorize #{ISSUE}.",
            "markdown blockquote": f"> Authorized child: #{ISSUE}",
            "indented blockquote": f"  > Authorized child: #{ISSUE}",
            "html comment single line": f"<!-- Authorized child: #{ISSUE} -->",
            "html comment multiline": f"<!--\nAuthorized child: #{ISSUE}\n-->",
            "html comment unclosed": f"<!--\nAuthorized child: #{ISSUE}",
            "quoted multiline html comment": f"> <!--\n> --> Authorized child: #{ISSUE}",
            "html comment hiding link": f"Authorized child: <!-- #{ISSUE} -->",
            "html comment before blockquote": f"<!-- note --> > Authorized child: #{ISSUE}",
            "prefix collision": f"Authorized child: #{ISSUE}0",
            "comment id fragment": f"Authorized child: https://github.com/{REPOSITORY}/issues/{PARENT_A}#issuecomment-{ISSUE}",
            "other repo url": f"Authorized child: https://github.com/other/repo/issues/{ISSUE}",
            "other repo shorthand": f"Authorized child: other/repo#{ISSUE}",
            "pull request url": f"Authorized child: https://github.com/{REPOSITORY}/pull/{ISSUE}",
            "fenced code block": f"```\nAuthorized child: #{ISSUE}\n```",
        }
        for name, body in bad_links.items():
            with self.subTest(f"link:{name}"):
                fake = FakeGitHub(
                    issue_body=f"Parent items: #{PARENT_A}\n",
                    issue_labels=(),
                    issue_events=[],
                    extra_issues={PARENT_A: auth_parent([make_parent_comment(body)])},
                )
                rc, lines, _ = self.run_gate(fake=fake)
                self.assertFailCode(rc, lines, "issue-not-authorized")

        # Parent comments API HTTP 500 error fails closed with api-error.
        err_fake = FakeGitHub(
            issue_body=f"Parent items: #{PARENT_A}\n",
            issue_labels=(),
            issue_events=[],
            extra_issues={PARENT_A: auth_parent()},
            override=lambda path: (500, None) if f"/issues/{PARENT_A}/comments" in path else None,
        )
        rc, lines, _ = self.run_gate(fake=err_fake)
        self.assertFailCode(rc, lines, "api-error")

        # Parent comments 50-page cap exhaustion fails closed with api-error after 50 requests.
        filler = [make_parent_comment("Unrelated note", comment_id=10000 + idx) for idx in range(100)]
        cap_fake = FakeGitHub(
            issue_body=f"Parent items: #{PARENT_A}\n",
            issue_labels=(),
            issue_events=[],
            extra_issues={PARENT_A: auth_parent()},
            override=lambda path: (200, filler) if f"/issues/{PARENT_A}/comments" in path else None,
        )
        rc, lines, _ = self.run_gate(fake=cap_fake)
        self.assertFailCode(rc, lines, "api-error")
        cap_calls = [
            req for req in cap_fake.requests
            if req.startswith(f"/repos/{REPOSITORY}/issues/{PARENT_A}/comments")
        ]
        self.assertEqual(len(cap_calls), 50)

    def test_plan_not_current_rejections(self):
        untrusted = FakeGitHub(issue_comments=[make_plan_comment(association="NONE"), make_approval_comment()])
        rc, lines, _ = self.run_gate(fake=untrusted)
        self.assertFailCode(rc, lines, "plan-not-current")

        codex = FakeGitHub(issue_comments=[make_plan_comment(user=CODEX), make_approval_comment()])
        rc, lines, _ = self.run_gate(fake=codex)
        self.assertFailCode(rc, lines, "plan-not-current")

        missing_heading = FakeGitHub(issue_comments=[
            make_plan_comment(heading="## Notes without plan heading"),
            make_approval_comment(),
        ])
        rc, lines, _ = self.run_gate(fake=missing_heading)
        self.assertFailCode(rc, lines, "plan-not-current")

        wrong_sha = FakeGitHub(issue_comments=[make_plan_comment(plan_sha=OTHER_SHA), make_approval_comment()])
        rc, lines, _ = self.run_gate(fake=wrong_sha)
        self.assertFailCode(rc, lines, "plan-not-current")

        dual_blob = make_plan_comment()
        dual_blob["body"] += f"- Old: https://github.com/{REPOSITORY}/blob/{OLD_PLAN_SHA}/{PLAN_PATH}\n"
        rc, lines, _ = self.run_gate(fake=FakeGitHub(issue_comments=[dual_blob, make_approval_comment()]))
        self.assertFailCode(rc, lines, "plan-not-current")

        superseded = FakeGitHub(issue_comments=[
            make_plan_comment(comment_id=PLAN_COMMENT_ID, created_at="2026-12-30T10:00:00Z"),
            make_plan_comment(comment_id=5099, created_at="2026-12-30T10:20:00Z"),
            make_approval_comment(),
        ])
        rc, lines, _ = self.run_gate(fake=superseded)
        self.assertFailCode(rc, lines, "plan-not-current")

        # Sentence-ending period directly after plan_path still triggers supersession (P2 fix).
        superseded_dot = make_plan_comment(comment_id=5099, created_at="2026-12-30T10:20:00Z")
        superseded_dot["body"] = f"## gated-test contract-grade plan\n\nSuperseding {PLAN_PATH}.\n"
        rc, lines, _ = self.run_gate(fake=FakeGitHub(issue_comments=[
            make_plan_comment(comment_id=PLAN_COMMENT_ID, created_at="2026-12-30T10:00:00Z"),
            superseded_dot,
            make_approval_comment(),
        ]))
        self.assertFailCode(rc, lines, "plan-not-current")

        # Non-superseding extension (.md.bak) must NOT trigger supersession.
        unrelated_ext = make_plan_comment(comment_id=5099, created_at="2026-12-30T10:20:00Z")
        unrelated_ext["body"] = f"## gated-test contract-grade plan\n\nBackup {PLAN_PATH}.bak\n"
        rc, lines, _ = self.run_gate(fake=FakeGitHub(issue_comments=[
            make_plan_comment(comment_id=PLAN_COMMENT_ID, created_at="2026-12-30T10:00:00Z"),
            unrelated_ext,
            make_approval_comment(),
        ]))
        self.assertEqual(rc, 0, lines)

        missing_file = FakeGitHub(plan_file_status=404)
        rc, lines, _ = self.run_gate(fake=missing_file)
        self.assertFailCode(rc, lines, "plan-not-current")

        def missing_commit(path):
            if path.split("?")[0] == f"/repos/{REPOSITORY}/commits/{PLAN_SHA}":
                return 404, None
            return None
        rc, lines, _ = self.run_gate(fake=FakeGitHub(override=missing_commit))
        self.assertFailCode(rc, lines, "plan-not-current")

    def test_reading_list_validation(self):
        cases = {
            "zero blocks": "# Plan\n\n## Open questions for Hari\n\nNone\n",
            "two blocks": make_plan_text(
                extra_block=f"```reading-list\nbase {BASE_SHA}\nchange CONTEXT.md\n```\n\n"
            ),
            "invalid base": make_plan_text(base="not-a-sha"),
            "zero changes": make_plan_text(change_paths=()),
            "escape path": make_plan_text(change_paths=("../escape.cs",)),
        }
        for name, text in cases.items():
            with self.subTest(name):
                rc, lines, _ = self.run_gate(fake=FakeGitHub(plan_text=text))
                self.assertFailCode(rc, lines, "plan-reading-list-invalid")

    def test_qualified_routes(self):
        path = "docs/networking/x.md"

        def verify(check, branches, expected=None, *, control=False, questions="None",
                   reserved=False, later=None):
            comments = [make_plan_comment(), check]
            if later:
                comments.append(later)
            if control:
                comments.append(make_control_action_comment())
            fake = FakeGitHub(
                issue_comments=comments, compare_statuses=branches,
                plan_text=make_plan_text(
                    change_paths=(path, "scripts/x.py") if reserved else (path,),
                    open_questions=questions,
                ),
            )
            rc, lines, _ = self.run_gate(fake=fake, diff_bytes=diff_payload(("A", path)))
            if expected is None:
                self.assertFailCode(rc, lines, "plan-not-approved")
            else:
                self.assertEqual(rc, 0, lines)
                self.assertIn("PASS pr=", lines[-1])
                self.assertTrue(lines[-1].endswith(f"approval={expected} files=1"), lines)

        claude = {"claude/1133-plan": "identical"}
        verify(make_check_comment(standing=True), claude, "standing")
        verify(make_check_comment(), claude, "control-session", control=True)
        routes = {"codex": "codex-exec-v1", "antigravity": "antigravity-research-v1"}
        for tool, version in routes.items():
            branch = f"{tool}/1133-plan"
            match = {branch: "identical"}
            marker = f"Isolation: {version}"
            other = next(t for t in routes if t != tool)
            for standing in (True, False):
                prompt = f"{ISSUE} standing approval" if standing else f"{ISSUE} {PLAN_PATH} {PLAN_SHA}"

                def report(declaration, **kwargs):
                    return make_check_comment(extra=f"> {prompt}\n\n{declaration}", **kwargs)

                with self.subTest(tool=tool, standing=standing):
                    check = report(marker)
                    route = "standing" if standing else "control-session"
                    for status in ("identical", "ahead"):
                        verify(check, {branch: status}, route, control=not standing)
                    if not standing:
                        verify(check, match)
                    for wrong in ({}, claude, {f"{other}/1133-plan": "identical"},
                                  {branch: "behind", **claude}):
                        verify(check, wrong, control=not standing)
                    for invalid in ("", f"> {marker}", f"~~~\n{marker}\n~~~",
                                    f"```text\n{marker}\n```", f"<!--\n{marker}\n-->",
                                    f"{marker}\n{marker}", f"{marker}\nIsolation: {routes[other]}",
                                    f"{marker}-unknown", f" {marker}", marker.lower(),
                                    marker.replace(": ", ":"), f"{marker}\nIsolation:"):
                        with self.subTest(invalid=invalid):
                            verify(report(invalid), match, control=not standing)
                            if invalid.startswith(marker):
                                verify(report(invalid), claude, control=not standing)
                    verify(report(marker, plan_sha=OTHER_SHA), match, control=not standing)
                    verify(check, match, questions="Which?", control=not standing)
                    verify(check, match, reserved=True, control=not standing)
                    verify(check, match, control=not standing, later=report(
                        marker, comment_id=5099, created_at="2026-12-30T10:06:00Z",
                        blocking_line="Blocking findings:\n- Missing test for R1.",
                    ))

    def test_approval_routes_hari_control_standing(self):
        # (a) Hari ## Approval on non-qualified branch passes with approval=hari.
        rc, lines, _ = self.run_gate(fake=FakeGitHub(compare_statuses={}))
        self.assertEqual(rc, 0, lines)
        self.assertIn("approval=hari", lines[-1])

        # (b) Thumbs-up confirmation checks.
        thumbs_approval = make_approval_comment(thumbs_required=True, updated_at="2026-12-30T10:15:00Z")
        rc, lines, _ = self.run_gate(fake=FakeGitHub(issue_comments=[make_plan_comment(), thumbs_approval]))
        self.assertFailCode(rc, lines, "plan-not-approved")

        stale_react = {APPROVAL_COMMENT_ID: [{
            "content": "+1", "user": dict(HARI), "created_at": "2026-12-30T10:14:59Z"
        }]}
        rc, lines, _ = self.run_gate(fake=FakeGitHub(
            issue_comments=[make_plan_comment(), thumbs_approval], reactions=stale_react
        ))
        self.assertFailCode(rc, lines, "plan-not-approved")

        bad_reacts = {
            "non-hari +1": [{
                "content": "+1", "user": dict(BOT), "created_at": "2026-12-30T10:15:00Z"
            }],
            "hari id wrong type": [{
                "content": "+1",
                "user": {"login": "haripraghash", "id": 32069184, "type": "Bot"},
                "created_at": "2026-12-30T10:15:00Z",
            }],
            "hari heart": [{
                "content": "heart", "user": dict(HARI), "created_at": "2026-12-30T10:15:00Z"
            }],
        }
        for name, react_list in bad_reacts.items():
            with self.subTest(reaction=name):
                rc, lines, _ = self.run_gate(fake=FakeGitHub(
                    issue_comments=[make_plan_comment(), thumbs_approval],
                    reactions={APPROVAL_COMMENT_ID: react_list},
                ))
                self.assertFailCode(rc, lines, "plan-not-approved")

        # Codex security finding 5103761121: bot-authored ## Approval requires Hari's +1 reaction
        # even when the Confirmation line is omitted; spoofed login is rejected.
        bot_no_confirm = make_approval_comment(user=BOT, thumbs_required=False, updated_at="2026-12-30T10:15:00Z")
        rc, lines, _ = self.run_gate(fake=FakeGitHub(issue_comments=[make_plan_comment(), bot_no_confirm]))
        self.assertFailCode(rc, lines, "plan-not-approved")

        rc, lines, _ = self.run_gate(fake=FakeGitHub(
            issue_comments=[make_plan_comment(), bot_no_confirm],
            reactions={APPROVAL_COMMENT_ID: [{
                "content": "+1", "user": dict(HARI), "created_at": "2026-12-30T10:15:00Z"
            }]},
        ))
        self.assertEqual(rc, 0, lines)
        self.assertIn("approval=hari", lines[-1])

        spoofed_hari = make_approval_comment(
            user={"login": "haripraghash", "id": 999999, "type": "User"},
            thumbs_required=False,
        )
        rc, lines, _ = self.run_gate(fake=FakeGitHub(issue_comments=[make_plan_comment(), spoofed_hari]))
        self.assertFailCode(rc, lines, "plan-not-approved")

        hari_wrong_type = make_approval_comment(
            user={"login": "haripraghash", "id": 32069184, "type": "Bot"},
            thumbs_required=False,
        )
        rc, lines, _ = self.run_gate(fake=FakeGitHub(issue_comments=[make_plan_comment(), hari_wrong_type]))
        self.assertFailCode(rc, lines, "plan-not-approved")

        bot_wrong_type = make_approval_comment(user={"login": "haripraghash-bot", "id": 303996504, "type": "Bot"})
        rc, lines, _ = self.run_gate(fake=FakeGitHub(
            issue_comments=[make_plan_comment(), bot_wrong_type],
            reactions={APPROVAL_COMMENT_ID: [{
                "content": "+1", "user": dict(HARI), "created_at": "2026-12-30T10:15:00Z"
            }]},
        ))
        self.assertFailCode(rc, lines, "plan-not-approved")

        valid_react = {APPROVAL_COMMENT_ID: [{
            "content": "+1", "user": dict(HARI), "created_at": "2026-12-30T10:15:00Z"
        }]}
        rc, lines, _ = self.run_gate(fake=FakeGitHub(
            issue_comments=[make_plan_comment(), thumbs_approval], reactions=valid_react
        ))
        self.assertEqual(rc, 0, lines)
        self.assertIn("approval=hari", lines[-1])

        # (c) Control-session approval (including amending an earlier control-session revision, and Open questions "None.").
        ctrl_fake = FakeGitHub(
            plan_text=make_plan_text(open_questions="None."),
            issue_comments=[
                make_plan_comment(),
                make_check_comment(),
                make_control_action_comment(),
            ],
        )
        rc, lines, _ = self.run_gate(fake=ctrl_fake)
        self.assertEqual(rc, 0, lines)
        self.assertIn("approval=control-session", lines[-1])

        ctrl_amend = FakeGitHub(issue_comments=[
            make_plan_comment(),
            make_check_comment(comment_id=5010, plan_sha=OLD_PLAN_SHA, created_at="2026-12-30T09:50:00Z"),
            make_control_action_comment(comment_id=5011, check_comment_id=5010, plan_sha=OLD_PLAN_SHA,
                                        created_at="2026-12-30T09:55:00Z"),
            make_check_comment(comment_id=CHECK_COMMENT_ID, plan_sha=PLAN_SHA, created_at="2026-12-30T10:05:00Z"),
            make_control_action_comment(comment_id=CONTROL_COMMENT_ID, check_comment_id=CHECK_COMMENT_ID,
                                        plan_sha=PLAN_SHA, created_at="2026-12-30T10:10:00Z"),
        ])
        rc, lines, _ = self.run_gate(fake=ctrl_amend)
        self.assertEqual(rc, 0, lines)
        self.assertIn("approval=control-session", lines[-1])

        bad_ctrl_cases = {
            "other control marker": FakeGitHub(issue_comments=[
                make_plan_comment(),
                make_check_comment(),
                make_control_action_comment(
                    extra_line="Engineering choice: decided by the control session\n"
                ),
            ]),
            "check cap marker": FakeGitHub(issue_comments=[
                make_plan_comment(),
                make_check_comment(),
                make_control_action_comment(
                    extra_line="Check cap extension: decided by the control session\n"
                ),
            ]),
            "wrong check id linked": FakeGitHub(issue_comments=[
                make_plan_comment(),
                make_check_comment(comment_id=5010, plan_sha=OLD_PLAN_SHA, created_at="2026-12-30T09:50:00Z"),
                make_check_comment(comment_id=CHECK_COMMENT_ID, plan_sha=PLAN_SHA, created_at="2026-12-30T10:05:00Z"),
                make_control_action_comment(check_comment_id=5010),
            ]),
            "H1 in control reading list": FakeGitHub(
                plan_text=make_plan_text(change_paths=(
                    "tests/Parchwell.Verifier.Tests/PlannedTests.cs",
                    "results/out.json",
                )),
                issue_comments=[make_plan_comment(), make_check_comment(), make_control_action_comment()],
            ),
            "H2 in control reading list": FakeGitHub(
                plan_text=make_plan_text(change_paths=(
                    "tests/Parchwell.Verifier.Tests/PlannedTests.cs",
                    "scripts/tool.py",
                )),
                issue_comments=[make_plan_comment(), make_check_comment(), make_control_action_comment()],
            ),
            "H3 in control reading list": FakeGitHub(
                plan_text=make_plan_text(change_paths=(
                    "tests/Parchwell.Verifier.Tests/PlannedTests.cs",
                    "infra/persistent/main.tf",
                )),
                issue_comments=[make_plan_comment(), make_check_comment(), make_control_action_comment()],
            ),
        }
        for name, fake in bad_ctrl_cases.items():
            with self.subTest(ctrl=name):
                rc, lines, _ = self.run_gate(fake=fake)
                self.assertFailCode(rc, lines, "plan-not-approved")

        # (d) Standing approval (including after an earlier failing check).
        standing_fake = FakeGitHub(issue_comments=[
            make_plan_comment(),
            make_check_comment(comment_id=5010, plan_sha=OLD_PLAN_SHA, blocking_line="Blocking findings:",
                               standing=True, created_at="2026-12-30T09:50:00Z"),
            make_check_comment(comment_id=CHECK_COMMENT_ID, plan_sha=PLAN_SHA, standing=True,
                               created_at="2026-12-30T10:05:00Z"),
        ])
        rc, lines, _ = self.run_gate(fake=standing_fake)
        self.assertEqual(rc, 0, lines)
        self.assertIn("approval=standing", lines[-1])

        # (e) Regular plan-pr passing check without standing approval and without control action fails.
        regular_check = FakeGitHub(issue_comments=[make_plan_comment(), make_check_comment(standing=False)])
        rc, lines, _ = self.run_gate(fake=regular_check)
        self.assertFailCode(rc, lines, "plan-not-approved")

        # (f) Standing amendment or Control amendment after Hari/standing/control-action fails.
        standing_after_check = FakeGitHub(issue_comments=[
            make_plan_comment(),
            make_check_comment(comment_id=5010, plan_sha=OLD_PLAN_SHA, standing=True,
                               created_at="2026-12-30T09:50:00Z"),
            make_check_comment(comment_id=CHECK_COMMENT_ID, plan_sha=PLAN_SHA, standing=True,
                               created_at="2026-12-30T10:05:00Z"),
        ])
        rc, lines, _ = self.run_gate(fake=standing_after_check)
        self.assertFailCode(rc, lines, "plan-not-approved")

        standing_after_control = FakeGitHub(issue_comments=[
            make_plan_comment(),
            make_control_action_comment(comment_id=5011, check_comment_id=5010, plan_sha=OLD_PLAN_SHA,
                                        created_at="2026-12-30T09:55:00Z"),
            make_check_comment(comment_id=CHECK_COMMENT_ID, plan_sha=PLAN_SHA, standing=True,
                               created_at="2026-12-30T10:05:00Z"),
        ])
        rc, lines, _ = self.run_gate(fake=standing_after_control)
        self.assertFailCode(rc, lines, "plan-not-approved")

        ctrl_after_hari = FakeGitHub(issue_comments=[
            make_plan_comment(),
            make_approval_comment(comment_id=5012, plan_sha=OLD_PLAN_SHA, created_at="2026-12-30T09:40:00Z"),
            make_check_comment(comment_id=CHECK_COMMENT_ID, plan_sha=PLAN_SHA),
            make_control_action_comment(),
        ])
        rc, lines, _ = self.run_gate(fake=ctrl_after_hari)
        self.assertFailCode(rc, lines, "plan-not-approved")

        ctrl_after_standing = FakeGitHub(issue_comments=[
            make_plan_comment(),
            make_check_comment(comment_id=5010, plan_sha=OLD_PLAN_SHA, standing=True,
                               created_at="2026-12-30T09:50:00Z"),
            make_check_comment(comment_id=CHECK_COMMENT_ID, plan_sha=PLAN_SHA),
            make_control_action_comment(),
        ])
        rc, lines, _ = self.run_gate(fake=ctrl_after_standing)
        self.assertFailCode(rc, lines, "plan-not-approved")

        # (g) Standing/Control on non-qualified branch fails.
        non_qual = FakeGitHub(
            issue_comments=[make_plan_comment(), make_check_comment(standing=True)],
            compare_statuses={"antigravity/1133-plan": "identical"},
        )
        rc, lines, _ = self.run_gate(fake=non_qual)
        self.assertFailCode(rc, lines, "plan-not-approved")

        # (h) Reserved path / H-unmatched / scenarios / verdict label / open questions / failing newest check.
        bad_standing = {
            "open questions": FakeGitHub(
                plan_text=make_plan_text(open_questions="1. Which option?"),
                issue_comments=[make_plan_comment(), make_check_comment(standing=True)],
            ),
            "H4 in reading list": FakeGitHub(
                plan_text=make_plan_text(change_paths=(
                    "tests/Parchwell.Verifier.Tests/PlannedTests.cs",
                    "src/Parchwell.Verifier/Core.cs",
                )),
                issue_comments=[make_plan_comment(), make_check_comment(standing=True)],
            ),
            "H-unmatched docs/threat-model.md": FakeGitHub(
                plan_text=make_plan_text(change_paths=(
                    "tests/Parchwell.Verifier.Tests/PlannedTests.cs",
                    "docs/threat-model.md",
                )),
                issue_comments=[make_plan_comment(), make_check_comment(standing=True)],
            ),
            "H-unmatched SECURITY.md": FakeGitHub(
                plan_text=make_plan_text(change_paths=(
                    "tests/Parchwell.Verifier.Tests/PlannedTests.cs",
                    "SECURITY.md",
                )),
                issue_comments=[make_plan_comment(), make_check_comment(standing=True)],
            ),
            "scenarios path": FakeGitHub(
                plan_text=make_plan_text(change_paths=(
                    "tests/Parchwell.Verifier.Tests/PlannedTests.cs",
                    "scenarios/A01/scenario.yaml",
                )),
                issue_comments=[make_plan_comment(), make_check_comment(standing=True)],
            ),
            "verdict label": FakeGitHub(
                pr_labels=("verdict",),
                issue_comments=[make_plan_comment(), make_check_comment(standing=True)],
            ),
            "failing newest check": FakeGitHub(
                issue_comments=[make_plan_comment(), make_check_comment(
                    blocking_line="Blocking findings:", standing=True
                )],
            ),
            "fenced blocking findings none": FakeGitHub(
                issue_comments=[make_plan_comment(), make_check_comment(
                    blocking_line="```text\nBlocking findings: none\n```", standing=True
                )],
            ),
            "stale passing check": FakeGitHub(
                issue_comments=[make_plan_comment(), make_check_comment(
                    plan_sha=OLD_PLAN_SHA, standing=True
                )],
            ),
            # Codex security finding 5103835617: collaborator or spoofed-login checks cannot authorize standing/control.
            "collaborator standing check": FakeGitHub(
                issue_comments=[make_plan_comment(), make_check_comment(
                    user={"login": "collab", "id": 777777, "type": "User"},
                    association="COLLABORATOR",
                    standing=True,
                )],
            ),
            "collaborator control check": FakeGitHub(
                issue_comments=[
                    make_plan_comment(),
                    make_check_comment(
                        user={"login": "collab", "id": 777777, "type": "User"},
                        association="COLLABORATOR",
                    ),
                    make_control_action_comment(),
                ],
            ),
            "spoofed bot login standing check": FakeGitHub(
                issue_comments=[make_plan_comment(), make_check_comment(
                    user={"login": "haripraghash-bot", "id": 777777, "type": "User"},
                    association="MEMBER",
                    standing=True,
                )],
            ),
            "spoofed bot login control action": FakeGitHub(
                issue_comments=[
                    make_plan_comment(),
                    make_check_comment(),
                    {
                        **make_control_action_comment(),
                        "user": {"login": "haripraghash-bot", "id": 777777, "type": "User"},
                    },
                ],
            ),
        }
        for name, fake in bad_standing.items():
            with self.subTest(name):
                rc, lines, _ = self.run_gate(fake=fake)
                self.assertFailCode(rc, lines, "plan-not-approved")

    def test_out_of_plan_scope_rejected_and_routed(self):
        diff = diff_payload(
            ("M", "tests/Parchwell.Verifier.Tests/PlannedTests.cs"),
            ("M", "tests/Parchwell.Verifier.Tests/UnplannedTests.cs"),
        )
        rc, lines, _ = self.run_gate(diff_bytes=diff)
        self.assertFailCode(rc, lines, "out-of-plan-scope")
        self.assertIn(
            "plan-scope-gate: FAIL out-of-plan-scope: "
            "tests/Parchwell.Verifier.Tests/UnplannedTests.cs (A3) not in approved plan reading-list",
            lines,
        )

        # Renamed admitted file (--no-renames reports D old + A new) where the new path is unlisted.
        renamed_diff = diff_payload(
            ("D", "tests/Parchwell.Verifier.Tests/PlannedTests.cs"),
            ("A", "tests/Parchwell.Verifier.Tests/RenamedUnplannedTests.cs"),
        )
        rc_r, lines_r, _ = self.run_gate(diff_bytes=renamed_diff)
        self.assertFailCode(rc_r, lines_r, "out-of-plan-scope")
        self.assertIn(
            "plan-scope-gate: FAIL out-of-plan-scope: "
            "tests/Parchwell.Verifier.Tests/RenamedUnplannedTests.cs (A3) not in approved plan reading-list",
            lines_r,
        )

        # End-to-end routing via scripts/gate-route.py --gate G6 using a real temp git repo.
        with tempfile.TemporaryDirectory() as scratch:
            repo_dir = Path(scratch)
            def git_cmd(*args):
                proc = subprocess.run(["git", *args], cwd=repo_dir, check=True, capture_output=True)
                return proc.stdout.decode("ascii").strip()

            git_cmd("init", "-b", "main")
            git_cmd("config", "user.name", "Test")
            git_cmd("config", "user.email", "test@example.com")
            target_dir = repo_dir / "tests" / "Parchwell.Verifier.Tests"
            target_dir.mkdir(parents=True)
            (target_dir / "PlannedTests.cs").write_text("// base\n", encoding="utf-8")
            git_cmd("add", ".")
            git_cmd("commit", "-m", "base")
            base_sha = git_cmd("rev-parse", "HEAD")

            git_cmd("checkout", "-b", "feature")
            (target_dir / "PlannedTests.cs").write_text("// planned\n", encoding="utf-8")
            (target_dir / "UnplannedTests.cs").write_text("// unplanned\n", encoding="utf-8")
            git_cmd("add", ".")
            git_cmd("commit", "-m", "feature")
            head_sha = git_cmd("rev-parse", "HEAD")

            git_cmd("checkout", "main")
            git_cmd("merge", "--no-ff", "feature", "-m", "merge feature")
            merge_sha = git_cmd("rev-parse", "HEAD")

            # Fake server over loopback isn't allowed/needed; invoke gate-route directly on a child running psg
            # against the real temp git repo by checking gate-route output with exit 1 from psg.
            child_code = (
                f"import os, sys, importlib.util; "
                f"os.chdir({str(repo_dir)!r}); "
                f"spec = importlib.util.spec_from_file_location('psg', {str(SCRIPT_PATH)!r}); "
                f"m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); "
                f"spec2 = importlib.util.spec_from_file_location('tpsg', {str(Path(__file__).resolve())!r}); "
                f"t = importlib.util.module_from_spec(spec2); spec2.loader.exec_module(t); "
                f"fake = t.FakeGitHub(merge_sha={merge_sha!r}, head_sha={head_sha!r}, "
                f"merge_parents=({base_sha!r}, {head_sha!r}), "
                f"head_pulls=[{{'number': 7, 'state': 'open', 'head': {{'sha': {head_sha!r}}}, 'base': {{'ref': 'main'}}}}], "
                f"codex_summary=t.make_codex_summary({head_sha!r})); "
                f"rc = m.run({{'GITHUB_EVENT_NAME': 'merge_group', 'GITHUB_REPOSITORY': {REPOSITORY!r}, "
                f"'GITHUB_SHA': {merge_sha!r}, 'GH_TOKEN': 'tok'}}, ['check'], get=fake.get, post=fake.post); "
                f"sys.exit(rc)"
            )
            direct = subprocess.run([sys.executable, "-c", child_code], capture_output=True, text=True)
            self.assertEqual(direct.returncode, 1, direct.stdout + direct.stderr)
            self.assertIn(
                "plan-scope-gate: FAIL out-of-plan-scope: "
                "tests/Parchwell.Verifier.Tests/UnplannedTests.cs (A3) not in approved plan reading-list",
                direct.stdout,
            )
            env = {
                "GITHUB_EVENT_NAME": "merge_group",
                "GITHUB_REPOSITORY": REPOSITORY,
                "GITHUB_SHA": merge_sha,
                "GH_TOKEN": "tok",
            }

            def route_get(reviews):
                def _get(path):
                    bare = path.split("?")[0]
                    if bare == f"/repos/{REPOSITORY}/commits/{merge_sha}":
                        return 200, {"parents": [{"sha": base_sha}, {"sha": head_sha}]}
                    if bare == f"/repos/{REPOSITORY}/commits/{head_sha}/pulls":
                        return 200, [{"number": 7, "state": "open", "head": {"sha": head_sha}, "base": {"ref": "main"}}]
                    if bare == f"/repos/{REPOSITORY}/pulls/7/reviews":
                        return 200, reviews
                    return 404, None
                return _get

            lines = []
            rc = gate_route.run(env, ["--gate", "G6", "--", sys.executable, "-c", child_code], route_get([]), lines.append)
            self.assertEqual(rc, 1, lines)
            self.assertEqual(lines[-1], f"gate-route: G6 FAIL pr=7 head={head_sha} reason=not-approved")

            approved = [{"id": 11, "user": dict(HARI), "state": "APPROVED", "commit_id": head_sha}]
            lines2 = []
            rc2 = gate_route.run(env, ["--gate", "G6", "--", sys.executable, "-c", child_code], route_get(approved), lines2.append)
            self.assertEqual(rc2, 0, lines2)
            self.assertEqual(lines2[-1], f"gate-route: G6 APPROVED pr=7 head={head_sha} review=11")

    def test_cross_vendor_trailers(self):
        passing = {
            "claude": [make_commit(message="feat\n\nCo-Authored-By: Claude Opus <noreply@anthropic.com>\n")],
            "antigravity": [make_commit(message="feat\n\nCo-Authored-By: Antigravity Gemini <noreply@google.com>\n")],
            "untrailed hari": [make_commit(message="manual fix\n", author=HARI)],
            "merge commit": [
                make_commit(sha=OTHER_SHA, message="merge main\n", parents=("p1", "p2")),
                make_commit(message="feat\n\nCo-Authored-By: Claude <noreply@anthropic.com>\n"),
            ],
        }
        for name, commits in passing.items():
            with self.subTest(name):
                rc, lines, _ = self.run_gate(fake=FakeGitHub(commits=commits))
                self.assertEqual(rc, 0, lines)

        codex_cases = {
            "codex agent": [make_commit(message="feat\n\nCo-Authored-By: Codex <noreply@openai.com>\n")],
            "codex hari": [make_commit(message="feat\n\nCo-Authored-By: Codex <noreply@openai.com>\n", author=HARI)],
        }
        for name, commits in codex_cases.items():
            with self.subTest(name):
                rc, lines, _ = self.run_gate(fake=FakeGitHub(commits=commits))
                self.assertFailCode(rc, lines, "same-vendor-trailer")

        missing_cases = {
            "untrailed bot": [make_commit(message="feat without trailer\n", author=BOT)],
            "trailer outside trailing paragraph": [make_commit(
                message="feat\n\nCo-Authored-By: Claude <noreply@anthropic.com>\n\nTrailing body text\n",
                author=BOT,
            )],
            "zero commits": [],
        }
        for name, commits in missing_cases.items():
            with self.subTest(name):
                rc, lines, _ = self.run_gate(fake=FakeGitHub(commits=commits))
                self.assertFailCode(rc, lines, "missing-tool-trailer")

    def test_codex_review_enforce_vs_report(self):
        incomplete = FakeGitHub(codex_summary=make_codex_summary(HEAD_SHA, code_status="in_progress"))
        rc_pr, lines_pr, _ = self.run_gate(event="pull_request", fake=incomplete)
        self.assertEqual(rc_pr, 0, lines_pr)
        self.assertIn("plan-scope-gate: info codex-review deferred to merge_group", lines_pr)
        self.assertTrue(lines_pr[-1].startswith("plan-scope-gate: PASS "), lines_pr)

        rc_mg, lines_mg, _ = self.run_gate(event="merge_group", fake=incomplete)
        self.assertFailCode(rc_mg, lines_mg, "codex-review-incomplete")

        sec_incomplete = FakeGitHub(codex_summary=make_codex_summary(HEAD_SHA, sec_status="in_progress"))
        rc_sec, lines_sec, _ = self.run_gate(event="merge_group", fake=sec_incomplete)
        self.assertFailCode(rc_sec, lines_sec, "codex-review-incomplete")

        def codex_api_boom(path):
            if path.split("?")[0] == f"/repos/{REPOSITORY}/issues/{PR_NUMBER}/comments":
                return 500, None
            return None
        rc_api, lines_api, _ = self.run_gate(event="merge_group", fake=FakeGitHub(override=codex_api_boom))
        self.assertFailCode(rc_api, lines_api, "api-error")

        clean = FakeGitHub(codex_summary=make_codex_summary(HEAD_SHA))
        rc_ok, lines_ok, _ = self.run_gate(event="merge_group", fake=clean)
        self.assertEqual(rc_ok, 0, lines_ok)
        self.assertTrue(lines_ok[-1].startswith("plan-scope-gate: PASS "), lines_ok)

    def test_rejection_ordering_and_pointer_dedup(self):
        lines = []
        rc = psg.emit_rejection([
            ("missing-tool-trailer", "b"),
            ("out-of-plan-scope", "z"),
            ("out-of-plan-scope", "a"),
            ("invalid-diff-path", "first"),
        ], lines.append)
        self.assertEqual(rc, 1)
        self.assertEqual(lines[:4], [
            "plan-scope-gate: FAIL invalid-diff-path: first",
            "plan-scope-gate: FAIL out-of-plan-scope: a",
            "plan-scope-gate: FAIL out-of-plan-scope: z",
            "plan-scope-gate: FAIL missing-tool-trailer: b",
        ])
        rule_lines = [line for line in lines if line.startswith("plan-scope-gate: rule ")]
        self.assertEqual(rule_lines, [
            'plan-scope-gate: rule invalid-diff-path: docs/agents/factory-merge-autonomy.md "Merge autonomy" G6',
            'plan-scope-gate: rule out-of-plan-scope: docs/agents/factory-merge-autonomy.md "Merge autonomy" G6',
            'plan-scope-gate: rule missing-tool-trailer: docs/agents/factory-merge-autonomy.md "Merge autonomy" G6',
        ])
        self.assertEqual(lines[-1], "plan-scope-gate: rejected: findings 4")

    def test_api_errors_and_page_cap(self):
        for suffix in (f"/issues/{ISSUE}", f"/issues/{ISSUE}/events", f"/issues/{ISSUE}/comments",
                       f"/pulls/{PR_NUMBER}/commits"):
            with self.subTest(suffix=suffix):
                def boom(path, target=suffix):
                    if path.split("?")[0].endswith(target):
                        return 500, None
                    return None
                rc, lines, _ = self.run_gate(fake=FakeGitHub(override=boom))
                self.assertFailCode(rc, lines, "api-error")

        def bad_json(path):
            if path.split("?")[0].endswith(f"/issues/{ISSUE}"):
                return 200, "not-a-dict"
            return None
        rc, lines, _ = self.run_gate(fake=FakeGitHub(override=bad_json))
        self.assertFailCode(rc, lines, "api-error")

        def full_comments(path):
            if path.split("?")[0].endswith(f"/issues/{ISSUE}/comments"):
                return 200, [{"id": i, "author_association": "NONE", "user": dict(OUTSIDER), "body": "hi"} for i in range(100)]
            return None
        fake_fc = FakeGitHub(override=full_comments)
        rc, lines, _ = self.run_gate(fake=fake_fc)
        self.assertFailCode(rc, lines, "api-error")
        comment_reqs = [r for r in fake_fc.requests if r.split("?")[0].endswith(f"/issues/{ISSUE}/comments")]
        self.assertEqual(len(comment_reqs), 50)

        def full_events(path):
            if path.split("?")[0].endswith(f"/issues/{ISSUE}/events"):
                return 200, [{"event": "labeled", "label": {"name": "other"}, "actor": dict(HARI)}] * 100
            return None
        fake_fe = FakeGitHub(override=full_events)
        rc, lines, _ = self.run_gate(fake=fake_fe)
        self.assertFailCode(rc, lines, "api-error")
        event_reqs = [r for r in fake_fe.requests if r.split("?")[0].endswith(f"/issues/{ISSUE}/events")]
        self.assertEqual(len(event_reqs), 50)

        # 49 full pages + 99-item 50th page passes at the exact boundary.
        def paged_comments(path):
            if path.split("?")[0].endswith(f"/issues/{ISSUE}/comments"):
                page = int(re.search(r"[?&]page=(\d+)", path).group(1))
                if page < 50:
                    return 200, [
                        {"id": page * 100 + i, "author_association": "NONE", "user": dict(OUTSIDER), "body": "hi"}
                        for i in range(100)
                    ]
                if page == 50:
                    filler = [
                        {"id": 50000 + i, "author_association": "NONE", "user": dict(OUTSIDER), "body": "hi"}
                        for i in range(97)
                    ]
                    return 200, filler + [make_plan_comment(), make_approval_comment()]
            return None
        fake_p50 = FakeGitHub(override=paged_comments)
        rc, lines, _ = self.run_gate(fake=fake_p50)
        self.assertEqual(rc, 0, lines)
        p50_reqs = [r for r in fake_p50.requests if r.split("?")[0].endswith(f"/issues/{ISSUE}/comments")]
        self.assertEqual(len(p50_reqs), 50)


if __name__ == "__main__":
    unittest.main()
