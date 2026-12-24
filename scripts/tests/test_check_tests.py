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
            ("public void Adds", "private void Adds", "changed-test-discovery", ADDS_KEY),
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


class DiscoveryTests(GateCase):
    def test_method_gains_abstract(self):
        base = self.commit_base({P: sub(P_BASE, "public class", "public abstract class")}, parent=self.base)
        head = sub(sub(P_BASE, "public class", "public abstract class"), "public void Adds()\n    {\n"
                   "        var total = 1 + 1;\n        Assert.Equal(2, total);\n    }",
                   "public abstract void Adds();")
        self.expect({P: head}, ("changed-test-discovery", P, ADDS_KEY), ("removed-assertion", P, ADDS_KEY),
                    base=base)

    def test_method_loses_public(self):
        self.expect(self.p("public void Adds", "void Adds"), ("changed-test-discovery", P, ADDS_KEY))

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
                 "unchecked-file", "unparsable-file", "unsupported-entry", "usage", "missing-base", "git-failed")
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
