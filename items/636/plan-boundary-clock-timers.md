# Boundary clock timers: contract-grade plan

Revision: r1. Base commit: `94c40bdaf7e255c500f2297f03b35fed03bc0030` on `main`. At r1, `main` is at `fa38b1caa7d9cd64ff6fdbb9d7f38d39e9ecd465`. Of the files that differ from the base commit, the plan cites only `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`, which still has 0 matches for `B10AbruptVerifyCoverageTests`; no changed test file adds a `TimeProvider` line.

One pull request makes the two deadline-boundary theories of `B10AbruptVerifyCoverageTests` decide their 100 ms and 101 ms cases only by the elapsed-time comparison. The test clock `BoundaryClock` today controls elapsed time but not timers, so the 100 ms cancellation timer that the same budget arms runs in real time and can cancel the operation on a slow machine. The fix makes `BoundaryClock` create timers that never fire, adds tests that inject a real-time delay longer than the budget, and changes no production code and no assertion. No question is open.

## 1. Goal and authority

Goal: each of the six cases of the two boundary theories passes or fails only because of the `>=` comparison of `BoundaryClock` elapsed time against the 100 ms budget, whatever real time the run takes, and a test shows this.

Authority, in creation order:

1. The body of issue #636 (Evidence, Acceptance, Out of scope), labelled `ready-for-agent` by `haripraghash` at 2026-11-29T06:56:00Z.

The issue has no comments at this revision. `python3 scripts/decision-log.py --issue 636` on 2026-11-29: "No decision or approval comments.", exit 0. There is no item plan and no parent plan: this is a test fix issue, and the issue body is the specification. No implementing-tool comment exists, so under docs/agents/factory.md "Item lifecycle" step 2 the implementing tool is Claude Code.

Context, not authority: issue #435 and its pull request #635, from whose check the issue came (the issue body says so).

## 2. Scope

The pull request is named "Boundary clock timers". Its branch is `claude/636-boundary-clock-timers`.

Files allowed to change:

| File | Protected | Change |
|---|---|---|
| `tests/Parchwell.Verifier.Tests/Component/B10AbruptVerifyCoverageTests.cs` | yes (`Parchwell.Verifier*/` in `.github/CODEOWNERS` line 16) | R1 to R4: the nested `BoundaryClock` class, three new tests, and one private helper for the real-time delay |

Paths that must not change: everything under `src/`; every other file under `tests/`, including `tests/Parchwell.Verifier.Tests/Component/B10AbruptVerifyHarness.cs`, `tests/Parchwell.Verifier.Tests/Support/ProbeGateEvidenceBuilder.cs` and everything under `tests/Parchwell.Verifier.Tests/Mutation/`; in the allowed file, the bodies, attributes and `InlineData` rows of the two existing theories `Given_ArtifactReadElapsedBelowAtOrAboveBudget_When_HostReadsBackOutput_Then_DeadlineBoundaryFailsPublication` (base lines 333 to 343) and `Given_KafkaCleanupElapsedBelowAtOrAboveBudget_When_HostFinishesWindow_Then_DeadlineBoundaryPreventsOutput` (base lines 345 to 354), and every other existing test method; `scripts/**`, including `scripts/dotnet-test-shards.tsv`; `.github/**`; `docs/**`; `results/**`; every `scenarios/*/expected.yaml`; AGENTS.md and CLAUDE.md.

Out of scope, as the issue sets: the collection's parallelization (#435) and the mutation workflows. Other test classes are out of scope unless they share the same clock pattern; section 3, last point, and section 11 say how this plan treats them.

Because the file is protected, the merge is Hari's (AGENTS.md GOVERNANCE "Merge rule").

## 3. Cause, from evidence

From the source at the base commit:

