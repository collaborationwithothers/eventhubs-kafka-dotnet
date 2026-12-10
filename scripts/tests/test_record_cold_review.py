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
            ("--comparison", "xyz"), ("--mode", "quick"),
        ]
        for flag, value in cases:
            with self.subTest(flag=flag, value=value):
                result = self.run_script(CLEAN_REPORT, flag, value, "--dry-run")
                self.assertEqual(result.returncode, 2)
                self.assertIn("record-cold-review: error:", result.stderr)


if __name__ == "__main__":
    unittest.main()
