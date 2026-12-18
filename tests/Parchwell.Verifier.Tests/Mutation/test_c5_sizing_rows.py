"""Checks for the C5 sizing rows validator and the sizing workflow text.

The validator tests run the command line on a synthetic source tree. The
workflow tests read the committed text of the workflow, because a
`workflow_dispatch` workflow cannot be started offline.
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

MUTATION = Path(__file__).resolve().parent
REPOSITORY = MUTATION.parents[2]
VALIDATOR = MUTATION / "c5_sizing_rows.py"
WORKFLOW = REPOSITORY / ".github" / "workflows" / "verifier-c5-sizing.yml"

ROWS = "tests/Parchwell.Verifier.Tests/Mutation/c5-sizing-rows.json"
SHARDS_FILE = "tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py"
ALPHA = b"class Alpha {}\n"
BETA = b"class Beta {}\n"
ALPHA_HASH = "5a234229c5d8fbc9bc29e25613d164ff492a29d159d06728832afc89b8122355"
BETA_HASH = "5c6507633b305423831e46f1598240d5f71a6f4bbbf89eac173c7412c5155aa9"
OTHER_ALPHA_HASH = "559e13b58d6de5b4b81928c67b1b3e6fbe77b91daed639f04f3262531617c834"
SHARDS_TEXT = "SHARDS = {'alpha-p1': 'A/Alpha.cs', 'alpha-p2': 'A/Alpha.cs', 'beta-crossing': 'B/Beta.cs'}\n"


def row(shard="alpha-p2", target="A/Alpha.cs", digest=ALPHA_HASH):
    return {"shard": shard, "target": target, "target_sha256": digest}


ALPHA_ROW = row()
BETA_ROW = row("beta-crossing", "B/Beta.cs", BETA_HASH)
ALPHA_ROW_TEXT = json.dumps(ALPHA_ROW)


def matrix_line(*rows):
    return "matrix=" + json.dumps({"include": list(rows)}, separators=(",", ":")) + "\n"


class Fixture:
    """A synthetic source tree, written under a temporary directory."""

    def __init__(self, rows_bytes=None):
        self._directory = tempfile.TemporaryDirectory()
        self.root = Path(self._directory.name)
        self.write(SHARDS_FILE, SHARDS_TEXT)
        self.write("src/Parchwell.Verifier/A/Alpha.cs", ALPHA)
        self.write("src/Parchwell.Verifier/B/Beta.cs", BETA)
        if rows_bytes is None:
            rows_bytes = json.dumps({"rows": [ALPHA_ROW, BETA_ROW]}).encode()
        self.write(ROWS, rows_bytes)

    def write(self, relative, content):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content.encode() if isinstance(content, str) else content)

    def rows(self, *rows):
        self.write(ROWS, json.dumps({"rows": list(rows)}))

    def delete(self, relative):
        (self.root / relative).unlink()

    def run(self):
        result = subprocess.run(
            [sys.executable, "-I", str(VALIDATOR), "--source", str(self.root)],
            capture_output=True,
            text=True,
            check=False,
        )
        return result.returncode, result.stdout, result.stderr

    def close(self):
        self._directory.cleanup()


class ValidatorTests(unittest.TestCase):
    def fixture(self, rows_bytes=None):
        fixture = Fixture(rows_bytes)
        self.addCleanup(fixture.close)
        return fixture

    def assert_failure(self, fixture, name):
        code, stdout, stderr = fixture.run()
        self.assertEqual((code, stdout, stderr), (1, "", f"c5 sizing rows: {name}\n"))

    def test_t1_valid(self):
        code, stdout, stderr = self.fixture().run()
        self.assertEqual(code, 0)
        self.assertEqual(stdout, matrix_line(ALPHA_ROW, BETA_ROW))
        self.assertEqual(stderr, "")

    def test_t2_missing(self):
        fixture = self.fixture()
        fixture.delete(ROWS)
        self.assert_failure(fixture, "sizing rows missing")

    def test_t3_malformed_file(self):
        cases = {
            "t3a syntax": b'{"rows": [}',
            "t3b duplicate key": f'{{"rows": [{ALPHA_ROW_TEXT}], "rows": [{ALPHA_ROW_TEXT}]}}'.encode(),
            "t3c extra key": f'{{"rows": [{ALPHA_ROW_TEXT}], "note": "x"}}'.encode(),
            "t3d top-level array": f"[{ALPHA_ROW_TEXT}]".encode(),
            "t3e rows not array": b'{"rows": {}}',
            "t3f not UTF-8": b'{"rows": ["\xff"]}',
            "t3g non-finite": b'{"rows": [NaN]}',
            "t3h duplicate key in a row": (
                '{"rows": [{"shard": "alpha-p2", "shard": "alpha-p2", "target": "A/Alpha.cs", '
                f'"target_sha256": "{ALPHA_HASH}"}}]}}'
            ).encode(),
        }
        for name, content in cases.items():
            with self.subTest(name):
                self.assert_failure(self.fixture(content), "sizing rows malformed")

    def test_t4_count(self):
        fixture = self.fixture(b'{"rows": []}')
        self.assert_failure(fixture, "sizing rows count")
        one = self.fixture()
        one.rows(ALPHA_ROW)
        code, stdout, stderr = one.run()
        self.assertEqual((code, stdout, stderr), (0, matrix_line(ALPHA_ROW), ""))

    def gamma(self, count):
        fixture = self.fixture()
        fixture.write(SHARDS_FILE, "SHARDS = {f'gamma-p{i}': 'A/Alpha.cs' for i in range(1, 258)}\n")
        fixture.rows(*[row(f"gamma-p{i}") for i in range(1, count + 1)])
        return fixture

    def test_t4b_256_rows(self):
        code, stdout, stderr = self.gamma(256).run()
        self.assertEqual((code, stderr), (0, ""))
        include = json.loads(stdout[len("matrix="):])["include"]
        self.assertEqual(len(include), 256)
        self.assertEqual(include[0]["shard"], "gamma-p1")
        self.assertEqual(include[-1]["shard"], "gamma-p256")

    def test_t4c_257_rows(self):
        self.assert_failure(self.gamma(257), "sizing rows count")

    def test_t5_shards_unavailable(self):
        cases = {
            "t5a no module": None,
            "t5b import fails": "raise RuntimeError('x')\n",
            "t5c non-string value": "SHARDS = {'alpha-p1': 1}\n",
            "t5d not a mapping": "SHARDS = ['alpha-p1']\n",
        }
        for name, text in cases.items():
            with self.subTest(name):
                fixture = self.fixture()
                if text is None:
                    fixture.delete(SHARDS_FILE)
                else:
                    fixture.write(SHARDS_FILE, text)
                self.assert_failure(fixture, "sizing shards unavailable")

    def row_failure(self, first_row, name, *more):
        fixture = self.fixture()
        fixture.rows(first_row, *more)
        self.assert_failure(fixture, name)

    def test_t6_row_malformed(self):
        without_hash = {"shard": "alpha-p2", "target": "A/Alpha.cs"}
        cases = {
            "t6a missing key": without_hash,
            "t6b extra key": {**ALPHA_ROW, "note": "x"},
            "t6c non-string": {**ALPHA_ROW, "shard": 1},
            "t6d not an object": "alpha-p2",
        }
        for name, first in cases.items():
            with self.subTest(name):
                self.row_failure(first, "sizing row malformed")

    def test_t7_shard_invalid(self):
        for name, shard in {"t7a uppercase": "Alpha-p2", "t7b empty segment": "alpha--p2", "t7c trailing space": "alpha-p2 "}.items():
            with self.subTest(name):
                self.row_failure(row(shard), "sizing row shard invalid")

    def test_t7d_trailing_newline(self):
        self.row_failure(row("alpha-p2\n"), "sizing row shard invalid")

    def test_t8_duplicate(self):
        self.row_failure(ALPHA_ROW, "sizing row shard duplicate", ALPHA_ROW)

    def test_t9_unknown(self):
        self.row_failure(row("alpha-p3"), "sizing row unknown shard")

    def test_t10_target_mismatch(self):
        self.row_failure(row("alpha-p2", "B/Beta.cs", BETA_HASH), "sizing row target mismatch")

    def test_t11_target_invalid(self):
        for name, target in {"t11a parent segment": "../escape.cs", "t11b absolute": "/etc/x.cs", "t11c character": "A/Al pha.cs"}.items():
            with self.subTest(name):
                fixture = self.fixture()
                fixture.write(SHARDS_FILE, SHARDS_TEXT + f"SHARDS['delta-p1'] = {target!r}\n")
                fixture.rows(row("delta-p1", target))
                self.assert_failure(fixture, "sizing row target invalid")

    def test_t12_hash_invalid(self):
        cases = {
            "t12a uppercase hash": ALPHA_HASH.upper(),
            "t12b 63 characters": ALPHA_HASH[:-1],
            "t12c 65 characters": ALPHA_HASH + "0",
        }
        for name, digest in cases.items():
            with self.subTest(name):
                self.row_failure(row(digest=digest), "sizing row hash invalid")

    def test_t13_target_missing(self):
        fixture = self.fixture()
        fixture.delete("src/Parchwell.Verifier/B/Beta.cs")
        self.assert_failure(fixture, "sizing row target missing")

    def test_t14_hash_mismatch(self):
        self.row_failure(row(digest=OTHER_ALPHA_HASH), "sizing row target hash mismatch")

    def test_t15a_row_order(self):
        self.row_failure(row("alpha-p3"), "sizing row unknown shard", {"shard": "alpha-p2", "target_sha256": ALPHA_HASH})

    def test_t15b_file_before_shards(self):
        fixture = self.fixture(b'{"rows": []}')
        fixture.delete(SHARDS_FILE)
        self.assert_failure(fixture, "sizing rows count")

    def test_t15c_missing_before_shards(self):
        fixture = self.fixture()
        fixture.delete(ROWS)
        fixture.delete(SHARDS_FILE)
        self.assert_failure(fixture, "sizing rows missing")

    def test_fixture_hashes(self):
        self.assertEqual(hashlib.sha256(ALPHA).hexdigest(), ALPHA_HASH)
        self.assertEqual(hashlib.sha256(BETA).hexdigest(), BETA_HASH)
        self.assertEqual(hashlib.sha256(b"class Alpha { }\n").hexdigest(), OTHER_ALPHA_HASH)


class WorkflowTextTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = WORKFLOW.read_text(encoding="utf-8")

    def lines(self):
        return self.text.split("\n")

    def test_t17_trigger(self):
        lines = self.lines()
        start = lines.index("on:")
        end = lines.index("", start)
        self.assertEqual(
            lines[start:end],
            [
                "on:",
                "  workflow_dispatch:",
                "    inputs:",
                "      source_sha:",
                "        description: Full lowercase commit SHA whose tests/Parchwell.Verifier.Tests/Mutation/c5-sizing-rows.json lists the selections",
                "        required: true",
                "        type: string",
            ],
        )

    def test_t18_permissions(self):
        self.assertIn("permissions:\n  contents: read\n\njobs:\n", self.text)
        self.assertEqual(self.lines().count("permissions:"), 1)

    def test_t19_guards(self):
        lines = self.lines()
        self.assertEqual(lines.count("    if: github.ref == 'refs/heads/main'"), 2)
        self.assertEqual(lines.count('          [[ "$GITHUB_REF" == refs/heads/main ]]'), 2)
        self.assertEqual(lines.count('          [[ "$SOURCE_SHA" =~ ^[0-9a-f]{40}$ ]]'), 1)

    def test_t20_no_pins(self):
        lines = self.lines()
        self.assertEqual([line for line in lines if re.match(r"^\s+- shard:", line)], [])
        for line in lines:
            if re.search(r"[0-9a-f]{40}", line):
                self.assertTrue(line.startswith("        uses: actions/"), line)

    def test_t21_validator_source(self):
        lines = self.lines()
        self.assertEqual(
            lines.count(
                '          python3 -I gate/tests/Parchwell.Verifier.Tests/Mutation/c5_sizing_rows.py --source source >> "$GITHUB_OUTPUT"'
            ),
            1,
        )
        self.assertEqual(lines.count("          ref: ${{ github.sha }}"), 1)

    def test_t22_branch_check(self):
        self.assertEqual(
            self.lines().count("            printf 'source commit is not on a branch of this repository\\n' >&2"), 1
        )

    def test_t23_matrix(self):
        lines = self.lines()
        self.assertEqual(lines.count("      matrix: ${{ fromJSON(needs.rows.outputs.matrix) }}"), 1)
        self.assertEqual(lines.count("    needs: rows"), 1)

    def test_t25_diagnostic_limits(self):
        lines = self.lines()
        self.assertEqual(lines.count("          timeout --signal=TERM --kill-after=10s 4540s \\"), 1)
        self.assertEqual(sum("--timeout 4500 --suite fast" in line for line in lines), 1)
        self.assertEqual(lines.count("    timeout-minutes: 90"), 1)
        self.assertEqual(lines.count("    timeout-minutes: 10"), 1)
        for stale in ("2650", "2690s", "--suite full"):
            self.assertNotIn(stale, self.text)

    def test_t24_unchanged_tail(self):
        marker = "      - name: Check out diagnostic source"
        self.assertEqual(self.text[self.text.index(marker):], BASE_TAIL)


# Lines 201 to 253 of the workflow at d9eb130adbf77bfe148db44f2c90eabf465e0871.
BASE_TAIL = r'''      - name: Check out diagnostic source
        uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1
        with:
          ref: ${{ inputs.source_sha }}
          persist-credentials: false
      - name: Verify source identity
        shell: bash
        run: |
          set -euo pipefail
          [[ "$(git rev-parse HEAD)" == "$SOURCE_SHA" ]]
          printf '%s  %s\n' "$TARGET_SHA256" "src/Parchwell.Verifier/$TARGET" | sha256sum --check
      - name: Set up pinned .NET SDK
        uses: actions/setup-dotnet@a98b56852c35b8e3190ac28c8c2271da59106c68
        with:
          global-json-file: global.json
      - name: Restore and preflight
        shell: bash
        run: |
          set -euo pipefail
          dotnet --info > "$DIAGNOSTIC_DIR/dotnet-info.txt" 2>&1
          dotnet tool restore 2>&1 | tee "$DIAGNOSTIC_DIR/tool-restore.log"
          dotnet restore Parchwell.slnx --locked-mode -m:1 2>&1 | tee "$DIAGNOSTIC_DIR/restore.log"
          dotnet stryker --help 2>&1 | tee "$DIAGNOSTIC_DIR/stryker-help.log"
          git diff --quiet && git diff --cached --quiet
      - name: Measure physical shard
        shell: bash
        run: |
          set -euo pipefail
          timeout --signal=TERM --kill-after=10s 4540s \
            python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py local-shard \
            --shard "$SHARD" --output-dir "$DIAGNOSTIC_DIR/shard" --timeout 4500 --suite fast \
            2>&1 | tee "$DIAGNOSTIC_DIR/launcher.log"
          printf 'completed_unverified\n' > "$DIAGNOSTIC_DIR/status.txt"
      - name: Retain diagnostic evidence
        if: always()
        uses: actions/upload-artifact@ea165f8d65b6e75b540449e92b4886f43607fa02
        with:
          name: c5-sizing-${{ github.run_id }}-${{ github.run_attempt }}-${{ matrix.shard }}
          path: |
            ${{ env.DIAGNOSTIC_DIR }}
            !${{ env.DIAGNOSTIC_DIR }}/**/rpc-*.log
          if-no-files-found: error
          retention-days: 1
          include-hidden-files: true
      - name: Retain detailed test-server RPC logs
        if: always()
        uses: actions/upload-artifact@ea165f8d65b6e75b540449e92b4886f43607fa02
        with:
          name: c5-sizing-rpc-${{ github.run_id }}-${{ github.run_attempt }}-${{ matrix.shard }}
          path: ${{ env.DIAGNOSTIC_DIR }}/**/rpc-*.log
          if-no-files-found: ignore
          retention-days: 1
          include-hidden-files: true
'''


if __name__ == "__main__":
    unittest.main()