- `BoundaryClock` (`B10AbruptVerifyCoverageTests.cs` lines 706 to 712) overrides `TimestampFrequency` and `GetTimestamp`, and moves only on `Advance`. It does not override `CreateTimer`.
- The harness passes the clock to the host: `Program.RunAsync(..., Clock)` (`B10AbruptVerifyHarness.cs` line 209), which registers it as the host's `TimeProvider` (`src/Parchwell.Verifier/Program.cs` line 104), and to `VerifierKafkaSession` (harness line 207).
- Artifact read. `B10AbruptVerifyHandler.Timed` (`src/Parchwell.Verifier/VerifyRun/Abrupt/B10AbruptVerifyHandler.cs` lines 366 to 375) takes `origin`, arms `new CancellationTokenSource(budget, clock)` (line 369), awaits the action with the linked token, calls `linked.Token.ThrowIfCancellationRequested()` (line 372), then throws `TimeoutException` when `clock.GetElapsedTime(origin) >= budget` (line 373). The test's `BeforeRead` hook advances the clock inside the output readback.
- Kafka cleanup. The handler's `finally` block (lines 233 to 240) takes `cleanupOrigin`, arms `new CancellationTokenSource(options.CleanupTimeout!.Value, clock)` (line 237), calls `session.Cleanup(cleanupDeadline.Token)` and then `CheckCleanup` (lines 376 to 379), which compares elapsed time with `>=`. `VerifierKafkaSession.Cleanup` (`src/Parchwell.Verifier/Common/Kafka/VerifierKafkaSession.cs` lines 119 to 133) disposes the admin client and the consumer, then calls `cancellationToken.ThrowIfCancellationRequested()` (line 132). The test's `AfterCleanup` hook advances the clock when the consumer is disposed (harness line 203).
- .NET behaviour (section 9, S1 to S3). `CancellationTokenSource(TimeSpan, TimeProvider)` with a provider other than `TimeProvider.System` calls `timeProvider.CreateTimer(...)`, and the base `TimeProvider.CreateTimer` returns a `SystemTimeProviderTimer`, a wrapper of the system timer queue. So with `BoundaryClock` both 100 ms deadlines run in real time. Confirmed from the source S2 and S3 at the commit the net-10.0 API page links; that this commit is the runtime that SDK 10.0.402 (`global.json`) uses is inferred, not verified. R5 records a run.
- Effect. If 100 ms or more of real time passes between line 369 and line 372, or between line 237 and line 132, the token is cancelled, the operation fails and the run exits 1. At 100 and 101 that is also the expected exit, so the case can pass without the comparison deciding it; at 99 it is a failure. This is the issue's inference; the cleanup path is the more exposed, because it disposes a real librdkafka consumer inside the 100 ms window. Inferred, not measured: how often it happens.
- `Program.cs` line 446, which the issue reports as arming the cleanup budget the same way, arms `monitoringCleanup` for the native-monitoring drain after the host stops. A cancelled `monitoringCleanup` token only marks monitoring incomplete (line 535), after the exit code is already chosen (line 525), and neither theory asserts monitoring output. With R1 that timer never fires in these tests either.
- Other clocks. Among the B10 component classes, only `B10AbruptVerifyCoverageTests` injects a non-system clock into a run with a sub-second budget: the other harness users pass `run.Clock` with the harness default `TimeProvider.System` (`B10AbruptVerifyBoundedReadTests.cs` line 150, `B10AbruptVerifyTimeoutPrecedenceTests.cs` line 160) or `TimeProvider.System` directly. A script over `tests/**/*.cs` lists 15 files whose `TimeProvider` subclass overrides `GetTimestamp` and not `CreateTimer`. One of them, `ProbeGateEvidenceBuilder.GateClock` (lines 193 to 200), has the same pattern with the probe-gate handler (`src/Parchwell.Verifier/ProbeGate/ProbeGateHandler.cs` lines 26 to 31), at budgets of 1 s and 5 s (`ProbeGateHostTests.cs` lines 348 to 391). It is shared by many test files; section 11 defers it.

## 4. Design

`BoundaryClock` overrides `CreateTimer` and returns a timer whose callback never runs: not at creation, not on `Advance`, and not on `Change`. Every timer armed with `BoundaryClock`, including the two 100 ms deadlines, therefore never cancels anything, and the only deadline left in the two theories is the `>=` comparison on `BoundaryClock` elapsed time.

Timers do not fire on `Advance` because a timer firing at 100 would cancel the token and fail the case through `ThrowIfCancellationRequested` before the comparison runs, which is what the issue asks to remove.

