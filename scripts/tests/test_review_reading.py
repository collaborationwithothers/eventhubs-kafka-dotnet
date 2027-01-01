"""Exercise scripts/review-reading.py against small temporary git repositories.

Each test builds a temporary repository, writes a frozen unified diff outside
the repository (or inside the temp directory), and runs the script as a
subprocess with `python3 -I` alongside the real doc-section.py and
pin-search.py scripts. Test map: items/948/plan-review-reading-bound-pins.md
(Revision 7) on branch antigravity/948-plan, approved in Approval 7960635114.
"""

import hashlib
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "review-reading.py"
ADR_SCRIPT = SCRIPT.parent / "adr-reading.py"
REPOSITORY = SCRIPT.parents[1]
MAP_PATH = "docs/adr/review-map.md"
EXPECTED_HEADERS = [
    "== touched files ==",
    "== rubric matches ==",
    "== rubric documents ==",
    "== decision records ==",
    "== governance grep ==",
    "== pins ==",
    "== warnings ==",
    "== summary ==",
]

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


def blob_id(text):
    data = text.encode("utf-8")
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def review_map(records, paths):
    """Render a review map from (number, record text, words, sentence) and (path, records, why) rows."""
    lines = [
        "# Map",
        "## Records",
        "| Record | Links checked at version | Scope words | Sentence that a change could contradict |",
        "|---|---|---|---|",
        *(f"| {number} | `{blob_id(text)}` | {words} | {sentence} |" for number, text, words, sentence in records),
        "## Paths",
        "| Path | Records | Why |",
        "|---|---|---|",
        *(f"| `{path}` | {numbers} | {why} |" for path, numbers, why in paths),
    ]
    return "\n".join(lines) + "\n"


FIXTURE_ADR_001 = "# ADR-001\nFULL_ADR_001_SENTINEL\n"
FIXTURE_ADR_011 = "# ADR-011\nTERRAFORM_ADR_011_SENTINEL\n"
FIXTURE_MAP = review_map(
    [
        ("001", FIXTURE_ADR_001, "", "FULL_ADR_001_SENTINEL"),
        ("011", FIXTURE_ADR_011, "", "TERRAFORM_ADR_011_SENTINEL"),
    ],
    [("src/", "001", "Code"), ("infra/", "011", "Infrastructure"), ("docs/", "none", "Documents")],
)


CLAUDE_OPS_TEXT = "# Claude operations\nCLAUDE_OPERATIONS_SENTINEL\n## Handoffs\nhandoff text\n"
CLAUDE_OPS_PATH = "docs/agents/claude-operations.md"
HOOK_PATH = ".claude/hooks/handoff-lib.sh"


class GitRepository(unittest.TestCase):
    """A temporary git repository for one test."""

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.tmp = Path(temporary.name)
        self.root = self.tmp / "repo"
        self.root.mkdir()
        self.git("init", "--quiet")

    def git(self, *args, cwd=None, check=True):
        return subprocess.run(
            ["git", *args],
            cwd=cwd or self.root,
            env={**os.environ, **GIT_ENV},
            check=check,
            capture_output=True,
            text=True,
        )

    def commit(self, files, deleted=()):
        for name, content in files.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content.encode("utf-8"))
        for name in deleted:
            (self.root / name).unlink()
        self.git("add", "--all")
        self.git("commit", "--quiet", "--allow-empty", "-m", "fixture")
        return self.git("rev-parse", "HEAD").stdout.strip()

    def run_adr(self, *args, cwd=None, stdin=None):
        return subprocess.run(
            [sys.executable, "-I", str(ADR_SCRIPT), *args],
            cwd=cwd or self.root,
            env={**os.environ, **GIT_ENV},
            input=stdin,
            capture_output=True,
        )


