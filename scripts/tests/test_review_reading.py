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
EXPECTED_HEADERS = [
    "== touched files ==",
    "== rubric matches ==",
    "== rubric documents ==",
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


CLAUDE_OPS_TEXT = "# Claude operations\nCLAUDE_OPERATIONS_SENTINEL\n## Handoffs\nhandoff text\n"
CLAUDE_OPS_PATH = "docs/agents/claude-operations.md"
HOOK_PATH = ".claude/hooks/handoff-lib.sh"


class ReviewReadingTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.tmp = Path(temporary.name)
        self.root = self.tmp / "repo"
        self.root.mkdir()
        self.git("init", "--quiet")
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
            "docs/adr/ADR-001.md": "# ADR-001\nFULL_ADR_001_SENTINEL\n",
            "docs/adr/ADR-011.md": "# ADR-011\nTERRAFORM_ADR_011_SENTINEL\n",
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
                "scripts",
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


if __name__ == "__main__":
    unittest.main()
