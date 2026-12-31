# Pinned rehearsal for an Azure dispatch

Run the required local rehearsal inside the dispatch that will use it. Check the report before granting access to Azure. Let other work merge throughout.

## Goal and authority

Item [#1154](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1154), pinned-rehearsal r3. Base on main is `072de1c96fc889142593c232ec024cfe1ddbf347`. The body has no Outcome or Acceptance criteria heading. In creation order, the [tool assignment](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1154#issuecomment-8249056365) names Codex, the [review](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1154#issuecomment-8249112555) proposes the following text, and [Hari's decision](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1154#issuecomment-8249160954) adopts it and supersedes the broader proposal. The [revision decision](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1154#issuecomment-8250164218) supersedes r2 for skipped job timing, requires regression cases and a fresh check, and retains the four-PR split and remaining design. This plan covers the whole item.

Outcome read from the issue:

#### Outcome

An authorized manual dispatch of a rehearsal-gated Azure experiment or registered smoke from `main` executes its local rehearsal and, only on a verified pass, its Azure phase against the same immutable dispatch commit, so intervening merges to `main` do not invalidate the rehearsal or require merge holds.

#### Acceptance criteria

- [ ] A manual dispatch of a rehearsal-gated scenario or registered smoke runs its local rehearsal without Azure credentials, environment access, or OIDC permissions, and then runs the Azure phase on the same immutable `main` commit even if unrelated or shared-code commits merge to `main` while the rehearsal runs.
- [ ] Progression to the Azure phase requires a verified rehearsal outcome bound to the same scenario, source commit, and execution identity; a failed, cancelled, skipped, incomplete, or mismatched rehearsal stops before entering the protected Azure environment and consumes no Azure run budget.
- [ ] Registered smoke dispatches validate target-specific authorization, budget, and rehearsal requirements before entering the protected Azure environment.
- [ ] Existing hard safety rules hold throughout: `main`-only manual dispatch with no arbitrary ref/commit input, single ephemeral environment, per-job ephemeral destruction on success or failure, dispatch-end AKS stop, and fail-closed sweeper behavior (a local-only rehearsal neither blocks idle cleanup indefinitely nor falsifies Azure dispatch completion timing).
- [ ] Phase-level budget enforcement prevents unauthorized or over-budget Azure runs, handles reruns and concurrent dispatches fail-closed, and preserves existing budget records across migration without increasing spending authority.
- [ ] Existing scenario-registry membership drives rehearsal gating with no new hardcoded scenario lists, and no intermediate merged state weakens protection for any currently gated scenario or smoke workflow.
- [ ] Combined smoke-to-scientific-batch chaining, mutation campaigns, verdict-rule changes, and re-running already-published experiments are out of scope.

## Scope and invariants

Merge in the order below. The file lists are exclusive per PR. Keep every other file unchanged, especially the registry data, standalone diagnostic workflow, sweeper workflow, infrastructure definitions, verifier, scenarios, expectations and results.

Dispatch budget: none

No new trigger, source selector, permission to write, cloud access for agents, live run, extra allowance, or claim. Keep the published evidence and independent prerequisites in force. A rehearsal can prevent execution but cannot establish a verdict. Treat unexpected science as a finding.

Estimates dated 2026-12-31 count added plus deleted lines. Basis is the named functions, their negative tests, repeated YAML per existing entry point and cited operator sections. File counts use the explicit lists. These are sizing estimates, never limits. Requirements R1-R10 are the exhaustive numbered **Enforced checks** and transitions. Use the same contracts where later PRs wire them in. Numbers in proposed formats, bounds and synthetic fixtures are design choices or test inputs.

## PR 1. Validate the route, report and remaining Azure budget offline

Estimate 950 lines for the gate, isolated report reader and history fixtures. Introduce the new entry points without selecting them in any workflow. Keep old calls and their tests passing until PR 3. Implement seal and the shared route and proof checks here, including the R7 verification needed by the later phase command.

Allowed files (3)

- `scripts/dispatch-budget-gate.py`
- `scripts/tests/test_dispatch_budget_gate.py`
- `infra/scripts/phase/combined.py`
### External contracts and enforced checks

1. **R1.** WHEN called with new `--stage preflight` or `--stage authorize` in addition to the existing arguments, THEN validate the existing runtime and issue checks and positive decimal GITHUB_RUN_NUMBER. Read `DISPATCH_INPUTS` from `${{ toJSON(inputs) }}`. Require the exact typed inputs and defaults of the dispatched workflow, including issue_number as a string equal to the CLI value. Accept no ref override. Compare scenario and run_kind to their CLI arguments. Require true confirmation on every smoke, using its existing boolean input. For generic smoke require new `--target "$TARGET"` equal to inputs.target, forbidden elsewhere. Resolve with registry.validate_registry and the same dispatch or smoke resolution as phase.py, including items, switches and configuration. Use the checked-out repository only. For generic smoke TARGET is inputs.target via env. Validate the runtime workflow against the fixed filename and the original typed input object against the event payload (normalize only declared boolean strings true/false to booleans and fill absent optional defaults). Reject a missing, duplicate-key, malformed, unrecognized or incompatible selection before any work.
   - For a standard scenario use its own name iff rehearsal is true. A legitimate batch has no rehearsal. For generic smoke use smokes[target].rehearsal_scenario, including null. For the existing dedicated workflows in REHEARSAL_WORKFLOW_SCENARIOS use the workflow stem as smoke key, require the corresponding non-null prerequisite and verify the execution tuple against the fixed workflow. Replace duplicated scenario values with registry lookups at cutover. Only dedicated filenames are fixed. The smoke's execution scenario need not equal its prerequisite. A non-null prerequisite must resolve to a gated standard scenario. Keep an independent regression fixture for current membership, never use the fixture to route. Unknowns fail as invalid_target, registry errors as invalid_registry (preserve existing import-time exit 2).
2. **R2.** WHEN checking either stage, THEN re-read open issue, parents, events, comments, confirmations and consumption with the existing trusted author, standard, extra, earliest-window and cap rules. Use exactly `Dispatch budget: workflow=scenario-smoke.yml target=<registry-key> runs=<N>` and the same fields after `Dispatch extra budget:` for target-specific grants. Target key text is `scenario-smoke.yml:<registry-key>`. Validate the key against the pinned registry. Preserve other syntax including dedicated workflow keys. No rehearsal line or automated rehearsal balance. An old workflow-wide generic grant remains readable and authorizes no particular target. Never clone it across targets or add it to a scoped grant. For an outstanding generic allowance require Hari to reallocate the unused balance explicitly by target before use, via a confirmed scoped extra line with the old allocation retired in the same decision. Keep old history and count prior use in each applicable window. Any actual increase needs independent authority. No matching grant gives no_approved_budget. A grant for another workflow, alias or target cannot substitute. Authorization to use the combined sequence and the rehearsal cap remain independent control checks under R10. Preflight emits only `checked_attempt` (decimal), `required` (true or false), `rehearsal_scenario` (empty if none), `route_sha256` and `grant_sha256`. No admission or reservation. Recompute from original inputs at authorization and require equality. A newly exhausted or withdrawn grant stops there.
   - Both stages require a fresh dispatch on every migrated route, even a direct scenario, batch or ungated smoke. After R1 reject GITHUB_RUN_ATTEMPT greater than 1 as rerun_forbidden before reading proof, authority or history. This covers full and job-only reruns wherever the gate runs. R6-R7 block reuse when a rerun skips the gate. This restriction starts with PR 3 and applies only to its workflows.
   - Use the current run's original UTC created_at from `GET actions/runs/<id>`, matching the workflow listing in R3. Never substitute an attempt, job or start time. Keep T_window as the earliest contributing standard approval or confirmed extra comment creation. Require original creation at or after T_window AND at or after each contributing standard approval and each extra's first valid owner confirmation since its last edit. Use the active parent approval for inherited standard authority. Equality passes. A queued dispatch cannot acquire a later grant. Do not move the history cutoff to the latest confirmation.
   - For grant_sha256 use R4 object encoding on the array of positive contributions sorted by numeric (issue, comment), each exactly `[issue,comment,updated_at,runs,window_start,effective_at]`. Use integer source issue and comment ids and count, UTC timestamps as returned, approval time twice for standard, creation and valid confirmation times for extra. Check no_approved_budget first, then original creation against grant times (grant_after_dispatch), then at authorize require a present and equal grant digest (grant_changed), then count history. Fail on a changed basis even when the sum is unchanged. Recompute use at both stages independently.
3. **R3.** WHEN reconstructing Azure spend for a migrated file, THEN use the existing bounded REST client, but read all branches for that workflow to establish sequence before filtering. Require exact positive ids, attempt and run_number, consistent path, branch, event and timestamps, unique ids and numbers, stable totals equal to collected lengths, full nonterminal pages, and a unique current main run matching run id, SHA, attempt, number and title derived from validated inputs. Require uninterrupted descending numbers from current through the first record strictly before the window or number 1, checked after sorting, and nondecreasing creation time with number. Include equality at the window. Match GET actions/runs/<id>/attempts/<attempt> to each inspected run on id, attempt, path, number, branch and head SHA. Use the existing offline path convention with .json appended. Check current attempt status in_progress. Require completed prior attempts for the records being counted. Compare each inspected run with GET actions/runs/<id> on original creation, identity, latest attempt and status. An attempt timestamp can differ from original creation. Reject inconsistent reads. Never infer absence from a missing current or previous number. Reject unfinished lower-numbered mains in-window. A higher-numbered main may only be ignored while queued on its first attempt behind this holder. An active higher rerun blocks admission. Count completed higher numbers too. Reject competing active or ambiguous ownership. Retain the existing workflow-wide concurrency lock through termination. Thus if a later run arrives at admission first it cannot pass over a queued earlier one. An unseen higher number must in turn prove our completion before admission. No assertion about API listing order.
   - Count main attempts across issues for the same key, including earlier attempts of this id. Fetch every relevant attempt's jobs, with stable totals and unique positive job ids, matching run/attempt, completed status and consistent conclusions. For V2 apply the job timestamp rule in R5. Require `started_at <= completed_at` only for executed jobs. A reversed pair on an executed job gives history_unknown. A skipped job can end before its recorded start without invalidating history or changing the debit. Preserve the old title exclusion for a provably different scenario or batch kind, and use exact `Scenario smoke (<target>) issue #<positive decimal>` for the generic equivalent. Ignore a different target only on an exact valid parse. Ambiguous legacy titles count against every possible key. Never treat an unreadable page as empty. Use the full per-workflow list without branch filtering, then count only relevant main records. Keep legacy counting including its narrow gate rejection exception on pre-cutover titles. PR 3 prefixes the entire existing run-name with literal `V2 ` to distinguish formats. Strip once for exact matching. An invalid V2 title never proves a different key.
   - V2 consumes one Azure allowance at the durable Actions job conclusion `Authorize dispatch = success`, including interruption before environment entry, cancellation, failed cleanup or failed science thereafter. Count once per admitted attempt, never per worker. A completed attempt with the exact V2 job inventory below, a failed/cancelled/skipped authorization, all downstream jobs skipped and no contradictory execution consumes zero, even if qualification ran. Qualifying successfully alone costs zero Azure runs. If a cancelled record omits jobs or the classification is otherwise uncertain, block further admission with history_unknown until reconciled, never charge a known rehearsal failure as Azure work. Reconstruct all prior attempts of completed runs, including rejected reruns. A later rejection cannot erase a previous debit. Treat a partial job inventory as unknown, including a missing first attempt. Never grant a retry within the gate.
   - For GateError in either stage assert exit 1, empty GitHub outputs, and the single failure line `dispatch_budget_gate=fail reason=<code> workflow=<safe_workflow> issue=<safe_issue>` on stdout and in the step summary with the existing label sanitization. Only budget_exhausted appends ` allowed=<total> used=<used>` in decimal. Keep any additional audit fields in a separate record. Use the stage order in R4 and the first failing check. Preserve CLI/runtime errors including invalid_environment for invalid run number or attempt and non_main_ref for another branch. The registry import failure below precedes these checks.
   - Within history, validate current identity first, then workflow pages, then sequence and ownership, then relevant runs by ascending number and attempts oldest first, then balance. Keep client failures at the point of read. A request over the inspection bound gives run_inspection_cap_exceeded before that request. Network, deadline, redirect, non-200 or oversized response gives api_unavailable. Invalid JSON, absent required API field, wrong type, invalid timestamp or nonpositive identifier gives invalid_api_response. A full final allowed page gives pagination_limit_exceeded. For otherwise well-formed reads use history_unknown for every incomplete or contradictory history, including a missing record in a successful list, duplicates, disagreeing totals, short intermediate page, gaps, mismatched current or per-id records, competing ownership and uncertain job classification. A 404 for an attempt is api_unavailable. Check budget_exhausted only on complete history when used + 1 exceeds total.
4. **R4.** WHEN a rehearsal is required, THEN validate the following evidence before emitting any authorization. All new JSON is closed, UTF-8, rejects duplicate keys, nonfinite numbers and wrong types including bool for int. Hash raw file bytes using SHA-256 lowercase hex. For an object digest use Python json.dumps with sort_keys=True, ensure_ascii=True, separators=(',',':') encoded as UTF-8.
   - Route digest covers exactly `{repository,workflow,issue,inputs,scenario,rehearsal_scenario,source_commit,run_id,attempt}` from runtime, checked CLI and registry. Use filename, positive integer issue/run_id/attempt, full typed input object, execution scenario or batch key, nullable rehearsal name and lowercase full commit. Reject stale or missing preflight outputs even for direct routes.
   - Add `python3 -I infra/scripts/phase/combined.py seal` to write `binding.json` beside `$RUNNER_TEMP/rehearsal/rehearsal-report.json`. Exact keys `schema_version,route_sha256,report_sha256`, integer 1 and the two digests. Output `binding_sha256` of raw binding bytes. Export it and the successful upload's positive decimal `artifact_id` from qualification. Use the pinned download action only after requiring a single positive decimal id and consistent preflight fields. In authorize download exactly that id from this run to a clean directory. Require just those two regular files, no links, each 1 through 65536 bytes, successful qualification and matching binding, route and report hashes. Never search history for a pass. For non-required routes require absent or empty proof fields and no downloaded files.
   - Check the rehearsal.py v1 report (lines 961-962, 1013-1029) against the independently selected rehearsal name, git HEAD equal to GITHUB_SHA, result pass, failure null and exact nonempty ordered phase keys, once each. Every outcome must be counted. For registry producer scenarios verify_wait, root_status, consumer_status and reasons are all null. For consumers require integer 0, both statuses complete_valid and reasons a string array. Use the runner's counted predicate including C09 and K04 checks (rehearsal.py:1218-1231,1280-1296). Preserve all scenario-specific counting by running the unmodified producer of this file. Require the successful job as well as report validity.
   - Supply `QUALIFICATION` as `${{ toJSON(needs.qualify) }}` and `PROOF_DIR` as the fixed download directory to authorize. On success keep existing outputs plus `proof`, standard padded base64 of the raw binding file or literal `none` on a direct route, and `route_sha256`. On failure exit 1 with no authorization output. Use rehearsal_missing for absent required evidence, rehearsal_invalid for invalid bytes, content, identity or result. In stage order validate runtime/selection, rerun eligibility, qualification (authorize only), authority then consumption. Log stage, workflow, issue, run, attempt, commit, selected key, phase outcome, safe error code, evidence id and hashes where available, standard, extra, used and remaining when known. Record granting comment ids and window. Keep raw inputs, tokens and report contents out of logs. Link job summary, actual image digests, outcome and cleanup via existing run/attempt evidence. On interruption the control session records unknowns and the new authority needed.

### Test map for PR 1

Use synthetic fixtures in test_dispatch_budget_gate.py, with actual registry and fake REST. Each variation changes one fact from valid unless joined explicitly. For staged GateError cases assert the R3 failure line and exit. Valid stages exit 0 with exactly their specified outputs.

- R1, test_effective_route. H02 gives required=true and H02. C06 gives false and empty. Iterate every registry entry against the independently enumerated expectations in test_registry.py and the frozen base data. Clone C01 as synthetic C99 with valid scenario files and require C99. Check c14-fencing-smoke executes C06 and requires C14, c18-stop-smoke executes C03 and requires none. Absent target, false confirmation, wrong case, input disagreement, duplicate input key or unknown selection gives invalid_target. A missing prerequisite reference or duplicate registry key that survives import gives invalid_registry. Set H02 rehearsal to integer 1 in the default registry. Expect import exit 2, empty stdout and outputs, and exactly `dispatch-budget-gate: error: charts/parchwell/scenario-registry.json: scenario H02 must define boolean rehearsal` plus newline on stderr. Catches using execution scenario for smoke.
- R2, test_scoped_grants. With a trusted pre-label grant of 1 for k02-cpu-smoke accept only it. With only unscoped 1 or only the dedicated grant reject generic. With unscoped 1 plus scoped 1 total is 1. Extra 1 with Hari's reaction at edit time gives 2, one second earlier gives 1. Duplicate grant gives duplicate_budget_entry and two declaring parents give ambiguous_parent_budget. Remove an extra after preflight leaving standard unchanged and positive, expect grant_changed. Substitute another same-value pre-existing grant or omit the grant digest, expect grant_changed. Withdraw label with no extras after preflight, expect no_approved_budget. Catches reuse of the initial budget.
- R2-R3, test_attempt_ledger. With total 1 and used 0 admit. With 1 or 2 used expect budget_exhausted with allowed=1 and actual used. Synthetic main runs 40,41,42 at T_window minus one second, equality and plus one second. Use both standard and confirmed-extra-only fixtures, with confirmation at creation. At each stage even after waiting, 40 gets grant_after_dispatch. With an earlier window but confirmation one second after dispatch also expect grant_after_dispatch. At equality 41 can authorize with 42 queued. Then 42 sees used=1 and budget_exhausted. With an earlier standard debit and a later extra, expect total=2 and used=1. Catches moving the cutoff to the most recent grant.
   - For both stages on gated and direct targets, including generic smoke, let 41 fail before admission and 42 spend the last grant. Rerun 41 at attempt 2 with a delayed listing ending at 41 and consistent totals. Expect rerun_forbidden and zero REST reads even with valid previous proof or a new confirmed extra. Repeat on 40 after the window opens. A fresh 43 with complete records and no extra sees the debit from 42. Catches assuming the rerun is the newest dispatch.
   - For current 42 on attempt 1 expect history_unknown for 41 missing, pending, duplicated, totals disagreeing, wrong attempt on independent read, truncated jobs, duplicate job or incomplete partial rerun. Same for missing current, active competing 43 or delayed page leaving a number gap. String run number gives invalid_api_response. Timeout and redirect give api_unavailable. Full last page gives pagination_limit_exceeded. Inspection 50 can succeed, 51 gives run_inspection_cap_exceeded. Legacy two attempts with one proven gate rejection use 1. Ambiguous legacy title counts, well-formed other target does not. A pre-window legacy run still uses 0. V2 admission then cancellation or a later fully recorded rejected rerun leaves used=1. Cancellation before admission with skipped downstream uses 0. Catches counting titles alone or ignoring prior attempts.
   - In test_attempt_ledger use complete synthetic V2 scenario history for `scenario.yml:probe-batch-3:batch` with one prior failed qualification, skipped authorization and all later jobs skipped. Set skipped probe started_at to `2026-12-31T07:50:32Z` and completed_at to `2026-12-31T07:50:31Z`. At total 1 expect used=0 and exit 0 in both stages for the next valid dispatch. With successful qualification, admission, resolve, batch and batch-stop on that same key and the same skipped probe, expect used=1 and budget_exhausted. For the failed qualification case instead reverse the executed qualification's times by one second and expect history_unknown. Equal start and end on that executed job passes with used=0. Catches rejecting skipped jobs, dropping the whole attempt or accepting reversed times on executed jobs.
- R4, test_verified_report. H02, C0, counted, 0, complete_valid twice, [], pass, null admits. C01 requires C0 then C1. K03-producer requires both with null fields. Check producer versus consumer shapes both ways. Reject empty, lost, duplicate, reversed or extra phase, not_counted, not_run, wait 1, false for 0, invalid status, failure, invalid JSON, bad digest, extra file and 65537 bytes. Exercise 65536 by padding valid JSON with spaces. Swap each identity field independently with recomputed file hashes, hold expected route fixed. Include wrong branch, stale run, attempt, other scenario and standalone artifact. Absent proof gives rehearsal_missing. Wrong branch gives non_main_ref. Other evidence negatives including an unsuccessful qualification with valid files give rehearsal_invalid. Catches trusting the report's own configuration list.

## PR 2. Exclude proven local-only attempts from the AKS clock

Estimate 240 lines for one bounded history classifier, its synthetic clock tests and the runbook. Ship the reader first. Nothing emits the V2 marker yet.

Allowed files (3)

- `infra/scripts/lifecycle/dispatch-state.py`
- `infra/scripts/tests/test_dispatch_state.py`
- `docs/operations/lifecycle.md`
### External contracts and enforced checks

5. **R5.** WHEN dispatch-state.py inspects the seven files in PR 3, THEN preserve the activity barrier, concurrency group and queued semantics. No active dispatch can be assumed safe from an incomplete job listing. Within the existing completion lookup, recognize V2 only by the literal leading marker on the fixed workflow's display_title and the corresponding job topology. For a completed V2 run inspect attempts newest to oldest, charging each inspection to the existing bound. Skip proven local-only attempts. Find the latest actual Azure job completion across relevant attempts and runs, including cleanup. Never use a local job, a skipped job, a run update or a newer rejected retry as an Azure end time. Keep the existing handling of other files and unmarked history.
   - Closed inventory by REST job name for both R3 and R5. Every V2 workflow has exactly `Qualify dispatch` and `Authorize dispatch`. Scenario adds local resolve and Azure probe, full-C0, full-C3, batch, batch-stop. Generic smoke adds local resolve and Azure smoke, stop. Each dedicated file adds Azure smoke, stop. Use the exact names once each and no other jobs for a complete first attempt. Require matching run and attempt, unique job ids, terminal status, known conclusions and valid timestamps. For R3 and R5 check `started_at <= completed_at` only for executed jobs, including local jobs. When conclusion is `skipped`, never compare the two times or use either as an Azure completion, regardless of the size of the inversion. Keep the other checks on the record. A reversed pair on an executed job makes completion unknown. Local-only means all Azure jobs skipped. For an executed Azure job (success, failure, timed_out or cancelled after starting), require successful admission and valid start and end. Use the maximum such end. For sweeper purposes a success at admission with all Azure jobs skipped still has no Azure completion.
   - A partial rerun cannot erase an earlier Azure end. Missing required jobs or contradictory records make the end unknown. Preserve the idle-only outcome on unknown completion, both actions deferred on unknown activity, and the existing bounds and reasons. Where a run has no V2 marker but contains Qualify dispatch, fail closed on completion. Do not use this new exclusion on legacy names. Keep the existing time comparison and no-history stop deferral. Document this in lifecycle.md lines 136-142.

### Test map for PR 2

R5, test_local_attempt_clock in test_dispatch_state.py. For each inventory put a completed failed qualification ending 1 s ago after an Azure end aged 3599, 3600 and 3601 s. Expect (idle,stop_eligible) of (true,false), (true,true), (true,true). Repeat with failed authorization, cancelled qualification with complete skipped jobs, and a later attempt that ran only locally with all Azure jobs explicitly skipped. With an actual stop job ending 1 s ago expect (true,false). With no earlier Azure end, an unknown completion, missing job, duplicate, future end, or inspection exhaustion expect (true,false). With in_progress, waiting, unknown activity or missing run page expect (false,false). Queued alone does not block an older eligible end. Keep the legacy rerun and page-boundary fixtures. Catches resetting the timer from the last local job or ignoring an active owner.

In test_local_attempt_clock use a complete synthetic V2 scenario attempt with failed qualification, skipped authorization and all downstream jobs skipped. Use run updated=1 and set skipped probe started_at to stamp(1) and completed_at to stamp(2), using the frozen clock in test_dispatch_state.py:20-30. With an earlier Azure end exactly 3600 s ago, require (true,true) and age_seconds=3600.0. Repeat with the executed qualification's start equal to its end and expect the same. Reverse only that executed pair by one second and expect (true,false). This detects treating skipped times as an Azure end or rejecting an otherwise complete inventory, and also detects removing ordering checks for executed jobs.

## PR 3. Switch each entry point and its structural checks together

Estimate 1650 lines for seven job additions, the gate integration, paired workflow fixtures and updated operations contracts. Depends on both earlier PRs. This is one atomic migration of the shared command, caller set and exact offline checker. No permissive transitional mode.

Allowed files (23)

- `.github/workflows/scenario.yml`
- `.github/workflows/scenario-smoke.yml`
- `.github/workflows/c14-fencing-smoke.yml`
- `.github/workflows/k02-cpu-smoke.yml`
- `.github/workflows/k03-memory-smoke.yml`
- `.github/workflows/k03-producer-smoke.yml`
- `.github/workflows/k03-heap-cluster-trial.yml`
- `scripts/dispatch-budget-gate.py`
- `scripts/tests/test_dispatch_budget_gate.py`
- `infra/scripts/phase/phase.py`
- `infra/scripts/phase/tests/test_phase.py`
- `infra/scripts/phase/tests/test_workflow.py`
- `infra/scripts/lifecycle/check-offline.sh`
- `infra/scripts/tests/test_tools_offline.py`
- `tests/Parchwell.ArchitectureTests/DeploymentContracts/WorkflowAuthenticationContractTests.cs`
- `tests/Parchwell.ArchitectureTests/DeploymentContracts/WorkflowBudgetContractTests.cs`
- `infra/scripts/tests/test_c14_fencing_smoke_workflow.py`
- `infra/scripts/tests/test_k02_cpu_smoke_workflow.py`
- `infra/scripts/tests/test_k03_memory_smoke_workflow.py`
- `infra/scripts/tests/test_k03_producer_smoke_workflow.py`
- `infra/scripts/tests/test_k03_heap_cluster_trial_workflow.py`
- `docs/operations/dispatch-budget-gate.md`
- `docs/operations/rehearsal.md`
### External contracts and enforced checks

6. **R6.** WHEN any listed workflow starts, THEN retain its inputs, triggers, pinned actions, concurrency and job-level permission boundaries. Apply the V2 title prefix and job names from R3 and R5. Add job `qualify` first, name `Qualify dispatch`, ubuntu-24.04, timeout-minutes 360, only contents/actions/issues read (the last two for preflight only). No environment, secrets, OIDC, private runner, Azure login or private setup. Each checkout pins github.sha with persist-credentials false. Verify git HEAD equals GITHUB_SHA and main ref before running staged logic. Give the seal step ROUTE_SHA256 from preflight. Run seal only after rehearsal success. Export outputs only from their producer steps. Run preflight using the existing budget command and env plus R1 inputs. Use static workflow filenames, step-local token only on the gate step, typed inputs via env, never shell interpolation of expressions. Rehearsal processes get no token.
   - Only on required=true run the tools, SDK, Release build and local rehearsal as in scenario-rehearsal.yml:17-53 with PARCHWELL_SCENARIO from preflight. Seal using route_sha256 from that step via `ROUTE_SHA256`. Upload just the report and binding when available even on failure, using the existing upload pin, name `qualify-<run_id>-<attempt>`, if-no-files-found error. Require upload success for a pass. If no rehearsal is required, qualification still runs preflight and skips all build, rehearsal, seal and upload steps. Re-export R2 and R4 outputs, no other outputs.
   - `authorize` needs qualify success and checked_attempt equal to github.run_attempt. Keep the existing hosted runner, five-minute timeout, read permissions, pinned checkout and no secrets/environment. For required=true use the download pin from dotnet-verification.yml:288 with artifact-ids from qualify, merge-multiple true, no foreign run or token, path `${{ runner.temp }}/qualification`. Reject absent id before download. Call the staged gate last using R1 and R4, repeat the independent source and authority checks, then expose authorized_attempt, proof and route_sha256. Preflight alone never opens a protected job. Require explicit stages for these files in Actions, no old successful-run lookup. Retain historical lookup tests as diagnostic coverage, isolated from admission.
7. **R7.** WHEN authorization succeeds, THEN retain the existing resolve and protected jobs and every existing result and attempt guard. The second defense before tools/login in probe and applicable smoke steps stays in place. Replace its command with `python3 infra/scripts/phase/phase.py require-combined` and replace the lookup token with `QUALIFIED_PROOF`, `QUALIFIED_ROUTE` from authorize and DISPATCH_INPUTS from the event. Reconstruct R1's route independently from workflow ref, runtime and inputs. Require selected PARCHWELL_SCENARIO equals the resolved prerequisite for a gated step (preserve the fencing override), and R4 binding with matching route digest and well-formed report digest. For direct probe accept only the matching direct route and none. Output `rehearsal_gate=pass` or `rehearsal_gate=not_applicable` and exit 0, otherwise `rehearsal_gate=fail` and exit 1. Preserve the diagnostic require-rehearsal command for historical tests only. No workflow may use it for admission. Resolve only the original input tuple. Keep scientific conditions, immutable image passing, evidence capture, destruction even on failure and the existing single dispatch-end stop. No cleanup-only condition may release a new workload. Preserve ordinary authorization on ungated routes. No old successful attempt can release a job on a later attempt.
8. **R8.** WHEN check-offline.sh validates migrated files, THEN require exactly R5-R7, including full conditions, input/command/output wiring, pinned actions, expected jobs and step ordering, permissions, no additional shell, secrets or suppressed failures in either local job, and unchanged main-only and cleanup contracts. Reject differences with ValueError naming file and job, nonzero script exit. Preserve all other workflow checks. Update the matching workflow tests, dedicated comparison chain and C# architecture counts against the exact new structure. In scenario there are now six 360-minute jobs, still four destroy steps. Give authorize an explicit success and current-attempt condition. Check that separately from the six prior job conditions. Keep all existing protected job assertions and authentication switch counts. Refresh only the scenario.yml digest in BASE_WORKFLOWS from reviewed bytes. Update dispatch-budget-gate.md for R1-R4 and rehearsal.md for R6-R7, keeping the standalone workflow diagnostic. Do not announce the standing rule yet.

### Concurrency and recovery

Keep workflow-level parchwell-ephemeral with queue max and cancel-in-progress false. Moving it to individual jobs would open a gap between authorization and execution and between Azure jobs, including cleanup (ADR-020:19-21). A shared job lock cannot cover that sequence. Qualification holds the slot but starts no cluster. Estimate dated 2026-12-31: up to 360 additional running-job minutes of slot use per dispatch, using the qualification timeout as the bound. For a cluster already running after interrupted cleanup, the same interval can delay an eligible sweep. This is neither a queue-time bound nor a measured Azure cost. No additional Azure job is planned. During rollout and use, the control session checks prior cleanup and sweeper readiness before dispatch. Do not queue behind unresolved cleanup. If a local job stalls past its timeout or a queued run prevents recovery, control escalates for cancellation and verifies the first idle sweep under lifecycle.md. Never infer idle from elapsed time. Check cancellation at preflight, build, rehearsal, download, admission, workload, teardown and stop. No next phase on failed prerequisites. Preserve reports and mark unobserved cleanup unknown until recovery is evidenced.

### Test map for PR 3

- R6, test_pinned_dispatch in test_workflow.py. Parse actual workflows and run the gate against synthetic event and job fixtures. Use temporary git commits A and B. Pin event and detached checkout to A. Advance main to B separately for docs, worker, verifier, infra, chart, registry, scenario, limits and workflow edits. Every checkout, report, binding and admitted input remains A, one local rehearsal, no lookup of main or standalone success. A new event at B rejects A. Ungated C06 and c18-stop-smoke run zero rehearsals. Exercise every base registry route and dedicated alias, C99 and an unknown smoke. Catches resolving the moving branch or skipping the fencing override.
- R6-R7, test_no_release and test_combined_guard in test_workflow.py and test_phase.py. Start with valid H02, direct C06 and every smoke. Substitute qualification failure, cancelled, skipped, timeout, omitted output, wrong job conclusion, invalid R4 evidence, download failure, wrong target, withdrawn grant, changed grant_sha256, stale checked_attempt and stale authorized_attempt independently. Expect no protected job and zero Azure debits before admission, including always() jobs and retry of failed jobs only. Directly invoke the second guard with valid, corrupted and other-run proof and assert R7 output and exit. Verify direct versus required cases and branch mismatch. For authorize rejection after a valid local run verify the spent count remains zero. Also reject a mismatched execution target paired with valid proof. A cancellation after admission keeps the debit. Simulate failed Azure steps and check the existing destroy and single stop predicates, then R5 recovery on runner loss. Catches bypass via unconditional cleanup or stale attempt.
- R8, test_combined_shape in test_tools_offline.py plus every listed dedicated test. Mutate each of checkout ref, preflight target, grant_sha256 output, download id, binding, action revision, stage, job permission, environment, shell step, secret, timeout, guard (including appended || true), queue, trigger and destroy predicate. Each mutation must fail. The real files pass. Test exact qualification permissions and no secret/token in the build. Architecture tests assert the R8 counts, exact graph and prior conditions. Catches substring-only validation and a stale pin.

## PR 4. Adopt the operating rule after cutover

Estimate 180 lines for the decision, planning and control procedure, targeted runbook corrections and measured startup totals. Only after PR 3 merges.

Allowed files (13)

- `docs/adr/ADR-023.md`
- `docs/adr/review-map.md`
- `docs/blueprint.md`
- `docs/agents/factory-control.md`
- `docs/agents/factory-planning.md`
- `docs/engineering/startup-budgets.md`
- `docs/operations/consumer-workflow.md`
- `docs/operations/k03-producer-run.md`
- `docs/operations/c14-fencing-smoke.md`
- `docs/operations/k02-cpu-smoke.md`
- `docs/operations/k03-memory-smoke.md`
- `docs/operations/k03-producer-smoke.md`
- `docs/operations/k03-heap-cluster-trial.md`
### External contracts and enforced checks

9. **R9.** WHEN the combined route is on main, THEN amend the existing ADR-023 rehearsal paragraph, related pre-environment accounting text and consequences. The standing text is "Run a required rehearsal and the authorized Azure phase in one manual dispatch from main at the dispatch commit. Never hold merges for rehearsal continuity. A standalone diagnostic rehearsal cannot qualify a dispatch." Keep owner and environment authority unchanged. Link this rule in blueprint Scenario runner, in the control dispatch procedure, and from the listed runbooks. Replace obsolete instructions about separate successful titles or repeating after merges, including producer cleanup before admission, while keeping historical approvals clearly historical.
10. **R10.** WHEN planning or controlling a run, THEN add the following responsibilities at factory-control.md Scenario workflow dispatch, referenced from factory-planning.md Plan template. Require the approved combined route, exact workflow and all effective inputs including smoke key, independent rehearsal cap in prose with exhaustion action, scoped Azure grants, and independent prerequisites before dispatch. Record each authorization link, run/attempt, commit, evidence, usage and cleanup. Charge one rehearsal at start of local rehearsal work (first tools step), including failures. Count applicable historical use. Unknown use blocks retry. No cross-run reuse. Existing separate approvals do not authorize a combined sequence. Apply the existing failed-run and confirmation rules. For every migrated workflow require a fresh manual main dispatch after the required retry approval, including for direct targets. Repeat any required rehearsal with remaining independent authority. Never rerun old revisions across cutover. Wait for existing dispatches to finish and reconcile prior use before enabling the new route.
   - For separate smoke and science, ban blanket git diff --quiet continuity clauses. Require each future plan to identify its actual experiment inputs and dependencies. If main advanced, control checks the intervening changes only against that set and records commits, paths and effect. No intersection preserves continuity. A touched input requires documented assessment under existing authority. If equivalence is unproven or an old plan forbids proceeding, stop for a decision before spending. Preserve all smoke conditions and human decisions. No queue monitoring for continuity. Do not retroactively rewrite approved plans.
   - In the template and adjacent syntax discussion explicitly document the R2 target field as an exception to the general non-scenario form, in place. Keep retry, extra-budget and confirmation requirements from factory-control.md:63-68. After checking ADR links refresh only the 023 version in review-map.md:43 using the blob id of the final text (lines 5-13). Update measured bytes for affected planning, checking and control cells in startup-budgets.md with no loading changes.

### Test map for PR 4

R9-R10, operator_walkthrough in PR notes. Trace synthetic approved H02 at A, docs merge B, rehearsal pass on A. Expect one dispatch, no hold and no diagnostic prerequisite. Failure and cap 1 exhausted gives no Azure, no retry. For separate smoke at A, off-input docs at B permits continuation given other approvals. A worker input change without an established equivalence stops for a decision. A blanket freeze, broad grant for generic smoke or bypass via old approval fails review. Compare each changed section with this table and the merged jobs. Check startup bytes exactly, including a one-byte discrepancy failing in the existing check.

## Acceptance commands and trial

From repository root on Linux with the repository's pinned tools on PATH, Python with PyYAML, installed Node dependencies and pinned SDK. Require exit 0, no failures, errors or skipped new cases. Verify named tests actually ran. Save summaries and the PR-specific traces in implementation notes. Commands in each row apply where indicated.

- PRs 1 and 3: `python3 -I -m unittest discover -s scripts/tests -p test_dispatch_budget_gate.py`. Require R1-R4 and all historical gate tests.
- PRs 2 and 3: `python3 -m unittest discover -s infra/scripts/tests -p test_dispatch_state.py`. Require R5.
- PR 3: run `python3 -m unittest discover -s infra/scripts/phase/tests -p "test_$t.py"` for t in workflow, registry, phase. Run `python3 -m unittest discover -s infra/scripts/tests -p "test_$t.py"` for t in tools_offline, c14_fencing_smoke_workflow, k02_cpu_smoke_workflow, k03_memory_smoke_workflow, k03_producer_smoke_workflow, k03_heap_cluster_trial_workflow. Require R6-R8. Run `python3 -I scripts/azure-trigger-gate.py` for pass and `./scripts/verify-dotnet.sh --project Parchwell.ArchitectureTests` for partial verification passed.
- PR 4: `python3 -I scripts/startup-bytes.py measure --rev HEAD` after committing edits locally, then update and commit affected budgets and require `python3 -I scripts/startup-bytes.py check --rev HEAD` PASS. Record operator_walkthrough.
- Each PR: `git diff --check` before staging, no whitespace errors. `npm run check:docs` completes, handle warnings per pull-requests.md rule 8. Apply that file's verification gates, including hosted checks.

Trial in an isolated clone on 2026-12-31 verified command paths, current fixtures and test discovery on the registry merge. Rechecked the budget and cleanup suites, startup measurements and docs on the r3 base. Reviewed the changed plan-scope gate at the updated ranges below. The implementation adds the new cases. The negative variations above are the wrong implementations each test must detect. Trace hosted gates from their sources below. Never dispatch for this plan.

### Existing fixtures

When an existing fixture is rejected by a new check, either make the fixture valid keeping every assertion and boundary, or, where invalid input is the purpose, keep it and change expected values to precisely the new failure. Never remove a case, loosen an assertion or change a check to fit. Record each change with the forcing check in PR implementation notes for cold and Codex review.

## Sources, deployment assumptions and plan-check answers

All repository citations and reading ranges use the base above. Authority links are in Goal. The design depends on repository contracts and GitHub job records. It makes no new Kafka, librdkafka, Confluent.Kafka or Azure capability claim. No live infrastructure, scenario timeline or container change.

- (a) Fixed file lists and tests. For each PR cap runtime-dependent fixture corrections at 40 and distinct verification findings at 20. For registry iteration cover the whole pinned registry plus the named synthetic cases, at most 100 entries. For each cap, if work remains, push -wip and hand off to the next session. Apply existing review budgets separately. Runtime API ceilings remain dispatch-budget-gate.py:113-121 and dispatch-state.py:15-19, with their fail-closed behavior. No model evaluation or live trials.
- (b) The adopted text controls. Target-specific keys close the existing shared-grant ambiguity. No grandfathered cross-target authority. A fresh dispatch on every migrated retry ties grant eligibility to the same creation order used to count debits. It also ensures a fresh prerequisite where required. Conservative refusal on missing history is intentional. Keeping the shared queue costs slot time but avoids splitting ownership. No expansion to a rehearsal spending system or smoke chaining.
- (c) R1-R5 use local producer sources, synthetic REST pages and job conclusions. R6-R8 cover the workflow graph, SHA selection and transfer offline. As of 2026-12-29 the newest completed scenario run returned by GET actions/workflows/scenario.yml/runs?status=completed&per_page=1&page=1 was 52611712237, run_number 74, attempt 1, title Scenario. GET actions/runs/52611712237/attempts/1/jobs?per_page=100 showed successful probe and full-C3 and skipped full-C0, batch and batch-stop. For the [skipped job decision](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1154#issuecomment-8250164218), on 2026-12-31 I read `GET actions/runs/{run_id}/attempts/1/jobs?per_page=100&page=1` for each of the following runs. In each named skipped job completed_at was one second before started_at. Run 52926437930 on 2026-12-31 had probe at 07:50:32Z and 07:50:31Z (start and end). Run 52565347642 on 2026-12-29 had batch-stop at 16:36:12Z and 16:36:11Z. Run 44461695288 on 2026-11-19 had full-C0 at 06:02:59Z and 06:02:58Z. Run 41331232103 on 2026-11-01 had probe, full-C0 and full-C3 at 17:23:37Z and 17:23:36Z. These observations support the synthetic timing fixtures only. A skipped job record does not imply its run was complete. No assertion of live V2 success. Service scheduling, visibility latency, permission availability and delivery are not assumed for a pass. Require actual job success and matching records or stop. No open deployment assumption about a container, connection, chart or load. Inference from the existing main-only dispatch and pinned jobs is that moving main leaves the event inputs unchanged. Test that dependency in R6, including mismatches.
- (d) Required routes in factory-implementation.md:36-37 and dotnet-verification.yml at this base:
  - Scope lines 15-46 and docs-skip-gate.py:136-166 select full verification for code, eligible skip for regular docs. merge-group-reuse.py:284-315 falls back to full tests. .NET lines 47-106, 246-388 run the architecture project, budget tests, Azure trigger and startup checks. R1-R4 and R6-R10 update the affected assertions and startup totals. verify-dotnet.sh:584-615 builds and selects architecture. No worker, build input, mutation target or verifier test changes. Azure trigger scan azure-trigger-gate.py:234-257,304-334 accepts unchanged dispatch-only triggers. Startup enforcement startup-bytes.py:384-407 accepts exact measured bytes. package.json:7 and check-docs.mjs:11-49 include tracked Markdown.
  - G5 may flag updated architecture assertions (check-tests.py:665-683). Preserve coverage and use the existing owner review route if flagged (gate-route.py:260-332). No admitted G6 paths (plan-scope-gate.py:217-258,1110-1121). Retain all other required gates and Hari-only merge authority. Codex review gate lines 476-494 and codex-review-gate.py:674-714 use the existing reviewed-head requirements. Do not treat a passing report-only check as merge approval.
  - Lifecycle lines 389-475 discover infrastructure tests including test_phase_bridge.py:1-9 and run check-offline.sh. R5-R8 change the reader and structural checks. Keep queue validation and actionlint invocation at check-offline.sh:58-72,311-319. Existing lifecycle install-tools.sh:23-26 and scenario-rehearsal.yml:17-61 provide the tools and execution steps. Sweeper and Azure entry points are covered by R1-R8. There is no subsequent live or publication gate for this offline item.
- (e) R1-R4 list the independent event, checkout, registry, allowed author settings, fixed workflow names, grant and history sources. Compare supplied proof with the job output and calculated route, never choose the prerequisite from the report. R5 uses pinned inventories and UTC clock independent of observed jobs. R6-R8 compare parsed YAML and runtime values to fixed graph, permissions, pins and predicates. R9-R10 compare the plan and actual changed paths with independently approved scope, prerequisite evidence and authority. No self-selected schema.
- (f) None. Add guidance to startup files without deleting or moving rules.

## Open questions for Hari

None.

## Stop rule

Stop and hand off under AGENTS.md GOVERNANCE "Handoffs" if a contract, requirement or scope must change. Do not roll forward a partial workflow migration, weaken evidence, spend money or infer an approval. A protected merge stays with Hari.

## Reading list


```reading-list
base 072de1c96fc889142593c232ec024cfe1ddbf347
change scripts/dispatch-budget-gate.py
change scripts/tests/test_dispatch_budget_gate.py
change infra/scripts/phase/combined.py
change infra/scripts/lifecycle/dispatch-state.py
change infra/scripts/tests/test_dispatch_state.py
change docs/operations/lifecycle.md
change .github/workflows/scenario.yml
change .github/workflows/scenario-smoke.yml
change .github/workflows/c14-fencing-smoke.yml
change .github/workflows/k02-cpu-smoke.yml
change .github/workflows/k03-memory-smoke.yml
change .github/workflows/k03-producer-smoke.yml
change .github/workflows/k03-heap-cluster-trial.yml
change infra/scripts/phase/phase.py
change infra/scripts/phase/tests/test_phase.py
change infra/scripts/phase/tests/test_workflow.py
change infra/scripts/lifecycle/check-offline.sh
change infra/scripts/tests/test_tools_offline.py
change tests/Parchwell.ArchitectureTests/DeploymentContracts/WorkflowAuthenticationContractTests.cs
change tests/Parchwell.ArchitectureTests/DeploymentContracts/WorkflowBudgetContractTests.cs
change infra/scripts/tests/test_c14_fencing_smoke_workflow.py
change infra/scripts/tests/test_k02_cpu_smoke_workflow.py
change infra/scripts/tests/test_k03_memory_smoke_workflow.py
change infra/scripts/tests/test_k03_producer_smoke_workflow.py
change infra/scripts/tests/test_k03_heap_cluster_trial_workflow.py
change docs/operations/dispatch-budget-gate.md
change docs/operations/rehearsal.md
change docs/adr/ADR-023.md
change docs/adr/review-map.md
change docs/blueprint.md
change docs/agents/factory-control.md
change docs/agents/factory-planning.md
change docs/engineering/startup-budgets.md
change docs/operations/consumer-workflow.md
change docs/operations/k03-producer-run.md
change docs/operations/c14-fencing-smoke.md
change docs/operations/k02-cpu-smoke.md
change docs/operations/k03-memory-smoke.md
change docs/operations/k03-producer-smoke.md
change docs/operations/k03-heap-cluster-trial.md
section scripts/dispatch-budget-gate.py lines 29-121
section scripts/dispatch-budget-gate.py lines 149-162
section scripts/dispatch-budget-gate.py lines 232-336
section scripts/dispatch-budget-gate.py lines 519-576
section scripts/dispatch-budget-gate.py lines 607-650
section scripts/dispatch-budget-gate.py lines 653-727
section scripts/dispatch-budget-gate.py lines 730-860
section scripts/dispatch-budget-gate.py lines 885-931
section scripts/tests/test_dispatch_budget_gate.py lines 126-160
section scripts/tests/test_dispatch_budget_gate.py lines 474-487
section scripts/tests/test_dispatch_budget_gate.py lines 540-562
section scripts/tests/test_dispatch_budget_gate.py lines 823-885
section scripts/tests/test_dispatch_budget_gate.py lines 1008-1028
section scripts/tests/test_dispatch_budget_gate.py lines 1080-1099
section infra/scripts/lifecycle/dispatch-state.py lines 15-19
section infra/scripts/lifecycle/dispatch-state.py lines 109-217
section infra/scripts/tests/test_dispatch_state.py lines 20-50
section infra/scripts/tests/test_dispatch_state.py lines 117-198
section infra/scripts/tests/test_dispatch_state.py lines 319-326
section docs/operations/lifecycle.md lines 130-142
section infra/scripts/phase/phase.py lines 28-42
section infra/scripts/phase/phase.py lines 2023-2046
section infra/scripts/phase/phase.py lines 2076-2094
section infra/scripts/phase/phase.py lines 2131-2165
section infra/scripts/phase/phase.py lines 2182-2231
section infra/scripts/phase/phase.py lines 2261-2268
section infra/scripts/phase/tests/test_phase.py lines 2769-2814
section infra/scripts/phase/tests/test_phase.py lines 2927-2958
section infra/scripts/phase/tests/test_workflow.py lines 118-193
section infra/scripts/phase/tests/test_workflow.py lines 258-266
section infra/scripts/phase/tests/test_workflow.py lines 635-652
section infra/scripts/phase/tests/test_workflow.py lines 986-999
section infra/scripts/phase/tests/test_workflow.py lines 1139-1205
section infra/scripts/phase/tests/test_workflow.py lines 1295-1351
section infra/scripts/lifecycle/check-offline.sh lines 55-72
section infra/scripts/lifecycle/check-offline.sh lines 78-196
section infra/scripts/lifecycle/check-offline.sh lines 212-226
section infra/scripts/lifecycle/check-offline.sh lines 311-319
section infra/scripts/tests/test_tools_offline.py lines 20-44
section infra/scripts/tests/test_tools_offline.py lines 55-94
section infra/scripts/tests/test_tools_offline.py lines 171-206
section infra/scripts/tests/test_tools_offline.py lines 244-255
section tests/Parchwell.ArchitectureTests/DeploymentContracts/WorkflowAuthenticationContractTests.cs lines 77-108
section tests/Parchwell.ArchitectureTests/DeploymentContracts/WorkflowBudgetContractTests.cs lines 26-44
section docs/operations/dispatch-budget-gate.md lines 1-28
section docs/operations/dispatch-budget-gate.md lines 30-58
section docs/operations/dispatch-budget-gate.md lines 76-106
section docs/operations/rehearsal.md lines 81-94
section docs/operations/rehearsal.md lines 189-246
section docs/adr/ADR-023.md lines 12-18
section docs/adr/review-map.md lines 5-13
section docs/adr/review-map.md lines 43-43
section docs/adr/review-map.md lines 133-133
section docs/adr/review-map.md lines 139-139
section docs/adr/review-map.md lines 160-161
section docs/adr/review-map.md lines 172-184
section docs/blueprint.md lines 175-179
section docs/blueprint.md lines 276-281
section docs/blueprint.md lines 590-601
section docs/agents/factory-control.md lines 17-26
section docs/agents/factory-control.md lines 61-68
section docs/agents/factory-planning.md lines 17-36
section docs/engineering/startup-budgets.md lines 3-5
section docs/engineering/startup-budgets.md lines 43-54
section docs/engineering/startup-budgets.md lines 75-82
section docs/engineering/startup-budgets.md lines 110-119
section docs/engineering/startup-budgets.md lines 146-156
section docs/engineering/startup-budgets.md lines 182-191
section docs/engineering/startup-budgets.md lines 211-220
section docs/engineering/startup-budgets.md lines 447-459
section docs/engineering/startup-budgets.md lines 478-489
section docs/engineering/startup-budgets.md lines 513-525
section docs/operations/consumer-workflow.md lines 1-3
section docs/operations/k03-producer-run.md lines 24-28
section docs/operations/k03-producer-run.md lines 39-43
section docs/operations/c14-fencing-smoke.md lines 59-68
section docs/operations/k02-cpu-smoke.md lines 70-78
section docs/operations/k03-memory-smoke.md lines 80-88
section docs/operations/k03-producer-smoke.md lines 137-154
section docs/operations/k03-producer-smoke.md lines 166-173
section docs/operations/k03-heap-cluster-trial.md lines 23-25
section docs/operations/k03-heap-cluster-trial.md lines 105-109
section .github/workflows/scenario.yml lines 1-90
section .github/workflows/scenario.yml lines 117-132
section .github/workflows/scenario.yml lines 298-302
section .github/workflows/scenario.yml lines 326-329
section .github/workflows/scenario.yml lines 555-559
section .github/workflows/scenario.yml lines 789-821
section .github/workflows/scenario.yml lines 843-851
section .github/workflows/scenario.yml lines 1042-1046
section .github/workflows/scenario.yml lines 1070-1077
section .github/workflows/scenario.yml lines 1136-1139
section .github/workflows/scenario.yml lines 1154-1161
section .github/workflows/scenario.yml lines 1181-1205
section .github/workflows/scenario-smoke.yml lines 1-56
section .github/workflows/scenario-smoke.yml lines 76-105
section .github/workflows/scenario-smoke.yml lines 134-147
section .github/workflows/scenario-smoke.yml lines 277-305
section .github/workflows/c14-fencing-smoke.yml lines 1-49
section .github/workflows/c14-fencing-smoke.yml lines 85-94
section .github/workflows/c14-fencing-smoke.yml lines 228-240
section .github/workflows/k02-cpu-smoke.yml lines 1-49
section .github/workflows/k02-cpu-smoke.yml lines 85-94
section .github/workflows/k02-cpu-smoke.yml lines 228-240
section .github/workflows/k03-memory-smoke.yml lines 1-49
section .github/workflows/k03-memory-smoke.yml lines 85-94
section .github/workflows/k03-memory-smoke.yml lines 228-240
section .github/workflows/k03-producer-smoke.yml lines 1-49
section .github/workflows/k03-producer-smoke.yml lines 86-95
section .github/workflows/k03-producer-smoke.yml lines 233-246
section .github/workflows/k03-heap-cluster-trial.yml lines 1-49
section .github/workflows/k03-heap-cluster-trial.yml lines 86-95
section .github/workflows/k03-heap-cluster-trial.yml lines 233-246
section infra/scripts/tests/test_c14_fencing_smoke_workflow.py lines 17-23
section infra/scripts/tests/test_c14_fencing_smoke_workflow.py lines 57-86
section infra/scripts/tests/test_c14_fencing_smoke_workflow.py lines 115-127
section infra/scripts/tests/test_k02_cpu_smoke_workflow.py lines 17-22
section infra/scripts/tests/test_k02_cpu_smoke_workflow.py lines 57-85
section infra/scripts/tests/test_k02_cpu_smoke_workflow.py lines 115-125
section infra/scripts/tests/test_k03_memory_smoke_workflow.py lines 17-22
section infra/scripts/tests/test_k03_memory_smoke_workflow.py lines 57-85
section infra/scripts/tests/test_k03_memory_smoke_workflow.py lines 114-125
section infra/scripts/tests/test_k03_producer_smoke_workflow.py lines 26-64
section infra/scripts/tests/test_k03_producer_smoke_workflow.py lines 97-111
section infra/scripts/tests/test_k03_heap_cluster_trial_workflow.py lines 27-59
section infra/scripts/tests/test_k03_heap_cluster_trial_workflow.py lines 64-80
section AGENTS.md lines 38-59
section AGENTS.md lines 66-75
section docs/agents/factory.md lines 76-84
section docs/agents/factory.md lines 120-128
section docs/agents/factory-implementation.md lines 34-37
section docs/agents/pull-requests.md lines 20-20
section docs/agents/pull-requests.md lines 66-76
section docs/agents/factory-merge-autonomy.md lines 24-24
section docs/agents/factory-merge-autonomy.md lines 65-68
section docs/adr/ADR-020.md lines 19-22
section .github/workflows/scenario-rehearsal.yml lines 1-61
section .github/workflows/sweeper.yml lines 1-19
section .github/workflows/dotnet-verification.yml lines 15-58
section .github/workflows/dotnet-verification.yml lines 96-106
section .github/workflows/dotnet-verification.yml lines 246-288
section .github/workflows/dotnet-verification.yml lines 303-317
section .github/workflows/dotnet-verification.yml lines 348-349
section .github/workflows/dotnet-verification.yml lines 364-365
section .github/workflows/dotnet-verification.yml lines 389-396
section .github/workflows/dotnet-verification.yml lines 449-463
section .github/workflows/dotnet-verification.yml lines 476-494
section infra/scripts/phase/registry.py lines 105-123
section infra/scripts/phase/registry.py lines 206-226
section infra/scripts/phase/registry.py lines 297-317
section infra/scripts/phase/registry.py lines 364-405
section infra/scripts/phase/rehearsal.py lines 54-56
section infra/scripts/phase/rehearsal.py lines 942-962
section infra/scripts/phase/rehearsal.py lines 1007-1029
section infra/scripts/phase/rehearsal.py lines 1185-1195
section infra/scripts/phase/rehearsal.py lines 1218-1231
section infra/scripts/phase/rehearsal.py lines 1280-1296
section infra/scripts/phase/tests/test_registry.py lines 285-302
section infra/scripts/phase/tests/test_registry.py lines 520-594
section infra/scripts/phase/tests/test_registry.py lines 610-656
section charts/parchwell/scenario-registry.json lines 491-507
section charts/parchwell/scenario-registry.json lines 732-776
section charts/parchwell/scenario-registry.json lines 793-858
section infra/scripts/tests/test_phase_bridge.py lines 1-9
section infra/scripts/lifecycle/install-tools.sh lines 23-26
section package.json lines 7-7
section scripts/check-docs.mjs lines 11-49
section scripts/gate-route.py lines 260-332
section scripts/check-tests.py lines 665-683
section scripts/plan-scope-gate.py lines 217-258
section scripts/plan-scope-gate.py lines 1110-1121
section scripts/docs-skip-gate.py lines 136-166
section scripts/merge-group-reuse.py lines 284-315
section scripts/codex-review-gate.py lines 674-714
section scripts/azure-trigger-gate.py lines 234-257
section scripts/azure-trigger-gate.py lines 304-334
section scripts/verify-dotnet.sh lines 584-615
section scripts/startup-bytes.py lines 384-407
```
