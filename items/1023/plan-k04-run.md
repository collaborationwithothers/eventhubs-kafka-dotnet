Revision: 2

Changes since revision 1 (`b7745bfa81b24f11e762f539840034e365803f7e`), for [plan check 8086530360](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1023#issuecomment-8086530360):
- Finding 1: H2 is contradicted only when no reconnect resolved the name again; any other shortfall is inconclusive. A bootstrap handle that a report does show is left out of the counts (1b, 3A.6, 3C.4, section 6, D4).
- Finding 2: H1 is contradicted only when a search domain was never asked, which a repeated query cannot cause. The risk that one repeated query leaves the run with no verdict is named as D5 (3A.6, section 7, Q6).
- Finding 3: K04 joins `CGROUP_SCENARIOS`, without which its rehearsal could not pass (3D.1, H1, section 6).
- Finding 4: D4 states how its evidence was taken.
- The base moves to `c4c8e37a`, after pull request 1036.

Findings 1 to 3 change a verdict rule and a contract, so this revision gets a new check.

# Plan: K04 scenario run (k04-run)

This plan builds the published K04 result: how many DNS queries one resolution of the Event Hubs name costs under `ndots:5`, and what a reconnect costs with `broker.address.ttl` at 1000 and at 0. Four pull requests add the scenario definition, the DNS evidence in the workflow, the verifier's judgement and the rehearsal. After them come one rehearsal and one dispatch of `scenario.yml` with five repeats of each configuration. No pull request dispatches anything or publishes a result.

**Read this first.** The smoke and the librdkafka source both point to "no difference" between the two settings, because every reconnect here comes more than 1000 ms after the last resolution (section 1b). Hari chose the full run knowing that ([decision 8086197862](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1023#issuecomment-8086197862)). A reconnect within 1000 ms is not tested, and the result says so.

Base commit: `main` at `c4c8e37a97a394bef7fabfb5f54aa3bae2e90d1c`. Every repository citation is read at that commit unless another ref is named. Plan branch `claude/1023-plan`. "Smoke plan" means `items/1023/plan-k04-dns-smoke.md` at `c4c0f70204392d9d1174a4ccc95be91067c15694`. "K03 plan" means `items/946/plan-k03-run.md` at `e31f98ba2479d5fb13921a86472429ca0f617771`, whose structure this plan copies.

## 1. Goal and authority

The issue's `Outcome`, quoted:

> A published result says how many DNS queries one resolution of the Event Hubs name costs under `ndots:5` on our cluster, and how many queries follow a reconnect with `broker.address.ttl` at 1000 and at 0.

The issue's `Acceptance criteria`, quoted and numbered by this plan, with where each is met:

> 1. A smoke on our cluster has recorded each open point under "Why" that needs the cluster, before the scenario's reconnect cause and expected outcome are approved.
> 2. The scenario run has two configurations that differ only in the subject's `broker.address.ttl`, 1000 and 0.
> 3. Each counted query is attributed to a member by its pod IP address.
> 4. The published result says how a reconnect was shown, and does not present a disconnection alone as a reconnect.
> 5. Hari has approved what is published from the DNS query logs. No name outside that approval appears in a public artifact, issue or file.
> 6. The plan states whether the query logs are ingested into Log Analytics, and at what cost.
> 7. CoreDNS query logging is off after every run that turned it on, whether the run passed or failed.
> 8. The published result states as not tested: a reduced `ndots` or a trailing-dot name, and an address change behind the Event Hubs name during a run.
> 9. Each Azure dispatch, smokes included, followed a passing rehearsal of the same `main` commit, and the plan states what that rehearsal cannot show.

Criterion 1: section 1c. 2: 3A.1. 3: 3B.4. 4 and 8: 3A.6. 5: Q4. 6: section 7, D1. 7: 3B.1 and D3. 9: 3D.2 and Q7.

Authority, in creation order (catch-up of #1023 with parent #911 on 2026-12-26, `python3 scripts/issue-context.py catchup --issue 1023 --role planning --parent 911`, exit 0):
- The issue body, sections `Outcome` and `Acceptance criteria`. Predecessors 917, 918, 920 and 921 are merged ([plan check 8065007561](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1023#issuecomment-8065007561)).
- [Decision 8064419436](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1023#issuecomment-8064419436), which adopts #911 decisions 7680251244 (points 1, 6 and 7), 7680406943 (point 2), 7680682399, 7680779863 (points 4 and 7) and 7688749440 (point 1).
- [Decision 8064895418](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1023#issuecomment-8064895418) on the smoke. Its answers on publication and risks were for the smoke, so this plan asks them again for the run.
- [Decision 8086197862](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1023#issuecomment-8086197862): the comparison is worth a full run, this plan starts now, and it "has to resolve the witness's extra name resolutions that its connection statistics do not explain" (section 1d).
- docs/adr/ADR-022.md lines 148 to 181 (Amendment 3), docs/adr/ADR-020.md line 20, docs/adr/ADR-019.md lines 22 to 28, docs/blueprint.md lines 738 and 754.

Evidence, not authority: [smoke report 8075732942](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1023#issuecomment-8075732942); [control action 7729004855](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7729004855), whose three points 3A.5 answers.

Approval route. The plan is reserved to Hari (docs/agents/factory-control.md "Plan approval", items 2, 4, 6 and 9). Its approval names a `parchwell-scenarios` run, so it needs his thumbs-up (docs/agents/factory.md "Item lifecycle" step 3). Every pull request touches a protected path, so Hari merges each.

## 1a. Plan template

```
Item: K04 DNS lookups for the Event Hubs name, and re-resolution on reconnect
Hypothesis: 3A.6. H1: under ndots:5 each resolution asks every search domain first. H2: a reconnect more than 1000 ms after the last resolution resolves the name again, at broker.address.ttl 1000 (C0) and at 0 (C1). Recorded only: queries per reconnect, the witness's accounting, consumer errors, other queries.
Decision rules: 3A.6, written into scenarios/K04/expected.yaml.
Configurations: C0 subject broker.address.ttl 1000 (the baseline); C1 subject broker.address.ttl 0. In both, the subject has connections.max.idle.ms 10000 and the same five pauses. The witness keeps the baseline.
Fault injected: none. The subject pauses its own partitions, so its connections go idle and the client closes them.
Measures: counts and the k04 key (3C.4).
Repeats: 5 per configuration.
Repeat timeline: below.
Harness changes needed: 3A to 3D.
Enforced checks: (1) the loader's K04 entry and fixed overrides (3A.2); (2) the worker's accepted settings (3A.3); (3) the DNS outcome of a repeat (3B.4); (4) the chart rule for the DNS evidence (3B.5); (5) the verifier's options rule and evidence shape (3C.1); (6) the K04 registration and row shapes (3C.2); (7) limits fidelity and evidence identity (3C.3); (8) the k04 block shape (3C.4); (9) the rehearsal's count rule (3D.1); (10) the K04 mutation rule (3C.6). Inputs in section 9 (e).
Expected outcome file: scenarios/K04/expected.yaml (content in 3A.6, for Hari's decision)
```

Repeat timeline. Bounds are configured caps. Times are from the subject's window start unless stated.
- Before the first Job: the CoreDNS start read (3B.3), cap 120 s.
- Subject, then witness, are rendered and applied (120 s and 60 s each, `consumer_repeat.py` lines 112 and 113). Readiness is capped at 300 s from the witness's apply (line 46). In the smoke it took 11 to 13 s. Then the members' addresses are read, cap 60 s.
- The start line, then the load: `c01-consumer`, 4 attempts per second for 150 s, 600 messages. In the smoke each member processed its 300 messages in every trial.
- The subject's pauses start at 60, 120, 180, 240 and 300 s and last 20 s each, so the last ends at 320 s. The window ends at 480 s. That leaves 160 s, at least ten 15 s statistics reports, to show the last reconnect.
- After 480 s each member keeps consuming until its next statistics report, at most 20 s (3A.4), then closes.
- Both member Jobs are waited for and collected as for K02. Then the evidence read (3B.3), cap 150 s. Then verify, Job deadline 750 s, completion deadline 30000 ms. The committed frontier must reach the end of the window (`ConsumerJudgement.cs`, `consumer_commit_frontier_short`). The load ends about 290 s before the window does, so both members have drained.
- Configured worst case of one repeat: C01's 5042 s (docs/operations/consumer-workflow.md line 69) plus 120, 60 and 150 s, 5372 s. That exceeds the default reserve of 5100 s, so K04 needs its own (3B.6, Q5). The smoke's trials started 506 to 510 s apart, without a verifier. Both computed by `items/1023/k04-run-estimates.py`.

## 1b. What the source says about the two settings

Read at tag v2.16.0, the pinned version (S1):
- `rd_kafka_broker_connect` raises `connects`, then calls `rd_kafka_broker_resolve`, except on a handle with no address yet, where it returns first (lines 2366 to 2401). Such an attempt counts as a connect without a resolution.
- `rd_kafka_broker_resolve` drops the cached address when `last resolution + broker.address.ttl` is before now, and then calls `getaddrinfo` (lines 1185 to 1232). So a connection attempt more than 1000 ms after that handle's last resolution resolves again at 1000 and at 0. Only an attempt within 1000 ms can use the cache.
- Once a client has learned brokers from metadata, it decommissions its `configured` bootstrap handle (`rdkafka_metadata.c` lines 477 to 532; `RD_KAFKA_LEARNED` and `RD_KAFKA_LOGICAL` handles stay). Statistics list only the handles still in `rk_brokers` (`rdkafka.c` lines 1912 to 2053). So a client resolves the name at least once for a handle that its later statistics do not show. If an early report does show it, its `source` is `configured`, and this plan leaves it out of every count.

That gives one accounting rule for a member whose statistics are complete: `resolutions = connects + 1`, when the bootstrap handle connected once and every other attempt resolved. A cached address, or an attempt with no address, makes resolutions lower.

## 1c. What the smoke showed

Read by this session from run [51834961946](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/51834961946) (2026-12-25, `success`, head `1f7d6e96`), artifact `k04-dns-smoke-51834961946-1` (id 17870678460, SHA-256 `464c79ba31ca06294adfaa4c4e71b0d0ddd394248ac7f76cd5fa54acdfff4ed2`, equal to GitHub's digest), and printed by `items/1023/k04-run-estimates.py`. One trial per setting, synthetic load, a diagnostic and not a result.

| Trial | Member | `broker.address.ttl` | Handles | Connects | Reconnects | Resolutions | Event Hubs queries | Resolutions - connects - 1 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | subject | 1000 | 17 | 17 | 0 | 18 | 180 | 0 |
| 1 | witness | 1000 | 17 | 17 | 0 | 18 | 180 | 0 |
| 2 | subject | 1000 | 17 | 57 | 40 | 58 | 580 | 0 |
| 2 | witness | 1000 | 17 | 17 | 0 | 23 | 230 | 5 |
| 3 | subject | 0 | 17 | 57 | 40 | 58 | 580 | 0 |
| 3 | witness | 1000 | 17 | 22 | 5 | 23 | 230 | 0 |
| 4 | subject | 1000 | 17 | 20 | 3 | 21 | 210 | 0 |
| 4 | witness | 1000 | 17 | 17 | 0 | 23 | 230 | 5 |

- Each resolution cost 10 queries: the name with each of 4 search domains and then alone, each as A and AAAA.
- Trials 2 and 3 used this plan's reconnect cause: 5 pauses of 20 s with `connections.max.idle.ms` 10000. Each gave 40 reconnects, 5 on each of 8 handles.
- Open points of the issue that needed the cluster: the identity may change `kube-system` (all 8 permissions `yes`, restart completed); the reconnect cause works; the limits read `150000 100000` and `4294967296` for every member; no Container Insights agent configuration was present; the raw logs of both CoreDNS pods held 1275753 bytes at the largest read.

## 1d. The witness's extra resolutions

The five unexplained resolutions of trials 2 and 4 are explained as follows. The counts are read from the artifact; the cause is inference.
- They appear in exactly the witness records that hold a second assignment and 31 reports. In trial 3 the witness also had a second assignment, but its record holds 32 reports, and there the 5 appear as reconnects. In trial 1 the witness had one assignment and no extra resolution.
- So the likely sequence is: the subject's window ended first and it left the group; the witness received the subject's partitions and opened connections to fetch them; its own window then ended before its next report. The DNS count includes those lookups and the statistics do not.

The fix is to end both counts at the same point: a K04 member closes only after one statistics report that follows its window's end (3A.4). The verifier publishes `final_report` and the unexplained difference for each member. The verdict rules read the subject only, and only with `final_report` true.

## 2. Scope

Four pull requests, each built after the one before it has merged: `k04-run-member`, `k04-run-workflow`, `k04-run-verifier`, `k04-run-rehearsal`. Each merges green on its own. Issue #1024 is active at the same time (its pull request 1036 merged on 2026-12-26). Where a pinned list has gained another entry, K04's entry follows it and nothing else changes.

### 2.1 Pull request 1: `k04-run-member`
1. `scenarios/K04/scenario.yaml` (3A.1) and `scenarios/K04/expected.yaml` (new; 3A.6).
2. `src/Parchwell.Kafka/Configuration/KafkaScenarioOverrideSetting.cs` (3A.2).
3. `src/Parchwell.Scenarios/Loading/ConsumerProcessingDefinitionReader.cs` and `src/Parchwell.Scenarios/Contracts/ScenarioContracts.cs` (3A.2).
4. `src/Parchwell.Enrichment/ConsumerProcessing/`: `ConsumerProcessingPlan.cs`, `ScenarioConsumerProcessingPlanSource.cs`, `ConsumerProcessingWorker.cs`, `ConsumerRecordCodec.cs` (3A.3, 3A.4).
5. `docs/adr/ADR-022.md` and the ADR-022 row of `docs/adr/review-map.md` (3A.5).
6. Tests under `tests/Parchwell.Kafka.Tests/Configuration/`, `tests/Parchwell.Scenarios.Tests/` and `tests/Parchwell.Enrichment.Tests/ConsumerProcessing/`.
7. `docs/operations/scenario-contract.md`, `docs/operations/k04-dns-smoke.md` (one sentence, 3A.4).
8. `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`, only as `renew` writes it (3A.7).

### 2.2 Pull request 2: `k04-run-workflow`
1. `.github/workflows/scenario.yml` (3B.1) and `infra/scripts/lifecycle/check-offline.sh` (the pinned options list, line 87, gains `'K04'` after `'K03-producer'`).
2. `infra/scripts/phase/coredns_logging.py`, `infra/scripts/phase/k04_dns_smoke.py` (only to import the two helpers that move, 3B.4), `infra/scripts/phase/consumer_repeat.py`, `infra/scripts/phase/phase.py`, and one new module beside them if the implementer wants one.
3. `infra/scripts/phase/rehearsal.py`: `Rehearsal.phases` only (3B.7).
4. `charts/parchwell/templates/jobs.yaml`, `charts/parchwell/values.schema.json`, `charts/parchwell/tests/test_consumer_chart.py` (3B.5).
5. `infra/scripts/phase/archive.py` and `infra/scripts/phase/archive_pack.py` (3B.6).
6. Tests under `infra/scripts/phase/tests/` and `infra/scripts/tests/`.
7. `docs/operations/consumer-workflow.md`, `docs/operations/chart-contract.md`, `docs/operations/archive-smoke.md`, `docs/operations/rehearsal.md`.

### 2.3 Pull request 3: `k04-run-verifier`
1. `src/Parchwell.Verifier/Common/Consumer/`: `ConsumerVerificationPlan.cs`, `ScenarioConsumerVerificationPlanSource.cs`, `ConsumerArtifactCodec.cs`, `ConsumerArtifactReader.cs`, `ConsumerArtifacts.cs`, and one new file for the DNS evidence.
2. `src/Parchwell.Verifier/VerifierHostOptions.cs`, `src/Parchwell.Verifier/VerifierHostOptionsValidator.cs`, `src/Parchwell.Verifier/Common/Phase/PhaseWireCodec.cs`.
3. `src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/ConsumerJudgement.cs` (two hook calls) and `src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/K04Judgement.cs` (new); `src/Parchwell.Verifier/Judge/ConsumerPhaseEvidence.cs`.
4. `src/Parchwell.Verifier/Parchwell.Verifier.csproj`: one `Content` line for `scenarios/K04/scenario.yaml`, in the form of the K02 line. The profile `c01-consumer.yaml` is already packaged.
5. Tests under `tests/Parchwell.Verifier.Tests/Consumer/`, `Judge/` and `Host/`.
6. `docs/operations/verifier-contract.md`.
7. Mutation files, only as 3C.6 sets: `c5_workflow.py`, `test_c5_workflow.py`, `test_c5_cohort_source_pins.py`, `c5_runtime.py`, `test_c5_runtime.py`, `stryker-c5-config.json`, `c5-sizing-rows.json` (added at `K04_S`, removed in the next commit), `c5-runtime-qualification.json` and `layout/1023_k04_pertest_qualification.py` (new), all under `tests/Parchwell.Verifier.Tests/Mutation/`; `.github/workflows/verifier-c5-mutation.yml` (one matrix row); `infra/scripts/phase/tests/test_workflow.py` (that workflow's pinned hash and the comment above it); `scripts/run-mutation-tests.py` (`SLOW_FIRST` gains the new checker test classes); `docs/operations/verifier-mutation.md`; `docs/operations/verifier-c5-sizing.md`.

### 2.4 Pull request 4: `k04-run-rehearsal`
1. `infra/scripts/phase/rehearsal.py` and `infra/scripts/phase/tests/test_rehearsal.py` (3D.1).
2. The smoke is retired (3D.3, Q9). Deleted: `.github/workflows/k04-dns-smoke.yml`, `infra/scripts/phase/k04_dns_smoke.py`, `infra/scripts/phase/tests/test_k04_dns_smoke.py`, `infra/scripts/tests/test_k04_dns_smoke_workflow.py`. Changed to drop it: `infra/scripts/phase/phase.py`, `infra/scripts/phase/coredns_logging.py` (docstring), `infra/scripts/phase/tests/test_coredns_logging.py`, `infra/scripts/phase/tests/test_phase.py`, `infra/scripts/phase/tests/test_storage_readiness_workflow.py`, `infra/scripts/lifecycle/dispatch-state.py`, `infra/scripts/tests/test_dispatch_state.py`, `infra/scripts/lifecycle/check-offline.sh`, `charts/parchwell/templates/_consumer.tpl`, `charts/parchwell/values.schema.json`, `charts/parchwell/tests/test_consumer_chart.py`, `src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingOptions.cs`, `src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingPlan.cs`, `src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingWorker.cs`, `tests/Parchwell.Enrichment.Tests/ConsumerProcessing/K04ConnectionAndPauseTests.cs`, `tests/Parchwell.ArchitectureTests/DeploymentContracts/ChartContractTests.cs`.
3. `docs/operations/k04-dns-smoke.md`, `docs/operations/chart-contract.md`, `docs/operations/rehearsal.md`.

Paths that must not change in any of the four: `results/`, every other `expected.yaml` and `scenario.yaml`, `scenarios/profiles/`, `infra/persistent/`, `infra/ephemeral/`, `infra/cluster/`, `infra/scripts/lifecycle/lifecycle.sh`, `.github/workflows/scenario-rehearsal.yml` (it already offers K04), `docs/blueprint.md`, every ADR but ADR-022, `AGENTS.md`, `CLAUDE.md`, and the K02 and K03 smoke modules.

## 3. External contracts

### 3A. `k04-run-member`

#### 3A.1 `scenarios/K04/scenario.yaml`

The two blocks below replace `configurations:` and `consumer_processing.configurations:`. Nothing else in the file changes.

```yaml
configurations:
  C0:
    EnrichmentConsumer:
      connections.max.idle.ms: 10000
  C1:
    EnrichmentConsumer:
      broker.address.ttl: 0
      connections.max.idle.ms: 10000
```

```yaml
    C0:
      record_connections: true
      idle_pauses: {count: 5, every_ms: 60000, duration_ms: 20000}
    C1:
      record_connections: true
      idle_pauses: {count: 5, every_ms: 60000, duration_ms: 20000}
```

C0 states no `broker.address.ttl`, because 1000 is the baseline (`BaselineSettingsCatalog.cs` line 73). So the configurations differ only in that setting. The pause values are the smoke's trials 2 and 3.

#### 3A.2 Override policy and loader

- `KafkaScenarioOverridePolicy` gains `broker.address.ttl`, an integer from 0 to 86400000, for `EnrichmentConsumer` and inventory item K04. Its `connections.max.idle.ms` entry gains the role `EnrichmentConsumer` and the item K04; its omission list stays A04 only. Bounds: S2 lines 32 and 35.
- The loader's fixed overrides for K04 are exactly 3A.1's. Any other set of overrides fails the existing fixed-override check, as for C06.
- Each K04 entry holds exactly `record_connections` and `idle_pauses`; `idle_pauses` holds exactly the plain integers `count`, `every_ms` and `duration_ms`. A missing or extra key, or a value of another type, is `consumer_processing_shape`. Another integer is `consumer_processing_literal`, at `consumer_processing.configurations.<id>.idle_pauses.<key>`. The literals are reader constants.
- The definition exposes the idle pauses per configuration, and nothing for every other item.

#### 3A.3 Worker: declared settings and pauses

- The worker accepts `broker.address.ttl` (0 to 86400000) and `connections.max.idle.ms` (0 to 2147483647) as declared consumer settings and applies them before the registration marker, so `effective_settings` shows them.
- The K04 subject runs the declared pauses: pause k starts at the first loop pass at or after k x `every_ms` from the window start and lasts `duration_ms`. The pause itself, its two rows and the buffer handling do not change (smoke plan 3A.4). The witness never pauses.
- WHEN the four smoke options are present, THEN they replace the declared settings and pauses, so the smoke stays valid until pull request 4 removes it.

#### 3A.4 Worker: the final report

WHEN a K04 member's window has elapsed, THEN it appends one row `{"schema_version":1,"kind":"window_ended","instance_id":...,"row_sequence":...,"event_utc":...}`. It then keeps polling and processing as before, starts no pause, and leaves the loop at the first pass after a `connections` row has been appended behind that row, or 20000 ms after the window elapsed. It then closes as today. The statistics interval is the baseline 15000 ms, so one report is due in that time. 20000 ms is a policy value. The watchdog stays at the window plus 120 s.

Every other scenario's marker, rows and end are unchanged. The smoke's parser ignores the new row kind (`k02_cpu_smoke.py` lines 114 to 116). `docs/operations/k04-dns-smoke.md` gains one sentence under "Evidence file": "From pull request `k04-run-member` of plan k04-run, a member closes only after one statistics report that follows its window's end, or 20 s."

#### 3A.5 ADR-022 text (Q2, Q3)

In docs/adr/ADR-022.md, Amendment 3, exactly these replacements:
1. "DNS evidence", from "and once the job ends, whether it passed or failed, it deletes the ConfigMap and restarts the `coredns` deployment again" up to and including the link and "point 6).", becomes: "and once the job ends, whether it passed or failed, it removes its override and restarts the `coredns` deployment again ([#911 decision 7680251244](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680251244), point 6). It deletes the ConfigMap when it created it, and otherwise removes only its own key ([#1023 decision 8064895418](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1023#issuecomment-8064895418), point 2)."
2. "DNS evidence", the last two sentences become: "The workflow reads the pod IP address of every pod in the repeat. It counts a query for a member when the query's client address in the CoreDNS log is that member's pod IP; it compares no CoreDNS log time with a member's own times. It gives the verifier each member's counts by name class, query type and response code, with the pod UID; the verifier checks their shape and identity and derives every published figure from them. No raw log, DNS name or client address leaves the runner's private directory."
3. "Reconnects", the first sentence becomes: "K04 counts a reconnect when a broker handle's `disconnects` counter in a member's librdkafka statistics (Fact: S7) is higher in one report whose state is `UP` than in the `UP` report before it. A disconnection alone is not a reconnect, and several between two reports count once."
4. "Configuration fidelity", after the sentence that ends "the witness keeps the baseline 1000.", add: "In K04 both members' CPU and memory limits must be the chart's."
5. "Invalid run", the K04 bullet: "a member's pod JSON has no pod IP address" becomes "a member's pod IP address cannot be read", and "any other pod of the job" becomes "any other pod of the repeat".
6. "Consequences": "CoreDNS restarts twice per K04 job" becomes "CoreDNS restarts twice per K04 phase job".

These answer the three points of control action 7729004855: 4 the limits rule, 2 publication, 3 the reconnect. "Any other pod of the repeat" is enough because queries before the repeat's start read are not counted. In `docs/adr/review-map.md` the ADR-022 row takes the version `git hash-object docs/adr/ADR-022.md` prints, after the implementer has checked that row's links as the file's "How the links are used" sets.

#### 3A.6 `scenarios/K04/expected.yaml` (Q1)

Hari decides this content. The implementer commits it byte for byte, with LF line endings and one final newline.

```yaml
schema_version: 1
id: K04
subject: >-
  Kubernetes gives a pod the resolver option ndots:5. The Event Hubs name has
  fewer than five dots, so the resolver tries the pod's search domains before
  the name itself. librdkafka caches a resolved broker address for
  broker.address.ttl, 1000 ms by default. K04 asks how many DNS queries one
  resolution of the Event Hubs name costs, and whether a consumer that
  reconnects resolves the name again, with broker.address.ttl at 1000 and
  at 0.

assessment_rules:
  counted_repeats: complete_valid only
  repeats_per_configuration: 5
  replacements: 0
  evidence: >-
    The verifier consumer block of each repeat: status, counts and k04
    (docs/operations/verifier-contract.md). For the subject and the witness,
    k04 holds the resolver values the member read at start (resolv_ndots,
    resolv_search_count, resolv_nameserver_count), its pauses, its consumer
    errors, its connections and its DNS query counts.
  dns_counts: >-
    CoreDNS logs every query while the run lasts. A query belongs to a member
    when its client address is the member's pod address. absolute is the
    Event Hubs name itself, search is that name followed by a search domain,
    and other is any other name. resolutions is the number of absolute A
    queries. A repeat whose logs or pod addresses could not be read
    completely has no verifier result, reason consumer_dns_not_counted.
  reconnect: >-
    A reconnect is counted on one broker handle when a statistics report in
    state UP shows a higher disconnects counter than the UP report before it.
    A disconnection alone is never counted. Several reconnects between two
    reports count once, so the number is a lower bound.
  accounting: >-
    connects is the number of connection attempts the member's last reports
    show, and handles the number of broker handles with at least one. Both
    leave out the client's bootstrap handle, for which it resolves the name
    once more. So resolutions equals connects plus 1 when every attempt
    resolved the name. It is at most handles plus 1 when only first
    connections did and no reconnect resolved the name again.
  reconnect_cause: >-
    The subject pauses its own partitions five times for 20 s. It has
    connections.max.idle.ms 10000 in both configurations, so librdkafka
    closes its idle connections, and it reconnects after each pause. The
    baseline value is 0. The witness keeps the baseline and never pauses.
  window_policy: >-
    The 480000 ms member window, the wait of at most 20000 ms for a last
    statistics report and the 30000 ms completion deadline are policy values,
    not measurements.

configurations:
  both:
    H1_search_domains_first:
      question: >-
        Does each resolution of the Event Hubs name ask every search domain
        first?
      holds_when: >-
        All 5 repeats of C0 and of C1 counted, and in each, for the subject
        and the witness: resolv_ndots is 5, dns.unparsed is 0,
        dns.resolutions is at least 1, dns.absolute_aaaa equals
        dns.absolute_a, dns.distinct_search_names equals resolv_search_count,
        and dns.search_a and dns.search_aaaa each equal resolv_search_count
        times dns.absolute_a.
      contradicted_when: >-
        In at least one counted repeat, for the subject or the witness,
        resolv_ndots is 5, dns.unparsed is 0, dns.resolutions is at least 1
        and dns.distinct_search_names is lower than resolv_search_count.
      otherwise: inconclusive
      value: >-
        dns.event_hubs divided by dns.resolutions, the DNS queries per
        resolution, per repeat and member.
    queries_per_reconnect:
      mode: recorded_only
      value: >-
        Per repeat, for the subject: connections.reconnects, dns.event_hubs,
        and dns.event_hubs divided by dns.resolutions, times
        (dns.resolutions minus connections.handles minus 1), divided by
        connections.reconnects; null when connections.connects does not equal
        connections.handles plus connections.reconnects.
    witness_accounting:
      mode: recorded_only
      value: >-
        Per repeat, for the witness: connections, dns.resolutions, and
        dns.resolutions minus connections.connects minus 1.
    other_queries:
      mode: recorded_only
      value: Per repeat and member, dns.other.
    consumer_errors:
      mode: recorded_only
      value: Per repeat and member, consumer_errors.
    committed_never_processed:
      mode: finding
      when: >-
        In at least one counted repeat, counts.committed_never_processed >= 1.
      text: >-
        A message was marked done without being processed. It is reported on
        its own line, with the partitions concerned, and does not change the
        verdict.
    processed_again:
      mode: recorded_only
      value: counts.processed_again per repeat.
  C0:
    H2_reconnect_resolves_again_ttl_1000:
      question: >-
        Does a subject that reconnects more than 1000 ms after its last
        resolution resolve the name again?
      holds_when: >-
        All 5 repeats of the configuration counted, and in each, for the
        subject: pauses.started and pauses.ended are 5,
        connections.final_report is true, connections.reconnects is at least
        5, dns.unparsed is 0, and dns.resolutions equals connections.connects
        plus 1.
      contradicted_when: >-
        In at least one counted repeat of the configuration, for the subject:
        connections.final_report is true, connections.reconnects is at least
        5, dns.unparsed is 0, and dns.resolutions is at most
        connections.handles plus 1.
      otherwise: inconclusive
  C1:
    H2_reconnect_resolves_again_ttl_0:
      question: >-
        Does a subject that reconnects more than 1000 ms after its last
        resolution resolve the name again?
      holds_when: >-
        All 5 repeats of the configuration counted, and in each, for the
        subject: pauses.started and pauses.ended are 5,
        connections.final_report is true, connections.reconnects is at least
        5, dns.unparsed is 0, and dns.resolutions equals connections.connects
        plus 1.
      contradicted_when: >-
        In at least one counted repeat of the configuration, for the subject:
        connections.final_report is true, connections.reconnects is at least
        5, dns.unparsed is 0, and dns.resolutions is at most
        connections.handles plus 1.
      otherwise: inconclusive

verdict:
  confirmed_when: H1 holds, and H2 holds in C0 and in C1.
  contradicted_when: H1 is contradicted, or H2 is contradicted in C0 or in C1.
  no_verdict_when: >-
    Neither applies, or fewer than 5 repeats of either configuration are
    counted; the run is investigated, not published.
  smoke_run: never published as a result; it gives no verdict.
  separate_lines: >-
    The queries per reconnect, the witness's accounting, the other queries,
    the consumer errors, the committed_never_processed finding and
    processed_again are published on their own lines and do not change the
    verdict.
  text_must_state:
    - How a reconnect is counted, that the count is a lower bound, and that a disconnection alone is not one.
    - >-
      What caused the reconnects, and that the subject's
      connections.max.idle.ms was 10000 in both configurations, not the
      baseline 0.
    - >-
      Every planned reconnect came more than 1000 ms after the last
      resolution. An attempt within 1000 ms, where the cache could be used,
      is not tested, so equal counts at 1000 and 0 do not show that the
      setting has no effect.
    - >-
      Not tested: a reduced ndots or a trailing-dot name, and an address
      change behind the Event Hubs name during a run (docs/blueprint.md
      section 12, K04 note).
    - >-
      The number of queries per resolution depends on the pod's number of
      search domains, which the result gives.
    - The workload is synthetic.

sources:
  - https://kubernetes.io/docs/concepts/services-networking/dns-pod-service/
  - https://github.com/confluentinc/librdkafka/blob/v2.16.0/CONFIGURATION.md
  - https://github.com/confluentinc/librdkafka/blob/v2.16.0/STATISTICS.md
  - https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_broker.c
  - https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_metadata.c
```

Why this shape:
- H1 has a documented expectation, and its rule compares counts from one log, so it needs no statistics.
- H1 is contradicted only when a search domain was never asked. The resolver repeats a query that gets no answer in time (S4), and a repeat can make the counts unequal in either direction, but it cannot remove a name. Unequal counts alone are therefore `inconclusive`.
- H2 compares two independent sources: DNS counts from CoreDNS and connection attempts from librdkafka.
- H2 is contradicted only when the resolutions cover no more than the first connections, although the subject reconnected at least 5 times. A smaller shortfall is `inconclusive`: a connection that drops within 1000 ms of its resolution can retry from the cache, as documented, and an attempt with no address sends no query.
- More resolutions than `connects` plus 1 is also `inconclusive`, because an unexplained resolution could hide a cached one.
- At least 5 reconnects means at least one for each pause. The smoke gave 40.

#### 3A.7 Mutation qualification

This pull request changes shared mutation inputs (`src/Parchwell.Kafka/`, `src/Parchwell.Scenarios/`) and no target. After the cold review clears it, the implementer runs A3. WHEN it reports only shared inputs, THEN the implementer runs `c5_runtime.py renew` with the basis `K04 scenario definition (issue 1023, items/1023/plan-k04-run.md): shared inputs only; no verifier target changes.` and commits what it writes. WHEN it reports a target re-measurement, THEN the implementer stops (section 13).

### 3B. `k04-run-workflow`

#### 3B.1 `.github/workflows/scenario.yml`

The trigger does not change. Exactly these changes:
- The `scenario` options gain `- K04` after `- K03-producer`.
- Each place that names K03 for a consumer scenario also names K04: the `PARCHWELL_PHASE` expressions (lines 90 and 550), the three artifact names of job `probe` (lines 239, 249 and 266, `k04-C0`), the three of job `full-C3` (lines 728, 738 and 755, `k04-C1`), the exclusion of line 307, and the case pattern of line 585.
- Job `probe` gains, directly before `Destroy ephemeral infrastructure`, a step `Turn off CoreDNS query logging`, id `disable_dns_logging`, `timeout-minutes: 10`, which runs `bash infra/scripts/phase/phase.sh disable-dns-logging` with `if: always() && inputs.scenario == 'K04' && steps.azure_session.outcome == 'success' && steps.credentials.outcome == 'success'`.
- Job `full-C3`: the conditions of the tools step (line 621) and of `leftover_credentials` (line 773) admit K04 beside K03-producer; `leftover_policies` (line 779) gains `inputs.scenario == 'K03-producer' &&` after `always() &&`. Directly before `Stop the cluster at dispatch end` it gains the same `disable_dns_logging` step with `if: always() && inputs.scenario == 'K04' && steps.azure_session.outcome == 'success' && (steps.credentials.outcome == 'success' || steps.leftover_credentials.outcome == 'success')`.

Job `full-C3` runs whatever job `probe` did, so its step also covers a lost first runner. A failed cleanup fails its job. The step is in no `REQUIRED_STEPS` or `WORKLOAD_STEPS` list, because other scenarios skip it.

#### 3B.2 Commands

`phase.py`: `SCENARIOS["K04"]` becomes `{"C0": "C0", "C1": "C1"}`. A new command `disable-dns-logging`, without an argument, runs `CoreDNS.disable` and returns its status. It reads no phase file. `REHEARSAL_GATED` already holds K04; its comment also names this plan.

#### 3B.3 Order of one K04 phase

1. Enable query logging as in the smoke (smoke plan 3B.4, `CoreDNS.enable`). WHEN it fails, THEN every repeat is skipped with the reason it returns.
2. The storage access check, as today.
3. Confirm logging (`CoreDNS.confirm`, 60 s). WHEN it fails, THEN every repeat is skipped with `query_logging_not_confirmed`. The phase budget starts after this step.
4. For each repeat, before the subject's render: the start read (`CoreDNS.read`), cap 120 s. A failed read does not stop the repeat.
5. After readiness: the two members' pod address and pod UID, from `kubectl get pods -l job-name=<job>`, cap 60 s.
6. After both members are collected: the addresses of the repeat's start-line and load generator pods, then the end read, together capped at 150 s. Then the outcome and the counts (3B.4), then verify.

The CoreDNS record of the smoke's `coredns` key (permissions, `agent_config_present`, `custom_state`, `restart_completed`, `confirmed`, `pod_count`, `image_tags`, `log_bytes`) is saved in `phase-status.json` under `k04_dns`. K04 joins `EVICTION_SCENARIOS`.

#### 3B.4 DNS evidence of one repeat

The counting code does not change: `count_queries`, `dns_outcome` and `pod_address`. The last two move from `k04_dns_smoke.py` to `coredns_logging.py`. `dns_outcome` takes the start-line and load generator addresses as further pods whose address a member may not share.

One file per repeat, `<artifacts>/k04-dns/r<k>.json`, strict JSON:

```
{"dialect": "k04_dns_evidence", "schema_version": 1, "repeat": k,
 "outcome": "counted" | "coredns_pods_changed" | "coredns_log_truncated" | "coredns_log_unreadable" | "pod_ip_missing" | "pod_ip_shared",
 "members": {"subject": <member> | null, "witness": <member> | null}}
<member> = {"pod_uid": string, "unparsed": int, "distinct_search_names": int,
            "rows": [{"class": "absolute"|"search"|"other", "type": string, "rcode": string, "count": int}, ...]}
```

`rows` is sorted by class, type and rcode. Both members are null unless `outcome` is `counted`. WHEN `outcome` is not `counted`, THEN verify is not attempted, with reason `consumer_dns_not_counted`. `consumer_wait_exhausted` and `consumer_pod_evicted` take precedence. No log line, DNS name or IP address is written to the file, printed or saved in the state. The raw logs stay in the private directory and are deleted after each read, as today.

#### 3B.5 The evidence reaches the verifier

- `Phase.values`, for a K04 `verify`, reads the repeat's file and sets `runtime.consumer_dns_evidence` to the compact JSON text of `{"schema_version": 1, "subject": <member>, "witness": <member>}`. WHEN the file is missing, malformed or not `counted`, THEN it raises `Failure`, and `render` records `render_failed`, as for C07's overlap evidence.
- `values.schema.json`: `consumer_dns_evidence` is a string of 2 to 16384 characters, required for K04 `verify` and refused everywhere else.
- `jobs.yaml`: a K04 `verify` Job gets `Verifier__ConsumerDnsEvidence` with that value, quoted. Every other Job is byte-equal to today's.

#### 3B.6 Budget and archive

- `worst_case_seconds("K04")` is C01's sum plus the 120, 60 and 150 s of 3B.3: 5372. `budget("K04")` is `(7800, 5400)` for both phases (Q5): the worst case rounded up to 100 s, and that reserve plus 4 x 600 s.
- `archive.py` admits K04 with phases C0 and C1 and run prefix `k04` wherever it lists K03 for a consumer (lines 312, 2461 and 2471); `archive_pack.py` line 40 gains K04. The raw DNS logs are never archived.

#### 3B.7 Rehearsal until pull request 4

`Rehearsal.phases("K04")` returns `["C0"]`, so `Rehearsal K04` keeps rehearsing the smoke once after `SCENARIOS` gains C1. Pull request 4 removes this.

### 3C. `k04-run-verifier`

#### 3C.1 Admission, options and evidence

- K04 with C0 or C1 is admitted wherever K03 is: `IsConsumerScenario`, `PhaseWireCodec` line 350, the plan source and the options validator's message, which ends `K02, K03 or K04.` K04 is no stop, rebalance, overlap, zombie, fenced, CPU or memory scenario.
- `VerifierHostOptions` gains `ConsumerDnsEvidence`, a string. For a K04 consumer verify it must parse to exactly the shape of 3B.5, else the error `Verifier:ConsumerDnsEvidence must be the K04 DNS evidence document.` For any other run it must be absent, else `Verifier:ConsumerDnsEvidence is for a K04 consumer verify only.`
- The shape is closed at every level: `schema_version` 1; each `pod_uid` a GUID in form D; counts nonnegative and `count` at least 1; at most 64 rows; `class` one of the three; `type` matching `[A-Z0-9-]{1,16}`; `rcode` matching `[A-Z0-9]{1,16}` or `-`; rows sorted by class, type and rcode in ordinal order, with no repeated triple.
- The plan carries the window, the evidence and no other special field. The members' expected settings come from the packaged scenario file, as for every consumer item. So `broker.address.ttl` and `connections.max.idle.ms` are checked by the existing settings check, reason `consumer_configuration_mismatch`.

#### 3C.2 Records

- A K04 registration holds the common keys plus exactly `cgroup_v2` (boolean), `cpu_max` and `memory_max` (string or null), `resolv_ndots`, `resolv_search_count` and `resolv_nameserver_count` (nonnegative integer or null). Otherwise it is `consumer_registration_invalid`. Another scenario's registration with a `resolv_` key stays invalid.
- A K04 record admits, beside the common kinds, `consumer_error` and:
  - `pause`: `event` `started` or `ended`, `pause_number` at least 1, `event_utc`;
  - `connections`: `brokers`, `event_utc`; each broker holds exactly the seven keys of smoke plan 3A.5, `source` and `state` string or null, the others integer or null;
  - `window_ended`: `event_utc`.
  A `resource` or `statistics` row, a stop receipt or a shutdown mode is `consumer_record_invalid`. So is any of the three new kinds in another scenario's record.

#### 3C.3 Fidelity and identity

For each K04 member the repeat is invalid with `consumer_configuration_mismatch`, and a diagnostic whose detail is `Field:<name>`, WHEN `cgroup_v2` is not true, `cpu_max` is not `150000 100000`, `memory_max` is not `4294967296`, or the evidence's `pod_uid` for the member's role is not the registration's `pod_uid`. The expected limits are verifier constants, the chart's values. The ending rule is the existing one: a completion receipt and no kill intent.

#### 3C.4 Block key `k04`

A complete_valid K04 block carries `k04` after every existing key:

```
"k04": {"subject": <member>, "witness": <member>}
<member> = {
  "resolv_ndots": int|null, "resolv_search_count": int|null, "resolv_nameserver_count": int|null,
  "pauses": {"started": int, "ended": int},
  "consumer_errors": {"rows": int, "fatal_rows": int, "codes": [int, ...]},
  "connections": {"reports": int, "final_report": bool, "handles": int, "connects": int|null, "reconnects": int|null},
  "dns": {"resolutions": int, "event_hubs": int, "absolute_a": int, "absolute_aaaa": int, "search_a": int, "search_aaaa": int,
          "other": int, "unparsed": int, "distinct_search_names": int, "rows": [<row of 3B.4>, ...]}
}
```

- `reports` is the number of `connections` rows. `final_report` is true WHEN exactly one `window_ended` row exists and a `connections` row has a higher `row_sequence`.
- A handle is one (`source`, `node_id`) pair. Its reports are taken in `row_sequence` order. Its reconnects follow smoke plan 3B.5: the number of `UP` reports whose `disconnects` is higher than in the `UP` report before; null WHEN a counter is null or falls, or the last `connects` is below that number plus 1.
- A handle whose `source` is `configured` is left out of `handles`, `connects` and `reconnects` (1b).
- `handles` counts the handles whose last `connects` is at least 1. `connects` is the sum of every handle's last `connects`, null WHEN any handle has a null or falling counter. `reconnects` is the sum over handles, null WHEN any handle's is null.
- `dns`: `absolute_a` is the sum of rows with class `absolute` and type `A`, and so on; `resolutions` equals `absolute_a`; `event_hubs` is the sum of every `absolute` and `search` row; `other` the sum of `other` rows. `rows`, `unparsed` and `distinct_search_names` are the evidence's.
- `consumer_errors` is as K03's.

`ConsumerPhaseEvidence` requires `k04` for a complete_valid K04 block and refuses it elsewhere. It checks the shape above, closed at every level, with the row rules of 3C.1, and that `resolutions`, `event_hubs`, the four class counts and `other` equal the sums of `rows`. The projection writes `k04` last. Every other scenario's block and projection bytes are unchanged.

#### 3C.5 Contract text

`docs/operations/verifier-contract.md` names K04 wherever it names K03 for a consumer, and gains one K04 passage after K03's: the registration keys, the row kinds, the evidence option, the fidelity rule and the `k04` key.

#### 3C.6 Mutation route (Q8)

The route is the K03 plan's 3D.5, M1 to M8, as the K03-producer pull request last ran it (`c5_runtime.py` lines 473 to 598; docs/operations/verifier-mutation.md lines 448 to 456), with these values:
- `TARGETS` gains `"consumer-k04": ("VerifyRun/Consumer/Judgement/K04Judgement.cs", 1)` at its end. The mutation workflow's matrix and the Stryker `mutate` list gain it at their ends. The shard count goes from 78 to 79, and each count in the documentation and tests follows. `PRIMARY_CUTS` does not change.
- The typed cohorts of `ConsumerPhaseEvidence.cs` get new pins as M1a sets, with at most two local bootstrap invocations.
- The sizing rows are the 19 shards of `K03P_RECEIPTS` and `consumer-k04`, 20 in all.
- `K04_S`, `K04_RECEIPTS`, `K04_SHARED_PINS`, `K04_LIMIT_SECONDS` 4500 and `K04_TARGET_PATHS` (the K03P targets and `K04Judgement.cs`) form a K04 rule with the K03P rule's checks. At a head that descends from `K04_S` it replaces the K02, K03 and K03P rules. WHEN `main` has gained a newer rule of the same form, THEN the K04 rule replaces that one too, and its shards join the rows.
- Before the handoff at `K04_S`, the check of docs/agents/factory-scenarios.md "Cohort source pins" runs.
- After merge, one passing fast run on `main` is required before the scenario dispatch.

### 3D. `k04-run-rehearsal`

#### 3D.1 The scenario rehearsal

- `Rehearsal K04` runs phases C0 and C1. In each it enables logging, runs the storage check, confirms logging, runs repeat 1 through `ConsumerRepeats.repeat`, and then runs `disable-dns-logging`'s code. The emulated CoreDNS stays as it is.
- K04 joins `CGROUP_SCENARIOS`, so each member host gets the cgroup files of its rendered limits, `150000 100000` and `4294967296`. Without them the fidelity check of 3C.3 fails every repeat (`write_cgroup`). A K04 directory holds the same four files as a K02 one. `docs/operations/rehearsal.md` names K04 beside K02 and K03 in both places that describe `PARCHWELL_REHEARSAL_CGROUP`.
- A configuration is `counted` WHEN both verifier statuses are complete_valid, as for every scenario, and `k04.subject` shows `pauses` 5 and 5, `final_report` true and `reconnects` at least 5, and the emulated ConfigMap is absent at the end. The local smoke rehearsal gave 9 and 7 reconnects ([report 8071694262](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1023#issuecomment-8071694262)).
- `rehearse_dns_smoke` and the branch of 3B.7 are removed. In `test_h1_no_smoke_path_remains` the list of names that hold `smoke` is compared with `[]` again, and `phases('K04')` is `['C0', 'C1']`.
- The local worker takes about the same time as in the smoke's rehearsal: that run, 51830735182, took 34 min for four trials. This one runs two repeats.

#### 3D.2 What the rehearsal cannot show

A real CoreDNS log or restart, `ndots:5`, search domains, the number of queries per resolution, `resolutions` against `connects`, how Event Hubs or Azure closes connections, log ingestion, or the workflow's cleanup steps. Its DNS counts are synthetic. It is never evidence about K04. `docs/operations/rehearsal.md` says so in place of the smoke's text.

#### 3D.3 The smoke is retired (Q9)

The files and code of 2.4 item 2 go: the workflow, the module, its commands, the four trial options, `consumer_reconnect` and their tests. `docs/operations/k04-dns-smoke.md` stays as the record of run 51834961946. It says that the code was removed and names the last commit that holds it, and it keeps "Turning logging off", with `disable-dns-logging` as the command. The tests of the pause, connection and marker behaviour stay and use the declared configurations. The implementation notes list each deleted test with the test that covers its behaviour, or why none is needed.

## 4. Requirements

- M1. WHEN K04's scenario file loads THEN C0 and C1 hold 3A.1's overrides and pauses, window 480000 and deadline 30000. WHEN an entry or override differs THEN the load fails as 3A.2 sets.
- M2. WHEN a K04 subject registers THEN `effective_settings` shows `connections.max.idle.ms` `10000`, and `broker.address.ttl` `1000` in C0 and `0` in C1. The witness shows `0` and `1000`.
- M3. WHEN a K04 subject runs THEN it pauses 5 times as 3A.3 sets. The witness never pauses.
- M4. WHEN a K04 window elapses THEN 3A.4 holds, including the 20000 ms cap.
- M5. WHEN the smoke options are present THEN they win. Other scenarios are unchanged.
- M6. `expected.yaml` and the ADR text equal 3A.6 and 3A.5.
- W1. WHEN `scenario.yml` is read THEN it differs from the base only as 3B.1 lists.
- W2. WHEN a K04 phase runs THEN the order and caps of 3B.3 hold, and each enabling failure skips every repeat with its reason.
- W3. WHEN a repeat ends THEN its evidence file follows 3B.4. WHEN the outcome is not `counted` THEN verify is not attempted, with `consumer_dns_not_counted`.
- W4. WHEN a K04 verify is rendered THEN it carries the evidence. No other Job does.
- W5. WHEN cleanup runs, in either job, THEN it removes only our override, restarts CoreDNS, and exits 1 unless both succeeded.
- W6. The budget, archive lists and rehearsal phases follow 3B.6 and 3B.7.
- W7. WHEN any K04 file, log line or state is written THEN it holds no DNS name from the query logs and no client address.
- V1. Options, codec, plan source and packaging admit K04 as 3C.1 sets, and refuse malformed or misplaced evidence.
- V2. Registrations and rows follow 3C.2.
- V3. Fidelity and identity follow 3C.3.
- V4. The `k04` key and its checks follow 3C.4. Every other scenario is unchanged.
- V5. The mutation route follows 3C.6, and A3 reports `qualified`.
- H1. The rehearsal follows 3D.1. WHEN a K04 member host starts THEN its cgroup files hold the chart's limits. WHEN a subject shows fewer than 5 reconnects or no final report THEN the configuration is not counted.
- H2. No smoke path, option or workflow remains, and every other scenario is unchanged.

## 5. Invariants and safety rules

- No pull request dispatches a workflow, touches Azure or holds a credential (AGENTS.md hard safety rules 2 and 3). `scenario.yml` keeps `workflow_dispatch` as its only trigger.
- No role, network, private endpoint or Terraform change.
- No baseline Kafka setting changes. Only K04's subject has the two overrides.
- While logging is on, CoreDNS logs every pod's queries. The concurrency group keeps other scenario runs out.
- One ephemeral environment at a time, with the always-run destroy and stop.
- `expected.yaml` is K04's first and is added under this plan's approval (AGENTS.md "Code Review Rules", first bullet's exception).
- Standing fixture rule. When an existing test's fixture is rejected by a check this plan adds or tightens, the implementer does exactly one of: (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce. The rule never permits removing a case, loosening an assertion or changing a check. A test that pins a list, count or file hash this plan changes takes the new value and nothing else. The one removal is the smoke's own tests (3D.3). The implementation notes list each change with the check that forces it, and the cold review and Codex review check each ([#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567) point 2).

## 6. Test map

`k04-run-member`:
- M1: the committed file loads with the values above. Refused with `consumer_processing_shape`: a missing `idle_pauses`, a missing `every_ms`, an extra key, `"5"` quoted. Refused with `consumer_processing_literal`: `count` 4 and 6, `every_ms` 59999, `duration_ms` 20001. Refused by the fixed-override check: `broker.address.ttl: 1` in C1, `broker.address.ttl: 0` in C0, C1 without `connections.max.idle.ms`. The override policy accepts `broker.address.ttl` 0 and 86400000 and refuses -1 and 86400001, for the consumer role; it refuses the key for `LoadGenProducer`. The omission `omit` of `connections.max.idle.ms` stays A04's alone.
- M2, M3: with the test clock, C0 and C1 subjects show the settings above; `Pause` at 60000 ms and not at 59999, `Resume` at 80000 ms, five of each; the witness none.
- M4: a report at 480500 ms gives rows `window_ended` then `connections`, and `Close` follows. With no report, `Close` comes at 500000 ms and not at 499999. A message returned at 485000 ms is processed. A report before 480000 ms does not end the wait. K02's and K03's row sequences are unchanged.
- M5: smoke row 1 on a K04 C0 subject gives idle `0` and no pause.
- M6: the SHA-256 of `expected.yaml` equals that of the approved block. A1 checks the ADR sentences by `grep -F`.

`k04-run-workflow`, with stub commands and a fake clock:
- W1: a structural comparison of the workflow with its base version after 3B.1's changes; the step order in both jobs; the pinned hash of `scenario.yml`.
- W2: each of the reasons of `CoreDNS.enable`, and `query_logging_not_confirmed`, skips 5 repeats and starts no member Job. A good run issues the commands in 3B.3's order. A start read that fails gives `coredns_log_unreadable` and the members still run.
- W3: one case per outcome; `pod_ip_shared` for the start-line pod and for the load generator pod. With the smoke's S6 log lines the subject's file holds `absolute` A 1, `absolute` AAAA 1, `search` A 1, `other` A 1, `unparsed` 1 and `distinct_search_names` 1. An evicted member gives `consumer_pod_evicted` even when the logs were truncated.
- W4: the runtime value for that file; `Failure` for a missing file, invalid JSON and `outcome` `pod_ip_missing`; the schema refuses a K04 verify without the value, and a K03 verify or a K04 `consumer-subject` with it.
- W5: `disable-dns-logging` from an absent ConfigMap, our own, and one with another key, which keeps that key; exit 1 when the rollout fails.
- W6: `worst_case_seconds("K04") == 5372`; `budget("K04") == budget("K04", "C1") == (7800, 5400)`; K03 stays `(7500, 5100)`; the archive accepts K04 C0 and C1 with prefix `k04`, refuses C2, and archives a member with `pause`, `connections` and `window_ended` rows without a gap; `phases("K04") == ["C0"]`.
- W7: the evidence file, the state file and the captured output of the W3 case hold none of `servicebus`, `cluster.local`, `microsoftonline` and `10.244`.

`k04-run-verifier`:
- V1: K04 C0 and C1 validate; C2 fails. Refused evidence: missing; `schema_version` 2; an extra key; `count` 0; class `name`; type `a`; rows out of order; a repeated triple; 65 rows; a `pod_uid` that is not a GUID. A K03 verify with the option set gives the second error of 3C.1. The plan source gives the subject `broker.address.ttl` `1000` in C0 and `0` in C1, and the witness `1000` in both.
- V2: the smoke's registration values (`5`, `4`, `1`) read; a missing `resolv_ndots`, a K03 key added, or a K03 registration with `resolv_ndots`, is invalid. Each new row reads. Invalid: `pause_number` 0, `event` `paused`, a broker without `rxidle`, `connects` `"1"`, a K04 `resource` row, a K03 `window_ended` row.
- V3: the smoke's limits pass; `cpu_max` `20000 100000`, `memory_max` `4294967295`, `cgroup_v2` false, and swapped pod UIDs each give their `Field:` detail.
- V4, connections: reports (connects, disconnects, state) on one handle, with the values of smoke plan S5 for `reconnects`. 17 handles, 8 of them ending at `(6,5,UP)` after 5 rises and 9 at one connect, give `handles` 17, `connects` 57 and `reconnects` 40. A further handle with source `configured` at `(1,1,INIT)` changes none of the three. A falling counter on one handle gives null for both sums. `window_ended` followed by a report gives `final_report` true; no report after it, no such row, or two such rows give false.
- V4, DNS: rows `absolute` A NOERROR 58, `absolute` AAAA NOERROR 58, `search` A NXDOMAIN 232, `search` AAAA NXDOMAIN 232, `other` A NOERROR 9 give `resolutions` 58, `event_hubs` 580, `search_a` 232 and `other` 9. The judge refuses the block with `resolutions` 57, `event_hubs` 579, a missing `dns`, an extra key in `connections`, and `final_report` null. It refuses `k04` in a K03 block. The projection writes `k04` last.
- V5: the K04 rule's tests mirror the K03P rule's: a receipt of 4500.0 s passes and 4500.001 s fails; one changed byte in a pinned file fails; a record naming `K03P_S` fails at a head that descends from `K04_S`.

`k04-run-rehearsal`:
- H1: `CGROUP_SCENARIOS` is `('K02', 'K03', 'K04')`; a K04 member rendered with limits `1500m` and `4Gi` gets `cpu.max` `150000 100000` and `memory.max` `4294967296`, and its storage check host gets no cgroup directory. Scripted hosts with 5 reconnects in both configurations are `counted`; 4 reconnects, a missing final report, or a ConfigMap left behind are `not_counted`.
- H2: `test_h1_no_smoke_path_remains` as 3D.1 sets; the chart refuses `consumer_reconnect`; `WORKFLOWS` does not hold `k04-dns-smoke.yml`; `git grep -n 'consumer_reconnect\|k04_dns_smoke\|TrialSettings'` over `src`, `infra`, `charts` and `.github` finds nothing.

## 7. Deployment assumptions

Live facts, each from the artifact and run of section 1c (2026-12-25, under load) unless stated:
- The workflow identity may make the `kube-system` changes, in both jobs: eight permissions `yes`, and the cleanup step of jobs 160252209750 and 160278863864, both `success` ([report 8075732942](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1023#issuecomment-8075732942)).
- CoreDNS `v1.14.3-32` logs in the format the parser reads, with the pod's own address: `unparsed` was 0 for all 8 members.
- Each pod has `ndots` 5 and 4 search domains.
- The verifier's DNS evidence stays small: the largest member held 8 rows.

Assumptions no test covers and no read shows, for Hari to accept by name (Q6):
- D1. The query logs are not ingested into Log Analytics, so they cost nothing there. The add-on is on (`infra/cluster/aks.tf` lines 12 to 18). Microsoft's agent template states that without its ConfigMap the default excludes `kube-system` from stdout collection (smoke plan L7). The run stops if that ConfigMap exists. Ingestion itself was not measured. If the logs were ingested, the volume would be about `log_bytes` per phase; the price was not read.
- D2. No CoreDNS log is rotated and no CoreDNS pod is replaced within a repeat, and the restarts do not break name resolution. A rotation or a changed pod leaves the repeat uncounted. A repeat 1 that is not counted skips the other four.
- D3. If the cleanup fails or is lost in both jobs, logging stays on until someone turns it off by hand. Criterion 7 would then not hold for that run.
- D4. The pauses give at least 5 reconnects in each of the ten subjects, every member gets its final report, and every client resolves its bootstrap handle exactly once. Evidence, taken under load, on first connections and on reconnects after an idle close: two trials with this cause, one per setting, and the bootstrap count in all 8 members once section 1d is applied. If it fails in one repeat, H2 is inconclusive and the run gives no verdict.
- D5. No DNS query is sent twice. The rules need exact counts in 20 member records for H1 and in 10 for H2. The resolver repeats a query after 5 s without an answer (S4); that CoreDNS would log both copies is inference. One such repeat leaves the run with no verdict and a rerun to decide. Evidence, taken under load: none of the smoke's 8 member records shows one.

## 8. Acceptance commands

- A1 (each pull request): `./scripts/verify-dotnet.sh --tier fast` (1, 3, 4); `python3 -m unittest discover -s infra/scripts/phase/tests -p 'test_*.py'` and `python3 -m unittest discover -s infra/scripts/tests -p 'test_*.py'` (all); `bash charts/parchwell/tests/check.sh` (2, 4); `bash infra/scripts/lifecycle/check-offline.sh` (2, 4); `npm run check:docs` (all). Evidence: exit 0 and the test counts. On 1, `grep -F` of each new ADR sentence finds one line.
- A2 (1): `sha256sum scenarios/K04/expected.yaml` equals the hash of the block of 3A.6, taken by script from this file at the approved commit.
- A3 (1, 3): `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --base $(git merge-base origin/main HEAD) --head HEAD --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`. Evidence: `qualified`.
- A4 (3): `python3 -B scripts/run-mutation-tests.py --start-dir tests/Parchwell.Verifier.Tests/Mutation --pattern 'test_c5_*.py'` on a clean full-history checkout. Evidence: exit 0.
- A5 (4): `PARCHWELL_SCENARIO=K04 python3 infra/scripts/phase/phase.py rehearse` on a host with Docker. Evidence: both configurations `counted`. Without Docker the hosted rehearsal is the evidence, and the notes say so.
- A6 (after merge): the runs of Q7, with their links in control actions.

## 9. Plan-check answers

- (a) Effort that scales with an unknown number: the sizing shards (20, at most 2 dispatches, each receipt at most 4500 s); lost mutation shards (at most 4 re-runs); rehearsals (2); the DNS log size (64 MiB per pod, inside the read caps); fixture changes (bounded by section 2's files). Exhaustion actions are in Q7.
- (b) Stricter or broader than the authority. Stricter: a reconnect needs a later `UP` report (criterion 4); both members' limits are checked. Different: the workflow counts the queries where ADR-022 says the verifier does (Q2). Added: `connections.max.idle.ms` in both configurations, adopted for the smoke by decision 8064895418 point 2 and put again in Q1; the final report wait, for decision 8086197862 point 3; retiring the smoke (Q9), where the smoke plan's section 11 names only its options, chart value and rehearsal method.
- (c) Tests that depend on something neither on `main` nor in the pull requests: none. The parser, the counts and the reconnect rule ran against the cluster in the smoke. What five repeats will show is D4.
- (d) Routes, read at `c4c8e37a`:
  1. `.NET verification` (`.github/workflows/dotnet-verification.yml`): the .NET and Python suites, whose pinned lists section 2 updates; the build-file gate and the verifier test gate reject pull request 3 until Hari's approving review, as for K03 (K03 plan section 10 (d)); the mutation qualification, by 3A.7 and 3C.6.
  2. `infra/scripts/lifecycle/check-offline.sh` line 87 refuses the new option until 2.2 item 1 changes it, and lines 58, 166 and 169 name the smoke workflow until 2.4 removes it.
  3. The rehearsal gate, `phase.py` `REHEARSAL_GATED` (line 1908) and `require_rehearsal`: accepts a passing `Rehearsal K04` of the commit. `scenario.yml` line 112 runs it.
  4. `scenario-rehearsal.yml` line 22 offers K04.
  5. `rehearsal.py`: today routes K04 to the smoke; changed by 3B.7 and 3D.1.
  6. The scenario run: `SCENARIOS`, the workflow expressions, the chart's verify rule, the verifier's admission and the archive, each changed by 3B and 3C.
  7. `verifier-c5-sizing.yml` lines 64 and 124: 90-minute jobs, 4500 s, fast suite; it ran the 19 rows of the K03-producer campaign.
  8. `c5_runtime.py`: rejects pull request 3 until the K04 rule applies (3C.6).
  9. Mutation acceptance on `main` (docs/agents/factory-scenarios.md "Evidence pack"): the fast run before the dispatch, and the full-suite check before publication.
  10. `dispatch-state.py` line 19: lists `scenario.yml` already; 2.4 removes the smoke workflow.
  11. The `parchwell-scenarios` environment: `main` only (docs/adr/ADR-023.md).
- (e) Inputs of each check. (1), (2) Reader and worker constants, with the item from the requested inventory ID. (3) The pod UIDs recorded when logging was enabled, the pods' own addresses from Kubernetes, and an earlier read of the same log; a rotated log loses its first lines and fails (W3). (4) The scenario and mode that `Phase.values` writes from `phase.json` and its caller, not from the evidence (W4). (5) Constants; the scenario comes from the options, not from the evidence. (6) Key sets are constants; the scenario of the registration is checked against the run. (7) Verifier constants for the limits; the registration's pod UID, written by the member, against the UID the workflow read from Kubernetes. (8) Constants, and the sums of the block's own rows; that part checks only that the block agrees with itself, and V4's cases show that a wrong total is refused. The rows come from the workflow. (9) Constants of the rehearsal. (10) `K04_S`, the receipts' digests and the pinned hashes, which the layout script takes from artifacts checked against GitHub's digests.
- (f) none. No file listed under `reads` in docs/engineering/startup-budgets.md loses rule text.

## 10. Sources

Read on 2026-12-26 with `curl` at the pinned tag:
- S1: librdkafka v2.16.0 [rdkafka_broker.c](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_broker.c), [rdkafka_metadata.c](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_metadata.c) and [rdkafka.c](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka.c), at the lines given; also `rdkafka_broker.c` lines 714 to 718 (when `disconnects` rises) and 4774 to 4806 (the idle close, with up to 2000 ms of jitter).
- S2: librdkafka v2.16.0 [CONFIGURATION.md](https://github.com/confluentinc/librdkafka/blob/v2.16.0/CONFIGURATION.md) lines 32, 35 and 39.
- S3: librdkafka v2.16.0 [STATISTICS.md](https://github.com/confluentinc/librdkafka/blob/v2.16.0/STATISTICS.md) lines 85 to 111: `connects` is the "Number of connection attempts, including successful and failed, and name resolution failures."
- S4: Linux man-pages, [resolv.conf(5)](https://github.com/mkerrisk/man-pages/blob/master/man5/resolv.conf.5) lines 169 to 191, branch `master`: `timeout` is "currently 5" seconds "before retrying the query via a different name server", and `attempts` is "currently 2". A pod with one name server asks the same one again (inference).
- Cited through ADR-022 and the smoke plan, not read again: docs/blueprint.md sources S6, S7 and S63 to S65, and the smoke plan's L3, L4 and L7.
- Run and job records and the smoke artifact, through `gh api`; `items/1023/k04-run-estimates.py` on this branch.

## 11. Open questions for Hari

1. **The expected outcome** (3A.6). Recommended: approve as written. The strongest objection is that it will probably confirm what the smoke shows. The alternative is to add a reconnect within 1000 ms, the only case where the settings can differ. That needs connections that fail at once, which no approved mechanism causes, so it would need an ADR change and a new smoke.
2. **Who counts the DNS queries.** ADR-022 says the verifier does.
   - (A) Recommended: the workflow counts them and gives the verifier counts only. The raw logs hold every pod's queries and never leave the runner. The cost is that this counting code is outside the mutation-tested verifier. It has unit tests, and its smoke counts matched librdkafka's own counters.
   - (B) Upload each member's log lines to private blob storage for the verifier. This keeps the ADR's wording, but stores DNS names and addresses and archives them.
3. **The other ADR-022 changes** (3A.5, items 1 and 3 to 6): the reconnect rule, the limits rule, and the cleanup and restart wording. Recommended: approve.
4. **What is published from the DNS logs.** Recommended: the same as for the smoke: counts, query types, response codes and the classes `absolute`, `search` and `other`, with no DNS name or address and no raw log kept. The pods' own JSON stays public as for every scenario, and it holds pod addresses.
5. **The K04 budget.** Recommended: a reserve of 5400 s and a phase budget of 7800 s, because one repeat's worst case is 5372 s. Policy values, not measurements.
6. **Risks D1 to D5** (section 7). Recommended: accept each by name, for this run only. D5 is the one most likely to cost a rerun of about 2.6 h; its likelihood is not measured. The alternative is a rule that tolerates a few extra queries, which could also hide a real difference.
7. **The runs** (AGENTS.md hard safety rule 8). Recommended: approve. Each is on `main`, dispatched by the control session of #911 and recorded in a `## Control action`:
   1. `verifier-c5-sizing.yml` with `source_sha` `K04_S`, no Azure. Cap 2; the second only after a commit fixed the first's failure.
   2. After pull request 3 merges: `verifier-c5-mutation.yml`, `suite: fast`, no Azure. Cap 1, with at most 4 re-runs of failed jobs, for lost shards only.
   3. After pull request 4 merges and run 2 passed: `scenario-rehearsal.yml`, `scenario` `K04`, no Azure. Cap 2.
   4. `scenario.yml`, `scenario` `K04`, every other input at its default, on the commit of a passing rehearsal, in the `parchwell-scenarios` environment. Cap 1. About 2.6 h of environment time (estimate, 2026-12-26, from the job times of K02's run 50249211496 plus the DNS steps; printed by the script).
   5. Before publication: `verifier-c5-mutation.yml`, `suite: full`, no Azure. Cap 1.
   Exhaustion action for every cap: `push -wip and hand off to the next session`, with the run links and the decision Hari must take; no code is in progress after pull request 4, so there it is the handoff alone. Failed runs and reruns are not covered.
8. **The mutation route** (3C.6). Recommended: approve the K03-producer route with 20 shards.
9. **Retiring the smoke** (3D.3). Recommended: delete its workflow, module and tests in pull request 4. Its trial options cannot stay beside the declared configurations without two ways to set the same thing. The alternative is to keep all of it unused.

## 12. Deferred work

| Item | On the verdict path? | Responsible step | Why deferred | Completion evidence | Gate it blocks |
|---|---|---|---|---|---|
| K04 verdict pull request | Yes | A `plan-pr` session the control session of #911 starts after run 4 | It needs the run's evidence | Hari's merge | Publication |
| Full-suite mutation check (run 5) | Yes | Control session of #911, before the verdict pull request; cap 1, then hand off | It needs the `main` commit the verdict cites | `c5_equivalence.py prove` reports `equivalent` | Publication |
| A reconnect within 1000 ms | No | Hari, if he wants it (Q1) | No approved mechanism causes one | Not applicable | None |

## 13. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it would need to change a contract of section 3, a requirement, a literal test value or the scope. It also stops when A3 reports a target re-measurement on pull request 1; when `worst_case_seconds("K04")` is not 5372; when a sizing receipt is above 4500 s or a new cut is needed; when the rehearsal shows fewer than 5 subject reconnects or no final report; and when a fixture change is needed that section 5's rule does not cover.

## 14. Size estimate

Estimates, 2026-12-26, by comparison with the K03 and smoke pull requests; not measured:
- `k04-run-member`: about 18 files, 700 to 900 changed lines.
- `k04-run-workflow`: about 22 files, 900 to 1100 changed lines.
- `k04-run-verifier`: about 32 files, 2000 to 2500 changed lines, without the generated qualification records.
- `k04-run-rehearsal`: about 25 files, mostly deletions, 300 added and 1500 removed.

## Reading list

```reading-list
base c4c8e37a97a394bef7fabfb5f54aa3bae2e90d1c
change scenarios/K04/scenario.yaml
change scenarios/K04/expected.yaml
change src/Parchwell.Kafka/Configuration/KafkaScenarioOverrideSetting.cs
change src/Parchwell.Scenarios/Loading/ConsumerProcessingDefinitionReader.cs
change src/Parchwell.Scenarios/Contracts/ScenarioContracts.cs
change src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingPlan.cs
change src/Parchwell.Enrichment/ConsumerProcessing/ScenarioConsumerProcessingPlanSource.cs
change src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingWorker.cs
change src/Parchwell.Enrichment/ConsumerProcessing/ConsumerRecordCodec.cs
change docs/adr/ADR-022.md
change docs/adr/review-map.md
change docs/operations/scenario-contract.md
change docs/operations/k04-dns-smoke.md
change tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json
change .github/workflows/scenario.yml
change infra/scripts/lifecycle/check-offline.sh
change infra/scripts/phase/coredns_logging.py
change infra/scripts/phase/k04_dns_smoke.py
change infra/scripts/phase/consumer_repeat.py
change infra/scripts/phase/phase.py
change infra/scripts/phase/rehearsal.py
change charts/parchwell/templates/jobs.yaml
change charts/parchwell/values.schema.json
change charts/parchwell/tests/test_consumer_chart.py
change infra/scripts/phase/archive.py
change infra/scripts/phase/archive_pack.py
change docs/operations/consumer-workflow.md
change docs/operations/chart-contract.md
change docs/operations/archive-smoke.md
change docs/operations/rehearsal.md
change src/Parchwell.Verifier/Common/Consumer/ConsumerVerificationPlan.cs
change src/Parchwell.Verifier/Common/Consumer/ScenarioConsumerVerificationPlanSource.cs
change src/Parchwell.Verifier/Common/Consumer/ConsumerArtifactCodec.cs
change src/Parchwell.Verifier/Common/Consumer/ConsumerArtifactReader.cs
change src/Parchwell.Verifier/Common/Consumer/ConsumerArtifacts.cs
change src/Parchwell.Verifier/VerifierHostOptions.cs
change src/Parchwell.Verifier/VerifierHostOptionsValidator.cs
change src/Parchwell.Verifier/Common/Phase/PhaseWireCodec.cs
change src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/ConsumerJudgement.cs
change src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/K04Judgement.cs
change src/Parchwell.Verifier/Judge/ConsumerPhaseEvidence.cs
change src/Parchwell.Verifier/Parchwell.Verifier.csproj
change docs/operations/verifier-contract.md
change tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py
change tests/Parchwell.Verifier.Tests/Mutation/test_c5_workflow.py
change tests/Parchwell.Verifier.Tests/Mutation/test_c5_cohort_source_pins.py
change tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py
change tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py
change tests/Parchwell.Verifier.Tests/Mutation/stryker-c5-config.json
change tests/Parchwell.Verifier.Tests/Mutation/c5-sizing-rows.json
change tests/Parchwell.Verifier.Tests/Mutation/layout/1023_k04_pertest_qualification.py
change .github/workflows/verifier-c5-mutation.yml
change infra/scripts/phase/tests/test_workflow.py
change scripts/run-mutation-tests.py
change docs/operations/verifier-mutation.md
change docs/operations/verifier-c5-sizing.md
change infra/scripts/phase/tests/test_rehearsal.py
change .github/workflows/k04-dns-smoke.yml
change infra/scripts/phase/tests/test_k04_dns_smoke.py
change infra/scripts/tests/test_k04_dns_smoke_workflow.py
change infra/scripts/phase/tests/test_coredns_logging.py
change infra/scripts/phase/tests/test_phase.py
change infra/scripts/phase/tests/test_storage_readiness_workflow.py
change infra/scripts/lifecycle/dispatch-state.py
change infra/scripts/tests/test_dispatch_state.py
change charts/parchwell/templates/_consumer.tpl
change src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingOptions.cs
change tests/Parchwell.Enrichment.Tests/ConsumerProcessing/K04ConnectionAndPauseTests.cs
change tests/Parchwell.ArchitectureTests/DeploymentContracts/ChartContractTests.cs
change infra/scripts/phase/tests/test_consumer_repeat.py
change infra/scripts/phase/tests/test_archive_consumer.py
change infra/scripts/phase/tests/test_archive_config.py
change infra/scripts/phase/tests/test_archive_pack.py
change tests/Parchwell.Kafka.Tests/Configuration/ScenarioOverrideMetadataTests.cs
change tests/Parchwell.Scenarios.Tests/K04ConsumerProcessingDefinitionTests.cs
change tests/Parchwell.Scenarios.Tests/ScenarioResolutionAndGenerationTests.cs
change tests/Parchwell.Verifier.Tests/Consumer/K04ArtifactCodecTests.cs
change tests/Parchwell.Verifier.Tests/Consumer/K04JudgementTests.cs
change tests/Parchwell.Verifier.Tests/Consumer/HostOptionsTests.cs
change tests/Parchwell.Verifier.Tests/Judge/ConsumerPhaseJudgeTests.cs
section docs/adr/ADR-022.md lines 148-181
section docs/adr/ADR-020.md line 20
section docs/adr/ADR-019.md lines 22-28
section docs/adr/ADR-023.md lines 1-16
section docs/blueprint.md lines 738-754
section docs/research/kubernetes-kafka-clients.md line 64
section src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs lines 71-74
section src/Parchwell.Kafka/Configuration/KafkaScenarioOverrideSetting.cs lines 128-185
section src/Parchwell.Scenarios/Loading/ConsumerProcessingDefinitionReader.cs lines 206-227
section src/Parchwell.Scenarios/Loading/ConsumerProcessingDefinitionReader.cs lines 333-348
section src/Parchwell.Scenarios/Resolution/ScenarioResolver.cs lines 195-220
section src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingWorker.cs lines 85-175
section src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingPlan.cs lines 41-90
section src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/K03Judgement.cs lines 1-60
section infra/scripts/phase/k02_cpu_smoke.py lines 100-142
section infra/scripts/phase/consumer_repeat.py lines 105-300
section infra/scripts/phase/consumer_repeat.py lines 374-400
section infra/scripts/phase/consumer_repeat.py lines 517-625
section infra/scripts/phase/phase.py lines 690-840
section infra/scripts/phase/phase.py lines 1900-1960
section infra/scripts/phase/rehearsal.py lines 228-292
section infra/scripts/phase/rehearsal.py lines 419-450
section infra/scripts/phase/rehearsal.py lines 1005-1065
section infra/scripts/phase/rehearsal.py lines 1220-1293
section infra/scripts/phase/archive.py lines 305-330
section infra/scripts/phase/archive.py lines 2455-2475
section .github/workflows/scenario.yml lines 215-300
section .github/workflows/scenario.yml lines 610-630
section .github/workflows/scenario.yml lines 755-815
section .github/workflows/scenario-rehearsal.yml lines 1-30
section .github/workflows/dotnet-verification.yml lines 404-420
section .github/workflows/verifier-c5-sizing.yml lines 60-130
section infra/cluster/aks.tf lines 10-20
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py lines 473-600
section docs/operations/verifier-mutation.md lines 438-457
section docs/operations/consumer-workflow.md lines 45-72
section docs/agents/factory-scenarios.md heading Evidence pack
section docs/agents/factory-scenarios.md heading Cohort source pins
section docs/agents/factory-control.md heading Plan approval
section docs/agents/factory.md heading Item lifecycle
section docs/engineering/startup-budgets.md lines 1-20
section charts/parchwell/tests/check.sh lines 1-16
section infra/scripts/phase/phase.sh lines 1-5
section AGENTS.md heading Hard safety rules
section CLAUDE.md heading Model bindings
section scripts/issue-context.py lines 1-20
section infra/scripts/lifecycle/lifecycle.sh lines 1-20
```
