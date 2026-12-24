"""Tests for scripts/mutation-gate-inputs.py, one test per row of the plan's test map."""

import sys
if sys.platform == 'darwin':
    sys.exit('scripts/tests/test_mutation_gate_inputs.py: not supported on macOS; run ./scripts/mac-checks.sh --python scripts/tests/test_mutation_gate_inputs.py')
import hashlib
import json
import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "scripts" / "mutation-gate-inputs.py"
P = "tests/Parchwell.Verifier.Tests/Mutation/"
T = "tests/Parchwell.Verifier.Tests/"
CONFIG = P + "stryker-c5-config.json"
QUAL = P + "c5-runtime-qualification.json"
EXCL = P + "c5-fast-suite-excluded.json"
PROJECT = T + "Parchwell.Verifier.Tests.csproj"
EXCEPTIONS = "scripts/mutation-gate-input-exceptions.txt"
EXCEPTIONS_TEXT = (
    "# Exceptions to scripts/mutation-gate-inputs.py, read from the head commit.\n"
    "# One line per excused change: <sha256 of the change's diff> <path>\n"
    "# Hash: python3 scripts/mutation-gate-inputs.py hash --base <base> --head <head> --path <path>\n"
    "# Adding a line is a change under scripts/, so Hari merges it.\n"
)
PASS = "mutation-gate-inputs: pass"

# The rule pointer of each failure name, as the approved plan for issue 826 (section 3.3) pins it.
G3_RULE = 'docs/agents/factory-merge-autonomy.md "Merge autonomy" G3'
FIXES = {
    "deleted_input": "restore the deleted mutation gate input file",
    "invalid_json": "make the file strict JSON",
    "config_shape": "restore the shape that stryker-c5-config.json has on main",
    "threshold_lowered": "set each threshold to at least its value on main",
    "mutate_removed": "restore the removed mutate entry",
    "mutate_exclusion_added": "remove the added mutate entry that starts with !",
    "config_setting_changed": "restore the setting to its value on main",
    "qualification_shape": "make c5-runtime-qualification.json a JSON object",
    "budget_raised": "set budget_seconds to an integer no higher than its value on main",
    "excluded_shape": "make c5-fast-suite-excluded.json a JSON array of strings",
    "excluded_entry_removed": "restore the removed entry of c5-fast-suite-excluded.json",
    "mutation_removed_test_added": "do not move an existing .cs file into a path the mutation-only build removes; "
                                   "add a new file there instead",
    "error": "fix the command line, fetch the comparison commit, or repair the input the error names, then rerun",
}


def pointers(names):
    """The two pointer lines of each distinct name, in order of first appearance."""
    lines = []
    for name in dict.fromkeys(names):
        lines += [f"mutation-gate-inputs: rule {name}: {G3_RULE}", f"mutation-gate-inputs: fix {name}: {FIXES[name]}"]
    return lines


def rejected(fails):
    """The whole standard output of a rejected run with these FAIL lines."""
    return fails + pointers(line.split()[1] for line in fails) + [
        f"mutation-gate-inputs: rejected ({len(fails)} failures)"]

BASE_CONFIG = {
    "stryker-config": {
        "project": "Parchwell.Verifier.csproj",
        "thresholds": {"high": 80, "low": 60, "break": 60},
        "mutate": ["A.cs", "B.cs", "!X.cs{1..5}"],
        "coverage-analysis": "off",
    }
}
BASE_QUAL = {"schema_version": 2, "budget_seconds": 1800, "targets": {"A.cs": {}}}
BASE_EXCL = ["T.One", "T.Two"]
BASE_PROJECT = (
    "<Project><ItemGroup Condition=\"'$(ParchwellVerifierMutationOnly)' == 'true'\">"
    "<Compile Remove=\"Component/**/*.cs;Host/VerifierHostTests.cs\" /></ItemGroup>"
    "<ItemGroup Condition=\"'$(ParchwellVerifierMutationOnly)' == 'true' and "
    "'$(ParchwellVerifierMutationFullSuite)' == 'true'\">"
    "<Compile Include=\"Component/MutationExcluded/**/*.cs\" /></ItemGroup></Project>"
)


