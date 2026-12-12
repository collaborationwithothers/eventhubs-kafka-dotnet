# fenced-close-receipt contract-grade plan

Base commit: `e7cfa7ba3f466ae352645b396a01eaaf82642757`

## Goal and authority

Confirm and fix the close-path fenced-receipt defect on issue #886 so a C14 C1 subject that records a fatal consumer error before or during `Close()` writes `fenced-receipt.json` instead of `completion.json`, before any C14 `scenario.yml` dispatch on #846.

Authorities on #886 in creation order:

1. Issue #886 body (`updated_at` `2026-12-12T12:47:12Z`, `haripraghash-bot`, trusted): standalone follow-up to #846 (not a split child of #846) asking to confirm or rule out the close-path fenced-receipt defect reported in `#846` comment `7649254803` and fix it with tests before the C14 Azure run.
2. `ready-for-agent` label event `39121987002` (`2026-12-12T12:47:01Z`, `haripraghash`).
3. Comment `7651838997` (`2026-12-12T12:47:12Z`, `haripraghash`): `Tool: Antigravity`. Posted 11 seconds after `ready-for-agent`, so Open Question 2 asks Hari to confirm Antigravity as the implementing tool in his `## Approval` / `## Decision`.

Answers to issue #886's three questions (from `main` at `e7cfa7ba3f466ae352645b396a01eaaf82642757` and pinned external sources read on 2026-12-12):

1. **Does the path exist on `main`?** Yes. The worker file is `src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingWorker.cs` (there is no `Parchwell.Worker` directory on `main`).
   - `fenced` is only set inside the polling `while` loop at lines 89-93 (`if (plan.FencedEnding && fatal.Observed is not null) { fenced = true; break; }`).
   - In `finally`, the normal close branch (lines 154-170) runs `consumer.Close()` (lines 158-159) while `recordOpen` is still `true`, and line 169 clears `recordOpen = false` without `lock (gate)`. If `error_handler` invokes `RecordConsumerError("error_handler", error)` (line 64 and lines 272-278) with `error.IsFatal == true` while `Close()` is running, `Append` writes the fatal `consumer_error` row and records `fatal.Observe(error, time)`, yet `fenced` stays `false`. When `Close()` returns normally, lines 188-214 skip `WriteFencedReceiptAsync` and call `store!.CompleteAsync(...)`, writing `completion.json` alongside a fatal `consumer_error` row.
   - Similarly, if `fatal.Observed` becomes non-null after the last line-89 check (for example, during `ProcessAsync` or `StoreOffset` on the final iteration before the loop exits) and before `finally` enters line 154, `finally` enters the normal close branch instead of disposing without `Close()` and writes `completion.json`.
   - If `Close()` throws a fatal `KafkaException` after `error_handler` already recorded `fatal.Observed`, lines 163-167 set `failure = "consumer_close_failed"`, skip `consumer.Dispose()`, and write no receipt.
