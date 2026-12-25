"""Exercise scripts/check-tests.py, gate G5 of issue 841, against temporary git repositories.

Every test commits a base and a head into its own repository and runs the gate on
that pair. The repository helpers need only git, so the file runs on Linux and macOS.
"""
import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
GATE = ROOT / "scripts" / "check-tests.py"
PREFIX = "check-tests"
ZERO_ID = "0" * 40

PROJECTS = ("Parchwell.ArchitectureTests", "Parchwell.Enrichment.Tests", "Parchwell.Kafka.Tests",
            "Parchwell.LoadGen.Tests", "Parchwell.Scenarios.Tests")

P = "tests/Parchwell.LoadGen.Tests/Sample/SampleTests.cs"
ADDS = """    [Fact]
    public void Adds()
    {
        var total = 1 + 1;
        Assert.Equal(2, total);
    }
"""
POSITIVE = """    [Theory]
    [InlineData(1)]
    [InlineData(2)]
    public void Positive(int value)
    {
        Assert.True(value > 0);
    }
"""
P_BASE = "namespace Sample;\n\npublic class SampleTests\n{\n" + ADDS + "\n" + POSITIVE + "}\n"

H = "tests/Parchwell.LoadGen.Tests/Helpers/HelperTests.cs"
H_BASE = """namespace Helpers;

public class HelperTests
{
    [Fact]
    public void Uses()
    {
        CheckTotal(5);
        var found = Find(3);
        Outer(1);
        Log(found);
    }

    private static void CheckTotal(int value)
    {
        Assert.Equal(5, value);
    }

    private static int Find(int key)
    {
        Assert.True(key > 0);
        return key;
    }

    private static void Outer(int value) => CheckTotal(value);

    private static void Log(int value)
    {
    }
}
"""

S = "tests/Parchwell.Scenarios.Tests/Sources/SourceTests.cs"
S_BASE = """namespace Sources;

public class SourceTests
{
    private static readonly int[] Limits = [7];

    public static TheoryData<int, string> Rows => new()
    {
        { 1, "one" },
        { 2, "two" },
    };

    public static IEnumerable<object[]> Arrays => new[] { new object[] { 1 }, new object[] { 2 } };

    public static TheoryData<int> Short { get; } = new() { 1, 2 };

    public static int[] Expression => [1, 2];

    public static TheoryData<int> Wrapped => new(Limits);

    public static IEnumerable<object[]> Built()
    {
        yield return new object[] { 1 };
    }

    [Theory]
    [MemberData(nameof(Rows))]
    public void UsesRows(int number, string text) => Assert.NotNull(text);

    [Theory]
    [MemberData(nameof(Arrays))]
    public void UsesArrays(int number) => Assert.True(number > 0);

    [Theory]
    [MemberData(nameof(Short))]
    public void UsesShort(int number) => Assert.True(number > 0);

    [Theory]
    [MemberData(nameof(Expression))]
    public void UsesExpression(int number) => Assert.True(number > 0);

    [Theory]
    [MemberData(nameof(Wrapped))]
    public void UsesWrapped(int number) => Assert.True(number > 0);

    [Theory]
    [MemberData("Built")]
    public void UsesBuilt(int number) => Assert.True(number > 0);

    [Theory]
    [ClassData(typeof(Numbers))]
    public void UsesNumbers(int number) => Assert.True(number > 0);
}

public class Numbers : TheoryData<int>
{
    public Numbers()
    {
        Add(1);
        Add(2);
    }
}
"""

SHARED = "tests/Parchwell.Kafka.Tests/Sources/SharedCases.cs"
SHARED_BASE = """namespace Sources;

public abstract class SharedCases
{
    public static TheoryData<int> Inherited => new() { 1, 2 };

    public static TheoryData<int> Elsewhere => new() { 3, 4 };
}
"""
USER = "tests/Parchwell.Kafka.Tests/Sources/UserTests.cs"
USER_BASE = """namespace Sources;

public class UserTests : SharedCases
{
    [Theory]
    [MemberData(nameof(Inherited))]
    public void UsesInherited(int number) => Assert.True(number > 0);

    [Theory]
    [MemberData(nameof(SharedCases.Elsewhere), MemberType = typeof(SharedCases))]
    public void UsesElsewhere(int number) => Assert.True(number > 0);
}
"""

PY = "tests/Parchwell.Kafka.Tests/tools/test_tool.py"
PY_BASE = """import unittest

CASES = (1, 2)


class ToolTests(unittest.TestCase):
    def test_add(self):
        self.assertEqual(2, 1 + 1)

    def test_cases(self):
        for value in CASES:
            self.assertGreater(value, 0)
"""
PY_HELPER = "tests/Parchwell.Kafka.Tests/tools/checks.py"
PY_HELPER_BASE = "def check(value):\n    assert value > 0\n"

DATA = "tests/fixtures/sample.json"
VERIFICATION_DATA = "tests/verification-fixtures/sample.txt"
TERRAFORM = "tests/terraform/sample.tftest.hcl"
OTHER = "tests/Parchwell.Kafka.Tests/settings.json"
VERIFIER = "tests/Parchwell.Verifier.Tests/VerifierTests.cs"
PROJECT_FILE = "tests/Parchwell.Kafka.Tests/Parchwell.Kafka.Tests.csproj"

BASE_FILES = {
    P: P_BASE, H: H_BASE, S: S_BASE, SHARED: SHARED_BASE, USER: USER_BASE, PY: PY_BASE, PY_HELPER: PY_HELPER_BASE,
    DATA: "{}\n", VERIFICATION_DATA: "a\n", TERRAFORM: "run \"a\" {}\n", OTHER: "{}\n",
    VERIFIER: P_BASE, PROJECT_FILE: "<Project />\n",
}


def sub(text, old, new):
    """Replace one occurrence that must be there, so a test cannot pass on an unchanged file."""
    if text.count(old) != 1:
        raise AssertionError("%r occurs %d times" % (old, text.count(old)))
    return text.replace(old, new)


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

    def commit(self, files, parent=None):
        """Commit files on top of parent. None deletes a path and ("link", target) makes a symbolic link."""
        if parent is not None:
            self.git("checkout", "-q", "--detach", parent)
        for name, content in files.items():
            target = self.path / name
            if target.is_symlink() or target.exists():
                target.unlink()
            if content is None:
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            if isinstance(content, tuple):
                os.symlink(content[1], target)
            else:
                target.write_text(content, encoding="utf-8")
        self.git("add", "-A")
        self.git("commit", "-q", "--allow-empty", "-m", "c")
        return self.git("rev-parse", "HEAD")


class GateCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.repo = Repo(self.tmp.name)
        self.base = self.commit_base(BASE_FILES)

    def commit_base(self, files, parent=None):
        base = self.repo.commit(files, parent=parent)
        self.repo.git("update-ref", "refs/remotes/origin/main", base)
        return base

    def run_gate(self, *args):
        return subprocess.run((sys.executable, "-I", str(GATE)) + args, cwd=self.repo.path, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, text=True, check=False)

    def findings(self, files, base=None):
        """Run the gate on a change and return its finding lines as sorted (code, path, subject)."""
        base = base or self.base
        head = self.repo.commit(files, parent=base)
        done = self.run_gate("--base", base, "--head", head)
        lines = done.stdout.splitlines()
        found = []
        for line in lines:
            parts = line.split(": ")
            if len(parts) == 4 and not parts[1].startswith(("rule ", "fix ")):
                found.append(tuple(parts[1:]))
        self.assertEqual(done.stderr, "")
        self.assertEqual(lines[-1], "%s: %d findings" % (PREFIX, len(found)), done.stdout)
        self.assertEqual(done.returncode, 1 if found else 0, done.stdout)
        return sorted(found)

    def expect(self, files, *findings, base=None):
        self.assertEqual(self.findings(files, base), sorted(findings))

    def p(self, old, new):
        return {P: sub(P_BASE, old, new)}

    def h(self, old, new):
        return {H: sub(H_BASE, old, new)}

    def s(self, old, new):
        return {S: sub(S_BASE, old, new)}


ADDS_KEY = "SampleTests.Adds"
POSITIVE_KEY = "SampleTests.Positive"


