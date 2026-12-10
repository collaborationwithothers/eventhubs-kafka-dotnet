"""Exercise scripts/doc-section.py against small temporary git repositories.

Each test builds its own repository and runs the script as a subprocess with
`python3 -I`, so the tests depend on nothing in this repository except the
script itself. The test map is in items/827/plan-check-reading-tools.md (plan
branch claude/827-plan).
"""

import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "doc-section.py"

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

DOC = "intro\n# A\ntext\n```\n## not a heading\n```\n## B\nb1\n# C\nc1\n"
MODULE = "class K:\n    @staticmethod\n    def f():\n        return 1\nLIMIT = 1\ndef g():\n    pass\n"


class Repo(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.git("init", "--quiet")

    def git(self, *args):
        return subprocess.run(
            ["git", *args], cwd=self.root, env={**os.environ, **GIT_ENV},
            check=True, capture_output=True, text=True,
        ).stdout.strip()

    def write(self, name, content):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content if isinstance(content, bytes) else content.encode("utf-8"))

    def run_script(self, *args, cwd=None):
        return subprocess.run(
            [sys.executable, "-I", str(SCRIPT), *args], cwd=cwd or self.root,
            env={**os.environ, **GIT_ENV}, capture_output=True,
        )

    def output(self, *args, **kwargs):
        result = self.run_script(*args, **kwargs)
        self.assertEqual((result.returncode, result.stderr), (0, b""))
        return result.stdout.decode("utf-8")

    def failure(self, code, *args):
        result = self.run_script(*args)
        self.assertEqual(result.returncode, code, result.stderr)
        self.assertEqual(result.stdout, b"")
        error = result.stderr.decode("utf-8")
        self.assertTrue(error.startswith("doc-section: error: "), error)
        return error


class SectionTests(Repo):
    # B-R1, B-R2: a section ends before the next heading of its level or higher; fenced "#" lines are not headings.
    def test_markdown_sections(self):
        self.write("doc.md", DOC)
        self.assertEqual(
            self.output("doc.md", "--heading", "B"),
            "== doc.md lines 7-8 (worktree) ==\n7\t## B\n8\tb1\n",
        )
        self.assertEqual(self.output("doc.md", "--heading", "A").splitlines()[0], "== doc.md lines 2-8 (worktree) ==")
        self.assertEqual(self.output("doc.md", "--line", "1"), "== doc.md lines 1-1 (worktree) ==\n1\tintro\n")
        self.assertEqual(self.output("doc.md", "--line", "5").splitlines()[0], "== doc.md lines 2-8 (worktree) ==")
        self.assertEqual(self.output("doc.md", "--list"), "2-8\t# A\n7-8\t## B\n9-10\t# C\n")
        self.failure(1, "doc.md", "--heading", "not a heading")

    # B-E5: tabs, trailing spaces, carriage returns and form feeds reach the reader unchanged.
    def test_text_is_verbatim(self):
        self.write("raw.txt", "\ta  \r\nb\x0cc\nlast")
        self.assertEqual(
            self.output("raw.txt", "--lines", "1-3").encode("utf-8"),
            b"== raw.txt lines 1-3 (worktree) ==\n1\t\ta  \r\n2\tb\x0cc\n3\tlast\n",
        )

    # B-R1: a decorated method starts at its decorator, and --line picks the innermost owner.
    def test_python_symbols(self):
        self.write("m.py", MODULE)
        self.assertEqual(
            self.output("m.py", "--symbol", "K.f"),
            "== m.py lines 2-4 (worktree) ==\n2\t    @staticmethod\n3\t    def f():\n4\t        return 1\n",
        )
        self.assertEqual(self.output("m.py", "--line", "7").splitlines()[0], "== m.py lines 6-7 (worktree) ==")
        self.assertEqual(self.output("m.py", "--list"), "1-4\tK\n2-4\tK.f\n6-7\tg\n")

    # B-R1: --rev reads the commit, not the edited working tree, and names the commit.
    def test_rev_source(self):
        self.write("doc.md", DOC)
        self.git("add", ".")
        self.git("commit", "--quiet", "-m", "fixture")
        sha = self.git("rev-parse", "HEAD")
        self.write("doc.md", "## B\nchanged\n")
        self.assertEqual(
            self.output("doc.md", "--rev", "HEAD", "--heading", "B"),
            f"== doc.md lines 7-8 ({sha}) ==\n7\t## B\n8\tb1\n",
        )

    # B-E1: FILE is repository-relative, so the directory the reader stands in does not matter.
    def test_run_from_subdirectory(self):
        self.write("doc.md", DOC)
        (self.root / "sub").mkdir()
        self.assertEqual(
            self.output("doc.md", "--heading", "B", cwd=self.root / "sub"),
            "== doc.md lines 7-8 (worktree) ==\n7\t## B\n8\tb1\n",
        )


