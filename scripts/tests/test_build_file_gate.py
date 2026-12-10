"""Tests for scripts/build-file-gate.py. Test IDs T1 to T29 are those of items/730/plan-build-file-gate.md section 6.

Each test but one builds a temporary git repository holding the plan's base fixture, commits one head change,
and runs the gate as a subprocess with an explicit allowlist and fake restore command.
The exception, the subcommand helper test, loads the script as a module and calls the helper directly.
"""
import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

GATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "build-file-gate.py")
PREFIX = "build-file-gate: "
GIT_ENV = {"GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": "/dev/null"}

A_CSPROJ = """<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <Nullable>enable</Nullable>
    <TreatWarningsAsErrors>true</TreatWarningsAsErrors>
    <RestorePackagesWithLockFile>true</RestorePackagesWithLockFile>
  </PropertyGroup>
  <ItemGroup>
    <PackageReference Include="xunit.v3.mtp-v2" />
    <ProjectReference Include="../b/B.csproj" />
    <Compile Include="../fixtures/Shared.cs" Link="Support/Shared.cs" />
  </ItemGroup>
</Project>
"""
B_CSPROJ = """<Project Sdk="Microsoft.NET.Sdk">
  <ItemGroup>
    <PackageReference Include="Confluent.Kafka" />
  </ItemGroup>
</Project>
"""
S_SLNX = """<Solution>
  <Folder Name="/src/">
    <Project Path="a/A.csproj" />
  </Folder>
</Solution>
"""
EMPTY_LOCK = '{"version": 2, "dependencies": {"net10.0": {}}}'
L1 = '{"version": 2, "dependencies": {"net10.0": {"X": {"type": "Transitive", "resolved": "1.0.0", "contentHash": "h"}}}}'
BASE_FILES = {
    "a/A.csproj": A_CSPROJ,
    "b/B.csproj": B_CSPROJ,
    "a/packages.lock.json": EMPTY_LOCK,
    "b/packages.lock.json": EMPTY_LOCK,
    "S.slnx": S_SLNX,
    "README.txt": "x",
}
ALLOWLIST = """# test
<PackageReference Include="Confluent.Kafka" />
<ProjectReference Include="../b/B.csproj" />
<Project Path="b/B.csproj" />
"""
CONFLUENT = '    <PackageReference Include="Confluent.Kafka" />\n'
NULLABLE_OFF = A_CSPROJ.replace("<Nullable>enable</Nullable>", "<Nullable>disable</Nullable>")


def insert_after(text, line_number, new_text):
    lines = text.splitlines(keepends=True)
    return "".join(lines[:line_number] + [new_text] + lines[line_number:])


def replace_line(text, line_number, new_text):
    lines = text.splitlines(keepends=True)
    lines[line_number - 1] = new_text
    return "".join(lines)


def remove_line(text, line_number):
    lines = text.splitlines(keepends=True)
    return "".join(lines[: line_number - 1] + lines[line_number:])


A_WITH_KAFKA = insert_after(A_CSPROJ, 8, CONFLUENT)


def e3_gate_diff_command(base, head, paths, text=True, context=3):
    args = ["git", "-c", "core.quotePath=true", "diff", "--no-color", "--no-ext-diff", "--no-textconv", "--no-renames",
            "--full-index", "--binary"]
    if text:
        args.append("--text")
    return args + ["--diff-algorithm=myers", "--indent-heuristic", f"--unified={context}", "--src-prefix=a/",
                   "--dst-prefix=b/", base, head, "--"] + paths