class ReusedRuleTests(GateCase):
    def test_deleted_test(self):
        self.expect(self.p(ADDS, ""), ("deleted-test-method", P, ADDS_KEY))

    def test_deleted_file(self):
        self.expect({P: None}, ("deleted-test-method", P, ADDS_KEY), ("deleted-test-method", P, POSITIVE_KEY))

    def test_deleted_case(self):
        self.expect(self.p("    [InlineData(2)]\n", ""), ("deleted-test-case", P, POSITIVE_KEY))

    def test_changed_case(self):
        self.expect(self.p("InlineData(2)", "InlineData(3)"), ("deleted-test-case", P, POSITIVE_KEY))

    def test_removed_assertion(self):
        self.expect(self.p("Assert.Equal(2, total);", "_ = total;"), ("removed-assertion", P, ADDS_KEY))

    def test_changed_assertion(self):
        self.expect(self.p("Assert.Equal(2, total);", "Assert.True(total > 0);"), ("removed-assertion", P, ADDS_KEY))

    def test_added_skip(self):
        self.expect(self.p("[Fact]", "[Fact(Skip = \"later\")]"), ("added-skip", P, ADDS_KEY))

    def test_added_skip_in_body(self):
        self.expect(self.p("var total = 1 + 1;", "Assert.Skip(\"later\"); var total = 1 + 1;"),
                    ("added-skip", P, ADDS_KEY))

    def test_skip_outside_any_member(self):
        self.expect(self.p("public class SampleTests", "[Marker(Skip = \"x\")]\npublic class SampleTests"),
                    ("added-skip", P, "-"))

    def skipped_base(self):
        skipped = sub(P_BASE, "[Fact]", "[Fact(Skip = \"old\")]")
        return skipped, self.commit_base({P: skipped}, parent=self.base)

    def test_skip_moved_to_an_existing_test(self):
        skipped, base = self.skipped_base()
        head = sub(sub(skipped, "[Fact(Skip = \"old\")]", "[Fact]"), "[Theory]", "[Theory(Skip = \"new\")]")
        self.expect({P: head}, ("added-skip", P, POSITIVE_KEY), base=base)

    def test_skip_moved_to_a_new_test(self):
        skipped, base = self.skipped_base()
        head = sub(sub(skipped, "[Fact(Skip = \"old\")]", "[Fact]"), "    [Theory]",
                   "    [Fact(Skip = \"new\")]\n    public void Later() { }\n\n    [Theory]")
        self.expect({P: head}, ("added-skip", P, "SampleTests.Later"), base=base)

    def test_skip_moved_to_a_helper(self):
        skipped, base = self.skipped_base()
        head = sub(sub(skipped, "[Fact(Skip = \"old\")]", "[Fact]"), "    [Theory]",
                   "    private static void Stop() => Assert.Skip(\"new\");\n\n    [Theory]")
        self.expect({P: head}, ("added-skip", P, "SampleTests.Stop"), base=base)

    def test_class_header(self):
        self.expect(self.p("public class SampleTests", "public class SampleTests : Other"),
                    ("changed-test-discovery", P, "SampleTests"))

    def test_added_directive(self):
        self.expect(self.p(ADDS, "#if NEVER\n" + ADDS + "#endif\n"), ("changed-test-discovery", P, "-"))

    def test_added_assembly_attribute(self):
        self.expect(self.p("namespace Sample;", "[assembly: Marker]\nnamespace Sample;"),
                    ("changed-test-discovery", P, "-"))

    def test_shadowed_assert(self):
        self.expect(self.p("namespace Sample;\n", "namespace Sample;\nusing Assert = Other.Assert;\n"),
                    ("shadowed-assert", P, "-"))

    def test_added_global_using(self):
        self.expect(self.p("namespace Sample;\n", "global using System.Text;\nnamespace Sample;\n"),
                    ("shadowed-assert", P, "-"))
        path = "tests/Parchwell.Kafka.Tests/Usings.cs"
        self.expect({path: "global using System.Text;\n"}, ("shadowed-assert", path, "-"))

    def test_python_new_class_that_holds_more_than_methods(self):
        for label, held in (("docstring", '    """Doc."""\n'), ("class attribute", "    LIMIT = 1\n")):
            with self.subTest(label):
                added = ("\n\nclass MoreTests(unittest.TestCase):\n" + held +
                         "\n    def test_more(self):\n        self.assertTrue(True)\n")
                self.expect({PY: PY_BASE + added}, ("changed-test-discovery", PY, "MoreTests"))

    def test_python_statement_added_to_a_class_body(self):
        self.expect({PY: sub(PY_BASE, "    def test_add", "    LIMIT = 1\n\n    def test_add")},
                    ("changed-test-discovery", PY, "ToolTests"))

    def test_python_deleted_test(self):
        self.expect({PY: sub(PY_BASE, "    def test_add(self):\n        self.assertEqual(2, 1 + 1)\n\n", "")},
                    ("deleted-test-method", PY, "ToolTests.test_add"))

    def test_python_removed_assertion(self):
        self.expect({PY: sub(PY_BASE, "self.assertEqual(2, 1 + 1)", "pass")},
                    ("removed-assertion", PY, "ToolTests.test_add"))

    def test_python_changed_assertion(self):
        self.expect({PY: sub(PY_BASE, "self.assertEqual(2, 1 + 1)", "self.assertTrue(1 + 1)")},
                    ("removed-assertion", PY, "ToolTests.test_add"))

    def test_python_removed_assertion_in_a_helper_module(self):
        self.expect({PY_HELPER: sub(PY_HELPER_BASE, "assert value > 0", "pass")},
                    ("removed-assertion", PY_HELPER, "check"))

    def test_python_added_skip(self):
        self.expect({PY: sub(PY_BASE, "    def test_add", '    @unittest.skip("later")\n    def test_add')},
                    ("added-skip", PY, "ToolTests.test_add"), ("changed-test-discovery", PY, "ToolTests"))

    def test_python_skip_moved_between_tests(self):
        call = 'self.skipTest("x")'
        skipped = sub(PY_BASE, "        self.assertEqual(2", "        %s\n        self.assertEqual(2" % call)
        base = self.commit_base({PY: skipped}, parent=self.base)
        head = sub(sub(skipped, "        %s\n" % call, ""), "        for value",
                   "        %s\n        for value" % call)
        self.expect({PY: head}, ("added-skip", PY, "ToolTests.test_cases"), base=base)

    def test_python_class_line(self):
        self.expect({PY: sub(PY_BASE, "class ToolTests(unittest.TestCase):", "class ToolTests:")},
                    ("changed-test-discovery", PY, "-"), ("changed-test-discovery", PY, "ToolTests"))

    def test_python_module_code(self):
        self.expect({PY: sub(PY_BASE, "CASES = (1, 2)", "CASES = (1,)")}, ("changed-test-discovery", PY, "-"))

    def test_python_lost_test_name(self):
        self.expect({PY: sub(PY_BASE, "def test_add(self)", "def add(self)")},
                    ("deleted-test-method", PY, "ToolTests.test_add"))


class EveryProjectTests(GateCase):
    """SC-001: one example of each kind of weakening in each existing test project."""

    def test_each_kind_in_each_project(self):
        paths = {project: "tests/%s/Each/EachTests.cs" % project for project in PROJECTS}
        base = self.commit_base({path: P_BASE for path in paths.values()}, parent=self.base)
        kinds = (
            (ADDS, "", "deleted-test-method", ADDS_KEY),
            ("    [InlineData(2)]\n", "", "deleted-test-case", POSITIVE_KEY),
            ("InlineData(2)", "InlineData(3)", "deleted-test-case", POSITIVE_KEY),
            ("Assert.Equal(2, total);", "_ = total;", "removed-assertion", ADDS_KEY),
            ("Assert.Equal(2, total);", "Assert.NotNull(total);", "removed-assertion", ADDS_KEY),
            ("[Fact]", "[Fact(Skip = \"x\")]", "added-skip", ADDS_KEY),
            ("public void Adds", "public abstract void Adds", "changed-test-discovery", ADDS_KEY),
        )
        for project, path in paths.items():
            for old, new, code, subject in kinds:
                with self.subTest(project=project, code=code, new=new):
                    self.expect({path: sub(P_BASE, old, new)}, (code, path, subject), base=base)


class HelperTests(GateCase):
    uses = "HelperTests.Uses"

    def test_removed_call(self):
        self.expect(self.h("        CheckTotal(5);\n", ""), ("removed-assertion", H, self.uses))

    def test_changed_argument_of_a_helper_without_a_value(self):
        self.expect(self.h("CheckTotal(5);", "CheckTotal(4);"), ("removed-assertion", H, self.uses))

    def test_changed_argument_of_a_helper_with_a_value(self):
        self.expect(self.h("Find(3)", "Find(4)"))

    def test_removed_call_of_a_helper_with_a_value(self):
        self.expect(self.h("Find(3)", "3"), ("removed-assertion", H, self.uses))

    def test_helper_reached_through_a_helper(self):
        self.expect(self.h("        Outer(1);\n", ""), ("removed-assertion", H, self.uses))
        self.expect(self.h("Outer(1);", "Outer(2);"), ("removed-assertion", H, self.uses))

    def test_call_without_assertions_is_free(self):
        self.expect(self.h("        Log(found);\n", ""))

    def test_helper_in_another_file(self):
        other = "tests/Parchwell.LoadGen.Tests/Helpers/Shared.cs"
        base = self.commit_base({other: "static class Shared { public static void Verify(int v) "
                                        "{ Assert.True(v > 0); } }\n",
                                 H: sub(H_BASE, "Log(found);", "Shared.Verify(found);")}, parent=self.base)
        self.expect({H: sub(H_BASE, "Log(found);", "")}, ("removed-assertion", H, self.uses), base=base)

    def test_two_members_with_one_name(self):
        other = "tests/Parchwell.LoadGen.Tests/Helpers/Other.cs"
        base = self.commit_base({other: "static class Other { public static void Find(int v) { } }\n"},
                                parent=self.base)
        self.expect(self.h("Find(3)", "Find(4)"), ("removed-assertion", H, self.uses), base=base)

    def test_assert_named_helper_with_a_value(self):
        text = sub(sub(H_BASE, "Log(found);", "Assert.False(AssertPlatform(found));\n        AssertPlatform(1);"),
                   "    private static void Log",
                   "    private static bool AssertPlatform(int v)\n    {\n        Assert.True(v > 0);\n"
                   "        return false;\n    }\n\n    private static void Log")
        base = self.commit_base({H: text}, parent=self.base)
        self.expect({H: sub(text, "AssertPlatform(1);", "AssertPlatform(2);")}, base=base)
        self.expect({H: sub(text, "        AssertPlatform(1);\n", "")}, ("removed-assertion", H, self.uses),
                    base=base)

    def test_moved_helper(self):
        moved = "tests/Parchwell.LoadGen.Tests/Helpers/Moved.cs"
        helper = "    private static void CheckTotal(int value)\n    {\n        Assert.Equal(5, value);\n    }\n\n"
        self.expect({H: sub(H_BASE, helper, ""), moved: "class Moved\n{\n" + helper + "}\n"},
                    ("removed-assertion", H, "HelperTests.CheckTotal"))


