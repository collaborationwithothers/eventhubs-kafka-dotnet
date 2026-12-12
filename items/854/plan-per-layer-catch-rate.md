# Contract-grade plan: per-layer-catch-rate (issue #854, Phase 1)

This plan extends `scripts/factory-baseline.py` with one read-only metric group (`per_layer_catch_rate`) that measures per-layer P0/P1 finding catch rates, `#861` machine-written cold-review round records, and existing `## Plan check` rounds over the script's merged pull-request window and linked issues. It adds no rule changes, no Azure credentials or runs, no model evaluation, and no workflow changes, because `.github/workflows/dotnet-verification.yml:326-327` already runs `scripts/tests/test_factory_baseline.py`. Where a layer leaves no machine-readable P0/P1 finding, disposition, or cross-layer finding ID record on GitHub, its unmeasured counts report `null` with an explicit ASCII reason, never `0`.

## Goal and authority

- **Issue:** `#854` ("Factory follow-up to #844: per-layer catch rate in the baseline script, then a pruning trial")
- **Pull request short name:** `per-layer-catch-rate` (single coherent PR covering Phase 1; no split)
- **Base commit (`main`):** `f718a37cabce14323b9c4500ce3f93f85ddf4296` (includes `#844` PR `#855`, `#861` PR `#862`, `#827` `plan_check_reading` and reading tools, `#821` startup read budgets, and `#873` merged through `2026-12-12`)
- **Authorities in creation order (`docs/agents/factory.md` "Item lifecycle" step 3):**
  1. Issue `#854` body (created `2026-12-09T20:02:52Z`, edited `2026-12-10T06:21:00Z`, author `haripraghash-bot`, `MEMBER`, trusted): defines Phase 1 (`per_layer_catch_rate` extending `scripts/factory-baseline.py`, six named layers, valid/unique/`Not valid:` counts, `null` with reason where no machine-readable record exists, window up to 100 PRs, gap recording on window exhaustion, reading `#861` machine-written cold-review PR comments and counting plan checks from existing `## Plan check` comments, no rule changes).
  2. Decision comment [`7566034759`](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/854#issuecomment-7566034759) (created `2026-12-09T21:14:24Z`, author `haripraghash-bot`, `MEMBER`, trusted; no `Confirmation: thumbs-up required`): approves Phase 1 as one metric group added to `scripts/factory-baseline.py`, starts after `#844` merges, requires a contract-grade plan written against `main`, sets the 100-PR upper bound on the window, and leaves Phase 2, open question 2 (cost measurement), and open question 3 (separate authority file) undecided.
  3. `ready-for-agent` label applied by `haripraghash` at `2026-12-09T22:02:57Z`.
  4. Decision comment [`7576637482`](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/854#issuecomment-7576637482) (created `2026-12-10T05:55:07Z`, author `haripraghash-bot`, `MEMBER`, trusted): did not approve Revision 2 and directed instrumentation first (`#861`, merged as PR `#862` at `fb1cbb42`, `2026-12-10T07:01:59Z`).
  5. Decision comment [`7577111693`](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/854#issuecomment-7577111693) (created `2026-12-10T06:16:13Z`, author `haripraghash-bot`, `MEMBER`, trusted): corrects point 3 of `7576637482` so Phase 1 may be planned as soon as `#861` merges without waiting for records to accumulate; requires the measurement run to report how many instrumented PRs it read; directs reading cold-review rounds from `#861` machine-written PR comments and counting plan checks from existing `## Plan check` comments; sets Braintrust (`telemetry-682-probe`, `docs/operations/factory-braintrust.md`) with `scripts/session-usage.py` fallback for Phase 2; keeps Phase 2 and open questions 2 and 3 undecided.
  6. Decision comment [`7651309876`](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/854#issuecomment-7651309876) (created `2026-12-12T12:09:04Z`, author `haripraghash-bot`, `MEMBER`, trusted): names Antigravity as the implementing tool under `AGENTS.md` "Implementer and reviewer", notes Revision 2 predates `#861`, notes Antigravity plan checking requires Hari's `## Approval`, and leaves Decisions `7566034759`, `7576637482`, and `7577111693` standing.
- **Approval and merge authority:** Changes files under `/scripts/` (class `H2`, `docs/agents/factory-merge-autonomy.md:29`; protected in `docs/agents/factory-implementation.md:33`) and is checked by an Antigravity plan-check subagent (`docs/agents/antigravity.md:30`; `docs/agents/factory-control.md:20, 31`). Therefore both plan approval (`## Approval` by Hari naming this revision and commit SHA) and pull-request merge wait for Hari.

## Scope

- **Files allowed to change (2 files):**
  1. `scripts/factory-baseline.py`
  2. `scripts/tests/test_factory_baseline.py`
- **Paths that must not change:**
  - `.github/workflows/` (including `.github/workflows/dotnet-verification.yml`, which already runs `scripts/tests/test_factory_baseline.py` at lines 326-327), `scripts/record-cold-review.py`, `scripts/startup-bytes.py`, `scripts/plan-reading.py`, `scripts/tests/test_docs_skip_gate.py`, `infra/scripts/phase/tests/test_workflow.py`.
  - `AGENTS.md`, `docs/`, `.agents/`, `.claude/`, `.codex/`, `.github/CODEOWNERS`, `.github/pull_request_template.md`, and root agent/lock files outside Scope (Phase 1 changes no rule).
  - `src/`, `tests/`, `scenarios/`, `results/`, `infra/`, `charts/`, root README/context files, `*.csproj`, `*.sln*`, `Directory.*.props`, `Directory.*.targets`, `packages*.lock.json`.
- **Size estimate (`plan-pr` Rule 4; `AGENTS.md` hard safety rule 11):** Estimate (`2026-12-12`, basis: comparison with existing `analyze_codex_findings`, `analyze_issue`, `build_report`, `render_markdown`, and tests in `scripts/factory-baseline.py` and `scripts/tests/test_factory_baseline.py` at `f718a37cabce14323b9c4500ce3f93f85ddf4296`): 2 files changed, approximately 500 to 650 lines added/modified (approximately 200 to 270 lines in `scripts/factory-baseline.py` and 300 to 380 lines in `scripts/tests/test_factory_baseline.py`).

## External contracts

### E1. CLI, REST reads, and window exhaustion

- Preserves every existing CLI flag, default, bound, and exit code in `scripts/factory-baseline.py:23-27, 95-120, 1257-1273`: `--limit` (`1..200`, default `50`), `--rev` (default `HEAD`), `--repo` (default `collaborationwithothers/eventhubs-kafka-dotnet`), `--format` (`json` or `markdown`, default `json`), `--max-pages` (`1..100`, default `20`); exit `0` success, `2` usage error (`factory-baseline: error: ...`), `3` runtime/API/payload error (`factory-baseline: error: ...`).
- Strictly read-only, Python 3.12 stdlib only (`python3 -I` safe), zero writes to disk, git, or GitHub, no `--paginate`, no GraphQL.
- Issues zero new GitHub REST endpoints beyond existing calls; `per_layer_catch_rate` uses only the local `git log` first-parent merge scan, already-fetched per-PR issue comments (`repos/{repo}/issues/{number}/comments`, `scripts/factory-baseline.py:925`), already-fetched per-PR review comments (`repos/{repo}/pulls/{number}/comments`, `scripts/factory-baseline.py:926`), and already-fetched deduplicated linked issue comments (`repos/{repo}/issues/{issue_number}/comments`, `scripts/factory-baseline.py:749`).
- `select_merged_prs(resolved_rev, limit)` (`scripts/factory-baseline.py:228-261`) keeps `scan_cap = max(limit * 2, 200)` on its single `git log --first-parent --merges -n <scan_cap>` call, and inspects all non-empty lines already returned in that stdout (without stopping the line scan early) to determine:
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
   - `measurement_status`: `"partial"`
   - `p0_p1_total`, `valid_findings_raised`, `unique_valid_findings`, `not_valid_answers`, `other_or_no_reply`: all `null`
   - `reason`: `"rounds_only_no_p0_p1_schema: plan_check_rounds counts clean vs blocking-findings Plan check comments on linked issues, but Blocking findings lists mix open questions and defects without P0/P1 severity, Fixed-in/Not-valid disposition threads, or PR-revision finding IDs"`
2. `control_session_check`:
   - `measurement_status`: `"unmeasured"`
   - all 5 count fields: `null`
   - `reason`: `"no_machine_readable_record: control-session check comments define no P0/P1 finding schema, Fixed-in/Not-valid disposition markers, or cross-layer finding IDs"`
3. `cold_review`:
   - When `cold_review_instrumentation["instrumented_pull_requests"] > 0`:
     - `measurement_status`: `"partial"`
     - `p0_p1_total`: `int >= 0` (exact count of `P0` + `P1` findings across all trusted `cold-review-record-v1` comments in the window)
     - `valid_findings_raised`, `unique_valid_findings`, `not_valid_answers`, `other_or_no_reply`: all `null`
     - `reason`: `"dispositions_and_cross_layer_unmeasured: cold-review-record-v1 records P0/P1 findings per round on instrumented PRs but carries no Fixed/Not-valid disposition or cross-layer finding ID"`
   - When `cold_review_instrumentation["instrumented_pull_requests"] == 0`:
     - `measurement_status`: `"unmeasured"`
     - all 5 count fields: `null`
     - `reason`: `"no_instrumented_pull_requests_in_window: no PR in the window has a trusted cold-review-record-v1 comment"`
4. `codex_review`:
   - `measurement_status`: `"partial"`
   - `p0_p1_total`: `int >= 0`
   - `valid_findings_raised`: `int >= 0`
   - `unique_valid_findings`: `null` (always `null`, even when `valid_findings_raised == 0`)
   - `not_valid_answers`: `int >= 0`
   - `other_or_no_reply`: `int >= 0`
   - `reason`: `"unique_valid_findings_unmeasured: peer PR layers either leave no machine-readable finding records (ci, merge_gate) or lack dispositions and cross-layer finding IDs (cold_review, including staged index reviews)"`
5. `ci`:
   - `measurement_status`: `"unmeasured"`
   - all 5 count fields: `null`
   - `reason`: `"no_machine_readable_record: GitHub check runs report job conclusions and workflow-line exit codes without P0/P1 finding counts, valid-vs-flaky or Not-valid dispositions, or source finding IDs"`
6. `merge_gate`:
   - `measurement_status`: `"unmeasured"`
   - all 5 count fields: `null`
   - `reason`: `"no_machine_readable_record: G1-G4 gates are report-only on pull_request events, enforce on ephemeral merge_group commits absent from PR commit lists, and emit no P0/P1 finding or Not-valid thread records"`

### E3. Per-finding and round extraction (`cold_review`, `codex_review`, and `plan_check`)

Every entry in `summary.per_layer_catch_rate.findings` uses this uniform 16-key dictionary:
`pull_request`, `issue`, `comment_id`, `layer`, `severity`, `round`, `mode`, `staged`, `revision`, `path`, `line`, `removed_line`, `disposition`, `valid`, `also_raised_by_other_layer`, `cross_layer_reason`.

- **`cold_review` records (`<!-- cold-review-record:v1 -->`) and `cold_review_instrumentation`:**
  - From already-fetched `pr_issue_comments` (`scripts/factory-baseline.py:925`, already filtered by `is_trusted_item`), select comments where `not is_codex_user(c)` and `require_optional_str(c, "body", f"PR #{pr_number} comment").startswith("<!-- cold-review-record:v1 -->")`.
  - Extract the ` ```json\n(.*?)\n``` ` (`re.DOTALL`) block and validate every field against E6 checks 4 to 6.
  - Sort qualifying comments within each PR by `(record["round"], require_int(c, "id", "cold-review record comment"))`; reject duplicate `round` numbers on the same PR with `RuntimeFailure` (exit `3`).
  - For each finding `f` in `record["findings"]` with `f["severity"] in ("P0", "P1")` (preserving `findings` list order within the round, excluding `"P2"`), emit one record in `findings`:
    - `pull_request`: `int` (`pr_number`)
    - `issue`: `int | None` (`linked_issue` of that PR)
    - `comment_id`: `int` (`c["id"]`)
    - `layer`: `"cold_review"`
    - `severity`: `"P0"` or `"P1"`
    - `round`: `int` (`record["round"]`)
    - `mode`: `"comprehensive"` or `"focused"` (`record["mode"]`)
    - `staged`: `bool` (`record["staged"]`)
    - `revision`: `str` (`record["reviewed_revision"]`)
    - `path`: `str` (`f["path"]`)
    - `line`: `int` (`f["line"]`)
    - `removed_line`: `bool` (`f["removed_line"]`)
    - `disposition`: `None`
    - `valid`: `None`
    - `also_raised_by_other_layer`: `None`
    - `cross_layer_reason`: `"cold_review_record_has_no_disposition_or_cross_layer_id"`
  - `summary.per_layer_catch_rate.cold_review_instrumentation` aggregates across all PRs in `pull_requests`:
    - `instrumented_pull_requests`: count of PRs with `>= 1` trusted `cold-review-record-v1` comment
    - `uninstrumented_pull_requests`: `len(pull_requests) - instrumented_pull_requests`
    - `rounds_recorded`: total count of trusted `cold-review-record-v1` comments across the window
    - `rounds_with_p0_p1`: count of those comments with `record["p0_p1_count"] > 0`
    - `rounds_clean`: count of those comments with `record["p0_p1_count"] == 0`
    - `p0_p1_findings_recorded`: total count of `P0`/`P1` findings across those comments

- **`codex_review` findings:**
  - From already-fetched `pr_review_comments` (`scripts/factory-baseline.py:926`), select every root inline review comment `c` where `is_codex_user(c)`, `c.get("in_reply_to_id") is None`, and `P0_P1_BADGE_RE.search(body)` (`!\[P[01] Badge\]`, `scripts/factory-baseline.py:50`).
  - Sort qualifying root comments within each PR by `(parse_utc(c.get("created_at")), require_int(c, "id", "Codex review comment"))`. For each root comment, emit one record in `findings`:
    - `pull_request`: `int` (`pr_number`)
    - `issue`: `int | None` (`linked_issue` of that PR)
    - `comment_id`: `int` (`c["id"]`)
    - `layer`: `"codex_review"`
    - `severity`: `"P0"` if `"![P0 Badge]"` is in `body`, else `"P1"` (`"P0"` takes precedence if both badges appear)
    - `round`: `None`
    - `mode`: `None`
    - `staged`: `None`
    - `revision`: non-empty `original_commit_id` if present, else non-empty `commit_id` if present, else `None`
    - `path`: non-empty `path` if present, else `None`
    - `line`: `original_line` if `type(val) is int`, else `line` if `type(val) is int`, else `None`
    - `removed_line`: `None`
    - `disposition` and `valid` (computed from replies `r` where `r.get("in_reply_to_id") == root_id`, `is_trusted_item(r)`, and `not is_codex_user(r)`, sorted by `(parse_utc(r.get("created_at")), require_int(r, "id", "review reply"))`, inspecting first line `lines[0]` if `splitlines()` else `""`):
      1. Any first line matches `FIX_REPLY_RE` (`^Fixed in \`([0-9a-f]{7,40})\``, `scripts/factory-baseline.py:51`) -> `disposition = "fixed"`, `valid = True`.
      2. Else any first line starts with `"Not valid:"` -> `disposition = "not_valid"`, `valid = False`.
      3. Else -> `disposition = "other_or_no_reply"`, `valid = None`.
    - `also_raised_by_other_layer`: `None`
    - `cross_layer_reason`: `"no_machine_readable_peer_finding_records_with_cross_layer_id"`

- **Ordering in `summary.per_layer_catch_rate.findings`:** For each PR in existing newest-merge-first order, emit that PR's `cold_review` findings (sorted by `(round, comment_id, finding_index)`) followed by that PR's `codex_review` findings (sorted by `(parse_utc(created_at), comment_id)`).

- **`plan_check_rounds` extraction:**
  - In `analyze_issue` (`scripts/factory-baseline.py:789-791`), for each trusted comment where `heading.startswith("## Plan check")`, inspect its lines using:
    - `PLAN_CHECK_CLEAN_RE = re.compile(r"^[\s#*_`-]*Blocking findings:\s*none[\s*_`.]*$", re.IGNORECASE)`
    - `PLAN_CHECK_BLOCKING_RE = re.compile(r"^[\s#*_`-]*Blocking findings:\s*$", re.IGNORECASE)`
  - Classify each comment as `"clean"` (clean match and no blocking match), `"blocking"` (blocking match and no clean match), or `"unclassified"` (neither or both).
  - Aggregate across deduplicated linked `issues` into `summary.per_layer_catch_rate.plan_check_rounds`:
    `linked_issues_with_plan_checks`, `rounds_total`, `rounds_with_blocking_findings`, `rounds_clean`, `rounds_unclassified`.

### E4. JSON output extension (`summary.per_layer_catch_rate`)

- Preserves `"schema": "factory-baseline-v1"` (`scripts/factory-baseline.py:1078`) and every existing key under top-level, `summary`, `pull_requests`, and `issues`.
- Adds `summary["per_layer_catch_rate"]` with keys:
  `requested_limit`, `pull_requests_read`, `linked_issues_read`, `window_exhausted`, `window_gap_reason`, `cold_review_instrumentation`, `plan_check_rounds`, `layers`, `findings`.
- Serialized with `json.dumps(report, indent=2, allow_nan=False)`.
- Exact reconciliation invariants:
  - `codex_row["p0_p1_total"] == sum(1 for f in findings if f["layer"] == "codex_review") == summary["codex_p0_p1_findings"]["p0_p1_total"]`
  - `codex_row["valid_findings_raised"] == sum(1 for f in findings if f["layer"] == "codex_review" and f["valid"] is True) == summary["codex_p0_p1_findings"]["fixed"]`
  - `codex_row["not_valid_answers"] == sum(1 for f in findings if f["layer"] == "codex_review" and f["valid"] is False) == summary["codex_p0_p1_findings"]["disputed_hari_replied"] + summary["codex_p0_p1_findings"]["disputed_unconfirmed"]`
  - `codex_row["other_or_no_reply"] == sum(1 for f in findings if f["layer"] == "codex_review" and f["valid"] is None) == summary["codex_p0_p1_findings"]["other_or_no_reply"]`
  - `codex_row["p0_p1_total"] == codex_row["valid_findings_raised"] + codex_row["not_valid_answers"] + codex_row["other_or_no_reply"]`
  - `cold_review_instrumentation["instrumented_pull_requests"] + cold_review_instrumentation["uninstrumented_pull_requests"] == pull_requests_read`
  - `cold_review_instrumentation["rounds_with_p0_p1"] + cold_review_instrumentation["rounds_clean"] == cold_review_instrumentation["rounds_recorded"]`
  - `cold_review_instrumentation["p0_p1_findings_recorded"] == sum(1 for f in findings if f["layer"] == "cold_review")`
  - When `cold_review_instrumentation["instrumented_pull_requests"] > 0`, `cold_review_row["p0_p1_total"] == cold_review_instrumentation["p0_p1_findings_recorded"]`; when `0`, `cold_review_row["p0_p1_total"] is None`.
  - `plan_check_rounds["rounds_total"] == plan_check_rounds["rounds_with_blocking_findings"] + plan_check_rounds["rounds_clean"] + plan_check_rounds["rounds_unclassified"] == summary["plan_check_reading"]["plan_checks_total"]`
  - `plan_check_rounds["linked_issues_with_plan_checks"] == summary["plan_check_reading"]["items_with_plan_checks"]`

### E5. Markdown output extension (`render_markdown`)

Adds one new section `## Per-layer catch rate` after `## Codex P0/P1 findings and dispositions` and before `## Repo-wide post_merge_escapes` (`scripts/factory-baseline.py:1240-1243`):

```markdown
## Per-layer catch rate

- Pull requests read: `<pull_requests_read>` (requested `<requested_limit>`, linked issues `<linked_issues_read>`, window exhausted `<true|false>`, gap `<window_gap_reason or none>`)
- Cold-review instrumentation: `<instrumented_pull_requests>` instrumented PRs (`<uninstrumented_pull_requests>` uninstrumented), `<rounds_recorded>` rounds (`<rounds_with_p0_p1>` with P0/P1, `<rounds_clean>` clean), `<p0_p1_findings_recorded>` P0/P1 findings
- Plan-check rounds (linked issues): `<rounds_total>` rounds across `<linked_issues_with_plan_checks>` issues (`<rounds_with_blocking_findings>` with blocking findings, `<rounds_clean>` clean, `<rounds_unclassified>` unclassified)

| Layer | Status | P0/P1 total | Valid (fixed) | Unique valid | Not valid | Other/no reply | Reason |
|---|---|---:|---:|---:|---:|---:|---|
| <layer> | <measurement_status> | <fmt_val> | <fmt_val> | <fmt_val> | <fmt_val> | <fmt_val> | <reason> |
```

`fmt_val` renders `None` as `null` (`scripts/factory-baseline.py:1099-1100`), and `window_gap_reason` renders as `none` when `None`. The entire Markdown output must pass `output.isascii()` (`scripts/factory-baseline.py:1252-1253`).

### E6. Enforced checks and standing fixture rule

All existing `#844` and `#827` input and payload checks in `scripts/factory-baseline.py` stay unchanged. New enforced checks added by this plan (all fail closed with exit `3` and stderr prefixed `factory-baseline: error: `):

1. Every qualifying Codex P0/P1 root review comment's `created_at` must be a valid ISO-8601 timestamp string with timezone offset (`parse_utc`), else `RuntimeFailure`.
2. Optional fields `original_commit_id`, `commit_id`, and `path` on a qualifying Codex P0/P1 root review comment, when present and not `None`, must be `str`, else `RuntimeFailure`.
3. Optional fields `original_line` and `line` on a qualifying Codex P0/P1 root review comment, when present and not `None`, must have `type(val) is int` (rejecting `bool`, `str`, `float`), else `RuntimeFailure`.
4. Every trusted non-Codex PR issue comment starting with `<!-- cold-review-record:v1 -->` must contain a valid ` ```json\n...\n``` ` JSON object (`dict`) with `schema == "cold-review-record-v1"`, `pull_request == pr_number` (`type(val) is int`), `round` (`type(val) is int` and `val >= 1`), `mode in ("comprehensive", "focused")`, `reviewed_revision` (`isinstance(val, str)` matching `^[0-9a-f]{40}$`), `staged` (`type(val) is bool`), `p0_p1_count` (`type(val) is int` and `val >= 0`), and `findings` (`isinstance(val, list)`), else `RuntimeFailure`.
5. No two trusted `cold-review-record-v1` comments on the same PR may carry the same `round` (`int`), else `RuntimeFailure`.
6. Every element of `record["findings"]` must be a `dict` with `severity in ("P0", "P1", "P2")`, `path` a non-empty `str`, `line` (`type(val) is int` and `val >= 1`), and `removed_line` (`type(val) is bool`), and `sum(1 for f in findings if f["severity"] in ("P0", "P1")) == record["p0_p1_count"]`, else `RuntimeFailure`.
7. JSON output enforces `allow_nan=False` and Markdown output enforces `.isascii()`, else `RuntimeFailure`.

**Standing fixture rule (`plan-pr` Rule 2) and authorized existing-test update:** When an existing test's fixture is rejected by a new check, the implementer does exactly one of: (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce. The rule never permits removing a case, loosening an assertion, or changing a check. The PR implementation notes list each change with the check that forces it.

In `scripts/tests/test_factory_baseline.py` at `f718a37cabce14323b9c4500ce3f93f85ddf4296`, 15 of the 16 existing tests satisfy checks 1 to 7 without modification, and this plan explicitly authorizes one additive-schema assertion update: in `test_plan_check_reading_keys_additive` (`scripts/tests/test_factory_baseline.py:1052-1058`), add `"per_layer_catch_rate"` to the expected `set(rep["summary"])` set while keeping exact set equality and every other assertion unchanged.

## Numbered requirements

- **R1 (Window cap and exhaustion reporting):** WHEN `select_merged_prs` scans up to `scan_cap = max(limit * 2, 200)` first-parent merges on `resolved_rev`, THEN it computes `has_older_merges_beyond_limit` without issuing extra git commands and sets `window_exhausted` and `window_gap_reason` per E1 (`selection_scan_capped`, `history_shorter_than_limit`, `limit_cap_reached`, or `None`), recording the gap and continuing (exit `0`) on every exhaustion case, including zero PR merges in history.
- **R2 (Codex per-finding extraction and fail-closed validation):** WHEN extracting `codex_review` P0/P1 findings from each PR's review comments, THEN select root Codex comments matching `P0_P1_BADGE_RE`, sort deterministically by `(parse_utc(created_at), id)`, apply E3 severity (`P0` precedence), `round`/`mode`/`staged`/`removed_line = None`, optional `revision`/`path`/`line` fallbacks, and trusted non-Codex reply precedence (`fixed` > `not_valid` > `other_or_no_reply` mapping `valid` to `True`/`False`/`None`), set `also_raised_by_other_layer = None` and `cross_layer_reason = "no_machine_readable_peer_finding_records_with_cross_layer_id"`, and exit `3` (`RuntimeFailure`) on any E6 check 1 to 3 violation.
- **R3 (Cold-review record parsing and instrumentation reporting):** WHEN inspecting each PR's trusted non-Codex issue comments, THEN parse every `<!-- cold-review-record:v1 -->` JSON payload per E3 and E6 checks 4 to 6, reject malformed payloads, mismatched `p0_p1_count`, or duplicate `round` numbers on the same PR with exit `3` (`RuntimeFailure`), sort rounds by `(round, comment_id)`, emit `cold_review` P0/P1 findings (excluding `P2`) into `findings` per E3, and compute `cold_review_instrumentation` (`instrumented_pull_requests`, `uninstrumented_pull_requests`, `rounds_recorded`, `rounds_with_p0_p1`, `rounds_clean`, `p0_p1_findings_recorded`) per E3 and E4.
- **R4 (Plan-check round classification):** WHEN analyzing `## Plan check` comments on deduplicated linked issues in `analyze_issue`, THEN classify each comment per E3 as `"clean"`, `"blocking"`, or `"unclassified"` without adding new formatting rules or REST calls, and aggregate `plan_check_rounds` per E3 and E4 reconciling with `summary.plan_check_reading`.
- **R5 (Six-layer aggregation and null convention):** WHEN building `summary.per_layer_catch_rate.layers`, THEN emit the 6 layers in E2's fixed order: `plan_check` (`"partial"`, all 5 counts `None`, E2 `reason`); `cold_review` (`"partial"` with `p0_p1_total` = `cold_review_instrumentation.p0_p1_findings_recorded` and other 4 counts `None` when `instrumented_pull_requests > 0`, else `"unmeasured"` with all 5 counts `None`); `codex_review` (`"partial"`, exact counts reconciling with `findings` and `summary.codex_p0_p1_findings`, `unique_valid_findings = None`); and `control_session_check`, `ci`, `merge_gate` (`"unmeasured"`, all 5 counts `None`, never `0`, E2 pinned ASCII `reason` strings).
- **R6 (Additive JSON contract and zero extra REST calls):** WHEN emitting JSON, THEN preserve `"schema": "factory-baseline-v1"` and every existing field, include `summary.per_layer_catch_rate` per E4 with `allow_nan=False`, and issue zero new GitHub REST endpoints (no `--paginate`, no GraphQL, strictly read-only).
- **R7 (ASCII Markdown rendering):** WHEN emitting `--format markdown`, THEN render `## Per-layer catch rate` per E5 between `## Codex P0/P1 findings and dispositions` and `## Repo-wide post_merge_escapes`, including all three summary bullets (`Pull requests read`, `Cold-review instrumentation`, `Plan-check rounds (linked issues)`) and the 6-layer table, rendering `None` counts as `null` and `window_gap_reason = None` as `none`, and enforce `output.isascii()`.
- **R8 (Existing test and scope preservation):** WHEN running the existing suite in `scripts/tests/test_factory_baseline.py`, THEN all 16 existing tests pass with only the authorized `"per_layer_catch_rate"` addition to `set(rep["summary"])` in `test_plan_check_reading_keys_additive`, zero loosened assertions or deleted cases, and zero edits outside Scope.

## Invariants and safety rules

- Strictly read-only: zero writes to disk, git, or GitHub; no Azure credentials or workflow dispatches; no model evaluation; no `--paginate` or GraphQL (`AGENTS.md:42, 45, 113-114`).
- Untrusted GitHub authors (`author_association` outside `OWNER`/`MEMBER`/`COLLABORATOR`, other than Codex `id == 199175422`, `type == "Bot"`) are ignored (`AGENTS.md:50`).
- Every unmeasured count is `null` with an explicit ASCII reason, never `0` (`AGENTS.md:49`; Issue `#854`).
- No rule, workflow, template, scenario, expected outcome, or result file changes (`AGENTS.md:46-47, 52-57`; Issue `#854` Out of scope).
- Cross-check invariants in E4 hold across `summary.per_layer_catch_rate`, `summary.codex_p0_p1_findings`, and `summary.plan_check_reading` on every run.
- External behaviour (`plan-pr` Rule 1): none; this plan relies on no Kafka, librdkafka, Confluent.Kafka, or Azure Event Hubs behaviour. GitHub REST payload shapes, `#861` `cold-review-record-v1` comments, and `## Plan check` comment headers are verified by live reads in `Live facts` below.

## Test map

All new tests live in `scripts/tests/test_factory_baseline.py` (`unittest.TestCase`), 100% offline using temporary git repositories and the existing fake `gh` shim with zero network calls:

| Req | Test method(s) | Exact inputs and boundaries | Literal expected result |
|---|---|---|---|
| R1 | `test_per_layer_window_exhaustion_states` | Six temp-repo cases: (a) 1 PR merge, `--limit 1`; (b) 2 PR merges, `--limit 1`; (c) 1 PR merge, `--limit 5`; (d) 1 PR merge + 199 non-PR merges, `--limit 2`; (e) 0 PR merges, `--limit 1`; (f) 1 PR merge + 199 non-PR merges, `--limit 1` | Every run exits `0`; `(pull_requests_read, requested_limit, window_exhausted, window_gap_reason)` equals: (a) `(1, 1, False, None)`; (b) `(1, 1, True, "limit_cap_reached")`; (c) `(1, 5, True, "history_shorter_than_limit")`; (d) `(1, 2, True, "selection_scan_capped")`; (e) `(0, 1, True, "history_shorter_than_limit")` with `cold_review` `("unmeasured", p0_p1_total=None)` and `codex_review` `("partial", p0_p1_total=0, valid_findings_raised=0, unique_valid_findings=None, not_valid_answers=0, other_or_no_reply=0)`; (f) `(1, 1, True, "limit_cap_reached")` |
| R2 | `test_per_layer_codex_finding_records_and_validation` | (a) PR `#1` linked to issue `#10` with 5 Codex roots supplied out of chronological order: id `20` (`2026-12-01T02:00:00Z`, `![P1 Badge]`, `commit_id="bbb2222"`, `line=42`, `path="scripts/b.py"`, `Not valid: ok` reply), id `10` (`2026-12-01T01:00:00Z`, `![P0 Badge] ![P1 Badge]`, `original_commit_id="aaa1111"`, `commit_id="zzz9999"`, `original_line=15`, `line=99`, `path="scripts/a.py"`, both `Not valid: no` and `Fixed in \`abcdef1\`` replies), id `30` (`2026-12-01T03:00:00Z`, `![P1 Badge]`, no commit/path/line fields, untrusted `NONE` reply `Fixed in \`9999999\`` + trusted non-backticked `Fixed in abcdef1`), id `40` (`2026-12-01T04:00:00Z`, `<!-- codex-security-review-finding:v1 -->` + `![P1 Badge]`, `original_commit_id="ccc3333"`, `original_line=8`, `path="scripts/c.py"`, `Fixed in \`1234567\``), id `50` (`<!-- codex-security-review-finding:v1 -->` + `![P2 Badge]`, excluded); (b) 5 malformed-root cases: missing `created_at`, `original_commit_id=123`, `path=123`, `original_line=True`, `line="42"` | (a) Exit `0`; `findings` has exact length `4` ordered by `comment_id` `[10, 20, 30, 40]`, with exact tuples `(severity, round, mode, staged, revision, path, line, removed_line, disposition, valid, also_raised_by_other_layer, cross_layer_reason)` equal to: `10`: `("P0", None, None, None, "aaa1111", "scripts/a.py", 15, None, "fixed", True, None, "no_machine_readable_peer_finding_records_with_cross_layer_id")`; `20`: `("P1", None, None, None, "bbb2222", "scripts/b.py", 42, None, "not_valid", False, None, "no_machine_readable_peer_finding_records_with_cross_layer_id")`; `30`: `("P1", None, None, None, None, None, None, None, "other_or_no_reply", None, None, "no_machine_readable_peer_finding_records_with_cross_layer_id")`; `40`: `("P1", None, None, None, "ccc3333", "scripts/c.py", 8, None, "fixed", True, None, "no_machine_readable_peer_finding_records_with_cross_layer_id")`; all have `pull_request=1, issue=10, layer="codex_review"`. (b) Each malformed case exits `3` with stderr starting `"factory-baseline: error: "` |
| R3 | `test_per_layer_cold_review_records_and_validation` | (a) 2 PRs (`#2` newest uninstrumented, `#1` linked to issue `#10` with round 2 `focused` clean + round 1 `comprehensive` `staged=True` having 1 `P0` + 1 `P1` + 1 `P2` supplied out of round order, plus an untrusted `NONE` `cold-review-record-v1` comment on `#2`); (b) 6 malformed `cold-review-record-v1` cases: bad JSON, `pull_request` mismatch, duplicate `round`, `p0_p1_count` mismatch, `line=True`, non-40-hex `reviewed_revision` | (a) Exit `0`; `cold_review_instrumentation == {"instrumented_pull_requests": 1, "uninstrumented_pull_requests": 1, "rounds_recorded": 2, "rounds_with_p0_p1": 1, "rounds_clean": 1, "p0_p1_findings_recorded": 2}`; `findings` has exact length `2` (excluding `P2` and untrusted comment) ordered round 1 `P0`, `P1` with `layer="cold_review"`, `issue=10`, `round=1`, `mode="comprehensive"`, `staged=True`, `disposition=None`, `valid=None`, `also_raised_by_other_layer=None`, `cross_layer_reason="cold_review_record_has_no_disposition_or_cross_layer_id"`; `cold_review` layer row has `measurement_status="partial"`, `p0_p1_total=2`, other 4 counts `None`. (b) Each malformed case exits `3` with stderr starting `"factory-baseline: error: "` |
| R4 | `test_per_layer_plan_check_rounds_classification` | 2 PRs linked to 2 issues (`#10` with `Blocking findings:` and `Blocking findings: none`; `#11` with `### Blocking findings:` and one `## Plan check` comment with neither header plus an untrusted `NONE` `## Plan check` comment) | Exit `0`; `plan_check_rounds == {"linked_issues_with_plan_checks": 2, "rounds_total": 4, "rounds_with_blocking_findings": 2, "rounds_clean": 1, "rounds_unclassified": 1}` matching `summary.plan_check_reading.plan_checks_total == 4` and `items_with_plan_checks == 2`; `plan_check` layer row has `measurement_status="partial"`, all 5 count fields `None`, and exact E2 `reason` |
| R5, R6 | `test_per_layer_summary_nulls_invariants_and_no_extra_routes` | Run A: 2 PRs (PR `#1` linked to issue `#10` with 1 `cold_review` P1 + 1 fixed Codex P0 + 1 `Not valid:` Codex P1; PR `#2` unlinked with 1 `other_or_no_reply` Codex P1); Run B: 1 PR with 0 `cold-review-record-v1` comments and 0 Codex findings | Exit `0`, `schema == "factory-baseline-v1"`, `layers` names equal `["plan_check", "control_session_check", "cold_review", "codex_review", "ci", "merge_gate"]`; Run A `linked_issues_read=1`, `cold_review` has `measurement_status="partial"`, `p0_p1_total=1`, other 4 counts `None`; `codex_review` has `measurement_status="partial"`, `p0_p1_total=3`, `valid_findings_raised=1`, `unique_valid_findings=None`, `not_valid_answers=1`, `other_or_no_reply=1` matching `summary.codex_p0_p1_findings` and `findings`, `findings` ordered `cold_review` then `codex_review` within PR `#1`, and `control_session_check`/`ci`/`merge_gate` `unmeasured` with all 5 counts `None`; Run B `cold_review` has `measurement_status="unmeasured"`, `p0_p1_total=None` and `codex_review` has `valid_findings_raised=0, unique_valid_findings=None`; recorded fake `gh` calls contain zero `check-runs`, `actions/runs`, `graphql`, or `--paginate` arguments |
| R7 | `test_per_layer_markdown_output` | Run 1: 2 PR merges, `--limit 1 --format markdown`, newest PR unlinked with 1 `cold_review` round (`1` P0) + 1 fixed Codex P1 + 1 `Not valid:` Codex P1; Run 2: 1 PR linked to `#10` with 1 clean `## Plan check`, `--limit 1 --format markdown`, `window_gap_reason=None`, 0 instrumented PRs | Exit `0`, `out.isascii()` is `True`; `## Per-layer catch rate` index > `## Codex P0/P1 findings and dispositions` index and < `## Repo-wide post_merge_escapes` index; Run 1 contains `- Pull requests read: \`1\` (requested \`1\`, linked issues \`0\`, window exhausted \`true\`, gap \`limit_cap_reached\`)`, `- Cold-review instrumentation: \`1\` instrumented PRs (\`0\` uninstrumented), \`1\` rounds (\`1\` with P0/P1, \`0\` clean), \`1\` P0/P1 findings`, `- Plan-check rounds (linked issues): \`0\` rounds across \`0\` issues (\`0\` with blocking findings, \`0\` clean, \`0\` unclassified)`, `| cold_review | partial | 1 | null | null | null | null |`, `| codex_review | partial | 2 | 1 | null | 1 | 0 |`, and `null` for unmeasured rows; Run 2 shows `window exhausted \`false\`, gap \`none\``, `| cold_review | unmeasured | null |`, and `1` clean plan-check round |
| R8 | Existing 16 tests in `scripts/tests/test_factory_baseline.py` | Unmodified except adding `"per_layer_catch_rate"` to `set(rep["summary"])` in `test_plan_check_reading_keys_additive` | All 16 existing tests pass (exit `0`) |

## Deployment assumptions and live facts

- **Deployment assumptions:** None. Runs locally and in CI with Python 3.12 stdlib, local `git`, and existing GitHub REST routes.
- **Live facts (`docs/agents/factory-planning.md:8`, verified `2026-12-09` and `2026-12-12` via `gh api` on immutable repository records):**
  1. `GET repos/collaborationwithothers/eventhubs-kafka-dotnet/pulls/855` (merged `2026-12-09T22:04:13Z`, `merge_commit_sha` `f1cf69246de6f21727e46406ad0a59bc4d82ec4d`): confirms `#844` merged and its PR body records the first `--limit 50 --format markdown` baseline output.
  2. `GET repos/collaborationwithothers/eventhubs-kafka-dotnet/pulls/862` (merged `2026-12-10T07:01:59Z`, `#861`): merged `scripts/record-cold-review.py`, which posts `<!-- cold-review-record:v1 -->` (`schema: "cold-review-record-v1"`) PR comments.
  3. Live `<!-- cold-review-record:v1 -->` PR comments inspected `2026-12-12` across 8 merged PRs (`#888`, `#882`, `#878`, `#877`, `#874`, `#871`, `#870`, `#865`): 19 trusted comments total, all passing E6 checks 4 to 6 (for example `GET repos/collaborationwithothers/eventhubs-kafka-dotnet/issues/comments/7630553372` on PR `#882`, round `1`, `mode="comprehensive"`, `staged=True`, `p0_p1_count=4`, `findings` carrying `severity`, `path`, `line`, `removed_line`, `text`, and no disposition or cross-layer finding ID).
  4. Live `## Plan check` comments inspected `2026-12-09` (`7548453225` on `#846`, `7463258689` on `#806`, `7466321852` on `#798`) and `2026-12-12` (37 comments across 8 issues `#885`, `#873`, `#827`, `#875`, `#826`, `#821`, `#846`, `#854`, including `7650165503` using `### Blocking findings:` and `7650219209` using `Blocking findings: none` on `#885`): all 37 classify cleanly into `clean` or `blocking` (`0` unclassified), while `Blocking findings:` lists mix open questions and defects without P0/P1 severity or disposition threads.
  5. `GET repos/collaborationwithothers/eventhubs-kafka-dotnet/pulls/767/comments?per_page=100&page=1` (`2026-12-05T21:44:12Z`, comment `4813495762`) and `GET repos/collaborationwithothers/eventhubs-kafka-dotnet/pulls/831/comments?per_page=100&page=1` (`2026-12-07T22:06:11Z`, comment `4832735343`, reply `4832738407`): confirm exact machine-readable Codex review comment fields and reply markers (`Fixed in` / `Not valid:`).
  6. `GET repos/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/47572258652/jobs?per_page=100&page=1` and `check-runs/145841138157/annotations?per_page=100&page=1`, plus `actions/runs/47701795848` (`merge_group`, PR `#809`) and `actions/runs/47933530909` (`merge_group`, PR `#831`): confirm CI check runs lack P0/P1 finding/validity/source-identity records and merge-group gate failures run on ephemeral queue commits absent from PR commit lists.

## Deferred work

1. **Cross-layer finding identity and disposition records for `cold_review`, `plan_check`, `control_session_check`, `ci`, and `merge_gate`:**
   - **Evidence:** Live facts 2 to 6 above, plus `scripts/record-cold-review.py:225-248`, `docs/agents/factory-planning.md:7`, `docs/agents/factory-control.md:35-39, 43-58`, `scripts/codex-review-gate.py:16-17`, and `scripts/gate-route.py:18, 35-37`.
   - **On verdict path and why deferral is permitted:** Blocks downstream Phase 2 item (a) (and `#825`), not Phase 1's own completion. Issue `#854` Phase 1 and Decision `7577111693` points 1 and 2 require reading `#861`'s `cold-review-record-v1` comments and existing `## Plan check` comments with no new formatting rule for agents, and reporting `null` with a reason wherever disposition or cross-layer data is absent.
   - **Responsible session / successor action:** After Phase 1 merges and instrumented PRs accumulate, Hari reviews the `--limit 100` measurement output and decides whether Phase 2 item (a) needs further disposition/cross-layer-ID instrumentation or proceeds on existing data.
   - **Completion evidence:** Merged Phase 1 PR plus a `--limit 100` baseline measurement run on `main` reporting `cold_review_instrumentation.instrumented_pull_requests`.
   - **Gate it blocks:** Phase 2 item (a) ("Drop or merge the review layer with the fewest unique valid findings, if phase 1 shows it caught none that no other layer caught") cannot cite automated `unique_valid_findings` counts while `unique_valid_findings` remains `null`.
2. **Phase 2 (pruning trial), open question 2 (cost measurement), and open question 3 (separate authority file):**
   - **Evidence:** Decisions `7566034759` point 4 and `7577111693` points 3 and 4, `docs/agents/factory.md:134`, and `docs/operations/factory-braintrust.md` ("Do not report costs").
   - **On verdict path and why deferral is permitted:** Explicitly outside Phase 1 scope under Decisions `7566034759` point 4 and `7577111693` point 4; requires Hari's separate decisions and a model-evaluation plan naming the Braintrust `telemetry-682-probe` route (`scripts/session-usage.py` fallback) and satisfying `docs/agents/factory-edge-cases.md` "Model evaluation sample size".
   - **Responsible session / successor action:** Hari decides Phase 2 scope and open questions 2 and 3.
   - **Gate it blocks:** Any Phase 2 branch, model evaluation, or rule pruning.

## Acceptance commands and evidence

1. `python3 -I -m unittest discover -s scripts/tests -p test_factory_baseline.py -v` -> exit `0` (all 16 existing tests plus all 6 new tests pass).
2. `python3 -I scripts/factory-baseline.py --limit 100 --format markdown` (after ensuring local git history covers at least 100 first-parent PR merges via read-only `git fetch --depth=250 origin main` if shallow, or noting shallow `history_shorter_than_limit` gap if unshallowing is unavailable) -> exit `0`, ASCII-only Markdown containing `## Per-layer catch rate`, `Cold-review instrumentation:` (reporting how many instrumented PRs were read per Decision `7577111693` point 1), and `Plan-check rounds (linked issues):`, recorded in PR implementation notes without committing generated output.
3. `npm run check:docs` and `npm run test:docs` -> exit `0` (zero warnings in touched files; any pre-existing warnings in untouched files take one blanket line in the PR description under `docs/agents/pull-requests.md` rule 8).
4. `python3 -I scripts/startup-bytes.py check --rev HEAD` -> exit `0` (`startup-bytes: PASS 15 cells`).
5. Hosted required checks `.NET verification` (including `Test the factory baseline script` at `.github/workflows/dotnet-verification.yml:326-327` and `Check startup read budgets` at `:330-331`), `Lifecycle verification`, and `Codex review gate` pass on PR head.

## Bounds and plan-check questions

- **(a) Effort scaling with runtime-unknown counts:** Merge scan bounded by `--limit` (`<= 200`; Phase 1 acceptance run capped at `--limit 100` per Decision `7566034759` point 4) and `scan_cap = max(limit * 2, 200)` with exhaustion action `record the gap and continue` (exit `0`, reporting `pull_requests_read`, `requested_limit`, `window_exhausted`, and `window_gap_reason`); REST pagination remains bounded by `per_page=100` and `--max-pages` (`<= 100`, fail closed exit `3`); zero new REST endpoints are added; per-finding and round extraction is linear in already-fetched comments.
- **(b) Stricter than parent authorities:** Adds fail-closed validation (E6 checks 1 to 6, exit `3`) on Codex root `created_at`/optional fields and on `cold-review-record-v1` JSON structure, `round` uniqueness per PR, and `p0_p1_count` consistency; keeps `codex_review.unique_valid_findings = null` even when `valid_findings_raised == 0` so unmeasured cross-layer overlap never reads as `0`; includes `p0_p1_total` and `other_or_no_reply` alongside `valid_findings_raised` and `not_valid_answers` so counts reconcile with `summary.codex_p0_p1_findings`.
- **(c) Uncommitted/external dependencies:** None. All unit tests are 100% offline with temporary git repos and fake `gh`; live GitHub REST fields, `#861` `cold-review-record-v1` payloads, and `## Plan check` headers were verified directly on `2026-12-09` and `2026-12-12` via `gh api` (cited in `Live facts`).
- **(d) Routes depended on (`f718a37cabce14323b9c4500ce3f93f85ddf4296`):**
  1. `Docs skip gate` (`.github/workflows/dotnet-verification.yml:15-34`, `scripts/docs-skip-gate.py:136-138, 164-165, 190-197`): `scripts/factory-baseline.py` and `scripts/tests/test_factory_baseline.py` are non-doc paths -> outputs `docs_only=false` and exits `0`, running full verification.
  2. `.NET verification` (`.github/workflows/dotnet-verification.yml:35-345, 440-495`; `scripts/build-file-gate.py:108-135`; `scripts/mutation-gate-inputs.py:76-80, 404-417`; `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py:568-613`; `scripts/check-verifier-tests.py:114-116, 1323-1331`; `scripts/azure-trigger-gate.py:17-59`; `scripts/check-dotnet-matrix.py:179-225`; `scripts/verify-worker-images.sh:1-40`; `scripts/tests/test_docs_skip_gate.py:290-311`; `scripts/startup-bytes.py:318-333, 384-406`): runs `Test the factory baseline script` (`python3 -I -m unittest discover -s scripts/tests -p test_factory_baseline.py -v`, `.github/workflows/dotnet-verification.yml:326-327`) with no workflow edit; `Check startup read budgets` (`scripts/startup-bytes.py:318-333, 384-406`, `.github/workflows/dotnet-verification.yml:330-331`) inspects `docs/engineering/startup-budgets.md` and `.agents/skills/*/SKILL.md` only and accepts; build-file, mutation-input, mutation-runtime, verifier-test, Azure-trigger, matrix/worker-image, docs-skip-gate workflow test, and `terraform-verification` checks all accept because no `.csproj`/`.sln*`/lockfile, mutation input, `tests/Parchwell.Verifier*/`, `.github/workflows/`, `src/`, or `infra/` file changes.
  3. `Lifecycle verification` (`.github/workflows/dotnet-verification.yml:346-420`, `infra/scripts/phase/tests/test_workflow.py:867-874, 1001-1003`, `infra/scripts/lifecycle/check-offline.sh:89-121`): no workflow or infra/phase file changes, so all SHA-256 workflow pins (including `dotnet-verification.yml` `2f89f567...`) and `check-offline.sh` accept unchanged.
  4. `Codex review gate` (`.github/workflows/dotnet-verification.yml:421-439`, `scripts/codex-review-gate.py:1-21`): path-independent; exits `0` in `pull_request` mode and enforces Codex review judgement on `merge_group`.
  5. `docs-advisory` (`.github/workflows/docs-advisory.yml:1-23`, `scripts/check-docs.mjs:14-30`, `scripts/docs-rules.mjs:59-98`, `scripts/tests/docs-check.test.mjs:1-60`, `package.json:6-9`): scans tracked Markdown files only; touched files are `.py`.
  6. Python 3.12 isolated runtime (`python3 -I`, `.github/workflows/dotnet-verification.yml:327`).

## Sources

- `AGENTS.md:42, 45-57, 63-80, 113-114`; `docs/agents/antigravity.md:9, 13, 30, 34`; `docs/agents/factory.md:47-72, 115-136`; `docs/agents/factory-planning.md:1-33`; `docs/agents/factory-control.md:20, 31, 35-39, 43-59`; `docs/agents/factory-implementation.md:33, 36`; `docs/agents/factory-merge-autonomy.md:15-21, 24-35`; `docs/agents/factory-edge-cases.md:1-37`; `docs/agents/pull-requests.md:13-16, 38, 47-49`; `docs/operations/factory-braintrust.md:1-50`; `docs/engineering/startup-budgets.md:1-40`.
- `.github/CODEOWNERS:1-19`; `.github/pull_request_template.md:1-16`; `.github/workflows/dotnet-verification.yml:15-495`; `.github/workflows/docs-advisory.yml:1-23`; `package.json:1-18`.
- `scripts/factory-baseline.py:23-27, 46-56, 95-120, 228-261, 426-447, 524-572, 748-885, 897-1105, 1223-1273`; `scripts/tests/test_factory_baseline.py:155-215, 662-765, 810-860, 1040-1082`; `scripts/record-cold-review.py:1-48, 225-248`; `scripts/startup-bytes.py:318-333, 384-406`; `scripts/session-usage.py:1-40`; `scripts/plan-reading.py:1-40`; `scripts/codex-review-gate.py:1-21`; `scripts/gate-route.py:1-40`; `scripts/docs-skip-gate.py:136-138, 164-165, 190-197`; `scripts/tests/test_docs_skip_gate.py:290-311`; `scripts/build-file-gate.py:108-135`; `scripts/mutation-gate-inputs.py:76-80, 404-417`; `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py:568-613`; `scripts/check-verifier-tests.py:114-116, 1323-1331`; `scripts/azure-trigger-gate.py:17-59`; `scripts/check-dotnet-matrix.py:179-225`; `scripts/verify-worker-images.sh:1-40`; `scripts/check-docs.mjs:14-30`; `scripts/docs-rules.mjs:59-98`; `scripts/tests/docs-check.test.mjs:1-60`; `infra/scripts/phase/tests/test_workflow.py:867-874, 1001-1003`; `infra/scripts/lifecycle/check-offline.sh:89-121`.
- Issues, PRs, comments, and runs: `#854` (body and decisions [`7566034759`](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/854#issuecomment-7566034759), [`7576637482`](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/854#issuecomment-7576637482), [`7577111693`](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/854#issuecomment-7577111693), [`7651309876`](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/854#issuecomment-7651309876)), PR `#855` (`f1cf69246de6f21727e46406ad0a59bc4d82ec4d`), PR `#862` (`fb1cbb42`, `#861`), `#885` (`7650165503`, `7650219209`), `#846` (`7548453225`), `#806` (`7463258689`), `#798` (`7466321852`), PR `#882` (`7630553372`), PR `#831` (`4832735343`, `4832738407`, run `47933530909`), PR `#809` (run `47701795848`), PR `#767` (`4813495762`, run `47572258652`, job `145841138157`).

## Reading list

```reading-list
base f718a37cabce14323b9c4500ce3f93f85ddf4296
change scripts/factory-baseline.py
change scripts/tests/test_factory_baseline.py
section scripts/factory-baseline.py lines 23-56
section scripts/factory-baseline.py symbol parse_args
section scripts/factory-baseline.py symbol select_merged_prs
section scripts/factory-baseline.py symbol analyze_codex_findings
section scripts/factory-baseline.py symbol analyze_issue
section scripts/factory-baseline.py symbol summarize_plan_check_reading
section scripts/factory-baseline.py symbol build_report
section scripts/factory-baseline.py symbol fmt_val
section scripts/factory-baseline.py symbol render_markdown
section scripts/factory-baseline.py symbol main
section scripts/tests/test_factory_baseline.py lines 155-215
section scripts/tests/test_factory_baseline.py symbol FactoryBaselineTests.test_codex_dispositions_and_escape_label
section scripts/tests/test_factory_baseline.py symbol FactoryBaselineTests.test_markdown_output
section scripts/tests/test_factory_baseline.py symbol FactoryBaselineTests.test_plan_check_reading_keys_additive
section scripts/record-cold-review.py lines 1-48
section scripts/record-cold-review.py symbol build_body
section AGENTS.md heading Hard safety rules
section AGENTS.md heading Verdict integrity
section AGENTS.md heading Implementer and reviewer
section AGENTS.md heading GitHub issues and pull requests
section docs/agents/antigravity.md heading Identity
section docs/agents/antigravity.md heading Plan check
section docs/agents/factory.md heading Outcome responsibility
section docs/agents/factory.md heading Item lifecycle
section docs/agents/factory-planning.md heading Item lifecycle step 1: Plan and plan check
section docs/agents/factory-control.md heading Plan approval
section docs/agents/factory-implementation.md heading Ruleset
section docs/agents/factory-merge-autonomy.md heading Merge autonomy
section docs/agents/factory-edge-cases.md lines 1-37
section docs/agents/pull-requests.md heading Rules
section docs/operations/factory-braintrust.md lines 1-50
section docs/engineering/startup-budgets.md lines 1-40
section .github/CODEOWNERS lines 1-19
section .github/pull_request_template.md lines 1-16
section .github/workflows/dotnet-verification.yml lines 15-34
section .github/workflows/dotnet-verification.yml lines 320-345
section .github/workflows/dotnet-verification.yml lines 421-445
section .github/workflows/docs-advisory.yml lines 1-23
section package.json lines 1-18
section scripts/startup-bytes.py symbol undeclared_reads
section scripts/startup-bytes.py symbol run
section scripts/session-usage.py lines 1-40
section scripts/plan-reading.py lines 1-40
section scripts/codex-review-gate.py lines 1-21
section scripts/gate-route.py lines 1-40
section scripts/docs-skip-gate.py symbol is_allowlisted_doc
section scripts/docs-skip-gate.py symbol classify_diff
section scripts/tests/test_docs_skip_gate.py lines 290-311
section scripts/build-file-gate.py lines 108-135
section scripts/mutation-gate-inputs.py lines 76-80
section scripts/mutation-gate-inputs.py symbol check_moves
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py lines 568-613
section scripts/check-verifier-tests.py lines 114-116
section scripts/check-verifier-tests.py lines 1323-1331
section scripts/azure-trigger-gate.py lines 17-59
section scripts/check-dotnet-matrix.py lines 179-225
section scripts/verify-worker-images.sh lines 1-40
section scripts/check-docs.mjs lines 14-30
section scripts/docs-rules.mjs lines 59-98
section scripts/tests/docs-check.test.mjs lines 1-60
section infra/scripts/phase/tests/test_workflow.py lines 867-874
section infra/scripts/phase/tests/test_workflow.py lines 1001-1003
section infra/scripts/lifecycle/check-offline.sh lines 89-121
```

## Open questions for Hari

None.

## Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" whenever fulfilling the task requires changing a contract, requirement, scope path, or external boundary in this plan.