class Fixture:
    """A temporary repository with a base commit, a head commit, and the files the gate is given."""

    def __init__(self, test, base_files=None, head_files=None, head_delete=(), head_setup=None):
        self.directory = tempfile.mkdtemp(prefix="build-file-gate-test-")
        test.addCleanup(shutil.rmtree, self.directory, True)
        self.repo = os.path.join(self.directory, "repo")
        self.tools = os.path.join(self.directory, "tools")
        os.makedirs(self.repo)
        os.makedirs(self.tools)
        self.git("init", "-q", "-b", "main")
        for path, text in (base_files or BASE_FILES).items():
            self.write(path, text)
        self.base = self.commit("base")
        for path, text in (head_files or {}).items():
            self.write(path, text)
        for path in head_delete:
            os.remove(os.path.join(self.repo, path))
        if head_setup:
            head_setup(self)
        self.head = self.commit("head")
        self.allowlist = self.tool_file("allowlist.txt", ALLOWLIST)
        self.restore = self.script("restore.py", "pass")

    def git(self, *args, check=True):
        env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.com", GIT_COMMITTER_NAME="t",
                   GIT_COMMITTER_EMAIL="t@example.com", **GIT_ENV)
        result = subprocess.run(["git"] + list(args), cwd=self.repo, env=env, capture_output=True)
        if check and result.returncode != 0:
            raise AssertionError(result.stderr.decode())
        return result.stdout

    def write(self, path, text):
        full = os.path.join(self.repo, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", newline="") as handle:
            handle.write(text)

    def commit(self, message):
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message)
        return self.git("rev-parse", "HEAD").decode().strip()

    def tool_file(self, name, text):
        path = os.path.join(self.tools, name)
        with open(path, "w") as handle:
            handle.write(text)
        return path

    def script(self, name, body):
        """A fake restore command: a Python script run with the worktree as its working directory."""
        path = self.tool_file(name, body + "\n")
        return f"{shlex.quote(sys.executable)} {shlex.quote(path)}"

    def run(self, command="check", restore=None, extra=(), allowlist=None):
        args = [sys.executable, GATE, command, "--base", self.base, "--head", self.head]
        if command == "check":
            args += ["--allowlist", allowlist or self.allowlist, "--restore-command", restore or self.restore]
        env = dict(os.environ, **GIT_ENV)
        result = subprocess.run(args + list(extra), cwd=self.repo, env=env, capture_output=True, text=True)
        return result.returncode, result.stdout.splitlines()


def fail(name, path, line, detail):
    return f"{PREFIX}FAIL {name} {path}:{line}: {detail}"


def unlisted(path, line, label, text):
    return fail("unlisted-line", path, line, f"{label} '{text}'")


# The rule pointer of each code, as the approved plan for issue 826 (section 3.3) pins it.
G4_RULE = 'docs/agents/factory-merge-autonomy.md "Merge autonomy" G4'
FIXES = {
    "file-added": "a new build file cannot pass this gate; it merges only with Hari's approval of the head commit",
    "file-deleted": "a deleted or renamed build file cannot pass this gate; it merges only with Hari's approval of "
                    "the head commit",
    "file-type-changed": "restore the file mode it has on main",
    "not-text": "make the file a text file",
    "not-xml": "make the project or solution file well-formed XML",
    "unlisted-line": "change only lines that add or remove an exact entry of scripts/build-file-allowlist.txt; any "
                     "other line needs Hari's approval of the head commit",
    "misplaced-element": "put each allowlisted reference on its own line as one element inside an ItemGroup, or "
                         "inside a Folder or Solution element in a .slnx file",
    "version-override": "remove every VersionOverride attribute from the project file",
    "lock-without-reference-change": "change a lock file only together with the allowlisted reference change that "
                                     "causes it",
    "lock-not-json": "regenerate the lock file with dotnet restore and commit it",
    "lock-not-regenerated": "run dotnet restore for the change and commit exactly the lock files it writes",
    "error": "fix the command line, the allowlist entry or the repository state the error names, then rerun",
}


def pointers(codes):
    """The two pointer lines of each distinct code, in order of first appearance."""
    lines = []
    for code in dict.fromkeys(codes):
        lines += [f"{PREFIX}rule {code}: {G4_RULE}", f"{PREFIX}fix {code}: {FIXES[code]}"]
    return lines


NULLABLE_FINDINGS = [
    unlisted("a/A.csproj", 3, "removed", "<Nullable>enable</Nullable>"),
    unlisted("a/A.csproj", 3, "added", "<Nullable>disable</Nullable>"),
]