class CaseSourceTests(GateCase):
    def source(self, name, old, new):
        self.expect(self.s(old, new), ("deleted-test-case", S, name))

    def test_removed_entry(self):
        self.source("Rows", '        { 2, "two" },\n', "")

    def test_changed_entry(self):
        self.source("Rows", '{ 2, "two" }', '{ 3, "two" }')

    def test_added_entry(self):
        self.expect(self.s('{ 2, "two" },', '{ 2, "two" },\n        { 3, "three" },'))
        self.expect(self.s("new object[] { 2 } }", "new object[] { 2 }, new object[] { 3 } }"))
        self.expect(self.s("= new() { 1, 2 };", "= new() { 1, 2, 3 };"))
        self.expect(self.s("=> [1, 2];", "=> [1, 2, 3];"))

    def test_removed_entry_in_each_list_form(self):
        self.source("Arrays", ", new object[] { 2 } }", " }")
        self.source("Short", "= new() { 1, 2 };", "= new() { 1 };")
        self.source("Expression", "=> [1, 2];", "=> [1];")

    def test_changed_text_around_a_list(self):
        self.source("Expression", "=> [1, 2];", "=> [1, 2].Where(value => value > 1).ToArray();")

    def test_source_without_a_list(self):
        self.source("Wrapped", "new(Limits)", "new(Limits[..0])")
        self.source("Built", "yield return new object[] { 1 };",
                    "yield return new object[] { 1 };\n        yield return new object[] { 2 };")

    def test_class_data(self):
        self.source("Numbers", "        Add(2);\n", "")

    def test_removed_source(self):
        self.source("Short", "    public static TheoryData<int> Short { get; } = new() { 1, 2 };\n", "")

    def test_inherited_source_in_its_own_file(self):
        self.expect({SHARED: sub(SHARED_BASE, "new() { 1, 2 }", "new() { 1 }")},
                    ("deleted-test-case", SHARED, "Inherited"))

    def test_source_named_through_member_type(self):
        self.expect({SHARED: sub(SHARED_BASE, "new() { 3, 4 }", "new() { 3 }")},
                    ("deleted-test-case", SHARED, "Elsewhere"))


class ClassDataTypeTests(GateCase):
    """The source class is the outer type's own name, however ClassData spells it."""

    path = "tests/Parchwell.Kafka.Tests/Sources/GenericTests.cs"
    source = "tests/Parchwell.Kafka.Tests/Sources/Rows.cs"
    rows = """namespace N;

public class Rows<T> : TheoryData<T>
{
    public Rows()
    {
        Add(default);
        Add(default(T));
    }
}
"""
    test = """namespace N;

public class GenericTests
{
    [Theory]
    [%s]
    public void Uses(int number) => Assert.True(number > 0);
}
"""
    spellings = ("Rows", "Rows<int>", "N.Rows", "N.Rows<int>", "global::N.Rows<int>", "Outer.Rows<A, B<C>>",
                 "Outer<int>.Rows", "Outer<int, string>.Rows", "Rows<(int, string)>", "Rows<int[]>",
                 "Rows<N.T?>")

    def test_each_spelling(self):
        for spelling in self.spellings:
            for attribute in ("ClassData(typeof(%s))", "ClassData<%s>", "ClassDataAttribute(typeof(%s))",
                              "ClassData(@class: typeof(%s))"):
                attribute %= spelling
                with self.subTest(attribute):
                    base = self.commit_base({self.path: self.test % attribute, self.source: self.rows},
                                            parent=self.base)
                    # A ClassData class is compared as a whole, so an added row is a finding too.
                    for new in ("", "        Add(default);\n        Add(default);\n"):
                        head = sub(self.rows, "        Add(default);\n", new)
                        self.expect({self.source: head}, ("deleted-test-case", self.source, "Rows"), base=base)

    def test_a_type_argument_is_not_the_source(self):
        other = "tests/Parchwell.Kafka.Tests/Sources/C.cs"
        text = "namespace N;\n\npublic class C\n{\n    public int Value => 1;\n}\n"
        base = self.commit_base({self.path: self.test % "ClassData(typeof(Rows<C>))", other: text},
                                parent=self.base)
        self.expect({other: sub(text, "=> 1", "=> 2")}, base=base)

    def test_spellings_that_do_not_compile(self):
        spec = importlib.util.spec_from_file_location("check_tests", GATE)
        gate = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(gate)
        for attribute, classes in (("ClassData(typeof Rows)", {"Rows"}), ("ClassData(typeof)", {"typeof"}),
                                   ("ClassData(typeof(Rows<*>))", {"Rows"}), ("ClassData(typeof(int * x))", {"int"}),
                                   ("ClassData(Rows)", {"Rows"}), ("ClassData<Rows>(typeof(Other))", {"Rows"})):
            with self.subTest(attribute):
                info = gate.CsFile((self.test % attribute).encode())
                self.assertEqual(gate.case_source_names([info])[1], classes)
        # A type argument list that does not close names no source, and nothing after it is read.
        info = gate.CsFile((self.test % "ClassData<Rows").encode())
        self.assertEqual(gate.case_source_names([info])[1] - {None}, set())


class BuildFileNameTests(GateCase):
    """G5 leaves to G4 the project and lock files that G4 takes as its own, and no other file."""

    folder = "tests/Parchwell.Kafka.Tests/"

    def test_files_that_g4_judges(self):
        for name in ("packages.lock.json", "Packages.Lock.JSON", "packages.linux-x64.lock.json",
                     "PACKAGES.a.b.LOCK.json", "Extra.csproj", "Extra.CSPROJ"):
            with self.subTest(name):
                self.expect({self.folder + name: "{}\n"})

    def test_other_files(self):
        for name in ("packages-lock.json", "my.packages.lock.json", "packages.lock.jsonc", "packages.lock",
                     "packagesXlock.json", "Extra.csproj.user", "Extra.sln"):
            with self.subTest(name):
                self.expect({self.folder + name: "{}\n"}, ("unchecked-file", self.folder + name, "-"))

    def test_loose_lock_file(self):
        self.expect({"tests/packages.a.lock.json": "{}\n"}, ("unchecked-file", "tests/packages.a.lock.json", "-"))

    def test_name_that_is_not_utf_8(self):
        spec = importlib.util.spec_from_file_location("check_tests", GATE)
        gate = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(gate)
        path = self.folder.encode() + b"data\xff.bin"
        found = gate.analyse({}, {path: ("100644", "blob", "a" * 40)}, [path]).items
        self.assertEqual(sorted(code for _, code, _ in found), ["unchecked-file", "unsupported-entry"])


class DiscoveryTests(GateCase):
    def test_method_gains_abstract(self):
        base = self.commit_base({P: sub(P_BASE, "public class", "public abstract class")}, parent=self.base)
        head = sub(sub(P_BASE, "public class", "public abstract class"), "public void Adds()\n    {\n"
                   "        var total = 1 + 1;\n        Assert.Equal(2, total);\n    }",
                   "public abstract void Adds();")
        self.expect({P: head}, ("changed-test-discovery", P, ADDS_KEY), ("removed-assertion", P, ADDS_KEY),
                    base=base)

    def test_method_that_loses_public_still_runs(self):
        for head in ("void Adds", "private void Adds", "internal void Adds"):
            with self.subTest(head):
                self.expect(self.p("public void Adds", head))

    def test_only_a_test_that_gains_abstract_is_a_finding(self):
        path = "tests/Parchwell.LoadGen.Tests/Sample/AbstractTests.cs"
        text = """namespace Sample;

public abstract class AbstractTests
{
    [Fact]
    public abstract void Declared();

    [Fact]
    public void Runs() => Assert.True(true);

    public void Help() { }

    public void Runs(int times) { }
}
"""
        base = self.commit_base({path: text}, parent=self.base)
        for label, old, new in (("not a test", "public void Help() { }", "public abstract void Help();"),
                                ("an overload of a test", "public void Runs(int times) { }",
                                 "public abstract void Runs(int times);"),
                                ("a test loses it", "public abstract void Declared();", "public void Declared() { }"),
                                ("a test keeps it", "public abstract void Declared();",
                                 "public abstract void Declared(); // unchanged")):
            with self.subTest(label):
                self.expect({path: sub(text, old, new)}, base=base)

    def test_class_gains_abstract(self):
        self.expect(self.p("public class", "public abstract class"), ("changed-test-discovery", P, "SampleTests"))

    def test_class_loses_public(self):
        self.expect(self.p("public class", "internal class"), ("changed-test-discovery", P, "SampleTests"))

    def test_another_part_of_a_test_class_gains_abstract(self):
        part = "tests/Parchwell.LoadGen.Tests/Sample/SampleTests.Part.cs"
        base = self.commit_base({P: sub(P_BASE, "public class", "public partial class"),
                                 part: "namespace Sample;\n\npublic partial class SampleTests { }\n"},
                                parent=self.base)
        self.expect({part: "namespace Sample;\n\npublic abstract partial class SampleTests { }\n"},
                    ("changed-test-discovery", part, "SampleTests"), base=base)