Effect on the rest of the run, read at the base commit: with this clock every provider-armed deadline in the run is removed, including the 10 s and 20 s defaults of the harness (lines 136 to 138), the token-install timer (`VerifierKafkaSession.cs` line 42), the safety timer (handler line 176) and the process watchdog (`src/Parchwell.Verifier/VerifierWorker.cs` lines 213 to 223). None of them is reached in the passing path of these tests, which already run with a frozen `GetTimestamp`. A run that would hang is still ended by the harness's `WaitAsync(TimeSpan.FromSeconds(60), ...)` on the system clock (harness line 209), which throws and fails the test; so a hang is a failure, never a pass. The monitoring drain ends by closing its queue, not by its token (`src/Parchwell.Kafka/Statistics/KafkaNativeMonitoringCapture.cs` lines 253 to 260).

Rejected alternatives:

- Timers that fire on `Advance` when due. They make the 100 ms and 101 ms cases fail by cancellation, not by the comparison.
- Larger budgets. They narrow the race but keep it, and they move the boundary the theories test.
- A production change, for example arming the deadline on the system clock. The issue bars production changes without Hari, and none is needed.

## 5. External contracts

This pull request changes no wire format, failure name, stage name, configuration key, CLI flag, Kafka client setting, verifier predicate or published wording. It changes no existing test input or expected value.

Mutation inputs: none change. The mutation-only build removes `Component/**/*.cs` (`tests/Parchwell.Verifier.Tests/Parchwell.Verifier.Tests.csproj` line 21) and `c5_runtime.py` excludes `Component/` outside `Component/MutationExcluded/` (`tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py` lines 367 and 372). `c5-runtime-qualification.json` does not list `B10AbruptVerifyCoverageTests.cs` (a search of the file at the base commit finds 0 matches), so no renewal is needed; A4 checks it.

Shards: the class stays in the `b10-verify-b` shard (`scripts/dotnet-test-shards.tsv` line 14); the shard file does not change.

## 6. Requirements

R1. WHEN code calls `CreateTimer(callback, state, dueTime, period)` on a `BoundaryClock`, with any `dueTime` and `period` THEN it returns a non-null `ITimer` whose `callback` is never invoked: not during the call, not after any real time, not when `Advance` is called with any value, and not after `Change` with any arguments. `Change` returns `true` before disposal; `Dispose` and `DisposeAsync` complete without throwing. `GetTimestamp`, `TimestampFrequency` and `Advance` behave exactly as at the base commit. A null `callback` throws `ArgumentNullException`, as the base method does (S2).

R2. WHEN the artifact-read theory runs a case with `BlobIoTimeout` 100 ms, `BoundaryClock` advanced by `elapsed` in `BeforeRead` for `B10AbruptVerifyHarness.Output`, and then a real-time delay of at least 200 ms (measured with `System.Diagnostics.Stopwatch`) before the hook returns, with the clock not advanced for the delay THEN the outcome is exactly that of the existing theory: exit 0 at 99, exit 1 at 100 and 101; `Creates` 1 and `OutputReadbacks` 1 in every case.

R3. WHEN the Kafka-cleanup theory runs a case with `CleanupTimeout` 100 ms, `BoundaryClock` advanced by `elapsed` in `AfterCleanup`, and then a real-time delay of at least 200 ms (measured as in R2) before the hook returns, with the clock not advanced for the delay THEN the outcome is exactly that of the existing theory: exit 0 and `Creates` 1 at 99; exit 1 and `Creates` 0 at 100 and 101.

R4. WHEN a `CancellationTokenSource` is created with a 100 ms delay and a new `BoundaryClock`, and a timer is created on the same clock with a 100 ms `dueTime`, `Timeout.InfiniteTimeSpan` period and a callback that records that it ran, and then the clock is advanced by 101 ms and at least 200 ms of real time passes (measured as in R2) THEN `IsCancellationRequested` is `false` and the callback has not run.