class ReviewReadingTests(GitRepository):
    def setUp(self):
        super().setUp()
        self.base = self.commit({
            "AGENTS.md": (
                "# AGENTS\n"
                "\n"
                "## Hard safety rules\n"
                "1. Never break safety rule one.\n"
                "\n"
                "## Other\n"
                "other text\n"
            ),
            "CLAUDE.md": "# CLAUDE\nclaude intro\n## Notes (extra)\nnotes text\n",
            "docs/agents/claude-operations.md": CLAUDE_OPS_TEXT,
            "docs/agents/factory.md": (
                "# Factory\n"
                "## Outcome responsibility\noutcome text\n"
                "## Authority reads\nauthority text\n"
                "## Decision log\ndecision text\n"
                "## Item lifecycle\nlifecycle text\n"
            ),
            "docs/agents/factory-planning.md": (
                "# Planning\n"
                "## Contract-grade plans\n"
                "planning text citing \"Item lifecycle\", #item-lifecycle, \"Notes\", and #notes.\n"
                "Also cites safety rule and \"Before opening a pull request\".\n"
            ),
            "docs/agents/factory-control.md": "# Control\n## Engineering choices\ncontrol choices\n",
            "docs/agents/factory-implementation.md": "# Impl\n## Standing approval\nstanding text\n",
            "docs/agents/pull-requests.md": "# PRs\n## Rules\nrule one\n",
            ".agents/skills/plan-pr/SKILL.md": "# plan-pr\n## Plan rules\nplan rules text\n",
            ".agents/skills/demo-skill/SKILL.md": "# demo-skill\nskill body\n",
            "docs/blueprint.md": "# Blueprint\n## 4. Key decisions\n### ADR-001: First\nLink.\n",
            "docs/adr/ADR-001.md": FIXTURE_ADR_001,
            "docs/adr/ADR-011.md": FIXTURE_ADR_011,
            MAP_PATH: FIXTURE_MAP,
            "scripts/adr-reading.py": ADR_SCRIPT.read_text(encoding="utf-8"),
            "docs/engineering/dotnet.md": "# Dotnet\ndotnet standard\n",
            "docs/engineering/terraform.md": "# Terraform\nterraform standard\n",
            "docs/engineering/existing.md": "# Existing\nexisting doc\n",
            "src/App.cs": "class App {}\n",
            "refs/pin.txt": "src/App.cs\n",
            "scripts/doc-section.py": (SCRIPT.parent / "doc-section.py").read_text(encoding="utf-8"),
            "scripts/pin-search.py": (SCRIPT.parent / "pin-search.py").read_text(encoding="utf-8"),
            "scripts/plan-reading.py": (SCRIPT.parent / "plan-reading.py").read_text(encoding="utf-8"),
        })
        self.git("update-ref", "refs/remotes/origin/main", self.base)

    def write_diff(self, name, content, encoding="utf-8"):
        path = self.tmp / name
        if isinstance(content, bytes):
            path.write_bytes(content)
        else:
            path.write_bytes(content.encode(encoding))
        return path

    def run_script(self, *args, cwd=None, env_extra=None):
        env = {**os.environ, **GIT_ENV}
        if env_extra:
            env.update(env_extra)
        return subprocess.run(
            [sys.executable, "-I", str(SCRIPT), *args],
            cwd=cwd or self.root,
            env=env,
            capture_output=True,
        )

    def sections(self, stdout_text):
        lines = stdout_text.splitlines()
        found = {}
        order = []
        current = None
        for line in lines:
            if line in EXPECTED_HEADERS or line.startswith("== review-reading: "):
                current = line
                order.append(current)
                found[current] = []
            elif current is not None:
                found[current].append(line)
        return order, found

    def parse_summary(self, lines):
        self.assertEqual(len(lines), 1, lines)
        result = {}
        for part in lines[0].split("\t"):
            key, val = part.rsplit(" ", 1)
            result[key] = int(val)
        return result

    def review(self, files, *extra, deleted=(), main_rev=None):
        """Commit a change on the base and review it; returns (reviewed, sections)."""
        reviewed = self.commit(files, deleted=deleted)
        diff = self.write_diff("records.patch", self.git("diff", f"{self.base}..{reviewed}").stdout)
        res = self.run_script(
            "--diff", str(diff), "--comparison", self.base, "--reviewed", reviewed,
            "--main-rev", main_rev or self.base, *extra,
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        return reviewed, self.sections(res.stdout.decode("utf-8"))

    # The reviewer's list must be the one the author gets, and the byte budget must not cut it.
    def test_decision_records_section_equals_the_reading_script(self):
        reviewed, (order, found) = self.review({"src/App.cs": "class App { int R; }\n"}, "--max-bytes", "1000")
        own = self.run_adr("--comparison", self.base, "--reviewed", reviewed, "--main-rev", self.base)
        self.assertEqual(own.returncode, 0, own.stderr)
        self.assertEqual(found["== decision records =="], own.stdout.decode("utf-8").splitlines())
        self.assertTrue(found["== decision records =="][1].startswith("docs/adr/ADR-001.md\t"))
        position = order.index("== decision records ==")
        self.assertEqual(order[position - 1], "== rubric documents ==")
        self.assertEqual(order[position + 1], "== pins ==")

    # A staged review must list the records of the index, not of HEAD.
    def test_decision_records_follow_the_staged_index(self):
        (self.root / "infra").mkdir()
        (self.root / "infra/new.tf").write_text("# tf\n", encoding="utf-8")
        self.git("add", "infra/new.tf")
        diff = self.write_diff("staged.patch", self.git("diff", "--cached", self.base).stdout)
        res = self.run_script("--diff", str(diff), "--comparison", self.base, "--staged")
        self.assertEqual(res.returncode, 0, res.stderr)
        _, found = self.sections(res.stdout.decode("utf-8"))
        self.assertTrue(found["== decision records =="][1].startswith("docs/adr/ADR-011.md\t"))

    # A change must not be able to shorten its own reading by editing the script.
    def test_decision_records_script_comes_from_main_rev(self):
        marker = self.tmp / "poisoned-adr"
        poison = f"from pathlib import Path\nPath({str(marker)!r}).write_text('x')\n"
        (self.root / "scripts/adr-reading.py").write_text(poison, encoding="utf-8")
        _, (_, found) = self.review({"src/App.cs": "class App { int P; }\n"})
        self.assertFalse(marker.exists())
        # The poisoned script is itself a changed file without a row.
        self.assertTrue(found["== decision records =="][0].startswith("read 2 of 2 records"))

    # Without a list the reviewer must be told to read every record.
    def test_decision_records_fall_back_when_the_script_is_missing_or_fails(self):
        cases = {
            "missing": ({}, ("scripts/adr-reading.py",), "absent"),
            "failing": ({MAP_PATH: "no tables\n"}, (), "adr-reading: error: "),
        }
        first = self.base
        for name, (files, deleted, expected) in cases.items():
            with self.subTest(name=name):
                self.git("reset", "--quiet", "--hard", first)
                main = self.commit(files, deleted=deleted)
                self.base = main
                _, (_, found) = self.review({"src/App.cs": "class App { int F; }\n"})
                self.assertEqual(found["== decision records =="], ["read every record in docs/adr/"])
                warnings = [w for w in found["== warnings =="] if "adr-reading" in w]
                self.assertEqual(len(warnings), 1, found["== warnings =="])
                self.assertIn(expected, warnings[0])

    def test_cli_errors(self):
        diff = self.write_diff("d.patch", "diff --git a/src/App.cs b/src/App.cs\n")
        cases = [
            ["--comparison", self.base, "--reviewed", self.base],
            ["--diff", str(diff), "--comparison", self.base],
            ["--diff", str(diff), "--comparison", self.base, "--reviewed", self.base, "--staged"],
            ["--diff", str(diff), "--comparison", self.base, "--reviewed", self.base, "--plan", "items/1/p.md"],
            ["--diff", str(diff), "--comparison", self.base, "--reviewed", self.base, "--plan-rev", self.base],
            ["--diff", str(diff), "--comparison", self.base, "--reviewed", self.base, "--max-bytes", "999"],
            ["--diff", str(diff), "--comparison", self.base, "--reviewed", self.base, "--max-bytes", "1000001"],
            ["--diff", str(diff), "--comparison", self.base, "--reviewed", self.base, "--max-lines", "0"],
            ["--diff", str(diff), "--comparison", self.base, "--reviewed", self.base, "--max-lines", "10001"],
            ["--diff", str(diff), "--comparison", self.base, "--reviewed", self.base, "--main-rev", "no-such-ref"],
        ]
        for argv in cases:
            with self.subTest(argv=argv):
                res = self.run_script(*argv)
                self.assertEqual(res.returncode, 2, res.stderr)
                self.assertEqual(res.stdout, b"")
                err = res.stderr.decode("utf-8")
                self.assertTrue(err.startswith("review-reading: error: "), err)
                self.assertEqual(len(err.splitlines()), 1, err)

    def test_environment_and_file_errors(self):
        missing = self.tmp / "does-not-exist.patch"
        bad_utf8 = self.write_diff("bad.patch", b"\xff\xfe\x00invalid")
        valid_diff = self.write_diff("ok.patch", "diff --git a/src/App.cs b/src/App.cs\n")
        outside = self.tmp / "not-a-repo"
        outside.mkdir()
        cases = [
            (["--diff", str(missing), "--comparison", self.base, "--reviewed", self.base], self.root),
            (["--diff", str(bad_utf8), "--comparison", self.base, "--reviewed", self.base], self.root),
            (["--diff", str(valid_diff), "--comparison", self.base, "--reviewed", self.base], outside),
        ]
        for argv, cwd in cases:
            with self.subTest(argv=argv, cwd=cwd):
                res = self.run_script(*argv, cwd=cwd)
                self.assertEqual(res.returncode, 3, res.stderr)
                self.assertEqual(res.stdout, b"")
                err = res.stderr.decode("utf-8")
                self.assertTrue(err.startswith("review-reading: error: "), err)
                self.assertEqual(len(err.splitlines()), 1, err)

    def test_empty_diff(self):
        empty = self.write_diff("empty.patch", "   \n\t\n")
        prose = self.write_diff("prose.patch", "Just some prose without any header.\n")
        for path in (empty, prose):
            with self.subTest(path=path.name):
                res = self.run_script("--diff", str(path), "--comparison", self.base, "--reviewed", self.base)
                self.assertEqual(res.returncode, 1, res.stderr)
                self.assertEqual(res.stdout, b"")
                err = res.stderr.decode("utf-8")
                self.assertTrue(err.startswith("review-reading: error: "), err)
                self.assertEqual(len(err.splitlines()), 1, err)

    def test_touched_files_parsing(self):
        diff_text = "\n".join([
            "diff --git a/added.txt b/added.txt",
            "new file mode 100644",
            "--- /dev/null",
            "+++ b/added.txt",
            "@@ -0,0 +1,1 @@",
            "+hi",
            "diff --git a/deleted.txt b/deleted.txt",
            "deleted file mode 100644",
            "--- a/deleted.txt",
            "+++ /dev/null",
            "@@ -1,1 +0,0 @@",
            "-bye",
            "diff --git a/src/App.cs b/src/App.cs",
            "--- a/src/App.cs",
            "+++ b/src/App.cs",
            "@@ -1,1 +1,1 @@",
            "-class App {}",
            "+class App { int X; }",
            "diff --git a/src/App.cs b/src/App.cs",
            "--- a/src/App.cs",
            "+++ b/src/App.cs",
            "@@ -1,1 +1,1 @@",
            "-class App {}",
            "+class App { int X; }",
            "diff --git a/old/name.txt b/new/name.txt",
            "similarity index 100%",
            "rename from old/name.txt",
            "rename to new/name.txt",
            'diff --git "a/dir/with space.txt" "b/dir/with space.txt"',
            '--- "a/dir/with space.txt"',
            '+++ "b/dir/with space.txt"',
            "@@ -1,1 +1,1 @@",
            "-a",
            "+b",
            "",
        ])
        diff = self.write_diff("touched.patch", diff_text)
        res = self.run_script("--diff", str(diff), "--comparison", self.base, "--reviewed", self.base)
        self.assertEqual(res.returncode, 0, res.stderr)
        _, found = self.sections(res.stdout.decode("utf-8"))
        self.assertEqual(
            found["== touched files =="],
            [
                "added.txt",
                "deleted.txt",
                "dir/with space.txt",
                "new/name.txt",
                "old/name.txt",
                "src/App.cs",
            ],
        )
        self.assertNotIn("/dev/null", found["== touched files =="])

    def test_rubric_matching_and_adr_index(self):
        paths = [
            "src/Foo.cs",
            "Directory.Custom.props",
            "infra/main.tf",
            ".github/workflows/x.yml",
            "scripts/top.py",
            "scripts/sub/a.py",
            "items/1/p.md",
            "docs/engineering/existing.md",
            "scenarios/S1/a.yaml",
            "docs/adr/ADR-001.md",
        ]
        diff_text = "".join(f"diff --git a/{p} b/{p}\n" for p in paths)
        diff = self.write_diff("rubric.patch", diff_text)
        res = self.run_script("--diff", str(diff), "--comparison", self.base, "--reviewed", self.base)
        self.assertEqual(res.returncode, 0, res.stderr)
        text = res.stdout.decode("utf-8")
        _, found = self.sections(text)
        matched_ids = {line.split("\t", 1)[0] for line in found["== rubric matches =="]}
        self.assertEqual(
            matched_ids,
            {
                "anything",
                "dotnet",
                "terraform",
                "workflows",
                "prose-retirement",
                "items",
                "docs/engineering",
                "scenarios",
                "adr",
            },
        )
        docs_text = "\n".join(found["== rubric documents =="])
        self.assertIn("4. Key decisions", docs_text)
        self.assertIn("docs/adr/ADR-001.md", docs_text)
        self.assertIn("docs/adr/ADR-011.md", docs_text)
        self.assertNotIn("FULL_ADR_001_SENTINEL", docs_text)
        self.assertNotIn("TERRAFORM_ADR_011_SENTINEL", docs_text)

        # Verify top-level scripts/*.py alone triggers prose-retirement.
        top_diff = self.write_diff("top.patch", "diff --git a/scripts/only_top.py b/scripts/only_top.py\n")
        top_res = self.run_script("--diff", str(top_diff), "--comparison", self.base, "--reviewed", self.base)
        self.assertEqual(top_res.returncode, 0, top_res.stderr)
        _, top_found = self.sections(top_res.stdout.decode("utf-8"))
        top_ids = {line.split("\t", 1)[0] for line in top_found["== rubric matches =="]}
        self.assertIn("prose-retirement", top_ids)

    def test_main_rev_fallback_warning(self):
        # Stage a brand-new docs/engineering file with STAGED_SENTINEL, then overwrite working tree.
        new_doc = self.root / "docs/engineering/new-doc.md"
        new_doc.write_text("# New\nSTAGED_SENTINEL\n", encoding="utf-8")
        self.git("add", "docs/engineering/new-doc.md")
        new_doc.write_text("# New\nDIRTY_WORKTREE_SENTINEL\n", encoding="utf-8")

        diff_bytes = self.git("diff", "--cached", self.base).stdout
        diff = self.write_diff("staged_doc.patch", diff_bytes)

        res = self.run_script("--diff", str(diff), "--comparison", self.base, "--staged")
        self.assertEqual(res.returncode, 0, res.stderr)
        _, found = self.sections(res.stdout.decode("utf-8"))
        docs_text = "\n".join(found["== rubric documents =="])
        warnings_text = "\n".join(found["== warnings =="])
        self.assertIn("STAGED_SENTINEL", docs_text)
        self.assertNotIn("DIRTY_WORKTREE_SENTINEL", docs_text)
        self.assertIn("docs/engineering/new-doc.md", warnings_text)
        self.assertIn("staged index", warnings_text)
        self.assertIn('SKILL.md "Steps" step 2', warnings_text)

    def test_governance_read_set_grep(self):
        # Branch modifies a ## section in docs/agents/factory-planning.md, adds a new heading
        # (testing Check 2 Finding 6: full-file --main-rev fallback), modifies CLAUDE.md
        # heading with "(extra)", and modifies AGENTS.md "Hard safety rules".
        reviewed = self.commit({
            "docs/agents/factory-planning.md": (
                "# Planning\n"
                "## Contract-grade plans\n"
                "updated planning text citing \"Item lifecycle\", #item-lifecycle, \"Notes\", and #notes.\n"
                "Also cites safety rule and \"Before opening a pull request\".\n"
                "## Brand new heading\n"
                "brand new branch text\n"
            ),
            "CLAUDE.md": "# CLAUDE\nclaude intro\n## Notes (extra)\nnotes updated\n",
            "AGENTS.md": (
                "# AGENTS\n"
                "\n"
                "## Hard safety rules\n"
                "1. Never break safety rule one (updated).\n"
                "\n"
                "## Other\n"
                "other text\n"
            ),
        })
        diff_text = self.git("diff", f"{self.base}..{reviewed}").stdout
        diff = self.write_diff("gov.patch", diff_text)
        res = self.run_script("--diff", str(diff), "--comparison", self.base, "--reviewed", reviewed)
        self.assertEqual(res.returncode, 0, res.stderr)
        _, found = self.sections(res.stdout.decode("utf-8"))

        docs_text = "\n".join(found["== rubric documents =="])
        self.assertIn("# CLAUDE", docs_text)
        # Check 2 Finding 6: file exists at --main-rev and new heading cannot be located there -> full file from --main-rev.
        warnings_text = "\n".join(found["== warnings =="])
        self.assertIn("docs/agents/factory-planning.md", warnings_text)
        self.assertIn('SKILL.md "Governance read set"', warnings_text)
        self.assertIn(f"--- docs/agents/factory-planning.md ({self.base}) ---", docs_text)
        self.assertNotIn("brand new branch text", docs_text)

        grep_text = "\n".join(found["== governance grep =="])
        self.assertIn('-e "Contract-grade plans"', grep_text)
        self.assertIn("-e #contract-grade-plans", grep_text)
        self.assertIn('-e "Notes"', grep_text)
        self.assertIn("-e #notes", grep_text)
        self.assertIn('-i -e "safety rule"', grep_text)
        self.assertIn(self.base, grep_text)
        self.assertIn(reviewed, grep_text)
        # Zero-match key produces "0 matches" with no grep warning.
        self.assertIn("0 matches", grep_text)
        self.assertNotIn("git grep failed", warnings_text)

    def run_hook_diff(self):
        reviewed = self.commit({HOOK_PATH: "handoff_enforced() { :; }\n"})
        diff = self.write_diff("hook.patch", self.git("diff", f"{self.base}..{reviewed}").stdout)
        res = self.run_script("--diff", str(diff), "--comparison", self.base, "--reviewed", reviewed)
        self.assertEqual(res.returncode, 0, res.stderr)
        _, found = self.sections(res.stdout.decode("utf-8"))
        return reviewed, found

    def test_governance_reads_claude_operations_in_full(self):
        _, found = self.run_hook_diff()
        docs_lines = found["== rubric documents =="]
        claude_header = f"--- CLAUDE.md ({self.base}) ---"
        ops_header = f"--- {CLAUDE_OPS_PATH} ({self.base}) ---"
        self.assertIn(claude_header, docs_lines)
        self.assertIn(ops_header, docs_lines)
        self.assertIn("CLAUDE_OPERATIONS_SENTINEL", docs_lines)
        self.assertLess(docs_lines.index(claude_header), docs_lines.index(ops_header))
        self.assertIn(
            "governance\tprints CLAUDE.md and docs/agents/claude-operations.md from --main-rev and runs E5 governance read set",
            found["== rubric matches =="],
        )
        self.assertFalse([w for w in found["== warnings =="] if "claude-operations.md" in w])

    def test_governance_claude_operations_absent_warns_once(self):
        self.base = self.commit({}, deleted=(CLAUDE_OPS_PATH,))
        self.git("update-ref", "refs/remotes/origin/main", self.base)
        reviewed, found = self.run_hook_diff()
        warnings = [w for w in found["== warnings =="] if "claude-operations.md" in w]
        self.assertEqual(warnings, [f"{CLAUDE_OPS_PATH}: absent at {self.base} and {reviewed}"])
        self.assertIn(f"--- CLAUDE.md ({self.base}) ---", found["== rubric documents =="])
        printed = [w for w in found["== warnings =="] if w]
        self.assertEqual(self.parse_summary(found["== summary =="])["warnings"], len(printed))

    def test_skill_and_script_agree_on_governance_full_reads(self):
        skill = Path(__file__).resolve().parents[2] / ".agents/skills/repo-review/SKILL.md"
        rows = [l for l in skill.read_text(encoding="utf-8").splitlines() if l.startswith("| `AGENTS.md`, `CLAUDE.md`, ")]
        self.assertEqual(len(rows), 1)
        cell = rows[0].split("|")[2]
        named = set()
        for item in cell.split("; "):
            item = item.strip()
            if item.endswith(" in full") and " " not in item[: -len(" in full")]:
                named.add(item[: -len(" in full")])
        named.discard("AGENTS.md")
        self.assertEqual(named, {"CLAUDE.md", CLAUDE_OPS_PATH})
        _, found = self.run_hook_diff()
        printed = set()
        for line in found["== rubric documents =="]:
            if line.startswith("--- ") and line.endswith(") ---"):
                printed.add(line[4:].rsplit(" (", 1)[0])
        printed.discard(HOOK_PATH)
        self.assertEqual(printed, named)

    def test_governance_touched_claude_operations_section_prints_file_once(self):
        reviewed = self.commit({CLAUDE_OPS_PATH: CLAUDE_OPS_TEXT.replace("handoff text", "handoff text updated")})
        diff = self.write_diff("ops.patch", self.git("diff", f"{self.base}..{reviewed}").stdout)
        res = self.run_script("--diff", str(diff), "--comparison", self.base, "--reviewed", reviewed)
        self.assertEqual(res.returncode, 0, res.stderr)
        _, found = self.sections(res.stdout.decode("utf-8"))
        docs_lines = found["== rubric documents =="]
        self.assertEqual(len([l for l in docs_lines if l.startswith(f"--- {CLAUDE_OPS_PATH}")]), 1)
        self.assertFalse([l for l in docs_lines if l.startswith(f"== {CLAUDE_OPS_PATH} lines ")])
        grep_text = "\n".join(found["== governance grep =="])
        self.assertIn('-e "Handoffs"', grep_text)
        self.assertIn("-e #handoffs", grep_text)

    def test_governance_preamble_fallback_warning(self):
        reviewed = self.commit({
            "docs/agents/factory-planning.md": (
                "# Planning\n"
                "PREAMBLE_BRANCH_SENTINEL\n"
                "## Contract-grade plans\n"
                "planning text citing \"Item lifecycle\", #item-lifecycle, \"Notes\", and #notes.\n"
                "Also cites safety rule and \"Before opening a pull request\".\n"
            ),
        })
        diff_text = self.git("diff", f"{self.base}..{reviewed}").stdout
        diff = self.write_diff("gov_preamble.patch", diff_text)
        res = self.run_script("--diff", str(diff), "--comparison", self.base, "--reviewed", reviewed)
        self.assertEqual(res.returncode, 0, res.stderr)
        _, found = self.sections(res.stdout.decode("utf-8"))
        docs_text = "\n".join(found["== rubric documents =="])
        warnings_text = "\n".join(found["== warnings =="])
        self.assertIn("docs/agents/factory-planning.md", warnings_text)
        self.assertIn("preamble touched", warnings_text)
        self.assertIn('SKILL.md "Governance read set"', warnings_text)
        self.assertIn(f"--- docs/agents/factory-planning.md ({self.base}) ---", docs_text)
        self.assertNotIn("PREAMBLE_BRANCH_SENTINEL", docs_text)

    def test_governance_grep_error_warning(self):
        real_git = shutil.which("git")
        self.assertIsNotNone(real_git)
        shim_dir = self.tmp / "shim-bin"
        shim_dir.mkdir()
        shim = shim_dir / "git"
        shim.write_text(
            "#!/bin/sh\n"
            'if [ "$1" = "grep" ]; then\n'
            '  echo "fatal: simulated grep failure" >&2\n'
            "  exit 2\n"
            "fi\n"
            f'exec "{real_git}" "$@"\n',
            encoding="utf-8",
        )
        shim.chmod(shim.stat().st_mode | stat.S_IEXEC)

        reviewed = self.commit({
            "CLAUDE.md": "# CLAUDE\nclaude intro\n## Notes (extra)\nnotes changed\n",
        })
        diff_text = self.git("diff", f"{self.base}..{reviewed}").stdout
        diff = self.write_diff("grep_err.patch", diff_text)
        res = self.run_script(
            "--diff", str(diff), "--comparison", self.base, "--reviewed", reviewed,
            env_extra={"PATH": f"{shim_dir}{os.pathsep}{os.environ.get('PATH', '')}"},
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        _, found = self.sections(res.stdout.decode("utf-8"))
        warnings_text = "\n".join(found["== warnings =="])
        self.assertIn('SKILL.md "Governance read set"', warnings_text)
        self.assertIn("git grep failed (exit 2)", warnings_text)

    def test_pins_and_new_file_warning(self):
        reviewed = self.commit({
            "src/App.cs": "class App { int Y; }\n",
            "src/BrandNew.cs": "class BrandNew {}\n",
        })
        diff_text = self.git("diff", f"{self.base}..{reviewed}").stdout
        diff = self.write_diff("pins.patch", diff_text)
        res = self.run_script("--diff", str(diff), "--comparison", self.base, "--reviewed", reviewed)
        self.assertEqual(res.returncode, 0, res.stderr)
        _, found = self.sections(res.stdout.decode("utf-8"))
        pins_lines = found["== pins =="]
        warnings_text = "\n".join(found["== warnings =="])
        self.assertIn("src/App.cs\tpresent\thash 0\tpath 1\tbasename 0\t1 files\t1 hits", pins_lines)
        self.assertIn("src/BrandNew.cs\tabsent\thash 0\tpath 0\tbasename 0\t0 files\t0 hits", pins_lines)
        self.assertIn("src/BrandNew.cs: absent at", warnings_text)

    def test_output_order_and_summary_counts(self):
        plan_rev = self.commit({
            "items/948/plan.md": (
                "# Plan\n"
                "\n"
                "```reading-list\n"
                f"base {self.base}\n"
                "section docs/engineering/dotnet.md lines 1-2\n"
                "```\n"
            ),
            "CLAUDE.md": "# CLAUDE\nclaude intro\n## Notes (extra)\nnotes changed\n",
            "src/App.cs": "class App { int Z; }\n",
            "docs/engineering/brand-new.md": "# New\ncontent\n",
        })
        diff_text = self.git("diff", f"{self.base}..{plan_rev}").stdout
        diff = self.write_diff("full.patch", diff_text)
        res = self.run_script(
            "--diff", str(diff), "--comparison", self.base, "--reviewed", plan_rev,
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        order, found = self.sections(res.stdout.decode("utf-8"))
        self.assertTrue(order[0].startswith("== review-reading: "))
        self.assertEqual(order[1:], EXPECTED_HEADERS)

        summary = self.parse_summary(found["== summary =="])
        self.assertEqual(summary["touched"], len(found["== touched files =="]))
        self.assertEqual(summary["rubric_rows"], len(found["== rubric matches =="]))
        self.assertEqual(summary["pins"], len(found["== touched files =="]))
        self.assertEqual(summary["warnings"], len(found["== warnings =="]))
        self.assertGreater(summary["documents"], 0)
        self.assertGreater(summary["grep_commands"], 0)
        # Count displayed git grep command lines under == governance grep ==.
        grep_cmd_count = sum(1 for line in found["== governance grep =="] if line.startswith("git grep "))
        self.assertEqual(summary["grep_commands"], grep_cmd_count)

    def test_sibling_helpers_loaded_from_main_rev(self):
        marker = self.tmp / "pwned"
        poison = (
            "from pathlib import Path\n"
            f"Path({str(marker)!r}).write_text('pwned', encoding='utf-8')\n"
        )
        poisoned = self.commit({
            "scripts/doc-section.py": poison,
            "scripts/pin-search.py": poison,
            "scripts/plan-reading.py": poison,
            "src/App.cs": "class App { int Poisoned; }\n",
        })
        # Also leave poisoned content in the working tree.
        for name in ("doc-section.py", "pin-search.py", "plan-reading.py"):
            (self.root / "scripts" / name).write_text(poison, encoding="utf-8")

        diff_text = self.git("diff", f"{self.base}..{poisoned}").stdout
        diff = self.write_diff("poisoned.patch", diff_text)
        common_args = [
            "--diff", str(diff),
            "--comparison", self.base,
            "--reviewed", poisoned,
            "--main-rev", self.base,
        ]

        # Normal invocation from the repository checkout.
        res = self.run_script(*common_args)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertFalse(marker.exists(), "poisoned working-tree helper executed")
        out = res.stdout.decode("utf-8")
        _, found = self.sections(out)
        self.assertIn("src/App.cs\tpresent\thash 0\tpath 1\tbasename 0\t1 files\t1 hits", found["== pins =="])

        # Piped stdin invocation (no __file__ directory).
        piped = subprocess.run(
            [sys.executable, "-I", "-", *common_args],
            cwd=self.root,
            env={**os.environ, **GIT_ENV},
            input=SCRIPT.read_bytes(),
            capture_output=True,
        )
        self.assertEqual(piped.returncode, 0, piped.stderr)
        self.assertFalse(marker.exists(), "poisoned helper executed during stdin invocation")
        _, piped_found = self.sections(piped.stdout.decode("utf-8"))
        self.assertIn("src/App.cs\tpresent\thash 0\tpath 1\tbasename 0\t1 files\t1 hits", piped_found["== pins =="])

    def test_session_rules_section_grep_key(self):
        base_with_session = self.commit({
            "docs/agents/session-rules.md": (
                "# Session rules\n"
                "\n"
                "## Rules\n"
                "rule one\n"
                "\n"
                "## Other section\n"
                "other text\n"
            ),
        })
        rules_rev = self.commit({
            "docs/agents/session-rules.md": (
                "# Session rules\n"
                "\n"
                "## Rules\n"
                "rule one updated\n"
                "\n"
                "## Other section\n"
                "other text\n"
            ),
        })
        rules_diff = self.write_diff(
            "session_rules.patch",
            self.git("diff", f"{base_with_session}..{rules_rev}").stdout,
        )
        res_rules = self.run_script(
            "--diff", str(rules_diff),
            "--comparison", base_with_session,
            "--reviewed", rules_rev,
            "--main-rev", base_with_session,
        )
        self.assertEqual(res_rules.returncode, 0, res_rules.stderr)
        _, found_rules = self.sections(res_rules.stdout.decode("utf-8"))
        self.assertIn('"Before opening a pull request"', "\n".join(found_rules["== governance grep =="]))

        other_rev = self.commit({
            "docs/agents/session-rules.md": (
                "# Session rules\n"
                "\n"
                "## Rules\n"
                "rule one updated\n"
                "\n"
                "## Other section\n"
                "other text updated\n"
            ),
        })
        other_diff = self.write_diff(
            "session_other.patch",
            self.git("diff", f"{rules_rev}..{other_rev}").stdout,
        )
        res_other = self.run_script(
            "--diff", str(other_diff),
            "--comparison", rules_rev,
            "--reviewed", other_rev,
            "--main-rev", base_with_session,
        )
        self.assertEqual(res_other.returncode, 0, res_other.stderr)
        _, found_other = self.sections(res_other.stdout.decode("utf-8"))
        self.assertNotIn('"Before opening a pull request"', "\n".join(found_other["== governance grep =="]))

    def test_pin_counts_by_kind_with_truncation(self):
        target_content = "class Target {}\n"
        target_bytes = target_content.encode("utf-8")
        sha256_hex = hashlib.sha256(target_bytes).hexdigest()
        target_rev = self.commit({"src/Target.cs": target_content})
        blob_id = self.git("hash-object", "src/Target.cs").stdout.strip()
        # Three distinct ref files hold 1 sha256, 1 git-blob, 3 path, and 4 standalone basename hits.
        main_rev = self.commit({
            "refs/r1.txt": f"{sha256_hex}\nsrc/Target.cs\nTarget.cs\n",
            "refs/r2.txt": f"{blob_id}\nsrc/Target.cs\nTarget.cs\n",
            "refs/r3.txt": "src/Target.cs\nTarget.cs\nTarget.cs\n",
        })
        self.git("update-ref", "refs/remotes/origin/main", main_rev)
        reviewed = self.commit({"src/Target.cs": "class Target { int X; }\n"})
        diff_text = self.git("diff", f"{main_rev}..{reviewed}").stdout
        diff = self.write_diff("t1.patch", diff_text)
        res = self.run_script(
            "--diff", str(diff),
            "--comparison", main_rev,
            "--reviewed", reviewed,
            "--main-rev", main_rev,
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        _, found = self.sections(res.stdout.decode("utf-8"))
        self.assertIn(
            "src/Target.cs\tpresent\thash 2\tpath 3\tbasename 4\t3 files\t9 hits",
            found["== pins =="],
        )
        self.assertNotEqual(target_rev, main_rev)

    def test_rubric_docs_max_bytes_heading_fallback(self):
        padding = "x" * 160
        fenced_doc = "\n".join([
            "# Title One",
            "```sh",
            "# fenced backtick comment",
            "```",
            "## Section Two",
            "~~~python",
            "## fenced tilde comment",
            "~~~",
            "### Subsection Three",
            *[f"body line {i} {padding}" for i in range(12)],
            "",
        ])
        no_heading_doc = "\n".join(f"plain line {i} {padding}" for i in range(12)) + "\n"
        many_headings_doc = "\n".join([
            *[f"## Heading {i}" for i in range(1, 56)],
            *[f"extra {i} {padding}" for i in range(10)],
            "",
        ])
        base = self.commit({
            "docs/engineering/fenced.md": fenced_doc,
            "docs/engineering/no-headings.md": no_heading_doc,
            "docs/engineering/many-headings.md": many_headings_doc,
        })
        reviewed = self.commit({
            "docs/engineering/fenced.md": fenced_doc + "end\n",
            "docs/engineering/no-headings.md": no_heading_doc + "end\n",
            "docs/engineering/many-headings.md": many_headings_doc + "end\n",
        })
        diff_text = self.git("diff", f"{base}..{reviewed}").stdout
        diff = self.write_diff("t2.patch", diff_text)
        res = self.run_script(
            "--diff", str(diff),
            "--comparison", base,
            "--reviewed", reviewed,
            "--main-rev", base,
            "--max-bytes", "1500",
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        _, found = self.sections(res.stdout.decode("utf-8"))
        docs_lines = found["== rubric documents =="]
        docs_text = "\n".join(docs_lines)
        # (a) Fenced doc emits real headings, skips fenced #, and includes exact omitted notice.
        self.assertIn(f"--- docs/engineering/fenced.md ({base}) ---", docs_lines)
        self.assertIn("  # Title One", docs_lines)
        self.assertIn("  ## Section Two", docs_lines)
        self.assertIn("  ### Subsection Three", docs_lines)
        self.assertNotIn("fenced backtick comment", docs_text)
        self.assertNotIn("fenced tilde comment", docs_text)
        fenced_full = f"--- docs/engineering/fenced.md ({base}) ---\n{fenced_doc.rstrip()}"
        fenced_bytes = len(fenced_full.encode("utf-8")) + 1
        self.assertIn(
            f"  [omitted: {fenced_bytes} bytes exceeds remaining --max-bytes budget (1500 bytes left); read directly if needed]",
            docs_lines,
        )
        # (b) No-heading doc emits "  (no headings)".
        self.assertIn(f"--- docs/engineering/no-headings.md ({base}) ---", docs_lines)
        self.assertIn("  (no headings)", docs_lines)
        # (c) 55-heading doc emits 50 headings plus "  ... truncated 5 headings".
        self.assertIn(f"--- docs/engineering/many-headings.md ({base}) ---", docs_lines)
        self.assertIn("  ## Heading 1", docs_lines)
        self.assertIn("  ## Heading 50", docs_lines)
        self.assertNotIn("  ## Heading 51", docs_lines)
        self.assertIn("  ... truncated 5 headings", docs_lines)

    def test_governance_grep_max_bytes_and_line_clipping(self):
        key = "Clip Probe"
        quoted_key = f'"{key}"'
        # Compute exact prefix length "<40-char sha>:<path>:<lineno>:" for git grep -n.
        probe_path = ".agents/skills/demo-skill/refs.md"
        # Full line emitted by git grep -n for line 1 must be 160 chars, line 2 must be 161 chars.
        prefix_len_1 = 40 + 1 + len(probe_path) + 1 + 1 + 1  # sha:path:1:
        prefix_len_2 = 40 + 1 + len(probe_path) + 1 + 1 + 1  # sha:path:2:
        line_1_text = quoted_key + " " + "a" * (160 - prefix_len_1 - len(quoted_key) - 1)
        line_2_text = quoted_key + " " + "b" * (161 - prefix_len_2 - len(quoted_key) - 1)
        extra_lines = [f"{quoted_key} hit {i:02d} " + "z" * 40 for i in range(3, 15)]
        refs_body = "\n".join([line_1_text, line_2_text, *extra_lines]) + "\n"
        # Keep CLAUDE.md and claude-operations.md small enough to fit cleanly above --max-bytes=1000
        # so remaining bytes cover the 2-line grep header and first 2 lines only.
        small_base = self.commit({
            "CLAUDE.md": "# C\n" + "c" * 300 + "\n",
            "docs/agents/claude-operations.md": "# O\n" + "o" * 300 + "\n",
            "docs/agents/probe.md": f"# Probe\n## {key}\nold\n",
            probe_path: refs_body,
        })
        reviewed = self.commit({
            "docs/agents/probe.md": "# Probe\n## Clip Probe\nnew\n",
        })
        expected_160 = f"{small_base}:{probe_path}:1:{line_1_text}"
        expected_161_full = f"{small_base}:{probe_path}:2:{line_2_text}"
        self.assertEqual(len(expected_160), 160)
        self.assertEqual(len(expected_161_full), 161)
        expected_161_clipped = expected_161_full[:157] + "..."

        # Compute exact budget from rendered rubric docs, the 2-line grep header, and 2 match lines.
        diff_text = self.git("diff", f"{small_base}..{reviewed}").stdout
        diff = self.write_diff("t3.patch", diff_text)
        # Measure rubric doc bytes with a large budget first (no guessing).
        probe_res = self.run_script(
            "--diff", str(diff),
            "--comparison", small_base,
            "--reviewed", reviewed,
            "--main-rev", small_base,
            "--max-lines", "5",
            "--max-bytes", "50000",
        )
        self.assertEqual(probe_res.returncode, 0, probe_res.stderr)
        _, probe_found = self.sections(probe_res.stdout.decode("utf-8"))
        docs_cost = sum(len(line.encode("utf-8")) + 1 for line in probe_found["== rubric documents =="])
        grep_header_0 = probe_found["== governance grep =="][0]
        grep_header_1 = probe_found["== governance grep =="][1]
        self.assertEqual(grep_header_1, "matches: 14")
        # Allow rubric docs + 2 grep headers + line 1 (160) + line 2 (160 clipped) + 5 bytes of headroom (less than line 3).
        budget = (
            docs_cost
            + len(grep_header_0.encode("utf-8")) + 1
            + len(grep_header_1.encode("utf-8")) + 1
            + len(expected_160.encode("utf-8")) + 1
            + len(expected_161_clipped.encode("utf-8")) + 1
            + 5
        )
        self.assertGreaterEqual(budget, 1000)

        res = self.run_script(
            "--diff", str(diff),
            "--comparison", small_base,
            "--reviewed", reviewed,
            "--main-rev", small_base,
            "--max-lines", "5",
            "--max-bytes", str(budget),
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        _, found = self.sections(res.stdout.decode("utf-8"))
        grep_lines = found["== governance grep =="]
        self.assertEqual(grep_lines[0], grep_header_0)
        self.assertEqual(grep_lines[1], "matches: 14")
        self.assertEqual(grep_lines[2], expected_160)
        self.assertEqual(grep_lines[3], expected_161_clipped)
        # 14 total hits, max-lines=5 leaves tail_trunc=9; 3 emitted-eligible hits remain (indices 2..4) -> 12.
        self.assertEqual(grep_lines[4], "... truncated 12 lines (--max-bytes budget)")

    def test_doc_section_heading_extraction_in_fallback(self):
        filler = "d" * 200
        doc_text = "\n".join([
            "# Guide",
            "## Target Section",
            "intro line",
            "### First Sub",
            *[f"line {i} {filler}" for i in range(10)],
            "### Second Sub",
            "end line",
            "",
        ])
        base = self.commit({
            "CLAUDE.md": "# C\n" + "c" * 300 + "\n",
            "docs/agents/claude-operations.md": "# O\n" + "o" * 300 + "\n",
            "docs/agents/guide.md": doc_text,
        })
        reviewed = self.commit({
            "docs/agents/guide.md": doc_text.replace("intro line", "intro line updated"),
        })
        diff_text = self.git("diff", f"{base}..{reviewed}").stdout
        diff = self.write_diff("t4.patch", diff_text)
        res = self.run_script(
            "--diff", str(diff),
            "--comparison", base,
            "--reviewed", reviewed,
            "--main-rev", base,
            "--max-bytes", "1000",
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        _, found = self.sections(res.stdout.decode("utf-8"))
        docs_lines = found["== rubric documents =="]
        section_headers = [l for l in docs_lines if l.startswith("== docs/agents/guide.md lines ")]
        self.assertEqual(len(section_headers), 1, docs_lines)
        self.assertIn("  ## Target Section", docs_lines)
        self.assertIn("  ### First Sub", docs_lines)
        self.assertIn("  ### Second Sub", docs_lines)
        self.assertTrue(any(l.startswith("  [omitted: ") and "exceeds remaining --max-bytes budget" in l for l in docs_lines))

    def test_plan_flags_rejected(self):
        diff = self.write_diff("t5.patch", "diff --git a/src/App.cs b/src/App.cs\n")
        res = self.run_script(
            "--diff", str(diff),
            "--comparison", self.base,
            "--reviewed", self.base,
            "--plan", "items/948/plan.md",
            "--plan-rev", self.base,
        )
        self.assertEqual(res.returncode, 2, res.stderr)
        self.assertEqual(res.stdout, b"")
        err = res.stderr.decode("utf-8")
        self.assertTrue(err.startswith("review-reading: error: "), err)
        self.assertEqual(len(err.splitlines()), 1, err)

    def test_runtime_output_ceiling_warning(self):
        huge_doc = "# Huge\n" + ("h" * 32000) + "\n"
        base = self.commit({"docs/engineering/huge.md": huge_doc})
        reviewed = self.commit({"docs/engineering/huge.md": huge_doc + "tail\n"})
        diff_text = self.git("diff", f"{base}..{reviewed}").stdout
        diff = self.write_diff("t6.patch", diff_text)
        res = self.run_script(
            "--diff", str(diff),
            "--comparison", base,
            "--reviewed", reviewed,
            "--main-rev", base,
            "--max-bytes", "40000",
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        _, found = self.sections(res.stdout.decode("utf-8"))
        warnings_lines = found["== warnings =="]
        self.assertTrue(any("exceeds 30000-byte target ceiling" in line for line in warnings_lines), warnings_lines)
        summary = self.parse_summary(found["== summary =="])
        self.assertEqual(summary["warnings"], len(warnings_lines))


RECORDS = {
    "001": "# ADR-001\nFirst decision.\n",
    "002": "# ADR-002\nSecond decision.\n",
    "003": "# ADR-003\nThird decision.\n",
    "004": "# ADR-004\nFourth decision.\n",
    "005": "# ADR-005\nFifth decision.\n",
    "006": "# ADR-006\nSixth decision.\n",
}
RECORD_ROWS = [
    ("001", RECORDS["001"], "", "First decision."),
    ("002", RECORDS["002"], "", "Second decision."),
    ("003", RECORDS["003"], "zebra, Night-Run", "Third decision."),
    ("004", RECORDS["004"], "", "Fourth decision."),
    ("005", RECORDS["005"], "", "Fifth decision."),
    ("006", RECORDS["006"], "", "Sixth decision."),
]
PATH_ROWS = [
    ("src/", "001", "Code"),
    ("src/*.cs", "002", "Top files"),
    ("src/special/", "003?", "Scoped"),
    ("docs/", "none", "Documents"),
    ("docs/design/", "004", "Design"),
    ("docs/adr/", "006", "Records"),
    ("everything/", "all", "All"),
]
ALL_RECORDS = list(RECORDS)


class AdrReadingTests(GitRepository):
    """scripts/adr-reading.py against a repository with six records."""

    def setUp(self):
        super().setUp()
        self.base = self.commit({
            MAP_PATH: review_map(RECORD_ROWS, PATH_ROWS),
            **{f"docs/adr/ADR-{number}.md": text for number, text in RECORDS.items()},
            "src/old.cs": "class Old {}\n",
            "src/special/had.txt": "about the zebra\n",
            "src/special/mentions.txt": "see ADR-005\n",
        })

    def change(self, files, deleted=(), main=None, start=None):
        """Commit one change on the base and run the script on it."""
        self.git("reset", "--quiet", "--hard", start or self.base)
        reviewed = self.commit(files, deleted=deleted)
        return self.run_adr("--comparison", start or self.base, "--reviewed", reviewed, "--main-rev", main or self.base)

    def lines(self, result):
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout.decode("utf-8").splitlines()

    def listed(self, lines):
        return [line[len("docs/adr/ADR-"):][:3] for line in lines if line.startswith("docs/adr/ADR-")]

    def assert_listed(self, expected, files, **kwargs):
        lines = self.lines(self.change(files, **kwargs))
        self.assertEqual(self.listed(lines), expected, lines)
        return lines

    # Folder rows cover everything below; "*" stays inside one folder; every covering row counts.
    def test_path_rows(self):
        cases = {
            "src/deep/a.txt": ["001"],
            "src/a.cs": ["001", "002"],
            "src/deep/a.cs": ["001"],
            "docs/design/a.md": ["004"],
            "everything/a.txt": ALL_RECORDS,
        }
        for path, expected in cases.items():
            with self.subTest(path=path):
                lines = self.assert_listed(expected, {path: "x\n"})
                size = sum(len(RECORDS[number]) for number in expected)
                self.assertEqual(lines[0], f"read {len(expected)} of 6 records, {size} bytes, from {self.base}")

    # "none" must say why nothing has to be read, so a report can give the reason.
    def test_none_row_gives_its_reason(self):
        lines = self.lines(self.change({"docs/a.md": "x\n"}))
        self.assertEqual(lines, ["read 0 of 6 records", "none\tdocs/\tDocuments"])

    # A scoped record counts when the path or the text, before or after, holds a scope word.
    def test_scope_words(self):
        cases = {
            "word in path": ({"src/special/Zebra.txt": "x\n"}, (), ["001", "003"]),
            "word in text after": ({"src/special/a.txt": "a NIGHT-RUN here\n"}, (), ["001", "003"]),
            "word in text before": ({"src/special/had.txt": "plain\n"}, (), ["001", "003"]),
            "word absent": ({"src/special/a.txt": "plain\n"}, (), ["001"]),
        }
        for name, (files, deleted, expected) in cases.items():
            with self.subTest(name=name):
                self.assert_listed(expected, files, deleted=deleted)

    # A record that a file names is read, unless every covering row says "none".
    def test_named_records(self):
        cases = {
            "named after": ({"src/deep/a.txt": "see ADR-005\n"}, ["001", "005"]),
            "named before": ({"src/special/mentions.txt": "plain\n"}, ["001", "005"]),
            "only none rows": ({"docs/a.md": "see ADR-005\n"}, []),
            "one row is not none": ({"docs/design/a.md": "see ADR-005\n"}, ["004", "005"]),
            "not on main": ({"src/deep/a.txt": "see ADR-099\n"}, ["001"]),
        }
        for name, (files, expected) in cases.items():
            with self.subTest(name=name):
                self.assert_listed(expected, files)
        lines = self.lines(self.change({"src/deep/a.txt": "see ADR-005\n"}))
        self.assertEqual(lines[1].split("\t")[2], "src/deep/a.txt: `src/` (Code)")
        self.assertEqual(lines[2].split("\t")[2], "named in src/deep/a.txt")

    # A rename counts for the old and the new path, and a deletion for the old one.
    def test_renamed_and_deleted_files(self):
        self.assert_listed(["001", "002", "004"], {"docs/design/new.md": "class Old {}\n"}, deleted=("src/old.cs",))
        self.assert_listed(["001", "002"], {}, deleted=("src/old.cs",))

    # A path that git would quote must still be matched and have its text read.
    def test_path_with_space_and_non_ascii_letter(self):
        path = "src/special/na me \u00e9.txt"
        lines = self.assert_listed(["001", "003"], {path: "zebra\n"})
        self.assertIn(path, lines[1])

    # The author (--staged) and the reviewer (--reviewed) must get the same list.
    def test_staged_and_reviewed_give_the_same_list(self):
        (self.root / "src/special/a.txt").write_text("zebra ADR-005\n", encoding="utf-8")
        self.git("rm", "--quiet", "src/old.cs")
        self.git("add", "--all")
        staged = self.run_adr("--comparison", self.base, "--staged", "--main-rev", self.base)
        reviewed = self.commit({})
        committed = self.run_adr("--comparison", self.base, "--reviewed", reviewed, "--main-rev", self.base)
        self.assertEqual(self.lines(staged), self.lines(committed))
        self.assertEqual(self.listed(self.lines(staged)), ["001", "002", "003", "005"])

    # Work that reached the comparison branch after the change forked is not part of the change.
    def test_changed_files_start_at_the_merge_base(self):
        reviewed = self.commit({"src/deep/a.txt": "x\n"})
        self.git("reset", "--quiet", "--hard", self.base)
        later = self.commit({"everything/a.txt": "x\n"})
        result = self.run_adr("--comparison", later, "--reviewed", reviewed, "--main-rev", self.base)
        self.assertEqual(self.listed(self.lines(result)), ["001"])

    # An uncovered file means nobody has said what applies, so everything is read.
    def test_file_without_a_row_lists_every_record(self):
        lines = self.assert_listed(ALL_RECORDS, {"new folder/x.txt": "x\n"})
        self.assertEqual(lines[1].split("\t")[2], "new folder/x.txt has no row in docs/adr/review-map.md")

    # A new or changed record must not be left out because nobody updated the map.
    def test_unchecked_records_are_always_listed(self):
        main = self.commit({
            "docs/adr/ADR-002.md": "# ADR-002\nSecond decision.\nAmended.\n",
            "docs/adr/ADR-007.md": "# ADR-007\nSeventh decision.\n",
        })
        lines = self.assert_listed(["002", "007"], {"docs/a.md": "x\n"}, main=main, start=main)
        for line in lines[1:]:
            self.assertEqual(line.split("\t")[2], "links not checked since this record changed")

    # A change is judged with the table and records of main, not with its own edits of them.
    def test_change_cannot_shorten_its_own_reading(self):
        lines = self.assert_listed(["001", "006"], {
            MAP_PATH: review_map(RECORD_ROWS, [("src/", "none", "Code"), ("docs/", "none", "Documents")]),
            "docs/adr/ADR-001.md": "x\n",
            "src/deep/a.txt": "x\n",
        })
        self.assertIn(f"\t{len(RECORDS['001'])} bytes\t", lines[1])

    # An edited record needs its row checked against the text that will be merged.
    def test_changed_record_asks_for_its_row(self):
        text = "# ADR-005\nFifth decision, amended.\n"
        lines = self.assert_listed(["005", "006"], {"docs/adr/ADR-005.md": text})
        self.assertIn("ADR-005", lines[-1])
        self.assertIn('under "Records"', lines[-1])
        self.assertTrue(lines[-1].endswith(blob_id(text)), lines[-1])

    # The script only reads, so a review can run it in any checkout.
    def test_writes_no_file(self):
        (self.root / "src/deep").mkdir()
        (self.root / "src/deep/a.txt").write_text("x\n", encoding="utf-8")
        self.git("add", "--all")
        before = sorted((str(p), p.stat().st_mtime_ns) for p in self.root.rglob("*"))
        self.lines(self.run_adr("--comparison", self.base, "--staged", "--main-rev", self.base))
        self.assertEqual(sorted((str(p), p.stat().st_mtime_ns) for p in self.root.rglob("*")), before)

    def assert_failure(self, code, result):
        self.assertEqual(result.returncode, code, result.stderr)
        self.assertEqual(result.stdout, b"")
        error = result.stderr.decode("utf-8")
        self.assertTrue(error.startswith("adr-reading: error: "), error)
        self.assertTrue(error.endswith("; read every record in docs/adr/\n"), error)
        self.assertEqual(len(error.splitlines()), 1, error)

    # Callers tell the three kinds of failure apart by exit code, and each one says to read all.
    def test_failure_exit_codes(self):
        head = self.base
        self.assert_failure(1, self.run_adr("--comparison", head, "--reviewed", head, "--main-rev", head))
        for argv in (
            ["--reviewed", head],
            ["--comparison", head],
            ["--comparison", head, "--reviewed", head, "--staged"],
            ["--comparison", "no-such-ref", "--reviewed", head, "--main-rev", head],
            ["--comparison", head, "--reviewed", "no-such-ref", "--main-rev", head],
            ["--comparison", head, "--reviewed", head, "--main-rev", "no-such-ref"],
            ["--comparison", head, "--reviewed", head],
        ):
            with self.subTest(argv=argv):
                self.assert_failure(2, self.run_adr(*argv))
        outside = self.tmp / "not-a-repo"
        outside.mkdir()
        self.assert_failure(3, self.run_adr("--comparison", head, "--staged", cwd=outside))
        self.git("checkout", "--quiet", "--orphan", "unrelated")
        unrelated = self.commit({"src/a.txt": "x\n"})
        self.assert_failure(3, self.run_adr("--comparison", head, "--reviewed", unrelated, "--main-rev", head))

    # A table that breaks a rule must fail loudly instead of giving a short list.
    def test_broken_table(self):
        good = review_map(RECORD_ROWS, PATH_ROWS)
        first = f"| 001 | `{blob_id(RECORDS['001'])}` |  | First decision. |"
        row = "| `src/` | 001 | Code |"
        cases = {
            "no tables": "# Map\n",
            "no paths table": good.split("## Paths")[0],
            "wrong cell count": good.replace(row, "| `src/` | 001 |"),
            "number not three digits": good.replace(first, first.replace("| 001 |", "| 1 |")),
            "number twice": good.replace(first, f"{first}\n{first}"),
            "number without a record": good.replace(first, f"{first}\n{first.replace('001 |', '009 |')}"),
            "version not a blob id": good.replace(blob_id(RECORDS["001"]), blob_id(RECORDS["001"]).upper()),
            "empty scope word": good.replace("zebra, Night-Run", "zebra,, Night-Run"),
            "empty sentence": good.replace("| First decision. |", "|  |"),
            "sentence not in the record": good.replace("| First decision. |", "| Another decision. |"),
            "empty path": good.replace(row, "|  | 001 | Code |"),
            "path twice": good.replace(row, f"{row}\n{row}"),
            "records not numbers": good.replace(row, "| `src/` | 001x | Code |"),
            "records empty": good.replace(row, "| `src/` |  | Code |"),
            "none with a number": good.replace(row, "| `src/` | none 001 | Code |"),
            "question mark without scope words": good.replace(row, "| `src/` | 001? | Code |"),
            "empty reason": good.replace(row, "| `src/` | 001 |  |"),
        }
        for name, text in cases.items():
            with self.subTest(name=name):
                self.assertNotEqual(text, good)
                self.git("reset", "--quiet", "--hard", self.base)
                main = self.commit({MAP_PATH: text})
                self.assert_failure(3, self.change({"src/a.cs": "x\n"}, main=main, start=main))
        self.git("reset", "--quiet", "--hard", self.base)
        main = self.commit({}, deleted=(MAP_PATH,))
        self.assert_failure(3, self.change({"src/a.cs": "x\n"}, main=main, start=main))

    def test_paths_stdin_existing_and_new_files(self):
        payload = (
            "\n"
            "src/special/had.txt\r\n"
            "src/special/mentions.txt\n"
            "   \n"
            "src/new.cs\n"
            "docs/design/new.md\n"
            "src/new.cs\n"
        ).encode("utf-8")
        result = self.run_adr("--paths-stdin", "--main-rev", self.base, stdin=payload)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, b"")
        lines = result.stdout.decode("utf-8").splitlines()
        expected = ["001", "002", "003", "004", "005"]
        self.assertEqual(self.listed(lines), expected, lines)
        size = sum(len(RECORDS[number]) for number in expected)
        self.assertEqual(lines[0], f"read 5 of 6 records, {size} bytes, from {self.base}")

    def test_paths_stdin_empty_exits_1(self):
        for payload in (b"", b"   \n\n"):
            with self.subTest(payload=payload):
                result = self.run_adr("--paths-stdin", "--main-rev", self.base, stdin=payload)
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertEqual(result.stdout, b"")
                self.assertEqual(
                    result.stderr.decode("utf-8"),
                    "adr-reading: error: no file changed; read every record in docs/adr/\n",
                )

    def test_paths_stdin_usage_and_invalid_paths(self):
        for argv in (
            ["--paths-stdin", "--comparison", self.base, "--main-rev", self.base],
            ["--paths-stdin", "--staged", "--main-rev", self.base],
            ["--paths-stdin", "--reviewed", self.base, "--main-rev", self.base],
            ["--reviewed", self.base],
            ["--staged"],
        ):
            with self.subTest(argv=argv):
                self.assert_failure(2, self.run_adr(*argv, stdin=b"src/old.cs\n"))
        for bad_path in (
            b"/abs.py\n",
            b"dir/\n",
            b"a/../b.py\n",
            b"a/./b.py\n",
            b".\n",
            b"..\n",
            b"a//b.py\n",
            b"a\\b.py\n",
            b"a\x00b.py\n",
        ):
            with self.subTest(bad_path=bad_path):
                self.assert_failure(2, self.run_adr("--paths-stdin", "--main-rev", self.base, stdin=bad_path))


# One changed file per record that could break its quoted sentence, chosen from
# the sentence and not from the table. ADR-009 is deferred and has no sample.
SAMPLES = {
    "001": "src/Parchwell.LoadGen/Run/Execution/RunExecutor.cs",
    "002": "infra/ephemeral/eventhubs.tf",
    "003": "infra/ephemeral/identity.tf",
    "004": "infra/persistent/network.tf",
    "005": "src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingWorker.cs",
    "006": "src/Parchwell.Verifier/Program.cs",
    "007": "infra/cluster/observability.tf",
    "008": "infra/cluster/aks.tf",
    "010": "infra/persistent/network.tf",
    "011": "infra/persistent/registry.tf",
    "012": "src/Parchwell.LoadGen/Run/Ledger/LocalLedgerStore.cs",
    "013": "src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs",
    "014": "scenarios/A01/expected.yaml",
    "015": "scripts/verification/ValidateKafkaDocumentation.cs",
    "016": "results/A01/summary.md",
    "017": "charts/parchwell/templates/jobs.yaml",
    "018": "docs/agents/merge-procedure.md",
    "019": "src/Parchwell.LoadGen/Program.cs",
    "020": "src/Parchwell.LoadGen/Common/KubectlRunner.cs",
    "021": "src/Parchwell.LoadGen/Run/Abrupt/B10AbruptParent.cs",
    "022": "src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingWorker.cs",
    "023": ".github/workflows/scenario.yml",
    "024": "src/Parchwell.LoadGen/ProducerSubject/ProducerSubjectRun.cs",
}
# Records that an earlier, shorter list of records left out for these areas.
ONCE_LEFT_OUT = {
    "charts/parchwell/templates/serviceaccounts.yaml": ["003"],
    "scenarios/F02/expected.yaml": ["003"],
    "src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs": ["024"],
    "docs/networking/hub-firewall.md": ["003", "006", "007"],
    "docs/operations/a01-workflow.md": ["004", "006"],
    "docs/operations/rehearsal.md": ["024"],
    "src/Parchwell.Verifier/Common/Phase/PhaseIdentity.cs": ["022", "024"],
    "src/Parchwell.Verifier/Common/Storage/BlobVerifierArtifactStore.cs": ["021", "024"],
    "src/Parchwell.LoadGen/Common/Monitoring/NativeMonitoringHost.cs": ["021"],
    ".github/workflows/scenario.yml": ["002", "011", "019"],
}


class RealTableTests(GitRepository):
    """docs/adr/review-map.md of this checkout, against its own records.

    Nothing here asks that every file or record has a row, or that a version is
    current: the script answers those cases with more reading.
    """

    def setUp(self):
        super().setUp()
        self.table = (REPOSITORY / MAP_PATH).read_text(encoding="utf-8")
        self.records = {
            path.name[len("ADR-"):][:3]: path.read_text(encoding="utf-8")
            for path in (REPOSITORY / "docs/adr").glob("ADR-[0-9][0-9][0-9].md")
        }
        self.base = self.commit({
            MAP_PATH: self.table,
            **{f"docs/adr/ADR-{number}.md": text for number, text in self.records.items()},
        })

    def reasons(self, path):
        """Return {record number: reason} for a change to one file."""
        self.git("reset", "--quiet", "--hard", self.base)
        reviewed = self.commit({path: "sample\n"})
        result = self.run_adr("--comparison", self.base, "--reviewed", reviewed, "--main-rev", self.base)
        self.assertEqual(result.returncode, 0, result.stderr)
        return {
            line[len("docs/adr/ADR-"):][:3]: line.split("\t")[2]
            for line in result.stdout.decode("utf-8").splitlines()
            if line.startswith("docs/adr/ADR-")
        }

    def assert_linked(self, path, number):
        reasons = self.reasons(path)
        self.assertIn(number, reasons, path)
        # The record must come from a link, not from a gap that lists everything.
        self.assertNotIn("has no row", reasons[number])
        self.assertNotEqual(reasons[number], "links not checked since this record changed")

    # A broken table would make every review fall back to reading every record.
    def test_table_is_valid(self):
        self.reasons("README.md")

    # A sentence that is not in its record gives a reader nothing to check a link by.
    def test_each_sentence_stands_in_its_record(self):
        rows = [line for line in self.table.split("## Paths")[0].splitlines() if line.startswith("| 0")]
        self.assertTrue(rows)
        for row in rows:
            number, version, _, sentence = (cell.strip() for cell in row[1:-1].split("|"))
            if version.strip("`") == blob_id(self.records[number]):
                with self.subTest(record=number):
                    self.assertIn(sentence, self.records[number])

    # A change that could break a record must be read against it.
    def test_each_record_in_use_is_linked(self):
        for number, path in SAMPLES.items():
            with self.subTest(record=number, path=path):
                self.assert_linked(path, number)

    # These links were missed once, so a later edit of the table must not drop them.
    def test_records_once_left_out_are_linked(self):
        for path, numbers in ONCE_LEFT_OUT.items():
            for number in numbers:
                with self.subTest(record=number, path=path):
                    self.assert_linked(path, number)


if __name__ == "__main__":
    unittest.main()
