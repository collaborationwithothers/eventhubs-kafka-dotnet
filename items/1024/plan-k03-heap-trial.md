# k03-heap-trial contract-grade plan

Issue: [#1024](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1024). Parent: #911. Revision 2.
Base commit: `114f319c078f06e4c694d6142b76b2b7f6629b5a`.

This plan covers the trial of the heap-limit test that uses no Azure. It has two pull requests and one kind of workflow run. The cluster trial, the ADR and blueprint text, the scenario and the verdict come in later plans, because their numbers rest on this trial (section 11).

## 1. Goal and authority

The issue body's `Outcome`:

> A published result says, for a producer whose queue limit is sized to fit its pod, whether the default .NET heap limit still lets the pod be killed for memory, and whether a lowered heap limit prevents that.

The issue body's `Acceptance criteria`:

> - The scenario run has two configurations that differ only in the GC heap hard limit: the default against a lowered value.
> - The producer creates a new payload for each message.
> - The pod memory limit, the queue limit, the lowered heap limit and the load were chosen from a trial run on our cluster, and Hari approved them and the expected outcome before the scenario run.
> - The trial run recorded whether garbage collections ran, and whether a managed out-of-memory error leaves a usable record.
> - The published result gives each repeat's ending, and keeps a managed out-of-memory error apart from a kill by the kernel.
> - The published result states that workstation against server GC was not tested.
> - docs/adr/ and docs/blueprint.md describe the test that runs, not the replaced K03-heap and K03-gcmode, before the scenario run is dispatched.
> - Each Azure dispatch, the trial included, followed a passing rehearsal of the same `main` commit, and the plan states what that rehearsal cannot show.

Authority, in creation order:

1. The [issue decision 8064419682](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1024#issuecomment-8064419682), which adopts #911 decisions 7680390461, 7680406943, 7680537128 (points 1, 2 and 5), 7680682399, 7680779863 (points 1, 2, 4, 6 and 8), 7688749440 (points 2, 4 and 5), 8063232153 and 8064350959.
2. The [issue decision 8064509745](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1024#issuecomment-8064509745), "Trial the heap-limit test without Azure first". No Azure run of this test starts before that trial has run and its result is on the issue. The proposed numbers rest on it.

All nine `Predecessor PRs` are merged (REST `pulls/{n}`, read 2026-12-25). The item approval is the `ready-for-agent` event on #911 by `haripraghash` at 2026-12-13T21:26:06Z.

What this plan delivers toward the criteria: a producer that creates a new payload for each message, and measured endings from which the cluster trial's numbers are proposed. It completes no criterion that needs the cluster.

## 2. What planning found

These findings change how the later numbers must be chosen. F1 is fact from source and was reproduced. F2 to F4 come from a throwaway program on the planning machine (appendix A). They are not results of the repository's worker and are never published.

- **F1. A queued message is held twice.** The baseline sets `dotnet.producer.delivery.report.fields` to `all` (`src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs` line 129). With `all`, Confluent.Kafka 2.16.0 stores the message value in the delivery handler object of each `Produce` call and keeps that object alive with a `GCHandle` until the delivery report (S1). librdkafka also takes its own copy (`MSG_F_COPY`, S2). While delivery is stalled no report arrives. So a queue of Q MiB holds Q MiB of native memory and Q MiB of managed memory that no collection can free. In the program, managed memory after a forced full collection was 256 MiB for a 256 MiB queue with a new payload for each message, and 0 MiB with one reused payload.
- **F2. The band where a lowered limit helps is narrow.** In a 512 MiB container the default limit survived at queue limits of 192 to 224 MiB and was killed at 228, 232 and 240 MiB. Where both survived, the lowered limit cut peak use by 23 to 34 MiB. At 228 MiB, limits of 50 and 52 percent survived, so a lowered limit did prevent the kill there; 56 percent did not. At 232 MiB no lowered limit survived: 48, 50 and 51 percent ended in a managed out-of-memory error, and 53, 56, 60 and 65 percent were killed. Each of these is one run, except two default runs at 232 MiB. The case table of 4.3 is therefore dense around 224 to 232 MiB. The worker's own memory differs from the program's, so the band may sit elsewhere.
- **F3. A producer can fill its queue and still die.** At 232 MiB with 50 percent, the queue filled at 18562 ms and the process ended with a managed out-of-memory error after 332 further refused calls, which is about 1.7 s at 200 calls per second. Decision 8064350959 point 5 says that "survives" means the producer reaches `Local_QueueFull`. By that wording this producer survived. Open question 2 asks Hari to tighten it.
- **F4. A managed out-of-memory error does not always mean that the limit was too low.** Because of F1, a queue limit somewhat below half the pod already cannot fit under any heap limit. Then a lower limit gives a managed error, and a higher one gives a kill. The reading table of the issue needs that caveat when results are published.

**Route check.** The worker at `5380f480` was published and run once in Docker with no network, a 512 MiB limit, `StallMode` `from_start`, and an absent token file. It was killed (`OOMKilled` true, exit code 137) after 7449 accepted messages, with a readable journal. The cluster's `from_start` trial at the same limit accepted 7568 ([run 51425270495](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/51425270495), trial 2). So the production worker can run this trial with no broker, no token and no Azure.

## 3. Scope

Two pull requests, in this order. Each merges green on its own.

| PR | Files allowed to change | Size (estimate, 2026-12-25, from the sizes of the files they extend) | Merge |
|---|---|---|---|
| 1 `k03h-worker` | `src/Parchwell.LoadGen/ProducerSubject/ProducerSubjectOptions.cs`, `ProducerSubjectRun.cs`, `ProducerSubjectHost.cs`; `tests/Parchwell.LoadGen.Tests/ProducerSubject/ProducerSubjectFixture.cs`, `ProducerSubjectOptionsTests.cs`, `ProducerSubjectRunTests.cs`, new `ProducerSubjectHeapLimitTests.cs`; `docs/operations/k03-producer-subject.md` | 250 lines, 8 files | Agent, under the merge rule |
| 2 `k03h-trial` | new `infra/scripts/phase/k03_heap_trial.py`, `infra/scripts/phase/tests/test_k03_heap_trial.py`, `.github/workflows/k03-heap-trial.yml`, `infra/scripts/tests/test_k03_heap_trial_workflow.py`, `docs/operations/k03-heap-trial.md`; `infra/scripts/lifecycle/check-offline.sh` | 700 lines, 6 files | Hari: `.github/workflows/` is protected |

Must not change: `src/Parchwell.Kafka/`, `src/Parchwell.Scenarios/`, `src/Parchwell.Verifier/`, `tests/Parchwell.Verifier.Tests/`, `scenarios/`, `results/`, `charts/`, `docs/adr/`, `docs/blueprint.md`, `infra/ephemeral/`, every existing workflow, and any `packages.lock.json`. The first four and `scenarios/profiles/` hold mutation inputs. Leaving them alone means that both pull requests may merge before the K03-producer verdict without a new mutation run ([handover 8064358956](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-8064358956)). Acceptance command A3 proves it.

## 4. External contracts

### 4.1 Worker settings (enforced check 1)

`ProducerSubject__ScenarioId` accepts `K03-producer` or `K03-heap-limit`. `K03-heap-limit` is a harness name, as `K03-producer` is. It is not a new inventory item.

Two new names, required for `K03-heap-limit` and refused for `K03-producer`:

| Name | Accepted value |
|---|---|
| `ProducerSubject__QueueLimitKbytes` | a decimal integer from 65536 to 1048576 |
| `ProducerSubject__PayloadMode` | `new_per_message` |

A missing, unknown, refused or unaccepted setting gives the existing failure `k03_producer_subject_configuration_invalid:<name>` and exit code 1. Every other setting, fixed value and failure stays as docs/operations/k03-producer-subject.md "Settings" lists it, for both scenarios.

### 4.2 Worker behaviour for `K03-heap-limit`

- The client setting `queue.buffering.max.kbytes` is `QueueLimitKbytes`. Every other client setting is the baseline's. The registration record's `effective_settings` shows the value used.
- Each `Produce` call, the warm-up included, gets a `byte[]` of its own of `PayloadBytes` bytes, allocated before that message's `prepared` record. Its content is the same synthetic bytes as today.
- `DOTNET_GCHeapHardLimitPercent` is read by the runtime, not by the worker. The registration record's `gc_environment` already journals it.
- The journal, manifest and receipt formats do not change. For `K03-producer` nothing changes, the one reused payload included.

### 4.3 The trial script

`python3 infra/scripts/phase/k03_heap_trial.py run --group <group> --image <reference> --output <directory>` runs one group and writes `<directory>/k03-heap-trial-<group>.json`. It exits 0 when every run of the group is valid, else 1. It writes the file in both cases.

`python3 infra/scripts/phase/k03_heap_trial.py summarise <directory>` reads every `k03-heap-trial-*.json` under the directory and prints one Markdown table of cases (4.6). It exits 1 when a group is missing, repeated or unreadable, or when the groups name different commits.

Constants of the module, which no argument changes: pod limit 512 MiB, 3 repeats of each case, 2 CPUs, a wait limit of 240 s for each run, and these cases.

| Group | Queue limit, MiB (`QueueLimitKbytes`) | Cases, with `DOTNET_GCHeapHardLimitPercent` |
|---|---|---|
| `control` | baseline; 224 (229376) | `control`: unset, scenario `K03-producer`. `q224-h40`: `0x28` |
| `q208` | 208 (212992) | `q208-default`: unset. `q208-h46`: `0x2E`. `q208-h48`: `0x30` |
| `q216` | 216 (221184) | `q216-default`: unset. `q216-h47`: `0x2F`. `q216-h50`: `0x32` |
| `q220` | 220 (225280) | `q220-default`: unset. `q220-h48`: `0x30`. `q220-h50`: `0x32` |
| `q224` | 224 (229376) | `q224-default`: unset. `q224-h49`: `0x31`. `q224-h51`: `0x33` |
| `q228` | 228 (233472) | `q228-default`: unset. `q228-h50`: `0x32`. `q228-h52`: `0x34` |
| `q232` | 232 (237568) | `q232-default`: unset. `q232-h50`: `0x32`. `q232-h53`: `0x35` |
| `q240` | 240 (245760) | `q240-default`: unset. `q240-h52`: `0x34`. `q240-h54`: `0x36` |

Every case but `control` has the scenario `K03-heap-limit`. The number after `h` is the percent in decimal. There are 23 cases and 69 runs.

Within a group the runs alternate: repeat 1 of each case in the table's order, then repeat 2, then repeat 3.

Why these values:

- 512 MiB is the lower limit of K03-producer, so its cluster records can be compared.
- The queue limits surround the point where the default limit began to fail in F2.
- Each queue limit has two lowered percents: the smallest whole percents whose limits are at least 24 MiB and at least 36 MiB above the queue limit. In the program, survivors had 24.6 to 38.2 MiB above the queue, and 16.6 MiB failed. A margin alone does not decide the ending: at 232 MiB, margins of 24.0 and 29.1 MiB failed too. The two margins are policy values.
- What stays untested: percents above the second value of each queue limit, and below the first. In the program every higher percent tried, at 228 and 232 MiB, was killed.
- `q224-h40` sets the heap limit 19.2 MiB below the queue limit, so it should always end in a managed out-of-memory error. It answers whether that error leaves a usable record.
- `control` repeats a case the cluster has already run. It shows how close this trial comes to the cluster.
- The load is K03-producer's: 65536 bytes, 200 messages per second, 120 s. That is 24000 messages and 1500 MiB offered. A 240 MiB queue fills after 19.2 s, which leaves about 100 s of steady garbage.
- The variable is hexadecimal (S3), so every value is written with `0x`.

Each run is one container, started with exactly these options and no other:

```
docker run --detach --name <run name> --network none --memory 512m --memory-swap 512m --cpus 2
  --user 1654:1654 --read-only --cap-drop ALL --security-opt no-new-privileges
  --tmpfs /tmp --volume <run directory>:/work --env <name>=<value> ...
  --entrypoint /app/Parchwell.LoadGen <image> --k03-producer
```

- The environment holds the `ProducerSubject__` names of 4.1 with `Role` `producer`, `StallMode` `from_start` and `MemoryLimitMib` `512`, the case's `DOTNET_GCHeapHardLimitPercent` when it has one, and three synthetic identity values: `AZURE_TENANT_ID`, `AZURE_CLIENT_ID` and `AZURE_FEDERATED_TOKEN_FILE` `/tmp/no-token`, a file that does not exist.
- The run directory is new and empty for each run. The script sets its mode to 0777 with `chmod` after creating it, because the container's user 1654 must create `/work/producer-subject` in it and the runner's user is another one.
- The run name is `k03h-<case>-r<repeat>`. The identity settings are fixed: `RunId` `k03h-trial`, `Phase` and `ConfigurationId` `C0`, `RepeatNumber` the repeat, `JobName` and `PodName` the run name, `PodUid` `00000000-0000-4000-8000-000000000001`, `SourceCommit` the checked-out commit, `NamespaceName` `synthetic-ns` and `BlobEndpoint` `https://storage.example.invalid`. `AZURE_TENANT_ID` and `AZURE_CLIENT_ID` are both `00000000-0000-0000-0000-000000000001`.
- The script waits with `docker wait`, reads the container's state with `docker inspect`, then always removes the container. WHEN the wait limit passes, THEN it kills the container, and the run is invalid with the reason `timed_out`.
- `from_start` is used because no connection exists to stall. The queue fills without topic metadata (`ProducerQueueWithoutMetadataTests`).

### 4.4 End states and the reading

Each run has one `end_state`:

| `end_state` | Condition |
|---|---|
| `killed` | `State.OOMKilled` is true and the exit code is 137 |
| `managed_oom` | the exit code is 70 |
| `completed` | the exit code is 0 and the journal ends with `producer_end` |
| `other` | none of these |

`queue_full` is recorded apart from it: true when the journal holds a `synchronous_rejection` with `Local_QueueFull`. A run `survived` when `end_state` is `completed` and `queue_full` is true. This is the recommended answer to open question 2.

### 4.5 Validity (enforced check 2)

A run is invalid, with every reason that applies:

1. `timed_out`: the wait limit passed.
2. `end_state_other`: `end_state` is `other`.
3. `journal_unreadable`: the journal is missing, has a line that is not a record, does not start with a registration record, or has a gap in one writer's `sequence`. A torn last line is dropped only when `end_state` is `killed`.
4. `cgroup_mismatch`: the registration record's `cgroup_v2` is not true, or `memory_max` is not 536870912.
5. `queue_limit_mismatch`: `effective_settings` does not show the case's `queue.buffering.max.kbytes` (1048576 for `control`).
6. `heap_limit_mismatch`: `gc_environment` is not exactly the case's variable, or `gc_total_available_memory_bytes` differs from the expected limit by more than 1048576 bytes. The expected limit is 536870912 times the percent divided by 100, rounded down, with 75 where the variable is unset (S3).
7. `delivered`: a message has a `terminal` record with `NoError`.

An invalid run stays in the file, counts in no total and is not replaced. `summarise` lists it.

### 4.6 Evidence file

Strict JSON, keys sorted, no other keys:

- Top level: `dialect` `"k03_heap_trial"`, `schema_version` 1, `source_commit`, `group`, `image`, `constants` (the values of 4.3), `host` and `runs`.
- `host`: `kernel`, `docker_version`, `cgroup_version`, `cpu_model`, `l3_cache`, `logical_cpus`, `memory_mib`. The GC's budgets depend on the machine, so results are read with these.
- Each run: `case`, `repeat`, `queue_limit_kbytes`, `heap_limit_percent` (null when unset), `valid`, `reasons`, `end_state`, `queue_full`, `survived`, `exit_code`, `oom_killed`, `accepted`, `rejections` (count for each error code), `first_queue_full_ms`, `last_record_ms`, `managed_out_of_memory_record`, `client_errors` (count for each code), `registration` (`cgroup_v2`, `memory_max`, `cpu_max`, `server_gc`, `gc_total_available_memory_bytes`, `gc_environment`, `managed_version`, `native_version`) and `memory` (`rows`, `last`, `maximum`, the last two with the 13 value keys of the `memory` record).
- Times ending in `_ms` count from the journal's `window_start`.

`summarise` prints one row for each case with: valid runs; counts of `survived`, `killed`, `managed_oom` and `completed`; the least and greatest `accepted`; the greatest `memory_peak` in MiB; the least and greatest last collection count of each generation; and for `managed_oom` runs, how many hold the `managed_out_of_memory` record.

Below the table it prints one line for each invalid run: case, repeat, reasons, `end_state`, exit code, whether the queue had filled, and whether the record exists. A managed out-of-memory error can also end with another exit code or a torn journal, and ADR-024 "Consequences" expects this item to show how often. Those runs are invalid, so the table alone would hide them. The comment of 4.8 carries both parts.

### 4.7 The workflow

`.github/workflows/k03-heap-trial.yml`:

- `name: K03 heap trial`. The only trigger is `workflow_dispatch`, with no input.
- `permissions: contents: read`. No `environment`, no secret, no `id-token`, no Azure step.
- One job `trial` on `ubuntu-24.04`, `timeout-minutes: 60`, with a matrix `group` of the eight groups of 4.3 and `fail-fast: false`.
- Steps: require `refs/heads/main`; check out `github.sha` with `persist-credentials: false`; set up the SDK from `global.json`; build the LoadGen image as `scripts/verify-worker-images.sh` does (linux-x64, locked restore, `PublishContainer` to an archive, then `docker load`); run the script; and, under `always()`, upload `k03-heap-trial-<group>-<run id>-<attempt>` with `retention-days: 90` and `if-no-files-found: error`. Actions are pinned to the SHAs that `scenario-rehearsal.yml` and `k03-producer-smoke.yml` use.

### 4.8 The runs and what they decide

After pull request 2 merges, the control session dispatches the workflow on `main`. Cap: 2 runs, one to use and one spare for a run with an invalid group. Exhaustion action: `push -wip and hand off to the next session`. No code is in progress then, so the session posts what it has and the decision Hari must take. Each run is recorded in a `## Control action` comment. Expected time is about 25 minutes for each run (estimate, 2026-12-25: nine containers of at most about 125 s for each group, side by side, plus the build). WHEN every container of a group reaches its 240 s limit, THEN the group takes 36 minutes plus the build, inside the 60 minutes.

The session that reads the run posts the `summarise` table on #1024 with the run link, and states which of these holds. The rules are fixed here, before the data exists. Each needs 3 valid runs of the cases it names, and R3 needs them of every default case.

| Rule | Holds when | What is proposed to Hari |
|---|---|---|
| R1 | at some queue limit the default case is `killed` 3 of 3 and at least one of its lowered cases `survived` 3 of 3 | a cluster trial around that queue limit and percent |
| R2 | R1 does not hold, some default case is `killed` 3 of 3, and every lowered case at those queue limits has 3 valid runs, none of which `survived` | whether the test is worth its Azure time. The trial then found a queue limit that the default limit does not protect, and no tested lowered limit that does. The comment names the percents tried |
| R3 | no default case is `killed` in any run | whether the test is worth its Azure time. The trial then found no kill once the queue limit is set at or below 240 MiB |
| R4 | anything else, mixed repeats included | the table as it is, with no reading |

The table also states whether the `control` case agrees with the cluster: all 3 runs `killed`, with 6812 to 8324 accepted messages. That is within 10 percent of the cluster's 7568, a policy value. WHEN it does not agree, THEN the comment says that this trial's numbers may not carry over to the cluster.

No rule drops the test, approves a number or starts an Azure run. Nothing from this trial is published as a result.

## 5. Requirements

Pull request 1:

- W1. WHEN `ScenarioId` is `K03-heap-limit` and both new settings are accepted, THEN the worker starts, and `effective_settings` shows the given queue limit and otherwise the same settings as for `K03-producer`.
- W2. WHEN a new setting is missing or outside 4.1 for `K03-heap-limit`, or present for `K03-producer`, THEN the worker refuses it by name and exits 1 before it creates a client or a file.
- W3. WHEN `K03-heap-limit` runs, THEN no two `Produce` calls get the same array, and every array has the same content.
- W4. WHEN `K03-producer` runs, THEN every call gets the same array, and its settings and journal are as today.
- W5. WHEN a payload allocation throws `OutOfMemoryException`, THEN the `managed_out_of_memory` record is written, the exit code is 70, and that message has no `prepared` record.

Pull request 2:

- T1. WHEN `run` executes a group, THEN it starts three containers for each case of the group, with the options and environments of 4.3, in the alternating order.
- T2. WHEN a container ends, times out or cannot be started, THEN it is removed, the run is recorded, and the next run starts.
- T3. WHEN a run's evidence is read, THEN `end_state`, `queue_full`, `survived` and `reasons` follow 4.4 and 4.5.
- T4. WHEN `summarise` reads eight groups of one commit, THEN it prints the table of 4.6, counts valid runs only, and lists every invalid run below it. WHEN a group is missing, repeated, unreadable or of another commit, THEN it exits 1.
- T5. WHEN the workflow file is read, THEN it has the trigger, permissions, matrix and steps of 4.7, and nothing that reaches Azure.

## 6. Invariants and safety rules

- No Azure resource, credential or environment is used. The containers have no network.
- `K03-producer` behaves as before, so its cluster run and its coming verdict are unaffected.
- No Kafka baseline setting changes. `queue.buffering.max.kbytes` is inventoried for K03 (`BaselineSettingsCatalog.cs` line 123) and is set for the new scenario only.
- Standing fixture rule. When an existing test's fixture is rejected by a check this plan adds, the implementer does exactly one of: (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce. It never permits removing a case, loosening an assertion or changing a check. The implementation notes list each change with the check that forces it ([#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567) point 2).

## 7. Test map

Pull request 1:

- W1, W2 `ProducerSubjectOptionsTests`: the `K03-heap-limit` set is accepted for both roles; each of its names missing is refused by name; `QueueLimitKbytes` 65535 and 1048577 are refused, 65536 and 1048576 accepted, `0x10000` and an empty value refused; `PayloadMode` `reused` is refused; for `K03-producer`, each new name present is refused by name; `ScenarioId` `K03-heap` is refused. Every existing case stays.
- W1 `ProducerSubjectHeapLimitTests`: with `QueueLimitKbytes` 229376, `effective_settings` equals the `K03-producer` set except `queue.buffering.max.kbytes` `229376`.
- W3, W4 `ProducerSubjectRunTests`, with the fake producer recording each value: three messages after a warm-up give four different arrays with equal content for `K03-heap-limit`, and one array for `K03-producer`.
- W5 `ProducerSubjectHeapLimitTests`: an allocation that throws at index 1 gives the records `registration`, `window_start`, `prepared` 0, `accepted` 0 and `managed_out_of_memory`, and exit code 70. How the test makes the allocation throw is the implementer's choice.

Pull request 2, `test_k03_heap_trial.py` with a scripted command runner:

- T1: the exact argument list of `q224-default` repeat 1 and `q224-h49` repeat 1, which differ only in run name, run directory, repeat values and `DOTNET_GCHeapHardLimitPercent=0x31`; the `control` case has no new setting and no heap variable; the nine runs of `q208` start in the order default, h46, h48, three times. The run directory has mode 0777 under a umask of 0077. A table test gives the two percents of each queue limit as the smallest whole percents that leave at least 24 and at least 36 MiB.
- T2: a failing start, a wait that passes 240 s and a failing inspect each still issue the remove, and the next run starts.
- T3, one journal for each: `killed` with a torn last line (valid); exit code 137 with `OOMKilled` false (`end_state_other`); exit code 70 with and without the record (both valid); exit code 70 with a torn last line (`journal_unreadable`); exit code 0 without `producer_end` (`end_state_other`); a queue-full rejection followed by exit code 70 (`queue_full` true, `survived` false); a completed run without a rejection (`survived` false); a gap; `cgroup_v2` false; `memory_max` 536870911; a wrong queue limit; a missing and an extra GC variable; `gc_total_available_memory_bytes` for 49 percent at 263066746 (valid) minus 1048576 (valid) and minus 1048577 (`heap_limit_mismatch`); one `NoError` terminal (`delivered`).
- T4: eight groups give 23 rows; an invalid run is left out of every count and has its line, with exit code 1 and `end_state_other` in one case and exit code 70 and `journal_unreadable` in another; a missing group, a repeated group, a cut file and a second commit each exit 1.
- T5 `test_k03_heap_trial_workflow.py`: `on` is exactly `workflow_dispatch`; `permissions` is exactly `contents: read`; no `environment`, no `secrets.`, no `azure/` action; the matrix equals the module's groups; the guard fails for `refs/heads/x`.

## 8. Deployment assumptions

Live facts read from this repository's records:

- `scenario-rehearsal.yml` runs on GitHub-hosted `ubuntu-24.04` with Docker: job 159996549485 of run 51755007274, 2026-12-25, runner group `GitHub Actions`, image version 20261129.29.1.
- Hosted `ubuntu-24.04` runners use cgroup v2. In job 160060690117 (run 51774883743, 2026-12-25, runner group `GitHub Actions`) the shard `b10-end-to-end` passed. Its test has the trait `CGroupV2` (`tests/Parchwell.LoadGen.Tests/Abrupt/B10AbruptEndToEndTests.cs` line 21), and the code it runs accepts only a `cgroup2` mount (`src/Parchwell.LoadGen/Run/Abrupt/B10AbruptCgroup.cs` line 84). Run 46239081499 (2026-11-29) passed the same capture inside a Docker container with a memory limit, as the [plan check 8064820324](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1024#issuecomment-8064820324) read it.

Assumptions that only the run can settle. No Kafka connection is involved in any of them. A failure costs one run without Azure and cannot give a wrong number, because check 2 marks the run invalid.

- D1. Inside the container, the worker reads its limit from `memory.max` and its use from `memory.current`, `memory.peak` and `memory.stat` on that runner. The planning machine uses cgroup v1, where these values are null.
- D2. Docker reports `OOMKilled` for the kernel's kill on that runner, as it did on the planning machine.
- D3. The runner has room for one 512 MiB container at a time.

What this trial cannot show, and the cluster trial must: the kubelet, containerd and the node's kernel; the publisher container beside the producer; the NetworkPolicy stall of an open connection; authenticated connections and their memory; and the GC's budgets on the node's processor, whose cache size differs from the runner's.

## 9. Acceptance commands

- A1 (PR 1): `dotnet test tests/Parchwell.LoadGen.Tests -c Release` and `dotnet test tests/Parchwell.ArchitectureTests -c Release`. Evidence: all pass.
- A2 (PR 2): `python3 -m unittest discover -s infra/scripts/phase/tests`, `python3 -m unittest discover -s infra/scripts/tests` and `bash infra/scripts/lifecycle/check-offline.sh`. Evidence: all pass.
- A3 (both): `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --base $(git merge-base origin/main HEAD) --head HEAD --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`. Evidence: `qualified` with no renewal. WHEN it reports anything else, THEN the implementer stops.
- A4 (PR 2): one local `run --group control` with Docker before the pull request opens. Evidence: the evidence file. On a cgroup v1 machine every run is expected to be invalid with only `cgroup_mismatch`, and the implementation notes say so.
- A5: the required checks of each pull request.

`check-offline.sh` gains one entry in `expected_triggers`: `'k03-heap-trial.yml': {'workflow_dispatch': ''}`.

### Plan-check questions

- (a) No step's effort scales with an unknown number. A run has 69 containers, with a wait limit of 240 s each. At most 2 runs.
- (b) Broader than the authority: the `control` case, and seven queue limits where the decision asks for a trial. Both exist so that the numbers can rest on evidence. Stricter: `survived` needs a completed window (open question 2). The outcome is quoted, not restated.
- (c) Section 8, D1 to D3. The worker's journal format is on `main` (`ProducerSubjectJournal.cs`, `ProducerSubjectRun.cs`), and the route check read a real journal.
- (d) Routes. (1) `.github/workflows/dotnet-verification.yml` runs the .NET, Python and offline checks. (2) `check-offline.sh` lines 76 to 98 compare triggers only for listed names, and the `actionlint` loop from line 166 lints every workflow; the new file has no `queue` key. (3) The C5 qualification: `input_maps` in `c5_runtime.py` lines 878 to 912, run at `5380f480`, selects no `src/Parchwell.LoadGen` source and nothing under `infra/`. (4) `scripts/verify-worker-images.sh` builds the same image. (5) The workflow file on `main` must exist before it can be dispatched, which pull request 2 gives. (6) No rehearsal gate applies, because no Azure run is started.
- (e) Check 1 reads its names and ranges from worker constants and judges the environment. It selects its rule from `ScenarioId`, which is part of that environment; the W2 tests show that each mixed set is refused. Check 2 takes the expected limits and settings from the module's case table, chosen by the group argument and the run order, never from the journal it judges.
- (f) `none`.

## 10. Sources

Read on 2026-12-25 with `curl` of the raw files at the pinned refs, and the repository at the base commit.

- S1: confluent-kafka-dotnet v2.16.0, [Producer.cs](https://github.com/confluentinc/confluent-kafka-dotnet/blob/v2.16.0/src/Confluent.Kafka/Producer.cs): lines 1083 to 1087 pass `message.Value` to the delivery handler object when the value field is enabled; lines 1156 to 1166 store it; line 323 allocates the `GCHandle`; line 235 onward finds and frees it in the delivery report callback; lines 748 to 775 read the setting. That memory therefore stays in use until the report is inference from these lines, and appendix A shows it.
- S2: the same tag, [Impl/SafeKafkaHandle.cs](https://github.com/confluentinc/confluent-kafka-dotnet/blob/v2.16.0/src/Confluent.Kafka/Impl/SafeKafkaHandle.cs) line 411.
- S3: .NET documentation, [Runtime configuration options for garbage collection](https://learn.microsoft.com/en-us/dotnet/core/runtime-config/garbage-collector), dotnet/docs at commit 34066a7c5304546732da4e3b9214a35d72cd0389, lines 16, 303, 342, 350 and 379: the default limit in a container, the percent setting, and hexadecimal values for environment variables (blueprint source S62).
- Repository evidence: runs 51425270495 and 51756467980, and [control action 8064135711](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/982#issuecomment-8064135711).

## Reading list

```reading-list
base 114f319c078f06e4c694d6142b76b2b7f6629b5a
change src/Parchwell.LoadGen/ProducerSubject/ProducerSubjectOptions.cs
change src/Parchwell.LoadGen/ProducerSubject/ProducerSubjectRun.cs
change src/Parchwell.LoadGen/ProducerSubject/ProducerSubjectHost.cs
change tests/Parchwell.LoadGen.Tests/ProducerSubject/ProducerSubjectFixture.cs
change tests/Parchwell.LoadGen.Tests/ProducerSubject/ProducerSubjectOptionsTests.cs
change tests/Parchwell.LoadGen.Tests/ProducerSubject/ProducerSubjectRunTests.cs
change tests/Parchwell.LoadGen.Tests/ProducerSubject/ProducerSubjectHeapLimitTests.cs
change docs/operations/k03-producer-subject.md
change infra/scripts/phase/k03_heap_trial.py
change infra/scripts/phase/tests/test_k03_heap_trial.py
change .github/workflows/k03-heap-trial.yml
change infra/scripts/tests/test_k03_heap_trial_workflow.py
change docs/operations/k03-heap-trial.md
change infra/scripts/lifecycle/check-offline.sh
section src/Parchwell.LoadGen/ProducerSubject/ProducerSubjectJournal.cs lines 70-95
section src/Parchwell.LoadGen/ProducerSubject/ProducerSubjectCgroup.cs lines 12-50
section tests/Parchwell.LoadGen.Tests/ProducerSubject/ProducerQueueWithoutMetadataTests.cs lines 1-27
section tests/Parchwell.LoadGen.Tests/ProducerSubject/ManagedOutOfMemoryTests.cs lines 15-80
section src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs lines 121-130
section infra/scripts/phase/k03_producer_smoke.py symbol summarise
section infra/scripts/phase/k03_producer_smoke.py symbol parse_journal
section infra/scripts/phase/k03_producer_smoke.py symbol has_gap
section scripts/verify-worker-images.sh lines 1-60
section .github/workflows/scenario-rehearsal.yml lines 1-60
section .github/workflows/k03-producer-smoke.yml lines 1-40
section .github/workflows/dotnet-verification.yml lines 400-420
section docs/adr/ADR-024.md lines 1-49
section docs/blueprint.md line 275
section docs/blueprint.md line 750
section docs/adr/ADR-019.md lines 22-36
section AGENTS.md heading Handoffs
section tests/Parchwell.LoadGen.Tests/Abrupt/B10AbruptEndToEndTests.cs lines 14-25
section src/Parchwell.LoadGen/Run/Abrupt/B10AbruptCgroup.cs lines 50-90
section global.json lines 1-5
section docs/agents/factory-scenarios.md lines 1-30
section docs/operations/rehearsal.md lines 108-145
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol input_maps
section tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json lines 1-20
section src/Parchwell.LoadGen/Parchwell.LoadGen.csproj lines 1-12
```

## Open questions for Hari

The text above already carries each recommended answer.

1. **The second copy of each message.** With the default client setting, every queued message is held once by librdkafka and once by .NET (F1). Recommended: keep the default. It is the baseline and Confluent.Kafka's own default, so it is what a reader most likely runs, and "a queue limit that fits the pod" must then count each message twice. Alternative: set `dotnet.producer.delivery.report.fields` to `key,status`, which drops the .NET copy. In the program a 416 MiB queue then survived in 512 MiB with the default heap limit (appendix A). That answers a different question, about garbage alone, and the setting is not inventoried for K03.
2. **What "survives" means.** Decision 8064350959 says that the producer reaches `Local_QueueFull`. Recommended: it reaches `Local_QueueFull` and also finishes its window. Otherwise a producer that dies about 1.7 s after its queue fills counts as a survivor (F3). Both facts are recorded either way.
3. **The trial.** Recommended: the 23 cases of 4.3, three times each, on GitHub-hosted runners in a new manual workflow without Azure, at most 2 runs, with rules R1 to R4. Alternative: run the script in an agent's workspace, which needs no workflow. This one has cgroup v1, so the worker could not record its memory use, and no run record would exist to link.
4. **Risks D1 to D3** (section 8). Recommended: accept each by name for this trial. The first run shows each of them, at no Azure cost.

## 11. Deferred work

| Item | On the verdict path? | Why deferral is permitted | Responsible step and stage | Completion evidence | Gate it blocks |
|---|---|---|---|---|---|
| The cluster trial: chart, phase script, rehearsal, workflow, stall mode, numbers and risks | Yes | Decision 8064509745 puts this trial first and rests the numbers on it | A `plan-pr` session of #1024, after the table of 4.8 is posted and Hari has said that the test goes on | An approved plan that names the run, with its thumbs-up | Every Azure run of this test |
| ADR-024, ADR-019 lines 22, 24 and 36, and blueprint lines 275 and 750: describe the heap-limit test in place of K03-heap and K03-gcmode | Yes | The criterion sets the deadline at the scenario dispatch. Whether the test goes on, and what "survives" means, are not settled yet | The same planning session. Hari merges | The merged pull request | The scenario dispatch |
| The scenario, its expected outcome, the judge, and mutation acceptance | Yes | They need the cluster trial's numbers. They change mutation inputs, so they merge after the K03-producer verdict or need another mutation run for it | The scenario plan, after the cluster trial | Approved plan and passing runs on `main` | The scenario dispatch and publication |

## 12. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a literal of section 4, a requirement or the file scope; when A3 reports anything but `qualified`; or when a test of section 7 cannot pass on the pinned contracts.

## Appendix A. The planning program

Run on 2026-12-25 on the planning machine: 4 logical CPUs, a 260 MiB L3 cache, cgroup v1, .NET SDK 10.0.402, Confluent.Kafka 2.16.0. A console program called `Produce` 200 times per second with 65536-byte values, to 32 partitions of a topic at `127.0.0.1:1`, where nothing listens, for 45 to 60 s, under a memory cgroup limit. Up to 11 ran side by side. Each row is one run, except where it says otherwise. The program is not the repository's worker, and the machine's cache is far larger than a cluster node's is likely to be, so these numbers only shaped the case table.

In a 4096 MiB container, 256 MiB queue:

| Payload | Report fields | Managed memory after a full collection, MiB | Peak cgroup use, MiB |
|---|---|---|---|
| one, reused | `all` | 0 | 279 |
| new for each message | `all` | 256 | 668 |
| new for each message | `key,status` | 0 | 404 |

In a 512 MiB container, new payload for each message, fields `all`:

| Queue limit, MiB | Default (75 percent) | Lowered limit |
|---|---|---|
| 160 | completed, peak 383 and 382 (2 runs) | not run |
| 192 | completed, peak 448 and 446 (2 runs) | 43 percent: completed, peak 414 |
| 208 | completed, peak 478 | 46 percent: completed, peak 454 |
| 216 | completed, peak 494 | 47 percent: completed, peak 468 |
| 224 | completed, peak 510 to 511 (3 runs) | 40 percent: managed error before the queue filled (2 runs); 46 and 47 percent: managed error after it filled; 49 percent: completed, peak 487 |
| 228 | killed | 50 percent: completed, peak 496; 52 percent: completed, peak 512; 56 percent: killed |
| 232 | killed (2 runs) | 48, 50 and 51 percent: managed error after the queue filled; 53, 56, 60 and 65 percent: killed |
| 240 | killed | 50 and 51 percent: managed error after the queue filled; 52 percent: killed |

In a 512 MiB container, new payload for each message, fields `key,status`:

| Queue limit, MiB | Default (75 percent) | Lowered limit |
|---|---|---|
| 320 | completed, peak 375 | not run |
| 384 | completed, peak 441 | 20 percent: completed, peak 413 |
| 416 | completed, peak 471 | 10 percent: completed, peak 438 |
