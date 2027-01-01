"""Exercise scripts/plan-preflight.py against temporary git repositories.

Each test builds a small repository with docs/adr/review-map.md, ADR files,
tracked files, and a committed contract-grade plan, then runs
scripts/plan-preflight.py with `python3 -I` and a deterministic stub
--docs-runner so the suite runs offline without node_modules.
"""

import hashlib
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "plan-preflight.py"
PLAN_PATH = "items/1/plan-ok.md"
MAP_PATH = "docs/adr/review-map.md"

GIT_ENV = {
    "GIT_AUTHOR_NAME": "Fixture",
    "GIT_AUTHOR_EMAIL": "fixture@example.invalid",
    "GIT_COMMITTER_NAME": "Fixture",
    "GIT_COMMITTER_EMAIL": "fixture@example.invalid",
    "GIT_AUTHOR_DATE": "2026-01-01T00:00:00Z",
    "GIT_COMMITTER_DATE": "2026-01-01T00:00:00Z",
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_CONFIG_NOSYSTEM": "1",
}

ADR_001 = "# ADR-001\nFirst decision.\n"
ADR_002 = "# ADR-002\nSecond decision.\n"


def blob_id(text):
    data = text.encode("utf-8")
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def make_review_map():
    return "\n".join([
        "# Map",
        "## Records",
        "| Record | Links checked at version | Scope words | Sentence that a change could contradict |",
        "|---|---|---|---|",
        f"| 001 | `{blob_id(ADR_001)}` |  | First decision. |",
        f"| 002 | `{blob_id(ADR_002)}` |  | Second decision. |",
        "## Paths",
        "| Path | Records | Why |",
        "|---|---|---|",
        "| `src/` | 001 | Code |",
        "| `docs/` | 002 | Docs |",
    ]) + "\n"


def valid_plan_sections(base_sha, *, numbered=False, reading_list_lines=None, answers=None, adr_text="Checked ADR-001."):
    if reading_list_lines is None:
        reading_list_lines = [
            f"base {base_sha}",
            "change src/a.cs",
            "section src/a.cs lines 1-1",
        ]
    if answers is None:
        answers = [
            "- **(a)** Fixed count.",
            "- **(b)** Matches outcome.",
            "- **(c)** No external dependency.",
            "- **(d)** Checked route.",
            "- **(e)** Independent constant.",
            "- **(f)** none.",
        ]
    sections = [
        ("Goal and authority", "Goal text referencing `src/a.cs`."),
        ("Scope", "Changes `src/a.cs`."),
        ("External contracts", "Contract text."),
        ("Requirements", "WHEN x THEN y."),
        ("Invariants and safety rules", adr_text),
        ("Test map", "Test row."),
        ("Deployment assumptions", "None."),
        ("Acceptance commands", "Run unit tests."),
        ("Plan-check questions", "\n".join(answers)),
        ("Sources", "Issue #1."),
        ("Reading list", "```reading-list\n" + "\n".join(reading_list_lines) + "\n```"),
        ("Open questions for Hari", "None"),
        ("Stop rule", "Stop on contract change."),
    ]
    chunks = ["# Sample plan\n"]
    for idx, (heading, body) in enumerate(sections, 1):
        prefix = f"{idx}. " if numbered else ""
        chunks.append(f"## {prefix}{heading}\n\n{body}\n")
    return "\n".join(chunks)


class PlanPreflightTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.tmp = Path(temporary.name)
        self.root = self.tmp / "repo"
        self.root.mkdir()
        self.git("init", "--quiet")
        self.base = self.commit({
            MAP_PATH: make_review_map(),
            "docs/adr/ADR-001.md": ADR_001,
            "docs/adr/ADR-002.md": ADR_002,
            "src/a.cs": "class A {}\n",
            "docs/other.md": "# Other\n\nSome text.\n",
            "docs/sentinel.md": "# Sentinel\n\n== unlisted ==\n== unresolved ==\n== summary ==\n",
        })
        self.runner_ok = self.make_runner("runner_ok.sh", "#!/bin/sh\nexit 0\n")

    def git(self, *args):
        return subprocess.run(
            ["git", *args],
            cwd=self.root,
            env={**os.environ, **GIT_ENV},
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()

    def commit(self, files):
        for name, content in files.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            data = content if isinstance(content, bytes) else content.encode("utf-8")
            path.write_bytes(data)
        self.git("add", "--all")
        self.git("commit", "--quiet", "--allow-empty", "-m", "fixture")
        return self.git("rev-parse", "HEAD")

    def commit_plan(self, content, path=PLAN_PATH):
        self.git("reset", "--quiet", "--hard", self.base)
        return self.commit({path: content})

    def make_runner(self, name, body):
        path = self.tmp / name
        path.write_text(body, encoding="utf-8")
        path.chmod(path.stat().st_mode | stat.S_IXUSR)
        return str(path)

    def run_preflight(self, *args, plan_rev, path=PLAN_PATH, runner=None):
        cmd = [sys.executable, "-I", str(SCRIPT), path, "--plan-rev", plan_rev, *args]
        if runner is not False:
            cmd += ["--docs-runner", runner or self.runner_ok]
        return subprocess.run(
            cmd,
            cwd=self.root,
            env={**os.environ, **GIT_ENV},
            capture_output=True,
            text=True,
        )

    def test_valid_plan_passes(self):
        for numbered in (False, True):
            with self.subTest(numbered=numbered):
                plan_sha = self.commit_plan(valid_plan_sections(self.base, numbered=numbered))
                res = self.run_preflight(plan_rev=plan_sha)
                self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
                self.assertEqual(res.stderr, "")
                self.assertEqual(
                    res.stdout,
                    f"plan-preflight: PASS plan={PLAN_PATH} rev={plan_sha} base={self.base} "
                    "changes=1 adrs=1 sections=13/13 answers=6/6 docs=ok\n",
                )

    def test_reading_list_invalid_unlisted_and_unresolved(self):
        # (a) Missing reading-list block plus missing Stop rule confirms checks 6-8 still run.
        missing_rl = valid_plan_sections(self.base).split("## Reading list")[0]
        sha_a = self.commit_plan(missing_rl)
        res_a = self.run_preflight(plan_rev=sha_a)
        self.assertEqual(res_a.returncode, 1, res_a.stdout + res_a.stderr)
        self.assertIn("plan-preflight: FAIL reading-list-invalid:", res_a.stdout)
        self.assertIn("plan-preflight: FAIL missing-section: ## Stop rule", res_a.stdout)
        self.assertIn("plan-preflight: rule reading-list-invalid:", res_a.stdout)
        self.assertIn("plan-preflight: fix reading-list-invalid:", res_a.stdout)
        self.assertTrue(res_a.stdout.endswith("plan-preflight: FAIL findings=4\n"), res_a.stdout)

        # (b) Prose citing tracked docs/other.md absent from reading-list.
        unlisted_plan = valid_plan_sections(self.base).replace(
            "Goal text referencing `src/a.cs`.",
            "Goal text referencing `src/a.cs` and `docs/other.md`.",
        )
        sha_b = self.commit_plan(unlisted_plan)
        res_b = self.run_preflight(plan_rev=sha_b)
        self.assertEqual(res_b.returncode, 1, res_b.stdout + res_b.stderr)
        self.assertIn("plan-preflight: FAIL reading-list-unlisted: docs/other.md", res_b.stdout)
        self.assertIn("plan-preflight: rule reading-list-unlisted:", res_b.stdout)
        self.assertIn("plan-preflight: fix reading-list-unlisted:", res_b.stdout)
        self.assertTrue(res_b.stdout.endswith("plan-preflight: FAIL findings=1\n"), res_b.stdout)

        # (c) Unresolved heading, duplicate entry, and malformed line.
        unresolved_plan = valid_plan_sections(
            self.base,
            reading_list_lines=[
                f"base {self.base}",
                "change src/a.cs",
                "change src/a.cs",
                "section docs/other.md heading Nonexistent",
                "bogus entry",
            ],
        )
        sha_c = self.commit_plan(unresolved_plan)
        res_c = self.run_preflight(plan_rev=sha_c)
        self.assertEqual(res_c.returncode, 1, res_c.stdout + res_c.stderr)
        self.assertGreaterEqual(res_c.stdout.count("plan-preflight: FAIL reading-list-unresolved:"), 3, res_c.stdout)
        self.assertIn("duplicate entry", res_c.stdout)
        self.assertIn("malformed entry", res_c.stdout)
        self.assertIn("plan-preflight: rule reading-list-unresolved:", res_c.stdout)

        # (d) Valid plan citing a file whose content includes literal "== unlisted ==".
        sentinel_plan = valid_plan_sections(
            self.base,
            reading_list_lines=[
                f"base {self.base}",
                "change src/a.cs",
                "section docs/sentinel.md lines 1-5",
            ],
        )
        sha_d = self.commit_plan(sentinel_plan)
        res_d = self.run_preflight(plan_rev=sha_d)
        self.assertEqual(res_d.returncode, 0, res_d.stdout + res_d.stderr)

    def test_applicable_adrs_missing_zero_changes_and_error(self):
        # (a) Applicable ADR-001 omitted outside reading-list (even if mentioned inside reading-list).
        missing_adr_plan = valid_plan_sections(
            self.base,
            reading_list_lines=[
                f"base {self.base}",
                "change src/a.cs",
                "section docs/adr/ADR-001.md lines 1-2",
            ],
            adr_text="No decision record cited here.",
        )
        sha_a = self.commit_plan(missing_adr_plan)
        res_a = self.run_preflight(plan_rev=sha_a)
        self.assertEqual(res_a.returncode, 1, res_a.stdout + res_a.stderr)
        self.assertIn("plan-preflight: FAIL adr-missing: docs/adr/ADR-001.md", res_a.stdout)
        self.assertIn("plan-preflight: rule adr-missing:", res_a.stdout)

        # (b) Invalid change ../escape.py in reading-list -> exit 1 reading-list-unresolved, NOT exit 2 adr-check-failed.
        escape_plan = valid_plan_sections(
            self.base,
            reading_list_lines=[
                f"base {self.base}",
                "change ../escape.py",
                "section src/a.cs lines 1-1",
            ],
            adr_text="No changes yet.",
        )
        sha_b = self.commit_plan(escape_plan)
        res_b = self.run_preflight(plan_rev=sha_b)
        self.assertEqual(res_b.returncode, 1, res_b.stdout + res_b.stderr)
        self.assertIn("plan-preflight: FAIL reading-list-unresolved:", res_b.stdout)
        self.assertNotIn("adr-check-failed", res_b.stdout + res_b.stderr)

        # (c) Zero valid change entries -> exit 0 with changes=0 adrs=0.
        zero_changes_plan = valid_plan_sections(
            self.base,
            reading_list_lines=[
                f"base {self.base}",
                "section src/a.cs lines 1-1",
            ],
            adr_text="No changes needed.",
        )
        sha_c = self.commit_plan(zero_changes_plan)
        res_c = self.run_preflight(plan_rev=sha_c)
        self.assertEqual(res_c.returncode, 0, res_c.stdout + res_c.stderr)
        self.assertIn("changes=0 adrs=0", res_c.stdout)

        # (d) Broken docs/adr/review-map.md -> adr-reading.py exit 3 -> plan-preflight exit 2 adr-check-failed.
        self.git("reset", "--quiet", "--hard", self.base)
        broken_main = self.commit({MAP_PATH: "# Broken map\n"})
        sha_d = self.commit({PLAN_PATH: valid_plan_sections(broken_main)})
        res_d = self.run_preflight("--rev", broken_main, plan_rev=sha_d)
        self.assertEqual(res_d.returncode, 2, res_d.stdout + res_d.stderr)
        self.assertIn("adr-check-failed", res_d.stderr)

    def test_sections_and_plan_check_answers_boundaries(self):
        # (a) Missing Stop rule even when ## Stop rule appears inside a fenced code block.
        fenced_stop = valid_plan_sections(self.base).replace(
            "## Stop rule\n\nStop on contract change.\n",
            "```markdown\n## Stop rule\n\nInside fence.\n```\n",
        )
        sha_a = self.commit_plan(fenced_stop)
        res_a = self.run_preflight(plan_rev=sha_a)
        self.assertEqual(res_a.returncode, 1, res_a.stdout + res_a.stderr)
        self.assertIn("plan-preflight: FAIL missing-section: ## Stop rule", res_a.stdout)

        # (b) Duplicate ## Scope.
        dup_scope = valid_plan_sections(self.base) + "\n## Scope\n\nSecond scope.\n"
        sha_b = self.commit_plan(dup_scope)
        res_b = self.run_preflight(plan_rev=sha_b)
        self.assertEqual(res_b.returncode, 1, res_b.stdout + res_b.stderr)
        self.assertIn("plan-preflight: FAIL duplicate-section: ## Scope", res_b.stdout)

        # (c) Empty ## Sources.
        empty_sources = valid_plan_sections(self.base).replace("## Sources\n\nIssue #1.\n", "## Sources\n\n   \n")
        sha_c = self.commit_plan(empty_sources)
        res_c = self.run_preflight(plan_rev=sha_c)
        self.assertEqual(res_c.returncode, 1, res_c.stdout + res_c.stderr)
        self.assertIn("plan-preflight: FAIL empty-section: ## Sources", res_c.stdout)

        # (d) Missing (d), duplicate (a), and empty (f) inside Plan-check questions.
        bad_answers = valid_plan_sections(
            self.base,
            answers=[
                "- **(a)** First.",
                "- **(a)** Duplicate.",
                "- **(b)** Second.",
                "- **(c)** Third.",
                "- **(e)** Fifth.",
                "- **(f)**",
            ],
        )
        sha_d = self.commit_plan(bad_answers)
        res_d = self.run_preflight(plan_rev=sha_d)
        self.assertEqual(res_d.returncode, 1, res_d.stdout + res_d.stderr)
        self.assertIn("plan-preflight: FAIL duplicate-check-answer: (a)", res_d.stdout)
        self.assertIn("plan-preflight: FAIL missing-check-answer: (d)", res_d.stdout)
        self.assertIn("plan-preflight: FAIL empty-check-answer: (f)", res_d.stdout)

        # (e) Multi-line answer under (b) with blank text on opener line.
        multiline_answers = valid_plan_sections(
            self.base,
            answers=[
                "- **(a)** Fixed count.",
                "- **(b)**",
                "  Multi-line continuation text.",
                "- **(c)** No external dependency.",
                "### (d) Checked route.",
                "(e) Independent constant.",
                "* (f): none.",
            ],
        )
        sha_e = self.commit_plan(multiline_answers)
        res_e = self.run_preflight(plan_rev=sha_e)
        self.assertEqual(res_e.returncode, 0, res_e.stdout + res_e.stderr)

    def test_docs_check_fail_unavailable_and_usage_errors(self):
        valid_sha = self.commit_plan(valid_plan_sections(self.base))

        # (a) Stub runner exiting 1 with finding text.
        runner_fail = self.make_runner(
            "runner_fail.sh",
            "#!/bin/sh\necho 'items/1/plan-ok.md:3:1 warning Use ASCII punctuation in prose (punctuation)'\nexit 1\n",
        )
        res_a = self.run_preflight(plan_rev=valid_sha, runner=runner_fail)
        self.assertEqual(res_a.returncode, 1, res_a.stdout + res_a.stderr)
        self.assertIn("plan-preflight: FAIL docs-check-failed:", res_a.stdout)
        self.assertIn("Use ASCII punctuation in prose", res_a.stdout)
        self.assertTrue(res_a.stdout.endswith("plan-preflight: FAIL findings=1\n"), res_a.stdout)

        # (b) Stub runner exiting 2 combined with a missing section -> exit 2 wins over exit 1.
        missing_stop_sha = self.commit_plan(
            valid_plan_sections(self.base).replace("## Stop rule\n\nStop on contract change.\n", "")
        )
        runner_unavail = self.make_runner(
            "runner_unavail.sh",
            "#!/bin/sh\necho 'Error [ERR_MODULE_NOT_FOUND]: Cannot find package remark' >&2\nexit 2\n",
        )
        res_b = self.run_preflight(plan_rev=missing_stop_sha, runner=runner_unavail)
        self.assertEqual(res_b.returncode, 2, res_b.stdout + res_b.stderr)
        self.assertIn("docs-check-unavailable", res_b.stderr)
        self.assertIn("plan-preflight: FAIL missing-section: ## Stop rule", res_b.stdout)
        self.assertNotIn("plan-preflight: FAIL findings=", res_b.stdout)

        # Also check Node-style exit 1 with ERR_MODULE_NOT_FOUND on stderr and empty stdout -> exit 2.
        runner_node_missing = self.make_runner(
            "runner_node_missing.sh",
            "#!/bin/sh\necho \"Error [ERR_MODULE_NOT_FOUND]: Cannot find package 'remark'\" >&2\nexit 1\n",
        )
        res_node = self.run_preflight(plan_rev=valid_sha, runner=runner_node_missing)
        self.assertEqual(res_node.returncode, 2, res_node.stdout + res_node.stderr)
        self.assertIn("docs-check-unavailable", res_node.stderr)

        # (c) Nonexistent --docs-runner path -> exit 2 docs-check-unavailable.
        res_c = self.run_preflight(plan_rev=valid_sha, runner=str(self.tmp / "does-not-exist"))
        self.assertEqual(res_c.returncode, 2, res_c.stdout + res_c.stderr)
        self.assertIn("docs-check-unavailable", res_c.stderr)

        # (d) Unknown --plan-rev, unknown --rev, missing blob, non-UTF-8 blob -> exit 2 with plan-preflight: error:.
        bad_utf8_sha = self.commit_plan(b"\xff\xfe\x80", path="items/1/bad.md")
        for extra, rev, path in (
            ((), "no-such-commit", PLAN_PATH),
            (("--rev", "no-such-commit"), valid_sha, PLAN_PATH),
            ((), valid_sha, "items/1/missing.md"),
            ((), bad_utf8_sha, "items/1/bad.md"),
        ):
            with self.subTest(extra=extra, rev=rev, path=path):
                res = self.run_preflight(*extra, plan_rev=rev, path=path)
                self.assertEqual(res.returncode, 2, res.stdout + res.stderr)
                self.assertTrue(res.stderr.startswith("plan-preflight: error: "), res.stderr)

    def test_rev_override_reads_newer_files_and_adrs(self):
        # Create a moved-main commit beyond self.base that adds docs/newer.md and adds ADR-002 to src/.
        self.git("reset", "--quiet", "--hard", self.base)
        moved_map = make_review_map().replace("| `src/` | 001 | Code |", "| `src/` | 001 002 | Code |")
        moved_main = self.commit({
            MAP_PATH: moved_map,
            "docs/newer.md": "# Newer\n\nAdded after plan base.\n",
        })
        # Plan still records base self.base, mentions docs/newer.md without listing it, and cites only ADR-001.
        stale_plan = valid_plan_sections(self.base).replace(
            "Goal text referencing `src/a.cs`.",
            "Goal text referencing `src/a.cs` and `docs/newer.md`.",
        )
        stale_sha = self.commit_plan(stale_plan)
        res_fail = self.run_preflight("--rev", moved_main, plan_rev=stale_sha)
        self.assertEqual(res_fail.returncode, 1, res_fail.stdout + res_fail.stderr)
        self.assertIn("plan-preflight: FAIL reading-list-unlisted: docs/newer.md", res_fail.stdout)
        self.assertIn("plan-preflight: FAIL adr-missing: docs/adr/ADR-002.md", res_fail.stdout)
        self.assertTrue(res_fail.stdout.endswith("plan-preflight: FAIL findings=2\n"), res_fail.stdout)

        # Updating the plan to list docs/newer.md and cite ADR-002 passes with base=<moved_main>.
        updated_plan = valid_plan_sections(
            self.base,
            reading_list_lines=[
                f"base {self.base}",
                "change src/a.cs",
                "section src/a.cs lines 1-1",
                "section docs/newer.md lines 1-3",
            ],
            adr_text="Checked ADR-001 and ADR-002.",
        ).replace(
            "Goal text referencing `src/a.cs`.",
            "Goal text referencing `src/a.cs` and `docs/newer.md`.",
        )
        updated_sha = self.commit_plan(updated_plan)
        res_ok = self.run_preflight("--rev", moved_main, plan_rev=updated_sha)
        self.assertEqual(res_ok.returncode, 0, res_ok.stdout + res_ok.stderr)
        self.assertEqual(
            res_ok.stdout,
            f"plan-preflight: PASS plan={PLAN_PATH} rev={updated_sha} base={moved_main} "
            "changes=1 adrs=2 sections=13/13 answers=6/6 docs=ok\n",
        )


if __name__ == "__main__":
    unittest.main()
