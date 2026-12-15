# missing-records contract-grade plan

Revision: 2
Issue: #854
Base commit: e94af625b5da777dccc6d65bb57d5e2333c73d1f
Implementing tool: Antigravity

## Goal and authority

This plan closes the two missing machine-readable records identified on issue #854 so that `per_layer_catch_rate` and `post_merge_escapes` in `scripts/factory-baseline.py` stop reporting missing data. It adds per-finding cold-review dispositions (`fixed` with fixing commit, or `not_valid`) to `scripts/record-cold-review.py`, reads them in `scripts/factory-baseline.py`, and resolves the absent `escape` repository label by posing the open governance questions to Hari.

Authorities in creation order:

1. Issue #854 body (`updated_at: 2026-12-15T08:06:46Z`).
2. [Decision 7566034759](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/854#issuecomment-7566034759): approves Phase 1 as an extension of `scripts/factory-baseline.py` with a 100-PR window upper bound.
3. [Decision 7576637482](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/854#issuecomment-7576637482) and [Decision 7577111693](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/854#issuecomment-7577111693): establish script-posted cold-review records and Braintrust routing for Phase 2.
4. [Decision 7651309876](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/854#issuecomment-7651309876): assigns Antigravity as implementing tool and retains Hari's approval requirement for plans checked by an Antigravity subagent.
5. [Approval 7651507859](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/854#issuecomment-7651507859): approved Phase 1 (`per_layer_catch_rate`, merged in PR #890) and kept Phase 2 and open questions 2 and 3 deferred.
6. [Decision 7728072081](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/854#issuecomment-7728072081): keeps Phase 2 deferred and authorizes a contract-grade plan on issue #854 limited to (a) machine-readable cold-review P0/P1 dispositions read by `per_layer_catch_rate` and (b) the `escape` label read by `check_escape_label`, naming the open question in `docs/agents/history.md` line 90 for Hari instead of answering it.

## Scope

Files allowed to change in the implementation pull request:

- `scripts/record-cold-review.py`
- `scripts/tests/test_record_cold_review.py`
- `scripts/factory-baseline.py`
- `scripts/tests/test_factory_baseline.py`
- `docs/agents/pull-requests.md`
- `docs/engineering/startup-budgets.md`
- `docs/agents/history.md`

Paths that must not change:

- `.github/workflows/`
- `src/`, `tests/`, `infra/`, `scenarios/`, `results/`
- `AGENTS.md`, `CLAUDE.md`, `docs/blueprint.md`, `docs/adr/`

Size estimate (AGENTS.md hard safety rule 11): estimate ~220-320 changed lines across 7 files (basis: `scripts/record-cold-review.py` is 284 lines and the cold-review / catch-rate sections of `scripts/factory-baseline.py` are ~180 lines at base commit `e94af625b5da777dccc6d65bb57d5e2333c73d1f`, dated 2026-12-15).

Merge authority: every changed file is in Hari-only protected paths (`scripts/`, `docs/agents/`, `docs/engineering/`, class `H2`), so Hari reviews and merges the pull request under `docs/agents/antigravity.md` "Merging".

## External contracts

### E1. `scripts/record-cold-review.py` CLI and wire format

1. **Round-recording mode (unchanged):** when `--disposition` is omitted, `scripts/record-cold-review.py` preserves its existing flags (`--pr`, `--report`, `--round`, `--mode`, `--reviewed`, `[--staged]`, `--comparison`, `[--repo]`, `[--max-pages]`, `[--dry-run]`), `cold-review-record-v1` schema, and exit codes.
2. **Disposition-recording mode:** activated when `--disposition` is passed.
   - Required flags: `--pr <int >= 1>`, `--round <int in 1..20>`, `--finding <int >= 1>`, `--disposition <fixed|not_valid>`.
   - Conditional flags: `--fix-commit <40-hex SHA>` is required when `--disposition fixed` and forbidden when `--disposition not_valid`. `--fix-commit` accepts case-insensitive 40-character hexadecimal and normalizes to lowercase.
   - Optional flags: `--reason <text>` (sanitized with `clean_text` and capped at `MAX_FINDING_TEXT = 500` characters; `None` when omitted), `--repo` (default `DEFAULT_REPO`), `--max-pages` (1..100, default 20), `--dry-run`.
   - Mutual exclusion: passing any round-recording flag (`--report`, `--mode`, `--reviewed`, `--staged`, `--comparison`) together with `--disposition`, or passing `--finding`, `--fix-commit`, or `--reason` without `--disposition`, raises `UsageError` (exit 2).
   - `--finding` is the 1-based index into the round's P0 and P1 findings in the order they appear in `cold-review-record-v1`'s `findings` array (excluding P2 findings), so valid indices are `1..p0_p1_count`.
3. **Comment wire format (`cold-review-disposition-v1`):**
   - Line 1 marker: `<!-- cold-review-disposition:v1 -->`
   - Summary line:
     - When `disposition == "fixed"`: ``Cold review round <round> finding <finding_index> disposition: fixed in `<fix_commit[:12]>`.``
     - When `disposition == "not_valid"`: `Cold review round <round> finding <finding_index> disposition: not_valid.`
   - Collapsed details block `<details><summary>Machine-readable record</summary>` with one fenced JSON block (`indent=2`, `ensure_ascii=True`):

```json
{
  "schema": "cold-review-disposition-v1",
  "pull_request": 851,
  "round": 1,
  "finding_index": 1,
  "disposition": "fixed",
  "fix_commit": "8d8c0f4000000000000000000000000000000000",
  "reason": null
}
```

   - For `not_valid`, `"fix_commit"` is `null`. No restricted Codex at-mention (matching `MENTION_RE`) may appear anywhere in the posted comment body.
4. **Exit codes:** `0` on successful post, idempotent match (`--dry-run` skipped or identical trusted record already exists on the PR), `2` on `UsageError` (CLI validation, missing matching round record, `--finding > p0_p1_count`, or conflicting existing trusted disposition), `3` on `RuntimeFailure` (PR not found, `gh api` error, malformed existing trusted record, or pagination cap exceeded).

### E2. `scripts/factory-baseline.py` JSON and Markdown contracts

1. **No new REST routes:** `scripts/factory-baseline.py` reads `<!-- cold-review-disposition:v1 -->` comments from the already-fetched `pr_issue_comments` list (`repos/{repo}/issues/{pr}/comments`). Top-level schema remains `factory-baseline-v1`.
2. **Additive fields in `summary.per_layer_catch_rate.cold_review_instrumentation`:**
   - `dispositions_recorded`: integer count of cold-review P0/P1 findings in the window that have a valid trusted `cold-review-disposition-v1` record.
   - `p0_p1_fixed`: integer count of cold-review P0/P1 findings with `disposition == "fixed"`.
   - `p0_p1_not_valid`: integer count of cold-review P0/P1 findings with `disposition == "not_valid"`.
   - `p0_p1_undisposed`: integer count `p0_p1_findings_recorded - dispositions_recorded`.
3. **Additive field on every item in `summary.per_layer_catch_rate.findings`:**
   - `fix_commit`: lowercase 40-hex string when `layer == "cold_review"` and `disposition == "fixed"`; `None` for all other cold-review findings and for `codex_review` findings.
4. **Cold-review finding `disposition` and `valid` mapping:**
   - Matching `fixed` disposition: `disposition = "fixed"`, `valid = True`, `fix_commit = <40-hex sha>`.
   - Matching `not_valid` disposition: `disposition = "not_valid"`, `valid = False`, `fix_commit = None`.
   - No disposition record: `disposition = None`, `valid = None`, `fix_commit = None`.
   - `also_raised_by_other_layer` remains `None` and `cross_layer_reason` remains `"cold_review_record_has_no_disposition_or_cross_layer_id"` (cross-layer finding IDs are outside this plan).
5. **`cold_review` row in `summary.per_layer_catch_rate.layers`:**
   - When `instrumented_pull_requests == 0`: `measurement_status = "unmeasured"`, all five count fields `None`, `reason = LAYER_REASONS["cold_review_unmeasured"]`.
   - When `instrumented_pull_requests > 0` and `p0_p1_findings_recorded > 0` and `dispositions_recorded == 0`: `measurement_status = "partial"`, `p0_p1_total = p0_p1_findings_recorded`, `valid_findings_raised = None`, `unique_valid_findings = None`, `not_valid_answers = None`, `other_or_no_reply = None`, `reason = LAYER_REASONS["cold_review_partial"]`.
   - When `instrumented_pull_requests > 0` and (`dispositions_recorded > 0` or `p0_p1_findings_recorded == 0`): `measurement_status = "partial"`, `p0_p1_total = p0_p1_findings_recorded`, `valid_findings_raised = p0_p1_fixed`, `unique_valid_findings = None`, `not_valid_answers = p0_p1_not_valid`, `other_or_no_reply = p0_p1_undisposed`, `reason = LAYER_REASONS["cold_review_dispositions_measured"]`, where `LAYER_REASONS["cold_review_dispositions_measured"]` is `"unique_valid_findings_unmeasured: cold-review dispositions are measured from cold-review-disposition-v1 comments, while unique_valid_findings stays null without cross-layer finding IDs"`.
6. **Markdown output (`render_markdown`):**
   - Must stay strictly ASCII (`output.isascii()`).
   - Appends to the `Cold-review instrumentation:` bullet line the exact suffix `, ` followed by `` `<dispositions_recorded>` dispositions (`<p0_p1_fixed>` fixed, `<p0_p1_not_valid>` not valid, `<p0_p1_undisposed>` undisposed) `` (for example, `` , `1` dispositions (`1` fixed, `0` not valid, `0` undisposed) ``).
   - Renders the `cold_review` table row using `fmt_val(...)` for the populated `valid_findings_raised`, `not_valid_answers`, and `other_or_no_reply` columns (and `null` for `unique_valid_findings`).

### E3. Documentation, startup budgets, and `escape` label

1. `docs/agents/pull-requests.md` rule 8: instructs the authoring session to record each cold-review P0 or P1 finding's disposition (`fixed` with `--fix-commit`, or `not_valid` with optional `--reason`) via `python3 -I scripts/record-cold-review.py`, noting that if the script fails to post, the session notes the error in the self-review record without blocking the push.
2. `docs/engineering/startup-budgets.md`: sets every one of the 15 `(role, tool)` cell budgets to the exact byte total reported by `python3 -I scripts/startup-bytes.py measure --rev HEAD` after `docs/agents/pull-requests.md` is updated.
3. `escape` label (`check_escape_label` in `scripts/factory-baseline.py` and `docs/agents/history.md` line 90): `check_escape_label` already inspects `repos/{repo}/labels` for `name == "escape"` and counts non-PR issues labelled `escape`. Once Hari answers Open Question 1, the `escape` label is created on GitHub (by Hari or by the implementer per Hari's answer) and `docs/agents/history.md` line 90 is updated to state that the `escape` label exists and who applies it. No code change to `check_escape_label` is needed.

## Numbered requirements

- **R1 (CLI validation in `record-cold-review.py`):**
  - WHEN `--disposition fixed` is passed without `--fix-commit`, OR `--disposition not_valid` is passed with `--fix-commit`, OR `--fix-commit` is not 40 hex chars, OR `--finding < 1`, OR round-recording flags (`--report`, `--mode`, `--reviewed`, `--staged`, `--comparison`) are mixed with `--disposition`, OR `--finding`/`--fix-commit`/`--reason` is passed without `--disposition`, THEN `parse_args` exits `2` before making any `gh` subprocess call.
  - WHEN `--disposition fixed --pr <pr> --round <r> --finding <idx> --fix-commit <sha> --dry-run` (or `not_valid` with optional `--reason`) is passed, THEN `scripts/record-cold-review.py` prints the exact `cold-review-disposition-v1` comment body to stdout, strips `@` before `codex` (case-insensitive) and replaces backticks in `--reason` via `clean_text`, makes zero `gh` calls, and exits `0`.
- **R2 (GitHub lookup and idempotency in `record-cold-review.py`):**
  - WHEN posting a disposition, THEN `scripts/record-cold-review.py` verifies the PR exists, scans trusted PR issue comments (`author_association in TRUSTED_ASSOCIATIONS`, ignoring Codex comments) across up to `--max-pages` pages, and verifies a trusted `cold-review-record-v1` exists for `--round` with `1 <= --finding <= p0_p1_count` (exiting `2` if the round is unrecorded or `--finding` is out of range, or `3` if pagination exceeds `--max-pages`).
  - WHEN a trusted `cold-review-disposition-v1` for the same `(round, finding_index)` already exists with identical `(disposition, fix_commit, reason)`, THEN the script prints `already recorded` and exits `0` without a `POST`; WHEN any of `(disposition, fix_commit, reason)` differs, THEN the script exits `2` without a `POST`; WHEN only an untrusted comment exists for `(round, finding_index)`, THEN the script ignores it and posts the new disposition comment.
- **R3 (Fail-closed disposition parsing in `factory-baseline.py`):**
  - WHEN `extract_cold_review_records` scans `pr_issue_comments` (filtered by `build_report` via `is_trusted_item`), THEN it skips any `is_codex_user(comment)` comment before checking both `<!-- cold-review-record:v1 -->` and `<!-- cold-review-disposition:v1 -->` markers, and for every remaining comment whose body starts with `<!-- cold-review-disposition:v1 -->` it validates: fenced JSON block present and valid JSON object, `schema == "cold-review-disposition-v1"`, `type(pull_request) is int` and `pull_request == pr_number`, `type(round) is int` and `round` matches a recorded `cold-review-record-v1` round on the same PR, `type(finding_index) is int` and `1 <= finding_index <= p0_p1_count` for that round, no duplicate `(round, finding_index)` pair, `disposition in ("fixed", "not_valid")`, `fix_commit` matches `^[0-9a-f]{40}$` when `fixed` and is `None` when `not_valid`, and `reason` is `None` or `str`; ANY violation raises `RuntimeFailure` (exit `3`).
  - WHEN a `<!-- cold-review-disposition:v1 -->` comment is from an untrusted user (`author_association` not in `TRUSTED_ASSOCIATIONS`) or from `CODEX_USER` (`is_codex_user`), THEN `build_report` filters out the untrusted comment and `extract_cold_review_records` skips the Codex comment without raising `RuntimeFailure`.
- **R4 (Disposition join and summary invariants in `factory-baseline.py`):**
  - WHEN valid dispositions are joined to the P0/P1 findings of each recorded round in finding order (1-based over P0 and P1 findings only, skipping P2 findings), THEN each matched finding sets `disposition`, `valid`, and `fix_commit` per E2.4, and unmatched findings keep `None`.
  - WHEN `build_per_layer_catch_rate` builds the `cold_review` row, THEN it obeys E2.5 (`null` for `valid_findings_raised`, `not_valid_answers`, `other_or_no_reply` when `dispositions_recorded == 0` and `p0_p1_findings_recorded > 0`; integer counts when `dispositions_recorded > 0` or `p0_p1_findings_recorded == 0`; `unique_valid_findings` always `None`; invariant `p0_p1_total == valid_findings_raised + not_valid_answers + other_or_no_reply` when non-null).
- **R5 (Markdown output in `factory-baseline.py`):**
  - WHEN `render_markdown` formats a report with `cold_review` dispositions, THEN the output is ASCII-only (`isascii()`), contains the updated `Cold-review instrumentation:` summary bullet, and renders the `cold_review` row values accurately.
- **R6 (Docs, budgets, and `escape` label update):**
  - WHEN `docs/agents/pull-requests.md` rule 8 adds the disposition recording step, THEN `docs/engineering/startup-budgets.md` updates all 15 cell budgets so `python3 -I scripts/startup-bytes.py check --rev HEAD` passes `PASS 15 cells`, `npm run test:docs` and `npm run check:docs` pass with zero errors/warnings in touched files, and `docs/agents/history.md` line 90 records Hari's Open Question 1 resolution.
- **R7 (Standing fixture rule for existing tests, `plan-pr` Plan rule 2):**
  - WHEN existing assertions in `scripts/tests/test_factory_baseline.py` check the exact dict of `cold_review_instrumentation` (at `test_per_layer_cold_review_records_and_validation`) or the exact `Cold-review instrumentation:` line (at `test_per_layer_markdown_output`), THEN the implementer updates those fixture expectations only to add the new E2.2 keys/values (`dispositions_recorded`, `p0_p1_fixed`, `p0_p1_not_valid`, `p0_p1_undisposed`), keeping every existing assertion and boundary intact and listing the changes in the PR implementation notes. No existing test case may be removed or loosened.

## Invariants and safety rules

- `scripts/factory-baseline.py` remains strictly read-only on disk, git, and GitHub, uses no GraphQL and no `--paginate`, and adds zero new GitHub REST routes beyond those already called (`check_escape_label` already queries `labels` and `issues?labels=escape&state=all`).
- Both scripts ignore comments from untrusted authors (`author_association` outside `OWNER`, `MEMBER`, `COLLABORATOR`) and from Codex (`is_codex_user`) when reading cold-review rounds and dispositions (AGENTS.md hard safety rule 12).
- Never report unmeasured counts as `0` (AGENTS.md hard safety rule 11): `unique_valid_findings` remains `None`, and un-dispositioned historical P0/P1 windows keep `null` for disposition summary columns on the `cold_review` row.
- `scripts/record-cold-review.py` strips restricted Codex at-mentions (`@` before `codex`, case-insensitive) and rejects any body containing one before posting (AGENTS.md hard safety rule 10).
- No Azure resources, credentials, or workflows are touched or dispatched.

## Test map

| Req | Named test & file | Inputs & boundaries | Literal expected result |
|---|---|---|---|
| R1 | `test_disposition_dry_run_and_reason_sanitization` (`scripts/tests/test_record_cold_review.py`) | `--disposition fixed --pr 851 --round 1 --finding 1 --fix-commit <40-hex uppercase> --dry-run`; `--disposition not_valid --finding 2 --reason "see <at>codex \`rule\`"` (using a real `@` before `codex` in the test fixture) `--dry-run`; `--reason` length 501 | Exit `0`; zero `gh` calls; uppercase SHA lowercased; `@` before `codex` stripped and backticks converted to `'`; reason truncated to `500` ending `...`; exact `cold-review-disposition-v1` JSON |
| R1 | `test_disposition_argument_validation_and_conflicts` (`scripts/tests/test_record_cold_review.py`) | `--disposition fixed` without `--fix-commit`; `--disposition not_valid --fix-commit <sha>`; `--fix-commit abc123`; `--finding 0`; `--disposition fixed --report r.md`; `--finding 1` without `--disposition` | Every subtest exits `2` (`UsageError`) with `record-cold-review: error:` on stderr and `calls() == []` |
| R2 | `test_disposition_posts_and_handles_idempotency_and_conflicts` (`scripts/tests/test_record_cold_review.py`) | PR `#851` with `cold-review-record-v1` round 1 having `p0_p1_count=2` (`[P0, P2, P1]`): (a) fresh `--finding 2` (`not_valid`); (b) untrusted disposition comment present; (c) identical trusted disposition present; (d) conflicting `disposition`, `fix_commit`, or `reason`; (e) missing round 2 or `--finding 3`; (f) pagination > `--max-pages 1` | (a),(b) exit `0` with 1 `POST` (`finding_index=2`); (c) exit `0`, `"already recorded"`, no `POST`; (d),(e) exit `2`, no `POST`; (f) exit `3` (`raise --max-pages`) |
| R3 | `test_per_layer_cold_review_dispositions_validation` (`scripts/tests/test_factory_baseline.py`) | Untrusted `NONE` disposition ignored and `CODEX_USER` `<!-- cold-review-disposition:v1 -->` comment skipped; malformed cases: bad JSON, wrong schema, `pull_request` mismatch, unknown `round`, `finding_index=0`, `finding_index=True`, `finding_index > p0_p1_count`, duplicate `(round, finding_index)`, invalid `disposition`, `fixed` with non-40-hex `fix_commit`, `not_valid` with non-null `fix_commit`, non-string `reason` | Untrusted and `CODEX_USER` comments ignored (`exit 0`); every malformed case exits `3` with `factory-baseline: error:` on stderr and empty stdout |
| R4, R7 | `test_per_layer_cold_review_dispositions_join_and_counts` (`scripts/tests/test_factory_baseline.py`) | Round 1 with `[P0, P2, P1, P1]` (`p0_p1_count=3`), finding 1 `fixed` (`fix_commit`), finding 2 `not_valid`, finding 3 undisposed; plus a second PR with `p0_p1_count=0` | `dispositions_recorded=2`, `p0_p1_fixed=1`, `p0_p1_not_valid=1`, `p0_p1_undisposed=1`; findings list has `[("P0","fixed",True,<sha>), ("P1","not_valid",False,None), ("P1",None,None,None)]`; `cold_review` row has `(p0_p1_total=3, valid_findings_raised=1, unique_valid_findings=None, not_valid_answers=1, other_or_no_reply=1)`; no `check-runs`/`actions/runs`/`graphql`/`--paginate` calls |
| R5, R7 | `test_per_layer_markdown_output` (`scripts/tests/test_factory_baseline.py`) | Extended existing test with 1 `fixed` cold-review disposition + existing undisposed check | `out.isascii()` True; `Cold-review instrumentation:` line contains `` , `1` dispositions (`1` fixed, `0` not valid, `0` undisposed) ``; `cold_review` row shows `| cold_review | partial | 1 | 1 | null | 0 | 0 |` |
| R6 | `test_startup_bytes.py`, `docs-check.test.mjs`, `check-docs.mjs` | Repo HEAD after doc and budget edits | `startup-bytes.py check --rev HEAD` prints `startup-bytes: PASS 15 cells`; `npm run test:docs` and `npm run check:docs` pass |

## Deployment assumptions and live facts

- Live read on 2026-12-15: `gh api repos/collaborationwithothers/eventhubs-kafka-dotnet/labels/escape` returned HTTP 404 (`Not Found`), confirming the `escape` label does not exist on the repository as of 2026-12-15. Raised in Open Question 1 rather than assumed.

## Deferred work

Per [Decision 7728072081](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/854#issuecomment-7728072081) and [Approval 7651507859](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/854#issuecomment-7651507859):

- **Phase 2 (pruning trial):** deferred until missing records are fixed and a fresh `--limit 100` measurement is reviewed by Hari (blocks pruning decisions under #843 step 4 and #825; measured via Braintrust `telemetry-682-probe` per Decision 7577111693 when authorized).
- **Open questions 2 (cost measurement) and 3 (separate authority file) of Approval 7651507859:** deferred.
- **Cross-layer finding IDs, plan-check defect vs open-question separation, and machine-readable records for `ci`, `merge_gate`, and `control_session_check`:** outside Decision 7728072081 point 3 scope; left unmeasured (`unique_valid_findings` stays `null`).

## Acceptance commands and evidence

Run after all edits are committed (with `HEAD` containing the updated `docs/engineering/startup-budgets.md`):

1. `python3 -I -m unittest discover -s scripts/tests -p test_record_cold_review.py -v` -> all tests pass (`exit 0`).
2. `python3 -I -m unittest discover -s scripts/tests -p test_factory_baseline.py -v` -> all tests pass (`exit 0`).
3. `python3 -I -m unittest discover -s scripts/tests -p test_startup_bytes.py -v` -> all tests pass (`exit 0`).
4. `python3 -I scripts/startup-bytes.py check --rev HEAD` -> `startup-bytes: PASS 15 cells` (`exit 0`).
5. `npm run test:docs` -> all tests pass (`exit 0`).
6. `npm run check:docs` -> zero warnings in changed files (`exit 0`).

## Bounds and plan-check questions

- **(a) Steps scaling with an unknown runtime count and their caps:** `record-cold-review.py` scans PR comments up to `--max-pages` (default `20`, max `100` pages of `100` comments). `factory-baseline.py` reads up to `--limit` merged PRs (default `50`, max `200`, capped at `100` for issue #854 by Decision 7566034759) and up to `--max-pages` per REST route. Exhaustion fails closed with exit `3` (`incomplete_pagination` or `raise --max-pages`) or sets `window_exhausted=true` for `--limit`.
- **(b) Stricter than parent plan:** none; stays strictly within Decision 7728072081 point 3 and the `null`-vs-`0` convention of issue #854.
- **(c) Tests or checks depending on external code, data, or behaviour:** `check_escape_label` in `scripts/factory-baseline.py` depends on the GitHub `escape` label existing on the repository; live `gh api` read on 2026-12-15 confirmed HTTP 404, which is surfaced in Open Question 1. All unit tests run offline against temp git repos and fake `gh` routes.
- **(d) Routes this plan depends on (verified on `main` at `e94af625b5da777dccc6d65bb57d5e2333c73d1f`):**
  1. `.github/workflows/dotnet-verification.yml` lines 326-333: runs `test_factory_baseline.py`, `test_record_cold_review.py`, `startup-bytes.py check --rev HEAD`, and `test_startup_bytes.py`. Accepts the change once R1-R6 tests pass and all 15 cell budgets in `docs/engineering/startup-budgets.md` match `HEAD`.
  2. `scripts/docs-skip-gate.py` (`is_allowlisted_doc`, `classify_diff`): PR modifies `scripts/`, so `docs_only=false` and the full `.NET verification` jobs run.
  3. `scripts/startup-bytes.py` (`parse_manifest`, `budget_findings`, `MANIFEST_PATH = "docs/engineering/startup-budgets.md"`): verifies that `docs/agents/pull-requests.md` byte changes match the updated budgets in `docs/engineering/startup-budgets.md`.
  4. `.github/workflows/docs-advisory.yml` lines 20-21: runs `npm run test:docs` and `npm run check:docs`, verified by acceptance commands 5 and 6.
- **(e) Sources of inputs for every check defined by this plan:**
  1. `record-cold-review.py` CLI and existing-record checks: validate against fixed constants (`MODES`, `MAX_ROUND = 20`, `MAX_PAGES_BOUND = 100`, `SHA_RE`, `MENTION_RE`, `MAX_FINDING_TEXT = 500`, `TRUSTED_ASSOCIATIONS`), the `--pr` argument, and the independently validated `cold-review-record-v1` `p0_p1_count` for `--round`. No expected schema or bound is taken from the disposition payload being checked.
  2. `factory-baseline.py` disposition parser: validates `cold-review-disposition-v1` comments against fixed constants (`DISPOSITION_MARKER`, `DISPOSITION_SCHEMA`, `COLD_REVIEW_SHA_RE`, `("fixed", "not_valid")`), the git-derived `pr_number`, and the independently validated `cold-review-record-v1` rounds and `p0_p1_count` for that PR.

## Sources

- Issue #854 body and comments: Decisions [7566034759](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/854#issuecomment-7566034759), [7576637482](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/854#issuecomment-7576637482), [7577111693](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/854#issuecomment-7577111693), [7651309876](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/854#issuecomment-7651309876), Approval [7651507859](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/854#issuecomment-7651507859), Decision [7728072081](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/854#issuecomment-7728072081).
- Issue #17 (open `escape` label ownership question).
- Repository files at `e94af625b5da777dccc6d65bb57d5e2333c73d1f`: `scripts/record-cold-review.py`, `scripts/tests/test_record_cold_review.py`, `scripts/factory-baseline.py`, `scripts/tests/test_factory_baseline.py`, `scripts/startup-bytes.py`, `scripts/docs-skip-gate.py`, `docs/agents/pull-requests.md`, `docs/agents/history.md`, `docs/engineering/startup-budgets.md`, `.github/workflows/dotnet-verification.yml`, `.github/workflows/docs-advisory.yml`.

## Reading list

```reading-list
base e94af625b5da777dccc6d65bb57d5e2333c73d1f
change scripts/record-cold-review.py
change scripts/tests/test_record_cold_review.py
change scripts/factory-baseline.py
change scripts/tests/test_factory_baseline.py
change docs/agents/pull-requests.md
change docs/engineering/startup-budgets.md
change docs/agents/history.md
section scripts/record-cold-review.py symbol parse_args
section scripts/record-cold-review.py symbol clean_text
section scripts/record-cold-review.py symbol existing_record
section scripts/record-cold-review.py symbol build_body
section scripts/record-cold-review.py symbol run
section scripts/tests/test_record_cold_review.py symbol RecordColdReviewTests
section scripts/factory-baseline.py lines 35-105
section scripts/factory-baseline.py symbol make_finding_record
section scripts/factory-baseline.py symbol extract_cold_review_records
section scripts/factory-baseline.py symbol check_escape_label
section scripts/factory-baseline.py symbol build_per_layer_catch_rate
section scripts/factory-baseline.py symbol build_report
section scripts/factory-baseline.py symbol render_markdown
section scripts/tests/test_factory_baseline.py symbol FactoryBaselineTests.test_per_layer_cold_review_records_and_validation
section scripts/tests/test_factory_baseline.py symbol FactoryBaselineTests.test_per_layer_markdown_output
section docs/agents/pull-requests.md heading Rules
section docs/agents/history.md heading Escapes
section docs/engineering/startup-budgets.md lines 1-30
section scripts/startup-bytes.py symbol parse_manifest
section scripts/startup-bytes.py symbol budget_findings
section scripts/docs-skip-gate.py symbol is_allowlisted_doc
section scripts/docs-skip-gate.py symbol classify_diff
section .github/workflows/dotnet-verification.yml lines 320-336
section .github/workflows/docs-advisory.yml lines 1-21
section AGENTS.md heading Hard safety rules
section CLAUDE.md lines 1-6
section docs/agents/antigravity.md heading Merging
section docs/blueprint.md lines 1-5
```

## Open questions for Hari

1. **`escape` label governance and creation (Decision 7728072081 point 3(b)):**
   - Who applies the `escape` label to post-merge escape issues (`docs/agents/history.md` line 90, open under issue #17): (a) Hari only, or (b) Hari and agents (including control sessions) when opening an issue for a post-merge escape that links the introducing pull request?
   - Who creates the `escape` label on `collaborationwithothers/eventhubs-kafka-dotnet` (verified absent via `gh api` on 2026-12-15): Hari directly, or the implementing session via `gh api`?

## Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" whenever fulfilling this plan requires changing an external contract, a numbered requirement, or the scope (including adding files beyond the 7 listed in Scope).
