"""Exercise scripts/factory-baseline.py offline with temp git repos and fake gh."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "factory-baseline.py"
REPO = "collaborationwithothers/eventhubs-kafka-dotnet"
CODEX_USER = {"login": "chatgpt-codex-connector[bot]", "id": 199175422, "type": "Bot"}
HARI_USER = {"login": "haripraghash", "id": 32069184, "type": "User"}
BOT_USER = {"login": "haripraghash-bot", "id": 303996504, "type": "User"}
UNTRUSTED_USER = {"login": "outsider", "id": 777777, "type": "User"}
OTHER_BOT_USER = {"login": "other-bot[bot]", "id": 999, "type": "Bot"}


# Fake gh stand-in: logs every argv vector and serves canned JSON or HTTP 404 stderr.
FAKE_GH = """\
import json
from pathlib import Path
import sys

state_dir = Path(__file__).resolve().parent
with (state_dir / "calls.jsonl").open("a", encoding="utf-8") as calls:
    print(json.dumps(["gh", *sys.argv[1:]]), file=calls)

routes = json.loads((state_dir / "routes.json").read_text(encoding="utf-8"))
if len(sys.argv) != 3 or sys.argv[1] != "api" or sys.argv[2] not in routes:
    sys.stderr.write(f"gh: Not Found (HTTP 404)\\n")
    sys.exit(1)

entry = routes[sys.argv[2]]
if isinstance(entry, dict) and "__status__" in entry:
    if entry.get("stderr"):
        sys.stderr.write(entry["stderr"])
    if entry.get("stdout"):
        sys.stdout.write(entry["stdout"])
    sys.exit(entry["__status__"])

