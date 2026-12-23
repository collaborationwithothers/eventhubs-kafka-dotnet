Revision: 2

Changes since revision 1 (`7a347ff524f8c04b0f66cd11acd9713687f14d76`), for [plan check 8009960469](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/982#issuecomment-8009960469):
- Finding 1: each phase waits 600 s for its new role grant before repeat 1 (1a, 3D.2, U7). What remains is named risk R3, and the time estimate includes the waits.
- Finding 2: `full-C3` removes a policy that a lost C0 runner left (3D.3, 3F, W2). R2 now covers only the loss of the C1 job's runner.
- Finding 3: `expected.yaml` cites the librdkafka source for `Local_QueueFull` (3A.3), and Q5 cites the Confluent.Kafka source (P6, P7).
- The P2 on the judge's telemetry settings and the reading-list gaps are applied (3C.1, 3D.4).
- Findings 4 and 5 wait for Hari (section 10).

Findings 1 and 2 change the design, so this revision gets a fresh check.

# Plan: K03-producer scenario, verifier judge and run (k03-producer-run)

This plan turns the producer smoke into the K03-producer scenario: five repeats at a 4096 MiB producer memory limit and five at 512 MiB, each with delivery to Event Hubs stalled. It adds the scenario file, the expected outcome, a verifier judge for ADR-024's endings, the run and rehearsal code, and the admission to `scenario.yml`. It publishes no result: the verdict pull request comes later, under its own plan.

Base commit: `main` at `f66bb9bc98d3b1e7d2a99db47b2bb874db758db2` (the merge of pull request 1003). Every repository citation is read at that commit unless another ref is named. Plan branch `claude/982-plan`. "Smoke plan" means `items/982/plan-k03-producer-smoke.md` revision 2 at `55319fc3c21fbe20c85cbbd1f024e4a601a99f34`. "K03-run plan" means `items/946/plan-k03-run.md` revision 3 at `e31f98ba2479d5fb13921a86472429ca0f617771` on branch `claude/946-plan`.

## 1. Goal and authority

Goal. After the five pull requests merge and mutation acceptance passes, a `Rehearsal K03-producer` run passes on a `main` commit, and one dispatch of `.github/workflows/scenario.yml` with scenario `K03-producer` on that commit gives two phase candidates. Each holds five judged repeats, each with one of ADR-024's endings or the reasons it is not counted, and the memory evidence.

The issue's `Outcome` (#982):

> A published result says whether, with delivery to Event Hubs stalled, a producer at a lower pod memory limit is killed for memory before `Produce` reports `Local_QueueFull`, compared with the same producer at the baseline memory limit. The result rests on evidence that survives the kill, and it fixes the lower limit that K03-heap and K03-gcmode reuse.

The issue's `Acceptance criteria`. The issue lists them as bullets; the numbers are this plan's.

> 1. A smoke on our cluster has recorded each open live fact under "Why" that needs the cluster, before the scenario's memory limits, rate, payload, stall mode and expected outcome are approved.
> 2. The lower memory limit was chosen from a smoke that used the same rate, payload and stall mode as the scenario run.
> 3. The scenario run has two configurations that differ only in the producer's memory limit, with five repeats each.
> 4. Every counted repeat has exactly one of ADR-024's four endings, and the published result gives each repeat's ending and memory evidence.
> 5. The published result states the parts of K03's producer question that were not tested.
> 6. Each Azure dispatch, smokes included, followed a passing rehearsal of the same `main` commit, and the plan states what that rehearsal cannot show.
> 7. No message of these dispatches reaches `document-events`.
> 8. No network policy created by a run remains after that run ends, whether it passed or failed.
> 9. The verifier change passed mutation acceptance, and a full-suite campaign reported `equivalent`, before publication.
> 10. The published consumer half of K03 is not changed.

| Criterion | Where it is met |
|---|---|
| 1 | Met: smoke run 51425270495 (section 1.1) |
| 2 | 3A: 512 MiB from trial 4, at the scenario's rate, payload and stall mode |
| 3 | 3A, 3D.2 |
| 4 | 3C.3, 3C.4; the published part is the verdict pull request's |
| 5 | 3A.3 `text_must_state`; the published part is the verdict pull request's |
| 6 | 3E, section 9 runs 3 and 4 |
| 7 | The worker refuses any topic but `k03-producer` (`ProducerSubjectOptions.cs` `FixedValues`); no load generator Job runs (3D.2) |
| 8 | 3D.3, 3F; the loss of the C1 job's runner is named risk R2 |
| 9 | 3C.6, section 9 runs 1, 2 and 5 |
| 10 | No file of the consumer half changes (section 2, last paragraph) |

### 1.1 The smoke result this plan rests on

Run [51425270495](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/51425270495), head `f66bb9bc`, 2026-12-23. Artifact 17705791859 was read through `gh api .../actions/artifacts/17705791859/zip`; its zip SHA-256 `514f10e71f00a5c1191f6d80e92353ea891f72041d5c9a8809281a7bb6a529ad` equals the digest GitHub lists, and `k03-producer-smoke.json` has SHA-256 `f229063566a389a9062ba2b6e329e9e6124d3801d49a5a071d493fdcede8cba9`. `items/982/k03-producer-estimates.py` on this branch prints the derived figures. The load is synthetic, one trial for each combination; it is a diagnostic, not a result.

| Trial | Stall mode, limit | Ending | Accepted messages | Highest sampled `memory_peak` |
|---|---|---|---|---|
| 1 | `from_start`, 4096 MiB | `queuefull_before_oom` | 16384 | 1094.4 MiB |
| 2 | `from_start`, 512 MiB | `oom_before_queuefull` | 7568 | 505.8 MiB |
| 3 | `after_warmup`, 4096 MiB | `queuefull_before_oom` | 16384 | 1114.3 MiB |
| 4 | `after_warmup`, 512 MiB | `oom_before_queuefull` | 7324 (457.75 MiB of payload, 44.7% of the size cap) | 508.0 MiB |

Also read from that file: no window message was delivered in any trial; the policy was applied 67 s after the producer was last seen not running, in trials 3 and 4; every policy was confirmed applied and confirmed deleted; the publisher completed in all four trials with `oom_kill` 0 before and after; every journal was valid, at most 7896677 bytes. `gc_heap_size_bytes` and `gc_committed_bytes` were 0 in the `last` and `maximum` of every trial.

### 1.2 Authority, in creation order

Read on 2026-12-23 with `python3 scripts/issue-context.py catchup --issue 982 --role planning` (exit 0, `complete: true`).

- The issue body of #982, split entry 6 of #911. The `ready-for-agent` label on #911 is the item approval ([#911 decision 7680682399](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680682399)).
- [#982 decision 7960802112](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/982#issuecomment-7960802112) adopts nine #911 decisions. This plan rests on:
  - [7680251244](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680251244) point 5: the lower limit comes from a smoke.
  - [7680406943](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680406943): one dispatch of two configurations; the untested parts are published as not tested.
  - [7680537128](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680537128) point 1: K03-heap and K03-gcmode reuse this item's C1 limit. Point 2: the dedicated topic. Point 5: `after_warmup`, with `from_start` only if open connections survive the policy. The smoke showed that they do not.
  - [7680779863](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680779863) point 4: the rehearsal covers the two-container pod.
  - [7688749440](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7688749440) point 4: exit code 70 decides the managed ending. Point 5: this item's plan sets the late-delivery time from its smoke.
- [#982 approval 7963104511](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/982#issuecomment-7963104511) of the smoke plan: a separate scenario plan follows, and the harness name is `K03-producer`. Its runs are used. Its acceptance of risks D1 to D8 is for the smoke only.
- [#982 decisions 7968074817](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/982#issuecomment-7968074817), 7985682098 and 7985692371 concern the smoke plan's pull requests only.
- docs/adr/ADR-024.md, the design: "Endings", "Configuration fidelity", "Invalid repeat". docs/adr/ADR-019.md: the verifier alone judges; the two item-independent checks. docs/adr/ADR-014.md: one definition file and one expected-outcome file. docs/adr/ADR-020.md lines 19 to 27: the workflow runs Jobs and the policy; the phase judge writes `candidate.json`.
- docs/blueprint.md section 12, the K03 row (line 735) and K03 note (line 750).

Evidence, not authority: control action 8009466976, whose inputs 1 to 5 this plan uses, and completion comment 7970642366.

Approval route. The plan is reserved to Hari (docs/agents/factory-control.md "Plan approval", items 2, 4 and 9). It names a run that uses the `parchwell-scenarios` environment, so his approval needs his thumbs-up (docs/agents/factory.md "Item lifecycle" step 3).

## 1a. Plan template

```
Item: K03 native memory and pod limits, producer half (K03-producer)
Hypothesis: H1, with delivery stalled, the producer is OOM-killed at 512 MiB before any Local_QueueFull, and reaches Local_QueueFull at 4096 MiB. Recorded only: memory, GC, client errors, broker counts.
Decision rules: 3A.3, written into scenarios/K03-producer/expected.yaml.
Configurations: C0 producer memory limit 4096 MiB; C1 512 MiB. Nothing else differs.
Fault injected: an egress NetworkPolicy that blocks the Event Hubs private endpoint address for the repeat's pod only.
Measures: the phase candidate of 3C.5.
Repeats: 5 per configuration.
Repeat timeline: below.
Harness changes needed: the scenario declaration (3A); journal keys (3B); the judge (3C); the run, chart, archive and rehearsal (3D, 3E); workflow admission (3F).
Enforced checks: (1) the loader's producer_subject rules (3A.4); (2) the judge options check (3C.1); (3) the judge's repeat checks V1 to V11 (3C.3); (4) the chart schema rule (3D.4); (5) the workflow's evidence value (3D.2).
Expected outcome file: scenarios/K03-producer/expected.yaml (approved with this plan)
```

Repeat timeline. Values are configured bounds, not measurements, from `infra/scripts/phase/k03_producer_smoke.py` lines 46 to 63 unless stated; both configurations have the same one.
- Before repeat 1, each phase waits 600 s for its new role grant (3D.2). The wait is outside the phase budget.
- The producer sends a warm-up at start and must have it delivered by 45 s. The policy is applied 60 s after the producer is first seen running. The window opens 150 s after the warm-up's delivery and lasts 120 s. So the window never opens before 150 s, and a policy applied by 120 s is in place at least 30 s earlier.
- C0: `Local_QueueFull` is expected 81.92 s into the window (16384 messages at 200 per second), with 38.08 s left. C1: a kill is expected about 37 s into the window (estimate, 2026-12-23, from trial 4's 7324 accepted messages at 200 per second).
- No message reaches `message.timeout.ms` 300000 within the 120 s window.
- The producer's lifetime limit is 600 s, the publisher's 840 s, the Job's deadline 900 s.
- Worst case of one repeat: 2370 s (smoke plan 3C.3). Five take 11850 s, inside the 12000 s phase budget; a repeat starts only while 2370 s remain.
- Measured in the smoke, one policy delete to the next: 293.03 s for trial 3 and 207.331 s for trial 4.

## 2. Scope

Five pull requests, in this order. Each merges green on its own and is built after the one before it has merged. Test file names are the implementer's where "new" is written without a name.

### 2.1 `k03p-scenario`

1. `scenarios/K03-producer/scenario.yaml`, `scenarios/K03-producer/expected.yaml` and `scenarios/profiles/k03-producer.yaml` (new; 3A.1 to 3A.3 byte for byte).
2. `src/Parchwell.Scenarios/`: new `Loading/ProducerSubjectDefinitionReader.cs`; `Loading/ScenarioLoader.cs`, `Loading/DefinitionReader.cs` and `Contracts/ScenarioContracts.cs` (3A.4).
3. `tests/Parchwell.Scenarios.Tests/ProducerSubjectDefinitionTests.cs` (new).
4. `docs/operations/scenario-contract.md` (3A.4).
5. `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`, only by what `renew` writes (A3).

Size estimate (2026-12-23, by comparison with pull request 957): 10 files, about 650 lines outside the qualification file.

### 2.2 `k03p-journal`

1. `src/Parchwell.LoadGen/ProducerSubject/ProducerSubjectRun.cs` (3B).
2. Tests under `tests/Parchwell.LoadGen.Tests/ProducerSubject/`.
3. `docs/operations/k03-producer-subject.md` (3B).

Size estimate (2026-12-23, from the changed members): 4 files, about 120 lines.

### 2.3 `k03p-verifier`

1. `src/Parchwell.Verifier/VerifyRun/ProducerSubject/` (new folder; `ProducerSubjectJudgement.cs` holds every predicate of 3C.3 to 3C.5, the other files are the implementer's), `src/Parchwell.Verifier/Program.cs` (two arguments) and `src/Parchwell.Verifier/Parchwell.Verifier.csproj` (two `Content` lines in the form of the K03 lines, for the scenario and the profile).
2. Tests: `tests/Parchwell.Verifier.Tests/ProducerSubject/` (new); `tests/Parchwell.ArchitectureTests/CompiledArchitectureTests.cs` (one test in the form of the idle-observation one at line 109).
3. `docs/operations/verifier-contract.md` (one new section, "Producer-subject judgement").
4. Mutation files, only as 3C.6 sets: `c5_workflow.py`, `c5_runtime.py`, `stryker-c5-config.json`, `c5-sizing-rows.json` (added, then removed), `c5-runtime-qualification.json`, `test_c5_workflow.py`, `test_c5_runtime.py` and `layout/982_k03p_pertest_qualification.py` (new), all under `tests/Parchwell.Verifier.Tests/Mutation/`; `.github/workflows/verifier-c5-mutation.yml` (one matrix row); `infra/scripts/phase/tests/test_workflow.py` (that workflow's hash in `BASE_WORKFLOWS` and one clause in the comment above it); `docs/operations/verifier-mutation.md` and `docs/operations/verifier-c5-sizing.md`.

Size estimate (2026-12-23, by comparison with the idle-observation judge and pull request 965): about 24 files, about 2600 lines.

### 2.4 `k03p-run`

1. `infra/scripts/phase/k03_producer_run.py` (new; 3D.1, 3D.2) and `infra/scripts/phase/k03_producer_smoke.py`: its trial steps read the stall mode and the limit from the trial object instead of the module constants, and `RUN_PATTERN` becomes `k03(?:p|-producer)-[0-9]+-[0-9]+`. The smoke's behaviour and evidence do not change.
2. `infra/scripts/phase/phase.py`: `SCENARIOS`, `Phase.values`, `Phase.run_repeats`, `Phase.delete_workload` and one loader method (3D). Nothing else.
3. `infra/scripts/phase/archive.py` (3D.5).
4. `charts/parchwell/templates/_producer-subject.tpl`, `templates/jobs.yaml`, `values.yaml`, `values.schema.json` (3D.4).
5. `infra/scripts/phase/rehearsal.py` (3E) and `tests/Parchwell.Verifier.Tests/Component/Rehearsal/VerifierRehearsalRole.cs` (3E).
6. Tests: `infra/scripts/phase/tests/` `test_k03_producer_run.py` (new), `test_k03_producer_smoke.py`, `test_phase.py`, `test_workflow.py`, `test_rehearsal.py`, `test_archive_config.py`, `test_archive_pack.py`, `test_archive_consumer.py`; `charts/parchwell/tests/test_producer_subject_chart.py`, `test_loadgen_host.py`; the rehearsal tests beside `VerifierRehearsalRole.cs`.
7. `docs/operations/k03-producer-run.md` (new), `chart-contract.md`, `rehearsal.md`, `k03-producer-smoke.md` and `archive-smoke.md`, all under `docs/operations/`.

Size estimate (2026-12-23, by comparison with pull request 998): about 24 files, about 2000 lines.

### 2.5 `k03p-dispatch`

1. `.github/workflows/scenario.yml` (3F).
2. `infra/scripts/lifecycle/check-offline.sh` line 82 (the options list).
3. `infra/scripts/phase/tests/test_workflow.py` (each list, expression and the `scenario.yml` hash that 3F changes, and one clause in the comment above `BASE_WORKFLOWS`).
4. `docs/operations/k03-producer-run.md` ("Dispatch") and `docs/operations/rehearsal.md` ("The gate").

Size estimate (2026-12-23, by comparison with the K03 lines of `scenario.yml`): 5 files, about 120 lines.

Paths that must not change in any of the five: `scenarios/K03/`, `scenarios/profiles/k03-consumer.yaml`, `results/`, every other scenario file, `src/Parchwell.Kafka/`, `src/Parchwell.Enrichment/`, `src/Parchwell.LoadGen/` outside `ProducerSubject/`, every verifier source file not named above, `infra/persistent/`, `infra/ephemeral/`, `infra/cluster/`, `infra/scripts/lifecycle/lifecycle.sh`, `infra/scripts/phase/consumer_repeat.py`, `.github/workflows/k03-producer-smoke.yml`, every workflow not named above, `docs/adr/`, `docs/blueprint.md`, `docs/research/`, `AGENTS.md`, `CLAUDE.md`.

## 3. External contracts

### 3A. The scenario (`k03p-scenario`)

`K03-producer` is the harness name of the producer half of inventory item K03 (`docs/operations/chart-contract.md` line 184). It is not a new inventory item.

#### 3A.1 `scenarios/K03-producer/scenario.yaml`

```yaml
schema_version: 1
id: K03-producer
baseline: Parchwell.Kafka
roles:
  - LoadGenProducer
profile: profiles/k03-producer.yaml

configurations:
  C0: {}
  C1: {}

fault:
  live: {kind: none}
  component: {kind: none}

repeats: 5

gate: {kind: none}

measures:
  - {id: client.fatal_error, role: LoadGenProducer}

producer_subject:
  topic: k03-producer
  stall_mode: after_warmup
  late_delivery_ms: 0
  configurations:
    C0: {memory_limit_mib: 4096}
    C1: {memory_limit_mib: 512}
```

- The limits, rate, payload and stall mode are trials 3 and 4 of the smoke, unchanged.
- `late_delivery_ms` is ADR-024's "fixed time after the `window_start` record". The smoke gave no late delivery to measure: no window message was delivered in either `after_warmup` trial, with the policy in place well before the window. So the value is 0: any successful delivery of a window message makes the repeat invalid (Q3).
- `fault` stays `none`: the loader's fault kinds are throttling and Toxiproxy latency. The stall is declared by `stall_mode`.

#### 3A.2 `scenarios/profiles/k03-producer.yaml`

```yaml
schema_version: 1
id: k03-producer
seed: 1404
tenants:
  - {id: tenant01, weight: 1}
documents_per_burst: 2000
payloads:
  uploaded:
    - {size_bytes: 65536, weight: 1}
  ocr-started:
    - {size_bytes: 65536, weight: 1}
  ocr-finished:
    - {size_bytes: 65536, weight: 1}
  classified:
    - {size_bytes: 65536, weight: 1}
  indexed:
    - {size_bytes: 65536, weight: 1}
stages:
  - {id: stall200, offered_attempts_per_second: 200, duration_seconds: 120}
```

The profile schema requires every field. The producer subject uses only the payload size, the rate and the duration; it has no tenants, bursts or event kinds. The worker keeps its fixed settings, and test N3 compares them with this file.

#### 3A.3 `scenarios/K03-producer/expected.yaml` (Q4)

```yaml
schema_version: 1
id: K03-producer
subject: >-
  librdkafka holds messages that are waiting for delivery in a producer
  queue. Its size cap, queue.buffering.max.kbytes, defaults to 1048576
  kilobytes, and Produce reports Local_QueueFull when the queue is full.
  Kubernetes enforces a container's memory limit with an out-of-memory kill,
  reported with the reason OOMKilled. The research catalogue (K-16) infers
  that a pod with a smaller memory limit can be killed for memory before the
  producer reports a full queue. K03-producer asks whether that happens when
  delivery to Event Hubs is stalled.

assessment_rules:
  counted_repeats: complete_valid only
  repeats_per_configuration: 5
  replacements: 0
  evidence: >-
    The phase candidate's repeats (docs/operations/verifier-contract.md,
    "Producer-subject judgement"): status, reasons, ending, produce, memory,
    registration, client_errors and broker_count.
  producer_limit: >-
    The producer container's memory limit is 4096 MiB in C0 and 512 MiB in
    C1. Nothing else differs. The publisher container has the same limits in
    both.
  endings: >-
    ADR-024 "Endings". queuefull_before_oom: the journal holds a
    Local_QueueFull rejection. oom_before_queuefull: the producer container
    ended OOMKilled and the journal holds no such rejection. managed_oom: the
    producer container exited with code 70 and the journal holds no such
    rejection. neither: the producer finished with none of these.
  load: >-
    One producer offers 200 messages of 65536 bytes per second for 120 s, to
    a topic of its own. 16384 messages reach the size cap, after 81.92 s.
  stall: >-
    A network policy blocks the producer pod's traffic to the Event Hubs
    private endpoint after one warm-up message is delivered and before the
    load starts. A repeat in which any message of the load is delivered is
    invalid.
  bounds_policy: >-
    The rate, payload, window, delays and limits are policy values chosen
    from smoke run 51425270495, not measurements.

configurations:
  both:
    H1_oom_before_queuefull:
      question: >-
        With delivery stalled, is the producer at 512 MiB killed for memory
        before Produce reports Local_QueueFull, when the same producer at
        4096 MiB reaches Local_QueueFull?
      holds_when: >-
        All 5 repeats of C0 and of C1 are counted; every C0 ending is
        queuefull_before_oom; every C1 ending is oom_before_queuefull.
      contradicted_when: >-
        All 5 repeats of C0 and of C1 are counted; every C0 ending is
        queuefull_before_oom; at least one C1 ending is queuefull_before_oom.
      control_failed_when: >-
        All 5 repeats of C0 and of C1 are counted, and at least one C0 ending
        is not queuefull_before_oom.
      otherwise: inconclusive
    memory:
      mode: recorded_only
      value: >-
        Per repeat, the last and largest sampled memory values and the
        accepted message count.
    gc_heap:
      mode: recorded_only
      value: >-
        Per repeat, gc_total_memory_bytes, the three collection counts, and
        the heap size and committed bytes of the last collection, which are
        null when no collection had run.
    client_errors:
      mode: recorded_only
      value: Per repeat, the count of client_error records by error code.
    broker_count:
      mode: recorded_only
      value: Per repeat, broker_count.maximum.

verdict:
  confirmed_when: H1 holds.
  contradicted_when: H1 is contradicted.
  untestable_when: >-
    H1's control failed, because the producer at 4096 MiB did not reach
    Local_QueueFull in every repeat, so the comparison shows nothing.
  no_verdict_when: >-
    H1 is inconclusive: fewer than 5 repeats of either configuration are
    counted, or a C1 repeat ended managed_oom or neither and no C1 repeat
    ended queuefull_before_oom. The run is investigated, not published.
  smoke_run: never published as a result; it gives no verdict.
  separate_lines: >-
    The memory values, the GC values, the client errors and the broker counts
    are published on their own lines and do not change the verdict.
  text_must_state:
    - The limits, the endings, the load, the stall and the bounds policy in assessment_rules.
    - >-
      An OOM ending shows that the kernel killed the producer's container, not
      which allocation caused it. That the queue is outside the GC heap is
      inference.
    - >-
      Sampled memory maxima are lower bounds: the producer samples once per
      second, so the memory at the kill was not recorded.
    - >-
      Not tested: memory limits other than 4096 and 512 MiB; other payload
      sizes and rates; a stall caused by broker throttling instead of a
      network block; a stall present before the first connection; and which
      thread's allocation caused the kill.
    - >-
      The GC heap hard limit and the GC mode are not tested here. K03-heap
      and K03-gcmode test them at this item's 512 MiB limit.
    - The workload is synthetic.

sources:
  - https://github.com/confluentinc/librdkafka/blob/v2.16.0/CONFIGURATION.md
  - https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_int.h
  - https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/
  - https://github.com/torvalds/linux/blob/e1a93c1918306748a44cba93fdb3acc0cbfc2c68/Documentation/admin-guide/cgroup-v2.rst
  - https://learn.microsoft.com/en-us/dotnet/api/system.gcmemoryinfo.heapsizebytes
```

The hypothesis was written after the smoke, which showed one ending of each kind. The report must not present the smoke as part of the result.

#### 3A.4 Loader (enforced check 1)

- `ScenarioLoader` admits a requested ID when `FrozenInventory` contains it, or when it is exactly `K03-producer`. The frozen inventory itself does not change. Any other unknown ID still fails with `unknown_inventory_id` before any file is opened.
- The root gains the optional field `producer_subject`. `ScenarioDefinition` gains one nullable property for it (topic, stall mode, late-delivery time, memory limit per configuration).
- Codes, each at the path of the wrong node:

| Code | Raised when |
|---|---|
| `producer_subject_unexpected` | the field is present in any other scenario |
| `producer_subject_required` | it is missing from `K03-producer` |
| `producer_subject_combined` | it appears with `single_action`, `probe_v2`, `idle_observation` or `consumer_processing` |
| `producer_subject_shape` | its keys are not exactly those of 3A.1, or a value has another type |
| `producer_subject_literal` | a value differs from 3A.1 |
| `producer_subject_experiment` | roles, repeats, fault, gate or measures differ from 3A.1, or a configuration has a Kafka override |

- The literals are constants of the reader, keyed by configuration ID.
- `docs/operations/scenario-contract.md` gains a section "Producer subject declaration" with these rules and the sentence that `K03-producer` is a harness name for K03, not a new inventory item; its "Input and ownership" paragraph names that one exception.

### 3B. The journal (`k03p-journal`)

- `registration` gains, after `gc_total_available_memory_bytes`: `managed_version` and `native_version`, the Confluent.Kafka and librdkafka versions, read as the idle-observation capture reads them. The evidence pack needs both.
- `memory` gains, after `gc_committed_bytes`: `gc_total_memory_bytes` (`GC.GetTotalMemory(false)`), `gc_gen0_collections`, `gc_gen1_collections` and `gc_gen2_collections` (`GC.CollectionCount` of each).
- `schema_version` stays 1: the only reader on `main` is the smoke, which reads named keys and ignores others (`k03_producer_smoke.py` `summarise`).
- Nothing else changes: no setting, rate, payload, timing, exit code or existing key.

Why: `HeapSizeBytes` is the heap size "when the last garbage collection occurred" (P3). The smoke's zeros therefore look like "no collection yet", but nothing recorded shows it. Three counts are recorded because the documentation does not say whether the generation 0 count includes higher generations. K03-heap and K03-gcmode need to know whether collections run at all.

### 3C. The judge (`k03p-verifier`)

The judge is a mode of the verifier with its own host, like the idle-observation judge (`src/Parchwell.Verifier/VerifyRun/IdleObservation/`). It builds no Kafka client. It changes no existing judgement file.

#### 3C.1 Entry and options (enforced check 2)

`--producer-subject-judge` runs it. `--validate-producer-subject-judge-configuration` checks the options, prints `{"producer_subject_judge_configuration_valid":true}` and starts nothing.

Prefix `ProducerSubjectJudge__`. Every name is required. An unknown name, or a name with another verifier or worker prefix, fails the start with `producer_subject_judge_options:<name>`.

| Name | Value |
|---|---|
| `RunId`, `Phase`, `ConfigurationId`, `SourceCommit`, `JobName`, `PodName`, `PodUid`, `NamespaceName`, `ServiceAccount`, `WorkloadIdentityClientId` | the Job's identity; `Phase` equals `ConfigurationId`, `C0` or `C1`; `JobName` is `<run>-<lowercase phase>-judge`; `ServiceAccount` is `verifier` |
| `ScenarioId` | `K03-producer` only |
| `ScenarioRoot`, `BlobServiceUri`, `LedgerContainer`, `VerifierContainer`, `LoadGenImage`, `VerifierImage` | as the idle-observation judge |
| `RepeatEvidence` | the JSON of 3C.2, at most 16384 characters |
| `Limits__ProcessLifetimeSeconds`, `Limits__BlobIoSeconds`, `Limits__CleanupSeconds` | `660`, `30`, `10` |
| `Limits__MaxJournalBytes`, `Limits__MaxRecordBytes`, `Limits__MaxControlBytes`, `Limits__MaxCandidateBytes` | `67108864`, `262144`, `65536`, `16777216` |
| `ScenarioLoadOptions__*` | as the idle-observation judge |

The judge also takes the five telemetry settings of the idle-observation judge, outside this prefix: `Telemetry__ConnectionString`, `Telemetry__ServiceName` `Parchwell.Verifier`, `Telemetry__ServiceInstanceId` (the pod name), `Telemetry__ScenarioId` `K03-producer` and `Telemetry__RunId` (the run ID).

#### 3C.2 The workflow's pod evidence

`RepeatEvidence` is a JSON array of exactly five closed objects, repeat 1 to 5 in order:

| Key | Value |
|---|---|
| `repeat` | 1 to 5 |
| `observed` | true when the repeat ran and its pod ended |
| `pod_name`, `pod_uid`, `pod_reason` | from the pod JSON, or null |
| `producer_reason`, `producer_exit_code` | the `producer` container's terminated state, or null |
| `publisher_reason`, `publisher_exit_code` | the same for `publisher` |
| `policy_confirmed`, `policy_deleted` | booleans |
| `policy_late` | boolean or null; recorded only |

A value of another shape fails the start with `producer_subject_judge_options:RepeatEvidence`.

#### 3C.3 Repeat checks (enforced check 3)

For each repeat the judge reads `manifest.json`, `completion.json` and `journal.jsonl` from `ledger` under `<run>/<phase>/r<n>/producer-subject/<pod_name>/`. Every check runs when its input exists, and every reason found is listed, in this order.

| | Reason | Raised when |
|---|---|---|
| V1 | `repeat_not_observed` | `observed` is false. No other check runs. |
| V2 | `publication_incomplete` | an object is missing, over its limit or malformed; `journal_status` is not `published`; the manifest's journal length or hash, or the receipt's manifest hash, does not match; or an identity key of either object is not this repeat's |
| V3 | `journal_invalid` | the first record is not a registration with this repeat's identity; a record is not exactly one of the shapes of `docs/operations/k03-producer-subject.md`; a writer's `sequence` has a gap; there is no `window_start`; a record follows `producer_end`; or the last line is torn, unless the producer ended `OOMKilled` |
| V4 | `late_delivery` | a `terminal` record with `NoError` exists for a message whose `prepared` record was written more than `late_delivery_ms` after `window_start` |
| V5 | `publisher_oom_kill` | `oom_kill_after` is larger than `oom_kill_before`, or either is null |
| V6 | `producer_end_unrecognised` | the producer container ended with none of: reason `OOMKilled`; exit code 0 with a `producer_end` record; exit code 70 |
| V7 | `pod_evicted` | `pod_reason` is `Evicted` |
| V8 | `warmup_not_delivered` | no `terminal` record with `NoError` exists for index -1 |
| V9 | `policy_unconfirmed` | `policy_confirmed` or `policy_deleted` is false |
| V10 | `configuration_mismatch` | the registration's `memory_max` is not the configuration's limit in bytes; `configured_memory_limit_mib`, `stall_mode` or `topic` is not the scenario's; `gc_environment` is not empty; or `effective_settings` differs in any key or value from the settings the scenario resolver gives for the pod name and namespace, both without `sasl.` keys |
| V11 | `ending_missing` | no other reason holds and none of ADR-024's endings does |

- Status: `incomplete` with V1; otherwise `invalid` with any reason; otherwise `complete_valid`.
- With `late_delivery_ms` 0, a window message's `prepared` record counts as after `window_start` when its `main` sequence is higher, so equal timestamps cannot hide a delivery.
- V2 to V10 are ADR-024's "Invalid repeat" list and "Configuration fidelity". V11 cannot be reached by a repeat that passes V6; it fails closed.
- A `client_error` record never invalidates a repeat (Q5).

#### 3C.4 Ending

For a `complete_valid` repeat, the first that holds, in ADR-024's order: `queuefull_before_oom`, `oom_before_queuefull`, `managed_oom`, `neither`. For any other status the ending is null.

#### 3C.5 Outputs

Both are create-only, in container `verifier`, at the paths every phase judge uses (`PhasePaths.Candidate` and `JudgeCompletion`).

`<run>/<phase>/candidate.json` has exactly: `schema_version` 1, `mode` `"producer-subject-judge"`, `synthetic` true, `scenario_id`, `run_id`, `phase`, `configuration_id`, `source_commit`, `image_digests` (`loadgen`, `verifier`), `status`, `gate` null, `memory_limit_mib`, `stall_mode`, `late_delivery_ms`, `managed_version`, `native_version`, and `repeats`, five objects with exactly:

| Key | Value |
|---|---|
| `repeat`, `status`, `reasons`, `ending` | 3C.3, 3C.4 |
| `pod` | `name`, `uid`, `producer_reason`, `producer_exit_code`, `publisher_reason`, `publisher_exit_code`, `policy_late` |
| `registration` | `memory_max`, `cpu_max`, `server_gc`, `gc_total_available_memory_bytes`, `gc_environment` |
| `produce` | `prepared`, `accepted`, `rejections` (count by error code), `first_queue_full_ms`, `accepted_before_queue_full`, `last_prepared_ms`, `outstanding_max`, `delivered_in_window`, `failed_terminals` (count by error code) |
| `memory` | `rows`, and `last` and `maximum`, each with the thirteen value keys of the `memory` record |
| `client_errors` | count by error code |
| `broker_count` | `{"maximum": n}`: over the statistics reports, the largest number of brokers with `source` `learned`, `configured` or `logical` and `state` `UP`; null with no report |

- The names shared with the smoke's evidence keep the smoke's definitions (smoke plan 3C.4). `last_prepared_ms` is the last window `prepared` record's time after `window_start`.
- `gc_heap_size_bytes` and `gc_committed_bytes` are read as null in a row whose three collection counts are all 0.
- For a repeat that is not `complete_valid`, the parts after `pod` are null, and `reasons` say why.
- The phase `status` is `complete_valid` when all five repeats are; otherwise `invalid` when any is; otherwise `incomplete`. The versions are those of the first `complete_valid` repeat, and null when two such repeats differ or there is none.
- A missing broker count never invalidates a repeat.

`<run>/<phase>/judge-completion.json`, written last, has exactly: `schema_version` 1, `mode`, `run_id`, `scenario_id`, `phase`, `configuration_id`, `source_commit`, `job_name`, `pod_name`, `pod_uid`, `candidate_sha256`, `status`. The judge exits 0 when both are written, whatever the status, and 1 otherwise. It proposes no verdict.

#### 3C.6 Mutation route (Q8)

The route is that of the K03-run plan, 3D.5 M1 to M8, with these differences:
- One new target, `"producer-subject": ("VerifyRun/ProducerSubject/ProducerSubjectJudgement.cs", 1)`, at the end of `TARGETS`, of the `mutate` list and of the matrix. The matrix goes from 77 to 78 shards and the targets from 37 to 38. No existing target source and no cohort changes, so M1a does not apply.
- The new rule `K03P` replaces the K03 rule at heads that descend from `K03P_S`. The K03 rule pins the runner, `verifier-c5-mutation.yml` and `stryker-c5-config.json` at `K03_S` (`c5_runtime.py` lines 445 to 547 and 1279), and the workflow and the configuration change here. A record that names `K03_S` is then not admitted, so its 18 shards are measured again with the new one: 19 rows, in `SHARDS` order.
- The limit stays 4500 s for each receipt.
- WHEN a receipt is above 4500 s, or the rule needs a change to `c5_runtime.py` outside the K02, K03 and K03P rules and their tests, THEN the implementer stops (section 12).

### 3D. The run (`k03p-run`)

#### 3D.1 Module

`k03_producer_run.py` loads the smoke module by path and reuses its policy, polling, pod and cleanup steps, so the scenario runs the sequence the smoke proved. Its constants are `STALL_MODE = "after_warmup"` and `LIMITS = {"C0": 4096, "C1": 512}`; a test compares them with 3A.1.

#### 3D.2 Repeats and evidence (enforced check 5)

- `SCENARIOS["K03-producer"]` becomes `{"C0": "C0", "C1": "C1"}`. The scenario joins neither `CONSUMER_SCENARIOS` nor any other list.
- `Phase.run_repeats` sends `K03-producer` to the module. It checks the three NetworkPolicy permissions, then runs repeats 1 to 5 in order, each as an `after_warmup` trial of the smoke (smoke plan 3C.3 steps 1 to 4 and 6), and saves each before the next starts. No repeat is replaced or retried.
- Role grant wait. Each phase job creates its environment, and with it a new Data Sender grant, which "can take up to 10 minutes" to take effect (P8). WHEN the permissions are present, THEN `run-repeats` waits 600 s before repeat 1. The wait starts when the step starts, which is after the grant was created. Its constant is `GRANT_WAIT_SECONDS = 600`, a policy value. The 12000 s phase budget starts after it. In the smoke the first warm-up came 345 s after the apply step ended; without a wait it would come at about 142 s here, which nothing has tested.
- WHEN a permission is missing, the safety stop is set or the budget is spent, THEN each remaining repeat is recorded as not attempted, with the smoke's reason names.
- Each repeat adds one record to `modes` in `phase-status.json`, in the shape `run_mode` writes: `mode` `producer-subject`, `outcome` `complete`, `failed`, `unknown`, `render_failed`, `apply_failed`, `collect_error` or `not_attempted`, and one extra key, `producer_subject`, holding the repeat's object of 3C.2. A producer that was killed gives `failed`, which is expected.
- The step exits 1 when any repeat was not observed, else 0.
- `Phase.values` for mode `judge` and this scenario adds `runtime.producer_subject_repeats`, the compact JSON of 3C.2 from those records. A repeat with no record gives `observed` false, null values and false booleans. The existing `judge` and `candidate` commands then work unchanged: the candidate of 3C.5 has every field `check_candidate` reads (`phase.py` lines 1709 to 1743).

#### 3D.3 Policy cleanup

- Each repeat deletes its policy and confirms that it is gone, on every path out, as the smoke does.
- WHEN the scenario is `K03-producer`, THEN `Phase.delete_workload` first runs the module's cleanup for the run ID (delete by label, then list) and deletes the Jobs whatever that gave. It returns non-zero when a policy remains or either command fails. Both jobs of `scenario.yml` run this step under `always()` (lines 270 and 758) and list it in `WORKLOAD_STEPS`, so a policy that remains fails the job.
- A lost runner in the C0 job sends no image digests, so `full-C3` skips its workload steps, `reset-namespace` included (`allow_images`, `phase.py` lines 436 to 444; inference from GitHub's job outputs). The steps of 3F then delete the policy before the cluster stops. A lost runner in the C1 job is risk R2.

#### 3D.4 Chart (enforced check 4)

- WHEN `scenario_id` is `K03-producer` and the mode is `judge`, THEN the chart renders one Job, `<run>-<lowercase phase>-judge`, with the verifier image, the argument `--producer-subject-judge` and the settings of 3C.1. Its identity, node pool, security contexts, resources (1 CPU and 2 GiB requested, 3 CPU and 12 GiB limit) and volumes are those of the idle-observation judge Job, and its `activeDeadlineSeconds` is 720. It has no `NativeMonitoring__` settings.
- `values.yaml` gains `bounds.producer_subject_judge`, fixed by the schema.
- The schema rule of `values.schema.json` line 980 becomes: `K03-producer` is accepted only with mode `producer-subject`, `repeat` and `producer_subject`, or with mode `judge`, no `repeat`, and `producer_subject_repeats`, a string of 2 to 16384 characters. `producer_subject_repeats` is refused everywhere else. The phase and configuration rule stays.
- Every existing case renders byte for byte as before.

#### 3D.5 Archive

- `manifest_run` admits `K03-producer` for `C0` and `C1`, with the run prefix `k03-producer`.
- `collect_ordinary` and `ordinary_units` plan `producer-subject` for repeats 1 to 5 and `judge` for the phase. For each `producer-subject` pod, the archive copies `registration.json`, `journal.jsonl`, `manifest.json` and `completion.json` from `ledger`.
- No native-monitoring index is expected for either mode: the producer, the publisher and the judge register none.
- Every other scenario's inventory is unchanged.

### 3E. The rehearsal (`k03p-run`)

- The K03-producer rehearsal runs C0 and C1. Each runs repeat 1 through `k03_producer_run.py`, then the phase judge through `Phase.run_mode("judge", None)`, against the emulator. Repeats 2 to 5 are recorded as not attempted.
- A configuration is `counted` when repeat 1 of the candidate is `complete_valid` and its ending is `queuefull_before_oom` for C0 and `oom_before_queuefull` for C1. Otherwise it is `not_counted` with the repeat's reasons and ending.
- `VerifierRehearsalRole` also accepts the argument `--producer-subject-judge`. It replaces only the two Blob stores and the telemetry registration.
- The smoke's rehearsal path is removed: `rehearse_producer_smoke` and `PRODUCER_ENDINGS`. `test_h1_no_smoke_path_remains` keeps its assertions, except that it no longer allows a smoke path for `K03-producer` and expects its phases to be `['C0', 'C1']`. The emulator's stall, kill and two-container Job stay as the smoke plan built them.
- `k03-producer-smoke.yml` and its commands stay. Its gate reads the run title only, so a scenario rehearsal also satisfies it.

What this rehearsal cannot show: a real memory limit or OOM kill, because its kill is a scripted signal; whether Cilium enforces the policy, because its stall is a paused broker; the DNS, Entra and Blob paths under the policy; the process search across containers; the role assignments; the cgroup counters, which are static; five repeats in a row. It is never evidence about K03.

### 3F. Workflow admission (`k03p-dispatch`)

`.github/workflows/scenario.yml`, and nothing else in it:
- The `scenario` options gain `K03-producer` after `K03`.
- Every condition, artifact name and `case` pattern that names `K03` also names `K03-producer`, directly after it, with the artifact prefix `k03-producer`. So the scenario runs `C0` in job `probe` and `C1` in job `full-C3`, as K03 does, and skips `full-C0`.
- The `env` of jobs `probe` and `full-C3` gains `TF_VAR_k03_producer_topic_enabled: ${{ inputs.scenario == 'K03-producer' && 'true' || 'false' }}`.

- In job `full-C3`, the condition of step `tools` also holds when `inputs.scenario == 'K03-producer'`, and two steps are added directly before "Stop the cluster at dispatch end", each with `timeout-minutes: 10`:
  - `leftover_credentials` runs `lifecycle.sh credentials`, under `always()`, when the scenario is `K03-producer`, `steps.allowed.outputs.workload` is not `'true'`, and `azure_session` and `tools` succeeded;
  - `leftover_policies` runs the policy cleanup with `PARCHWELL_RUN_ID` `k03-producer-${{ github.run_id }}-${{ github.run_attempt }}`, under `always()`, when `leftover_credentials` succeeded.

These are the steps the smoke's `stop` job ran successfully in run 51425270495, with the same private directory from `prepare-stop`. When both fail, the job fails and the cluster still stops, because the `stop` step keeps its own condition. For every other scenario both are skipped and `tools` runs as before.

The trigger stays `workflow_dispatch` only. `check-offline.sh` line 82 gains the option at the same place. `REHEARSAL_GATED` already names `K03-producer` (`phase.py` line 1880), so the existing gate step applies.

## 4. Requirements

`k03p-scenario`
- N1. WHEN the loader reads 3A.1 THEN the definition holds the limits {C0: 4096, C1: 512}, `after_warmup`, 0 and topic `k03-producer`.
- N2. WHEN a rule of 3A.4 is broken THEN its code is raised; WHEN an unknown ID is requested THEN `unknown_inventory_id` is raised and nothing is opened.
- N3. WHEN the profile, the chart's `bounds.producer_subject` and the worker's fixed values are compared THEN payload, rate and window agree.
- N4. `expected.yaml` equals 3A.3 byte for byte.

`k03p-journal`
- J1. WHEN the producer registers THEN the record holds both versions; WHEN it samples memory THEN the record holds the four new keys, with every other byte rule unchanged.

`k03p-verifier`
- G1. WHEN an option is missing, unknown or outside 3C.1 or 3C.2 THEN the judge exits non-zero and writes nothing.
- G2. WHEN a condition of 3C.3 holds THEN the repeat has its reason and status.
- G3. WHEN a repeat is `complete_valid` THEN it has exactly one ending, in the order of 3C.4.
- G4. WHEN the judge finishes THEN the candidate and the receipt have exactly the shape of 3C.5.
- G5. WHEN a blob read times out or fails THEN that repeat has `publication_incomplete` and the other repeats are still judged.
- G6. WHEN the mutation check runs at the head THEN it reports `qualified`.

`k03p-run`
- U1. WHEN `run-repeats` runs THEN five repeats follow the smoke's `after_warmup` sequence at the phase's limit.
- U2. WHEN any step of a repeat fails THEN its policy is still deleted and the deletion confirmed; WHEN that cannot be confirmed THEN the later repeats are not attempted.
- U7. WHEN the permissions are present THEN repeat 1 starts no earlier than 600 s after the step starts, in both phases, and the budget starts after the wait; WHEN one is missing THEN there is no wait.
- U3. WHEN `delete-workload` finds a remaining policy THEN it returns non-zero and has still asked for the Jobs' deletion.
- U4. WHEN the chart renders the judge Job THEN it is as 3D.4; every excluded combination fails the schema.
- U5. WHEN a K03-producer phase is archived THEN the units and objects are those of 3D.5.
- U6. WHEN `K03-producer` is rehearsed THEN both configurations are counted with the endings of 3E, and no smoke path remains.

`k03p-dispatch`
- W1. WHEN `scenario.yml` is compared with the base commit THEN it differs only as 3F sets.
- W2. WHEN the C0 job gives no image digests THEN `full-C3` still runs the policy cleanup before it stops the cluster; WHEN that cleanup fails THEN the cluster is still stopped.

## 5. Invariants and safety rules

- No pull request dispatches a workflow, applies infrastructure or holds Azure credentials.
- No identity, role, network or private endpoint configuration changes. The run uses the topic and the Data Sender grant that Hari accepted by name (decision 7688749440 point 2), which exist only while the run's environment exists.
- C0 and C1 differ only in the producer container's memory request and limit.
- No Kafka setting changes.
- The hypotheses, limits and rules are fixed before the run. A result that differs from them is a finding.
- One ephemeral environment, the always-run destroy and stop, and the `parchwell-ephemeral` concurrency group are inherited unchanged.
- Standing fixture rule. When an existing test's fixture is rejected by a check this plan adds or tightens, the implementer does exactly one of: (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce. It never permits removing a case, loosening an assertion or changing a check. A test that pins a list this plan extends gains the new entry at the place this plan gives. The smoke rehearsal's end-to-end test is replaced by U6's test, because 3E removes the path it runs. The implementation notes list each change with the check that forces it ([#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567) point 2).

## 6. Test map

| Requirement | Test and literal values |
|---|---|
| N1 | `ProducerSubjectDefinitionTests`: the committed file gives the four values; every other committed scenario has none |
| N2 | Limits 4095 and 4097 in C0, 511 and 513 in C1, C0 and C1 swapped, `late_delivery_ms` 1, `stall_mode` `from_start`, topic `document-events`: `producer_subject_literal`. A missing key, an extra key, `"512"`: `producer_subject_shape`. The field in K03: `producer_subject_unexpected`. Missing here: `producer_subject_required`. With `consumer_processing`: `producer_subject_combined`. `repeats` 6, a second role, an override in C1: `producer_subject_experiment`. IDs `K03-heap`, `k03-producer` and `K03-Producer`: `unknown_inventory_id` with no file opened |
| N3 | Payload 65536, rate 200 and window 120, read from the profile, `charts/parchwell/values.yaml` and `ProducerSubjectOptions.cs` |
| N4 | The SHA-256 of the committed file equals that of the 3A.3 block |
| J1 | `ProducerSubjectRunTests`: exact key order of both records; a forced `GC.Collect()` between two samples raises `gc_gen2_collections` by at least 1; the end-to-end record order is unchanged |
| G1 | Each name missing; an unknown name; a `Verifier__` name; `ScenarioId` `K03`; `Phase` C0 with `ConfigurationId` C1; evidence with 4 and 6 objects, repeats out of order, an extra key, and 16385 characters |
| G2 | One case for each clause of V1 to V10. Boundaries: journal of 67108864 bytes accepted and 67108865 refused; torn last line with `OOMKilled` (valid) and with `Completed` (`journal_invalid`); a delivery of index 0 with the same timestamp as `window_start` (`late_delivery`); a delivery of index -1 only (valid); `oom_kill` 0 to 0 (valid), 0 to 1 and null (`publisher_oom_kill`); exit 0 without `producer_end`, exit 1, 3 and 137 with reason `Error` (`producer_end_unrecognised`); `memory_max` 536870912 (valid), 536870911, 536870913 and 4294967296 in C1 (`configuration_mismatch`); `queue.buffering.max.kbytes` 1048575, one setting missing and one added (`configuration_mismatch`); a `sasl.` key on one side only (valid); `DOTNET_gcServer` present (`configuration_mismatch`); two faults at once list both reasons in order; a `client_error` `Local_Application` with exit 0 (valid) |
| G3 | One journal for each ending; a `Local_QueueFull` in a producer that later ended `OOMKilled` is `queuefull_before_oom`; exit 70 without the journal record is `managed_oom`; a rejection with another code is not a full queue |
| G4 | The closed key sets; two journals built with the smoke's trial 3 and trial 4 figures (accepted 16384 with 7616 rejections, first at 81921 ms; accepted 7324 with 7325 prepared) give those counts; heap values null with counts 0, 0, 0 and kept with 1, 0, 0; phase status for all valid, one invalid, one incomplete, and both; versions null when two repeats differ; broker maximum 0, 2 and null |
| G5 | A store that throws, one that never returns and one that returns null for repeat 2 only |
| G6 | `test_c5_*.py`, with the K03P rule: a receipt of 4500 s accepted and 4500.001 s refused; a workflow one byte off its pin refused; a record naming `K03_S` refused at a descendant of `K03P_S`; 78 job names |
| U1 | A scripted runner and fake clock: Job names `-c0-r1-producer-subject` to `-c0-r5-producer-subject`; the limit 4096 in C0 and 512 in C1; the command order of one repeat equals the smoke's trial 3; a repeat starts with 2370 s of budget left and does not with 2369 s |
| U2 | A failure injected at each step still issues the policy delete; an unconfirmed delete leaves the later repeats `not_attempted` with `safety_stop` |
| U7 | Fake clock: at 599 s no repeat has started, at 600 s repeat 1 starts; with a 2370 s repeat worst case the last start is judged against 12000 s after the wait; a `no` permission gives no sleep |
| U3 | An empty list, one remaining policy, a failed list, a failed Job delete; another scenario runs no policy command; run IDs `k03p-1-1` and `k03-producer-1-1` accepted, `k03-1-1` refused |
| U4 | Both phases rendered and accepted by the published verifier through the validate argument; refusals: judge without the value, judge with `repeat`, the value with `producer-subject`, with K03, and with 16385 characters |
| U5 | Prefix `k03-producer` accepted and `k03` refused; phase `probe` refused; four ledger objects for each started repeat; a `not_attempted` repeat is `not_started`; no native-monitoring gap |
| U6 | Stand-in hosts for both phases; the unsupported-command list is empty; a C1 repeat that ends `queuefull_before_oom` is `not_counted`; `test_h1_no_smoke_path_remains` as 3E sets |
| W1 | `test_workflow.py`: each list and expression with the new entry; the Terraform variable in exactly the two jobs; one trigger |
| W2 | `test_workflow.py`: the two steps' conditions evaluated for `workload` `true`, `false` and empty, for this scenario and for K03; their order before `stop`; the run ID expression literally; the `stop` condition unchanged |

## 7. Deployment assumptions

Live facts, each read from the smoke's evidence file (section 1.1; run 51425270495, 2026-12-23):
- An OOM kill ends only the `producer` container and the publisher completes (trials 2 and 4). Under load; trial 4 on a connection opened before the block.
- The policy stalls a connection that was open (trials 3 and 4). The connection was idle when the policy was applied, then under load.
- The workflow identity may create, read and delete a NetworkPolicy (`permissions`, and each trial's `delete_confirmed`). No Kafka connection is involved.
- The `loadgen` pool's cgroup reports `memory.max` 4294967296 and 536870912 and `cpu.max` `200000 100000`. Read at each producer's start, before any connection.

Assumptions that no test covers and no read shows, each for Hari to accept by name (Q7):
- R1. The endings repeat. All five C1 repeats are killed before `Local_QueueFull` and all five C0 repeats reach it, with no window message delivered. The smoke shows one of each in this mode. If C1 differs, the result says so; if a repeat is invalid, the run gives no verdict and its environment time is spent. Seen under load, on a connection opened before the block.
- R3. The grant is effective 600 s after the repeats step starts. The documented limit is 10 minutes (P8). The smoke saw it work 345 s after the apply step ended (trial 3, a fresh and idle connection). If it is not, repeat 1 of that phase is invalid and the run gives no verdict.
- R2. The runner of the C1 job is not lost while a policy exists. If it is, the policy can remain until the next run resets the namespace, and criterion 8 is not met. It would select only that run's Job name, so it affects no other pod.

## 8. Acceptance commands

- A1 (`k03p-scenario`, `k03p-verifier`): `./scripts/verify-dotnet.sh --tier fast`. Evidence: exit 0.
- A2 (`k03p-scenario`): a script compares the SHA-256 of the three new scenario files with the 3A blocks of the approved commit. Evidence: three equal pairs.
- A3 (every pull request): `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --base $(git merge-base origin/main HEAD) --head HEAD --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`. Evidence: `qualified`, or `not_applicable` with no reasons. On `k03p-scenario`, WHEN it reports only shared inputs, THEN `renew` runs once with the basis "K03-producer scenario (issue 982): shared inputs only; no target changes." and the check runs again. Any other result is a stop (section 12).
- A4 (`k03p-journal`): `dotnet test tests/Parchwell.LoadGen.Tests -c Release` on Linux. Evidence: all pass.
- A5 (`k03p-verifier`): `python3 -B scripts/run-mutation-tests.py --start-dir tests/Parchwell.Verifier.Tests/Mutation --pattern 'test_c5_*.py'` on a clean full-history checkout. Evidence: all pass at the final head.
- A6 (`k03p-run`, `k03p-dispatch`): `python3 -m unittest discover -s infra/scripts/phase/tests`, `python3 -m unittest discover -s infra/scripts/tests`, `bash charts/parchwell/tests/check.sh`, `bash charts/parchwell/tests/check-loadgen-host.sh` and `bash infra/scripts/lifecycle/check-offline.sh`. Evidence: all pass.
- A7 (`k03p-run`): one `phase.py rehearse` with `PARCHWELL_SCENARIO=K03-producer` on Linux before the pull request opens, where the session has Docker. Evidence: `rehearsal-report.json` with `result` `pass`. Without Docker, the implementation notes say so and run 3 of section 9 is the evidence.
- A8: `npm run check:docs` and the required checks of each pull request.

## 9. Runs

Each runs on `main`, is dispatched by the control session and is recorded in a `## Control action` with the run link.

| | Run | When | Cap | Exhaustion action |
|---|---|---|---|---|
| 1 | `verifier-c5-sizing.yml`, `source_sha` `K03P_S`, 19 rows. No Azure | After the `k03p-verifier` implementer hands off at `K03P_S` | 2; the second only after a commit fixed the first one's failure | push -wip and hand off to the next session |
| 2 | `verifier-c5-mutation.yml`, `suite: fast`. No Azure | After `k03p-verifier` merges | 1; failed jobs re-run at most four times, for lost shards only | open a fix issue and hand off to Hari; no run 4 |
| 3 | `scenario-rehearsal.yml`, `scenario` `K03-producer`. No Azure | After all five merge | 2 | hand off to Hari with both links |
| 4 | `scenario.yml`, `scenario` `K03-producer`, every other input at its default. Uses `parchwell-scenarios` | On a commit with a passing run 3, when run 2 covers every mutation input on it | 1 | no second dispatch; hand off to Hari with the evidence |
| 5 | `verifier-c5-mutation.yml`, `suite: full`, then `c5_equivalence.py prove`. No Azure | Before the verdict pull request | 1 | hand off to Hari; no publication |

At `K03P_S`, tests of the qualification can fail only because the measurement does not exist yet, as at `K02_S` and `K03_S` ([#946 decision 7921457601](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/946#issuecomment-7921457601)). Q8 asks for the same allowance here: run 1 may start when every failing test of `test_c5_*.py` is in the K02, K03 or K03P rule classes or `PerTestSingleWorkflowTests` and reports the stale or missing measurement of this change. Any other failure stops the step (docs/agents/factory-scenarios.md "Cohort source pins").

Environment time of run 4: about 1.67 h for the two phase jobs with their two 600 s waits, without the judge and archive steps, which the smoke did not have (estimate, 2026-12-23, printed by the estimates script from the smoke job's times). The issue's estimate of 1.5 to 2.5 h stands as the allowance.

### 9a. Plan-check questions

- (a) Effort that scales with an unknown number. The mutants of the new target are unknown until run 1; the receipt limit of 4500 s and the cap of 2 bound it. Everything else is fixed: 10 repeats, 19 rows and the caps above.
- (b) Stricter or broader than the authority. V5 treats an unread `oom_kill` count as a failure, where ADR-024 says "rose". V10 also compares the topic, the stall mode and the configured limit. V11 fails closed. The late-delivery time is 0, the strictest value. Two registration keys and four memory keys go beyond ADR-024's record. Each needs approval with this plan; none widens the outcome.
- (c) Dependence on what is neither on `main` nor in the pull requests: section 7.
- (d) Routes:
  - `.NET verification` (`.github/workflows/dotnet-verification.yml`) runs the .NET, chart, Python and offline checks. Its build-file gate rejects the two `Content` lines, and its verifier test gate a changed assertion, unless Hari approves the head, as for K03 (K03-run plan section 10 (d)). Hari merges that pull request anyway.
  - The loader rejects the ID today (`ScenarioLoader.cs` line 34); 3A.4 and N2 change that.
  - The mutation check rejects the changed workflow until the K03P rule exists (3C.6, G6). `input_maps` accepts `Content` entries under `../../scenarios/` (`c5_runtime.py` line 819).
  - `check_candidate` accepts the candidate (`phase.py` lines 1709 to 1743; 3C.5 has each field). `run_mode` renders `judge` with no repeat (`phase.py` lines 767 and 817).
  - `project_phase_status` copies named keys only, so the extra record key passes (`archive.py` lines 2057 to 2096).
  - The archive rejects the scenario today (`archive.py` line 2451); 3D.5 and U5 change that.
  - The chart schema rejects `judge` for this scenario today (line 980); 3D.4 and U4 change that.
  - `check-offline.sh` line 82 pins the options; 3F changes it.
  - `require_rehearsal` already covers the scenario (`phase.py` line 1880).
  - `prepare` builds the run ID `k03-producer-<run>-<attempt>`, 26 characters for an 11-digit run ID, against the limit of 29 (`phase.py` line 496). The longest object name, the policy's, is 55 characters, against Kubernetes' 63 for a label value; the Job name in the pod selector is 49.
  - `dispatch-state.py` already lists `scenario.yml` for the sweeper.
- (e) Inputs of each check. Check 1 compares the file with reader constants keyed by configuration ID; the requested ID comes from the caller. Check 2 compares the environment with constants. Check 3 takes the limit, stall mode and late time from the packaged scenario, the settings from the resolver, the identity from the options, and the container ending from the workflow's pod JSON; the record shapes are constants. The journal supplies only what is judged. Its hash comes from the manifest and the manifest's from the receipt, which shows a whole transfer, not a true journal; the identity, sequence and settings checks cover a wrong one (G2). Check 4 selects its rule from `scenario_id` and `mode` of the values it judges; U4 shows each mixed pair refused. Check 5 builds the value from the run's own records.
- (f) `none`: no rule text moves.

## 10. Open questions for Hari

Each gives the recommended answer, which the text above already carries.

1. Q1, where the scenario lives. Recommended: `scenarios/K03-producer/`, with the loader admitting that one harness name for K03. ADR-014 speaks of one definition for each item, and K03 now has two dispatches with their own expected outcomes. Alternative: put both halves in `scenarios/K03/`. That edits the published half's files, which criterion 10 forbids.
2. Q2, the experiment. Recommended: 4096 and 512 MiB, 65536-byte messages at 200 per second for 120 s, `after_warmup`. These are the smoke's values. 512 MiB also becomes the limit of K03-heap and K03-gcmode. Alternative: another lower limit, which needs a new smoke under criterion 2.
3. Q3, the late-delivery time. Recommended: 0 ms, so any delivered window message invalidates the repeat. Alternative: a tolerance such as 1000 ms, which no measurement supports.
4. Q4, the expected outcome of 3A.3. Recommended: approve as written. H1 needs all five C1 repeats killed and all five C0 repeats at a full queue; one C1 repeat with a full queue contradicts it. Alternative: confirm on at least one kill, which fits the catalogue's "can be" but would also confirm a mixed result.
5. Q5, client errors. Confluent.Kafka catches any exception thrown in a delivery callback and passes it to the error handler as `Local_Application` (P7). So a managed out-of-memory error there may appear only as a `client_error` record, with exit code 0. Recommended: record and publish the codes, and invalidate nothing. No callback is expected during the stalled window, so the ending is already decided by then (inference). Alternative: make such a record invalid, which needs an amendment to ADR-024's closed list.
6. Q6, the extra journal keys of 3B. Recommended: add them. The producer that runs then differs from the smoke's by six recorded values. Alternative: leave the journal as it is and publish the heap figures as "no reading".
7. Q7, risks R1, R2 and R3. Recommended: accept each by name. Alternative for R2: a separate cleanup job after the C1 job, which adds a job to `scenario.yml`. Alternative for R3: a probe that produces until the grant works, which adds a new Job and sends extra messages.
8. Q8, the mutation route of 3C.6 and the allowance of section 9 for run 1. Recommended: approve. Alternative: a rule that admits both `K03_S` and `K03P_S` records and measures one new shard, which makes the checker hold two sets of pins at once.
9. Q9, the runs of section 9, with their caps. Recommended: approve, with the thumbs-up that run 4 needs. Failed runs and re-runs beyond the caps each need a new decision.

## 11. Deferred work

| Item | On the verdict path? | Why deferral is permitted | Responsible step and stage | Completion evidence | Gate it blocks |
|---|---|---|---|---|---|
| Runs 1 to 5 of section 9 | Yes | Each is possible only after the merge, or the handoff at `K03P_S`, that section 9 names | The control session, at that stage, within the caps | The run links in control actions | Run 2 blocks run 4; run 5 blocks publication |
| The verdict pull request: report, results JSON, README row, its place beside the published consumer half | Yes | It needs run 4's evidence | A `plan-pr` session after run 4 | An approved verdict plan and Hari's merge | Publication of K03-producer |
| K03-heap and K03-gcmode | No | Split entries 4 and 5 of #911 follow this item's run | Their own child issues | Their own plans | None here |

## 12. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it would need to change a literal of section 3, a requirement or the file scope; when A3 gives a result that section 8 does not allow; when 3C.6 says so; when a committed scenario file cannot equal its 3A block; or when a test of section 6 cannot pass on the pinned contracts.

## 13. Sources

Read on 2026-12-23. librdkafka and kernel files were read with `curl` at the pinned refs; the .NET pages through a web-fetch subagent, with verbatim quotes.
- P1: librdkafka v2.16.0 [CONFIGURATION.md](https://github.com/confluentinc/librdkafka/blob/v2.16.0/CONFIGURATION.md), SHA-256 `b68b3e195018f0b77f32ddf9f2dde9c71642631e963571e5e382255a5d326f89`: line 164, `queue.buffering.max.messages` 100000; line 165, `queue.buffering.max.kbytes` 1048576, "Maximum total message size sum allowed on the producer queue."; line 192, `message.timeout.ms` 300000, "limits the time a produced message waits for successful delivery".
- P2: librdkafka v2.16.0 [STATISTICS.md](https://github.com/confluentinc/librdkafka/blob/v2.16.0/STATISTICS.md), SHA-256 `a59fa89d915006a205f26e4894ae5962157112776863b8e88782395dc5f516d5`: lines 59 and 60 (`msg_cnt`, `msg_size`), lines 87 and 88 (broker `source` and `state`).
- P3: .NET, [GCMemoryInfo.HeapSizeBytes](https://learn.microsoft.com/en-us/dotnet/api/system.gcmemoryinfo.heapsizebytes): "The total heap size, in bytes, when the last garbage collection occurred." What it holds before any collection is not stated. [GCMemoryInfo.TotalCommittedBytes](https://learn.microsoft.com/en-us/dotnet/api/system.gcmemoryinfo.totalcommittedbytes): "The total committed bytes of the managed heap." [GC.GetTotalMemory](https://learn.microsoft.com/en-us/dotnet/api/system.gc.gettotalmemory): "The heap size, in bytes, excluding fragmentation." [GC.CollectionCount](https://learn.microsoft.com/en-us/dotnet/api/system.gc.collectioncount): "The number of times garbage collection has occurred for the specified generation since the process was started."
- P4: Linux [cgroup-v2.rst](https://github.com/torvalds/linux/blob/e1a93c1918306748a44cba93fdb3acc0cbfc2c68/Documentation/admin-guide/cgroup-v2.rst), SHA-256 `0778b37810a75c6b32975413333fdfe328df7ade2c81bd029ea8acf06961d6ad`: `memory.peak`, "The max memory usage recorded for the cgroup and its descendants".
- P5: the Kubernetes statements on OOM kills and `OOMKilled`, as `results/K03/2026-12-22.md` quotes them and docs/blueprint.md source S59 pins them. They were not read again verbatim for this plan.
- P6: librdkafka v2.16.0 [rdkafka_int.h](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_int.h), SHA-256 `9c838e16e7ed67e85791c0285e298c9aeaae53005859b1a1d7291c917b705e48`, lines 978 to 1012: `rd_kafka_curr_msgs_add` returns `RD_KAFKA_RESP_ERR__QUEUE_FULL` when the message count or the total size would pass its cap.
- P7: Confluent.Kafka v2.16.0 [Producer.cs](https://github.com/confluentinc/confluent-kafka-dotnet/blob/v2.16.0/src/Confluent.Kafka/Producer.cs), SHA-256 `186a63c36c3024ffe7c01d23b05e4d4acdc80d22c33a02ed6f607840f82278af`, the version `Directory.Packages.props` line 9 pins: lines 291 to 294 store an exception from the delivery callback, and lines 115 to 119 pass it to the error handler as `ErrorCode.Local_Application`.
- P8: Azure, [Troubleshoot Azure RBAC](https://learn.microsoft.com/en-us/azure/role-based-access-control/troubleshooting): "When you assign roles or remove role assignments, it can take up to 10 minutes for changes to take effect." The Event Hubs page [Authorize access with Microsoft Entra ID](https://learn.microsoft.com/en-us/azure/event-hubs/authorize-access-azure-active-directory) says "might take up to five minutes to propagate"; this plan uses the longer one. Both read through a web-fetch subagent.
- Repository evidence: run 51425270495; `items/982/k03-producer-estimates.py`; the smoke plan; the K03-run plan.

## Reading list

```reading-list
base f66bb9bc98d3b1e7d2a99db47b2bb874db758db2
change scenarios/K03-producer/scenario.yaml
change scenarios/K03-producer/expected.yaml
change scenarios/profiles/k03-producer.yaml
change src/Parchwell.Scenarios/Loading/ProducerSubjectDefinitionReader.cs
change src/Parchwell.Scenarios/Loading/ScenarioLoader.cs
change src/Parchwell.Scenarios/Loading/DefinitionReader.cs
change src/Parchwell.Scenarios/Contracts/ScenarioContracts.cs
change tests/Parchwell.Scenarios.Tests/ProducerSubjectDefinitionTests.cs
change docs/operations/scenario-contract.md
change tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json
change src/Parchwell.LoadGen/ProducerSubject/ProducerSubjectRun.cs
change tests/Parchwell.LoadGen.Tests/ProducerSubject/ProducerSubjectRunTests.cs
change docs/operations/k03-producer-subject.md
change src/Parchwell.Verifier/VerifyRun/ProducerSubject/ProducerSubjectJudgement.cs
change src/Parchwell.Verifier/Program.cs
change src/Parchwell.Verifier/Parchwell.Verifier.csproj
change tests/Parchwell.ArchitectureTests/CompiledArchitectureTests.cs
change docs/operations/verifier-contract.md
change tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py
change tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py
change tests/Parchwell.Verifier.Tests/Mutation/stryker-c5-config.json
change tests/Parchwell.Verifier.Tests/Mutation/c5-sizing-rows.json
change tests/Parchwell.Verifier.Tests/Mutation/test_c5_workflow.py
change tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py
change tests/Parchwell.Verifier.Tests/Mutation/layout/982_k03p_pertest_qualification.py
change .github/workflows/verifier-c5-mutation.yml
change docs/operations/verifier-mutation.md
change docs/operations/verifier-c5-sizing.md
change infra/scripts/phase/k03_producer_run.py
change infra/scripts/phase/k03_producer_smoke.py
change infra/scripts/phase/phase.py
change infra/scripts/phase/archive.py
change charts/parchwell/templates/_producer-subject.tpl
change charts/parchwell/templates/jobs.yaml
change charts/parchwell/values.yaml
change charts/parchwell/values.schema.json
change infra/scripts/phase/rehearsal.py
change tests/Parchwell.Verifier.Tests/Component/Rehearsal/VerifierRehearsalRole.cs
change infra/scripts/phase/tests/test_k03_producer_run.py
change infra/scripts/phase/tests/test_k03_producer_smoke.py
change infra/scripts/phase/tests/test_phase.py
change infra/scripts/phase/tests/test_workflow.py
change infra/scripts/phase/tests/test_rehearsal.py
change infra/scripts/phase/tests/test_archive_config.py
change infra/scripts/phase/tests/test_archive_pack.py
change infra/scripts/phase/tests/test_archive_consumer.py
change charts/parchwell/tests/test_producer_subject_chart.py
change charts/parchwell/tests/test_loadgen_host.py
change docs/operations/k03-producer-run.md
change docs/operations/chart-contract.md
change docs/operations/rehearsal.md
change docs/operations/k03-producer-smoke.md
change docs/operations/archive-smoke.md
change .github/workflows/scenario.yml
change infra/scripts/lifecycle/check-offline.sh
section docs/adr/ADR-024.md lines 1-49
section docs/adr/ADR-019.md lines 1-40
section docs/adr/ADR-014.md lines 1-23
section docs/adr/ADR-020.md lines 19-27
section docs/blueprint.md line 735
section docs/blueprint.md line 750
section docs/research/kubernetes-kafka-clients.md line 41
section src/Parchwell.Scenarios/Loading/ScenarioLoader.cs lines 24-65
section src/Parchwell.Scenarios/Loading/DefinitionReader.cs lines 18-75
section src/Parchwell.Scenarios/Loading/IdleObservationDefinitionReader.cs lines 1-87
section src/Parchwell.Kafka/Configuration/FrozenInventory.cs lines 1-34
section src/Parchwell.LoadGen/ProducerSubject/ProducerSubjectRun.cs lines 240-326
section src/Parchwell.LoadGen/ProducerSubject/ProducerSubjectOptions.cs lines 17-55
section src/Parchwell.Verifier/VerifyRun/IdleObservation/IdleObservationJudgeHost.cs lines 1-103
section src/Parchwell.Verifier/VerifyRun/IdleObservation/IdleObservationJudgeOptions.cs lines 1-185
section src/Parchwell.Verifier/VerifyRun/IdleObservation/IdleObservationJudgeHandler.cs lines 1-48
section src/Parchwell.Verifier/Common/Phase/PhasePaths.cs lines 1-24
section src/Parchwell.Verifier/Program.cs lines 44-57
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py lines 420-575
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py lines 1276-1285
section tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py lines 27-90
section infra/scripts/phase/k03_producer_smoke.py lines 38-90
section infra/scripts/phase/k03_producer_smoke.py lines 312-593
section infra/scripts/phase/phase.py lines 24-42
section infra/scripts/phase/phase.py lines 446-565
section infra/scripts/phase/phase.py lines 726-945
section infra/scripts/phase/phase.py lines 1709-1837
section infra/scripts/phase/phase.py lines 1879-1927
section infra/scripts/phase/archive.py lines 778-817
section infra/scripts/phase/archive.py lines 2057-2096
section infra/scripts/phase/archive.py lines 2185-2325
section infra/scripts/phase/archive.py lines 2441-2495
section charts/parchwell/templates/_idle-observation.tpl lines 128-247
section charts/parchwell/values.schema.json lines 978-1000
section infra/scripts/phase/rehearsal.py lines 30-60
section infra/scripts/phase/rehearsal.py lines 350-500
section infra/scripts/phase/rehearsal.py lines 897-930
section infra/scripts/phase/rehearsal.py lines 1003-1098
section .github/workflows/scenario.yml lines 1-100
section .github/workflows/scenario.yml lines 225-305
section .github/workflows/scenario.yml lines 529-720
section .github/workflows/scenario.yml lines 755-797
section infra/scripts/lifecycle/check-offline.sh lines 80-84
section infra/scripts/lifecycle/dispatch-state.py lines 19-19
section docs/operations/verifier-mutation.md lines 438-447
section docs/operations/verifier-mutation.md lines 843-856
section docs/operations/chart-contract.md lines 180-205
section docs/agents/factory-scenarios.md heading Evidence pack
section docs/agents/factory-planning.md lines 5-20
section docs/agents/factory-control.md heading Plan approval
section .github/workflows/dotnet-verification.yml lines 400-420
section docs/agents/factory.md heading Item lifecycle
section .github/workflows/scenario-rehearsal.yml lines 1-30
section .github/workflows/verifier-c5-sizing.yml lines 1-130
section .github/workflows/k03-producer-smoke.yml lines 183-300
section scripts/run-mutation-tests.py lines 1-40
section charts/parchwell/tests/check.sh lines 1-16
section charts/parchwell/tests/check-loadgen-host.sh lines 1-11
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py lines 815-828
section infra/scripts/lifecycle/lifecycle.sh lines 242-261
section Directory.Packages.props lines 9-9
section .github/CODEOWNERS lines 1-19
section results/K03/2026-12-22.md lines 1-40
```
