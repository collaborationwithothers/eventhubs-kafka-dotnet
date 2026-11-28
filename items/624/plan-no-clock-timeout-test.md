# No-clock timeout test: contract-grade plan

Revision: r3. Base commit: `2c2a77515470cb903c13fcfdc11aa13da101606d` on `main`. At r2, `main` is at `3a69de5db66e914a45767a73a8a2fb3b3c24dad2`, which differs from the base commit only in `.github/workflows/wait-timer-test.yml`, `docs/operations/wait-timer-test.md`, `infra/scripts/lifecycle/check-offline.sh` and `infra/scripts/tests/test_tools_offline.py`; the plan neither changes nor cites them, and none is a mutation shared input in `c5-runtime-qualification.json`.

Changes since r2: section 11, D1 states its exhaustion action ([plan check 7244123708](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/624#issuecomment-7244123708), blocking finding 1).

Changes since r1: Hari's [decision 7244024246](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/624#issuecomment-7244024246), confirmed by his thumbs-up, answers Q1. Section 1 lists it as authority, section 5 fills `<DECISION_URL>` with its URL, and section 15 states `None`.

One pull request makes the kept verifier test `Given_NoClock_When_StoreSlowerThanBlobTimeout_Then_UploadFails` deterministic. A recorded failure from the proof campaign shows the cause: the test's fake store lets the capture manifest write be cancelled by the same real 10 ms Blob timeout that the test uses to fail the chunk upload, so under load the manifest is sometimes not written and the test throws before its assertions. The fix changes only that fake store, keeps every assertion, and renews the runtime qualification, whose timing risk Hari accepted by name in [decision 7244024246](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/624#issuecomment-7244024246). No question is open.

## 1. Goal and authority

Goal: the test still proves what the issue names (an upload slower than the Blob I/O timeout, with no injected clock, records `complete` false and an `upload_failed` gap) and no longer fails when the process is slow, so it stops recording false mutation kills.

Authority, in creation order:

1. The body of issue #624 (Evidence, Effect, Acceptance, Out of scope), labelled `ready-for-agent`.
2. [Decision 7244024246](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/624#issuecomment-7244024246) (2026-11-28, posted by `haripraghash-bot` recording Hari's answer in the #499 control session chat, with the line `Confirmation: thumbs-up required` and Hari's thumbs-up; `python3 scripts/decision-log.py --issue 624` on 2026-11-28: "Confirmation: thumbs-up from haripraghash", exit 0). Point 1 accepts by name the timing risk of renewing `c5-runtime-qualification.json` for this test-only change without a hosted timing diagnostic before merge, and the renewal basis cites it. Point 2 sets that this revision cites it, states "Open questions for Hari: None", and gets a fresh plan check.

The other comments on the issue at this revision are the r1 plan comment 7243956919 and the handoff 7243967059; neither is a decision.

There is no item plan and no parent plan: this is a test-harness fix issue, and the issue body is the specification. No implementing-tool comment exists, so under docs/agents/factory.md "Item lifecycle" step 2 the implementing tool is Claude Code.

Context, not authority: [#602 decision 7224014847](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/602#issuecomment-7224014847), which the issue cites for its test-order clause (point 2) and which sets who dispatches acceptance and daily campaigns (points 3 and 5); the R33 finding in [#602 comment 7243347746](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/602#issuecomment-7243347746); and the sibling plan for issue #621 on branch `claude/621-plan` (`items/621/plan-owned-flow-guard.md` r2), whose renewal and measurement shape this plan follows.

## 2. Scope

The pull request is named "No-clock timeout test". Its branch is `claude/624-no-clock-timeout-test`.

Files allowed to change:

| File | Protected | Change |
|---|---|---|
| `tests/Parchwell.Verifier.Tests/Window/ConsumedMetadataCaptureTests.cs` | yes (`Parchwell.Verifier*/` in `.github/CODEOWNERS`) | R1 to R4, inside the nested `DelegateStore` class only |
| `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` | yes (same entry) | R5, written only by the `renew` command |

Paths that must not change: everything under `src/`; every other file under `tests/`, including `tests/Parchwell.Verifier.Tests/Window/WindowConsumerTests.cs`, `tests/Parchwell.Verifier.Tests/Component/MutationExcluded/ConsumedMetadataCaptureTests.cs`, `tests/Parchwell.Verifier.Tests/Mutation/*.py`, `c5-fast-suite-excluded.json`, `stryker-c5-config.json` and `Parchwell.Verifier.Tests.csproj`; every test method body in `ConsumedMetadataCaptureTests.cs`, including all of lines 390 to 402; `.github/**`; `.config/dotnet-tools.json`; `scripts/**`; `docs/**`; `results/**`; every `scenarios/*/expected.yaml`; AGENTS.md and CLAUDE.md.

Out of scope, as the issue sets: the mutation workflows, Stryker settings and the shard layout. Also out of scope: any hosted dispatch, any change to `ConsumedMetadataCapture` (production behaviour), and the other tests, because the cause is not shared (section 3, last point).

Because both files are protected, the merge is Hari's (AGENTS.md GOVERNANCE "Merge rule").

## 3. Cause, from evidence

Recorded failure. The planning session downloaded the logs artifact `c5-logs-46149027300-1-abrupt-classification-p4` of [coordinator run 46149027300](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/46149027300) (the proof campaign, `main` `7639d40826b2222c7dcc39dc14ab8145a9cf784c`). Its mutation report `c5-mutation-46149027300-1-abrupt-classification-p4` holds the `AbruptClassification.cs` line 90 mutant (columns 21 to 80) as Killed with `killedBy` only this test. In that shard's RPC log `test-servers/rpc-Parchwell.Verifier.Tests-MtpRunner-1-20261128-132218-4309027.log`, line 10876, run id `93877991-c5a0-43c4-8f5d-70e12aa7a8a4`, the test node has `execution-state` `error`, `time.duration-ms` 23, and:

```
error.message : System.InvalidOperationException : Sequence contains no matching element
   at System.Linq.Enumerable.Single[TSource](IEnumerable`1 source, Func`2 predicate)
   at Parchwell.Verifier.Tests.Window.ConsumedMetadataCaptureTests.Given_NoClock_When_StoreSlowerThanBlobTimeout_Then_UploadFails() in .../ConsumedMetadataCaptureTests.cs:line 426
```

At `7639d408`, line 426 of the test file is the `store.Objects.Single(p => p.Key.EndsWith("capture.json", ...))` call (line 397 at the base commit). So the failing step is not an assertion: `capture.json` was never stored. The other false kill (fast campaign, `VerifierResultCodec.cs` line 737) was not inspected; the plan does not rely on it.

Mechanism, from the source at the base commit:

- `ConsumedMetadataCapture.Finish` (`src/Parchwell.Verifier/VerifyRun/Window/ConsumedMetadataCapture.cs` lines 205 to 226) first calls `Seal()`, then creates a new `CancellationTokenSource(_options.BlobIoTimeout!.Value, _clock)` (line 222) and writes the manifest with `_store.CreateAsync(_prefix + "capture.json", json, timeout.Token)` (line 223). Any exception is swallowed (line 225), so a failed write leaves no manifest.
- With no `UseClock` call, `_clock` is `TimeProvider.System` (line 35), so the manifest write gets a real 10 ms deadline from the test's `options.BlobIoTimeout = TimeSpan.FromMilliseconds(10)` (test line 393). The countdown "starts during the call to the constructor" (section 9, S1).
- The test's `DelegateStore` (`WaitForToken = true`, line 394) makes only `.jsonl` writes wait for the token (line 427), but calls `cancellationToken.ThrowIfCancellationRequested()` for every write (line 429), the manifest included. If 10 ms or more of real time passes between line 222 of the capture and line 429 of the store (thread preemption, a garbage collection pause or first-call compilation, all more likely while Stryker runs many test processes on a shared runner), the manifest write throws, the capture swallows it, and line 397 of the test throws `InvalidOperationException`. The recorded failure is exactly that exception at that line. Inferred, not measured: which of those pauses occurred in the recorded run, and the failure rate.
- Not test order. `DelegateStore` and the capture are created per test, `ConsumedMetadataCapture` has no static field, and the failure needs only elapsed real time. So the issue's test-order clause does not apply and no finding under #602 decision 7224014847 point 2 is reported.
- Not shared. The only other test that sets a 10 ms `BlobIoTimeout`, `WindowConsumerTests.Given_StoreSlowerThanBlobTimeoutInRealTime_When_DrainClockStill_Then_CaptureIsComplete` (`WindowConsumerTests.cs` line 301), runs the capture through `WindowConsumer.Drain` with a `ManualKafkaTimeProvider`, and `Drain` calls `capture?.UseClock(timeProvider)` (`WindowConsumer.cs` line 31), so its deadlines never expire on real time. The three `Given_CaptureClockAdvances...` tests in this file call `UseClock` with a manual clock.

## 4. Design

In `DelegateStore`, when `WaitForToken` is true, a write whose name does not end with `.jsonl` completes without observing its cancellation token. The chunk upload still waits on the token and then throws, so the capture still records `upload_failed`. The manifest write no longer depends on elapsed time, so the test's outcome depends on real time only through the existing 30-second ceiling of the chunk wait (line 427), which bounds a broken capture that never cancels.

When `WaitForToken` is false, `DelegateStore` behaves exactly as at the base commit, because `Given_CaptureClockAdvancesDuringManifestWrite_When_Finishing_Then_TimeoutBoundaryApplies` relies on the manifest write observing a token cancelled by the manual clock (its `written: false` rows).

What the test proves is unchanged: the timeout under test is the chunk upload's, on the system clock, and every assertion stays. The manifest timeout is covered on a manual clock by `Given_CaptureClockAdvancesDuringManifestWrite_When_Finishing_Then_TimeoutBoundaryApplies` at 99, 100 and 101 ms.

Rejected alternatives:

- A longer `BlobIoTimeout` (for example 1 s). It narrows the race but keeps it, and makes every run of the test wait that long, once per mutant.
- Injecting a clock. The test's purpose is the system-clock path; the issue requires "with no injected clock".
- A separate manifest store or retry. More code for the same effect; a retry still depends on time.

## 5. External contracts

This pull request changes no wire format, failure name, stage name, configuration key, CLI flag, Kafka client setting or verifier predicate. It changes no test input or expected value. It touches one contract:

- **Qualification file.** `c5-runtime-qualification.json` changes only by running `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py renew --head <HEAD_SHA> --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json --basis "<BASIS>"` (docs/operations/verifier-mutation.md "Runtime qualification diagnostics", version 2 `renew`; `c5_runtime.py` `renew` line 2554 and `renew_v2` line 2609). `<HEAD_SHA>` is the commit that holds the test change. All seven `timing_inputs` contexts already assess this path's shared-input hash `84e8a350092ee589e12d2aeaaca92d0d6142f6e90c1e337f2788ce9e160066ef` (equal to `sha256sum` of the file at the base commit), so `renew` rewrites each of those assessments and the top-level `shared_inputs` hash. `<BASIS>` is exactly the following text, with the placeholders filled from R6 and nothing else changed:

  `Issue 624 makes the fake store of ConsumedMetadataCaptureTests.Given_NoClock_When_StoreSlowerThanBlobTimeout_Then_UploadFails complete its manifest write without observing the real 10 ms token, so the test no longer fails when the process is slow. No target, runner, workflow or test assertion changed. Local mutation-only suite wall, <CORES>-core container, idle, fresh process per run, 2 runs each on <DATE>: <B1> s and <B2> s before, <A1> s and <A2> s after. Timing risk accepted by https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/624#issuecomment-7244024246.`

  `<CORES>` is the output of `nproc`, `<DATE>` the UTC date of the runs as `YYYY-MM-DD`, and `<B1>`, `<B2>`, `<A1>`, `<A2>` the walls in seconds with two decimals, in run order. The URL at the end is [decision 7244024246](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/624#issuecomment-7244024246) point 1, which answered r1's Q1.

## 6. Requirements

R1. WHEN `DelegateStore.WaitForToken` is true and `CreateAsync` or `CreateStreamAsync` is called with a name that does not end with `.jsonl` (ordinal) THEN the store stores the content under that name and returns normally whatever the state of the token, and does not advance any clock.

R2. WHEN `DelegateStore.WaitForToken` is true and the name ends with `.jsonl` THEN the store behaves as at the base commit: it waits on `cancellationToken.WaitHandle` for at most 30 seconds, then calls `cancellationToken.ThrowIfCancellationRequested()`, and stores nothing when that throws.

R3. WHEN `DelegateStore.WaitForToken` is false THEN the store behaves exactly as at the base commit for every name: the one-time clock advance for a matching name, then `cancellationToken.ThrowIfCancellationRequested()`, then the store.

R4. WHEN the pull request merges THEN the `<summary>` comment of `DelegateStore` (line 410) states truthfully that with `WaitForToken` the manifest and other non-chunk writes ignore the token, and why, in one sentence ([Code comments](../../docs/engineering/code-comments.md) "Review", false-comment exception). No test method body changes, and no test is added, removed or renamed.

R5. WHEN the pull request is opened THEN the qualification file has been renewed with the command and basis of section 5, as a separate commit after the test change, and `c5_runtime.py check --base <merge base> --head <HEAD>` does not report `rejected`. If a later commit changes the test file again, `renew` runs again on that commit with the same basis, and R6 is measured again on that commit for the "after" values.

R6. WHEN the implementer prepares the renewal THEN it measures the mutation-only suite wall locally, as `items/621/plan-owned-flow-guard.md` r2 R8 on branch `claude/621-plan` does. For each of the two commits, the base commit and the commit that holds the test change, it creates a separate checkout with `git worktree add --detach <path> <commit>`, and inside it runs `dotnet build tests/Parchwell.Verifier.Tests/Parchwell.Verifier.Tests.csproj --configuration Release --artifacts-path <path>/.artifacts/r6 -p:RestoreLockedMode=true -p:ParchwellVerifierMutationOnly=true` (the properties of `scripts/verify-dotnet.sh` line 475), with `PARCHWELL_REPOSITORY_ROOT` unset; `.gitignore` ignores `.artifacts/`. It then runs each built test executable twice with no test filter, each run a fresh process, on the same idle machine, timing the whole process wall, and records the four walls, `nproc` and the date in the basis. Caps, policy values and not measurements: each build at most 900 s and each run at most 600 s. If a test fails for an environment reason in a base run, one filter that excludes it is used for all four runs and the PR implementation notes name each excluded test and its failure; at most 2 excluded tests, and never `Given_NoClock_When_StoreSlowerThanBlobTimeout_Then_UploadFails`. Exhaustion action for each cap: `push -wip and hand off to the next session`.

R7. WHEN the after-commit build of R6 exists THEN the implementer runs the load check: it starts `nproc` background busy loops (`sh -c 'while :; do :; done'`), runs that build's test executable 50 times, each a fresh process, with `--filter-method Parchwell.Verifier.Tests.Window.ConsumedMetadataCaptureTests.Given_NoClock_When_StoreSlowerThanBlobTimeout_Then_UploadFails`, then stops the loops. If the executable rejects `--filter-method`, it uses `--filter-class Parchwell.Verifier.Tests.Window.ConsumedMetadataCaptureTests` instead and records that. Every run must exit 0 with the test passed. It records the command, `nproc`, the date and the pass count in the PR description. Caps, policy values: 50 runs and 1200 s in all. Exhaustion action: `record the gap and continue`, recording the number of runs completed. One failing run is a stop under section 16. 50 runs under load is supporting evidence for determinism, not proof; the proof is the design argument of section 4.

R8. WHEN any of R1 to R7 cannot be met without changing a file outside section 2, a test method body or an assertion THEN the implementer stops under section 16.

## 7. Test map

| Req | Test | Inputs | Expected, literal |
|---|---|---|---|
| R1, R2 | `Given_NoClock_When_StoreSlowerThanBlobTimeout_Then_UploadFails` (Fact, unchanged text) | `BlobIoTimeout` 10 ms, no clock, `DelegateStore(null, 0, _ => false) { WaitForToken = true }`, one record, `Finish(true)` | exactly one stored key ending `capture.json`; `complete` false; `gaps[0].code` `"upload_failed"`; `captured_rows` 0. Passes in A1, A5, A6 and every run of R7. |
| R3 | `Given_CaptureClockAdvancesDuringManifestWrite_When_Finishing_Then_TimeoutBoundaryApplies` (3 rows, unchanged text) | advance 99, 100, 101 ms on a manual clock, `BlobIoTimeout` 100 ms | rows 99: one manifest with `complete` true; rows 100 and 101: no manifest. All pass. |
| R3 | `Given_CaptureClockAdvancesDuringChunkUpload_When_Sealing_Then_TimeoutBoundaryApplies` and `Given_CaptureClockAdvancesDuringRolloverUpload_When_Observing_Then_TimeoutBoundaryApplies` (3 rows each, unchanged text) | as at the base commit | as at the base commit; all pass. |
| R4 | every other test of the class | unchanged | unchanged; all pass. |
| R5 | `.NET verification` job step "Qualify verifier mutation runtime" (`.github/workflows/dotnet-verification.yml`) | PR base and head | not `rejected`; the `test_c5_*.py` unit tests pass. |

Boundaries: the token state for a non-chunk write with `WaitForToken` (cancelled or not) no longer matters, which R1 states and the no-clock test exercises in its slow case; the manual-clock rows at 99, 100 and 101 ms keep the manifest-timeout boundary covered with the `WaitForToken` false path (R3). No new test is added: the issue asks for the existing test to be made deterministic, and every added test runs once per mutant.

Standing fixture rule (modelled on [#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567) point 2): when an existing test's fixture is rejected by a check this plan adds or changes, the implementer does exactly one of: (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce. The rule never permits removing a case, loosening an assertion or changing a check. The PR implementation notes list each change with the check that forces it, and the cold review and Codex review check each listed change. This plan adds no check; the only fixture change is R1 in `DelegateStore`.

## 8. Invariants and safety rules

- No assertion in the test file is added, loosened, deleted or skipped (AGENTS.md "Code Review Rules"; the issue's third acceptance point).
- The no-clock test still runs the capture on `TimeProvider.System` with a 10 ms `BlobIoTimeout`: no `UseClock` call is added.
- No file under `src/` changes, so no verifier logic or mutation target changes; `renew` refuses a changed target source.
- No workflow dispatch, Azure access or infrastructure step. Hard safety rules 1 to 3, 5, 6 and 8 are not engaged.
- No number is stated in the PR or the basis that was not measured, except estimates labelled as such (hard safety rule 11).

## 9. Sources

Documentation tool: the Microsoft Learn MCP server (`microsoft_docs_fetch`, `microsoft_docs_search`), read 2026-11-28. No Kafka, librdkafka, Confluent.Kafka or Azure Event Hubs behaviour is relied on.

- S1. [CancellationTokenSource constructors](https://learn.microsoft.com/dotnet/api/system.threading.cancellationtokensource.-ctor?view=net-10.0), `CancellationTokenSource(TimeSpan, TimeProvider)`, Remarks: "The countdown for the delay starts during the call to the constructor. When the delay expires, the constructed CancellationTokenSource is canceled, if it has not been canceled already."
- S2. [CancellationToken.WaitHandle](https://learn.microsoft.com/dotnet/api/system.threading.cancellationtoken.waithandle?view=net-11.0): "Gets a WaitHandle that is signaled when the token is canceled."
- Evidence: [coordinator run 46149027300](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/46149027300), artifacts `c5-mutation-46149027300-1-abrupt-classification-p4` (`stryker/reports/mutation-report.json`) and `c5-logs-46149027300-1-abrupt-classification-p4` (`test-servers/rpc-Parchwell.Verifier.Tests-MtpRunner-1-20261128-132218-4309027.log` line 10876); the test file at `7639d40826b2222c7dcc39dc14ab8145a9cf784c` line 426.
- Repository, at the base commit: `tests/Parchwell.Verifier.Tests/Window/ConsumedMetadataCaptureTests.cs` lines 308 to 402 and 410 to 431; `src/Parchwell.Verifier/VerifyRun/Window/ConsumedMetadataCapture.cs` lines 35, 58, 173 to 189 and 205 to 226; `src/Parchwell.Verifier/VerifyRun/Window/WindowConsumer.cs` line 31; `tests/Parchwell.Verifier.Tests/Window/WindowConsumerTests.cs` lines 300 to 330; `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py` lines 365 (`NON_RENEWABLE`), 2500 (`check`), 2554 (`renew`), 2609 (`renew_v2`); `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` line 385 (this file's top-level hash) and its seven `timing_inputs` assessments of this path; `scripts/verify-dotnet.sh` line 475; docs/operations/verifier-mutation.md "Runtime qualification diagnostics" (the renewal basis must cite evidence that the difference cannot change the estimate, or the authorized acceptance of that risk); docs/agents/factory.md "Evidence pack" (mutation acceptance).

## 10. Estimates

- Suite time. Estimate, 2026-11-28, basis: the change removes one `ThrowIfCancellationRequested` call from one fake-store path of one test and adds no test; the test still waits for its 10 ms chunk timeout. No measurable change expected against the recent local mutation-only walls of 30.50 s and 33.50 s (the #602 renewal basis in `c5-runtime-qualification.json`, measured 2026-11-28). Not measured; R6 measures it.
- Size. Estimate, 2026-11-28, basis: the shape of sections 4 and 6. One pull request, 2 files: the test file about 5 changed lines; `c5-runtime-qualification.json` about 30 to 60 changed lines (one assessment of this path in each of the seven `timing_inputs` contexts plus the top-level hash). Size is reported, not enforced.

## 11. Deferred work

- D1. Mutation acceptance on `main`. Evidence: docs/agents/factory.md "Evidence pack" requires, for a change to any mutation input, a passing `verifier-c5-mutation.yml` run dispatched on `main` after the merge, whose `summary.json` reports `measurement_complete: true` and `break_passed: true` and names a commit that includes the merge. On the verdict path: yes, it gates evidence-pack publication. Why deferred: the rule permits the run only after merge. Responsible: the control session that dispatches the batched acceptance and daily campaigns ([#602 decision 7224014847](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/602#issuecomment-7224014847) points 3 and 5). Stage: after this pull request merges; the next acceptance campaign on a `main` commit that includes it counts, with no extra dispatch. Prerequisite: the merge. Workload bound: one campaign, under that decision. Exhaustion action: if that run fails or is incomplete, open a fix issue, and evidence-pack publication stays blocked (docs/agents/factory.md "Evidence pack"). Completion evidence: that run's `summary.json` values above, and no Killed identity whose only killer is `Given_NoClock_When_StoreSlowerThanBlobTimeout_Then_UploadFails` on a target it does not exercise. Blocks: publication of any evidence pack that relies on verifier mutation acceptance.

## 12. Acceptance commands

| # | Command | Evidence it must produce |
|---|---|---|
| A1 | `./scripts/verify-dotnet.sh --tier fast --project Parchwell.Verifier.Tests` while the change moves (docs/agents/pull-requests.md "Verification gates" step 1; a partial run) | Exit 0; every `ConsumedMetadataCaptureTests` case passes in the normal and mutation-only stages. |
| A2 | `git diff --name-only origin/main...HEAD` | Exactly the two files of section 2. |
| A3 | `git diff origin/main...HEAD -- tests/Parchwell.Verifier.Tests/Window/ConsumedMetadataCaptureTests.cs` | Changes only inside `DelegateStore` (lines 410 to 431 at the base commit); no `Assert` line changes. |
| A4 | `python3 -m unittest discover -s tests/Parchwell.Verifier.Tests/Mutation -p 'test_c5_*.py'` and `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --base $(git merge-base origin/main HEAD) --head HEAD --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` | Unit tests pass; `check` status is not `rejected`. |
| A5 | R6 and R7 | Four walls, `nproc` and date in the basis and the PR description; 50 of 50 load-check runs passed, or the gap recorded under R7. |
| A6 | Cold review under docs/agents/pull-requests.md rule 8, then `./scripts/verify-dotnet.sh --tier sandbox` once on the cleared source (gate step 3; a partial run excluding `Tier=CGroupV2`) | Clean review round recorded; exit 0. |
| A7 | Hosted `.NET verification` on the final head (gate step 4) and Codex review | Pass; recorded in the PR description. |

The PR description also records the section 3 evidence (run, artifact, log line, exception and line), as docs/agents/pull-requests.md rule 8 asks for facts that affect a decision, so the issue's first acceptance point is met in the pull request.

## 13. Plan-check questions

(a) Steps whose effort scales with a number unknown at planning time: none uncapped. R6 is fixed at two builds and four runs, with caps of 900 s per build and 600 s per run and at most 2 excluded tests; exhaustion: `push -wip and hand off to the next session`. R7 is capped at 50 runs and 1200 s; exhaustion: `record the gap and continue`. `renew` runs once per commit that changes the test file.

(b) Where the plan is stricter than its parent: there is no parent plan. Against the issue body, the plan pins the mechanism (the manifest write observing the real token), forbids test-body and assertion changes, adds a bounded load check (R7), and pins the renewal basis and measurement. The renewal follows from the qualification gate, which the issue does not mention.

(c) Tests or checks that depend on code, data or behaviour neither on `main` nor in the pull request: the .NET 10 runtime's timer-based cancellation and wait-handle signalling, checked against S1 and S2 and exercised by the unchanged tests; the recorded campaign evidence of section 3, read from the run's artifacts by the planning session. No deployment assumption about a container, image, chart or cluster runtime: the change runs only in test processes. R6 and R7 depend on the local machine; R6 builds inside a checkout of each commit.

## 14. Deployment assumptions

None. The change affects only test processes on CI runners and local workspaces.

## 15. Open questions for Hari

None.

r1's Q1, the timing risk of renewing the qualification for this change without a hosted timing diagnostic before merge, is answered by [decision 7244024246](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/624#issuecomment-7244024246) point 1, which accepts that risk by name. docs/operations/verifier-mutation.md "Runtime qualification diagnostics" admits an authorized acceptance of that risk as the renewal basis, and section 5's basis text cites it.

## 16. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope: for example when a test method body or an assertion would have to change, when the fix would need a change under `src/`, when `renew` refuses the change or `check` rejects it, when a file outside section 2 would have to change, when R6 cannot be completed within its caps, or when any R7 run fails, because that would mean the cause in section 3 is incomplete.
