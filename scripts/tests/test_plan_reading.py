"""Exercise scripts/plan-reading.py against small temporary git repositories.

Each test builds its own repository, commits fixture files and a plan, and runs
the script as a subprocess with `python3 -I`. The script runs the real
doc-section.py and pin-search.py beside it. The test map is in
items/827/plan-check-batched-reading.md (plan branch claude/827-plan).
"""

import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "plan-reading.py"
PLAN_PATH = "items/1/plan.md"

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


class PlanReadingTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.git("init", "--quiet")
        self.base = self.commit({
            "docs/a.md": "# Top\nintro\n## Alpha\nalpha text\n## Beta\nbeta text\n",
            "docs/other.md": "other\n",
            "scripts/b.py": "def f():\n    return 1\n",
            "tests/pin.txt": "docs/a.md\n",
        })
        # The plan file's 13 lines, as the test map gives them.
        self.lines = [
            "# Plan",
            "Cites docs/other.md and docs/a.md.",
            "",
            "## Reading list",
            "",
            "```reading-list",
            f"base {self.base}",
            "section docs/a.md heading Alpha",
            "section scripts/b.py symbol f",
            "section docs/a.md heading Gamma",
            "change docs/a.md",
            "bogus line",
            "```",
        ]
        self.plan = self.commit_plan(self.lines)

    def git(self, *args):
        return subprocess.run(
            ["git", *args], cwd=self.root, env={**os.environ, **GIT_ENV},
            check=True, capture_output=True, text=True,
        ).stdout.strip()

    def commit(self, files, deleted=()):
        for name, content in files.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content.encode("utf-8"))
        for name in deleted:
            (self.root / name).unlink()
        self.git("add", "--all")
        self.git("commit", "--quiet", "--allow-empty", "-m", "fixture")
        return self.git("rev-parse", "HEAD")

    def commit_plan(self, lines):
        return self.commit({PLAN_PATH: "".join(line + "\n" for line in lines)})

    def run_script(self, *args, plan_rev=None, path=PLAN_PATH):
        return subprocess.run(
            [sys.executable, "-I", str(SCRIPT), path, "--plan-rev", plan_rev or self.plan, *args],
            cwd=self.root, env={**os.environ, **GIT_ENV}, capture_output=True,
        )

    def output(self, *args, **kwargs):
        result = self.run_script(*args, **kwargs)
        self.assertEqual((result.returncode, result.stderr), (0, b""))
        return result.stdout.decode("utf-8").split("\n")[:-1]

    def part(self, rows, name):
        """The rows under "== name ==", up to the next "== " line."""
        start = rows.index(f"== {name} ==") + 1
        end = next((i for i in range(start, len(rows)) if rows[i].startswith("== ")), len(rows))
        return rows[start:end]

    def test_full_output(self):
        self.assertEqual(self.output(), [
            f"== plan-reading: items/1/plan.md at {self.plan}; files at {self.base} ==",
            "== changed since base ==",
            f"== docs/a.md lines 3-4 ({self.base}) ==",
            "3\t## Alpha",
            "4\talpha text",
            f"== scripts/b.py lines 1-2 ({self.base}) ==",
            "1\tdef f():",
            "2\t    return 1",
            "== pins ==",
            "docs/a.md\tpath\ttests/pin.txt:1\tdocs/a.md",
            "docs/a.md\tsummary\tpresent\t1 files\t1 hits",
            "== unlisted ==",
            "docs/other.md\tplan line 2",
            "== unresolved ==",
            "plan line 10\tsection docs/a.md heading Gamma\t"
            "doc-section: error: 0 headings match 'Gamma'; candidates:",
            "plan line 12\tbogus line\tmalformed entry",
            "== summary ==",
            "sections 2 of 3\tchanged since base 0\tchanged files 1\tunlisted 1\tunresolved 2",
        ])

    def test_duplicate_entry(self):
        lines = self.lines[:8] + [self.lines[7]] + self.lines[8:]
        rows = self.output(plan_rev=self.commit_plan(lines))
        self.assertIn("plan line 9\tsection docs/a.md heading Alpha\tduplicate entry", rows)
        self.assertEqual(rows.count("3\t## Alpha"), 1)

    # The next three tests pin choices the test map leaves open (issue 827 decision comment
    # 7611497156), so that a later change to the script cannot reverse them unnoticed.
    def test_malformed_entry_names_no_path(self):
        # "chapter" is not a selector, so the line is malformed although it holds a real path.
        lines = self.lines[:12] + ["section docs/other.md chapter Top"] + self.lines[12:]
        plan = self.commit_plan(lines)
        later = self.commit({"docs/other.md": "other, edited\n"})
        rows = self.output("--rev", later, plan_rev=plan)
        self.assertIn(
            "plan line 13\tsection docs/other.md chapter Top\tmalformed entry", rows
        )
        self.assertEqual(self.part(rows, "unlisted"), ["docs/other.md\tplan line 2"])
        self.assertEqual(self.part(rows, "changed since base"), [])

    def test_duplicate_section_entry_is_counted(self):
        lines = self.lines[:8] + [self.lines[7]] + self.lines[8:]
        rows = self.output(plan_rev=self.commit_plan(lines))
        self.assertEqual(
            rows[-1],
            "sections 2 of 4\tchanged since base 0\tchanged files 1\tunlisted 1\tunresolved 3",
        )

    def test_repeated_malformed_entry_stays_malformed(self):
        lines = self.lines[:12] + [self.lines[11]] + self.lines[12:]
        rows = self.output(plan_rev=self.commit_plan(lines))
        self.assertEqual(
            [row for row in self.part(rows, "unresolved") if "bogus line" in row],
            [
                "plan line 12\tbogus line\tmalformed entry",
                "plan line 13\tbogus line\tmalformed entry",
            ],
        )

    def test_unlisted_boundaries(self):
        lines = list(self.lines)
        lines[1] = "See xdocs/other.md, docs/other.mdx and docs/other.md."
        rows = self.output(plan_rev=self.commit_plan(lines))
        self.assertEqual(self.part(rows, "unlisted"), ["docs/other.md\tplan line 2"])

        lines[1] = "See xdocs/other.md and docs/other.mdx."
        rows = self.output(plan_rev=self.commit_plan(lines))
        self.assertEqual(self.part(rows, "unlisted"), [])

        lines = list(self.lines)
        lines[1] = "Cites docs/a.md."
        lines.insert(11, "change docs/other.md")
        rows = self.output(plan_rev=self.commit_plan(lines))
        self.assertEqual(self.part(rows, "unlisted"), [])

    def test_change_absent_file(self):
        lines = self.lines[:12] + ["change scripts/new.py"] + self.lines[12:]
        rows = self.output(plan_rev=self.commit_plan(lines))
        self.assertIn("scripts/new.py\tsummary\tabsent\t0 files\t0 hits", self.part(rows, "pins"))
        self.assertFalse([row for row in self.part(rows, "unresolved") if "scripts/new.py" in row])
        self.assertIn("\tchanged files 2\t", rows[-1])

    def test_rev_override(self):
        rows = self.output("--rev", self.plan)
        self.assertTrue(rows[0].endswith(f"files at {self.plan} =="))
        self.assertIn(f"== docs/a.md lines 3-4 ({self.plan}) ==", rows)
        self.assertIn(f"== scripts/b.py lines 1-2 ({self.plan}) ==", rows)
        self.assertEqual(rows[1], "== changed since base ==")
        self.assertTrue(rows[2].startswith("== "))

    def test_changed_since_base(self):
        lines = self.lines[:12] + ["change scripts/new.py"] + self.lines[12:]
        plan = self.commit_plan(lines)
        text = (self.root / "docs/a.md").read_text(encoding="utf-8")
        later = self.commit(
            {"docs/a.md": text + "## Gamma\ngamma text\n", "scripts/new.py": "x = 1\n"},
            deleted=["scripts/b.py"],
        )
        rows = self.output("--rev", later, plan_rev=plan)
        # The section rows follow directly, so the part ends at the first section header.
        self.assertEqual(self.part(rows, "changed since base"), [
            "docs/a.md\tmodified", "scripts/b.py\tdeleted", "scripts/new.py\tadded",
        ])
        self.assertIn("\tchanged since base 3\t", rows[-1])

    def test_errors(self):
        no_block = "no reading-list block in items/1/plan.md"
        two = "2 reading-list blocks in items/1/plan.md"
        no_base = 'the reading-list block must start with "base <40-hex SHA>"'
        block = self.lines[5:]
        plans = {
            "no block": (self.lines[:5], 1, no_block),
            "two blocks": (self.lines + block, 1, two),
            "base main": (self.lines[:6] + ["base main"] + self.lines[7:], 1, no_base),
            "unknown base": (self.lines[:6] + ["base " + "f" * 40] + self.lines[7:], 3, None),
            "unclosed fence": (self.lines[:-1], 1, no_block),
        }
        cases = {
            name: ({"plan_rev": self.commit_plan(lines)}, (), code, message)
            for name, (lines, code, message) in plans.items()
        }
        cases.update({
            "unknown plan-rev": ({"plan_rev": "0" * 40}, (), 2, None),
            "unknown rev": ({}, ("--rev", "nosuchref"), 2, None),
            "max-lines 0": ({}, ("--max-lines", "0"), 2, None),
            "max-lines 10001": ({}, ("--max-lines", "10001"), 2, None),
            "absent plan": ({"path": "items/1/missing.md"}, (), 3, None),
        })
        for name, (kwargs, args, code, message) in cases.items():
            with self.subTest(name):
                result = self.run_script(*args, **kwargs)
                self.assertEqual((result.returncode, result.stdout), (code, b""))
                errors = result.stderr.decode("utf-8").split("\n")[:-1]
                self.assertEqual(len(errors), 1, errors)
                if message is None:
                    self.assertTrue(errors[0].startswith("plan-reading: error: "), errors[0])
                else:
                    self.assertEqual(errors[0], f"plan-reading: error: {message}")
        for edge in ("1", "10000"):
            with self.subTest(max_lines=edge):
                self.output("--max-lines", edge)


if __name__ == "__main__":
    unittest.main()
