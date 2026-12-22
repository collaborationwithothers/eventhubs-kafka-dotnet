# K03 memory smoke

The K03 memory smoke runs a subject and a witness consumer member four times, with the subject's memory limit at 4096, 1024, 512 and 256 MiB, under a load that builds a backlog. It records the subject's cgroup memory counters and the .NET garbage collector's figures, how each member ended, and whether the group lost partitions or raised errors. It is a diagnostic, not a scientific run, and it writes nothing under `results/`.

The smoke has no `expected.yaml` and produces no archive, judge or candidate. Its result lets the later K03-consumer scenario plan choose the lower memory limit (C1) and the load. Its run IDs start `k03s-`, and its telemetry carries `scenario_id` K03 and configuration C0.

The sequence, the bounds and the evidence file are set by plan k03-memory-smoke of [issue 946](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/946), revision 2, `items/946/plan-k03-memory-smoke.md` at commit `45158c17352d8a9a59a6047567c801565f30a163` on branch `claude/946-plan`, sections 3B.1 to 3B.8, approved in [approval 7883126091](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/946#issuecomment-7883126091). The code is `infra/scripts/phase/k03_memory_smoke.py`. It extends the [K02 CPU smoke](k02-cpu-smoke.md) module (`k02_cpu_smoke.py`) and reuses its trial steps, readiness poll, range read and clock. It provides its own constants, shapes, row parsing, trial records and commands, and it never patches the K02 module.

## Commands

`phase.py` has three commands, each without an argument: `prepare-k03-memory-smoke`, `run-k03-memory-smoke` and `collect-k03-memory-smoke`. `prepare` records scenario K03, phase C0 and configuration C0 with purpose `k03_memory_smoke` and run kind `smoke`. `run` runs the consumer storage access check and then the four trials, and saves each trial in the phase state before the next starts. `collect` writes the evidence file from the saved trials.

`Phase.values` and `Phase.render` take the keyword `subject_memory_limit_mib`. They refuse it with `subject_memory_limit_unsupported`, before any command runs, unless the mode is `consumer-subject` and the scenario in `phase.json` is K03. The K02 keyword `subject_cpu_limit_millicores` is refused for K03 in the same way, so passing both cannot succeed.

## Trials and bounds

Trial n is repeat n of scenario K03, configuration C0. The subject's memory limit is the trial's: 4096, 1024, 512 and 256 MiB for trials 1 to 4. The witness keeps the chart's resources. Both members process by waiting 200 ms per message.

The steps are those of [K02 CPU smoke "Trials and bounds"](k02-cpu-smoke.md#trials-and-bounds) steps 1 to 7, with these changes only:

- Step 1 renders the subject with `consumer_memory_limit_mib` set to the trial's limit.
- Step 4 runs the load generator with the K03 scenario's profile, `k03-consumer`: 30 offered attempts per second for 240 s, with the `c01-consumer` payloads (the profile as of run 50638086005; from pull request 1 of plan k03-run the profile offers 20 attempts per second for 90 s with 300000-byte payloads).
- In step 5 a subject whose container the kernel killed ends its Job as failed (`backoffLimit: 0` and `restartPolicy: Never`), so its `job_end` is `failed`. The trial goes on to the witness as for any other end.

A trial whose steps 1 to 3 succeeded is `observed`, whatever steps 4 to 6 found. Any other trial is `not_attempted` with the reason of the step that stopped it, or `run_not_started`, `consumer_storage_access_not_ready`, `safety_stop` or `run_budget_exhausted`. A subject that ends before readiness gives `readiness_not_observed` with no member objects, so its container reason is not recorded.

The bounds are configured caps, not measurements, and the K02 module's values: readiness 300 s, polls 5 s apart, member waits ending 900 s after the witness apply, a final read of 300 s, a worst case of 4410 s per trial and a run budget of 16200 s. Before a trial, if the time since `run` started plus 4410 s exceeds 16200 s, that trial and every later one are `not_attempted` with reason `run_budget_exhausted` and none of their Jobs is applied. The expected time is about 12 min per trial and about 45 to 60 min for the `smoke` job (estimate, 2026-12-20, from K02 smoke run 49924099533 plus the 90 s by which this load is longer; not measured).

Whether the load falls inside both members' windows is not guaranteed. The load lies inside both 480 s windows only when the time from the later member's `Subscribe` to the start of the load is at most 480 s less the load's duration: 240 s for the 240 s load of run 50638086005, and 390 s for the 90 s load from pull request 1 of plan k03-run. The evidence records each member's first resource row, which directly precedes its `Subscribe`, and the load generator container's start and end, so a reader can tell for each trial. Such a trial still counts as `observed`.

## Evidence file

`collect` writes `k03-memory-smoke.json` to `<artifacts>/k03-memory-smoke/`: strict JSON, UTF-8, keys sorted, `dialect` `k03_memory_smoke`, `schema_version` 1, with `run_id`, `source_commit`, `scenario` `K03`, `configuration` `C0`, `bounds` (with `limits_mib` `[4096, 1024, 512, 256]`), `consumer_storage_access` (null when no trial was saved) and four trials.

A trial has the keys of a K02 trial, with `subject_memory_limit_mib` in place of `subject_cpu_limit_millicores`: `trial`, `outcome`, `reason`, `subject_job`, `witness_job`, `readiness`, `loadgen` and `members`. A member object has the keys of a K02 member object, with these two changes:

| Key | Meaning |
|---|---|
| `registration` | the five registration keys `cgroup_v2`, `cpu_max`, `memory_max`, `server_gc` and `gc_total_available_memory_bytes`, or null when `registration.json` was not read or lacks one |
| `resource` | `rows`; `first` and `last` (by `row_sequence`), each with `event_utc` and the eight value keys below, or null when there is no row; and `maximum`, the largest non-null value of each of the eight value keys over the rows, or null when no row holds one |

The eight value keys are `memory_current`, `memory_peak`, `memory_events_max`, `memory_events_oom`, `memory_events_oom_kill`, `gc_total_memory_bytes`, `gc_heap_size_bytes` and `gc_committed_bytes`. Each is an integer or null. A `resource` row without the nine keys (the eight and `event_utc`), or with a value of the wrong type, makes the member's read `row_invalid`, and its row-derived keys then hold what was read before the row. A row of an unknown kind, a `statistics` row included, is ignored. The module writes no row, log or blob content into the evidence beyond these keys.

`container`, `pod_phase` and `pod_reason` come from the `pods.json` that the workflow's `collect-job` writes. A subject the kernel killed for memory would show `container` `{"state": "terminated", "reason": "OOMKilled", "exit_code": 137}` if the pod evidence carries that reason. Whether it does is a deployment assumption this smoke observes (below).

## Reading the counters

These describe what each value means. They are not results.

- `memory_current` is the cgroup v2 file `memory.current`: "The total amount of memory currently being used by the cgroup and its descendants" ([cgroup-v2.rst](https://github.com/torvalds/linux/blob/e1a93c1918306748a44cba93fdb3acc0cbfc2c68/Documentation/admin-guide/cgroup-v2.rst), lines 1328 to 1333, read 2026-12-20).
- `memory_peak` is `memory.peak`: "The max memory usage recorded for the cgroup and its descendants since either the creation of the cgroup or the most recent reset for that FD" (same source, lines 1471 to 1478). The file may be absent from a kernel; the value is then null in every row.
- `memory_events_max`, `memory_events_oom` and `memory_events_oom_kill` are the `max`, `oom` and `oom_kill` counts of `memory.events`. `max` counts the times the cgroup's memory usage "was about to go over the max boundary"; `oom` counts the times it "was reached the limit and allocation was about to fail"; `oom_kill` counts the processes of the cgroup "killed by any kind of OOM killer" (same source, lines 1499 to 1539). The same source says "all fields in this file are hierarchical", so the counts include events down the hierarchy.
- `server_gc` is `GCSettings.IsServerGC` ([documentation](https://learn.microsoft.com/en-us/dotnet/api/system.runtime.gcsettings.isservergc), read 2026-12-20). `gc_total_available_memory_bytes` is `GC.GetGCMemoryInfo().TotalAvailableMemoryBytes`, which the documentation describes "when the last garbage collection occurred" ([documentation](https://learn.microsoft.com/en-us/dotnet/api/system.gcmemoryinfo.totalavailablememorybytes), read 2026-12-20). It is read once at start, before the consumer is built, so whether it reflects the container limit before the first collection is not stated by the source and is recorded, not judged.
- `gc_total_memory_bytes` is `GC.GetTotalMemory(false)`, "the heap size, in bytes, excluding fragmentation" ([documentation](https://learn.microsoft.com/en-us/dotnet/api/system.gc.gettotalmemory), read 2026-12-20). No read forces a collection.
- `gc_heap_size_bytes` and `gc_committed_bytes` are `HeapSizeBytes` and `TotalCommittedBytes` of `GC.GetGCMemoryInfo()` ([HeapSizeBytes](https://learn.microsoft.com/en-us/dotnet/api/system.gcmemoryinfo.heapsizebytes), [TotalCommittedBytes](https://learn.microsoft.com/en-us/dotnet/api/system.gcmemoryinfo.totalcommittedbytes), read 2026-12-20). The `GetGCMemoryInfo` figures describe the last collection, not the moment of the row.

The memory outside the GC heap is not computed by the module. ADR-022 Amendment 3 leaves its definition to the K03-consumer scenario plan, which chooses it from the recorded values.

## Deployment assumptions

The smoke observes four assumptions that no test covers (plan section 7, accepted in the approval above):

- `memory.peak` exists in the `workload` pool's container cgroups.
- `GC.GetGCMemoryInfo().TotalAvailableMemoryBytes` read before the first collection reflects the container limit.
- A container the kernel kills for memory appears in the `pods.json` of `collect-job` with `state.terminated.reason` `OOMKilled`. The Kubernetes documentation states the reason: "The `OOMKilled` reason shows that the container tried to use more memory than its limit" (`manage-resources-containers.md` line 749 at kubernetes/website commit `9ae9a382993e4ff3809b32d7882189455fd7ec24`, read 2026-12-20). The AKS memory-usage article that the blueprint's S67 row cites does not mention it (`aks-increased-memory-usage-cgroup-v2.md` at commit `023c03f599c73bfcf4c16da482d74b84c8e603fb` holds no "oom", counted 2026-12-20), so only the Kubernetes page supports the reason. The K02 smoke showed `terminated` states with reason `Completed` in the same file, not an `OOMKilled` one.
- Event Hubs accepts the `k03-consumer` load, about 0.97 MB per second from one load generator (estimate, 2026-12-20, from the profile's configured values; not measured). From pull request 1 of plan k03-run the profile offers about 6.0 MB per second (estimate, 2026-12-20, from the profile's configured values; not measured). The `loadgen` outcome and the processed counts of each trial show it.

## Exit status

`run-k03-memory-smoke` exits 1 when any trial is `not_attempted`, and 0 otherwise. A killed subject, a managed out-of-memory exit, partition loss and consumer errors are findings, not failures. `collect-k03-memory-smoke` writes the file from saved state even after a failed run, and exits 1 only when it cannot write it.

## Rehearsal

`PARCHWELL_SCENARIO=K03 python3 infra/scripts/phase/phase.py rehearse` rehearses this smoke, not a scenario, against a local Apache Kafka broker; [rehearsal](rehearsal.md) describes the runner. It shows that the module's sequence, the K03 registration fields, the memory resource rows, the cgroup file parsing and the evidence file work end to end. The runner writes each member host's cgroup files as static text, with `memory.current`, `memory.peak` and the counts of `memory.events` at 0.

It cannot show a memory limit, memory growth, an OOM kill, an `OOMKilled` reason, a managed out-of-memory exit under a limit or the `workload` pool's cgroup files: the members run as host processes with no resource limit, the cgroup files are static, and the emulator writes no `pods.json`. A rehearsal is never evidence about K03.

A rehearsal of K03 is the only rehearsal that runs a smoke. `test_h1_no_smoke_path_remains` in `infra/scripts/phase/tests/test_rehearsal.py` forbids a smoke path for K02 and pins K03 as the only one, until the K03-consumer scenario plan makes `Rehearsal K03` rehearse the scenario.

The paragraphs above describe the rehearsal until pull request 5 of plan k03-run merges. From that pull request, `Rehearsal K03` rehearses the K03-consumer scenario, not this smoke, and its success also satisfies this smoke workflow's gate: `require_rehearsal` of `infra/scripts/phase/phase.py` matches the run title only.

## Workflow

`.github/workflows/k03-memory-smoke.yml` runs the smoke. It is the [K02 CPU smoke](k02-cpu-smoke.md) workflow with the K03 names. Its only trigger is `workflow_dispatch`, with one input, `confirm_memory_smoke`, a boolean that must be true. Its `guard` step refuses a run that is not on `main`, without the confirmation or with a malformed Azure identifier. Its `smoke` job uses the `parchwell-scenarios` environment, and both jobs run in the `parchwell-ephemeral` concurrency group, so at most one ephemeral environment exists. The `prepare`, `smoke_run` and `collect` steps run `prepare-k03-memory-smoke`, `run-k03-memory-smoke` and `collect-k03-memory-smoke`, and the evidence directory is uploaded as artifact `k03-memory-smoke-<run id>-<attempt>`.

The rehearsal gate runs as step `rehearsal` of the `smoke` job, before any step that installs a tool, logs in or applies infrastructure. It passes only when a `scenario-rehearsal.yml` run titled `Rehearsal K03` concluded `success` on the dispatched commit (`REHEARSAL_GATED` holds K03; [rehearsal](rehearsal.md#the-gate)). What an operator must do: dispatch `scenario-rehearsal.yml` with `scenario` K03 on `main`, wait for `success`, then dispatch this workflow on `main` at the same commit. After any merge to `main` the rehearsal is repeated.

`dispatch-state.py` lists `k03-memory-smoke.yml` in `WORKFLOWS`, so the sweeper waits for a running smoke before it destroys the ephemeral layer. Only a merged workflow on `main` is dispatched, and only as AGENTS.md hard safety rule 8 allows.

## Offline checks

`infra/scripts/phase/tests/test_k03_memory_smoke.py` runs the module against stub commands and a fake clock, and `infra/scripts/phase/tests/test_rehearsal.py` covers the rehearsal of K03.
