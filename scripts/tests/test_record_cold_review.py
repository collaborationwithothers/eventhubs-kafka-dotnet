"""Exercise scripts/record-cold-review.py offline with a fake gh."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "record-cold-review.py"
REPO = "collaborationwithothers/eventhubs-kafka-dotnet"
REVIEWED = "83ee114bf7006f18e72597ed676352b4b5f15193"
COMPARISON = "7dfb6fa4f5cc9006b1b8099cee7e1583300ec2c2"

# Fake gh stand-in: logs argv and stdin, serves canned JSON by route, answers
# a POST with a created comment, and fails any other call with HTTP 404.
FAKE_GH = """\
import json
from pathlib import Path
import sys

state_dir = Path(__file__).resolve().parent
args = sys.argv[1:]
stdin = sys.stdin.read() if "--input" in args else ""
with (state_dir / "calls.jsonl").open("a", encoding="utf-8") as calls:
    print(json.dumps({"argv": args, "stdin": stdin}), file=calls)
routes = json.loads((state_dir / "routes.json").read_text(encoding="utf-8"))
if args[:2] == ["api", "--method"] and args[2] == "POST":
    print(json.dumps({"html_url": "https://example.invalid/comment/1"}))
    sys.exit(0)
if len(args) == 2 and args[0] == "api" and args[1] in routes:
    print(json.dumps(routes[args[1]]))
    sys.exit(0)
sys.stderr.write("gh: Not Found (HTTP 404)\\n")
sys.exit(1)
"""

CLEAN_REPORT = """\
Review mode: focused. Reviewed revision: staged index.

Specification comparison: all met.

Findings: none at P0 or P1

Pre-existing (not blocking):
- P1  docs/agents/factory.md:12  rule  an old problem  evidence
Report: complete
"""

FINDINGS_REPORT = """\
Review mode: comprehensive.

- P1  docs/agents/factory.md:129  pull-requests.md rule 7  drops the old rule  see line 129
* `P2` .agents/skills/implement-plan/SKILL.md:19 writing standards  "reads" contradicts "edits"
P0  scripts/x.py:4-9  AGENTS.md hard safety rule 7  adds a tenant ID @codex review and @Codex_bot  line 4
P1  docs/agents/pull-requests.md:-23  rule 8  removes the review budget  comparison line 23

`Findings: 3 at P0 or P1`