R5. WHEN the implementer has written the tests of R2 to R4 and before it changes `BoundaryClock` THEN it runs those tests once against the unchanged `BoundaryClock` and records each case's outcome in the PR implementation notes, as the controlled pre-fix comparison of docs/agents/pull-requests.md rule 8, with the command, the commit and the date. These outcomes are evidence, not a gate. Expected from section 3, not asserted: R4 fails, and the 99 cases of R2 and R3 fail. If R4 passes there, the implementer runs it once more; if it passes again, the cause of section 3 is not confirmed and the implementer stops under section 16. Cap: 2 runs of R4 and 1 run of R2 and R3; exhaustion action: `record the gap and continue` for R2 and R3, the section 16 stop for R4.

R6. WHEN the pull request is opened THEN its description cites S1 to S3 for the real-time timer, states the inferred part named in section 3, and links or quotes the R5 outcomes, which meets the issue's first acceptance point.

R7. WHEN any of R1 to R6 cannot be met without changing a file outside section 2, an existing test method or an assertion, or without a production change THEN the implementer stops under section 16.

## 7. Test map

All tests are in `B10AbruptVerifyCoverageTests` (class traits unchanged: `Collection("B10 abrupt verifier")`, `Tier=Docker`). Test names below are the plan's; the implementer may rename new tests only to satisfy an analyzer, and records any rename.

| Req | Test | Inputs | Expected, literal |
|---|---|---|---|
| R1, existing boundary | `Given_ArtifactReadElapsedBelowAtOrAboveBudget_When_HostReadsBackOutput_Then_DeadlineBoundaryFailsPublication` (theory, unchanged text) | `elapsed` 99, 100, 101; `BlobIoTimeout` `00:00:00.100` | `RunAsync()` returns 0 at 99, 1 at 100 and 101; `Creates` 1; `OutputReadbacks` 1 |
| R1, existing boundary | `Given_KafkaCleanupElapsedBelowAtOrAboveBudget_When_HostFinishesWindow_Then_DeadlineBoundaryPreventsOutput` (theory, unchanged text) | `elapsed` 99, 100, 101; `CleanupTimeout` `00:00:00.100` | returns 0 and `Creates` 1 at 99; returns 1 and `Creates` 0 at 100 and 101 |
| R2 | new theory `Given_ArtifactReadRealDelayBeyondBudget_When_ClockAtBelowOrAboveBudget_Then_OnlyClockDecides` | as the first row, plus a real-time delay of at least 200 ms in the same `BeforeRead` call, after `Advance` | exactly as the first row |
| R3 | new theory `Given_KafkaCleanupRealDelayBeyondBudget_When_ClockAtBelowOrAboveBudget_Then_OnlyClockDecides` | as the second row, plus a real-time delay of at least 200 ms in the same `AfterCleanup` call, after `Advance` | exactly as the second row |
| R1, R4 | new fact `Given_BoundaryClockTimers_When_RealTimeAndClockPassDueTime_Then_NoTimerFires` | `new CancellationTokenSource(TimeSpan.FromMilliseconds(100), clock)`; `clock.CreateTimer(callback, null, TimeSpan.FromMilliseconds(100), Timeout.InfiniteTimeSpan)`; `clock.Advance(101)`; at least 200 ms real time | `IsCancellationRequested` false; callback ran 0 times |
| R1 | every other test of the class | unchanged | unchanged; all pass |

Boundaries: the comparison boundary stays covered below (99), at (100) and above (101) the 100 ms budget for both deadlines, with and without a real-time delay of twice the budget. The 200 ms delay is a policy value, chosen as twice the budget so a real-time timer would be due during it; it is not a measurement. Empty input and precedence interactions: no verifier predicate changes, so no new predicate case is needed (docs/agents/pull-requests.md "Rules", verifier coverage); the evidence of the new theories is the same valid `NewRun(new())` evidence as the existing theories, so no other invalid field can mask the case.

