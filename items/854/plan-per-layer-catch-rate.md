# Contract-grade plan: per-layer-catch-rate (issue #854, Phase 1)

This plan extends `scripts/factory-baseline.py` with one read-only metric group (`per_layer_catch_rate`) that measures per-layer P0/P1 finding catch rates over the script's merged pull-request window and linked issues. It adds no rule changes, no Azure credentials or runs, no model evaluation, and no workflow changes, because `.github/workflows/dotnet-verification.yml:320-321` already runs `scripts/tests/test_factory_baseline.py`. Where a layer leaves no machine-readable record on GitHub today, its counts report `null` with an explicit ASCII reason, never `0`.

## Goal and authority

- **Issue:** `#854` ("Factory follow-up to #844: per-layer catch rate in the baseline script, then a pruning trial")
- **Pull request short name:** `per-layer-catch-rate` (single coherent PR covering Phase 1; no split)
- **Base commit (`main`):** `2b7255d217985e424b661915cc80cbc0ee08bab8` (includes merged PR `#855`, issue `#844`, at `f1cf69246de6f21727e46406ad0a59bc4d82ec4d`, `2026-12-09T22:04:13Z`)
- **Authorities in creation order (`docs/agents/factory.md` "Item lifecycle" step 3):**
  1. Issue `#854` body (created `2026-12-09T20:02:52Z`, edited `2026-12-09T21:12:39Z`, author `haripraghash-bot`, `MEMBER`, trusted): defines Phase 1 (`per_layer_catch_rate` extending `scripts/factory-baseline.py`, six named layers, valid/unique/`Not valid:` counts, `null` with reason where no machine-readable record exists, window up to 100 PRs, gap recording on window exhaustion, no rule changes).
  2. Decision comment [`7566034759`](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/854#issuecomment-7566034759) (created `2026-12-09T21:14:24Z`, author `haripraghash-bot`, `MEMBER`, trusted; no `Confirmation: thumbs-up required` because no `parchwell-scenarios` workflow run is named):
     - Point 1: approves Phase 1 as scoped in the issue body edited at `2026-12-09T21:12:39Z` (one new metric group added to `scripts/factory-baseline.py`).
     - Point 2: Phase 1 starts only after `#844`'s pull request merges (satisfied by PR `#855` at `f1cf69246de6f21727e46406ad0a59bc4d82ec4d`, whose description also records its first `--limit 50 --format markdown` baseline output).
     - Point 3: requires a separate contract-grade plan written against `main` after `#844` merges, a plan check, and a `## Approval`.
     - Point 4: records the 100-PR upper bound on the window as part of approved Phase 1 scope, and leaves Phase 2 (pruning trial), open question 2 (cost measurement), and open question 3 (separate authority file) undecided and out of scope.
     - Point 5: Hari applies `ready-for-agent`.
  3. `ready-for-agent` label applied by `haripraghash` at `2026-12-09T22:02:57Z`.
- **Approval and merge authority:** Changes files under `/scripts/` (class `H2`, `docs/agents/factory-merge-autonomy.md:29`; protected in `docs/agents/factory-implementation.md:33`) and is checked by an Antigravity plan-check subagent (`docs/agents/antigravity.md:30`; `docs/agents/factory-control.md:20, 31`). Therefore both plan approval (`## Approval` naming this revision and commit SHA) and pull-request merge wait for Hari. No tool-naming comment existed when `ready-for-agent` was applied, so `AGENTS.md` "Implementer and reviewer" (line 75) assigns implementation to Claude Code unless a `## Decision` by Hari changes it.

## Scope

- **Files allowed to change (2 files):**
  1. `scripts/factory-baseline.py`
  2. `scripts/tests/test_factory_baseline.py`
- **Paths that must not change:**
  - `.github/workflows/` (including `.github/workflows/dotnet-verification.yml`, which already invokes `test_factory_baseline.py` at lines 320-321), `infra/scripts/phase/tests/test_workflow.py`, `scripts/tests/test_docs_skip_gate.py`.
  - `AGENTS.md`, `CLAUDE.md`, `docs/`, `.agents/`, `.claude/`, `.codex/`, `.github/CODEOWNERS`, `.github/pull_request_template.md`, `skills-lock.json` (Phase 1 changes no rule).
  - `src/`, `tests/`, `scenarios/`, `results/`, `infra/`, `charts/`, `README.md`, `CONTEXT.md`, `*.csproj`, `*.sln*`, `Directory.*.props`, `Directory.*.targets`, `packages*.lock.json`.
- **Size estimate (`plan-pr` Rule 4; `AGENTS.md` hard safety rule 11):** Estimate (`2026-12-09`, basis: comparison with existing `analyze_codex_findings`, `build_report`, `render_markdown`, and `test_codex_dispositions_and_escape_label` in `scripts/factory-baseline.py` and `scripts/tests/test_factory_baseline.py` at `2b7255d217985e424b661915cc80cbc0ee08bab8`): 2 files changed, approximately 360 to 460 lines added/modified (approximately 140 to 180 lines in `scripts/factory-baseline.py` and 220 to 280 lines in `scripts/tests/test_factory_baseline.py`).

## External contracts

### E1. CLI, REST reads, and window exhaustion

- Preserves every existing CLI flag, default, bound, and exit code in `scripts/factory-baseline.py:22-27, 85-108, 1046-1062`: `--limit` (`1..200`, default `50`), `--rev` (default `HEAD`), `--repo` (default `collaborationwithothers/eventhubs-kafka-dotnet`), `--format` (`json` or `markdown`, default `json`), `--max-pages` (`1..100`, default `20`); exit `0` success, `2` usage error (`factory-baseline: error: ...`), `3` runtime/API/payload error (`factory-baseline: error: ...`).
- Strictly read-only, Python 3.12 stdlib only (`python3 -I` safe), zero writes to disk, git, or GitHub, no `--paginate`, no GraphQL.
- Issues zero new GitHub REST endpoints beyond `#844`'s existing calls; `per_layer_catch_rate` uses only the local `git log` first-parent merge scan, per-PR review comments (`repos/{repo}/pulls/{number}/comments`), and deduplicated linked issues already collected.
- `select_merged_prs(resolved_rev, limit)` (`scripts/factory-baseline.py:216-248`) keeps `scan_cap = max(limit * 2, 200)` on its single `git log --first-parent --merges -n <scan_cap>` call, and inspects all non-empty lines already returned in that stdout (without stopping the line scan early) to determine:
  - `selected`: first `limit` PR merges matching `PR_MERGE_RE`,
  - `capped` (`pull_request_selection_capped`): `len(selected) < limit and scanned_merges_total >= scan_cap`,
  - `has_older_merges_beyond_limit`: `len(selected) == limit and (older_pr_merge_seen_after_limit or scanned_merges_total >= scan_cap)`.
- Window exhaustion fields in `summary.per_layer_catch_rate`:
  - `requested_limit`: `args.limit` (`int`),
  - `pull_requests_read`: `len(pull_requests)` (`int`),
  - `linked_issues_read`: `len(issues)` (`int`),
  - `window_exhausted`: `bool`, and `window_gap_reason`: `str | None`, mapped exclusively by:
    1. `pull_request_selection_capped is True` -> `window_exhausted = True`, `window_gap_reason = "selection_scan_capped"`.
    2. `pull_request_selection_capped is False and len(pull_requests) < args.limit` -> `window_exhausted = True`, `window_gap_reason = "history_shorter_than_limit"`.
    3. `len(pull_requests) == args.limit and has_older_merges_beyond_limit is True` -> `window_exhausted = True`, `window_gap_reason = "limit_cap_reached"`.
    4. `len(pull_requests) == args.limit and has_older_merges_beyond_limit is False` -> `window_exhausted = False`, `window_gap_reason = None`.
- Exhaustion action (`docs/agents/pull-requests.md` rule 11; Issue `#854`): on every exhaustion condition, record the gap and continue (exit `0`). The Phase 1 measurement acceptance run uses `--limit 100` (within Decision `7566034759` point 4's 100-PR cap).

### E2. Six-layer taxonomy, measurement statuses, and pinned ASCII reasons

`summary.per_layer_catch_rate.layers` is a 6-element array in this exact fixed order:

1. `plan_check`:
   - `measurement_status`: `"unmeasured"`
   - `p0_p1_total`, `valid_findings_raised`, `unique_valid_findings`, `not_valid_answers`, `other_or_no_reply`: all `null`
   - `reason`: `"no_machine_readable_record: plan-check issue comments use Blocking findings lists mixing open questions and defects without P0/P1 severity, Fixed-in/Not-valid disposition threads, or PR-revision finding IDs"`
2. `control_session_check`:
   - `measurement_status`: `"unmeasured"`
   - all 5 count fields: `null`
   - `reason`: `"no_machine_readable_record: control-session check comments define no P0/P1 finding schema, Fixed-in/Not-valid disposition markers, or cross-layer finding IDs"`
3. `cold_review`:
   - `measurement_status`: `"unmeasured"`
   - all 5 count fields: `null`
   - `reason`: `"no_machine_readable_record: cold review runs locally before push and PR Self-review record sections are free-form prose without uniform per-finding P0/P1 rows, revision SHAs, or disposition threads"`
4. `codex_review`:
   - `measurement_status`: `"partial"`
   - `p0_p1_total`: `int >= 0`
   - `valid_findings_raised`: `int >= 0`
   - `unique_valid_findings`: `null` (always `null`, even when `valid_findings_raised == 0`)
   - `not_valid_answers`: `int >= 0`
   - `other_or_no_reply`: `int >= 0`
   - `reason`: `"unique_valid_findings_unmeasured: no peer PR-level layer (cold_review, ci, merge_gate) leaves machine-readable finding records at the same revision to rule out duplicate detection"`
5. `ci`:
   - `measurement_status`: `"unmeasured"`
   - all 5 count fields: `null`
   - `reason`: `"no_machine_readable_record: GitHub check runs report job conclusions and workflow-line exit codes without P0/P1 finding counts, valid-vs-flaky or Not-valid dispositions, or source finding IDs"`
6. `merge_gate`:
   - `measurement_status`: `"unmeasured"`
   - all 5 count fields: `null`
   - `reason`: `"no_machine_readable_record: G1-G4 gates are report-only on pull_request events, enforce on ephemeral merge_group commits absent from PR commit lists, and emit no P0/P1 finding or Not-valid thread records"`

### E3. Per-finding record extraction (`codex_review`)

For each PR in `pull_requests` (in existing newest-merge-first order), extract every root inline review comment `c` from `GET repos/{repo}/pulls/{number}/comments` where:
- `is_codex_user(c)` (`user.id == 199175422` and `user.type == "Bot"`, `scripts/factory-baseline.py:414-421`),
- `c.get("in_reply_to_id") is None`, and
- `P0_P1_BADGE_RE.search(body)` (`!\[P[01] Badge\]`, `scripts/factory-baseline.py:48`; covers both code-review and security-review P0/P1 comments while excluding P2/P3).

Sort qualifying root comments within each PR by `(parse_utc(c.get("created_at")), require_int(c, "id", "Codex review comment"))`. For each root comment, emit one record in `summary.per_layer_catch_rate.findings`:

- `pull_request`: `int` (PR number)
- `issue`: `int | None` (`linked_issue` of that PR)
- `comment_id`: `int` (`c["id"]`)
- `layer`: `"codex_review"`
- `severity`: `"P0"` if `"![P0 Badge]"` is in `body`, else `"P1"` (`"P0"` takes precedence if both badges appear)
- `revision`: non-empty `original_commit_id` if present, else non-empty `commit_id` if present, else `None`
- `path`: non-empty `path` if present, else `None`
- `line`: `original_line` if `type(val) is int`, else `line` if `type(val) is int`, else `None`
- `disposition` and `valid` (computed from replies `r` where `r.get("in_reply_to_id") == root_id`, `is_trusted_item(r)`, and `not is_codex_user(r)`, sorted by `(parse_utc(r.get("created_at")), require_int(r, "id", "review reply"))`, inspecting first line `lines[0]` if `splitlines()` else `""`):
  1. Any first line matches `^Fixed in \`([0-9a-f]{7,40})\`` -> `disposition = "fixed"`, `valid = True`.
  2. Else any first line starts with `"Not valid:"` -> `disposition = "not_valid"`, `valid = False`.
  3. Else -> `disposition = "other_or_no_reply"`, `valid = None`.
- `also_raised_by_other_layer`: `None`
- `cross_layer_reason`: `"no_machine_readable_peer_finding_records"`

### E4. JSON output extension (`summary.per_layer_catch_rate`)

- Preserves `"schema": "factory-baseline-v1"` (`scripts/factory-baseline.py:890`) and every existing key under top-level, `summary`, `pull_requests`, and `issues`.
- Adds `summary["per_layer_catch_rate"]` with keys:
  `requested_limit`, `pull_requests_read`, `linked_issues_read`, `window_exhausted`, `window_gap_reason`, `layers`, `findings`.
- Serialized with `json.dumps(report, indent=2, allow_nan=False)`.
- Exact reconciliation invariants:
  - `codex_row["p0_p1_total"] == len(findings) == summary["codex_p0_p1_findings"]["p0_p1_total"]`
  - `codex_row["valid_findings_raised"] == sum(1 for f in findings if f["valid"] is True) == summary["codex_p0_p1_findings"]["fixed"]`
  - `codex_row["not_valid_answers"] == sum(1 for f in findings if f["valid"] is False) == summary["codex_p0_p1_findings"]["disputed_hari_replied"] + summary["codex_p0_p1_findings"]["disputed_unconfirmed"]`
  - `codex_row["other_or_no_reply"] == sum(1 for f in findings if f["valid"] is None) == summary["codex_p0_p1_findings"]["other_or_no_reply"]`
  - `codex_row["p0_p1_total"] == codex_row["valid_findings_raised"] + codex_row["not_valid_answers"] + codex_row["other_or_no_reply"]`

### E5. Markdown output extension (`render_markdown`)

Adds one new section `## Per-layer catch rate` after `## Codex P0/P1 findings and dispositions` and before `## Repo-wide post_merge_escapes` (`scripts/factory-baseline.py:1028-1030`):

```markdown
## Per-layer catch rate

- Pull requests read: `<pull_requests_read>` (requested `<requested_limit>`, linked issues `<linked_issues_read>`, window exhausted `<true|false>`, gap `<window_gap_reason or none>`)

| Layer | Status | P0/P1 total | Valid (fixed) | Unique valid | Not valid | Other/no reply | Reason |
|---|---|---:|---:|---:|---:|---:|---|
| <layer> | <measurement_status> | <fmt_val> | <fmt_val> | <fmt_val> | <fmt_val> | <fmt_val> | <reason> |
```

`fmt_val` renders `None` as `null` (`scripts/factory-baseline.py:910-911`), and `window_gap_reason` renders as `none` when `None`. The entire Markdown output must pass `output.isascii()` (`scripts/factory-baseline.py:1041-1042`).

### E6. Enforced checks and standing fixture rule

All existing `#844` input and payload checks in `scripts/factory-baseline.py` stay unchanged. New enforced checks added by this plan (all fail closed with exit `3` and stderr prefixed `factory-baseline: error: `):

1. Every qualifying Codex P0/P1 root review comment's `created_at` must be a valid ISO-8601 timestamp string with timezone offset (`parse_utc`), else `RuntimeFailure`.
2. Optional fields `original_commit_id`, `commit_id`, and `path` on a qualifying Codex P0/P1 root review comment, when present and not `None`, must be `str`, else `RuntimeFailure`.
3. Optional fields `original_line` and `line` on a qualifying Codex P0/P1 root review comment, when present and not `None`, must have `type(val) is int` (rejecting `bool`, `str`, `float`), else `RuntimeFailure`.
4. JSON output enforces `allow_nan=False` and Markdown output enforces `.isascii()`, else `RuntimeFailure`.

**Standing fixture rule (`plan-pr` Rule 2):** When an existing test's fixture is rejected by a new check, the implementer does exactly one of: (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce. The rule never permits removing a case, loosening an assertion, or changing a check. The PR implementation notes list each change with the check that forces it. (All 10 existing tests in `scripts/tests/test_factory_baseline.py` at `2b7255d217985e424b661915cc80cbc0ee08bab8` already satisfy checks 1 to 4 without fixture modification because existing Codex comment fixtures carry valid `created_at` and omit optional `original_commit_id`/`commit_id`/`path`/`original_line`/`line`.)

## Numbered requirements

- **R1 (Window cap and exhaustion reporting):** WHEN `select_merged_prs` scans up to `scan_cap = max(limit * 2, 200)` first-parent merges on `resolved_rev`, THEN it computes `has_older_merges_beyond_limit` without issuing extra git commands and sets `window_exhausted` and `window_gap_reason` per E1 (`selection_scan_capped`, `history_shorter_than_limit`, `limit_cap_reached`, or `None`), recording the gap and continuing (exit `0`) on every exhaustion case, including zero PR merges in history.
- **R2 (Per-finding extraction and fail-closed validation):** WHEN extracting `codex_review` P0/P1 findings from each PR's review comments, THEN select root Codex comments matching `P0_P1_BADGE_RE`, sort deterministically by `(parse_utc(created_at), id)`, apply E3 severity (`P0` precedence), optional `revision`/`path`/`line` fallbacks, and trusted non-Codex reply precedence (`fixed` > `not_valid` > `other_or_no_reply` mapping `valid` to `True`/`False`/`None`), set `also_raised_by_other_layer = None` and `cross_layer_reason = "no_machine_readable_peer_finding_records"`, and exit `3` (`RuntimeFailure`) on any E6 check 1 to 3 violation.
- **R3 (Six-layer aggregation and null convention):** WHEN building `summary.per_layer_catch_rate.layers`, THEN emit the 6 layers in E2's fixed order: `codex_review` with `measurement_status = "partial"`, exact script-computed counts reconciling with both `findings` and `summary.codex_p0_p1_findings`, `unique_valid_findings = None` (including when `valid_findings_raised == 0`), and E2's pinned ASCII `reason`; and the other 5 layers (`plan_check`, `control_session_check`, `cold_review`, `ci`, `merge_gate`) with `measurement_status = "unmeasured"`, all 5 count fields `None` (never `0`), and E2's pinned ASCII `reason` strings.
- **R4 (Additive JSON contract and zero extra REST calls):** WHEN emitting JSON, THEN preserve `"schema": "factory-baseline-v1"` and every existing field, include `summary.per_layer_catch_rate` per E4 with `allow_nan=False`, and issue zero new GitHub REST endpoints (no `--paginate`, no GraphQL, strictly read-only).
- **R5 (ASCII Markdown rendering):** WHEN emitting `--format markdown`, THEN render `## Per-layer catch rate` per E5 between `## Codex P0/P1 findings and dispositions` and `## Repo-wide post_merge_escapes`, rendering `None` counts as `null` and `window_gap_reason = None` as `none`, and enforce `output.isascii()`.
- **R6 (Existing `#844` test and scope preservation):** WHEN running the existing suite in `scripts/tests/test_factory_baseline.py`, THEN all 10 existing tests pass with zero loosened assertions or deleted cases and zero edits outside Scope.

## Invariants and safety rules

- Strictly read-only: zero writes to disk, git, or GitHub; no Azure credentials or workflow dispatches; no model evaluation; no `--paginate` or GraphQL (`AGENTS.md:42, 45, 113-114`).
- Untrusted GitHub authors (`author_association` outside `OWNER`/`MEMBER`/`COLLABORATOR`, other than Codex `id == 199175422`, `type == "Bot"`) are ignored (`AGENTS.md:50`).
- Every unmeasured count is `null` with an explicit ASCII reason, never `0` (`AGENTS.md:49`; Issue `#854`).
- No rule, workflow, template, scenario, expected outcome, or result file changes (`AGENTS.md:46-47, 52-57`; Issue `#854` Out of scope).
- Cross-check invariants in E4 hold between `summary.per_layer_catch_rate` and `summary.codex_p0_p1_findings` on every run.
- External behaviour (`plan-pr` Rule 1): none; this plan relies on no Kafka, librdkafka, Confluent.Kafka, or Azure Event Hubs behaviour. GitHub REST payload shapes are verified by live reads in `Live facts` below.

## Test map

All new tests live in `scripts/tests/test_factory_baseline.py` (`unittest.TestCase`), 100% offline using temporary git repositories and the existing fake `gh` shim with zero network calls:

| Req | Test method(s) | Exact inputs and boundaries | Literal expected result |
|---|---|---|---|
| R1 | `test_per_layer_window_exhaustion_states` | Six temp-repo cases: (a) 1 PR merge, `--limit 1`; (b) 2 PR merges, `--limit 1`; (c) 1 PR merge, `--limit 5`; (d) 1 PR merge + 199 non-PR merges, `--limit 2`; (e) 0 PR merges, `--limit 1`; (f) 1 PR merge + 199 non-PR merges, `--limit 1` | Every run exits `0`; `(pull_requests_read, requested_limit, window_exhausted, window_gap_reason)` equals: (a) `(1, 1, False, None)`; (b) `(1, 1, True, "limit_cap_reached")`; (c) `(1, 5, True, "history_shorter_than_limit")`; (d) `(1, 2, True, "selection_scan_capped")`; (e) `(0, 1, True, "history_shorter_than_limit")` with `codex_review` `(p0_p1_total=0, valid_findings_raised=0, unique_valid_findings=None, not_valid_answers=0, other_or_no_reply=0)`; (f) `(1, 1, True, "limit_cap_reached")` |
| R2 | `test_per_layer_codex_finding_records_and_validation` | (a) PR `#1` linked to issue `#10` with 5 Codex roots supplied out of chronological order: id `20` (`2026-12-01T02:00:00Z`, `![P1 Badge]`, `commit_id="bbb2222"`, `line=42`, `path="scripts/b.py"`, `Not valid: ok` reply), id `10` (`2026-12-01T01:00:00Z`, `![P0 Badge] ![P1 Badge]`, `original_commit_id="aaa1111"`, `commit_id="zzz9999"`, `original_line=15`, `line=99`, `path="scripts/a.py"`, both `Not valid: no` and `Fixed in \`abcdef1\`` replies), id `30` (`2026-12-01T03:00:00Z`, `![P1 Badge]`, no commit/path/line fields, untrusted `NONE` reply `Fixed in \`9999999\`` + trusted non-backticked `Fixed in abcdef1`), id `40` (`2026-12-01T04:00:00Z`, `<!-- codex-security-review-finding:v1 -->` + `![P1 Badge]`, `original_commit_id="ccc3333"`, `original_line=8`, `path="scripts/c.py"`, `Fixed in \`1234567\``), id `50` (`<!-- codex-security-review-finding:v1 -->` + `![P2 Badge]`, excluded); (b) 5 malformed-root cases: missing `created_at`, `original_commit_id=123`, `path=123`, `original_line=True`, `line="42"` | (a) Exit `0`; `findings` has exact length `4` ordered by `comment_id` `[10, 20, 30, 40]`, with exact tuples `(severity, revision, path, line, disposition, valid, also_raised_by_other_layer, cross_layer_reason)` equal to: `10`: `("P0", "aaa1111", "scripts/a.py", 15, "fixed", True, None, "no_machine_readable_peer_finding_records")`; `20`: `("P1", "bbb2222", "scripts/b.py", 42, "not_valid", False, None, "no_machine_readable_peer_finding_records")`; `30`: `("P1", None, None, None, "other_or_no_reply", None, None, "no_machine_readable_peer_finding_records")`; `40`: `("P1", "ccc3333", "scripts/c.py", 8, "fixed", True, None, "no_machine_readable_peer_finding_records")`; all have `pull_request=1, issue=10, layer="codex_review"`. (b) Each malformed case exits `3` with stderr starting `"factory-baseline: error: "` |
| R3, R4 | `test_per_layer_summary_nulls_invariants_and_no_extra_routes` | Run A: 2 PRs (PR `#1` linked to issue `#10` with 1 fixed P0 + 1 `Not valid:` P1; PR `#2` unlinked with 1 `other_or_no_reply` P1); Run B: 1 PR with 0 Codex findings | Exit `0`, `schema == "factory-baseline-v1"`, `layers` names equal `["plan_check", "control_session_check", "cold_review", "codex_review", "ci", "merge_gate"]`; Run A `linked_issues_read=1`, `codex_review` has `measurement_status="partial"`, `p0_p1_total=3`, `valid_findings_raised=1`, `unique_valid_findings=None`, `not_valid_answers=1`, `other_or_no_reply=1` matching `summary.codex_p0_p1_findings` and `findings`, and all 5 other layers have `measurement_status="unmeasured"`, all 5 count fields `None`, and exact E2 `reason` strings; Run B `codex_review` has `valid_findings_raised=0, unique_valid_findings=None`; recorded fake `gh` calls contain zero `check-runs`, `actions/runs`, `graphql`, or `--paginate` arguments |
| R5 | `test_per_layer_markdown_output` | 2 PR merges, `--limit 1 --format markdown`, newest PR unlinked with 1 fixed P1 and 1 `Not valid:` P1; plus 1-PR `--limit 1 --format markdown` run with `window_gap_reason=None` | Exit `0`, `out.isascii()` is `True`; `## Per-layer catch rate` index > `## Codex P0/P1 findings and dispositions` index and < `## Repo-wide post_merge_escapes` index; contains `- Pull requests read: \`1\` (requested \`1\`, linked issues \`0\`, window exhausted \`true\`, gap \`limit_cap_reached\`)`, all 6 layer names, `| codex_review | partial | 2 | 1 | null | 1 | 0 |`, and `null` for unmeasured rows; second run shows `window exhausted \`false\`, gap \`none\`` |
| R6 | Existing 10 tests in `scripts/tests/test_factory_baseline.py` | Unmodified existing tests | All 10 existing tests pass (exit `0`) |

## Deployment assumptions and live facts

- **Deployment assumptions:** None. Runs locally and in CI with Python 3.12 stdlib, local `git`, and existing GitHub REST routes.
- **Live facts (`docs/agents/factory-planning.md:8`, verified `2026-12-09` via `gh api` on immutable repository records):**
  1. `GET repos/collaborationwithothers/eventhubs-kafka-dotnet/pulls/855` (merged `2026-12-09T22:04:13Z`, `merge_commit_sha` `f1cf69246de6f21727e46406ad0a59bc4d82ec4d`): confirms `#844` merged and its PR body records the first `--limit 50 --format markdown` baseline output.
  2. `GET repos/collaborationwithothers/eventhubs-kafka-dotnet/issues/comments/7548453225` (`#846`, `2026-12-09T10:45:32Z`), `7463258689` (`#806`, `2026-12-06T19:18:12Z`), and `7466321852` (`#798`, `2026-12-06T22:39:11Z`): concrete `## Plan check` comments showing `Blocking findings:` mixes open questions (`Q1`) and `apply in revision` text items across varied list formats (`1.`, `- B1`) with no P0/P1 badge or `Not valid:` disposition thread.
  3. `GET repos/collaborationwithothers/eventhubs-kafka-dotnet/pulls/847` (merged `2026-12-09T19:27:39Z`), `pulls/832` (merged `2026-12-08T05:24:53Z`), and `pulls/831` (merged `2026-12-07T22:53:08Z`): concrete merged PR descriptions confirming `Self-review record` cold-review summaries are free-form prose (`"3 P0 label only"`, `"found one P1"`, `"three comprehensive passes"`) without uniform `P0|P1 path:line` rows or PR-revision finding IDs.
  4. `GET repos/collaborationwithothers/eventhubs-kafka-dotnet/pulls/767/comments?per_page=100&page=1` (`2026-12-05T21:44:12Z`, comment `4813495762`: `user.id=199175422`, `user.type="Bot"`, `original_commit_id="fce96aacf66361aa6d7c8d477edd3260fa7f3cae"`, `commit_id="045706d7316926a81cda0f5964b102e619d415f6"`, `path="scripts/session-usage.py"`, `original_line=2071`, `line=2221`, `![P1 Badge]`, reply `Fixed in \`045706d...\``) and `GET repos/collaborationwithothers/eventhubs-kafka-dotnet/pulls/831/comments?per_page=100&page=1` (`2026-12-07T22:06:11Z`, comment `4832735343`: `original_commit_id="1353436ca2fb81a60547fa7b24315a50d96aa49c"`, `path="tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py"`, `original_line=4688`, `![P1 Badge]`, reply `4832738407` starting `Not valid:`): confirms exact machine-readable Codex review comment fields and reply markers.
  5. `GET repos/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/47572258652/jobs?per_page=100&page=1` (`pull_request` run on PR `#767` `fce96aacf66361aa6d7c8d477edd3260fa7f3cae`, `2026-12-05T21:37:38Z`, failed job `145841138157` `.NET verification`) and `GET repos/collaborationwithothers/eventhubs-kafka-dotnet/check-runs/145841138157/annotations?per_page=100&page=1` (returns only workflow-line exit-code annotations on `path=".github"`, `"Process completed with exit code 1."` and `"Process completed with exit code 5."`); plus `GET repos/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/47701795848` (`merge_group`, `2026-12-06T21:06:32Z`, `head_branch="gh-readonly-queue/main/pr-809-141da5f81822ca7e856ed84c6234617529369e6e"`, failed `.NET tests (Parchwell.LoadGen.Tests--rest)` flaky test) and `actions/runs/47933530909` (`merge_group`, `2026-12-07T22:23:27Z`, `head_branch="gh-readonly-queue/main/pr-831-67acbb0fdcdb034efe8ec98c1414df3c23e107a4"`, failed `Codex review gate`): confirms CI check runs lack P0/P1 finding/validity/source-identity records and merge-group gate failures run on ephemeral queue commits absent from PR commit lists.

## Deferred work

1. **Machine-readable finding instrumentation for the five unmeasured layers (`plan_check`, `control_session_check`, `cold_review`, `ci`, `merge_gate`) and cross-layer finding identity:**
   - **Evidence:** Live facts 2, 3, and 5 above, plus `docs/agents/factory-planning.md:7`, `docs/agents/factory-control.md:35-39, 43-58`, `.github/pull_request_template.md:1-16`, `scripts/codex-review-gate.py:16-17`, and `scripts/gate-route.py:18, 35-37`.
   - **On verdict path and why deferral is permitted:** Blocks downstream Phase 2 item (a) (and `#825`), not Phase 1's own completion. Issue `#854` Phase 1 and Decision `7566034759` point 1 explicitly prohibit rule/template changes in Phase 1 ("it changes no rule"; "No rule is removed in phase 1") and require `null` with a reason wherever a layer leaves no machine-readable record.
   - **Responsible session / successor action:** Hari decides whether to authorize a separate governance/template pull request defining machine-readable finding records and cross-layer revision finding IDs for those layers, or to gather Phase 2 item (a) evidence by another approved method.
   - **Execution stage and prerequisites:** After Phase 1 merges and Hari decides on instrumentation vs Phase 2 direction.
   - **Completion evidence:** Merged governance/template PR followed by a baseline-script parser extension over a post-instrumentation pull-request window.
   - **Gate it blocks:** Phase 2 item (a) ("Drop or merge the review layer with the fewest unique valid findings, if phase 1 shows it caught none that no other layer caught") and `#825` cannot cite automated `unique_valid_findings` counts to drop any layer while those counts remain `null`.
2. **Phase 2 (pruning trial), open question 2 (cost measurement), and open question 3 (separate authority file):**
   - **Evidence:** Decision `7566034759` point 4 ("Not decided: phase 2 (the pruning trial), open question 2 (cost measurement for phase 2) and open question 3 (a separate authority file).") and `docs/agents/factory.md:134`.
   - **On verdict path and why deferral is permitted:** Explicitly outside Phase 1 scope under Decision `7566034759` point 4; requires Hari's separate decisions and a model-evaluation plan satisfying `docs/agents/factory-edge-cases.md` "Model evaluation sample size".
   - **Responsible session / successor action:** Hari decides open questions 2 and 3 and authorizes Phase 2 planning.
   - **Gate it blocks:** Any Phase 2 branch, model evaluation, or rule pruning.

## Acceptance commands and evidence

1. `python3 -I -m unittest discover -s scripts/tests -p test_factory_baseline.py -v` -> exit `0` (all 10 existing tests plus all 4 new tests pass).
2. `python3 -I scripts/factory-baseline.py --limit 100 --format markdown` (after ensuring local git history covers at least 100 first-parent PR merges via read-only `git fetch --depth=250 origin main` if shallow, or noting shallow `history_shorter_than_limit` gap if unshallowing is unavailable) -> exit `0`, ASCII-only Markdown containing `## Per-layer catch rate`, recorded in PR implementation notes without committing generated output.
3. `npm run check:docs` and `npm run test:docs` -> exit `0` (zero warnings in touched files; any pre-existing warnings in untouched files take one blanket line in the PR description under `docs/agents/pull-requests.md` rule 8).
4. Hosted required checks `.NET verification` (including `Test the factory baseline script` at `.github/workflows/dotnet-verification.yml:320-321`), `Lifecycle verification`, and `Codex review gate` pass on PR head.

## Bounds and plan-check questions

- **(a) Effort scaling with runtime-unknown counts:** Merge scan bounded by `--limit` (`<= 200`; Phase 1 acceptance run capped at `--limit 100` per Decision `7566034759` point 4) and `scan_cap = max(limit * 2, 200)` with exhaustion action `record the gap and continue` (exit `0`, reporting `pull_requests_read`, `requested_limit`, `window_exhausted`, and `window_gap_reason`); REST pagination remains bounded by `per_page=100` and `--max-pages` (`<= 100`, fail closed exit `3`); zero new REST endpoints are added; per-finding extraction is linear in already-fetched review comments.
- **(b) Stricter than parent authorities:** Adds fail-closed type validation (E6 checks 1 to 3, exit `3`) on Codex root `created_at` and optional commit/path/line fields; keeps `codex_review.unique_valid_findings = null` even when `valid_findings_raised == 0` so unmeasured peer layers never look measured; includes `p0_p1_total` and `other_or_no_reply` alongside `valid_findings_raised` and `not_valid_answers` so counts reconcile exactly with `summary.codex_p0_p1_findings`.
- **(c) Uncommitted/external dependencies:** None. All unit tests are 100% offline with temporary git repos and fake `gh`; live GitHub REST fields and layer-record observations were verified directly on `2026-12-09` via `gh api` (cited in `Live facts`).
- **(d) Routes depended on (`2b7255d217985e424b661915cc80cbc0ee08bab8`):**
  1. `Docs skip gate` (`.github/workflows/dotnet-verification.yml:15-34`, `scripts/docs-skip-gate.py:136-138, 164-165, 190-197`): `scripts/factory-baseline.py` and `scripts/tests/test_factory_baseline.py` are non-doc paths -> outputs `docs_only=false` and exits `0`, running full verification.
  2. `.NET verification` (`.github/workflows/dotnet-verification.yml:35-333, 428-495`; `scripts/build-file-gate.py:108-135`; `scripts/mutation-gate-inputs.py:76-80, 404-417`; `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py:568-613`; `scripts/check-verifier-tests.py:114-116, 1323-1331`; `scripts/azure-trigger-gate.py:17-59`; `scripts/check-dotnet-matrix.py:179-225`; `scripts/verify-worker-images.sh:1-40`; `scripts/tests/test_docs_skip_gate.py:297-305`): runs `Test the factory baseline script` (`python3 -I -m unittest discover -s scripts/tests -p test_factory_baseline.py -v`, `.github/workflows/dotnet-verification.yml:320-321`) with no workflow edit; build-file, mutation-input, mutation-runtime, verifier-test, Azure-trigger, matrix/worker-image, docs-skip-gate workflow test, and `terraform-verification` checks all accept because no `.csproj`/`.sln*`/lockfile, mutation input, `tests/Parchwell.Verifier*/`, `.github/workflows/`, `src/`, or `infra/` file changes.
  3. `Lifecycle verification` (`.github/workflows/dotnet-verification.yml:334-408`, `infra/scripts/phase/tests/test_workflow.py:867-874, 1001-1003`, `infra/scripts/lifecycle/check-offline.sh:89-121`): no workflow or infra/phase file changes, so all SHA-256 workflow pins (including `dotnet-verification.yml` `ffac8a4d...`) and `check-offline.sh` accept unchanged.
  4. `Codex review gate` (`.github/workflows/dotnet-verification.yml:409-427`, `scripts/codex-review-gate.py:1-21`): path-independent; exits `0` in `pull_request` mode and enforces Codex review judgement on `merge_group`.
  5. `docs-advisory` (`.github/workflows/docs-advisory.yml:1-23`, `scripts/check-docs.mjs:14-30`, `scripts/docs-rules.mjs:59-98`, `scripts/tests/docs-check.test.mjs:1-60`, `package.json:6-9`): scans tracked Markdown files only; touched files are `.py`.
  6. Python 3.12 isolated runtime (`python3 -I`, `.github/workflows/dotnet-verification.yml:321`).

## Sources

- `AGENTS.md:42, 45-57, 63-79, 113-114`; `docs/agents/antigravity.md:9, 13, 30, 34`; `docs/agents/factory.md:47-72, 115-134`; `docs/agents/factory-planning.md:1-34`; `docs/agents/factory-control.md:20, 31, 35-39, 43-58`; `docs/agents/factory-implementation.md:33, 36`; `docs/agents/factory-merge-autonomy.md:15-21, 24-35`; `docs/agents/pull-requests.md:13-16, 38, 47-49`.
- `.github/CODEOWNERS:1-19`; `.github/pull_request_template.md:1-16`; `.github/workflows/dotnet-verification.yml:15-495`; `.github/workflows/docs-advisory.yml:1-23`; `package.json:1-18`.
- `scripts/factory-baseline.py:22-27, 48-49, 85-108, 216-248, 414-421, 512-558, 718-907, 910-1062`; `scripts/tests/test_factory_baseline.py:160-265, 625-727, 773-790`; `scripts/codex-review-gate.py:1-21, 38`; `scripts/gate-route.py:18, 35-37`; `scripts/docs-skip-gate.py:136-138, 164-165, 190-197`; `scripts/tests/test_docs_skip_gate.py:297-305`; `scripts/build-file-gate.py:108-135`; `scripts/mutation-gate-inputs.py:76-80, 404-417`; `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py:568-613`; `scripts/check-verifier-tests.py:114-116, 1323-1331`; `scripts/azure-trigger-gate.py:17-59`; `scripts/check-dotnet-matrix.py:179-225`; `scripts/verify-worker-images.sh:1-40`; `scripts/check-docs.mjs:14-30`; `scripts/docs-rules.mjs:59-98`; `scripts/tests/docs-check.test.mjs:1-60`; `infra/scripts/phase/tests/test_workflow.py:867-874, 1001-1003`; `infra/scripts/lifecycle/check-offline.sh:89-121`.
- Issues, PRs, comments, and runs: `#854` (body and decision [`7566034759`](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/854#issuecomment-7566034759)), PR `#855` (`f1cf69246de6f21727e46406ad0a59bc4d82ec4d`), `#846` comment `7548453225`, `#806` comment `7463258689`, `#798` comment `7466321852`, PR `#847`, PR `#832`, PR `#831` (comments `4832735343`, `4832738407`, run `47933530909`), PR `#809` (run `47701795848`), PR `#767` (comment `4813495762`, run `47572258652`, job `145841138157`).

## Open questions for Hari

None.

## Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" whenever fulfilling the task requires changing a contract, requirement, scope path, or external boundary in this plan.