class PathClassTests(GateCase):
    def test_shared_data_and_terraform(self):
        for path, code in ((DATA, "changed-test-data"), (VERIFICATION_DATA, "changed-test-data"),
                           (TERRAFORM, "changed-terraform-test")):
            added = path.replace("sample", "added")
            with self.subTest(path=path):
                self.expect({path: "changed\n"}, (code, path, "-"))
                self.expect({path: None}, (code, path, "-"))
                self.expect({added: "new\n"})

    def test_loose_file(self):
        self.expect({"tests/loose.txt": "x\n"}, ("unchecked-file", "tests/loose.txt", "-"))

    def test_link_in_shared_data(self):
        link = "tests/fixtures/link.json"
        self.expect({link: ("link", "sample.json")}, ("unsupported-entry", link, "-"))

    def test_backslash_in_a_new_name(self):
        path = "tests/fixtures/a\\b.json"
        self.expect({path: "x\n"}, ("unsupported-entry", "tests/fixtures/a\\x5cb.json", "-"))

    def test_unknown_kind_of_file(self):
        added = "tests/Parchwell.Kafka.Tests/added.json"
        self.expect({added: "{}\n"}, ("unchecked-file", added, "-"))
        self.expect({OTHER: "[]\n"}, ("unchecked-file", OTHER, "-"))
        self.expect({OTHER: None}, ("unchecked-file", OTHER, "-"))


class EdgeCaseTests(GateCase):
    def test_renamed_test(self):
        self.expect(self.p("Adds()", "AddsTwo()"), ("deleted-test-method", P, ADDS_KEY))

    def test_moved_test(self):
        moved = "tests/Parchwell.Kafka.Tests/Moved/SampleTests.cs"
        self.expect({P: None, moved: P_BASE}, ("deleted-test-method", P, ADDS_KEY),
                    ("deleted-test-method", P, POSITIVE_KEY))

    def test_new_project_is_protected_by_the_next_change(self):
        path = "tests/Parchwell.New.Tests/SampleTests.cs"
        base = self.commit_base({path: P_BASE}, parent=self.base)
        self.expect({path: sub(P_BASE, ADDS, "")}, ("deleted-test-method", path, ADDS_KEY), base=base)

    def test_removed_project(self):
        self.expect({P: None, H: None}, ("deleted-test-method", P, ADDS_KEY),
                    ("deleted-test-method", P, POSITIVE_KEY), ("deleted-test-method", H, "HelperTests.Uses"),
                    ("removed-assertion", H, "HelperTests.CheckTotal"), ("removed-assertion", H, "HelperTests.Find"),
                    ("removed-assertion", H, "HelperTests.Outer"))

    def test_unreadable_csharp(self):
        self.expect(self.p("Assert.Equal(2, total);", "Assert.Equal(\"2, total);"), ("unparsable-file", P, "-"))

    def test_unreadable_csharp_that_the_change_leaves_alone(self):
        broken = "tests/Parchwell.LoadGen.Tests/Broken.cs"
        base = self.commit_base({broken: "class Broken { \n"}, parent=self.base)
        self.expect(self.p("1 + 1", "2 + 0"), ("unparsable-file", broken, "-"), base=base)

    def test_unreadable_python(self):
        self.expect({PY: sub(PY_BASE, "def test_add(self):", "def test_add(self:")}, ("unparsable-file", PY, "-"))

    def test_additions_that_need_hari(self):
        new = "tests/Parchwell.Kafka.Tests/NewTests.cs"
        plain = "public class NewTests\n{\n    [Fact]\n    public void Works() => Assert.True(true);\n}\n"
        existing = sub(P_BASE, "    [Theory]", "    [Fact]\n    public void Later() { }\n\n    [Theory]")
        cases = (
            ("skip", "added-skip", "[Fact(Skip = \"x\")]", ("NewTests.Works", "SampleTests.Later")),
            ("directive", "changed-test-discovery", "#if NEVER\n[Fact]\n#endif", ("-", "-")),
        )
        for label, code, fact, subjects in cases:
            with self.subTest(label=label, where="new file"):
                self.expect({new: sub(plain, "[Fact]", fact)}, (code, new, subjects[0]))
            with self.subTest(label=label, where="existing file"):
                head = sub(existing, "[Fact]\n    public void Later", fact + "\n    public void Later")
                self.expect({P: head}, (code, P, subjects[1]))
        for label, code, line in (("assembly", "changed-test-discovery", "[assembly: Marker]\n"),
                                  ("shadow", "shadowed-assert", "using Assert = Other.Assert;\n")):
            with self.subTest(label=label, where="new file"):
                self.expect({new: line + plain}, (code, new, "-"))
            with self.subTest(label=label, where="existing file"):
                self.expect({P: line + existing}, (code, P, "-"))

    def expect_error(self, done, code):
        self.assertEqual(done.returncode, 2, done.stdout + done.stderr)
        self.assertEqual(done.stdout, "")
        lines = done.stderr.splitlines()
        self.assertTrue(lines[0].startswith("%s: error: %s: " % (PREFIX, code)), done.stderr)
        self.assertEqual(len(lines), 3, done.stderr)
        self.assertTrue(lines[1].startswith("%s: rule %s: " % (PREFIX, code)), done.stderr)
        self.assertTrue(lines[2].startswith("%s: fix %s: " % (PREFIX, code)), done.stderr)

    def test_usage_error(self):
        self.expect_error(self.run_gate("--bogus"), "usage")

    def test_missing_base_error(self):
        self.expect_error(self.run_gate("--head", ZERO_ID), "missing-base")

    def test_git_failure_error(self):
        self.repo.git("checkout", "-q", "--orphan", "other")
        self.repo.git("rm", "-rq", "--cached", ".")
        orphan = self.repo.commit({"other.txt": "x\n"})
        self.expect_error(self.run_gate("--base", self.base, "--head", orphan), "git-failed")


class HelperRecognitionTests(GateCase):
    """Which calls make their caller a checking helper."""

    path = "tests/Parchwell.LoadGen.Tests/Helpers/RecognitionTests.cs"
    text = """namespace Helpers;

public class RecognitionTests
{
    [Fact]
    public void Uses()
    {
        var fixture = new Fixture();
        fixture.VerifyDone();
        Store(1);
        ViaThis();
        ViaBase();
        ViaType();
        ViaQualifiedType();
        ViaGenericType();
        ViaObject();
        ViaNew();
    }

    private void Store(int value) => list.Add(value);

    private void ViaThis() => this.Deep();

    private void ViaBase() => base.Deep();

    private void ViaType() => Fixture.Deep();

    private void ViaQualifiedType() => Helpers.Fixture.Deep();

    private void ViaGenericType() => Box<(int, int)>.Deep();

    private void ViaObject() => other.Deep();

    private void ViaNew() => Use(new Fixture.Checked(), new Checked());

    private void Deep() => Assert.True(true);
}

public class Fixture
{
    public void VerifyDone() => Assert.True(true);

    public void Add(int value) => Assert.True(value > 0);

    public class Checked
    {
        public Checked() => Assert.True(true);
    }
}

public class Box<T>
{
}
"""
    key = "RecognitionTests.Uses"

    def removed(self, call):
        base = self.commit_base({self.path: self.text}, parent=self.base)
        return self.findings({self.path: sub(self.text, "        %s\n" % call, "")}, base)

    def test_removed_call_on_an_object_is_still_a_finding(self):
        self.assertEqual(self.removed("fixture.VerifyDone();"), [("removed-assertion", self.path, self.key)])

    def test_call_that_shares_a_name_does_not_make_a_helper(self):
        self.assertEqual(self.removed("Store(1);"), [])

    def test_unqualified_this_base_and_static_calls_make_a_helper(self):
        for call in ("ViaThis();", "ViaBase();", "ViaType();", "ViaQualifiedType();", "ViaGenericType();"):
            with self.subTest(call=call):
                self.assertEqual(self.removed(call), [("removed-assertion", self.path, self.key)])

    def test_call_on_another_object_and_new_do_not_make_a_helper(self):
        for call in ("ViaObject();", "ViaNew();"):
            with self.subTest(call=call):
                self.assertEqual(self.removed(call), [])


class AwaitTests(GateCase):
    path = "tests/Parchwell.LoadGen.Tests/Helpers/AwaitTests.cs"
    text = """namespace Helpers;

public class AwaitTests
{
    [Fact]
    public async Task Uses()
    {
        await Assert.ThrowsAsync<global::System.Exception>(() => Run());
        await CheckAsync();
        await fixture.CheckAsync();
        await this.fixtures[0]?.Inner().CheckAsync();
        await new Fixture().CheckAsync();
        await AssertDoneAsync(1);
        var count = await CountAsync(1);
        _ = Assert.ThrowsAsync<Other>(() => Run());
        _ = CheckAsync();
    }

    private static async Task CheckAsync() => Assert.True(true);

    private static async Task AssertDoneAsync(int value) => Assert.True(value > 0);

    private static async Task<int> CountAsync(int value)
    {
        Assert.True(value > 0);
        return value;
    }
}
"""
    key = "AwaitTests.Uses"

    def change(self, old, new):
        base = self.commit_base({self.path: self.text}, parent=self.base)
        return self.findings({self.path: sub(self.text, old, new)}, base)

    def test_lost_await(self):
        cases = (
            ("await Assert.ThrowsAsync<global", "_ = Assert.ThrowsAsync<global"),
            ("        await CheckAsync();", "        _ = CheckAsync();"),
            ("await fixture.CheckAsync", "_ = fixture.CheckAsync"),
            ("await this.fixtures", "_ = this.fixtures"),
            ("await new Fixture().CheckAsync", "_ = new Fixture().CheckAsync"),
            ("await AssertDoneAsync(1)", "_ = AssertDoneAsync(1)"),
            ("await CountAsync(1)", "CountAsync(1)"),
        )
        for old, new in cases:
            with self.subTest(old=old):
                self.assertEqual(self.change(old, new), [("removed-assertion", self.path, self.key)])

    def test_added_await(self):
        for old, new in (("_ = Assert.ThrowsAsync<Other>", "await Assert.ThrowsAsync<Other>"),
                         ("_ = CheckAsync();", "await CheckAsync();")):
            with self.subTest(old=old):
                self.assertEqual(self.change(old, new), [])


