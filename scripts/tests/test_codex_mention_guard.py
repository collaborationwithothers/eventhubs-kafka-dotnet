"""Exercise the Codex mention guard with literal hook input and a stub gh.

Each test method is one row of a test map. Rows X27 to X40 are in the plan for issue 658.
Rows X16 to X26 were added by decision 7256291883 on issue 646. Every other row is in the
plan for issue 646.
The tests run scripts/codex-mention-guard.py as a subprocess, as a hook client does.
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "codex-mention-guard.py"
REVIEW = "@" + "codex review"
SECURITY = "@" + "codex security review"
MENTION = "@" + "codex"
PREFIX = "Blocked by AGENTS.md hard safety rule 10 ("
SENTENCE = "Write the command names without the at-sign."
LOOKUP_ARGS = [".pull_request != null"]

# The gh stand-in records each argument on its own line, then a line "--".
FAKE_GH = """\
#!/bin/sh
for a in "$@"; do printf '%s\\n' "$a" >> "$CALLS"; done
printf '%s\\n' '--' >> "$CALLS"
case "$FAKE_PR" in
  true) echo true ;;
  false) echo false ;;
  fail) exit 1 ;;
  hang) exec sleep 20 ;;
esac
"""


class Result:
    def __init__(self, process, calls, elapsed_ms):
        self.code = process.returncode
        self.stdout = process.stdout
        self.stderr = process.stderr
        self.calls = calls
        self.elapsed_ms = elapsed_ms

    @property
    def lookups(self):
        return self.calls.count("--")

    def lookup_args(self):
        """Argument lines of the first lookup."""
        return self.calls[: self.calls.index("--")]


class GuardTest(unittest.TestCase):
    maxDiff = None

    def run_guard(self, tool, tool_input, fake_pr=None, files=None, extra_env=None, stdin=None, setup=None):
        with tempfile.TemporaryDirectory() as tmp:
            case = Path(tmp) / "case"
            bin_dir = Path(tmp) / "bin"
            case.mkdir()
            bin_dir.mkdir()
            gh = bin_dir / "gh"
            gh.write_text(FAKE_GH, encoding="utf-8")
            gh.chmod(0o755)
            for name, content in (files or {}).items():
                (case / name).write_text(content, encoding="utf-8")
            if setup is not None:
                setup(case)
            calls_file = Path(tmp) / "calls.txt"
            env = {"PATH": "%s:/usr/bin:/bin" % bin_dir, "HOME": tmp, "CALLS": str(calls_file)}
            if fake_pr is not None:
                env["FAKE_PR"] = fake_pr
            env.update(extra_env or {})
            payload = stdin if stdin is not None else json.dumps(
                {"tool_name": tool, "tool_input": tool_input, "cwd": str(case)}
            )
            started = time.monotonic()
            process = subprocess.run(
                [sys.executable, str(SCRIPT)],
                input=payload,
                capture_output=True,
                text=True,
                env=env,
                cwd=str(case),
                check=False,
            )
            elapsed_ms = (time.monotonic() - started) * 1000
            calls = calls_file.read_text(encoding="utf-8").splitlines() if calls_file.exists() else []
            return Result(process, calls, elapsed_ms)

    def bash(self, command, **kwargs):
        return self.run_guard("Bash", {"command": command}, **kwargs)

    def mcp(self, tool, tool_input, server="github", **kwargs):
        return self.run_guard("mcp__%s__%s" % (server, tool), tool_input, **kwargs)

    def assert_allow(self, result, lookups=0):
        self.assertEqual(result.code, 0, result.stderr)
        self.assertEqual(result.stdout, "")
        self.assertEqual(result.lookups, lookups)

    def assert_block(self, result, code, lookups=0):
        self.assertEqual(result.code, 2, result.stderr)
        self.assertEqual(result.stdout, "")
        self.assertTrue(result.stderr.splitlines()[0].startswith(PREFIX + code + "):"), result.stderr)
        self.assertIn(SENTENCE, result.stderr)
        self.assertEqual(result.lookups, lookups)

    def assert_one_lookup(self, result, endpoint, full=True):
        self.assertEqual(result.lookups, 1)
        args = result.lookup_args()
        expected = ["api", endpoint] + (["--jq"] + LOOKUP_ARGS if full else [])
        self.assertEqual(args, expected)

    # ---- Bash rows

    def test_B01(self):
        self.assert_allow(self.bash("ls -la"), 0)

    def test_B02(self):
        self.assert_allow(self.bash("grep -n '%s' AGENTS.md" % MENTION), 0)

    def test_B03(self):
        command = "gh api repos/o/r/issues/5/comments --jq '.[].body | select(test(\"%s\"))'" % MENTION
        self.assert_allow(self.bash(command))

    def test_B04(self):
        self.assert_allow(self.bash("gh api -X GET search/issues -f q='%s'" % MENTION))

    def test_B05(self):
        command = "gh api -X POST repos/o/r/issues/5/comments -f body='Run %s later'" % REVIEW
        self.assert_block(self.bash(command), "codex-mention-form", 0)

    def test_B06(self):
        command = "gh api -X POST repos/o/r/issues/5/comments -f body='`%s`'" % REVIEW
        self.assert_block(self.bash(command), "codex-mention-form")

    def test_B07(self):
        command = "gh api -X POST repos/o/r/issues/5/comments -f body='%s'" % REVIEW
        result = self.bash(command, fake_pr="true")
        self.assert_allow(result, 1)
        self.assert_one_lookup(result, "repos/o/r/issues/5")

    def test_B08(self):
        command = "gh api -X POST repos/o/r/issues/5/comments -f body='%s'" % REVIEW
        self.assert_block(self.bash(command, fake_pr="false"), "codex-mention-issue", 1)

    def test_B09(self):
        command = "gh api -X POST repos/o/r/issues/5/comments -f body='%s'" % REVIEW
        self.assert_block(self.bash(command, fake_pr="fail"), "codex-mention-lookup", 1)

    def test_B10(self):
        command = "gh api -X POST repos/o/r/issues/5/comments -f body='%s'" % REVIEW
        result = self.bash(command, fake_pr="hang")
        self.assert_block(result, "codex-mention-lookup", 1)
        self.assertLess(result.elapsed_ms, 15000)

    def test_B11(self):
        command = "gh api repos/{owner}/{repo}/issues/5/comments -f body='%s'" % SECURITY
        result = self.bash(command, fake_pr="true")
        self.assert_allow(result, 1)
        self.assertEqual(result.lookup_args()[:2], ["api", "repos/{owner}/{repo}/issues/5"])

    def test_B12(self):
        command = "gh api -X POST repos/o/r/issues/5/comments -f body='@Codex review'"
        self.assert_block(self.bash(command), "codex-mention-form", 0)

    def test_B13(self):
        command = "gh api -X POST repos/o/r/issues/5/comments -f body='%s  review'" % MENTION
        self.assert_block(self.bash(command), "codex-mention-form")

    def test_B14(self):
        result = self.bash(
            "gh api repos/o/r/issues/5/comments -F body=@b.txt",
            fake_pr="true",
            files={"b.txt": "  %s\n" % REVIEW},
        )
        self.assert_allow(result, 1)

    def test_B15(self):
        result = self.bash(
            "gh api repos/o/r/issues/5/comments -F body=@b.txt",
            files={"b.txt": "see @CODEX"},
        )
        self.assert_block(result, "codex-mention-form")

    def test_B16(self):
        result = self.bash(
            "gh api repos/o/r/issues/5/comments -f body=@b.txt",
            files={"b.txt": REVIEW},
        )
        self.assert_allow(result, 0)

    def test_B17(self):
        self.assert_block(
            self.bash("gh api repos/o/r/issues/5/comments -F body=@missing.txt"),
            "codex-mention-unreadable",
        )

    def test_B18(self):
        command = "gh api repos/o/r/issues/5/comments --input - <<'EOF'\n{\"body\":\"hello\"}\nEOF"
        self.assert_allow(self.bash(command))

    def test_B19(self):
        command = "jq -n '{body:\"x\"}' | gh api repos/o/r/issues/5/comments --input -"
        self.assert_block(self.bash(command), "codex-mention-unreadable")

    def test_B20(self):
        result = self.bash(
            "gh api repos/o/r/issues/5/comments --input in.json",
            fake_pr="true",
            files={"in.json": json.dumps({"body": REVIEW})},
        )
        self.assert_allow(result, 1)

    def test_B21(self):
        command = "gh api -X PATCH repos/o/r/issues/comments/9 -f body='%s'" % REVIEW
        self.assert_block(self.bash(command), "codex-mention-edit", 0)

    def test_B22(self):
        command = "gh api repos/o/r/pulls/7/reviews -f body='%s' -f event=COMMENT" % REVIEW
        self.assert_allow(self.bash(command), 0)

    def test_B23(self):
        command = (
            "gh api graphql -f query='mutation { addComment(input: "
            '{subjectId: "X", body: "%s"}) { clientMutationId } }\'' % REVIEW
        )
        self.assert_block(self.bash(command), "codex-mention-form")

    def test_B24(self):
        self.assert_allow(self.bash("gh pr comment 7 --body '%s'" % REVIEW), 0)

    def test_B25(self):
        self.assert_block(self.bash("gh issue comment 5 --body '%s'" % REVIEW), "codex-mention-issue")

    def test_B26(self):
        self.assert_block(
            self.bash("gh pr comment 7 --edit-last --body '%s'" % REVIEW), "codex-mention-edit"
        )

    def test_B27(self):
        result = self.bash(
            "gh pr create --title t --body-file d.md",
            files={"d.md": "Ask for %s after the push." % REVIEW},
        )
        self.assert_block(result, "codex-mention-form")

    def test_B28(self):
        command = "gh pr comment 7 --body '%s' && gh pr comment 8 --body '%s'" % (REVIEW, REVIEW)
        self.assert_block(self.bash(command), "codex-mention-form")

    def test_B29(self):
        command = 'echo "%s" > n.txt && gh api -X POST repos/o/r/issues/5/comments -f body=hi' % MENTION
        self.assert_block(self.bash(command), "codex-mention-form")

    def test_B30(self):
        command = "gh api -X POST repos/o/r/issues/5/comments -f body=\"it's %s" % MENTION
        self.assert_block(self.bash(command), "codex-mention-unreadable")

    def test_B31(self):
        self.assert_allow(self.bash('echo "don\'t'))

    def test_B32(self):
        command = "GH_REPO=o/r gh api repos/o/r/issues -f title=t -f body='ask %s'" % MENTION
        self.assert_block(self.bash(command), "codex-mention-issue")

    def test_B33(self):
        self.assert_block(
            self.bash("gh issue new --title t --body 'see %s'" % MENTION), "codex-mention-issue"
        )

    def test_B34(self):
        self.assert_block(
            self.bash("gh pr new --title t --body 'see %s'" % MENTION), "codex-mention-form"
        )

    def test_B35(self):
        self.assert_block(
            self.bash("gh issue -R o/r comment 5 --body 'see %s'" % MENTION), "codex-mention-issue"
        )

    def test_B36(self):
        self.assert_block(
            self.bash("/usr/bin/gh pr comment 7 --body 'see %s'" % MENTION), "codex-mention-form"
        )

    # ---- MCP rows

    def comment_input(self, body, number=5):
        return {"owner": "o", "repo": "r", "issue_number": number, "body": body}

    def test_M01(self):
        result = self.mcp("add_issue_comment", self.comment_input("Please run %s" % REVIEW))
        self.assert_block(result, "codex-mention-form", 0)

    def test_M02(self):
        result = self.mcp("add_issue_comment", self.comment_input(REVIEW), fake_pr="true")
        self.assert_allow(result, 1)
        self.assert_one_lookup(result, "repos/o/r/issues/5")

    def test_M03(self):
        result = self.mcp("add_issue_comment", self.comment_input(REVIEW), fake_pr="false")
        self.assert_block(result, "codex-mention-issue", 1)

    def test_M04(self):
        result = self.mcp("add_issue_comment", self.comment_input(REVIEW), fake_pr="fail")
        self.assert_block(result, "codex-mention-lookup", 1)

    def test_M05(self):
        tool_input = {"owner": "o", "repo": "r", "issue_number": 5, "reaction": "+1"}
        self.assert_allow(self.mcp("add_issue_comment", tool_input), 0)

    def test_M06(self):
        tool_input = {"owner": "o", "repo": "r", "comment_id": 9, "body": REVIEW}
        self.assert_block(self.mcp("update_issue_comment", tool_input), "codex-mention-edit")

    def test_M07(self):
        tool_input = {"method": "create", "owner": "o", "repo": "r", "pullNumber": 7, "body": REVIEW, "event": "COMMENT"}
        self.assert_allow(self.mcp("pull_request_review_write", tool_input), 0)

    def test_M08(self):
        tool_input = {"method": "resolve_thread", "owner": "o", "repo": "r", "pullNumber": 7, "threadId": "PRRT_x"}
        self.assert_allow(self.mcp("pull_request_review_write", tool_input))

    def test_M09(self):
        tool_input = {"owner": "o", "repo": "r", "pullNumber": 7, "path": "a.md", "body": REVIEW, "subjectType": "FILE"}
        self.assert_allow(self.mcp("add_comment_to_pending_review", tool_input))

    def test_M10(self):
        tool_input = {"owner": "o", "repo": "r", "pullNumber": 7, "commentId": 3, "body": "Fixed; %s" % REVIEW}
        self.assert_block(self.mcp("add_reply_to_pull_request_comment", tool_input), "codex-mention-form")

    def test_M11(self):
        tool_input = {"owner": "o", "repo": "r", "title": "t", "head": "h", "base": "main",
                      "body": "Ask for `%s` after the push." % REVIEW}
        self.assert_block(self.mcp("create_pull_request", tool_input), "codex-mention-form")

    def test_M12(self):
        tool_input = {"owner": "o", "repo": "r", "title": REVIEW, "head": "h", "base": "main", "body": REVIEW}
        self.assert_block(self.mcp("create_pull_request", tool_input), "codex-mention-form")

    def test_M13(self):
        tool_input = {"owner": "o", "repo": "r", "pullNumber": 7, "body": REVIEW}
        self.assert_block(self.mcp("update_pull_request", tool_input), "codex-mention-edit")

    def test_M14(self):
        tool_input = {"method": "create", "owner": "o", "repo": "r", "title": "t", "body": REVIEW}
        self.assert_block(self.mcp("issue_write", tool_input), "codex-mention-issue")

    def test_M15(self):
        tool_input = {"method": "update", "owner": "o", "repo": "r", "issue_number": 5, "body": "see %s" % MENTION}
        self.assert_block(self.mcp("issue_write", tool_input), "codex-mention-edit")

    def test_M16(self):
        tool_input = {"owner": "o", "repo": "r", "path": "AGENTS.md", "content": MENTION, "message": "m", "branch": "b"}
        self.assert_allow(self.mcp("create_or_update_file", tool_input))

    def test_M17(self):
        self.assert_allow(self.mcp("notion-create-pages", {"content": MENTION}, server="notion"))

    def test_M18(self):
        result = self.mcp("add_issue_comment", self.comment_input("no mention here"))
        self.assert_allow(result, 0)

    # ---- Error rows

    def test_E01(self):
        self.assert_block(self.run_guard(None, None, stdin="not json %s" % MENTION), "codex-mention-error")

    def test_E02(self):
        result = self.run_guard(None, None, stdin="not json")
        self.assertEqual(result.code, 0)
        self.assertEqual(result.stdout, "")
        self.assertEqual(len(result.stderr.splitlines()), 1)
        self.assertEqual(result.lookups, 0)

    # ---- Extra rows

    def test_X01(self):
        command = ["bash", "-lc", "gh pr comment 7 --body 'see %s'" % MENTION]
        self.assert_block(self.bash(command), "codex-mention-form")

    def test_X02(self):
        tool_input = {"owner": "o", "repo": "r", "comment_id": 9, "body": REVIEW}
        result = self.mcp("update_issue_comment", tool_input, server="GitHub")
        self.assert_block(result, "codex-mention-edit")

    def test_X03(self):
        result = self.mcp("add_issue_comment", self.comment_input("see %s" % MENTION), server="gitlab")
        self.assert_allow(result)

    def test_X04(self):
        command = "bash -lc \"gh pr comment 7 --body 'see %s'\"" % MENTION
        self.assert_block(self.bash(command), "codex-mention-form")

    def test_X05(self):
        command = 'gh api repos/o/r/issues/5/comments -f body="$(cat note.md)"'
        self.assert_block(self.bash(command), "codex-mention-unreadable", 0)

    def test_X06(self):
        self.assert_block(self.bash('gh pr comment 7 --body "$BODY"'), "codex-mention-unreadable")

    def test_X07(self):
        self.assert_allow(self.bash("gh pr comment 7 --body '$HOME is literal here'"))

    def test_X08(self):
        command = "env GH_TOKEN=x gh pr comment 7 --body 'see %s'" % MENTION
        self.assert_block(self.bash(command), "codex-mention-unreadable")

    def test_X09(self):
        self.assert_allow(self.bash("timeout 10 gh api -X GET search/issues -f q=x"))

    def test_X10(self):
        command = "gh pr comment 7 --body-file - <<EOF\n$(whoami)\nEOF"
        self.assert_block(self.bash(command), "codex-mention-unreadable")

    def test_X11(self):
        command = "gh pr comment 7 --body-file - <<'EOF'\n%s\nEOF" % REVIEW
        self.assert_allow(self.bash(command), 0)

    def test_X12(self):
        command = "gh api repos/o/r/issues/5/comments --input - <<'EOF'\n{\"body\":\"%s\"}\nEOF" % REVIEW
        self.assert_allow(self.bash(command, fake_pr="true"), 1)

    def test_X13(self):
        command = "gh issue comment 5 --body 'see %s' && gh pr comment 7 --body hi" % MENTION
        self.assert_block(self.bash(command), "codex-mention-form")

    def test_X14(self):
        command = "bash -lc \"gh pr comment 7 --body '$X'\""
        self.assert_block(self.bash(command), "codex-mention-unreadable")

    def test_X15(self):
        extra = {"CLAUDE_PROJECT_DIR": "/nonexistent-646", "CODEX_HOME": "/nonexistent-646"}
        self.assert_allow(self.bash("gh pr comment 7 --body '%s'" % REVIEW, extra_env=extra), 0)

    # ---- Rows added for the findings of pull request 653 (Hari's three and Codex's three)

    def test_X16(self):
        command = "gh -R o/r issue comment 5 --body 'see %s'" % MENTION
        self.assert_block(self.bash(command), "codex-mention-issue")

    def test_X17(self):
        command = "gh --repo=o/r issue comment 5 --body 'see %s'" % MENTION
        self.assert_block(self.bash(command), "codex-mention-issue")

    def test_X18(self):
        self.assert_block(self.bash("gh issue comment 5 --body '@co''dex'"), "codex-mention-issue")

    def test_X19(self):
        body = '{"body": "\\u0040codex review"}'  # a JSON escape for the at-sign
        command = "gh api repos/o/r/issues/5/comments --input in.json"
        result = self.bash(command, fake_pr="false", files={"in.json": body})
        self.assert_block(result, "codex-mention-issue", 1)

    def test_X20(self):
        command = "cd out && gh issue comment 5 --body-file body.txt"
        self.assert_block(self.bash(command, files={"body.txt": "harmless"}), "codex-mention-unreadable")

    def test_X21(self):
        command = "cd .. && gh pr comment 7 --body '%s'" % REVIEW
        self.assert_allow(self.bash(command), 0)

    def test_X22(self):
        command = "gh api --hostname ghe.example.com -X POST repos/o/r/issues/5/comments -f body='%s'" % REVIEW
        result = self.bash(command, fake_pr="true")
        self.assert_allow(result, 1)
        self.assertEqual(
            result.lookup_args(),
            ["api", "repos/o/r/issues/5", "--hostname", "ghe.example.com", "--jq"] + LOOKUP_ARGS,
        )

    def test_X23(self):
        command = "GH_HOST=ghe.example.com gh api -X POST repos/o/r/issues/5/comments -f body='%s'" % REVIEW
        result = self.bash(command, fake_pr="true")
        self.assert_allow(result, 1)
        self.assertEqual(result.lookup_args()[2:4], ["--hostname", "ghe.example.com"])

    def test_X24(self):
        command = "gh api --hostname \"$H\" -X POST repos/o/r/issues/5/comments -f body='%s'" % REVIEW
        self.assert_block(self.bash(command, fake_pr="true"), "codex-mention-lookup", 0)

    def test_X25(self):
        def make_fifo(case):
            os.mkfifo(str(case / "pipe.txt"))

        command = "gh issue comment 5 --body-file pipe.txt"
        result = self.bash(command, setup=make_fifo)
        self.assert_block(result, "codex-mention-unreadable")
        self.assertLess(result.elapsed_ms, 5000)

    def test_X26(self):
        command = "gh issue comment 5 --body-file big.txt"
        result = self.bash(command, files={"big.txt": "a" * (1048576 + 1)})
        self.assert_block(result, "codex-mention-unreadable")

    # ---- Rows for the mention count (issue 658)

    def test_X27(self):
        command = "echo '%s' && gh pr comment 7 --body '@co''dex review'" % MENTION
        self.assert_block(self.bash(command), "codex-mention-form")

    def test_X28(self):
        body = '{"%s": 1, "body": "\\u0040codex review"}' % MENTION
        command = "gh api repos/o/r/issues/5/comments --input in.json"
        self.assert_block(self.bash(command, fake_pr="true", files={"in.json": body}), "codex-mention-form")

    def test_X29(self):
        body = '{"%s": 1, "body": "\\u0040codex review"}' % MENTION
        command = "gh api repos/o/r/issues/5/comments --input - <<'EOF'\n%s\nEOF" % body
        self.assert_block(self.bash(command, fake_pr="true"), "codex-mention-form")

    def test_X30(self):
        self.assert_block(self.bash("bash -c 'gh issue comment 5 --body @co'\"dex\"' hi'"), "codex-mention-issue")

    def test_X31(self):
        self.assert_block(self.bash("bash -c \"gh issue comment 5 --body @co\"dex"), "codex-mention-issue")

    def test_X32(self):
        self.assert_block(self.bash("bash -c 'gh pr comment 7 --body @co'\"dex\"' please'"), "codex-mention-form")

    def test_X33(self):
        command = "echo '%s' && bash -c 'gh pr comment 7 --body \"@co'\"dex\"' review\"'" % MENTION
        self.assert_block(self.bash(command), "codex-mention-form")

    def test_X34(self):
        command = "bash -c 'bash -c \"gh issue comment 5 --body @co'\"dex\"'\"'"
        self.assert_block(self.bash(command), "codex-mention-issue")

    def test_X35(self):
        command = "bash -c 'gh issue comment 5 --body-file - <<EOF\nhi @co'\"dex\"'\nEOF'"
        self.assert_block(self.bash(command), "codex-mention-issue")

    def test_X36(self):
        body = '{"body": "\\u0040codex hi", "body": "%s"}' % REVIEW
        command = "gh api repos/o/r/issues/5/comments --input in.json"
        self.assert_block(self.bash(command, fake_pr="true", files={"in.json": body}), "codex-mention-form")

    def test_X37(self):
        body = '{"\\u0040codex": 1, "body": "hi"}'
        command = "gh api repos/o/r/issues/5/comments --input in.json"
        self.assert_block(self.bash(command, fake_pr="true", files={"in.json": body}), "codex-mention-form")

    def test_X38(self):
        command = "bash -c 'gh pr comment 7 --body \"@co'\"dex\"' review\"'"
        self.assert_allow(self.bash(command), 0)

    def test_X39(self):
        body = '{"body": "\\u0040codex review"}'
        command = "gh api repos/o/r/issues/5/comments --input in.json"
        self.assert_allow(self.bash(command, fake_pr="true", files={"in.json": body}), 1)

    def test_X40(self):
        command = "bash -c 'echo @co'\"dex\" && gh pr comment 7 --body '%s'" % REVIEW
        self.assert_allow(self.bash(command), 0)


if __name__ == "__main__":
    unittest.main()
