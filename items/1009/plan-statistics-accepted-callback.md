# Issue 1009: statistics-accepted-callback contract-grade plan

A statistics session can report `capture_loss` for a report that it accepted and saved, because the callback stays registered as in flight for a moment after its report is queued. This plan ends the registration while the session's state gate is still held, so completion can never see it. One pull request changes the session, adds a test that holds a callback after acceptance, and corrects one paragraph of the operations page.

Revision: r2
Base commit: `af6d4c74f8863dfd982cad9f92d7733bc29bf7fc` (`main`, 2026-12-24)
Plan branch: `claude/1009-plan`
Pull request name: `statistics-accepted-callback` (one pull request, no split)
Planning model: `claude-opus-5-6`

Terms. The state gate is the lock `_gate` of `KafkaStatisticsSession`. A callback is registered from `TryBeginCapture` to `EndCapture`. Sealing is the step in `BuildCompletion`, under the gate, that freezes the result and records capture loss when any callback is still registered.

## Goal and authority

Authorities, in creation order:

1. The body of [issue 1009](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1009), sections `Outcome` and `Acceptance criteria`. The rest is context.
2. Tool: Claude Code, [comment 8037594762](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1009#issuecomment-8037594762).
3. Item approval: `ready-for-agent` applied by `haripraghash` at 2026-12-24T15:17:59Z (event 40592989768).

> ## Outcome
>
> A statistics session whose reports were all accepted, processed and saved before its deadline reports a complete result, however the callback's thread is scheduled. A report that the session did not accept still makes the result incomplete.
>
> ## Acceptance criteria
>
> - [ ] An automated test holds a callback after its report is accepted and before the callback returns, lets completion finish, and gets a complete result with no diagnostics. The test fails on the code before the fix.
> - [ ] That test covers both forms of completion: with and without a list of expected brokers.
> - [ ] A callback that has registered but whose report is not yet accepted when completion seals still gives an incomplete result with `capture_loss`.
> - [ ] 20 consecutive runs of the `Parchwell.Kafka.Tests` project in a linux/arm64 container, under the four-lane load described above, show no failure with `capture_loss` in a test that expects a complete result. The commands and counts are recorded.
> - [ ] The operations documentation of the statistics session states which callbacks make a result incomplete, and matches the behaviour.
> - [ ] No existing test assertion is loosened, deleted, skipped or retried.
> - [ ] No published result, verdict or expected outcome is changed.

The planner's question in the body: a callback whose report is already queued does not count as in flight.

## Scope

Files allowed to change:

| File | Change |
|---|---|
| `src/Parchwell.Kafka/Statistics/KafkaStatisticsSession.cs` | R1, and the observer of C2 |
| `tests/Parchwell.Kafka.Tests/Statistics/KafkaStatisticsLateCaptureTests.cs` | The two new tests (test map). Additions only |
| `docs/operations/statistics-bridge.md` | C1. Nothing else |
| `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` | Only what `c5_runtime.py renew` writes (R5) |

Must not change: `results/`, `scenarios/`, `src/Parchwell.Verifier/`, every workflow, every other test file, and every file not in the table.

Size (estimate, 2026-12-24, from the scratch prototype's diff): about 105 changed lines in 4 files, about 20 of them written by `renew`.

The qualification file matches the protected pattern `Parchwell.Verifier*/`, so Hari approves this plan and merges the pull request.

## External contracts

### C1. Operations text

In `docs/operations/statistics-bridge.md`, "Drain, completion and clock proof", the paragraph that starts "Completion freezes capture membership" loses its second sentence:

```text
Registered callbacks still in flight and capture loss before that boundary make the result incomplete, even if a diagnostic arrives later.
```

In its place:

```text
A callback is in flight from its registration until the session queues or refuses its report. When the report is queued, the registration ends before the session releases its state gate. A callback whose report is queued is therefore never in flight at the boundary, even if its thread has not returned yet. A callback still in flight at the boundary has a report that the session did not accept. It makes the result incomplete with `capture_loss`, even if a diagnostic arrives later, and so does capture loss recorded before the boundary.
```

### C2. Unchanged contracts

- Diagnostic codes, their meaning for refused reports, `KafkaStatisticsCompletion` and every public signature stay as they are.
- The session's internal constructor gains one optional last parameter, `Action? acceptedCaptureObserver = null`. It is a test boundary like `completionBoundaryObserver`. No production code passes it, and `KafkaStatisticsBridgeFactory` does not expose it.

### C3. Renewal basis

The exact `--basis` text of R5:

```text
Statistics session (issue 1009): the callback registration ends before the state gate is released, and one optional internal test observer; shared input only, no target changes.
```

## Requirements

- R1. WHEN a callback has entered the state gate, THEN its registration ends before the gate is released, on every path out: queued, `late_capture`, `oversized_snapshot` and `capture_queue_overflow`. Each path records its loss or diagnostic before the registration ends, as today.
- R2. WHEN a callback does not get the gate, THEN it records capture loss and `capture_contention` before its registration ends, as today.
- R3. WHEN a callback is registered and its report is not yet accepted at the seal, THEN the result is incomplete with `capture_loss`, as today.
- R4. WHEN a report was queued, THEN the observer runs on the callback's thread as the first action after the gate is released, and before `TryCapture` returns. WHEN a report was refused, THEN it does not run. A comment says that its place directly after the release is what makes the test fail if the registration ever outlives the gate.
- R5. WHEN the code change is committed, THEN `c5_runtime.py renew` runs once with the C3 basis, and its output is a commit of its own. WHEN `main` has changed the qualification file, THEN the implementer takes the file from `main` and runs `renew` again. It is never merged by hand.
- R6. WHEN `renew` or `check` reports anything other than A4 expects, THEN the implementer stops and hands off.

## Invariants and safety rules

- Sealing, the flags of `KafkaStatisticsCompletionState` and the order in `BuildCompletion` do not change.
- The callback still never waits for the gate and does no I/O. The only added work under the gate is the existing atomic decrement.
- No test waits, retries or sleeps to avoid the race. No existing test line is removed or changed.
- Standing fixture rule. No new check rejects an existing fixture here. If one does, the implementer either (a) changes the fixture so it passes, keeping every assertion and the boundary it exercises, or (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what this plan produces. Never removing a case, loosening an assertion or changing a check. The PR implementation notes list each change and what forced it.

Why this fix. Sealing holds the gate. A callback that ends its registration inside the gate is either wholly before the seal, so it is not registered, or it has not entered the gate, so its report is not accepted. The rejected alternatives: waiting or retrying in the tests hides the race and leaves live runs exposed; having the seal wait for registered callbacks would let a stopped callback thread hold completion past its deadline.

## Test map

New theory in `KafkaStatisticsLateCaptureTests`: `Given_CallbackPausedAfterAcceptance_When_CompletionSeals_Then_CompletionStaysComplete`, with cases `capture-only` (`CompleteAsync(token)`) and `inventory` (`CompleteAsync(["broker/1"], token)`).

Input: a controlled clock that starts at 9,000,000 microseconds, `nativeClockCompatible: true`, a recording sink and an observer that signals and then blocks. The clock advances 1 s, completion starts, the clock advances 1 ms, and another thread calls `TryCapture` with the class's standard report at 10,000,001. The test waits for the signal, then for completion, each for at most the 5 s watchdog. It releases the callback in a `finally`.

| Req | Test | Expected |
|---|---|---|
| R1, R4 | New theory, both cases | Before release: completion has returned and the callback task has not completed. Joined diagnostic codes equal the empty string; `IsComplete` true; `MissingBrokers` empty; exactly one written report, timestamp 10,000,001. After release `TryCapture` returns true |
| R4, refused report | New fact `Given_RefusedReport_When_CallbackReturns_Then_AcceptedCaptureObserverDoesNotRun`: the same session with an observer that counts its calls; the clock advances 1 s, then 1 ms | `TryCapture` of 16,385 characters `x` (limit 16,384) returns false and the count is 0; `TryCapture` of the standard report at 10,000,001 returns true and the count is 1 |
| R1 on the old order | The same theory, registration ended after the observer call (A1) | Both cases fail: joined codes are `capture_loss` |
| R3, no broker list | Existing `KafkaStatisticsCaptureCompletionTests.Given_CallbackPausedBeforeGate_When_CompletionSeals_Then_ReturnedLossCannotBeRewritten` | Unchanged and passing: incomplete, `capture_loss` alone |
| R3, broker list | Existing `KafkaStatisticsBoundaryTests.Given_CallbackPausesBeforeAdmissionGate_When_CompletionSeals_Then_ResultIncludesCaptureLoss`, cases `timestamp` and `utc` | Unchanged and passing: incomplete, `capture_loss` alone |
| R2 | Existing `KafkaStatisticsCaptureCompletionTests.Given_CaptureContendsWithCompletionGate_When_FreshReportFollows_Then_LossStaysLatched` | Unchanged and passing: `capture_contention` and `capture_loss` |
| R1, refused paths | Existing `KafkaStatisticsLateCaptureTests.Given_CallbackAdmittedBeforeCaptureClosed_When_ItReachesGateAfterClose_Then_LossIsReported`, `KafkaStatisticsCaptureCompletionTests.Given_BlockedWorkerAndFullQueue_When_FreshReportFollows_Then_OverflowRemainsIncomplete` and `KafkaStatisticsLifetimeTests.Given_OversizedInputIsCaptured_When_ValidCoverageWouldOtherwiseBePossible_Then_InputLossStaysLatched` | Unchanged and passing |
| R5, R6 | A4, and the required `.NET verification` check | `qualified` |

## Deployment assumptions

None. The change is in-process locking and reads no deployed or service behaviour. No Kafka, librdkafka or Event Hubs behaviour is relied on.

## Deferred work

One item: mutation acceptance on `main`.

- Evidence that it is needed: `KafkaStatisticsSession.cs` is a shared mutation input (`c5-runtime-qualification.json`, `shared_inputs`). [Evidence pack](../../docs/agents/factory-scenarios.md#evidence-pack) then requires a passing applicable run on `main` after the merge. It cannot run before the merge.
- Verdict path: it blocks the next evidence-pack publication, not this merge.
- Who and when. Issue 982 (K03-producer) is the next publication in progress. [Its plan](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/ad5b12c0e5b5a9e0e41905d59ac8232b1a2d6df0/items/982/plan-k03-producer-run.md), section 9, caps its fast mutation run (run 2) at one and starts its cluster run (run 4) only when run 2 covers every mutation input on that commit.
  - WHEN this pull request merges before run 2 is dispatched, THEN run 2 covers it and no extra run is needed. This is the wanted order. It also puts the fix into the cluster run.
  - WHEN run 2 has already been dispatched, THEN this pull request waits until the K03-producer verdict pull request has merged. Merging earlier would change a mutation input after the acceptance run (run 2), which run 4, run 5 and the publication rest on. Run 5, the full-suite run, cannot cover this change by itself: it belongs to the commit of the fast acceptance run ([Full-suite check before publication](../../docs/operations/verifier-mutation.md#full-suite-check-before-publication), steps 1 and 5). The session that finds this hands off.
  - WHEN run 2 has not covered it by the time a later evidence pack is to be published, and that publication has no acceptance run of its own that does, THEN the control session of that publication dispatches one run, full or scoped as the Evidence pack rule decides. Cap: 1. Exhaustion action: open a fix issue and hand off to Hari; nothing is published.
- Completion evidence: a `summary.json` with `measurement_complete: true` and `break_passed: true` for a commit that includes the merge.

The mutation workflows reach no Azure resource.

## Acceptance commands

- A1. In a scratch clone at the final head, move the end of the registration to after the observer call, build, and run the class with `--filter-class Parchwell.Kafka.Tests.Statistics.KafkaStatisticsLateCaptureTests`. Evidence: 10 tests, 2 failed, both the new theory, each with actual value `capture_loss`. At the unmodified head: 10 tests, 0 failed.
- A2. On a Mac `./scripts/mac-checks.sh --project Parchwell.Kafka.Tests --project Parchwell.LoadGen.Tests`; on Linux `./scripts/verify-dotnet.sh --tier fast` with the same two `--project` options. Evidence: exit 0. LoadGen is the other project that builds sessions. Hosted CI is the gate.
- A3. `bash load-runs.sh <final head> <new directory>`, with `items/1009/load-runs.sh` copied from the approved commit of the plan branch and run from the repository root, with no other heavy work on the machine. Evidence: exit 0 and the line `20 runs, 0 failed`. Record the command and the printed lines in the PR implementation notes. One run of the script is the 20 consecutive runs. WHEN a test fails, THEN apply "When A3 shows a failure" below.
- A4. `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py renew --head HEAD --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json --basis "<C3>"`, then `check --base $(git merge-base origin/main HEAD) --head HEAD` with the same `--qualification`. Evidence: `renewed` naming only `KafkaStatisticsSession.cs`, then `"status": "qualified"` with no reasons.
- A5. `npm run check:docs`. Evidence: no new warning in `docs/operations/statistics-bridge.md`.
- A6. `git diff --numstat $(git merge-base origin/main HEAD) HEAD`. Evidence: only the four files of "Scope", and 0 removed lines for the test file.

When A3 shows a failure:

- A failure whose message names `capture_loss` in a test that expects a complete result is a failed criterion: stop and hand off.
- An `IsComplete` failure that does not print its diagnostics counts as `capture_loss` until shown otherwise. The implementer prints the diagnostics in a scratch copy, as the issue did, and runs the script once more there.
- A failure shown to have another cause does not fail this criterion. It is recorded with its message, and a follow-up issue is proposed. No test is changed for it here.
- Cap: 2 runs of the script on the final head and 1 on a scratch copy. Exhaustion action: push -wip and hand off to the next session.

## Planning runs

Made on 2026-12-24 in a scratch clone at the base commit, in the `parchwell-mac-checks` linux/arm64 image. The clone is not committed.

- The class with both new tests, old order: 10 tests, 2 failed, both the theory, each with `capture_loss`. With the fix: 10 tests, 0 failed. The load runs below were made before the second new test was added, so they count 579 tests per run and the final head has 580.
- `check` before the renewal: `rejected`, `stale_inputs` and `unaccounted_inputs`. `renew` with the C3 basis: `renewed`, `KafkaStatisticsSession.cs` only. `check` after it: `qualified`.
- Four lanes of five runs with the fix: 20 runs, 0 failed, 579 tests per run, 248 s.
- The same with the old order, as a control for the load: 20 runs, 20 failed. The new theory failed in both cases of every run (40 failures), each naming `capture_loss`. Existing tests failed 16 times in 7 methods, all on the `IsComplete` assertion.
- `items/1009/load-runs.sh` itself, on the fixed code: exit 0, `20 runs, 0 failed, 0 failed cases, tests per run {579: 20}`, 245 s for the lanes.
- Not run in planning: the LoadGen tests, the `test_c5_*.py` suite and the documentation checks. A2, A5 and hosted CI cover them.

## Plan-check questions

- (a) Effort that scales with an unknown number: the failures of A3. Its caps and exhaustion action are above. The mutation run has a cap of 1.
- (b) Stricter or broader than the outcome: A3 asks for no failed test at all as its first evidence, while the criterion names only `capture_loss`; the failure rules bring it back to the criterion. The renewal is not named in the issue; the required check rejects the change without it. Nothing else.
- (c) Dependence on what is neither on `main` nor in the pull request: A3 uses `items/1009/load-runs.sh` from the plan branch, run in planning as above, and a local image that `scripts/mac-checks.sh` on `main` builds. Nothing else.
- (d) Routes, read at the base commit:
  - `.NET verification`, tests: `.github/workflows/dotnet-verification.yml` runs `Parchwell.Kafka.Tests` as its own matrix row with `./scripts/verify-dotnet.sh --project`. A new test in an existing class needs no shard entry: `scripts/dotnet-test-shards.tsv` has none for this project.
  - `.NET verification`, mutation qualification: the step "Qualify verifier mutation runtime" runs `c5_runtime.py check`, which rejects the change without a renewal. R5 and A4 change that; the planning run shows `qualified`. `NON_RENEWABLE` in `c5_runtime.py` does not hold the session file.
  - `.NET verification`, mutation gate inputs (G3): `scripts/mutation-gate-inputs.py` rejects a raised `budget_seconds` in the qualification file. `renew` leaves it at 4500.
  - `.NET verification`, verifier test gate (G2): `scripts/check-verifier-tests.py` judges test methods and assertions under `tests/Parchwell.Verifier*/`. None changes.
  - `.NET verification`, build-file gate (G4): no project, solution or lock file changes.
  - `Kafka XML inventory consistency`, in `scripts/verify-dotnet.sh`: no public member changes, and the build runs it.
  - `.NET verification`, qualification tests: the same step first runs the `test_c5_*.py` suite, which reads the qualification file. Commit `0982f131`, on `main`, is the same kind of renewal of shared inputs, and it merged through this check.
  - `.NET verification`, "Verify Kafka mapping coverage": `scripts/verify-kafka-coverage.sh` runs only the `Configuration` tests, which this change does not touch.
  - Lifecycle verification: its script, chart and workflow checks pin none of the four files (`scripts/pin-search.py`). It runs the load generator host against the chart environment, and no option or signature that the host uses changes.
  - Worker image smoke: starts the worker images; no option, signature or build file changes.
  - Codex review gate: judges the review of the head, not file content.
  - Later step, mutation acceptance: "Deferred work".
- (e) Inputs of each check the plan defines: none. The plan adds no validator, predicate or gate.
- (f) `none`. No rule text leaves a file read at startup.

## Sources

All at the base commit.

- `src/Parchwell.Kafka/Statistics/KafkaStatisticsSession.cs`: `TryCapture` lines 110 to 165, `BuildCompletion` lines 774 to 828, `KafkaStatisticsCompletionState` from line 1021.
- `docs/operations/statistics-bridge.md` line 87.
- `docs/operations/verifier-mutation.md` lines 8, 10, 104 and 106 (relevance, mutation inputs, renewal).
- `docs/agents/factory-scenarios.md` line 20 (mutation acceptance).
- `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py`: `check`, `renew`, `renew_v2`, `NON_RENEWABLE`.

## Reading list

```reading-list
base af6d4c74f8863dfd982cad9f92d7733bc29bf7fc
change src/Parchwell.Kafka/Statistics/KafkaStatisticsSession.cs
change tests/Parchwell.Kafka.Tests/Statistics/KafkaStatisticsLateCaptureTests.cs
change docs/operations/statistics-bridge.md
change tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json
section src/Parchwell.Kafka/Statistics/KafkaStatisticsSession.cs lines 52-165
section src/Parchwell.Kafka/Statistics/KafkaStatisticsSession.cs lines 763-828
section src/Parchwell.Kafka/Statistics/KafkaStatisticsSession.cs lines 1021-1127
section src/Parchwell.Kafka/Statistics/KafkaStatisticsBridgeFactory.cs lines 48-74
section docs/operations/statistics-bridge.md lines 87-87
section docs/operations/verifier-mutation.md lines 8-10
section docs/operations/verifier-mutation.md lines 104-106
section docs/agents/factory-scenarios.md lines 20-20
section tests/Parchwell.Kafka.Tests/Statistics/KafkaStatisticsLateCaptureTests.cs lines 1-124
section tests/Parchwell.Kafka.Tests/Statistics/LateCaptureTestSupport.cs lines 7-41
section tests/Parchwell.Kafka.Tests/Statistics/LateCaptureTestSupport.cs lines 262-332
section tests/Parchwell.Kafka.Tests/Statistics/KafkaStatisticsCaptureCompletionTests.cs lines 355-422
section tests/Parchwell.Kafka.Tests/Statistics/KafkaStatisticsBoundaryTests.cs lines 17-60
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py lines 386-387
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol check
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol renew
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol renew_v2
section .github/workflows/dotnet-verification.yml lines 45-88
section .github/workflows/dotnet-verification.yml lines 197-237
section .github/workflows/dotnet-verification.yml lines 350-424
section docs/operations/verifier-mutation.md lines 843-855
section scripts/mutation-gate-inputs.py lines 1-40
section scripts/pin-search.py lines 1-20
section AGENTS.md heading Handoffs
section scripts/check-verifier-tests.py lines 1-40
section scripts/dotnet-test-shards.tsv lines 1-19
section scripts/mac-checks.sh lines 1-30
section scripts/verify-dotnet.sh lines 1-30
section scripts/verify-kafka-coverage.sh lines 1-26
```

## Open questions for Hari

None.

## Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope, when R6 or the A3 failure rules say so, or when run 2 of issue 982 has been dispatched and the K03-producer verdict pull request has not merged.
