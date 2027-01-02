# single-action-archive-completeness contract-grade plan

This plan fixes false incomplete archive receipts on single-action runs (`single-action-v2`) after establishing the proven root cause of all 15 gaps across the A05, D01/D03, and A06 batches. It changes only the archive collector, its offline tests, and its operational contract document, leaving the Kafka client library, verifier, published results, and workflows untouched. Real missing clients, truncated or unverified statistics reports, and non-projection monitoring failures still mark the archive incomplete with an actionable reason.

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

Background context linked by the issue body (evidence only, not binding authority on #1199): [issue #1103 comment 8253511210](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1103#issuecomment-8253511210) (2026-12-31, `haripraghash-bot`, A05 archive gap status note), [issue #1103 comment 8287555228](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1103#issuecomment-8287555228) (2027-01-01, `haripraghash-bot`, A06 `## Control action` noting the three gaps), and [issue #1103 comment 8288003531](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1103#issuecomment-8288003531) (2027-01-01, `haripraghash-bot`, handoff asking Hari whether A06 may be published with the three known archive gaps).

Base commit on `main`: `4f9043704189f38f8c5a62424e4b5c1442755370`.

Approval route: Hari's `## Approval` is required both because this plan is checked by an Antigravity subagent (`docs/agents/antigravity.md`, "Plan check") and because it proposes amending item 5 of `#494 decision 6926572789` for `single-action-v2` and resolving the design tradeoff posed in issue #1199 (`## Open questions for Hari`, Q1).

### Proven root causes of all 15 gaps (Acceptance criterion 1)

All nine unexpired GitHub Actions artifacts from the three runs in issue #1199 were inspected on 2027-01-02 via `gh api` (A05 run `52947705609`, artifacts `18328316707`, `18326824146`, `18326759143`, source commit `9dc28e553be36c8f218b8742608e7abb8c744851`, date 2026-12-31; D01/D03 run `53138957306`, artifacts `18405490578`, `18405255896`, `18404423559`, source commit `06558ef42cfd1c1b9e189495db31e7f16d4ddfcd`, date 2027-01-01; A06 run `53168397515`, artifacts `18415963294`, `18415329775`, `18416602140`, source commit `9162c07cd9f5e495638846c5af1f658560d592d4`, date 2027-01-01). Every planned object was archived and SHA-256 verified (50/50 for A05, 73/73 for D01/D03, 32/32 for A06). Every single one of the 15 gaps had `code: "monitoring_incomplete"` and `boundary: "native capture incomplete"`, emitted solely by `infra/scripts/phase/archive.py` lines 2433-2434 because `index.json` had `capture_complete: false`.

No raw statistics report was lost on any of the 15 units. In `src/Parchwell.Kafka/Statistics/KafkaNativeMonitoringCapture.cs` lines 198-246, `Process(Work)` retains the raw report (lines 203-224, either as an `existing_capture` reference or a `raw_chunk` row) before invoking `client.State.Record(projection)` at line 242.

| Kind | Affected units (15 total) | Proven cause and mechanism | Evidence and verification |
|---|---|---|---|
| Cause A: Zero-client `read` Job | 3 units: `A05 C1 read`, `A05 C2 read`, `A06 C1 read` | All 5 upstream `action` repeats ended in a valid error with no persisted delivery. `ProbeV2Inputs.AdmitAsync` (`src/Parchwell.LoadGen/SingleActionV2/ProbeV2Inputs.cs` lines 43-44) returned `not_applicable_no_delivery` for all 5 repeats, so `ProbeV2Worker` by design created 0 Kafka clients. `KafkaNativeMonitoringCoordinator.CompleteAsync` (`src/Parchwell.Kafka/Statistics/KafkaNativeMonitoringCapture.cs` line 332) requires `clients.Length > 0` for `capture_complete: true`, and `infra/scripts/phase/archive_native_monitoring.py` line 91 enforces the same invariant on `index.json`. | Exact 342-byte `index.json` (`clients: []`, `capture_complete: false`, `diagnostics_truncated: false`) on all 3 units, cryptographically SHA-256 matched against `archive-manifest.json` by `docs/operations/evidence/issue-1103-a05-verdict/make_results.py` lines 397-446 (A05 C1/C2 read) and `docs/operations/evidence/issue-1103-a06-verdict/make_results.py` lines 475-520 (A06 C1 read). |
| Cause B: OTel metric cardinality `admission_limit` on client 5 of 5 | 10 units: `A05 C0 action`, `A05 C0 read`, `D01 C0..C5 action`, `A06 C0 action`, `A06 C0 read` | Each connected Event Hubs Premium repeat saw 16 learned brokers (`client-report.json` in `pods` artifacts: 16 brokers on every repeat). Pinned `librdkafka` `v2.16.0` (`src/rdkafka.c` `rd_kafka_stats_emit_broker_reqs`, verified locally with pinned `Confluent.Kafka` `2.16.0` on 2027-01-02) emits 27 `brokers.*.req.*` keys per broker for a producer and 28 for a consumer (plus `GroupCoordinator`). All emitted request names are present in `KafkaNativeMetricCatalogue.Requests` (`src/Parchwell.Kafka/Statistics/KafkaNativeMetricCatalogue.cs` line 216), ruling out `unknown_request`. `KafkaStatisticsMetrics` is a pod-wide singleton (`src/Parchwell.Kafka/Statistics/KafkaNativeMonitoringCapture.cs` line 39) with `MaxTuples = 2000` per metric (`src/Parchwell.Kafka/Statistics/KafkaNativeMetricState.cs` lines 13 and 149-154, matching OTel `CardinalityLimit = 2000` in `src/Parchwell.Kafka/Telemetry/ParchwellTelemetryServiceCollectionExtensions.cs` line 86). Because each repeat has a distinct `client_id` (`<pod>-r1`..`-r5`), `kafka.librdkafka.broker.req` tuples accumulate across all 5 clients: `432, 864, 1296, 1728 <= 2000` on clients 1-4, then `2160 > 2000` on client 5 (producer); `448..476` per client reaching `2240..2380 > 2000` on client 5 (consumer). Client 5 records `diagnostics: ["admission_limit"]` and `capture_complete: false`. | Exact 0-byte reconstruction match on all 10 units (`3376` bytes for loadgen `action`, `3366` bytes for probe `action`, `3329` bytes for probe `read`: `+19` bytes over a clean 5-client index from `"admission_limit"` plus two `true` to `false` flips). Negative controls in the same runs had zero gaps: `d01-c3-limit` (1 client, 16 brokers -> 432 tuples `<= 2000`, `1259` bytes, 0 gaps) and `a06-c1-action` (5 clients, 1 broker -> 135 tuples `<= 2000`, `4987` bytes, 0 gaps). |
| Cause C: KIP-1102 re-bootstrap `counter_reset` on all 5 clients | 2 units: `A05 C1 action`, `A05 C2 action` | With port 9093 (`C1`) or port 9092 (`C2`) blocked, TCP `CONNECT` hangs and times out roughly every 30 s (`socket.connection.setup.timeout.ms`), producing 10 `1/1 brokers are down` errors per repeat (`client-report.json`: `state: "CONNECT"`, `connects: 1`, `disconnects: 0`). In pinned `librdkafka` `v2.16.0` (`src/rdkafka.c` `rd_kafka_rebootstrap`), default `metadata.recovery.strategy=rebootstrap` decommissions the bootstrap `rd_kafka_broker_t` and adds a fresh broker with the same name (`sasl_ssl://<host>:<port>/bootstrap`) and zeroed `rkb_c` counters (`connects` drops `1 -> 0`, `wakeups` drops `4 -> 0`). Locally reproduced on 2027-01-02 with pinned `Confluent.Kafka` `2.16.0` against `192.0.2.1:9093`. `KafkaNativeMetricState.Record` (`src/Parchwell.Kafka/Statistics/KafkaNativeMetricState.cs` lines 71-75) flags every counter decrease with `counter_reset`, setting `capture_complete: false` on all 5 clients. | Exact `5063`-byte `index.json` (`diagnostics: ["counter_reset"]` on all 5 clients, 5 verified `raw_chunk` files of `114799` bytes each plus 5 `existing_capture` reports), cryptographically SHA-256 matched against `archive-manifest.json` by `docs/operations/evidence/issue-1103-a05-verdict/make_results.py` lines 397-446. Negative control `a06-c1-action` failed fast in SASL (~20 ms) and re-bootstrapped during its 1000 ms backoff so `connects` was `0` at every 15 s statistics tick (`state: "INIT"`), triggering no `counter_reset` and 0 gaps. |

## Scope

### Closed set of protected paths (`H1` to `H4`, `H-unmatched`, `/scenarios/`, `A1` to `A4`)

None.

### Planned non-protected paths

1. `infra/scripts/phase/archive.py`
2. `infra/scripts/phase/tests/test_archive_native_monitoring.py`
3. `infra/scripts/phase/tests/test_archive_inventory_integration.py`
4. `docs/operations/archive-smoke.md`

### Paths that must not change

- `src/Parchwell.Kafka/` (60 of 61 tracked files, all except `packages.linux-x64.lock.json`, are listed in `shared_inputs` in `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` under `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py`; Option A avoids mutating shared .NET code and avoids renewing `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`, which carries a `4500 s` qualification budget at line 2, and running a new mutation campaign on `main`).
- `src/Parchwell.LoadGen/` and `src/Parchwell.Verifier/` (no worker or verifier changes).
- `infra/scripts/phase/archive_native_monitoring.py` (the strict `index.json` and `raw_chunk` wire validator keeps its existing invariants unchanged).
- `infra/scripts/phase/archive_pack.py` (evidence-pack control verification stays unchanged).
- `results/`, `scenarios/`, `docs/operations/evidence/`, and `docs/adr/ADR-020.md` (published results, their receipts, existing approvals, and the publication-hold rule stay untouched; Acceptance criteria 6 and 7).
- `.github/workflows/` and `scripts/` (no workflow or gate changes).

### Size estimate

Estimate (basis: planned helper functions in `archive.py`, unit and integration tests covering all rules and boundary faults, and one new paragraph in `docs/operations/archive-smoke.md`; date: 2027-01-02): 4 files changed, about 260-380 lines added and 10-20 lines modified.

### Standing fixture rule (Plan rule 2)

This plan tightens gap `boundary` specificity when `collect_native_monitoring` records `monitoring_incomplete` for `not document['capture_complete']` and adds per-job V2 capture-summary binding in `check_v2_actor_logs`. When an existing test's fixture is rejected by a new check, the implementer does exactly one of:

- (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises;
- (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce.

The rule never permits removing a case, loosening an assertion, or changing a check. The PR implementation notes list each change with the check that forces it. Note: on base commit `4f9043704189f38f8c5a62424e4b5c1442755370`, no existing test under `infra/scripts/phase/tests/` pins the literal string `'native capture incomplete'`, and `check_v2_actor_logs` and `collect_native_monitoring` stay compatible with minimal stub collectors (such as the stub `Collector` in `test_v2_actor_error_limit_follows_the_unit_item`, `infra/scripts/phase/tests/test_archive_inventory_integration.py` lines 625-652, and `AdapterTests.make_collector`, `infra/scripts/phase/tests/test_archive_native_monitoring.py` lines 124-144) that do not define the new V2 summary storage attribute.

## External contracts

### Wire schemas unchanged

- `native-monitoring/index.json` schema (`schema_version: 1`) and `infra/scripts/phase/archive_native_monitoring.py` validation rules are unchanged. `index.json` continues to require `clients` non-empty and every client `capture_complete: true` whenever top-level `capture_complete: true`.
- `archive-manifest.json`, `archive-completion.json`, and `archive-receipt.json` schemas (`schema_version: 1`), `GAP_CODES`, `validate_gaps` (`infra/scripts/phase/archive.py` lines 404-413), `validate_receipt`, `validate_marker`, `verify_controls`, and `infra/scripts/phase/archive_pack.py` are unchanged.
- `PARCHWELL_PROBE_V2_REGISTRATION`, `PARCHWELL_PROBE_V2_CAPTURE`, and `collection-status.json` contracts in `infra/scripts/phase/probe_v2.py` and `infra/scripts/phase/archive.py` are unchanged.

### `single-action-v2` native-monitoring completeness rules in `archive.py`

In `collect_native_monitoring`, after `native.index(data, identity, prefix)` verifies the index object and retains it in `run-evidence`, an index with `document['capture_complete'] is False` is accepted without recording a `monitoring_incomplete` gap if and only if one of the following two closed cases holds. All downstream raw-chunk downloads, SHA-256/length checks, `native.chunk` row validations, `existing_capture` same-pod hash/length bindings, and `native_existing` full-coverage checks still execute unconditionally.

1. **Expected zero-client `single-action-v2` `read` Job (Cause A).** All of the following must hold:
   - `unit['mode'] == 'single-action-v2'` and `record.get('stage') == 'read'` and `unit['item']` and `record.get('configuration')` are non-empty strings (from frozen phase/status metadata, never from `index.json`).
   - `document['clients'] == []` and `document['diagnostics_truncated'] is False`.
   - The `read` Job has a verified capture summary recorded by `check_v2_actor_logs` showing clean completion (`handler_exit_code == 0`, `cleanup_completed is True`, `host_cleanup_completed is True`, no `'capture_limit'` in any repeat's `diagnostics`), valid per-repeat `client_id` bindings (`f"{pod}-r{repeat}"` when `admission == 'required'`, `None` otherwise), no duplicate native source row, and all 5 repeats with `admission == 'not_applicable_no_delivery'`, `client_id is None`, and `statistics == []`.
   - The upstream `action` Job derived from the frozen phase/unit identity (`f"{run}-{item.lower()}-{configuration.lower()}-action"`) has a verified capture summary recorded by `check_v2_actor_logs` for the same `(item, configuration)` with `stage == 'action'`, showing clean completion, valid per-repeat `client_id` bindings, no duplicate native source row, and all 5 repeats with `admission == 'required'`, `terminal is True`, `slot['requested'] is not None`, `result == 'error'`, no persisted delivery (checking `slot['delivery']` directly: `not (delivery is not None and delivery['error'] is None and delivery['persistence_status'] == 'Persisted' and delivery['partition'] >= 0 and delivery['offset'] >= 0)`), and a valid error under `ProbeV2Inputs.ValidError` (`code != 0`, `origin in ('construction', 'local', 'broker')`, `observed_elapsed_ms >= 0`, `sequence >= 0`).
   - No verified `collector.native_existing` entry matching `same_pod` has any rows.
2. **Harmless OTel projection diagnostics on `single-action-v2` (Causes B and C).** All of the following must hold:
   - `unit['mode'] == 'single-action-v2'`.
   - `document['clients']` is non-empty and `document['diagnostics_truncated'] is False`.
   - This Job has a verified capture summary recorded by `check_v2_actor_logs` showing clean completion, valid per-repeat `client_id` bindings, no duplicate native source row, and a non-empty ordered list of required client IDs (`f"{pod}-r{repeat}"` for every repeat with `admission == 'required'`).
   - `tuple(client['client_id'] for client in document['clients'])` equals that ordered list of required client IDs (proves every required client built and registered in order; rejects `host_begin_failed`, 32-client cap drops, missing clients, and extra clients).
   - `any(not client['capture_complete'] for client in document['clients'])` (proves top-level `capture_complete: false` was not caused solely by a coordinator-level `_gap` with all clients complete).
   - For every client `c` in `document['clients']`: `c['build_status'] == 'built'` and `c['raw_sources']` contiguously covers `1..c['report_count']` with no gaps (starting at `capture_ordinal == 1`, each next range starts immediately at the previous `capture_ordinal + row_count`, ending at `c['report_count'] + 1`).
   - For every client `c` in `document['clients']` with `not c['capture_complete']`: `c['report_count'] >= 1`, `c['diagnostics']` is non-empty, and `set(c['diagnostics']).issubset({'admission_limit', 'counter_reset'})`.

### Actionable gap `boundary` contract

Whenever `collect_native_monitoring` records `monitoring_incomplete` because `document['capture_complete'] is False` (for any mode when neither rule above applies), `gap['code']` stays `'monitoring_incomplete'`, `gap['expected_unit']` stays `job`, and `gap['boundary']` uses the exact deterministic ASCII format:

`native capture incomplete: <token>[, <token>...]`

Closed ordered token set (each included at most once, in this exact order):

1. `no_clients` when `not document['clients']`.
2. `diagnostics_truncated` when `document['diagnostics_truncated'] is True` (in addition to the existing separate `code: 'diagnostics_truncated'` gap).
3. `build_failed` when any client has `build_status != 'built'`.
4. `incomplete_raw_coverage` when any client's `raw_sources` do not contiguously cover `1..client['report_count']`.
5. `client_diagnostics=<code1>[+<code2>...][+truncated]` when any client has non-empty `diagnostics`, with distinct diagnostic codes sorted lexicographically in ASCII. Codes are appended only while the full `boundary` UTF-8 byte length remains `<= 1024` bytes (leaving margin below `validate_gaps`'s 2048-byte bound and reserving room for `+truncated` and any trailing V2 reason tokens); if any code cannot fit, `+truncated` is appended (or `client_diagnostics=truncated` if even the first code would exceed the budget).
6. `unclosed_client` when any client has `capture_complete is False`, `build_status == 'built'`, `diagnostics == []`, and contiguous raw coverage.
7. `host_gap` when `document['clients']` is non-empty, `document['diagnostics_truncated'] is False`, and every client has `capture_complete is True`.
8. For `unit['mode'] == 'single-action-v2'` only, when `document['diagnostics_truncated'] is False` and zero-client or harmless-projection acceptance was evaluated and rejected:
   - Zero-client rejection (emitted only when `document['clients'] == []` and `document['diagnostics_truncated'] is False`; mutually exclusive first-failing reason, in this exact order): `stage_requires_clients` (`record.get('stage') != 'read'`), `v2_capture_unverified` (`unit['item']` or `record.get('configuration')` is not a non-empty string, or the `read` capture summary is absent, not clean, has invalid client IDs, or had a duplicate existing row), `read_not_all_no_delivery` (`read` repeats are not all `not_applicable_no_delivery` with null `client_id` and empty `statistics`), `v2_upstream_action_unverified` (upstream `action` capture summary is absent, has mismatched `(item, configuration, 'action')`, is not clean, has invalid client IDs, or had a duplicate existing row), `upstream_action_had_delivery_or_incomplete` (upstream `action` repeats are not all `required` terminal `error` with non-null `requested`, no persisted delivery, and valid error), or `unexpected_existing_rows` (verified `native_existing` rows exist for this `read` pod).
   - Non-empty-client harmless-projection rejection (emitted only when `document['clients']` is non-empty, `document['diagnostics_truncated'] is False`, every client is `built` with contiguous coverage, `any(not c['capture_complete'] ...)`, and every incomplete client has non-empty `diagnostics <= {'admission_limit', 'counter_reset'}`; mutually exclusive first-failing reason, in this exact order): `v2_capture_unverified` (capture summary is absent, not clean, has invalid client IDs, or had a duplicate existing row), `v2_client_mismatch` (registered `client_id` tuple differs from the required client ID list), or `zero_report_diagnostic` (an incomplete client has `report_count == 0`).
9. `unspecified` fallback if no token above matched (ensures the reason list is never empty).

No pod name, job name, namespace name, host name, IP address, or free-text error message may appear in `boundary`. Every token is either a fixed literal above or a diagnostic code already validated by `archive_native_monitoring.index()` against `r'[a-z][a-z0-9_]{0,127}'`.

### Dispatch budget

Dispatch budget: none

## Requirements

- **R1 (Independent V2 capture summary):** WHEN `check_v2_actor_logs` validates a `single-action-v2` unit's `collection-status.json` and stdout `PARCHWELL_PROBE_V2_REGISTRATION` / `PARCHWELL_PROBE_V2_CAPTURE` lines, THEN it records an independent per-job summary on the collector (guarding storage so minimal stub collectors such as `test_v2_actor_error_limit_follows_the_unit_item` do not fail) capturing the unit's `(item, configuration, stage)`, clean-completion state, per-repeat `client_id` binding validity, duplicate-existing-row flag, ordered required `client_id` list, all-no-delivery `read` state, and all-error-without-delivery `action` state. WHEN `check_v2_actor_logs` rejects a unit for any missing, truncated, malformed, mismatched, or credential-bearing log or `collection-status.json`, THEN no verified summary is recorded for that `job`.
- **R2 (V2 client ID binding):** WHEN a `single-action-v2` repeat has `admission == 'required'`, THEN per-repeat `client_id` binding is valid only if `slot['client_id'] == f"{pod}-r{slot['repeat']}"`, and for every repeat with `admission != 'required'`, `slot['client_id'] is None`. WHEN any repeat violates this binding, THEN neither zero-client nor harmless-projection acceptance may succeed for that Job.
- **R3 (Accept zero-client `single-action-v2` `read` Job when upstream `action` had no delivery):** WHEN `collect_native_monitoring` inspects a `single-action-v2` `read` Job whose verified `index.json` has `capture_complete is False`, `clients == []`, and `diagnostics_truncated is False`, AND all zero-client conditions in `## External contracts` hold (including verified clean `read` capture with all 5 repeats `not_applicable_no_delivery`, verified clean upstream `action` capture with all 5 repeats `required` terminal `error` with non-null `requested`, no persisted delivery, and valid error, and zero verified `native_existing` rows for the `read` pod), THEN `collect_native_monitoring` records no `monitoring_incomplete` gap for that unit and leaves the verified `index.json` object in the manifest.
- **R4 (Reject zero-client Jobs that should have created a client or lack verified upstream proof):** WHEN `collect_native_monitoring` inspects an `index.json` with `capture_complete is False` and `clients == []` for any non-V2 unit, any `single-action-v2` stage other than `read` (including `action`, `seed`, `seedread`, `limit`, `nativejwt`, `nativeimds`, `nativeimdsnode`), any `read` Job whose upstream `action` had at least one persisted delivery (including a malformed repeat with `requested: None` and persisted `delivery`), non-error, or unverified repeat, any `read` Job with `not_attempted_dependency` or `required` or non-empty `statistics` on any repeat, any `read` Job with `diagnostics_truncated is True` or failed cleanup or `handler_exit_code != 0` or empty `item`/`configuration`, or any `read` Job with verified `native_existing` rows, THEN `collect_native_monitoring` records `monitoring_incomplete` with `boundary` naming `no_clients` and the exact failing reason token from `## External contracts`.
- **R5 (Accept harmless OTel projection diagnostics on `single-action-v2` when all raw evidence is complete):** WHEN `collect_native_monitoring` inspects a `single-action-v2` unit whose verified `index.json` has `capture_complete is False`, non-empty `clients`, and `diagnostics_truncated is False`, AND all harmless-projection conditions in `## External contracts` hold (verified clean capture summary, exact ordered `client_id` match against required client IDs, `any(not c['capture_complete'] ...)`, every client `built` with contiguous `1..report_count` coverage, and every incomplete client has `report_count >= 1` and non-empty `diagnostics <= {'admission_limit', 'counter_reset'}`), THEN `collect_native_monitoring` records no `monitoring_incomplete` gap for `not document['capture_complete']` and still runs all existing `raw_chunk` download/hash/row validations and `existing_capture` binding/coverage checks.
- **R6 (Reject lost, truncated, unverified, or non-projection-diagnostic monitoring):** WHEN `collect_native_monitoring` inspects a `single-action-v2` unit with `capture_complete is False` and any of: `diagnostics_truncated is True`, any client with `build_status != 'built'`, any non-contiguous or short `raw_sources` coverage, any diagnostic outside `{'admission_limit', 'counter_reset'}` (alone or combined with them, such as `queue_overflow`, `raw_limit`, `reference_limit`, `report_limit`, `invalid_projection`, `invalid_native_identity`, `incomplete_lifetime`, `unknown_request`), any unclosed client (`capture_complete is False` with `diagnostics == []`), coordinator-only `host_gap` (all clients `capture_complete is True`), `report_count == 0` on an incomplete client, missing/unclean V2 capture summary, mismatched `client_id` list, or any missing/corrupt/unverified `raw_chunk` or `existing_capture` binding/coverage failure, THEN `collect_native_monitoring` records the corresponding gap(s) and the archive receipt has `archive_complete: false` and `completion: null`.
- **R7 (Actionable bounded gap `boundary` for all remaining `capture_complete: false` gaps):** WHEN `collect_native_monitoring` records `monitoring_incomplete` for `not document['capture_complete']` on any mode (ordinary, consumer, legacy `single-action`, `idle-observation`, or `single-action-v2`), THEN `gap['boundary']` follows the `native capture incomplete: <tokens>` grammar in `## External contracts`, uses ASCII tokens only, contains no private identifiers, and is at most `1024` UTF-8 bytes (strictly within `validate_gaps`'s 2048-byte bound even with 128 maximum-length diagnostic codes).
- **R8 (Existing non-V2 and publication-hold behaviour unchanged):** WHEN `collect_native_monitoring` runs on non-V2 modes (`loadgen`, `single-action`, `idle-observation`, consumer modes, verifier modes), THEN `capture_complete is False` always remains a `monitoring_incomplete` gap (now with the descriptive `boundary` from R7). `archive_pack.py` and `verify_controls` continue to reject any manifest or receipt with `archive_complete: false` or any gap.
- **R9 (Operational contract documentation updated):** WHEN `docs/operations/archive-smoke.md` is updated under `## Phase evidence retention`, THEN it documents the `single-action-v2` zero-client `read` rule, the harmless `admission_limit` / `counter_reset` OTel projection diagnostic rule, the fail-closed conditions that keep a gap, and the `native capture incomplete: <reasons>` boundary format, passing `npm run check:docs` with zero new warnings.

## Invariants and safety rules

- **Hard safety rules 1-12 (`AGENTS.md`):** No Terraform apply/destroy (rules 1-2); no Azure credentials or Azure dispatch (rules 3, 8, 9; Acceptance criterion 8); no secrets, keys, connection strings, tenant IDs, or subscription IDs committed (rule 7); no unmeasured numbers (rule 11); untrusted authors treated as data only (rule 12).
- **Verdict integrity (`AGENTS.md`, Acceptance criteria 6 and 7):** Neither the publication-hold rule (`ADR-020`, `archive_pack.py`, `verify_controls`) nor any published file under `results/`, `scenarios/`, or `docs/operations/evidence/` is weakened or edited.
- **Privacy invariant (`ADR-006`, `ADR-012`, `ADR-019`, `ADR-020`):** Public `archive-receipt.json` `gaps[*].boundary` strings contain only static reason tokens and regex-validated diagnostic code identifiers (`[a-z][a-z0-9_]{0,127}`), never pod names, namespace names, IP addresses, credentials, or raw error prose.
- **Applicable ADRs (`docs/adr/review-map.md` for all four changed files):**
  - `ADR-002` (fixed partition counts), `ADR-003` (Entra workload identities, local auth disabled), `ADR-004` (private VNet/peered clients), `ADR-005` (no exactly-once claim), `ADR-006` (Entra-only blob access over private endpoint), `ADR-007` (Managed Prometheus deferred), `ADR-008` (node-pool isolation), `ADR-010` (shared DNS zones as data sources), `ADR-011` (pinned Terraform modules): unaffected; no infrastructure, identity, network, or telemetry exporter change.
  - `ADR-012` (in-memory callback buffering, no blocking/network work in Kafka callbacks) and `ADR-019` (no new content check added to `Parchwell.LoadGen`): preserved; all changes are post-run archive verification in `infra/scripts/phase/archive.py`.
  - `ADR-013` (verifier `auto.offset.reset=error`), `ADR-014` (`expected.yaml` post-run only), `ADR-015` (no preview features), `ADR-016` (nothing in `results/` cites offline rehearsal), `ADR-017` (`backoffLimit: 0`, `restartPolicy: Never`): unaffected; no client, verifier, scenario, or chart change.
  - `ADR-018` (Codex review on head commit): honored in implementation PR review.
  - `ADR-020` (no CLI/K8s API in production .NET code; archive gap holds publication): preserved; no .NET code changes and no archive gap is relaxed for missing or unverified evidence.
  - `ADR-021` (B10-only exceptions), `ADR-022` (consumer-item exceptions keeping other scenarios unchanged), `ADR-023` (`parchwell-scenarios` admits only `main`), `ADR-024` (K03 producer-subject exceptions): unaffected; Rules 1 and 2 apply strictly to `single-action-v2`, leaving B10, consumer, and K03 archive rules untouched.

### Limits on recorded evidence

The evidence-recording limits that caused Causes B and C are traced directly to source:
- **OTel tuple admission limit (`KafkaNativeMetricState.cs` lines 13 and 149-154; `ParchwellTelemetryServiceCollectionExtensions.cs` line 86):** unit is distinct `(Identity, NativeName, NativeType, Broker, BrokerAddress, Topic, Partition, Request, State)` tuples per metric name; trigger is `> 2000` tuples (`2001`st tuple); reset window is process lifetime (pod-wide singleton `KafkaStatisticsMetrics`, never reset between repeats); writers are all native clients built in the pod; effect is skipping OTel metric recording for that callback and setting `admission_limit` on that client while retaining the full raw statistics report (`KafkaNativeMonitoringCapture.cs` lines 198-246, raw retention lines 203-224 before `client.State.Record(projection)` at line 242). Under Option A, raw statistics retention and verification survive at and beyond the 2000-tuple trigger, and `archive.py` verifies complete raw coverage and SHA-256 hashes (covered by `Test map` rows T3 and T4).
- **Gap `boundary` byte limit (`archive.py` line 410):** unit is UTF-8 bytes of `gap['boundary']`; trigger is `> 2048` bytes; effect is raising `InvalidArchiveConfig`. The new formatter caps `boundary` at `1024` UTF-8 bytes with `+truncated` (proved maximum `<= 1024 < 2048`; covered by `Test map` row T6).
- **Native index bounds (`archive_native_monitoring.py` lines 6-11):** `MAX_INDEX = 1048576`, `MAX_REPORT = 1048576`, `MAX_RAW = 134217728`, `MAX_REFS = 4096`, `MAX_CLIENTS = 32`, `MAX_DIAGNOSTICS = 128` remain unchanged and enforced.

## Test map

All new unit tests live in `infra/scripts/phase/tests/test_archive_native_monitoring.py` and end-to-end archive harness tests live in `infra/scripts/phase/tests/test_archive_inventory_integration.py`.

| ID | Requirements | Required test behavior and boundary conditions | One wrong implementation that must fail this test |
|---|---|---|---|
| T1 | R1, R2, R3 | Full `probe-batch-3` (`A05` / `A06`) integration fixture where all 5 `action` repeats end in valid `error` with non-null `requested` and no delivery and `read` has all 5 repeats `not_applicable_no_delivery`, `index.json` has `clients: []`, `capture_complete: false`, `diagnostics_truncated: false`, and zero `native_existing` rows -> archive exits `0`, `receipt['archive_complete'] is True`, `receipt['completion']` is verified, `manifest['gaps'] == []`. | Always emitting `monitoring_incomplete` whenever `not document['capture_complete']`, or checking `stage == 'read'` without verifying the capture summary. |
| T2 | R1, R2, R4 | Negative matrix for zero-client `index.json` (`clients: []`, `capture_complete: false`): (a) V2 `action` stage -> `monitoring_incomplete` with `boundary == 'native capture incomplete: no_clients, stage_requires_clients'`; (b) V2 `read` where 1 of 5 upstream `action` repeats had a persisted delivery (including a malformed repeat with `requested: None` and persisted `delivery`, even if `read` falsely says `not_applicable_no_delivery`) -> `boundary == 'native capture incomplete: no_clients, upstream_action_had_delivery_or_incomplete'`; (c) V2 `read` where upstream `action` had `handler_exit_code: 1` or missing stdout log -> `v2_upstream_action_unverified`; (d) V2 `read` where repeat 5 has `not_attempted_dependency` -> `read_not_all_no_delivery`; (e) V2 `read` with `diagnostics_truncated: true` -> both `diagnostics_truncated` and `monitoring_incomplete` with exact `boundary == 'native capture incomplete: no_clients, diagnostics_truncated'`; (f) V2 `read` with verified `native_existing` row -> `unexpected_existing_rows` + existing coverage gap; (g) V2 `read` with empty `item` or `configuration` -> `no_clients, v2_capture_unverified`; (h) non-V2 `loadgen` or legacy `single-action` zero-client -> `boundary == 'native capture incomplete: no_clients'`. Every case exits `1`, `archive_complete is False`, `completion is None`. | Accepting any `stage == 'read'` with `clients == []` based solely on `read`'s own capture without checking the independent upstream `action` capture, or accepting a malformed `requested: None` repeat with a persisted `delivery`. |
| T3 | R1, R2, R5 | Full `probe-batch-3` integration fixtures matching the three real batch shapes: (a) 5-client `action` (`existing_capture` refs, client 5 has `diagnostics: ['admission_limit']`, `capture_complete: false`); (b) 5-client `action` (`raw_chunk` + `existing_capture` refs, all 5 clients have `diagnostics: ['counter_reset']`, `capture_complete: false`); (c) client with both `['admission_limit', 'counter_reset']` -> all exit `0`, `receipt['archive_complete'] is True`, `manifest['gaps'] == []`, all `raw_chunk` objects verified in `run-evidence`. | Accepting only `['admission_limit']` and forgetting `['counter_reset']`, or skipping `raw_chunk` download/hash verification when accepting a `capture_complete: false` index. |
| T4 | R2, R5, R6 | Negative matrix for non-empty-client `single-action-v2` `capture_complete: false`: (a) `diagnostics: ['admission_limit', 'queue_overflow']` -> `boundary == 'native capture incomplete: client_diagnostics=admission_limit+queue_overflow'`; (b) `diagnostics: ['raw_limit']` with non-contiguous `raw_sources` (`1..1` and `3..4` for `report_count=4`) -> `boundary == 'native capture incomplete: incomplete_raw_coverage, client_diagnostics=raw_limit'`; (c) `diagnostics: ['admission_limit']` with `diagnostics_truncated: true` -> `diagnostics_truncated` + `monitoring_incomplete` with exact `boundary == 'native capture incomplete: diagnostics_truncated, client_diagnostics=admission_limit'`; (d) `build_status: 'failed'` with `diagnostics: ['build_failed']` -> `build_failed, client_diagnostics=build_failed`; (e) unclosed client (`capture_complete: false`, `diagnostics: []`, `build_status: 'built'`, contiguous coverage) -> `unclosed_client`; (f) coordinator-only `host_gap` (top `capture_complete: false`, all clients `capture_complete: true`) -> `host_gap`; (g) missing 5th client (`host_begin_failed`: `index.json` has 4 clients while stdout has 5 `required` repeats, client 4 has `admission_limit`, including a subcase where client 4 also has `report_count: 0` to verify first-failing order) -> `v2_client_mismatch` (without `zero_report_diagnostic`); (h) `admission_limit` on a client with `report_count: 0` and matching client list -> `zero_report_diagnostic`; (i) missing/corrupt `raw_chunk` SHA-256 or missing `existing_capture` hash match even when diagnostics are only `['admission_limit']` -> fails with gap and `archive_complete is False`; (j) `slot['client_id']` mismatching `f"{pod}-r{repeat}"` in stdout capture -> `v2_capture_unverified`; (k) non-V2 `loadgen` with `diagnostics: ['admission_limit']` -> stays a gap with `boundary == 'native capture incomplete: client_diagnostics=admission_limit'`. | Checking `diagnostics subset of {'admission_limit', 'counter_reset'}` without enforcing contiguous raw coverage, non-empty `diagnostics`, `any(not c['capture_complete'])`, required client-ID equality, first-failing reason precedence, or `unit['mode'] == 'single-action-v2'`. |
| T5 | R1, R8 | Existing `test_v2_actor_error_limit_follows_the_unit_item`, `test_batch_3_namespace_records_are_archived`, `test_native_monitoring_chunks_and_complete_flag`, `test_native_existing_source_requires_exact_coverage`, `test_native_index_and_chunk_fail_closed`, and `test_archive_pack.py` all continue to pass unchanged, confirming no regression on non-V2 modes or `verify_pack` / `verify_controls`. | Unconditionally writing to an attribute absent on minimal stub collectors, breaking `test_v2_actor_error_limit_follows_the_unit_item` or `AdapterTests`. |
| T6 | R7 | Unit test in `test_archive_native_monitoring.py` supplying an incomplete index with `128` distinct 100-character diagnostic codes (`a000...`..`a127...`, well over 2048 bytes concatenated) -> `collect_native_monitoring` produces a `monitoring_incomplete` gap whose `boundary` passes `validate_gaps([gap])`, is `<= 1024` UTF-8 bytes, is ASCII-only, ends with `+truncated` inside `client_diagnostics=...`, and never raises `InvalidArchiveConfig`. | Joining all `client['diagnostics']` codes without a length cap, causing `validate_gaps` to raise `InvalidArchiveConfig` and abort inventory construction. |

## Deployment assumptions

- **Offline verification of `single-action-v2` `index.json` shape:** Verified empirically against all 17 `single-action-v2` `native_monitoring_index` objects across A05 (`52947705609`, 2026-12-31), D01/D03 (`53138957306`, 2027-01-01), and A06 (`53168397515`, 2027-01-01) artifacts, against `src/Parchwell.Kafka/Statistics/KafkaNativeMonitoringCapture.cs` and `KafkaNativeMetricState.cs` on `main` (`4f9043704189f38f8c5a62424e4b5c1442755370`), and via local `Confluent.Kafka` `2.16.0` reproduction (2027-01-02). No live Azure assumption is required for Option A; the next normally scheduled or approved single-action run will exercise the updated `archive.py` without needing a dedicated run for issue #1199 (Acceptance criterion 8).
- **Residual runtime assumption (if Option A is chosen):** Future `single-action-v2` runs that use pinned `Confluent.Kafka` `2.16.0` and encounter `admission_limit` on client 5 of 5 will still stop emitting new `kafka.librdkafka.broker.req` OTel metric tuples to Application Insights for client 5, while retaining 100% of raw statistics reports in the private archive. Because issue #1199 explicitly asks whether to also change `src/Parchwell.Kafka/`, this tradeoff is raised to Hari in `## Open questions for Hari` (Q1).

## Acceptance commands

1. Direct native-monitoring and pack unit tests (runs on both macOS and Linux):
   ```sh
   python3 -m unittest discover -s infra/scripts/phase/tests -p 'test_archive_native_monitoring.py' -v
   python3 -m unittest discover -s infra/scripts/phase/tests -p 'test_archive_pack.py' -v
   ```
   Expected evidence: all existing and new tests pass (`OK`, exit `0`).
2. Full phase and lifecycle offline suite:
   - On Linux (CI and container):
     ```sh
     python3 infra/scripts/lifecycle/command.py 600 -- python3 -m unittest discover -s infra/scripts/tests -p 'test_*.py'
     ```
   - On macOS (because `test_archive_inventory_integration.py` and six sibling archive test modules exit early on macOS with a pointer to `mac-checks.sh`):
     ```sh
     ./scripts/mac-checks.sh --python infra/scripts/tests/test_phase_bridge.py
     ```
   Expected evidence: all discovered tests under `infra/scripts/tests/` and `infra/scripts/phase/tests/` pass (`OK`, exit `0`).
3. Documentation checks:
   ```sh
   npm run test:docs && npm run check:docs
   ```
   Expected evidence: exit `0`, zero errors, zero warnings on `docs/operations/archive-smoke.md`.
4. Scope and non-modification check:
   ```sh
   git diff --name-only origin/main...HEAD
   ```
   Expected evidence: output contains only the 4 planned non-protected files listed in `## Scope` (no files under `src/`, `results/`, `scenarios/`, `docs/operations/evidence/`, `.github/workflows/`, or `scripts/`).

## Plan-check questions

- **(a) Steps scaling with an unknown number:** None. Every `single-action-v2` Job has a fixed count of 5 repeats (`probe_v2.py` line 667), at most `MAX_REFS = 4096` raw source references (`archive_native_monitoring.py` line 9), at most `MAX_CLIENTS = 32` clients (`archive_native_monitoring.py` line 10), and at most `MAX_DIAGNOSTICS = 128` diagnostics (`archive_native_monitoring.py` line 11), and `boundary` formatting is capped at `1024` UTF-8 bytes (`validate_gaps` caps `gaps` at 100 entries and `boundary` at 2048 bytes, `archive.py` lines 405-410).
- **(b) Stricter or broader than authority:** Neither broader nor weaker than issue #1199's `Outcome` and `Acceptance criteria`. Rules 1 and 2 are scoped to `single-action-v2` (matching the issue's title and `Outcome` for single-action runs) because only `single-action-v2` produces the independently verified stdout capture (`check_v2_actor_logs`) needed to prove zero-client `read` eligibility and exact required client-ID coverage. Rule 3 (descriptive `boundary` on remaining `not document['capture_complete']` gaps) applies to all modes in `collect_native_monitoring` so that every remaining gap carries an actionable reason (Acceptance criterion 5) without changing which non-V2 runs are complete or incomplete. Because Option A amends item 5 of `#494 decision 6926572789` for `single-action-v2` and leaves `src/Parchwell.Kafka/` unchanged, it is flagged in `## Open questions for Hari` (Q1) for Hari's explicit decision.
- **(c) External dependencies not on `main` or in the PR:** None for tests or offline checks. All empirical claims about A05, D01/D03, and A06 were checked directly against the recorded GitHub Actions artifacts (`52947705609`, `53138957306`, `53168397515`), against `src/Parchwell.Kafka/` and `src/Parchwell.LoadGen/` on `main` (`4f9043704189f38f8c5a62424e4b5c1442755370`), against pinned `librdkafka` `v2.16.0` upstream C source, and via local execution against pinned `Confluent.Kafka` `2.16.0`.
- **(d) Routes the plan depends on (verified on `main` at `4f9043704189f38f8c5a62424e4b5c1442755370`):**
  1. `.NET verification` `scope-gate` (`.github/workflows/dotnet-verification.yml` line 39 -> `scripts/docs-skip-gate.py` lines 1-35): classifies the PR as non-docs-only because `infra/scripts/phase/archive.py` changes, so full verification runs.
  2. `.NET verification` lifecycle test job (`.github/workflows/dotnet-verification.yml` line 473): runs `python3 -m unittest discover -s infra/scripts/tests -p 'test_*.py'`, which discovers `infra/scripts/phase/tests/test_*.py` via `infra/scripts/tests/test_phase_bridge.py` lines 1-9. Accepts the change because all new and existing tests pass (verified in Acceptance commands 1-2; `check_v2_actor_logs` and `collect_native_monitoring` stay compatible with minimal stub collectors).
  3. `.NET verification` offline check (`.github/workflows/dotnet-verification.yml` line 481 -> `infra/scripts/lifecycle/check-offline.sh` lines 515-525): checks shell, workflows, Terraform test paths, and `infra/scripts/phase/registry.py`. Does not reject changes to `archive.py` or its tests.
  4. `.NET verification` Gates G2-G7, Azure trigger gate, startup read budgets, and `mutation-qualification` (`.github/workflows/dotnet-verification.yml` lines 231-245, 264-301, 328, 378):
     - G2 (`scripts/check-verifier-tests.py` lines 1-30): checks `tests/Parchwell.Verifier*/` only; no files in scope touch it.
     - G3 (`scripts/mutation-gate-inputs.py` lines 1-48): checks `tests/Parchwell.Verifier.Tests/Mutation/` and Verifier `.csproj` only; no files in scope touch it.
     - G4 (`scripts/build-file-gate.py` lines 8-13): checks `*.csproj`, `*.sln*`, and `packages*.lock.json` only; no files in scope touch it.
     - G5 (`scripts/check-tests.py` lines 66-79): `path_class` returns `None` for paths outside `tests/`; our test files are under `infra/scripts/phase/tests/`, so G5 skips them cleanly.
     - G6 (`scripts/plan-scope-gate.py` lines 7-20): active only when a PR touches an admitted gated path (`A1` to `A4`); all 4 planned files are non-protected (`docs/agents/factory-merge-autonomy.md` lines 64-73), so G6 skips cleanly.
     - G7 (`scripts/workflow-gate.py` lines 4-10): checks `.github/workflows/` only; no files in scope touch it.
     - Azure trigger gate (`scripts/azure-trigger-gate.py` lines 1-25) and startup read budgets (`scripts/startup-bytes.py` lines 1-25, `docs/engineering/startup-budgets.md`): unaffected because neither `.github/workflows/` nor any budgeted file changes.
     - `mutation-qualification` (`tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py` lines 1-40): unaffected because `src/Parchwell.Kafka/` is untouched under Option A.
  5. `docs-advisory` workflow (`.github/workflows/docs-advisory.yml` lines 19-23): runs `npm run test:docs` and `npm run check:docs`; verified in Acceptance command 3 that `docs/operations/archive-smoke.md` passes with zero warnings.
  6. Runtime archive invocation (`infra/scripts/phase/phase.py` lines 322-332 loading `archive.py` and calling `execute`) and evidence-pack control verification (`infra/scripts/phase/archive_pack.py` lines 67-131 calling `infra/scripts/phase/archive.py` `verify_controls` lines 1818-1838): require `manifest['archive_complete'] is True`, `receipt['archive_complete'] is True`, `validate_manifest`, `validate_marker`, and `validate_receipt`. Accept the change because complete archives still emit `gaps: []` and valid `archive-completion.json`, while incomplete archives still emit `archive_complete: false`, `completion: null`, and `validate_gaps`-compliant `gaps` (`boundary <= 1024 <= 2048` bytes).
  7. Historical verdict reproduction scripts (`docs/operations/evidence/issue-1103-a05-verdict/make_results.py` line 261, `issue-1103-a06-verdict/make_results.py` line 296, `issue-1104-d01-verdict/make_results.py` line 334, `issue-1104-d03-verdict/make_results.py` line 228): read already-archived historical artifacts from the completed runs, not live `archive.py` output, so they are unaffected (Acceptance criterion 7).
- **(e) Sources of inputs to every check the plan defines:**
  1. `check_v2_actor_logs` per-job capture summary:
     - `item`, `configuration`, `stage`, `job`, `pod`, `uid`, `role`, `run_id`, `source_commit`: derived from frozen `phase.json`, `phase-status.json`, and `pods.json` (already cross-checked independently of the stdout log by `archive_nonledger.py` and `archive.py` lines 2145-2177).
     - `collection-status.json` (`complete is True`, `gaps == []`) and stdout `PARCHWELL_PROBE_V2_CAPTURE`: verified by existing closed-key, identity-match, `capture_shape`, ordering, and credential checks (`archive.py` lines 2152-2206) before the summary is stored.
     - Expected per-repeat `client_id` pattern `f"{pod}-r{repeat}"`: derived from `pods.json`'s `pod` name and fixed ordinal `1..5`, independent of `index.json`.
  2. Zero-client `single-action-v2` `read` acceptance in `collect_native_monitoring`:
     - `unit['mode']`, `record['stage']`, `unit['item']`, `configuration`, `run`: read from frozen `phase.json`, `phase-status.json`, and `units` (independent of `index.json`).
     - Upstream `action` job name `f"{run}-{item.lower()}-{configuration.lower()}-action"`: derived deterministically from frozen `(run, item, configuration)` (independent of both `read`'s `index.json` and `read`'s stdout capture).
     - Upstream `action` repeat outcomes (clean completion, valid client IDs, all 5 repeats `required` terminal `error` with non-null `requested`, no persisted delivery, and valid error): read from the separate upstream `action` Job's verified capture summary (independent of the `read` Job's `index.json` and independent of the `read` Job's own stdout capture, so a broken `read` pod cannot forge its own eligibility).
     - `read` Job outcomes (clean completion, valid client IDs, all 5 repeats `not_applicable_no_delivery` with null `client_id` and empty `statistics`): read from the `read` Job's verified capture summary (independent of `index.json`).
     - `native_existing` rows: read from `collector.native_existing` populated by `check_v2_actor_logs` from stdout statistics (independent of `index.json`).
     - `document['clients']`, `document['capture_complete']`, `document['diagnostics_truncated']`: read from the `index.json` being judged (previously shape- and identity-validated by `archive_native_monitoring.index()`).
  3. Harmless OTel projection diagnostic acceptance in `collect_native_monitoring`:
     - `unit['mode']`, required client-ID list, clean completion, client-ID validity, and duplicate-existing-row flag: read from frozen `units` and the Job's verified capture summary (independent of `index.json`).
     - Allowed projection diagnostic set `{'admission_limit', 'counter_reset'}`: fixed constant in `archive.py` (independent of `index.json`).
     - `document['clients']`, each client's `client_id`, `build_status`, `report_count`, `raw_sources`, `diagnostics`, `capture_complete`, and `document['diagnostics_truncated']`: read from the `index.json` being judged; `client_id` tuple is compared against the independent required client-ID list, contiguous `1..report_count` coverage is verified directly, and every `raw_chunk` and `existing_capture` entry is still cryptographically verified against blob bytes / `collector.native_existing`.
  4. Actionable gap `boundary` formatter:
     - Token table and `1024`-byte UTF-8 cap: fixed constants in `archive.py`.
     - Input diagnostic codes: read from `index.json` only after `archive_native_monitoring.index()` enforces `r'[a-z][a-z0-9_]{0,127}'` and `MAX_DIAGNOSTICS = 128`.
- **(f) Moved startup-budgeted rule text:** `none`. None of the four planned files appears in any cell's `reads` list in `docs/engineering/startup-budgets.md` at `4f9043704189f38f8c5a62424e4b5c1442755370`.

## Sources

### Repository files at `4f9043704189f38f8c5a62424e4b5c1442755370`

- `infra/scripts/phase/archive.py` (lines 404-413, 1046-1065, 1818-1838, 2134-2222, 2378-2465, 2560-2665)
- `infra/scripts/phase/archive_native_monitoring.py` (lines 1-117)
- `infra/scripts/phase/archive_nonledger.py` (lines 1-235)
- `infra/scripts/phase/archive_pack.py` (lines 67-131)
- `infra/scripts/phase/phase.py` (lines 315-340)
- `infra/scripts/phase/probe_v2.py` (lines 15-40, 420-430, 650-730)
- `infra/scripts/phase/tests/test_archive_native_monitoring.py` (lines 1-204)
- `infra/scripts/phase/tests/test_archive_inventory_integration.py` (lines 223-260, 625-760, 1110-1245)
- `infra/scripts/tests/test_phase_bridge.py` (lines 1-9)
- `infra/scripts/lifecycle/check-offline.sh` (lines 515-525)
- `src/Parchwell.Kafka/Statistics/KafkaNativeMonitoringCapture.cs` (lines 35-45, 100-246, 315-340)
- `src/Parchwell.Kafka/Statistics/KafkaNativeMetricState.cs` (lines 10-80, 125-171)
- `src/Parchwell.Kafka/Statistics/KafkaNativeMetricCatalogue.cs` (lines 200-217)
- `src/Parchwell.Kafka/Telemetry/ParchwellTelemetryServiceCollectionExtensions.cs` (lines 80-95)
- `src/Parchwell.LoadGen/Common/Monitoring/NativeMonitoringHost.cs` (lines 15-94)
- `src/Parchwell.LoadGen/SingleActionV2/ProbeV2Host.cs` (lines 140-170)
- `src/Parchwell.LoadGen/SingleActionV2/ProbeV2Inputs.cs` (lines 10-65)
- `src/Parchwell.LoadGen/SingleActionV2/ProbeV2SessionFactory.cs` (lines 25-95)
- `src/Parchwell.LoadGen/SingleActionV2/ProbeV2Stage.cs` (lines 1-62)
- `src/Parchwell.LoadGen/SingleActionV2/ProbeV2Worker.cs` (lines 25-170)
- `docs/operations/archive-smoke.md` (lines 85-143)
- `docs/operations/evidence/issue-1103-a05-verdict/make_results.py` (lines 261, 397-446)
- `docs/operations/evidence/issue-1103-a06-verdict/make_results.py` (lines 296, 475-520)
- `docs/operations/evidence/issue-1104-d01-verdict/make_results.py` (lines 334)
- `docs/operations/evidence/issue-1104-d03-verdict/make_results.py` (lines 228)
- `docs/adr/review-map.md` (lines 1-267)
- `docs/agents/antigravity.md` (lines 40-52)
- `docs/agents/factory-merge-autonomy.md` (lines 60-80)
- `docs/engineering/startup-budgets.md` (lines 1-120)
- `.github/workflows/dotnet-verification.yml` (lines 35-45, 231-245, 264-301, 325-335, 375-385, 470-485)
- `.github/workflows/docs-advisory.yml` (lines 1-23)
- `scripts/docs-skip-gate.py` (lines 1-35)
- `scripts/check-tests.py` (lines 60-85)
- `scripts/check-verifier-tests.py` (lines 1-30)
- `scripts/mutation-gate-inputs.py` (lines 1-48)
- `scripts/build-file-gate.py` (lines 1-20)
- `scripts/plan-scope-gate.py` (lines 1-25)
- `scripts/workflow-gate.py` (lines 1-15)
- `scripts/azure-trigger-gate.py` (lines 1-25)
- `scripts/startup-bytes.py` (lines 1-25)
- `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py` (lines 1-40)
- `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` (lines 1-20)

### Recorded GitHub Actions artifacts (read via `gh api`, 2027-01-02)

- A05 run `52947705609` (`2026-12-31`, commit `9dc28e553be36c8f218b8742608e7abb8c744851`): archive artifact `18328316707`, candidates artifact `18326824146`, pods artifact `18326759143`.
- D01/D03 run `53138957306` (`2027-01-01`, commit `06558ef42cfd1c1b9e189495db31e7f16d4ddfcd`): archive artifact `18405490578`, candidates artifact `18405255896`, pods artifact `18404423559`.
- A06 run `53168397515` (`2027-01-01`, commit `9162c07cd9f5e495638846c5af1f658560d592d4`): archive artifact `18415963294`, candidates artifact `18415329775`, pods artifact `18416602140`.

### External official documentation and verification (Plan rule 1)

- Pinned `librdkafka` `v2.16.0` `brokers.*.req.*` emission (`rd_kafka_stats_emit_broker_reqs`, 27 producer keys / 28 consumer keys): read via Python `urllib` from [confluentinc/librdkafka v2.16.0 `src/rdkafka.c`](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka.c#L1767-L1845) (read 2027-01-02) and independently verified locally on 2027-01-02 with pinned `Confluent.Kafka` `2.16.0` (`dotnet run` in scratch workspace).
- Pinned `librdkafka` `v2.16.0` KIP-1102 re-bootstrap broker replacement and counter zeroing (`metadata.recovery.strategy=rebootstrap`, `rd_kafka_rebootstrap`): read via Python `urllib` from [confluentinc/librdkafka v2.16.0 `src/rdkafka.c`](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka.c#L2260-L2295) (read 2027-01-02) and locally reproduced on 2027-01-02 with pinned `Confluent.Kafka` `2.16.0` against `192.0.2.1:9093` (observed `LOG [REBOOTSTRAP]: Starting re-bootstrap sequence`, `Decommissioning 1 broker(s): re-bootstrap`, `Added new broker with NodeId -1`, `connects` dropping `1 -> 0`, and `wakeups` dropping `4 -> 0`).

## Reading list

```reading-list
base 4f9043704189f38f8c5a62424e4b5c1442755370
change infra/scripts/phase/archive.py
change infra/scripts/phase/tests/test_archive_native_monitoring.py
change infra/scripts/phase/tests/test_archive_inventory_integration.py
change docs/operations/archive-smoke.md
section infra/scripts/phase/archive.py symbol validate_gaps
section infra/scripts/phase/archive.py symbol Collector
section infra/scripts/phase/archive.py symbol verify_controls
section infra/scripts/phase/archive.py symbol check_v2_actor_logs
section infra/scripts/phase/archive.py symbol collect_native_monitoring
section infra/scripts/phase/archive.py lines 2560-2665
section infra/scripts/phase/archive_native_monitoring.py symbol index
section infra/scripts/phase/archive_native_monitoring.py symbol chunk
section infra/scripts/phase/archive_nonledger.py symbol collect
section infra/scripts/phase/archive_pack.py symbol verify_pack
section infra/scripts/phase/phase.py lines 315-340
section infra/scripts/phase/probe_v2.py lines 15-40
section infra/scripts/phase/probe_v2.py symbol job_name
section infra/scripts/phase/probe_v2.py lines 650-730
section infra/scripts/phase/tests/test_archive_native_monitoring.py lines 1-204
section infra/scripts/phase/tests/test_archive_inventory_integration.py symbol publish_v2_actor
section infra/scripts/phase/tests/test_archive_inventory_integration.py lines 625-760
section infra/scripts/phase/tests/test_archive_inventory_integration.py lines 1110-1245
section infra/scripts/tests/test_phase_bridge.py lines 1-9
section infra/scripts/lifecycle/check-offline.sh lines 515-525
section infra/scripts/phase/registry.py lines 1-30
section src/Parchwell.Kafka/Statistics/KafkaNativeMonitoringCapture.cs lines 35-45
section src/Parchwell.Kafka/Statistics/KafkaNativeMonitoringCapture.cs lines 100-246
section src/Parchwell.Kafka/Statistics/KafkaNativeMonitoringCapture.cs lines 315-340
section src/Parchwell.Kafka/Statistics/KafkaNativeMetricState.cs lines 10-80
section src/Parchwell.Kafka/Statistics/KafkaNativeMetricState.cs lines 125-171
section src/Parchwell.Kafka/Statistics/KafkaNativeMetricCatalogue.cs lines 200-217
section src/Parchwell.Kafka/Telemetry/ParchwellTelemetryServiceCollectionExtensions.cs lines 80-95
section src/Parchwell.LoadGen/Common/Monitoring/NativeMonitoringHost.cs lines 15-94
section src/Parchwell.LoadGen/SingleActionV2/ProbeV2Host.cs lines 140-170
section src/Parchwell.LoadGen/SingleActionV2/ProbeV2Inputs.cs lines 10-65
section src/Parchwell.LoadGen/SingleActionV2/ProbeV2SessionFactory.cs lines 25-95
section src/Parchwell.LoadGen/SingleActionV2/ProbeV2Stage.cs lines 1-62
section src/Parchwell.LoadGen/SingleActionV2/ProbeV2Worker.cs lines 25-170
section docs/operations/archive-smoke.md heading Phase evidence retention
section docs/operations/evidence/issue-1103-a05-verdict/make_results.py lines 255-270
section docs/operations/evidence/issue-1103-a05-verdict/make_results.py lines 397-446
section docs/operations/evidence/issue-1103-a06-verdict/make_results.py lines 290-305
section docs/operations/evidence/issue-1103-a06-verdict/make_results.py lines 475-520
section docs/operations/evidence/issue-1104-d01-verdict/make_results.py lines 328-342
section docs/operations/evidence/issue-1104-d03-verdict/make_results.py lines 220-235
section AGENTS.md lines 30-75
section infra/scripts/lifecycle/command.py lines 1-30
section docs/adr/ADR-020.md lines 1-41
section docs/adr/review-map.md heading Records
section docs/agents/antigravity.md heading Plan check
section docs/agents/factory-merge-autonomy.md lines 60-80
section docs/engineering/startup-budgets.md lines 1-40
section .github/workflows/dotnet-verification.yml lines 35-45
section .github/workflows/dotnet-verification.yml lines 231-245
section .github/workflows/dotnet-verification.yml lines 264-301
section .github/workflows/dotnet-verification.yml lines 325-335
section .github/workflows/dotnet-verification.yml lines 375-385
section .github/workflows/dotnet-verification.yml lines 470-485
section .github/workflows/docs-advisory.yml lines 1-23
section scripts/docs-skip-gate.py lines 1-35
section scripts/check-tests.py lines 60-85
section scripts/check-verifier-tests.py lines 1-30
section scripts/mutation-gate-inputs.py lines 1-48
section scripts/build-file-gate.py lines 1-20
section scripts/plan-scope-gate.py lines 1-25
section scripts/workflow-gate.py lines 1-15
section scripts/azure-trigger-gate.py lines 1-25
section scripts/startup-bytes.py lines 1-25
section scripts/mac-checks.sh lines 355-375
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py lines 1-40
section tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json lines 1-20
```

## Open questions for Hari

- **Q1 (Option A vs Option B -- archive-only vs also changing `src/Parchwell.Kafka/`):** This plan specifies **Option A (recommended)**: resolve all three causes and add actionable gap reasons solely in `infra/scripts/phase/archive.py` (+ tests and `docs/operations/archive-smoke.md`), amending item 5 of `#494 decision 6926572789` for `single-action-v2` only.
  - **Option A trade-offs (planned above):** Zero changes to `src/Parchwell.Kafka/` (so no renewal of `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`, whose qualification budget is `4500 s` at line 2, and no new mutation campaign on `main`), zero changes to `index.json` wire schema, and 100% raw statistics report retention and SHA-256 verification. Trade-off: in `index.json` itself, `capture_complete` stays `false` for those three cases while `archive.py` verifies completeness, and OTel metric emission to Application Insights for `kafka.librdkafka.broker.req` still stops admitting new tuples on client 5 of 5 (beyond the 2000-tuple cap).
  - **Option B alternative:** In addition to the archive changes (or instead of accepting `admission_limit` / `counter_reset` in `archive.py`), also edit `src/Parchwell.Kafka/` to separate raw-capture completeness from OTel projection diagnostics and/or raise `MaxTuples` / `CardinalityLimit` above 2500. Trade-off: edits shared mutation inputs under `src/Parchwell.Kafka/` (60 of 61 tracked files are in `c5-runtime-qualification.json` `shared_inputs`), requiring a renewal of `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` (`4500 s` qualification budget) and a new passing mutation campaign on `main` before future verdicts can publish.
  - **Decision requested:** Confirm **Option A** (approve this plan as written, amending `#494 decision 6926572789` item 5 for `single-action-v2`) or choose **Option B** (in which case this plan will be revised to add the `src/Parchwell.Kafka/` and `tests/Parchwell.Kafka.Tests/` scope).

## Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a pinned external contract, a requirement, an invariant, a safety or spend bound, or any protected path outside `Scope`. It does not stop solely because an unpredicted coupled non-protected test (outside `tests/Parchwell.Verifier*/`) or non-protected internal file requires updating to satisfy existing compilation, analyzer, architecture, or regression checks, or because unit-test literal fixture values were left to code and review gates, provided no pinned external contract, requirement, invariant, safety or spend bound, or test-weakening gate (`G5`) is violated, and each unpredicted coupled non-protected file update is recorded (path, reason, and check satisfied) in the pull request's implementation notes.
