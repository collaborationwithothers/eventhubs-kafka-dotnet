# disposition-cutoff-and-disputes contract-grade plan

Revision: 2
Issue: #854
Base commit: eb0e623cf33d4f8c08300b5214bef29829c83d84
Implementing tool: Antigravity

## Goal and authority

This follow-up plan fixes the two plan-level concerns from [PR #941 review comment 7864747748](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/941#issuecomment-7864747748) and bundles the two pre-existing validation fixes in `scripts/record-cold-review.py`. It records author `not_valid` cold-review dispositions as unconfirmed disputes (`valid = None`) instead of confirmed false alarms, separates pre-feature pull requests from post-feature pull requests by strict git ancestry against PR #941 merge commit `eb0e623cf33d4f8c08300b5214bef29829c83d84` (with an auditable `--disposition-cutoff` CLI flag and fail-closed exit `3` when the cutoff commit is missing locally), makes `p0_p1_total` on the `cold_review` row count post-feature findings only (`null` until a post-feature instrumented PR exists), and closes the two minor input-validation gaps in `scripts/record-cold-review.py`.

Authorities in creation order:

1. Issue #854 body (as read on 2026-12-19; GitHub REST updates issue `updated_at` when comments are posted).
2. [Decision 7566034759](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/854#issuecomment-7566034759): approves Phase 1 as an extension of `scripts/factory-baseline.py` with a 100-PR window upper bound.
3. [Decision 7576637482](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/854#issuecomment-7576637482) and [Decision 7577111693](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/854#issuecomment-7577111693): establish script-posted cold-review records and Braintrust routing for Phase 2.
4. [Decision 7651309876](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/854#issuecomment-7651309876): assigns Antigravity as implementing tool and retains Hari's approval requirement for plans checked by an Antigravity subagent.
5. [Approval 7651507859](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/854#issuecomment-7651507859): approved Phase 1 (merged in PR #890) and kept Phase 2 and open questions 2 and 3 deferred.
6. [Decision 7728072081](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/854#issuecomment-7728072081): authorized the missing-records plan (merged in PR #941) and kept Phase 2 and open questions 2 and 3 deferred.
7. [Approval 7863985122](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/854#issuecomment-7863985122): approved the missing-records plan (PR #941, merged at `eb0e623cf33d4f8c08300b5214bef29829c83d84`) and resolved `escape` label creation and ownership.
8. [Decision 7864945063](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/854#issuecomment-7864945063): directs this single follow-up PR covering (1) `valid = None` for cold-review `not_valid` dispositions while keeping `not_valid_answers` and `p0_p1_not_valid` with dispute wording in `cold_review_dispositions_measured`, (2) git-ancestry cutoff against `eb0e623cf33d4f8c08300b5214bef29829c83d84` with `pre_feature_uninstrumented`, (3) pre-merge confirmation that no open PR carries a pre-`eb0e623` cold-review round, and (4) the two `scripts/record-cold-review.py` fixes (`SHA_RE.fullmatch` for `--reviewed`/`--comparison`, fail-closed integer validation for `round` and `finding_index` in `existing_disposition`).
9. [Decision 7865022319](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/854#issuecomment-7865022319): supplements Decision `7864945063` without editing it: (1) `p0_p1_total` on the `cold_review` row always counts post-feature findings only and is `null` (with `measurement_status = "unmeasured"`) until a post-feature instrumented PR exists, with pre-feature totals in `cold_review_instrumentation`; (2) strict ancestry (`merge_sha != resolved_cutoff` and `--is-ancestor` exits `0`) with CLI flag `--disposition-cutoff` defaulting to `eb0e623cf33d4f8c08300b5214bef29829c83d84` and printed in JSON and Markdown; (3) fail closed with exit `3` when the cutoff commit is missing from local git history or `--is-ancestor` exits outside `(0, 1)`.

## Scope

Files allowed to change in the implementation pull request:

- `scripts/factory-baseline.py`
- `scripts/tests/test_factory_baseline.py`
- `scripts/record-cold-review.py`
- `scripts/tests/test_record_cold_review.py`

Paths that must not change:

- `.github/workflows/`
- `docs/` (including `docs/agents/`, `docs/engineering/`, `docs/adr/`, `docs/blueprint.md`)
- `AGENTS.md`, `CLAUDE.md`
- `src/`, `tests/`, `infra/`, `scenarios/`, `results/`

Size estimate (AGENTS.md hard safety rule 11, `plan-pr` Plan rule 4): estimate ~140-220 changed lines across 4 files (basis: inspected `scripts/factory-baseline.py` `parse_args`, `resolve_revision`, `extract_cold_review_records`, `build_per_layer_catch_rate`, `build_report`, and `render_markdown` and `scripts/record-cold-review.py` `parse_args` and `existing_disposition` at `eb0e623cf33d4f8c08300b5214bef29829c83d84`, dated 2026-12-19).

Merge authority: all 4 changed files are under `/scripts/` (Hari-only protected path, class `H2`), so Hari approves and merges the pull request under `docs/agents/antigravity.md` "Merging".

## External contracts

### E1. `scripts/factory-baseline.py` CLI flag and strict ancestry cutoff

1. New CLI flag: `--disposition-cutoff <rev>` (default `"eb0e623cf33d4f8c08300b5214bef29829c83d84"`).
   - Empty string or leading `-` raises `UsageError` (exit `2`, matching `--rev` validation in `parse_args`).
2. Cutoff resolution (fail-closed, exit `3`):
   - After verifying the working directory is a git repository (same `git rev-parse --git-dir` check as `resolve_revision`), resolve `--disposition-cutoff` via `git rev-parse --verify --quiet <cutoff>^{commit}`.
   - If the command exits non-zero or produces empty stdout or a non-40-hex lowercase SHA (e.g. shallow clone missing `eb0e623` or unknown commit), raise `RuntimeFailure` (exit `3`) with a message naming the missing/unresolvable cutoff commit (for example: `disposition cutoff commit is missing or unresolvable: <cutoff>`). Never exit `2` for a missing cutoff commit, and never treat a missing cutoff commit as "not an ancestor".
3. Strict ancestry classification for each selected PR `merge_sha`:
   - If `merge_sha == resolved_cutoff`: pre-feature.
   - Else run `git merge-base --is-ancestor <resolved_cutoff> <merge_sha>` (`check=False`):
     - Exit `0`: post-feature.
     - Exit `1`: pre-feature.
     - Any other exit code (or `OSError`/timeout via `run_git`): raise `RuntimeFailure` (exit `3`).

### E2. `scripts/factory-baseline.py` JSON and Markdown contracts

1. Schema and routes unchanged: top-level schema remains `factory-baseline-v1`, `summary` key set is unchanged, zero new GitHub REST routes are added, and the Codex layer (`analyze_codex_findings` and the `codex_review` row) is unchanged.
2. Additive key in `summary.per_layer_catch_rate`:
   - `disposition_cutoff`: lowercase 40-hex string equal to the resolved `--disposition-cutoff` commit SHA.
3. Additive keys in `summary.per_layer_catch_rate.cold_review_instrumentation`:
   - `pre_feature_uninstrumented`: integer count of pre-feature PRs in the window with at least one trusted `cold-review-record-v1` comment.
   - `pre_feature_p0_p1_findings`: integer count of P0/P1 findings recorded on those pre-feature PRs.
   - `post_feature_instrumented_pull_requests`: integer count of post-feature PRs in the window with at least one trusted `cold-review-record-v1` comment.
   - `post_feature_p0_p1_findings`: integer count of P0/P1 findings recorded on those post-feature PRs.
4. Semantics of existing keys in `summary.per_layer_catch_rate.cold_review_instrumentation`:
   - Window-wide counts stay window-wide: `instrumented_pull_requests`, `uninstrumented_pull_requests`, `rounds_recorded`, `rounds_with_p0_p1`, `rounds_clean`, `p0_p1_findings_recorded`.
   - Invariants: `instrumented_pull_requests == pre_feature_uninstrumented + post_feature_instrumented_pull_requests` and `p0_p1_findings_recorded == pre_feature_p0_p1_findings + post_feature_p0_p1_findings`.
   - Disposition counts are **post-feature only**: `dispositions_recorded`, `p0_p1_fixed`, `p0_p1_not_valid`, `p0_p1_undisposed`, with `dispositions_recorded == p0_p1_fixed + p0_p1_not_valid` and `p0_p1_undisposed == post_feature_p0_p1_findings - dispositions_recorded`.
   - Trusted `cold-review-disposition-v1` comments on pre-feature PRs are still parsed and validated fail-closed (`RuntimeFailure` exit `3` on malformed records), and joined onto those findings in `summary.per_layer_catch_rate.findings`, while pre-feature PRs are excluded from the post-feature counters above and from the `cold_review` row counts below.
5. Cold-review finding mapping in `summary.per_layer_catch_rate.findings`:
   - `fixed` disposition: `disposition = "fixed"`, `valid = True`, `fix_commit = <40-hex sha>`.
   - `not_valid` disposition: `disposition = "not_valid"`, `valid = None`, `fix_commit = None` (author `not_valid` is an unconfirmed dispute, not a confirmed false alarm, per `docs/agents/history.md` line 91 and Decision `7864945063` point 1).
   - No disposition: `disposition = None`, `valid = None`, `fix_commit = None`.
   - No field is renamed and no `disputed_unconfirmed` field is added to `cold_review_instrumentation` or `cold_review`.
   - `also_raised_by_other_layer` stays `None` and `cross_layer_reason` stays `"cold_review_record_has_no_disposition_or_cross_layer_id"`.
6. `cold_review` row in `summary.per_layer_catch_rate.layers` (three states; the previous `cold_review_partial` reason string is no longer emitted because pre-feature-only windows report `unmeasured` and post-feature windows always count post-feature dispositions and undisposed findings):
   - When `post_feature_instrumented_pull_requests == 0` and `instrumented_pull_requests == 0`: `measurement_status = "unmeasured"`, all five count fields `None`, `reason = "no_instrumented_pull_requests_in_window: no PR in the window has a trusted cold-review-record-v1 comment"`.
   - When `post_feature_instrumented_pull_requests == 0` and `pre_feature_uninstrumented > 0`: `measurement_status = "unmeasured"`, all five count fields `None`, `reason = "pre_feature_only_unmeasured: only pre-feature PRs at or before disposition_cutoff have cold-review-record-v1 comments; pre-feature counts appear in cold_review_instrumentation"`.
   - When `post_feature_instrumented_pull_requests > 0`: `measurement_status = "partial"`, `p0_p1_total = post_feature_p0_p1_findings`, `valid_findings_raised = p0_p1_fixed`, `unique_valid_findings = None`, `not_valid_answers = p0_p1_not_valid`, `other_or_no_reply = p0_p1_undisposed`, `reason = "unique_valid_findings_unmeasured: post-feature cold-review dispositions are measured from cold-review-disposition-v1 comments, author not_valid answers are unconfirmed disputes rather than confirmed false alarms, and unique_valid_findings stays null without cross-layer finding IDs"`.
7. Markdown output (`render_markdown`, strictly ASCII):
   - Directly after the `- Pull requests read:` line under `## Per-layer catch rate`, emit:
     ``- Cold-review disposition cutoff: `<disposition_cutoff>` ``
     (no trailing space).
   - Emit the `- Cold-review instrumentation:` line as:
     ``- Cold-review instrumentation: `<instrumented_pull_requests>` instrumented PRs (`<pre_feature_uninstrumented>` pre-feature, `<post_feature_instrumented_pull_requests>` post-feature, `<uninstrumented_pull_requests>` uninstrumented), `<rounds_recorded>` rounds (`<rounds_with_p0_p1>` with P0/P1, `<rounds_clean>` clean), `<p0_p1_findings_recorded>` P0/P1 findings (`<pre_feature_p0_p1_findings>` pre-feature, `<post_feature_p0_p1_findings>` post-feature), `<dispositions_recorded>` post-feature dispositions (`<p0_p1_fixed>` fixed, `<p0_p1_not_valid>` not valid, `<p0_p1_undisposed>` undisposed)``

### E3. `scripts/record-cold-review.py` validation fixes

1. In `parse_args`, round-recording mode validates `--reviewed` and `--comparison` with `SHA_RE.fullmatch(value)` (replacing `SHA_RE.match(value)`), rejecting a trailing newline with `UsageError` (exit `2`) before any `gh` call.
2. In `existing_disposition`, for every trusted non-Codex comment whose body starts with `DISPOSITION_MARKER`:
   - Require `type(record.get("round")) is int and record["round"] >= 1` and `type(record.get("finding_index")) is int and record["finding_index"] >= 1`.
   - Any violation (including `str`, `None`, `float`, `bool`, `0`, or negative integer) raises `RuntimeFailure` (exit `3`) before posting.

### E4. Pre-merge open-PR check (Decision `7864945063` point 3)

Before the implementation PR merges, the implementing session queries open pull requests via `gh api "repos/collaborationwithothers/eventhubs-kafka-dotnet/pulls?state=open&per_page=100&page=1"` (continuing with `page=2`, `page=3`, etc. if a page returns 100 items, never using `--paginate`) and checks that no other open pull request carries a cold-review round recorded before `eb0e623cf33d4f8c08300b5214bef29829c83d84`. If one does, the session stops and hands off to Hari before asking for merge.

## Numbered requirements

- **R1 (Cutoff CLI validation and fail-closed resolution in `factory-baseline.py`):**
  - WHEN `--disposition-cutoff` is omitted, THEN `scripts/factory-baseline.py` defaults to `eb0e623cf33d4f8c08300b5214bef29829c83d84`.
  - WHEN `--disposition-cutoff=""` or `--disposition-cutoff=-bad` is passed, THEN `parse_args` exits `2` (`UsageError`) with `factory-baseline: error:` on stderr and empty stdout.
  - WHEN the resolved cutoff commit is absent from local git history (including default `eb0e623cf33d4f8c08300b5214bef29829c83d84` in a repository without it, or an unknown ref) OR `git merge-base --is-ancestor` exits outside `(0, 1)`, THEN `scripts/factory-baseline.py` exits `3` (`RuntimeFailure`) with `factory-baseline: error:` on stderr and empty stdout, without treating PRs as pre-feature.
- **R2 (Strict ancestry classification and pre/post counts in `factory-baseline.py`):**
  - WHEN a PR's merge commit equals `resolved_cutoff`, OR `resolved_cutoff` is not an ancestor of the merge commit, THEN the PR is pre-feature: its cold-review rounds/findings contribute to `pre_feature_uninstrumented`, `pre_feature_p0_p1_findings`, and the window-wide totals, its trusted disposition comments are still validated fail-closed (`exit 3` on malformed JSON/fields), and it is excluded from `post_feature_instrumented_pull_requests`, `post_feature_p0_p1_findings`, `dispositions_recorded`, `p0_p1_fixed`, `p0_p1_not_valid`, `p0_p1_undisposed`, and the `cold_review` row counts.
  - WHEN a PR's merge commit differs from `resolved_cutoff` AND `resolved_cutoff` is an ancestor of the merge commit, THEN the PR is post-feature and contributes to both the window-wide totals and the post-feature counters.
- **R3 (Unconfirmed author disputes and `cold_review` row invariant in `factory-baseline.py`):**
  - WHEN a cold-review finding has a trusted `not_valid` disposition, THEN its entry in `summary.per_layer_catch_rate.findings` has `disposition == "not_valid"`, `valid is None`, and `fix_commit is None`, while the post-feature finding still increments `p0_p1_not_valid` and `not_valid_answers` (no `disputed_unconfirmed` key is added to `cold_review_instrumentation`).
  - WHEN `build_per_layer_catch_rate` builds the `cold_review` row, THEN it obeys E2.6 strictly (`p0_p1_total` is always post-feature only and `None` with `measurement_status == "unmeasured"` when `post_feature_instrumented_pull_requests == 0`; when `post_feature_instrumented_pull_requests > 0`, `p0_p1_total == valid_findings_raised + not_valid_answers + other_or_no_reply` holds and `reason` equals E2.6's measured reason string).
- **R4 (Cutoff and pre/post counts printed in JSON and Markdown in `factory-baseline.py`):**
  - WHEN `scripts/factory-baseline.py` outputs JSON, THEN `summary.per_layer_catch_rate.disposition_cutoff` equals the resolved lowercase 40-hex cutoff SHA.
  - WHEN `scripts/factory-baseline.py` outputs Markdown, THEN `output.isascii()` is `True`, `## Per-layer catch rate` contains the exact `- Cold-review disposition cutoff:` and `- Cold-review instrumentation:` lines from E2.7, and the `cold_review` table row prints the E2.6 values using `fmt_val`.
- **R5 (`record-cold-review.py` strict SHA validation and fail-closed disposition keys):**
  - WHEN `--reviewed` or `--comparison` ends with `\n` (41 chars) in round-recording mode, THEN `scripts/record-cold-review.py` exits `2` (`UsageError`) with `record-cold-review: error:` on stderr and zero `gh` calls.
  - WHEN a trusted non-Codex `<!-- cold-review-disposition:v1 -->` comment encountered by `existing_disposition` has a non-integer or `< 1` `round` or `finding_index` (`"1"`, `None`, `1.0`, `True`, `0`, `-1`), THEN `scripts/record-cold-review.py` exits `3` (`RuntimeFailure`) without issuing a `POST`.
- **R6 (Pre-merge open-PR verification):**
  - WHEN the implementation PR is ready for Hari's merge, THEN the implementing session confirms via `gh api` (per E4) that no other open PR has a cold-review round recorded before `eb0e623cf33d4f8c08300b5214bef29829c83d84` and records that check in the PR description / handoff (or stops and hands off if one exists).
- **R7 (Standing fixture rule for existing tests, `plan-pr` Plan rule 2):**
  - WHEN offline tests in `scripts/tests/test_factory_baseline.py` run `run_cli` against temporary git repos that do not contain `eb0e623cf33d4f8c08300b5214bef29829c83d84`, THEN `run_cli` defaults to passing `--disposition-cutoff <initial_commit>` (resolved from `cwd or self.repo_dir` via `git rev-list --max-parents=0 HEAD`) only when the caller did not pass `--disposition-cutoff` or `--disposition-cutoff=...` (and a dedicated test passes no cutoff flag to test the exit-`3` fail-closed path, plus passes `--disposition-cutoff` explicitly in `test_cli_bounds`).
  - WHEN existing assertions in `test_per_layer_cold_review_records_and_validation`, `test_per_layer_summary_nulls_invariants_and_no_extra_routes`, `test_per_layer_markdown_output`, and `test_per_layer_cold_review_dispositions_join_and_counts` expect the old `cold_review_instrumentation` dict, old `cold_review` row `null`s/counts, old `not_valid` finding `valid=False`, old `cold_review_dispositions_measured` reason, or old `Cold-review instrumentation:` line, THEN the implementer updates those expectations strictly to match E1-E2, keeping every test case and boundary intact and listing each update in the PR implementation notes. No existing test case may be removed, skipped, or loosened.

## Invariants and safety rules

- `scripts/factory-baseline.py` stays strictly read-only on disk, git, and GitHub, uses no GraphQL and no `--paginate`, and adds zero GitHub REST routes.
- Never report unmeasured counts as `0` (AGENTS.md hard safety rule 11): `p0_p1_total` on the `cold_review` row is `null` until at least one post-feature instrumented PR exists, and `unique_valid_findings` stays `null`.
- Never silently treat a missing cutoff commit or unexpected `git merge-base --is-ancestor` exit code as pre-feature.
- Author `not_valid` cold-review dispositions are never marked `valid = False` without independent confirmation (`docs/agents/history.md` line 91).
- No Azure resources, credentials, workflows, `docs/`, `scenarios/`, or `results/` are touched.

## Test map

| Req | Named test & file | Inputs & boundaries | Literal expected result |
|---|---|---|---|
| R1 | `test_cli_bounds` (`scripts/tests/test_factory_baseline.py`) | `--disposition-cutoff=""` and `--disposition-cutoff=-bad` | Exit `2`, stderr starts with `factory-baseline: error:` |
| R1, R7 | `test_disposition_cutoff_missing_and_git_error_fail_closed` (`scripts/tests/test_factory_baseline.py`) | (a) default flag omitted in temp repo lacking `eb0e623cf33d4f8c08300b5214bef29829c83d84` (bypassing `run_cli` default); (b) `--disposition-cutoff deadbeefdeadbeefdeadbeefdeadbeefdeadbeef`; (c) `--disposition-cutoff` naming a non-commit/missing ref | Every case exits `3`, stderr starts with `factory-baseline: error:` naming the cutoff, empty stdout |
| R1 | `test_disposition_cutoff_is_ancestor_error_fails_closed` (`scripts/tests/test_factory_baseline.py`) | Fake `git` wrapper on `PATH` returning exit `128` for `merge-base --is-ancestor` while passing other git commands through | Exit `3`, stderr starts with `factory-baseline: error:`, empty stdout |
| R2, R4 | `test_per_layer_disposition_cutoff_strict_ancestry_and_mixed_window` (`scripts/tests/test_factory_baseline.py`) | Repo with PR #1 (pre-feature, 1 cold-review P1 undisposed + 1 malformed test subcase), PR #2 (exact cutoff merge commit `merge_sha == cutoff`, 1 cold-review P1 undisposed), PR #3 (post-feature, 1 cold-review P0 `fixed` + 1 cold-review P1 `not_valid` + 1 cold-review P1 undisposed); run with `--rev <pr2_merge_sha> --limit 2` (pre-feature + cutoff only, because `select_merged_prs` walks newest-first), `--limit 3` (mixed), and `--limit 3 --format markdown` | At `--rev <pr2_merge_sha> --limit 2`: `disposition_cutoff == cutoff_sha`, `pre_feature_uninstrumented=2`, `pre_feature_p0_p1_findings=2`, `post_feature_instrumented_pull_requests=0`, `post_feature_p0_p1_findings=0`, `dispositions_recorded=0`, `cold_review` row `("unmeasured", None, None, None, None, None)` with E2.6 pre-feature-only reason (`pre_feature_only_unmeasured: only pre-feature PRs at or before disposition_cutoff have cold-review-record-v1 comments; pre-feature counts appear in cold_review_instrumentation`). At `--limit 3`: `instrumented_pull_requests=3`, `pre_feature_uninstrumented=2`, `post_feature_instrumented_pull_requests=1`, `p0_p1_findings_recorded=5`, `pre_feature_p0_p1_findings=2`, `post_feature_p0_p1_findings=3`, `dispositions_recorded=2`, `p0_p1_fixed=1`, `p0_p1_not_valid=1`, `p0_p1_undisposed=1`, `cold_review` row `("partial", 3, 1, None, 1, 1)` with E2.6 measured reason. Malformed disposition on pre-feature PR #1 exits `3`. Markdown `isascii()` is `True` and contains exact E2.7 cutoff and instrumentation lines |
| R3, R7 | `test_per_layer_cold_review_dispositions_join_and_counts` (`scripts/tests/test_factory_baseline.py`) | Existing test updated for E2.3-E2.6 | `not_valid` finding has `("P1", "not_valid", None, None)`; `fixed` finding has `("P0", "fixed", True, fix_sha)`; `cold_review_instrumentation` includes the 4 new keys and no `disputed_unconfirmed` key; `cold_review` row uses E2.6 measured reason; clean-only post-feature PR #2 keeps `(0, 0, None, 0, 0)` |
| R4, R7 | `test_per_layer_cold_review_records_and_validation`, `test_per_layer_summary_nulls_invariants_and_no_extra_routes`, `test_per_layer_markdown_output` (`scripts/tests/test_factory_baseline.py`) | Existing tests updated under R7 with `run_cli` default cutoff at temp repo's initial commit | Post-feature PRs with 0 dispositions report `p0_p1_total=p0_p1_findings_recorded`, `valid_findings_raised=0`, `unique_valid_findings=None`, `not_valid_answers=0`, `other_or_no_reply=p0_p1_findings_recorded`, E2.6 measured reason; Markdown contains `- Cold-review disposition cutoff:` and updated `- Cold-review instrumentation:` line; uninstrumented Run 2 stays `unmeasured` with all `None` |
| R5 | `test_argument_bounds` (`scripts/tests/test_record_cold_review.py`) | Add `("--reviewed", REVIEWED + "\n")` and `("--comparison", COMPARISON + "\n")` | Both exit `2` with `record-cold-review: error:` on stderr and `self.calls() == []` |
| R5 | `test_disposition_posts_and_handles_idempotency_and_conflicts` (`scripts/tests/test_record_cold_review.py`) | Add trusted non-Codex `cold-review-disposition-v1` comments with `round="1"`, `round=None`, `round=1.0`, `round=True`, `round=0`, `round=-1`, `finding_index="1"`, `finding_index=None`, `finding_index=1.0`, `finding_index=True`, `finding_index=0`, `finding_index=-1` | Every case exits `3` with `record-cold-review: error:` on stderr and zero `POST` calls |

## Deployment assumptions and live facts

- Live read on 2026-12-19: `gh api "repos/collaborationwithothers/eventhubs-kafka-dotnet/pulls?state=open&per_page=100&page=1"` returned `[]` (0 open pull requests), confirming no open pull request currently straddles `eb0e623cf33d4f8c08300b5214bef29829c83d84`. Re-verified before merge under E4 / R6.
- Live read on 2026-12-19: `git rev-parse --verify --quiet eb0e623cf33d4f8c08300b5214bef29829c83d84^{commit}` resolved cleanly to `eb0e623cf33d4f8c08300b5214bef29829c83d84` on `origin/main` (merge commit of PR #941).
- All unit tests run offline against temporary git repositories and fake `gh` / fake `git` stand-ins.

## Deferred work

Per [Decision 7864945063](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/854#issuecomment-7864945063) point 6, [Decision 7865022319](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/854#issuecomment-7865022319) point 4, and [Approval 7651507859](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/854#issuecomment-7651507859):

- **Phase 2 (pruning trial):** deferred until this follow-up merges and Hari reviews a fresh `--limit 100` measurement (not on the verdict path; responsible session: future planning session after Hari's decision; measured via Braintrust `telemetry-682-probe` when authorized).
- **Open questions 2 (cost measurement) and 3 (separate authority file) of Approval `7651507859`:** deferred.
- **Codex layer `valid` mapping change:** outside Decision `7864945063` point 1 ("The Codex layer is not changed by this decision").
- **Cross-layer finding IDs, plan-check defect vs open-question separation, and machine-readable records for `ci`, `merge_gate`, and `control_session_check`:** outside this plan (`unique_valid_findings` stays `null`).

## Acceptance commands and evidence

Run after committing on the implementation branch:

1. `python3 -I -m unittest discover -s scripts/tests -p test_factory_baseline.py -v` -> all tests pass (`exit 0`).
2. `python3 -I -m unittest discover -s scripts/tests -p test_record_cold_review.py -v` -> all tests pass (`exit 0`).
3. `python3 -I -m unittest discover -s scripts/tests -p test_startup_bytes.py -v` -> all tests pass (`exit 0`).
4. `python3 -I scripts/startup-bytes.py check --rev HEAD` -> `startup-bytes: PASS 15 cells` (`exit 0`).
5. `npm run test:docs` -> all tests pass (`exit 0`).
6. `npm run check:docs` -> zero warnings in any changed file (no docs change; `exit 0`).
7. Live read-only sanity check: `python3 -I scripts/factory-baseline.py --limit 5 --rev origin/main --format markdown` -> exits `0`, prints ``- Cold-review disposition cutoff: `eb0e623cf33d4f8c08300b5214bef29829c83d84` ``, reports `cold_review` as `unmeasured` with all five count columns `null` (until a post-feature PR with a cold-review record merges), and shows pre-feature counts in `Cold-review instrumentation:`.
8. Pre-merge open-PR check (E4 / R6): `gh api "repos/collaborationwithothers/eventhubs-kafka-dotnet/pulls?state=open&per_page=100&page=1"` (paging further if 100 items returned) -> confirm no other open PR carries a pre-`eb0e623` cold-review round.

## Bounds and plan-check questions

- **(a) Steps scaling with an unknown runtime count and their caps:** `scripts/factory-baseline.py` reads up to `--limit` merged PRs (default `50`, max `200`, capped at `100` for issue #854 by Decision `7566034759`), scans up to `max(limit * 2, 200)` first-parent merges, calls `git merge-base --is-ancestor` at most once per selected PR (at most `--limit` calls, each bounded by `timeout=60` in `run_git`), and scans up to `--max-pages` per REST route (default `20`, max `100`, failing closed with exit `3`). `scripts/record-cold-review.py` scans PR comments up to `--max-pages` (default `20`, max `100`, failing closed with exit `3`).
- **(b) Stricter than parent plan:** strictly implements Decisions `7864945063` and `7865022319`: changes `not_valid` `valid` from `False` to `None`, switches `cold_review` row counts and `p0_p1_total` to post-feature only with strict ancestry and fail-closed cutoff verification, and tightens the two `record-cold-review.py` validations.
- **(c) Tests or checks depending on external code, data, or behaviour:** live command 7 reads GitHub REST metadata for `origin/main` (including cutoff commit `eb0e623cf33d4f8c08300b5214bef29829c83d84`, verified present locally on `origin/main` on 2026-12-19) and command 8 reads open PRs (verified `[]` on 2026-12-19). All unit tests run offline using temp git repositories and fake `gh` / fake `git` stand-ins.
- **(d) Routes this plan depends on (verified on `main` at `eb0e623cf33d4f8c08300b5214bef29829c83d84`):**
  1. `scripts/docs-skip-gate.py` (`is_allowlisted_doc`, `classify_diff`): PR edits `scripts/`, so `docs_only=false` and the full `.NET verification` jobs run.
  2. `.github/workflows/dotnet-verification.yml` lines 326-333: runs `test_factory_baseline.py`, `test_record_cold_review.py`, `startup-bytes.py check --rev HEAD`, and `test_startup_bytes.py`. Accepts the change when R1-R5/R7 tests pass and budgets remain exact.
  3. `scripts/startup-bytes.py` (`parse_manifest`, `budget_findings`): no counted startup document is modified, so all 15 cells remain exact.
  4. `.github/workflows/docs-advisory.yml` lines 22-23: runs `npm run test:docs` and `npm run check:docs`, verified by acceptance commands 5 and 6.
  5. `docs/agents/pull-requests.md` rule 8 (line 30): documents calling `scripts/record-cold-review.py` with `--pr`, `--report`, `--round`, `--mode`, `--reviewed`, `--comparison`, optional `--staged`, and `--disposition`, `--finding`, `--fix-commit`, `--reason`; none are renamed or removed, and valid lowercase 40-hex SHAs pass `SHA_RE.fullmatch`.
- **(e) Sources of inputs for every check defined by this plan:**
  1. `scripts/factory-baseline.py` `--disposition-cutoff` resolution and strict ancestry check: reads the CLI flag (default fixed constant `"eb0e623cf33d4f8c08300b5214bef29829c83d84"`), the local git commit database (`git rev-parse --verify --quiet`), and each selected PR's git-derived `merge_sha`. No expected commit or ancestry rule is read from GitHub comment payloads.
  2. `scripts/factory-baseline.py` `extract_cold_review_records`: unchanged fixed constants (`COLD_REVIEW_MARKER`, `DISPOSITION_MARKER`, `DISPOSITION_SCHEMA`, `COLD_REVIEW_SHA_RE`, `VALID_DISPOSITIONS`) and PR-derived `pr_number` / validated `p0_p1_count`; pre-feature disposition comments remain subject to the same independent checks.
  3. `scripts/record-cold-review.py` `parse_args` (`SHA_RE.fullmatch`) and `existing_disposition` (`type(val) is int and val >= 1`): fixed constants (`SHA_RE`, `SCHEMA`, `DISPOSITION_SCHEMA`, `TRUSTED_ASSOCIATIONS`) and CLI flags (`--pr`, `--round`, `--finding`). No expected schema or integer rule comes from the comment payload being judged.

## Sources

- Issue #854 body and comments: Decisions [7566034759](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/854#issuecomment-7566034759), [7576637482](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/854#issuecomment-7576637482), [7577111693](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/854#issuecomment-7577111693), [7651309876](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/854#issuecomment-7651309876), Approval [7651507859](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/854#issuecomment-7651507859), Decision [7728072081](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/854#issuecomment-7728072081), Approval [7863985122](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/854#issuecomment-7863985122), Decision [7864945063](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/854#issuecomment-7864945063), Decision [7865022319](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/854#issuecomment-7865022319).
- PR #941 review comment [7864747748](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/941#issuecomment-7864747748) and merge commit `eb0e623cf33d4f8c08300b5214bef29829c83d84`.
- Repository files at `eb0e623cf33d4f8c08300b5214bef29829c83d84`: `scripts/factory-baseline.py`, `scripts/tests/test_factory_baseline.py`, `scripts/record-cold-review.py`, `scripts/tests/test_record_cold_review.py`, `scripts/docs-skip-gate.py`, `scripts/startup-bytes.py`, `.github/workflows/dotnet-verification.yml`, `.github/workflows/docs-advisory.yml`, `docs/agents/pull-requests.md`, `docs/agents/history.md`, `docs/agents/antigravity.md`, `AGENTS.md`, `CLAUDE.md`, `docs/blueprint.md`.

## Reading list

```reading-list
base eb0e623cf33d4f8c08300b5214bef29829c83d84
change scripts/factory-baseline.py
change scripts/tests/test_factory_baseline.py
change scripts/record-cold-review.py
change scripts/tests/test_record_cold_review.py
section scripts/factory-baseline.py lines 24-110
section scripts/factory-baseline.py symbol parse_args
section scripts/factory-baseline.py symbol run_git
section scripts/factory-baseline.py symbol resolve_revision
section scripts/factory-baseline.py symbol extract_cold_review_records
section scripts/factory-baseline.py symbol analyze_codex_findings
section scripts/factory-baseline.py symbol build_per_layer_catch_rate
section scripts/factory-baseline.py symbol build_report
section scripts/factory-baseline.py symbol render_markdown
section scripts/tests/test_factory_baseline.py symbol FactoryBaselineTests.run_cli
section scripts/tests/test_factory_baseline.py symbol FactoryBaselineTests.test_cli_bounds
section scripts/tests/test_factory_baseline.py symbol FactoryBaselineTests.test_per_layer_cold_review_records_and_validation
section scripts/tests/test_factory_baseline.py symbol FactoryBaselineTests.test_per_layer_summary_nulls_invariants_and_no_extra_routes
section scripts/tests/test_factory_baseline.py symbol FactoryBaselineTests.test_per_layer_markdown_output
section scripts/tests/test_factory_baseline.py symbol FactoryBaselineTests.test_per_layer_cold_review_dispositions_join_and_counts
section scripts/record-cold-review.py symbol parse_args
section scripts/record-cold-review.py symbol existing_disposition
section scripts/tests/test_record_cold_review.py symbol RecordColdReviewTests.test_argument_bounds
section scripts/tests/test_record_cold_review.py symbol RecordColdReviewTests.test_disposition_posts_and_handles_idempotency_and_conflicts
section scripts/docs-skip-gate.py symbol is_allowlisted_doc
section scripts/docs-skip-gate.py symbol classify_diff
section scripts/startup-bytes.py symbol parse_manifest
section scripts/startup-bytes.py symbol budget_findings
section .github/workflows/dotnet-verification.yml lines 324-335
section .github/workflows/docs-advisory.yml lines 1-23
section docs/agents/pull-requests.md heading Rules
section docs/agents/history.md heading Escapes
section docs/agents/antigravity.md heading Merging
section AGENTS.md heading Hard safety rules
section CLAUDE.md lines 1-6
section docs/blueprint.md lines 1-5
```

## Open questions for Hari

None

## Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" whenever fulfilling this plan requires changing an external contract, a numbered requirement, or the scope (including adding files beyond the 4 listed in Scope), or whenever pre-merge open-PR check E4 / R6 finds an open PR carrying a pre-`eb0e623cf33d4f8c08300b5214bef29829c83d84` cold-review round.
