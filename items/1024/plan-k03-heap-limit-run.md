# k03-heap-limit-run contract-grade plan

Issue: [#1024](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1024). Parent: #911. Revision 2.
Base commit: `26be7fb475f863b16aa2fd5cb813e668a55c2aac`. Every repository citation is read at that commit unless another is named.

This plan turns the heap-limit trial into the scenario `K03-heap-limit`: five repeats with the default .NET heap limit and five with a 47 percent limit, in the same 512 MiB pod with the same 212 MiB queue. It has four pull requests and one Azure run. It publishes no result: the verdict pull request comes later, under its own plan.

"Producer run plan" means `items/982/plan-k03-producer-run.md` revision 2 at `ad5b12c0` on branch `claude/982-plan`. "Trial plan" means `items/1024/plan-k03-heap-cluster-trial.md` at `f5e0d30cf9d0b461668a54a4a27a5aa17c94d2a5` on this branch. "K04 plan" means `items/1023/plan-k04-run.md` at `5952237b6e7eb8ff89869ee4e27540baab8e709c`.

## 1. Goal and authority

Goal. After the four pull requests merge and mutation acceptance passes, one dispatch of `scenario.yml` with scenario `K03-heap-limit`, on a commit with a passing rehearsal, gives two phase candidates. Each holds five judged repeats, each with one ending or the reasons it is not counted.

The issue body's `Outcome`:

> A published result says, for a producer whose queue limit is sized to fit its pod, whether the default .NET heap limit still lets the pod be killed for memory, and whether a lowered heap limit prevents that.

The issue body's `Acceptance criteria`. The issue lists bullets; the numbers are this plan's.

> 1. The scenario run has two configurations that differ only in the GC heap hard limit: the default against a lowered value.
> 2. The producer creates a new payload for each message.
> 3. The pod memory limit, the queue limit, the lowered heap limit and the load were chosen from a trial run on our cluster, and Hari approved them and the expected outcome before the scenario run.
> 4. The trial run recorded whether garbage collections ran, and whether a managed out-of-memory error leaves a usable record.
> 5. The published result gives each repeat's ending, and keeps a managed out-of-memory error apart from a kill by the kernel.
> 6. The published result states that workstation against server GC was not tested.
> 7. docs/adr/ and docs/blueprint.md describe the test that runs, not the replaced K03-heap and K03-gcmode, before the scenario run is dispatched.
> 8. Each Azure dispatch, the trial included, followed a passing rehearsal of the same `main` commit, and the plan states what that rehearsal cannot show.

| Criterion | Where it is met |
|---|---|
| 1 | 4.1, 4.4 |
| 2 | 4.1. The worker starts for this scenario only with `PayloadMode` `new_per_message` (`ProducerSubjectOptions.cs` lines 131 to 139) |
| 3 | Section 2 for the trial; Hari's approval of this plan for the rest |
| 4 | Met by trial 1 and the evidence table ([result 8089886589](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1024#issuecomment-8089886589)) |
| 5, 6 | 4.2 and 4.3; the published part is the verdict pull request's |
| 7 | Merged pull request 1035; 4.7 narrows one phrase |
| 8 | 4.5 and section 9 |

Authority, in creation order:

1. [Decision 8064419682](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1024#issuecomment-8064419682), which adopts the #911 decisions it lists. This plan rests on 7680406943 (two configurations for each dispatch; the parts not tested are published), 7680537128 points 2 and 5 (the dedicated topic, the network policy), 7688749440 points 2, 4 and 5 (the `loadgen` identity, exit code 70, the validity rules) and [8064350959](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-8064350959) (the question, the design and the readings of the outcomes).
2. [Approval 8065016157](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1024#issuecomment-8065016157) points 1 and 2: the delivery-report setting stays at the baseline, and "survives" means that the producer reaches `Local_QueueFull` and also finishes its window.
3. [Decision 8066982221](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1024#issuecomment-8066982221), which A3 below follows in reading `not_applicable`.
4. [Decision 8071877889](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1024#issuecomment-8071877889): the trial on the cluster. Its stop rule does not apply, because one queue limit separated the settings.
5. [Approval 8072762034](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1024#issuecomment-8072762034) of the trial plan, with Hari's thumbs-up. Its rule C1 sends the numbers to this plan and keeps the numbers, the expected outcome and the run for Hari.

Evidence, not authority: result 8089886589 and [handoff 8073039250](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1024#issuecomment-8073039250). All nine `Predecessor PRs` are merged, and so are the trial plan's three pull requests (1035, 1036, 1037). The item approval is the `ready-for-agent` event on #911 by `haripraghash` at 2026-12-13T21:26:06Z.

This plan is reserved to Hari (docs/agents/factory-control.md "Plan approval", reserved items 2, 4 and 9). It names a run that uses `parchwell-scenarios`, so his approval needs his thumbs-up.

### 1a. Plan template

```
Item: K03 GC heap hard limit on a producer whose queue fits its pod (K03-heap-limit)
Hypothesis: H1, the default heap limit still gets the producer killed for memory. H2, a 47 percent heap limit lets the same producer survive. Recorded only: memory, GC, produce counts, client errors, broker counts.
Decision rules: 4.2, written into scenarios/K03-heap-limit/expected.yaml.
Configurations: C0 the runtime's default heap limit; C1 DOTNET_GCHeapHardLimitPercent=0x2F. Both: 512 MiB pod limit, queue.buffering.max.kbytes 217088, a new payload for each message.
Fault injected: the egress NetworkPolicy of K03-producer, for the repeat's pod only.
Measures: the phase candidate of 4.3.
Repeats: 5 per configuration.
Repeat timeline: below.
Harness changes needed: the scenario declaration (4.1), the judge (4.3), the run, chart, archive and rehearsal (4.4, 4.5), workflow admission (4.6).
Enforced checks: (1) the override policy and the loader's rules (4.1); (2) the judge's options and repeat checks (4.3); (3) the chart rule (4.4); (4) the rehearsal's count rule (4.5); (5) the K03H mutation rule (4.8).
Expected outcome file: scenarios/K03-heap-limit/expected.yaml (approved with this plan)
```

Repeat timeline. The bounds are the producer smoke's policy values (`infra/scripts/phase/k03_producer_smoke.py` `SUBJECT_BOUNDS` and the constants beside it). The times after `window_start` were measured in the cluster trial at 212 MiB. Both configurations have the same timeline until the kill.

- Before repeat 1, each phase waits 600 s for its new role grant (`k03_producer_run.py` line 35).
- The warm-up is delivered by 45 s. The policy is applied 60 s after the producer is first seen running, and is late after 120 s. The window opens 150 s after the warm-up's delivery and lasts 120 s.
- The queue is full 16.96 s into the window (3392 messages at 200 per second).
- C0: in the trial the journals ended 23.7 to 24.2 s into the window. C1: the window ends at 120 s, then the producer ends.
- No message reaches `message.timeout.ms` 300000 inside the window.
- The producer's lifetime limit is 600 s, the publisher's 840 s, the Job's deadline 900 s. One repeat takes at most 2370 s, and five 11850 s, inside the 12000 s phase budget.
- From one policy deletion to the next, the trial took 195.7 to 196.7 s for the default and 292.7 to 293.1 s for 47 percent.

## 2. The numbers and what the trial showed

Source: `k03-heap-cluster-trial.json` in artifact 17903954171 of [run 51916273839](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/51916273839), 2026-12-26. The zip's SHA-256, `c006ce70b0da2a4aaf5d939f4733fa3a54a33b1e76b883048f05b67f8aa2176d`, equals the digest GitHub lists. `items/1024/k03-heap-limit-estimates.py` on this branch prints the derived figures. The trial is a diagnostic and is never published as a result.

| Value | Choice | Basis |
|---|---|---|
| Pod memory limit | 512 MiB | Every trial used it, and K03-producer's lower limit is the same |
| Queue limit | 217088 KiB (212 MiB) | The only one of five limits that separated the two settings |
| Lowered heap limit | 47 percent, `0x2F` | The lowered case at that queue limit. It is 240.64 MiB, 28.64 MiB above the queue limit |
| Load | 65536 bytes, 200 per second, 120 s, `after_warmup` | The worker's fixed load, as in the trial |

- In all 5 default trials the producer was killed. In all 5 trials at 47 percent it survived.
- **The band is narrow.** One pair ran at each neighbour. At 208 MiB both settings survived. At 216 MiB the default was killed and the lowered setting ended in a managed out-of-memory error.
- **The margin is small.** In the surviving trials the greatest `memory_peak` was 496.3 to 500.6 MiB of 512.
- **The kill came after the queue was full**, 6.7 to 7.2 s later. The producer keeps offering messages, and it builds each payload before `Produce` refuses it (`ProducerSubjectRun.cs`, `Send` and `Payload`). So the garbage after the full queue comes from refused messages. A producer that slows down or stops on a full queue makes less garbage and was not tested (inference). The expected outcome says so.

## 3. Scope

Four pull requests, in this order. Each merges green on its own and is built after the one before it has merged. Sizes are estimates (2026-12-26), from the K03-producer pull requests 1006, 1007, 1014 and 1017 and the trial's 1036.

| PR | Files allowed to change | Size (estimate) | Merge |
|---|---|---|---|
| 1 `k03h-scenario` | new `scenarios/K03-heap-limit/scenario.yaml` and `expected.yaml`; `src/Parchwell.Kafka/Configuration/KafkaScenarioOverrideSetting.cs`; `src/Parchwell.Scenarios/Loading/ProducerSubjectDefinitionReader.cs`, `Loading/ScenarioLoader.cs`, `Contracts/ScenarioContracts.cs`; `tests/Parchwell.Kafka.Tests/Configuration/ScenarioOverrideMetadataTests.cs`, `tests/Parchwell.Scenarios.Tests/ProducerSubjectDefinitionTests.cs`; `docs/operations/scenario-contract.md`; `docs/adr/ADR-024.md`, `docs/adr/review-map.md`, `docs/blueprint.md`; `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`, only as `renew` writes it | 550 lines, 13 files | Hari |
| 2 `k03h-verifier` | `src/Parchwell.Verifier/VerifyRun/ProducerSubject/` (all five files); `src/Parchwell.Verifier/Parchwell.Verifier.csproj` (one `Content` line); `tests/Parchwell.Verifier.Tests/ProducerSubject/`; under `tests/Parchwell.Verifier.Tests/Mutation/`: `c5_runtime.py`, `test_c5_runtime.py`, `c5-sizing-rows.json` (added at S, removed in the next commit), `c5-runtime-qualification.json`, new `layout/1024_k03h_pertest_qualification.py`; `scripts/run-mutation-tests.py` (`SLOW_FIRST` gains new checker test classes); `docs/operations/verifier-contract.md`, `verifier-mutation.md`, `verifier-c5-sizing.md` | 1500 lines, about 18 files | Hari |
| 3 `k03h-run` | `infra/scripts/phase/k03_producer_run.py`, `k03_producer_smoke.py` (`RUN_PATTERN` only), `phase.py`, `archive.py`, `rehearsal.py`; `infra/scripts/phase/tests/` `test_k03_producer_run.py`, `test_k03_producer_smoke.py`, `test_phase.py`, `test_archive_config.py`, `test_archive_consumer.py`, `test_rehearsal.py`; `charts/parchwell/values.schema.json`, `templates/jobs.yaml`, `templates/_producer-subject.tpl`, `tests/test_producer_subject_chart.py`, `tests/test_loadgen_host.py`; `docs/operations/k03-producer-run.md`, `k03-producer-subject.md`, `k03-heap-cluster-trial.md`, `chart-contract.md`, `rehearsal.md`, `archive-smoke.md` | 750 lines, 22 files | Agent, under the merge rule |
| 4 `k03h-dispatch` | `.github/workflows/scenario.yml`; `infra/scripts/lifecycle/check-offline.sh`; `infra/scripts/phase/tests/test_workflow.py`; `docs/operations/k03-producer-run.md`, `rehearsal.md` | 110 lines, 5 files | Hari |

Must not change in any of them: `scenarios/K03/`, `scenarios/K03-producer/`, `scenarios/profiles/`, `results/`, `README.md`, `src/Parchwell.LoadGen/`, `src/Parchwell.Enrichment/`, `infra/persistent/`, `infra/ephemeral/`, `infra/cluster/`, `infra/scripts/phase/k03_heap_trial.py`, `infra/scripts/phase/k03_heap_cluster_trial.py`, `tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py`, `tests/Parchwell.Verifier.Tests/Mutation/stryker-c5-config.json`, and every workflow but `scenario.yml`.

**The K04 work of #1023 changes several of the same files at the same time.** Its open pull request 1039 admits `K04` to `scenario.yml`, and its third pull request changes the mutation rule. Where a list, condition or count in this plan has gained another entry on `main`, `K03-heap-limit` goes after it and before `probe-batch`, each count follows, and nothing else changes. 4.8 states the order of the two verifier pull requests.

## 4. External contracts

### 4.1 The scenario (`k03h-scenario`, enforced check 1)

`K03-heap-limit` is a harness name for K03, as `K03-producer` is, not a new inventory item. `scenarios/K03-heap-limit/scenario.yaml`:

```yaml
schema_version: 1
id: K03-heap-limit
baseline: Parchwell.Kafka
roles:
  - LoadGenProducer
profile: profiles/k03-producer.yaml

configurations:
  C0:
    LoadGenProducer:
      queue.buffering.max.kbytes: 217088
  C1:
    LoadGenProducer:
      queue.buffering.max.kbytes: 217088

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
  payload_mode: new_per_message
  configurations:
    C0: {memory_limit_mib: 512}
    C1: {memory_limit_mib: 512, heap_limit_percent: 47}
```

- A configuration with no `heap_limit_percent` runs the runtime's default, and its pod has no GC variable.
- The profile is K03-producer's, because the load is the same.
- The override policy gains one entry at its end: `queue.buffering.max.kbytes`, an integer from 1 to 2147483647 (the native range, S1), for `LoadGenProducer`, inventory `K03`.
- `ScenarioLoader` admits a requested ID that `FrozenInventory` contains, or that is exactly `K03-producer` or `K03-heap-limit`. Any other fails with `unknown_inventory_id` before a file is opened. The frozen inventory does not change.
- The closed rules and codes of docs/operations/scenario-contract.md "Producer subject declaration" apply to both scenarios. The literals are reader constants chosen by the requested ID. For `K03-heap-limit` they are the values above, and both configurations have exactly the one override above. `K03-producer` still refuses `payload_mode`, `heap_limit_percent` and every override.

### 4.2 `scenarios/K03-heap-limit/expected.yaml` (Q1)

```yaml
schema_version: 1
id: K03-heap-limit
subject: >-
  A .NET container with a memory limit gets a garbage collector (GC) heap
  hard limit of 75 percent of that limit by default. librdkafka keeps its
  own copy of each queued message outside that heap. So a producer whose
  queue is small enough to fit in its pod can still pass the pod's limit,
  when garbage grows the heap beside a full queue. K03-heap-limit asks
  whether that gets the pod killed for memory while delivery to Event Hubs
  is stalled, and whether a lower heap hard limit prevents it.

assessment_rules:
  counted_repeats: complete_valid only
  repeats_per_configuration: 5
  replacements: 0
  evidence: >-
    The phase candidate's repeats (docs/operations/verifier-contract.md,
    "Producer-subject judgement"): status, reasons, ending, produce, memory,
    registration, client_errors and broker_count.
  heap_limit: >-
    C0 runs the runtime's default heap hard limit, 75 percent of the
    container's limit. C1 sets DOTNET_GCHeapHardLimitPercent to 0x2F, 47
    percent. Nothing else differs.
  fixed_limits: >-
    In both configurations the producer container's memory limit is 512 MiB
    and queue.buffering.max.kbytes is 217088, which is 212 MiB.
  endings: >-
    The first that holds. oom_killed: the producer container ended
    OOMKilled. managed_oom: it exited with code 70, after a managed
    out-of-memory error. survived: the journal holds a Local_QueueFull
    rejection and the producer finished its window. queue_not_full: the
    producer finished its window with no such rejection.
  load: >-
    One producer offers 200 messages of 65536 bytes per second for 120 s, to
    a topic of its own, with a new payload array for each message. 3392
    messages reach the queue limit, after 16.96 s. The producer keeps
    offering messages after that, and builds each payload before the client
    refuses it.
  stall: >-
    A network policy blocks the producer pod's traffic to the Event Hubs
    private endpoint after one warm-up message is delivered and before the
    load starts. A repeat in which any message of the load is delivered is
    invalid.
  bounds_policy: >-
    The limits were chosen from cluster trial run 51916273839, and the rate,
    payload, window and delays from smoke run 51425270495. They are policy
    values, not measurements.

configurations:
  both:
    H1_default_is_killed:
      question: >-
        With a queue limit that fits the pod, is the producer with the
        default heap limit killed for memory?
      holds_when: >-
        All 5 repeats of C0 and of C1 are counted, and at least one C0 ending
        is oom_killed.
      contradicted_when: >-
        All 5 repeats of C0 and of C1 are counted, and every C0 ending is
        survived.
      otherwise: inconclusive
    H2_lowered_limit_survives:
      question: >-
        Does the same producer survive with a heap limit of 47 percent?
      holds_when: >-
        All 5 repeats of C0 and of C1 are counted, every C0 ending is
        oom_killed, and every C1 ending is survived.
      contradicted_when: >-
        H1 holds, and at least one C1 ending is oom_killed or managed_oom.
      not_decided_when: >-
        H1 is contradicted, because there is then no kill to prevent.
      otherwise: inconclusive
    memory:
      mode: recorded_only
      value: >-
        Per repeat, the last and largest sampled memory values and the
        accepted message count.
    gc_heap:
      mode: recorded_only
      value: >-
        Per repeat, the heap limit the runtime reports, gc_total_memory_bytes,
        the three collection counts, and the heap size and committed bytes of
        the last collection.
    queue_full:
      mode: recorded_only
      value: >-
        Per repeat, the time of the first Local_QueueFull rejection and the
        number of rejections.
    client_errors:
      mode: recorded_only
      value: Per repeat, the count of client_error records by error code.
    broker_count:
      mode: recorded_only
      value: Per repeat, broker_count.maximum.

readings:
  mixed_c0: >-
    The default heap limit still lets the pod be killed, but not in every
    repeat. If every C1 repeat survived, the run does not show that the
    lowered limit was the reason, so H2 is inconclusive.
  killed_and_survived: >-
    Capping the queue was not enough for this load, and the lowered heap
    limit prevented the kill.
  survived_and_survived: Capping the queue was enough for this load.
  killed_and_killed: The lowered heap limit did not protect the pod.
  managed_oom_in_c1: >-
    The lowered heap limit was too low for this load. The kernel did not kill
    the container, but the producer still ended.

verdict:
  confirmed_when: H1 and H2 hold.
  contradicted_when: H1 is contradicted, or H2 is contradicted.
  untestable_when: never
  no_verdict_when: >-
    Neither of the two rules above holds: fewer than 5 repeats of a
    configuration are counted, or C0 was killed in some repeats only while no
    C1 repeat was killed or ended managed_oom, or an ending leaves a
    hypothesis inconclusive. The run is investigated, and Hari decides what
    is published.
  trial_runs: never published as a result; they give no verdict.
  separate_lines: >-
    Each hypothesis has its own line with the count of each ending in C0 and
    C1. The recorded_only values are published on their own lines and do not
    change the verdict.
  text_must_state:
    - The limits, the endings, the load, the stall and the bounds policy in assessment_rules.
    - >-
      The hypotheses were written after cluster trial run 51916273839 had
      shown these endings with these numbers.
    - >-
      The finding holds for these numbers only and is not a rule for sizing a
      heap limit. In that trial, one pair at a queue limit of 208 MiB survived
      with both settings, and one pair at 216 MiB ended in a kill with the
      default and a managed out-of-memory error with the lowered limit.
    - >-
      A managed out-of-memory error is a different ending from a kill by the
      kernel, and is counted apart.
    - >-
      An OOMKilled ending shows that the kernel killed the producer's
      container, not which allocation caused it. That garbage beside the full
      queue caused it is inference.
    - >-
      The producer kept offering messages after its queue was full, and each
      refused message had its own payload. A producer that slows down or stops
      on a full queue was not tested.
    - >-
      Each queued message is held twice, once by librdkafka and once by the
      .NET client, because dotnet.producer.delivery.report.fields is at its
      baseline.
    - >-
      Sampled memory maxima are lower bounds, because the producer samples
      once per second.
    - >-
      The two configurations ran in separate jobs, one after the other, each
      with its own ephemeral environment.
    - >-
      Not tested: workstation against server GC; heap limits other than the
      default and 47 percent; the absolute DOTNET_GCHeapHardLimit form; other
      pod memory limits, queue limits, payload sizes and rates; a producer
      that reuses its payload; a stall caused by broker throttling instead of
      a network block; and which thread's allocation caused a kill.
    - The workload is synthetic.

sources:
  - https://learn.microsoft.com/en-us/dotnet/core/runtime-config/garbage-collector
  - https://github.com/confluentinc/librdkafka/blob/v2.16.0/CONFIGURATION.md
  - https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_int.h
  - https://github.com/confluentinc/confluent-kafka-dotnet/blob/v2.16.0/src/Confluent.Kafka/Producer.cs
  - https://github.com/confluentinc/confluent-kafka-dotnet/blob/v2.16.0/src/Confluent.Kafka/Impl/SafeKafkaHandle.cs
  - https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/
  - https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/51916273839
```

The verdict rules exclude each other: H2 holds or is contradicted only when H1 holds. With all 10 repeats counted, and endings of `oom_killed`, `managed_oom` or `survived` only:

| C0 | C1 | H1 | H2 | Verdict |
|---|---|---|---|---|
| killed 5 of 5 | survived 5 of 5 | holds | holds | confirmed |
| killed at least once | killed or `managed_oom` at least once | holds | contradicted | contradicted |
| killed 1 to 4 times | survived 5 of 5 | holds | inconclusive | no verdict; goes to Hari |
| survived 5 of 5 | any | contradicted | not decided | contradicted |
| never killed, `managed_oom` at least once | any | inconclusive | inconclusive | no verdict; goes to Hari |

### 4.3 The judge (`k03h-verifier`, enforced check 2)

- `ProducerSubjectJudge__ScenarioId` accepts `K03-producer` or `K03-heap-limit`. `Telemetry__ScenarioId` is the same value. No setting is added.
- The packaged scenario gives the expected values: the memory limit, the client settings with the override, and the heap percent.
- `configuration_mismatch` compares `gc_environment` with the scenario. It must be empty when the configuration has no `heap_limit_percent`. Otherwise it must hold exactly `DOTNET_GCHeapHardLimitPercent` with the value `0x` and two uppercase hexadecimal digits, `0x2F` for 47. `gc_total_available_memory_bytes` stays recorded only (ADR-024, "Configuration fidelity").
- No other reason changes, and neither do their order and the statuses.
- For `K03-heap-limit`, a `complete_valid` repeat has the first of these endings that holds:

| Ending | Holds when |
|---|---|
| `oom_killed` | the producer container ended with reason `OOMKilled` |
| `managed_oom` | it ended with exit code 70 |
| `survived` | a `synchronous_rejection` record has `Local_QueueFull`, and the journal has `producer_end` |
| `queue_not_full` | the journal has `producer_end` |

- The scenario ID in the judge's options selects the ending table, never the journal. `K03-producer` keeps its table.
- The candidate of `K03-heap-limit` has one more key after `memory_limit_mib`: `heap_limit`, an object with exactly `queue_limit_kbytes` (217088) and `percent` (null in C0, 47 in C1). The candidate of `K03-producer` does not have the key, and stays byte for byte as it is.
- `docs/operations/verifier-contract.md` "Producer-subject judgement" states all of this.

### 4.4 The run, the chart and the archive (`k03h-run`, enforced check 3)

- `SCENARIOS["K03-heap-limit"]` becomes `{"C0": "C0", "C1": "C1"}`. `run-repeats` sends it to `k03_producer_run.py`, as it does `K03-producer`, with the same sequence, grant wait, budget, records and cleanup.
- That module gets its chart values from a table keyed by scenario and configuration. For `K03-heap-limit` they are `memory_limit_mib` 512, `stall_mode` `after_warmup`, `queue_limit_kbytes` 217088, and `heap_limit_percent` null in C0 and 47 in C1. A test compares the table with both `scenario.yaml` files.
- The run ID is `k03-heap-limit-<run id>-<attempt>`: 28 characters for an 11-digit run ID, against the limit of 29. `RUN_PATTERN` becomes `k03(?:p|h|-producer|-heap-limit)-[0-9]+-[0-9]+`.
- `Phase.values` adds `runtime.producer_subject_repeats` for mode `judge` of either scenario.
- Chart: `K03-heap-limit` with mode `judge`, no `repeat` and `producer_subject_repeats` renders the K03-producer judge Job with its own scenario ID. Mode `producer-subject` renders as today, and `repeat` still goes to 31 for the trial. Every existing case renders byte for byte as before.
- Archive: `manifest_run` admits `K03-heap-limit` for C0 and C1 with the prefix `k03-heap-limit`. Its units and objects are those of `K03-producer`.

### 4.5 The rehearsal (`k03h-run`, enforced check 4)

- `K03-heap-limit` is rehearsed as `K03-producer` is: C0 and C1, each with repeat 1 through the run module and then the phase judge.
- A configuration is `counted` when repeat 1 is `complete_valid`, `produce.first_queue_full_ms` is not null, and the ending is `oom_killed` for C0 and `survived` for C1. Otherwise it is `not_counted` with the repeat's reasons and ending. A repeat with a null `first_queue_full_ms` adds the reason `queue_never_full`.
- The scripted kill stays as it is: 20 s after `window_start`, and only for a producer with no `DOTNET_GCHeapHardLimitPercent`. The queue is full after 16.96 s.
- The trial's rehearsal path, `rehearse_heap_limit` and `HEAP_QUEUE_MIB`, is removed. The trial's module, workflow and commands stay. No further trial run is approved.

It cannot show: a real memory limit, the kernel's kill or the publisher's survival of it; whether a lowered heap limit changes anything; a managed out-of-memory error or its exit code in a pod; the heap limit that the runtime computes in the pod; whether Cilium enforces the policy; Entra ID, DNS or Blob access; the role grants or the wait for them; or five repeats in a row. docs/operations/rehearsal.md says so. It is never evidence about K03.

### 4.6 Workflow admission (`k03h-dispatch`)

In `.github/workflows/scenario.yml`, and nothing else in it:

- The `scenario` options gain `K03-heap-limit`.
- Every condition, artifact name and `case` pattern that names `K03-producer` also names `K03-heap-limit`, with the artifact prefix `k03-heap-limit`. So it runs C0 in job `probe` and C1 in job `full-C3`, and skips `full-C0`.
- `TF_VAR_k03_producer_topic_enabled` becomes `${{ (inputs.scenario == 'K03-producer' || inputs.scenario == 'K03-heap-limit') && 'true' || 'false' }}` in the same two jobs.
- In job `full-C3`, step `tools` and step `leftover_credentials` admit both scenarios. In the second, the two names stand in parentheses.
- `PARCHWELL_RUN_ID` of step `leftover_policies` becomes `${{ inputs.scenario == 'K03-heap-limit' && 'k03-heap-limit' || 'k03-producer' }}-${{ github.run_id }}-${{ github.run_attempt }}`.

The trigger stays `workflow_dispatch` only. `check-offline.sh` line 87 gains the option. `REHEARSAL_GATED` already names the scenario (`phase.py` line 1908), so the existing gate step applies.

### 4.7 ADR and blueprint wording (`k03h-scenario`, Q2)

In `docs/adr/ADR-024.md` line 5 and in the K03 note of `docs/blueprint.md` line 752, one phrase changes. It occurs once in each file (checked by script).

- Old: `at which the two heap settings end differently in every repeat`
- New: `at which the default setting is killed and the lowered setting survives in every repeat`

The row of record 024 in `docs/adr/review-map.md` gets the version that `git hash-object` prints, after the implementer checks the record's links as that file asks. ADR-024 already leaves the values and the endings to this item plan (lines 18 and 27).

### 4.8 Mutation route (`k03h-verifier`, enforced check 5, Q5)

`ProducerSubjectJudgement.cs` is a mutation target, so its new text needs a new measurement. The route is that of the producer run plan 3C.6, as `c5_runtime.py` lines 473 to 598 hold it, with these values:

- Every predicate of 4.3 stays in that file. No target, cut, matrix row or Stryker setting is added.
- A new rule K03H (`K03H_S`, `K03H_RECEIPTS`, `K03H_SHARED_PINS`, `K03H_LIMIT_SECONDS` 4500, `K03H_TARGET_PATHS`) has the checks of the rule it replaces. At a head that descends from `K03H_S` it replaces every earlier rule of this form.
- The sizing rows are the shards of the newest such rule on `main` when S is taken: the 19 of `K03P_RECEIPTS`, or the 20 of the K04 plan once its verifier pull request has merged.
- **Order.** Only one rule can apply to a head. So the verifier pull requests of this plan and of the K04 plan run one after the other. The second takes its S from a `main` that holds the first. WHEN the K04 one is at or past its own S and not merged, THEN `k03h-verifier` waits for it. The control session orders them.
- **An exception to a stop rule.** docs/agents/factory-scenarios.md "Cohort source pins" says of the `test_c5_*.py` run at S: "A failure stops the step." At S, tests of the qualification can fail only because the measurement does not exist yet. So this plan asks for the exception that Hari granted the producer run plan ([approval 8022289826](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/982#issuecomment-8022289826) point 8), for run 1 of this plan only (Q5). Run 1 may start when every failing test of `test_c5_*.py` is in a K02, K03, K03P, K04 or K03H rule class or in `PerTestSingleWorkflowTests` and reports that stale or missing measurement. Any other failure stops the step, as that rule says.
- WHEN a receipt is above 4500 s, or the rule needs a change to `c5_runtime.py` outside the rules of this form and their tests, THEN the implementer stops.

`k03h-scenario` changes shared mutation inputs and no target. WHEN A3 reports only shared inputs there, THEN the implementer runs `renew` once, with the basis `K03-heap-limit scenario (issue 1024): shared inputs only; no verifier target changes.`

## 5. Requirements

`k03h-scenario`:

- N1. WHEN the loader reads 4.1, THEN the definition holds its values, and the resolver gives `queue.buffering.max.kbytes` 217088 in both configurations and the baseline for every other setting.
- N2. WHEN a rule of 4.1 is broken, THEN its code is raised at the path of the wrong node. WHEN an unknown ID is requested, THEN no file is opened.
- N3. `expected.yaml` equals the block of 4.2 byte for byte.
- N4. `K03-producer` loads as before, and refuses what only `K03-heap-limit` may declare.
- N5. WHEN 4.7 is applied, THEN the old phrase is in neither file, and `scripts/adr-reading.py` finds record 024 checked.

`k03h-verifier`:

- G1. WHEN the judge starts with another scenario ID, THEN it exits non-zero and writes nothing.
- G2. WHEN the registered GC variables are not exactly the configuration's, THEN the repeat has `configuration_mismatch`.
- G3. WHEN a repeat is `complete_valid`, THEN it has exactly one ending of its scenario's table.
- G4. WHEN the judge finishes, THEN the candidate has the shape of 4.3, and the K03-producer candidate is unchanged.
- G5. WHEN the mutation check runs at the head, THEN it reports `qualified`.

`k03h-run`:

- U1. WHEN `run-repeats` runs, THEN five repeats follow the K03-producer sequence with the values of 4.4.
- U2. WHEN a repeat ends on any path, THEN its policy is deleted and confirmed, or no later repeat starts. WHEN `delete-workload` or `cleanup` runs, THEN it accepts the run ID of 4.4.
- U3. WHEN the chart renders the judge Job, THEN it follows 4.4. WHEN a value belongs to another mode, THEN the render fails.
- U4. WHEN a phase is archived, THEN its units and objects are those of 4.4.
- U5. WHEN the scenario is rehearsed, THEN the count follows 4.5, and `K03-producer` behaves as before.

`k03h-dispatch`:

- W1. WHEN `scenario.yml` is compared with the commit before it, THEN it differs only as 4.6 lists.
- W2. WHEN the C0 job gives no image digests, THEN `full-C3` deletes this scenario's policies before it stops the cluster. WHEN that fails, THEN the cluster is still stopped.

## 6. Invariants and safety rules

- No pull request dispatches a workflow, applies infrastructure or holds Azure credentials.
- No identity, role, network or Terraform change. The producer sends only to the existing topic `k03-producer`, under the grant that exists while the run's environment exists.
- C0 and C1 differ only in `DOTNET_GCHeapHardLimitPercent`.
- The hypotheses, limits and rules are fixed before the run. A result that differs from them is a finding. The trial's endings are never counted.
- One ephemeral environment, the always-run destroy and stop, and the `parchwell-ephemeral` concurrency group are inherited unchanged.
- `K03-producer` and its published result do not change.
- Standing fixture rule. When an existing test's fixture is rejected by a check this plan adds or tightens, the implementer does exactly one of: (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce. It never permits removing a case, loosening an assertion or changing a check. A test that pins a list this plan extends gains the new entry. The `test_s9_*` tests of `test_rehearsal.py` are replaced by U5's, because 4.5 removes the path they run. The implementation notes list each change with the check that forces it ([#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567) point 2).

## 7. Test map

| Requirement | Test and literal values |
|---|---|
| N1 | `ProducerSubjectDefinitionTests`: the committed file gives 512 and 512, no percent in C0 and 47 in C1, `new_per_message`. The resolved settings of C0 and C1 are equal, and differ from the baseline only in 217088 against 1048576. `ScenarioOverrideMetadataTests`: the entry count rises by one, and the last entry is `queue.buffering.max.kbytes`, 1 to 2147483647, `LoadGenProducer`, `K03` |
| N2 | `producer_subject_literal`: limit 511 or 513, percent 46 or 48, `payload_mode` `reused`, `late_delivery_ms` 1. `producer_subject_shape`: percent in C0, no percent in C1, no `payload_mode`, `"47"`. `producer_subject_experiment`: queue 217087, 217089 or 1048576 in one configuration, a missing override, a second override, `repeats` 6. `unknown_inventory_id`, with no file opened: `K03-heap`, `k03-heap-limit`, `K03-Heap-Limit`, `K03-heap-limit ` |
| N3 | The SHA-256 of the committed file equals that of the 4.2 block at the approved commit |
| N4 | In `K03-producer`: `payload_mode` and `heap_limit_percent` give `producer_subject_shape`; the queue override gives `producer_subject_experiment`; the existing cases stay |
| N5 | `test_review_reading.py` `test_table_is_valid` and `test_each_sentence_stands_in_its_record`, unchanged, and A4 |
| G1 | `ScenarioId` `K03`, `K03-heap` and `k03-heap-limit` refused; both harness names accepted |
| G2 | C0: `{}` valid, `0x2F` mismatch. C1: `0x2F` valid; `{}`, `0x2f`, `2F`, `0x30`, and `0x2F` with `DOTNET_gcServer` beside it, mismatch. `K03-producer`: `0x2F` mismatch. `queue.buffering.max.kbytes` 217087 and 1048576 mismatch. `gc_total_available_memory_bytes` 1 stays valid |
| G3 | `OOMKilled` with a full queue, and without one: `oom_killed`. Exit code 70 with a full queue, and without the managed record: `managed_oom`. Exit code 0, a full queue and `producer_end`: `survived`. Exit code 0 with no rejection, and with only another code: `queue_not_full`. `OOMKilled` with a torn last line: valid. Exit code 70 with a torn last line: `journal_invalid`. Each of the first two journals under `K03-producer` keeps that scenario's ending |
| G4 | The closed key sets of both scenarios; `heap_limit` `{"queue_limit_kbytes":217088,"percent":null}` in C0 and `47` in C1; two journals with the trial's figures (3392 accepted and 1348 rejections, first at 16960 ms, `OOMKilled`; 3392 accepted and 20608 rejections, first at 16961 ms, exit code 0) give those counts |
| G5 | The K03H rule's tests mirror the K03P rule's: a receipt of 4500 s accepted and 4500.001 s refused; one changed byte in a pinned file refused; a record that names the replaced rule's S refused at a descendant of `K03H_S` |
| U1 | `test_k03_producer_run.py`: the table equals both `scenario.yaml` files; Job names `-c0-r1-producer-subject` to `-c0-r5-producer-subject`; the exact chart values of each configuration; the C1 command order equals that of `K03-producer`; at 599 s after the permission checks no repeat has started, and at 600 s the first starts |
| U2 | A failure injected at each step still deletes the policy; an unconfirmed deletion leaves the later repeats `not_attempted`. `k03-heap-limit-1-1`, `k03h-1-1`, `k03p-1-1` and `k03-producer-1-1` accepted; `k03-heap-1-1` refused |
| U3 | `test_producer_subject_chart.py`: the judge Job of both phases differs from K03-producer's only in names and scenario ID; the refusal of a well-formed `K03-heap-limit` judge Job in `heap_refusals` (lines 82 to 84) becomes an accepted case for C0 and C1, and every other refusal there stays; refused: judge with `repeat`, judge with `producer_subject`, judge without the evidence, the evidence with mode `producer-subject`; `repeat` 31 accepted and 32 refused. `test_loadgen_host.py`: the built worker accepts both rendered configurations |
| U4 | Prefix `k03-heap-limit` accepted, `k03-producer` and `k03h` refused; phase `probe` refused; four ledger objects for each started repeat |
| U5 | `test_rehearsal.py`, with stand-in hosts: both configurations `counted`; a killed C1, a surviving C0 and a wrong queue setting each `not_counted`; no full queue gives `queue_never_full`; `phases('K03-heap-limit')` is `['C0', 'C1']`; `rehearse_heap_limit` is gone. `test_phase.py`: the `SCENARIOS` value |
| W1 | `test_workflow.py`: each list and expression with the new entry; the Terraform variable `true` for both scenarios and `false` for K03, in exactly the two jobs; one trigger; the workflow's hash in `BASE_WORKFLOWS` and one clause in the comment above it |
| W2 | `test_workflow.py`: the condition of `leftover_credentials` for both scenarios and for K03, with `credentials` `success`, `failure` and `skipped`; the run ID expression literally; the `stop` condition unchanged |

## 8. Deployment assumptions

Live facts, read on 2026-12-26 from this repository's records:

| Fact | Read |
|---|---|
| With these numbers, the pod reported `OOMKilled` and 137 in 5 of 5 default trials, and exit code 0 in 5 of 5 lowered trials. The publisher ended with exit code 0 each time | Artifact 17903954171 of run 51916273839 (2026-12-26). Under load, on a connection opened before the block |
| The runtime applies the percent to the container's limit: 252329328 bytes at `0x2F`, 402653184 by default | The same file, `registration`. Read at each producer's start |
| A managed out-of-memory error ends with exit code 70 and leaves its record | The same file, trial 1 |
| The policy stalls an open, idle connection, and is applied 65 to 67 s after the start | The same file: no window message was delivered in any trial |
| The workflow identity may create, get and delete network policies | The same file, `permissions` |
| The judge, the archive and the two phase jobs of a producer-subject scenario work on the cluster | Scenario run 51756467980 (2026-12-25), jobs `probe` and `full-C3` succeeded |
| The jobs run on runner label `gh-linux` | The same run's job records |

The .NET runtime cannot drift between the trial and the run: the load generator's base image is pinned by digest (`Parchwell.LoadGen.csproj` line 8). The worker's own code does not change (section 3).

Assumptions that no test or read covers. Open question 3 asks Hari to accept each by name.

- R1. The endings repeat. The band is less than 8 MiB wide, from one pair at each neighbour. If an ending differs, the rules of 4.2 say what is published. Evidence: 5 of 5 pairs, under load, on one node.
- R2. The node behaves as in the trial. The trial ran its pairs alternately on one node. The scenario runs C0 and then C1, in two jobs each with a new environment. The repository sets no node image version (`infra/cluster/aks.tf`), so a new node image could move the kernel's memory accounting (inference). The evidence is the trial's, taken under load.
- R3. The send grant is effective 600 s after the repeats step starts. It was in runs 51756467980 and 51916273839, on a fresh, idle connection. If not, repeat 1 is invalid and the run gives no verdict.
- R4. The runner of the C1 job is not lost while a policy exists. If it is, the policy can remain until the next run resets the namespace. It selects only that run's pod. Hari accepted the same risk for `K03-producer` (docs/operations/k03-producer-run.md, "Dispatch").

## 9. Acceptance commands and runs

- A1 (PR 1 and 2): `./scripts/verify-dotnet.sh --tier fast`. Evidence: exit 0.
- A2 (PR 1): a script compares the SHA-256 of the two scenario files with the blocks of 4.1 and 4.2 at the approved commit. Evidence: two equal pairs.
- A3 (all): `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --base $(git merge-base origin/main HEAD) --head HEAD --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`. Evidence: `qualified`, or `not_applicable` with empty `reasons`. 4.8 states the one `renew`.
- A4 (PR 1): `git grep -n 'end differently in every repeat' -- docs/adr docs/blueprint.md`, evidence: no line; and `python3 -I -m unittest discover -s scripts/tests -p test_review_reading.py`, evidence: all pass.
- A5 (PR 2): `python3 -B scripts/run-mutation-tests.py --start-dir tests/Parchwell.Verifier.Tests/Mutation --pattern 'test_c5_*.py'` on a clean full-history checkout. Evidence: all pass at the final head.
- A6 (PR 3 and 4): `python3 -m unittest discover -s infra/scripts/phase/tests`, `python3 -m unittest discover -s infra/scripts/tests`, `bash charts/parchwell/tests/check.sh`, `bash charts/parchwell/tests/check-loadgen-host.sh` and `bash infra/scripts/lifecycle/check-offline.sh`. Evidence: all pass.
- A7 (PR 3): one local rehearsal, `PARCHWELL_SCENARIO=K03-heap-limit python3 infra/scripts/phase/phase.py rehearse`, on Linux with Docker. Evidence: result `pass`. Without Docker, the implementation notes say so, and run 3 is the evidence.
- A8 (all): `npm run check:docs` and the required checks of each pull request.

Runs. Each is dispatched by the control session on `main` and recorded in a `## Control action` with its link.

| | Run | When | Cap | Exhaustion action |
|---|---|---|---|---|
| 1 | `verifier-c5-sizing.yml` with `source_sha` `K03H_S`. No Azure | After the `k03h-verifier` implementer hands off at S | 2; the second only after a commit fixed the first one's failure | push -wip and hand off to the next session |
| 2 | `verifier-c5-mutation.yml`, `suite: fast`. No Azure | After `k03h-verifier` merges | 1; failed jobs re-run at most four times, for lost shards only | open a fix issue and hand off to Hari; no run 4 |
| 3 | `scenario-rehearsal.yml`, `scenario` `K03-heap-limit`. No Azure | After all four merge | 2 | hand off to Hari with both links |
| 4 | `scenario.yml`, `scenario` `K03-heap-limit`, every other input at its default. Uses `parchwell-scenarios` | On a commit with a passing run 3, when a passing full mutation run covers every mutation input on it, and while no other dispatch uses the ephemeral environment | 1 | no second dispatch; hand off to Hari with the evidence |
| 5 | `verifier-c5-mutation.yml`, `suite: full`, then `c5_equivalence.py prove`. No Azure | Before the verdict pull request | 1 | hand off to Hari; no publication |

A passing full run that the K04 work makes on a later commit serves as run 2 or run 5 when it covers these changes. A full run is needed, not a scoped one, because pull request 2 changes a `.csproj` file.

Expected time of run 4: about 1.6 h for the two jobs, and about 1.9 h with the wait between them (estimate, 2026-12-26, from the job times of run 51756467980 and the trial's repeat times, by the estimates script). No cost in money is given, because none was measured.

### Plan-check questions

- (a) The mutants of the changed target are unknown until run 1; the receipt limit of 4500 s and the cap of 2 bound it. Everything else is fixed: 10 repeats, 19 or 20 sizing rows, and the caps above.
- (b) Stricter than the authority: a verdict needs all 10 repeats counted; a default that is killed in only 1 to 4 repeats, with every lowered repeat surviving, gives no verdict, although it answers the issue's first question with yes (Q1); "prevents" is read as "survives", so a managed out-of-memory error in C1 contradicts H2, although the kernel did not kill the container. Decision 8064350959 point 5 reads that ending as "the limit was too low", and the reading is published. One stop rule is relaxed by name, for run 1 only (4.8, Q5). Broader: none. The control session asked for the narrow band in the expected outcome and for the wording of 4.7; both are open questions.
- (c) Each pull request needs the ones before it. The worker, its journal and the trial steps are on `main` and ran on the cluster. The rest is R1 to R4.
- (d) Routes, read at the base commit:
  1. Gate G3, `scripts/mutation-gate-inputs.py` (`.github/workflows/dotnet-verification.yml` lines 203 to 213 and 251 to 261), rejects lowered thresholds, removed or excluded targets and changed settings; this plan makes none. The same workflow runs the .NET, script, chart and offline checks (lines 84, 420, 428, 432). Its build-file gate (line 179) rejects the `Content` line, and its test gates (lines 265 and 269) reject changed assertions, until Hari's approving review; each is run through `gate-route.py`. Hari merges pull requests 1, 2 and 4 anyway. Pull request 3 waits for his review if a gate reports `ROUTED-TO-HARI`.
  2. The loader rejects the ID today (`ScenarioLoader.cs` line 35); 4.1 and N2 change that. The resolver accepts an integer override without an item check (`ScenarioResolver.cs` lines 194 to 214).
  3. The judge rejects the ID, a GC variable and the endings today (`ProducerSubjectJudgeOptions.cs` `FixedValues`, `ProducerSubjectJudgement.cs` `IsConfigured` and `Ending`); 4.3 and G1 to G3 change that.
  4. The mutation check rejects the changed target until the K03H rule exists (4.8, G5). `project_closure` accepts `Content` entries under `../../scenarios/`.
  5. The chart rejects `judge` for this scenario (`values.schema.json` lines 1033 to 1038, `jobs.yaml` line 11); 4.4 and U3 change that.
  6. `check_candidate` accepts the candidate, because it reads named keys only (`phase.py` lines 1731 to 1765). `prepare` builds the run ID and limits it to 29 characters (`phase.py` lines 455 to 503).
  7. The archive rejects the scenario (`archive.py` lines 2459 to 2475); 4.4 and U4 change that.
  8. `check-offline.sh` line 87 pins the options; 4.6 changes it. `scripts/azure-trigger-gate.py` forbids only pull request and merge group events.
  9. `require_rehearsal` covers the scenario (`phase.py` line 1908), and `scenario-rehearsal.yml` line 23 offers it. `dispatch-state.py` already lists `scenario.yml` for the sweeper.
  10. The `parchwell-scenarios` environment admits `main` only, and run 4 is dispatched there.
- (e) Check 1 reads reader constants and policy bounds, chosen by the ID the caller requests, not by the file. Check 2 takes the limits, the percent and the settings from the packaged scenario, the ending table from the options, and the container's end from the workflow's pod evidence; the journal gives only what is judged. Check 3 selects its rule by `scenario_id` and `mode` of the values it judges; U3 shows each mixed set refused. Check 4 reads constants of `rehearsal.py`. Check 5 reads constants of `c5_runtime.py`, filled from artifacts whose digests GitHub lists.
- (f) `none`.

## 10. Sources

Read on 2026-12-26. librdkafka files were read with `curl` at the pinned tag, the .NET page through a web-fetch subagent with verbatim quotes.

- S1: librdkafka v2.16.0 [CONFIGURATION.md](https://github.com/confluentinc/librdkafka/blob/v2.16.0/CONFIGURATION.md), SHA-256 `b68b3e195018f0b77f32ddf9f2dde9c71642631e963571e5e382255a5d326f89`, line 165: `queue.buffering.max.kbytes`, range 1 to 2147483647, default 1048576, "Maximum total message size sum allowed on the producer queue." Line 192: `message.timeout.ms`, default 300000.
- S2: librdkafka v2.16.0 [rdkafka_int.h](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_int.h), SHA-256 `9c838e16e7ed67e85791c0285e298c9aeaae53005859b1a1d7291c917b705e48`, `rd_kafka_curr_msgs_add`: it returns `RD_KAFKA_RESP_ERR__QUEUE_FULL` when the count or the total size would pass its limit.
- S3: .NET, [Runtime configuration options for garbage collection](https://learn.microsoft.com/en-us/dotnet/core/runtime-config/garbage-collector), "Heap hard limit percent": "If the process runs inside an environment with a set memory limit (for example, a container), that limit is treated as the total physical memory. In such environments, the default value is 75%." and "If you're setting the option as an environment variable, specify a hexadecimal value." The page does not say what happens when the limit is reached. The trial saw a managed out-of-memory error.
- S4: Confluent.Kafka v2.16.0 [Producer.cs](https://github.com/confluentinc/confluent-kafka-dotnet/blob/v2.16.0/src/Confluent.Kafka/Producer.cs), SHA-256 `186a63c36c3024ffe7c01d23b05e4d4acdc80d22c33a02ed6f607840f82278af`, `Produce`: the delivery handler is built with the message's value, and a `GCHandle` keeps that handler. [SafeKafkaHandle.cs](https://github.com/confluentinc/confluent-kafka-dotnet/blob/v2.16.0/src/Confluent.Kafka/Impl/SafeKafkaHandle.cs), SHA-256 `c297a0f5963586d1e412ff0560560fc04513f99934ca538947109f551109b116`: `Produce` passes `MSG_F_COPY`, so librdkafka copies the payload. That the .NET copy stays in use until the delivery report is inference from these two.
- Repository records: runs 51916273839, 51756467980 and 51425270495, and the artifact of section 2.

## Reading list

```reading-list
base 26be7fb475f863b16aa2fd5cb813e668a55c2aac
change scenarios/K03-heap-limit/scenario.yaml
change scenarios/K03-heap-limit/expected.yaml
change src/Parchwell.Kafka/Configuration/KafkaScenarioOverrideSetting.cs
change src/Parchwell.Scenarios/Loading/ProducerSubjectDefinitionReader.cs
change src/Parchwell.Scenarios/Loading/ScenarioLoader.cs
change src/Parchwell.Scenarios/Contracts/ScenarioContracts.cs
change tests/Parchwell.Kafka.Tests/Configuration/ScenarioOverrideMetadataTests.cs
change tests/Parchwell.Scenarios.Tests/ProducerSubjectDefinitionTests.cs
change docs/operations/scenario-contract.md
change docs/adr/ADR-024.md
change docs/adr/review-map.md
change docs/blueprint.md
change tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json
change src/Parchwell.Verifier/VerifyRun/ProducerSubject/ProducerSubjectJudgement.cs
change src/Parchwell.Verifier/VerifyRun/ProducerSubject/ProducerSubjectJudgeOptions.cs
change src/Parchwell.Verifier/VerifyRun/ProducerSubject/ProducerSubjectJudgeHandler.cs
change src/Parchwell.Verifier/VerifyRun/ProducerSubject/ProducerSubjectJudgeHost.cs
change src/Parchwell.Verifier/VerifyRun/ProducerSubject/ProducerSubjectWire.cs
change src/Parchwell.Verifier/Parchwell.Verifier.csproj
change tests/Parchwell.Verifier.Tests/ProducerSubject/ProducerSubjectFixture.cs
change tests/Parchwell.Verifier.Tests/ProducerSubject/ProducerSubjectJudgementTests.cs
change tests/Parchwell.Verifier.Tests/ProducerSubject/ProducerSubjectJudgeOptionsTests.cs
change tests/Parchwell.Verifier.Tests/ProducerSubject/ProducerSubjectJudgeHandlerTests.cs
change tests/Parchwell.Verifier.Tests/ProducerSubject/ProducerSubjectJudgeHostTests.cs
change tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py
change tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py
change tests/Parchwell.Verifier.Tests/Mutation/c5-sizing-rows.json
change tests/Parchwell.Verifier.Tests/Mutation/layout/1024_k03h_pertest_qualification.py
change scripts/run-mutation-tests.py
change docs/operations/verifier-contract.md
change docs/operations/verifier-mutation.md
change docs/operations/verifier-c5-sizing.md
change infra/scripts/phase/k03_producer_run.py
change infra/scripts/phase/k03_producer_smoke.py
change infra/scripts/phase/phase.py
change infra/scripts/phase/archive.py
change infra/scripts/phase/rehearsal.py
change infra/scripts/phase/tests/test_k03_producer_run.py
change infra/scripts/phase/tests/test_k03_producer_smoke.py
change infra/scripts/phase/tests/test_phase.py
change infra/scripts/phase/tests/test_archive_config.py
change infra/scripts/phase/tests/test_archive_consumer.py
change infra/scripts/phase/tests/test_rehearsal.py
change infra/scripts/phase/tests/test_workflow.py
change charts/parchwell/values.schema.json
change charts/parchwell/templates/jobs.yaml
change charts/parchwell/templates/_producer-subject.tpl
change charts/parchwell/tests/test_producer_subject_chart.py
change charts/parchwell/tests/test_loadgen_host.py
change docs/operations/k03-producer-run.md
change docs/operations/k03-producer-subject.md
change docs/operations/k03-heap-cluster-trial.md
change docs/operations/chart-contract.md
change docs/operations/rehearsal.md
change docs/operations/archive-smoke.md
change .github/workflows/scenario.yml
change infra/scripts/lifecycle/check-offline.sh
section scenarios/K03-producer/scenario.yaml lines 1-29
section scenarios/K03-producer/expected.yaml lines 1-116
section scenarios/profiles/k03-producer.yaml lines 1-19
section src/Parchwell.Kafka/Configuration/KafkaScenarioOverrideSetting.cs lines 128-168
section src/Parchwell.Kafka/Configuration/FrozenInventory.cs lines 1-34
section src/Parchwell.Scenarios/Loading/ProducerSubjectDefinitionReader.cs lines 1-130
section src/Parchwell.Scenarios/Loading/ScenarioLoader.cs lines 24-60
section src/Parchwell.Scenarios/Contracts/ScenarioContracts.cs lines 140-153
section src/Parchwell.Scenarios/Resolution/ScenarioResolver.cs lines 36-120
section src/Parchwell.Scenarios/Resolution/ScenarioResolver.cs lines 194-215
section tests/Parchwell.Scenarios.Tests/ProducerSubjectDefinitionTests.cs lines 170-232
section docs/operations/scenario-contract.md heading Producer subject declaration
section docs/adr/ADR-024.md lines 1-50
section docs/adr/ADR-014.md lines 1-23
section docs/adr/review-map.md lines 1-45
section docs/blueprint.md line 24
section docs/blueprint.md line 752
section src/Parchwell.LoadGen/ProducerSubject/ProducerSubjectOptions.cs lines 14-150
section src/Parchwell.LoadGen/ProducerSubject/ProducerSubjectRun.cs lines 82-185
section src/Parchwell.LoadGen/ProducerSubject/ProducerSubjectHost.cs lines 126-164
section src/Parchwell.LoadGen/Parchwell.LoadGen.csproj lines 8-8
section src/Parchwell.Verifier/VerifyRun/ProducerSubject/ProducerSubjectJudgement.cs lines 64-215
section src/Parchwell.Verifier/VerifyRun/ProducerSubject/ProducerSubjectJudgeOptions.cs lines 18-160
section src/Parchwell.Verifier/VerifyRun/ProducerSubject/ProducerSubjectJudgeHandler.cs lines 32-100
section src/Parchwell.Verifier/VerifyRun/ProducerSubject/ProducerSubjectWire.cs lines 1-55
section docs/operations/verifier-contract.md heading Producer-subject judgement
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py lines 473-610
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py lines 1310-1327
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol project_closure
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol input_maps
section tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py lines 65-65
section tests/Parchwell.Verifier.Tests/Mutation/stryker-c5-config.json lines 55-55
section docs/operations/verifier-mutation.md lines 448-456
section infra/scripts/phase/k03_producer_run.py lines 1-127
section infra/scripts/phase/k03_producer_smoke.py lines 38-90
section infra/scripts/phase/k03_producer_smoke.py lines 326-580
section infra/scripts/phase/k03_heap_cluster_trial.py lines 30-75
section infra/scripts/phase/k03_heap_trial.py lines 1-10
section infra/scripts/phase/phase.py lines 26-42
section infra/scripts/phase/phase.py lines 455-503
section infra/scripts/phase/phase.py lines 735-805
section infra/scripts/phase/phase.py lines 943-953
section infra/scripts/phase/phase.py lines 1731-1765
section infra/scripts/phase/phase.py lines 1850-1866
section infra/scripts/phase/phase.py lines 1907-1912
section infra/scripts/phase/archive.py lines 330-333
section infra/scripts/phase/archive.py lines 782-798
section infra/scripts/phase/archive.py lines 2228-2234
section infra/scripts/phase/archive.py lines 2455-2482
section infra/scripts/phase/archive.py lines 2604-2612
section infra/scripts/phase/rehearsal.py lines 1-75
section infra/scripts/phase/rehearsal.py lines 540-566
section infra/scripts/phase/rehearsal.py lines 1155-1228
section infra/scripts/phase/tests/test_rehearsal.py lines 482-505
section infra/scripts/phase/tests/test_rehearsal.py lines 1454-1482
section infra/scripts/phase/tests/test_phase.py lines 988-1018
section infra/scripts/phase/tests/test_workflow.py lines 118-175
section infra/scripts/phase/tests/test_workflow.py lines 386-456
section charts/parchwell/values.schema.json lines 699-710
section charts/parchwell/values.schema.json lines 1002-1045
section charts/parchwell/templates/jobs.yaml lines 9-13
section charts/parchwell/templates/_producer-subject.tpl lines 1-205
section charts/parchwell/tests/test_producer_subject_chart.py lines 20-105
section .github/workflows/scenario.yml lines 10-30
section .github/workflows/scenario.yml lines 88-92
section .github/workflows/scenario.yml lines 545-625
section .github/workflows/scenario.yml lines 765-790
section .github/workflows/scenario-rehearsal.yml lines 1-35
section .github/workflows/dotnet-verification.yml lines 148-270
section .github/workflows/dotnet-verification.yml lines 417-433
section .github/workflows/verifier-c5-sizing.yml lines 1-40
section infra/scripts/lifecycle/check-offline.sh lines 87-87
section infra/scripts/lifecycle/dispatch-state.py lines 19-19
section scripts/azure-trigger-gate.py lines 1-40
section scripts/mutation-gate-inputs.py lines 1-60
section infra/cluster/aks.tf lines 30-75
section docs/operations/rehearsal.md heading The K03 producer rehearsal
section docs/operations/rehearsal.md heading The K03 heap-limit rehearsal
section docs/operations/k03-producer-run.md heading Dispatch
section docs/operations/k03-producer-subject.md lines 24-85
section docs/operations/k03-heap-cluster-trial.md heading Rehearsal
section docs/operations/archive-smoke.md line 119
section docs/agents/factory-scenarios.md heading Evidence pack
section AGENTS.md heading Handoffs
section docs/agents/factory-control.md heading Plan approval
section README.md line 1
section scripts/adr-reading.py lines 1-20
section scripts/tests/test_review_reading.py lines 1-10
section scripts/verify-dotnet.sh lines 1-10
section charts/parchwell/tests/check.sh lines 1-10
section charts/parchwell/tests/check-loadgen-host.sh lines 1-10
section tests/Parchwell.Verifier.Tests/Mutation/c5_equivalence.py lines 1-10
```

## Open questions for Hari

The text above already carries each recommended answer.

1. **The numbers and the expected outcome (4.1, 4.2).** Recommended: 512 MiB, a 212 MiB queue, the default against 47 percent, five repeats each, and the text of 4.2. The table below 4.2 gives the verdict for each result. One kill in C0 is enough to say that the default still lets the pod be killed. Saying that the lowered limit prevents it needs five kills in C0 and five survivals in C1. The consequence to accept: with 4 of 5 default repeats killed and all lowered ones surviving, there is no verdict, and the result comes to you.
   - Alternative A: call that mixed result confirmed. It would credit the lowered limit with a difference that chance may explain.
   - Alternative B: call it contradicted, because the kill did not repeat. It would hide that the default does let the pod be killed.
   - Alternative C: no run, and the heap limit is published as not tested. It saves the Azure time and leaves the issue's outcome unmet.
2. **The narrower wording in ADR-024 and the blueprint (4.7).** Recommended: adopt it. It says what the trial's rule was.
3. **Risks R1 to R4 (section 8).** Recommended: accept each by name for this run. The largest are R1 and R2: the band is under 8 MiB wide, so a small change on the node can change an ending. The run could then give "contradicted" or no verdict.
4. **The runs of section 9 with their caps.** Recommended: approve. Run 4 is one Azure run of about 1.9 h (estimate, 2026-12-26) and needs your thumbs-up. Any further run needs a new decision.
5. **The mutation route, and an exception to a stop rule (4.8).** Recommended: grant the exception to "Cohort source pins" for run 1 only, as you did for K03-producer: run 1 may start while the named tests fail for the missing measurement. Without it, the measurement cannot be made. Also recommended: measure all 19 or 20 shards again, as for K03-producer, and run the two verifier pull requests one after the other. Alternative: a rule that accepts the old records and measures one shard. It saves runner time but makes the checker hold two sets of measurements at once, which you declined for K03-producer.

## 11. Deferred work

| Item | On the verdict path? | Why deferral is permitted | Responsible step and stage | Completion evidence | Gate it blocks |
|---|---|---|---|---|---|
| Runs 1 to 5 of section 9 | Yes | Each is possible only after the merge, or the handoff at S, that section 9 names | The control session of #911, within the caps | The run links in control actions | Run 2 blocks run 4; run 5 blocks publication |
| The verdict pull request: the report and JSON in `results/K03/`, and the K03 row of `README.md` | Yes | It needs run 4's evidence | A `plan-pr` session of #1024 after run 4 | An approved plan and Hari's merge | Publication, and the close of #1024 |
| Removing the trial's module and workflow | No | They are unused after this plan, and harmless | A later issue, if Hari wants it | None | None |

## 12. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it would need to change a literal of section 4, a requirement or the file scope; when A3 gives a result that section 9 and 4.8 do not allow; when 4.8 says so; when a committed scenario file cannot equal its block; or when a test of section 7 cannot pass on the pinned contracts.
