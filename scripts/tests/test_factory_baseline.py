"""Exercise scripts/factory-baseline.py offline with temp git repos and fake gh."""

import base64
import json
import os
from pathlib import Path
import shutil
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


def plan_check_comment(comment_id, body):
    return {
        "id": comment_id,
        "user": BOT_USER,
        "author_association": "MEMBER",
        "created_at": "2026-12-01T10:50:00Z",
        "updated_at": "2026-12-01T10:50:00Z",
        "body": body,
    }


def tree_route(commit):
    return f"repos/{REPO}/git/trees/{commit}?recursive=1"


def blob_route(sha):
    return f"repos/{REPO}/git/blobs/{sha}"


def blob_entry(path, size, sha):
    return {"path": path, "type": "blob", "size": size, "sha": sha}


def blob_payload(data):
    if isinstance(data, str):
        data = data.encode("utf-8")
    # GitHub wraps blob content in newlines; encodebytes does too, at a different width.
    return {"encoding": "base64", "content": base64.encodebytes(data).decode("ascii")}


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

    def run_cli(self, *args, cwd=None, inject_default_cutoff=True, extra_path_dir=None):
        target_cwd = cwd or self.repo_dir
        cli_args = list(args)
        if inject_default_cutoff and not any(
            a == "--disposition-cutoff" or a.startswith("--disposition-cutoff=") for a in cli_args
        ):
            init_sha = subprocess.run(
                ["git", "rev-list", "--max-parents=0", "HEAD"],
                cwd=target_cwd,
                capture_output=True,
                text=True,
                check=True,
            ).stdout.strip()
            cli_args = ["--disposition-cutoff", init_sha, *cli_args]
        path_parts = [str(self.bin_dir), os.environ.get("PATH", "")]
        if extra_path_dir is not None:
            path_parts.insert(0, str(extra_path_dir))
        env = {**os.environ, "PATH": os.pathsep.join(path_parts)}
        done = subprocess.run(
            [sys.executable, "-I", str(SCRIPT), *cli_args],
            cwd=target_cwd,
            capture_output=True,
            env=env,
        )
        return done.returncode, done.stdout.decode("utf-8"), done.stderr.decode("utf-8")

    # R1: protect exact CLI bounds and revision validation with exit code 2.
    def test_cli_bounds(self):
        self.write_routes({f"repos/{REPO}/labels?per_page=100&page=1": []})
        init_sha = self._git("rev-list", "--max-parents=0", "HEAD").stdout.strip()
        for bad_args in (
            ("--limit", "0"),
            ("--limit", "201"),
            ("--max-pages", "0"),
            ("--max-pages", "101"),
            ("--repo", "bad"),
            ("--repo", "../evil"),
            ("--rev", "missing"),
            ("--disposition-cutoff=",),
            ("--disposition-cutoff", ""),
            ("--disposition-cutoff=-bad",),
        ):
            code, out, err = self.run_cli(*bad_args)
            self.assertEqual(code, 2, bad_args)
            self.assertEqual(out, "", bad_args)
            self.assertTrue(err.startswith("factory-baseline: error: "), err)

        for ok_args in (
            ("--limit", "1"),
            ("--limit", "200"),
            ("--max-pages", "1"),
            ("--max-pages", "100"),
            ("--disposition-cutoff", init_sha),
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
        self.write_plan_weight_fixture()

        self.clear_calls()
        code, out, err = self.run_cli("--limit", "3")
        self.assertEqual(code, 0, err)
        rep = json.loads(out)
        self.assert_plan_weight_report(rep)
        self.assertFalse(any("src/A.cs" in " ".join(argv) for argv in self.calls()))

    def write_plan_weight_fixture(self):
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

    def assert_plan_weight_report(self, rep):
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
        section = out.index("## Plan-check required reading (estimate)")
        self.assertGreater(section, out.index("## Plan weight (linked items)"))
        self.assertLess(section, out.index("## Codex P0/P1 findings and dispositions"))
        self.assertIn(
            "- Plan checks: `0` (measured `0`, unresolved `0`, unavailable `0`) across `0` items",
            out,
        )

    def write_check_fixture(self, checks_by_issue, extra_routes):
        """One merged PR per issue; checks_by_issue maps issue number to comment bodies."""
        routes = {}
        comment_id = 5000
        for pr_number, (issue, bodies) in enumerate(checks_by_issue.items(), start=1):
            self.add_pr_merge(pr_number)
            self.setup_minimal_pr_routes(routes, pr_number, pr_overrides={"head_ref": f"claude/{issue}-a"})
            routes[f"repos/{REPO}/issues/{issue}"] = issue_payload(issue)
            routes[f"repos/{REPO}/issues/{issue}/events?per_page=100&page=1"] = []
            comments = []
            for body in bodies:
                comment_id += 1
                comments.append(plan_check_comment(comment_id, body))
            routes[f"repos/{REPO}/issues/{issue}/comments?per_page=100&page=1"] = comments
        routes.update(extra_routes)
        self.write_routes(routes)

    def run_report(self, limit):
        self.clear_calls()
        code, out, err = self.run_cli("--limit", str(limit))
        self.assertEqual(code, 0, err)
        return json.loads(out)

    def called_routes(self, fragment):
        return [argv[2] for argv in self.calls() if fragment in argv[2]]

    def test_plan_check_reading_measured(self):
        commit = "a" * 40
        plan_text = (
            "See AGENTS.md. Edit ./scripts/x.py:12 and /scripts/x.py; read "
            f"https://github.com/{REPO}/blob/main/docs/a.md#L3, docs/adr/ and missing/file.py."
        )
        self.write_check_fixture(
            {
                10: [
                    f"## Plan check\n\nPlan file: `items/10/plan-x.md` at commit `{commit}`",
                    f"## Plan check\n\nPlan file: `items/10/plan-x.md`\nCommit: `{commit}`",
                ]
            },
            {
                tree_route(commit): {
                    "truncated": False,
                    "tree": [
                        blob_entry("items/10/plan-x.md", 400, "1" * 40),
                        blob_entry("AGENTS.md", 1000, "2" * 40),
                        blob_entry("scripts/x.py", 250, "3" * 40),
                        blob_entry("docs/a.md", 50, "4" * 40),
                        {"path": "docs/adr", "type": "tree", "sha": "5" * 40},
                    ],
                },
                blob_route("1" * 40): blob_payload(plan_text),
            },
        )
        rep = self.run_report(1)

        reading = rep["issues"][0]["plan_check_reading"]
        for record in reading["plan_checks"]:
            self.assertEqual(record["status"], "measured")
            self.assertIsNone(record["reason"])
            self.assertEqual(record["plan_path"], "items/10/plan-x.md")
            self.assertEqual(record["plan_commit"], commit)
            self.assertEqual(record["plan_bytes"], 400)
            self.assertEqual(record["cited_files"], ["AGENTS.md", "docs/a.md", "scripts/x.py"])
            self.assertEqual(record["cited_files_bytes"], 1300)
            self.assertEqual(record["required_reading_bytes"], 1700)
        self.assertEqual([r["comment_id"] for r in reading["plan_checks"]], [5001, 5002])
        self.assertEqual(reading["plan_check_rounds"], 2)
        self.assertEqual(reading["measured_checks"], 2)
        self.assertEqual(reading["required_reading_bytes_total"], 3400)
        self.assertEqual(len(self.called_routes("/git/trees/")), 1)
        self.assertEqual(len(self.called_routes("/git/blobs/")), 1)
        self.assertEqual(
            rep["summary"]["plan_check_reading"]["required_reading_bytes_per_check"],
            {"count": 2, "median": 1700.0, "p90": 1700.0, "mean": 1700.0, "min": 1700.0, "max": 1700.0},
        )

    def test_plan_check_reading_shared_blob(self):
        commits = ("a" * 40, "b" * 40)
        tree = {"truncated": False, "tree": [blob_entry("items/10/plan-x.md", 400, "1" * 40)]}
        self.write_check_fixture(
            {10: [f"## Plan check\n\n`items/10/plan-x.md` at `{c}`" for c in commits]},
            {
                tree_route(commits[0]): tree,
                tree_route(commits[1]): tree,
                blob_route("1" * 40): blob_payload("none"),
            },
        )
        rep = self.run_report(1)

        reading = rep["issues"][0]["plan_check_reading"]
        self.assertEqual(len(self.called_routes("/git/trees/")), 2)
        self.assertEqual(len(self.called_routes("/git/blobs/")), 1)
        for record in reading["plan_checks"]:
            self.assertEqual(record["status"], "measured")
            self.assertEqual(record["plan_bytes"], 400)
            self.assertEqual(record["cited_files"], [])
            self.assertEqual(record["cited_files_bytes"], 0)
            self.assertEqual(record["required_reading_bytes"], 400)
        self.assertEqual(reading["required_reading_bytes_total"], 800)

    def test_plan_check_reading_unresolved(self):
        sha = "c" * 40
        self.write_check_fixture(
            {
                10: [
                    "## Plan check\n\nBlocking findings: none",
                    f"## Plan check\n\n`items/10/plan-x.md` at `{'c' * 39}`",
                    f"## Plan check\n\nCommit: `{sha}`\n`items/10/plan-x.md`",
                    f"## Plan check\n\n`items/10/plan-x.md`\nBase: `{sha}`",
                ]
            },
            {},
        )
        rep = self.run_report(1)

        reading = rep["issues"][0]["plan_check_reading"]
        self.assertEqual([r["status"] for r in reading["plan_checks"]], ["unresolved"] * 4)
        self.assertEqual(
            [r["reason"] for r in reading["plan_checks"]],
            ["no_plan_file_and_commit_in_check_comment"] * 4,
        )
        for record in reading["plan_checks"]:
            for key in ("plan_path", "plan_commit", "plan_bytes", "cited_files", "cited_files_bytes", "required_reading_bytes"):
                self.assertIsNone(record[key], key)
        self.assertEqual(self.called_routes("/git/"), [])
        self.assertIsNone(reading["required_reading_bytes_total"])
        self.assertEqual(rep["summary"]["plan_check_reading"]["plan_checks_unresolved"], 4)

    def test_plan_check_reading_unavailable(self):
        commits = [str(i) * 40 for i in range(1, 7)]
        path = "items/10/plan-x.md"
        line_422 = "gh: Invalid object requested. SHA must identify a commit or a tree. (HTTP 422)\n"

        def tree(*entries, truncated=False):
            return {"truncated": truncated, "tree": list(entries)}

        self.write_check_fixture(
            {10 + i: [f"## Plan check\n\n`{path}` at `{c}`"] for i, c in enumerate(commits)},
            {
                # commits[0] has no route, so the fake gh answers HTTP 404.
                tree_route(commits[1]): {"__status__": 1, "stderr": line_422},
                tree_route(commits[2]): tree(blob_entry(path, 4, "a" * 40), truncated=True),
                tree_route(commits[3]): tree(blob_entry("AGENTS.md", 4, "b" * 40)),
                tree_route(commits[4]): tree(blob_entry(path, 4, "c" * 40)),
                tree_route(commits[5]): tree(blob_entry(path, 4, "d" * 40)),
                blob_route("d" * 40): blob_payload(b"\xff\xfe"),
            },
        )
        rep = self.run_report(6)

        records = [item["plan_check_reading"]["plan_checks"][0] for item in rep["issues"]]
        self.assertEqual(
            [r["reason"] for r in records],
            [
                "commit_not_found",
                "commit_not_found",
                "tree_truncated",
                "plan_file_not_in_tree",
                "plan_blob_not_found",
                "plan_file_not_utf8",
            ],
        )
        for record, commit in zip(records, commits):
            self.assertEqual(record["status"], "unavailable")
            self.assertEqual((record["plan_path"], record["plan_commit"]), (path, commit))
            for key in ("plan_bytes", "cited_files", "cited_files_bytes", "required_reading_bytes"):
                self.assertIsNone(record[key], key)
        self.assertEqual(rep["summary"]["plan_check_reading"]["plan_checks_unavailable"], 6)

    def test_plan_check_reading_malformed(self):
        commit = "a" * 40
        path = "items/10/plan-x.md"
        good_tree = {"truncated": False, "tree": [blob_entry(path, 4, "1" * 40)]}
        good_blob = blob_payload("none")
        line_422 = "gh: Invalid object requested. SHA must identify a commit or a tree. (HTTP 422)\n"
        cases = {
            "size": ({"truncated": False, "tree": [blob_entry(path, "10", "1" * 40)]}, good_blob),
            "truncated": ({"truncated": "no", "tree": good_tree["tree"]}, good_blob),
            "encoding": (good_tree, {**good_blob, "encoding": "utf-8"}),
            "content": (good_tree, {"encoding": "base64", "content": "!!"}),
            "sha": ({"truncated": False, "tree": [blob_entry(path, 4, "../1")]}, good_blob),
            "tree 500": ({"__status__": 1, "stderr": "gh: Server Error (HTTP 500)\n"}, good_blob),
            "blob 422": (good_tree, {"__status__": 1, "stderr": line_422}),
        }
        self.write_check_fixture({10: [f"## Plan check\n\n`{path}` at `{commit}`"]}, {})
        base_routes = json.loads((self.bin_dir / "routes.json").read_text(encoding="utf-8"))
        for name, (tree, blob) in cases.items():
            with self.subTest(name):
                self.write_routes({**base_routes, tree_route(commit): tree, blob_route("1" * 40): blob})
                code, out, err = self.run_cli("--limit", "1")
                self.assertEqual(code, 3, err)
                self.assertTrue(err.startswith("factory-baseline: error: "), err)
                self.assertEqual(out, "")

        comments_route = f"repos/{REPO}/issues/10/comments?per_page=100&page=1"
        for field in ("id", "created_at"):
            with self.subTest(f"comment without {field}"):
                comment = dict(base_routes[comments_route][0])
                del comment[field]
                self.write_routes({**base_routes, comments_route: [comment]})
                code, out, err = self.run_cli("--limit", "1")
                self.assertEqual(code, 3, err)
                self.assertTrue(err.startswith("factory-baseline: error: "), err)
                self.assertEqual(out, "")

    def test_plan_check_reading_keys_additive(self):
        self.write_plan_weight_fixture()
        rep = self.run_report(3)

        self.assert_plan_weight_report(rep)
        self.assertEqual(
            set(rep),
            {
                "schema", "repository", "revision", "requested_limit", "measured_pull_requests",
                "pull_request_selection_capped", "window", "summary", "pull_requests", "issues",
            },
        )
        self.assertEqual(
            set(rep["summary"]),
            {
                "timing", "hari_touches", "path_classes", "plan_weight", "codex_p0_p1_findings",
                "post_merge_escapes", "plan_check_reading", "per_layer_catch_rate",
            },
        )
        for item in rep["issues"]:
            self.assertEqual(
                set(item),
                {
                    "number", "prs", "prs_in_window_count", "issue_state", "issue_created_at",
                    "issue_closed_at", "latest_pr_merged_at", "item_window_lead_time_hours",
                    "item_closed_lead_time_hours", "hari_direct_comments",
                    "decision_or_approval_comments_by_hari", "decision_or_approval_comments_by_bot",
                    "decision_or_approval_comments_total", "hari_ready_for_agent_labels",
                    "hari_confirmation_thumbs_up", "total_hari_touches_across_issue_and_prs",
                    "plan_comments_count", "plan_revisions_recorded", "plan_checks_count",
                    "plan_files", "plan_file_bytes_total", "plan_file_bytes_unavailable_count",
                    "plan_check_reading",
                },
            )
            reading = item["plan_check_reading"]
            self.assertEqual(len(reading["plan_checks"]), item["plan_checks_count"])
        reading = {item["number"]: item for item in rep["issues"]}[10]["plan_check_reading"]
        self.assertEqual(len(reading["plan_checks"]), 1)
        self.assertEqual(reading["plan_checks"][0]["status"], "unresolved")

    @staticmethod
    def _cold_review_comment(comment_id, record, *, user=BOT_USER, association="MEMBER"):
        return {
            "id": comment_id,
            "user": user,
            "author_association": association,
            "created_at": "2026-12-01T11:00:00Z",
            "updated_at": "2026-12-01T11:00:00Z",
            "body": f"<!-- cold-review-record:v1 -->\n\n```json\n{json.dumps(record)}\n```",
        }

    # R1: protect window exhaustion states across limit, history length, and merge scan cap.
    def test_per_layer_window_exhaustion_states(self):
        routes = {}
        routes[f"repos/{REPO}/labels?per_page=100&page=1"] = []
        self.write_routes(routes)

        # (e) 0 PR merges, --limit 1.
        code, out, err = self.run_cli("--limit", "1")
        self.assertEqual(code, 0, err)
        per_e = json.loads(out)["summary"]["per_layer_catch_rate"]
        self.assertEqual(
            (per_e["pull_requests_read"], per_e["requested_limit"], per_e["window_exhausted"], per_e["window_gap_reason"]),
            (0, 1, True, "history_shorter_than_limit"),
        )
        layers_e = {row["layer"]: row for row in per_e["layers"]}
        self.assertEqual(layers_e["cold_review"]["measurement_status"], "unmeasured")
        self.assertIsNone(layers_e["cold_review"]["p0_p1_total"])
        self.assertEqual(
            (
                layers_e["codex_review"]["measurement_status"],
                layers_e["codex_review"]["p0_p1_total"],
                layers_e["codex_review"]["valid_findings_raised"],
                layers_e["codex_review"]["unique_valid_findings"],
                layers_e["codex_review"]["not_valid_answers"],
                layers_e["codex_review"]["other_or_no_reply"],
            ),
            ("partial", 0, 0, None, 0, 0),
        )

        # (a) 1 PR merge, --limit 1; (c) 1 PR merge, --limit 5.
        self.add_pr_merge(1)
        self.setup_minimal_pr_routes(routes, 1, pr_overrides={"head_ref": "other"})
        self.write_routes(routes)
        for limit, expected in (
            (1, (1, 1, False, None)),
            (5, (1, 5, True, "history_shorter_than_limit")),
        ):
            code, out, err = self.run_cli("--limit", str(limit))
            self.assertEqual(code, 0, err)
            per = json.loads(out)["summary"]["per_layer_catch_rate"]
            self.assertEqual(
                (per["pull_requests_read"], per["requested_limit"], per["window_exhausted"], per["window_gap_reason"]),
                expected,
            )

        # (b) 2 PR merges, --limit 1.
        self.add_pr_merge(2)
        self.setup_minimal_pr_routes(routes, 2, pr_overrides={"head_ref": "other"})
        self.write_routes(routes)
        code, out, err = self.run_cli("--limit", "1")
        self.assertEqual(code, 0, err)
        per_b = json.loads(out)["summary"]["per_layer_catch_rate"]
        self.assertEqual(
            (per_b["pull_requests_read"], per_b["requested_limit"], per_b["window_exhausted"], per_b["window_gap_reason"]),
            (1, 1, True, "limit_cap_reached"),
        )

        # (d) and (f): 1 PR merge + 199 non-PR merges in a dedicated repo.
        scan_repo = self.root / "scan_cap_repo"
        scan_repo.mkdir()

        def git_scan(*args):
            return subprocess.run(["git", *args], cwd=scan_repo, capture_output=True, text=True, check=True)

        git_scan("init", "--initial-branch=main")
        git_scan("config", "user.name", "haripraghash-bot")
        git_scan("config", "user.email", "303996504+haripraghash-bot@users.noreply.github.com")
        (scan_repo / "README.md").write_text("init\n", encoding="utf-8")
        git_scan("add", "README.md")
        git_scan("commit", "-m", "Initial")

        git_scan("checkout", "-b", "pr-1", "main")
        (scan_repo / "a.txt").write_text("pr1\n", encoding="utf-8")
        git_scan("add", "a.txt")
        git_scan("commit", "-m", "PR 1")
        git_scan("checkout", "main")
        git_scan("merge", "--no-ff", "pr-1", "-m", "Merge pull request #1 from collaborationwithothers/pr-1")
        git_scan("branch", "-d", "pr-1")

        # Create 199 non-PR merges efficiently using commit-tree on main.
        head_sha = git_scan("rev-parse", "HEAD").stdout.strip()
        tree_sha = git_scan("rev-parse", "HEAD^{tree}").stdout.strip()
        for idx in range(199):
            side = git_scan("commit-tree", tree_sha, "-p", head_sha, "-m", f"Side {idx}").stdout.strip()
            head_sha = git_scan(
                "commit-tree", tree_sha, "-p", head_sha, "-p", side, "-m", f"Merge branch 'nonpr-{idx}'"
            ).stdout.strip()
        git_scan("update-ref", "refs/heads/main", head_sha)

        routes_scan = {}
        self.setup_minimal_pr_routes(routes_scan, 1, pr_overrides={"head_ref": "other"})
        self.write_routes(routes_scan)
        for limit, expected in (
            (2, (1, 2, True, "selection_scan_capped")),
            (1, (1, 1, True, "limit_cap_reached")),
        ):
            code, out, err = self.run_cli("--limit", str(limit), cwd=scan_repo)
            self.assertEqual(code, 0, err)
            per = json.loads(out)["summary"]["per_layer_catch_rate"]
            self.assertEqual(
                (per["pull_requests_read"], per["requested_limit"], per["window_exhausted"], per["window_gap_reason"]),
                expected,
            )

    # R2: protect Codex per-finding extraction, ordering, reply precedence, and fail-closed validation.
    def test_per_layer_codex_finding_records_and_validation(self):
        self.add_pr_merge(1)
        routes = {}
        review_comments = [
            {
                "id": 20, "in_reply_to_id": None, "user": CODEX_USER,
                "author_association": "NONE", "created_at": "2026-12-01T02:00:00Z",
                "commit_id": "bbb2222", "line": 42, "path": "scripts/b.py",
                "body": "![P1 Badge] Finding 20",
            },
            {
                "id": 21, "in_reply_to_id": 20, "user": BOT_USER,
                "author_association": "MEMBER", "created_at": "2026-12-01T02:05:00Z",
                "body": "Not valid: ok",
            },
            {
                "id": 10, "in_reply_to_id": None, "user": CODEX_USER,
                "author_association": "NONE", "created_at": "2026-12-01T01:00:00Z",
                "original_commit_id": "aaa1111", "commit_id": "zzz9999",
                "original_line": 15, "line": 99, "path": "scripts/a.py",
                "body": "![P0 Badge] ![P1 Badge] Finding 10",
            },
            {
                "id": 11, "in_reply_to_id": 10, "user": BOT_USER,
                "author_association": "MEMBER", "created_at": "2026-12-01T01:05:00Z",
                "body": "Not valid: no",
            },
            {
                "id": 12, "in_reply_to_id": 10, "user": BOT_USER,
                "author_association": "MEMBER", "created_at": "2026-12-01T01:10:00Z",
                "body": "Fixed in `abcdef1`.",
            },
            {
                "id": 30, "in_reply_to_id": None, "user": CODEX_USER,
                "author_association": "NONE", "created_at": "2026-12-01T03:00:00Z",
                "body": "![P1 Badge] Finding 30",
            },
            {
                "id": 31, "in_reply_to_id": 30, "user": UNTRUSTED_USER,
                "author_association": "NONE", "created_at": "2026-12-01T03:05:00Z",
                "body": "Fixed in `9999999`.",
            },
            {
                "id": 32, "in_reply_to_id": 30, "user": BOT_USER,
                "author_association": "MEMBER", "created_at": "2026-12-01T03:10:00Z",
                "body": "Fixed in abcdef1",
            },
            {
                "id": 40, "in_reply_to_id": None, "user": CODEX_USER,
                "author_association": "NONE", "created_at": "2026-12-01T04:00:00Z",
                "original_commit_id": "ccc3333", "original_line": 8, "path": "scripts/c.py",
                "body": "<!-- codex-security-review-finding:v1 -->\n![P1 Badge] Finding 40",
            },
            {
                "id": 41, "in_reply_to_id": 40, "user": BOT_USER,
                "author_association": "MEMBER", "created_at": "2026-12-01T04:05:00Z",
                "body": "Fixed in `1234567`.",
            },
            {
                "id": 50, "in_reply_to_id": None, "user": CODEX_USER,
                "author_association": "NONE", "created_at": "2026-12-01T05:00:00Z",
                "body": "<!-- codex-security-review-finding:v1 -->\n![P2 Badge] Finding 50",
            },
        ]
        self.setup_minimal_pr_routes(
            routes,
            1,
            pr_overrides={"head_ref": "claude/10-work"},
            review_comments=review_comments,
        )
        routes[f"repos/{REPO}/issues/10"] = issue_payload(10)
        routes[f"repos/{REPO}/issues/10/comments?per_page=100&page=1"] = []
        routes[f"repos/{REPO}/issues/10/events?per_page=100&page=1"] = []
        self.write_routes(routes)

        code, out, err = self.run_cli("--limit", "1")
        self.assertEqual(code, 0, err)
        findings = json.loads(out)["summary"]["per_layer_catch_rate"]["findings"]
        self.assertEqual(len(findings), 4)
        self.assertEqual([f["comment_id"] for f in findings], [10, 20, 30, 40])
        for f in findings:
            self.assertEqual((f["pull_request"], f["issue"], f["layer"]), (1, 10, "codex_review"))

        reason = "no_machine_readable_peer_finding_records_with_cross_layer_id"
        expected_tuples = {
            10: ("P0", None, None, None, "aaa1111", "scripts/a.py", 15, None, "fixed", True, None, reason),
            20: ("P1", None, None, None, "bbb2222", "scripts/b.py", 42, None, "not_valid", False, None, reason),
            30: ("P1", None, None, None, None, None, None, None, "other_or_no_reply", None, None, reason),
            40: ("P1", None, None, None, "ccc3333", "scripts/c.py", 8, None, "fixed", True, None, reason),
        }
        for f in findings:
            actual = (
                f["severity"], f["round"], f["mode"], f["staged"], f["revision"], f["path"],
                f["line"], f["removed_line"], f["disposition"], f["valid"],
                f["also_raised_by_other_layer"], f["cross_layer_reason"],
            )
            self.assertEqual(actual, expected_tuples[f["comment_id"]], f["comment_id"])

        # (b) 5 malformed-root cases.
        valid_root = {
            "id": 99, "in_reply_to_id": None, "user": CODEX_USER,
            "author_association": "NONE", "created_at": "2026-12-01T01:00:00Z",
            "body": "![P1 Badge] Bad root",
        }
        malformed_cases = {
            "missing created_at": {k: v for k, v in valid_root.items() if k != "created_at"},
            "original_commit_id=123": {**valid_root, "original_commit_id": 123},
            "path=123": {**valid_root, "path": 123},
            "original_line=True": {**valid_root, "original_line": True},
            "line='42'": {**valid_root, "line": "42"},
        }
        comments_route = f"repos/{REPO}/pulls/1/comments?per_page=100&page=1"
        for name, bad_root in malformed_cases.items():
            with self.subTest(name):
                self.write_routes({**routes, comments_route: [bad_root]})
                code, out, err = self.run_cli("--limit", "1")
                self.assertEqual(code, 3, (name, err))
                self.assertTrue(err.startswith("factory-baseline: error: "), err)
                self.assertEqual(out, "")

    # R3: protect cold-review-record-v1 parsing, instrumentation counts, and fail-closed validation.
    def test_per_layer_cold_review_records_and_validation(self):
        self.add_pr_merge(1)
        self.add_pr_merge(2)
        sha1 = "a" * 40
        sha2 = "b" * 40
        routes = {}
        r1_record = {
            "schema": "cold-review-record-v1",
            "pull_request": 1,
            "round": 1,
            "mode": "comprehensive",
            "reviewed_revision": sha1,
            "staged": True,
            "p0_p1_count": 2,
            "findings": [
                {"severity": "P0", "path": "scripts/x.py", "line": 10, "removed_line": False, "text": "p0"},
                {"severity": "P2", "path": "scripts/z.py", "line": 20, "removed_line": True, "text": "p2"},
                {"severity": "P1", "path": "scripts/y.py", "line": 30, "removed_line": True, "text": "p1"},
            ],
        }
        r2_record = {
            "schema": "cold-review-record-v1",
            "pull_request": 1,
            "round": 2,
            "mode": "focused",
            "reviewed_revision": sha2,
            "staged": False,
            "p0_p1_count": 0,
            "findings": [],
        }
        untrusted_record = {
            "schema": "cold-review-record-v1",
            "pull_request": 2,
            "round": 1,
            "mode": "comprehensive",
            "reviewed_revision": sha2,
            "staged": False,
            "p0_p1_count": 1,
            "findings": [{"severity": "P0", "path": "scripts/u.py", "line": 1, "removed_line": False}],
        }
        self.setup_minimal_pr_routes(
            routes,
            1,
            pr_overrides={"head_ref": "claude/10-work"},
            issue_comments=[
                self._cold_review_comment(302, r2_record),
                self._cold_review_comment(301, r1_record),
            ],
        )
        self.setup_minimal_pr_routes(
            routes,
            2,
            pr_overrides={"head_ref": "other"},
            issue_comments=[
                self._cold_review_comment(401, untrusted_record, user=UNTRUSTED_USER, association="NONE"),
            ],
        )
        routes[f"repos/{REPO}/issues/10"] = issue_payload(10)
        routes[f"repos/{REPO}/issues/10/comments?per_page=100&page=1"] = []
        routes[f"repos/{REPO}/issues/10/events?per_page=100&page=1"] = []
        self.write_routes(routes)

        code, out, err = self.run_cli("--limit", "2")
        self.assertEqual(code, 0, err)
        per = json.loads(out)["summary"]["per_layer_catch_rate"]
        self.assertEqual(
            per["cold_review_instrumentation"],
            {
                "instrumented_pull_requests": 1,
                "pre_feature_uninstrumented": 0,
                "post_feature_instrumented_pull_requests": 1,
                "uninstrumented_pull_requests": 1,
                "rounds_recorded": 2,
                "rounds_with_p0_p1": 1,
                "rounds_clean": 1,
                "p0_p1_findings_recorded": 2,
                "pre_feature_p0_p1_findings": 0,
                "post_feature_p0_p1_findings": 2,
                "dispositions_recorded": 0,
                "p0_p1_fixed": 0,
                "p0_p1_not_valid": 0,
                "p0_p1_undisposed": 2,
            },
        )
        self.assertEqual(len(per["findings"]), 2)
        self.assertEqual([f["severity"] for f in per["findings"]], ["P0", "P1"])
        for f in per["findings"]:
            self.assertEqual(
                (
                    f["pull_request"], f["issue"], f["comment_id"], f["layer"], f["round"],
                    f["mode"], f["staged"], f["revision"], f["disposition"], f["valid"],
                    f["fix_commit"], f["also_raised_by_other_layer"], f["cross_layer_reason"],
                ),
                (
                    1, 10, 301, "cold_review", 1, "comprehensive", True, sha1,
                    None, None, None, None, "cold_review_record_has_no_disposition_or_cross_layer_id",
                ),
            )
        cold_row = {row["layer"]: row for row in per["layers"]}["cold_review"]
        self.assertEqual(
            (
                cold_row["measurement_status"],
                cold_row["p0_p1_total"],
                cold_row["valid_findings_raised"],
                cold_row["unique_valid_findings"],
                cold_row["not_valid_answers"],
                cold_row["other_or_no_reply"],
            ),
            ("partial", 2, 0, None, 0, 2),
        )
        self.assertEqual(
            cold_row["reason"],
            "unique_valid_findings_unmeasured: post-feature cold-review dispositions are measured from "
            "cold-review-disposition-v1 comments, author not_valid answers are unconfirmed disputes rather "
            "than confirmed false alarms, and unique_valid_findings stays null without cross-layer finding IDs",
        )

        # (b) 6 malformed cold-review-record-v1 cases.
        pr1_comments_route = f"repos/{REPO}/issues/1/comments?per_page=100&page=1"
        base_good = {
            "schema": "cold-review-record-v1",
            "pull_request": 1,
            "round": 1,
            "mode": "comprehensive",
            "reviewed_revision": sha1,
            "staged": False,
            "p0_p1_count": 1,
            "findings": [{"severity": "P0", "path": "scripts/x.py", "line": 1, "removed_line": False}],
        }
        bad_json_comment = {
            "id": 901,
            "user": BOT_USER,
            "author_association": "MEMBER",
            "created_at": "2026-12-01T11:00:00Z",
            "updated_at": "2026-12-01T11:00:00Z",
            "body": "<!-- cold-review-record:v1 -->\n```json\n{not-json\n```",
        }
        malformed_cases = {
            "bad json": [bad_json_comment],
            "pull_request mismatch": [self._cold_review_comment(902, {**base_good, "pull_request": 99})],
            "duplicate round": [
                self._cold_review_comment(903, base_good),
                self._cold_review_comment(904, base_good),
            ],
            "p0_p1_count mismatch": [self._cold_review_comment(905, {**base_good, "p0_p1_count": 0})],
            "line=True": [
                self._cold_review_comment(
                    906,
                    {
                        **base_good,
                        "findings": [{"severity": "P0", "path": "scripts/x.py", "line": True, "removed_line": False}],
                    },
                )
            ],
            "non-40-hex reviewed_revision": [
                self._cold_review_comment(907, {**base_good, "reviewed_revision": "abc123"})
            ],
        }
        for name, bad_comments in malformed_cases.items():
            with self.subTest(name):
                self.write_routes({**routes, pr1_comments_route: bad_comments})
                code, out, err = self.run_cli("--limit", "2")
                self.assertEqual(code, 3, (name, err))
                self.assertTrue(err.startswith("factory-baseline: error: "), err)
                self.assertEqual(out, "")

    # R4: protect plan_check_rounds classification and reconciliation with plan_check_reading.
    def test_per_layer_plan_check_rounds_classification(self):
        self.write_check_fixture(
            {
                10: [
                    "## Plan check\n\nBlocking findings:\n\n- Something",
                    "## Plan check\n\nBlocking findings: none",
                ],
                11: [
                    "## Plan check\n\n### Blocking findings:\n\n- Another",
                    "## Plan check\n\nNo findings header here",
                ],
            },
            {},
        )
        # Append an untrusted NONE ## Plan check comment on issue #11.
        routes = json.loads((self.bin_dir / "routes.json").read_text(encoding="utf-8"))
        c_route = f"repos/{REPO}/issues/11/comments?per_page=100&page=1"
        routes[c_route].append({
            "id": 9999,
            "user": UNTRUSTED_USER,
            "author_association": "NONE",
            "created_at": "2026-12-01T12:00:00Z",
            "updated_at": "2026-12-01T12:00:00Z",
            "body": "## Plan check\n\nBlocking findings: none",
        })
        self.write_routes(routes)

        rep = self.run_report(2)
        per = rep["summary"]["per_layer_catch_rate"]
        self.assertEqual(
            per["plan_check_rounds"],
            {
                "linked_issues_with_plan_checks": 2,
                "rounds_total": 4,
                "rounds_with_blocking_findings": 2,
                "rounds_clean": 1,
                "rounds_unclassified": 1,
            },
        )
        self.assertEqual(rep["summary"]["plan_check_reading"]["plan_checks_total"], 4)
        self.assertEqual(rep["summary"]["plan_check_reading"]["items_with_plan_checks"], 2)
        plan_row = {row["layer"]: row for row in per["layers"]}["plan_check"]
        self.assertEqual(plan_row["measurement_status"], "partial")
        for key in ("p0_p1_total", "valid_findings_raised", "unique_valid_findings", "not_valid_answers", "other_or_no_reply"):
            self.assertIsNone(plan_row[key], key)
        self.assertEqual(
            plan_row["reason"],
            "rounds_only_no_p0_p1_schema: plan_check_rounds counts clean vs blocking-findings Plan check "
            "comments on linked issues, but Blocking findings lists mix open questions and defects without "
            "P0/P1 severity, Fixed-in/Not-valid disposition threads, or PR-revision finding IDs",
        )

    # R5, R6: protect layer ordering, null conventions, reconciliation invariants, and zero new REST routes.
    def test_per_layer_summary_nulls_invariants_and_no_extra_routes(self):
        # Run A: 2 PRs (PR #1 linked to #10 with 1 cold_review P1 + 1 fixed Codex P0 + 1 Not valid Codex P1;
        # PR #2 unlinked with 1 other_or_no_reply Codex P1).
        self.add_pr_merge(1)
        self.add_pr_merge(2)
        sha1 = "c" * 40
        routes_a = {}
        self.setup_minimal_pr_routes(
            routes_a,
            1,
            pr_overrides={"head_ref": "claude/10-a"},
            issue_comments=[
                self._cold_review_comment(
                    1001,
                    {
                        "schema": "cold-review-record-v1",
                        "pull_request": 1,
                        "round": 1,
                        "mode": "comprehensive",
                        "reviewed_revision": sha1,
                        "staged": False,
                        "p0_p1_count": 1,
                        "findings": [{"severity": "P1", "path": "scripts/f.py", "line": 5, "removed_line": False}],
                    },
                )
            ],
            review_comments=[
                {
                    "id": 1101, "in_reply_to_id": None, "user": CODEX_USER,
                    "author_association": "NONE", "created_at": "2026-12-01T01:00:00Z",
                    "body": "![P0 Badge] Bug A",
                },
                {
                    "id": 1102, "in_reply_to_id": 1101, "user": BOT_USER,
                    "author_association": "MEMBER", "created_at": "2026-12-01T01:05:00Z",
                    "body": "Fixed in `1111111`.",
                },
                {
                    "id": 1103, "in_reply_to_id": None, "user": CODEX_USER,
                    "author_association": "NONE", "created_at": "2026-12-01T02:00:00Z",
                    "body": "![P1 Badge] Bug B",
                },
                {
                    "id": 1104, "in_reply_to_id": 1103, "user": BOT_USER,
                    "author_association": "MEMBER", "created_at": "2026-12-01T02:05:00Z",
                    "body": "Not valid: intentional.",
                },
            ],
        )
        self.setup_minimal_pr_routes(
            routes_a,
            2,
            pr_overrides={"head_ref": "other"},
            review_comments=[
                {
                    "id": 2101, "in_reply_to_id": None, "user": CODEX_USER,
                    "author_association": "NONE", "created_at": "2026-12-01T03:00:00Z",
                    "body": "![P1 Badge] Bug C",
                },
            ],
        )
        routes_a[f"repos/{REPO}/issues/10"] = issue_payload(10)
        routes_a[f"repos/{REPO}/issues/10/comments?per_page=100&page=1"] = []
        routes_a[f"repos/{REPO}/issues/10/events?per_page=100&page=1"] = []
        self.write_routes(routes_a)

        rep_a = self.run_report(2)
        self.assertEqual(rep_a["schema"], "factory-baseline-v1")
        per_a = rep_a["summary"]["per_layer_catch_rate"]
        self.assertEqual(per_a["linked_issues_read"], 1)
        self.assertEqual(
            [row["layer"] for row in per_a["layers"]],
            ["plan_check", "control_session_check", "cold_review", "codex_review", "ci", "merge_gate"],
        )
        layers_a = {row["layer"]: row for row in per_a["layers"]}
        self.assertEqual(
            (
                layers_a["cold_review"]["measurement_status"],
                layers_a["cold_review"]["p0_p1_total"],
                layers_a["cold_review"]["valid_findings_raised"],
                layers_a["cold_review"]["unique_valid_findings"],
                layers_a["cold_review"]["not_valid_answers"],
                layers_a["cold_review"]["other_or_no_reply"],
            ),
            ("partial", 1, 0, None, 0, 1),
        )
        self.assertEqual(
            layers_a["cold_review"]["reason"],
            "unique_valid_findings_unmeasured: post-feature cold-review dispositions are measured from "
            "cold-review-disposition-v1 comments, author not_valid answers are unconfirmed disputes rather "
            "than confirmed false alarms, and unique_valid_findings stays null without cross-layer finding IDs",
        )
        self.assertEqual(layers_a["codex_review"]["measurement_status"], "partial")
        self.assertEqual(layers_a["codex_review"]["p0_p1_total"], 3)
        self.assertEqual(layers_a["codex_review"]["valid_findings_raised"], 1)
        self.assertIsNone(layers_a["codex_review"]["unique_valid_findings"])
        self.assertEqual(layers_a["codex_review"]["not_valid_answers"], 1)
        self.assertEqual(layers_a["codex_review"]["other_or_no_reply"], 1)
        for name in ("control_session_check", "ci", "merge_gate"):
            self.assertEqual(layers_a[name]["measurement_status"], "unmeasured")
            for k in ("p0_p1_total", "valid_findings_raised", "unique_valid_findings", "not_valid_answers", "other_or_no_reply"):
                self.assertIsNone(layers_a[name][k])

        # Verify PR #1 findings come after PR #2 findings (newest-merge-first), and cold_review precedes codex_review within PR #1.
        self.assertEqual(
            [(f["pull_request"], f["layer"], f["comment_id"]) for f in per_a["findings"]],
            [(2, "codex_review", 2101), (1, "cold_review", 1001), (1, "codex_review", 1101), (1, "codex_review", 1103)],
        )

        # Verify no extra REST routes, graphql, or --paginate.
        flat_args = [arg for call in self.calls() for arg in call]
        for forbidden in ("check-runs", "actions/runs", "graphql", "--paginate"):
            self.assertFalse(any(forbidden in arg for arg in flat_args), forbidden)

        # Run B: 1 PR with 0 cold-review-record-v1 comments and 0 Codex findings.
        routes_b = {}
        self.setup_minimal_pr_routes(routes_b, 2, pr_overrides={"head_ref": "other"})
        self.write_routes(routes_b)
        rep_b = self.run_report(1)
        layers_b = {row["layer"]: row for row in rep_b["summary"]["per_layer_catch_rate"]["layers"]}
        self.assertEqual(layers_b["cold_review"]["measurement_status"], "unmeasured")
        self.assertIsNone(layers_b["cold_review"]["p0_p1_total"])
        self.assertEqual(layers_b["codex_review"]["valid_findings_raised"], 0)
        self.assertIsNone(layers_b["codex_review"]["unique_valid_findings"])

    # R7: protect ASCII-only markdown section ordering, summary bullets, and table rows.
    def test_per_layer_markdown_output(self):
        # Run 1: 2 PR merges, --limit 1 --format markdown, newest PR unlinked with 1 cold_review P0 + 1 fixed Codex P1 + 1 Not valid Codex P1.
        self.add_pr_merge(1)
        self.add_pr_merge(2)
        sha2 = "d" * 40
        routes_1 = {}
        self.setup_minimal_pr_routes(
            routes_1,
            2,
            pr_overrides={"head_ref": "other"},
            issue_comments=[
                self._cold_review_comment(
                    2001,
                    {
                        "schema": "cold-review-record-v1",
                        "pull_request": 2,
                        "round": 1,
                        "mode": "comprehensive",
                        "reviewed_revision": sha2,
                        "staged": False,
                        "p0_p1_count": 1,
                        "findings": [{"severity": "P0", "path": "scripts/g.py", "line": 12, "removed_line": False}],
                    },
                )
            ],
            review_comments=[
                {
                    "id": 2201, "in_reply_to_id": None, "user": CODEX_USER,
                    "author_association": "NONE", "created_at": "2026-12-01T01:00:00Z",
                    "body": "![P1 Badge] Fixable",
                },
                {
                    "id": 2202, "in_reply_to_id": 2201, "user": BOT_USER,
                    "author_association": "MEMBER", "created_at": "2026-12-01T01:05:00Z",
                    "body": "Fixed in `2222222`.",
                },
                {
                    "id": 2203, "in_reply_to_id": None, "user": CODEX_USER,
                    "author_association": "NONE", "created_at": "2026-12-01T02:00:00Z",
                    "body": "![P1 Badge] Disputed",
                },
                {
                    "id": 2204, "in_reply_to_id": 2203, "user": BOT_USER,
                    "author_association": "MEMBER", "created_at": "2026-12-01T02:05:00Z",
                    "body": "Not valid: false positive.",
                },
            ],
        )
        self.write_routes(routes_1)
        init_sha = self._git("rev-list", "--max-parents=0", "HEAD").stdout.strip()
        code, out1, err1 = self.run_cli("--limit", "1", "--format", "markdown")
        self.assertEqual(code, 0, err1)
        self.assertTrue(out1.isascii())
        idx_per_layer = out1.index("## Per-layer catch rate")
        self.assertGreater(idx_per_layer, out1.index("## Codex P0/P1 findings and dispositions"))
        self.assertLess(idx_per_layer, out1.index("## Repo-wide post_merge_escapes"))
        self.assertIn(
            "- Pull requests read: `1` (requested `1`, linked issues `0`, window exhausted `true`, gap `limit_cap_reached`)\n"
            f"- Cold-review disposition cutoff: `{init_sha}`\n",
            out1,
        )
        self.assertIn(
            "- Cold-review instrumentation: `1` instrumented PRs (`0` pre-feature, `1` post-feature, `0` uninstrumented), `1` rounds (`1` with P0/P1, `0` clean), `1` P0/P1 findings (`0` pre-feature, `1` post-feature), `0` post-feature dispositions (`0` fixed, `0` not valid, `1` undisposed)",
            out1,
        )
        self.assertIn(
            "- Plan-check rounds (linked issues): `0` rounds across `0` issues (`0` with blocking findings, `0` clean, `0` unclassified)",
            out1,
        )
        self.assertIn("| cold_review | partial | 1 | 0 | null | 0 | 1 |", out1)
        self.assertIn("| codex_review | partial | 2 | 1 | null | 1 | 0 |", out1)
        self.assertIn("| control_session_check | unmeasured | null | null | null | null | null |", out1)

        # Run 1b: same PR #2 with 1 fixed cold-review disposition.
        routes_1b = dict(routes_1)
        routes_1b[f"repos/{REPO}/issues/2/comments?per_page=100&page=1"] = [
            *routes_1[f"repos/{REPO}/issues/2/comments?per_page=100&page=1"],
            self._disposition_comment(
                2002,
                {
                    "schema": "cold-review-disposition-v1",
                    "pull_request": 2,
                    "round": 1,
                    "finding_index": 1,
                    "disposition": "fixed",
                    "fix_commit": "e" * 40,
                    "reason": None,
                },
            ),
        ]
        self.write_routes(routes_1b)
        code, out1b, err1b = self.run_cli("--limit", "1", "--format", "markdown")
        self.assertEqual(code, 0, err1b)
        self.assertTrue(out1b.isascii())
        self.assertIn(
            "- Pull requests read: `1` (requested `1`, linked issues `0`, window exhausted `true`, gap `limit_cap_reached`)\n"
            f"- Cold-review disposition cutoff: `{init_sha}`\n",
            out1b,
        )
        self.assertIn(
            "- Cold-review instrumentation: `1` instrumented PRs (`0` pre-feature, `1` post-feature, `0` uninstrumented), `1` rounds (`1` with P0/P1, `0` clean), `1` P0/P1 findings (`0` pre-feature, `1` post-feature), `1` post-feature dispositions (`1` fixed, `0` not valid, `0` undisposed)",
            out1b,
        )
        self.assertIn("| cold_review | partial | 1 | 1 | null | 0 | 0 |", out1b)

        # Run 2: fresh repo with 1 PR linked to #10 having 1 clean ## Plan check, window_gap_reason=None, 0 instrumented PRs.
        repo2 = self.root / "md_repo2"
        repo2.mkdir()

        def git2(*args):
            return subprocess.run(["git", *args], cwd=repo2, capture_output=True, text=True, check=True)

        git2("init", "--initial-branch=main")
        git2("config", "user.name", "haripraghash-bot")
        git2("config", "user.email", "303996504+haripraghash-bot@users.noreply.github.com")
        (repo2 / "README.md").write_text("init\n", encoding="utf-8")
        git2("add", "README.md")
        git2("commit", "-m", "Initial")
        repo2_init_sha = git2("rev-list", "--max-parents=0", "HEAD").stdout.strip()
        git2("checkout", "-b", "claude/10-a", "main")
        (repo2 / "a.txt").write_text("a\n", encoding="utf-8")
        git2("add", "a.txt")
        git2("commit", "-m", "Work")
        git2("checkout", "main")
        git2("merge", "--no-ff", "claude/10-a", "-m", "Merge pull request #1 from collaborationwithothers/claude/10-a")

        routes_2 = {}
        self.setup_minimal_pr_routes(routes_2, 1, pr_overrides={"head_ref": "claude/10-a"})
        routes_2[f"repos/{REPO}/issues/10"] = issue_payload(10)
        routes_2[f"repos/{REPO}/issues/10/comments?per_page=100&page=1"] = [
            plan_check_comment(6001, "## Plan check\n\nBlocking findings: none"),
        ]
        routes_2[f"repos/{REPO}/issues/10/events?per_page=100&page=1"] = []
        self.write_routes(routes_2)

        code, out2, err2 = self.run_cli("--limit", "1", "--format", "markdown", cwd=repo2)
        self.assertEqual(code, 0, err2)
        self.assertTrue(out2.isascii())
        self.assertIn(
            "- Pull requests read: `1` (requested `1`, linked issues `1`, window exhausted `false`, gap `none`)\n"
            f"- Cold-review disposition cutoff: `{repo2_init_sha}`\n",
            out2,
        )
        self.assertIn("| cold_review | unmeasured | null |", out2)
        self.assertIn(
            "- Plan-check rounds (linked issues): `1` rounds across `1` issues (`0` with blocking findings, `1` clean, `0` unclassified)",
            out2,
        )

    def _disposition_comment(self, comment_id, record, user=BOT_USER, association="MEMBER"):
        return {
            "id": comment_id,
            "user": user,
            "author_association": association,
            "created_at": "2026-12-01T11:30:00Z",
            "updated_at": "2026-12-01T11:30:00Z",
            "body": f"<!-- cold-review-disposition:v1 -->\nsummary\n\n```json\n{json.dumps(record)}\n```\n",
        }

    # R3: protect fail-closed cold-review-disposition-v1 parsing and untrusted/Codex filtering.
    def test_per_layer_cold_review_dispositions_validation(self):
        self.add_pr_merge(1)
        sha1 = "a" * 40
        fix_sha = "b" * 40
        r1_record = {
            "schema": "cold-review-record-v1",
            "pull_request": 1,
            "round": 1,
            "mode": "comprehensive",
            "reviewed_revision": sha1,
            "staged": False,
            "p0_p1_count": 2,
            "findings": [
                {"severity": "P0", "path": "scripts/x.py", "line": 10, "removed_line": False},
                {"severity": "P2", "path": "scripts/z.py", "line": 20, "removed_line": False},
                {"severity": "P1", "path": "scripts/y.py", "line": 30, "removed_line": False},
            ],
        }
        r1_comment = self._cold_review_comment(301, r1_record)
        base_disp = {
            "schema": "cold-review-disposition-v1",
            "pull_request": 1,
            "round": 1,
            "finding_index": 1,
            "disposition": "fixed",
            "fix_commit": fix_sha,
            "reason": None,
        }
        routes = {}
        self.setup_minimal_pr_routes(
            routes,
            1,
            pr_overrides={"head_ref": "other"},
            issue_comments=[
                r1_comment,
                self._disposition_comment(401, base_disp, user=UNTRUSTED_USER, association="NONE"),
                {
                    "id": 402,
                    "user": CODEX_USER,
                    "author_association": "NONE",
                    "created_at": "2026-12-01T11:30:00Z",
                    "updated_at": "2026-12-01T11:30:00Z",
                    "body": "<!-- cold-review-disposition:v1 -->\nnot valid json",
                },
                {
                    "id": 403,
                    "user": CODEX_USER,
                    "author_association": "MEMBER",
                    "created_at": "2026-12-01T11:31:00Z",
                    "updated_at": "2026-12-01T11:31:00Z",
                    "body": "<!-- cold-review-disposition:v1 -->\n```json\n{bad\n```",
                },
            ],
        )
        self.write_routes(routes)
        code, out, err = self.run_cli("--limit", "1")
        self.assertEqual(code, 0, err)
        per = json.loads(out)["summary"]["per_layer_catch_rate"]
        self.assertEqual(per["cold_review_instrumentation"]["dispositions_recorded"], 0)
        self.assertEqual(per["cold_review_instrumentation"]["p0_p1_undisposed"], 2)

        pr1_comments_route = f"repos/{REPO}/issues/1/comments?per_page=100&page=1"
        bad_json_comment = {
            "id": 901,
            "user": BOT_USER,
            "author_association": "MEMBER",
            "created_at": "2026-12-01T11:30:00Z",
            "updated_at": "2026-12-01T11:30:00Z",
            "body": "<!-- cold-review-disposition:v1 -->\n```json\n{not-json\n```",
        }
        missing_json_comment = {
            "id": 902,
            "user": BOT_USER,
            "author_association": "MEMBER",
            "created_at": "2026-12-01T11:30:00Z",
            "updated_at": "2026-12-01T11:30:00Z",
            "body": "<!-- cold-review-disposition:v1 -->\nno json block",
        }
        malformed_cases = {
            "missing json block": [r1_comment, missing_json_comment],
            "bad json": [r1_comment, bad_json_comment],
            "wrong schema": [r1_comment, self._disposition_comment(903, {**base_disp, "schema": "other"})],
            "pull_request mismatch": [r1_comment, self._disposition_comment(904, {**base_disp, "pull_request": 99})],
            "unknown round": [r1_comment, self._disposition_comment(905, {**base_disp, "round": 2})],
            "finding_index=0": [r1_comment, self._disposition_comment(906, {**base_disp, "finding_index": 0})],
            "finding_index=True": [r1_comment, self._disposition_comment(907, {**base_disp, "finding_index": True})],
            "finding_index > p0_p1_count": [r1_comment, self._disposition_comment(908, {**base_disp, "finding_index": 3})],
            "duplicate (round, finding_index)": [
                r1_comment,
                self._disposition_comment(909, base_disp),
                self._disposition_comment(910, {**base_disp, "disposition": "not_valid", "fix_commit": None}),
            ],
            "invalid disposition": [r1_comment, self._disposition_comment(911, {**base_disp, "disposition": "deferred"})],
            "fixed non-40-hex fix_commit": [r1_comment, self._disposition_comment(912, {**base_disp, "fix_commit": "abc123"})],
            "fixed uppercase fix_commit": [r1_comment, self._disposition_comment(913, {**base_disp, "fix_commit": "B" * 40})],
            "not_valid non-null fix_commit": [
                r1_comment,
                self._disposition_comment(914, {**base_disp, "disposition": "not_valid", "fix_commit": fix_sha}),
            ],
            "non-string reason": [r1_comment, self._disposition_comment(915, {**base_disp, "reason": 123})],
        }
        for name, bad_comments in malformed_cases.items():
            with self.subTest(name=name):
                self.write_routes({**routes, pr1_comments_route: bad_comments})
                code, out, err = self.run_cli("--limit", "1")
                self.assertEqual(code, 3, (name, err))
                self.assertTrue(err.startswith("factory-baseline: error: "), err)
                self.assertEqual(out, "")

    # R4, R7: protect 1-based P0/P1 disposition join, fix_commit, summary counts, and clean-round behavior.
    def test_per_layer_cold_review_dispositions_join_and_counts(self):
        self.add_pr_merge(1)
        self.add_pr_merge(2)
        sha1 = "a" * 40
        sha2 = "b" * 40
        fix_sha = "c" * 40
        r1_record = {
            "schema": "cold-review-record-v1",
            "pull_request": 1,
            "round": 1,
            "mode": "comprehensive",
            "reviewed_revision": sha1,
            "staged": False,
            "p0_p1_count": 3,
            "findings": [
                {"severity": "P0", "path": "scripts/a.py", "line": 1, "removed_line": False},
                {"severity": "P2", "path": "scripts/p2.py", "line": 2, "removed_line": False},
                {"severity": "P1", "path": "scripts/b.py", "line": 3, "removed_line": False},
                {"severity": "P1", "path": "scripts/c.py", "line": 4, "removed_line": False},
            ],
        }
        clean_record = {
            "schema": "cold-review-record-v1",
            "pull_request": 2,
            "round": 1,
            "mode": "comprehensive",
            "reviewed_revision": sha2,
            "staged": False,
            "p0_p1_count": 0,
            "findings": [],
        }
        routes = {}
        self.setup_minimal_pr_routes(
            routes,
            1,
            pr_overrides={"head_ref": "other"},
            issue_comments=[
                # Place dispositions before the round record to verify order independence.
                self._disposition_comment(
                    502,
                    {
                        "schema": "cold-review-disposition-v1",
                        "pull_request": 1,
                        "round": 1,
                        "finding_index": 2,
                        "disposition": "not_valid",
                        "fix_commit": None,
                        "reason": "intentional",
                    },
                ),
                self._disposition_comment(
                    501,
                    {
                        "schema": "cold-review-disposition-v1",
                        "pull_request": 1,
                        "round": 1,
                        "finding_index": 1,
                        "disposition": "fixed",
                        "fix_commit": fix_sha,
                        "reason": None,
                    },
                ),
                self._cold_review_comment(301, r1_record),
            ],
            review_comments=[
                {
                    "id": 701, "in_reply_to_id": None, "user": CODEX_USER,
                    "author_association": "NONE", "created_at": "2026-12-01T01:00:00Z",
                    "body": "![P1 Badge] Codex finding",
                },
            ],
        )
        self.setup_minimal_pr_routes(
            routes,
            2,
            pr_overrides={"head_ref": "other"},
            issue_comments=[self._cold_review_comment(302, clean_record)],
        )
        self.write_routes(routes)

        rep = self.run_report(2)
        per = rep["summary"]["per_layer_catch_rate"]
        self.assertEqual(
            per["cold_review_instrumentation"],
            {
                "instrumented_pull_requests": 2,
                "pre_feature_uninstrumented": 0,
                "post_feature_instrumented_pull_requests": 2,
                "uninstrumented_pull_requests": 0,
                "rounds_recorded": 2,
                "rounds_with_p0_p1": 1,
                "rounds_clean": 1,
                "p0_p1_findings_recorded": 3,
                "pre_feature_p0_p1_findings": 0,
                "post_feature_p0_p1_findings": 3,
                "dispositions_recorded": 2,
                "p0_p1_fixed": 1,
                "p0_p1_not_valid": 1,
                "p0_p1_undisposed": 1,
            },
        )
        self.assertNotIn("disputed_unconfirmed", per["cold_review_instrumentation"])
        cold_findings = [f for f in per["findings"] if f["layer"] == "cold_review"]
        self.assertEqual(
            [(f["severity"], f["disposition"], f["valid"], f["fix_commit"]) for f in cold_findings],
            [("P0", "fixed", True, fix_sha), ("P1", "not_valid", None, None), ("P1", None, None, None)],
        )
        for f in cold_findings:
            self.assertIsNone(f["also_raised_by_other_layer"])
            self.assertEqual(f["cross_layer_reason"], "cold_review_record_has_no_disposition_or_cross_layer_id")
        codex_findings = [f for f in per["findings"] if f["layer"] == "codex_review"]
        self.assertEqual(len(codex_findings), 1)
        self.assertIsNone(codex_findings[0]["fix_commit"])

        cold_row = {row["layer"]: row for row in per["layers"]}["cold_review"]
        self.assertEqual(
            (
                cold_row["measurement_status"],
                cold_row["p0_p1_total"],
                cold_row["valid_findings_raised"],
                cold_row["unique_valid_findings"],
                cold_row["not_valid_answers"],
                cold_row["other_or_no_reply"],
            ),
            ("partial", 3, 1, None, 1, 1),
        )
        self.assertEqual(
            cold_row["reason"],
            "unique_valid_findings_unmeasured: post-feature cold-review dispositions are measured from "
            "cold-review-disposition-v1 comments, author not_valid answers are unconfirmed disputes rather "
            "than confirmed false alarms, and unique_valid_findings stays null without cross-layer finding IDs",
        )
        flat_args = [arg for call in self.calls() for arg in call]
        for forbidden in ("check-runs", "actions/runs", "graphql", "--paginate"):
            self.assertFalse(any(forbidden in arg for arg in flat_args), forbidden)

        # Clean-only instrumented window (PR #2 only): populates 0 counts rather than null.
        rep_clean = self.run_report(1)
        cold_clean = {row["layer"]: row for row in rep_clean["summary"]["per_layer_catch_rate"]["layers"]}["cold_review"]
        self.assertEqual(
            (
                cold_clean["measurement_status"],
                cold_clean["p0_p1_total"],
                cold_clean["valid_findings_raised"],
                cold_clean["unique_valid_findings"],
                cold_clean["not_valid_answers"],
                cold_clean["other_or_no_reply"],
            ),
            ("partial", 0, 0, None, 0, 0),
        )
        self.assertEqual(cold_clean["reason"], cold_row["reason"])

    # R1, R7: fail closed with exit 3 when disposition cutoff is missing or unresolvable.
    def test_disposition_cutoff_missing_and_git_error_fail_closed(self):
        self.add_pr_merge(1)
        routes = {}
        self.setup_minimal_pr_routes(routes, 1, pr_overrides={"head_ref": "other"})
        self.write_routes(routes)

        default_cutoff = "eb0e623cf33d4f8c08300b5214bef29829c83d84"
        tree_sha = self._git("rev-parse", "HEAD^{tree}").stdout.strip()
        cases = (
            ("default omitted", (), default_cutoff, False),
            ("unknown full sha", ("--disposition-cutoff", "deadbeef" * 5), "deadbeef" * 5, True),
            ("missing ref", ("--disposition-cutoff", "nonexistent-ref"), "nonexistent-ref", True),
            ("non-commit tree sha", ("--disposition-cutoff", tree_sha), tree_sha, True),
        )
        for name, extra_args, expected_token, inject in cases:
            with self.subTest(name=name):
                code, out, err = self.run_cli("--limit", "1", *extra_args, inject_default_cutoff=inject)
                self.assertEqual(code, 3, (name, err))
                self.assertEqual(out, "")
                self.assertTrue(err.startswith("factory-baseline: error: "), err)
                self.assertIn(expected_token, err)

    # R1: fail closed with exit 3 when git merge-base --is-ancestor exits outside (0, 1).
    def test_disposition_cutoff_is_ancestor_error_fails_closed(self):
        self.add_pr_merge(1)
        routes = {}
        self.setup_minimal_pr_routes(routes, 1, pr_overrides={"head_ref": "other"})
        self.write_routes(routes)

        real_git = shutil.which("git")
        self.assertIsNotNone(real_git)
        fake_git_dir = self.root / "fake_git_bin"
        fake_git_dir.mkdir()
        fake_git = fake_git_dir / "git"
        fake_git.write_text(
            f"#!{sys.executable}\n"
            "import os, sys\n"
            "if sys.argv[1:3] == ['merge-base', '--is-ancestor']:\n"
            "    sys.stderr.write('fatal: simulated merge-base failure\\n')\n"
            "    sys.exit(128)\n"
            f"os.execv({real_git!r}, [{real_git!r}, *sys.argv[1:]])\n",
            encoding="utf-8",
        )
        fake_git.chmod(0o755)

        code, out, err = self.run_cli("--limit", "1", extra_path_dir=fake_git_dir)
        self.assertEqual(code, 3, err)
        self.assertEqual(out, "")
        self.assertTrue(err.startswith("factory-baseline: error: "), err)

    # R2, R4: strict ancestry cutoff, pre-feature dispositions, mixed window, Markdown, and SHA normalization.
    def test_per_layer_disposition_cutoff_strict_ancestry_and_mixed_window(self):
        self.add_pr_merge(1)
        pr2_sha = self.add_pr_merge(2)
        self.add_pr_merge(3)
        rev_sha = "a" * 40
        fix_sha = "e" * 40
        pre_fix_sha = "f" * 40
        pre_only_reason = (
            "pre_feature_only_unmeasured: only pre-feature PRs at or before disposition_cutoff have "
            "cold-review-record-v1 comments; pre-feature counts appear in cold_review_instrumentation"
        )
        measured_reason = (
            "unique_valid_findings_unmeasured: post-feature cold-review dispositions are measured from "
            "cold-review-disposition-v1 comments, author not_valid answers are unconfirmed disputes rather "
            "than confirmed false alarms, and unique_valid_findings stays null without cross-layer finding IDs"
        )

        pr1_round = {
            "schema": "cold-review-record-v1", "pull_request": 1, "round": 1, "mode": "comprehensive",
            "reviewed_revision": rev_sha, "staged": False, "p0_p1_count": 1,
            "findings": [{"severity": "P1", "path": "scripts/p1.py", "line": 1, "removed_line": False}],
        }
        pr2_round = {
            "schema": "cold-review-record-v1", "pull_request": 2, "round": 1, "mode": "comprehensive",
            "reviewed_revision": rev_sha, "staged": False, "p0_p1_count": 1,
            "findings": [{"severity": "P1", "path": "scripts/p2.py", "line": 2, "removed_line": False}],
        }
        pr3_round = {
            "schema": "cold-review-record-v1", "pull_request": 3, "round": 1, "mode": "comprehensive",
            "reviewed_revision": rev_sha, "staged": False, "p0_p1_count": 3,
            "findings": [
                {"severity": "P0", "path": "scripts/a.py", "line": 1, "removed_line": False},
                {"severity": "P1", "path": "scripts/b.py", "line": 2, "removed_line": False},
                {"severity": "P1", "path": "scripts/c.py", "line": 3, "removed_line": False},
            ],
        }
        routes = {}
        self.setup_minimal_pr_routes(
            routes, 1, pr_overrides={"head_ref": "other"},
            issue_comments=[self._cold_review_comment(101, pr1_round)],
        )
        self.setup_minimal_pr_routes(
            routes, 2, pr_overrides={"head_ref": "other"},
            issue_comments=[self._cold_review_comment(201, pr2_round)],
        )
        self.setup_minimal_pr_routes(
            routes, 3, pr_overrides={"head_ref": "other"},
            issue_comments=[
                self._cold_review_comment(301, pr3_round),
                self._disposition_comment(302, {
                    "schema": "cold-review-disposition-v1", "pull_request": 3, "round": 1,
                    "finding_index": 1, "disposition": "fixed", "fix_commit": fix_sha, "reason": None,
                }),
                self._disposition_comment(303, {
                    "schema": "cold-review-disposition-v1", "pull_request": 3, "round": 1,
                    "finding_index": 2, "disposition": "not_valid", "fix_commit": None, "reason": "disputed",
                }),
            ],
        )
        self.write_routes(routes)

        # Pre-feature + exact cutoff window (--rev <pr2_merge_sha> --limit 2).
        code, out_pre, err_pre = self.run_cli("--disposition-cutoff", pr2_sha, "--rev", pr2_sha, "--limit", "2")
        self.assertEqual(code, 0, err_pre)
        per_pre = json.loads(out_pre)["summary"]["per_layer_catch_rate"]
        self.assertEqual(per_pre["disposition_cutoff"], pr2_sha)
        self.assertEqual(
            per_pre["cold_review_instrumentation"],
            {
                "instrumented_pull_requests": 2,
                "pre_feature_uninstrumented": 2,
                "post_feature_instrumented_pull_requests": 0,
                "uninstrumented_pull_requests": 0,
                "rounds_recorded": 2,
                "rounds_with_p0_p1": 2,
                "rounds_clean": 0,
                "p0_p1_findings_recorded": 2,
                "pre_feature_p0_p1_findings": 2,
                "post_feature_p0_p1_findings": 0,
                "dispositions_recorded": 0,
                "p0_p1_fixed": 0,
                "p0_p1_not_valid": 0,
                "p0_p1_undisposed": 0,
            },
        )
        cold_pre = {row["layer"]: row for row in per_pre["layers"]}["cold_review"]
        self.assertEqual(
            (
                cold_pre["measurement_status"], cold_pre["p0_p1_total"],
                cold_pre["valid_findings_raised"], cold_pre["unique_valid_findings"],
                cold_pre["not_valid_answers"], cold_pre["other_or_no_reply"],
            ),
            ("unmeasured", None, None, None, None, None),
        )
        self.assertEqual(cold_pre["reason"], pre_only_reason)

        # Valid pre-feature dispositions subcase (--rev <pr2_merge_sha> --limit 2).
        routes_pre_disp = dict(routes)
        routes_pre_disp[f"repos/{REPO}/issues/1/comments?per_page=100&page=1"] = [
            self._cold_review_comment(101, pr1_round),
            self._disposition_comment(102, {
                "schema": "cold-review-disposition-v1", "pull_request": 1, "round": 1,
                "finding_index": 1, "disposition": "fixed", "fix_commit": pre_fix_sha, "reason": None,
            }),
        ]
        routes_pre_disp[f"repos/{REPO}/issues/2/comments?per_page=100&page=1"] = [
            self._cold_review_comment(201, pr2_round),
            self._disposition_comment(202, {
                "schema": "cold-review-disposition-v1", "pull_request": 2, "round": 1,
                "finding_index": 1, "disposition": "not_valid", "fix_commit": None, "reason": "disputed",
            }),
        ]
        self.write_routes(routes_pre_disp)
        code, out_pd, err_pd = self.run_cli("--disposition-cutoff", pr2_sha, "--rev", pr2_sha, "--limit", "2")
        self.assertEqual(code, 0, err_pd)
        per_pd = json.loads(out_pd)["summary"]["per_layer_catch_rate"]
        self.assertEqual(
            per_pd["cold_review_instrumentation"],
            {
                "instrumented_pull_requests": 2,
                "pre_feature_uninstrumented": 2,
                "post_feature_instrumented_pull_requests": 0,
                "uninstrumented_pull_requests": 0,
                "rounds_recorded": 2,
                "rounds_with_p0_p1": 2,
                "rounds_clean": 0,
                "p0_p1_findings_recorded": 2,
                "pre_feature_p0_p1_findings": 2,
                "post_feature_p0_p1_findings": 0,
                "dispositions_recorded": 0,
                "p0_p1_fixed": 0,
                "p0_p1_not_valid": 0,
                "p0_p1_undisposed": 0,
            },
        )
        cold_pd = {row["layer"]: row for row in per_pd["layers"]}["cold_review"]
        self.assertEqual(
            (
                cold_pd["measurement_status"], cold_pd["p0_p1_total"],
                cold_pd["valid_findings_raised"], cold_pd["unique_valid_findings"],
                cold_pd["not_valid_answers"], cold_pd["other_or_no_reply"],
            ),
            ("unmeasured", None, None, None, None, None),
        )
        self.assertEqual(cold_pd["reason"], pre_only_reason)
        self.assertEqual(
            [
                (f["pull_request"], f["severity"], f["disposition"], f["valid"], f["fix_commit"])
                for f in per_pd["findings"]
            ],
            [(2, "P1", "not_valid", None, None), (1, "P1", "fixed", True, pre_fix_sha)],
        )

        # Mixed window (--limit 3) with JSON output.
        self.write_routes(routes)
        code, out_mix, err_mix = self.run_cli("--disposition-cutoff", pr2_sha, "--limit", "3")
        self.assertEqual(code, 0, err_mix)
        per_mix = json.loads(out_mix)["summary"]["per_layer_catch_rate"]
        self.assertEqual(per_mix["disposition_cutoff"], pr2_sha)
        self.assertEqual(
            per_mix["cold_review_instrumentation"],
            {
                "instrumented_pull_requests": 3,
                "pre_feature_uninstrumented": 2,
                "post_feature_instrumented_pull_requests": 1,
                "uninstrumented_pull_requests": 0,
                "rounds_recorded": 3,
                "rounds_with_p0_p1": 3,
                "rounds_clean": 0,
                "p0_p1_findings_recorded": 5,
                "pre_feature_p0_p1_findings": 2,
                "post_feature_p0_p1_findings": 3,
                "dispositions_recorded": 2,
                "p0_p1_fixed": 1,
                "p0_p1_not_valid": 1,
                "p0_p1_undisposed": 1,
            },
        )
        cold_mix = {row["layer"]: row for row in per_mix["layers"]}["cold_review"]
        self.assertEqual(
            (
                cold_mix["measurement_status"], cold_mix["p0_p1_total"],
                cold_mix["valid_findings_raised"], cold_mix["unique_valid_findings"],
                cold_mix["not_valid_answers"], cold_mix["other_or_no_reply"],
            ),
            ("partial", 3, 1, None, 1, 1),
        )
        self.assertEqual(cold_mix["reason"], measured_reason)

        # Markdown mixed window (--limit 3 --format markdown).
        code, out_md, err_md = self.run_cli("--disposition-cutoff", pr2_sha, "--limit", "3", "--format", "markdown")
        self.assertEqual(code, 0, err_md)
        self.assertTrue(out_md.isascii())
        self.assertIn(f"- Cold-review disposition cutoff: `{pr2_sha}`\n", out_md)
        self.assertIn(
            "- Cold-review instrumentation: `3` instrumented PRs (`2` pre-feature, `1` post-feature, `0` uninstrumented), `3` rounds (`3` with P0/P1, `0` clean), `5` P0/P1 findings (`2` pre-feature, `3` post-feature), `2` post-feature dispositions (`1` fixed, `1` not valid, `1` undisposed)",
            out_md,
        )
        self.assertIn("| cold_review | partial | 3 | 1 | null | 1 | 1 |", out_md)

        # Short/uppercase SHA input resolves to full lowercase 40-hex SHA in JSON and Markdown.
        short_upper = pr2_sha[:12].upper()
        code, out_norm_json, err_norm_json = self.run_cli("--disposition-cutoff", short_upper, "--limit", "3")
        self.assertEqual(code, 0, err_norm_json)
        self.assertEqual(json.loads(out_norm_json)["summary"]["per_layer_catch_rate"]["disposition_cutoff"], pr2_sha)
        code, out_norm_md, err_norm_md = self.run_cli(
            "--disposition-cutoff", short_upper, "--limit", "3", "--format", "markdown"
        )
        self.assertEqual(code, 0, err_norm_md)
        self.assertIn(f"- Cold-review disposition cutoff: `{pr2_sha}`\n", out_norm_md)

        # Malformed disposition on pre-feature PR #1 still fails closed with exit 3.
        routes_bad = dict(routes)
        routes_bad[f"repos/{REPO}/issues/1/comments?per_page=100&page=1"] = [
            self._cold_review_comment(101, pr1_round),
            {
                "id": 199, "user": BOT_USER, "author_association": "MEMBER",
                "created_at": "2026-12-01T11:30:00Z", "updated_at": "2026-12-01T11:30:00Z",
                "body": "<!-- cold-review-disposition:v1 -->\n```json\n{bad\n```",
            },
        ]
        self.write_routes(routes_bad)
        code, out_bad, err_bad = self.run_cli("--disposition-cutoff", pr2_sha, "--limit", "3")
        self.assertEqual(code, 3, err_bad)
        self.assertEqual(out_bad, "")
        self.assertTrue(err_bad.startswith("factory-baseline: error: "), err_bad)


    # Rows format. "Rows defaults": nothing about a row is unreadable unless a test says so.
    ESCAPES_ROUTE = f"repos/{REPO}/issues?labels=escape&state=all&per_page=100&page=1"

    def rows_defaults(self):
        return {
            f"repos/{REPO}/labels?per_page=100&page=1": [{"name": "escape"}],
            self.ESCAPES_ROUTE: [],
        }

    @staticmethod
    def closed_route(since):
        return f"repos/{REPO}/issues?state=closed&since={since}&per_page=100&page=1"

    @staticmethod
    def runs_route(head):
        return f"repos/{REPO}/actions/runs?head_sha={head}&per_page=100&page=1"

    @staticmethod
    def workflow_run(attempt=1, event="pull_request"):
        return {"event": event, "run_attempt": attempt}

    def add_rows_evidence(self, routes, number, *, rounds=(1,), runs=None, head=True):
        sha = f"{number:040x}"
        if head:
            routes[f"repos/{REPO}/pulls/{number}"]["head"]["sha"] = sha
        records = [
            self._cold_review_comment(
                number * 1000 + round_num,
                {
                    "schema": "cold-review-record-v1",
                    "pull_request": number,
                    "round": round_num,
                    "mode": "comprehensive",
                    "reviewed_revision": "a" * 40,
                    "staged": False,
                    "p0_p1_count": 0,
                    "findings": [],
                },
            )
            for round_num in rounds
        ]
        key = f"repos/{REPO}/issues/{number}/comments?per_page=100&page=1"
        routes[key] = routes[key] + records
        routes[self.runs_route(sha)] = {"workflow_runs": [self.workflow_run()] if runs is None else runs}

    def rows_pr(
        self, routes, number, files=None, *, issue=None, title=None,
        merged_at="2026-12-01T01:00:00Z", **evidence,
    ):
        sha = self.add_pr_merge(number, files)
        overrides = {
            "head_ref": f"claude/{issue}-work" if issue else f"feature-{number}",
            "merged_at": merged_at,
        }
        if title is not None:
            overrides["title"] = title
        self.setup_minimal_pr_routes(routes, number, pr_overrides=overrides)
        self.add_rows_evidence(routes, number, **evidence)
        routes.setdefault(self.closed_route(merged_at), [])
        return sha

    def rows_issue(
        self, routes, number, *, state="closed", comments=(), created_at="2026-11-30T00:00:00Z",
        closed_at="2026-12-05T00:00:00Z",
    ):
        routes[f"repos/{REPO}/issues/{number}"] = issue_payload(
            number, state=state, created_at=created_at, closed_at=closed_at if state == "closed" else None
        )
        routes[f"repos/{REPO}/issues/{number}/comments?per_page=100&page=1"] = list(comments)
        routes[f"repos/{REPO}/issues/{number}/events?per_page=100&page=1"] = []

    def run_rows(self, routes, *args, **kwargs):
        self.write_routes(routes)
        code, out, err = self.run_cli("--format", "rows", *args, **kwargs)
        self.assertEqual(code, 0, err)
        return json.loads(out)

    @staticmethod
    def rows_by_key(document):
        return {(row["kind"], row["number"]): row for row in document["rows"]}

    def git_shim(self, *, fail_subcommand=None):
        real_git = shutil.which("git")
        shim_dir = self.root / "git_shim"
        shim_dir.mkdir(exist_ok=True)
        log = shim_dir / "git.jsonl"
        log.write_text("", encoding="utf-8")
        shim = shim_dir / "git"
        shim.write_text(
            f"#!{sys.executable}\n"
            "import json, os, sys\n"
            f"with open({str(log)!r}, 'a', encoding='utf-8') as log:\n"
            "    print(json.dumps(sys.argv[1:]), file=log)\n"
            f"if {fail_subcommand!r} in sys.argv[1:]:\n"
            "    sys.stderr.write('fatal: simulated failure\\n')\n"
            "    sys.exit(1)\n"
            f"os.execv({real_git!r}, [{real_git!r}, *sys.argv[1:]])\n",
            encoding="utf-8",
        )
        shim.chmod(0o755)
        return shim_dir, log

    @staticmethod
    def decision_comment(comment_id, body, *, user=BOT_USER, association="MEMBER"):
        return {
            "id": comment_id,
            "user": user,
            "author_association": association,
            "created_at": "2026-12-01T10:00:00Z",
            "updated_at": "2026-12-01T10:00:00Z",
            "body": body,
        }

    def test_rows_document_shape(self):
        routes = self.rows_defaults()
        self.rows_pr(routes, 1, issue=10)
        self.rows_pr(routes, 2, issue=11)
        self.rows_issue(routes, 10)
        self.rows_issue(routes, 11, state="open")
        document = self.run_rows(routes)

        self.assertEqual(document["schema"], "factory-rows-v1")
        self.assertEqual(
            list(document),
            [
                "schema", "repository", "revision", "requested_limit", "measured_pull_requests",
                "pull_request_selection_capped", "window", "definitions", "rows", "not_attributed",
            ],
        )
        self.assertEqual(
            list(document["window"]),
            ["earliest_merged_at", "latest_merged_at", "has_older_merges_beyond_limit"],
        )
        self.assertEqual(list(document["not_attributed"]), ["later_fixes", "escape_issues"])
        self.assertEqual(
            [(row["kind"], row["number"]) for row in document["rows"]],
            [("item", 10), ("pull_request", 1), ("pull_request", 2)],
        )
        common = ["size", "faults_after_merge", "hari_actions", "loops", "tokens"]
        rows = self.rows_by_key(document)
        self.assertEqual(
            list(rows[("pull_request", 1)]), ["kind", "number", "finished_at", "linked_issue", *common]
        )
        self.assertEqual(
            list(rows[("item", 10)]),
            ["kind", "number", "finished_at", "closed_at", "state_reason", "pull_requests", *common],
        )
        self.assertEqual({row["tokens"] for row in document["rows"]}, {"not measured"})
        self.assertEqual(
            list(document["definitions"]),
            [
                "row", "finished_at", "size", "inferred_later_fixes", "recorded_escapes", "hari_actions",
                "loops", "tokens", "not_read", "provisional", "validity",
            ],
        )
        self.assertTrue(all(isinstance(v, str) and v for v in document["definitions"].values()))

    def test_rows_size_boundaries(self):
        routes = self.rows_defaults()
        for number, lines in enumerate((99, 100, 1999, 2000), start=1):
            self.rows_pr(routes, number, {f"size{number}.txt": "x\n" * lines})
        self.rows_pr(routes, 5, {"blob.bin": "a\x00b", "five.txt": "x\n" * 5})
        rows = self.rows_by_key(self.run_rows(routes))
        sizes = [rows[("pull_request", n)]["size"] for n in range(1, 6)]
        self.assertEqual([s["changed_lines"] for s in sizes], [99, 100, 1999, 2000, 5])
        self.assertEqual([s["group"] for s in sizes], ["small", "medium", "medium", "large", "small"])
        self.assertEqual([s["binary_files"] for s in sizes], [0, 0, 0, 0, 1])

    def rows_fix_fixture(self):
        routes = self.rows_defaults()
        self.rows_pr(routes, 1, {"a.txt": "a1\na2\na3\n"}, issue=10)
        self.rows_pr(routes, 2, {"b.txt": "b1\nb2\nb3\n"}, issue=12)
        self.rows_pr(routes, 3, {"a.txt": "a1\nA2\na3\n"}, issue=10, title="Fix the parser")
        self.rows_pr(routes, 4, {"new.txt": "n\n"}, title="Fix docs")
        self.rows_pr(routes, 5, {"b.txt": "b1\nB2\nb3\n"}, title="Prefix cleanup")
        self.rows_pr(routes, 6, {"a.txt": "A1\nA2\na3\n", "b.txt": "B1\nB2\nb3\n"}, title="Correct both")
        self.rows_pr(routes, 7, {"README.md": "changed\n"}, title="Revert seed")
        self.rows_issue(routes, 10)
        self.rows_issue(routes, 12)
        return routes

    def test_rows_inferred_later_fixes(self):
        document = self.run_rows(self.rows_fix_fixture())
        rows = self.rows_by_key(document)
        faults = {n: rows[("pull_request", n)]["faults_after_merge"]["inferred_later_fixes"] for n in range(1, 8)}
        self.assertEqual(
            {n: f["fixing_pull_requests"] for n, f in faults.items()},
            {1: [3, 6], 2: [6], 3: [], 4: [], 5: [], 6: [], 7: []},
        )
        self.assertEqual([f["count"] for f in faults.values()], [2, 1, 0, 0, 0, 0, 0])
        self.assertEqual({f["status"] for f in faults.values()}, {"inferred"})
        self.assertEqual(
            document["not_attributed"]["later_fixes"],
            [{"pull_request": 4, "reason": "no_old_lines"}, {"pull_request": 7, "reason": "outside_window"}],
        )

    def test_rows_fix_hunk_shapes(self):
        routes = self.rows_defaults()
        self.rows_pr(routes, 1, {"a.txt": "1\n2\n3\n4\n5\n"})
        self.rows_pr(routes, 2, {"a.txt": "1\n2\nthree\n4\n5\n"})
        # One hunk that rewrites two lines with different owners, and one hunk that only inserts.
        self.rows_pr(routes, 3, {"a.txt": "1\nTWO\nTHREE\n4\n5\n6\n"}, title="Fix it")
        rows = self.rows_by_key(self.run_rows(routes))
        for number in (1, 2):
            faults = rows[("pull_request", number)]["faults_after_merge"]["inferred_later_fixes"]
            self.assertEqual(faults["fixing_pull_requests"], [3], number)

    def test_rows_workflow_runs_paging_and_shape(self):
        routes = self.rows_defaults()
        head = f"{1:040x}"
        self.rows_pr(routes, 1, runs=[self.workflow_run()] * 100)
        second_page = f"repos/{REPO}/actions/runs?head_sha={head}&per_page=100&page=2"
        routes[second_page] = {"workflow_runs": [self.workflow_run(3)]}
        rows = self.rows_by_key(self.run_rows(routes))
        self.assertEqual(rows[("pull_request", 1)]["loops"]["parts"]["check_reruns"], 2)

        for name, changed, args in (
            ("full last page", {}, ("--max-pages", "1")),
            ("no workflow_runs list", {self.runs_route(head): {"total_count": 0}}, ()),
        ):
            with self.subTest(name):
                self.write_routes({**routes, **changed})
                code, out, err = self.run_cli("--format", "rows", *args)
                self.assertEqual(code, 3, err)
                self.assertEqual(out, "")
                self.assertTrue(err.startswith("factory-baseline: error: "), err)

    def test_rows_item_excludes_own_fixes(self):
        rows = self.rows_by_key(self.run_rows(self.rows_fix_fixture()))
        for number in (10, 12):
            faults = rows[("item", number)]["faults_after_merge"]["inferred_later_fixes"]
            self.assertEqual((faults["count"], faults["fixing_pull_requests"]), (1, [6]), number)

    def test_rows_recorded_escapes(self):
        routes = self.rows_defaults()
        self.rows_pr(routes, 1, issue=12)
        self.rows_pr(routes, 2, issue=12)
        self.rows_pr(routes, 10)
        self.rows_issue(routes, 12)

        def escape(number, body, *, association="MEMBER", **extra):
            return {"number": number, "user": BOT_USER, "author_association": association, "body": body, **extra}

        routes[self.ESCAPES_ROUTE] = [
            escape(50, f"caused by #1, see https://github.com/{REPO}/pull/2"),
            escape(51, "no number"),
            escape(52, "#1", pull_request={}),
            escape(53, "#1", association="NONE"),
            escape(54, f"https://github.com/{REPO}/pull/10 and https://github.com/other/repo/pull/2"),
        ]
        document = self.run_rows(routes)
        rows = self.rows_by_key(document)

        def recorded(kind, number):
            value = rows[(kind, number)]["faults_after_merge"]["recorded_escapes"]
            return value["count"], value["issues"]

        self.assertEqual(recorded("pull_request", 1), (1, [50]))
        self.assertEqual(recorded("pull_request", 2), (1, [50]))
        self.assertEqual(recorded("pull_request", 10), (1, [54]))
        self.assertEqual(recorded("item", 12), (1, [50]))
        self.assertEqual(document["not_attributed"]["escape_issues"], [51])

    def test_rows_escape_label_missing(self):
        routes = self.rows_defaults()
        routes[f"repos/{REPO}/labels?per_page=100&page=1"] = []
        self.rows_pr(routes, 1, issue=10)
        self.rows_issue(routes, 10)
        document = self.run_rows(routes)
        self.assertEqual(len(document["rows"]), 2)
        for row in document["rows"]:
            escapes = row["faults_after_merge"]["recorded_escapes"]
            self.assertIsNone(escapes["count"])
            self.assertEqual(escapes["not_read"], ["escape_label_missing"])
            self.assertEqual(escapes["issues"], [])
        self.assertEqual(document["not_attributed"]["escape_issues"], [])

    def test_rows_hari_actions_match_baseline(self):
        self.write_plan_weight_fixture()
        routes = json.loads((self.bin_dir / "routes.json").read_text(encoding="utf-8"))
        routes.update(self.rows_defaults())
        for number in (10, 11):
            routes[f"repos/{REPO}/issues/{number}"] = issue_payload(
                number, state="closed", closed_at="2026-12-05T00:00:00Z"
            )
        routes[self.closed_route("2026-12-01T01:00:00Z")] = [
            dict(routes[f"repos/{REPO}/issues/{number}"]) for number in (10, 11)
        ]
        for number in (1, 2, 3):
            self.add_rows_evidence(routes, number)
        document = self.run_rows(routes, "--limit", "3")
        code, out, err = self.run_cli("--limit", "3")
        self.assertEqual(code, 0, err)
        report = json.loads(out)

        rows = self.rows_by_key(document)
        for record in report["pull_requests"]:
            actions = rows[("pull_request", record["number"])]["hari_actions"]
            self.assertEqual(actions["count"], record["hari_pr_touch_total"])
            self.assertEqual(sum(actions["parts"].values()), actions["count"])
        for record in report["issues"]:
            actions = rows[("item", record["number"])]["hari_actions"]
            self.assertEqual(actions["count"], record["total_hari_touches_across_issue_and_prs"])
            self.assertEqual(sum(actions["parts"].values()), actions["count"])
        self.assertEqual(rows[("item", 10)]["hari_actions"]["count"], 7)

    def rows_loops_fixture(self):
        routes = self.rows_defaults()
        self.rows_pr(
            routes, 1, issue=10, rounds=(1, 2, 3),
            runs=[self.workflow_run(1), self.workflow_run(3), self.workflow_run(2, "merge_group")],
        )
        self.rows_pr(routes, 2, rounds=())
        self.rows_pr(routes, 3, issue=10, runs=[])
        self.rows_pr(routes, 4, head=False)
        self.rows_pr(routes, 5, rounds=(2, 3))
        return routes

    def test_rows_loops_pull_request(self):
        routes = self.rows_loops_fixture()
        self.rows_issue(routes, 10)
        self.clear_calls()
        rows = self.rows_by_key(self.run_rows(routes))

        def loops(number):
            value = rows[("pull_request", number)]["loops"]
            parts = value["parts"]
            return (
                parts["cold_review_rounds_after_first"], parts["check_reruns"], value["count"],
                value.get("not_read"),
            )

        self.assertEqual(loops(1), (2, 2, 4, None))
        self.assertEqual(loops(2), (None, 0, None, ["no_cold_review_record"]))
        self.assertEqual(loops(3), (0, None, None, ["no_workflow_runs"]))
        self.assertEqual(loops(4), (0, None, None, ["no_head_commit"]))
        self.assertEqual(loops(5), (2, 0, 2, None))
        called = " ".join(" ".join(argv) for argv in self.calls())
        self.assertNotIn(f"{4:040x}", called)

    def test_rows_loops_item(self):
        routes = self.rows_loops_fixture()
        self.rows_issue(
            routes,
            10,
            comments=[
                self.decision_comment(1, "## work contract-grade plan\n\nRevision: 3"),
                self.decision_comment(2, "## Plan check\n\nBlocking findings:\n\n1. A defect."),
                self.decision_comment(3, "## Plan check\n\nBlocking findings: none"),
            ],
        )
        loops = self.rows_by_key(self.run_rows(routes))[("item", 10)]["loops"]
        self.assertEqual(
            loops["parts"],
            {
                "plan_revisions_after_first": 2,
                "blocking_plan_checks": 1,
                "cold_review_rounds_after_first": 2,
                "check_reruns": None,
            },
        )
        self.assertIsNone(loops["count"])
        self.assertEqual(loops["not_read"], ["no_workflow_runs"])

    def test_rows_loops_item_unreadable_plan_records(self):
        routes = self.rows_defaults()
        self.rows_pr(routes, 1, issue=10)
        self.rows_pr(routes, 2, issue=12)
        checker = self.decision_comment(3, "## Plan checker: notes")
        self.rows_issue(
            routes,
            10,
            comments=[
                self.decision_comment(1, "## work contract-grade plan\n\nNo label."),
                self.decision_comment(2, "## Plan check\n\nBlocking findings: 4"),
                checker,
                # Readable records after unreadable ones leave the parts unread.
                self.decision_comment(5, "## more contract-grade plan\n\nRevision: 2"),
                self.decision_comment(6, "## Plan check\n\nBlocking findings: none"),
            ],
        )
        self.rows_issue(
            routes,
            12,
            comments=[self.decision_comment(4, "## work contract-grade plan\n\nRevision: 2"), checker],
        )
        self.rows_pr(routes, 3, issue=14)
        outsider = {"user": UNTRUSTED_USER, "association": "NONE"}
        self.rows_issue(
            routes,
            14,
            comments=[
                self.decision_comment(7, "## work contract-grade plan\n\nRevision: 2"),
                self.decision_comment(8, "## more contract-grade plan\n\nRevision: 3"),
                self.decision_comment(9, "## Plan check\n\nBlocking findings:\n\n1. A defect.", **outsider),
                self.decision_comment(10, "## fake contract-grade plan\n\nRevision: 9", **outsider),
            ],
        )
        rows = self.rows_by_key(self.run_rows(routes))
        summed = rows[("item", 14)]["loops"]
        self.assertEqual(summed["parts"]["plan_revisions_after_first"], 3)
        self.assertEqual(summed["parts"]["blocking_plan_checks"], 0)
        unreadable = rows[("item", 10)]["loops"]
        self.assertIsNone(unreadable["parts"]["plan_revisions_after_first"])
        self.assertIsNone(unreadable["parts"]["blocking_plan_checks"])
        self.assertIsNone(unreadable["count"])
        self.assertEqual(unreadable["not_read"], ["plan_check_unclassified", "plan_revision_unlabelled"])
        readable = rows[("item", 12)]["loops"]
        self.assertEqual(readable["parts"]["plan_revisions_after_first"], 1)
        self.assertEqual(readable["parts"]["blocking_plan_checks"], 0)
        self.assertEqual(readable["count"], 1)
        self.assertNotIn("not_read", readable)

    def assert_item_counts_not_read(self, row, reason):
        size = row["size"]
        faults = row["faults_after_merge"]
        for value in (
            size["changed_lines"], size["group"], size["binary_files"],
            faults["inferred_later_fixes"]["count"], faults["recorded_escapes"]["count"],
            row["hari_actions"]["count"], row["loops"]["count"],
        ):
            self.assertIsNone(value)
        for obj in (size, *faults.values(), row["hari_actions"], row["loops"]):
            self.assertIn(reason, obj["not_read"])

    def test_rows_item_incomplete(self):
        routes = self.rows_defaults()
        self.rows_pr(routes, 1, issue=10)
        self.rows_pr(routes, 2, issue=10, merged_at="2026-12-02T01:00:00Z")
        self.rows_issue(routes, 10)
        row = self.rows_by_key(self.run_rows(routes, "--limit", "1"))[("item", 10)]
        self.assert_item_counts_not_read(row, "pull_requests_before_window")
        self.assertEqual(row["pull_requests"], [2])

    def test_rows_item_incomplete_when_selection_capped(self):
        # The second parent of each merge below must differ from HEAD, or git drops it and makes no merge.
        self._commit_file("seed.txt", "seed\n", "Seed")
        init = self._git("rev-list", "--max-parents=0", "HEAD").stdout.strip()
        for index in range(199):
            sha = self._git(
                "commit-tree", "HEAD^{tree}", "-p", "HEAD", "-p", init, "-m", f"Merge branch 'n{index}'"
            ).stdout.strip()
            self._git("update-ref", "refs/heads/main", sha)
        routes = self.rows_defaults()
        self.rows_pr(routes, 1, issue=10)
        self.rows_issue(routes, 10)
        document = self.run_rows(routes, "--limit", "2")
        self.assertIs(document["pull_request_selection_capped"], True)
        self.assertIs(document["window"]["has_older_merges_beyond_limit"], False)
        self.assert_item_counts_not_read(self.rows_by_key(document)[("item", 10)], "pull_requests_before_window")

    def test_rows_item_complete_when_created_in_window(self):
        routes = self.rows_defaults()
        self.rows_pr(routes, 1, {"one.txt": "x\n" * 3})
        self.rows_pr(routes, 2, {"two.txt": "x\n" * 3}, merged_at="2026-12-02T01:00:00Z")
        self.rows_pr(routes, 3, {"three.txt": "x\n" * 3}, issue=10, merged_at="2026-12-03T01:00:00Z")
        self.rows_issue(routes, 10, created_at="2026-12-02T12:00:00Z")
        document = self.run_rows(routes, "--limit", "2")
        self.assertIs(document["window"]["has_older_merges_beyond_limit"], True)
        row = self.rows_by_key(document)[("item", 10)]
        self.assertEqual(
            (row["size"]["changed_lines"], row["size"]["group"], row["size"]["binary_files"]), (3, "small", 0)
        )
        self.assertEqual([f["count"] for f in row["faults_after_merge"].values()], [0, 0])
        self.assertEqual((row["hari_actions"]["count"], row["loops"]["count"]), (0, 0))
        self.assertNotIn("not_read", json.dumps(row))

    def test_rows_item_without_pull_request(self):
        routes = self.rows_defaults()
        self.rows_pr(routes, 1)
        self.rows_issue(routes, 20, comments=[self.decision_comment(1, "## Decision\n\nDrop it.")])

        def closed(number, closed_at, **extra):
            return {
                "number": number, "state": "closed", "state_reason": "not_planned",
                "created_at": "2026-11-30T00:00:00Z", "closed_at": closed_at, **extra,
            }

        routes[self.closed_route("2026-12-01T01:00:00Z")] = [
            closed(20, "2026-12-02T00:00:00Z"),
            closed(21, "2026-12-01T00:00:00Z"),
            closed(22, "2026-12-02T00:00:00Z", pull_request={}),
        ]
        document = self.run_rows(routes)
        items = [row for row in document["rows"] if row["kind"] == "item"]
        self.assertEqual([row["number"] for row in items], [20])
        row = items[0]
        self.assertEqual(row["pull_requests"], [])
        self.assertEqual(row["finished_at"], row["closed_at"])
        self.assertEqual(row["state_reason"], "not_planned")
        for key in ("changed_lines", "group", "binary_files"):
            self.assertIsNone(row["size"][key])
        self.assertEqual(row["size"]["not_read"], ["no_pull_request"])
        self.assertEqual(row["size"]["source"], [])
        for fault in row["faults_after_merge"].values():
            self.assertIsNone(fault["count"])
            self.assertEqual(fault["not_read"], ["no_pull_request"])
        self.assertEqual(row["hari_actions"]["count"], 1)
        self.assertEqual(row["hari_actions"]["parts"]["decisions_recorded_by_agent"], 1)
        self.assertEqual(row["loops"]["count"], 0)
        self.assertEqual(list(row["loops"]["parts"].values()), [0, 0, 0, 0])

    def test_rows_order_and_item_finished_at(self):
        routes = self.rows_defaults()
        first = self.rows_pr(routes, 1, {"one.txt": "x\n" * 3}, issue=10)
        second = self.rows_pr(routes, 2, {"two.txt": "x\n" * 5}, issue=10, merged_at="2026-12-02T01:00:00Z")
        self.rows_pr(routes, 3, merged_at="2026-12-02T01:00:00Z")
        self.rows_issue(routes, 10, closed_at="2026-12-09T00:00:00Z")
        document = self.run_rows(routes)
        self.assertEqual(
            [(row["kind"], row["number"]) for row in document["rows"]],
            [("pull_request", 1), ("item", 10), ("pull_request", 2), ("pull_request", 3)],
        )
        item = document["rows"][1]
        self.assertEqual(item["finished_at"], "2026-12-02T01:00:00Z")
        self.assertEqual(item["closed_at"], "2026-12-09T00:00:00Z")
        self.assertEqual(item["pull_requests"], [1, 2])
        commands = [
            f"git diff --numstat --no-renames {self._git('rev-parse', f'{sha}^1').stdout.strip()} {sha}"
            for sha in (first, second)
        ]
        self.assertEqual(
            item["size"], {"changed_lines": 8, "group": "small", "binary_files": 0, "source": commands}
        )

    def test_rows_deterministic(self):
        self.write_routes(self.rows_fix_fixture())
        first = self.run_cli("--format", "rows")
        second = self.run_cli("--format", "rows")
        self.assertEqual(first[0], 0, first[2])
        self.assertEqual(first[1], second[1])
        subdirectory = self.repo_dir / "sub"
        subdirectory.mkdir()
        below = self.run_cli("--format", "rows", cwd=subdirectory)
        self.assertEqual(below[0], 0, below[2])
        self.assertEqual(first[1], below[1])

    def test_rows_sources(self):
        routes = self.rows_defaults()
        merge = self.rows_pr(routes, 1, {"a.txt": "a\n"}, issue=10)
        self.rows_pr(routes, 2, {"a.txt": "b\n"}, title="Fix it")
        self.rows_issue(routes, 10)
        rows = self.rows_by_key(self.run_rows(routes))
        parent = self._git("rev-parse", f"{merge}^1").stdout.strip()
        row = rows[("pull_request", 1)]
        command = f"git diff --numstat --no-renames {parent} {merge}"
        hari = [
            f"repos/{REPO}/pulls/1", f"repos/{REPO}/pulls/1/reviews",
            f"repos/{REPO}/issues/1/comments", f"repos/{REPO}/pulls/1/comments",
        ]
        loops = [f"repos/{REPO}/issues/1/comments", f"repos/{REPO}/actions/runs?head_sha={1:040x}"]
        self.assertEqual(row["size"]["source"], [command])
        self.assertEqual(row["faults_after_merge"]["inferred_later_fixes"]["source"], [f"repos/{REPO}/pulls/2"])
        self.assertEqual(
            row["faults_after_merge"]["recorded_escapes"]["source"],
            [f"repos/{REPO}/issues?labels=escape&state=all"],
        )
        self.assertEqual(row["hari_actions"]["source"], hari)
        self.assertEqual(row["loops"]["source"], loops)
        item = rows[("item", 10)]
        issue = f"repos/{REPO}/issues/10"
        self.assertEqual(item["hari_actions"]["source"], [f"{issue}/comments", f"{issue}/events", *hari])
        self.assertEqual(item["loops"]["source"], [f"{issue}/comments", *loops])
        self.assertEqual(item["size"]["source"], [command])

    def test_rows_other_formats_unchanged_requests_and_keys(self):
        routes = self.rows_defaults()
        self.rows_pr(routes, 1, {"a.txt": "a\n"}, issue=10)
        self.rows_pr(routes, 2, {"a.txt": "b\n"}, title="Fix it")
        self.rows_issue(routes, 10)
        self.write_routes(routes)
        shim_dir, log = self.git_shim()
        outputs = {}
        for output_format in ("json", "markdown"):
            code, outputs[output_format], err = self.run_cli("--format", output_format, extra_path_dir=shim_dir)
            self.assertEqual(code, 0, err)
        gh_calls = " ".join(" ".join(argv) for argv in self.calls())
        self.assertNotIn("actions/runs", gh_calls)
        self.assertNotIn("state=closed", gh_calls)
        git_calls = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]
        self.assertTrue(git_calls)
        for argv in git_calls:
            self.assertNotIn("blame", argv)
            self.assertNotIn("--numstat", argv)
        report = json.loads(outputs["json"])
        for record in report["pull_requests"]:
            self.assertEqual(
                list(record),
                [
                    "number", "merge_commit", "created_at", "merged_at", "pr_open_to_merge_hours",
                    "linked_issue", "changed_files_count", "touched_governance", "matched_ruleset_patterns",
                    "path_classes", "path_bucket", "hari_pr_reviews", "hari_pr_approvals",
                    "hari_pr_comments", "hari_merged", "hari_pr_touch_total", "vendor_split",
                    "codex_p0_p1_findings",
                ],
            )
        self.assertEqual(
            list(report["window"]), ["earliest_merged_at", "latest_merged_at", "governance_change_prs"]
        )

    def test_rows_failures(self):
        routes = self.rows_defaults()
        self.rows_pr(routes, 1, {"a.txt": "a\n"}, issue=10)
        self.rows_pr(routes, 2, {"a.txt": "b\n"}, title="Fix it")
        self.rows_issue(routes, 10)
        runs = self.runs_route(f"{1:040x}")
        no_closing_time = dict(routes[f"repos/{REPO}/issues/10"], closed_at=None)
        shim_dir, _ = self.git_shim(fail_subcommand="blame")
        for name, changed, kwargs in (
            ("runs list", {runs: []}, {}),
            ("run_attempt 0", {runs: {"workflow_runs": [self.workflow_run(0)]}}, {}),
            ("no closed_at", {f"repos/{REPO}/issues/10": no_closing_time}, {}),
            ("blame fails", {}, {"extra_path_dir": shim_dir}),
        ):
            with self.subTest(name):
                self.write_routes({**routes, **changed})
                code, out, err = self.run_cli("--format", "rows", **kwargs)
                self.assertEqual(code, 3, err)
                self.assertEqual(out, "")
                self.assertEqual(len(err.strip().splitlines()), 1, err)
                self.assertTrue(err.startswith("factory-baseline: error: "), err)

if __name__ == "__main__":
    unittest.main()
