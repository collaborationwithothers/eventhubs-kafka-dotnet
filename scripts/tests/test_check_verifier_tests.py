"""Exercise scripts/check-verifier-tests.py against temporary git repositories.

Every test builds its own repository, commits a base and a head, and runs the gate
on that pair. The rows follow the test map of the approved plan for issue 728.
"""
import sys
if sys.platform == 'darwin':
    sys.exit('scripts/tests/test_check_verifier_tests.py: not supported on macOS; run ./scripts/mac-checks.sh --python scripts/tests/test_check_verifier_tests.py')
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
GATE = ROOT / "scripts" / "check-verifier-tests.py"
PREFIX = "check-verifier-tests"
ZERO_ID = "0" * 40

P = "tests/Parchwell.Verifier.Tests/Sample/SampleTests.cs"
Q = "tests/Parchwell.Verifier.Tests/Mutation/test_sample.py"
C5 = "tests/Parchwell.Verifier.Tests/Mutation/c5_sample.py"
STRYKER = "tests/Parchwell.Verifier.Tests/stryker-config.json"
P_BASE = """namespace Parchwell.Verifier.Tests.Sample;

public sealed class SampleTests
{
    private static readonly int[] Limits = [1, 2];

    public static TheoryData<int> Rows => new(Limits);

    [Fact]
    public void Given_One_When_Added_Then_Two()
    {
        Assert.Equal(2, Add(1));
    }

    [Theory]
    [InlineData(1, 2)]
    [InlineData(2, 3)]
    public void Given_Value_When_Added_Then_Next(int value, int expected)
    {
        AssertNext(value, expected);
    }

    [Theory]
    [MemberData(nameof(Rows))]
    public void Given_Row_When_Checked_Then_Positive(int row)
    {
        Assert.True(row > 0);
    }

    private static int Add(int value) => value + 1;

    private static void AssertNext(int value, int expected) => Assert.Equal(expected, Add(value));
}
"""

Q_BASE = """import unittest

CASES = (1, 2)


class SampleTests(unittest.TestCase):
    def test_add(self):
        self.assertEqual(2, add(1))

    def test_cases(self):
        for value in CASES:
            with self.subTest(value=value):
                self.assertGreater(value, 0)


def add(value):
    return value + 1
"""

C5_BASE = "def check(value):\n    assert value > 0\n    return value\n"
A_BLOCK = (
    "    [Fact]\n    public void Given_One_When_Added_Then_Two()\n    {\n        Assert.Equal(2, Add(1));\n    }\n\n"
)
A_KEY = "SampleTests.Given_One_When_Added_Then_Two"
B_KEY = "SampleTests.Given_Value_When_Added_Then_Next"
C_KEY = "SampleTests.Given_Row_When_Checked_Then_Positive"
WORKFLOW_BLOCK = (
    "      - name: Check verifier tests against main\n"
    "        env:\n"
    "          GH_TOKEN: ${{ github.token }}\n"
    "        run: python3 -I scripts/gate-route.py --gate G2 -- python3 -I scripts/check-verifier-tests.py\n"
)
TEST_STEP = (
    "      - name: Test the verifier test gate\n"
    "        run: python3 -I -m unittest discover -s scripts/tests -p test_check_verifier_tests.py -v\n"
)


def sub(text, old, new):
    """Replace exactly one occurrence, so a fixture edit never silently does nothing."""
    if text.count(old) != 1:
        raise AssertionError("expected one occurrence of %r, found %d" % (old, text.count(old)))
    return text.replace(old, new)


def finding(code, path, subject):
    return "%s: %s: %s: %s" % (PREFIX, code, path, subject)


# The rule pointer of each code, as the approved plan for issue 826 (section 3.3) pins it.
G2_RULE = 'docs/agents/factory-merge-autonomy.md "Merge autonomy" G2'
OPS_FIX = ('not caused by the change; rerun the check, and if it fails again hand off to Hari '
           'under AGENTS.md GOVERNANCE "Handoffs" with this output')
FIXES = {
    "deleted-test-method": "restore the deleted test method; a renamed method counts as deleted",
    "deleted-test-case": "restore the removed InlineData, MemberData or ClassData case",
    "changed-test-body": "restore the body of the existing test; add new behaviour as a new test method",
    "changed-test-attribute": "restore the attributes the test has on main",
    "changed-test-dependency": "restore the helpers, setup members and decorators the test uses as they are on "
                               "main, and add no setup member",
    "removed-assertion": "restore the removed or loosened assertion",
    "added-skip": "remove the added skip",
    "changed-test-discovery": "restore the class headers, directives, assembly attributes or module-level code "
                              "that decide which tests run",
    "shadowed-assert": "remove the name that shadows Assert or an assertion method",
    "unsupported-entry": "make the entry a regular file of mode 100644 or 100755 whose path has no control "
                         "character or backslash",
    "unchecked-file": "under tests/Parchwell.Verifier*/ change only .cs, .py, .csproj and packages.lock.json "
                      "files, tests/Parchwell.Verifier.Tests/stryker-config.json and files under "
                      "tests/Parchwell.Verifier.Tests/Mutation/",
    "unparsable-file": "make the file parse as C# or Python",
    "git-failed": OPS_FIX,
    "missing-base": "fetch origin/main, or pass --base and --head as commits that resolve",
    "usage": "run as check-verifier-tests.py [--base REV] [--head REV]",
}