class BuildFileGateTests(unittest.TestCase):
    def assert_rejected(self, outcome, findings):
        code, lines = outcome
        self.assertEqual(1, code, lines)
        self.assertEqual(findings + pointers(line.split()[2] for line in findings), lines[:-1])
        self.assertEqual(f"{PREFIX}rejected: findings {len(findings)}", lines[-1])

    def assert_passed(self, outcome, count):
        self.assertEqual((0, [f"{PREFIX}passed: {count} build files checked"]), outcome)

    def test_T1_changed_nullable_is_rejected(self):
        fx = Fixture(self, head_files={"a/A.csproj": NULLABLE_OFF})
        self.assert_rejected(fx.run(), NULLABLE_FINDINGS)

    def test_T2_changed_treat_warnings_as_errors_is_rejected(self):
        fx = Fixture(self, head_files={"a/A.csproj": replace_line(
            A_CSPROJ, 4, "    <TreatWarningsAsErrors>false</TreatWarningsAsErrors>\n")})
        text = "<TreatWarningsAsErrors>"
        self.assert_rejected(fx.run(), [
            unlisted("a/A.csproj", 4, "removed", text + "true</TreatWarningsAsErrors>"),
            unlisted("a/A.csproj", 4, "added", text + "false</TreatWarningsAsErrors>"),
        ])

    def test_T3_changed_lock_file_property_is_rejected(self):
        fx = Fixture(self, head_files={"a/A.csproj": replace_line(
            A_CSPROJ, 5, "    <RestorePackagesWithLockFile>false</RestorePackagesWithLockFile>\n")})
        self.assert_rejected(fx.run(), [
            unlisted("a/A.csproj", 5, "removed", "<RestorePackagesWithLockFile>true</RestorePackagesWithLockFile>"),
            unlisted("a/A.csproj", 5, "added", "<RestorePackagesWithLockFile>false</RestorePackagesWithLockFile>"),
        ])

    def test_T4_added_nowarn_is_rejected(self):
        fx = Fixture(self, head_files={"a/A.csproj": insert_after(A_CSPROJ, 5, "    <NoWarn>CS1591</NoWarn>\n")})
        self.assert_rejected(fx.run(), [unlisted("a/A.csproj", 6, "added", "<NoWarn>CS1591</NoWarn>")])

    def test_T5_removed_compile_item_is_rejected(self):
        fx = Fixture(self, head_files={"a/A.csproj": remove_line(A_CSPROJ, 10)})
        self.assert_rejected(fx.run(), [unlisted(
            "a/A.csproj", 10, "removed", '<Compile Include="../fixtures/Shared.cs" Link="Support/Shared.cs" />')])

    def test_T6_unlisted_package_reference_is_rejected(self):
        line = '<PackageReference Include="Newtonsoft.Json" />'
        fx = Fixture(self, head_files={"a/A.csproj": insert_after(A_CSPROJ, 8, f"    {line}\n")})
        self.assert_rejected(fx.run(), [unlisted("a/A.csproj", 9, "added", line)])

    def test_T7_version_override_is_rejected(self):
        line = '<PackageReference Include="Confluent.Kafka" VersionOverride="2.15.0" />'
        fx = Fixture(self, head_files={"a/A.csproj": insert_after(A_CSPROJ, 8, f"    {line}\n")})
        self.assert_rejected(fx.run(), [
            unlisted("a/A.csproj", 9, "added", line), fail("version-override", "a/A.csproj", 9, "VersionOverride")])

    def test_T7b_allowlist_cannot_hold_version_override(self):
        line = '<PackageReference Include="Confluent.Kafka" versionoverride="2.15.0" />'
        fx = Fixture(self, head_files={"a/A.csproj": insert_after(A_CSPROJ, 8, f"    {line}\n")})
        allowlist = fx.tool_file("bad-allowlist.txt", ALLOWLIST + line + "\n")
        code, lines = fx.run(allowlist=allowlist)
        self.assertEqual(2, code)
        self.assertEqual(f"{PREFIX}error: {allowlist}:5: invalid entry", lines[-1])

    def test_pointer_block_before_rejected_line(self):
        """Issue 826: the rule and fix of each code come after the findings and before the outcome line."""
        line = '<PackageReference Include="Confluent.Kafka" VersionOverride="2.15.0" />'
        fx = Fixture(self, head_files={"a/A.csproj": insert_after(A_CSPROJ, 8, f"    {line}\n")})
        self.assertEqual((1, [
            unlisted("a/A.csproj", 9, "added", line),
            fail("version-override", "a/A.csproj", 9, "VersionOverride"),
            'build-file-gate: rule unlisted-line: docs/agents/factory-merge-autonomy.md "Merge autonomy" G4',
            "build-file-gate: fix unlisted-line: change only lines that add or remove an exact entry of "
            "scripts/build-file-allowlist.txt; any other line needs Hari's approval of the head commit",
            'build-file-gate: rule version-override: docs/agents/factory-merge-autonomy.md "Merge autonomy" G4',
            "build-file-gate: fix version-override: remove every VersionOverride attribute from the project file",
            "build-file-gate: rejected: findings 2",
        ]), fx.run())

    def test_error_pointer_before_error_line(self):
        """Issue 826: an error names its rule and fix first, so the error line stays last."""
        line = '<PackageReference Include="Confluent.Kafka" versionoverride="2.15.0" />'
        fx = Fixture(self, head_files={"a/A.csproj": insert_after(A_CSPROJ, 8, f"    {line}\n")})
        allowlist = fx.tool_file("bad-allowlist.txt", ALLOWLIST + line + "\n")
        self.assertEqual((2, [
            'build-file-gate: rule error: docs/agents/factory-merge-autonomy.md "Merge autonomy" G4',
            "build-file-gate: fix error: fix the command line, the allowlist entry or the repository state the "
            "error names, then rerun",
            f"build-file-gate: error: {allowlist}:5: invalid entry",
        ]), fx.run(allowlist=allowlist))

    def test_T7c_version_override_child_element_is_rejected(self):
        line = "<VersionOverride>2.15.0</VersionOverride>"
        fx = Fixture(self, head_files={"a/A.csproj": insert_after(A_CSPROJ, 3, f"    {line}\n")})
        self.assert_rejected(fx.run(), [
            unlisted("a/A.csproj", 4, "added", line), fail("version-override", "a/A.csproj", 4, "VersionOverride")])

    def test_T8_lock_change_without_reference_change_is_rejected(self):
        fx = Fixture(self, head_files={"a/packages.lock.json": L1})
        marker = os.path.join(fx.tools, "marker")
        restore = fx.script("marker.py", f"open({marker!r}, 'w').close()")
        self.assert_rejected(fx.run(restore=restore), [fail(
            "lock-without-reference-change", "a/packages.lock.json", 0, "no allowlisted reference change in this diff")])
        self.assertFalse(os.path.exists(marker))

    def test_T9_added_allowlisted_package_reference_passes(self):
        fx = Fixture(self, head_files={"a/A.csproj": A_WITH_KAFKA})
        self.assert_passed(fx.run(), 1)

    def test_T10_removed_allowlisted_project_reference_passes(self):
        fx = Fixture(self, head_files={"a/A.csproj": remove_line(A_CSPROJ, 9)})
        self.assert_passed(fx.run(), 1)

    def test_T11_solution_entry_passes_without_restore(self):
        fx = Fixture(self, head_files={"S.slnx": insert_after(S_SLNX, 3, '    <Project Path="b/B.csproj" />\n')})
        marker = os.path.join(fx.tools, "marker")
        restore = fx.script("marker.py", f"open({marker!r}, 'w').close()")
        self.assert_passed(fx.run(restore=restore), 1)
        self.assertFalse(os.path.exists(marker))

    def reference_and_lock(self, **kwargs):
        return Fixture(self, head_files={"a/A.csproj": A_WITH_KAFKA, "a/packages.lock.json": L1}, **kwargs)

    def test_T12_regenerated_lock_file_passes(self):
        fx = self.reference_and_lock()
        restore = fx.script("write.py", f"open('a/packages.lock.json', 'w').write({L1!r})")
        self.assert_passed(fx.run(restore=restore), 2)

    def test_T12b_restore_sees_base_tree_plus_head_project_files(self):
        fx = Fixture(self, head_files={"a/A.csproj": A_WITH_KAFKA, "a/packages.lock.json": L1, "README.txt": "y"})
        record = os.path.join(fx.tools, "record.json")
        restore = fx.script("write.py", "\n".join([
            "import json",
            f"open('a/packages.lock.json', 'w').write({L1!r})",
            f"json.dump({{'csproj': open('a/A.csproj').read(), 'readme': open('README.txt').read()}}, open({record!r}, 'w'))",
        ]))
        self.assert_passed(fx.run(restore=restore), 2)
        with open(record) as handle:
            recorded = json.load(handle)
        self.assertEqual(A_WITH_KAFKA, recorded["csproj"])
        self.assertEqual("x", recorded["readme"])

    def test_T13_lock_file_that_differs_from_restore_is_rejected(self):
        fx = self.reference_and_lock()
        restore = fx.script("write.py", f"open('a/packages.lock.json', 'w').write({EMPTY_LOCK!r})")
        self.assert_rejected(fx.run(restore=restore), [
            fail("lock-not-regenerated", "a/packages.lock.json", 0, "differs from restore output")])

    def test_T14_unchanged_lock_file_that_restore_rewrites_is_rejected(self):
        fx = self.reference_and_lock()
        other = '{"version": 2, "dependencies": {"net10.0": {"Y": {"type": "Transitive"}}}}'
        restore = fx.script("write.py", "\n".join([
            f"open('a/packages.lock.json', 'w').write({L1!r})", f"open('b/packages.lock.json', 'w').write({other!r})"]))
        self.assert_rejected(fx.run(restore=restore), [
            fail("lock-not-regenerated", "b/packages.lock.json", 0, "differs from restore output")])

    def test_T14b_lock_file_created_by_restore_is_rejected(self):
        fx = self.reference_and_lock()
        restore = fx.script("write.py", "\n".join([
            f"open('a/packages.lock.json', 'w').write({L1!r})", "import os", "os.makedirs('c')",
            "open('c/packages.lock.json', 'w').write('{}')"]))
        self.assert_rejected(fx.run(restore=restore), [fail("lock-not-regenerated", "c/packages.lock.json", 0, "untracked")])

    def test_T14c_lock_file_that_is_not_json_is_rejected(self):
        fx = Fixture(self, head_files={"a/A.csproj": A_WITH_KAFKA, "a/packages.lock.json": "{"})
        restore = fx.script("write.py", f"open('a/packages.lock.json', 'w').write({L1!r})")
        self.assert_rejected(fx.run(restore=restore), [fail("lock-not-json", "a/packages.lock.json", 0, "not JSON at head")])

    def test_T14d_worktree_is_removed(self):
        fx = self.reference_and_lock()
        record = os.path.join(fx.tools, "cwd")
        restore = fx.script("write.py", "\n".join([
            "import os", f"open('a/packages.lock.json', 'w').write({L1!r})",
            f"open({record!r}, 'w').write(os.getcwd())"]))
        self.assert_passed(fx.run(restore=restore), 2)
        listing = fx.git("worktree", "list", "--porcelain").decode().splitlines()
        self.assertEqual(1, len([line for line in listing if line.startswith("worktree ")]))
        with open(record) as handle:
            self.assertFalse(os.path.exists(handle.read()))

    def test_T14e_reference_change_without_lock_update_is_rejected_when_restore_rewrites(self):
        fx = Fixture(self, head_files={"a/A.csproj": A_WITH_KAFKA})
        restore = fx.script("write.py", f"open('a/packages.lock.json', 'w').write({L1!r})")
        self.assert_rejected(fx.run(restore=restore), [
            fail("lock-not-regenerated", "a/packages.lock.json", 0, "differs from restore output")])

    def test_T14f_lock_file_deleted_by_restore_is_rejected(self):
        fx = self.reference_and_lock()
        restore = fx.script("write.py", "\n".join([
            "import os", f"open('a/packages.lock.json', 'w').write({L1!r})", "os.remove('b/packages.lock.json')"]))
        self.assert_rejected(fx.run(restore=restore), [fail("lock-not-regenerated", "b/packages.lock.json", 0, "deleted by restore")])

    def test_T14g_findings_stop_restore(self):
        head = A_WITH_KAFKA.replace("<Nullable>enable</Nullable>", "<Nullable>disable</Nullable>")
        fx = Fixture(self, head_files={"a/A.csproj": head, "a/packages.lock.json": L1})
        marker = os.path.join(fx.tools, "marker")
        restore = fx.script("marker.py", f"open({marker!r}, 'w').close()")
        self.assert_rejected(fx.run(restore=restore), NULLABLE_FINDINGS)
        self.assertFalse(os.path.exists(marker))

    def test_T17_added_and_deleted_build_files_are_rejected(self):
        def setup(fx):
            fx.git("mv", "S.slnx", "T.slnx")
        fx = Fixture(self, head_files={"c/C.csproj": B_CSPROJ}, head_delete=["b/B.csproj"], head_setup=setup)
        self.assert_rejected(fx.run(), [
            fail("file-deleted", "S.slnx", 0, "deleted"), fail("file-added", "T.slnx", 0, "added"),
            fail("file-deleted", "b/B.csproj", 0, "deleted"), fail("file-added", "c/C.csproj", 0, "added")])

    def test_T17b_mode_change_is_rejected(self):
        fx = Fixture(self, head_setup=lambda f: os.chmod(os.path.join(f.repo, "a/A.csproj"), 0o755))
        self.assert_rejected(fx.run(), [fail("file-type-changed", "a/A.csproj", 0, "mode 100644 to 100755")])

    def test_T18_reference_inside_a_comment_is_rejected(self):
        added = "    <!--\n" + CONFLUENT + "    -->\n"
        fx = Fixture(self, head_files={"a/A.csproj": insert_after(A_CSPROJ, 8, added)})
        self.assert_rejected(fx.run(), [
            unlisted("a/A.csproj", 9, "added", "<!--"),
            fail("misplaced-element", "a/A.csproj", 10, "added '<PackageReference Include=\"Confluent.Kafka\" />'"),
            unlisted("a/A.csproj", 11, "added", "-->")])

    def test_T19_reference_in_a_property_group_is_rejected(self):
        fx = Fixture(self, head_files={"a/A.csproj": insert_after(A_CSPROJ, 3, CONFLUENT)})
        self.assert_rejected(fx.run(), [
            fail("misplaced-element", "a/A.csproj", 4, "added '<PackageReference Include=\"Confluent.Kafka\" />'")])

    def test_T20_no_build_file_change_reads_no_lists(self):
        fx = Fixture(self, head_files={"README.txt": "y"})
        bad = fx.tool_file("bad.txt", "bad\n")
        self.assertEqual((0, [f"{PREFIX}no build files changed"]), fx.run(allowlist=bad))

    def test_T21_extension_is_matched_without_regard_to_case(self):
        base = dict(BASE_FILES, **{"d/D.CSPROJ": B_CSPROJ})
        head = replace_line(B_CSPROJ, 3, '    <PackageReference Include="Newtonsoft.Json" />\n')
        fx = Fixture(self, base_files=base, head_files={"d/D.CSPROJ": head})
        self.assert_rejected(fx.run(), [unlisted("d/D.CSPROJ", 3, "added", '<PackageReference Include="Newtonsoft.Json" />')])

    def test_T22_failing_restore_is_an_error(self):
        fx = self.reference_and_lock()
        code, lines = fx.run(restore=f"{shlex.quote(sys.executable)} -c 'import sys; sys.exit(3)'")
        self.assertEqual((2, f"{PREFIX}error: restore command exited 3"), (code, lines[-1]))

    def test_T22b_restore_timeout_is_an_error(self):
        fx = self.reference_and_lock()
        started = time.monotonic()
        code, lines = fx.run(restore=f"{shlex.quote(sys.executable)} -c 'import time; time.sleep(30)'",
                             extra=["--restore-timeout", "1"])
        self.assertLess(time.monotonic() - started, 20)
        self.assertEqual((2, f"{PREFIX}error: restore command timed out after 1 seconds"), (code, lines[-1]))

    def test_T23_malformed_xml_is_rejected(self):
        fx = Fixture(self, head_files={"a/A.csproj": A_CSPROJ.replace("</Project>\n", "")})
        self.assert_rejected(fx.run(), [fail("not-xml", "a/A.csproj", 0, "not well-formed XML at head")])

    def test_T25_solution_entry_with_extra_attribute_is_rejected(self):
        fx = Fixture(self, head_files={"S.slnx": replace_line(S_SLNX, 3, '    <Project Path="a/A.csproj" Type="x" />\n')})
        self.assert_rejected(fx.run(), [
            unlisted("S.slnx", 3, "removed", '<Project Path="a/A.csproj" />'),
            unlisted("S.slnx", 3, "added", '<Project Path="a/A.csproj" Type="x" />')])

    def test_T26_other_solution_file_accepts_no_line(self):
        fx = Fixture(self, base_files=dict(BASE_FILES, **{"old.sln": "x\n"}), head_files={"old.sln": "y\n"})
        self.assert_rejected(fx.run(), [unlisted("old.sln", 1, "removed", "x"), unlisted("old.sln", 1, "added", "y")])

    def test_T28_blank_added_line_is_rejected(self):
        fx = Fixture(self, head_files={"a/A.csproj": insert_after(A_CSPROJ, 8, "\n")})
        self.assert_rejected(fx.run(), [unlisted("a/A.csproj", 9, "added", "")])

    def test_T29_gitattributes_cannot_turn_a_project_file_into_a_binary_diff(self):
        fx = Fixture(self, head_files={"a/A.csproj": NULLABLE_OFF, "a/.gitattributes": "*.csproj -diff\n"})
        without_text = subprocess.run(e3_gate_diff_command(fx.base, fx.head, ["a/A.csproj"], text=False, context=0),
                                      cwd=fx.repo, capture_output=True, env=dict(os.environ, **GIT_ENV), check=True)
        self.assertIn(b"GIT binary patch", without_text.stdout)
        self.assert_rejected(fx.run(), NULLABLE_FINDINGS)

    def test_exception_route_and_hash_command_are_gone(self):
        fx = Fixture(self, head_files={"a/A.csproj": NULLABLE_OFF})
        self.assertEqual((2, f"{PREFIX}error: argument error"), (fx.run("hash")[0], fx.run("hash")[1][-1]))
        code, lines = fx.run(extra=["--exceptions", fx.allowlist])
        self.assertEqual((2, f"{PREFIX}error: argument error"), (code, lines[-1]))

    def test_document_type_declaration_is_well_formed_xml(self):
        base = A_CSPROJ.replace("<Project Sdk", "<!DOCTYPE Project>\n<Project Sdk", 1)
        fx = Fixture(self, base_files=dict(BASE_FILES, **{"a/A.csproj": base}),
                     head_files={"a/A.csproj": insert_after(base, 9, CONFLUENT)})
        self.assert_passed(fx.run(), 1)

    def test_git_failure_names_the_subcommand_not_a_leading_option(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("build_file_gate", GATE)
        gate = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(gate)
        self.assertEqual("diff", gate.subcommand(["-c", "core.quotePath=true", "diff", "--no-color"]))
        self.assertEqual("cat-file", gate.subcommand(["cat-file", "blob", "x"]))


if __name__ == "__main__":
    unittest.main()