2. **Can Confluent.Kafka v2.16.0 / librdkafka v2.16.0 report a fatal error from `Close` after fencing on Event Hubs?**
   - Verified via `gh api` against `confluentinc/librdkafka` tag `v2.16.0` and `confluentinc/confluent-kafka-dotnet` tag `v2.16.0` (read 2026-12-12):
     - `rdkafka_cgrp.c` lines 1991-1994 (SyncGroup), 2533-2537 (JoinGroup), and 3923-3926 (Heartbeat) call `rd_kafka_set_fatal_error` on `RD_KAFKA_RESP_ERR_FENCED_INSTANCE_ID`.
     - For a high-level consumer (`rk->rk_type == RD_KAFKA_CONSUMER && rk->rk_cgrp`), `rd_kafka_set_fatal_error0` (`src/rdkafka.c` lines 942-947) enqueues `RD_KAFKA_OP_CONSUMER_ERR` (not `RD_KAFKA_OP_ERR`). During `rd_kafka_consumer_close0` (`src/rdkafka.c` lines 5330-5346), `rd_kafka_poll_cb` is called with `RD_KAFKA_Q_CB_RETURN`, which returns `RD_KAFKA_OP_RES_PASS` for `RD_KAFKA_OP_CONSUMER_ERR` (`src/rdkafka.c` lines 5946-5958) without calling `error_cb`, whereas `RD_KAFKA_OP_ERR` invokes `error_cb` (`src/rdkafka.c` lines 5961-5969). `Consumer.ErrorCallback` (`src/Confluent.Kafka/Consumer.cs` lines 104-119) sets `Error.IsFatal == true` only when `err == ErrorCode.Local_Fatal` (`src/Confluent.Kafka/Impl/SafeKafkaHandle.cs` lines 207-214).
     - However, if a fatal error is already set on the handle when `Close()` begins (for instance, arriving between the final `Consume()` poll and `Close()`), `rd_kafka_consumer_close_q` (`src/rdkafka.c` lines 5230-5233) returns that fatal error without running the close loop, `rd_kafka_consumer_close` (`src/rdkafka.c` lines 5371-5378) returns `RD_KAFKA_RESP_ERR__FATAL`, and `SafeKafkaHandle.ConsumerClose()` (`src/Confluent.Kafka/Impl/SafeKafkaHandle.cs` lines 767-776) throws `KafkaException` with `Error.IsFatal == true`.
     - Whether Azure Event Hubs returns `FENCED_INSTANCE_ID` during `Close()` is not verified from Event Hubs documentation; see `## Deployment assumptions`.
3. **What should the worker write?** Under `docs/adr/ADR-022.md` "Amendment 2: C02, C07 and C14" ("Fenced ending", line 124, and "Invalid run", line 133), whenever `plan.FencedEnding` is `true` and a fatal `consumer_error` row was appended (`fatal.Observed` is non-null), the worker writes `fenced-receipt.json` (`kind = "consumer_fenced_receipt"`) matching the first fatal row and never writes `completion.json`.

## Scope

One pull request (`fenced-close-receipt`).

Files allowed to change:

- `src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingWorker.cs`
- `tests/Parchwell.Enrichment.Tests/ConsumerProcessing/FencedEndingTests.cs`

Paths that must not change: every other file in the repository, including `src/Parchwell.Verifier/`, `tests/Parchwell.Verifier.Tests/`, `scenarios/`, `results/`, `.github/`, `docs/`, `scripts/`, `*.csproj`, and `Directory.*.props`. Neither changed file matches any entry in `.github/CODEOWNERS` (lines 1-19).

Size estimate (estimate, 2026-12-12, basis: targeted changes to 2 files): 2 files, 50 to 95 changed lines (15 to 30 lines in `src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingWorker.cs` and 35 to 65 lines in `tests/Parchwell.Enrichment.Tests/ConsumerProcessing/FencedEndingTests.cs`).

## External contracts

- `fenced-receipt.json`: serialized by `ConsumerRecordCodec.FencedReceipt` (`src/Parchwell.Enrichment/ConsumerProcessing/ConsumerRecordCodec.cs` lines 50-59) with `kind = "consumer_fenced_receipt"`, `error_code`, `error_reason`, `fatal_utc`, `rows`, `messages_processed`, `receipt_written_utc`, and no `closed_utc`. Mutually exclusive with `completion.json` (`kind = "consumer_completion"`, lines 84-92).
- `consumer_error` rows: `source` must remain `"consume"` or `"error_handler"` (`src/Parchwell.Verifier/Common/Consumer/ConsumerArtifactCodec.cs` line 71).
- Failure reason strings written to stderr: `consumer_fenced_receipt_failed`, `consumer_record_append_failed`, `consumer_close_failed`.
- Process exit codes: `0` when the fenced receipt or completion receipt is written; `1` on failure; `124` when the watchdog fires.
- Enforced checks: none added beyond existing build, analyzers, architecture tests, and unit tests.

## Requirements