Report: complete
"""


def comments_route(page):
    return f"repos/{REPO}/issues/851/comments?per_page=100&page={page}"


def record_comment(round_number, mode, reviewed, association="MEMBER", staged=False):
    record = {"schema": "cold-review-record-v1", "round": round_number, "mode": mode,
              "reviewed_revision": reviewed, "staged": staged}
    return {
        "body": f"<!-- cold-review-record:v1 -->\nsummary\n\n```json\n{json.dumps(record)}\n```\n",
        "author_association": association,
        "html_url": "https://example.invalid/existing",
    }


class RecordColdReviewTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.bin = self.root / "bin"
        self.bin.mkdir()
        fake = self.bin / "gh"
        fake.write_text(f"#!{sys.executable}\n{FAKE_GH}", encoding="utf-8")
        fake.chmod(0o755)
        self.routes = {f"repos/{REPO}/pulls/851": {"number": 851}, comments_route(1): []}

    def tearDown(self):
        self.tmp.cleanup()

    def run_script(self, report_text, *extra, round_number="1", mode="focused"):
        (self.bin / "routes.json").write_text(json.dumps(self.routes), encoding="utf-8")
        report = self.root / "report.md"
        report.write_text(report_text, encoding="utf-8")
        env = dict(os.environ, PATH=f"{self.bin}{os.pathsep}{os.environ['PATH']}")
        argv = [sys.executable, "-I", str(SCRIPT), "--pr", "851", "--report", str(report),
                "--round", round_number, "--mode", mode, "--reviewed", REVIEWED,
                "--comparison", COMPARISON, *extra]
        return subprocess.run(argv, capture_output=True, text=True, env=env, timeout=60)

    def calls(self):
        path = self.bin / "calls.jsonl"
        if not path.exists():
            return []
        return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]

    def posted_record(self):
        posts = [call for call in self.calls() if "POST" in call["argv"]]
        self.assertEqual(len(posts), 1)
        body = json.loads(posts[0]["stdin"])["body"]
        self.assertTrue(body.startswith("<!-- cold-review-record:v1 -->\n"))
        return body, json.loads(body.split("```json\n", 1)[1].split("\n```", 1)[0])

    def test_clean_round_posts_record_and_ignores_pre_existing_rows(self):
        result = self.run_script(CLEAN_REPORT)
        self.assertEqual(result.returncode, 0, result.stderr)
        body, record = self.posted_record()
        self.assertIn("Cold review round 1 (focused) of `83ee114bf700`: Findings: none at P0 or P1.", body)
        self.assertEqual(record, {
            "schema": "cold-review-record-v1", "pull_request": 851, "round": 1, "mode": "focused",
            "reviewed_revision": REVIEWED, "staged": False, "comparison_revision": COMPARISON,
            "report_complete": True, "p0_p1_count": 0, "findings": [],
        })

    def test_findings_rows_are_parsed_in_several_markdown_forms(self):
        result = self.run_script(FINDINGS_REPORT, mode="comprehensive")
        self.assertEqual(result.returncode, 0, result.stderr)
        body, record = self.posted_record()
        self.assertEqual(record["p0_p1_count"], 3)
        self.assertEqual(
            [(f["severity"], f["path"], f["line"], f["removed_line"]) for f in record["findings"]],
            [("P1", "docs/agents/factory.md", 129, False),
             ("P2", ".agents/skills/implement-plan/SKILL.md", 19, False),
             ("P0", "scripts/x.py", 4, False),
             ("P1", "docs/agents/pull-requests.md", 23, True)],
        )
        self.assertNotIn("@codex", body.lower())
        self.assertIn("adds a tenant ID codex review and Codex_bot", record["findings"][2]["text"])

    def test_count_mismatch_is_rejected_before_any_github_call(self):
        report = FINDINGS_REPORT.replace("Findings: 3 at P0 or P1", "Findings: 1 at P0 or P1")
        result = self.run_script(report)
        self.assertEqual(result.returncode, 2)
        self.assertIn("reports 1 at P0 or P1, but 3 P0 or P1 rows", result.stderr)
        self.assertEqual(self.calls(), [])

    def test_missing_or_duplicate_result_line_is_rejected(self):
        for report in ("no result line here\n", CLEAN_REPORT + "Findings: none at P0 or P1\n"):
            with self.subTest(report=report[:20]):
                result = self.run_script(report)
                self.assertEqual(result.returncode, 2)
                self.assertIn("exactly one result line", result.stderr)

    def test_complete_line_is_parsed_in_several_markdown_forms(self):
        forms = (
            "Report: complete",
            "- Report: complete",
            "* Report: complete",
            "+ Report: complete",
            "> Report: complete",
            "**Report: complete**",
            "- `Report: complete`.",
        )
        for form in forms:
            with self.subTest(form=form):
                self.reset_calls()
                report = CLEAN_REPORT.replace("Report: complete", form)
                result = self.run_script(report)
                self.assertEqual(result.returncode, 0, result.stderr)
                _, record = self.posted_record()
                self.assertIs(record["report_complete"], True)

    def test_missing_or_incomplete_report_line_is_rejected_before_any_github_call(self):
        cases = (
            CLEAN_REPORT.replace("Report: complete\n", ""),
            CLEAN_REPORT.replace("Report: complete", "Report: incomplete"),
            CLEAN_REPORT.replace("Report: complete", "Report: complete (partial)"),
            CLEAN_REPORT.replace("Report: complete", "Note: Report: complete"),
        )
        for report in cases:
            with self.subTest(tail=report.splitlines()[-1]):
                self.reset_calls()
                result = self.run_script(report)
                self.assertEqual(result.returncode, 2)
                self.assertIn("record-cold-review: error:", result.stderr)
                self.assertIn("docs/agents/pull-requests.md rule 8", result.stderr)
                self.assertIn(".agents/skills/repo-review/SKILL.md", result.stderr)
                self.assertEqual(self.calls(), [])

    def test_same_round_already_recorded_posts_nothing(self):
        self.routes[comments_route(1)] = [record_comment(1, "focused", REVIEWED)]
        result = self.run_script(CLEAN_REPORT)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("already recorded", result.stdout)
        self.assertFalse(any("POST" in call["argv"] for call in self.calls()))

    def test_staged_round_is_labelled(self):
        result = self.run_script(CLEAN_REPORT, "--staged")
        self.assertEqual(result.returncode, 0, result.stderr)
        body, record = self.posted_record()
        self.assertTrue(record["staged"])
        self.assertIn("of the index staged on `83ee114bf700`", body)

    def test_same_round_with_other_data_is_a_numbering_conflict(self):
        for existing in (record_comment(1, "comprehensive", REVIEWED),
                         record_comment(1, "focused", COMPARISON),
                         record_comment(1, "focused", REVIEWED, staged=True)):
            with self.subTest(existing=existing["body"][-120:]):
                self.routes[comments_route(1)] = [existing]
                result = self.run_script(CLEAN_REPORT)
                self.assertEqual(result.returncode, 2)
                self.assertIn("already recorded with a different mode or revision", result.stderr)
                self.assertFalse(any("POST" in call["argv"] for call in self.calls()))

    def test_other_round_or_untrusted_record_does_not_block_posting(self):
        self.routes[comments_route(1)] = [
            record_comment(2, "focused", REVIEWED),
            record_comment(1, "focused", REVIEWED, association="NONE"),
        ]
        result = self.run_script(CLEAN_REPORT)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.posted_record()

    def test_comment_pages_are_followed_and_capped(self):
        filler = [{"body": "x", "author_association": "MEMBER"}] * 100
        self.routes[comments_route(1)] = filler
        self.routes[comments_route(2)] = [record_comment(1, "focused", REVIEWED)]
        result = self.run_script(CLEAN_REPORT)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("already recorded", result.stdout)
        result = self.run_script(CLEAN_REPORT, "--max-pages", "1")
        self.assertEqual(result.returncode, 3)
        self.assertIn("raise --max-pages", result.stderr)

    def test_dry_run_prints_and_calls_nothing(self):
        result = self.run_script(CLEAN_REPORT, "--dry-run")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(result.stdout.startswith("<!-- cold-review-record:v1 -->\n"))
        self.assertEqual(self.calls(), [])

    def test_unknown_pull_request_fails_closed(self):
        del self.routes[f"repos/{REPO}/pulls/851"]
        result = self.run_script(CLEAN_REPORT)
        self.assertEqual(result.returncode, 3)
        self.assertIn("record-cold-review: error:", result.stderr)

    def test_argument_bounds(self):
        cases = [
            ("--round", "0"), ("--round", "21"), ("--max-pages", "0"), ("--max-pages", "101"),
            ("--repo", "bad"), ("--reviewed", "main"), ("--reviewed", REVIEWED[:7]),
            ("--reviewed", REVIEWED + "\n"), ("--comparison", "xyz"),
            ("--comparison", COMPARISON + "\n"), ("--mode", "quick"),
        ]
        for flag, value in cases:
            with self.subTest(flag=flag, value=value):
                self.reset_calls()
                result = self.run_script(CLEAN_REPORT, flag, value)
                self.assertEqual(result.returncode, 2)
                self.assertIn("record-cold-review: error:", result.stderr)
                self.assertEqual(self.calls(), [])


    def run_raw(self, *argv):
        (self.bin / "routes.json").write_text(json.dumps(self.routes), encoding="utf-8")
        env = dict(os.environ, PATH=f"{self.bin}{os.pathsep}{os.environ['PATH']}")
        return subprocess.run(
            [sys.executable, "-I", str(SCRIPT), *argv],
            capture_output=True,
            text=True,
            env=env,
            timeout=60,
        )

    def reset_calls(self):
        path = self.bin / "calls.jsonl"
        if path.exists():
            path.unlink()

    def disposition_comment(
        self,
        round_number,
        finding_index,
        disposition,
        fix_commit=None,
        reason=None,
        association="MEMBER",
        user=None,
        html_url="https://example.invalid/disposition/existing",
    ):
        record = {
            "schema": "cold-review-disposition-v1",
            "pull_request": 851,
            "round": round_number,
            "finding_index": finding_index,
            "disposition": disposition,
            "fix_commit": fix_commit,
            "reason": reason,
        }
        comment = {
            "body": f"<!-- cold-review-disposition:v1 -->\nsummary\n\n```json\n{json.dumps(record)}\n```\n",
            "author_association": association,
            "html_url": html_url,
        }
        if user is not None:
            comment["user"] = user
        return comment

    def test_disposition_dry_run_and_reason_sanitization(self):
        upper_sha = "8D8C0F4" + "A" * 33
        lower_sha = upper_sha.lower()

        res_fixed = self.run_raw(
            "--disposition", "fixed", "--pr", "851", "--round", "1",
            "--finding", "1", "--fix-commit", upper_sha, "--dry-run",
        )
        self.assertEqual(res_fixed.returncode, 0, res_fixed.stderr)
        self.assertEqual(self.calls(), [])
        self.assertTrue(res_fixed.stdout.startswith("<!-- cold-review-disposition:v1 -->\n"))
        self.assertIn(
            f"Cold review round 1 finding 1 disposition: fixed in `{lower_sha[:12]}`.",
            res_fixed.stdout,
        )
        fixed_json = json.loads(res_fixed.stdout.split("```json\n", 1)[1].split("\n```", 1)[0])
        self.assertEqual(
            fixed_json,
            {
                "schema": "cold-review-disposition-v1",
                "pull_request": 851,
                "round": 1,
                "finding_index": 1,
                "disposition": "fixed",
                "fix_commit": lower_sha,
                "reason": None,
            },
        )

        res_nv = self.run_raw(
            "--disposition", "not_valid", "--pr", "851", "--round", "1",
            "--finding", "2", "--reason", "see @codex `rule`", "--dry-run",
        )
        self.assertEqual(res_nv.returncode, 0, res_nv.stderr)
        self.assertEqual(self.calls(), [])
        self.assertNotIn("@codex", res_nv.stdout.lower())
        self.assertIn("Cold review round 1 finding 2 disposition: not_valid.", res_nv.stdout)
        nv_json = json.loads(res_nv.stdout.split("```json\n", 1)[1].split("\n```", 1)[0])
        self.assertEqual(
            nv_json,
            {
                "schema": "cold-review-disposition-v1",
                "pull_request": 851,
                "round": 1,
                "finding_index": 2,
                "disposition": "not_valid",
                "fix_commit": None,
                "reason": "see codex 'rule'",
            },
        )

        res_long = self.run_raw(
            "--disposition", "not_valid", "--pr", "851", "--round", "1",
            "--finding", "1", "--reason", "x" * 501, "--dry-run",
        )
        self.assertEqual(res_long.returncode, 0, res_long.stderr)
        self.assertEqual(self.calls(), [])
        long_json = json.loads(res_long.stdout.split("```json\n", 1)[1].split("\n```", 1)[0])
        self.assertEqual(len(long_json["reason"]), 500)
        self.assertTrue(long_json["reason"].endswith("..."))
        self.assertEqual(long_json["reason"], "x" * 497 + "...")

    def test_disposition_argument_validation_and_conflicts(self):
        sha = "8d8c0f4" + "0" * 33
        cases = {
            "fixed without fix-commit": ["--disposition", "fixed", "--pr", "851", "--round", "1", "--finding", "1"],
            "not_valid with fix-commit": ["--disposition", "not_valid", "--pr", "851", "--round", "1", "--finding", "1", "--fix-commit", sha],
            "short fix-commit": ["--disposition", "fixed", "--pr", "851", "--round", "1", "--finding", "1", "--fix-commit", "abc123"],
            "trailing newline fix-commit": ["--disposition", "fixed", "--pr", "851", "--round", "1", "--finding", "1", "--fix-commit", sha + "\n"],
            "finding 0": ["--disposition", "not_valid", "--pr", "851", "--round", "1", "--finding", "0"],
            "mixed report": ["--disposition", "fixed", "--pr", "851", "--round", "1", "--finding", "1", "--fix-commit", sha, "--report", "r.md"],
            "mixed mode": ["--disposition", "fixed", "--pr", "851", "--round", "1", "--finding", "1", "--fix-commit", sha, "--mode", "focused"],
            "mixed reviewed": ["--disposition", "fixed", "--pr", "851", "--round", "1", "--finding", "1", "--fix-commit", sha, "--reviewed", sha],
            "mixed staged": ["--disposition", "fixed", "--pr", "851", "--round", "1", "--finding", "1", "--fix-commit", sha, "--staged"],
            "mixed comparison": ["--disposition", "fixed", "--pr", "851", "--round", "1", "--finding", "1", "--fix-commit", sha, "--comparison", sha],
            "finding without disposition": ["--pr", "851", "--round", "1", "--finding", "1", "--report", "r.md", "--mode", "focused", "--reviewed", sha, "--comparison", sha],
            "fix-commit without disposition": ["--pr", "851", "--round", "1", "--fix-commit", sha, "--report", "r.md", "--mode", "focused", "--reviewed", sha, "--comparison", sha],
            "reason without disposition": ["--pr", "851", "--round", "1", "--reason", "note", "--report", "r.md", "--mode", "focused", "--reviewed", sha, "--comparison", sha],
        }
        for name, argv in cases.items():
            with self.subTest(name=name):
                self.reset_calls()
                result = self.run_raw(*argv)
                self.assertEqual(result.returncode, 2, (name, result.stderr))
                self.assertIn("record-cold-review: error:", result.stderr)
                self.assertEqual(self.calls(), [])

    def test_disposition_posts_and_handles_idempotency_and_conflicts(self):
        sha = "8d8c0f4" + "0" * 33
        other_sha = "1111111" + "0" * 33
        codex_user = {"id": 199175422, "type": "Bot"}
        round1 = {
            "schema": "cold-review-record-v1",
            "pull_request": 851,
            "round": 1,
            "mode": "comprehensive",
            "reviewed_revision": REVIEWED,
            "staged": False,
            "p0_p1_count": 2,
            "findings": [
                {"severity": "P0", "path": "scripts/a.py", "line": 1, "removed_line": False, "text": "p0"},
                {"severity": "P2", "path": "scripts/b.py", "line": 2, "removed_line": False, "text": "p2"},
                {"severity": "P1", "path": "scripts/c.py", "line": 3, "removed_line": False, "text": "p1"},
            ],
        }
        round1_comment = {
            "body": f"<!-- cold-review-record:v1 -->\nsummary\n\n```json\n{json.dumps(round1)}\n```\n",
            "author_association": "MEMBER",
            "html_url": "https://example.invalid/round/1",
        }

        # (a) fresh --finding 2 (not_valid)
        self.reset_calls()
        self.routes[comments_route(1)] = [round1_comment]
        res = self.run_raw("--disposition", "not_valid", "--pr", "851", "--round", "1", "--finding", "2")
        self.assertEqual(res.returncode, 0, res.stderr)
        posts = [call for call in self.calls() if "POST" in call["argv"]]
        self.assertEqual(len(posts), 1)
        body = json.loads(posts[0]["stdin"])["body"]
        self.assertTrue(body.startswith("<!-- cold-review-disposition:v1 -->\n"))
        payload = json.loads(body.split("```json\n", 1)[1].split("\n```", 1)[0])
        self.assertEqual(payload["finding_index"], 2)
        self.assertEqual(payload["disposition"], "not_valid")
        self.assertIsNone(payload["fix_commit"])
        self.assertIsNone(payload["reason"])

        # (b) untrusted and Codex disposition comments are ignored
        self.reset_calls()
        self.routes[comments_route(1)] = [
            round1_comment,
            self.disposition_comment(1, 2, "fixed", fix_commit=sha, association="NONE"),
            self.disposition_comment(1, 2, "fixed", fix_commit=sha, association="MEMBER", user=codex_user),
        ]
        res = self.run_raw("--disposition", "not_valid", "--pr", "851", "--round", "1", "--finding", "2")
        self.assertEqual(res.returncode, 0, res.stderr)
        posts = [call for call in self.calls() if "POST" in call["argv"]]
        self.assertEqual(len(posts), 1)

        # (c) identical trusted disposition is idempotent (no POST)
        self.reset_calls()
        self.routes[comments_route(1)] = [
            round1_comment,
            self.disposition_comment(1, 1, "fixed", fix_commit=sha, reason="patched"),
        ]
        res = self.run_raw(
            "--disposition", "fixed", "--pr", "851", "--round", "1",
            "--finding", "1", "--fix-commit", sha, "--reason", "patched",
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("already recorded", res.stdout)
        self.assertFalse(any("POST" in call["argv"] for call in self.calls()))

        # (d) conflicting disposition, fix_commit, or reason exits 2 with no POST
        conflicts = {
            "disposition": ["--disposition", "not_valid", "--pr", "851", "--round", "1", "--finding", "1", "--reason", "patched"],
            "fix_commit": ["--disposition", "fixed", "--pr", "851", "--round", "1", "--finding", "1", "--fix-commit", other_sha, "--reason", "patched"],
            "reason": ["--disposition", "fixed", "--pr", "851", "--round", "1", "--finding", "1", "--fix-commit", sha, "--reason", "other"],
        }
        for name, argv in conflicts.items():
            with self.subTest(conflict=name):
                self.reset_calls()
                res = self.run_raw(*argv)
                self.assertEqual(res.returncode, 2, (name, res.stderr))
                self.assertIn("record-cold-review: error:", res.stderr)
                self.assertFalse(any("POST" in call["argv"] for call in self.calls()))

        # (e) missing round 2 or out-of-range --finding 3 exits 2 with no POST
        for name, argv in (
            ("missing round 2", ["--disposition", "not_valid", "--pr", "851", "--round", "2", "--finding", "1"]),
            ("finding 3 out of range", ["--disposition", "not_valid", "--pr", "851", "--round", "1", "--finding", "3"]),
        ):
            with self.subTest(case=name):
                self.reset_calls()
                self.routes[comments_route(1)] = [round1_comment]
                res = self.run_raw(*argv)
                self.assertEqual(res.returncode, 2, (name, res.stderr))
                self.assertFalse(any("POST" in call["argv"] for call in self.calls()))

        # (f) pagination > --max-pages 1 exits 3
        self.reset_calls()
        self.routes[comments_route(1)] = [{"body": "x", "author_association": "MEMBER"}] * 100
        self.routes[comments_route(2)] = [round1_comment]
        res = self.run_raw(
            "--disposition", "not_valid", "--pr", "851", "--round", "1",
            "--finding", "1", "--max-pages", "1",
        )
        self.assertEqual(res.returncode, 3, res.stderr)
        self.assertIn("raise --max-pages", res.stderr)
        del self.routes[comments_route(2)]

        # (g) malformed existing trusted record or disposition exits 3 with zero POST calls
        bad_comments = [
            ("malformed disposition json", {"body": "<!-- cold-review-disposition:v1 -->\n```json\n{bad\n```", "author_association": "MEMBER"}),
            ("missing round p0_p1_count", {"body": f"<!-- cold-review-record:v1 -->\n```json\n{json.dumps({'schema': 'cold-review-record-v1', 'round': 1})}\n```", "author_association": "MEMBER"}),
        ]
        for field in ("round", "finding_index"):
            for bad_val in ("1", None, 1.0, True, 0, -1):
                r_val = bad_val if field == "round" else 1
                f_val = bad_val if field == "finding_index" else 1
                bad_comments.append((
                    f"disposition {field}={bad_val!r}",
                    self.disposition_comment(r_val, f_val, "not_valid"),
                ))
        for name, bad_comment in bad_comments:
            with self.subTest(case=name):
                self.reset_calls()
                self.routes[comments_route(1)] = [round1_comment, bad_comment] if "disposition" in name else [bad_comment]
                res = self.run_raw("--disposition", "not_valid", "--pr", "851", "--round", "1", "--finding", "1")
                self.assertEqual(res.returncode, 3, (name, res.stderr))
                self.assertIn("record-cold-review: error:", res.stderr)
                self.assertFalse(any("POST" in call["argv"] for call in self.calls()))


if __name__ == "__main__":
    unittest.main()
