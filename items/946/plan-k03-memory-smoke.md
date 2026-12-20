Revision: 2

Changes since revision 1 (`8509f3000d2a836d4a0406a8f0ce3cad5384ff39`), for [plan check 7882946091](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/946#issuecomment-7882946091):
- Finding 1: pull request 1 puts the new memory and GC reads on new interfaces, so `ICgroupReader`, `IProcessRuntime` and their test doubles are unchanged (3A.5). Pull request 2 adds `test_c06_static_smoke.py` line 411 and `test_k02_cpu_smoke.py` line 336 to its scope with their exact new assertions, and drops the `CONSUMER_SCENARIOS` pin that `test_phase.py` does not hold (2.2, 6.2).
- Finding 2: 3B.6 names the K03 smoke path and states what `test_h1_no_smoke_path_remains` asserts after this plan; Q7 asks Hari to approve that change of an existing test.
- Finding 3: the plan-check answer (e) is replaced by the check's literal text (8a).
- The check's corrections: three line numbers (57, 75, 353); the `git grep K03` claim; the new profile as a mutation shared input (3A.8); the mutation acceptance on `main` in deferred row 2; the plan-local source labels renamed L1 and L2 so they cannot collide with the next row of the blueprint's sources table, S72; the note that a subject ending before readiness has no recorded container reason (3B.3); six files added to the reading list.

This revision changes the scope (findings 1 and 2), so it gets one fresh check (docs/agents/factory-planning.md step 1).

# Plan: K03 consumer memory smoke (k03-memory-smoke)

This plan builds a diagnostic smoke for the consumer half of K03. The smoke runs a subject and a witness consumer four times, with the subject's memory limit at 4096, 1024, 512 and 256 MiB, under a load that builds a backlog, and records what the subject's cgroup and garbage collector show and how each member ended. Its evidence lets the later K03-consumer scenario plan choose the lower memory limit (C1) and the load, as Hari's decisions require; it publishes nothing and decides no verdict.

Base commit: `main` at `998ccc67fc0bf087a90bef60d337e6f0f41a97f2` (the merge of pull request 944). Every repository citation is read at that commit unless another ref is named. Plan branch `claude/946-plan`.

## 1. Goal and authority

Goal. After the three pull requests merge, one `Rehearsal K03` run passes on a `main` commit, and one dispatch of `.github/workflows/k03-memory-smoke.yml` on that commit produces `k03-memory-smoke.json` with four trials. In each trial a subject and a witness run as one consumer group with the K03 scenario's identity (scenario K03, configuration C0). The subject has the trial's memory limit; the witness keeps the chart's resources. The load generator offers the `k03-consumer` load (3A.2). Each member records its cgroup limits, whether server GC is on and the GC's total available memory at start, and its cgroup memory counters and GC heap figures every second. The evidence answers four facts the K03-consumer scenario plan needs:
- the subject's memory use, and whether and how it ended, at each candidate limit, from which that plan chooses C1 ([#911 decision 7680251244](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680251244) point 5);
- whether the load builds a backlog on the subject, which ADR-022 Amendment 3 "Load" leaves to the item plan;
- whether the workflow's pod evidence shows `OOMKilled` for a subject the kernel killed, which Amendment 3 "OOM ending" rests on;
- which of the cgroup files `memory.current`, `memory.peak` and `memory.events` the `workload` pool's containers expose, and what the GC figures read at start.

Today none of this runs:
- No `scenarios/K03/` exists, and the loader, worker, load generator, chart and phase scripts admit no K03 (`git grep -n K03` at the base commit outside `docs/`, `items/` and `results/` finds the inventory entry in `FrozenInventory.cs` line 26, the K03-tagged settings in `BaselineSettingsCatalog.cs` and `KafkaSettingKeys.cs`, two approved-configuration contract tests, `README.md` and one verifier fixture; none of them admits K03 as a consumer scenario).
- The member's cgroup reader reads `cgroup.controllers`, `cpu.max`, `memory.max` and `cpu.stat` only (`src/Parchwell.Enrichment/ConsumerProcessing/CgroupReader.cs` lines 27 to 44). Registration facts and resource rows are written for K02 only (`ConsumerProcessingWorker.cs` lines 64 to 72; `ConsumerRecordCodec.cs` lines 34 to 43 and 76 to 81).
- The chart fixes every member's memory limit at `4Gi` and request at `1Gi` (`charts/parchwell/templates/_consumer.tpl` lines 71 and 74).

Authority, in creation order (catch-up of #946 with parent #911 on 2026-12-20: `python3 scripts/issue-context.py catchup --issue 946 --role planning`, complete, 11 comments; `python3 scripts/decision-log.py --issue 946 --issue 911`, exit 0, 27 comments read):
- The issue body of #946 (updated 2026-12-20T07:31:48Z): split entry 3 of #911 ("K03-consumer: per-configuration subject memory limit, OOM ending, memory sampling, backlog stage, smoke, rehearsal, verifier, scenario and expected outcome"); predecessor split entry 2, K02 (#922), whose pull requests 925, 926, 927, 930, 931, 933, 934, 935, 936 and 938 are merged (read through the REST API on 2026-12-20: merged between 2026-12-16T07:22:45Z and 2026-12-18T06:40:56Z); C1 is a lower subject memory limit chosen from a smoke; the witness stays on the baseline; the plan reads whether the rehearsal runner enforces a memory limit and states what the rehearsal can and cannot show; a changed C5 mutation target needs sizing, acceptance on `main` and a full-suite campaign before publication, which the plan budgets; the memory statistics come from a primary source read before they are relied on; the plan carries the `Repeat timeline:` field; the item adds itself to the rehearsal runner, `REHEARSAL_GATED` and the rehearsal workflow's input before its first dispatch; each Azure dispatch waits for a passing rehearsal of the dispatched `main` commit (#736); the expected outcome, hypotheses, decision rules, verdict, every dispatch not already decided, spend and every protected-path merge are Hari's.
- [#946 decision 7882658832](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/946#issuecomment-7882658832) links and adopts, as written on #911, nine decisions:
  - [7680251244](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680251244): point 4, "in K02 and K03 the changed limit applies to the subject only, with the witness on the baseline"; point 5, "each plan chooses its C1 CPU or memory limit from a smoke".
  - [7680346850](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680346850): K01 only.
  - [7680363449](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680363449) and [7680390461](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680390461): K03 also covers the producer half, the GC mode and the GC heap hard limit; nothing for this smoke.
  - [7680406943](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680406943) point 1: K03 runs separate dispatches of two configurations each; the consumer half compares the baseline memory limit against a lower one.
  - [7680537128](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680537128) point 1: the order inside K03 is consumer, then producer, then heap, then GC mode; point 3: K03's untested list as proposal revision 2's narrowing table gives it, which includes "consumer prefetch settings other than the baseline".
  - [7680682399](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680682399): the split order (entry 3 is K03-consumer); the `ready-for-agent` label on #911 (event by `haripraghash` at 2026-12-13T21:26:06Z) is the item approval for every child; point 4, a plan is approved only by Hari's `## Approval` or by the control session under docs/agents/factory-control.md "Plan approval"; implementation by Claude Code.
  - [7680779863](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680779863) point 4: "The rehearsal runner runs only `containers[0]` of each rendered Job as a local host process"; each dispatch still waits for a passing rehearsal of its `main` commit.
  - [7688749440](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7688749440): the #912 plan's 28 answers; for K03-consumer, questions 5, 7, 8 and 11 became ADR-022 Amendment 3.
  - The decision also records Hari's "start with K03" of 2026-12-20, read by the control session as starting this split entry next.
- No `## Control action` on #946 carries an `Engineering choice`, `Check cap extension` or `Plan approval` line (the one control action, 7882662084, read in full).
- docs/adr/ADR-022.md "Amendment 3: K02, K03-consumer and K04" (lines 148 to 181): "Subject resources" (the workflow renders the subject's pod with the configuration's memory limit; the witness keeps the chart's resources; each item plan chooses its lower limit from a smoke; each member's registration marker records the CPU and memory limits it reads from its own cgroup at start), "Resource rows" ("In K03-consumer it holds its cgroup's `memory.current` and the GC's heap size"; the marker "also records whether server GC is on and the GC's total available memory"; rows decide no validity on their own), "Load", "OOM ending", "Configuration fidelity", "Invalid run" and the consequences ("The memory outside the GC heap is the difference between `memory.current` and the GC's heap size, as the item plan defines it"; "Whether the rehearsal runner can apply CPU or memory limits ... is not checked. Each item plan states how its rehearsal covers these paths"). docs/blueprint.md section 12, the K03 row (line 735) and the K03 note (line 750).

Evidence, not authority: [proposal revision 2](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680483441); the K02 plans on branch `claude/922-plan` at `1a4ce65` (`items/922/plan-k02-cpu-smoke.md`, revisions 2 and 3, whose module, workflow and rehearsal shape this plan copies, and `items/922/plan-k02-run.md`); the K02 smoke code on `main` (`infra/scripts/phase/k02_cpu_smoke.py`, `.github/workflows/k02-cpu-smoke.yml`).

Reading taken (docs/agents/factory.md "Act or ask"). The issue names "smoke" inside split entry 3 and decision 7680251244 point 5 says C1 is chosen from a smoke. I read that as: the smoke is planned first, as its own contract-grade plan with its own pull requests and approval, and the K03-consumer scenario plan follows its result, as K02 did (#922: plan k02-cpu-smoke, then plan k02-run). The reasons: C1, the load, the evidence keys the verifier must judge and the expected outcome all depend on facts only the smoke shows. The member changes of the first pull request are the ones the scenario needs, so nothing is built twice. Q1 asks Hari whether he prefers one plan.

Approval route. This plan names runs of workflows whose jobs use the `parchwell-scenarios` environment, so it is reserved to Hari (docs/agents/factory-control.md "Plan approval"), and its `## Approval` needs Hari's thumbs-up (docs/agents/factory.md "Item lifecycle" step 3). Pull requests 1 and 3 change protected paths (`*.csproj`; `.github/workflows/`), which Hari merges.

## 1a. Plan template

```
Item: K03 native memory and pod limits, consumer half: memory smoke (diagnostic, before the K03-consumer scenario plan)
Hypothesis: none decided. The smoke records the subject's cgroup memory counters and GC heap figures at four memory limits under a backlog load, how each member ended, and the group's partition events and consumer errors. Recorded only.
Decision rules: recorded only; the evidence decides no validity and no verdict.
Configurations: one: scenario K03, configuration C0 (no Kafka override); the subject's memory limit is the trial's: 4096, 1024, 512 and 256 MiB in trials 1 to 4 (Q2); the witness keeps the chart's resources.
Fault injected: none; the subject's memory limit and the backlog are the conditions.
Measures: the evidence file of 3B.4.
Repeats: 4 trials in one dispatch, one per limit (a diagnostic, not a scientific run; Q2).
Repeat timeline: section 3B.3, "Timeline".
Harness changes needed: K03 in the loader, worker, load generator and chart; the K03 registration facts and memory resource rows in the worker; a per-trial subject memory limit in the chart and phase.py (3A); the smoke module and its rehearsal (3B); the smoke workflow, the rehearsal option and the gate (3C).
Enforced checks: (1) the loader's closed K03 entry (3A.3); (2) the chart schema rule for the subject memory limit value (3A.6); (3) phase.py's refusal of a subject memory limit outside K03 consumer-subject (3B.1). Each extends an existing closed check; listed in section 4.
Expected outcome file: none; the smoke is not scientific (3B.7).
```

## 2. Scope

Three pull requests, merged in this order: `k03-member` (2.1), `k03-smoke-script` (2.2) and `k03-smoke-workflow` (2.3). Each has its own files, contracts, requirements and tests, and each merges green on its own. Each is built only after the one before it has merged.

### 2.1 Pull request 1: `k03-member`

Files allowed to change:
1. `scenarios/K03/scenario.yaml` (new; 3A.1 byte for byte) and `scenarios/profiles/k03-consumer.yaml` (new; 3A.2 byte for byte).
2. `src/Parchwell.Scenarios/Loading/ConsumerProcessingDefinitionReader.cs` and `src/Parchwell.Scenarios/Contracts/ScenarioContracts.cs` (doc comments only) (3A.3).
3. `src/Parchwell.Enrichment/ConsumerProcessing/`: `ConsumerProcessingOptions.cs`, `ScenarioConsumerProcessingPlanSource.cs`, `ConsumerProcessingPlan.cs` (comments only, unless the implementer needs a field), `ConsumerProcessingWorker.cs`, `ConsumerRecordCodec.cs`, `CgroupReader.cs`, `ProcessRuntime.cs` (3A.4, 3A.5), and `src/Parchwell.Enrichment/Program.cs` only if a new injectable read needs registering. A new file in that folder for the new interfaces and their production classes is allowed.
4. `src/Parchwell.Enrichment/Parchwell.Enrichment.csproj` and `src/Parchwell.LoadGen/Parchwell.LoadGen.csproj`: two `Content` lines each, for `scenarios/K03/scenario.yaml` and `scenarios/profiles/k03-consumer.yaml`, in the form of the K02 and `c07-consumer` lines (Enrichment lines 21 and 24; LoadGen lines 38 and 41).
5. `src/Parchwell.LoadGen/Run/Input/LoadGenHostOptions.cs`: `IsAcceptedPair` and its summary comment admit K03 as they admit K02 (line 67).
6. `charts/parchwell/templates/_consumer.tpl`, `charts/parchwell/values.schema.json`, `charts/parchwell/tests/test_consumer_chart.py` (3A.6).
7. Tests: `tests/Parchwell.Scenarios.Tests/` (one new file `K03ConsumerProcessingDefinitionTests.cs`, and the negative item lists of the existing per-item definition tests under the fixture rule of section 5); `tests/Parchwell.Enrichment.Tests/ConsumerProcessing/` (one new file for 3A.4 and 3A.5, in the form of `K02CgroupAndResourceRowTests.cs`); `tests/Parchwell.LoadGen.Tests/Host/C03AdmissionTests.cs` (K03 cases); `tests/Parchwell.ArchitectureTests/DeploymentContracts/EnrichmentScenarioPackagingTests.cs` (one `InlineData("K03")`) and `ChartContractTests.cs` (the chart schema scenario list gains K03).
8. `docs/operations/scenario-contract.md` "Consumer processing declarations" and `docs/operations/chart-contract.md` (3A.7).
9. `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`, only by what `renew` writes under 3A.8.

### 2.2 Pull request 2: `k03-smoke-script`

Files allowed to change:
1. `infra/scripts/phase/k03_memory_smoke.py` (new; 3B.2 to 3B.6).
2. `infra/scripts/phase/phase.py`: `SCENARIOS`, `CONSUMER_SCENARIOS`, `Phase.values` and `Phase.render` (3B.1), and the `smoke` table in `main` (the three commands of 3B.2). Nothing else.
3. `infra/scripts/phase/rehearsal.py` (3B.6).
4. `infra/scripts/phase/tests/test_k03_memory_smoke.py` (new); `test_rehearsal.py` (K03 cases, and `test_h1_no_smoke_path_remains` exactly as 3B.6 sets); `test_phase.py` (the cases of 6.2 S2); and three existing assertions, each changed exactly as follows and nothing else in their files:
   - `test_workflow.py` line 138: the `sorted(phase.SCENARIOS)` list gains `'K03'` after `'K02'`;
   - `test_c06_static_smoke.py` line 411: the `CONSUMER_SCENARIOS` tuple gains `'K03'` after `'K02'`;
   - `test_k02_cpu_smoke.py` line 336: `self.assertEqual('K02', phase.CONSUMER_SCENARIOS[-1])` becomes `self.assertEqual(('K02', 'K03'), phase.CONSUMER_SCENARIOS[-2:])`.
5. `docs/operations/k03-memory-smoke.md` (new; 3B.8) and `docs/operations/rehearsal.md` (3B.6).

### 2.3 Pull request 3: `k03-smoke-workflow`

Files allowed to change:
1. `.github/workflows/k03-memory-smoke.yml` (new; 3C.1). Protected by `/.*/`, so Hari merges this pull request. Its only trigger is `workflow_dispatch` (AGENTS.md hard safety rule 8).
2. `.github/workflows/scenario-rehearsal.yml`: the option `- K03` after `- K02` in the `scenario` input (line 19), and nothing else.
3. `infra/scripts/phase/phase.py`: `REHEARSAL_GATED` (line 1837) gains `"K03"` at its end, and the comment above it names this plan for K03. Nothing else.
4. `infra/scripts/lifecycle/dispatch-state.py`: `"k03-memory-smoke.yml"` appended to `WORKFLOWS` (line 19).
5. `infra/scripts/lifecycle/check-offline.sh`: `'k03-memory-smoke.yml'` appended to the `required` tuple of `check_queue` (line 54); `.github/workflows/k03-memory-smoke.yml` appended to the actionlint list (line 161) and to the `case` pattern (line 164) beside `.github/workflows/k02-cpu-smoke.yml`.
6. Tests: `infra/scripts/tests/test_dispatch_state.py` (the `WORKFLOWS` assertion at line 193 gains `"k03-memory-smoke.yml"` at its end; the `evaluate` helper at line 91 gains `runs_path("k03-memory-smoke.yml"): page("workflow_runs", [])`; each `assertEqual(<n>, len(http.calls))` whose lookup requests `k03-memory-smoke.yml` becomes `<n + 1>`, and no other assertion changes; the implementation notes list each changed line with its old and new value); `infra/scripts/phase/tests/test_storage_readiness_workflow.py` (the expected map gains `('k03-memory-smoke.yml', 'smoke'): None` after line 38); `infra/scripts/phase/tests/test_workflow.py` (the rehearsal options assertion at line 1022 gains `'K03'` at its end); `infra/scripts/phase/tests/test_phase.py` (the cases of 6.3); `infra/scripts/tests/test_k03_memory_smoke_workflow.py` (new, in the form of `test_k02_cpu_smoke_workflow.py`).
7. `docs/operations/k03-memory-smoke.md` ("Workflow" section) and `docs/operations/rehearsal.md` ("The workflow" option list and "The gate") (3C.3).

This is the form plan k02-cpu-smoke 2.3 used for `k02-cpu-smoke.yml`; every list above holds `k02-cpu-smoke.yml` or `K02` at the base commit (the line numbers above).

Paths that must not change in any of the three: `results/`, every `expected.yaml`, every `scenario.yaml` other than `scenarios/K03/scenario.yaml`, every profile other than `scenarios/profiles/k03-consumer.yaml`, `src/Parchwell.Verifier*/`, `tests/Parchwell.Verifier.Tests/` other than `c5-runtime-qualification.json` under 3A.8, `src/Parchwell.Kafka/` (no Kafka setting changes; K03 is already in `FrozenInventory.cs`), `.github/workflows/scenario.yml`, every workflow other than those of 2.3, `infra/scripts/phase/consumer_repeat.py`, `k02_cpu_smoke.py`, `c06_static_smoke.py`, `c14_fencing_smoke.py`, `c18_stop_smoke.py`, `pod_watch.py`, `archive.py`, `archive_pack.py`, `infra/scripts/lifecycle/lifecycle.sh`, `infra/persistent/`, `infra/ephemeral/`, `infra/cluster/`, `docs/adr/`, `docs/blueprint.md`, `AGENTS.md`, `CLAUDE.md`. `src/` and `charts/` change only in `k03-member`; `rehearsal.py` and `k03_memory_smoke.py` only in `k03-smoke-script`; `phase.py` only as 2.2 item 2 and 2.3 item 3 state.

The new module may import and call existing functions and classes of `phase.py`, `consumer_repeat.py`, `c06_static_smoke.py` and `k02_cpu_smoke.py` without changing them, as `k02_cpu_smoke.py` does with the C06 module. Where a K02 method reads a K02 constant (for example `LIMITS`, `REGISTRATION_KEYS` or `RESOURCE_ROW_SHAPE`), the K03 module provides its own method or function; it never patches the K02 module's globals.

## 3. External contracts

### 3A. `k03-member`

#### 3A.1 Exact content of `scenarios/K03/scenario.yaml`

```yaml
schema_version: 1
id: K03
baseline: Parchwell.Kafka
roles:
  - LoadGenProducer
  - EnrichmentConsumer
  - VerifierConsumer
profile: profiles/k03-consumer.yaml

configurations:
  C0: {}
  C1: {}

fault:
  live: {kind: none}
  component: {kind: none}

repeats: 5

gate: {kind: none}

measures:
  - {id: ledger.delivery_error_code, role: LoadGenProducer}
  - {id: client.fatal_error, role: LoadGenProducer}
  - {id: verifier.ok, role: VerifierConsumer}
  - {id: verifier.loss, role: VerifierConsumer}
  - {id: verifier.phantom, role: VerifierConsumer}
  - {id: verifier.reported_failure, role: VerifierConsumer}
  - {id: verifier.duplicate, role: VerifierConsumer}
  - {id: verifier.reorder, role: VerifierConsumer}

consumer_processing:
  window_ms: 480000
  completion_deadline_ms: 30000
  configurations:
    C0:
      resource_interval_ms: 1000
    C1:
      resource_interval_ms: 1000
```

Why these values:
- C0 and C1 differ in nothing yet. The difference between them is the subject's memory limit, which the K03-consumer scenario plan adds once the smoke has shown which C1 to choose (section 11), as plan k02-run added `subject_cpu_limit_millicores` to K02. `C0: {}` with `C1: {}` is the form K02 used before its run plan (plan k02-cpu-smoke 3A.1).
- The fixed-experiment check of the loader requires repeats 5, no fault, no gate, the three roles and the eight measures (`ConsumerProcessingDefinitionReader.cs` lines 150 to 154), so those are copied from K02.
- The window is K02's 480000 ms, so a 240 s load (3A.2) can fall inside both members' windows (3B.3). The deadline is the 30000 ms every consumer item uses (line 75).
- `resource_interval_ms` 1000 is the interval ADR-022 Amendment 3 "Resource rows" leaves to the item plan, as in K02. With a 480000 ms window it gives about 480 rows per member, far below the 40000 rows per record blob (`ConsumerRecordCodec.cs` line 57, `record_blobs = (rows + 39999) / 40000`). Estimate from the configured values, 2026-12-20.
- Scenario ID `K03`: the loader admits only an exact frozen inventory ID (`src/Parchwell.Scenarios/Loading/ScenarioLoader.cs` lines 31 to 38), so the consumer dispatch uses `K03`. How K03's later producer-subject dispatches are identified is for their plans (section 11).

#### 3A.2 Exact content of `scenarios/profiles/k03-consumer.yaml`

```yaml
schema_version: 1
id: k03-consumer
seed: 1403
tenants:
  - {id: tenant01, weight: 1}
documents_per_burst: 2000
payloads:
  uploaded:
    - {size_bytes: 1024, weight: 1}
  ocr-started:
    - {size_bytes: 1024, weight: 1}
  ocr-finished:
    - {size_bytes: 150000, weight: 99}
    - {size_bytes: 900000, weight: 1}
  classified:
    - {size_bytes: 1024, weight: 1}
  indexed:
    - {size_bytes: 1024, weight: 1}
stages:
  - {id: backlog30, offered_attempts_per_second: 30, duration_seconds: 240}
consumer:
  processing_delay_ms: 200
```

It is `c01-consumer.yaml`'s payloads with `c07-consumer.yaml`'s rate and duration, and C01's 200 ms delay. Why (Q3):
- A backlog on the subject must exceed what librdkafka keeps in its consumer queue, or the queue never fills. `queued.max.messages.kbytes` is 65536 in the baseline (`BaselineSettingsCatalog.cs` line 159) and "applies to the single consumer queue, regardless of the number of partitions" (S6, ADR-022 Amendment 3 context).
- Estimate, computed by script on 2026-12-20 from the configured values, assuming one message per attempt, the five event kinds equally likely, an even split of the 32 partitions between two members, and serial processing (the consume loop awaits `ProcessAsync` for each message, `ConsumerProcessingWorker.cs` line 124): the mean payload is 32319 bytes; the subject is offered 15 messages per second and processes at most 5 per second at 200 ms each; after 240 s its unprocessed backlog is about 74.0 MiB, above the 64 MiB queue limit. With `c07-consumer`'s 1024-byte payloads at the same rate the whole subject share is about 3.5 MiB (estimate, same basis), which cannot fill the queue. With `c01-consumer`'s 4 attempts per second for 150 s it is about 9.2 MiB.
- Not measured: whether Event Hubs accepts about 0.97 MB per second of produce (estimate, same basis) from one load generator in this environment. No published run used this rate with these payloads: C07 ran 30 attempts per second with 1024-byte payloads (`scenarios/profiles/c07-consumer.yaml`). The smoke records the load generator's outcome per trial (3B.4), which shows it.
- Seed 1403 is not used by any other profile (`grep -n seed scenarios/profiles/*.yaml` at the base commit: 1401, 1402 and 1407).

#### 3A.3 Loader

`ConsumerProcessingDefinitionReader.cs`:
- K03 is a new item kind, a memory item, with its own flag beside `isCpuItem`, included in `declares`. Its window is 480000 ms (the K02 constant may be shared or a K03 constant added; the implementer's choice) and its deadline 30000.
- Each of C0 and C1 must hold exactly one key, `resource_interval_ms`, the plain integer 1000. A missing or extra key, or a value of another type, is `consumer_processing_shape`; another value is `consumer_processing_literal`; a missing configuration is `consumer_processing_configurations`. These are the existing error codes; no new one is added. The expected interval is a constant of the reader, not read from the entry it judges.
- The reader adds K03's C0 and C1 to `ResourceIntervalsMs` (1000 each). `CpuBound` and `SubjectCpuLimitsMillicores` stay empty for K03. No new property is added to `ConsumerProcessingDefinition`; the doc comment of `ResourceIntervalsMs` (`ScenarioContracts.cs` line 179) names K03.
- `ExpectedOverrides` gives `[]` for K03 C0 and C1, so any Kafka override in a K03 configuration fails the existing fixed-overrides check.
- `EveryMemberSettings` stays false for K03: the witness keeps the baseline settings.

#### 3A.4 Worker: admission and plan

- `ConsumerProcessingOptions.Validate` and the `GetPlan` guard of `ScenarioConsumerProcessingPlanSource.cs` admit `K03` with configuration `C0` or `C1`, as they admit K02. The overlap, zombie, stop and kill rules do not admit K03.
- `RecordsConsumerErrors` is true for K03 (ADR-022 Amendment 3 applies Amendment 1, whose "Consumer errors" bullet records every `ConsumeException` and error-handler call).
- The plan's `ResourceIntervalMs` is set for every member of a K03 configuration from the definition, as for K02. `CpuBound` is false for K03, so both members keep the `Task.Delay` processing path byte for byte.
- K03 members write no `statistics` rows. The statistics handler stays K02's only: the handler is passed when `ResourceIntervalMs` is set (`ConsumerProcessingWorker.cs` line 80), so the worker passes it only for K02 (scenario test, not interval test).

#### 3A.5 Worker: cgroup reads, registration fields and resource rows

Interfaces. The new reads go on new interfaces in the `ConsumerProcessing` folder (one for the cgroup memory files, one for the GC figures; names are the implementer's), injected into the worker as optional constructor parameters with production defaults, as `ICgroupReader` and `IProcessRuntime` are today (`ConsumerProcessingWorker.cs` line 11). `ICgroupReader` and `IProcessRuntime` gain no member, so the test doubles that implement them (`K02CpuBoundProcessingTests.cs` lines 171 and 196, `K02StatisticsRowTests.cs` line 169) are unchanged. `CgroupReader` may implement the new cgroup interface as well.

Reads. The cgroup reader gains three reads of the member's own cgroup, under the same rules as today (missing, unreadable or larger than 4096 bytes reads as null; no read throws; the root is a constructor parameter):
- `memory.current`: "The total amount of memory currently being used by the cgroup and its descendants" (L1, lines 1328 to 1333). Its value is the integer of the file's single line, or null when the text is not a nonnegative integer that fits 64 bits.
- `memory.peak`: "The max memory usage recorded for the cgroup and its descendants since either the creation of the cgroup or the most recent reset for that FD" (L1, lines 1471 to 1478). Read as `memory.current`. Its kernel availability on the `workload` pool is not known (D1); a missing file reads as null.
- `memory.events`: the integer values of the flat keys `max`, `oom` and `oom_kill`, as `cpu.stat` is read today (`CgroupReader.cs` lines 31 to 44). `max` is "The number of times the cgroup's memory usage was about to go over the max boundary"; `oom` "The number of time the cgroup's memory usage was reached the limit and allocation was about to fail"; `oom_kill` "The number of processes belonging to this cgroup killed by any kind of OOM killer"; "all fields in this file are hierarchical" (L1, lines 1499 to 1539).

Runtime reads. The new GC interface reads:
- `GCSettings.IsServerGC`: "`true` if server garbage collection is enabled; otherwise, `false`" (L2).
- `GC.GetGCMemoryInfo().TotalAvailableMemoryBytes`: "the total available memory for the garbage collector to use when the last garbage collection occurred"; "If the program is run in a container, this value is an implementation-defined fraction of the container's size" (L2).
- `GC.GetTotalMemory(false)`: "the heap size, in bytes, excluding fragmentation" (L2).
- `GC.GetGCMemoryInfo().HeapSizeBytes`: "The total heap size, in bytes, when the last garbage collection occurred" (L2).
- `GC.GetGCMemoryInfo().TotalCommittedBytes`: "the total committed bytes of the managed heap"; on Linux "bytes are committed when the page mapping is changed to `PROT_WRITE | PROT_READ`" (L2).
Tests inject fixed values; production uses the calls above. No read forces a collection (`GetTotalMemory` is called with `false`).

Registration fields. WHEN the scenario is K03, THEN the registration marker carries five more keys, inserted after `group_id` and before `effective_settings`, in this order:

| Key | Value |
|---|---|
| `cgroup_v2` | `true` when `cgroup.controllers` exists, else `false` |
| `cpu_max` | the `cpu.max` text, or null |
| `memory_max` | the `memory.max` text, or null |
| `server_gc` | `GCSettings.IsServerGC` |
| `gc_total_available_memory_bytes` | `GC.GetGCMemoryInfo().TotalAvailableMemoryBytes` |

All five are read once, before the marker is written, so before the consumer is constructed. The K02 marker keeps its six keys byte for byte, and every other scenario's marker is byte-equal to today's. The key set and order of a K03 marker are pinned by a test (6.1 M3). Whether `TotalAvailableMemoryBytes` read before the first collection reflects the container limit is not stated by L2 (D2); the value is recorded, not judged.

Resource rows. WHEN the scenario is K03 and the plan's resource interval is set, THEN the member appends rows of kind `resource` with the common fields (`schema_version` 1, `kind` `"resource"`, `instance_id`, `row_sequence`) and then, in this order:

| Key | Value |
|---|---|
| `memory_current` | `memory.current`, integer or null |
| `memory_peak` | `memory.peak`, integer or null |
| `memory_events_max` | `memory.events` `max`, integer or null |
| `memory_events_oom` | `memory.events` `oom`, integer or null |
| `memory_events_oom_kill` | `memory.events` `oom_kill`, integer or null |
| `gc_total_memory_bytes` | `GC.GetTotalMemory(false)` |
| `gc_heap_size_bytes` | `GC.GetGCMemoryInfo().HeapSizeBytes` |
| `gc_committed_bytes` | `GC.GetGCMemoryInfo().TotalCommittedBytes` |
| `event_utc` | the time of the reads, in the codec's UTC format |

The five cgroup values come from one read of each file per row, and the three GC values from one `GetGCMemoryInfo` call and one `GetTotalMemory(false)` call per row. Timing, appends and failure handling are K02's unchanged (plan k02-cpu-smoke 3A.4, "Resource rows": first row right after the marker and before `Subscribe`; then every interval from the injected `TimeProvider` timer, a tick that finds the earlier one running skipped; last row after close returns and before the completion receipt; a failed append ends the member with a non-zero exit and no completion receipt). The K02 `resource` row is unchanged byte for byte.

The ADR names `memory.current` and "the GC's heap size". The other six values are recorded so that the K03-consumer scenario plan can define the GC heap size and the outside-heap difference from measured values (ADR-022 Amendment 3 consequence: "as the item plan defines it"); they decide nothing here, and Q4 asks Hari to confirm recording them. Resource rows and the registration fields decide no validity (Amendment 3 "Resource rows"); nothing in this plan reads them but the smoke.

#### 3A.6 Chart

- `_consumer.tpl` `parchwell.consumerScenarios` (line 2) gains `K03` at its end, and the two `fail` messages that list the consumer scenarios (lines 14 and 139) name K03.
- A new optional runtime value `consumer_memory_limit_mib`. WHEN it is set to V, THEN the member container's `resources` are `requests.memory` = `"<R>Mi"` with R = min(1024, V), `limits.memory` = `"<V>Mi"`, and `requests.cpu` and `limits.cpu` as today. WHEN it is not set, THEN `resources` are byte-equal to today's. The request is lowered with the limit so that it never exceeds it; a limit with no request makes Kubernetes copy the limit as the request (S59), and the pages read do not state that a request above the limit is refused, so the plan avoids the case, as plan k02-cpu-smoke 3A.5 did for CPU.
- `values.schema.json`: `K03` joins, after `K02`, each scenario list that names K02 for the consumer route (the top-level `scenario_id` enum, the nested `scenario_id` enum of the non-idle `else` branch, and the `enum` of the rule at line 1279 that requires `enrichment_image` and the consumer service accounts). `runtime.consumer_memory_limit_mib` is an integer from 128 to 4096 inclusive. One new rule, in the form of the rule at lines 1268 to 1272, admits it only when `scenario_id` is `K03` and `runtime.mode` is `consumer-subject`. A values file that sets it otherwise fails schema validation. The K02 rule for `consumer_cpu_limit_millicores` is unchanged.
- The storage-check Job's resources do not change.

#### 3A.7 Documentation

`docs/operations/scenario-contract.md` "Consumer processing declarations": K03 joins the item list and the loader's admission list; the field table gains `| resource_interval_ms, K03, C0 and C1 | 1000 |`; the replacements table gains `| K03 | none | none |`; one sentence after the table states that in K03 every member writes memory resource rows and the K03 registration fields, citing ADR-022 Amendment 3 and this plan. `docs/operations/chart-contract.md`: K03 joins the accepted consumer scenarios, and the runtime values table gains `consumer_memory_limit_mib` with the rule of 3A.6.

#### 3A.8 Mutation runtime qualification

`k03-member` changes `src/Parchwell.Scenarios/` (the loader and the contracts' doc comment), and adds `scenarios/profiles/k03-consumer.yaml`, which the verifier's mutation qualification hashes as shared inputs (`c5_runtime.py` line 797 selects every `scenarios/profiles/*.yaml`; `renew` accepts an added path), and no mutation target. After the cold review clears the pull request, the implementer runs acceptance command A3 at the head. WHEN it reports only shared inputs, THEN the implementer runs `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py renew --head HEAD_SHA --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json --basis "K03 member (issue 946, items/946/plan-k03-memory-smoke.md): shared inputs only; no consumer target changes."` and commits what it writes, and A3 then reports `qualified`. WHEN A3 reports a target re-measurement, THEN the implementer stops (section 12). This is the route plan k02-cpu-smoke 3A.8 used.

### 3B. `k03-smoke-script`

#### 3B.1 phase.py

- `SCENARIOS` gains `"K03": {"C0": "C0"}` after `K02`: one phase, the smoke's. `scenario()` then accepts `PARCHWELL_SCENARIO` `K03`, which the workflow's `smoke` and `stop` jobs set. `.github/workflows/scenario.yml` and `check-offline.sh` line 82 do not list K03, so no scientific K03 dispatch is possible. The K03-consumer scenario plan adds C1.
- `CONSUMER_SCENARIOS` gains `"K03"` at its end.
- `Phase.values` and `Phase.render` gain a keyword `subject_memory_limit_mib=None`. WHEN it is not None and the mode is not `consumer-subject` or the scenario in `phase.json` is not `K03`, THEN they raise `Failure("subject_memory_limit_unsupported")` before any command runs. Otherwise `runtime["consumer_memory_limit_mib"]` is set to it. Passing both `subject_cpu_limit_millicores` and `subject_memory_limit_mib` cannot succeed, because each is refused outside its own scenario. The existing K02 keyword is unchanged.
- The `smoke` table in `main` gains `prepare-k03-memory-smoke`, `run-k03-memory-smoke` and `collect-k03-memory-smoke`, loading `k03_memory_smoke.py` by path as the K02 entries load theirs.

#### 3B.2 Commands

`prepare-k03-memory-smoke` calls `self.p.prepare_shared("K03", "C0", "C0", "k03s", purpose="k03_memory_smoke", run_kind="smoke")`. `run-k03-memory-smoke` runs the consumer storage access check and then the four trials, and saves each trial in the phase state before the next starts. `collect-k03-memory-smoke` writes the evidence file from the saved trials. These are the K02 module's three steps with the K03 names (`k02_cpu_smoke.py` `Smoke.prepare`, `Smoke.run`, `Smoke.collect`).

#### 3B.3 Trial

Constants: `TRIALS = (1, 2, 3, 4)`; `LIMITS = {1: 4096, 2: 1024, 3: 512, 4: 256}` (MiB; Q2); `READINESS_CAP_SECONDS = 300`; `POLL_INTERVAL_SECONDS = 5`; `MEMBER_END_CAP_SECONDS = 900`; `FINAL_READ_CAP_SECONDS = 300`; `TRIAL_WORST_CASE_SECONDS = 4410`; `RUN_BUDGET_SECONDS = 16200`; `ROW_LIMIT = 64` (the K02 module's values, `k02_cpu_smoke.py` lines 39 to 54, except `LIMITS`).

Run budget, safety stop and trial steps are the K02 module's (`docs/operations/k02-cpu-smoke.md` "Trials and bounds" steps 1 to 7, including the range read of a record blob and the readiness loop's end rule and `condition_counts`), with these changes only:
- Step 1 renders the subject with `self.p.render("consumer-subject", n, subject_memory_limit_mib=LIMITS[n])`.
- Step 4 runs the load generator with the K03 scenario's profile, `k03-consumer` (3A.2).
- In step 5 a subject whose container the kernel killed ends its Job as failed (`backoffLimit: 0`, `restartPolicy: Never`, `_consumer.tpl` lines 33 and 45), so its `job_end` is `failed`; the trial goes on to the witness as for any other end.

A trial whose steps 1 to 3 succeeded is `observed`, whatever steps 4 to 6 found; any other trial is `not_attempted` with the reason of the step that stopped it.

Timeline (one trial). The bounds are configured caps, not measurements:
- Render 120 s and apply 60 s per member (`consumer_repeat.py` `RENDER_SECONDS` and `APPLY_SECONDS`). Each member's 480000 ms window starts at its own `Subscribe` (ADR-022 "Stop and observation boundary").
- Readiness: at most 300 s from the start of the witness apply. Pod reads: 30 s each.
- Load: render 120 s, apply 60 s, wait for the Job deadline 1140 s (`charts/parchwell/values.yaml` `loadgen_job_seconds`) plus 90 s, collect 210 s, and on an unknown end a delete of 120 s and a confirm of 30 s (`Phase.run_mode`). The profile offers load for 240 s (3A.2).
- Member ends: waits capped at 900 s from the start of the witness apply, then a 210 s collect each. 900 s covers 300 s of readiness, the 480 s window and the worker's watchdog margin of 120 s after its window (`ConsumerProcessingWorker.cs` line 106, `plan.WindowMs + 120000`), with 0 s to spare; a subject killed for memory ends earlier.
- Final read 300 s; deletes 120 s plus 30 s each.
- Worst case of one trial, the sum of the bounds above with the member waits counted whole: 2 x (120 + 60) + 300 + 2 x 30 + (120 + 60 + 1230 + 210 + 150) + 900 + 2 x 210 + 300 + 2 x 150 = 4410 s (the K02 sum; the bounds are the same, computed by script on 2026-12-20). This is `TRIAL_WORST_CASE_SECONDS`.
- Worst case of the run: the storage access check, at most 1800 s, runs inside `run` and counts against `RUN_BUDGET_SECONDS` 16200 s, which leaves 90 min of the `smoke` job's 360 min for the steps before and after `run`. At the worst case three trials fit the budget and the fourth is `run_budget_exhausted`.
- Expected time: about 12 min per trial and about 45 to 60 min for the `smoke` job (estimate, 2026-12-20, from the K02 smoke run 49924099533, whose `smoke` job took 42.4 min for four trials with the same 480 s window and readiness steps (job 153870221098, 2026-12-16T23:05:05Z to 23:47:29Z, minutes computed by script), plus the 90 s by which this load is longer; not measured).

Whether the load falls inside both windows. The 240 s of load lies inside both 480 s windows only when the time from the later member's `Subscribe` to the start of the load is at most 240 s (computed by script). The evidence records each member's first resource row, which directly precedes its `Subscribe`, and the load generator container's start and end, so a reader can tell for each trial; such a trial still counts as `observed`.

What the limits may show. Each estimate below is labelled and decides nothing; the smoke measures what they assume. The GC heap hard limit defaults to the larger of 20 MB and 75 % of the container limit (S62), so 192 MiB at 256 MiB (computed). The consumer queue may hold up to 64 MiB (S6) outside the GC heap. A trial can therefore end in three ways the evidence distinguishes by the subject container's `reason` and `exit_code`: the kernel kills the container (`OOMKilled`, S59), the runtime raises a managed out-of-memory exception that ends the process with another non-zero exit code (inference; no source read states the exit code), or the subject completes. That holds only for trials whose steps 1 to 3 succeeded: a subject that ends before readiness gives `readiness_not_observed` with `members` null, so its container reason is not recorded. Before the load this is unlikely, because each trial has its own consumer group (`ConsumerProcessingOptions.cs` line 21) and the baseline `auto.offset.reset` is `latest` (`BaselineSettingsCatalog.cs` line 185), so no earlier backlog is fetched; whether .NET starts under 256 MiB is not measured (Q2).

#### 3B.4 Evidence file

`k03-memory-smoke.json` in `<artifacts>/k03-memory-smoke/`, written as the K02 module writes its file (strict JSON, UTF-8, keys sorted):
- `dialect` `"k03_memory_smoke"`, `schema_version` 1, `run_id`, `source_commit`, `scenario` `"K03"`, `configuration` `"C0"`;
- `bounds`: `trials` 4, `limits_mib` `[4096, 1024, 512, 256]`, `readiness_cap_seconds` 300, `poll_interval_seconds` 5, `member_end_cap_seconds` 900, `final_read_cap_seconds` 300, `trial_worst_case_seconds` 4410, `run_budget_seconds` 16200, `row_limit` 64;
- `consumer_storage_access`: as the K02 file holds it, or null when no trial was saved;
- `trials`: four objects, in trial order.

A trial object has exactly the keys of a K02 trial (`docs/operations/k02-cpu-smoke.md` "Evidence file"), with `subject_memory_limit_mib` in place of `subject_cpu_limit_millicores`: `trial`, `subject_memory_limit_mib`, `outcome`, `reason`, `subject_job`, `witness_job`, `readiness` (with `condition_counts`), `loadgen` and `members`. The reasons are the K02 module's `REASONS`.

A member object has exactly the keys of a K02 member object, with two changes:
- `registration`: an object with exactly the five keys of 3A.5 and their values, or null when `registration.json` was not read or lacks one of them.
- `resource`: `rows` (the number of `resource` rows); `first` and `last` (the first and last `resource` row by `row_sequence`, each with exactly `event_utc` and the eight value keys of 3A.5, or null when there is none); and `maximum`, an object with exactly the eight value keys, each the largest non-null value of that key over the rows, or null when no row holds a non-null value.

Every other member key (`pod`, `pod_uid`, `node`, `record_read`, `processed`, `partition_events`, `consumer_errors`, `completion_receipt`, `job_end`, `container`, `pod_phase`, `pod_reason`) keeps its K02 meaning and rule. A `resource` row without the nine keys of 3A.5, or with a value of the wrong type (an integer or null for the eight value keys; a string for `event_utc`), makes the member's read `row_invalid`, and its row-derived keys hold what was read before the row. A row of an unknown kind, including a `statistics` row, is ignored. The module writes no row, log or blob content into the evidence beyond these keys.

#### 3B.5 Exit status

`run` returns 1 when any trial is not `observed`, else 0. A killed subject, a managed out-of-memory exit, partition loss and consumer errors are findings, not failures. `collect` writes the file from saved state even after a failed run, and exits 1 only when it cannot write it.

#### 3B.6 Rehearsal of the smoke

`rehearsal.py`:
- `SUPPORTED` gains `"K03"`; the module docstring names it.
- A rehearsal of `K03` rehearses the memory smoke, not a scenario, in the form commit `70ffd62` (the merge of pull request 926) used for the K02 smoke and pull request 938 later replaced. The module constant is `SMOKE_SCENARIOS = {"K03": ("k03_memory_smoke.py", "k03-memory-smoke", "k03-memory-smoke.json")}`: scenario to module file, evidence directory and evidence file. The runner methods `smoke`, `smoke_reasons` and `rehearse_smoke` return, taking the scenario from that map; `repeat` takes the smoke path only when the scenario is a key of `SMOKE_SCENARIOS`. The K02 names `SMOKE_SCENARIO`, `SMOKE_EVIDENCE` and `smoke_module` stay absent. The path has one configuration named `C0`, for which the runner writes the phase inputs of scenario K03, phase C0, configuration C0, builds the smoke from `k03_memory_smoke.py` with `phase.run` replaced by the emulator as `repeat` does, and calls `run` and then `collect`. It does not call `prepare`. The report entry is `{"configuration": "C0", "outcome": <o>, "verify_wait": null, "root_status": null, "consumer_status": null, "reasons": <r>}`, with `<o>` and `<r>` as plan k02-cpu-smoke 3B.6 sets them. Every other scenario's rehearsal path, K02's included, is unchanged.
- `test_h1_no_smoke_path_remains` (`test_rehearsal.py` lines 363 to 370) keeps its first three assertions (K02's phases are `['C0', 'C1']`; K02 is in `SUPPORTED`; `rehearsal` has no `SMOKE_SCENARIO`, `SMOKE_EVIDENCE` or `smoke_module`). Its second loop, which asserts the runner has no `smoke`, `smoke_reasons` or `rehearse_smoke`, is replaced by `self.assertEqual(['K03'], list(rehearsal.SMOKE_SCENARIOS))`, and one assertion that a K02 rehearsal with a fake `rehearse_smoke` that records its calls never calls it. So the test still fails if K02 regains a smoke path, and it pins that K03 alone has one. This changes an existing test's assertions, which section 5's rule does not permit on its own; Q7 asks Hari to approve it. The K03-consumer scenario plan removes the K03 smoke path when it makes `Rehearsal K03` rehearse the scenario, as pull request 938 did for K02 (section 11).
- The emulator writes the cgroup files of a K03 member host as it writes K02's (`Emulator.write_cgroup`, lines 297 to 315), and in addition `memory.current` and `memory.peak` each holding `0` and a newline, and `memory.events` holding the lines `low 0`, `high 0`, `max 0`, `oom 0`, `oom_kill 0` and `oom_group_kill 0`. The condition at line 353 admits K03 as well as K02 (for example a tuple in place of `CGROUP_SCENARIO`); for K02 the written files are unchanged byte for byte.
- The emulator gains a command form only when the module issues one no existing form matches; each added form gets a row in docs/operations/rehearsal.md and a test (6.2). The implementation notes state which, if any, was added.

What a K03 rehearsal can and cannot show (the issue's live-fact question, answered from the source). The runner starts `containers[0]` of each rendered Job as a host process with `subprocess.Popen` and no resource limit (`rehearsal.py` `Emulator.apply`, lines 317 to 368: no `prlimit`, `ulimit`, `systemd-run` or cgroup write other than the synthetic files of `write_cgroup`). The cgroup files it writes are static text that the member reads as its cgroup, and the pods it reports end with reason `Completed` or `Error` only (`Emulator.pod_object`, lines 428 to 448). So the rehearsal shows that the module's sequence, the K03 registration fields, the memory resource rows, the cgroup file parsing and the evidence file work end to end. It cannot show a memory limit, memory growth, an OOM kill, an `OOMKilled` reason, a managed out-of-memory exit under a limit, or the `workload` pool's cgroup files. A rehearsal is never evidence about K03.

`docs/operations/rehearsal.md`: "The runner" states that `K03` rehearses the memory smoke as above, the lists of rehearsable scenarios gain K03 with that note, and "Limits" gains "A K03 rehearsal runs the memory smoke without memory limits; its memory files are static and no member is killed for memory."

#### 3B.7 Not scientific

The smoke is a diagnostic. It writes nothing under `results/`, has no `expected.yaml`, and produces no archive, judge or candidate. Its telemetry carries `scenario_id` K03, with run IDs that start `k03s-`.

#### 3B.8 Operations page

`docs/operations/k03-memory-smoke.md` states, citing this plan: the purpose; the trial steps and bounds of 3B.3; the evidence keys of 3B.4; the exit status; what the rehearsal shows (3B.6); that the smoke is not scientific; and what each counter means, from L1 and L2 (not as a result). It states that `memory.events` counts are hierarchical and that `memory.peak` may be absent, and that the GC figures from `GetGCMemoryInfo` describe the last collection.

### 3C. `k03-smoke-workflow`

#### 3C.1 Workflow

File `.github/workflows/k03-memory-smoke.yml`. It is `.github/workflows/k02-cpu-smoke.yml` at the base commit with exactly these changes:
- `name: K03 memory smoke`.
- The one input is `confirm_memory_smoke`: `description: Confirm the K03 memory smoke, which applies and destroys the ephemeral environment`, `type: boolean`, `required: true`, `default: false`.
- `smoke` env: `PARCHWELL_SCENARIO: K03`, `PARCHWELL_PURPOSE: k03_memory_smoke`, and `PARCHWELL_CONFIRM_MEMORY_SMOKE: ${{ inputs.confirm_memory_smoke && 'true' || 'false' }}` in place of `PARCHWELL_CONFIRM_CPU_SMOKE`; the `guard` step tests `PARCHWELL_CONFIRM_MEMORY_SMOKE` = `true`. `PARCHWELL_PHASE: C0`, `PARCHWELL_CONFIGURATION: C0` and `PARCHWELL_RUN_KIND: smoke` are unchanged.
- The rehearsal gate step keeps its form, with `PARCHWELL_SCENARIO: K03`.
- The `prepare`, `smoke_run` and `collect` steps run `prepare-k03-memory-smoke`, `run-k03-memory-smoke` and `collect-k03-memory-smoke`; the artifact is `k03-memory-smoke-${{ github.run_id }}-${{ github.run_attempt }}` from `${{ env.PARCHWELL_ARTIFACT_DIRECTORY }}/k03-memory-smoke`.
- The `stop` job's `PARCHWELL_SCENARIO: K03`.
Every other line, including the `parchwell-scenarios` and `parchwell-sweeper` environments, the `parchwell-ephemeral` concurrency group, the 360-minute timeouts and the always-run stop, is unchanged.

#### 3C.2 Rehearsal workflow and gate list

As 2.3 items 2 and 3. After this pull request merges, `require_rehearsal` (`phase.py` line 1841) fails closed for a K03 dispatch without a `Rehearsal K03` success on the dispatched commit.

#### 3C.3 Documentation

`docs/operations/k03-memory-smoke.md` gains "Workflow" in the form of `docs/operations/k02-cpu-smoke.md` "Workflow", with the K03 names and the operator steps (dispatch `scenario-rehearsal.yml` with `scenario` K03 on `main`, wait for `success`, then dispatch this workflow on `main` at the same commit). `docs/operations/rehearsal.md` "The workflow" option list and "The gate" gain K03.

### 3D. The dispatches

After pull request 3 merges, under Hari's approval of this plan with its thumbs-up:
1. Up to 2 runs of `.github/workflows/scenario-rehearsal.yml` on `main` with input `scenario` `K03`, to reach one `success` on the commit to be dispatched. A rehearsal uses GitHub-hosted runners and no Azure resource (`docs/operations/rehearsal.md`).
2. One run of `.github/workflows/k03-memory-smoke.yml` on `main`, at the commit of that rehearsal, with `confirm_memory_smoke` true.
Exhaustion action for both caps: `push -wip and hand off to the next session`. No code is in progress at that point, so the session pushes nothing and posts its handoff under AGENTS.md GOVERNANCE "Handoffs", naming the runs used and the decision Hari must take for any further run. Each dispatch is recorded in a `## Control action` comment with the run link (AGENTS.md hard safety rule 8).

## 4. Requirements

### 4A. `k03-member`

- M1. WHEN `scenarios/K03/scenario.yaml` is loaded THEN it loads, its definition holds `ResourceIntervalsMs` {C0: 1000, C1: 1000}, empty `CpuBound` and `SubjectCpuLimitsMillicores`, window 480000 and deadline 30000, and its profile is `k03-consumer` with processing delay 200 ms.
- M2. WHEN a K03 configuration entry lacks `resource_interval_ms`, holds another key, or holds a non-integer THEN the load fails with `consumer_processing_shape`; WHEN the value is an integer other than 1000 THEN `consumer_processing_literal`; WHEN a configuration is missing THEN `consumer_processing_configurations`; WHEN a configuration has a Kafka override THEN the fixed-overrides check fails (enforced check 1).
- M3. WHEN a K03 member starts THEN its registration marker holds the five keys of 3A.5 in order after `group_id`, with the values read before the consumer is built; a K02 marker and every other scenario's marker are unchanged.
- M4. WHEN a K03 member runs with a resource interval THEN it appends `resource` rows with exactly the keys of 3A.5 in order, at the K02 timing; a K02 row is unchanged.
- M5. WHEN a cgroup memory file is missing, unreadable, larger than 4096 bytes, or not a nonnegative 64-bit integer (for `memory.current` and `memory.peak`), or a `memory.events` key is absent or not such an integer THEN that value is null and nothing throws.
- M6. WHEN a K03 member runs THEN it writes no `statistics` row, and both members process by `Task.Delay`.
- M7. WHEN the load generator, worker options or plan source get K03 with C0 or C1 THEN they accept it; with any other configuration they refuse it as they refuse K02's.
- M8. WHEN the chart renders a consumer member with `consumer_memory_limit_mib` V THEN `limits.memory` is `"<V>Mi"` and `requests.memory` `"<min(1024, V)>Mi"`, CPU unchanged; without it the resources are byte-equal to today's (enforced check 2: V outside 128 to 4096, or the value outside K03 `consumer-subject`, fails schema validation).

### 4B. `k03-smoke-script`

- S1. WHEN `run` executes THEN each trial renders the subject with its trial's memory limit and the witness with none, in that order, and follows the K02 steps.
- S2. WHEN `values` or `render` gets `subject_memory_limit_mib` for a mode other than `consumer-subject` or a scenario other than K03 THEN it raises `subject_memory_limit_unsupported` and runs no command (enforced check 3).
- S3. WHEN `collect` writes the file THEN it has exactly the keys of 3B.4, `bounds.limits_mib` `[4096, 1024, 512, 256]` and four trials.
- S4. WHEN a member's rows are read THEN `resource.first`, `resource.last` and `resource.maximum` follow 3B.4, a malformed `resource` row gives `row_invalid`, and `statistics` rows are ignored.
- S5. WHEN the subject's `pods.json` shows a terminated container with reason `OOMKilled` and exit code 137 THEN the member's `container` is `{"state": "terminated", "reason": "OOMKilled", "exit_code": 137}`, its `job_end` is what the wait returned, and the trial is `observed`.
- S6. WHEN a rehearsal of K03 runs THEN it runs the smoke's `run` and `collect` against the emulator with the K03 phase inputs, writes the K03 memory files for each member host, and reports one entry `C0`; K02 and every other rehearsal are unchanged.

### 4C. `k03-smoke-workflow`

- W1. WHEN the workflow file is compared with `k02-cpu-smoke.yml` THEN it differs only as 3C.1 lists, and its only trigger is `workflow_dispatch`.
- W2. WHEN `REHEARSAL_GATED`, `WORKFLOWS`, `check-offline.sh` and the rehearsal input are read THEN each holds the K03 entry of 2.3.

## 5. Invariants and safety rules

- No pull request dispatches a workflow, applies or destroys infrastructure, or holds Azure credentials (AGENTS.md hard safety rules 2 and 3). The dispatches of 3D run only after Hari's approval and its thumbs-up.
- No identity, network, role or private endpoint changes. The subject's memory limit only lowers a container's resources.
- No Kafka client setting changes; K03's consumer settings are the baseline's.
- No expected outcome, verdict or file under `results/` changes (AGENTS.md "Verdict integrity").
- The K02 smoke, the K02 scenario path and every other scenario's worker, chart and rehearsal output are unchanged; tests pin the K02 marker, row and cgroup files byte for byte.
- At most one ephemeral environment: the workflow keeps the `parchwell-ephemeral` concurrency group and the always-run stop job (AGENTS.md hard safety rules 5 and 6).
- Standing fixture rule. When an existing test's fixture is rejected by a check this plan adds or tightens (the loader's K03 entry and the existing negative item lists, the chart schema rule and scenario lists, phase.py's refusal, the `SCENARIOS` and `CONSUMER_SCENARIOS` pins, the workflow lists), the implementer does exactly one of: (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce. The rule never permits removing a case, loosening an assertion or changing a check. The pull request's implementation notes list each such change with the check that forces it; the cold review and Codex review check each listed change ([#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567) point 2). An assertion that lists scenarios gains `K03` after `K02` and nothing else.

## 6. Test map

### 6.1 `k03-member`

- M1, M2: `K03ConsumerProcessingDefinitionTests` loads the packaged file and asserts the definition of M1; one case each for a missing key, an extra key (`processing: cpu_bound`), a string `"1000"`, the value 999 and 1001 (boundary either side), a missing C1, and a `C1: {queued.max.messages.kbytes: 32768}` override, with the error codes of M2. The negative item lists of the existing per-item definition tests gain K03 under the fixture rule.
- M3: a worker test with a temporary cgroup root and an injected runtime (server GC false, total available 3221225472) asserts the K03 marker's keys in order: the common keys, `group_id`, `cgroup_v2`, `cpu_max`, `memory_max`, `server_gc`, `gc_total_available_memory_bytes`, `effective_settings`, `registered_utc`, with `memory_max` `"268435456"`. A K02 case asserts the K02 marker is byte-equal to its existing expected text.
- M4: with files `memory.current` `104857600`, `memory.peak` `134217728`, `memory.events` `low 0\nhigh 0\nmax 3\noom 1\noom_kill 0\noom_group_kill 0\n` and GC values 50331648, 67108864 and 83886080, a K03 row's text equals `{"schema_version":1,"kind":"resource","instance_id":"<pod>","row_sequence":<n>,"memory_current":104857600,"memory_peak":134217728,"memory_events_max":3,"memory_events_oom":1,"memory_events_oom_kill":0,"gc_total_memory_bytes":50331648,"gc_heap_size_bytes":67108864,"gc_committed_bytes":83886080,"event_utc":"<time>"}`; first row before `Subscribe`, last after close and before the receipt, as the K02 tests assert.
- M5: cases for a missing `memory.peak` (null), `memory.current` text `max` (null), a 4097-byte `memory.events` (all three null), `memory.events` without `oom` (that key null), and `memory.current` `18446744073709551616` (above 64 bits, null).
- M6: a K03 worker run with a statistics callback writes no `statistics` row; processing uses the delay path (the K02 CPU-bound test's assertion, negated).
- M7: `C03AdmissionTests` gains K03 C0 and C1 accepted, K03 C2 refused; options and plan source tests gain the same.
- M8: `test_consumer_chart.py` renders V = 256 (request `256Mi`, limit `256Mi`), V = 1024 (`1024Mi`, `1024Mi`), V = 4096 (`1024Mi`, `4096Mi`), and no value (byte-equal resources); schema cases refuse 127 and 4097, accept 128 and 4096, and refuse the value for K03 `consumer-witness` and for K02 `consumer-subject`. `EnrichmentScenarioPackagingTests` `InlineData("K03")`; `ChartContractTests` gains K03.

### 6.2 `k03-smoke-script`

`test_k03_memory_smoke.py`, against stub commands and a fake clock, in the form of `test_k02_cpu_smoke.py`:
- S1: the rendered subject values carry `consumer_memory_limit_mib` 4096, 1024, 512 and 256 in trials 1 to 4; the witness's carry none.
- S2: `test_phase.py` cases: the keyword with `consumer-witness`, with `loadgen`, and with scenario K02 each raise `subject_memory_limit_unsupported` with no command run; with K03 `consumer-subject` the value reaches `runtime`. `test_k03_memory_smoke.py` asserts `('K02', 'K03') == phase.CONSUMER_SCENARIOS[-2:]` and `{'C0': 'C0'} == phase.SCENARIOS['K03']`.
- S3: the written file's top-level, bounds, trial and member key sets equal 3B.4's exactly.
- S4: rows `first`, `last` and `maximum` for three rows with `memory_current` 1, 3, 2 give `maximum.memory_current` 3; all-null `memory_peak` gives `maximum.memory_peak` null; a row with `memory_current` `"1"` gives `row_invalid`; a `statistics` row is ignored.
- S5: a `pods.json` with `state.terminated` `{"reason": "OOMKilled", "exitCode": 137}` for the subject gives S5's `container`; the trial is `observed` and `run` returns 0 when the other trials are observed.
- S6: `test_rehearsal.py`: a K03 rehearsal with a fake smoke reports one `C0` entry; the K03 member host's directory holds the six files with the 3B.6 text; the K02 host's directory holds exactly its four existing files with unchanged text; `test_h1_no_smoke_path_remains` as 3B.6 sets it.

### 6.3 `k03-smoke-workflow`

`test_k03_memory_smoke_workflow.py`: the workflow parses; its triggers are exactly `workflow_dispatch`; the parsed document equals `k02-cpu-smoke.yml`'s with the 3C.1 changes applied (a structural diff test, as `test_k02_cpu_smoke_workflow.py` does). `test_phase.py`: `REHEARSAL_GATED` ends with `"K03"`. The `test_dispatch_state.py`, `test_storage_readiness_workflow.py` and `test_workflow.py` changes of 2.3 item 6.

## 7. Deployment assumptions

Live facts read for this plan (docs/agents/factory-planning.md "Live facts"):
- cgroup v2 on the `workload` pool, and `memory.max` as the member reads it. Read: artifact 17062250715 (`k02-cpu-smoke-49924099533-1`) of run [49924099533](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/49924099533), head `72ad2895444a316905c46e7291bd05058746e3de`, 2026-12-16, read through REST as data. Result: in all four trials both members registered `cgroup_v2` true and `memory_max` `"4294967296"` (the chart's `4Gi`), on node `aks-workload-29100019-vmss00001y`. The marker is written once at start, on a fresh pod and before load (idle).
- The rehearsal runner's memory limit: none. Read: `infra/scripts/phase/rehearsal.py` at the base commit (3B.6). This is a repository file, not a deployed state.

Assumptions no test covers and no read shows, for Hari to accept by name (Q5):
- D1. `memory.peak` exists in the `workload` pool's container cgroups. Not shown: the K02 smoke did not read it. If it does not, the field is null in every row (M5) and the smoke shows it; nothing in this plan depends on it.
- D2. `GC.GetGCMemoryInfo().TotalAvailableMemoryBytes` read before the first collection reflects the container limit. L2 describes it "when the last garbage collection occurred". If it does not, the registration value is 0 or another value and is recorded only.
- D3. A container the kernel kills for memory is reported in the pod JSON that `lifecycle.sh collect-job` writes with `state.terminated.reason` `OOMKilled`. S59 and S67's sources state the reason; the K02 smoke showed `terminated` states with reason `Completed` in the same file (the read above), not an `OOMKilled` one. The smoke shows it; if it does not, the K03-consumer plan cannot use Amendment 3's "OOM ending" as written, and its planning session raises that to Hari.
- D4. Event Hubs accepts the `k03-consumer` load (about 0.97 MB per second, estimate, 3A.2) from one load generator. If it does not, the `loadgen` outcome or the trial's processed counts show it, and the K03-consumer plan picks another load.

## 8. Acceptance commands

- A1 (each pull request): `./scripts/verify-dotnet.sh --tier fast` on `k03-member` (partial run; the architecture tests included through a run with no `--project`), and `python3 -m unittest discover -s infra/scripts/phase/tests -p 'test_*.py'` and `python3 -m unittest discover -s infra/scripts/tests -p 'test_*.py'` on all three. Evidence: exit 0 and the test counts in the implementation notes.
- A2 (`k03-member`): `bash charts/parchwell/tests/check.sh` (it runs `test_consumer_chart.py`; `check-offline.sh` runs it in CI). Evidence: exit 0 with the 6.1 M8 cases.
- A3 (`k03-member`): `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --base $(git merge-base origin/main HEAD) --head HEAD --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`, the form plan k02-cpu-smoke A3 used. Evidence: `qualified` after 3A.8.
- A4 (`k03-smoke-script`): `PARCHWELL_SCENARIO=K03 python3 infra/scripts/phase/phase.py rehearse` on a host with Docker. Evidence: `rehearsal K03 result=pass` with one `C0` entry. Without a Docker host, the hosted `Rehearsal K03` run of 3D is the evidence and the implementation notes say so.
- A5 (`k03-smoke-workflow`): `bash infra/scripts/lifecycle/check-offline.sh`. Evidence: exit 0, actionlint clean for `k03-memory-smoke.yml`.
- A6 (every pull request): `npm run check:docs` (docs/agents/pull-requests.md rule 8).
- A7 (after merge, 3D): the `Rehearsal K03` run concluded `success`, then the smoke run concluded with its evidence artifact uploaded. Evidence: the run links in the control action.

The hosted `.NET verification` check on each final head is the pre-merge gate (docs/agents/pull-requests.md "Verification gates").

## 8a. Plan-check answers (docs/agents/factory-planning.md step 1)

- (a) Effort that scales with a number unknown at planning time: the dispatches (capped in 3D at 2 rehearsals and 1 smoke); the rows per member (bounded by the 480 s window and the 64-row `ROW_LIMIT` of the evidence); the fixture changes under section 5's rule (bounded by the files of section 2). No other.
- (b) Stricter than the parent: none. ADR-022 Amendment 3 names `memory.current` and the GC heap size; this plan records six more values (Q4), which decide nothing.
- (c) Tests that depend on code, data or behaviour neither on `main` nor in the pull requests: none. The smoke's live observations are D1 to D4, which no test depends on.
- (d) Routes: (1) the hosted `.NET verification` check (`.github/workflows/dotnet-verification.yml`) runs every test of pull request 1, including the architecture tests and the packaging tests that the new `Content` lines satisfy; (2) `infra/scripts/lifecycle/check-offline.sh`, which pull request 3 extends at lines 54, 161 and 164, and which runs the chart tests of A2 in the hosted check (`.github/workflows/dotnet-verification.yml` line 416); (3) the C5 runtime qualification (A3), cleared by the `renew` of 3A.8; (4) `scenario-rehearsal.yml` and `require_rehearsal` (`phase.py` lines 1837 to 1860), extended by 2.3; (5) `dispatch-state.py` `WORKFLOWS` for the sweeper, extended by 2.3; (6) the `parchwell-scenarios` environment, which admits only `main` (docs/adr/ADR-023.md). Later steps the goal depends on: none beyond the smoke run; the K03-consumer scenario plan is a separate plan (section 11).
- (e) Inputs of each check this plan defines: check 1 (loader) reads its expected key set, the value 1000 and its K03 rule from reader constants and from the requested inventory ID, which the file's `id` must equal (`DefinitionReader.cs` line 34). It reads the set of configurations it expects from the same scenario file (`ConsumerProcessingDefinitionReader.cs` lines 77 to 82), so a K03 file without C1 in either place would load. That cannot reach a member: the only K03 file a worker reads is the packaged `scenarios/K03/scenario.yaml`, and test M1 (6.1) asserts that its definition holds C0 and C1. Check 2 (chart schema) reads its bounds from the schema file and selects its rule from `scenario_id` and `runtime.mode` in the values document it judges. `Phase.values` writes those two values, with the scenario from `phase.json` and the mode from its caller, and check 3 refuses the limit for any other pair before a values file is written; the M8 refusals (K03 `consumer-witness`, K02 `consumer-subject`) and S2 show it. Check 3 (phase.py) reads the scenario from `phase.json` written by `prepare`, and the mode from the caller's argument, not from the rendered values it would produce. The smoke's `resource` row check (3B.4) reads its key set and types from module constants (3A.5), not from the rows it judges; S4's row with `memory_current` `"1"` shows it.

## 9. Sources

Rule 1 tool: the planning session read L1 and L2 on 2026-12-20, L1 with `curl` of the raw file at the pinned commit and line numbers counted by `grep -n` and `sed -n`, L2 through a web-fetch subagent whose quotes are given verbatim above.
- S6, S59, S61, S62, S67: docs/blueprint.md sources table (lines 867, 924, 926, 927, 932).
- L1: Linux kernel documentation, [Control Group v2](https://github.com/torvalds/linux/blob/e1a93c1918306748a44cba93fdb3acc0cbfc2c68/Documentation/admin-guide/cgroup-v2.rst), at commit `e1a93c1918306748a44cba93fdb3acc0cbfc2c68` (the S61 commit), `memory.current` lines 1328 to 1333, `memory.max` lines 1407 to 1412, `memory.peak` lines 1471 to 1478, `memory.events` lines 1499 to 1539. Read 2026-12-20. This plan adds no row to the blueprint's table, which is Hari-only; the K03-consumer scenario plan proposes the row if its decision rules rely on these files.
- L2: .NET API documentation, read 2026-12-20: [GCSettings.IsServerGC](https://learn.microsoft.com/en-us/dotnet/api/system.runtime.gcsettings.isservergc) ("Value"); [GCMemoryInfo.TotalAvailableMemoryBytes](https://learn.microsoft.com/en-us/dotnet/api/system.gcmemoryinfo.totalavailablememorybytes) (summary and "Remarks"); [GC.GetTotalMemory](https://learn.microsoft.com/en-us/dotnet/api/system.gc.gettotalmemory) (summary and "Returns"); [GCMemoryInfo.HeapSizeBytes](https://learn.microsoft.com/en-us/dotnet/api/system.gcmemoryinfo.heapsizebytes) ("Value"); [GCMemoryInfo.TotalCommittedBytes](https://learn.microsoft.com/en-us/dotnet/api/system.gcmemoryinfo.totalcommittedbytes) (summary and "Remarks"). The `GC.GetGCMemoryInfo()` page states only "Gets garbage collection memory information"; that its properties describe the last collection comes from the property pages.

## 10. Open questions for Hari

Each names the recommended answer, which the literal text above already carries, and the main alternative.

1. Plan shape. Recommended: this smoke plan first, then a separate K03-consumer scenario plan written from its result, as K02 did. Alternative: one plan for smoke and scenario.
2. Trial limits. Recommended: 4096 (the chart's limit, C0), 1024, 512 and 256 MiB. The lowest is above the GC's 20 MB floor (S62) and the 64 MiB consumer queue (S6); whether .NET with the consumer starts under 256 MiB is not known. Alternative: other values, or five trials (one more trial adds about 12 min, estimate, 3B.3).
3. Load. Recommended: the new `k03-consumer` profile of 3A.2 (30 attempts per second for 240 s, `c01-consumer` payloads, 200 ms processing), estimated to leave about 74 MiB of backlog on the subject. Alternative: `c07-consumer` unchanged, which the estimate shows cannot fill the 64 MiB queue.
4. Recorded values. Recommended: record `memory.peak`, the `memory.events` counts `max`, `oom` and `oom_kill`, and three GC figures in each K03 resource row, beyond the `memory.current` and GC heap size that ADR-022 Amendment 3 names, so that the scenario plan can define the GC heap size from measured values. Alternative: only the two values the ADR names, with `GC.GetTotalMemory(false)` as the GC heap size.
5. Deployment assumptions D1 to D4 (section 7): accept each by name for the smoke, which observes each.
6. Dispatches. Recommended: approve the 3D runs (up to 2 `Rehearsal K03` runs and 1 `k03-memory-smoke.yml` run, on `main`, after pull request 3 merges), with the thumbs-up docs/agents/factory.md "Item lifecycle" step 3 requires. Estimated environment time: about 1 to 1.5 h (estimate, 2026-12-20, from the K02 smoke's 42.4 min `smoke` job plus the apply and destroy of run 49924099533; not measured).

7. The rehearsal requirement test. Recommended: change `test_h1_no_smoke_path_remains` as 3B.6 sets, so it still forbids a K02 smoke path and pins that K03 alone has one, until the K03-consumer scenario plan replaces the K03 smoke path with the scenario rehearsal. Alternative: gate the smoke workflow on a rehearsal of something other than the smoke, which no runner path offers today, or dispatch the smoke without a rehearsal, which #736 forbids.

## 11. Deferred work

| Item | On the verdict path? | Responsible step | Stage and prerequisites | Completion evidence | Gate it blocks |
|---|---|---|---|---|---|
| K03-consumer scenario plan: C1, the load, hypotheses, decision rules, expected outcome, subject memory limit per configuration, workflow admission, verifier, rehearsal of the scenario | Yes | A planning session of #946 (`plan-pr`), after the smoke's evidence exists | After pull request 3 merges and the 3D smoke run completes; deferral is required because C1 comes from the smoke (decision 7680251244 point 5) | An approved contract-grade plan on #946 | The K03-consumer dispatch |
| C5 mutation sizing, acceptance on `main` and a full-suite campaign on which `prove` reports `equivalent`, for the K03 verifier target (docs/operations/verifier-mutation.md "Full-suite check before publication"; #922 control actions 7854544764 and 7877787448) | Yes | The K03-consumer scenario plan budgets each run; its implementation runs them | After the K03 verifier pull request; the plan's caps and exhaustion actions apply. That acceptance run's commit includes pull request 1 of this plan, whose mutation shared inputs (3A.8) need a passing applicable run on `main` before any evidence pack is published (docs/agents/factory-scenarios.md "Evidence pack") | Passing runs on `main` linked in the evidence pack | K03-consumer publication |
| The definition of the GC heap size and the outside-heap difference (ADR-022 Amendment 3 consequence) | Yes | The K03-consumer scenario plan, from the smoke's values (Q4) | After the smoke | The plan's decision rules | That plan's approval |
| How K03's producer, heap and GC mode dispatches are identified as scenarios: the loader admits only `K03` (`ScenarioLoader.cs` lines 31 to 38), which this plan uses for the consumer dispatch | Yes, for those dispatches | The K03-producer plan | Before its first pull request | That plan's scenario layout, approved by Hari | K03-producer plan approval |
| Removal of the K03 smoke rehearsal path, and `test_h1_no_smoke_path_remains` extended to forbid it, when `Rehearsal K03` rehearses the K03 scenario (Q7) | Yes | The K03-consumer scenario plan, as plan k02-run pull request 5 did for K02 | Before that plan's first scenario dispatch | `test_h1_no_smoke_path_remains` asserting no smoke path for K02 or K03 | That dispatch's rehearsal gate |
| Whether an `OOMKilled` reason appears in our pod evidence (D3) | Yes | This smoke | The 3D run | The subject's `container` in the evidence of any trial whose subject was killed | K03-consumer plan approval |

## 12. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it would need to change any literal in section 3, any requirement or the file scope; when A3 reports a mutation target re-measurement; or when a test in section 6 cannot pass on the pinned contracts.

## 13. Size estimate

Estimates, 2026-12-20, by analogy with the K02 smoke's merged pull requests (925: 25 files, 956 insertions and 37 deletions; 926: 9 files, 1393 and 14; 927: 12 files, 436 and 19; read with `git show --stat`), not measured:
- `k03-member`: about 22 files, 700 to 900 changed lines.
- `k03-smoke-script`: about 8 files, 900 to 1200 changed lines (smaller than 926 because the module reuses the K02 module).
- `k03-smoke-workflow`: about 12 files, 400 to 450 changed lines.

## Reading list

```reading-list
base 998ccc67fc0bf087a90bef60d337e6f0f41a97f2
change scenarios/K03/scenario.yaml
change scenarios/profiles/k03-consumer.yaml
change src/Parchwell.Scenarios/Loading/ConsumerProcessingDefinitionReader.cs
change src/Parchwell.Scenarios/Contracts/ScenarioContracts.cs
change src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingOptions.cs
change src/Parchwell.Enrichment/ConsumerProcessing/ScenarioConsumerProcessingPlanSource.cs
change src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingPlan.cs
change src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingWorker.cs
change src/Parchwell.Enrichment/ConsumerProcessing/ConsumerRecordCodec.cs
change src/Parchwell.Enrichment/ConsumerProcessing/CgroupReader.cs
change src/Parchwell.Enrichment/ConsumerProcessing/ProcessRuntime.cs
change src/Parchwell.Enrichment/Parchwell.Enrichment.csproj
change src/Parchwell.LoadGen/Parchwell.LoadGen.csproj
change src/Parchwell.LoadGen/Run/Input/LoadGenHostOptions.cs
change charts/parchwell/templates/_consumer.tpl
change charts/parchwell/values.schema.json
change charts/parchwell/tests/test_consumer_chart.py
change tests/Parchwell.LoadGen.Tests/Host/C03AdmissionTests.cs
change tests/Parchwell.ArchitectureTests/DeploymentContracts/EnrichmentScenarioPackagingTests.cs
change tests/Parchwell.ArchitectureTests/DeploymentContracts/ChartContractTests.cs
change docs/operations/scenario-contract.md
change docs/operations/chart-contract.md
change tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json
change infra/scripts/phase/k03_memory_smoke.py
change infra/scripts/phase/phase.py
change infra/scripts/phase/rehearsal.py
change infra/scripts/phase/tests/test_k03_memory_smoke.py
change infra/scripts/phase/tests/test_rehearsal.py
change infra/scripts/phase/tests/test_phase.py
change infra/scripts/phase/tests/test_workflow.py
change docs/operations/k03-memory-smoke.md
change docs/operations/rehearsal.md
change .github/workflows/k03-memory-smoke.yml
change .github/workflows/scenario-rehearsal.yml
change infra/scripts/lifecycle/dispatch-state.py
change infra/scripts/lifecycle/check-offline.sh
change infra/scripts/tests/test_dispatch_state.py
change infra/scripts/phase/tests/test_storage_readiness_workflow.py
change infra/scripts/tests/test_k03_memory_smoke_workflow.py
section docs/adr/ADR-022.md lines 148-181
section docs/blueprint.md lines 735-750
section scenarios/K02/scenario.yaml lines 1-43
section scenarios/profiles/c01-consumer.yaml lines 1-22
section scenarios/profiles/c07-consumer.yaml lines 1-21
section src/Parchwell.Scenarios/Loading/ScenarioLoader.cs lines 26-38
section src/Parchwell.Scenarios/Loading/ConsumerProcessingDefinitionReader.cs lines 36-170
section src/Parchwell.Scenarios/Loading/ConsumerProcessingDefinitionReader.cs lines 264-290
section src/Parchwell.Scenarios/Contracts/ScenarioContracts.cs lines 155-184
section src/Parchwell.Enrichment/ConsumerProcessing/CgroupReader.cs lines 1-73
section src/Parchwell.Enrichment/ConsumerProcessing/ProcessRuntime.cs lines 1-35
section src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingWorker.cs lines 1-125
section src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingWorker.cs lines 195-205
section src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingWorker.cs lines 305-315
section src/Parchwell.Enrichment/ConsumerProcessing/ConsumerRecordCodec.cs lines 1-90
section src/Parchwell.Enrichment/ConsumerProcessing/ScenarioConsumerProcessingPlanSource.cs lines 1-65
section src/Parchwell.LoadGen/Run/Input/LoadGenHostOptions.cs lines 55-70
section src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs lines 155-166
section charts/parchwell/templates/_consumer.tpl lines 1-80
section charts/parchwell/templates/_consumer.tpl lines 135-140
section charts/parchwell/values.schema.json lines 70-80
section charts/parchwell/values.schema.json lines 1265-1290
section infra/scripts/phase/k02_cpu_smoke.py lines 1-95
section infra/scripts/phase/k02_cpu_smoke.py symbol Smoke.prepare
section infra/scripts/phase/k02_cpu_smoke.py symbol Smoke.start_members
section infra/scripts/phase/phase.py lines 26-42
section infra/scripts/phase/phase.py symbol Phase.values
section infra/scripts/phase/phase.py symbol Phase.render
section infra/scripts/phase/phase.py lines 1835-1860
section infra/scripts/phase/rehearsal.py lines 1-40
section infra/scripts/phase/rehearsal.py symbol Emulator.write_cgroup
section infra/scripts/phase/rehearsal.py symbol Emulator.apply
section infra/scripts/phase/rehearsal.py symbol Emulator.pod_object
section infra/scripts/phase/rehearsal.py symbol Rehearsal.repeat
section infra/scripts/phase/tests/test_workflow.py lines 136-140
section infra/scripts/phase/tests/test_workflow.py lines 1020-1024
section .github/workflows/k02-cpu-smoke.yml lines 1-60
section .github/workflows/scenario-rehearsal.yml lines 10-22
section infra/scripts/lifecycle/dispatch-state.py lines 17-21
section infra/scripts/lifecycle/check-offline.sh lines 52-56
section infra/scripts/lifecycle/check-offline.sh lines 159-166
section infra/scripts/tests/test_dispatch_state.py lines 85-95
section infra/scripts/tests/test_dispatch_state.py lines 190-195
section infra/scripts/phase/tests/test_storage_readiness_workflow.py lines 30-42
section docs/operations/k02-cpu-smoke.md heading K02 CPU smoke
section docs/operations/k02-cpu-smoke.md heading Trials and bounds
section docs/operations/k02-cpu-smoke.md heading Evidence file
section docs/operations/k02-cpu-smoke.md heading Rehearsal
section docs/operations/k02-cpu-smoke.md heading Workflow
section docs/operations/rehearsal.md heading The runner
section docs/agents/factory-control.md heading Plan approval
section docs/agents/factory.md heading Item lifecycle
section docs/agents/factory.md heading Act or ask
section charts/parchwell/values.yaml lines 99-102
section infra/scripts/phase/consumer_repeat.py lines 48-66
section infra/scripts/phase/consumer_repeat.py lines 106-118
section src/Parchwell.Enrichment/Program.cs lines 1-60
section .github/workflows/dotnet-verification.yml lines 404-420
section docs/operations/verifier-mutation.md heading Full-suite check before publication
section docs/adr/ADR-023.md lines 1-16
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py lines 790-800
section charts/parchwell/tests/check.sh lines 1-16
section src/Parchwell.Kafka/Configuration/FrozenInventory.cs lines 20-34
section tests/Parchwell.Enrichment.Tests/ConsumerProcessing/K02CgroupAndResourceRowTests.cs lines 1-60
section tests/Parchwell.Enrichment.Tests/ConsumerProcessing/K02CpuBoundProcessingTests.cs lines 165-215
section tests/Parchwell.Enrichment.Tests/ConsumerProcessing/K02StatisticsRowTests.cs lines 165-175
section infra/scripts/tests/test_k02_cpu_smoke_workflow.py lines 1-40
section infra/scripts/phase/tests/test_rehearsal.py lines 360-372
section infra/scripts/phase/tests/test_c06_static_smoke.py lines 408-412
section src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingOptions.cs lines 15-35
change infra/scripts/phase/tests/test_k02_cpu_smoke.py
change infra/scripts/phase/tests/test_c06_static_smoke.py
```