print(json.dumps(entry))
"""


def pr_payload(
    number,
    *,
    created_at="2026-12-01T00:00:00Z",
    merged_at="2026-12-01T01:00:00Z",
    head_ref="claude/10-work",
    title=None,
    body="",
    labels=(),
    merged_by=None,
):
    return {
        "number": number,
        "created_at": created_at,
        "merged_at": merged_at,
        "head": {"ref": head_ref},
        "title": title if title is not None else f"PR #{number}",
        "body": body,
        "labels": [{"name": lbl} for lbl in labels],
        "merged_by": merged_by if merged_by is not None else BOT_USER,
    }


def issue_payload(
    number,
    *,
    state="open",
    created_at="2026-11-30T00:00:00Z",
    closed_at=None,
    is_pr=False,
):
    data = {
        "number": number,
        "state": state,
        "created_at": created_at,
        "closed_at": closed_at,
    }
    if is_pr:
        data["pull_request"] = {"url": f"https://api.github.com/repos/{REPO}/pulls/{number}"}
    return data


class FactoryBaselineTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.bin_dir = self.root / "bin"
        self.bin_dir.mkdir()
        self.repo_dir = self.root / "repo"
        self.repo_dir.mkdir()

        self.write_routes({})
        (self.bin_dir / "calls.jsonl").touch()
        gh_path = self.bin_dir / "gh"
        gh_path.write_text(f"#!{sys.executable}\n{FAKE_GH}", encoding="utf-8")
        gh_path.chmod(0o755)

        self._git("init", "--initial-branch=main")
        self._git("config", "user.name", "haripraghash-bot")
        self._git("config", "user.email", "303996504+haripraghash-bot@users.noreply.github.com")
        self._commit_file("README.md", "init\n", "Initial commit")
        self.seq = 0

    def _git(self, *args):
        return subprocess.run(
            ["git", *args],
            cwd=self.repo_dir,
            capture_output=True,
            text=True,
            check=True,
        )

    def _commit_file(self, rel_path, content, message):
        target = self.repo_dir / rel_path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        self._git("add", rel_path)
        self._git("commit", "-m", message)

    def add_pr_merge(self, pr_number, files=None, *, subject=None, branch_name=None):
        self.seq += 1
        branch = branch_name or f"feature-{pr_number}-{self.seq}"
        self._git("checkout", "-b", branch, "main")
        file_map = files or {f"src/file_{pr_number}_{self.seq}.txt": f"data {pr_number} {self.seq}\n"}
        for rel, content in file_map.items():
            self._commit_file(rel, content, f"Work for {pr_number}")
        self._git("checkout", "main")
        msg = subject or f"Merge pull request #{pr_number} from collaborationwithothers/{branch}"
        self._git("merge", "--no-ff", branch, "-m", msg)
        self._git("branch", "-d", branch)
        return self._git("rev-parse", "HEAD").stdout.strip()

    def add_non_pr_merge(self):
        self.seq += 1
        branch = f"topic-nonpr-{self.seq}"
        self._git("checkout", "-b", branch, "main")
        self._commit_file(f"notes/nonpr_{self.seq}.txt", f"nonpr {self.seq}\n", "Non-PR work")
        self._git("checkout", "main")
        self._git("merge", "--no-ff", branch, "-m", f"Merge branch '{branch}'")
        self._git("branch", "-d", branch)

    def write_routes(self, routes):
        (self.bin_dir / "routes.json").write_text(json.dumps(routes), encoding="utf-8")

    def clear_calls(self):
        (self.bin_dir / "calls.jsonl").write_text("", encoding="utf-8")

    def calls(self):
        lines = (self.bin_dir / "calls.jsonl").read_text(encoding="utf-8").splitlines()
        return [json.loads(line) for line in lines if line.strip()]

    def setup_minimal_pr_routes(self, routes, pr_number, *, labels=None, pr_overrides=None, commits=None, review_comments=None, reviews=None, issue_comments=None):
        routes[f"repos/{REPO}/pulls/{pr_number}"] = pr_payload(pr_number, **(pr_overrides or {}))
        routes[f"repos/{REPO}/pulls/{pr_number}/reviews?per_page=100&page=1"] = reviews if reviews is not None else []
        routes[f"repos/{REPO}/issues/{pr_number}/comments?per_page=100&page=1"] = issue_comments if issue_comments is not None else []
        routes[f"repos/{REPO}/pulls/{pr_number}/comments?per_page=100&page=1"] = review_comments if review_comments is not None else []
        routes[f"repos/{REPO}/pulls/{pr_number}/commits?per_page=100&page=1"] = (
            commits
            if commits is not None
            else [
                {
                    "parents": [{"sha": "0" * 40}],
                    "author": BOT_USER,
                    "commit": {"message": "Fix\n\nCo-Authored-By: Claude <noreply@anthropic.com>"},
                }
            ]
        )
        if labels is not None:
            routes[f"repos/{REPO}/labels?per_page=100&page=1"] = labels
        elif f"repos/{REPO}/labels?per_page=100&page=1" not in routes:
            routes[f"repos/{REPO}/labels?per_page=100&page=1"] = []

    def run_cli(self, *args, cwd=None):
        env = {**os.environ, "PATH": f"{self.bin_dir}:{os.environ.get('PATH', '')}"}
        done = subprocess.run(
            [sys.executable, "-I", str(SCRIPT), *args],
            cwd=cwd or self.repo_dir,
            capture_output=True,
            env=env,
        )
        return done.returncode, done.stdout.decode("utf-8"), done.stderr.decode("utf-8")

    # R1: protect exact CLI bounds and revision validation with exit code 2.
    def test_cli_bounds(self):
        self.write_routes({f"repos/{REPO}/labels?per_page=100&page=1": []})
        for bad_args in (
            ("--limit", "0"),
            ("--limit", "201"),
            ("--max-pages", "0"),
            ("--max-pages", "101"),
            ("--repo", "bad"),
            ("--repo", "../evil"),
            ("--rev", "missing"),
        ):
            code, _, err = self.run_cli(*bad_args)
            self.assertEqual(code, 2, bad_args)
            self.assertTrue(err.startswith("factory-baseline: error: "), err)

        for ok_args in (
            ("--limit", "1"),
            ("--limit", "200"),
            ("--max-pages", "1"),
            ("--max-pages", "100"),
        ):
            code, out, err = self.run_cli(*ok_args)
            self.assertEqual(code, 0, (ok_args, err))
            parsed = json.loads(out)
            self.assertEqual(parsed["schema"], "factory-baseline-v1")

    # R2: protect fail-closed pagination cap, REST-only gh invocations, and labels 404 exit 3.
    def test_pagination_cap_and_rest_only(self):
        self.add_pr_merge(1)
        # Page 1 full (100 reviews) hits --max-pages=1 cap -> exit 3 incomplete_pagination.
        routes = {}
        self.setup_minimal_pr_routes(
            routes,
            1,
            pr_overrides={"head_ref": "main-branch", "title": "No link"},
            reviews=[{"user": BOT_USER, "author_association": "MEMBER", "state": "COMMENTED"}] * 100,
        )
        self.write_routes(routes)
        code, _, err = self.run_cli("--max-pages", "1")
        self.assertEqual(code, 3)
        self.assertIn("incomplete_pagination", err)

        # Two-page response with --max-pages=2 succeeds and never uses --paginate or graphql.
        self.clear_calls()
        routes2 = {}
        self.setup_minimal_pr_routes(
            routes2,
            1,
            pr_overrides={"head_ref": "main-branch", "title": "No link"},
            reviews=[{"user": BOT_USER, "author_association": "MEMBER", "state": "COMMENTED"}] * 100,
        )
        routes2[f"repos/{REPO}/pulls/1/reviews?per_page=100&page=2"] = [
            {"user": HARI_USER, "author_association": "OWNER", "state": "APPROVED"}
        ]
        self.write_routes(routes2)
        code, out, err = self.run_cli("--max-pages", "2")
        self.assertEqual(code, 0, err)
        self.assertEqual(json.loads(out)["pull_requests"][0]["hari_pr_approvals"], 1)
        recorded = self.calls()
        self.assertTrue(recorded)
        for argv in recorded:
            self.assertNotIn("--paginate", argv)
            self.assertFalse(any("graphql" in arg for arg in argv), argv)

        # GET repos/{repo}/labels returning HTTP 404 exits 3 rather than label_missing.
        routes3 = dict(routes2)
        routes3[f"repos/{REPO}/labels?per_page=100&page=1"] = {
            "__status__": 1,
            "stderr": "gh: Not Found (HTTP 404)\n",
        }
        self.write_routes(routes3)
        code, _, err = self.run_cli("--max-pages", "2")
        self.assertEqual(code, 3)

    # R3: protect merge selection cap, governance window markers, and linked-issue precedence.
    def test_pr_selection_window_and_linked_issues(self):
        # (a) --limit 3 with 2 PR merges + 1 non-PR merge -> measured=2, capped=False.
        self.add_pr_merge(10)
        self.add_non_pr_merge()
        self.add_pr_merge(11)
        routes_a = {}
        for pr in (10, 11):
            self.setup_minimal_pr_routes(routes_a, pr, pr_overrides={"head_ref": "other", "title": f"PR {pr}"})
        self.write_routes(routes_a)
        code, out, err = self.run_cli("--limit", "3")
        self.assertEqual(code, 0, err)
        rep_a = json.loads(out)
        self.assertEqual(rep_a["measured_pull_requests"], 2)
        self.assertFalse(rep_a["pull_request_selection_capped"])

        # (b) Fresh branch with 1 PR + 199 non-PR merges hits scan_cap=200 with --limit 2 -> capped=True.
        self._git("checkout", "-b", "cap-branch", "HEAD~3")
        self._add_pr_merge_on("cap-branch", 20)
        for i in range(199):
            self._add_non_pr_merge_on("cap-branch", i)
        cap_sha = self._git("rev-parse", "cap-branch").stdout.strip()
        routes_b = {}
        self.setup_minimal_pr_routes(routes_b, 20, pr_overrides={"head_ref": "other", "title": "PR 20"})
        self.write_routes(routes_b)
        code, out, err = self.run_cli("--limit", "2", "--rev", cap_sha)
        self.assertEqual(code, 0, err)
        rep_b = json.loads(out)
        self.assertEqual(rep_b["measured_pull_requests"], 1)
        self.assertTrue(rep_b["pull_request_selection_capped"])

        # (c) PRs #101..#107 linked-issue resolution + self-link skip + PR-as-issue rejection.
        self._git("checkout", "-b", "links-branch", "main")
        pr_specs = [
            (101, {"head_ref": "claude/810-x", "title": "Work", "merged_at": "2026-12-01T01:00:00Z"}, None),
            (102, {"head_ref": "other", "title": "Fix (#17)", "merged_at": "2026-12-01T02:00:00Z"}, None),
            (103, {"head_ref": "other", "title": "Fixes #687", "merged_at": "2026-12-01T03:00:00Z"}, None),
            (104, {"head_ref": "claude/104-self", "title": "Self #104", "body": "Fixes #500", "merged_at": "2026-12-01T04:00:00Z"}, None),
            (105, {"head_ref": "other", "title": "Only #105", "body": "None", "merged_at": "2026-12-01T05:00:00Z"}, None),
            (106, {"head_ref": "other", "title": "Fixes #200", "body": "Fixes #500", "merged_at": "2026-12-01T06:00:00Z"}, None),
            (107, {"head_ref": "other", "title": "Unlinked work", "body": "Details", "merged_at": "2026-12-01T07:00:00Z"}, None),
        ]
        # (d) Governance marker PRs merged so newest-first order is [pr_agents, pr_agent_skill, pr_claude_skill].
        gov_specs = [
            (108, {"head_ref": "other", "title": "Non gov hook", "merged_at": "2026-12-01T08:00:00Z"}, {".claude/hooks/factory-telemetry.py": "x\n"}),
            (109, {"head_ref": "other", "title": "Non gov src", "merged_at": "2026-12-01T09:00:00Z"}, {"src/a.cs": "class A {}\n"}),
            (110, {"head_ref": "other", "title": "Claude skill", "merged_at": "2026-12-01T10:00:00Z"}, {".claude/skills/plan-pr/SKILL.md": "s\n"}),
            (111, {"head_ref": "other", "title": "Agent skill", "merged_at": "2026-12-01T11:00:00Z"}, {".agents/skills/repo-review/SKILL.md": "s\n"}),
            (112, {"head_ref": "other", "title": "Agents md", "merged_at": "2026-12-01T12:00:00Z"}, {"AGENTS.md": "rules\n"}),
        ]
        routes_cd = {}
        for num, overrides, files in pr_specs + gov_specs:
            self._add_pr_merge_on("links-branch", num, files=files)
            self.setup_minimal_pr_routes(routes_cd, num, pr_overrides=overrides)
        for iss in (810, 17, 687, 500):
            routes_cd[f"repos/{REPO}/issues/{iss}"] = issue_payload(iss)
            routes_cd[f"repos/{REPO}/issues/{iss}/comments?per_page=100&page=1"] = []
            routes_cd[f"repos/{REPO}/issues/{iss}/events?per_page=100&page=1"] = []
        routes_cd[f"repos/{REPO}/issues/200"] = issue_payload(200, is_pr=True)
        self.write_routes(routes_cd)

        links_sha = self._git("rev-parse", "links-branch").stdout.strip()
        code, out, err = self.run_cli("--limit", "12", "--rev", links_sha)
        self.assertEqual(code, 0, err)
        rep_cd = json.loads(out)
        by_num = {pr["number"]: pr for pr in rep_cd["pull_requests"]}
        self.assertEqual([by_num[n]["linked_issue"] for n in range(101, 108)], [810, 17, 687, 500, None, None, None])
        self.assertEqual(rep_cd["window"]["governance_change_prs"], [112, 111, 110])
        self.assertEqual(rep_cd["window"]["earliest_merged_at"], "2026-12-01T01:00:00Z")
        self.assertEqual(rep_cd["window"]["latest_merged_at"], "2026-12-01T12:00:00Z")

    def _add_pr_merge_on(self, target_branch, pr_number, files=None):
        self.seq += 1
        branch = f"tmp-{pr_number}-{self.seq}"
        self._git("checkout", "-b", branch, target_branch)
        for rel, content in (files or {f"src/f_{pr_number}_{self.seq}.txt": "x\n"}).items():
            self._commit_file(rel, content, f"Work {pr_number}")
        self._git("checkout", target_branch)
        self._git("merge", "--no-ff", branch, "-m", f"Merge pull request #{pr_number} from collaborationwithothers/{branch}")
        self._git("branch", "-d", branch)

    def _add_non_pr_merge_on(self, target_branch, idx):
        self.seq += 1
        branch = f"tmp-nonpr-{idx}-{self.seq}"
        self._git("checkout", "-b", branch, target_branch)
        self._commit_file(f"notes/n_{idx}_{self.seq}.txt", "x\n", "Note")
        self._git("checkout", target_branch)
        self._git("merge", "--no-ff", branch, "-m", f"Merge branch '{branch}'")
        self._git("branch", "-d", branch)

    # R3: protect deduplicated item lead times, closed vs open handling, negative nulling, and count stats.
    def test_item_lead_time_dedup_and_stats(self):
        for pr in (1, 2, 3, 4):
            self.add_pr_merge(pr)
        routes = {}
        self.setup_minimal_pr_routes(
            routes, 1,
            pr_overrides={"head_ref": "claude/810-a", "created_at": "2026-12-01T09:00:00Z", "merged_at": "2026-12-01T10:00:00Z"},
        )
        self.setup_minimal_pr_routes(
            routes, 2,
            pr_overrides={"head_ref": "claude/810-b", "created_at": "2026-12-01T20:00:00Z", "merged_at": "2026-12-02T01:00:00Z"},
        )
        self.setup_minimal_pr_routes(
            routes, 3,
            pr_overrides={"head_ref": "claude/10-a", "created_at": "2026-12-01T04:00:00Z", "merged_at": "2026-12-01T05:00:00Z"},
        )
        self.setup_minimal_pr_routes(
            routes, 4,
            pr_overrides={"head_ref": "claude/12-neg", "created_at": "2026-12-01T00:00:00Z", "merged_at": "2026-12-01T02:00:00Z"},
        )
        routes[f"repos/{REPO}/issues/810"] = issue_payload(810, state="open", created_at="2026-12-01T00:00:00Z")
        routes[f"repos/{REPO}/issues/10"] = issue_payload(10, state="closed", created_at="2026-12-01T00:00:00Z", closed_at="2026-12-01T06:00:00Z")
        routes[f"repos/{REPO}/issues/12"] = issue_payload(12, state="open", created_at="2026-12-05T00:00:00Z")
        for iss in (10, 12, 810):
            routes[f"repos/{REPO}/issues/{iss}/comments?per_page=100&page=1"] = []
            routes[f"repos/{REPO}/issues/{iss}/events?per_page=100&page=1"] = []
        self.write_routes(routes)

        code, out, err = self.run_cli("--limit", "4")
        self.assertEqual(code, 0, err)
        rep = json.loads(out)
        issues = {it["number"]: it for it in rep["issues"]}
        self.assertEqual(sorted(issues), [10, 12, 810])
        self.assertEqual(issues[810]["prs_in_window_count"], 2)
        self.assertEqual(issues[810]["item_window_lead_time_hours"], 25.0)
        self.assertIsNone(issues[810]["item_closed_lead_time_hours"])
        self.assertEqual(issues[10]["item_closed_lead_time_hours"], 6.0)
        self.assertIsNone(issues[12]["item_window_lead_time_hours"])
        for stat in rep["summary"]["timing"].values():
            self.assertIn("count", stat)

    # R4: protect live 15-pattern ruleset evaluation, first-match path classes, and verdict label override.
    def test_ruleset_and_class_boundaries(self):
        cases = [
            (1, {"docs/x.md": "a\n"}, (), ["unmatched_protected"], "h_reserved"),
            (2, {"docs/operations/a.md": "a\n"}, (), [], "unprotected"),
            (3, {".github/x.yml": "a\n"}, (), ["H2"], "h_reserved"),
            (4, {".tflint.hcl": "a\n"}, (), [], "unprotected"),
            (5, {"README.md": "a\n"}, (), ["H1"], "h_reserved"),
            (6, {"Directory.Build.props": "<Project/>\n"}, (), ["H2"], "h_reserved"),
            (7, {"src/a/Directory.Build.props": "<Project/>\n"}, (), [], "unprotected"),
            (8, {"src/Parchwell.Verifier/A.cs": "class A {}\n"}, (), ["H4"], "h_reserved"),
            (9, {"tests/Parchwell.Verifier.Tests/Mutation/m.py": "x=1\n"}, (), ["A2"], "a_only"),
            (10, {"tests/Parchwell.Verifier.Tests/T.cs": "class T {}\n"}, (), ["A3"], "a_only"),
            (11, {"docs/networking/n.md": "a\n"}, (), ["A4"], "a_only"),
            (12, {"CONTEXT.md": "a\n"}, (), ["A4"], "a_only"),
            (13, {"src/Other/B.cs": "class B {}\n"}, ("verdict",), ["H1"], "h_reserved"),
        ]
        routes = {}
        for pr_num, files, labels, _, _ in cases:
            self.add_pr_merge(pr_num, files=files)
            self.setup_minimal_pr_routes(
                routes,
                pr_num,
                pr_overrides={"head_ref": "other", "title": f"PR {pr_num}", "labels": labels},
            )
        self.write_routes(routes)

        code, out, err = self.run_cli("--limit", "13")
        self.assertEqual(code, 0, err)
        by_num = {pr["number"]: pr for pr in json.loads(out)["pull_requests"]}
        for pr_num, _, _, exp_classes, exp_bucket in cases:
            self.assertEqual(by_num[pr_num]["path_classes"], exp_classes, pr_num)
            self.assertEqual(by_num[pr_num]["path_bucket"], exp_bucket, pr_num)

    # R5: protect trust filtering, double-count avoidance, label/reaction counting, and E4 plan weight.
    def test_hari_touches_labels_reactions_and_plan_weight(self):
        self.add_pr_merge(1)
        self.add_pr_merge(2)
        self.add_pr_merge(3)
        routes = {}
        self.setup_minimal_pr_routes(
            routes,
            1,
            pr_overrides={"head_ref": "claude/10-a", "merged_by": HARI_USER},
            reviews=[{"user": HARI_USER, "author_association": "OWNER", "state": "APPROVED"}],
            issue_comments=[{"user": HARI_USER, "author_association": "OWNER", "body": "LGTM"}],
        )
        self.setup_minimal_pr_routes(routes, 2, pr_overrides={"head_ref": "claude/10-b"})
        self.setup_minimal_pr_routes(routes, 3, pr_overrides={"head_ref": "claude/11-a"})

        routes[f"repos/{REPO}/issues/10"] = issue_payload(10)
        routes[f"repos/{REPO}/issues/11"] = issue_payload(11)
        routes[f"repos/{REPO}/issues/10/events?per_page=100&page=1"] = [
            {"event": "labeled", "label": {"name": "ready-for-agent"}, "actor": HARI_USER},
            {"event": "labeled", "label": {"name": "ready-for-agent"}, "actor": BOT_USER},
        ]
        routes[f"repos/{REPO}/issues/11/events?per_page=100&page=1"] = []
        routes[f"repos/{REPO}/issues/10/comments?per_page=100&page=1"] = [
            {
                "id": 1001,
                "user": HARI_USER,
                "author_association": "OWNER",
                "created_at": "2026-12-01T09:00:00Z",
                "updated_at": "2026-12-01T09:00:00Z",
                "body": "## Decision\n\nApproved.",
            },
            {
                "id": 1002,
                "user": BOT_USER,
                "author_association": "MEMBER",
                "created_at": "2026-12-01T09:30:00Z",
                "updated_at": "2026-12-01T10:00:00Z",
                "body": "## Decision\n\nConfirmation: thumbs-up required",
            },
            {
                "id": 1003,
                "user": {"login": "haripraghash", "id": 999999, "type": "User"},
                "author_association": "NONE",
                "created_at": "2026-12-01T10:05:00Z",
                "updated_at": "2026-12-01T10:05:00Z",
                "body": "## Decision\n\n## ci-parallelization contract-grade plan\nFake untrusted",
            },
            {
                "id": 1004,
                "user": BOT_USER,
                "author_association": "MEMBER",
                "created_at": "2026-12-01T10:10:00Z",
                "updated_at": "2026-12-01T10:10:00Z",
                "body": f"**Decision needed:** Hari reviews [factory-baseline contract-grade plan, Revision 2](https://github.com/{REPO}/issues/10#issuecomment-1005)",
            },
            {
                "id": 1005,
                "user": BOT_USER,
                "author_association": "MEMBER",
                "created_at": "2026-12-01T10:20:00Z",
                "updated_at": "2026-12-01T10:20:00Z",
                "body": f"## ci-parallelization contract-grade plan\n\n- **Revision:** `Revision 2`\n\n[plan](https://github.com/{REPO}/blob/abcdef1/items/10/plan-a.md)",
            },
            {
                "id": 1006,
                "user": BOT_USER,
                "author_association": "MEMBER",
                "created_at": "2026-12-01T10:30:00Z",
                "updated_at": "2026-12-01T10:30:00Z",
                "body": f"## foo contract-grade plan\n\nRevision R3.\n\nSee https://github.com/{REPO}/blob/abcdef2/items/10/plan-b.md.",
            },
            {
                "id": 1007,
                "user": BOT_USER,
                "author_association": "MEMBER",
                "created_at": "2026-12-01T10:40:00Z",
                "updated_at": "2026-12-01T10:40:00Z",
                "body": f"## implementation-grade plan\n\nCode link: https://github.com/{REPO}/blob/abcdef3/src/A.cs",
            },
            {
                "id": 1008,
                "user": BOT_USER,
                "author_association": "MEMBER",
                "created_at": "2026-12-01T10:50:00Z",
                "updated_at": "2026-12-01T10:50:00Z",
                "body": "## Plan check\n\nBlocking findings: none",
            },
        ]
        routes[f"repos/{REPO}/issues/comments/1002/reactions?per_page=100&page=1"] = [
            {"content": "+1", "user": HARI_USER, "created_at": "2026-12-01T09:59:59Z"},
            {"content": "+1", "user": HARI_USER, "created_at": "2026-12-01T10:00:00Z"},
        ]
        routes[f"repos/{REPO}/issues/11/comments?per_page=100&page=1"] = [
            {
                "id": 1101,
                "user": BOT_USER,
                "author_association": "MEMBER",
                "created_at": "2026-12-01T11:00:00Z",
                "updated_at": "2026-12-01T11:00:00Z",
                "body": f"## x contract-grade plan\n\nRevision: 2\nhttps://github.com/{REPO}/blob/abcdef4/items/11/plan.md",
            }
        ]
        routes[f"repos/{REPO}/contents/items/10/plan-a.md?ref=abcdef1"] = {"size": 1200}
        routes[f"repos/{REPO}/contents/items/10/plan-b.md?ref=abcdef2"] = {
            "__status__": 1,
            "stderr": "gh: Not Found (HTTP 404)\n",
        }
        routes[f"repos/{REPO}/contents/items/11/plan.md?ref=abcdef4"] = {"size": 2500}
        self.write_routes(routes)

        self.clear_calls()
        code, out, err = self.run_cli("--limit", "3")
        self.assertEqual(code, 0, err)
        rep = json.loads(out)
        prs = {pr["number"]: pr for pr in rep["pull_requests"]}
        issues = {it["number"]: it for it in rep["issues"]}

        self.assertEqual(prs[1]["hari_pr_touch_total"], 3)
        self.assertEqual(prs[2]["hari_pr_touch_total"], 0)
        iss10 = issues[10]
        self.assertEqual(iss10["hari_ready_for_agent_labels"], 1)
        self.assertEqual(iss10["hari_confirmation_thumbs_up"], 1)
        self.assertEqual(iss10["total_hari_touches_across_issue_and_prs"], 7)
        self.assertEqual(iss10["plan_comments_count"], 3)
        self.assertEqual(iss10["plan_revisions_recorded"], 6)
        self.assertEqual(iss10["plan_checks_count"], 1)
        self.assertIsNone(iss10["plan_file_bytes_total"])
        self.assertEqual(iss10["plan_file_bytes_unavailable_count"], 2)

        iss11 = issues[11]
        self.assertEqual(iss11["plan_comments_count"], 1)
        self.assertEqual(iss11["plan_revisions_recorded"], 2)
        self.assertEqual(iss11["plan_file_bytes_total"], 2500)
        self.assertEqual(iss11["plan_file_bytes_unavailable_count"], 0)

        pw = rep["summary"]["plan_weight"]
        self.assertEqual(pw["items_with_plan"], 2)
        self.assertEqual(pw["items_with_unavailable_plan_bytes"], 1)
        self.assertFalse(any("src/A.cs" in " ".join(argv) for argv in self.calls()))

    # R6: protect commit-trailer vendor-split rules ignoring merge and untrailed Hari commits.
    def test_vendor_split(self):
        # Merge commits newest-first so PRs 1, 2, 3, 4 correspond to (a), (b), (c), (d).
        for pr in (4, 3, 2, 1):
            self.add_pr_merge(pr)
        routes = {}
        # (a) Merge commit + untrailed Hari commit -> hari_only
        self.setup_minimal_pr_routes(
            routes,
            1,
            pr_overrides={"head_ref": "other"},
            commits=[
                {"parents": [{"sha": "a"}, {"sha": "b"}], "author": HARI_USER, "commit": {"message": "Merge main"}},
                {"parents": [{"sha": "c"}], "author": HARI_USER, "commit": {"message": "Direct fix"}},
            ],
        )
        # (b) Claude + Antigravity trailers -> cross_vendor
        self.setup_minimal_pr_routes(
            routes,
            2,
            pr_overrides={"head_ref": "other"},
            commits=[
                {"parents": [{"sha": "a"}], "author": BOT_USER, "commit": {"message": "Step 1\n\nCo-Authored-By: Claude <noreply@anthropic.com>"}},
                {"parents": [{"sha": "b"}], "author": BOT_USER, "commit": {"message": "Step 2\n\nCo-Authored-By: Antigravity <noreply@google.com>"}},
            ],
        )
        # (c) Hari author WITH Codex trailer -> same_vendor_or_untrailed
        self.setup_minimal_pr_routes(
            routes,
            3,
            pr_overrides={"head_ref": "other"},
            commits=[
                {"parents": [{"sha": "a"}], "author": HARI_USER, "commit": {"message": "Edit\n\nCo-Authored-By: Codex <noreply@openai.com>"}},
            ],
        )
        # (d) Untrailed non-Hari commit -> same_vendor_or_untrailed
        self.setup_minimal_pr_routes(
            routes,
            4,
            pr_overrides={"head_ref": "other"},
            commits=[
                {"parents": [{"sha": "a"}], "author": BOT_USER, "commit": {"message": "No trailer"}},
            ],
        )
        self.write_routes(routes)

        code, out, err = self.run_cli("--limit", "4")
        self.assertEqual(code, 0, err)
        splits = [pr["vendor_split"] for pr in json.loads(out)["pull_requests"]]
        self.assertEqual(splits, ["hari_only", "cross_vendor", "same_vendor_or_untrailed", "same_vendor_or_untrailed"])

    # R7: protect Codex P0/P1 disposition classification and repo-wide escape label check.
    def test_codex_dispositions_and_escape_label(self):
        self.add_pr_merge(1)
        routes = {}
        review_comments = [
            {
                "id": 101, "in_reply_to_id": None, "user": CODEX_USER,
                "author_association": "NONE", "created_at": "2026-12-01T01:00:00Z",
                "body": "![P0 Badge] Bug 1",
            },
            {
                "id": 102, "in_reply_to_id": 101, "user": BOT_USER,
                "author_association": "MEMBER", "created_at": "2026-12-01T01:05:00Z",
                "body": "Fixed in `abcdef1`.",
            },
            {
                "id": 201, "in_reply_to_id": None, "user": CODEX_USER,
                "author_association": "NONE", "created_at": "2026-12-01T02:00:00Z",
                "body": "![P1 Badge] Bug 2",
            },
            {
                "id": 202, "in_reply_to_id": 201, "user": BOT_USER,
                "author_association": "MEMBER", "created_at": "2026-12-01T02:05:00Z",
                "body": "Not valid: see spec.",
            },
            {
                "id": 301, "in_reply_to_id": None, "user": CODEX_USER,
                "author_association": "NONE", "created_at": "2026-12-01T03:00:00Z",
                "body": "![P1 Badge] Bug 3",
            },
            {
                "id": 302, "in_reply_to_id": 301, "user": BOT_USER,
                "author_association": "MEMBER", "created_at": "2026-12-01T03:05:00Z",
                "body": "Not valid: checked.",
            },
            {
                "id": 303, "in_reply_to_id": 301, "user": HARI_USER,
                "author_association": "OWNER", "created_at": "2026-12-01T03:10:00Z",
                "body": "Agreed.",
            },
            {
                "id": 401, "in_reply_to_id": None, "user": CODEX_USER,
                "author_association": "NONE", "created_at": "2026-12-01T04:00:00Z",
                "body": "![P1 Badge] Bug 4",
            },
            {
                "id": 402, "in_reply_to_id": 401, "user": BOT_USER,
                "author_association": "MEMBER", "created_at": "2026-12-01T04:05:00Z",
                "body": "Fixed in abcdef1 without backticks",
            },
            {
                "id": 501, "in_reply_to_id": None, "user": CODEX_USER,
                "author_association": "NONE", "created_at": "2026-12-01T05:00:00Z",
                "body": "![P2 Badge] Minor",
            },
            {
                "id": 601, "in_reply_to_id": None, "user": CODEX_USER,
                "author_association": "NONE", "created_at": "2026-12-01T06:00:00Z",
                "body": "<!-- codex-security-review-finding:v1 -->\nSecurity issue",
            },
            {
                "id": 701, "in_reply_to_id": None, "user": OTHER_BOT_USER,
                "author_association": "COLLABORATOR", "created_at": "2026-12-01T07:00:00Z",
                "body": "![P0 Badge] Other bot finding",
            },
        ]
        self.setup_minimal_pr_routes(
            routes,
            1,
            pr_overrides={"head_ref": "other"},
            review_comments=review_comments,
        )
        # Run A: escape label missing -> label_missing / None.
        self.write_routes(routes)
        code, out, err = self.run_cli("--limit", "1")
        self.assertEqual(code, 0, err)
        rep_a = json.loads(out)
        codex_a = rep_a["summary"]["codex_p0_p1_findings"]
        self.assertEqual(codex_a["p0_p1_total"], 4)
        self.assertEqual(codex_a["fixed"], 1)
        self.assertEqual(codex_a["disputed_unconfirmed"], 1)
        self.assertEqual(codex_a["disputed_hari_replied"], 1)
        self.assertEqual(codex_a["other_or_no_reply"], 1)
        self.assertEqual(codex_a["codex_security_findings_count"], 1)
        self.assertEqual(
            rep_a["summary"]["post_merge_escapes"],
            {"post_merge_escape_status": "label_missing", "post_merge_escape_issues": None},
        )

        # Run B: escape label present with 1 issue + 1 PR -> measured / 1.
        routes_b = dict(routes)
        routes_b[f"repos/{REPO}/labels?per_page=100&page=1"] = [{"name": "escape"}]
        routes_b[f"repos/{REPO}/issues?labels=escape&state=all&per_page=100&page=1"] = [
            {"number": 901, "title": "Real escape issue"},
            {"number": 902, "title": "Labeled PR", "pull_request": {"url": "https://example.invalid"}},
        ]
        self.write_routes(routes_b)
        code, out, err = self.run_cli("--limit", "1")
        self.assertEqual(code, 0, err)
        rep_b = json.loads(out)
        self.assertEqual(
            rep_b["summary"]["post_merge_escapes"],
            {"post_merge_escape_status": "measured", "post_merge_escape_issues": 1},
        )

    # R5: protect stale-only +1 rejection and fail-closed exit 3 on malformed contents size.
    def test_stale_only_reaction_and_malformed_contents(self):
        self.add_pr_merge(1)
        routes = {}
        self.setup_minimal_pr_routes(routes, 1, pr_overrides={"head_ref": "claude/10-a"})
        routes[f"repos/{REPO}/issues/10"] = issue_payload(10)
        routes[f"repos/{REPO}/issues/10/events?per_page=100&page=1"] = []
        routes[f"repos/{REPO}/issues/10/comments?per_page=100&page=1"] = [
            {
                "id": 2001,
                "user": BOT_USER,
                "author_association": "MEMBER",
                "created_at": "2026-12-01T09:00:00Z",
                "updated_at": "2026-12-01T10:00:00Z",
                "body": "## Decision\n\nConfirmation: thumbs-up required",
            },
            {
                "id": 2002,
                "user": BOT_USER,
                "author_association": "MEMBER",
                "created_at": "2026-12-01T10:10:00Z",
                "updated_at": "2026-12-01T10:10:00Z",
                "body": f"## test contract-grade plan\n\n[plan](https://github.com/{REPO}/blob/abcdef1/items/10/plan.md)",
            },
        ]
        routes[f"repos/{REPO}/issues/comments/2001/reactions?per_page=100&page=1"] = [
            {"content": "+1", "user": HARI_USER, "created_at": "2026-12-01T09:59:59Z"},
        ]
        routes[f"repos/{REPO}/contents/items/10/plan.md?ref=abcdef1"] = {"size": 100}
        self.write_routes(routes)

        code, out, err = self.run_cli("--limit", "1")
        self.assertEqual(code, 0, err)
        rep = json.loads(out)
        self.assertEqual(rep["issues"][0]["hari_confirmation_thumbs_up"], 0)

        for bad_size in (True, -1):
            bad_routes = dict(routes)
            bad_routes[f"repos/{REPO}/contents/items/10/plan.md?ref=abcdef1"] = {"size": bad_size}
            self.write_routes(bad_routes)
            code, _, _ = self.run_cli("--limit", "1")
            self.assertEqual(code, 3, bad_size)

    # R8: protect ASCII-only markdown formatting with window, count, Codex table, and label_missing.
    def test_markdown_output(self):
        self.add_pr_merge(1)
        routes = {}
        self.setup_minimal_pr_routes(
            routes,
            1,
            pr_overrides={"head_ref": "other", "created_at": "2026-12-01T00:00:00Z", "merged_at": "2026-12-01T02:00:00Z"},
        )
        self.write_routes(routes)

        code, out, err = self.run_cli("--limit", "1", "--format", "markdown")
        self.assertEqual(code, 0, err)
        self.assertTrue(out.isascii())
        self.assertIn("2026-12-01T02:00:00Z", out)
        self.assertIn("| count |", out)
        self.assertIn("Codex P0/P1 findings and dispositions", out)
        self.assertIn("label_missing", out)


if __name__ == "__main__":
    unittest.main()