Standing fixture rule (modelled on [#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567) point 2): when an existing test's fixture is rejected by a check this plan adds or changes, the implementer does exactly one of: (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce. The rule never permits removing a case, loosening an assertion or changing a check. The PR implementation notes list each change with the check that forces it, and the cold review and Codex review check each listed change. This plan adds no product check; its only fixture change is R1 in `BoundaryClock`.

## 8. Invariants and safety rules

- No assertion in the file is loosened, deleted or skipped, and no existing `InlineData` row is removed (the issue's fourth acceptance point; AGENTS.md "Code Review Rules").
- No file under `src/` changes, so no production behaviour changes. If a production change looks necessary, the implementer stops under section 16, and the question goes to Hari as the issue requires.
- `BoundaryClock` stays private to the class; no other test class's clock changes.
- No workflow dispatch, Azure access or infrastructure step. Hard safety rules 1 to 3, 5, 6 and 8 are not engaged.
- No number is stated in the PR that was not measured, except estimates labelled as such (hard safety rule 11).

## 9. Sources

Documentation tool: the Microsoft Learn MCP server (`microsoft_docs_fetch`), read 2026-11-29, and the .NET source files that the Learn pages link, fetched from `raw.githubusercontent.com` with `curl` on 2026-11-29. No Kafka, librdkafka, Confluent.Kafka or Azure Event Hubs behaviour is relied on.

- S1. [CancellationTokenSource constructors](https://learn.microsoft.com/dotnet/api/system.threading.cancellationtokensource.-ctor?view=net-10.0), `CancellationTokenSource(TimeSpan, TimeProvider)`, Remarks: "The countdown for the delay starts during the call to the constructor. When the delay expires, the constructed CancellationTokenSource is canceled, if it has not been canceled already." The page states nothing about which timer is used.
- S2. [TimeProvider.CreateTimer](https://learn.microsoft.com/dotnet/api/system.timeprovider.createtimer?view=net-10.0), whose first source link is `src/runtime/src/libraries/Common/src/System/TimeProvider.cs` in `dotnet/dotnet` at `b0f34d51fccc69fd334253924abd8d6853fad7aa`, lines 160 to 168: `public virtual ITimer CreateTimer(...)` throws on a null callback and returns `new SystemTimeProviderTimer(dueTime, period, callback, state)`; lines 170 to 177 describe `SystemTimeProviderTimer` as a "Thin wrapper for a Timer", built on `TimerQueueTimer` in CoreLib.
- S3. `src/runtime/src/libraries/System.Private.CoreLib/src/System/Threading/CancellationTokenSource.cs` in `dotnet/dotnet` at the same commit (the source link of S1's `CancellationTokenSource(TimeSpan, TimeProvider)` section), lines 159 to 169 and 204 to 227: `InitializeWithTimer` uses `TimerQueueTimer` when `timeProvider == TimeProvider.System`, and otherwise `timeProvider.CreateTimer(s_timerCallback, this, millisecondsDelay, Timeout.InfiniteTimeSpan)`.
- Repository, at the base commit: `tests/Parchwell.Verifier.Tests/Component/B10AbruptVerifyCoverageTests.cs` lines 10 to 12, 333 to 354 and 706 to 712; `tests/Parchwell.Verifier.Tests/Component/B10AbruptVerifyHarness.cs` lines 97 to 99, 136 to 138, 179 to 209 and 234 to 240; `src/Parchwell.Verifier/VerifyRun/Abrupt/B10AbruptVerifyHandler.cs` lines 166 to 177, 233 to 240 and 366 to 379; `src/Parchwell.Verifier/Common/Kafka/VerifierKafkaSession.cs` lines 39 to 42 and 119 to 133; `src/Parchwell.Verifier/Program.cs` lines 104, 446, 525 and 529 to 536; `src/Parchwell.Verifier/VerifierWorker.cs` lines 192 to 230; `src/Parchwell.Kafka/Statistics/KafkaNativeMonitoringCapture.cs` lines 253 to 280; `tests/Parchwell.Verifier.Tests/Parchwell.Verifier.Tests.csproj` line 21; `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py` lines 367 to 372; `scripts/dotnet-test-shards.tsv` lines 9 to 17; `tests/Parchwell.Verifier.Tests/Support/ProbeGateEvidenceBuilder.cs` lines 193 to 200; `tests/Parchwell.Verifier.Tests/ProbeGate/ProbeGateHostTests.cs` lines 348 to 391; `.github/CODEOWNERS` line 16; `global.json`.

## 10. Estimates

- Size. Estimate, 2026-11-29, basis: the shape of sections 4 and 6. One pull request, 1 file, about 40 added lines and no removed lines. Size is reported, not enforced.
- Test time. Estimate, 2026-11-29, basis: seven new cases, each a run like the existing theory cases plus at least 200 ms of real delay in six of them. The added shard time is not measured; hosted CI on the final head shows it.

## 11. Deferred work

- D1. `GateClock` and other clocks with the same pattern. Evidence: section 3, last point. `GateClock` (`ProbeGateEvidenceBuilder.cs` lines 193 to 200) has no `CreateTimer` override and is used with deadlines armed on it, at 1 s and 5 s budgets; it is the shared clock of the probe-gate fixture, used by more test files than the boundary theories, and making its timers inert would remove real-time deadlines that those other tests may rely on. The other 13 files the script lists are not classified. On the verdict path: no; a false pass there needs a real-time stall of at least 1 s inside an in-memory handler, and the issue's acceptance names only the B10 boundary cases. Why deferral is permitted: the issue makes other classes out of scope unless they share the pattern, and does not require them; this is an optional improvement. Responsible: the implementing session of this plan, which proposes a follow-up issue in a comment on issue #636 with this evidence; Hari decides whether to open it. Stage: after this pull request opens. Workload bound: one comment. Exhaustion action: `record the gap and continue`. Completion evidence: the comment's link in the completion report. Blocks: nothing.

## 12. Acceptance commands

| # | Command | Evidence it must produce |
|---|---|---|
| A1 | `./scripts/verify-dotnet.sh --project Parchwell.Verifier.Tests --shard b10-verify-b` while the change moves (docs/agents/pull-requests.md "Verification gates" step 1; a partial run; needs Docker) | Exit 0; every `B10AbruptVerifyCoverageTests` case passes, the new ones included. If Docker is unavailable in the workspace, record that the step did not run and rely on A6 and A7. |
| A2 | `git diff --name-only origin/main...HEAD` | Exactly the file of section 2. |
| A3 | `git diff origin/main...HEAD -- tests/Parchwell.Verifier.Tests/Component/B10AbruptVerifyCoverageTests.cs` | Only added lines and lines inside `BoundaryClock`; no line of the two existing theories and no existing `Assert` line changes. |
| A4 | `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --base $(git merge-base origin/main HEAD) --head HEAD --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` | Status not `rejected`. |
| A5 | R5 | Pre-fix outcomes recorded in the PR implementation notes. |
| A6 | Cold review under docs/agents/pull-requests.md rule 8, then `./scripts/verify-dotnet.sh --tier sandbox` once on the cleared source (gate step 3; a partial run excluding `Tier=CGroupV2`) | Clean review round recorded; exit 0. |
| A7 | Hosted `.NET verification` on the final head (gate step 4), including the `b10-verify-b` shard job, and Codex review | Pass; recorded in the PR description. |

## 13. Plan-check questions

(a) Steps whose effort scales with a number unknown at planning time: none uncapped. The new tests are a fixed seven cases. R5 is capped at 2 runs of R4 and 1 run of R2 and R3, with the exhaustion actions R5 states. D1 is one comment.

(b) Where the plan is stricter than its parent: there is no parent plan. Against the issue body, the plan pins that timers never fire, also on `Advance` (section 4, so the comparison alone decides); adds R4, a direct test of the clock, beside the theory variants the issue asks for; pins the delay at no less than 200 ms; and requires the pre-fix comparison R5 as run evidence for the issue's first acceptance point.

(c) Tests or checks that depend on code, data or behaviour neither on `main` nor in the pull request: the .NET 10 runtime's handling of `CancellationTokenSource(TimeSpan, TimeProvider)` and the base `TimeProvider.CreateTimer`, checked against the source S2 and S3; R5 records their behaviour by a run. The Kafka test container of `B10AbruptVerifyKafkaFixture`, already used by the existing theories on `main`. No deployment assumption about a container, image, chart or cluster runtime: the change runs only in test processes.

## 14. Deployment assumptions

None. The change affects only test processes on CI runners and local workspaces.

## 15. Open questions for Hari

None.

## 16. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope: for example when a change under `src/` would be needed, when an existing theory or assertion would have to change, when a file outside section 2 would have to change, when a new test cannot pass with R1 in place, or when R5 finds R4 passing twice against the unchanged clock, because that would mean the cause in section 3 is not confirmed.
