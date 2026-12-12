# Contract-grade plan: native-late-capture-race-fix (issue #885)

- Issue: [#885](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/885)
- PR short name: `native-late-capture-race-fix`
- Revision: 2
- Base commit (`main`): `a7b7741576eda5dc40ef992b3c50db3b6323481f`
- Plan branch: `antigravity/885-plan`
- Enforced checks: none

## 1. Goal and authority

Make `KafkaStatisticsNativeLateCaptureTests.Given_RealProducerCallbackAfterCaptureClosed_When_CompletionSeals_Then_CompletionStaysComplete` deterministic under CPU load in hosted `.NET verification` without weakening any assertion, timeout guard, or diagnostic contract.

Authority:

1. Issue `#885` body (`updated_at: 2026-12-12T10:34:00Z`, `haripraghash-bot`), which identifies the 5.312 s `TimeoutException` in merge-queue run `48946720285` and the earlier occurrence in `items/404/pr3b-receipt.md:209`, and prohibits loosening, deleting, or skipping the assertion.
2. Issue `#885` Decision comment `7650019741` (`2026-12-12T10:34:00Z`, `haripraghash-bot`), assigning Antigravity as the implementing tool.

Observed failure evidence:

- Run `48946720285`, job `150544233950` (`.NET tests (Parchwell.Kafka.Tests)`, completed `2026-12-12T07:29:55Z`, failed after `5s 312ms`): `System.TimeoutException : The operation has timed out.` at `tests/Parchwell.Kafka.Tests/Statistics/KafkaStatisticsNativeLateCaptureTests.cs:68` (`await sink.EnteredAsync(2, token);`).
- Earlier occurrence (`items/404/pr3b-receipt.md:209`): unchanged `KafkaStatisticsNativeLateCaptureTests.cs:68` timed out in its second-held-write wait, then passed alone.

Root causes diagnosed on `origin/main` (`a7b7741576eda5dc40ef992b3c50db3b6323481f`):

1. **Primary race (`KafkaStatisticsNativeLateCaptureTests.cs:50-55, 64-68`):** The test reads `endedAtHold = Volatile.Read(ref ended)` after `sink.EnteredAsync(1, token)` returns and waits for `Volatile.Read(ref ended) > endedAtHold`. Because `session.Capture(json)` (`KafkaStatisticsSession.cs:105`) enqueues asynchronously before returning and before `ended` is incremented, the worker can dequeue report `k`, reach hold 1, and complete `EnteredAsync(1)` while callback `k` is still between `session.Capture(json)` and `Interlocked.Increment(ref ended)`. When callback `k` increments `ended`, `ended > endedAtHold` becomes true without any subsequent callback being queued. Calling `sink.Release(1)` then satisfies coverage (`KafkaStatisticsSession.cs:478-493`) and closes capture (`KafkaStatisticsSession.cs:273`) with an empty queue, so `sink.EnteredAsync(2, token)` times out after 5 seconds. Additionally, a rejected callback (`TryCapture` returning `false`) still increments `ended`.
2. **Secondary hold-2 predicate race (`LateCaptureTestSupport.cs:115-124`, `KafkaStatisticsNativeLateCaptureTests.cs:24-25, 88-90`):** `HoldingStatisticsSink` applies `_qualifies` to both hold 1 and hold 2. Under Decision `6755339632` (`KafkaStatisticsNativeLateCaptureTests.cs:88-90`), librdkafka can emit a report that produces `duplicate_property` or `invalid_or_missing_field` with `report.Snapshot == null`. If the second queued report fails parsing, `_qualifies(report)` returns `false`, skipping hold 2 so `EnteredAsync(2)` times out instead of letting completion finish and reach the accepted-diagnostic assertion (`KafkaStatisticsNativeLateCaptureTests.cs:90-97`).
3. **Boundary-threshold race (`KafkaStatisticsNativeLateCaptureTests.cs:62-64`):** `threshold` is read from `Stopwatch.GetTimestamp()` after `session.CompleteAsync(token)` starts. If the test thread is preempted between line 62 and line 63, `threshold` remains `long.MaxValue` or exceeds `_completionBoundaryMicroseconds`, so a report with `_completionBoundaryMicroseconds < ts <= threshold` bypasses hold 1, completes coverage, and closes capture before `EnteredAsync(1)` fires. Hold 1's predicate also omits `!snapshot.Brokers.IsEmpty` required by `KafkaStatisticsSession.cs:484`.
4. **Timeout diagnostic gap (`LateCaptureTestSupport.cs:101-102, 129`):** `Task.WaitAsync` throws generic `"The operation has timed out."` without naming which held-write wait expired.

## 2. Scope

Allowed files to change (unprotected test files only):

- `tests/Parchwell.Kafka.Tests/Statistics/LateCaptureTestSupport.cs`
- `tests/Parchwell.Kafka.Tests/Statistics/KafkaStatisticsNativeLateCaptureTests.cs`
- `tests/Parchwell.Kafka.Tests/Statistics/KafkaStatisticsLateCaptureTests.cs`

Paths that must not change:

- `src/**` (no production code changes)
- All `.github/CODEOWNERS` protected paths (`docs/**`, `scripts/**`, `.github/**`, `*.csproj`, `Directory.*.props`, `*.sln*`, `results/**`, `expected.yaml`, `Parchwell.Verifier*/**`)
- `scenarios/**`
- All other files under `tests/**`

Size estimate (estimate, basis: files read on `a7b7741576eda5dc40ef992b3c50db3b6323481f`, date 2026-12-12): 3 files, approximately 160 to 230 changed lines.

## 3. External contracts

No public API, wire/JSON format, diagnostic code, Kafka client setting, CLI flag, or published document wording changes.

Preserved test contracts in `tests/Parchwell.Kafka.Tests/Statistics/`:

- `KafkaStatisticsNativeLateCaptureTests.Given_RealProducerCallbackAfterCaptureClosed_When_CompletionSeals_Then_CompletionStaysComplete` retains its class name, method name, `[Trait("Category", "Native")]`, `BootstrapServers = "127.0.0.1:1"`, `ClientId = "client"`, `StatisticsIntervalMs = 100`, `PARCHWELL_T2_OUTCOME_FILE` output lines, and all completion/diagnostic assertions (`KafkaStatisticsNativeLateCaptureTests.cs:81-98`).
- `LateCaptureTestSupport.Watchdog` remains `TimeSpan.FromSeconds(5)`.
- All three existing tests in `KafkaStatisticsLateCaptureTests` retain their names, inputs, and assertions.

Pinned internal test-support contracts in `tests/Parchwell.Kafka.Tests/Statistics/LateCaptureTestSupport.cs`:

- `HoldingStatisticsSink(Func<KafkaStatisticsReport, bool> qualifies, TimeSpan? watchdog = null)`:
  - When `watchdog` is `null`, uses `LateCaptureTestSupport.Watchdog` (`5` seconds).
  - When `watchdog` is provided and `<= TimeSpan.Zero`, throws `ArgumentOutOfRangeException`.
- `HoldingStatisticsSink.PauseEvaluation()` and `HoldingStatisticsSink.ResumeEvaluation()`:
  - `PauseEvaluation()` causes subsequent `WriteAsync` calls to wait before evaluating `_qualifies` or incrementing the seen-write counter until `ResumeEvaluation()` is called.
  - Calling `ResumeEvaluation()` when already resumed or never paused is a safe no-op.
- `HoldingStatisticsSink.SeenCountAtHold(int writeNumber)`:
  - `writeNumber` must be `1` or `2`; otherwise throws `ArgumentOutOfRangeException`.
  - Returns the 1-based `_seenWrites` count recorded when held write `writeNumber` entered its hold.
  - Throws `InvalidOperationException` if held write `writeNumber` has not entered its hold yet.
- `HoldingStatisticsSink` timeout messages (formatted with `watchdog.TotalSeconds.ToString("0.###", CultureInfo.InvariantCulture)`):
  - `EnteredAsync(int writeNumber, CancellationToken cancellationToken)`: `writeNumber` outside `{1, 2}` throws `ArgumentOutOfRangeException`; on timeout throws `TimeoutException($"Did not observe within {seconds} seconds: held write {writeNumber} entry.")`.
  - `WriteAsync` release wait timeout: throws `TimeoutException($"Did not observe within {seconds} seconds: held write {index + 1} release.")`.
  - `WriteAsync` evaluation-resume wait timeout: throws `TimeoutException($"Did not observe within {seconds} seconds: sink evaluation resume.")`.
- `SessionProbe.GetCompletionBoundaryMicroseconds(KafkaStatisticsSession session)`:
  - Reflects private field `_completionBoundaryMicroseconds` (`KafkaStatisticsSession.cs:54`) without acquiring `_gate`.
  - Throws `InvalidOperationException` if the field is missing or its value is `null`.

## 4. Numbered requirements

- **R1 (Boundary synchronization before hold 1):**
  WHEN `KafkaStatisticsNativeLateCaptureTests` finishes waiting for `"one written report"`, THEN it calls `sink.PauseEvaluation()`, invokes `Task<KafkaStatisticsCompletion> completionTask = session.CompleteAsync(token)`, sets `Volatile.Write(ref threshold, SessionProbe.GetCompletionBoundaryMicroseconds(session))`, and calls `sink.ResumeEvaluation()`. Hold 1's predicate evaluates `report.Snapshot is { } snapshot && !snapshot.Brokers.IsEmpty && snapshot.TimestampMicroseconds > Volatile.Read(ref threshold)`. In `finally`, `sink.ResumeEvaluation()` is called before `sink.ReleaseAll()` so an exception between pause and resume cannot leave `WriteAsync` blocked.
- **R2 (FIFO queued-callback synchronization before releasing hold 1):**
  WHEN the librdkafka statistics handler runs in `KafkaStatisticsNativeLateCaptureTests`, THEN it increments `started`, calls `session.TryCapture(json)` (`KafkaStatisticsSession.cs:110`), increments `queued` only when `TryCapture(json)` returns `true`, and increments `ended`. After `await sink.EnteredAsync(1, token)`, the test reads `int seenAtFirstHold = sink.SeenCountAtHold(1)` and awaits `LateCaptureTestSupport.WaitUntilAsync(() => Volatile.Read(ref queued) > seenAtFirstHold, "a callback queued after the first held write", token)` before calling `sink.Release(1)`.
- **R3 (Unconditional hold 2 after hold 1):**
  WHEN `HoldingStatisticsSink.WriteAsync` runs after any active pause is resumed:
  - IF `_held == 0`, THEN it evaluates `_qualifies(report)` and enters hold 1 (`index = 0`, `_held = 1`, records `_seenCountAtHold[0] = seen`) only when `_qualifies(report)` is `true`.
  - IF `_held == 1`, THEN it enters hold 2 (`index = 1`, `_held = 2`, records `_seenCountAtHold[1] = seen`) unconditionally for the next report, including when `report.Snapshot` is `null` or `_qualifies(report)` would return `false`.
  - IF `_held >= 2`, THEN it writes without holding.
  - WHEN `_qualifies` returns `false` (such as `_ => false`), `_held` remains `0` and neither hold is entered.
- **R4 (Descriptive timeout messages with preserved 5 s default watchdog):**
  WHEN `HoldingStatisticsSink` times out waiting for held-write entry, held-write release, or evaluation resume, THEN it throws `TimeoutException` with the pinned message from section 3 naming the exact wait (`held write {writeNumber} entry`, `held write {index + 1} release`, or `sink evaluation resume`). `LateCaptureTestSupport.Watchdog` remains `TimeSpan.FromSeconds(5)`.
- **R5 (Fail-closed probe and accessor validation):**
  WHEN `SessionProbe.GetCompletionBoundaryMicroseconds` is called before `CompleteAsync` sets `_completionBoundaryMicroseconds` (value is `null`) or if `_completionBoundaryMicroseconds` does not exist, THEN it throws `InvalidOperationException`. WHEN `HoldingStatisticsSink.SeenCountAtHold(writeNumber)` or `EnteredAsync(writeNumber, ...)` is called with `writeNumber < 1 || writeNumber > 2`, THEN it throws `ArgumentOutOfRangeException`; when `SeenCountAtHold(writeNumber)` is called before hold `writeNumber` has been entered, THEN it throws `InvalidOperationException`. WHEN `HoldingStatisticsSink` is constructed with `watchdog <= TimeSpan.Zero`, THEN it throws `ArgumentOutOfRangeException`.
- **R6 (Preserved assertions and existing tests):**
  WHEN all changes are applied, THEN `KafkaStatisticsNativeLateCaptureTests` retains all completion and diagnostic assertions unchanged (`KafkaStatisticsNativeLateCaptureTests.cs:81-98`) and all three existing tests in `KafkaStatisticsLateCaptureTests` retain all assertions unchanged.

## 5. Invariants and safety rules

- **FIFO worker invariant:** `KafkaStatisticsSession` uses a single-reader bounded channel (`SingleReader = true`, `KafkaStatisticsSession.cs:87-93`) and awaits `_sink.WriteAsync` sequentially (`KafkaStatisticsSession.cs:344-350, 477`). Therefore, when hold 1 is entered at `_seenWrites == seenAtFirstHold`, exactly `seenAtFirstHold - 1` reports have finished `WriteAsync` and the `seenAtFirstHold`-th report is suspended in hold 1. Observing `queued > seenAtFirstHold` guarantees at least one strictly later report has already been accepted into `_queue` before `sink.Release(1)` runs and before `CompleteAsync` closes capture.
- **Gate isolation invariant:** `SessionProbe.GetCompletionBoundaryMicroseconds` reads `_completionBoundaryMicroseconds` via reflection without taking `_gate`, so it cannot induce `capture_contention`. It is called only after `session.CompleteAsync(token)` has returned `completionTask`, by which point `CompleteCoreAsync` has already written `_completionBoundaryMicroseconds` inside `lock (_gate)` (`KafkaStatisticsSession.cs:209-228`, lines `219-221`) and before its first `await` (`KafkaStatisticsSession.cs:254`).
- **No deadlock under `PauseEvaluation()`:** `CompleteCoreAsync` sets `_completionBoundaryMicroseconds` synchronously under `_gate` (`KafkaStatisticsSession.cs:209-228`) without waiting for the worker or `_sink`, so pausing `_sink` before `CompleteAsync` never blocks `CompleteAsync` from returning `completionTask`.
- **No production or protected-path changes:** `src/Parchwell.Kafka/**` and all `CODEOWNERS` paths stay untouched.

## 6. Test map

Plan rule 2 (existing tests) is not triggered because no validator or production check is tightened; all existing tests stay unmodified in their assertions.

| Requirement | Test method (file) | Inputs and boundaries | Literal expected values |
|---|---|---|---|
| R1, R2, R3, R4, R6 | `Given_RealProducerCallbackAfterCaptureClosed_When_CompletionSeals_Then_CompletionStaysComplete` (`KafkaStatisticsNativeLateCaptureTests.cs`) | Real `ProducerBuilder` on Linux, `BootstrapServers = "127.0.0.1:1"`, `StatisticsIntervalMs = 100`, 20 consecutive runs under 4-core CPU load with `PARCHWELL_T2_OUTCOME_FILE` set | 20 of 20 runs `failed: 0`; each run either `IsComplete == true` with empty diagnostics (`T2 outcome: complete`) or `IsComplete == false` with non-empty diagnostics subset of `["duplicate_property", "invalid_or_missing_field"]` |
| R2, R3, R5 | `Given_FirstWriteHeld_When_SecondReportFailsPredicate_Then_SecondWriteStillHoldsAndTracksSeenCount` (`KafkaStatisticsLateCaptureTests.cs`, `[Trait("Category", "Unit")]`) | `HoldingStatisticsSink` qualifying only timestamp `10_000_002`; reports with timestamps `10_000_001` (rejected), `10_000_002` (held 1), `10_000_003` (rejected by predicate but held 2), `10_000_004` (not held); boundary checks on `SeenCountAtHold` with `0`, `3`, and `2` before hold 2 | `SeenCountAtHold(0)` and `SeenCountAtHold(3)` throw `ArgumentOutOfRangeException`; `SeenCountAtHold(2)` before hold 2 throws `InvalidOperationException`; `SeenCountAtHold(1) == 2`; `SeenCountAtHold(2) == 3`; written timestamps `[10_000_001, 10_000_004, 10_000_002, 10_000_003]` |
| R1, R5 | `Given_SinkEvaluationPaused_When_CompleteAsyncSetsBoundary_Then_ProbeReadsExactBoundaryAndWriteEvaluatesAfterResume` (`KafkaStatisticsLateCaptureTests.cs`, `[Trait("Category", "Unit")]`) | `PausingClock` advanced by `1` s (`10_000_000` us), `HoldingStatisticsSink` with default `5` s watchdog (`watchdog: null`) paused via `PauseEvaluation()`, `CompleteAsync` started, then resumed after reading `SessionProbe.GetCompletionBoundaryMicroseconds(session)` | `GetCompletionBoundaryMicroseconds` before `CompleteAsync` throws `InvalidOperationException`; after `CompleteAsync` returns `10_000_000`; `WriteAsync` blocks until `ResumeEvaluation()`, then completes with `WrittenTimestamps == [10_000_001]` and `completion.IsComplete == true` |
| R4, R5 | `Given_HoldingSinkWatchdogExpires_When_EntryReleaseOrResumeTimesOut_Then_TimeoutMessageNamesWait` (`KafkaStatisticsLateCaptureTests.cs`, `[Trait("Category", "Unit")]`) | `HoldingStatisticsSink(_ => true, TimeSpan.FromMilliseconds(50))` tested on entry 1 timeout, entry 2 timeout (after hold 1), release 1 timeout, resume timeout, plus constructor with `TimeSpan.Zero` and `TimeSpan.FromMilliseconds(-1)` | Constructor with `0` or `-1` ms throws `ArgumentOutOfRangeException`; timeouts throw `TimeoutException` with exact messages: `"Did not observe within 0.05 seconds: held write 1 entry."`, `"Did not observe within 0.05 seconds: held write 2 entry."`, `"Did not observe within 0.05 seconds: held write 1 release."`, `"Did not observe within 0.05 seconds: sink evaluation resume."` |
| R6 | Existing 3 tests in `KafkaStatisticsLateCaptureTests.cs` (`capture-only`, `inventory`, `LossIsReported`, `LateCaptureAndLossAreReported`) | Unchanged inputs and boundaries (`PausingClock`, `HoldingStatisticsSink`, `SessionProbe`) | Unchanged literal assertions; 0 failures, 0 skips |

## 7. Deployment assumptions

- **Linux monotonic clock sharing:** `KafkaStatisticsNativeLateCaptureTests` requires Linux where `TimeProvider.System` and librdkafka share `CLOCK_MONOTONIC` (`docs/operations/statistics-bridge.md` lines 83 and 115-119). Hosted CI runs on `ubuntu-24.04` (`.github/workflows/dotnet-verification.yml:39`).
- **Local Linux execution on macOS host:** Because the local machine is macOS (`Darwin` arm64) and `Assert.True(OperatingSystem.IsLinux(), ...)` (`KafkaStatisticsNativeLateCaptureTests.cs:21`) fails on non-Linux hosts, local execution of the 20-run Linux native load acceptance runs inside a Linux Docker container using the `.NET 10.0.402` SDK matching `global.json`. Live facts read on `2026-12-12`: `dotnet --version` is `10.0.402`; `docker info --format '{{.ServerVersion}}'` is `28.1.1`.
- No Azure deployment assumptions exist.

## 8. Acceptance commands and required evidence

1. Unit tests (`KafkaStatisticsLateCaptureTests`, excluding native Linux test on macOS):
   - Command: `dotnet test --project tests/Parchwell.Kafka.Tests/Parchwell.Kafka.Tests.csproj -c Release -- --filter-class Parchwell.Kafka.Tests.Statistics.KafkaStatisticsLateCaptureTests`
   - Evidence: 0 failures, 0 skips (all 3 existing + 3 new unit tests pass).
2. Unit tests under 4-core CPU load (25 runs):
   - Command: 25 consecutive invocations of `KafkaStatisticsLateCaptureTests` under 4 busy-loop background processes on the host cores (modeled on `items/404/capture-loss-race-fix-receipt.md:49-52`), outputs saved outside the repository and summarized by script.
   - Evidence: 25 of 25 runs `failed: 0`.
3. Native test under 4-core CPU load on Linux (20 runs):
   - Command: 20 consecutive invocations of `KafkaStatisticsNativeLateCaptureTests` inside a Linux container (`mcr.microsoft.com/dotnet/sdk:10.0.402` or matching pinned SDK) with 4 busy-loop background processes and `PARCHWELL_T2_OUTCOME_FILE` pointing to a file outside the repository (or mounted temp path), outcomes counted by script.
   - Evidence: 20 of 20 runs `failed: 0`, plus outcome count breakdown (`complete` vs accepted `duplicate_property` / `invalid_or_missing_field`).
4. Statistics namespace suite on Linux:
   - Command: `dotnet test --project tests/Parchwell.Kafka.Tests/Parchwell.Kafka.Tests.csproj -c Release -- --filter-namespace Parchwell.Kafka.Tests.Statistics` (run in Linux container so `Native` category executes too).
   - Evidence: 0 failures, 0 skips.
5. Architecture tests:
   - Command: `./scripts/verify-dotnet.sh --project Parchwell.ArchitectureTests`
   - Evidence: exit code 0, all architecture tests pass.
6. Documentation check (`docs/agents/pull-requests.md` rule 8):
   - Command: `npm run check:docs`
   - Evidence: 0 warnings in changed files (no docs changed).
7. Scope check:
   - Command: `git diff --name-only origin/main...HEAD`
   - Evidence: outputs only the 3 allowed test files in section 2.
8. Pre-merge hosted gate (`docs/agents/pull-requests.md` "Verification gates" step 3):
   - Hosted `.NET verification` check on the PR's final head succeeds (`Parchwell.Kafka.Tests` and `Parchwell.ArchitectureTests` pass).

## 9. Plan-check answers (questions a to d)

- **(a) Steps whose effort scales with a runtime-unknown count, and caps:**
  - Local load verification uses fixed sample sizes: `25` consecutive runs for `KafkaStatisticsLateCaptureTests` and `20` consecutive runs for `KafkaStatisticsNativeLateCaptureTests`. Exhaustion action: if any run fails or hangs, stop immediately, record the failure output and run index, and hand off rather than retrying beyond the fixed count (`0` failures allowed).
  - Cold-review and hosted Codex review rounds follow the fixed budgets in `docs/agents/pull-requests.md` rules 8 and 10 (at most 2 comprehensive + 2 focused cold-review rounds; at most 3 Codex fix rounds), with exhaustion action to save under rule 12 and hand off to Hari.
- **(b) Where the plan is stricter than the parent item and why:**
  - No parent plan exists (`#885` is a standalone issue). This plan is stricter than `#885`'s "To do" list in two respects: (1) it also resolves the hold-2 null-snapshot predicate race and the `threshold` boundary race alongside the primary `endedAtHold` race because all three share the same synchronization boundary and can fail with the same 5-second `EnteredAsync(2)` or `EnteredAsync(1)` timeout; (2) it adds unit tests in `KafkaStatisticsLateCaptureTests` pinning the new `HoldingStatisticsSink` and `SessionProbe` contracts rather than relying solely on the stochastic native test.
- **(c) Dependencies on code, data, or behaviour neither on `main` nor in the PR:**
  - Real `librdkafka` (`Confluent.Kafka` v2.16.0) statistics timer firing at `StatisticsIntervalMs = 100` against unreachable `BootstrapServers = "127.0.0.1:1"`, and Linux `CLOCK_MONOTONIC` shared with `TimeProvider.System`. Under Plan rule 1, both behaviours are verified by reading `docs/operations/statistics-bridge.md:83, 110-119` on `main` (which cites the pinned `librdkafka` v2.16.0 and `.NET 10.0.13` sources).
  - Local Linux container execution via Docker (`docker info` Server Version `28.1.1`) for the 20-run native load verification on the macOS host; hosted CI uses `ubuntu-24.04` (`.github/workflows/dotnet-verification.yml:39`).
- **(d) Routes the plan depends on (`origin/main` at `a7b7741576eda5dc40ef992b3c50db3b6323481f`):**
  1. `Docs skip gate` (`.github/workflows/dotnet-verification.yml:15-34`, `scripts/docs-skip-gate.py:136-166`): `is_allowlisted_doc` returns `false` for `tests/Parchwell.Kafka.Tests/Statistics/*.cs`, so `docs_only=false` and the `.NET tests` jobs run as required.
  2. `.NET tests (Parchwell.Kafka.Tests)` and `.NET tests (Parchwell.ArchitectureTests)` (`.github/workflows/dotnet-verification.yml:35-94`, `scripts/verify-dotnet.sh:75-108`, `scripts/dotnet-verification.proj:19-68`): `verify-dotnet.sh --project Parchwell.Kafka.Tests` runs all tests including `[Trait("Category", "Native")]` on `ubuntu-24.04`, and `ValidateXunitReport` accepts reports where `passed > 0`, `failed == 0`, `skipped == 0`, `not-run == 0`, and `errors == 0`.
  3. `Verify Kafka mapping coverage` (`.github/workflows/dotnet-verification.yml:89-94`, `scripts/verify-kafka-coverage.sh:15-26`): runs `dotnet-coverage` with `--filter-namespace Parchwell.Kafka.Tests.Configuration`, so changes under `Parchwell.Kafka.Tests.Statistics` do not alter or break configuration mapping coverage.
  4. `Parchwell.ArchitectureTests` (`tests/Parchwell.ArchitectureTests/CompiledArchitectureTests.cs:15-90`): inspects `ProjectRules.SourceNames` (`src/` assemblies), so test-only edits under `tests/Parchwell.Kafka.Tests/Statistics/` do not violate architecture rules.
  5. `.github/CODEOWNERS:5-19`: none of the 3 files in section 2 match any protected path; the PR is not blocked on a Hari-only path.
  6. `npm run check:docs` (`docs/agents/pull-requests.md` rule 8): runs before cold review; no docs files are modified.
  7. Remaining required-workflow gates in `.github/workflows/dotnet-verification.yml:130-439` (`Build-file gate`, `Mutation runtime qualification`, `Reject weakened mutation gate inputs`, `Check verifier tests against main`, `Check every test project passed`, `Check startup read budgets`, `Check Azure workflow triggers`, `Lifecycle verification`, `Worker image smoke`, and `Codex review gate`): all accept `.cs` changes under `tests/Parchwell.Kafka.Tests/Statistics/` when CI and Codex review pass.

## 10. Sources

- Issue `#885` body (`updated_at: 2026-12-12T10:34:00Z`) and Decision `7650019741` (`2026-12-12T10:34:00Z`).
- GitHub Actions run `48946720285`, job `150544233950` log (completed `2026-12-12T07:29:55Z`).
- `tests/Parchwell.Kafka.Tests/Statistics/KafkaStatisticsNativeLateCaptureTests.cs:1-111` (at `a7b7741576eda5dc40ef992b3c50db3b6323481f`).
- `tests/Parchwell.Kafka.Tests/Statistics/LateCaptureTestSupport.cs:1-208` (at `a7b7741576eda5dc40ef992b3c50db3b6323481f`).
- `tests/Parchwell.Kafka.Tests/Statistics/KafkaStatisticsLateCaptureTests.cs:1-128` (at `a7b7741576eda5dc40ef992b3c50db3b6323481f`).
- `src/Parchwell.Kafka/Statistics/KafkaStatisticsSession.cs:54, 87-168, 204-298, 340-370, 475-514, 763-830` (at `a7b7741576eda5dc40ef992b3c50db3b6323481f`).
- `docs/operations/statistics-bridge.md:83, 87, 110-119` (at `a7b7741576eda5dc40ef992b3c50db3b6323481f`).
- `items/404/pr3b-receipt.md:209` and `items/404/capture-loss-race-fix-receipt.md:1-90` (at `a7b7741576eda5dc40ef992b3c50db3b6323481f`).
- `.github/workflows/dotnet-verification.yml:15-439`, `scripts/docs-skip-gate.py:136-166`, `scripts/verify-dotnet.sh:75-108`, `scripts/verify-kafka-coverage.sh:15-26`, `scripts/dotnet-verification.proj:19-68`, `tests/Parchwell.ArchitectureTests/CompiledArchitectureTests.cs:15-90`, `.github/CODEOWNERS:5-19`, `global.json:1-9` (at `a7b7741576eda5dc40ef992b3c50db3b6323481f`).

## 11. Open questions for Hari

None.

## 12. Stop rule

The implementer stops and hands off under `AGENTS.md` GOVERNANCE "Handoffs" if implementation requires changing any contract, requirement, or path outside section 2, modifying any file under `src/**`, weakening any assertion, or if any of the 25 unit load runs or 20 Linux native load runs fails.
