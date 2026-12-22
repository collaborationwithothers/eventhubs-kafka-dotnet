Revision: 2

Changes since revision 1 (`1170d35d02d2260b10a99cedad89df1854cd7ddf`), for [plan check 7961320041](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/982#issuecomment-7961320041):
- Finding 1: 3D.1 lists the upload path.
- Finding 2: the output root is a worker constant, not a setting. The rehearsal host gets its own root from a rehearsal variable (3B.2, 3B.8, 3C.6).
- Finding 3: each journal writer numbers its own records, so a kill between two writers leaves no false gap and ADR-024's lock rule is kept (3B.4, 3C.4, P7).
- Finding 4: trial n is repeat n (3C.3, S1).
- Finding 5: the `stop` job repeats the policy cleanup, so the loss of the smoke runner leaves no policy (3C.2, 3D.1, S6, W1). What remains is named risk D8.
- Finding 6: section 7 states the connection and load of each assumption. D7 and D8 are new.
- Finding 8 and the non-blocking findings: the count of memory keys, the reading list, and the publisher's order, which now follows ADR-024 (3B.5).

This revision changes contracts, so it gets a fresh check.

# Plan: K03 producer stall smoke (k03-producer-smoke)

This plan builds the producer subject of docs/adr/ADR-024.md and one diagnostic smoke for it. The smoke stalls a producer's delivery to Event Hubs four times, in both stall modes and at two memory limits, and records whether the queue fills, which container the kernel kills and whether the journal survives. Its evidence lets the later K03-producer scenario plan fix the stall mode, the lower memory limit and the expected outcome; it publishes nothing and decides no verdict.

Base commit: `main` at `4a066145f92fec7bdc92cb7414edb353f2e468ac` (the merge of pull request 980). Every repository citation is read at that commit unless another ref is named. Plan branch `claude/982-plan`.

## 1. Goal and authority

Goal. After the four pull requests merge, one `Rehearsal K03-producer` run passes on a `main` commit, and one dispatch of `.github/workflows/k03-producer-smoke.yml` on that commit produces `k03-producer-smoke.json` with four trials. That file answers the live facts of the issue that need the cluster (section 3C.5 maps each fact to its key).

The issue's `Outcome` (#982, updated 2026-12-22T17:28:11Z):

> A published result says whether, with delivery to Event Hubs stalled, a producer at a lower pod memory limit is killed for memory before `Produce` reports `Local_QueueFull`, compared with the same producer at the baseline memory limit. The result rests on evidence that survives the kill, and it fixes the lower limit that K03-heap and K03-gcmode reuse.

The issue's `Acceptance criteria`, each with the plan that meets it:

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

The issue lists these as bullets; the numbers are this plan's. This plan meets 1, and 6, 7, 8 and 10 for the smoke; for 8, the loss of both workflow jobs is the named risk D8. It prepares 2: the four trials use one rate and payload and cover both stall modes, so whichever mode the scenario takes has a smoke at the same rate, payload and mode. Criteria 3, 4, 5 and 9, and 6 to 8 for the scenario run, belong to the K03-producer scenario plan (section 11).

Authority, in creation order (`python3 scripts/issue-context.py catchup --issue 982 --role planning`, exit 0, complete; `python3 scripts/decision-log.py --issue 982 --issue 911`, exit 0, 27 comments; both 2026-12-22):
- The issue body of #982, split entry 6 of #911. Its ten predecessor pull requests, 917, 918, 920, 921, 957, 961, 962, 965, 969 and 980, are merged (REST read, 2026-12-22).
- [#982 decision 7960802112](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/982#issuecomment-7960802112) links and adopts nine #911 decisions. Those this plan rests on:
  - [7680251244](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680251244) point 5: each plan chooses its C1 memory limit from a smoke. Point 6: Hari states that the workflow identity has cluster admin.
  - [7680363449](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680363449): K03 tests the producer half.
  - [7680406943](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680406943) point 1: one dispatch of two configurations for the producer half.
  - [7680537128](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680537128) point 2: a dedicated topic in the ephemeral layer. Point 5: the stall is a workflow-applied NetworkPolicy after a warm-up delivery; "If the smoke shows that established connections survive it, the run starts blocked instead."
  - [7680682399](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680682399): the split; the `ready-for-agent` label on #911 is the item approval; Claude Code implements.
  - [7680779863](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680779863) point 4 (the rehearsal extension), point 5 (check before the smoke whether librdkafka counts messages queued before metadata) and point 6 (the payload must not trip the message cap first).
  - [7688749440](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7688749440) point 2: Hari accepts by name `loadgen`'s Data Sender grant on the dedicated topic. Point 4: exit code 70. Point 5: the late-delivery time comes from this item's smoke.
- docs/adr/ADR-024.md, the design. docs/adr/ADR-003.md line 13 (the grant), docs/adr/ADR-020.md lines 19 and 20 (the publisher starts no process; the workflow applies and deletes the policy).
- docs/agents/factory-planning.md step 1: "A plan that changes live infrastructure is not approvable until a live smoke run of that design exists. A smoke-only pull request may precede plan approval for this purpose."

Reading taken. The smoke is planned first, as its own plan with its own approval, and the scenario plan follows its result. That is the form K02 (#922) and K03-consumer (#946) used, and the live-infrastructure rule above requires a smoke before the scenario plan can be approved. The worker, chart and topic built here are the ones the scenario uses, so nothing is built twice.

Approval route. The plan names a run of a workflow that uses the `parchwell-scenarios` environment, and changes `infra/ephemeral/identity.tf` and `.github/workflows/`. It is reserved to Hari (docs/agents/factory-control.md "Plan approval", items 2 and 4), and its `## Approval` needs his thumbs-up (docs/agents/factory.md "Item lifecycle" step 3).

## 1a. Plan template

```
Item: K03 native memory and pod limits, producer half: stall smoke (diagnostic, before the K03-producer scenario plan)
Hypothesis: none decided. Recorded only.
Decision rules: recorded only; the evidence decides no validity and no verdict.
Configurations: one harness configuration, C0. Four trials vary the stall mode and the producer's memory limit (3C.3).
Fault injected: an egress NetworkPolicy that blocks the Event Hubs private endpoint address for the trial's pod only.
Measures: the evidence file of 3C.4.
Repeats: 4 trials in one dispatch, one per combination (a diagnostic, not a scientific run).
Repeat timeline: section 3C.3, "Timeline".
Harness changes needed: the dedicated topic (3A); the producer subject, the publisher and their Job (3B); the smoke module and a two-container rehearsal (3C); the smoke workflow (3D).
Enforced checks: (1) the worker settings check (3B.2); (2) the chart schema rules (3B.7); (3) phase.py's producer_subject refusal (3C.1); (4) the publisher's journal size limit (3B.5); (5) the smoke's journal and manifest check (3C.4).
Expected outcome file: none; the smoke is not scientific.
```

## 2. Scope

Four pull requests, merged in this order. Each merges green on its own and is built after the one before it has merged.

### 2.1 Pull request 1: `k03p-topic`

1. `infra/ephemeral/variables.tf`, `infra/ephemeral/eventhubs.tf`, `infra/ephemeral/identity.tf` (3A). `identity.tf` is Hari-only (.github/CODEOWNERS), so Hari merges.
2. `tests/terraform/ephemeral/main.tftest.hcl` (6.1).

Size estimate (2026-12-22, by comparison with the `archive_smoke_enabled` switch): 4 files, about 130 lines.

### 2.2 Pull request 2: `k03p-worker`

1. `src/Parchwell.LoadGen/ProducerSubject/` (new folder and namespace; the two entry points in `ProducerSubjectHost.cs`, other file names are the implementer's) and `src/Parchwell.LoadGen/Program.cs` (the three arguments of 3B.1). No new project, package or project reference.
2. `charts/parchwell/templates/_producer-subject.tpl` (new), `charts/parchwell/templates/jobs.yaml` (one branch), `charts/parchwell/values.yaml` (one `bounds` block), `charts/parchwell/values.schema.json` (3B.6, 3B.7).
3. Tests: `tests/Parchwell.LoadGen.Tests/ProducerSubject/` (new); `tests/Parchwell.LoadGen.Tests/Rehearsal/LoadGenRehearsalHost.cs`, `RehearsalEnvironment.cs`, `LoadGenRehearsalStores.cs` and `LoadGenRehearsalStoresTests.cs` (3B.8); `charts/parchwell/tests/test_producer_subject_chart.py` (new), `charts/parchwell/tests/check.sh` (one line), `charts/parchwell/tests/test_loadgen_host.py` (one case); `tests/Parchwell.ArchitectureTests/DeploymentContracts/ChartContractTests.cs` (the `scenario_id` list gains `K03-producer` after `K03`).
4. `docs/operations/chart-contract.md` (one section) and `docs/operations/k03-producer-subject.md` (new: the journal, manifest and receipt formats of 3B).

Size estimate (2026-12-22, by comparison with the B10 abrupt slice): about 20 files, about 2200 lines.

### 2.3 Pull request 3: `k03p-smoke-script`

1. `infra/scripts/phase/k03_producer_smoke.py` (new).
2. `infra/scripts/phase/phase.py`: `SCENARIOS`, `Phase.values`, `Phase.render` and the `smoke` table in `main` (3C.1). Nothing else.
3. `infra/scripts/phase/rehearsal.py` (3C.6).
4. Tests: `infra/scripts/phase/tests/test_k03_producer_smoke.py` (new); `test_rehearsal.py` (new cases; `test_h1_no_smoke_path_remains` and the loop at line 1263 exactly as 3C.6 sets); `test_phase.py` (new cases); `test_workflow.py` line 138 (the sorted list gains `'K03-producer'` after `'K03'`).
5. `docs/operations/k03-producer-smoke.md` (new) and `docs/operations/rehearsal.md`.

Size estimate (2026-12-22, by comparison with `k03_memory_smoke.py`, its tests and the K03 rehearsal change): about 9 files, about 1900 lines.

### 2.4 Pull request 4: `k03p-smoke-workflow`

1. `.github/workflows/k03-producer-smoke.yml` (new; 3D.1) and `.github/workflows/scenario-rehearsal.yml` (the option `- K03-producer` after `- K03`, line 20). Both are Hari-only.
2. `infra/scripts/phase/phase.py`: `REHEARSAL_GATED` (line 1872) gains `"K03-producer"` at its end, and the comment above it names this plan. Nothing else.
3. `infra/scripts/lifecycle/dispatch-state.py`: `"k03-producer-smoke.yml"` at the end of `WORKFLOWS` (line 19).
4. `infra/scripts/lifecycle/check-offline.sh`: `k03-producer-smoke.yml` beside `k03-memory-smoke.yml` at lines 54, 161 and 164.
5. Tests: `infra/scripts/tests/test_k03_producer_smoke_workflow.py` (new); `infra/scripts/tests/test_dispatch_state.py` (the `WORKFLOWS` assertion at line 194, one empty page beside line 92, and each `assertEqual(<n>, len(http.calls))` whose lookup now requests the new workflow becomes `<n + 1>`); `infra/scripts/phase/tests/test_storage_readiness_workflow.py` (the map gains `('k03-producer-smoke.yml', 'smoke'): None` after line 39); `test_workflow.py` line 1022 (the list gains `'K03-producer'`); `test_phase.py` line 2674 (`self.assertEqual('K03', phase.REHEARSAL_GATED[-1])` becomes `self.assertEqual(('K03', 'K03-producer'), phase.REHEARSAL_GATED[-2:])`) and one gate case.
6. `docs/operations/k03-producer-smoke.md` ("Workflow") and `docs/operations/rehearsal.md` (the option list and "The gate").

Size estimate (2026-12-22, by comparison with the K03 memory smoke workflow): about 11 files, about 450 lines.

Paths that must not change in any of the four: `results/`, `scenarios/` (every file), `src/Parchwell.Verifier*/`, `tests/Parchwell.Verifier.Tests/`, `src/Parchwell.Kafka/`, `src/Parchwell.Scenarios/`, `src/Parchwell.Enrichment/`, `src/Parchwell.LoadGen/Run/`, every `*.csproj` and lock file, `.github/workflows/scenario.yml` and every workflow not named above, `infra/scripts/phase/consumer_repeat.py`, `archive.py`, `archive_pack.py`, every other smoke module, `infra/scripts/lifecycle/lifecycle.sh`, `infra/ephemeral/outputs.tf`, `infra/persistent/`, `infra/cluster/`, `docs/adr/`, `docs/blueprint.md`, `docs/research/`, `AGENTS.md`, `CLAUDE.md`.

## 3. External contracts

### 3A. The dedicated topic

- Variable `k03_producer_topic_enabled`, `bool`, default `false`, in the form of `archive_smoke_enabled` (`infra/ephemeral/variables.tf` line 78).
- WHEN it is true, THEN `module.eventhubs` also creates the event hub `k03-producer` with `partition_count = 32`, `message_retention = 1`, `status = "Active"` and `role_assignments = {}`, and one new role assignment resource grants `loadgen` Azure Event Hubs Data Sender scoped to that event hub only. The resource is separate from `azurerm_role_assignment.workload`, so the output `probe_v2_role_scope` keeps its twelve entries (`tests/terraform/ephemeral/main.tftest.hcl` line 541).
- WHEN it is false, THEN the plan is unchanged.
- No output is added: the chart schema closes `eventhubs.topics` to three constants, and the topic name is a constant of the chart and the worker, as `document-events` is (`src/Parchwell.LoadGen/Run/Execution/RunSessionFactory.cs` line 93).
- Only the smoke workflow sets it, through `TF_VAR_k03_producer_topic_enabled: "true"`, as `archive-smoke.yml` line 27 does for its switch. `terraform destroy` removes what the state holds, so a destroy without the variable still removes the topic and the grant.

### 3B. The producer subject and its publisher

#### 3B.1 Entry points

Both containers run the existing `parchwell/loadgen` image.

| Container | `command` | `args` |
|---|---|---|
| `producer` | `["/app/Parchwell.LoadGen"]` | `["--k03-producer"]` |
| `publisher` | `["dotnet", "/app/Parchwell.LoadGen.dll"]` | `["--k03-publisher"]` |

So `/app/Parchwell.LoadGen` is the producer's fixed executable name inside the pod (ADR-024 "Publisher"), and no other process there has it as its first argument. The B10 chart already starts that executable from this image (`charts/parchwell/templates/jobs.yaml`, the `$abrupt` branch), and `charts/parchwell/tests/test_b10_abrupt_host.py` line 52 records `dotnet /app/Parchwell.LoadGen.dll` as the image's default entry point. `--validate-k03-producer-subject-configuration` validates the settings, prints `{"k03_producer_subject_configuration_valid":true}` and starts nothing.

Neither container registers the Azure Monitor exporter or native monitoring. Both would add memory and network traffic to the container under test. Each writes operator logs to the console.

#### 3B.2 Settings (enforced check 1)

Prefix `ProducerSubject__`. Every name is required, and an unknown name, or a name of another worker's prefix, fails the start with `k03_producer_subject_configuration_invalid:<name>`.

| Name | Value |
|---|---|
| `Role` | `producer` or `publisher`; must match the argument |
| `RunId`, `Phase`, `ConfigurationId`, `RepeatNumber`, `JobName`, `PodName`, `PodUid`, `SourceCommit`, `NamespaceName` | the run's identity |
| `ScenarioId` | `K03-producer` only |
| `Topic` | `k03-producer` only |
| `BlobEndpoint`, `BlobContainer` | the account URL; `ledger` only |
| `StallMode` | `after_warmup` or `from_start` |
| `MemoryLimitMib` | the configuration's limit; recorded beside the limit the producer reads, not enforced |
| `PayloadBytes`, `RatePerSecond`, `WindowSeconds` | `65536`, `200`, `120` |
| `WarmupCapSeconds`, `WindowDelaySeconds` | `45`, `150` |
| `MemoryIntervalMs`, `PartitionCount` | `1000`, `32` |
| `MaxJournalBytes`, `MaxRecordBytes` | `67108864`, `262144` |
| `ProcessLifetimeSeconds` | `600` for `producer`, `840` for `publisher` |

The output root is the constant `/work/producer-subject`. It is not a setting, so no environment value can move it.

#### 3B.3 Producer

- Client. The baseline `LoadGenProducer` settings of `KafkaConfigurationFactory`, with no override, and workload identity authentication through `Parchwell.Kafka`.
- Load. One 65536-byte synthetic value buffer, reused for every call, no key and no headers. Message `i` goes to partition `i % 32` at `window start + i * 5 ms`. A late call is made at once and none is skipped. The producer calls `Produce` on schedule whatever earlier calls returned, until 120 s have passed.
- `after_warmup`. The producer sends one warm-up message (`index` -1) to partition 0. WHEN it is delivered, THEN the window starts 150 s after that delivery. WHEN it is not delivered within 45 s of the process start, or its delivery fails, THEN the producer journals `warmup_failed` and exits 3.
- `from_start`. No warm-up. The window starts as soon as the registration record is written.
- End. It writes `window_end`, disposes its producer without flushing, writes `producer_end` and exits 0.
- Managed out-of-memory. As ADR-024 "Journal" sets: a prepared record, the journal lock, exit code 70. Its `written_utc` is formatted into the prepared bytes in place, without allocating; every other byte is fixed at start.
- Exit codes: 0 after `producer_end`; 3 warm-up failed; 70 managed out-of-memory; 1 anything else, the lifetime limit included.

#### 3B.4 Journal

`/work/producer-subject/journal.jsonl`: UTF-8, one JSON object per line, under the lock and flush rules of ADR-024 "Journal". Every record starts with `schema_version` 1, `kind`, `writer`, `sequence` and `written_utc` (UTC, `yyyy-MM-ddTHH:mm:ss.fffffffZ`), then the keys of the table below.

Each `writer` is one thread with its own `sequence`, from 1 in steps of 1:
- `main`, the producing thread: `registration`, `prepared`, `accepted`, `synchronous_rejection`, `window_start`, `window_end`, `warmup_failed`, `producer_end`;
- `delivery`, the thread that drains the delivery queue: `terminal`;
- `sampler`, the thread that takes the memory samples and drains the statistics and error callbacks: `memory`, `statistics`, `client_error`;
- `oom`, whichever thread first meets the exception: `managed_out_of_memory`, once, with `sequence` 1.

A writer sets both values while it forms the record, before it takes the lock, as ADR-024 "Journal" requires. Records of different writers can therefore appear slightly out of time order. A kill can stop a writer between forming and writing a record; that loses the writer's last record and leaves no gap. Before `producer_end`, the producer disposes its client and ends the `delivery` and `sampler` writers, so nothing follows it.


| `kind` | Further keys, in order |
|---|---|
| `registration` | `run_id`, `scenario_id`, `configuration_id`, `phase`, `repeat`, `job_name`, `pod_name`, `pod_uid`, `instance_id`, `source_commit`, `topic`, `stall_mode`, `configured_memory_limit_mib`, `cgroup_v2`, `memory_max`, `cpu_max`, `server_gc`, `gc_total_available_memory_bytes`, `gc_environment` (object of the `DOTNET_GC*` and `DOTNET_gc*` variables), `effective_settings` (object, authentication values excluded) |
| `prepared` | `index`, `partition` |
| `accepted` | `index` |
| `synchronous_rejection` | `index`, `error_code` (the `ErrorCode` name, for example `Local_QueueFull`) |
| `terminal` | `index`, `error_code` (`NoError` on success), `persistence_status` |
| `memory` | `memory_current`, `memory_peak`, `memory_stat_anon`, `memory_stat_file`, `gc_heap_size_bytes`, `gc_committed_bytes`, `msg_cnt`, `msg_size`, `statistics_age_ms`; each an integer or null |
| `statistics` | `report` (librdkafka's JSON document) |
| `client_error` | `error_code`, `is_fatal` |
| `window_start`, `window_end`, `warmup_failed`, `producer_end`, `managed_out_of_memory` | none |

`msg_cnt` and `msg_size` come from the latest statistics report. The baseline `statistics.interval.ms` is 15000 (`BaselineSettingsCatalog.cs`, `StatisticsIntervalMs`), so they can be up to 15 s old and `statistics_age_ms` says how old. Exact queue depth comes from the `accepted` and `terminal` records. `memory_stat_anon` and `memory_stat_file` separate the queue from the page cache of the journal file, which `memory.current` also counts. ADR-024 names `memory.current`, the GC's heap size, `msg_cnt` and `msg_size`; the other keys are additions for the scenario plan and decide nothing.

WHEN a record would exceed `MaxRecordBytes`, or would take the file past `MaxJournalBytes`, THEN the producer exits 1.

#### 3B.5 Publisher

All blobs go to container `ledger`, create-only, under `<run_id>/<phase>/r<repeat>/producer-subject/<pod_name>/`. In order:
1. It writes `registration.json`: identity keys, and `role` `"publisher"`. It then reads `oom_kill_before`, its own cgroup's `memory.events` `oom_kill` (integer or null).
2. It looks for a process whose first `/proc/<pid>/cmdline` argument is `/app/Parchwell.LoadGen`, every 250 ms for at most 120 s, and records its PID and start time ticks. It then waits until that PID is gone, is a zombie, or has another start time.
3. WHEN no such process appears within 120 s, THEN `producer_process` is `not_observed`; otherwise `ended`. In both cases it goes on.
4. It reads `oom_kill_after` the same way, then the journal. WHEN the journal is missing or larger than 67108864 bytes, THEN it writes no journal blob, and the manifest gives `journal_status` `missing` or `too_large` (enforced check 4); otherwise `published`.
5. It uploads `journal.jsonl`, then `manifest.json`: identity keys, `producer_process`, `journal_status`, `journal_bytes`, `journal_sha256`, `oom_kill_before`, `oom_kill_after`.
6. Its last action writes `completion.json`: identity keys and `manifest_sha256`. It exits 0.

Identity keys, in this order in all three: `schema_version` 1, `run_id`, `scenario_id`, `configuration_id`, `phase`, `repeat`, `job_name`, `pod_name`, `pod_uid`, `source_commit`. It starts no process, sends no signal and uses no Kubernetes API. Any failure exits 1 with no `completion.json`.

#### 3B.6 Job

`runtime.mode` `producer-subject`; Job name `<run_id>-<phase>-r<repeat>-producer-subject` from the existing default form. `backoffLimit: 0`, `restartPolicy: Never`, `podReplacementPolicy: Failed`, `activeDeadlineSeconds: 900`, `shareProcessNamespace: true`, the `loadgen` node selector and toleration, the `loadgen` service account, and the pod and container security contexts of the load generator Job.

| Container (in this order) | Requests | Limits |
|---|---|---|
| `publisher` | cpu `500m`, memory `1Gi` | cpu `1`, memory `1Gi` |
| `producer` | cpu `1`, memory `<V>Mi` | cpu `2`, memory `<V>Mi` |

`publisher` is listed first so that the kubelet starts it first (inference; the publisher's 120 s search does not depend on it). V is `runtime.producer_subject.memory_limit_mib`. The request equals the limit, so the node reserves what the trial may use. Both containers mount one `emptyDir` at `/work` (`sizeLimit: 1Gi`) and one at `/tmp`. `values.yaml` gains `bounds.producer_subject` with the fixed values of 3B.2.

#### 3B.7 Chart schema (enforced check 2)

- `scenario_id` gains `K03-producer`, at the end of the top-level enum and of the enum in `/allOf/8/else/allOf/0/else/else/else`. It is a harness name for the producer half of inventory item K03, not a new inventory item. The published `K03` paths keep their name and rules.
- `runtime.mode` gains `producer-subject`. `runtime.producer_subject` is a closed object with both keys required: `memory_limit_mib`, an integer from 256 to 8192, and `stall_mode`, `after_warmup` or `from_start`.
- One new rule: `scenario_id` `K03-producer`, mode `producer-subject` and the presence of `runtime.producer_subject` hold together or not at all, and then `configuration_id` and `phase` are both `C0` or both `C1`, `repeat` is required and `bounds.producer_subject` is required.
- Every existing case renders byte for byte as before.

#### 3B.8 Rehearsal host

`LoadGenRehearsalHost` runs both new arguments through the production code. It replaces only: the token provider, the broker address and CA, the Blob store (the file store), the output root (`PARCHWELL_REHEARSAL_OUTPUT_ROOT`), the cgroup root (`PARCHWELL_REHEARSAL_CGROUP`) and the process search (`PARCHWELL_REHEARSAL_PRODUCER_PID_FILE`, a file the runner writes with the producer host's PID). WHEN one of these variables is missing for a role that needs it, THEN the host exits non-zero.

### 3C. The smoke script

#### 3C.1 phase.py (enforced check 3)

- `SCENARIOS` gains `"K03-producer": {"C0": "C0"}` at its end. It joins neither `CONSUMER_SCENARIOS` nor any list of `scenario.yml`, so no scientific dispatch of it is possible.
- `Phase.values` and `Phase.render` gain the keyword `producer_subject=None`. WHEN the mode is `producer-subject` and the scenario in `phase.json` is `K03-producer`, THEN it must be a dict with exactly `memory_limit_mib` and `stall_mode`, and it becomes `runtime.producer_subject`. WHEN it is given for another mode or scenario, or is missing for this one, THEN they raise `Failure("producer_subject_unsupported")` before any command runs.
- The `smoke` table gains `prepare-`, `run-`, `collect-` and `cleanup-k03-producer-smoke`.

#### 3C.2 Commands

- `prepare` calls `prepare_shared("K03-producer", "C0", "C0", "k03p", purpose="k03_producer_smoke", run_kind="smoke")`.
- `run` first runs `kubectl auth can-i <verb> networkpolicies.networking.k8s.io -n parchwell --request-timeout=30s` for `create`, `get` and `delete`, and records each answer. WHEN an answer is not `yes`, THEN no trial starts and each has the reason `network_policy_not_permitted`. Then it runs the four trials in order and saves each before the next starts.
- `collect` writes the evidence file from the saved state, after a failed run too.
- `cleanup` takes the run ID from `PARCHWELL_RUN_ID`, which must match `k03p-[0-9]+-[0-9]+`, and reads no other phase file, so both jobs can run it. It runs `kubectl delete networkpolicies -n parchwell -l app.kubernetes.io/instance=<run_id> --ignore-not-found --wait=true --timeout=60s --request-timeout=30s`, then lists the policies with that label. It exits 0 only when the list is empty.

#### 3C.3 Trial

Trial n is repeat n, so `runtime.repeat`, the Job name (`<run_id>-c0-r<n>-producer-subject`), the blob prefix, the policy name and the pod evidence directory differ per trial.

| Trial | Stall mode | Producer memory limit |
|---|---|---|
| 1 | `from_start` | 4096 MiB |
| 2 | `from_start` | 512 MiB |
| 3 | `after_warmup` | 4096 MiB |
| 4 | `after_warmup` | 512 MiB |

Why these values (Q2):
- Payload and rate. 65536 bytes is above the 10738 bytes below which the 100000-message cap is met first. At 200 per second the producer offers 13107200 bytes per second, reaches the 1073741824-byte cap with 16384 messages after 81.92 s, and has 38.08 s of the window left in which each call should report `Local_QueueFull`. No message reaches `message.timeout.ms` (300 s) inside the 120 s window. Computed by script from the configured values, not measured.
- Limits. 4096 MiB is the limit K03-consumer used as its baseline (`scenarios/K03/scenario.yaml`, C0) and holds a full 1 GiB queue with room for the process. 512 MiB is far below a full queue, so the outcome should not hang on small changes in memory use, which is what moved K03-consumer's limit between smokes. At this rate 512 MiB of payload alone takes 40.96 s.
- Order. `from_start` trials need no access to the topic. They run first, so the new role assignment has longer to take effect before the first warm-up (inference: role assignments are not instant).

Steps:
1. Render the Job. In `from_start`, apply the policy and confirm it, then apply the Job. In `after_warmup`, apply the Job.
2. Poll the pod every 2 s, for at most 300 s, until the `producer` container is running or terminated.
3. In `after_warmup`, wait 60 s from the poll that first saw it running, then apply and confirm the policy. `apply_elapsed_seconds` runs from the last poll that did not see it running, so it is never too small. WHEN it is above 120, THEN `applied_late` is true: the policy may have come after the window began.
4. `wait-job` with the Job's 900 s deadline, then `collect-job`. A failed Job is expected when the producer is killed.
5. Download `registration.json`, `manifest.json`, `completion.json` and `journal.jsonl` from `ledger`, within 300 s.
6. Always, once the pod has ended or the trial has failed: delete the policy, confirm that it is gone, delete the Job and confirm that no pod remains. WHEN a policy or pod remains, THEN the safety stop is set and later trials are `not_attempted` with the reason `safety_stop`.

A trial is `observed` when steps 1 to 4 succeeded and the pod ended. Otherwise it is `not_attempted` with one of: `run_not_started`, `network_policy_not_permitted`, `safety_stop`, `run_budget_exhausted`, `render_failed`, `policy_apply_failed`, `apply_failed`, `producer_not_started`, `pod_not_ended`.

The policy, applied as JSON with `kubectl apply -f <file> --request-timeout=30s` and confirmed with `kubectl get networkpolicy <name> -n parchwell -o json --request-timeout=30s`:

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: <job name>-stall
  namespace: parchwell
  labels: {app.kubernetes.io/name: parchwell, app.kubernetes.io/instance: <run_id>}
spec:
  podSelector: {matchLabels: {batch.kubernetes.io/job-name: <job name>}}
  policyTypes: [Egress]
  egress:
    - to: [{namespaceSelector: {matchLabels: {kubernetes.io/metadata.name: kube-system}}, podSelector: {matchLabels: {k8s-app: kube-dns}}}]
      ports: [{protocol: UDP, port: 53}, {protocol: TCP, port: 53}]
    - to: [{ipBlock: {cidr: 0.0.0.0/0, except: [<Event Hubs private endpoint address>/32]}}]
```

The address is `private_endpoint_ips.eventhubs` of the Terraform output, which `check-dns` has already matched to the namespace's DNS answer.

Timeline (one trial; the values are configured bounds, not measurements):
- `after_warmup`: warm-up delivered by 45 s after the process start; policy applied from 60 s; window from 150 s after the warm-up, so never before 150 s; window 120 s; dispose and exit. The policy therefore has at least 30 s between `applied_late`'s limit of 120 s and the window. The producer ends by about 375 s (45 + 150 + 120 + 60 for the dispose), below its 600 s lifetime.
- `from_start`: the window starts at registration and the producer ends by about 200 s.
- Expected at 4096 MiB: `Local_QueueFull` from about 82 s into the window. At 512 MiB: a kill before about 41 s into the window (estimates, 2026-12-22, from the arithmetic above).
- Worst case of one trial: render 120, policy apply 60 and get 30, Job apply 60, start poll 300, policy delay 60, wait 990, collect 210, blob reads 300, policy delete 60 and get 30, Job delete 120 and confirm 30, in total 2370 s. Four trials and the three permission reads take at most 9570 s. `RUN_BUDGET_SECONDS` is 12000; a trial starts only when 2370 s of it remain.
- Expected time: about 20 to 25 min for the trials and about 45 to 60 min for the `smoke` job (estimate, 2026-12-22, from K03 memory smoke run 50668005092, whose `smoke` job ran from 19:32:49Z to 20:22:08Z on 2026-12-20 with four trials and the same environment steps).

#### 3C.4 Evidence file (enforced check 5)

`<artifacts>/k03-producer-smoke/k03-producer-smoke.json`, strict JSON, keys sorted: `dialect` `"k03_producer_smoke"`, `schema_version` 1, `run_id`, `source_commit`, `scenario` `"K03-producer"`, `bounds` (every constant of 3B.2 and 3C.3), `permissions` (`create`, `get`, `delete`: `yes`, `no` or null) and `trials`, four objects with exactly:

| Key | Value |
|---|---|
| `trial`, `stall_mode`, `memory_limit_mib`, `outcome`, `reason`, `job` | from the module's constants and the steps |
| `policy` | `name`, `applied_utc`, `confirmed`, `apply_elapsed_seconds`, `applied_late`, `deleted_utc`, `delete_confirmed` |
| `pod` | `name`, `uid`, `node`, `phase`, `reason` |
| `containers` | `producer` and `publisher`, each `state`, `reason`, `exit_code`, `started_at`, `finished_at` |
| `publication` | `registration`, `completion` (booleans), `journal_status`, `journal_valid`, `journal_bytes`, `producer_process`, `oom_kill_before`, `oom_kill_after` |
| `journal` | `records`, `torn_final_record`, `gap`, `registration` (the record's keys from `configured_memory_limit_mib` to `gc_environment`), `settings_match_baseline`, `warmup_delivered`, `window_started`, `window_ended`, `producer_ended`, `managed_out_of_memory` |
| `produce` | `prepared`, `accepted`, `rejections` (count per error code), `first_queue_full_ms`, `accepted_before_queue_full`, `outstanding_max`, `delivered_in_window`, `last_delivered_prepared_ms`, `failed_terminals` (count per error code) |
| `memory` | `rows`, `last` and `maximum`, each with the nine value keys of the `memory` record |
| `statistics` | `reports`, `msg_cnt_max`, `msg_size_max` |
| `ending` | `queuefull_before_oom`, `oom_before_queuefull`, `managed_oom`, `neither` or null |

Times ending in `_ms` are from the journal's own `window_start` record, so no journal time is compared with a workflow time. `outstanding_max` is the largest number of accepted window messages without a terminal record. `delivered_in_window` counts window messages with a `NoError` terminal, and `last_delivered_prepared_ms` is the latest prepare time among them.

`journal_valid` is true only when the downloaded journal's length and SHA-256 equal the manifest's, the manifest's SHA-256 equals the receipt's, the first record is a registration whose identity equals the run's own `phase.json` and job, each writer's `sequence` runs from 1 without a gap, no record follows `producer_end`, and every line parses. A torn final line is dropped, and `torn_final_record` is true, only when the pod evidence shows the producer ended `OOMKilled`. `settings_match_baseline` compares four entries of `effective_settings` with constants of this module: `queue.buffering.max.kbytes` 1048576, `queue.buffering.max.messages` 100000, `message.timeout.ms` 300000 and `statistics.interval.ms` 15000. A test compares those constants with `BaselineSettingsCatalog.cs`.

`ending` applies ADR-024 "Endings" in that order and is null when `journal_valid` is false. It is diagnostic: the verifier's judgement comes with the scenario plan. The file holds no payload, token, address or log text.

`run` exits 1 when any trial is not `observed`, else 0. Every ending, and a policy that does not stall delivery, is a finding and not a failure.

#### 3C.5 Which key answers which open fact

| Open fact of the issue | Answer |
|---|---|
| Does an OOM kill end only the `producer` container, and does the publisher survive? | Trials 2 and 4: `containers.producer.reason`, `containers.publisher`, `publication.completion`, `oom_kill_before` and `oom_kill_after` |
| Does the policy stall an open connection? | Trials 3 and 4: `delivered_in_window`, `last_delivered_prepared_ms`, `outstanding_max` |
| With `from_start`, do messages for a topic with no metadata count against the size cap? | Answered before the smoke by source (section 9, L1) and by test P5; trial 1 shows it on the cluster |
| May the workflow identity apply a NetworkPolicy? | `permissions`, and each trial's `policy.confirmed` and `delete_confirmed` |
| How does the rehearsal cover this pod? | Section 3C.6 |
| The late-delivery time ADR-024 leaves to this item | `last_delivered_prepared_ms` in trials 3 and 4 |

#### 3C.6 Rehearsal

`SUPPORTED` gains `"K03-producer"`. Its rehearsal runs the smoke module's `run` and `collect` against the emulator with one configuration, `C0`, because no scenario exists yet. The scenario plan replaces it with the scenario's rehearsal, as plan k03-run did (`test_rehearsal.py` line 369). The entry is `counted` when `run` and `collect` exit 0 and all four endings are as listed below; otherwise it is `not_counted` with the reasons.

The emulator gains, for this scenario only:
- Two-container Jobs. `apply` starts one host per container of a `producer-subject` Job, `producer` first, writes the PID file, and gives both the same existing directory as `PARCHWELL_REHEARSAL_OUTPUT_ROOT`. The Job ends when both have ended and fails when either exit code is not 0. `pods`, `collect-job`, `delete_job` and the deadline cover both. A Job of any other mode still runs `containers[0]` only, and its output is unchanged.
- The stall. Applying the NetworkPolicy runs `docker pause` on the broker container, and deleting it runs `docker unpause`. The connection stays open and nothing is acknowledged. `get networkpolicy` returns the applied document or nothing.
- The kill. For a producer rendered below 1024 MiB, the emulator sends SIGKILL to the producer host 20 s after the journal holds `window_start`, and reports that container as `OOMKilled` with exit code 137.
- The cgroup files of a `producer` host: `cgroup.controllers`, `cpu.max` and `memory.max` from the rendered limits, and static `memory.current`, `memory.peak`, `memory.stat` and `memory.events`. A `publisher` host gets the same from its own limits.
- `kubectl auth can-i` prints `yes`. The broker also gets the topic `k03-producer` with 32 partitions.

The expected endings are `queuefull_before_oom` for trials 1 and 3, and `oom_before_queuefull` for trials 2 and 4. Trials 1 and 3 fill the real 1 GiB queue on the runner.

`test_h1_no_smoke_path_remains` keeps every existing assertion and gains two: `K03-producer` has the one phase `C0`, and the only runner method that runs a smoke module is `rehearse_producer_smoke`, which a K02 or K03 rehearsal never calls. The loop at line 1263 renders the consumer modes for each supported scenario; it skips `K03-producer`, whose Job has its own render test (S3). Q4 asks Hari to approve both changes.

What this rehearsal cannot show: a real memory limit or OOM kill; whether the publisher survives one; whether Cilium enforces the policy, on new or open connections; the DNS, Entra and Blob paths under the policy; the process search across containers; the new role assignment; the `loadgen` pool's cgroup files. Its kill is a scripted signal and its stall is a paused broker. It is never evidence about K03.

### 3D. The workflow and the dispatches

#### 3D.1 Workflow

`.github/workflows/k03-producer-smoke.yml` is `.github/workflows/k03-memory-smoke.yml` at the base commit with exactly these changes:
- `name: K03 producer smoke`; the input is `confirm_producer_smoke` ("Confirm the K03 producer smoke, which applies and destroys the ephemeral environment"), and the guard tests `PARCHWELL_CONFIRM_PRODUCER_SMOKE`.
- `PARCHWELL_SCENARIO: K03-producer` in both jobs and the rehearsal gate step; `PARCHWELL_PURPOSE: k03_producer_smoke`; `TF_VAR_k03_producer_topic_enabled: "true"` in the `smoke` job's `env`.
- The `prepare`, `smoke_run` and `collect` steps run the `k03-producer-smoke` commands; the upload step's `name` is `k03-producer-smoke-${{ github.run_id }}-${{ github.run_attempt }}` and its `path` is `${{ env.PARCHWELL_ARTIFACT_DIRECTORY }}/k03-producer-smoke`. The display names of these steps say "producer smoke" in place of "memory smoke", and `smoke_run` is named "Run the four producer trials".
- One new step `delete_policies`, "Delete this run's network policies", directly after `upload_smoke`, with the condition of `delete_workload`, running `cleanup-k03-producer-smoke`. `WORKLOAD_STEPS` gains it after `upload_smoke`, so a policy that remains fails the job.
- The `stop` job gains three steps between `azure_session` and `stop`: `tools` (the `smoke` job's tools step), `credentials` (`lifecycle.sh credentials`) and `delete_policies` (`cleanup-k03-producer-smoke`, with `PARCHWELL_RUN_ID: k03p-${{ github.run_id }}-${{ github.run_attempt }}`). `credentials` and `delete_policies` run under `always()` when `azure_session` succeeded and the step before each succeeded. Its `REQUIRED_STEPS` gains the three before `stop`. The `stop` step keeps its own condition, so a failed cleanup never keeps the cluster running. Each of the three has `timeout-minutes: 10`, so together they delay the stop by at most 30 minutes.

The only trigger is `workflow_dispatch`. The `stop` job runs on its own job after the `smoke` job ends in any way, so it also deletes a policy that a lost smoke runner left, while the cluster still runs. WHEN both jobs are lost, THEN a policy can remain (D8). It selects only a Job name of that run, so it affects no other pod, and the next run's `reset-namespace` removes it.

#### 3D.2 Dispatches

After pull request 4 merges, under Hari's approval of this plan with its thumbs-up:
1. Up to 2 runs of `.github/workflows/scenario-rehearsal.yml` on `main` with `scenario` `K03-producer`, to reach one `success` on the commit to be dispatched. They use no Azure resource.
2. One run of `.github/workflows/k03-producer-smoke.yml` on `main` at that commit, with `confirm_producer_smoke` true.

Exhaustion action for both caps: `push -wip and hand off to the next session`. No code is in progress then, so the session posts its handoff with the runs used and the decision Hari must take for any further run. The control session records each dispatch in a `## Control action` comment.

## 4. Requirements

Pull request 1:
- T1. WHEN `k03_producer_topic_enabled` is false THEN the event hub inputs and every role assignment are as today.
- T2. WHEN it is true THEN the topic of 3A and exactly one more grant exist: `loadgen`, Data Sender, scoped to `k03-producer`; `probe_v2_role_scope` keeps twelve entries.

Pull request 2:
- P1. WHEN a setting is missing, unknown or outside 3B.2 THEN both roles exit 1 before any client or file is created.
- P2. WHEN the window runs THEN each call's records follow 3B.4 in order, each flushed before the next action.
- P3. WHEN `Produce` throws THEN the code is journaled and the next call is still made on schedule.
- P4. WHEN the warm-up is not delivered in time or fails THEN the producer exits 3 with `warmup_failed` and no `window_start`.
- P5. WHEN the producer has never received topic metadata THEN accepted messages count against `queue.buffering.max.kbytes`, and `Produce` reports `Local_QueueFull` at the cap.
- P6. WHEN an `OutOfMemoryException` reaches the producing loop or the unhandled-exception handler THEN `managed_out_of_memory` is written and the exit code is 70; WHEN the same thread already holds the lock THEN nothing is written and the exit code is 70.
- P7. WHEN several threads write THEN no two records interleave and each writer's `sequence` has no gap, also when the process is killed while a writer waits for the lock.
- P8. WHEN a cgroup file is missing or malformed THEN its value is null and nothing throws.
- P9. WHEN the producer process ends, by exit or by signal, THEN the publisher publishes the journal, the manifest and, last, the receipt.
- P10. WHEN the producer is never seen, or the journal is missing or too large, THEN the manifest says so as 3B.5 sets; WHEN an upload fails THEN there is no receipt and the exit code is 1.
- P11. WHEN the chart renders `producer-subject` THEN the Job is as 3B.6; every combination 3B.7 excludes fails the schema; every existing case is unchanged.

Pull request 3:
- S1. WHEN `run` executes THEN trial n renders with repeat n, the trials, limits and stall modes follow the table of 3C.3, and the policy is applied before the Job in `from_start` and at least 60 s after the producer was seen running in `after_warmup`.
- S2. WHEN any step of a trial fails THEN the policy is still deleted and its deletion confirmed; WHEN it cannot be confirmed THEN the safety stop is set.
- S3. WHEN `values` or `render` gets `producer_subject` as 3C.1 excludes THEN it raises `producer_subject_unsupported` and runs no command.
- S4. WHEN a permission answer is not `yes` THEN no trial starts.
- S5. WHEN the journal and pod evidence are read THEN `ending`, `journal_valid` and the counts follow 3C.4.
- S6. WHEN `cleanup` finds a remaining policy THEN it exits non-zero.
- S7. WHEN `K03-producer` is rehearsed THEN the four expected endings are reported; every other scenario's rehearsal is unchanged.

Pull request 4:
- W1. WHEN the workflow is compared with `k03-memory-smoke.yml` THEN it differs only as 3D.1 lists.
- W2. WHEN the lists of 2.4 are read THEN each holds the new entry, and a `K03-producer` dispatch without a passing rehearsal of its commit is refused.

## 5. Invariants and safety rules

- No pull request dispatches a workflow, applies infrastructure or holds Azure credentials.
- The only identity change is the grant Hari accepted by name (decision 7688749440 point 2). It exists only while the smoke's environment exists. The network policy only narrows one pod's egress.
- Nothing is sent to `document-events`: the worker refuses any topic but `k03-producer`, and the chart renders that constant.
- No Kafka setting changes. No file under `results/` or `scenarios/` changes, so the published K03-consumer result and its inputs stay as they are.
- One ephemeral environment, the always-run destroy and stop, and the `parchwell-ephemeral` concurrency group are inherited unchanged.
- Standing fixture rule. When an existing test's fixture is rejected by a check this plan adds or tightens, the implementer does exactly one of: (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce. It never permits removing a case, loosening an assertion or changing a check. The implementation notes list each change with the check that forces it ([#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567) point 2).

## 6. Test map

### 6.1 `k03p-topic` (`main.tftest.hcl`)

- T1: the existing assertions at lines 488 to 541 stay unchanged and pass; one new assertion that no `k03-producer` key exists by default.
- T2: a new run `k03_producer_topic` with the variable true: the topic object equals 3A literally; the new resource has one instance with the `loadgen` principal, the role name and the scope ending `/eventhubs/k03-producer`; `length(output.probe_v2_role_scope.assignments) == 12`.

### 6.2 `k03p-worker`

- P1 `ProducerSubjectOptionsTests`: the valid set for each role; each name missing; an unknown name; `Topic` `document-events`; `ScenarioId` `K03`; `BlobContainer` `verifier`; `RatePerSecond` 199 and 201; `StallMode` `none`; `Role` `publisher` with `--k03-producer`.
- P2, P3 `ProducerSubjectRunTests` (fake producer and clock): three messages give the sequence `registration`, `window_start`, `prepared` 0, `accepted` 0 and so on; a `Local_QueueFull` on index 1 gives `synchronous_rejection` for 1, and index 2 is still prepared at 10 ms; index 33 goes to partition 1; a call 12 ms late is made at once.
- P4: delivery at 44.9 s starts the window 150 s later; none by 45 s exits 3; a failed delivery at 1 s exits 3.
- P5 `ProducerQueueWithoutMetadataTests`: a real Confluent.Kafka producer with `bootstrap.servers` `127.0.0.1:1`, `queue.buffering.max.kbytes` 1024 and `queue.buffering.max.messages` 100000 accepts exactly 16 messages of 65536 bytes, and the 17th throws `Local_QueueFull`. The test sets its own small cap; the baseline is unchanged. It needs no broker.
- P6 `ManagedOutOfMemoryTests`: a thrown `OutOfMemoryException` in the loop and one through the handler each give one parseable record of writer `oom` with sequence 1 and exit code 70; a second exception on another thread adds none; with the lock held by the same thread, no bytes are added and the code is 70; `GC.GetAllocatedBytesForCurrentThread` does not rise across the write.
- P7: the `main`, `delivery` and `sampler` writers with 1000 records each give 3000 parseable lines, each writer running from 1 to 1000. With `delivery` stopped between forming and writing its record 11 while `main` writes ten more, the file at that moment has no gap for either writer.
- P8 `ProducerCgroupTests`: present, missing, `max`, empty, `-1` and larger than 4096 bytes, for each file read.
- P9, P10 `ProducerSubjectPublisherTests`: a child process of the test assembly that exits 0, and one killed with SIGKILL, both give `ended` and a receipt written last; no process within the limit gives `not_observed`; a journal of exactly the limit is published and one byte more is `too_large`; a missing journal is `missing`; a failing upload of each blob leaves no receipt; a reused PID with another start time counts as ended; an existing blob fails the run.
- P11 `test_producer_subject_chart.py`: 512 and 4096 MiB in both modes, asserting 3B.6 literally; refusals for 255 and 8193 MiB, a missing or extra key, mode `producer-subject` with `K03`, `K03-producer` with mode `loadgen`, and configuration `C0` with phase `C1`; 256 and 8192 accepted. `test_loadgen_host.py`: the published image layout accepts both rendered environments through `--validate-k03-producer-subject-configuration`, for the executable and the `dotnet` form.
- 3B.8: the rehearsal host with each required variable missing exits non-zero; with a temporary directory as `PARCHWELL_REHEARSAL_OUTPUT_ROOT`, the producer writes its journal there, the publisher reads it from there, and the settings check passes on the environment the chart renders.

### 6.3 `k03p-smoke-script`

- S1: a scripted runner and fake clock assert the four Job names ending `-c0-r1-producer-subject` to `-c0-r4-producer-subject`, the exact command order for trials 1 and 3, the policy document of 3C.3 literally, and the delay at 59 s (not applied) and 60 s (applied); `applied_late` at 120 s (false) and 121 s (true).
- S2: a failure injected at each of render, policy apply, policy confirm, Job apply, start poll, wait, collect and blob read still issues the policy delete; an unconfirmed delete sets the safety stop, and the next trial is `not_attempted`.
- S3: another mode, another scenario, a missing dict, a missing key and an extra key each raise with no command run; the valid case reaches `runtime.producer_subject`.
- S4: `no` for each verb gives four `network_policy_not_permitted` trials.
- S5: one journal per ending; a queue-full rejection in a container that later ends `OOMKilled` is `queuefull_before_oom`; exit code 137 without the reason `OOMKilled` gives null; exit code 70 is `managed_oom`; a torn last line with and without `OOMKilled`; a gap in one writer; interleaved writers with no gap; a record after `producer_end`; a wrong hash, length or receipt; a registration of another job; `last_delivered_prepared_ms` with none, one and several deliveries; the closed key set of the file; the four baseline constants equal the catalogue.
- S6: without `phase.json`, a valid run ID and an empty list exit 0; run IDs `k03s-1-1`, `k03p-1` and an empty value exit non-zero with no command run; one item exits non-zero; a failed read exits non-zero.
- S7: stand-in hosts drive the four trials; the unsupported-command list is empty; `docker pause` and `unpause` are called in pairs, also when a trial fails; a two-container Job of which one host fails is a failed Job; existing single-container tests pass unchanged.

### 6.4 `k03p-smoke-workflow`

- W1 `test_k03_producer_smoke_workflow.py`: loads both files, applies the changes of 3D.1 to the K03 memory smoke document and asserts equality; asserts the single trigger, the upload path literally, that the `stop` job's cleanup precedes `stop`, and that the `stop` step's condition does not name the cleanup.
- W2: the edits of 2.4 item 5, and a gate case for `K03-producer` with a run titled `Rehearsal K03-producer` (pass), one titled `Rehearsal K03` (fail) and an empty list (fail).

## 7. Deployment assumptions

Live facts read from this repository's records:
- The workflow identity deleted and created the `parchwell` namespace in run 51026268123 (job 157538587242, 2026-12-22, log lines 2443 to 2448, through `gh api repos/.../actions/jobs/157538587242/logs`). A namespace is cluster-scoped, so this fits Hari's statement of cluster admin. It does not itself show a NetworkPolicy write. No record can: no NetworkPolicy exists under `infra/` or `charts/`, so no run has applied one.
- `OOMKilled` with exit code 137 appears in this workflow's pod evidence for a memory kill, on the `workload` pool (`results/K03/2026-12-22.md`, C1, run 51026268123).

Assumptions that only a run can settle. Each needs Hari's acceptance by name (Q3). None can publish a wrong result: a failed one costs this diagnostic run.
- D1. The workflow identity may create, read and delete a NetworkPolicy. The run checks this first and stops at once if not. No Kafka connection is involved.
- D2. An OOM kill in `producer` leaves `publisher` running. The kernel documentation states that the OOM killer in a cgroup is "not going to kill any tasks outside of this cgroup" (L2); that each container has its own cgroup on our nodes is inference. Observed under load: in trial 2 with no broker connection, in trial 4 with a connection opened before the block.
- D3. Cilium enforces the policy for new connections, and DNS, Entra and Blob stay reachable under it. For open connections the effect is unknown and is what trials 3 and 4 measure. Observed on fresh connections in trials 1 and 2, and in trials 3 and 4 on a connection that was idle when the policy was applied and then under load.
- D4. The publisher can read `/proc/<pid>/cmdline` and `stat` of the producer's process across containers. Kubernetes states that shared-namespace processes are visible to other containers, including "all information visible in `/proc`" (L3). Observed in every trial; it involves no connection.
- D5. The new Data Sender grant is effective by trial 3. If not, the warm-up fails, trials 3 and 4 show it, and trials 1 and 2 still stand. Observed on a fresh, idle connection.
- D6. The GitHub-hosted rehearsal runner has room for a producer with a full 1 GiB queue beside the broker. A rehearsal shows this without Azure, on a connection that is open and under load (trial 3) and on one never opened (trial 1).
- D7. The identity of the `parchwell-sweeper` environment, which the `stop` job uses, may read and delete a NetworkPolicy. If not, that job fails after it has stopped the cluster, and the `smoke` job's own cleanup still applies. Observed at the end of the run, with no Kafka connection.
- D8. Both workflow jobs are not lost in one run. If they are, a policy can remain until the next run resets the namespace, and criterion 8 is not met for that run.

## 8. Acceptance commands

- A1 (PR 1): `terraform -chdir=infra/ephemeral test -test-directory=tests -no-color`, after an init without a backend, as `.github/workflows/dotnet-verification.yml` line 508 runs it. Evidence: every run passes, `k03_producer_topic` included.
- A2 (PR 2): `dotnet test tests/Parchwell.LoadGen.Tests -c Release`, `dotnet test tests/Parchwell.ArchitectureTests -c Release`, `bash charts/parchwell/tests/check.sh` and `bash charts/parchwell/tests/check-loadgen-host.sh`. Evidence: all pass.
- A3 (PRs 2 to 4): `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --base $(git merge-base origin/main HEAD) --head HEAD --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`. Evidence: `qualified` with no renewal, because no mutation input changes. WHEN it reports anything else, THEN the implementer stops (section 12).
- A4 (PRs 3 and 4): `python3 -m unittest discover -s infra/scripts/phase/tests` and `python3 -m unittest discover -s infra/scripts/tests`, and `bash infra/scripts/lifecycle/check-offline.sh`. Evidence: all pass.
- A5 (PR 3): one local or hosted-equivalent `phase.py rehearse` with `PARCHWELL_SCENARIO=K03-producer` before the pull request opens, where the session has Docker. Evidence: `rehearsal-report.json` with `result` `pass`. Without Docker the implementation notes say so, and the first hosted rehearsal of 3D.2 is the evidence.
- A6: the required checks of each pull request.

### 8a. Plan-check questions

- (a) Effort that scales with an unknown number: none in the pull requests. The runs are capped in 3D.2.
- (b) Stricter or broader than the authority: four trials where the issue asks for "a smoke", because both stall modes must have been smoked at the scenario's rate and payload (criterion 2) and the mode is not known yet. Five memory keys beyond ADR-024's four, recorded only (3B.4). The topic exists only when a switch is on, which is narrower than "in the ephemeral layer". The outcome is not broadened.
- (c) Dependence on what is neither on `main` nor in the pull request: section 7, D1 to D8.
- (d) Routes. (1) `.github/workflows/dotnet-verification.yml` runs the .NET, chart, Python and offline checks (lines 407 to 418). (2) `check-offline.sh` lines 54, 161 and 164, extended by 2.4. (3) The C5 qualification, A3. (4) `require_rehearsal` (`phase.py` lines 1872 to 1916) and `scenario-rehearsal.yml`, extended by 2.4. (5) `dispatch-state.py` line 19 for the sweeper, extended by 2.4. (6) `lifecycle.sh` `collect-job` accepts a pod of up to four containers (lines 289 to 334) and `wait-job` returns 1 for a failed Job, which 3C.3 step 4 expects. (7) `Phase.render` requires exactly one Job and one deadline in the output (`phase.py` lines 803 to 806), which 3B.6 gives. (8) `publish-images` pushes `loadgen` and `verifier` for a scenario outside `CONSUMER_SCENARIOS` (`phase.py` lines 596 to 598). (9) The `parchwell-scenarios` environment admits only `main` (ADR-023).
- (e) Inputs of each check. Check 1 reads its allowed names and fixed values from worker constants and judges the environment. Check 2 reads its bounds from the schema; it selects its rule from `scenario_id` and `mode` in the values document, and test P11 shows that every mixed pair is refused. Check 3 reads the scenario from `phase.json` and the mode from its caller. Check 4 compares the journal's length with a worker constant. Check 5 takes the trial's limit, mode and job from module constants, the identity from `phase.json`, the container ending from pod JSON and the baseline from module constants that a test pins to the catalogue. The hash it checks comes from the manifest, and the manifest's from the receipt: that shows a whole transfer, not a true journal, and the identity and sequence tests of S5 cover a wrong journal.
- (f) `none`: no rule text moves.

## 9. Sources

Tool: `curl` of the raw files at the pinned refs, and the repository at the base commit, on 2026-12-22.
- L1: librdkafka v2.16.0, [src/rdkafka_int.h](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_int.h) lines 978 to 1012 (`rd_kafka_curr_msgs_add` returns `RD_KAFKA_RESP_ERR__QUEUE_FULL` when the count or size would pass its cap) and [src/rdkafka_msg.c](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_msg.c) lines 220 to 270 (`rd_kafka_msg_new0` makes that check for every message) and `rd_kafka_msg_partitioner` (for a topic in state `UNKNOWN`, "No metadata received from cluster yet. Put message in UA partition"). The count comes before the partitioner, so it does not depend on metadata. That is a reading of the source; test P5 checks the behaviour through Confluent.Kafka 2.16.0, which resolves `librdkafka.redist` 2.16.0 (`src/Parchwell.LoadGen/packages.lock.json` line 94).
- L2: Linux [cgroup-v2.rst](https://github.com/torvalds/linux/blob/e1a93c1918306748a44cba93fdb3acc0cbfc2c68/Documentation/admin-guide/cgroup-v2.rst) at the S61 commit, `memory.oom.group` lines 1481 to 1497, and `memory.stat` `anon` and `file` lines 1553 to 1577.
- L3: Kubernetes, [Share Process Namespace between Containers in a Pod](https://kubernetes.io/docs/tasks/configure-pod-container/share-process-namespace/), "Understanding process namespace sharing" (page text, `main` branch).
- L4: Kubernetes, [Jobs](https://kubernetes.io/docs/concepts/workloads/controllers/job/): "Job labels will have `batch.kubernetes.io/` prefix for `job-name`" (page text, `main` branch).
- S6, S61, S62, S66 to S71: docs/blueprint.md sources table (lines 867 and 926 to 936), as ADR-024 cites them. S68 gives `msg_cnt` and `msg_size`; S69 states that the effect of a policy change on an existing connection is implementation defined; S70 gives the Cilium `ipBlock` limit.
- Repository evidence: `results/K03/2026-12-22.md`; runs 51026268123 and 50668005092.



## Reading list

```reading-list
base 4a066145f92fec7bdc92cb7414edb353f2e468ac
change infra/ephemeral/variables.tf
change infra/ephemeral/eventhubs.tf
change infra/ephemeral/identity.tf
change tests/terraform/ephemeral/main.tftest.hcl
change src/Parchwell.LoadGen/Program.cs
change charts/parchwell/templates/_producer-subject.tpl
change charts/parchwell/templates/jobs.yaml
change charts/parchwell/values.yaml
change charts/parchwell/values.schema.json
change charts/parchwell/tests/test_producer_subject_chart.py
change charts/parchwell/tests/check.sh
change charts/parchwell/tests/test_loadgen_host.py
change tests/Parchwell.LoadGen.Tests/Rehearsal/LoadGenRehearsalHost.cs
change tests/Parchwell.LoadGen.Tests/Rehearsal/RehearsalEnvironment.cs
change tests/Parchwell.LoadGen.Tests/Rehearsal/LoadGenRehearsalStores.cs
change tests/Parchwell.LoadGen.Tests/Rehearsal/LoadGenRehearsalStoresTests.cs
change tests/Parchwell.ArchitectureTests/DeploymentContracts/ChartContractTests.cs
change src/Parchwell.LoadGen/ProducerSubject/ProducerSubjectHost.cs
change tests/Parchwell.LoadGen.Tests/ProducerSubject/ProducerSubjectOptionsTests.cs
change tests/Parchwell.LoadGen.Tests/ProducerSubject/ProducerSubjectRunTests.cs
change tests/Parchwell.LoadGen.Tests/ProducerSubject/ProducerQueueWithoutMetadataTests.cs
change tests/Parchwell.LoadGen.Tests/ProducerSubject/ManagedOutOfMemoryTests.cs
change tests/Parchwell.LoadGen.Tests/ProducerSubject/ProducerCgroupTests.cs
change tests/Parchwell.LoadGen.Tests/ProducerSubject/ProducerSubjectPublisherTests.cs
change docs/operations/chart-contract.md
change docs/operations/k03-producer-subject.md
change infra/scripts/phase/k03_producer_smoke.py
change infra/scripts/phase/phase.py
change infra/scripts/phase/rehearsal.py
change infra/scripts/phase/tests/test_k03_producer_smoke.py
change infra/scripts/phase/tests/test_rehearsal.py
change infra/scripts/phase/tests/test_phase.py
change infra/scripts/phase/tests/test_workflow.py
change docs/operations/k03-producer-smoke.md
change docs/operations/rehearsal.md
change .github/workflows/k03-producer-smoke.yml
change .github/workflows/scenario-rehearsal.yml
change infra/scripts/lifecycle/dispatch-state.py
change infra/scripts/lifecycle/check-offline.sh
change infra/scripts/tests/test_k03_producer_smoke_workflow.py
change infra/scripts/tests/test_dispatch_state.py
change infra/scripts/phase/tests/test_storage_readiness_workflow.py
section docs/adr/ADR-024.md lines 1-49
section docs/adr/ADR-003.md line 13
section docs/adr/ADR-020.md lines 19-27
section docs/blueprint.md line 735
section docs/blueprint.md line 750
section docs/blueprint.md line 867
section docs/blueprint.md lines 926-936
section infra/ephemeral/variables.tf lines 72-82
section infra/ephemeral/eventhubs.tf lines 1-33
section infra/ephemeral/identity.tf lines 1-54
section tests/terraform/ephemeral/main.tftest.hcl lines 488-545
section tests/terraform/ephemeral/main.tftest.hcl lines 768-775
section src/Parchwell.LoadGen/Program.cs lines 37-66
section src/Parchwell.LoadGen/Run/Execution/RunSessionFactory.cs lines 85-100
section src/Parchwell.LoadGen/packages.lock.json lines 94-98
section src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs lines 91-135
section charts/parchwell/templates/jobs.yaml lines 1-120
section charts/parchwell/templates/_consumer.tpl lines 22-131
section charts/parchwell/tests/test_b10_abrupt_host.py lines 48-62
section scenarios/K03/scenario.yaml lines 1-41
section infra/scripts/phase/phase.py lines 24-42
section infra/scripts/phase/phase.py lines 472-563
section infra/scripts/phase/phase.py lines 589-630
section infra/scripts/phase/phase.py lines 725-807
section infra/scripts/phase/phase.py lines 1576-1604
section infra/scripts/phase/phase.py lines 1871-1919
section infra/scripts/phase/phase.py lines 1935-1956
section infra/scripts/phase/rehearsal.py lines 32-60
section infra/scripts/phase/rehearsal.py lines 268-470
section infra/scripts/phase/rehearsal.py lines 776-907
section infra/scripts/phase/tests/test_rehearsal.py lines 363-374
section infra/scripts/phase/tests/test_rehearsal.py lines 1253-1280
section infra/scripts/phase/tests/test_phase.py lines 2672-2683
section infra/scripts/phase/tests/test_workflow.py line 138
section infra/scripts/phase/tests/test_workflow.py line 1022
section infra/scripts/phase/tests/test_storage_readiness_workflow.py lines 36-41
section infra/scripts/tests/test_dispatch_state.py lines 85-95
section infra/scripts/tests/test_dispatch_state.py line 194
section infra/scripts/lifecycle/dispatch-state.py lines 19-19
section infra/scripts/lifecycle/check-offline.sh lines 52-57
section infra/scripts/lifecycle/check-offline.sh lines 161-165
section infra/scripts/lifecycle/lifecycle.sh lines 254-300
section infra/scripts/lifecycle/lifecycle.sh lines 300-380
section .github/workflows/k03-memory-smoke.yml lines 1-260
section .github/workflows/scenario-rehearsal.yml lines 1-21
section .github/workflows/archive-smoke.yml lines 20-30
section .github/workflows/dotnet-verification.yml lines 400-420
section .github/CODEOWNERS lines 1-19
section results/K03/2026-12-22.md lines 1-30
section docs/operations/rehearsal.md lines 116-140
section docs/agents/factory.md heading Outcome responsibility
section docs/adr/ADR-023.md lines 1-16
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py lines 780-810
section tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json lines 1-20
section .github/workflows/sweeper.yml lines 1-30
section docs/agents/factory-planning.md lines 7-9
section docs/agents/factory-control.md lines 17-36
section .github/workflows/scenario.yml lines 1-30
section infra/ephemeral/outputs.tf lines 1-22
section infra/scripts/phase/consumer_repeat.py lines 56-66
section charts/parchwell/tests/check-loadgen-host.sh lines 1-11
```

## 10. Open questions for Hari

Each gives the recommended answer, which the text above already carries.

1. Plan shape and names. Recommended: this smoke plan first, then a separate scenario plan. The harness calls the producer half `K03-producer`, so the published `K03` consumer files and rules stay untouched. How the scenario file and expected outcome are laid out is left to the scenario plan. Alternative: name it `K03` with a new mode, which changes the rules the published half runs under.
2. Trial design. Recommended: four trials, both stall modes at 4096 and 512 MiB, with 65536-byte messages at 200 per second for 120 s. Alternative: two trials in `after_warmup` only. That saves about 6 min (estimate, 3C.3), but if open connections survive the policy, a second approved smoke is needed before the scenario plan.
3. Risks D1 to D8 (section 7). Recommended: accept each by name for this smoke. It observes D1 to D7. D8 is the one case in which criterion 8 is not met. Alternative for D8: a policy cleanup in the scheduled sweeper, which would add Kubernetes access to a workflow that has none.
4. Rehearsal tests. Recommended: change `test_h1_no_smoke_path_remains` and the loop at line 1263 of `test_rehearsal.py` as 3C.6 sets. The smoke path exists for `K03-producer` only, until the scenario plan replaces it. Alternative: dispatch the smoke with no rehearsal, which criterion 6 forbids.
5. Dispatches. Recommended: approve up to 2 `Rehearsal K03-producer` runs and 1 `k03-producer-smoke.yml` run on `main` after pull request 4 merges, with the thumbs-up docs/agents/factory.md "Item lifecycle" step 3 requires. Environment time is about 1 to 1.25 h (estimate, 2026-12-22, from run 50668005092).

## 11. Deferred work

| Item | On the verdict path? | Why deferral is permitted | Responsible step and stage | Completion evidence | Gate it blocks |
|---|---|---|---|---|---|
| The K03-producer scenario plan: stall mode, limits, late-delivery time, scenario layout, hypotheses, decision rules, expected outcome, five repeats of two configurations, the untested list, workflow admission, archive support, the scenario rehearsal | Yes | Each value comes from this smoke (decisions 7680251244 point 5 and 7688749440 point 5), and the live-infrastructure rule needs the smoke first | A `plan-pr` session of #982, after the smoke's evidence exists | An approved plan on #982 | The K03-producer scenario dispatch |
| The verifier judgement of ADR-024's endings and invalid-repeat rules, its mutation acceptance on `main` and a full-suite campaign that reports `equivalent` | Yes | The verifier reads the evidence format that the smoke first shows on the cluster; nothing here is judged | The scenario plan budgets and caps each run; its implementation runs them | Passing runs on `main`, linked in the evidence pack | Publication |
| Removal of the smoke rehearsal path | Yes | Until a scenario exists, the smoke is the only thing a rehearsal can run | The scenario plan, before its first dispatch | `test_h1_no_smoke_path_remains` forbids a smoke path for `K03-producer` too | That dispatch's rehearsal gate |
| A second smoke, if 512 MiB does not separate from 4096 MiB, or a trial that decides the stall mode is not observed | Only then | It cannot be known before the run | Hari's decision, on the handoff of 3D.2 | A new approval that names the run | Scenario plan approval |

## 12. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it would need to change a literal in section 3, a requirement or the file scope; when A3 reports anything but `qualified`; or when a test of section 6 cannot pass on the pinned contracts. In particular, WHEN test P5 fails, THEN `from_start` does not fill the queue as section 9 reads it, and the plan needs a revision before pull request 3.