def js(value):
    return json.dumps(value, indent=2) + "\n"


def config_with(**changes):
    config = json.loads(json.dumps(BASE_CONFIG))
    for key, value in changes.items():
        if value is MISSING:
            config["stryker-config"].pop(key, None)
        else:
            config["stryker-config"][key] = value
    return config


def thresholds(**values):
    merged = dict(BASE_CONFIG["stryker-config"]["thresholds"])
    merged.update(values)
    return merged


MISSING = object()


class Repo:
    def __init__(self, root):
        self.root = Path(root)
        self.env = dict(os.environ, GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_NOSYSTEM="1")
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.email", "t@example.invalid")
        self.git("config", "user.name", "t")
        self.git("config", "commit.gpgsign", "false")

    def git(self, *args, check=True):
        proc = subprocess.run(
            ["git", *args], cwd=self.root, env=self.env, capture_output=True, text=True
        )
        if check and proc.returncode != 0:
            raise AssertionError(f"git {args} failed: {proc.stderr}")
        return proc.stdout.strip()

    def write(self, path, text):
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text)

    def commit(self, message="c"):
        self.git("add", "-A")
        self.git("commit", "-q", "--allow-empty", "-m", message)
        return self.git("rev-parse", "HEAD")

    def seed(self):
        self.write(CONFIG, js(BASE_CONFIG))
        self.write(QUAL, js(BASE_QUAL))
        self.write(EXCL, js(BASE_EXCL))
        self.write(PROJECT, BASE_PROJECT)
        self.write(T + "Judge/JudgeTests.cs", "class C {}\n")
        self.write(T + "Component/Existing.cs", "class C {}\n")
        self.write(EXCEPTIONS, EXCEPTIONS_TEXT)
        self.commit("base")

    def run(self, *args):
        proc = subprocess.run(
            ["python3", str(SCRIPT), *args], cwd=self.root, capture_output=True, text=True
        )
        return proc.returncode, proc.stdout.splitlines(), proc.stderr


