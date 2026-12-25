Revision: 2

Changes since revision 1 (`fff59fe7cb9d21c19cb0a5f71b00daf0c9a0eccd`), for [plan check 8064763928](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1023#issuecomment-8064763928):
- Finding 1: the truncation check no longer expects the banner first. It has a literal predicate and a test (3B.4, S8, D5).
- Finding 2: enabling waits until no old CoreDNS pod is listed (3B.4 step 6).
- Finding 3: `reconnects` has one exact formula, taken from when librdkafka raises `disconnects` (3B.5, S5).
- Findings 4 and 5: the check's literal texts, in 1b, 3B.6 and D6.
- Non-blocking findings: the order in `test_workflow.py` line 141; three step names (3C.1); how a shared pod address is judged, now from a log position taken at the start of each trial, so earlier pods cannot count (3B.4, 3B.5); answer (b); the reading list.
- The extra log read raises the worst case of a trial from 4410 s to 4530 s (3B.3).

Findings 1 to 3 change contracts, so this revision gets a new check.

# Plan: K04 DNS and reconnect smoke (k04-dns-smoke)

This plan builds a diagnostic smoke for K04. The smoke turns on CoreDNS query logging, runs a subject and a witness consumer four times, makes the subject's broker connection close and reopen, and counts the DNS queries each member sent for the Event Hubs name. Its evidence lets a later K04 scenario plan choose the reconnect cause and write the expected outcome. It publishes nothing and decides no verdict.

**Read this first.** The librdkafka 2.16.0 source shows that K04's two configurations probably cannot differ (section 1b). A reconnect resolves the name again whenever the last resolution is older than `broker.address.ttl`. The connections here live for tens of seconds, so 1000 ms has always passed. The smoke tests that reading before Hari pays for a scenario run of 2 to 2.5 hours.

Base commit: `main` at `114f319c078f06e4c694d6142b76b2b7f6629b5a`. Every repository citation is read at that commit unless another ref is named. Plan branch `claude/1023-plan`.

## 1. Goal and authority

The issue's `Outcome`, quoted:

> A published result says how many DNS queries one resolution of the Event Hubs name costs under `ndots:5` on our cluster, and how many queries follow a reconnect with `broker.address.ttl` at 1000 and at 0.

The issue's `Acceptance criteria`, quoted and numbered by this plan:

> 1. A smoke on our cluster has recorded each open point under "Why" that needs the cluster, before the scenario's reconnect cause and expected outcome are approved.
> 2. The scenario run has two configurations that differ only in the subject's `broker.address.ttl`, 1000 and 0.
> 3. Each counted query is attributed to a member by its pod IP address.
> 4. The published result says how a reconnect was shown, and does not present a disconnection alone as a reconnect.
> 5. Hari has approved what is published from the DNS query logs. No name outside that approval appears in a public artifact, issue or file.
> 6. The plan states whether the query logs are ingested into Log Analytics, and at what cost.
> 7. CoreDNS query logging is off after every run that turned it on, whether the run passed or failed.
> 8. The published result states as not tested: a reduced `ndots` or a trailing-dot name, and an address change behind the Event Hubs name during a run.
> 9. Each Azure dispatch, smokes included, followed a passing rehearsal of the same `main` commit, and the plan states what that rehearsal cannot show.

This plan meets 1 and 6, and meets 3, 5, 7 and 9 for the smoke. It prepares 4. Criteria 2 and 8, and the scenario half of 3, 4, 5, 7 and 9, belong to the K04 scenario plan (section 11).

Goal. After the three pull requests merge, one `Rehearsal K04` run passes on a `main` commit, and one dispatch of `.github/workflows/k04-dns-smoke.yml` on that commit produces `k04-dns-smoke.json` with four trials. Section 3B.6 maps each open point of the issue to the key that answers it.

Authority, in creation order (catch-up of #1023 and its parent #911 on 2026-12-25, by `gh api`):
- The issue body of #1023: split entry 7 of #911; predecessors 917, 918, 920 and 921, all merged (`gh api .../pulls/<n>`, 2026-12-15T06:29:26Z to 19:51:16Z).
- [Decision 8064419436](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1023#issuecomment-8064419436) adopts, from #911:
  - [7680251244](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680251244) points 1, 6 and 7: K04 captures queries with CoreDNS query logging through `coredns-custom` in `kube-system`, on for the K04 job only and removed after. Hari states that the workflow identity has cluster admin.
  - [7680406943](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680406943) point 2: what is published as not tested.
  - [7680682399](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680682399): the split, its order, and the item approval for every child.
  - [7680779863](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680779863) points 4 and 7: the rehearsal extension; a CoreDNS restart before the test; attribution by pod address; an always-run cleanup; the ingestion and cost statement.
  - [7688749440](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7688749440) point 1: the K04 answers merged in ADR-022.
- docs/adr/ADR-022.md "Amendment 3: K02, K03-consumer and K04" (lines 148 to 181), and docs/adr/ADR-020.md line 20, which lets the workflow apply and delete the ConfigMap, restart `coredns` and collect its logs for K04 only.
- docs/blueprint.md section 12, the K04 row (line 736) and note (line 752).

Evidence, not authority: [control action 7729004855](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7729004855) (section 1c answers it); the smoke plans of #922, #946 and #982, whose module, rehearsal and workflow shape this plan copies.

Reading taken (docs/agents/factory.md "Act or ask"). Criterion 1 puts the smoke before approval of the reconnect cause and the expected outcome. I read that as two plans: this one, then the scenario plan. K02, K03-consumer and K03-producer did the same. Q1 asks Hari to confirm.

Approval route. The plan names runs in the `parchwell-scenarios` environment and changes protected paths, so it is reserved to Hari (docs/agents/factory-control.md "Plan approval", reserved items 2, 4 and 9). Its `## Approval` needs his thumbs-up (docs/agents/factory.md "Item lifecycle" step 3).

## 1a. Plan template

```
Item: K04 DNS lookups and re-resolution on reconnect: smoke (diagnostic, before the K04 scenario plan)
Hypothesis: none decided. Recorded only.
Decision rules: recorded only; the evidence decides no validity and no verdict.
Configurations: one: scenario K04, configuration C0. The subject's trial settings are in 3B.2; the witness keeps the baseline.
Fault injected: none. The subject pauses its own partitions, inside its own process, so its broker connection goes idle.
Measures: the evidence file of 3B.5.
Repeats: 4 trials in one dispatch (a diagnostic, not a scientific run).
Repeat timeline: section 3B.3, "Timeline".
Harness changes needed: K04 in the loader, worker, load generator and chart; the pause schedule and connection rows (3A); CoreDNS logging steps, the smoke module and its rehearsal (3B); the smoke workflow (3C).
Enforced checks: (1) the loader's K04 entry; (2) the worker's trial-settings check; (3) the chart schema rule; (4) phase.py's refusal; (5) the CoreDNS preconditions. Listed with their inputs in 8a (e).
Expected outcome file: none; the smoke is not scientific.
```

## 1b. What the source says about the two settings

Read at tag v2.16.0, the pinned version (`Directory.Packages.props` line 9), L1:
- `rd_kafka_broker_resolve` (`rdkafka_broker.c` line 1185) drops the cached address list when `last resolution + broker.address.ttl < now`, or when the broker's node name changed, and then calls `getaddrinfo`. `rd_kafka_broker_connect` (line 2366) raises `connects` and then calls it, except on a handle that has no address yet, where it returns first (lines 2375 to 2394).
- So a reconnect more than 1000 ms after that broker handle's last resolution resolves again at 1000 and at 0 alike. Only an attempt within 1000 ms of the last resolution can differ. That needs a connection that fails almost at once.
- The cache belongs to one broker handle, not to the client. `rd_kafka_broker_update` (line 6026) adds a new handle for a broker learned from metadata. So one consumer resolves the same name separately for its bootstrap, learned and group coordinator handles (inference from the code).
- A paused partition is not fetched (`rdkafka_fetcher.c` line 3754), and an idle connection closes after `connections.max.idle.ms` (`rd_kafka_broker_idle_check`, line 4774). After a resume, the fetch needs a connection, so the client reconnects (inference from `rd_kafka_broker_consumer_serve`).

This settles the issue's third open point as a reading of source, not a measurement. Trials 2 and 3 measure it.

## 1c. Answers to control action 7729004855

1. Limits rule. ADR-022 Amendment 3 gives K04 none. This smoke records each member's cgroup limits and judges nothing. Recommended for the scenario plan: both members must show the chart's 1500 millicores and 4 GiB, with one sentence added to the ADR, which Hari merges (section 11).
2. Publication. The raw CoreDNS logs stay in the runner's private directory and are never uploaded, printed or archived. The public evidence holds counts, query types, response codes and three name classes, and no DNS name (3B.4). Q3 asks Hari to approve that.
3. Showing a reconnect. A reconnect is a lost connection on a broker handle after which the same handle was `UP` again (3B.5). A disconnection alone is never counted.

## 2. Scope

Three pull requests, in this order: `k04-member`, `k04-smoke-script`, `k04-smoke-workflow`. Each merges green on its own, and each is built after the one before it has merged. #1024 is planned at the same time and may touch the same lists; where a pinned list has gained another entry, `K04` is added after it and nothing else changes.

### 2.1 Pull request 1: `k04-member`

1. `scenarios/K04/scenario.yaml` (new; 3A.1).
2. `src/Parchwell.Scenarios/Loading/ConsumerProcessingDefinitionReader.cs` and `src/Parchwell.Scenarios/Contracts/ScenarioContracts.cs` (3A.2).
3. `src/Parchwell.Enrichment/ConsumerProcessing/`: `ConsumerProcessingOptions.cs`, `ScenarioConsumerProcessingPlanSource.cs`, `ConsumerProcessingPlan.cs`, `ConsumerProcessingWorker.cs`, `ConsumerRecordCodec.cs`, and new files in that folder (3A.3 to 3A.5); `src/Parchwell.Enrichment/Program.cs` only if a new read needs registering.
4. `src/Parchwell.Enrichment/Parchwell.Enrichment.csproj` and `src/Parchwell.LoadGen/Parchwell.LoadGen.csproj`: one `Content` line each for `scenarios/K04/scenario.yaml`.
5. `src/Parchwell.LoadGen/Run/Input/LoadGenHostOptions.cs`: `IsAcceptedPair` (line 67) and its comment admit K04 as K03.
6. `charts/parchwell/templates/_consumer.tpl`, `charts/parchwell/values.schema.json`, `charts/parchwell/tests/test_consumer_chart.py` (3A.6).
7. Tests under `tests/Parchwell.Scenarios.Tests/`, `tests/Parchwell.Enrichment.Tests/ConsumerProcessing/`, `tests/Parchwell.LoadGen.Tests/Host/`, and `tests/Parchwell.ArchitectureTests/DeploymentContracts/` (`EnrichmentScenarioPackagingTests.cs` and `ChartContractTests.cs`).
8. `docs/operations/scenario-contract.md` and `docs/operations/chart-contract.md`.
9. `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`, only as `renew` writes it (3A.7).

Hari merges it, because it changes `/scenarios/` and `*.csproj`.

### 2.2 Pull request 2: `k04-smoke-script`

1. `infra/scripts/phase/coredns_logging.py` and `infra/scripts/phase/k04_dns_smoke.py` (new).
2. `infra/scripts/phase/phase.py`: `SCENARIOS`, `CONSUMER_SCENARIOS`, `Phase.values`, `Phase.render` and the `smoke` table in `main` (3B.1). Nothing else.
3. `infra/scripts/phase/rehearsal.py` (3B.7).
4. Tests: `infra/scripts/phase/tests/test_coredns_logging.py` and `test_k04_dns_smoke.py` (new); `test_rehearsal.py` and `test_phase.py` (new cases, and `test_h1_no_smoke_path_remains` as 3B.7 sets); and these pinned lists, each gaining `'K04'` at its end and nothing else: `test_workflow.py` line 141 (which then ends `'K02', 'K03', 'K03-producer', 'K04'`), `test_c06_static_smoke.py` line 411, and the `CONSUMER_SCENARIOS[-2:]` assertions of `test_k02_cpu_smoke.py` line 336 and `test_k03_memory_smoke.py` line 360, which become `[-3:]` with `('K02', 'K03', 'K04')`.
5. `docs/operations/k04-dns-smoke.md` (new) and `docs/operations/rehearsal.md`.

### 2.3 Pull request 3: `k04-smoke-workflow`

1. `.github/workflows/k04-dns-smoke.yml` (new; 3C.1) and `.github/workflows/scenario-rehearsal.yml` (the option `- K04` at the end of the list, and nothing else). Hari merges both.
2. `infra/scripts/phase/phase.py`: `REHEARSAL_GATED` (line 1897) gains `"K04"` at its end, and the comment above it names this plan.
3. `infra/scripts/lifecycle/dispatch-state.py`: `WORKFLOWS` (line 19) gains `"k04-dns-smoke.yml"` at its end.
4. `infra/scripts/lifecycle/check-offline.sh`: the new workflow joins the three lists at lines 58, 165 and 168, beside `k03-producer-smoke.yml`.
5. Tests: `infra/scripts/tests/test_k04_dns_smoke_workflow.py` (new); `infra/scripts/tests/test_dispatch_state.py` (the `WORKFLOWS` assertion at line 195, one empty page beside line 93, and each `assertEqual(<n>, len(http.calls))` whose lookup now requests the new workflow becomes `<n + 1>`); `infra/scripts/phase/tests/test_storage_readiness_workflow.py` (one map entry after line 40); `test_workflow.py` line 1063; `test_phase.py` line 2712, which becomes `self.assertEqual(('K03', 'K03-producer', 'K04'), phase.REHEARSAL_GATED[-3:])`, and one gate case.
6. `docs/operations/k04-dns-smoke.md` ("Workflow") and `docs/operations/rehearsal.md` (the option list and "The gate").

Paths that must not change in any of the three: `results/`, every `expected.yaml`, every `scenario.yaml` but K04's, `scenarios/profiles/`, `src/Parchwell.Kafka/`, `src/Parchwell.Verifier/`, `.github/workflows/scenario.yml`, `infra/persistent/`, `infra/ephemeral/`, `infra/cluster/`, `infra/scripts/lifecycle/lifecycle.sh`, `docs/adr/`, `docs/blueprint.md`, `AGENTS.md`, `CLAUDE.md`, and the other smoke modules. The new module may import and call `k02_cpu_smoke.py`, as `k03_memory_smoke.py` does, and never patches it.

## 3. External contracts

### 3A. `k04-member`

#### 3A.1 `scenarios/K04/scenario.yaml`

Byte-equal to `scenarios/K03/scenario.yaml` except: `id: K04`; `profile: profiles/c01-consumer.yaml`; and `consumer_processing.configurations` is

```yaml
    C0:
      record_connections: true
    C1:
      record_connections: true
```

The window stays 480000 ms and the deadline 30000 ms. C0 and C1 do not differ yet. The scenario plan adds `broker.address.ttl` and the reconnect cause, as K02 and K03 added their limits after their smokes.

#### 3A.2 Loader

K04 is a new item kind. Each configuration entry holds exactly `record_connections`, the plain boolean `true`. A missing or extra key, or a value that is not a plain boolean, is `consumer_processing_shape`; `false` is `consumer_processing_literal`. The definition gains the set `RecordsConnections`, holding C0 and C1 for K04 and empty for every other item. `ExpectedOverrides` stays `[]` for K04.

#### 3A.3 Worker: admission and trial settings

`ConsumerProcessingOptions`, the plan source and `IsAcceptedPair` admit K04 with C0 or C1. K04 records consumer errors, and both members process by waiting.

Four new optional options, all present or all absent: `BrokerAddressTtlMs`, `ConnectionsMaxIdleMs`, `PauseCount`, `PauseMs`. They are allowed only for scenario K04 and role `subject`, and only as one of the four rows of 3B.2. Anything else fails with `consumer_identity_invalid`. When present, the worker sets `broker.address.ttl` and `connections.max.idle.ms` on its consumer configuration before it writes the registration marker, so `effective_settings` shows them. When absent, both keep the baseline (1000 and 0, `BaselineSettingsCatalog.cs` lines 71 to 74).

These options serve the smoke only. The scenario plan replaces them with declared configurations and removes them (section 11).

#### 3A.4 Worker: pause schedule

WHEN `PauseCount` is above 0, THEN pause k (1 to `PauseCount`) starts at the first loop pass at or after 60000 + (k - 1) x 60000 ms from the start of the member's window. The subject calls `Pause` on its whole assignment, keeps calling `Consume` for `PauseMs`, buffers any message that call returns, then calls `Resume` on the partitions it still holds and processes the buffer in order. This is C03's in-process pause (`ConsumerProcessingWorker.cs`, `ProcessAsync`, mode `pause`). It sends no signal, starts no process and needs no workflow action, so it needs no ADR-020 amendment (ADR-022 Amendment 3 "Reconnects").

Each pause appends two rows: `{"schema_version":1,"kind":"pause","instance_id":...,"row_sequence":...,"event":"started"|"ended","pause_number":k,"event_utc":...}`.

#### 3A.5 Worker: registration and connection rows

A K04 registration marker carries, after `group_id` and before `effective_settings`, in this order: `cgroup_v2`, `cpu_max`, `memory_max` (read as K03 reads them), `resolv_ndots`, `resolv_search_count`, `resolv_nameserver_count`. The last three come from one read of `/etc/resolv.conf`: the integer of the last `ndots:` option, and the number of entries on the last `search` line and of `nameserver` lines. An unreadable file gives three nulls; a readable file with no `ndots` gives null for that key. No search domain or address is recorded, because a search domain can be an internal name.

WHEN a K04 member receives a statistics callback before `Close` returns, THEN it appends one row: `{"schema_version":1,"kind":"connections","instance_id":...,"row_sequence":...,"brokers":[...],"event_utc":...}`. Each `brokers` item holds, in order, `source`, `node_id`, `state`, `connects`, `disconnects`, `txidle_us`, `rxidle_us`, from the statistics fields `source`, `nodeid`, `state`, `connects`, `disconnects`, `txidle` and `rxidle` (L2). Items are ordered by `source`, then `node_id`. Brokers with source `internal` are left out. The broker name is never written. A missing or mistyped field is null, and text that is not JSON gives an empty list. The interval is the baseline 15000 ms. K04 members write no `statistics` and no `resource` row.

Every other scenario's marker and rows stay byte-equal.

#### 3A.6 Chart

- K04 joins the consumer scenario list and the two `fail` messages of `_consumer.tpl` (lines 2, 14 and 139), and each scenario list of `values.schema.json` that names K03 for the consumer route.
- A new optional runtime object `consumer_reconnect` with exactly the integer keys `broker_address_ttl_ms`, `connections_max_idle_ms`, `pause_count` and `pause_ms`. The schema accepts only the four rows of 3B.2, and only for scenario K04 with mode `consumer-subject`.
- WHEN it is set, THEN the member container gets `ConsumerProcessing__BrokerAddressTtlMs`, `ConsumerProcessing__ConnectionsMaxIdleMs`, `ConsumerProcessing__PauseCount` and `ConsumerProcessing__PauseMs`. WHEN it is not set, THEN the rendered Job is byte-equal to today's form for the scenario.

#### 3A.7 Mutation qualification

`k04-member` changes shared mutation inputs (`src/Parchwell.Scenarios/`) and no mutation target. After the cold review clears it, the implementer runs acceptance command A3. WHEN it reports only shared inputs, THEN the implementer runs `c5_runtime.py renew` with the basis `K04 member (issue 1023, items/1023/plan-k04-dns-smoke.md): shared inputs only; no consumer target changes.` and commits what it writes. WHEN it reports a target re-measurement, THEN the implementer stops (section 12). This is the route of plan k03-memory-smoke 3A.8.

### 3B. `k04-smoke-script`

#### 3B.1 phase.py

`SCENARIOS` gains `"K04": {"C0": "C0"}` at its end, and `CONSUMER_SCENARIOS` gains `"K04"` at its end. `values` and `render` gain the keyword `consumer_reconnect=None`. WHEN it is set and the mode is not `consumer-subject` or the scenario is not K04, THEN they raise `Failure("consumer_reconnect_unsupported")` before any command runs. The `smoke` table gains `prepare-k04-dns-smoke`, `run-k04-dns-smoke`, `collect-k04-dns-smoke` and `cleanup-k04-dns-smoke`. `prepare` calls `prepare_shared("K04", "C0", "C0", "k04s", purpose="k04_dns_smoke", run_kind="smoke")`.

#### 3B.2 Trials

| Trial | `broker_address_ttl_ms` | `connections_max_idle_ms` | `pause_count` | `pause_ms` | What it shows |
|---|---:|---:|---:|---:|---|
| 1 | 1000 | 0 | 0 | 0 | Queries for the first connections, with no planned reconnect |
| 2 | 1000 | 10000 | 5 | 20000 | Reconnects after a client idle close, baseline TTL |
| 3 | 0 | 10000 | 5 | 20000 | The same with TTL 0 |
| 4 | 1000 | 0 | 1 | 300000 | Whether a long pause alone makes the connection close, with no extra setting |

Why these values:
- `connections.max.idle.ms` 10000 closes a quiet connection after 8 to 10 s, because librdkafka takes off up to 2000 ms of jitter (L1, line 4774). The baseline heartbeat is 3000 ms, so the coordinator connection never gets that quiet. A 20 s pause leaves at least 10 s for the close.
- Trials 2 and 3 set it to the same value, so they differ only in the TTL.
- Trial 4 needs no extra setting. Azure closes idle connections after 240 s (L5), and A04 measured idle closes with the client's own close disabled (`results/A04/2026-11-03.md`, configuration C0). A04 raised both metadata timers to 900000 ms. The baseline refreshes metadata sooner, which may keep the connection busy, so the outcome here is unknown.

#### 3B.3 One run

`run` does this:
1. Enable query logging (3B.4). WHEN that fails, THEN no trial starts and each has the reason that step gives.
2. The consumer storage access check of the K02 module.
3. Confirm logging: poll every 5 s, for at most 60 s, until some CoreDNS pod log holds a query line. The storage check resolves names, so it causes some. WHEN none appears, THEN the reason is `query_logging_not_confirmed`.
4. The four trials, each saved before the next starts.

A trial is the K02 module's steps 1 to 7 (`docs/operations/k02-cpu-smoke.md` "Trials and bounds") with these changes: step 1 renders the subject with its row of 3B.2; step 3 also records each pod's `status.podIP`; and it reads the CoreDNS logs at its start and its end (3B.4) and counts (3B.5). The caps are the K02 module's: readiness 300 s, member end 900 s, final read 300 s and run budget 16200 s. The start read has its own cap of 120 s, so a trial's worst case is 4410 + 120 = 4530 s. The end read falls inside the final read's 300 s.

Timeline. Pauses start 60, 120, 180, 240 and 300 s into the subject's 480 s window in trials 2 and 3, and the last ends at 320 s. In trial 4 the pause runs from 60 to 360 s. Every pause therefore ends at least 120 s, or eight statistics reports, before the window closes. The load is `c01-consumer`: 4 attempts per second for 150 s, after both members are ready. No verifier runs, so no verifier completion rule applies.

Bounds (computed by script, 2026-12-25). Enabling takes at most 600 s and the storage check at most 1800 s. With three trials at their worst case that is 15990 s, inside the 16200 s budget. A fourth would reach 20520 s, so it would be `run_budget_exhausted`. Trial 4 is last because the other three matter more.

Expected time: about 55 to 65 min for the `smoke` job (estimate, 2026-12-25, from the K03 memory smoke's 2959 s job 156345419919, with the same window and trial count, plus the CoreDNS steps; not measured).

#### 3B.4 CoreDNS query logging (`coredns_logging.py`)

Every `kubectl` command names `-n kube-system` and `--request-timeout=30s`.

Enable, in order:
1. `kubectl auth can-i` for `get`, `create`, `patch` and `delete` on `configmaps`; `get` and `patch` on `deployments.apps`; `list` on `pods`; and `get` on `pods --subresource=log`. Each answer is recorded. WHEN one is not `yes`, THEN stop with `coredns_not_permitted`.
2. Read ConfigMap `container-azm-ms-agentconfig`. WHEN it exists, THEN stop with `log_agent_configured`, because the default that keeps `kube-system` logs out of Log Analytics may not hold (section 7, D3).
3. Read ConfigMap `coredns-custom` and record its state: `absent`, `empty` (no `data` key), `ours` (only our key) or `in_use` (any other key). WHEN it is `in_use`, THEN stop with `coredns_custom_in_use` and change nothing.
4. Write the one key `parchwell-k04.override` with the value `log` and a newline. WHEN the state is `absent`, THEN create the ConfigMap with the label `parchwell.io/created-by: k04`. Otherwise merge-patch the key in.
5. `kubectl rollout restart deployment/coredns`, then `kubectl rollout status deployment/coredns --timeout=180s`. WHEN it does not complete, THEN stop with `coredns_restart_failed`.
6. List the pods with label `k8s-app=kube-dns` every 5 s, for at most 120 s, until no listed pod has a `metadata.deletionTimestamp`. A rollout can report success while an old pod is still ending. WHEN one is still listed at the cap, THEN stop with `coredns_restart_failed`. Then record each name, UID and `coredns` image tag from that last list.

The whole of enable has a cap of 600 s.

Disable (`cleanup-k04-dns-smoke`) reads no phase file, so both workflow jobs can run it. It always does all of this, whatever it finds:
1. WHEN `coredns-custom` carries our label, THEN delete the ConfigMap. WHEN it does not and holds our key, THEN merge-patch that key to null. Any other key is left alone.
2. Restart `coredns` and wait for the rollout, as in enable step 5. It restarts even when the key is already gone, because an earlier cleanup may have stopped between the two steps.
3. Read `coredns-custom` again. Exit 0 only when our key is absent and the rollout completed; otherwise exit 1.

Logs. `kubectl logs <pod> -c coredns` for each recorded pod, into the private directory, at most 64 MiB each. Each trial reads every log twice: just before it applies its first Job (the start read), and after the final read, before its Jobs are deleted (the end read). Each read lists the CoreDNS pods first. The trial counts only the lines of the end read that come after the start read's last complete line.
- WHEN the listed UIDs differ from the recorded set in either read, a pod with a `deletionTimestamp` included, THEN `dns_outcome` is `coredns_pods_changed`.
- WHEN a log holds no line that starts with `CoreDNS-`, or the end read does not begin with the start read's complete lines, byte for byte, THEN it is `coredns_log_truncated`. CoreDNS prints `CoreDNS-<version>` once, after it has started (L3), so other lines may come before it.
- WHEN a read fails, THEN it is `coredns_log_unreadable`.
The first of these that applies, in this order, is recorded. A failed start read does not stop the trial.

No log line, DNS name or client address is printed, uploaded or archived. The private directory is not an artifact path and goes with the runner.

#### 3B.5 Evidence file

`k04-dns-smoke/k04-dns-smoke.json`, strict JSON with sorted keys:
- `dialect` `"k04_dns_smoke"`, `schema_version` 1, `run_id`, `source_commit`, `scenario`, `configuration`, `bounds` and `consumer_storage_access`, as the K03 memory smoke has them;
- `coredns`: `permissions` (an object of the eight answers), `agent_config_present`, `custom_state`, `restart_completed`, `confirmed`, `pod_count`, `image_tags`, `log_bytes`;
- `trials`: four objects.

A trial holds the K03 memory smoke's trial keys, with the object `settings` (the row of 3B.2) in place of the memory limit, plus `dns_outcome`: `counted`, `coredns_pods_changed`, `coredns_log_truncated`, `coredns_log_unreadable`, `pod_ip_missing` or `pod_ip_shared`. The last applies when a member's pod IP equals that of the other member or of the load generator pod of the same trial, read from the pods' `status.podIP`. Pods from before the trial need no comparison, because their queries come before the start read's last line.

A member holds the K02 member keys without `resource`, with the six registration keys of 3A.5, plus:
- `settings`: `broker_address_ttl` and `connections_max_idle`, from `effective_settings`.
- `pauses`: the number of `started` and of `ended` rows.
- `connections`: `reports`, and `handles`, one object per (`source`, `node_id`) with `connects`, `disconnects`, `reconnects` and `last_state`.
- `dns`, or null when `dns_outcome` is not `counted`: `event_hubs` and `other` (query totals), `unparsed`, `distinct_search_names`, and `rows`, a list of `{"class", "type", "rcode", "count"}`.

Counting reconnects on one handle. Take its last report. Let D be that report's `disconnects`. WHEN its state is `UP` or `UPDATE`, THEN `reconnects` is D. Otherwise it is D - 1, or 0 when D is 0. WHEN `connects` is below `reconnects` + 1, or a counter is null or falls between reports, THEN `reconnects` is null.

Why this is exact: librdkafka raises `disconnects` only when a connection that was `UP` closes (L1, `rd_kafka_broker_fail`, `rdkafka_broker.c` lines 714 to 718). So each disconnection after the first proves that the handle came up again after the one before it, and a final `UP` proves it for the last. A failed attempt raises `connects` alone and never counts.

Counting queries. A query line is one that matches the CoreDNS default log format (L3), with or without a leading `[INFO] `. It belongs to a member when its client address equals the member's pod IP; no log time is compared with a member's time (ADR-022 Amendment 3 "DNS evidence"). A line with the member's address that does not match the format counts in `unparsed`. The name class is `absolute` when the name is the namespace host with a trailing dot, `search` when it starts with that host and a dot and is longer, and `other` for the rest. `event_hubs` is `absolute` plus `search`. `distinct_search_names` is a count; the names are never written.

`run` returns 1 when any trial is not `observed` or any `dns_outcome` is not `counted`. No reconnects, or equal counts in trials 2 and 3, is a finding, not a failure. `collect` writes the file from saved state even after a failed run.

#### 3B.6 Which key answers which open point

| Open point in the issue | Answer |
|---|---|
| May the workflow identity change `kube-system`? | `coredns.permissions` and `restart_completed` |
| What causes each reconnect? | `reconnects` in trials 2, 3 and 4 beside `pauses`; trial 1 shows any that happen unprompted |
| Can the configurations differ? | `event_hubs` divided by the sum of `connects`, trial 2 against trial 3 |
| How is a reconnect shown? | `handles`, by the rule above |
| Which limits rule? | Section 1c point 1; `cpu_max` and `memory_max` |
| What is published? | Section 1c point 2 and Q3 |
| Are the logs ingested, and at what cost? | Section 7 D3; `agent_config_present` and `log_bytes` |
| How does the rehearsal cover this? | 3B.7 |

The cost of one resolution is trial 1's `event_hubs` divided by the sum of its `connects`, if every connection attempt resolved once. Section 1b supports that only for attempts more than 1000 ms apart on a handle that has an address. The coordinator handle can make an attempt before it has one, which raises `connects` and sends no query, so this quotient can understate the cost.

#### 3B.7 Rehearsal

`SUPPORTED` gains `"K04"`. Its rehearsal runs the smoke's `run` and `collect` against the emulator, with one configuration, C0. The runner method is `rehearse_dns_smoke`. The scenario plan replaces it with the scenario's rehearsal.

- The emulator answers the exact command forms of 3B.4 for K04 only. `can-i` prints `yes`. The ConfigMap is held in memory and starts `absent`. There is one CoreDNS pod. Its log opens with a `maxprocs:` line and a `[WARNING]` line, then the line `CoreDNS-1.12.1`, and then, for each K04 member host started so far, ten synthetic query lines for the Event Hubs name from that member's pod IP.
- K04 pod objects carry a unique synthetic `podIP`.
- The members run the real worker and real librdkafka against the local broker. So the pauses, the idle closes, the reconnects and the connection rows are real.
- The entry is `counted` when `run` and `collect` exit 0, trials 2 and 3 each show at least one subject `reconnects`, and `cleanup` then exits 0 with the ConfigMap absent. This tests the reconnect cause before any Azure time is spent.

`test_h1_no_smoke_path_remains` (`test_rehearsal.py` line 447) keeps every assertion but one. `self.assertEqual([], [name for name in ... if 'smoke' in name.lower()])` becomes the same list compared with `['rehearse_dns_smoke']`. It gains one assertion: a K02 or K03 rehearsal never calls that method. This changes an existing assertion, so Q5 asks Hari to approve it.

What this rehearsal cannot show: the `kube-system` permission; a real CoreDNS restart or log; `ndots:5`, search domains or any real DNS query; the number of queries per resolution; how Event Hubs or Azure closes connections; whether LocalDNS is in the path; log ingestion. Its DNS counts are synthetic. It is never evidence about K04.

`docs/operations/rehearsal.md` states this under "The runner" and "Limits". `docs/operations/k04-dns-smoke.md` describes the trials, the evidence keys, the exit status, the cleanup, and how to turn logging off by hand if both workflow jobs are lost.

### 3C. `k04-smoke-workflow`

#### 3C.1 Workflow

`.github/workflows/k04-dns-smoke.yml` is `.github/workflows/k03-producer-smoke.yml` at the base commit with exactly these changes:
- `name: K04 DNS smoke`; the one input `confirm_dns_smoke`, described as `Confirm the K04 DNS smoke, which applies and destroys the ephemeral environment and logs cluster DNS queries while it runs`; and its guard variable `PARCHWELL_CONFIRM_DNS_SMOKE`.
- `PARCHWELL_SCENARIO: K04` in both jobs and the gate step; `PARCHWELL_PURPOSE: k04_dns_smoke`; the producer topic variable `TF_VAR_k03_producer_topic_enabled` is removed.
- The step names `Run the four producer trials`, `Collect the producer smoke evidence` and `Upload the producer smoke evidence` become `Run the four DNS trials`, `Collect the DNS smoke evidence` and `Upload the DNS smoke evidence`.
- The four commands are the `-k04-dns-smoke` ones, and the artifact and its path are named `k04-dns-smoke`.
- In both jobs the step `delete_policies` becomes `disable_dns_logging`, named `Turn off CoreDNS query logging`, with the same conditions. It takes no run ID. The two step lists in `report` name it.

The cleanup thus runs twice: in the `smoke` job whether it passed, failed or was cancelled, and again in the `stop` job on another runner before the cluster stops. The second covers a lost first runner. The only trigger is `workflow_dispatch`.

### 3D. The dispatches

After pull request 3 merges, under Hari's approval with its thumbs-up, the control session dispatches:
1. up to 2 runs of `scenario-rehearsal.yml` on `main` with `scenario` `K04`, to reach one `success` on the commit to be dispatched. They use no Azure resource;
2. one run of `k04-dns-smoke.yml` on `main` at that commit, with `confirm_dns_smoke` true.

Exhaustion action for both caps: `push -wip and hand off to the next session`. No code is in progress then, so the session only posts its handoff, naming the runs used and the decision Hari must take. Each dispatch is recorded in a `## Control action` with the run link.

## 4. Requirements

- M1. WHEN K04's scenario file loads THEN it has window 480000, deadline 30000, `RecordsConnections` {C0, C1}, no overrides and profile `c01-consumer`.
- M2. WHEN an entry is malformed or `false` THEN the load fails with the code of 3A.2.
- M3. WHEN the four options are absent THEN a K04 member runs the baseline settings and never pauses. WHEN they equal a row of 3B.2 on a K04 subject THEN the member applies them. WHEN they are partial, another combination, on a witness or on another scenario THEN it fails with `consumer_identity_invalid` before it builds a consumer.
- M4. WHEN a pause is due THEN the subject follows 3A.4, keeps polling, writes both rows, and loses or reorders no buffered message.
- M5. WHEN a K04 member registers THEN its marker holds the six keys of 3A.5 in order. WHEN `/etc/resolv.conf` is unreadable THEN the three `resolv_` keys are null and nothing throws.
- M6. WHEN a statistics callback arrives THEN one `connections` row follows 3A.5, without any broker name. WHEN the text is not JSON THEN `brokers` is empty.
- M7. WHEN the chart renders K04 with or without `consumer_reconnect` THEN 3A.6 holds, and any other use fails schema validation.
- S1. WHEN logging is enabled THEN the steps of 3B.4 run in order, and each failure stops with its reason, before any later step.
- S2. WHEN cleanup runs, in any starting state, THEN our key is absent and `coredns` has restarted, or it exits 1. No other key changes.
- S3. WHEN enabling fails after step 4 THEN no trial runs, and the workflow's cleanup still removes the key.
- S4. WHEN `run` executes THEN each trial renders the subject with its row of 3B.2 and the witness with none.
- S5. WHEN reports are read THEN `reconnects` follows the formula of 3B.5, and a disconnection with no later `UP` counts 0.
- S6. WHEN log lines are read THEN only a member's own pod IP counts, and classes and totals follow 3B.5.
- S7. WHEN the evidence is written THEN it has exactly the keys of 3B.5 and contains no DNS name and no IP address.
- S8. WHEN any condition of 3B.4 "Logs" holds, or a pod IP is missing or shared, THEN `dns` is null, `dns_outcome` names the cause, and `run` returns 1.
- S9. WHEN K04 is rehearsed THEN 3B.7 holds, and every other rehearsal is unchanged.
- S10. WHEN `consumer_reconnect` is passed for another mode or scenario THEN phase.py raises `consumer_reconnect_unsupported` and runs no command.
- W1. WHEN the workflow is compared with `k03-producer-smoke.yml` THEN it differs only as 3C.1 lists.
- W2. WHEN the lists of 2.3 are read THEN each holds the K04 entry, and a dispatch without a passing `Rehearsal K04` on its commit is refused.

## 5. Invariants and safety rules

- No pull request dispatches a workflow, touches Azure or holds a credential (AGENTS.md hard safety rules 2 and 3).
- No role, network, private endpoint or Terraform change.
- No baseline Kafka setting changes. Only K04's subject, in this smoke, sets `broker.address.ttl` and `connections.max.idle.ms`.
- The smoke writes nothing under `results/`, has no `expected.yaml`, and runs no judge or archive.
- While logging is on, CoreDNS logs the queries of every pod in the cluster. The `parchwell-ephemeral` concurrency group keeps other scenario runs out.
- One ephemeral environment at a time, with the always-run destroy and stop (hard safety rules 5 and 6).
- Standing fixture rule. When an existing test's fixture is rejected by a check this plan adds or tightens, the implementer does exactly one of: (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce. The rule never permits removing a case, loosening an assertion or changing a check. The implementation notes list each change with the check that forces it, and the cold review and Codex review check each ([#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567) point 2).

## 6. Test map

`k04-member` (the worker tests go in a new `K04ConnectionAndPauseTests.cs`; admission cases go in `C03AdmissionTests.cs`):
- M1, M2 (`K04ConsumerProcessingDefinitionTests`): the packaged file loads with M1's values. One case each: missing key, extra key `resource_interval_ms: 1000`, `"true"` quoted, `1`, `false`, a missing C1, and a `broker.address.ttl` override in C1.
- M3: each of the four rows is accepted and appears in `effective_settings` (`broker.address.ttl` `0` in row 3; `connections.max.idle.ms` `10000` in rows 2 and 3). Refused: three of the four options; `BrokerAddressTtlMs` 999; `PauseCount` 4; row 2 on a witness; row 2 on K03.
- M4: with the test clock and row 2, `Pause` is called at 60000 ms and not at 59999 ms, `Resume` at 80000 ms, five of each in all, with ten `pause` rows. A message returned during a pause is processed once, after `Resume`. A partition revoked during a pause is not resumed.
- M5: a `resolv.conf` with `nameserver 10.0.0.10`, `search a.b c.d e.f` and `options ndots:5` gives 5, 3 and 1. A missing file gives three nulls. The text `a.b` appears nowhere in the marker.
- M6: a callback with brokers `configured` -1, `learned` 0, `logical` -1 and `internal` -1 gives three items in that order. The namespace host in the raw text appears nowhere in the row. `not json` gives `[]`.
- M7 (`test_consumer_chart.py`): each row of 3B.2 renders the four variables. Refused: `pause_ms` 20001, a missing key, mode `consumer-witness`, and scenario K03. Without the value the Job has none of the four variables.
- Other scenarios: the existing byte-equality tests of the K02 and K03 markers and rows pass unchanged.

`k04-smoke-script`, with stub commands and a fake clock:
- S1 (`test_coredns_logging.py`): one case per stop reason of 3B.4, each asserting the exact command list issued and that no write command ran for `coredns_not_permitted`, `log_agent_configured` and `coredns_custom_in_use`.
- S2, S3: cleanup from `absent`, `empty` with our key, `ours` with our label, and `in_use` with our key added. The last keeps the other key. An old pod listed with a `deletionTimestamp` twice and then gone is not in the recorded set; one still listed at 120 s gives `coredns_restart_failed`. A failed rollout and a key still present each exit 1.
- S4: the rendered `consumer_reconnect` values in trials 1 to 4 equal the rows of 3B.2; the witness has none.
- S5: reports (connects, disconnects, state) `(1,0,UP) (1,1,INIT) (2,1,UP)` give 1. `(1,0,UP) (2,1,UP)` gives 1. `(1,0,UP) (1,1,INIT)` gives 0. `(1,0,UP) (1,1,INIT) (2,1,CONNECT)` gives 0. `(1,0,UP) (4,1,UP)` gives 1. `(1,0,UP) (1,1,INIT) (2,1,CONNECT) (3,1,UP)` gives 1. `(1,0,UP) (3,2,INIT)` gives 1. `(1,0,UP) (3,2,UP)` gives 2. A single report `(2,0,UP)` gives 0. `(1,0,UP) (1,1,UP)` gives null.
- S6: for pod IP `10.244.0.5` and host `ns.servicebus.windows.net`, lines for `ns.servicebus.windows.net.` (type A and AAAA), `ns.servicebus.windows.net.svc.cluster.local.` (A), `login.microsoftonline.com.` (A), the first name from `10.244.0.50`, and one malformed line from `10.244.0.5` give `event_hubs` 3, `other` 1, `unparsed` 1 and `distinct_search_names` 1.
- S7: the key sets equal 3B.5. The serialized file of the S6 case contains none of `servicebus`, `cluster.local`, `microsoftonline` and `10.244`.
- S8: one case per `dns_outcome` value. A log that opens with a `maxprocs:` line and a `[WARNING]` line before `CoreDNS-1.12.1` is `counted`. The same log without the `CoreDNS-` line is `coredns_log_truncated`, and so is an end read that lacks the start read's first line. Ten lines from the member's address before the start read's last line are not counted.
- S9 (`test_rehearsal.py`): a K04 rehearsal with scripted hosts is `counted`; with 0 reconnects in trial 3 it is `not_counted`; `test_h1_no_smoke_path_remains` is as 3B.7 sets.
- S10 (`test_phase.py`): `consumer-witness`, `loadgen` and scenario K03 each raise and run no command.

`k04-smoke-workflow`: W1 is a structural comparison of the two parsed workflows with the 3C.1 changes applied. W2 is the list edits of 2.3, and gate cases for a run titled `Rehearsal K04` (pass), one titled `Rehearsal K03` (fail) and an empty list (fail).

## 7. Deployment assumptions

Live facts read for this plan (docs/agents/factory-planning.md "Live facts"):
- The workflow identity deletes and creates the `parchwell` namespace. Read: run 51756467980, job 160001300274, 2026-12-25, log lines 2463 to 2468. A namespace is cluster-scoped, so this fits Hari's statement of cluster admin. It does not show a write in `kube-system`, and no record can: no workflow writes there (`git grep` for `kube-system` over `infra`, `.github` and `charts` finds only the DNS selector of K03's network policy, `infra/scripts/phase/k03_producer_smoke.py` line 133, and its test).
- The identity of the `stop` job can get cluster credentials and run `kubectl delete`. Read: run 51425270495, job 158938121254, 2026-12-23, steps `Get cluster credentials` and `Delete this run's network policies`, both `success`.
- LocalDNS, which would hide pod addresses from CoreDNS, was off. Read: docs/traces/K09.md lines 21 to 27, Hari's reading of 2026-10-28: Kubernetes `1.36.5`, and no LocalDNS profile on any pool. AKS turns it on by default only from 1.37.2 (L6). The current version is not in the logs of run 51756467980.
- The consumer image is Ubuntu Noble (`Parchwell.Enrichment.csproj` line 8), so glibc's resolver applies.

Assumptions no test covers and no read shows, for Hari to accept by name (Q4). The smoke observes each:
- D1. The workflow identity may make the `kube-system` changes of 3B.4, in both jobs. The `smoke` job checks first and stops at once if not.
- D2. CoreDNS on AKS picks up `parchwell-k04.override` and logs in the default format with the pod's own address. Microsoft documents the ConfigMap and the restart (L4). If the format or address differs, the counts are 0 or `unparsed`, and the smoke shows it.
- D3. The query logs are not ingested into Log Analytics, so ingestion costs nothing. The add-on is on (`infra/cluster/aks.tf` lines 12 to 18). Microsoft's agent template states that without its ConfigMap the default is `exclude_namespaces = ["kube-system","gatekeeper-system"]` for stdout (L7, line 25). Nothing in this repository creates that ConfigMap, and the smoke stops if it exists. If the logs were ingested after all, the volume would be `log_bytes`. I could not read the price: the price API is blocked from this session.
- D4. Restarting `coredns` twice does not break name resolution for the run. Microsoft describes the rolling restart as "without downtime" (L4).
- D5. The CoreDNS log is not rotated within one run, and no CoreDNS pod is replaced. If it is rotated, the trial says `coredns_log_truncated`.
- D6. If both workflow jobs are lost, or the cleanup exits 1 in both, query logging can stay on until someone runs the cleanup. The sweeper does not turn it off, but it stops the cluster 60 minutes after the dispatch ends. Criterion 7 would not hold for that run.

## 8. Acceptance commands

- A1 (each pull request): `./scripts/verify-dotnet.sh --tier fast` on `k04-member`; `python3 -m unittest discover -s infra/scripts/phase/tests -p 'test_*.py'` and `python3 -m unittest discover -s infra/scripts/tests -p 'test_*.py'` on all three. Evidence: exit 0 and the test counts.
- A2 (`k04-member`): `bash charts/parchwell/tests/check.sh`. Evidence: exit 0.
- A3 (`k04-member`): `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --base $(git merge-base origin/main HEAD) --head HEAD --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`. Evidence: `qualified` after 3A.7.
- A4 (`k04-smoke-script`): `PARCHWELL_SCENARIO=K04 python3 infra/scripts/phase/phase.py rehearse` on a host with Docker. Evidence: `counted`, with the reconnects of trials 2 and 3. Without Docker, the hosted rehearsal of 3D is the evidence, and the notes say so.
- A5 (`k04-smoke-workflow`): `bash infra/scripts/lifecycle/check-offline.sh`. Evidence: exit 0.
- A6 (each pull request): `npm run check:docs`.
- A7 (after merge): the 3D runs, with their links in a control action.

## 8a. Plan-check answers

- (a) Effort that scales with an unknown number: the dispatches (capped in 3D), the CoreDNS log size (capped at 64 MiB per pod; the start read at 120 s, the end read inside the final read's 300 s), and the fixture changes (bounded by the files of section 2). No other.
- (b) Stricter or broader than the authority: cleanup removes only our key when `coredns-custom` already existed, where ADR-022 says the workflow deletes the ConfigMap (Q2). The smoke also stops when the ConfigMap is in use or the agent is configured. Trials 2 and 3 set `connections.max.idle.ms`, which no authority names (Q2). The reconnect rule is stricter than ADR-022 Amendment 3 "Reconnects", which counts a rise of `disconnects` alone; acceptance criterion 4 asks for that.
- (c) Tests that depend on something neither on `main` nor in the pull requests: none. The rehearsal's reconnects rest on librdkafka 2.16.0, whose source section 1b cites.
- (d) Routes: (1) the hosted `.NET verification` check, `.github/workflows/dotnet-verification.yml`; (2) `infra/scripts/lifecycle/check-offline.sh` lines 58, 165 and 168, extended by 2.3; (3) the C5 qualification, by 3A.7; (4) `scenario-rehearsal.yml` and `require_rehearsal` (`phase.py` lines 1897 to 1945), extended by 2.3; (5) `dispatch-state.py` line 19, extended by 2.3; (6) the `parchwell-scenarios` environment, which admits only `main` (docs/adr/ADR-023.md); (7) `test_h1_no_smoke_path_remains`, which rejects a smoke path today and changes by 3B.7.
- (e) Inputs of each check. (1) The loader takes its expected key and value from reader constants, and its rule from the requested inventory ID. (2) The worker takes the four allowed rows from its own constants. It reads the scenario and role from the options it judges; the chart and check 4 set those from `phase.json` and the caller's mode, and M3's refusals show that a wrong pair fails. (3) The chart schema takes the rows from the schema file, with the same scenario and mode source as (2); M7's refusals show it. (4) phase.py reads the scenario from `phase.json` and the mode from its caller. (5) The CoreDNS preconditions take the expected answer `yes`, the ConfigMap names and our key from module constants. The `dns_outcome` checks compare against the pod UIDs recorded at enable time and the pod IPs from the pods' own status, not from the log they judge. The truncation check compares with the constant `CoreDNS-` and with the start read, which is an earlier read of the same log; a rotated log loses its first lines and so fails both (S8).
- (f) none.

## 9. Sources

Read on 2026-12-25 with `curl`:
- L1: librdkafka v2.16.0 [rdkafka_broker.c](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_broker.c) and [rdkafka_fetcher.c](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_fetcher.c), at the lines given.
- L2: librdkafka v2.16.0 [STATISTICS.md](https://github.com/confluentinc/librdkafka/blob/v2.16.0/STATISTICS.md) lines 85 to 111. `connects` is the "Number of connection attempts, including successful and failed, and name resolution failures"; `disconnects` the "Number of disconnects (triggered by broker, network, load-balancer, etc.)".
- L3: CoreDNS v1.12.1 [log plugin README](https://github.com/coredns/coredns/blob/v1.12.1/plugin/log/README.md), "Log Format", and [coremain/run.go](https://github.com/coredns/coredns/blob/v1.12.1/coremain/run.go) lines 61, 74 to 80 and 146 to 148. The version on our cluster is not known; the smoke records it.
- L4: AKS, [Troubleshoot DNS resolution failures](https://learn.microsoft.com/en-us/azure/aks/coredns-troubleshoot), "Enable DNS query logging", and [Customize CoreDNS](https://learn.microsoft.com/en-us/azure/aks/coredns-custom).
- L5: [Event Hubs Kafka configurations](https://learn.microsoft.com/en-us/azure/event-hubs/apache-kafka-configurations): "Azure closes idle connections after 240 seconds".
- L6: AKS, [LocalDNS](https://learn.microsoft.com/en-us/azure/aks/localdns-custom).
- L7: Microsoft's agent template [container-azm-ms-agentconfig.yaml](https://github.com/microsoft/Docker-Provider/blob/ci_prod/kubernetes/container-azm-ms-agentconfig.yaml), branch `ci_prod`, lines 20 to 35.
- ADR-022's sources S6, S7 and S63 to S65 (docs/blueprint.md lines 867, 868 and 928 to 930).

## 10. Open questions for Hari

Each states the recommended answer, which the text above already carries.

1. **Is K04 still worth a full run, and is a smoke first the right shape?** Recommended: yes to the smoke, then decide. The source says the two settings will probably show the same count. If trials 2 and 3 agree, the choice is between publishing "no difference, and why" from a full run of 2 to 2.5 hours, and dropping the second half of the item. The first half, queries per resolution, stands either way. Alternative: drop the comparison now and plan only the first half.
2. **Reconnect cause and cleanup.** Recommended: the subject pauses its own partitions, and trials 2 and 3 set `connections.max.idle.ms` to 10000 on the subject so the idle connection closes quickly. Both trials use the same value, so only the TTL differs. Trial 4 tests a long pause without that setting. Also recommended: when `coredns-custom` already exists, remove only our key instead of deleting the ConfigMap, because its other content is not ours. Alternative for the cause: a workflow action such as K03's network block, which needs an ADR-020 amendment.
3. **Publication.** Recommended: publish only counts, query types, response codes and the classes `absolute`, `search` and `other`. No DNS name or address is published, and the raw logs are not kept. Alternative: keep the raw logs in the private archive, which would let a later reader recount them.
4. **Risks D1 to D6** (section 7): accept each by name, for this smoke only.
5. **The rehearsal test.** Recommended: change the one assertion of `test_h1_no_smoke_path_remains` as 3B.7 sets, until the scenario plan removes the smoke path. K03's two smokes did the same.
6. **Runs and order.** Recommended: approve the runs of 3D (up to 2 rehearsals and 1 smoke), and let the smoke run as soon as the environment is free. The approved order puts K04's dispatch after K03's runs, and the redesigned heap test (#1024) is not planned yet. I read that order as covering the scenario run. Alternative: hold the smoke until #1024 has run. Environment time is about 1.25 to 1.5 h (estimate, 2026-12-25, from 3B.3 plus the start, apply and stop steps; not measured).

## 11. Deferred work

| Item | On the verdict path? | Responsible step | Prerequisites and why deferred | Completion evidence | Gate it blocks |
|---|---|---|---|---|---|
| K04 scenario plan: reconnect cause, `broker.address.ttl` per configuration, hypotheses, decision rules, expected outcome, verifier, evidence and publication | Yes | A `plan-pr` session on #1023 | The smoke's evidence, by criterion 1 | An approved plan on #1023 | The K04 dispatch |
| The K04 limits rule, and any ADR-022 wording for the reconnect rule and the ConfigMap cleanup | Yes | The scenario plan proposes it; Hari merges | Q2's answer and the smoke | The merged ADR text | Approval of the scenario plan |
| Removing the four trial options, `consumer_reconnect` and `rehearse_dns_smoke` | Yes | The scenario plan's pull requests | The declared configurations replace them | `test_h1_no_smoke_path_remains` back to an empty list | The K04 dispatch's rehearsal gate |
| Mutation acceptance on `main` for the shared inputs of `k04-member` and the later verifier change | Yes | The scenario plan budgets it; the control session dispatches | The K04 verifier pull request | A passing applicable run (docs/agents/factory-scenarios.md "Evidence pack") | Publication of the K04 evidence pack |

## 12. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it would need to change a contract of section 3, a requirement or the scope; when A3 reports a target re-measurement; or when trials 2 or 3 show no reconnect in the rehearsal, because the reading in section 1b is then wrong.

## 13. Size estimate

Estimates, 2026-12-25, by comparison with the K02 and K03 smoke pull requests; not measured:
- `k04-member`: about 22 files, 900 to 1100 changed lines.
- `k04-smoke-script`: about 12 files, 1500 to 1900 changed lines.
- `k04-smoke-workflow`: about 12 files, 500 to 600 changed lines.

## Reading list

```reading-list
base 114f319c078f06e4c694d6142b76b2b7f6629b5a
change scenarios/K04/scenario.yaml
change src/Parchwell.Scenarios/Loading/ConsumerProcessingDefinitionReader.cs
change src/Parchwell.Scenarios/Contracts/ScenarioContracts.cs
change src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingOptions.cs
change src/Parchwell.Enrichment/ConsumerProcessing/ScenarioConsumerProcessingPlanSource.cs
change src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingPlan.cs
change src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingWorker.cs
change src/Parchwell.Enrichment/ConsumerProcessing/ConsumerRecordCodec.cs
change src/Parchwell.Enrichment/Program.cs
change src/Parchwell.Enrichment/Parchwell.Enrichment.csproj
change src/Parchwell.LoadGen/Parchwell.LoadGen.csproj
change src/Parchwell.LoadGen/Run/Input/LoadGenHostOptions.cs
change charts/parchwell/templates/_consumer.tpl
change charts/parchwell/values.schema.json
change charts/parchwell/tests/test_consumer_chart.py
change tests/Parchwell.ArchitectureTests/DeploymentContracts/EnrichmentScenarioPackagingTests.cs
change tests/Parchwell.ArchitectureTests/DeploymentContracts/ChartContractTests.cs
change tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json
change tests/Parchwell.Scenarios.Tests/K04ConsumerProcessingDefinitionTests.cs
change tests/Parchwell.Enrichment.Tests/ConsumerProcessing/K04ConnectionAndPauseTests.cs
change tests/Parchwell.LoadGen.Tests/Host/C03AdmissionTests.cs
change docs/operations/scenario-contract.md
change docs/operations/chart-contract.md
change infra/scripts/phase/coredns_logging.py
change infra/scripts/phase/k04_dns_smoke.py
change infra/scripts/phase/phase.py
change infra/scripts/phase/rehearsal.py
change infra/scripts/phase/tests/test_coredns_logging.py
change infra/scripts/phase/tests/test_k04_dns_smoke.py
change infra/scripts/phase/tests/test_rehearsal.py
change infra/scripts/phase/tests/test_phase.py
change infra/scripts/phase/tests/test_workflow.py
change infra/scripts/phase/tests/test_c06_static_smoke.py
change infra/scripts/phase/tests/test_k02_cpu_smoke.py
change infra/scripts/phase/tests/test_k03_memory_smoke.py
change infra/scripts/phase/tests/test_storage_readiness_workflow.py
change docs/operations/k04-dns-smoke.md
change docs/operations/rehearsal.md
change .github/workflows/k04-dns-smoke.yml
change .github/workflows/scenario-rehearsal.yml
change infra/scripts/lifecycle/dispatch-state.py
change infra/scripts/lifecycle/check-offline.sh
change infra/scripts/tests/test_k04_dns_smoke_workflow.py
change infra/scripts/tests/test_dispatch_state.py
section AGENTS.md heading Hard safety rules
section CLAUDE.md heading Model bindings
section docs/agents/factory-planning.md heading Item lifecycle step 1: Plan and plan check
section .github/workflows/scenario.yml lines 775-790
section charts/parchwell/tests/check.sh lines 1-16
section infra/scripts/lifecycle/lifecycle.sh lines 242-262
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol input_maps
section docs/adr/ADR-022.md lines 148-181
section docs/adr/ADR-020.md lines 19-20
section docs/adr/ADR-023.md lines 1-16
section docs/blueprint.md line 736
section docs/blueprint.md line 752
section docs/blueprint.md lines 867-868
section docs/blueprint.md lines 928-930
section docs/research/kubernetes-kafka-clients.md line 64
section docs/traces/K09.md lines 19-28
section results/A04/2026-11-03.md lines 1-12
section Directory.Packages.props lines 9-9
section infra/cluster/aks.tf lines 1-30
section scenarios/K03/scenario.yaml lines 1-41
section scenarios/profiles/c01-consumer.yaml lines 1-22
section src/Parchwell.Scenarios/Loading/ConsumerProcessingDefinitionReader.cs lines 40-175
section src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingWorker.cs lines 45-140
section src/Parchwell.Enrichment/ConsumerProcessing/ConsumerRecordCodec.cs lines 22-60
section src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingOptions.cs lines 15-45
section src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs lines 65-75
section src/Parchwell.LoadGen/Run/Input/LoadGenHostOptions.cs lines 55-70
section charts/parchwell/templates/_consumer.tpl lines 1-135
section charts/parchwell/values.schema.json lines 1326-1352
section infra/scripts/phase/k02_cpu_smoke.py symbol Smoke.run
section infra/scripts/phase/k02_cpu_smoke.py symbol Smoke.trial
section infra/scripts/phase/k02_cpu_smoke.py symbol Smoke.final_read
section infra/scripts/phase/k03_memory_smoke.py lines 1-100
section infra/scripts/phase/k03_producer_smoke.py symbol Smoke.cleanup
section infra/scripts/phase/phase.py lines 25-43
section infra/scripts/phase/phase.py symbol Phase.values
section infra/scripts/phase/phase.py symbol Phase.render
section infra/scripts/phase/phase.py lines 1895-1945
section infra/scripts/phase/rehearsal.py symbol Emulator.dispatch
section infra/scripts/phase/rehearsal.py symbol Emulator.pod_object
section infra/scripts/phase/rehearsal.py symbol Emulator.collect_job
section infra/scripts/phase/rehearsal.py symbol Rehearsal.rehearse_producer
section infra/scripts/phase/rehearsal.py symbol Rehearsal.repeat
section infra/scripts/phase/tests/test_rehearsal.py lines 447-468
section infra/scripts/lifecycle/dispatch-state.py lines 19-19
section infra/scripts/lifecycle/check-offline.sh lines 58-58
section infra/scripts/lifecycle/check-offline.sh lines 165-168
section .github/workflows/k03-producer-smoke.yml lines 1-307
section .github/workflows/dotnet-verification.yml lines 404-420
section docs/operations/k02-cpu-smoke.md heading Trials and bounds
section docs/operations/rehearsal.md heading The runner
section docs/operations/rehearsal.md heading The gate
section docs/operations/rehearsal.md heading Limits
section docs/agents/factory.md heading Item lifecycle
section docs/agents/factory.md heading Act or ask
section docs/agents/factory-control.md heading Plan approval
section docs/agents/factory-scenarios.md heading Evidence pack
```
