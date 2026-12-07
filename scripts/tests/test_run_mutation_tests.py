"""Contract tests for the parallel mutation test runner."""

import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import textwrap
import unittest


ROOT = Path(__file__).resolve().parents[2]
RUNNER = ROOT / "scripts" / "run-mutation-tests.py"
WORKFLOW = ROOT / ".github" / "workflows" / "dotnet-verification.yml"


def command(*args, cwd=None, env=None):
    return subprocess.run(list(args), cwd=cwd, env=env, text=True,
                          capture_output=True, check=False)


def write(path, source):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(textwrap.dedent(source))


def git(root, *args):
    result = command("git", *args, cwd=root)
    if result.returncode:
        raise AssertionError(result.stderr)
    return result.stdout.strip()


def repository(root):
    git(root, "init", "-q")
    git(root, "config", "user.email", "test@example.invalid")
    git(root, "config", "user.name", "Test")
    git(root, "add", ".")
    git(root, "commit", "-qm", "fixture")
    git(root, "update-ref", "refs/remotes/origin/main", "HEAD")


class RunnerTests(unittest.TestCase):
    def invoke(self, root, *args, env=None):
        return command(sys.executable, str(RUNNER), "--start-dir", "mutation",
                       "--pattern", "test_c5_*.py", *args, cwd=root, env=env)

    def test_discovers_inherited_classes_and_sorts_slow_first(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write(root / "mutation/test_c5_inherited.py", """
                import unittest
                class Base(unittest.TestCase):
                    def test_inherited(self):
                        self.assertTrue(True)
                class ConsumerTargetBridgeTests(Base):
                    pass
            """)
            result = self.invoke(root, "--in-place", "--workers", "1")
            self.assertEqual(0, result.returncode, result.stderr)
            self.assertIn("discovered 2 tests in 2 classes; running with 1 workers", result.stdout)
            passed = re.findall(r"\[\d+/2\] PASS ([\w.]+) \(1/1 tests", result.stdout)
            self.assertEqual(["test_c5_inherited.ConsumerTargetBridgeTests",
                              "test_c5_inherited.Base"], passed)
            self.assertIn("run-mutation-tests: PASS 2 tests in 2 classes", result.stdout)

    def test_empty_discovery_exits_one(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "mutation").mkdir()
            result = self.invoke(root, "--in-place")
            self.assertEqual(1, result.returncode)
            self.assertIn("0 tests", result.stderr)
            self.assertNotIn("running with", result.stdout)

    def test_import_error_exits_one(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write(root / "mutation/test_c5_bad.py", "def broken(:\n")
            result = self.invoke(root, "--in-place")
            self.assertEqual(1, result.returncode)
            self.assertIn("discovery failed", result.stderr)
            self.assertNotIn("running with", result.stdout)

    def test_invalid_cli_arguments_exit_two(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "mutation").mkdir()
            for extra in (("--workers", "0"), ("--workers", "-1"),
                          ("--workers", "abc"), ("--unknown-flag",)):
                with self.subTest(extra=extra):
                    result = self.invoke(root, "--in-place", *extra)
                    self.assertEqual(2, result.returncode)
                    self.assertIn("error:", result.stderr)
            result = command(sys.executable, str(RUNNER), "--start-dir", "missing",
                             "--in-place", cwd=root)
            self.assertEqual(2, result.returncode)
            self.assertIn("start directory", result.stderr)
            result = self.invoke(root, env={**os.environ, "PATH": ""})
            self.assertEqual(2, result.returncode)
            self.assertIn("git is required", result.stderr)

    def test_parallel_shared_clones_isolate_git_worktree_and_origin_main(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "source"
            root.mkdir()
            for index in range(2):
                write(root / f"mutation/test_c5_clone_{index}.py", f"""
                    import subprocess
                    import tempfile
                    import unittest
                    class Clone{index}Tests(unittest.TestCase):
                        def test_git_operations(self):
                            with tempfile.TemporaryDirectory() as target:
                                subprocess.run(['git', 'worktree', 'add', '--detach',
                                                target, 'HEAD'], check=True, capture_output=True)
                            subprocess.run(['git', 'hash-object', '-w', '--stdin'],
                                           input=b'worker-{index}', check=True, capture_output=True)
                            subprocess.run(['git', 'rev-parse', '--verify', 'origin/main'],
                                           check=True, capture_output=True)
                """)
            repository(root)
            temp_root = Path(directory) / "temp"
            temp_root.mkdir()
            env = {**os.environ, "TMPDIR": str(temp_root)}
            result = self.invoke(root, "--workers", "2", env=env)
            self.assertEqual(0, result.returncode, result.stdout + result.stderr)
            self.assertIn("running with 2 workers", result.stdout)
            self.assertFalse((root / ".git/worktrees").exists())
            self.assertEqual([], list(temp_root.glob("run-mutation-tests-*")))

    def test_dirty_working_tree_synced_to_shared_clones(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "source"
            root.mkdir()
            write(root / "tracked.txt", "old\n")
            write(root / "deleted.txt", "gone\n")
            for index in range(2):
                write(root / f"mutation/test_c5_dirty_{index}.py", f"""
                    from pathlib import Path
                    import unittest
                    class Dirty{index}Tests(unittest.TestCase):
                        def test_files(self):
                            self.assertEqual('new\\n', Path('tracked.txt').read_text())
                            self.assertEqual('untracked\\n', Path('untracked.txt').read_text())
                            self.assertFalse(Path('deleted.txt').exists())
                """)
            repository(root)
            write(root / "tracked.txt", "new\n")
            (root / "deleted.txt").unlink()
            write(root / "untracked.txt", "untracked\n")
            result = self.invoke(root, "--workers", "2")
            self.assertEqual(0, result.returncode, result.stdout + result.stderr)
            self.assertIn("PASS 2 tests in 2 classes", result.stdout)

    def test_failing_test_exits_one(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write(root / "mutation/test_c5_fail.py", """
                import unittest
                class FailingTests(unittest.TestCase):
                    def test_bad(self):
                        self.assertEqual(1, 2)
            """)
            result = self.invoke(root, "--in-place")
            self.assertEqual(1, result.returncode)
            self.assertIn("FAIL test_c5_fail.FailingTests", result.stdout)
            self.assertIn("AssertionError: 1 != 2", result.stderr)

    def test_skipped_test_rejected_exits_one(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write(root / "mutation/test_c5_skip.py", """
                import unittest
                class SkippedTests(unittest.TestCase):
                    @unittest.skip('skip')
                    def test_skipped(self):
                        pass
            """)
            result = self.invoke(root, "--in-place")
            self.assertEqual(1, result.returncode)
            self.assertIn("skipped test", result.stdout)
            self.assertIn("skipped=1", result.stderr)

    def test_count_mismatch_rejected_exits_one(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write(root / "mutation/test_c5_count.py", """
                import unittest
                class CountTests(unittest.TestCase):
                    def test_one(self):
                        pass
                def load_tests(loader, tests, pattern):
                    return unittest.TestSuite([CountTests('test_one'), CountTests('test_one')])
            """)
            result = self.invoke(root, "--in-place")
            self.assertEqual(1, result.returncode)
            self.assertIn("count mismatch: ran 1, expected 2", result.stdout)

    def test_missing_summary_rejected_exits_one(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write(root / "mutation/test_c5_no_summary.py", """
                import os
                import unittest
                class NoSummaryTests(unittest.TestCase):
                    def test_exit(self):
                        os._exit(0)
            """)
            result = self.invoke(root, "--in-place")
            self.assertEqual(1, result.returncode)
            self.assertIn("missing unittest completion summary", result.stdout)

    def test_incomplete_summary_rejected_exits_one(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write(root / "mutation/test_c5_incomplete.py", """
                import os
                import sys
                import unittest
                class IncompleteSummaryTests(unittest.TestCase):
                    def test_exit(self):
                        sys.stderr.write('Ran 1 test in 0.000s\\n')
                        sys.stderr.flush()
                        os._exit(0)
            """)
            result = self.invoke(root, "--in-place")
            self.assertEqual(1, result.returncode)
            self.assertIn("missing unittest completion summary", result.stdout)

    def test_workflow_runs_runner_unit_tests(self):
        workflow = WORKFLOW.read_text()
        aggregate = re.split(r"\n  [a-z][\w-]*:\n", workflow.split(
            "  dotnet-verification:\n", 1)[1], maxsplit=1)[0]
        steps = re.findall(r"^      - name: (.+)$", aggregate, re.MULTILINE)
        codex = steps.index("Test the Codex review gate")
        self.assertEqual("Test the mutation test runner", steps[codex + 1])
        runner = aggregate.index("- name: Test the mutation test runner")
        self.assertIn("run: python3 -I -m unittest discover -s scripts/tests "
                      "-p test_run_mutation_tests.py -v", aggregate[runner:])


if __name__ == "__main__":
    unittest.main()