class GateTest(unittest.TestCase):
    def repo(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        repo = Repo(tmp.name)
        repo.seed()
        repo.git("checkout", "-q", "-b", "head")
        return repo

    def check(self, change, *extra):
        repo = self.repo()
        change(repo)
        repo.commit("change")
        return repo.run("check", "--base", "main", "--head", "head", *extra)

    def assertPass(self, change):
        code, out, err = self.check(change)
        self.assertEqual((code, out), (0, [PASS]), err)

    def assertRejected(self, change, fails):
        code, out, err = self.check(change)
        self.assertEqual(code, 1, err)
        self.assertEqual(out, rejected(fails))

    def assertFirstFail(self, change, prefix):
        code, out, err = self.check(change)
        self.assertEqual(code, 1, err)
        self.assertTrue(out[0].startswith(prefix), out)

    def assertError(self, repo, *args):
        code, out, err = repo.run(*args)
        self.assertEqual(code, 2)
        self.assertEqual(out, [])
        self.assertTrue(err.startswith("mutation-gate-inputs: error: "), err)
        self.assertEqual(err.splitlines()[1:], pointers(["error"]), err)


def put_config(config):
    return lambda repo: repo.write(CONFIG, js(config))


def put_thresholds(**values):
    return put_config(config_with(thresholds=thresholds(**values)))


class ThresholdTests(GateTest):
    def test_t1_unchanged_head_passes(self):
        self.assertPass(lambda repo: None)

    def test_t2a_lowered_break(self):
        self.assertRejected(
            put_thresholds(**{"break": 59}),
            [f"FAIL threshold_lowered {CONFIG}: break 60 -> 59"],
        )

    def test_t2b_equal_or_higher_passes(self):
        self.assertPass(put_thresholds(**{"break": 60.0}))
        self.assertPass(put_thresholds(**{"break": 61}))

    def test_t2c_two_lowered(self):
        self.assertRejected(
            put_thresholds(high=79, low=59),
            [
                f"FAIL threshold_lowered {CONFIG}: high 80 -> 79",
                f"FAIL threshold_lowered {CONFIG}: low 60 -> 59",
            ],
        )

    def test_pointer_block_before_rejected_summary(self):
        """Issue 826: one rule and fix block per failure name, before the last line."""
        code, out, err = self.check(put_thresholds(high=79, low=59))
        self.assertEqual(code, 1, err)
        self.assertEqual(out, [
            f"FAIL threshold_lowered {CONFIG}: high 80 -> 79",
            f"FAIL threshold_lowered {CONFIG}: low 60 -> 59",
            'mutation-gate-inputs: rule threshold_lowered: docs/agents/factory-merge-autonomy.md "Merge autonomy" G3',
            "mutation-gate-inputs: fix threshold_lowered: set each threshold to at least its value on main",
            "mutation-gate-inputs: rejected (2 failures)",
        ])

    def test_error_pointer_on_stderr(self):
        """Issue 826: an error names its rule and fix on standard error, after the error line."""
        code, out, err = self.repo().run("check", "--base", "main", "--merge-group", "--head", "head")
        self.assertEqual((code, out), (2, []))
        self.assertEqual(err.splitlines(), [
            "mutation-gate-inputs: error: give exactly one of --base and --merge-group",
            'mutation-gate-inputs: rule error: docs/agents/factory-merge-autonomy.md "Merge autonomy" G3',
            "mutation-gate-inputs: fix error: fix the command line, fetch the comparison commit, or repair the "
            "input the error names, then rerun",
        ])

    def test_t2d_missing_or_wrong_type(self):
        def without(repo):
            values = thresholds()
            del values["break"]
            put_config(config_with(thresholds=values))(repo)

        for change, detail in (
            (without, "break 60 -> missing"),
            (put_thresholds(**{"break": "60"}), 'break 60 -> "60"'),
            (put_thresholds(**{"break": True}), "break 60 -> true"),
        ):
            with self.subTest(detail=detail):
                self.assertRejected(change, [f"FAIL threshold_lowered {CONFIG}: {detail}"])

    def test_t2e_added_threshold_passes(self):
        self.assertPass(put_thresholds(extra=1))


class MutateTests(GateTest):
    def mutate(self, entries):
        return put_config(config_with(mutate=entries))

    def test_t3a_removed_entry(self):
        self.assertRejected(
            self.mutate(["A.cs", "!X.cs{1..5}"]), [f"FAIL mutate_removed {CONFIG}: B.cs"]
        )

    def test_t3b_added_or_reordered_passes(self):
        self.assertPass(self.mutate(["A.cs", "B.cs", "!X.cs{1..5}", "C.cs"]))
        self.assertPass(self.mutate(["!X.cs{1..5}", "B.cs", "A.cs"]))

    def test_t3c_span_added_to_entry(self):
        self.assertRejected(
            self.mutate(["A.cs", "B.cs{1..10}", "!X.cs{1..5}"]),
            [f"FAIL mutate_removed {CONFIG}: B.cs"],
        )

    def test_t4a_exclusion_added(self):
        self.assertRejected(
            self.mutate(["A.cs", "B.cs", "!X.cs{1..5}", "!A.cs{1..5}"]),
            [f"FAIL mutate_exclusion_added {CONFIG}: !A.cs{{1..5}}"],
        )

    def test_t4b_existing_exclusion_kept(self):
        self.assertPass(self.mutate(["A.cs", "B.cs", "!X.cs{1..5}", "C.cs"]))


class SettingTests(GateTest):
    def test_t5a_changed_setting(self):
        self.assertRejected(
            put_config(config_with(**{"coverage-analysis": "perTest"})),
            [f"FAIL config_setting_changed {CONFIG}: coverage-analysis"],
        )

    def test_t5b_added_or_removed_setting(self):
        for change, detail in (
            (put_config(config_with(since=True)), "since"),
            (put_config(config_with(project=MISSING)), "project"),
        ):
            with self.subTest(detail=detail):
                self.assertRejected(change, [f"FAIL config_setting_changed {CONFIG}: {detail}"])

    def test_t5c_extra_top_level_key(self):
        config = dict(BASE_CONFIG, other={})
        self.assertRejected(put_config(config), [f"FAIL config_shape {CONFIG}: top-level keys"])

    def test_t5d_mutate_not_array(self):
        self.assertRejected(
            put_config(config_with(mutate="A.cs")), [f"FAIL config_shape {CONFIG}: mutate"]
        )

    def test_t5e_stryker_config_not_object(self):
        self.assertRejected(
            put_config({"stryker-config": []}), [f"FAIL config_shape {CONFIG}: stryker-config"]
        )


class QualificationTests(GateTest):
    def qual(self, value):
        return lambda repo: repo.write(QUAL, js(value))

    def test_t6a_budget_raised(self):
        self.assertRejected(
            self.qual(dict(BASE_QUAL, budget_seconds=2700)),
            [f"FAIL budget_raised {QUAL}: 1800 -> 2700"],
        )

    def test_t6b_equal_or_lower_budget_passes(self):
        self.assertPass(self.qual(dict(BASE_QUAL, targets={})))
        self.assertPass(self.qual(dict(BASE_QUAL, budget_seconds=900)))

    def test_t6c_missing_wrong_type_or_not_object(self):
        missing = {k: v for k, v in BASE_QUAL.items() if k != "budget_seconds"}
        for change, line in (
            (self.qual(missing), f"FAIL budget_raised {QUAL}: 1800 -> missing"),
            (self.qual(dict(BASE_QUAL, budget_seconds=True)), f"FAIL budget_raised {QUAL}: 1800 -> true"),
            (self.qual([]), f"FAIL qualification_shape {QUAL}: not an object"),
        ):
            with self.subTest(line=line):
                self.assertRejected(change, [line])


class ExcludedTests(GateTest):
    def excl(self, value):
        return lambda repo: repo.write(EXCL, js(value))

    def test_t7a_entry_removed(self):
        self.assertRejected(
            self.excl(["T.One"]), [f"FAIL excluded_entry_removed {EXCL}: T.Two"]
        )

    def test_t7b_entry_added_passes(self):
        self.assertPass(self.excl(["T.One", "T.Three", "T.Two"]))

    def test_t7c_not_array(self):
        self.assertRejected(
            self.excl({"T.One": 1}), [f"FAIL excluded_shape {EXCL}: not an array of strings"]
        )


class FileStateTests(GateTest):
    def test_t8_deleted_or_renamed(self):
        def delete(repo):
            repo.git("rm", "-q", CONFIG)

        def rename(repo):
            repo.git("mv", CONFIG, P + "stryker.json")

        for change in (delete, rename):
            with self.subTest(change=change.__name__):
                self.assertRejected(change, [f"FAIL deleted_input {CONFIG}: absent at head"])

    def test_t9_invalid_json(self):
        duplicate = '{"stryker-config": {"mutate": [], "mutate": []}}\n'
        nan = js(BASE_CONFIG).replace('"break": 60', '"break": NaN')
        for text in (duplicate, nan):
            with self.subTest(text=text[:30]):
                code, out, err = self.check(lambda repo, t=text: repo.write(CONFIG, t))
                self.assertEqual(code, 1, err)
                self.assertEqual(len(out), 4, out)
                self.assertTrue(out[0].startswith(f"FAIL invalid_json {CONFIG}: "), out)
                self.assertEqual(out[1:], pointers(["invalid_json"])
                                 + ["mutation-gate-inputs: rejected (1 failures)"])


class MoveTests(GateTest):
    def move(self, source, target):
        def change(repo):
            (repo.root / T / target).parent.mkdir(parents=True, exist_ok=True)
            repo.git("mv", T + source, T + target)

        return change

    def test_t10a_moved_into_removed_directory(self):
        self.assertRejected(
            self.move("Judge/JudgeTests.cs", "Component/MovedTests.cs"),
            [
                f"FAIL mutation_removed_test_added {T}Component/MovedTests.cs: "
                f"Component/**/*.cs from {T}Judge/JudgeTests.cs"
            ],
        )

    def test_t10b_moved_to_named_file_or_nested_directory(self):
        for target, pattern in (
            ("Host/VerifierHostTests.cs", "Host/VerifierHostTests.cs"),
            ("Component/MutationExcluded/JudgeTests.cs", "Component/**/*.cs"),
        ):
            with self.subTest(target=target):
                self.assertRejected(
                    self.move("Judge/JudgeTests.cs", target),
                    [
                        f"FAIL mutation_removed_test_added {T}{target}: "
                        f"{pattern} from {T}Judge/JudgeTests.cs"
                    ],
                )

    def test_t10c_boundaries_pass(self):
        self.assertPass(lambda repo: repo.write(T + "Component/NewTests.cs", "class N {}\n"))
        self.assertPass(lambda repo: repo.write(T + "Component/Existing.cs", "class C { int x; }\n"))
        self.assertPass(self.move("Component/Existing.cs", "Component/Sub/Existing.cs"))
        self.assertPass(self.move("Judge/JudgeTests.cs", "Judge2/JudgeTests.cs"))
        self.assertPass(self.move("Judge/JudgeTests.cs", "Component/notes.txt"))


def hash_of(repo, path=CONFIG):
    """SHA-256 of the git diff of path from main to head, as the removed hash command computed it."""
    merge_base = repo.git("merge-base", "main", "head")
    diff = subprocess.run(
        [
            "git", "-c", "core.quotePath=true", "-c", "diff.noprefix=false",
            "-c", "diff.mnemonicPrefix=false", "-c", "diff.relative=false",
            "diff", "--no-color", "--no-ext-diff", "--no-textconv", "--no-renames", "--text",
            "--full-index", "--diff-algorithm=myers", "--unified=3",
            "--src-prefix=a/", "--dst-prefix=b/", merge_base, "head", "--", path,
        ],
        cwd=repo.root, env=repo.env, capture_output=True, check=True,
    ).stdout
    return hashlib.sha256(diff).hexdigest()


class ExceptionTests(GateTest):
    def lowered_with_exception(self, mangle=False):
        repo = self.repo()
        put_thresholds(**{"break": 59})(repo)
        repo.commit("lower")
        digest = hash_of(repo)
        self.assertRegex(digest, r"^[0-9a-f]{64}$")
        if mangle:
            digest = digest[:-1] + ("0" if digest[-1] != "0" else "1")
        repo.write(EXCEPTIONS, EXCEPTIONS_TEXT + f"{digest} {CONFIG}\n")
        repo.commit("exception")
        return repo, digest

    def test_t11a_exception_line_no_longer_excuses(self):
        repo, _ = self.lowered_with_exception()
        code, out, err = repo.run("check", "--base", "main", "--head", "head")
        self.assertEqual(
            (code, out),
            (1, rejected([f"FAIL threshold_lowered {CONFIG}: break 60 -> 59"])),
            err,
        )

    def test_t11b_different_hash_excuses_nothing(self):
        repo, _ = self.lowered_with_exception(mangle=True)
        code, out, err = repo.run("check", "--base", "main", "--head", "head")
        self.assertEqual(code, 1, err)
        self.assertEqual(out[0], f"FAIL threshold_lowered {CONFIG}: break 60 -> 59")

    def test_t11c_hash_command_removed(self):
        repo = self.repo()
        put_thresholds(**{"break": 59})(repo)
        repo.commit("lower")
        self.assertError(repo, "hash", "--base", "main", "--head", "head", "--path", CONFIG)

    def test_t12_former_exception_path_is_ignored(self):
        self.assertPass(lambda repo: repo.write(EXCEPTIONS, EXCEPTIONS_TEXT + f"xyz {CONFIG}\n"))


class ErrorTests(GateTest):
    def test_t13a_missing_base_ref(self):
        repo = self.repo()
        self.assertError(repo, "check", "--base", "refs/remotes/origin/missing", "--head", "head")

    def test_t13b_project_without_mutation_only_group(self):
        repo = self.repo()
        repo.git("checkout", "-q", "main")
        repo.write(PROJECT, "<Project></Project>")
        repo.commit("no group on main")
        repo.git("checkout", "-q", "head")
        repo.git("merge", "-q", "--no-edit", "main")
        self.assertError(repo, "check", "--base", "main", "--head", "head")

    def test_t13c_base_config_not_strict_json(self):
        repo = self.repo()
        repo.git("checkout", "-q", "main")
        repo.write(CONFIG, "not json")
        repo.commit("bad main")
        repo.git("checkout", "-q", "head")
        repo.git("merge", "-q", "--no-edit", "main")
        self.assertError(repo, "check", "--base", "main", "--head", "head")

    def test_both_or_neither_mode(self):
        repo = self.repo()
        self.assertError(repo, "check", "--head", "head")
        self.assertError(repo, "check", "--base", "main", "--merge-group", "--head", "head")

    def test_t14_merge_base_is_fork_point(self):
        repo = self.repo()
        repo.git("checkout", "-q", "main")
        put_thresholds(**{"break": 50})(repo)
        repo.commit("main lowers")
        code, out, err = repo.run("check", "--base", "main", "--head", "head")
        self.assertEqual((code, out), (0, [PASS]), err)

    def test_t14b_merge_group_uses_first_parent(self):
        repo = self.repo()
        repo.git("checkout", "-q", "main")
        repo.git("checkout", "-q", "-b", "main2")
        put_thresholds(**{"break": 70})(repo)
        repo.commit("raise")
        repo.git("checkout", "-q", "-b", "head2")
        put_thresholds(**{"break": 60})(repo)
        repo.commit("undo raise")
        repo.git("checkout", "-q", "main2")
        repo.git("merge", "-q", "--no-ff", "-m", "group", "head2")
        code, out, err = repo.run("check", "--merge-group", "--head", "HEAD")
        self.assertEqual(code, 1, err)
        self.assertEqual(out[0], f"FAIL threshold_lowered {CONFIG}: break 70 -> 60")
        self.assertError(repo, "check", "--merge-group", "--head", "head2")


class AttributeTests(GateTest):
    def test_t19a_attributes_cannot_hide_changes(self):
        def change(repo):
            repo.write(T + ".gitattributes", "* -diff binary\n")
            put_thresholds(**{"break": 59})(repo)
            repo.git("mv", T + "Judge/JudgeTests.cs", T + "Component/MovedTests.cs")

        repo = self.repo()
        change(repo)
        repo.commit("hostile")
        code, out, err = repo.run("check", "--base", "main", "--head", "head")
        self.assertEqual(code, 1, err)
        self.assertEqual(
            out,
            rejected([
                f"FAIL mutation_removed_test_added {T}Component/MovedTests.cs: "
                f"Component/**/*.cs from {T}Judge/JudgeTests.cs",
                f"FAIL threshold_lowered {CONFIG}: break 60 -> 59",
            ]),
        )

    def test_t19b_attributes_cannot_hide_threshold(self):
        repo = self.repo()
        put_thresholds(**{"break": 59})(repo)
        repo.write(".gitattributes", "*.json -diff\n")
        repo.commit("lower with attributes")
        code, out, err = repo.run("check", "--base", "main", "--head", "head")
        self.assertEqual(code, 1, err)
        self.assertEqual(
            out,
            rejected([f"FAIL threshold_lowered {CONFIG}: break 60 -> 59"]),
        )


class OrderAndIsolationTests(GateTest):
    def test_former_exception_does_not_excuse(self):
        repo = self.repo()
        repo.write(EXCL, js(["T.One"]))
        put_thresholds(**{"break": 59})(repo)
        repo.commit("weaken both")
        digest = hash_of(repo, path=EXCL)
        repo.write(EXCEPTIONS, EXCEPTIONS_TEXT + f"{digest} {EXCL}\n")
        repo.commit("former exception line for the excluded entry")
        code, out, err = repo.run("check", "--base", "main", "--head", "head")
        self.assertEqual(code, 1, err)
        self.assertEqual(
            out,
            rejected([
                f"FAIL excluded_entry_removed {EXCL}: T.Two",
                f"FAIL threshold_lowered {CONFIG}: break 60 -> 59",
            ]),
        )

    def test_t15_failures_sorted_by_path_then_name(self):
        self.assertRejected(
            put_config(config_with(thresholds=thresholds(**{"break": 59}), mutate=["A.cs", "!X.cs{1..5}"])),
            [
                f"FAIL mutate_removed {CONFIG}: B.cs",
                f"FAIL threshold_lowered {CONFIG}: break 60 -> 59",
            ],
        )

    def test_t16_working_tree_is_ignored(self):
        repo = self.repo()
        put_thresholds(**{"break": 59})(repo)
        repo.commit("lower")
        repo.git("checkout", "-q", "main")
        repo.write(CONFIG, "{}")
        code, out, err = repo.run("check", "--base", "main", "--head", "head")
        self.assertEqual(code, 1, err)
        self.assertEqual(out[0], f"FAIL threshold_lowered {CONFIG}: break 60 -> 59")


class WorkflowStepTests(unittest.TestCase):
    STEP = (
        "      - name: Reject weakened mutation gate inputs\n"
        "        if: ${{ !cancelled() }}\n"
        "        env:\n"
        "          PARCHWELL_EVENT: ${{ github.event_name }}\n"
        "          GH_TOKEN: ${{ github.token }}\n"
        "        run: |\n"
        "          if [ \"$PARCHWELL_EVENT\" = merge_group ]; then\n"
        "            python3 -I scripts/gate-route.py --gate G3 -- python3 -I scripts/mutation-gate-inputs.py check --merge-group --head HEAD\n"
        "          else\n"
        "            python3 -I scripts/gate-route.py --gate G3 -- python3 -I scripts/mutation-gate-inputs.py check --base refs/remotes/origin/main --head HEAD\n"
        "          fi\n"
    )

    def job_steps(self):
        text = (REPO / ".github/workflows/dotnet-verification.yml").read_text()
        job = text.split("\n  dotnet-verification:\n", 1)[1]
        job = re.split(r"\n  [a-z][a-z0-9-]*:\n", job, maxsplit=1)[0]
        parts = re.split(r"(?m)^      - name: ", job)[1:]
        return [("      - name: " + part).rstrip("\n") + "\n" for part in parts]

    def test_t17_step_text_and_placement(self):
        steps = self.job_steps()
        names = [step.split("\n", 1)[0].removeprefix("      - name: ") for step in steps]
        checkout = names.index("Check out repository")
        gate = names.index("Reject weakened mutation gate inputs")
        self.assertEqual(steps[gate], self.STEP)
        self.assertGreater(gate, checkout)
        for step in steps[checkout + 1 : gate]:
            self.assertNotIn("uses:", step)
            commands = [
                line.strip() for line in step.splitlines()
                if line.startswith("          ") or line.startswith("        run: ")
            ]
            for line in commands:
                if line.startswith("run: "):
                    line = line[len("run: "):]
                if line in ("else", "fi", "|") or re.fullmatch(r'if \[ "\$[A-Z_]+" = \w+ \]; then', line):
                    continue
                self.assertTrue(line.startswith("python3 scripts/"), line)
        test_step = steps[names.index("Test the mutation gate input check")]
        self.assertIn(
            "        run: python3 -I -m unittest discover -s scripts/tests -p test_mutation_gate_inputs.py -v\n",
            test_step,
        )


if __name__ == "__main__":
    unittest.main()