def pointers(codes):
    """The two pointer lines of each distinct code, in order of first appearance."""
    lines = []
    for code in dict.fromkeys(codes):
        lines += ["%s: rule %s: %s" % (PREFIX, code, G2_RULE), "%s: fix %s: %s" % (PREFIX, code, FIXES[code])]
    return lines


def finding_code(line):
    return line.split(": ", 2)[1]


class Repo:
    def __init__(self, directory):
        self.path = Path(directory)
        self.env = dict(os.environ, GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_SYSTEM="/dev/null",
                        GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")
        self.git("init", "-q", "-b", "main")

    def git(self, *args):
        done = subprocess.run(("git",) + args, cwd=self.path, env=self.env, check=True,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        return done.stdout.decode().strip()

    def commit(self, files, parent=None, message="c"):
        if parent is not None:
            self.git("checkout", "-q", "--detach", parent)
        for name, content in files.items():
            target = self.path / name
            if content is None:
                if target.is_symlink() or target.exists():
                    target.unlink()
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            if target.is_symlink() or target.exists():
                target.unlink()
            if isinstance(content, tuple):
                os.symlink(content[1], target)
            elif isinstance(content, bytes):
                target.write_bytes(content)
            else:
                target.write_text(content, encoding="utf-8")
        self.git("add", "-A")
        self.git("commit", "-q", "--allow-empty", "-m", message)
        return self.git("rev-parse", "HEAD")


class GateCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.repo = Repo(self.tmp.name)
        self.base = self.repo.commit({P: P_BASE, Q: Q_BASE, STRYKER: "{}\n"})
        self.repo.git("update-ref", "refs/remotes/origin/main", self.base)

    def new_base(self, files):
        self.base = self.repo.commit(files, parent=self.base)
        self.repo.git("update-ref", "refs/remotes/origin/main", self.base)
        return self.base

    def head(self, files, parent=None):
        return self.repo.commit(files, parent=parent or self.base)

    def run_gate(self, *args, env=None, cwd=None):
        return subprocess.run((sys.executable, "-I", str(GATE)) + args, cwd=cwd or self.repo.path, env=env,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, check=False)

    def run_pair(self, head, base=None):
        return self.run_gate("--base", base or self.base, "--head", head)

    def expect(self, head, status, findings=(), base=None):
        done = self.run_pair(head, base)
        lines = done.stdout.splitlines()
        self.assertEqual(done.returncode, status, done.stdout + done.stderr)
        expected = list(findings) + pointers(finding_code(line) for line in findings)
        self.assertEqual(lines, expected + ["%s: %d findings" % (PREFIX, len(findings))], done.stdout)
        self.assertEqual(done.stderr, "")

    def expect_error(self, done, code):
        self.assertEqual(done.returncode, 2, done.stdout + done.stderr)
        self.assertTrue(done.stderr.startswith("%s: error: %s:" % (PREFIX, code)), done.stderr)
        self.assertEqual(done.stderr.splitlines()[1:], pointers([code]), done.stderr)
        self.assertEqual(done.stdout, "")


class CSharpRowTests(GateCase):
    def p(self, old, new):
        return self.head({P: sub(P_BASE, old, new)})

    def test_t01_unchanged(self):
        head = self.head({})
        self.expect(head, 0)

    def test_t02_added_test(self):
        self.expect(self.p("    private static int Add",
                           "    [Fact]\n    public void Given_Two_When_Added_Then_Three()\n    {\n"
                           "        Assert.Equal(3, Add(2));\n    }\n\n    private static int Add"), 0)

    def test_t03_added_case(self):
        self.expect(self.p("    [InlineData(2, 3)]\n", "    [InlineData(2, 3)]\n    [InlineData(3, 4)]\n"), 0)

    def test_t04_deleted_method(self):
        self.expect(self.p(A_BLOCK, ""), 1, [finding("deleted-test-method", P, A_KEY)])

    def test_t05_renamed_method(self):
        self.expect(self.p("Given_One_When_Added_Then_Two()", "Given_One_When_Added_Then_Two_Renamed()"), 1,
                    [finding("deleted-test-method", P, A_KEY)])

    def test_t06_deleted_inline_case(self):
        self.expect(self.p("    [InlineData(2, 3)]\n", ""), 1, [finding("deleted-test-case", P, B_KEY)])

    def test_t07_deleted_member_data_case(self):
        self.expect(self.p("= [1, 2];", "= [1];"), 1, [finding("changed-test-dependency", P, C_KEY)])

    def test_t08_removed_assertion(self):
        self.expect(self.p("        Assert.Equal(2, Add(1));\n", "        _ = Add(1);\n"), 1,
                    [finding("changed-test-body", P, A_KEY), finding("removed-assertion", P, A_KEY)])

    def test_t09_loosened_assertion(self):
        self.expect(self.p("Assert.Equal(2, Add(1));", "Assert.True(Add(1) > 0);"), 1,
                    [finding("changed-test-body", P, A_KEY), finding("removed-assertion", P, A_KEY)])

    def test_t10_loosened_helper(self):
        self.expect(self.p("=> Assert.Equal(expected, Add(value));", "=> Assert.True(Add(value) >= expected);"), 1,
                    [finding("changed-test-dependency", P, B_KEY),
                     finding("removed-assertion", P, "SampleTests.AssertNext")])

    def test_t11_early_return(self):
        self.expect(self.p("        Assert.Equal(2, Add(1));\n",
                           "        if (Add(1) > 0) { return; }\n        Assert.Equal(2, Add(1));\n"), 1,
                    [finding("changed-test-body", P, A_KEY)])

    def test_t12_static_skip(self):
        self.expect(self.p("    [Fact]\n", '    [Fact(Skip = "later")]\n'), 1,
                    [finding("added-skip", P, "-"), finding("changed-test-attribute", P, A_KEY)])

    def test_t13_explicit(self):
        self.expect(self.p("    [Fact]\n", "    [Fact(Explicit = true)]\n"), 1,
                    [finding("added-skip", P, "-"), finding("changed-test-attribute", P, A_KEY)])

    def test_t14_dynamic_skip(self):
        self.expect(self.p("    private static int Add",
                           '    [Fact]\n    public void Given_New_When_Run_Then_Skipped()\n    {\n        Assert.Skip("later");\n'
                           "    }\n\n    private static int Add"), 1, [finding("added-skip", P, "-")])

    def test_t15_row_skip(self):
        self.expect(self.p("    [InlineData(2, 3)]\n", '    [InlineData(2, 3)]\n    [InlineData(3, 4, Skip = "later")]\n'),
                    1, [finding("added-skip", P, "-")])

    def test_t16_not_a_skip(self):
        self.expect(self.p("    private static int Add",
                           "    [Fact]\n    public void Given_Pair_When_Skipped_Then_One()\n    {\n"
                           "        Assert.Single(new[] { 1, 2 }.Skip(1));\n    }\n\n    private static int Add"), 0)

    def test_t17_skip_text_in_comment_and_literals(self):
        text = sub(P_BASE, A_BLOCK, "    // [Fact(Skip = \"x\")]\n" + A_BLOCK)
        text = sub(text, "    private static int Add",
                   "    [Fact]\n    public void Given_Text_When_Read_Then_Kept()\n    {\n"
                   '        Assert.Equal("Skip = 1", $"{(true ? "Skip" : "x")} = 1");\n'
                   '        Assert.Equal(3, """[Fact(Skip = "x")] {}""".Length - 18);\n    }\n\n    private static int Add')
        self.expect(self.head({P: text}), 0)

    def test_t18_skip_count_boundary(self):
        base = self.new_base({P: sub(P_BASE, "    [Fact]\n", '    [Fact(Skip = "old")]\n')})
        added = "    [Fact{}]\n    public void Given_Two_When_Added_Then_Three()\n    {{\n        Assert.Equal(3, Add(2));\n    }}\n\n"
        tail = "    private static int Add"
        old = sub(P_BASE, "    [Fact]\n", '    [Fact(Skip = "old")]\n')
        head1 = self.head({P: sub(old, tail, added.format("") + tail)}, parent=base)
        head2 = self.head({P: sub(old, tail, added.format('(Skip = "new")') + tail)}, parent=base)
        self.expect(head1, 0, base=base)
        self.expect(head2, 1, [finding("added-skip", P, "-")], base=base)

    def test_t19_type_named_assert(self):
        path = "tests/Parchwell.Verifier.Tests/Sample/Assert.cs"
        self.expect(self.head({path: "namespace Parchwell.Verifier.Tests.Sample;\ninternal static class Assert { }\n"}), 1,
                    [finding("shadowed-assert", path, "-")])

    def test_t20_global_alias(self):
        path = "tests/Parchwell.Verifier.Tests/Sample/Usings.cs"
        self.expect(self.head({path: "global using Assert = System.Console;\n"}), 1,
                    [finding("shadowed-assert", path, "-")])

    def test_t21_abstract_class(self):
        self.expect(self.p("public sealed class SampleTests", "public abstract class SampleTests"), 1,
                    [finding("changed-test-discovery", P, "SampleTests")])

    def test_t22_conditional_compilation(self):
        text = sub(P_BASE, A_BLOCK, "#if false\n" + A_BLOCK.rstrip("\n") + "\n#endif\n\n")
        self.expect(self.head({P: text}), 1, [finding("changed-test-discovery", P, "-")])

    def test_t23_assembly_attribute(self):
        path = "tests/Parchwell.Verifier.Tests/Sample/Framework.cs"
        self.expect(self.head({path: "[assembly: Xunit.TestFramework(typeof(object))]\n"}), 1,
                    [finding("changed-test-discovery", path, "-")])

    def test_t24_file_kinds(self):
        runner = "tests/Parchwell.Verifier.Tests/xunit.runner.json"
        self.expect(self.head({runner: "{}\n"}), 1, [finding("unchecked-file", runner, "-")])
        self.expect(self.head({"tests/Parchwell.Verifier.Tests/Mutation/c5-sample.json": "{}\n",
                               STRYKER: '{"a": 1}\n'}), 0)

    def test_t25_out_of_scope(self):
        other = "tests/Parchwell.Kafka.Tests/OtherTests.cs"
        base = self.new_base({other: "public class OtherTests { [Fact] public void A() { } }\n"})
        self.expect(self.head({other: None}, parent=base), 0, base=base)

    def test_t26_unterminated_literal(self):
        self.expect(self.p("Assert.Equal(2, Add(1));", 'Assert.Equal("2, Add(1));'), 1,
                    [finding("unparsable-file", P, "-")])

    def test_t27_whitespace_and_comments(self):
        text = sub(P_BASE, "        Assert.Equal(2, Add(1));\n", "          // checks one\n          Assert.Equal(2, Add(1));\n")
        self.expect(self.head({P: text}), 0)

    def test_t48_symbolic_link(self):
        path = "tests/Parchwell.Verifier.Tests/Sample/Link.cs"
        self.expect(self.head({path: ("link", "SampleTests.cs")}), 1, [finding("unsupported-entry", path, "-")])

    def test_t52_data_row_skip_helpers(self):
        path = "tests/Parchwell.Verifier.Tests/Sample/SharedRows.cs"
        text = ("namespace Parchwell.Verifier.Tests.Sample; public static class SharedRows "
                "{ public static TheoryDataRow<int> Row => new TheoryDataRow<int>(1)%s; }\n")
        self.expect(self.head({path: text % '.WithSkip("later")'}), 1, [finding("added-skip", path, "-")])
        self.expect(self.head({path: text % ".WithExplicit(true)"}), 1, [finding("added-skip", path, "-")])

    def test_t53_theory_without_data(self):
        self.expect(self.p("    [Theory]\n    [MemberData", "    [Theory(SkipTestWithoutData = true)]\n    [MemberData"), 1,
                    [finding("added-skip", P, "-"), finding("changed-test-attribute", P, C_KEY)])

    def test_t55_non_ascii_path(self):
        path = "tests/Parchwell.Verifier.Tests/Sample/Café.cs"
        self.expect(self.head({path: "global using Assert = System.Console;\n"}), 1,
                    [finding("shadowed-assert", path, "-")])

    def test_t66_setup_code(self):
        field = "    public static TheoryData<int> Rows => new(Limits);\n"
        with_ctor = sub(P_BASE, field, field + "\n    private int offset;\n\n    public SampleTests()\n    {\n        offset = 0;\n    }\n")
        base = self.new_base({P: with_ctor})
        head = self.head({P: sub(with_ctor, "offset = 0;", "offset = 1;")}, parent=base)
        self.expect(head, 1, [finding("changed-test-dependency", P, A_KEY),
                              finding("changed-test-dependency", P, C_KEY),
                              finding("changed-test-dependency", P, B_KEY)])

    def test_t68_unsupported_path_names(self):
        body = "global using Assert = System.Console;\n"
        folder = "tests/Parchwell.Verifier.Tests/Sample/"
        cases = (
            (folder + "Caf\udce9.cs", folder + "Caf\\xe9.cs"),
            (folder + "Tab\t.cs", folder + "Tab\\x09.cs"),
            (folder + "A\\B.cs", folder + "A\\x5cB.cs"),
        )
        for raw, shown in cases:
            with self.subTest(shown=shown):
                self.expect(self.head({raw: body}), 1, [finding("unsupported-entry", shown, "-")])

    def test_t71_added_constructor(self):
        field = "    public static TheoryData<int> Rows => new(Limits);\n"
        head = self.head({P: sub(P_BASE, field, field + "\n    public SampleTests() { }\n")})
        self.expect(head, 1, [finding("changed-test-dependency", P, A_KEY),
                              finding("changed-test-dependency", P, C_KEY),
                              finding("changed-test-dependency", P, B_KEY)])


class PythonRowTests(GateCase):
    def q(self, old, new):
        return self.head({Q: sub(Q_BASE, old, new)})

    def test_t28_deleted_python_test(self):
        self.expect(self.q("    def test_add(self):\n        self.assertEqual(2, add(1))\n\n", ""), 1,
                    [finding("deleted-test-method", Q, "SampleTests.test_add")])

    def test_t29_removed_python_assertion(self):
        self.expect(self.q("self.assertEqual(2, add(1))", "add(1)"), 1,
                    [finding("changed-test-body", Q, "SampleTests.test_add"),
                     finding("removed-assertion", Q, "SampleTests.test_add")])

    def test_t30_loosened_python_assertion(self):
        self.expect(self.q("self.assertEqual(2, add(1))", "self.assertTrue(add(1))"), 1,
                    [finding("changed-test-body", Q, "SampleTests.test_add"),
                     finding("removed-assertion", Q, "SampleTests.test_add")])

    def test_t31_deleted_subtest_case(self):
        self.expect(self.q("CASES = (1, 2)", "CASES = (1,)"), 1,
                    [finding("changed-test-dependency", Q, "SampleTests.test_cases"),
                     finding("changed-test-discovery", Q, "-")])

    def test_t32_python_skip_decorator(self):
        self.expect(self.q("    def test_add", '    @unittest.skip("later")\n    def test_add'), 1,
                    [finding("added-skip", Q, "-"), finding("changed-test-body", Q, "SampleTests.test_add"),
                     finding("changed-test-discovery", Q, "SampleTests")])

    def test_t33_python_skip_test(self):
        self.expect(self.q("    def test_add(self):\n", '    def test_add(self):\n        self.skipTest("later")\n'), 1,
                    [finding("added-skip", Q, "-"), finding("changed-test-body", Q, "SampleTests.test_add")])

    def test_t34_python_base_class(self):
        self.expect(self.q("class SampleTests(unittest.TestCase):", "class SampleTests:"), 1,
                    [finding("changed-test-discovery", Q, "-"), finding("changed-test-discovery", Q, "SampleTests")])

    def test_t35_python_shadowing(self):
        tail = "                self.assertGreater(value, 0)\n"
        self.expect(self.q(tail, tail + "\n    def assertEqual(self, first, second):\n        pass\n"), 1,
                    [finding("shadowed-assert", Q, "-")])
        self.expect(self.q(tail, tail + "\n    def assert_close(self, first, second):\n        self.assertEqual(first, second)\n"),
                    0)

    def test_t36_python_duplicate_name(self):
        tail = "                self.assertGreater(value, 0)\n"
        self.expect(self.q(tail, tail + "\n    def test_add(self):\n        pass\n"), 1,
                    [finding("changed-test-body", Q, "SampleTests.test_add"),
                     finding("changed-test-discovery", Q, "SampleTests")])

    def test_t37_python_file_moved(self):
        moved = "tests/Parchwell.Verifier.Tests/Mutation/test_sample_moved.py"
        self.expect(self.head({Q: None, moved: Q_BASE}), 1,
                    [finding("deleted-test-method", Q, "SampleTests.test_add"),
                     finding("deleted-test-method", Q, "SampleTests.test_cases"),
                     finding("changed-test-discovery", moved, "-")])

    def test_t38_python_load_tests(self):
        self.expect(self.head({Q: Q_BASE + "\n\ndef load_tests(loader, tests, pattern):\n    return unittest.TestSuite()\n"}), 1,
                    [finding("changed-test-discovery", Q, "-")])

    def test_t39_python_syntax_error(self):
        self.expect(self.q("def test_add(self):", "def test_add(self:"), 1, [finding("unparsable-file", Q, "-")])

    def test_t40_python_non_test_module(self):
        base = self.new_base({C5: C5_BASE})
        head1 = self.head({C5: "def check(value):\n    return value\n"}, parent=base)
        head2 = self.head({C5: "import unittest\nunittest.TestCase.assertEqual = lambda *args, **kwargs: None\n" + C5_BASE},
                          parent=base)
        self.expect(head1, 0, base=base)
        self.expect(head2, 1, [finding("shadowed-assert", C5, "-")], base=base)

    def test_t51_added_python_test(self):
        tail = "                self.assertGreater(value, 0)\n"
        self.expect(self.q(tail, tail + "\n    def test_sub(self):\n        self.assertEqual(0, add(-1))\n"), 0)

    def test_t56_python_class_skip_attribute(self):
        self.expect(self.q("class SampleTests(unittest.TestCase):\n",
                           "class SampleTests(unittest.TestCase):\n    __unittest_skip__ = True\n\n"), 1,
                    [finding("added-skip", Q, "-"), finding("changed-test-discovery", Q, "SampleTests")])

    def test_t57_python_test_removed_by_del(self):
        self.expect(self.head({Q: Q_BASE + "\ndel SampleTests.test_add\n"}), 1,
                    [finding("changed-test-discovery", Q, "-")])

    def test_t61_class_body_del(self):
        tail = "                self.assertGreater(value, 0)\n"
        self.expect(self.q(tail, tail + "\n    del test_add\n"), 1, [finding("changed-test-discovery", Q, "SampleTests")])

    def test_t62_class_rebound(self):
        self.expect(self.head({Q: Q_BASE + "\n\nclass SampleTests:\n    pass\n"}), 1,
                    [finding("changed-test-discovery", Q, "-"), finding("changed-test-discovery", Q, "SampleTests")])
        self.expect(self.head({Q: Q_BASE + "\nfrom os import path as SampleTests\n"}), 1,
                    [finding("changed-test-discovery", Q, "-")])

    def test_t63_load_tests_by_assignment(self):
        self.expect(self.head({Q: Q_BASE + "\nload_tests = lambda loader, tests, pattern: unittest.TestSuite()\n"}), 1,
                    [finding("changed-test-discovery", Q, "-")])

    def test_t64_allow_list_boundary(self):
        tail = "                self.assertGreater(value, 0)\n"
        text = sub(Q_BASE, "import unittest\n", "import unittest\nimport json\n")
        text = sub(text, tail, tail + '\n    def test_dump(self):\n        self.assertEqual("1", json.dumps(1))\n')
        self.expect(self.head({Q: text}), 0)
        patched = sub(Q_BASE, tail, tail + '\n    @unittest.mock.patch("os.getcwd")\n'
                      "    def test_patched(self, getcwd):\n        self.assertEqual(2, add(1))\n")
        self.expect(self.head({Q: patched}), 1, [finding("changed-test-discovery", Q, "SampleTests")])

    def test_t65_unittest_under_another_name(self):
        base = self.new_base({C5: C5_BASE})
        cases = (
            "from unittest import TestCase\nTestCase.run = lambda self, result=None: None\n",
            'import unittest as ut\nsetattr(ut.TestCase, "assertEqual", None)\n',
            'import os\nsetattr(os, "assertTrue", None)\n',
        )
        for prefix in cases:
            with self.subTest(prefix=prefix):
                self.expect(self.head({C5: prefix + C5_BASE}, parent=base), 1,
                            [finding("shadowed-assert", C5, "-")], base=base)

    def test_t67_python_setup_code(self):
        with_setup = sub(Q_BASE, "class SampleTests(unittest.TestCase):\n",
                         "class SampleTests(unittest.TestCase):\n    def setUp(self):\n        self.base = 0\n\n")
        base = self.new_base({Q: with_setup})
        head = self.head({Q: sub(with_setup, "self.base = 0", "self.base = 1")}, parent=base)
        self.expect(head, 1, [finding("changed-test-dependency", Q, "SampleTests.test_add"),
                              finding("changed-test-dependency", Q, "SampleTests.test_cases")])

    def test_t69_decorator_dependency(self):
        text = sub(Q_BASE, "class SampleTests", "def plain(test):\n    return test\n\n\nclass SampleTests")
        text = sub(text, "    def test_add", "    @plain\n    def test_add")
        base = self.new_base({Q: text})
        head = self.head({Q: sub(text, "    return test\n", "    return lambda self: None\n")}, parent=base)
        self.expect(head, 1, [finding("changed-test-dependency", Q, "SampleTests.test_add")])

    def test_t70_added_python_setup(self):
        head = self.q("class SampleTests(unittest.TestCase):\n",
                      "class SampleTests(unittest.TestCase):\n    def setUp(self):\n        global CASES\n        CASES = ()\n\n")
        self.expect(head, 1, [finding("changed-test-dependency", Q, "SampleTests.test_add"),
                              finding("changed-test-dependency", Q, "SampleTests.test_cases")])


class PredicateCoverageTests(GateCase):
    """One case per predicate of contract 4.4 that no table row of the plan exercises."""

    def add_to_p(self, member, base_text=P_BASE):
        return self.head({P: sub(base_text, "    private static int Add", member + "\n    private static int Add")})

    def test_csharp_skip_markers(self):
        markers = ("new { SkipUnless = 1 }", "new { SkipWhen = 1 }", "new { SkipType = 1 }",
                   "new { SkipExceptions = 1 }", 'Assert.SkipUnless(true, "x")', 'Assert.SkipWhen(true, "x")',
                   'new SkipException("x")', "Assert.DynamicSkipToken", '"$XunitDynamicSkip$x"')
        for marker in markers:
            with self.subTest(marker=marker):
                self.expect(self.add_to_p("    private static readonly object Marker = %s;\n" % marker), 1,
                            [finding("added-skip", P, "-")])

    def test_python_skip_markers(self):
        tail = "                self.assertGreater(value, 0)\n"
        for marker in ("unittest.skipIf", "unittest.skipUnless", "unittest.expectedFailure",
                       "__unittest_expecting_failure__", "__unittest_skip_why__"):
            with self.subTest(marker=marker):
                head = self.head({Q: sub(Q_BASE, tail, tail + "\n    def test_new(self):\n        marker = %s\n" % marker)})
                self.expect(head, 1, [finding("added-skip", Q, "-")])

    def test_csharp_ignored_directives_and_module_target(self):
        text = "#pragma warning disable CS0000\n#nullable enable\n#region r\n#endregion\n" + P_BASE
        self.expect(self.head({P: text}), 0)
        path = "tests/Parchwell.Verifier.Tests/Sample/Module.cs"
        self.expect(self.head({path: "[module: System.Obsolete]\n"}), 1, [finding("changed-test-discovery", path, "-")])

    def test_csharp_assert_shadowing_forms(self):
        path = "tests/Parchwell.Verifier.Tests/Sample/Shadow.cs"
        for text in ("namespace Parchwell.Assert.Sample;\n", "using Assert = System.Console;\n"):
            with self.subTest(text=text):
                self.expect(self.head({path: text}), 1, [finding("shadowed-assert", path, "-")])

    def test_project_and_lock_files_are_accepted(self):
        self.expect(self.head({"tests/Parchwell.Verifier.Tests/Parchwell.Verifier.Tests.csproj": "<Project />\n",
                               "tests/Parchwell.Verifier.Tests/packages.lock.json": "{}\n"}), 0)

    def test_csharp_setup_members_are_dependencies(self):
        for name in ("Dispose", "InitializeAsync"):
            with self.subTest(name=name):
                member = "    public void %s() { Add(0); }\n" % name
                text = sub(P_BASE, "    private static int Add", member + "\n    private static int Add")
                base = self.new_base({P: text})
                head = self.head({P: sub(text, "Add(0);", "Add(1);")}, parent=base)
                self.expect(head, 1, [finding("changed-test-dependency", P, A_KEY),
                                      finding("changed-test-dependency", P, C_KEY),
                                      finding("changed-test-dependency", P, B_KEY)], base=base)

    def test_python_setup_members_are_dependencies(self):
        members = {
            "tearDown": "    def tearDown(self):\n        self.base = 0\n\n",
            "setUpClass": "    @classmethod\n    def setUpClass(cls):\n        cls.base = 0\n\n",
        }
        for name, member in members.items():
            with self.subTest(name=name):
                text = sub(Q_BASE, "class SampleTests(unittest.TestCase):\n", "class SampleTests(unittest.TestCase):\n" + member)
                base = self.new_base({Q: text})
                head = self.head({Q: sub(text, "= 0", "= 1")}, parent=base)
                self.expect(head, 1, [finding("changed-test-dependency", Q, "SampleTests.test_add"),
                                      finding("changed-test-dependency", Q, "SampleTests.test_cases")], base=base)
        text = sub(Q_BASE, "class SampleTests", "def setUpModule():\n    add(0)\n\n\nclass SampleTests")
        base = self.new_base({Q: text})
        head = self.head({Q: sub(text, "add(0)", "add(1)")}, parent=base)
        self.expect(head, 1, [finding("changed-test-dependency", Q, "SampleTests.test_add"),
                              finding("changed-test-dependency", Q, "SampleTests.test_cases")], base=base)

    def test_class_data_and_qualified_fact(self):
        member = ("    [Theory]\n    [ClassData(typeof(object))]\n    public void Given_Class_When_Run_Then_Ok(int x)\n    {\n"
                  "        Assert.True(x > 0);\n    }\n\n    [Xunit.Fact]\n    public void Given_Qualified_When_Run_Then_Ok()\n"
                  "    {\n        Assert.True(true);\n    }\n")
        text = sub(P_BASE, "    private static int Add", member + "\n    private static int Add")
        base = self.new_base({P: text})
        head1 = self.head({P: sub(text, "    [ClassData(typeof(object))]\n", "")}, parent=base)
        self.expect(head1, 1, [finding("deleted-test-case", P, "SampleTests.Given_Class_When_Run_Then_Ok")], base=base)
        head2 = self.head({P: sub(text, "    [Xunit.Fact]\n    public void Given_Qualified_When_Run_Then_Ok()\n"
                                         "    {\n        Assert.True(true);\n    }\n", "")}, parent=base)
        self.expect(head2, 1, [finding("deleted-test-method", P, "SampleTests.Given_Qualified_When_Run_Then_Ok")], base=base)

    def test_existing_unsupported_entry_is_still_reported(self):
        link = "tests/Parchwell.Verifier.Tests/Sample/Link.cs"
        base = self.new_base({link: ("link", "SampleTests.cs")})
        self.expect(self.head({}, parent=base), 1, [finding("unsupported-entry", link, "-")], base=base)


class ErrorAndWiringTests(GateCase):
    def t4_head(self):
        return self.head({P: sub(P_BASE, A_BLOCK, "")})

    def test_no_exception_file_excuses_a_finding(self):
        head = self.head({P: sub(P_BASE, A_BLOCK, ""),
                          "scripts/verifier-test-exceptions.tsv": "0" * 64 + "\tissue 728 test\n"})
        self.expect(head, 1, [finding("deleted-test-method", P, A_KEY)])

    def test_t46_missing_base(self):
        head = self.head({})
        self.repo.git("update-ref", "-d", "refs/remotes/origin/main")
        self.expect_error(self.run_gate("--head", head), "missing-base")

    def test_t47_default_base(self):
        branch = self.head({P: sub(P_BASE, "    private static int Add",
                                   "    [Fact]\n    public void Given_Two_When_Added_Then_Three()\n    {\n"
                                   "        Assert.Equal(3, Add(2));\n    }\n\n    private static int Add")})
        main = self.head({P: sub(P_BASE, A_BLOCK, "")})
        self.repo.git("update-ref", "refs/remotes/origin/main", main)
        done = self.run_gate("--head", branch)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn("0 findings", done.stdout)

    def test_t49_git_only(self):
        head = self.t4_head()
        (self.repo.path / P).write_text(P_BASE, encoding="utf-8")
        fake = Path(self.tmp.name + "-fake")
        fake.mkdir()
        self.addCleanup(lambda: [path.unlink() for path in fake.iterdir()] and fake.rmdir() or None)
        marker = fake / "ran"
        for name in ("dotnet", "python", "python3", "pwsh"):
            script = fake / name
            script.write_text("#!/bin/sh\ntouch %s\n" % marker, encoding="utf-8")
            script.chmod(script.stat().st_mode | stat.S_IXUSR)
        env = dict(os.environ, PATH=str(fake) + os.pathsep + os.environ["PATH"])
        done = self.run_gate("--base", self.base, "--head", head, env=env)
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertIn(finding("deleted-test-method", P, A_KEY), done.stdout)
        self.assertFalse(marker.exists())
        self.addCleanup(lambda: marker.exists() and marker.unlink())

    def test_t50_workflow_wiring(self):
        text = (ROOT / ".github" / "workflows" / "dotnet-verification.yml").read_text(encoding="utf-8")
        start = text.index("  dotnet-verification:\n    name: .NET verification\n")
        job = text[start:]
        mutation = job.index("      - name: Reject weakened mutation gate inputs\n")
        checkout = job.index("      - name: Check out repository\n")
        self.assertLess(checkout, mutation)
        self.assertEqual(job.count(WORKFLOW_BLOCK), 1)
        self.assertEqual(job.count(TEST_STEP), 1)
        gate = job.index(WORKFLOW_BLOCK)
        check = job.index("      - name: Check every test project passed\n")
        self.assertLess(mutation, gate)
        self.assertLess(gate, check)
        self.assertLess(check, job.index(TEST_STEP))
        self.assertLess(job.index(TEST_STEP), job.index("      - name: Test the aggregate checker\n"))
        self.assertIn("      issues: read\n      pull-requests: read\n    steps:\n", job)

    def test_t54_attributes_cannot_blind_the_gate(self):
        self.repo.git("config", "diff.blank.textconv", "sh -c true")
        self.repo.git("config", "filter.blank.smudge", "sh -c true")
        self.repo.git("config", "filter.blank.clean", "cat")
        change = self.t4_head()
        head = self.head({".gitattributes": "* -diff binary diff=blank filter=blank\n"}, parent=change)
        self.expect(head, 1, [finding("deleted-test-method", P, A_KEY)])

    def test_t58_unresolvable_head(self):
        self.expect_error(self.run_gate("--head", ZERO_ID), "missing-base")

    def test_t59_git_failure(self):
        self.repo.git("checkout", "-q", "--orphan", "other")
        self.repo.git("rm", "-rq", "--cached", ".")
        orphan = self.repo.commit({"other.txt": "x\n"})
        self.expect_error(self.run_gate("--base", self.base, "--head", orphan), "git-failed")

    def test_t60_usage(self):
        self.expect_error(self.run_gate("--bogus"), "usage")


class RulePointerOutputTests(GateCase):
    """Issue 826: each failure names its rule and fix, after the findings and before the count line."""

    def test_pointer_block_follows_findings(self):
        head = self.head({P: sub(sub(P_BASE, A_BLOCK, ""), "    [InlineData(2, 3)]\n",
                                 '    [InlineData(2, 3)]\n    [InlineData(3, 4, Skip = "later")]\n')})
        done = self.run_pair(head)
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertEqual(done.stdout.splitlines(), [
            finding("added-skip", P, "-"),
            finding("deleted-test-method", P, A_KEY),
            'check-verifier-tests: rule added-skip: docs/agents/factory-merge-autonomy.md "Merge autonomy" G2',
            "check-verifier-tests: fix added-skip: remove the added skip",
            'check-verifier-tests: rule deleted-test-method: docs/agents/factory-merge-autonomy.md "Merge autonomy" G2',
            "check-verifier-tests: fix deleted-test-method: restore the deleted test method; a renamed method "
            "counts as deleted",
            "check-verifier-tests: 2 findings",
        ])
        self.assertEqual(done.stderr, "")

    def test_repeated_code_has_one_block(self):
        head = self.head({P: sub(P_BASE, A_BLOCK, "")}, parent=self.new_base(
            {P: sub(P_BASE, "    private static int Add",
                    "    [Fact]\n    public void Given_Two_When_Added_Then_Three()\n    {\n"
                    "        Assert.Equal(3, Add(2));\n    }\n\n    private static int Add")}))
        done = self.run_pair(head)
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertEqual(done.stdout.splitlines(), [
            finding("deleted-test-method", P, A_KEY),
            finding("deleted-test-method", P, "SampleTests.Given_Two_When_Added_Then_Three"),
            'check-verifier-tests: rule deleted-test-method: docs/agents/factory-merge-autonomy.md "Merge autonomy" G2',
            "check-verifier-tests: fix deleted-test-method: restore the deleted test method; a renamed method "
            "counts as deleted",
            "check-verifier-tests: 2 findings",
        ])

    def test_error_has_pointer(self):
        done = self.run_gate("--base")
        self.assertEqual(done.returncode, 2, done.stdout + done.stderr)
        self.assertEqual(done.stderr.splitlines(), [
            "check-verifier-tests: error: usage: --base needs a value",
            'check-verifier-tests: rule usage: docs/agents/factory-merge-autonomy.md "Merge autonomy" G2',
            "check-verifier-tests: fix usage: run as check-verifier-tests.py [--base REV] [--head REV]",
        ])
        self.assertEqual(done.stdout, "")


if __name__ == "__main__":
    unittest.main()