- **R1 (Pre-close fenced check):** WHEN the `try` block finishes (normally or via exception) with `consumer is not null && !killFailed` and `plan?.FencedEnding == true` and `fatal.Observed is not null` before `finally` enters the normal close branch, THEN the worker sets `fenced = true`, takes the fenced `finally` branch (closing `recordOpen = false` under `lock (gate)` and calling `consumer.Dispose()` without calling `consumer.Close()`), and if `failure is null && !watchdogFired` writes `fenced-receipt.json` (never `completion.json`) and exits `0`.
- **R2 (Fatal error via `error_handler` during `Close`):** WHEN `plan!.FencedEnding` is `true`, `fenced` is `false` on entering `finally`, and `error_handler` reports a fatal error (`error.IsFatal == true`) while `consumer.Close()` runs and `Close()` and `Dispose()` complete without throwing and `!appendFailed`, THEN the worker closes `recordOpen = false` under `lock (gate)` before reading `fatal.Observed` and `rows`, sets `fenced = true`, writes `fenced-receipt.json` matching the first fatal row (`error_code`, `error_reason`, `fatal_utc` equal to that `consumer_error` row's `event_utc`, `rows` equal to total appended rows, `messages_processed` equal to processed count), writes no `completion.json`, and exits `0` (or exits `1` with `consumer_fenced_receipt_failed` if `WriteFencedReceiptAsync` throws).
- **R3 (Fatal `KafkaException` from `Close` after `fatal.Observed` is set):** WHEN `plan!.FencedEnding` is `true`, `error_handler` recorded a fatal `consumer_error` row (`fatal.Observed is not null`) during `Close()` with `!appendFailed` and `failure is null`, and `consumer.Close()` then throws `KafkaException` with `exception.Error.IsFatal == true`, THEN the worker still disposes `consumer` (setting `failure = "consumer_close_failed"` only if `Dispose()` itself throws), closes `recordOpen = false` under `lock (gate)`, sets `fenced = true` when `Dispose()` succeeds, does not set `failure = "consumer_close_failed"` for the fatal `Close()` exception, writes `fenced-receipt.json` (never `completion.json`), and exits `0`.
- **R4 (Locking `recordOpen` in normal close branch):** WHEN the normal close branch in `finally` completes (whether `Close()` succeeded or threw), THEN `recordOpen = false` is assigned under `lock (gate)` before any receipt reads `fatal.Observed` or `rows`, so no concurrent callback can append after the receipt counts are read.
- **R5 (Non-fenced-ending members unchanged):** WHEN `plan.FencedEnding` is `false` and `error_handler` reports a fatal error during `Close()`, THEN `fenced` stays `false` and the worker writes no `fenced-receipt.json`, preserving existing completion or failure behaviour.
- **R6 (Non-fatal error and append failure during `Close`):**
  - (a) WHEN `plan.FencedEnding` is `true` and `error_handler` reports only a non-fatal error (`error.IsFatal == false`) during `Close()`, THEN `fatal.Observed` remains `null`, `fenced` stays `false`, and the worker writes `completion.json` (never `fenced-receipt.json`) and exits `0`.
  - (b) WHEN `plan.FencedEnding` is `true` and appending the fatal `consumer_error` row during `Close()` fails (`appendFailed == true`), THEN `failure` is `"consumer_record_append_failed"`, neither `fenced-receipt.json` nor `completion.json` is written, and the worker exits `1`.

## Invariants and safety rules

- Never write both `completion.json` and `fenced-receipt.json`.
- Never write `source` values outside `{"consume", "error_handler"}` in `consumer_error` rows.
- Never modify `src/Parchwell.Verifier/`, `scenarios/`, `results/`, or any path in `.github/CODEOWNERS`.
- Preserve `monitoring?.Complete(failure is null)` semantics (`failure` is `null` on a fenced ending whose `Dispose()` succeeded).

## Test map

All new tests are added to `tests/Parchwell.Enrichment.Tests/ConsumerProcessing/FencedEndingTests.cs` using `ConsumerTestHarness` (`tests/Parchwell.Enrichment.Tests/ConsumerProcessing/ConsumerTestHarness.cs`). Standing fixture rule (`plan-pr` Plan rule 2): not triggered, because no existing check is tightened.

1. `Given_a_fatal_error_handler_event_during_close_When_subject_runs_Then_it_writes_a_fenced_receipt_instead_of_completion` (covers R2, R4):
   - Setup: `Harness()` (`FencedEnding = true`), enqueue 1 `Message(0)`, set `Recorded.OnClose = () => harness.RaiseError(Fatal)`.
   - Expected: exit code `0`; 1 `consumer_error` row (`source = "error_handler"`, `error_code = 82`, `is_fatal = true`); `Store.FencedReceipt` non-null (`kind = "consumer_fenced_receipt"`, `error_code = 82`, `error_reason = "synthetic fenced"`, `fatal_utc` equal to the row's `event_utc`, `messages_processed = 1`, `rows = Store.Rows.Count`, no `closed_utc`); `Store.Completion` null; `Calls[^1] == "fenced-receipt"`.
2. `Given_a_fatal_error_handler_event_and_fatal_close_exception_When_subject_runs_Then_it_disposes_and_writes_a_fenced_receipt` (covers R3, R4):
   - Setup: `Harness()`, enqueue 1 `Message(0)`, set `Recorded.OnClose = () => { harness.RaiseError(Fatal); throw new KafkaException(Fatal); }`.
   - Expected: exit code `0`; `Calls.Count(c => c == "dispose") == 1`; `Store.FencedReceipt` non-null matching the fatal `consumer_error` row (`error_code = 82`, `messages_processed = 1`, `rows = Store.Rows.Count`); `Store.Completion` null; `Error` empty.
3. `Given_a_fatal_error_observed_after_last_poll_before_finally_When_subject_runs_Then_it_disposes_without_close_and_writes_fenced_receipt` (covers R1):
   - Setup: `Harness()` (keeps `WindowMs = 1000`), enqueue 1 `Message(0)`, set `Recorded.OnStore = _ => { harness.RaiseError(Fatal); harness.Clock.Advance(900); }` (runs after `Append(Processed)` on the single iteration after `Consume` advanced the clock by 100 ms, so advancing 900 ms brings elapsed time to 1000 ms and ends the loop before `Poll()` runs again).
   - Expected: exit code `0`; `Recorded.CloseCalls == 0`; `Calls.Count(c => c == "dispose") == 1`; `Store.FencedReceipt` non-null matching the fatal row (`messages_processed = 1`); `Store.Completion` null.
4. `Given_a_non_fatal_error_during_close_When_fenced_subject_runs_Then_it_writes_completion_receipt` (covers R6a):
   - Setup: `Harness()`, set `Recorded.OnClose = () => harness.RaiseError(new Error(ErrorCode.Local_Transport, "transient", false))`.
   - Expected: exit code `0`; 1 `consumer_error` row (`is_fatal = false`); `Store.Completion` non-null; `Store.FencedReceipt` null.
5. `Given_an_append_failure_on_fatal_error_during_close_When_fenced_subject_runs_Then_it_fails_without_receipt` (covers R6b):
   - Setup: `Harness()`, set `Store.FailAppend = row => row.GetProperty("kind").GetString() == "consumer_error"`, `Recorded.OnClose = () => harness.RaiseError(Fatal)`.
   - Expected: exit code `1`; `Error` starts with `"consumer_processing_failed reason=consumer_record_append_failed "`; `Store.Completion` null; `Store.FencedReceipt` null.
6. `Given_a_member_without_fenced_ending_When_fatal_error_during_close_Then_no_fenced_receipt_is_written` (covers R5):
   - Setup: `Harness("C14", "witness", fenced: false)`, set `Recorded.OnClose = () => harness.RaiseError(Fatal)`.
   - Expected: exit code `0`; 1 `consumer_error` row (`is_fatal = true`); `Store.FencedReceipt` null; `Store.Completion` non-null.

## Plan-check questions

- **(a) Steps with effort scaling with a runtime-unknown count:** None. The scope is fixed at 2 files and 6 deterministic unit tests; there are no loops over runtime-discovered counts.
- **(b) Where the plan is stricter than its parent plan:** Nowhere. Issue #886 is standalone, and this plan enforces `docs/adr/ADR-022.md` "Amendment 2: C02, C07 and C14" ("Fenced ending") without tightening any verifier or scenario predicate.
- **(c) Tests or checks depending on code, data, or behaviour not on `main` or in the PR:** None for offline verification; all 6 tests run against `ConsumerTestHarness` (`tests/Parchwell.Enrichment.Tests/ConsumerProcessing/ConsumerTestHarness.cs`). Live Event Hubs behaviour during `Close()` is listed under `## Deployment assumptions`.
- **(d) Routes depended on (all verified on `main` at `e7cfa7ba3f466ae352645b396a01eaaf82642757`):**
  1. `.NET verification` workflow (`.github/workflows/dotnet-verification.yml` lines 36-52, 235-285): runs `./scripts/verify-dotnet.sh --project "$PARCHWELL_TEST_PROJECT"` across all test projects including `Parchwell.Enrichment.Tests` and `Parchwell.ArchitectureTests`, plus `check-verifier-tests.py`, `mutation-gate-inputs.py`, and `startup-bytes.py`. Accepts changes to `src/Parchwell.Enrichment/` and `tests/Parchwell.Enrichment.Tests/` when all tests and analyzers pass.
  2. `scripts/verify-dotnet.sh` (lines 1-27): supports `--project Parchwell.Enrichment.Tests --tier fast` for focused pre-PR testing.
  3. Verifier consumer record codec (`src/Parchwell.Verifier/Common/Consumer/ConsumerArtifactCodec.cs` lines 70-76): requires `consumer_error` `source` in `{"consume", "error_handler"}`; this plan emits only `"error_handler"`.
  4. `.github/CODEOWNERS` (lines 1-19): neither changed file is a Hari-only path.
  5. `npm run check:docs` (`package.json` lines 6-9): runs the documentation checks required by Acceptance command 2 before cold review; introduces no warnings because no Markdown file changes.
  6. Archive script for downstream C14 runs (`infra/scripts/phase/archive.py` lines 345-349 and 1307-1324): accepts `fenced-receipt.json` (`kind = "consumer_fenced_receipt"`) matching `ConsumerRecordCodec.FencedReceipt` for C14 `C1` `subject` instances.

## Deployment assumptions

- Whether Azure Event Hubs returns `FENCED_INSTANCE_ID` during `Close()`, and whether a real run hits the window between the final `Consume()` poll and `Close()`, is not verified from Event Hubs documentation.
- How evidence was taken: static source inspection of `confluentinc/librdkafka` `v2.16.0` and `confluentinc/confluent-kafka-dotnet` `v2.16.0` via `gh api` on 2026-12-12. No live connection was opened (neither already-open nor fresh connection; neither idle nor under load).
- Under `docs/adr/ADR-022.md` line 144 and `#794` decision `7461393530` point 5, live Event Hubs fencing behaviour is settled by the C14 smoke run on `#846`.

## Acceptance commands

1. Focused tests (must exit 0 with all `FencedEndingTests` passing):
   `./scripts/verify-dotnet.sh --project Parchwell.Enrichment.Tests --tier fast`
2. Documentation check before cold review (must exit 0, or explain only unchanged-file warnings):
   `npm run check:docs`
3. Hosted pre-merge gate on final PR head:
   `.NET verification` concludes `success`.

## Sources

- Repository at `e7cfa7ba3f466ae352645b396a01eaaf82642757`:
  - `src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingWorker.cs`
  - `src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingPlan.cs`
  - `src/Parchwell.Enrichment/ConsumerProcessing/ConsumerRecordCodec.cs`
  - `tests/Parchwell.Enrichment.Tests/ConsumerProcessing/FencedEndingTests.cs`
  - `tests/Parchwell.Enrichment.Tests/ConsumerProcessing/ConsumerTestHarness.cs`
  - `docs/adr/ADR-022.md`
  - `docs/blueprint.md`
  - `src/Parchwell.Verifier/Common/Consumer/ConsumerArtifactCodec.cs`
  - `infra/scripts/phase/archive.py`
  - `package.json`
  - `.github/CODEOWNERS`
  - `.github/workflows/dotnet-verification.yml`
  - `scripts/verify-dotnet.sh`
- External pinned sources read via `gh api` on 2026-12-12:
  - `confluentinc/librdkafka` tag `v2.16.0`: `src/rdkafka_cgrp.c` lines 1991-1994, 2533-2537, 3923-3926; `src/rdkafka.c` lines 942-951, 5230-5233, 5330-5346, 5371-5378, 5946-5969.
  - `confluentinc/confluent-kafka-dotnet` tag `v2.16.0`: `src/Confluent.Kafka/Consumer.cs` lines 104-119, 599-612; `src/Confluent.Kafka/Impl/SafeKafkaHandle.cs` lines 207-221, 767-776.

## Reading list

```reading-list
base e7cfa7ba3f466ae352645b396a01eaaf82642757
change src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingWorker.cs
change tests/Parchwell.Enrichment.Tests/ConsumerProcessing/FencedEndingTests.cs
section src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingWorker.cs lines 58-97
section src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingWorker.cs lines 113-222
section src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingWorker.cs lines 271-278
section src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingPlan.cs lines 35-48
section src/Parchwell.Enrichment/ConsumerProcessing/ConsumerRecordCodec.cs lines 49-59
section src/Parchwell.Enrichment/ConsumerProcessing/ConsumerRecordCodec.cs lines 84-92
section tests/Parchwell.Enrichment.Tests/ConsumerProcessing/FencedEndingTests.cs lines 1-125
section tests/Parchwell.Enrichment.Tests/ConsumerProcessing/ConsumerTestHarness.cs lines 117-240
section docs/adr/ADR-022.md lines 122-146
section docs/blueprint.md lines 901-906
section src/Parchwell.Verifier/Common/Consumer/ConsumerArtifactCodec.cs lines 70-76
section infra/scripts/phase/archive.py lines 345-349
section infra/scripts/phase/archive.py lines 1307-1324
section package.json lines 6-9
section .github/CODEOWNERS lines 1-19
section .github/workflows/dotnet-verification.yml lines 36-52
section .github/workflows/dotnet-verification.yml lines 235-285
section scripts/verify-dotnet.sh lines 1-27
section AGENTS.md heading Handoffs
```

## Open questions for Hari

1. **Fatal `KafkaException` from `Close()` with no prior `consumer_error` row:** Verified `librdkafka` v2.16.0 (`src/rdkafka.c` lines 5230-5233) returns `RD_KAFKA_RESP_ERR__FATAL` from `Close()` without calling `error_cb` if a fatal error was raised between the final `Consume()` poll and `Close()`. Because `ConsumerArtifactCodec.ReadRow` (`src/Parchwell.Verifier/Common/Consumer/ConsumerArtifactCodec.cs` line 71) accepts only `"consume"` or `"error_handler"` as `source`:
   - **(a) [recommended]** Keep this pull request worker-only (`src/Parchwell.Enrichment/` and `tests/Parchwell.Enrichment.Tests/`), fixing the `error_handler`-during-`Close()` and post-loop-check paths and leaving a fatal `KafkaException` from `Close()` with no prior fatal `consumer_error` row on `consumer_close_failed`; or
   - **(b)** Also add `"close"` to `ConsumerArtifactCodec.ReadRow` (which touches a Hari-only verifier path and affects verifier mutation targets) and record a `source = "close"` fatal row plus `fenced-receipt.json` on that path?
2. **Implementing tool confirmation:** `ready-for-agent` was applied at `2026-12-12T12:47:01Z` and `Tool: Antigravity` (comment `7651838997`) was posted 11 seconds later at `2026-12-12T12:47:12Z`. Please confirm Antigravity as the implementing tool in your `## Approval` / `## Decision` so the implementing session can claim #886.
3. **Unverified Event Hubs `Close()` fencing assumption:** Whether Azure Event Hubs returns `FENCED_INSTANCE_ID` during `Close()`, or triggers the window between the final `Consume()` poll and `Close()`, is not verified from official Event Hubs documentation and is not covered by offline unit tests (`docs/adr/ADR-022.md` line 144 defers live Event Hubs fencing verification to the C14 smoke on #846). Please accept this unverified runtime assumption by name in your `## Approval`.

## Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" if completing the work requires changing any external contract, requirement, or the allowed scope.