class TupleReturnTests(GateCase):
    path = "tests/Parchwell.LoadGen.Tests/Helpers/TupleTests.cs"
    text = """namespace Helpers;

public class TupleTests
{
    [Fact]
    public void Uses()
    {
        var (first, second) = Execute(1);
        var made = Create();
    }

    private static (int First, int Second) Execute(int value)
    {
        Assert.True(value > 0);
        return (value, value);
    }

    private static (int, int)[] Create() => [(1, 2)];
}
"""
    key = "TupleTests.Uses"

    def test_removed_call_of_a_tuple_returning_helper(self):
        base = self.commit_base({self.path: self.text}, parent=self.base)
        self.expect({self.path: sub(self.text, "Execute(1);\n", "(1, 1);\n")},
                    ("removed-assertion", self.path, self.key), base=base)

    def test_tuple_returning_members_are_named_after_themselves(self):
        base = self.commit_base({self.path: self.text}, parent=self.base)
        self.expect({self.path: sub(self.text, "Assert.True(value > 0);", "")},
                    ("removed-assertion", self.path, "TupleTests.Execute"), base=base)


def local_file(body, members=""):
    """A test class whose one test has the given body."""
    return ("namespace Helpers;\n\npublic class LocalTests\n{\n    [Fact]\n    public async Task Uses()\n    {\n"
            + body + "\n    }\n\n    private static void CheckTotal(int value) => Assert.Equal(5, value);\n\n"
            "    private static void Log(int value) { }\n" + members + "}\n")


class LocalFunctionTests(GateCase):
    """A call to a local function that holds an assertion counts inside the same member."""

    path = "tests/Parchwell.LoadGen.Tests/Helpers/LocalTests.cs"
    key = "LocalTests.Uses"

    def change(self, body, old, new, members=""):
        text = local_file(body, members)
        base = self.commit_base({self.path: text}, parent=self.base)
        return self.findings({self.path: sub(text, old, new)}, base)

    def flagged(self, body, old, new, members=""):
        self.assertEqual(self.change(body, old, new, members), [("removed-assertion", self.path, self.key)])

    def passes(self, body, old, new, members=""):
        self.assertEqual(self.change(body, old, new, members), [])

    def test_each_form_of_local_function(self):
        forms = {
            "block": "void Check(int v) { Assert.True(v > 0); }",
            "expression": "void Check(int v) => Assert.True(v > 0);",
            "expression with a statement lambda": "void Check(int v) => Run(() => { var a = v; Assert.True(a > 0); });",
            "static async": "static async Task Check(int v) { await Task.Yield(); Assert.True(v > 0); }",
            "generic return": "Task<int> Check(int v) { Assert.True(v > 0); return null; }",
            "array return": "int[] Check(int v) { Assert.True(v > 0); return []; }",
            "nullable return": "string? Check(int v) { Assert.True(v > 0); return null; }",
            "tuple return": "(int, int) Check(int v) { Assert.True(v > 0); return (v, v); }",
            "generic with a constraint": "void Check<T>(T v) where T : notnull { Assert.NotNull(v); }",
            "assert-named assertion": "void Check(int v) { AssertPositive(v); }",
            "assert-named function": "void AssertCheck(int v) { Assert.True(v > 0); }",
            "through a checking helper": "void Check(int v) { CheckTotal(v); }",
            "through a later local function": "void Check(int v) { Inner(v); }\n        void Inner(int v) { Assert.True(v > 0); }",
            "constraint and expression body": "void Check<T>(T v) where T : notnull => Assert.NotNull(v);",
        }
        for label, form in forms.items():
            name = "AssertCheck" if label == "assert-named function" else "Check"
            body = "        %s\n        %s(1);" % (form, name)
            with self.subTest(label):
                self.flagged(body, "        %s(1);" % name, "")

    def test_call_after_a_condition_is_a_call(self):
        self.flagged("        void Check() { Assert.True(true); }\n        if (ready) Check();\n        if (a) { }",
                     "if (ready) Check();", "")

    def test_void_compares_the_call_text(self):
        self.flagged("        void Check(int v) { Assert.True(v > 0); }\n        Check(1);", "Check(1)", "Check(2)")

    def test_value_compares_the_number_of_calls(self):
        for name in ("Check", "AssertCheck"):
            body = "        int %s(int v) { Assert.True(v > 0); return v; }\n        var a = %s(1);" % (name, name)
            with self.subTest(name):
                self.passes(body, "= %s(1)" % name, "= %s(2)" % name)
                self.flagged(body, "= %s(1)" % name, "= 1")

    def test_lost_await(self):
        self.flagged("        async Task Check() { Assert.True(true); }\n        await Check();",
                     "await Check();", "_ = Check();")

    def test_two_functions_with_one_name(self):
        body = ("        { int Check(int v) { Assert.True(v > 0); return v; } Check(1); }\n"
                "        { void Check(int v) { Assert.True(v > 0); } Check(2); }")
        self.flagged(body, "Check(2)", "Check(3)")

    def test_same_name_as_a_member_helper(self):
        body = "        int CheckTotal(int v) { Assert.True(v > 0); return v; }\n        CheckTotal(1);"
        self.flagged(body, "        CheckTotal(1);", "        CheckTotal(2);")

    def test_call_without_assertions_is_free(self):
        bodies = {
            "no check": "        void Check() { }\n        Check();\n        Assert.True(true);",
            "expression": "        int Check() => 1;\n        Check();\n        Assert.True(true);",
            "block then an assertion": "        void Check() { }\n        Assert.True(true);\n        Check();",
            "after an assertion": "        Assert.True(true);\n        void Check() { }\n        Check();",
            "calls a helper without checks": "        void Check() { Log(1); }\n        Check();",
            "calls a helper on another object": "        void Check() { other.CheckTotal(1); }\n        Check();",
            "framework Assert method": "        void Check() { Debug.Assert(true); }\n        Check();",
            "calls a namesake on another object": "        void Inner() { Assert.True(true); }\n"
                                                  "        void Check() { other.Inner(); }\n        Check();",
        }
        for label, body in bodies.items():
            with self.subTest(label):
                self.passes(body, "        Check();", "")

    def test_call_on_another_object_with_the_same_name_is_free(self):
        self.passes("        void Check() { Assert.True(true); }\n        other.Check();", "other.Check();", "")

    def test_the_declaration_is_not_a_call(self):
        for name in ("Check", "AssertCheck"):
            with self.subTest(name):
                self.passes("        void %s(int v) { Assert.True(true); }\n        %s(1);" % (name, name),
                            "void %s(int v)" % name, "void %s(int other)" % name)

    def test_the_test_method_is_not_its_own_local_function(self):
        self.passes("        Assert.True(true);\n        Uses(1);", "        Uses(1);", "",
                    members="    private static void Uses(int value) { }\n")

    def test_a_query_clause_is_not_a_constraint(self):
        body = ("        int[] Items() { Assert.True(true); return []; }\n"
                "        var q = from a in Items() where a > 0 select new { a };")
        self.flagged(body, "in Items()", "in Other()")

    def test_a_nested_conditional_is_not_a_constraint(self):
        body = ("        var v = a ? b ? Pick(1) : c : d;\n"
                "        if (ready) { Assert.True(true); }\n        Pick(2);")
        self.passes(body, "Pick(2);", "")

    def test_two_local_functions_keep_their_own_return_type(self):
        body = ("        int Count(int v) { Assert.True(v > 0); return v; }\n        var a = Count(1);\n"
                "        void Check() { Assert.True(true); }\n        Check();")
        self.passes(body, "Count(1)", "Count(2)")

    def test_one_name_in_two_members_of_one_key(self):
        void = "void Check(int v) { Assert.True(v > 0); } Check(1);"
        value = "int Check(int v) { Assert.True(v > 0); return v; } Check(2);"
        for label, first, second in (("void first", void, value), ("value first", value, void)):
            members = ("    private void Run(int a) { %s }\n    private void Run(string a) { %s }\n"
                       % (first, second))
            with self.subTest(label):
                self.assertEqual(self.change("", "Check(1);", "Check(3);", members),
                                 [("removed-assertion", self.path, "LocalTests.Run")])

    def test_assert_named_local_called_on_another_object(self):
        body = "        void AssertCheck(int v) { Assert.True(v > 0); }\n        other.AssertCheck(1);"
        self.flagged(body, "other.AssertCheck(1);", "")

    def test_assert_named_value_helper_that_is_awaited(self):
        body = ("        async Task<int> AssertCount(int v) { Assert.True(v > 0); return v; }\n"
                "        var a = await AssertCount(1);")
        self.passes(body, "await AssertCount(1)", "await AssertCount(2)")

    def test_declaration_of_an_assert_named_function_without_assertions(self):
        self.passes("        void AssertNothing(int v) { }\n        Assert.True(true);",
                    "AssertNothing(int v)", "AssertNothing(int other)")

    def test_parameter_of_a_member_helper_can_be_renamed(self):
        members = "    private static void Verify(int v) { Assert.True(true); }\n"
        self.passes("        Verify(1);", "Verify(int v)", "Verify(int other)", members=members)

    def test_statements_are_not_local_functions(self):
        """Each statement holds an assertion; a second use of its keyword must not count as a call."""
        check = "{ Assert.True(true); }"
        cases = {
            "if": ("if (a) if (b) " + check, "if (c) x();"),
            "for": ("if (a) for (;;) " + check, "for (;;) x();"),
            "foreach": ("if (a) foreach (var x in y) " + check, "foreach (var z in y) x();"),
            "while": ("if (a) while (b) " + check, "while (c) x();"),
            "switch": ("if (a) switch (b) { default: Assert.True(true); break; }", "switch (c) { }"),
            "using": ("if (a) using (b) " + check, "using (c) x();"),
            "lock": ("if (a) lock (b) " + check, "lock (c) x();"),
            "fixed": ("if (a) fixed (int* p = y) " + check, "fixed (int* r = y) x();"),
            "catch filter": ("try { } catch (Exception e) when (b) " + check,
                             "switch (p) { case 1 when (c): break; }"),
            "async lambda": ("var run = a ? async () => " + check + " : null;", "Run(async () => 1);"),
            "static lambda": ("var run = a ? static () => " + check + " : null;", "Run(static () => 1);"),
            "anonymous method": ("var run = a ? delegate () " + check + " : null;", "Run(delegate () { });"),
        }
        for label, (statement, other) in cases.items():
            with self.subTest(label):
                self.passes("        %s\n        %s" % (statement, other), other, "")

    def test_expressions_and_patterns_are_not_local_functions(self):
        """Each names something followed by a body; a call of that name elsewhere must not count."""
        arm = "var x = p switch { Point(1) => CheckTotal(1), _ => 0 };"
        cases = {
            "first arm": (arm, "Point"),
            "new": ("var x = new Box(1) { A = Assert.Single(y) };", "Box"),
            "is": ("var x = p is Point(1) { A: CheckTotal(1) };", "Point"),
            "case": ("switch (p) { case Point(1) { A: CheckTotal(1) }: break; }", "Point"),
            "not": ("var x = p is not Point(1) { A: CheckTotal(1) };", "Point"),
            "and": ("var x = p is Q and Point(1) { A: CheckTotal(1) };", "Point"),
            "or": ("var x = p is Q or Point(1) { A: CheckTotal(1) };", "Point"),
            "arm guard": ("var x = p switch { _ when Point(1) => CheckTotal(1), _ => 0 };", "Point"),
        }
        for label, (statement, name) in cases.items():
            with self.subTest(label):
                self.passes("        %s\n        %s(2);" % (statement, name), "%s(2);" % name, "")


