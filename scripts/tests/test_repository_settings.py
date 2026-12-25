"""Exercise the repository settings and the seven scripts that read them.

Each test copies the scripts into a temporary checkout, writes the settings it
needs there and runs the copy with a stand-in gh, so no test uses the network.
"""

from contextlib import redirect_stderr, redirect_stdout
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import test_analyze_claude_local_usage as local_usage
import test_project_claude_cloud_close as cloud_close


SCRIPTS = Path(__file__).resolve().parents[1]
THIS_REPOSITORY = "collaborationwithothers/eventhubs-kafka-dotnet"
COMMITTED = {
    "repository": THIS_REPOSITORY,
    "owner_login": "haripraghash",
    "agent_login": "haripraghash-bot",
}
OTHER = "example-org/other.repo"
THIRD = "example-org/third"
SETTINGS = {"repository": OTHER, "owner_login": "example-owner", "agent_login": "example-agent"}
READERS = (
    "decision-log.py", "issue-context.py", "factory-baseline.py", "record-cold-review.py",
    "cleanup-wip-branches.py", "project-claude-cloud-close.py", "analyze-claude-local-usage.py",
)
ACCOUNTS = ("example-owner", "example-agent", "haripraghash", "haripraghash-bot")
CONFIRM = "Confirmation: thumbs-up required"
PAGE = "?per_page=100&page=1"
REVIEWED = "a" * 40
COMPARISON = "b" * 40
REVIEW_REPORT = "Findings: none at P0 or P1\n\nReport: complete\n"

# Records every call. As gh, serves only the prepared GET routes and any POST.
# As git, records the call and fails: only the missing-file test installs it so.
STAND_IN = """\
import json
from pathlib import Path
import sys

here = Path(__file__).resolve()
args = sys.argv[1:]
with (here.parent / "calls.jsonl").open("a", encoding="utf-8") as calls:
    print(json.dumps([here.name, *args]), file=calls)
routes = json.loads((here.parent / "routes.json").read_text(encoding="utf-8"))
if here.name == "gh" and args[:3] == ["api", "--method", "POST"]:
    print(json.dumps({"html_url": "https://example.invalid/comment/1"}))
elif here.name == "gh" and len(args) == 2 and args[0] == "api" and args[1] in routes:
    print(json.dumps(routes[args[1]]))
else:
    sys.exit("gh: Not Found (HTTP 404)")
"""


def stamp(second):
    return f"2026-12-01T00:00:{second:02d}Z"


def user(login):
    return {"login": login, "id": 500, "type": "User"}


def comment(comment_id, body, login, *, repo=OTHER):
    rest = f"https://api.github.com/repos/{repo}/issues"
    return {
        "id": comment_id, "url": f"{rest}/comments/{comment_id}", "issue_url": f"{rest}/7",
        "html_url": f"https://github.com/{repo}/issues/7#issuecomment-{comment_id}",
        "user": user(login), "author_association": "MEMBER",
        "created_at": stamp(comment_id), "updated_at": stamp(comment_id), "body": body,
    }


def thumbs_up(login):
    return {"id": 90, "user": user(login), "content": "+1", "created_at": stamp(50)}


class RepositorySettingsTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name).resolve()
        self.checkout = self.root / "checkout"
        self.scripts = self.checkout / "scripts"
        self.scripts.mkdir(parents=True)
        for source in SCRIPTS.glob("*.py"):
            shutil.copy(source, self.scripts)
        # Two scripts list the worktrees of their own checkout.
        self.git("init", "--initial-branch=main")
        self.bin = self.root / "bin"
        self.bin.mkdir()
        self.install("gh")
        self.serve({})
        self.write_settings(SETTINGS)

    def git(self, *args):
        done = subprocess.run(
            ["git", "-c", "user.name=Synthetic", "-c", "user.email=synthetic@example.invalid", *args],
            cwd=self.checkout, check=True, capture_output=True, text=True,
        )
        return done.stdout.strip()

    def install(self, name):
        stand_in = self.bin / name
        stand_in.write_text(f"#!{sys.executable}\n{STAND_IN}", encoding="utf-8")
        stand_in.chmod(0o755)

    def serve(self, routes):
        (self.bin / "routes.json").write_text(json.dumps(routes), encoding="utf-8")
        (self.bin / "calls.jsonl").write_text("", encoding="utf-8")

    def write_settings(self, settings):
        content = settings if isinstance(settings, bytes) else json.dumps(settings).encode("utf-8")
        (self.scripts / "repository.json").write_bytes(content)

    def run_script(self, name, *args, cwd=None):
        return subprocess.run(
            [sys.executable, "-I", str(self.scripts / name), *map(str, args)],
            cwd=cwd or self.checkout, capture_output=True, text=True, timeout=60,
            env={**os.environ, "PATH": f"{self.bin}{os.pathsep}{os.environ['PATH']}",
                 "TMPDIR": str(self.root)},
        )

    def calls(self):
        lines = (self.bin / "calls.jsonl").read_text(encoding="utf-8").splitlines()
        return [json.loads(line) for line in lines]

    def assert_routes(self, repo):
        routes = [call[2] for call in self.calls()]
        self.assertTrue(routes)
        for route in routes:
            self.assertTrue(route.startswith(f"repos/{repo}/"), route)
        return routes

    def assert_loads(self, settings):
        self.write_settings(settings)
        done = self.run_script("repository-settings.py")
        self.assertEqual((0, "", ""), (done.returncode, done.stdout, done.stderr))

    def assert_rejected(self, settings, reason):
        self.write_settings(settings)
        self.assert_stops("repository-settings.py", reason)

    def assert_stops(self, name, reason, *args):
        done = self.run_script(name, *args)
        self.assertEqual(
            (2, "", f"repository-settings: error: scripts/repository.json: {reason}\n"),
            (done.returncode, done.stdout, done.stderr),
        )

    def load_copy(self, name):
        """Import a copied script, which reads the settings file beside it."""
        module_name = "copied_" + name.replace("-", "_")
        spec = importlib.util.spec_from_file_location(module_name, self.scripts / f"{name}.py")
        module = importlib.util.module_from_spec(spec)
        # A dataclass looks its module up here while the module body runs.
        with patch.dict(sys.modules, {module_name: module}):
            spec.loader.exec_module(module)
        return module

    # R1
    def test_missing_file_stops_every_script(self):
        (self.scripts / "repository.json").unlink()
        self.install("git")
        for name in READERS:
            with self.subTest(script=name):
                self.assert_stops(name, "file is missing", "--help")
        self.assertEqual([], self.calls())

    # R2
    def test_rejected_settings(self):
        keys = "expected exactly the keys agent_login, owner_login, repository"
        without_agent = {key: value for key, value in COMMITTED.items() if key != "agent_login"}
        for content, reason in (
            (b"\xff", "file cannot be read"),
            (b"{", "file is not valid JSON"),
            (b"[" * 100_000, "file is not valid JSON"),
            ([], keys),
            (sorted(COMMITTED), keys),
            (without_agent, keys),
            ({**COMMITTED, "extra": "x"}, keys),
        ):
            with self.subTest(content=str(content)[:60]):
                self.assert_rejected(content, reason)
        (self.scripts / "repository.json").unlink()
        (self.scripts / "repository.json").mkdir()
        self.assert_stops("repository-settings.py", "file cannot be read")

    def test_repository_boundaries(self):
        for value in ("a/b", "A.b_c-1/x.y"):
            with self.subTest(value=value):
                self.assert_loads({**COMMITTED, "repository": value})
        for value in ("a", "a/b/c", "/b", "a/", "a b/c", "../b", "a/.", "a/b\n", 1):
            with self.subTest(value=value):
                self.assert_rejected({**COMMITTED, "repository": value}, "repository must be OWNER/NAME")

    def test_login_boundaries(self):
        for key in ("owner_login", "agent_login"):
            for value in ("a", "a-1", "a_b", "app[bot]"):
                with self.subTest(key=key, value=value):
                    self.assert_loads({**COMMITTED, key: value})
            for value in ("", "Upper", "a b", "a[bot]x", "a\n", None):
                with self.subTest(key=key, value=value):
                    self.assert_rejected({**COMMITTED, key: value}, f"{key} must be a lowercase GitHub login")

    def test_reads_its_own_folder(self):
        elsewhere = self.root / "elsewhere"
        (elsewhere / "scripts").mkdir(parents=True)
        (elsewhere / "scripts/repository.json").write_text("{", encoding="utf-8")
        done = self.run_script("repository-settings.py", cwd=elsewhere)
        self.assertEqual((0, "", ""), (done.returncode, done.stdout, done.stderr))

    # R3, R4
    def test_decision_log_uses_settings(self):
        comments = [comment(number, "## Decision\n\nSynthetic", login)
                    for number, login in enumerate(ACCOUNTS, 1)]
        comments[0]["body"] += f"\n\n{CONFIRM}"
        self.serve({
            f"repos/{OTHER}/issues/7/comments{PAGE}": comments,
            f"repos/{OTHER}/issues/comments/1/reactions{PAGE}": [thumbs_up("example-owner")],
        })
        done = self.run_script("decision-log.py", "--issue", "7")
        self.assertEqual((0, ""), (done.returncode, done.stderr))
        lines = done.stdout.splitlines()
        self.assertEqual(["### 1. Decision #7 comment 1", "### 2. Decision #7 comment 2"],
                         [line for line in lines if line.startswith("### ")])
        self.assertIn("Confirmation: thumbs-up from example-owner.", lines)
        self.assert_routes(OTHER)

    # R7
    def test_decision_log_escapes_the_name(self):
        link = "https://github.com/example-org/otherXrepo/issues/7#issuecomment-9"
        self.serve({f"repos/{OTHER}/issues/7/comments{PAGE}":
                    [comment(1, f"## Decision\n\nSee {link}", "example-owner")]})
        done = self.run_script("decision-log.py", "--issue", "7")
        self.assertEqual((0, ""), (done.returncode, done.stderr))
        self.assertIn(link, done.stdout)
        self.assertNotIn("Linked from comment", done.stdout)
        self.assertFalse([route for route in self.assert_routes(OTHER) if route.endswith("/comments/9")])

    # R3, R4
    def test_issue_context_uses_settings(self):
        rest = f"https://api.github.com/repos/{OTHER}"
        body = f"## Decision\n\nSynthetic\n\n{CONFIRM}"
        self.serve({
            f"repos/{OTHER}/issues/7": {
                "number": 7, "url": f"{rest}/issues/7", "repository_url": rest,
                "html_url": f"https://github.com/{OTHER}/issues/7", "user": user("example-owner"),
                "author_association": "OWNER", "updated_at": stamp(0), "body": "Synthetic issue body",
            },
            f"repos/{OTHER}/issues/7/comments{PAGE}": [
                comment(1, body, "example-agent"), comment(2, body, "example-agent")],
            f"repos/{OTHER}/issues/7/events{PAGE}": [],
            f"repos/{OTHER}/issues/comments/1/reactions{PAGE}": [thumbs_up("example-owner")],
            f"repos/{OTHER}/issues/comments/2/reactions{PAGE}": [thumbs_up("haripraghash")],
        })
        done = self.run_script("issue-context.py", "catchup", "--issue", "7", "--role", "planning",
                               "--snapshot", self.root / "context.json")
        self.assertEqual((0, ""), (done.returncode, done.stderr))
        report = json.loads(done.stdout)
        self.assertEqual(OTHER, report["repository"])
        self.assertEqual({1: "confirmed", 2: "unconfirmed"},
                         {row["id"]: row["status"] for row in report["confirmations"]})
        self.assert_routes(OTHER)

    def run_baseline(self, repo, *args):
        """Measure one merged pull request that links issue 7 and return the report.

        This repository's accounts appear twice and the configured ones once, so
        a script that still used this repository's accounts would count 2, not 1.
        """
        self.git("commit", "--allow-empty", "-m", "Initial commit")
        first = self.git("rev-parse", "HEAD")
        self.git("checkout", "-b", "work")
        self.git("commit", "--allow-empty", "-m", "Work")
        self.git("checkout", "main")
        self.git("merge", "--no-ff", "work", "-m", "Merge pull request #1 from example-org/work")
        self.serve({
            f"repos/{repo}/pulls/1": {
                "number": 1, "created_at": "2026-12-01T00:00:00Z", "merged_at": "2026-12-01T01:00:00Z",
                "head": {"ref": "claude/7-work"}, "title": "Synthetic", "body": "", "labels": [],
                "merged_by": user("example-agent"),
            },
            f"repos/{repo}/pulls/1/reviews{PAGE}": [
                {"user": user(login), "author_association": "MEMBER", "state": "APPROVED"}
                for login in ("example-owner", "haripraghash", "haripraghash")],
            f"repos/{repo}/issues/1/comments{PAGE}": [],
            f"repos/{repo}/pulls/1/comments{PAGE}": [],
            f"repos/{repo}/pulls/1/commits{PAGE}": [{
                "parents": [{"sha": "0" * 40}], "author": user("example-agent"),
                "commit": {"message": "Work\n\nCo-Authored-By: Claude <noreply@anthropic.com>"},
            }],
            f"repos/{repo}/labels{PAGE}": [],
            f"repos/{repo}/issues/7": {
                "number": 7, "state": "open", "created_at": "2026-11-30T00:00:00Z", "closed_at": None},
            f"repos/{repo}/issues/7/comments{PAGE}": [
                comment(number, "## Decision\n\nSynthetic", login, repo=repo)
                for number, login in enumerate((*ACCOUNTS, "haripraghash", "haripraghash-bot"), 1)],
            f"repos/{repo}/issues/7/events{PAGE}": [],
        })
        done = self.run_script("factory-baseline.py", "--disposition-cutoff", first, *args)
        self.assertEqual((0, ""), (done.returncode, done.stderr))
        self.assert_routes(repo)
        return json.loads(done.stdout)

    def test_factory_baseline_uses_settings(self):
        report = self.run_baseline(OTHER)
        self.assertEqual(OTHER, report["repository"])
        self.assertEqual([1], [row["hari_pr_approvals"] for row in report["pull_requests"]])
        self.assertEqual(
            [(7, 1, 1)],
            [(row["number"], row["decision_or_approval_comments_by_hari"],
              row["decision_or_approval_comments_by_bot"]) for row in report["issues"]],
        )

    def check_cold_review(self, repo, *args):
        report = self.root / "report.md"
        report.write_text(REVIEW_REPORT, encoding="utf-8")
        self.serve({f"repos/{repo}/pulls/851": {"number": 851},
                    f"repos/{repo}/issues/851/comments{PAGE}": []})
        done = self.run_script(
            "record-cold-review.py", "--pr", "851", "--report", report, "--round", "1", "--mode", "focused",
            "--reviewed", REVIEWED, "--comparison", COMPARISON, *args)
        self.assertEqual((0, ""), (done.returncode, done.stderr))
        self.assertEqual([
            ["gh", "api", f"repos/{repo}/pulls/851"],
            ["gh", "api", f"repos/{repo}/issues/851/comments{PAGE}"],
            ["gh", "api", "--method", "POST", f"repos/{repo}/issues/851/comments", "--input", "-"],
        ], self.calls())

    # R3
    def test_repo_option_overrides_settings(self):
        self.assertEqual(THIRD, self.run_baseline(THIRD, "--repo", THIRD)["repository"])
        self.check_cold_review(THIRD, "--repo", THIRD)

    def test_record_cold_review_uses_settings(self):
        self.check_cold_review(OTHER)

    def test_cleanup_uses_settings(self):
        cleanup = self.load_copy("cleanup-wip-branches")

        def origin(arguments, **_):
            return subprocess.CompletedProcess(arguments, 0, f"https://github.com/{OTHER}.git\n", "")

        git = cleanup.Git(self.checkout, cleanup.Deadline(), origin)
        cleanup.validate_context(git, {"GITHUB_REPOSITORY": OTHER, "GITHUB_REF": "refs/heads/main"})
        with self.assertRaises(cleanup.CleanupError) as refused:
            cleanup.validate_context(git, {"GITHUB_REPOSITORY": THIS_REPOSITORY, "GITHUB_REF": "refs/heads/main"})
        self.assertEqual("cleanup requires this repository on refs/heads/main", str(refused.exception))

    def test_cloud_close_uses_settings(self):
        bundle = cloud_close.synthetic_bundle(self.root / "private-spool")
        source = self.root / "bundle.json"
        for repo, expected in (
            (OTHER, (0, "", "")),
            (THIS_REPOSITORY, (3, "", "project-claude-cloud-close: incomplete evidence\n")),
        ):
            with self.subTest(repo=repo):
                bundle["launch"]["repository"] = repo
                source.write_text(json.dumps(bundle), encoding="utf-8")
                source.chmod(0o600)
                outputs = [self.root / f"{expected[0]}-{name}.json" for name in ("export", "manifest")]
                done = self.run_script("project-claude-cloud-close.py", "--bundle", source,
                                       "--export", outputs[0], "--manifest", outputs[1])
                self.assertEqual(expected, (done.returncode, done.stdout, done.stderr))
                self.assertEqual([expected[0] == 0] * 2, [path.exists() for path in outputs])

    def test_local_usage_uses_settings(self):
        analyzer = self.load_copy("analyze-claude-local-usage")
        connection = self.root / "connection.json"
        connection.write_text(json.dumps({
            "api_url": local_usage.HOST, "api_key": local_usage.KEY, "project_id": local_usage.PROJECT_ID,
        }), encoding="utf-8")
        connection.chmod(0o600)
        for repo, expected in ((OTHER, (0, None, 1)), (THIS_REPOSITORY, (3, "no_counted_rows", None))):
            with self.subTest(repo=repo):
                url = f"https://github.com/{repo}"
                rows = [local_usage.row("user_prompt", repo=url, prompt_length=40, **{"prompt.id": "synthetic"}),
                        local_usage.row("tool_result", repo=url, tool_name="Bash", tool_use_id="synthetic",
                                        tool_result_size_bytes=400, success=True),
                        local_usage.api("synthetic", repo=url)]
                output = io.StringIO()
                with patch("urllib.request.build_opener") as opener, \
                        redirect_stdout(output), redirect_stderr(io.StringIO()):
                    opener.return_value.open.side_effect = [
                        local_usage.Response(local_usage.PROJECT), local_usage.page(rows)]
                    code = analyzer.main([
                        "--session-id", local_usage.SESSION, "--since", local_usage.SINCE,
                        "--until", local_usage.UNTIL, "--connection-file", str(connection)])
                packet = json.loads(output.getvalue())
                self.assertEqual(expected, (code, packet["reason"], packet["calls"]))

    # R5
    def test_scripts_hold_no_identity(self):
        for name in READERS:
            lines = (SCRIPTS / name).read_text(encoding="utf-8").splitlines()
            code = "\n".join(line for line in lines if not line.lstrip().startswith("#"))
            with self.subTest(script=name):
                self.assertNotIn(THIS_REPOSITORY, code)
                self.assertNotIn("haripraghash", code)

    # R4, C1
    def test_committed_settings(self):
        self.assertEqual(COMMITTED, json.loads((SCRIPTS / "repository.json").read_text(encoding="utf-8")))


if __name__ == "__main__":
    unittest.main()
