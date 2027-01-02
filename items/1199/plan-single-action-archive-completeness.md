# single-action-archive-completeness contract-grade plan

This plan fixes false incomplete archive receipts on single-action runs (`single-action-v2`) under Option B as decided by Hari in [decision 8308815157](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1199#issuecomment-8308815157). It raises the native metric tuple limit from 2000 to 4000 so repeat 5 of 5 no longer overflows OpenTelemetry admission, separates OpenTelemetry projection diagnostics (`admission_limit` and `counter_reset`) from raw-capture completeness at the source in `src/Parchwell.Kafka/` and `infra/scripts/phase/archive_native_monitoring.py`, accepts verified zero-client `single-action-v2` `read` Jobs in `infra/scripts/phase/archive.py`, and adds bounded actionable gap reasons for every remaining incomplete index. Real missing clients, truncated or unverified statistics reports, and non-projection monitoring failures still mark the archive incomplete and hold publication.

## Goal and authority

### Quoted issue Outcome

> For a single-action run, the archive receipt says complete when all the evidence that the run should produce was archived and verified, and says incomplete, with a reason a reader can act on, when some of it is missing.

### Quoted issue Acceptance criteria

> 1. The cause of each kind of gap in the table is stated with evidence, or is stated as not found together with what was checked.
> 2. A Job that by design creates no Kafka client does not by itself make the archive incomplete.
> 3. A Job that should have created a Kafka client and recorded none still makes the archive incomplete.
> 4. A lost, truncated or unverified statistics report still makes the archive incomplete.
> 5. A gap that remains names its reason, so that a reader can tell a real loss of evidence from a known harmless case.
> 6. The rule that an archive gap holds publication is not relaxed.
> 7. Published results, their receipts and the approvals already given for A05, A06, D01 and D03 are not rewritten.
> 8. No Azure run is started for this issue without an approved plan or a decision by Hari that names it.

### Authorities (creation order)

1. [Issue #494 decision 6926572789](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/494#issuecomment-6926572789) (2026-11-16, `haripraghash`): native-monitoring amendment establishing the private `native-monitoring` container, per-pod `index.json`, and fail-closed `capture_complete` check.
2. [Issue #1199 body](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1199) (2027-01-02, `haripraghash-bot`, opened at Hari's request in the #1061 control session): issue statement, gap table, `Outcome`, `Acceptance criteria`, and design tradeoff to weigh.
3. [Issue #1199 comment 8304553432](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1199#issuecomment-8304553432) (2027-01-02, `haripraghash`): `Tool: Antigravity`.
4. Issue #1199 label `ready-for-agent` applied by `haripraghash` at `2027-01-02T10:16:06Z`.
5. [Issue #1199 decision 8308815157](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1199#issuecomment-8308815157) (2027-01-02, `haripraghash-bot`, recorded from Hari in chat and confirmed by Hari): selects Option B (fix at the source in `src/Parchwell.Kafka/` alongside `infra/scripts/phase/archive.py`, renew `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`, and defer post-merge mutation acceptance on `main`).

Background context linked by the issue body (evidence only, not binding authority on #1199): [issue #1103 comment 8253511210](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1103#issuecomment-8253511210) (2026-12-31, `haripraghash-bot`, A05 archive gap status note), [issue #1103 comment 8287555228](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1103#issuecomment-8287555228) (2027-01-01, `haripraghash-bot`, A06 `## Control action` noting the three gaps), and [issue #1103 comment 8288003531](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1103#issuecomment-8288003531) (2027-01-01, `haripraghash-bot`, handoff asking Hari whether A06 may be published with the three known archive gaps).

Base commit on `main`: `09d64014e473e1fbeebf892c72148a7ff8cb36b1`.

Approval route: Hari's `## Approval` is required because this plan is checked by an Antigravity subagent (`docs/agents/antigravity.md`, "Plan check"), amends item 5 of `#494 decision 6926572789`, raises the telemetry tuple limit from 2000 to 4000, and accepts the unmeasured shared-input timing risk for renewing `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` (`## Open questions for Hari`, Q1 and Q2). Note: under Gate G6 Route A (`docs/agents/factory.md` "Item lifecycle" step 3), a direct `haripraghash` `## Approval` comment needs no thumbs-up reaction, whereas a `haripraghash-bot`-authored `## Approval` requires Hari's `+1` reaction. At PR merge time, Gate G5 (`scripts/check-tests.py`) will also route the PR to Hari's head-commit approval because two existing `2000`-tuple boundary tests under `tests/Parchwell.Kafka.Tests/` are updated to the new `4000` limit.

### Proven root causes of all 15 gaps (Acceptance criterion 1)

All nine unexpired GitHub Actions artifacts from the three runs in issue #1199 were inspected on 2027-01-02 via `gh api` (A05 run `52947705609`, artifacts `18328316707`, `18326824146`, `18326759143`, source commit `9dc28e553be36c8f218b8742608e7abb8c744851`, date 2026-12-31; D01/D03 run `53138957306`, artifacts `18405490578`, `18405255896`, `18404423559`, source commit `06558ef42cfd1c1b9e189495db31e7f16d4ddfcd`, date 2027-01-01; A06 run `53168397515`, artifacts `18415963294`, `18415329775`, `18416602140`, source commit `9162c07cd9f5e495638846c5af1f658560d592d4`, date 2027-01-01). Every planned object was archived and SHA-256 verified (50/50 for A05, 73/73 for D01/D03, 32/32 for A06). Every single one of the 15 gaps had `code: "monitoring_incomplete"` and `boundary: "native capture incomplete"`, emitted solely by `infra/scripts/phase/archive.py` lines 2433-2434 because `index.json` had `capture_complete: false`.

No raw statistics report was lost on any of the 15 units. In `src/Parchwell.Kafka/Statistics/KafkaNativeMonitoringCapture.cs` lines 198-246, `Process(Work)` retains the raw report (lines 203-224, either as an `existing_capture` reference or a `raw_chunk` row) before invoking `client.State.Record(projection)` at line 242.

| Kind | Affected units (15 total) | Proven cause and mechanism | Evidence and verification |
|---|---|---|---|
| Cause A: Zero-client `read` Job | 3 units: `A05 C1 read`, `A05 C2 read`, `A06 C1 read` | All 5 upstream `action` repeats ended in a valid error with no persisted delivery. `ProbeV2Inputs.AdmitAsync` (`src/Parchwell.LoadGen/SingleActionV2/ProbeV2Inputs.cs` lines 42-43) returned `not_applicable_no_delivery` for all 5 repeats, so `ProbeV2Worker` by design created 0 Kafka clients. `KafkaNativeMonitoringCoordinator.CompleteAsync` (`src/Parchwell.Kafka/Statistics/KafkaNativeMonitoringCapture.cs` line 332) requires `clients.Length > 0` for `capture_complete: true`, and `infra/scripts/phase/archive_native_monitoring.py` line 91 enforces the same invariant on `index.json`. | Exact 342-byte `index.json` (`clients: []`, `capture_complete: false`, `diagnostics_truncated: false`) on all 3 units, cryptographically SHA-256 matched against `archive-manifest.json` by `docs/operations/evidence/issue-1103-a05-verdict/make_results.py` lines 397-446 (A05 C1/C2 read) and `docs/operations/evidence/issue-1103-a06-verdict/make_results.py` lines 475-520 (A06 C1 read). |
| Cause B: OTel metric cardinality `admission_limit` on client 5 of 5 | 10 units: `A05 C0 action`, `A05 C0 read`, `D01 C0..C5 action`, `A06 C0 action`, `A06 C0 read` | Each connected Event Hubs Premium repeat saw 16 learned brokers (`client-report.json` in `pods` artifacts: 16 brokers on every repeat). Pinned `librdkafka` `v2.16.0` (`src/rdkafka.c` `rd_kafka_stats_emit_broker_reqs`, verified locally with pinned `Confluent.Kafka` `2.16.0` on 2027-01-02) emits 27 `brokers.*.req.*` keys per broker for a producer and 28 for a consumer (plus `GroupCoordinator`). All emitted request names are present in `KafkaNativeMetricCatalogue.Requests` (`src/Parchwell.Kafka/Statistics/KafkaNativeMetricCatalogue.cs` line 216), ruling out `unknown_request`. `KafkaStatisticsMetrics` is a pod-wide singleton (`src/Parchwell.Kafka/Statistics/KafkaNativeMonitoringCapture.cs` line 39) with `MaxTuples = 2000` per metric (`src/Parchwell.Kafka/Statistics/KafkaNativeMetricState.cs` lines 13 and 149-154, matching OTel `CardinalityLimit = 2000` in `src/Parchwell.Kafka/Telemetry/ParchwellTelemetryServiceCollectionExtensions.cs` line 86). Because each repeat has a distinct `client_id` (`<pod>-r1`..`-r5`), `kafka.librdkafka.broker.req` tuples accumulate across all 5 clients: `432, 864, 1296, 1728 <= 2000` on clients 1-4, then `2160 > 2000` on client 5 (producer); `448..476` per client reaching `2240..2380 > 2000` on client 5 (consumer). Client 5 records `diagnostics: ["admission_limit"]` and `capture_complete: false`. | Exact 0-byte reconstruction match on all 10 units (`3376` bytes for loadgen `action`, `3366` bytes for probe `action`, `3329` bytes for probe `read`: `+19` bytes over a clean 5-client index from `"admission_limit"` plus two `true` to `false` flips). Negative controls in the same runs had zero gaps: `d01-c3-limit` (1 client, 16 brokers -> 432 tuples `<= 2000`, `1259` bytes, 0 gaps) and `a06-c1-action` (5 clients, 1 broker -> 135 tuples `<= 2000`, `4987` bytes, 0 gaps). |
| Cause C: KIP-1102 re-bootstrap `counter_reset` on all 5 clients | 2 units: `A05 C1 action`, `A05 C2 action` | With port 9093 (`C1`) or port 9092 (`C2`) blocked, TCP `CONNECT` hangs and times out roughly every 30 s (`socket.connection.setup.timeout.ms`), producing 10 `1/1 brokers are down` errors per repeat (`client-report.json`: `state: "CONNECT"`, `connects: 1`, `disconnects: 0`). In pinned `librdkafka` `v2.16.0` (`src/rdkafka.c` `rd_kafka_rebootstrap`), default `metadata.recovery.strategy=rebootstrap` decommissions the bootstrap `rd_kafka_broker_t` and adds a fresh broker with the same name (`sasl_ssl://<host>:<port>/bootstrap`) and zeroed `rkb_c` counters (`connects` drops `1 -> 0`, `wakeups` drops `4 -> 0`). Locally reproduced on 2027-01-02 with pinned `Confluent.Kafka` `2.16.0` against `192.0.2.1:9093`. `KafkaNativeMetricState.Record` (`src/Parchwell.Kafka/Statistics/KafkaNativeMetricState.cs` lines 71-75) flags every counter decrease with `counter_reset`, setting `capture_complete: false` on all 5 clients. | Exact `5063`-byte `index.json` (`diagnostics: ["counter_reset"]` on all 5 clients, 5 verified `raw_chunk` files of `114799` bytes each plus 5 `existing_capture` reports), cryptographically SHA-256 matched against `archive-manifest.json` by `docs/operations/evidence/issue-1103-a05-verdict/make_results.py` lines 397-446. Negative control `a06-c1-action` failed fast in SASL (~20 ms) and re-bootstrapped during its 1000 ms backoff so `connects` was `0` at every 15 s statistics tick (`state: "INIT"`), triggering no `counter_reset` and 0 gaps. |

## Scope

### Closed set of protected paths (`H1` to `H4`, `H-unmatched`, `/scenarios/`, `A1` to `A4`)

- **A2 (admitted mutation machinery):** `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` (shared-input renewal only, run via `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py renew`, keeping `budget_seconds: 4500` unchanged).
- No `H1` to `H4`, `H-unmatched`, `/scenarios/`, `A1`, `A3`, or `A4` paths.

Because this pull request touches an admitted `A2` path, Gate G6 (`scripts/plan-scope-gate.py`) enforces that every changed file in the pull request diff belongs to the `reading-list` `change` list below.

### Planned non-protected paths

1. `src/Parchwell.Kafka/Statistics/KafkaNativeMetricState.cs`
2. `src/Parchwell.Kafka/Statistics/KafkaNativeMonitoringCapture.cs`
3. `src/Parchwell.Kafka/Telemetry/ParchwellTelemetryServiceCollectionExtensions.cs`
4. `tests/Parchwell.Kafka.Tests/Statistics/KafkaNativeMetricStateTests.cs`
5. `tests/Parchwell.Kafka.Tests/Statistics/KafkaNativeMetricSdkTests.cs`
6. `tests/Parchwell.Kafka.Tests/Statistics/KafkaNativeMonitoringCaptureTests.cs`
7. `infra/scripts/phase/archive_native_monitoring.py`
8. `infra/scripts/phase/archive.py`
9. `infra/scripts/phase/tests/test_archive_native_monitoring.py`
10. `infra/scripts/phase/tests/test_archive_inventory_integration.py`
11. `docs/operations/archive-smoke.md`

### Paths that must not change

- `src/Parchwell.LoadGen/` and `src/Parchwell.Verifier/` (no worker or verifier changes).
- `tests/Parchwell.Verifier.Tests/*.cs` and `tests/Parchwell.Verifier.Tests/Mutation/` files other than `c5-runtime-qualification.json` (`stryker-c5-config.json`, `c5-fast-suite-excluded.json`, `c5_workflow.py`, `c5_runtime.py`, `c5_projection.py`, `c5_campaign.py`, `c5_scoped.py` stay untouched).
- `infra/scripts/phase/archive_pack.py` (evidence-pack control verification stays unchanged).
- `results/`, `scenarios/`, `docs/operations/evidence/`, and `docs/adr/ADR-020.md` (published results, their receipts, existing approvals, and the publication-hold rule stay untouched; Acceptance criteria 6 and 7).
- `.github/workflows/`, `scripts/`, `*.csproj`, `*.slnx`, `packages*.lock.json`, `Directory.Build.props`, `Directory.Packages.props` (no workflow, gate, or build-file changes).

### Size estimate

Estimate (basis: 3 targeted edits in `src/Parchwell.Kafka/`, 3 test files in `tests/Parchwell.Kafka.Tests/`, 2 Python archive modules, 2 Python test modules, 1 documentation paragraph in `docs/operations/archive-smoke.md`, plus mechanical shared-input renewal in `c5-runtime-qualification.json`; date: 2027-01-02): 12 files changed total; 11 handwritten files with about 290-440 lines added and 25-45 lines modified, plus the mechanical renewal diff in `c5-runtime-qualification.json`.

### Standing fixture rule (Plan rule 2)

This plan raises the tuple admission boundary from `2000` to `4000`, updates `archive_native_monitoring.index()` for OTel projection diagnostics on complete clients, tightens gap `boundary` specificity in `collect_native_monitoring`, and adds per-job V2 capture-summary binding in `check_v2_actor_logs`. When an existing test's fixture is rejected by a new check, the implementer does exactly one of:

- (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises;
- (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce.

The rule never permits removing a case, loosening an assertion, or changing a check. The PR implementation notes list each change with the check that forces it. Specifically:

- `tests/Parchwell.Kafka.Tests/Statistics/KafkaNativeMetricStateTests.cs` (`Given_TupleLimit_When_AReportOverflows_Then_NoCounterBaselineIsAdvanced`, lines 152-163) and `tests/Parchwell.Kafka.Tests/Statistics/KafkaNativeMetricSdkTests.cs` (`Given_PointCapacity_When_AnExcessTupleArrives_Then_ExistingSdkPointsRemainAndGapIsSticky`, lines 123-145) currently pin the `2000`-tuple boundary; updating them to exercise the new `4000`-tuple boundary (using `brokers.*.req.*` in `KafkaNativeMetricSdkTests` because `broker.nodeid` tops out at `32 * 64 = 2048 < 4000`) preserves every boundary assertion without weakening them and will cause Gate G5 (`scripts/check-tests.py`) to report `ROUTED-TO-HARI`, requiring Hari's head-commit approval on the PR before merge.
- No existing test under `infra/scripts/phase/tests/` pins `'native capture incomplete'`, and `check_v2_actor_logs` and `collect_native_monitoring` stay compatible with minimal stub collectors (`test_v2_actor_error_limit_follows_the_unit_item`, `infra/scripts/phase/tests/test_archive_inventory_integration.py` lines 625-652, and `AdapterTests.make_collector`, `infra/scripts/phase/tests/test_archive_native_monitoring.py` lines 124-144) that do not define the new V2 summary storage attribute.

## External contracts

### Native metric tuple limit (`src/Parchwell.Kafka/`)

- `KafkaNativeMetricState.MaxTuples` (`src/Parchwell.Kafka/Statistics/KafkaNativeMetricState.cs` line 13) and `MetricStreamConfiguration.CardinalityLimit` for `"kafka.librdkafka.*"` (`src/Parchwell.Kafka/Telemetry/ParchwellTelemetryServiceCollectionExtensions.cs` line 86) are both raised from `2000` to `4000`.
- All other admission bounds (`MaxLifetimes = 32`, `brokers <= 64`, `topics <= 3`, `partitions <= 33` per topic), counter-reset quarantine on OTel delta export (`KafkaNativeMetricState.cs` lines 71-76), and `KafkaNativeMetricState.Diagnostics` / `IsComplete` semantics remain unchanged.

### `native-monitoring/index.json` writer and validator contract (`KafkaNativeMonitoringCapture.cs` and `archive_native_monitoring.py`)

- `index.json` keeps `schema_version: 1`, identical JSON key sets, and identical limits (`MAX_INDEX = 1048576`, `MAX_REPORT = 1048576`, `MAX_RAW = 134217728`, `MAX_REFS = 4096`, `MAX_CLIENTS = 32`, `MAX_DIAGNOSTICS = 128`).
- In `KafkaNativeMonitoringCoordinator.Process(Work)` (`src/Parchwell.Kafka/Statistics/KafkaNativeMonitoringCapture.cs` lines 242-246), OTel projection diagnostics in the closed set `{"admission_limit", "counter_reset"}` returned in `client.State.Diagnostics` are recorded on `client.Diagnostics` under the shared `MaxDiagnostics = 128` pod diagnostic cap WITHOUT setting `_gap` or `client.Gap`. If adding such a diagnostic would exceed `MaxDiagnostics = 128`, it sets `_truncated = true`, `_gap = true`, and `client.Gap = true` (making `diagnostics_truncated: true` and `capture_complete: false`).
- Every other diagnostic in `KafkaNativeMonitoringCoordinator` (including `raw_limit`, `report_limit`, `reference_limit`, `queue_overflow`, `late_capture`, `invalid_reference`, `invalid_native_identity`, `invalid_projection`, `unknown_request`, `invalid_field`, `entity_limit_exceeded`, `diagnostics_truncated`, `build_failed`, `build_unresolved`, `incomplete_lifetime`, `duplicate_completion`, `processing_failure`, `source_rebinding_failed`, `bridge_monitoring_incomplete`, and host `MarkIncomplete` / `WaitForDrainAsync` / `CreateLifetime` cap gaps) continues to mark `_gap = true` and `client.Gap = true`, setting `capture_complete: false`.
- `KafkaNativeMonitoringCoordinator.CompleteAsync` (`KafkaNativeMonitoringCapture.cs` line 332) continues to require `clients.Length > 0` for top-level `capture_complete: true`.
- In `infra/scripts/phase/archive_native_monitoring.py` lines 87-88, a client with `client['capture_complete'] is True` must satisfy ALL of:
  - `client['build_status'] == 'built'`;
  - contiguous `1..client['report_count']` raw source coverage (`rows == client['report_count']`, non-overlapping and gapless from `1`);
  - `set(client['diagnostics']).issubset({'admission_limit', 'counter_reset'})`;
  - if `client['diagnostics']` is non-empty, then `client['report_count'] >= 1`.
  Violating any of these raises `ValueError('complete client')`. Top-level `document['capture_complete'] is True` (`archive_native_monitoring.py` lines 91-92) continues to require non-empty `document['clients']`, `not document['diagnostics_truncated']`, and every client `capture_complete is True`.

### Zero-client `single-action-v2` `read` Job rule in `archive.py`

In `collect_native_monitoring`, after `native.index(data, identity, prefix)` verifies `index.json` and retains it in `run-evidence`, an index with `document['capture_complete'] is False` is accepted without recording a `monitoring_incomplete` gap if and only if ALL of the following hold (and all downstream `raw_chunk` and `existing_capture` checks continue to execute unconditionally):

- `unit['mode'] == 'single-action-v2'` and `record.get('stage') == 'read'` and `unit['item']` and `record.get('configuration')` are non-empty strings (from frozen phase/status metadata, never from `index.json`).
- `document['clients'] == []` and `document['diagnostics_truncated'] is False`.
- The `read` Job has a verified capture summary recorded by `check_v2_actor_logs` showing clean completion (`handler_exit_code == 0`, `cleanup_completed is True`, `host_cleanup_completed is True`, no `'capture_limit'` in any repeat's `diagnostics`), valid per-repeat `client_id` bindings (`f"{pod}-r{repeat}"` when `admission == 'required'`, `None` otherwise), no duplicate native source row, and all 5 repeats with `admission == 'not_applicable_no_delivery'`, `client_id is None`, and `statistics == []`.
- The upstream `action` Job derived from the frozen phase/unit identity (`f"{run}-{item.lower()}-{configuration.lower()}-action"`) has a verified capture summary recorded by `check_v2_actor_logs` for the same `(item, configuration)` with `stage == 'action'`, showing clean completion, valid per-repeat `client_id` bindings, no duplicate native source row, and all 5 repeats with `admission == 'required'`, `terminal is True`, `slot['requested'] is not None`, `result == 'error'`, no persisted delivery (checking `slot['delivery']` directly: `not (delivery is not None and delivery['error'] is None and delivery['persistence_status'] == 'Persisted' and delivery['partition'] >= 0 and delivery['offset'] >= 0)`), and a valid error under `ProbeV2Inputs.ValidError` (`code != 0`, `origin in ('construction', 'local', 'broker')`, `observed_elapsed_ms >= 0`, `sequence >= 0`).
- No verified `collector.native_existing` entry matching `same_pod` has any rows.

Every non-empty-client `index.json` with `document['capture_complete'] is False` remains a `monitoring_incomplete` gap (because Option B ensures truthful `capture_complete: true` at the source when raw capture is complete).

### Actionable gap `boundary` contract in `archive.py`

`archive-manifest.json`, `archive-completion.json`, `archive-receipt.json`, `GAP_CODES`, `validate_gaps`, `verify_controls`, and `archive_pack.py` schemas remain unchanged. Whenever `collect_native_monitoring` records `monitoring_incomplete` because `document['capture_complete'] is False` (for any mode when the zero-client `single-action-v2` `read` rule above does not accept it), `gap['code']` stays `'monitoring_incomplete'`, `gap['expected_unit']` stays `job`, and `gap['boundary']` uses the exact deterministic ASCII format:

`native capture incomplete: <token>[, <token>...]`

Closed ordered token set (each included at most once, in this exact order):

1. `no_clients` when `not document['clients']`.
2. `diagnostics_truncated` when `document['diagnostics_truncated'] is True` (in addition to the existing separate `code: 'diagnostics_truncated'` gap).
3. `build_failed` when any client has `build_status != 'built'`.
4. `incomplete_raw_coverage` when any client's `raw_sources` do not contiguously cover `1..client['report_count']`.
5. `client_diagnostics=<code1>[+<code2>...][+truncated]` when any client has non-empty `diagnostics`, with distinct diagnostic codes sorted lexicographically in ASCII. Codes are appended only while the full `boundary` UTF-8 byte length remains `<= 1024` bytes (leaving margin below `validate_gaps`'s 2048-byte bound and reserving room for `+truncated` and any trailing token); if any code cannot fit, `+truncated` is appended (or `client_diagnostics=truncated` if even the first code would exceed the budget).
6. `unclosed_client` when any client has `capture_complete is False`, `build_status == 'built'`, `diagnostics == []`, and contiguous raw coverage.
7. `host_gap` when `document['clients']` is non-empty, `document['diagnostics_truncated'] is False`, and every client has `capture_complete is True`.
8. For `unit['mode'] == 'single-action-v2'` only, when `document['clients'] == []` and `document['diagnostics_truncated'] is False` (mutually exclusive first-failing reason, in this exact order): `stage_requires_clients` (`record.get('stage') != 'read'`), `v2_capture_unverified` (`unit['item']` or `record.get('configuration')` is not a non-empty string, or the `read` capture summary is absent, not clean, has invalid client IDs, or had a duplicate existing row), `read_not_all_no_delivery` (`read` repeats are not all `not_applicable_no_delivery` with null `client_id` and empty `statistics`), `v2_upstream_action_unverified` (upstream `action` capture summary is absent, has mismatched `(item, configuration, 'action')`, is not clean, has invalid client IDs, or had a duplicate existing row), `upstream_action_had_delivery_or_incomplete` (upstream `action` repeats are not all `required` terminal `error` with non-null `requested`, no persisted delivery, and valid error), or `unexpected_existing_rows` (verified `native_existing` rows exist for this `read` pod).
9. `unspecified` fallback if no token above matched (ensures the reason list is never empty).

No pod name, job name, namespace name, host name, IP address, or free-text error message may appear in `boundary`. Every token is either a fixed literal above or a diagnostic code already validated by `archive_native_monitoring.index()` against `r'[a-z][a-z0-9_]{0,127}'`.

### Dispatch budget

Dispatch budget: none

## Requirements

- **R1 (Raise native metric tuple limit to `4000`):** WHEN `KafkaNativeMetricState` admits tuples for any `kafka.librdkafka.*` metric and when `AddParchwellTelemetry` configures the `"kafka.librdkafka.*"` `MetricStreamConfiguration` view, THEN both enforce `4000` distinct tuples per metric (up from `2000`), admitting up to `4000` tuples without `admission_limit` or `otel.metric.overflow` and rejecting the `4001`st distinct tuple with `admission_limit` without advancing counter baselines.
- **R2 (Separate OTel projection diagnostics from raw-capture completeness in `KafkaNativeMonitoringCoordinator`):** WHEN `KafkaNativeMonitoringCoordinator.Process(Work)` records `client.State.Diagnostics` containing `"admission_limit"` or `"counter_reset"`, THEN those codes are appended to `client.Diagnostics` under the shared `MaxDiagnostics = 128` cap without setting `_gap` or `client.Gap`, so `client.CaptureComplete` and top-level `capture_complete` remain `true` when raw capture and lifecycle completion succeeded. WHEN adding such a diagnostic would exceed `MaxDiagnostics = 128`, THEN `_truncated`, `_gap`, and `client.Gap` are all set to `true` (`diagnostics_truncated: true`, `capture_complete: false`). WHEN any non-projection diagnostic or capture/identity/parser/host error occurs (alone or alongside `"admission_limit"` / `"counter_reset"`), THEN `_gap` and `client.Gap` are set to `true` (`capture_complete: false`).
- **R3 (Validate OTel projection diagnostics on complete clients in `archive_native_monitoring.py`):** WHEN `archive_native_monitoring.index()` validates a client with `client['capture_complete'] is True`, THEN it accepts `client['diagnostics']` only when `set(client['diagnostics']).issubset({'admission_limit', 'counter_reset'})` and (if non-empty) `client['report_count'] >= 1`, while continuing to require `client['build_status'] == 'built'` and contiguous `1..client['report_count']` coverage. WHEN a `capture_complete: true` client has any other diagnostic code (alone or combined with `'admission_limit'`/`'counter_reset'`) or has non-empty diagnostics with `report_count == 0`, THEN `archive_native_monitoring.index()` raises `ValueError('complete client')`.
- **R4 (Independent V2 capture summary in `check_v2_actor_logs`):** WHEN `check_v2_actor_logs` validates a `single-action-v2` unit's `collection-status.json` and stdout `PARCHWELL_PROBE_V2_REGISTRATION` / `PARCHWELL_PROBE_V2_CAPTURE` lines, THEN it records an independent per-job summary on the collector (guarding storage so minimal stub collectors such as `test_v2_actor_error_limit_follows_the_unit_item` do not fail) capturing `(item, configuration, stage)`, clean-completion state, per-repeat `client_id` binding validity, duplicate-existing-row flag, all-no-delivery `read` state, and all-error-without-delivery `action` state. WHEN `check_v2_actor_logs` rejects a unit for any missing, truncated, malformed, mismatched, or credential-bearing log or `collection-status.json`, THEN no verified summary is recorded for that `job`.
- **R5 (V2 client ID binding):** WHEN a `single-action-v2` repeat has `admission == 'required'`, THEN per-repeat `client_id` binding is valid only if `slot['client_id'] == f"{pod}-r{slot['repeat']}"`, and for every repeat with `admission != 'required'`, `slot['client_id'] is None`. WHEN any repeat violates this binding, THEN zero-client acceptance cannot succeed for that Job or for a downstream `read` Job depending on it.
- **R6 (Accept zero-client `single-action-v2` `read` Job when upstream `action` had no delivery):** WHEN `collect_native_monitoring` inspects a `single-action-v2` `read` Job whose verified `index.json` has `capture_complete is False`, `clients == []`, and `diagnostics_truncated is False`, AND all zero-client conditions in `## External contracts` hold (including verified clean `read` capture with all 5 repeats `not_applicable_no_delivery`, verified clean upstream `action` capture with all 5 repeats `required` terminal `error` with non-null `requested`, no persisted delivery, and valid error, and zero verified `native_existing` rows for the `read` pod), THEN `collect_native_monitoring` records no `monitoring_incomplete` gap for that unit and leaves the verified `index.json` object in the manifest.
- **R7 (Reject zero-client Jobs that should have created a client or lack verified upstream proof):** WHEN `collect_native_monitoring` inspects an `index.json` with `capture_complete is False` and `clients == []` for any non-V2 unit, any `single-action-v2` stage other than `read` (including `action`, `seed`, `seedread`, `limit`, `nativejwt`, `nativeimds`, `nativeimdsnode`), any `read` Job whose upstream `action` had at least one persisted delivery (including a malformed repeat with `requested: None` and persisted `delivery`), non-error, or unverified repeat, any `read` Job with `not_attempted_dependency` or `required` or non-empty `statistics` on any repeat, any `read` Job with `diagnostics_truncated is True` or failed cleanup or `handler_exit_code != 0` or empty `item`/`configuration`, or any `read` Job with verified `native_existing` rows, THEN `collect_native_monitoring` records `monitoring_incomplete` with `boundary` naming `no_clients` and the exact failing reason token from `## External contracts`.
- **R8 (Reject lost, truncated, unverified, or incomplete monitoring):** WHEN `collect_native_monitoring` inspects any `index.json` with `capture_complete is False` that does not satisfy R6, or when any `raw_chunk` download/hash/row validation or `existing_capture` binding/coverage check fails (even on a `capture_complete: true` index), THEN `collect_native_monitoring` records the corresponding gap(s) and the archive receipt has `archive_complete: false` and `completion: null`.
- **R9 (Actionable bounded gap `boundary` for all remaining `capture_complete: false` gaps):** WHEN `collect_native_monitoring` records `monitoring_incomplete` for `not document['capture_complete']` on any mode (ordinary, consumer, legacy `single-action`, `idle-observation`, or `single-action-v2`), THEN `gap['boundary']` follows the `native capture incomplete: <tokens>` grammar in `## External contracts`, uses ASCII tokens only, contains no private identifiers, and is at most `1024` UTF-8 bytes (strictly within `validate_gaps`'s 2048-byte bound even with 128 maximum-length diagnostic codes).
- **R10 (Renew verifier mutation runtime qualification):** WHEN the 3 `src/Parchwell.Kafka/` shared mutation inputs are modified, THEN `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` is renewed via `c5_runtime.py renew` with a basis citing Hari's approval of this plan on issue #1199, keeping `budget_seconds: 4500` unchanged, and passing both `c5_runtime.py check --base origin/main --head HEAD` and `scripts/mutation-gate-inputs.py check`.
- **R11 (Operational contract documentation updated):** WHEN `docs/operations/archive-smoke.md` is updated under `## Phase evidence retention`, THEN it documents the `4000`-tuple metric limit, separation of `admission_limit`/`counter_reset` OTel projection diagnostics from raw capture completeness in `index.json` and `archive_native_monitoring.py`, the `single-action-v2` zero-client `read` rule, the fail-closed conditions that keep a gap, and the `native capture incomplete: <reasons>` boundary format, passing `npm run test:docs` and `npm run check:docs` with zero new warnings.

## Invariants and safety rules

- **Hard safety rules 1-12 (`AGENTS.md`):** No Terraform apply/destroy (rules 1-2); no Azure credentials or Azure dispatch (rules 3, 8, 9; Acceptance criterion 8); no secrets, keys, connection strings, tenant IDs, or subscription IDs committed (rule 7); no unmeasured numbers (rule 11); untrusted authors treated as data only (rule 12).
- **Verdict integrity (`AGENTS.md`, Acceptance criteria 6 and 7):** Neither the publication-hold rule (`ADR-020`, `archive_pack.py`, `verify_controls`) nor any published file under `results/`, `scenarios/`, or `docs/operations/evidence/` is weakened or edited.
- **Public API documentation (`docs/engineering/dotnet.md`):** No new public member is added to `Parchwell.Kafka`; existing public XML documentation remains accurate.
- **Privacy invariant (`ADR-006`, `ADR-012`, `ADR-019`, `ADR-020`):** Public `archive-receipt.json` `gaps[*].boundary` strings contain only static reason tokens and regex-validated diagnostic code identifiers (`[a-z][a-z0-9_]{0,127}`), never pod names, namespace names, IP addresses, credentials, or raw error prose.
- **Applicable ADRs (`docs/adr/review-map.md` for all 12 changed files):**
  - `ADR-001` (document key format), `ADR-002` (fixed partition counts), `ADR-003` (Entra workload identities, local auth disabled), `ADR-004` (private VNet/peered clients), `ADR-005` (no exactly-once claim), `ADR-006` (Entra-only blob access over private endpoint), `ADR-007` (Managed Prometheus deferred; Application Insights / OTel stays on the existing pipeline), `ADR-008` (node-pool isolation), `ADR-010` (shared DNS zones as data sources), `ADR-011` (pinned Terraform modules): preserved; raising `CardinalityLimit` from `2000` to `4000` stays within the existing Azure Monitor OpenTelemetry view (`ParchwellTelemetryServiceCollectionExtensions.cs` line 86) with no new exporter or backend.
  - `ADR-012` (in-memory callback buffering, no blocking/network work in Kafka callbacks) and `ADR-019` (no new content check added to `Parchwell.LoadGen`): preserved; all `Parchwell.Kafka` changes run inside the background channel worker (`Process(Work)`) and `KafkaNativeMetricState`, with zero change to callback hot paths or `Parchwell.LoadGen`.
  - `ADR-013` (verifier `auto.offset.reset=error`), `ADR-014` (`expected.yaml` post-run only), `ADR-015` (no preview features), `ADR-016` (nothing in `results/` cites offline rehearsal), `ADR-017` (`backoffLimit: 0`, `restartPolicy: Never`): unaffected; no verifier logic, scenario prediction, or chart change.
  - `ADR-018` (Codex review on head commit): honored in implementation PR review.
  - `ADR-020` (no CLI/K8s API in production .NET code; archive gap holds publication): preserved; no process/CLI/K8s calls added and no archive gap is relaxed for missing or unverified evidence.
  - `ADR-021` (B10-only exceptions), `ADR-022` (consumer-item exceptions keeping other scenarios unchanged), `ADR-023` (`parchwell-scenarios` admits only `main`), `ADR-024` (K03 producer-subject exceptions): preserved; zero-client `read` acceptance applies strictly to `single-action-v2`, and `ObserveExisting` (legacy bridge used by B10/ordinary `LoadGen`) is unchanged.

### Limits on recorded evidence

- **OTel tuple admission limit (`KafkaNativeMetricState.cs` lines 13, 149-154; `ParchwellTelemetryServiceCollectionExtensions.cs` line 86):** unit is distinct `(Identity, NativeName, NativeType, Broker, BrokerAddress, Topic, Partition, Request, State)` tuples per metric name; trigger raised from `> 2000` to `> 4000` (`4001`st tuple); reset window is process lifetime (pod-wide singleton `KafkaStatisticsMetrics`); writers are all native clients built in the pod. Observed demand in connected 5-repeat `single-action-v2` runs (`52947705609`, `53138957306`, `53168397515`: 16 learned brokers x 27 producer keys = `2160` tuples; 16-17 brokers x 28 consumer keys = `2240-2380` tuples) sits well below `4000`. If an extreme future run ever exceeds `4000` tuples, raw statistics retention (`KafkaNativeMonitoringCapture.cs` lines 203-224 before `client.State.Record` at line 242) and `index.json` raw completeness still survive while `admission_limit` is recorded visibly in `client.Diagnostics` (covered by T1, T2, T3, T4).
- **Per-pod diagnostic cap (`KafkaNativeMonitoringCapture.cs` lines 71, 170; `archive_native_monitoring.py` line 11):** `MaxDiagnostics = 128`. Recording `admission_limit` or `counter_reset` respects this shared cap; exceeding `128` sets `_truncated = true`, `_gap = true`, `client.Gap = true`, keeping `capture_complete: false` (covered by T3).
- **Gap `boundary` byte limit (`archive.py` line 410):** unit is UTF-8 bytes of `gap['boundary']`; trigger is `> 2048` bytes; effect is raising `InvalidArchiveConfig`. The formatter caps `boundary` at `1024` UTF-8 bytes with `+truncated` (proved maximum `<= 1024 < 2048`; covered by T9).
- **Native index bounds (`archive_native_monitoring.py` lines 6-11):** `MAX_INDEX = 1048576`, `MAX_REPORT = 1048576`, `MAX_RAW = 134217728`, `MAX_REFS = 4096`, `MAX_CLIENTS = 32`, `MAX_DIAGNOSTICS = 128` remain unchanged and enforced.

## Test map

| ID | Requirements | Location & required test behavior / boundary conditions | One wrong implementation that must fail this test |
|---|---|---|---|
| T1 | R1 | `tests/Parchwell.Kafka.Tests/Statistics/KafkaNativeMetricStateTests.cs`: update `Given_TupleLimit_When_AReportOverflows_Then_NoCounterBaselineIsAdvanced` to admit `4000` distinct tuples with `state.IsComplete == true`, then reject the `4001`st tuple with `admission_limit` without advancing the counter baseline. | Leaving `MaxTuples = 2000` or advancing counter state on the overflowing `4001`st report. |
| T2 | R1 | `tests/Parchwell.Kafka.Tests/Statistics/KafkaNativeMetricSdkTests.cs`: update `Given_PointCapacity_When_AnExcessTupleArrives_Then_ExistingSdkPointsRemainAndGapIsSticky` to emit `4000` distinct `kafka.librdkafka.broker.req` tuples through `TelemetryTestPipeline`, asserting `4000` points exported with zero `otel.metric.overflow`, and `4001`st triggers `admission_limit` while preserving existing points. Add a test exercising 5 producer lifetimes x 16 brokers x 27 request keys (`2160` tuples) asserting `IsComplete == true` on all 5 lifetimes and `2160` exported points with zero `admission_limit` and zero `otel.metric.overflow`. | Raising `MaxTuples` to `4000` while forgetting to raise `CardinalityLimit = 4000` in `ParchwellTelemetryServiceCollectionExtensions.cs` (causing `otel.metric.overflow` after 2000 points). |
| T3 | R2 | `tests/Parchwell.Kafka.Tests/Statistics/KafkaNativeMonitoringCaptureTests.cs`: add tests proving: (a) a built, closed client that retains raw reports and triggers `counter_reset` (e.g. `tx: 5` then `tx: 2`) or `admission_limit` produces `client.capture_complete == true`, top-level `capture_complete == true`, and records `["counter_reset"]` (or `["admission_limit"]`) in `client.diagnostics`; (b) `counter_reset` combined with any real failure (`raw_limit`, `invalid_reference`, `invalid_native_identity`, `invalid_projection`, `unknown_request`, `incomplete_lifetime`) produces `client.capture_complete == false` and top-level `capture_complete == false`; (c) triggering `MaxDiagnostics = 128` overflow via projection diagnostics sets `diagnostics_truncated == true` and `capture_complete == false`; (d) `clients == []` remains `capture_complete == false`. | Suppressing `_gap` for all `client.State.Diagnostics` (including `invalid_projection` or `unknown_request`), omitting `counter_reset` from `client.diagnostics`, or forgetting to set `_gap = true` on `MaxDiagnostics` overflow. |
| T4 | R3 | `infra/scripts/phase/tests/test_archive_native_monitoring.py`: unit tests on `archive_native_monitoring.index()` proving: (a) `capture_complete: true` client with `build_status: 'built'`, `report_count: 1`, contiguous raw coverage, and `diagnostics` equal to `['counter_reset']`, `['admission_limit']`, or `['admission_limit', 'counter_reset']` is accepted; (b) `capture_complete: true` with `report_count: 0` and `diagnostics: ['counter_reset']` raises `ValueError`; (c) `capture_complete: true` with `diagnostics: ['raw_limit']`, `['unknown_request']`, or `['counter_reset', 'queue_overflow']` raises `ValueError`; (d) `capture_complete: true` with `clients: []` or `diagnostics_truncated: true` still raises `ValueError`. | Allowing any non-empty `diagnostics` on a `capture_complete: true` client without restricting to `{'admission_limit', 'counter_reset'}` and `report_count >= 1`. |
| T5 | R4, R5, R6 | `infra/scripts/phase/tests/test_archive_inventory_integration.py`: full `probe-batch-3` (`A05` / `A06`) integration fixture where all 5 `action` repeats end in valid `error` with non-null `requested` and no persisted delivery, `read` has all 5 repeats `not_applicable_no_delivery`, `read`'s `index.json` has `clients: []`, `capture_complete: false`, `diagnostics_truncated: false`, and zero `native_existing` rows -> archive exits `0`, `receipt['archive_complete'] is True`, `receipt['completion']` is verified, `manifest['gaps'] == []`. | Always emitting `monitoring_incomplete` when `not document['capture_complete']`, or checking `stage == 'read'` without verifying the capture summaries. |
| T6 | R4, R5, R7 | `infra/scripts/phase/tests/test_archive_inventory_integration.py`: negative matrix for zero-client `index.json` (`clients: []`, `capture_complete: false`): (a) V2 `action` stage -> `boundary == 'native capture incomplete: no_clients, stage_requires_clients'`; (b) V2 `read` where 1 of 5 upstream `action` repeats had a persisted delivery (including malformed `requested: None` with persisted `delivery`) -> `boundary == 'native capture incomplete: no_clients, upstream_action_had_delivery_or_incomplete'`; (c) V2 `read` where upstream `action` had `handler_exit_code: 1` or missing stdout log -> `v2_upstream_action_unverified`; (d) V2 `read` where repeat 5 has `not_attempted_dependency` -> `read_not_all_no_delivery`; (e) V2 `read` with `diagnostics_truncated: true` -> both `diagnostics_truncated` and `monitoring_incomplete` with exact `boundary == 'native capture incomplete: no_clients, diagnostics_truncated'`; (f) V2 `read` with verified `native_existing` row -> `unexpected_existing_rows` + existing coverage gap; (g) V2 `read` with empty `item` or `configuration` -> `no_clients, v2_capture_unverified`; (h) V2 `read` where upstream `action` had mismatched `slot['client_id']` -> `v2_upstream_action_unverified`; (i) non-V2 `loadgen` or legacy `single-action` zero-client -> `boundary == 'native capture incomplete: no_clients'`. Every case exits `1`, `archive_complete is False`, `completion is None`. | Accepting `stage == 'read'` with `clients == []` based solely on `read`'s own capture without checking the independent upstream `action` capture, or accepting `requested: None` with a persisted `delivery`. |
| T7 | R3, R8 | `infra/scripts/phase/tests/test_archive_inventory_integration.py`: full `probe-batch-3` integration fixtures proving: (a) 5-client `action` with `raw_chunk` + `existing_capture` refs, `capture_complete: true`, and `diagnostics: ['counter_reset']` on all 5 clients -> exits `0`, `receipt['archive_complete'] is True`, all 5 `raw_chunk` blobs verified; (b) corrupt `raw_chunk` SHA-256 or mismatched `existing_capture` hash on that same `capture_complete: true` index -> exits `1`, `archive_complete is False`, `completion is None`; (c) `capture_complete: false` non-empty-client index (for `raw_limit`, `incomplete_raw_coverage`, `build_failed`, `unclosed_client`, `host_gap`, or `diagnostics_truncated`) -> exits `1`, `archive_complete is False`, with exact expected `native capture incomplete: <tokens>` boundary. | Skipping `raw_chunk` or `existing_capture` cryptographic verification on a `capture_complete: true` index with `diagnostics: ['counter_reset']`, or accepting a non-empty-client `capture_complete: false` index without a gap. |
| T8 | R4, R8 | Existing `test_v2_actor_error_limit_follows_the_unit_item`, `test_batch_3_namespace_records_are_archived`, `test_native_monitoring_chunks_and_complete_flag`, `test_native_existing_source_requires_exact_coverage`, `test_native_index_and_chunk_fail_closed`, and `test_archive_pack.py` all continue to pass unchanged. | Writing unconditionally to an attribute absent on minimal stub collectors, breaking `test_v2_actor_error_limit_follows_the_unit_item` or `AdapterTests`. |
| T9 | R9 | `infra/scripts/phase/tests/test_archive_native_monitoring.py`: incomplete index with `128` distinct 100-character diagnostic codes -> `collect_native_monitoring` produces a `monitoring_incomplete` gap whose `boundary` passes `validate_gaps([gap])`, is `<= 1024` UTF-8 bytes, is ASCII-only, ends with `+truncated` inside `client_diagnostics=...`, and never raises `InvalidArchiveConfig`. | Joining all `client['diagnostics']` codes without a length cap, causing `validate_gaps` to raise `InvalidArchiveConfig`. |
| T10 | R10 | `c5_runtime.py check --base origin/main --head HEAD --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`, `scripts/mutation-gate-inputs.py check --base origin/main --head HEAD`, and `python3 -m unittest discover -s tests/Parchwell.Verifier.Tests/Mutation -p 'test_c5_*.py'` all pass. | Editing `src/Parchwell.Kafka/` without renewing `c5-runtime-qualification.json`, or raising `budget_seconds` above `4500`. |

## Deployment assumptions

- **Offline verification of all 15 gaps and `librdkafka` / OpenTelemetry behavior:** Verified empirically against all 17 `single-action-v2` `native_monitoring_index` objects across A05 (`52947705609`, 2026-12-31), D01/D03 (`53138957306`, 2027-01-01), and A06 (`53168397515`, 2027-01-01), against `main` source (`09d64014e473e1fbeebf892c72148a7ff8cb36b1`), against pinned `librdkafka` `v2.16.0` `src/rdkafka.c`, via local `Confluent.Kafka` `2.16.0` reproduction (2027-01-02), and against pinned OpenTelemetry SDK `1.19.1` `OpenTelemetry.xml` (`net10.0`).
- **Unmeasured shared-input mutation runtime risk (listed in `## Open questions for Hari`, Q2):** Renewing `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` across the 3 edited `src/Parchwell.Kafka/` files (`KafkaNativeMetricState.cs`, `KafkaNativeMonitoringCapture.cs`, `ParchwellTelemetryServiceCollectionExtensions.cs`) retains the existing shard timing estimates (`budget_seconds: 4500`) without re-measuring shard runtimes pre-merge. This named risk requires Hari's explicit acceptance in his `## Approval` and is resolved post-merge by the deferred mutation acceptance run on `main` (`## Deferred work`).
- **Live Azure Monitor ingestion of up to `4000` tuples per metric (listed in `## Open questions for Hari`, Q2):** Offline tests exercise the real OpenTelemetry `1.19.1` SDK pipeline (`TelemetryTestPipeline` in `KafkaNativeMetricSdkTests`) up to `4000` tuples, not live Application Insights ingestion. No Azure run is started for issue #1199 (Acceptance criterion 8); live telemetry export is observed on the next separately authorized Azure run.

## Deferred work

- **Post-merge verifier mutation acceptance run on `main`:**
  - **Evidence:** The 3 edited files under `src/Parchwell.Kafka/` are listed in `shared_inputs` in `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` (`c5_runtime.py` shared mutation inputs).
  - **Verdict path and why deferral is permitted:** On the verdict path for future verdicts; under `docs/agents/factory-scenarios.md` "Evidence pack", mutation acceptance for a mutation-input change runs on `main` after the change merges (never pre-merge on a pull request branch).
  - **Responsible session or successor action:** Control session or Hari after the implementation pull request merges to `main`.
  - **Execution stage and prerequisites:** Post-merge on `main`, after pre-merge `c5_runtime.py check` and `scripts/mutation-gate-inputs.py check` pass on the pull request.
  - **Applicable workload bound and exhaustion action:** One full `.github/workflows/verifier-c5-mutation.yml` run (`suite: fast`, 80 shards, 4,200 s campaign limit, up to 4 failed-job reruns / attempt 5 max per `docs/operations/verifier-mutation.md`) or an eligible `.github/workflows/verifier-c5-mutation-scoped.yml` run (with the weekly full sweep under `docs/agents/factory-scenarios.md`); if the run fails or is incomplete, open a fix issue and hold verdict publication.
  - **Completion evidence:** Passing `summary.json` naming a `main` commit whose history includes the merge commit, with `measurement_complete: true` and `break_passed: true`, plus `c5_campaign.py terminal` report for full runs.
  - **Gate it blocks:** Evidence-pack publication for any subsequent verdict (`docs/agents/factory-scenarios.md` "Evidence pack").

## Acceptance commands

1. .NET `Parchwell.Kafka.Tests` verification:
   - On Linux:
     ```sh
     ./scripts/verify-dotnet.sh --project Parchwell.Kafka.Tests
     ```
   - On macOS (partial Mac run per `docs/agents/session-rules.md` rule 13, not the CI gate):
     ```sh
     ./scripts/mac-checks.sh --project Parchwell.Kafka.Tests
     ```
   Expected evidence: build passes with zero warnings, all existing and new tests in `Parchwell.Kafka.Tests` pass (exit `0`).
2. Direct Python native-monitoring and pack unit tests (runs on both macOS and Linux):
   ```sh
   python3 -m unittest discover -s infra/scripts/phase/tests -p 'test_archive_native_monitoring.py' -v
   python3 -m unittest discover -s infra/scripts/phase/tests -p 'test_archive_pack.py' -v
   ```
   Expected evidence: all existing and new tests pass (`OK`, exit `0`).
3. Full phase and lifecycle offline suite:
   - On Linux (CI and container):
     ```sh
     python3 infra/scripts/lifecycle/command.py 600 -- python3 -m unittest discover -s infra/scripts/tests -p 'test_*.py'
     ```
   - On macOS (because `test_archive_inventory_integration.py` and six sibling archive test modules exit early on macOS with a pointer to `mac-checks.sh`):
     ```sh
     ./scripts/mac-checks.sh --python infra/scripts/tests/test_phase_bridge.py
     ```
   Expected evidence: on Linux, all discovered tests under `infra/scripts/tests/` and `infra/scripts/phase/tests/` pass (`OK`, exit `0`); on macOS, `--python infra/scripts/tests/test_phase_bridge.py` passes all discovered tests under `infra/scripts/phase/tests/` (`OK`, exit `0`), cited as a partial Mac run per `docs/agents/session-rules.md` rule 13 (not as the CI gate).
4. Verifier mutation qualification renewal, check, and Gate G3:
   ```sh
   python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py renew --head HEAD --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json --basis "<basis citing Hari approval on #1199>"
   python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --base origin/main --head HEAD --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json
   python3 -I scripts/mutation-gate-inputs.py check --base origin/main --head HEAD
   python3 -m unittest discover -s tests/Parchwell.Verifier.Tests/Mutation -p 'test_c5_*.py'
   ```
   Expected evidence: `c5_runtime.py check` exits `0` with qualified status listing only the 3 renewed `src/Parchwell.Kafka/` paths, `mutation-gate-inputs.py` prints `mutation-gate-inputs: pass` (exit `0`), and `test_c5_*.py` passes (`OK`, exit `0`).
5. Documentation checks:
   ```sh
   npm run test:docs && npm run check:docs
   ```
   Expected evidence: exit `0`, zero errors, zero warnings on `docs/operations/archive-smoke.md`.
6. Scope and Gate G6 file-list check:
   ```sh
   git diff --name-only origin/main...HEAD
   ```
   Expected evidence: output contains only the 12 planned files listed in `## Scope` and `## Reading list` `change` entries (no files under `src/Parchwell.LoadGen/`, `src/Parchwell.Verifier/`, `results/`, `scenarios/`, `docs/operations/evidence/`, `.github/workflows/`, or `scripts/`).

## Plan-check questions

- **(a) Steps scaling with an unknown number:** None. Every `single-action-v2` Job has a fixed count of 5 repeats (`infra/scripts/phase/probe_v2.py` line 667), native-monitoring index bounds are fixed at `MAX_REFS = 4096`, `MAX_CLIENTS = 32`, `MAX_DIAGNOSTICS = 128` (`infra/scripts/phase/archive_native_monitoring.py` lines 9-11), `MaxTuples` and `CardinalityLimit` are fixed at `4000`, and `boundary` formatting is capped at `1024` UTF-8 bytes (`validate_gaps` caps `gaps` at 100 entries and `boundary` at 2048 bytes, `infra/scripts/phase/archive.py` lines 405-410).
- **(b) Stricter or broader than authority:** Matches issue #1199's `Outcome`, `Acceptance criteria`, and Hari's [decision 8308815157](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1199#issuecomment-8308815157) selecting Option B. Zero-client `read` acceptance is scoped to `single-action-v2` (matching the issue's `Outcome` for single-action runs) because only `single-action-v2` produces the independently verified stdout capture (`check_v2_actor_logs`). Separating `admission_limit`/`counter_reset` from raw-capture completeness in `KafkaNativeMonitoringCapture.cs` and `archive_native_monitoring.py` and raising `MaxTuples`/`CardinalityLimit` to `4000` fix Causes B and C cleanly at the source while preserving fail-closed behaviour for every raw-capture, identity, parser, truncation, and host failure across all scenarios. Amending `#494 decision 6926572789` and accepting the shared-input qualification renewal risk are explicitly surfaced in `## Open questions for Hari` (Q1 and Q2) for Hari's `## Approval`.
- **(c) External dependencies not on `main` or in the PR:** None for tests or offline checks. All empirical claims about A05, D01/D03, and A06 were verified directly against unexpired GitHub Actions artifacts (`52947705609`, `53138957306`, `53168397515`), `main` source (`09d64014e473e1fbeebf892c72148a7ff8cb36b1`), pinned `librdkafka` `v2.16.0` `src/rdkafka.c`, local `Confluent.Kafka` `2.16.0` execution, and pinned OpenTelemetry SDK `1.19.1` `OpenTelemetry.xml` (`net10.0`). Post-merge mutation acceptance and live Application Insights ingestion are explicitly documented under `## Deferred work` and `## Deployment assumptions`.
- **(d) Routes the plan depends on (verified on `main` at `09d64014e473e1fbeebf892c72148a7ff8cb36b1`):**
  1. `.NET verification` `scope-gate` (`.github/workflows/dotnet-verification.yml` line 39 -> `scripts/docs-skip-gate.py` lines 136-166): classifies the PR as non-docs-only because `.cs` and `.py` files change, so full verification runs.
  2. `.NET verification` `dotnet-tests` matrix (`.github/workflows/dotnet-verification.yml` lines 62-64, 100 -> `scripts/verify-dotnet.sh` lines 1-45): runs `Parchwell.Kafka.Tests` (and all sibling test projects, including `Parchwell.ArchitectureTests`, `Parchwell.LoadGen.Tests`, and `Parchwell.Verifier.Tests`). Accepts via R1-R2 and T1-T3 (and no `LoadGen`/`Verifier` test expects `capture_complete: false` for `counter_reset` or `admission_limit`).
  3. `.NET verification` `Lifecycle verification` (`.github/workflows/dotnet-verification.yml` lines 473, 481 -> `infra/scripts/tests/test_phase_bridge.py` lines 1-9 discovering `infra/scripts/phase/tests/test_*.py`, and `infra/scripts/lifecycle/check-offline.sh` lines 515-525): accepts via R3-R9 and T4-T9 while preserving stub-collector compatibility.
  4. `.NET verification` `mutation-qualification` (`.github/workflows/dotnet-verification.yml` lines 231-245 -> `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py` lines 1-40): accepts once `c5-runtime-qualification.json` is renewed via `c5_runtime.py renew` (R10, T10).
  5. `.NET verification` Gates G2-G7, Azure trigger gate, and startup read budgets (`.github/workflows/dotnet-verification.yml` lines 159-195, 264-301, 327, 384-385):
     - G4 (`.github/workflows/dotnet-verification.yml` line 191 -> `scripts/build-file-gate.py` lines 8-13): checks `*.csproj`, `*.sln*`, `packages*.lock.json` only; accepts (no build file changed).
     - G3 (`.github/workflows/dotnet-verification.yml` lines 270, 272 -> `scripts/mutation-gate-inputs.py` lines 1-48): accepts `c5-runtime-qualification.json` renewal because `budget_seconds` stays `4500` (not raised) and `stryker-c5-config.json` / `c5-fast-suite-excluded.json` / Verifier `.csproj` are untouched (R10, T10).
     - G2 (`.github/workflows/dotnet-verification.yml` line 277 -> `scripts/check-verifier-tests.py` lines 1-30): checks `tests/Parchwell.Verifier*/` test files; `c5-runtime-qualification.json` is a JSON data file governed by G3, not a test source weakening under G2 (confirmed by `c5-runtime-qualification.json` renewals under issue #1133).
     - G5 (`.github/workflows/dotnet-verification.yml` line 281 -> `scripts/check-tests.py` lines 66-80): **active on `tests/Parchwell.Kafka.Tests/`**. Updating the two existing `2000`-tuple boundary tests (`KafkaNativeMetricStateTests.cs` line 157 and `KafkaNativeMetricSdkTests.cs` lines 123-145) to `4000` modifies existing assertions/fixtures and will cause G5 to emit `ROUTED-TO-HARI` on the PR, routing merge acceptance to Hari's head-commit approval on the PR (`docs/agents/factory-merge-autonomy.md` "Gate routing"). This is expected and planned.
     - G6 (`.github/workflows/dotnet-verification.yml` line 285 -> `scripts/plan-scope-gate.py` lines 7-20): **active because `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` is an admitted `A2` path** (`docs/agents/factory-merge-autonomy.md` lines 64-73). Accepts once the PR links this approved plan revision (`**Approved plan/specification:**`), changes only the 12 files listed in `reading-list` `change` entries, carries valid Antigravity commit trailers, and completes Codex reviews on `merge_group`.
     - G7 (`.github/workflows/dotnet-verification.yml` line 299 -> `scripts/workflow-gate.py` lines 4-10), Azure trigger gate (line 327 -> `scripts/azure-trigger-gate.py` lines 1-25), and startup read budgets (line 385 -> `scripts/startup-bytes.py` lines 1-25, `docs/engineering/startup-budgets.md`): unaffected because neither `.github/workflows/` nor any startup-budgeted file changes.
  6. `docs-advisory` workflow (`.github/workflows/docs-advisory.yml` lines 19-23): runs `npm run test:docs` and `npm run check:docs`; accepts `docs/operations/archive-smoke.md` under R11 and Acceptance command 5.
  7. Runtime archive invocation (`infra/scripts/phase/phase.py` lines 315-340), evidence-pack control verification (`infra/scripts/phase/archive_pack.py` lines 67-131 -> `infra/scripts/phase/archive.py` `verify_controls` lines 1818-1838, `validate_gaps` lines 404-413), and post-merge mutation acceptance (`tests/Parchwell.Verifier.Tests/Mutation/c5_scoped.py` lines 354-415, `docs/agents/factory-scenarios.md` "Evidence pack"): accept because complete archives emit `gaps: []` and valid `archive-completion.json`, incomplete archives emit `archive_complete: false`, `completion: null`, and `validate_gaps`-compliant `gaps` (`<= 1024 <= 2048` bytes), and post-merge mutation acceptance runs on `main` (`## Deferred work`).
  8. Historical verdict reproduction scripts (`docs/operations/evidence/issue-1103-a05-verdict/make_results.py` line 261, `issue-1103-a06-verdict/make_results.py` line 296, `issue-1104-d01-verdict/make_results.py` line 334, `issue-1104-d03-verdict/make_results.py` line 228): read already-archived historical artifacts rather than live `archive.py` output; unaffected (Acceptance criterion 7).
- **(e) Sources of inputs to every check the plan defines:**
  1. `KafkaNativeMetricState.Admit` and `AddParchwellTelemetry` view (`src/Parchwell.Kafka/`): tuple limit `4000` is a compile-time constant in `KafkaNativeMetricState.cs` and `ParchwellTelemetryServiceCollectionExtensions.cs`, independent of runtime statistics payloads.
  2. `KafkaNativeMonitoringCoordinator.Process(Work)` projection-diagnostic classification (`KafkaNativeMonitoringCapture.cs`): allowed projection diagnostic set `{"admission_limit", "counter_reset"}` and `MaxDiagnostics = 128` are compile-time constants; `client.State.Diagnostics` comes from in-process `KafkaNativeMetricState` after raw report retention (`Process(Work)` lines 203-224).
  3. `archive_native_monitoring.index()` complete-client check (`archive_native_monitoring.py`): allowed diagnostic set `{'admission_limit', 'counter_reset'}`, `build_status == 'built'`, `report_count >= 1`, and contiguous `1..report_count` coverage are fixed constants/predicates in `archive_native_monitoring.py`, independent of `index.json`.
  4. `check_v2_actor_logs` per-job capture summary (`archive.py`): `(item, configuration, stage, job, pod, uid, role, run_id, source_commit)` come from frozen `phase.json`, `phase-status.json`, and `pods.json` (`archive.py` lines 2141-2182); `collection-status.json` and stdout `PARCHWELL_PROBE_V2_CAPTURE` pass existing closed-key, identity, `capture_shape`, ordering, and credential checks before recording; expected `client_id` pattern `f"{pod}-r{repeat}"` derives from `pods.json` and fixed repeat ordinals `1..5`, independent of `index.json`.
  5. Zero-client `single-action-v2` `read` acceptance in `collect_native_monitoring` (`archive.py`): `mode`, `stage`, `item`, `configuration`, `run`, and upstream `action` job name (`f"{run}-{item.lower()}-{configuration.lower()}-action"`) come from frozen phase/status metadata; `read` repeat outcomes, upstream `action` repeat outcomes (clean completion, valid client IDs, all 5 repeats `required`, `terminal`, non-null `requested`, `error`, no persisted `delivery`, valid `ProbeV2Inputs.ValidError`), and `native_existing` rows come from independent verified stdout captures, not from `index.json` or from `read`'s own stdout alone; `clients`, `capture_complete`, and `diagnostics_truncated` come from the `index.json` being judged.
  6. Actionable gap `boundary` formatter (`archive.py`): token table and `1024`-byte UTF-8 cap are fixed constants; diagnostic codes are read from `index.json` only after `archive_native_monitoring.index()` validates `r'[a-z][a-z0-9_]{0,127}'` and `MAX_DIAGNOSTICS = 128` (`archive_native_monitoring.py` lines 11, 51, 89).
- **(f) Moved startup-budgeted rule text:** `none`. None of the 12 planned files appears in any cell's `reads` list in `docs/engineering/startup-budgets.md` at `09d64014e473e1fbeebf892c72148a7ff8cb36b1`.

## Sources

### Repository files at `09d64014e473e1fbeebf892c72148a7ff8cb36b1`

- `src/Parchwell.Kafka/Statistics/KafkaNativeMetricState.cs` (lines 10-80, 100-171)
- `src/Parchwell.Kafka/Statistics/KafkaNativeMonitoringCapture.cs` (lines 35-45, 70-180, 198-250, 315-340)
- `src/Parchwell.Kafka/Statistics/KafkaNativeMetricCatalogue.cs` (lines 200-217)
- `src/Parchwell.Kafka/Statistics/KafkaNativeMetricParser.cs` (lines 1-60, 145-190)
- `src/Parchwell.Kafka/Telemetry/ParchwellTelemetryServiceCollectionExtensions.cs` (lines 80-95)
- `src/Parchwell.LoadGen/Common/Monitoring/NativeMonitoringHost.cs` (lines 15-94)
- `src/Parchwell.LoadGen/SingleActionV2/ProbeV2Host.cs` (lines 140-170)
- `src/Parchwell.LoadGen/SingleActionV2/ProbeV2Inputs.cs` (lines 10-65)
- `src/Parchwell.LoadGen/SingleActionV2/ProbeV2SessionFactory.cs` (lines 25-95)
- `src/Parchwell.LoadGen/SingleActionV2/ProbeV2Stage.cs` (lines 1-62)
- `src/Parchwell.LoadGen/SingleActionV2/ProbeV2Worker.cs` (lines 25-170)
- `tests/Parchwell.Kafka.Tests/Statistics/KafkaNativeMetricStateTests.cs` (lines 70-195)
- `tests/Parchwell.Kafka.Tests/Statistics/KafkaNativeMetricSdkTests.cs` (lines 45-159)
- `tests/Parchwell.Kafka.Tests/Statistics/KafkaNativeMonitoringCaptureTests.cs` (lines 1-115, 250-384)
- `tests/Parchwell.Kafka.Tests/Statistics/KafkaNativeMonitoringBoundsTests.cs` (lines 1-65, 135-165)
- `tests/Parchwell.Verifier.Tests/NativeMonitoring/VerifierNativeMonitoringTests.cs` (lines 80-125)
- `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py` (lines 1-40)
- `tests/Parchwell.Verifier.Tests/Mutation/c5_scoped.py` (lines 354-415)
- `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` (lines 1-20)
- `infra/scripts/phase/archive_native_monitoring.py` (lines 1-117)
- `infra/scripts/phase/archive.py` (lines 404-413, 1046-1065, 1818-1838, 2134-2222, 2378-2465, 2560-2665)
- `infra/scripts/phase/archive_nonledger.py` (lines 1-235)
- `infra/scripts/phase/archive_pack.py` (lines 67-131)
- `infra/scripts/phase/phase.py` (lines 315-340)
- `infra/scripts/phase/probe_v2.py` (lines 15-40, 420-430, 650-730)
- `infra/scripts/phase/registry.py` (lines 1-30)
- `infra/scripts/phase/tests/test_archive_native_monitoring.py` (lines 1-204)
- `infra/scripts/phase/tests/test_archive_inventory_integration.py` (lines 223-260, 625-760, 1110-1245)
- `infra/scripts/tests/test_phase_bridge.py` (lines 1-9)
- `infra/scripts/lifecycle/check-offline.sh` (lines 515-525)
- `infra/scripts/lifecycle/command.py` (lines 1-30)
- `docs/operations/archive-smoke.md` (lines 85-143)
- `docs/operations/telemetry.md` (lines 45-65)
- `docs/operations/verifier-mutation.md` (lines 1-55)
- `docs/operations/evidence/issue-1103-a05-verdict/make_results.py` (lines 255-270, 397-446)
- `docs/operations/evidence/issue-1103-a06-verdict/make_results.py` (lines 290-305, 475-520)
- `docs/operations/evidence/issue-1104-d01-verdict/make_results.py` (lines 328-342)
- `docs/operations/evidence/issue-1104-d03-verdict/make_results.py` (lines 220-235)
- `AGENTS.md` (lines 30-75)
- `docs/adr/ADR-020.md` (lines 1-41)
- `docs/adr/review-map.md` (lines 1-267)
- `docs/agents/antigravity.md` (lines 40-52)
- `docs/agents/factory.md` (lines 110-143)
- `docs/agents/factory-merge-autonomy.md` (lines 60-80)
- `docs/agents/factory-scenarios.md` (lines 1-39)
- `docs/engineering/dotnet.md` (lines 1-40)
- `docs/engineering/startup-budgets.md` (lines 1-40)
- `.github/workflows/dotnet-verification.yml` (lines 35-45, 60-110, 159-195, 231-245, 264-301, 325-335, 375-388, 470-485)
- `.github/workflows/docs-advisory.yml` (lines 1-23)
- `scripts/docs-skip-gate.py` (lines 1-35, 136-166)
- `scripts/verify-dotnet.sh` (lines 1-45)
- `scripts/check-tests.py` (lines 60-85)
- `scripts/check-verifier-tests.py` (lines 1-30)
- `scripts/mutation-gate-inputs.py` (lines 1-48)
- `scripts/build-file-gate.py` (lines 1-20)
- `scripts/plan-scope-gate.py` (lines 1-25)
- `scripts/workflow-gate.py` (lines 1-15)
- `scripts/azure-trigger-gate.py` (lines 1-25)
- `scripts/startup-bytes.py` (lines 1-25)
- `scripts/mac-checks.sh` (lines 340-375)

### Recorded GitHub Actions artifacts (read via `gh api`, 2027-01-02)

- A05 run `52947705609` (`2026-12-31`, commit `9dc28e553be36c8f218b8742608e7abb8c744851`): archive artifact `18328316707`, candidates artifact `18326824146`, pods artifact `18326759143`.
- D01/D03 run `53138957306` (`2027-01-01`, commit `06558ef42cfd1c1b9e189495db31e7f16d4ddfcd`): archive artifact `18405490578`, candidates artifact `18405255896`, pods artifact `18404423559`.
- A06 run `53168397515` (`2027-01-01`, commit `9162c07cd9f5e495638846c5af1f658560d592d4`): archive artifact `18415963294`, candidates artifact `18415329775`, pods artifact `18416602140`.

### External official documentation and verification (Plan rule 1)

- Pinned `librdkafka` `v2.16.0` `brokers.*.req.*` emission (`rd_kafka_stats_emit_broker_reqs`, 27 producer keys / 28 consumer keys): read via Python `urllib` from [confluentinc/librdkafka v2.16.0 `src/rdkafka.c`](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka.c#L1767-L1845) (read 2027-01-02) and independently verified locally on 2027-01-02 with pinned `Confluent.Kafka` `2.16.0` (`dotnet run` in scratch workspace).
- Pinned `librdkafka` `v2.16.0` KIP-1102 re-bootstrap broker replacement and counter zeroing (`metadata.recovery.strategy=rebootstrap`, `rd_kafka_rebootstrap`): read via Python `urllib` from [confluentinc/librdkafka v2.16.0 `src/rdkafka.c`](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka.c#L2260-L2295) (read 2027-01-02) and locally reproduced on 2027-01-02 with pinned `Confluent.Kafka` `2.16.0` against `192.0.2.1:9093` (observed `LOG [REBOOTSTRAP]: Starting re-bootstrap sequence`, `Decommissioning 1 broker(s): re-bootstrap`, `Added new broker with NodeId -1`, `connects` dropping `1 -> 0`, and `wakeups` dropping `4 -> 0`).
- Pinned OpenTelemetry .NET SDK `1.19.1` `MetricStreamConfiguration.CardinalityLimit`: verified directly from the restored package XML documentation (`OpenTelemetry.xml`, `net10.0`, read 2027-01-02), which specifies `CardinalityLimit` as any positive integer defining the maximum number of unique dimension combinations allowed for the metric managed by the view (defaulting to `2000` when unset; [OpenTelemetry Metrics SDK specification](https://github.com/open-telemetry/opentelemetry-specification/blob/main/specification/metrics/sdk.md#cardinality-limits)).

## Reading list

```reading-list
base 09d64014e473e1fbeebf892c72148a7ff8cb36b1
change src/Parchwell.Kafka/Statistics/KafkaNativeMetricState.cs
change src/Parchwell.Kafka/Statistics/KafkaNativeMonitoringCapture.cs
change src/Parchwell.Kafka/Telemetry/ParchwellTelemetryServiceCollectionExtensions.cs
change tests/Parchwell.Kafka.Tests/Statistics/KafkaNativeMetricStateTests.cs
change tests/Parchwell.Kafka.Tests/Statistics/KafkaNativeMetricSdkTests.cs
change tests/Parchwell.Kafka.Tests/Statistics/KafkaNativeMonitoringCaptureTests.cs
change tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json
change infra/scripts/phase/archive_native_monitoring.py
change infra/scripts/phase/archive.py
change infra/scripts/phase/tests/test_archive_native_monitoring.py
change infra/scripts/phase/tests/test_archive_inventory_integration.py
change docs/operations/archive-smoke.md
section src/Parchwell.Kafka/Statistics/KafkaNativeMetricState.cs lines 10-80
section src/Parchwell.Kafka/Statistics/KafkaNativeMetricState.cs lines 100-171
section src/Parchwell.Kafka/Statistics/KafkaNativeMonitoringCapture.cs lines 35-45
section src/Parchwell.Kafka/Statistics/KafkaNativeMonitoringCapture.cs lines 70-180
section src/Parchwell.Kafka/Statistics/KafkaNativeMonitoringCapture.cs lines 198-250
section src/Parchwell.Kafka/Statistics/KafkaNativeMonitoringCapture.cs lines 315-340
section src/Parchwell.Kafka/Statistics/KafkaNativeMetricCatalogue.cs lines 200-217
section src/Parchwell.Kafka/Statistics/KafkaNativeMetricParser.cs lines 1-60
section src/Parchwell.Kafka/Statistics/KafkaNativeMetricParser.cs lines 145-190
section src/Parchwell.Kafka/Telemetry/ParchwellTelemetryServiceCollectionExtensions.cs lines 80-95
section src/Parchwell.LoadGen/Common/Monitoring/NativeMonitoringHost.cs lines 15-94
section src/Parchwell.LoadGen/SingleActionV2/ProbeV2Host.cs lines 140-170
section src/Parchwell.LoadGen/SingleActionV2/ProbeV2Inputs.cs lines 10-65
section src/Parchwell.LoadGen/SingleActionV2/ProbeV2SessionFactory.cs lines 25-95
section src/Parchwell.LoadGen/SingleActionV2/ProbeV2Stage.cs lines 1-62
section src/Parchwell.LoadGen/SingleActionV2/ProbeV2Worker.cs lines 25-170
section tests/Parchwell.Kafka.Tests/Statistics/KafkaNativeMetricStateTests.cs lines 70-195
section tests/Parchwell.Kafka.Tests/Statistics/KafkaNativeMetricSdkTests.cs lines 45-159
section tests/Parchwell.Kafka.Tests/Statistics/KafkaNativeMonitoringCaptureTests.cs lines 1-115
section tests/Parchwell.Kafka.Tests/Statistics/KafkaNativeMonitoringCaptureTests.cs lines 250-384
section tests/Parchwell.Kafka.Tests/Statistics/KafkaNativeMonitoringBoundsTests.cs lines 1-65
section tests/Parchwell.Kafka.Tests/Statistics/KafkaNativeMonitoringBoundsTests.cs lines 135-165
section tests/Parchwell.Verifier.Tests/NativeMonitoring/VerifierNativeMonitoringTests.cs lines 80-125
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py lines 1-40
section tests/Parchwell.Verifier.Tests/Mutation/c5_scoped.py lines 354-415
section tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json lines 1-20
section infra/scripts/phase/archive_native_monitoring.py symbol index
section infra/scripts/phase/archive_native_monitoring.py symbol chunk
section infra/scripts/phase/archive.py symbol validate_gaps
section infra/scripts/phase/archive.py symbol Collector
section infra/scripts/phase/archive.py symbol verify_controls
section infra/scripts/phase/archive.py symbol check_v2_actor_logs
section infra/scripts/phase/archive.py symbol collect_native_monitoring
section infra/scripts/phase/archive.py lines 2560-2665
section infra/scripts/phase/archive_nonledger.py symbol collect
section infra/scripts/phase/archive_pack.py symbol verify_pack
section infra/scripts/phase/phase.py lines 315-340
section infra/scripts/phase/probe_v2.py lines 15-40
section infra/scripts/phase/probe_v2.py symbol job_name
section infra/scripts/phase/probe_v2.py lines 650-730
section infra/scripts/phase/registry.py lines 1-30
section infra/scripts/phase/tests/test_archive_native_monitoring.py lines 1-204
section infra/scripts/phase/tests/test_archive_inventory_integration.py symbol publish_v2_actor
section infra/scripts/phase/tests/test_archive_inventory_integration.py lines 625-760
section infra/scripts/phase/tests/test_archive_inventory_integration.py lines 1110-1245
section infra/scripts/tests/test_phase_bridge.py lines 1-9
section infra/scripts/lifecycle/check-offline.sh lines 515-525
section infra/scripts/lifecycle/command.py lines 1-30
section docs/operations/archive-smoke.md heading Phase evidence retention
section docs/operations/telemetry.md lines 45-65
section docs/operations/verifier-mutation.md lines 1-55
section docs/operations/evidence/issue-1103-a05-verdict/make_results.py lines 255-270
section docs/operations/evidence/issue-1103-a05-verdict/make_results.py lines 397-446
section docs/operations/evidence/issue-1103-a06-verdict/make_results.py lines 290-305
section docs/operations/evidence/issue-1103-a06-verdict/make_results.py lines 475-520
section docs/operations/evidence/issue-1104-d01-verdict/make_results.py lines 328-342
section docs/operations/evidence/issue-1104-d03-verdict/make_results.py lines 220-235
section AGENTS.md lines 30-75
section docs/adr/ADR-020.md lines 1-41
section docs/adr/review-map.md heading Records
section docs/agents/antigravity.md heading Plan check
section docs/agents/factory.md lines 110-143
section docs/agents/factory-merge-autonomy.md lines 60-80
section docs/agents/factory-scenarios.md lines 1-39
section docs/agents/session-rules.md lines 1-18
section Directory.Build.props lines 1-16
section Directory.Packages.props lines 1-18
section .github/workflows/verifier-c5-mutation.yml lines 1-20
section .github/workflows/verifier-c5-mutation-scoped.yml lines 1-20
section docs/engineering/dotnet.md lines 1-40
section docs/engineering/startup-budgets.md lines 1-40
section .github/workflows/dotnet-verification.yml lines 35-45
section .github/workflows/dotnet-verification.yml lines 60-110
section .github/workflows/dotnet-verification.yml lines 159-195
section .github/workflows/dotnet-verification.yml lines 231-245
section .github/workflows/dotnet-verification.yml lines 264-301
section .github/workflows/dotnet-verification.yml lines 325-335
section .github/workflows/dotnet-verification.yml lines 375-388
section .github/workflows/dotnet-verification.yml lines 470-485
section .github/workflows/docs-advisory.yml lines 1-23
section scripts/docs-skip-gate.py lines 1-35
section scripts/docs-skip-gate.py lines 136-166
section scripts/verify-dotnet.sh lines 1-45
section scripts/check-tests.py lines 60-85
section scripts/check-verifier-tests.py lines 1-30
section scripts/mutation-gate-inputs.py lines 1-48
section scripts/build-file-gate.py lines 1-20
section scripts/plan-scope-gate.py lines 1-25
section scripts/workflow-gate.py lines 1-15
section scripts/azure-trigger-gate.py lines 1-25
section scripts/startup-bytes.py lines 1-25
section scripts/mac-checks.sh lines 340-375
```

## Open questions for Hari

- **Q1 (Amending `#494 decision 6926572789` and raising the metric tuple limit to `4000`):** Confirm approval of Revision 3's Option B contract: raising `KafkaNativeMetricState.MaxTuples` and `MetricStreamConfiguration.CardinalityLimit` from `2000` to `4000`, separating OTel projection diagnostics (`admission_limit`, `counter_reset`) from raw-capture completeness in `KafkaNativeMonitoringCapture.cs` and `archive_native_monitoring.py`, and accepting verified zero-client `single-action-v2` `read` Jobs in `archive.py`.
- **Q2 (Named risk acceptance for shared-input qualification renewal and offline telemetry check):** Confirm acceptance of: (a) renewing `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` across the 3 edited `src/Parchwell.Kafka/` files (`budget_seconds: 4500` unchanged) without pre-merge shard re-measurement, pending the post-merge mutation acceptance run on `main` (`## Deferred work`); and (b) verifying `4000`-tuple metric export offline through the OpenTelemetry `1.19.1` SDK rather than starting a dedicated Azure run for issue #1199 (`Dispatch budget: none`).

## Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a pinned external contract, a requirement, an invariant, a safety or spend bound, or any protected path outside `Scope`. Because this pull request touches an admitted `A2` path (`tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`), Gate G6 (`scripts/plan-scope-gate.py`) checks every changed file against the approved plan's `reading-list` `change` entries and routes any unlisted file to Hari unless the plan is amended or split. Where no unlisted file is touched, the implementer does not stop solely because unit-test literal fixture values were left to code and review gates, provided no pinned external contract, requirement, invariant, safety or spend bound, or test-weakening rule is violated, and each implementation choice is recorded in the pull request's implementation notes.