class AssertNameTests(GateCase):
    """A member, parameter or local named Assert hides the assertion library."""

    def test_new_names(self):
        cases = {
            "property": (ADDS, "    private static Fake Assert => new();\n\n" + ADDS),
            "field": (ADDS, "    private static Fake Assert;\n\n" + ADDS),
            "auto property": (ADDS, "    private static Fake Assert { get; }\n\n" + ADDS),
            "method": (ADDS, "    private static void Assert() { }\n\n" + ADDS),
            "local": ("var total = 1 + 1;", "var Assert = new Fake();\n        var total = 1 + 1;"),
            "verbatim local": ("var total = 1 + 1;", "var @Assert = new Fake();\n        var total = 1 + 1;"),
            "parameter": ("Positive(int value)", "Positive(int value, Fake Assert)"),
            "lambda parameter": ("var total = 1 + 1;", "Run(Assert => 1);\n        var total = 1 + 1;"),
        }
        for label, (old, new) in cases.items():
            with self.subTest(label):
                self.expect(self.p(old, new), ("shadowed-assert", P, "-"))

    def test_new_file(self):
        path = "tests/Parchwell.LoadGen.Tests/Sample/Other.cs"
        self.expect({path: "class Other { private static Fake Assert; }\n"}, ("shadowed-assert", path, "-"))

    def test_uses_of_the_library_pass(self):
        for label, line in (("member of another type", "Debug.Assert(true);"),
                            ("nameof", "var n = nameof(Assert);"), ("typeof", "var t = typeof(Assert);"),
                            ("call", "Assert.True(true);")):
            with self.subTest(label):
                self.expect(self.p("var total = 1 + 1;", line + "\n        var total = 1 + 1;"))

    def test_a_name_that_was_there_already(self):
        text = sub(P_BASE, "var total = 1 + 1;", "var Assert = 0;\n        var total = 1 + 1;")
        base = self.commit_base({P: text}, parent=self.base)
        self.expect({P: sub(text, "1 + 1;", "2 + 0;")}, base=base)


class NamedMemberDataTests(GateCase):
    def test_member_name_argument(self):
        for argument in ('memberName: "Short"', "memberName: nameof(Short)"):
            with self.subTest(argument):
                text = sub(S_BASE, "[MemberData(nameof(Short))]", "[MemberData(%s)]" % argument)
                base = self.commit_base({S: text}, parent=self.base)
                self.expect({S: sub(text, "= new() { 1, 2 };", "= new() { 1 };")},
                            ("deleted-test-case", S, "Short"), base=base)


class ExplicitImplementationTests(GateCase):
    path = "tests/Parchwell.LoadGen.Tests/Helpers/ExplicitTests.cs"
    text = """namespace Helpers;

public class ExplicitTests : IC, IC<int>, IValue
{
    [Fact]
    public void Uses()
    {
        ((IC)this).Plain(1);
        ((IC)this).Global(1);
        ((IC<int>)this).Generic(1);
        ((IValue)this).Value(1);
    }

    void IC.Plain(int v) => Assert.True(v > 0);

    void global::Helpers.IC.Global(int v) => Assert.True(v > 0);

    void IC<int>.Generic(int v) => Assert.True(v > 0);

    Task<int> IValue.Value(int v)
    {
        Assert.True(v > 0);
        return null;
    }
}
"""

    def test_returns_nothing_is_read_through_the_interface_name(self):
        base = self.commit_base({self.path: self.text}, parent=self.base)
        for name in ("Plain", "Global", "Generic"):
            with self.subTest(name):
                self.expect({self.path: sub(self.text, "%s(1);" % name, "%s(2);" % name)},
                            ("removed-assertion", self.path, "ExplicitTests.Uses"), base=base)
        self.expect({self.path: sub(self.text, "Value(1);", "Value(2);")}, base=base)


class OrdinaryWorkTests(GateCase):
    """Work that weakens nothing passes (SC-002)."""

    def test_added_assertion_and_case(self):
        self.expect(self.p("Assert.Equal(2, total);", "Assert.Equal(2, total);\n        Assert.True(total > 0);"))
        self.expect(self.p("    [InlineData(2)]\n", "    [InlineData(2)]\n    [InlineData(3)]\n"))

    def test_new_test_in_each_project(self):
        paths = ["tests/%s/Each/EachTests.cs" % project for project in PROJECTS]
        base = self.commit_base({path: P_BASE for path in paths}, parent=self.base)
        later = "    [Fact]\n    public void Later()\n    {\n        Assert.True(true);\n    }\n\n    [Theory]"
        for path in paths:
            with self.subTest(path=path):
                self.expect({path: sub(P_BASE, "    [Theory]", later)}, base=base)

    def test_new_files_and_project(self):
        for path in ("tests/Parchwell.Kafka.Tests/NewTests.cs", "tests/Parchwell.New.Tests/NewTests.cs",
                     "tests/Parchwell.Kafka.Tests/NewSources.cs"):
            with self.subTest(path=path):
                self.expect({path: S_BASE})

    def test_new_python_tests(self):
        added = ('import unittest\nfrom unittest import mock\n\nCASES = (1,)\n\n\n'
                 '@mock.patch("os.sep", "/")\nclass NewTests(unittest.TestCase):\n    @mock.patch("os.sep", "/")\n'
                 '    def test_new(self, sep):\n        self.assertEqual("/", sep)\n\n\n'
                 'if __name__ == "__main__":\n    unittest.main()\n')
        self.expect({"tests/Parchwell.Kafka.Tests/tools/test_new.py": added})
        self.expect({PY: sub(PY_BASE, "    def test_cases", '    @unittest.mock.patch("os.sep", "/")\n'
                             "    def test_new(self, sep):\n        self.assertTrue(sep)\n\n    def test_cases")})

    def test_change_outside_tests_and_in_the_verifier(self):
        self.expect({"src/Program.cs": "class Program { }\n"})
        self.expect({VERIFIER: sub(P_BASE, ADDS, "")})
        self.expect({VERIFIER: None})

    def test_changed_project_file(self):
        self.expect({PROJECT_FILE: "<Project><ItemGroup /></Project>\n"})
        self.expect({"tests/Parchwell.Kafka.Tests/packages.lock.json": "{}\n"})

    def test_edits_that_keep_the_checks(self):
        unused = sub(P_BASE, "Assert.True(value > 0);", "var unused = 1;\n        Assert.True(value > 0);")
        base = self.commit_base({P: unused}, parent=self.base)
        cases = (
            ("renamed variable", "var unused = 1;", "var other = 1;"),
            ("setup value", "var total = 1 + 1;", "var total = 2 + 0;"),
            ("pragma", "public class SampleTests", "#pragma warning disable\npublic class SampleTests"),
            ("changed helper", "var unused = 1;", "var unused = 2;"),
        )
        for label, old, new in cases:
            with self.subTest(label):
                self.expect({P: sub(unused, old, new)}, base=base)
        self.expect(self.h("return key;", "return key + 1;"))

    def test_changed_tier_trait(self):
        traited = sub(P_BASE, "[Fact]", '[Fact]\n    [Trait("Tier", "Fast")]')
        base = self.commit_base({P: traited}, parent=self.base)
        self.expect({P: sub(traited, '"Fast"', '"Slow"')}, base=base)

    def test_renamed_variable_in_an_assertion_is_a_finding(self):
        """The exception Hari approved with the plan: from the text, a rename looks like a swap."""
        head = sub(sub(P_BASE, "var total", "var sum"), "Equal(2, total)", "Equal(2, sum)")
        self.expect({P: head}, ("removed-assertion", P, ADDS_KEY))


