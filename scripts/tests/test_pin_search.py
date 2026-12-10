"""Exercise scripts/pin-search.py against small temporary git repositories.

Each test builds its own repository, commits fixture files and runs the script
as a subprocess with `python3 -I`, so the tests depend on nothing in this
repository except the script itself. The test map is in
items/827/plan-check-reading-tools.md (plan branch claude/827-plan).
"""

import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "pin-search.py"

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

# The SHA-256 of b"x\n", uppercased, pinned as a literal (computed with hashlib).
SHA256_UPPER = "73CB3858A687A8494CA3323053016282F3DAD39D42CF62CA4E79DDA2AAC7D9AC"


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

    def commit(self, files):
        for name, content in files.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content if isinstance(content, bytes) else content.encode("utf-8"))
        self.git("add", ".")
        self.git("commit", "--quiet", "-m", "fixture")

    def run_script(self, *args, cwd=None):
        return subprocess.run(
            [sys.executable, "-I", str(SCRIPT), *args], cwd=cwd or self.root,
            env={**os.environ, **GIT_ENV}, capture_output=True,
        )

    def output(self, *args, **kwargs):
        result = self.run_script(*args, **kwargs)
        self.assertEqual((result.returncode, result.stderr), (0, b""))
        return result.stdout.decode("utf-8").split("\n")[:-1]


class PinTests(Repo):
    # B-R5: each way of pinning a file is found once, a longer name is not, and the file itself is left out.
    def test_pin_kinds(self):
        self.assertEqual(hashlib.sha256(b"x\n").hexdigest().upper(), SHA256_UPPER)
        self.commit({"ci/w.yml": "x\n"})
        blob = self.git("rev-parse", "HEAD:ci/w.yml")
        self.commit({
            "t/a.py": "ci/w.yml\n",
            "t/b.py": '"w.yml"\n',
            "t/c.py": "mw.yml\n",
            "t/d.py": SHA256_UPPER + "\n",
            "t/e.py": blob + "\n",
            "t/binary": b"\0ci/w.yml\n",
        })
        self.assertEqual(self.output("ci/w.yml"), [
            "ci/w.yml\tpath\tt/a.py:1\tci/w.yml",
            'ci/w.yml\tbasename\tt/b.py:1\t"w.yml"',
            "ci/w.yml\tsha256\tt/d.py:1\t" + SHA256_UPPER,
            "ci/w.yml\tgit-blob\tt/e.py:1\t" + blob,
            "ci/w.yml\tsummary\tpresent\t4 files\t4 hits",
        ])

    # B-E7: a file that pins itself is never listed, and a lone name beside a longer one still counts.
    def test_self_reference_and_name_boundaries(self):
        self.commit({"w.sh": "w.sh\n", "a": "mw.sh w.sh\n", "b": "w.sh.bak\n"})
        self.assertEqual(self.output("w.sh"), [
            "w.sh\tpath\ta:1\tmw.sh w.sh",
            "w.sh\tpath\tb:1\tw.sh.bak",
            "w.sh\tsummary\tpresent\t2 files\t2 hits",
        ])

    # B-E7: a file the plan will create has no hashes yet, but its path can already be pinned.
    def test_absent_path(self):
        self.commit({"t/f.py": "new/file.py\n"})
        self.assertEqual(self.output("new/file.py"), [
            "new/file.py\tpath\tt/f.py:1\tnew/file.py",
            "new/file.py\tsummary\tabsent\t1 files\t1 hits",
        ])

    # B-R6: a cut list says how many it hid, and the summary still counts them.
    def test_truncation(self):
        self.commit({"a": "ci/w.yml\n", "b": "ci/w.yml\n", "c": "ci/w.yml\n"})
        self.assertEqual(self.output("ci/w.yml", "--max-lines", "2"), [
            "ci/w.yml\tpath\ta:1\tci/w.yml",
            "ci/w.yml\tpath\tb:1\tci/w.yml",
            "ci/w.yml\tpath\ttruncated\t1",
            "ci/w.yml\tsummary\tabsent\t3 files\t3 hits",
        ])

    # B-E6: --rev searches that commit, and paths follow argument order from any directory.
    def test_rev_argument_order_and_subdirectory(self):
        self.commit({"a": "one two\n"})
        first = self.git("rev-parse", "HEAD")
        self.commit({"b": "one\n"})
        (self.root / "sub").mkdir()
        self.assertEqual(self.output("two", "one", "--rev", first, cwd=self.root / "sub"), [
            "two\tpath\ta:1\tone two",
            "two\tsummary\tabsent\t1 files\t1 hits",
            "one\tpath\ta:1\tone two",
            "one\tsummary\tabsent\t1 files\t1 hits",
        ])

    # B-R5: no pins is an answer, not a failure.
    def test_no_hits(self):
        self.commit({"a": "nothing\n"})
        self.assertEqual(self.output("zzz"), ["zzz\tsummary\tabsent\t0 files\t0 hits"])

    # B-R7: a mistyped call prints nothing, so it cannot be read as "no pins".
    def test_pin_usage_errors(self):
        self.commit({"d/a": "x\n"})
        calls = [
            ["a", "--max-lines", "0"],
            ["a", "--max-lines", "10001"],
            ["a", "--rev", "nosuch"],
            [],
            ["./d/a"],
            ["/d/a"],
            ["../a"],
            ["d/"],
            ["d"],
        ]
        for args in calls:
            with self.subTest(args=args):
                result = self.run_script(*args)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertEqual(result.stdout, b"")
                self.assertTrue(result.stderr.startswith(b"pin-search: error: "), result.stderr)

    # B-R7: a file git cannot read is a failure, though git itself still exits 0 or 1.
    def test_git_failure(self):
        self.commit({"a": "x\n"})
        self.commit({"b": "y\n"})
        blob = self.git("rev-parse", "HEAD:b")
        (self.root / ".git" / "objects" / blob[:2] / blob[2:]).unlink()
        result = self.run_script("a")
        self.assertEqual(result.returncode, 3, result.stderr)
        self.assertEqual(result.stdout, b"")
        self.assertTrue(result.stderr.startswith(b"pin-search: error: "), result.stderr)


if __name__ == "__main__":
    unittest.main()