class PythonLineTests(Repo):
    # B-E3: ast ends a line at a lone "\r", so the numbering must too.
    def test_lone_carriage_return(self):
        self.write("cr.py", "def a():\n    pass\rdef b():\n    pass\r\n")
        self.assertEqual(
            self.run_script("cr.py", "--symbol", "b").stdout,
            b"== cr.py lines 3-4 (worktree) ==\n3\tdef b():\n4\t    pass\r\n",
        )

    # B-E3: the range starts at the "@", even when the decorator's expression begins on a later line.
    def test_parenthesized_decorator(self):
        self.write("p.py", "class K:\n    @(\n        # why\n        staticmethod\n    )\n    def f():\n        pass\n")
        self.assertEqual(self.output("p.py", "--list"), "1-7\tK\n2-7\tK.f\n")
        self.assertEqual(self.output("p.py", "--line", "2").splitlines()[0], "== p.py lines 2-7 (worktree) ==")

    # B-E3: a valid file whose syntax tree is deeper than the recursion limit is still listed.
    def test_deeply_nested_file(self):
        self.write("deep.py", "def f():\n    return " + "+".join(["1"] * 2000) + "\n")
        self.assertEqual(self.output("deep.py", "--list"), "1-2\tf\n")


class FailureTests(Repo):
    # B-R3: nothing is printed unless exactly one section answers.
    def test_no_match_and_ambiguous(self):
        self.write("doc.md", "## B\nx\n## B\ny\n")
        self.write("m.py", MODULE)
        self.failure(1, "doc.md", "--heading", "Z")
        error = self.failure(1, "doc.md", "--heading", "B")
        self.assertIn("line 1: ## B", error)
        self.assertIn("line 3: ## B", error)
        self.failure(1, "doc.md", "--line", "5")
        self.assertIn("2-4\tK.f", self.failure(1, "m.py", "--line", "5"))
        self.assertIn("2-4\tK.f", self.failure(1, "m.py", "--symbol", "f"))

    # B-R4: a mistyped call and an unreadable file are told apart by exit code.
    def test_usage_and_read_errors(self):
        self.write("doc.md", DOC)
        self.write("m.py", MODULE)
        self.write("raw.txt", "a\n")
        self.write("bad.md", b"\xff")
        self.write("broken.py", "def f(:\n")
        self.write("folder.md/inner", "a\n")
        self.git("add", ".")
        self.git("commit", "--quiet", "-m", "fixture")
        usage = [
            ["doc.md"],
            ["doc.md", "--list", "--line", "1"],
            ["m.py", "--heading", "A"],
            ["doc.md", "--symbol", "g"],
            ["doc.md", "--lines", "0-1"],
            ["doc.md", "--lines", "3-2"],
            ["doc.md", "--lines", "1-11"],
            ["doc.md", "--rev", "nosuch", "--list"],
            ["doc.md", "--lines", "1"],
            ["doc.md", "--line", "0"],
            ["raw.txt", "--list"],
            ["./doc.md", "--list"],
            ["../doc.md", "--list"],
            [str(self.root / "doc.md"), "--list"],
        ]
        for args in usage:
            with self.subTest(args=args):
                self.failure(2, *args)
        unreadable = [
            ["missing.md", "--list"],
            ["bad.md", "--list"],
            ["missing.md", "--rev", "HEAD", "--list"],
            ["folder.md", "--rev", "HEAD", "--list"],
            ["broken.py", "--list"],
        ]
        for args in unreadable:
            with self.subTest(args=args):
                self.failure(3, *args)


if __name__ == "__main__":
    unittest.main()