class ReturnedCase(GateCase):
    """One test class with a member under test and two checking helpers."""

    path = "tests/Parchwell.LoadGen.Tests/Helpers/ReturnedTests.cs"
    text = """namespace Helpers;

public class ReturnedTests
{
    [Fact]
    public void Placeholder() => Assert.True(true);

%s

    private static async Task CheckAsync() => Assert.True(true);

    private static async Task<int> CountAsync(int value)
    {
        Assert.True(value > 0);
        return value;
    }
}
"""
    key = "ReturnedTests.Uses"

    def change(self, old_member, new_member):
        base = self.commit_base({self.path: self.text % old_member}, parent=self.base)
        return self.findings({self.path: self.text % new_member}, base)

    def lost(self, old, new, key=None):
        self.assertEqual(self.change(old, new), [("removed-assertion", self.path, key or self.key)])

    def kept(self, old, new):
        self.assertEqual(self.change(old, new), [])

class ReturnedCheckTests(ReturnedCase):
    """A check that a task-returning function hands back counts like an awaited one."""

    def test_returned_then_dropped(self):
        dropped = "    public Task Uses() { _ = %s; return Task.CompletedTask; }"
        for label, head, call in (
                ("Task", "Task", "CheckAsync()"),
                ("ValueTask", "ValueTask", "CheckAsync()"),
                ("Task of a value", "Task<int>", "CountAsync(1)"),
                ("ValueTask of a value", "ValueTask<int>", "CountAsync(1)"),
                ("nested generic", "Task<List<int>>", "CountAsync(1)"),
                ("qualified type", "System.Threading.Tasks.Task", "CheckAsync()"),
                ("on an object", "Task", "fixture.CheckAsync()"),
                ("assertion", "Task", "Assert.ThrowsAsync<Exception>(() => Run())"),
                ("Assert method", "Task", "AssertDoneAsync()")):
            for body in ("=> %s;", "{ return %s; }"):
                with self.subTest(label, body=body):
                    self.lost("    public %s Uses() %s" % (head, body % call), dropped % call)

    def test_other_task_declarations(self):
        for label, declaration in (
                ("generic method", "public Task Uses<T>()"),
                ("constraint", "public Task Uses<T>() where T : new()"),
                ("explicit interface", "Task IRuns.Uses()"),
                ("generic interface", "Task IRuns<int>.Uses()"),
                ("property", "public Task Uses")):
            with self.subTest(label):
                key = "ReturnedTests.Uses"
                self.lost("    %s => CheckAsync();" % declaration,
                          "    %s => Drop(CheckAsync());" % declaration, key)

    def test_await_and_return_are_the_same_wait(self):
        forms = ("    public Task Uses() => CheckAsync();",
                 "    public Task Uses() { return CheckAsync(); }",
                 "    public async Task Uses() { await CheckAsync(); }",
                 "    public async Task Uses() => await CheckAsync();")
        for old in forms:
            for new in forms:
                with self.subTest(old=old, new=new):
                    self.kept(old, new)

    def test_local_function(self):
        member = "    public void Uses()\n    {\n        %s\n        Run(Start);\n    }"
        for body in ("Task Start() => CheckAsync();", "Task Start() { return CheckAsync(); }",
                     "static Task<int> Start() => CountAsync(1);"):
            call = "CountAsync(1)" if "Count" in body else "CheckAsync()"
            with self.subTest(body):
                self.lost(member % body, member % body.replace(call, "Drop(%s)" % call))

    def test_the_innermost_local_function_decides(self):
        member = ("    public %s Uses()\n    {\n        %s Outer()\n        {\n            %s Inner() => "
                  "CheckAsync();\n            return default;\n        }\n    }")
        # Only the inner function returns a task, so only it can hand the check back.
        self.lost(member % ("void", "int", "Task"),
                  (member % ("void", "int", "Task")).replace("=> CheckAsync()", "=> Drop(CheckAsync())"))
        self.kept(member % ("Task", "Task", "void"),
                  (member % ("Task", "Task", "void")).replace("=> CheckAsync();", "{ CheckAsync(); }"))

    def test_return_that_is_no_task(self):
        for label, old, new in (
                ("void arrow to block", "public void Uses() => Assert.Equal(1, Value);",
                 "public void Uses() { Assert.Equal(1, Value); }"),
                ("the item is returned", "public int Uses() { return Assert.Single(Items); }",
                 "public int Uses() { var item = Assert.Single(Items); return item; }"),
                ("async returns a result", "public async Task<int> Uses() { return Assert.Single(Items); }",
                 "public async Task<int> Uses() { var item = Assert.Single(Items); return item; }"),
                ("async arrow is a statement", "public async Task Uses() => Assert.True(true);",
                 "public async Task Uses() { Assert.True(true); }"),
                ("a lambda's arrow", "public Task Uses() => Run(() => CheckAsync());",
                 "public Task Uses() => Run(() => { CheckAsync(); });"),
                ("not the whole body", "public Task Uses() => Both(1, CheckAsync());",
                 "public Task Uses() => Both(2, CheckAsync());"),
                ("a field's lambda", "public Func<Task> Uses = () => CheckAsync();",
                 "public Func<Task> Uses = () => { CheckAsync(); };")):
            with self.subTest(label):
                self.kept("    " + old, "    " + new)
        for label, old, new in (("an async local function",
                                 "async Task<int> Start() { return Assert.Single(Items); }",
                                 "async Task<int> Start() { var item = Assert.Single(Items); return item; }"),):
            with self.subTest(label):
                member = "    public Task Uses()\n    {\n        %s\n        return Start();\n    }"
                self.kept(member % old, member % new)

    def test_the_local_function_that_holds_the_return_decides(self):
        for label, member in (
                ("one before", "    public Task Uses() { int Other() => 1; return CheckAsync(); }"),
                ("one after", "    public Task Uses() { return CheckAsync(); int Other() => 1; }")):
            with self.subTest(label):
                self.lost(member, member.replace("return CheckAsync()", "return Drop(CheckAsync())"))

    def test_default_value_in_the_parameters(self):
        member = "    public Task Uses(int n = 1) => CheckAsync();"
        self.lost(member, member.replace("=> CheckAsync()", "=> Drop(CheckAsync())"))

    def test_async_of_the_enclosing_member_is_not_read(self):
        member = ("    public async Task Uses()\n    {\n        Task Start() => CheckAsync();\n"
                  "        await Start();\n    }")
        self.lost(member, member.replace("=> CheckAsync()", "=> Drop(CheckAsync())"))

    def test_async_is_read_from_this_declaration_only(self):
        member = ("    public Task Uses()\n    {\n        Run(async () => 1);\n        Task Start() => CheckAsync();"
                  "\n        return Task.CompletedTask;\n    }")
        self.lost(member, member.replace("=> CheckAsync()", "=> Drop(CheckAsync())"))


class ReturnedInBlockTests(ReturnedCase):
    """Which "return", "=>" and "{" hand a check back to the caller."""

    local = "    public async Task Uses()\n    {\n        %s\n        await Start();\n    }"

    def in_local(self, old, new):
        return self.change(self.local % old, self.local % new)

    def test_local_function_block(self):
        finding = [("removed-assertion", self.path, self.key)]
        thrown = "Assert.ThrowsAsync<Exception>(() => Run())"
        for label, call, new in (
                ("helper dropped first", "CheckAsync()", "%s; return Task.CompletedTask;"),
                ("assertion dropped first", thrown, "%s; return Task.CompletedTask;"),
                ("discarded", "CheckAsync()", "_ = %s; return Task.CompletedTask;")):
            with self.subTest(label):
                self.assertEqual(self.in_local("Task Start() { return %s; }" % call,
                                               "Task Start() { %s }" % (new % call)), finding)
        value = "Task<int> Start(int v) { %sAssert.Equal(1, v); return Task.FromResult(v); }"
        other = "Task Start() { %sAssert.Equal(1, Value); return RunAsync(); }"
        for label, shape, added in (("setup in a value function", value, "calls++; "),
                                    ("setup line", other, "calls++; "),
                                    ("another assertion", other, "Assert.True(true); ")):
            with self.subTest(label):
                self.assertEqual(self.in_local(shape % "", shape % added), [])

    def test_parenthesised_receiver(self):
        call = "((IRuns)x).CheckAsync()"
        awaited = "    public async Task Uses() { await %s; }" % call
        returned = "    public Task Uses() { return %s; }" % call
        arrow = "    public Task Uses() => %s;" % call
        for old, new in ((awaited, returned), (returned, awaited), (awaited, arrow), (arrow, returned)):
            with self.subTest(old=old, new=new):
                self.kept(old, new)
        for old in (returned, arrow, awaited):
            with self.subTest(dropped=old):
                self.lost(old, "    public Task Uses() { _ = %s; return Task.CompletedTask; }" % call)

    def test_thrown_is_not_returned(self):
        self.kept("    public Task Uses() => throw ((IRuns)x).CheckAsync();",
                  "    public Task Uses() { throw ((IRuns)x).CheckAsync(); }")

    def test_member_with_no_name(self):
        indexer = "    public Task this[int i] { get { %s } }"
        self.kept(indexer % "return CheckAsync();", indexer % "calls++; return CheckAsync();")
        found = self.change(indexer % "return CheckAsync();", indexer % "return Task.CompletedTask;")
        self.assertEqual([code for code, _, _ in found], ["removed-assertion"])

    def test_return_in_a_lambda_block(self):
        item = "return Assert.Single(Items);"
        kept = "var i = Assert.Single(Items); return i;"
        for label, opening in (("lambda", "() =>"), ("async lambda", "async () =>"), ("static lambda", "static x =>"),
                               ("anonymous method", "delegate"), ("anonymous method with parameters",
                                                                  "delegate (int a)")):
            member = "    public Task Uses() { return Run(%s { %%s }); }" % opening
            with self.subTest(label):
                self.kept(member % item, member % kept)
            with self.subTest(label, place="in a local function"):
                local = "    public Task Uses() { Task Start() { return Run(%s { %%s }); } return Start(); }" % opening
                self.kept(local % item, local % kept)

    def test_local_function_inside_a_lambda_counts_by_its_own_type(self):
        for opening in ("() =>", "delegate"):
            member = ("    public void Uses() { Run(%s { Task Start() { return CheckAsync(); } return Start(); }); }"
                      % opening)
            with self.subTest(opening):
                self.lost(member, member.replace("return CheckAsync();", "CheckAsync(); return Task.CompletedTask;"))

    def test_lambda_block_beside_the_return(self):
        for label, member in (
                ("before", "    public Task Uses() { Run(() => { Go(); }); return CheckAsync(); }"),
                ("after", "    public Task Uses() { return CheckAsync(); Run(() => { Go(); }); }"),
                ("plain block", "    public Task Uses() { if (ready) { return CheckAsync(); } return null; }")):
            with self.subTest(label):
                self.lost(member, member.replace("return CheckAsync()", "return Drop(CheckAsync())"))


class TruncatedInputTests(unittest.TestCase):
    """The new readers stop at the end of a member, whatever the text holds there.

    The reader takes any text whose brackets balance, so these reach the bounds
    that C# which compiles may not.
    """

    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location("check_tests", GATE)
        cls.gate = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.gate)

    def read(self, text):
        info = self.gate.CsFile(text.encode())
        return info, info.members[-1]

    def locals_of(self, text):
        info, member = self.read(text)
        return [info.texts[index] for index, _, _ in info.local_functions(member)]

    def test_local_function_scans(self):
        for text, names in (("void M() T F()", []),
                            ("void M() T F() where", []),
                            ("void M() T F() where T : X", []),
                            ("void M() T F() => x", ["F"]),
                            ("void M() { foreach (var x in Where((a, i) => i)) { } }", [])):
            with self.subTest(text):
                self.assertEqual(self.locals_of(text), names)

    def test_return_type_scans(self):
        for text, declared in (("int x", 1), ("Check() ; void", 0), ("Check .", 0),
                               ("x > . Check() ; Task", 3), ("x . Check() ; y Task >", 2)):
            with self.subTest(text):
                info, _ = self.read(text)
                info.return_type_end(declared, 0)
                self.assertFalse(info.returns_nothing_at(declared, 0))
                self.assertFalse(info.returns_task(declared, 0))

    def test_last_token_as_a_name(self):
        info, member = self.read("int x")
        self.assertTrue(info.returns_nothing(member))
        self.assertIsNone(info.own_arrow(info.declaration(member), member["span"][1]))

    def test_generic_return_type_without_its_opener(self):
        info, _ = self.read("> F() ; y Task")
        self.assertFalse(info.returns_task(1, 0))

    def test_modifier_scan(self):
        info, _ = self.read("Task F()")
        self.assertTrue(info.returns_task(1, 0))
        info, _ = self.read("{ async } Task F()")
        self.assertTrue(info.returns_task(4, 0))

    def test_walk_back_from_a_call(self):
        for text, index in (("x > . F()", 3), ("F() await", 0)):
            with self.subTest(text):
                self.assertIsNone(self.read(text)[0].before_call(index, 0))

    def test_expression_body_search(self):
        for text in ("F { get => x }", "F = x => x", "F ; => x", "F [ = ] ( ; ) x"):
            with self.subTest(text):
                info = self.gate.CsFile(text.encode())
                self.assertIsNone(info.own_arrow(0, len(info.texts)))
        info = self.gate.CsFile(b"F [ = ] ( ; ) => x")
        self.assertEqual(info.own_arrow(0, len(info.texts)), 7)

    def test_a_call_that_nothing_can_wait_for(self):
        for label, text, index in (("nothing before it", "F()", 0), ("no declaration", "=> F()", 1),
                                   ("indexer", "Task this[int i] => F();", 7)):
            with self.subTest(label):
                info, member = self.read(text)
                self.assertEqual(info.texts[index], "F")
                self.assertFalse(info.waited_for(index, member, []))

    def test_block_after_an_own_arrow_is_not_a_lambda(self):
        """C# does not compile this. The declaration's own "=>" opens no lambda."""
        for text in ("Task M() => { return F(); }", "void M() { Task S() => { return F(); } }"):
            with self.subTest(text):
                info, member = self.read(text)
                index = info.texts.index("F")
                self.assertTrue(info.waited_for(index, member, list(info.local_functions(member))))

    def test_assert_at_either_end(self):
        for text, count in (("Assert ; x .", 1), ("Assert ; nameof", 1), ("nameof ( Assert )", 0), ("x Assert", 1)):
            with self.subTest(text):
                self.assertEqual(self.read(text)[0].assert_names(), count)


class InternalErrorTests(unittest.TestCase):
    def test_unexpected_exception_has_the_error_form(self):
        program = ("import importlib.util, sys\n"
                   "spec = importlib.util.spec_from_file_location('gate', sys.argv[1])\n"
                   "gate = importlib.util.module_from_spec(spec)\nspec.loader.exec_module(gate)\n"
                   "def broken(argv):\n    raise IndexError('list index\\nout of range \\u00e9')\n"
                   "gate.run = broken\nsys.exit(gate.main([]))\n")
        done = subprocess.run((sys.executable, "-I", "-c", program, str(GATE)), stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, text=True, check=False)
        lines = done.stderr.splitlines()
        self.assertEqual((done.returncode, done.stdout, len(lines)), (2, "", 3), done.stderr)
        self.assertEqual(lines[0], "check-tests: error: internal-error: IndexError: list index out of range \\xe9")
        self.assertTrue(lines[1].startswith("check-tests: rule internal-error: "), lines[1])
        self.assertTrue(lines[2].startswith("check-tests: fix internal-error: "), lines[2])


class OutputTests(GateCase):
    def test_whole_output_for_two_weakened_tests(self):
        head = sub(sub(P_BASE, "Assert.Equal(2, total);", "_ = total;"), "    [InlineData(2)]\n", "")
        done = self.run_gate("--base", self.base, "--head", self.repo.commit({P: head}, parent=self.base))
        rule = 'docs/agents/factory-merge-autonomy.md "Merge autonomy" G5'
        self.assertEqual(done.stdout.splitlines(), [
            "check-tests: deleted-test-case: %s: SampleTests.Positive" % P,
            "check-tests: removed-assertion: %s: SampleTests.Adds" % P,
            "check-tests: rule deleted-test-case: %s" % rule,
            "check-tests: fix deleted-test-case: restore the removed InlineData, MemberData or ClassData case",
            "check-tests: rule removed-assertion: %s" % rule,
            "check-tests: fix removed-assertion: restore the removed or loosened assertion",
            "check-tests: 2 findings",
        ])
        self.assertEqual((done.returncode, done.stderr), (1, ""))

    def test_every_code_has_a_rule_and_a_fix(self):
        spec = importlib.util.spec_from_file_location("check_tests", GATE)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        codes = ("deleted-test-method", "deleted-test-case", "removed-assertion", "added-skip",
                 "changed-test-discovery", "shadowed-assert", "changed-test-data", "changed-terraform-test",
                 "unchecked-file", "unparsable-file", "unsupported-entry", "usage", "missing-base", "git-failed",
                 "internal-error")
        self.assertEqual(sorted(module.RULE_POINTERS), sorted(codes))
        for code in codes:
            with self.subTest(code=code):
                lines = module.pointer_lines([code])
                self.assertEqual(len(lines), 2)
                self.assertTrue(lines[0].endswith('"Merge autonomy" G5'), lines[0])
                self.assertGreater(len(lines[1]), len("check-tests: fix %s: " % code))
                self.assertNotIn("Verifier", lines[1])
                self.assertNotIn("check-verifier-tests", lines[1])


if __name__ == "__main__":
    unittest.main()
