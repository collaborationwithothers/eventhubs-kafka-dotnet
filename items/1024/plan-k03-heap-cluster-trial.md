# k03-heap-cluster-trial contract-grade plan

Issue: [#1024](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1024). Parent: #911. Revision 2.
Base commit: `ecd01f43d2854034a8e6cf0ceefdab0f06ebefab`.

This plan covers the trial of the heap-limit test on the cluster, and the ADR and blueprint text that still describes the replaced tests. It has three pull requests and one kind of Azure run. The scenario, its expected outcome and the verdict come in a later plan, and only if this trial finds numbers for them.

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

1. [Decision 8064419682](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1024#issuecomment-8064419682), which adopts #911 decisions 7680390461, 7680406943, 7680537128 (points 1, 2 and 5), 7680682399, 7680779863 (points 1, 2, 4, 6 and 8), 7688749440 (points 2, 4 and 5), 8063232153 and 8064350959.
2. [Decision 8064509745](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1024#issuecomment-8064509745): the trial without Azure comes first. It has run ([run 51815821638](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/51815821638)) and its result is [on the issue](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1024#issuecomment-8071722092).
3. [Approval 8065016157](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1024#issuecomment-8065016157) of the first trial's plan. Points 1 and 2 carry over: the delivery-report setting stays at the baseline, and "survives" means that the producer reaches `Local_QueueFull` and also finishes its window.
4. [Decision 8066982221](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1024#issuecomment-8066982221), which amends that plan's acceptance commands. The reading of `not_applicable` in A5 below follows its point 1.
5. [Decision 8071877889](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1024#issuecomment-8071877889): plan a trial on the cluster that "tries a few queue limits around 224 MiB with the default heap limit and about 49 percent", with this stop rule: "if no queue limit separates the two settings in all repeats within the approved runs, there is no scenario run, and the heap limit is published as not tested".

All nine `Predecessor PRs` are merged. The item approval is the `ready-for-agent` event on #911 by `haripraghash` at 2026-12-13T21:26:06Z.

What this plan delivers toward the criteria: the third (numbers from the cluster), the fourth and the seventh, and the eighth for its own runs. The others need the scenario.

## 2. What planning found

- **F1. The useful band will probably sit below 224 MiB on the cluster.** The control case of the first trial and the cluster ran the same producer at 512 MiB, killed each time. The first trial accepted 7610 to 7613 messages. The cluster, with the stall after a warm-up, accepted 7243 to 7324 ([published values](../../results/K03/2026-12-25.md); smoke run 51425270495, trial 4). So the cluster producer had 17.9 to 23.1 MiB less room for payload. In this test each queued message is held twice, so the same loss of room moves the band down by 8.9 to 11.6 MiB. From an edge between 220 and 224 MiB that gives 208 to 215 MiB (inference).
- **F2. The move may be smaller.** The largest sampled managed memory was 9.4 MiB in the first trial's control case and 18.5 to 18.6 MiB on the cluster. Some of that difference is probably garbage from the 150 s between the warm-up and the window, which a collection can free (inference). Then the band stays closer to 224 MiB. The queue limits of 4.4 therefore run from 208 to 224 MiB.
- **F3. The band is narrow.** In the first trial only 224 MiB separated the two settings, of seven limits 4 to 8 MiB apart. A step above 4 MiB could miss it.
- **F4. A full set of repeats at every limit wastes Azure time.** A limit whose first pair already ends the wrong way can no longer separate "in all repeats". The sequence of 4.4 drops it at once.

F1 to F3 come from trials, which are never published as results.

## 3. Scope

Three pull requests, in this order. Each merges green on its own. `k03h-docs` and `k03hc-script` do not depend on each other.

| PR | Files allowed to change | Size (estimate, 2026-12-25, from the sizes of the files they copy or extend) | Merge |
|---|---|---|---|
| 1 `k03h-docs` | `docs/adr/ADR-024.md`, `docs/adr/ADR-019.md`, `docs/adr/review-map.md`, `docs/blueprint.md` | 25 lines, 4 files | Hari: `docs/` is protected |
| 2 `k03hc-script` | `charts/parchwell/values.schema.json`, `charts/parchwell/templates/_producer-subject.tpl`, `charts/parchwell/tests/test_producer_subject_chart.py`, `charts/parchwell/tests/test_loadgen_host.py`, `tests/Parchwell.ArchitectureTests/DeploymentContracts/ChartContractTests.cs`; `infra/scripts/phase/phase.py`, `infra/scripts/phase/rehearsal.py`, `infra/scripts/phase/k03_producer_smoke.py`, new `infra/scripts/phase/k03_heap_cluster_trial.py`; `infra/scripts/phase/tests/test_phase.py`, `test_rehearsal.py`, `test_workflow.py`, `test_k03_producer_smoke.py`, new `test_k03_heap_cluster_trial.py`; `docs/operations/chart-contract.md`, `docs/operations/rehearsal.md`, new `docs/operations/k03-heap-cluster-trial.md` | 1300 lines, 17 files | Agent, under the merge rule |
| 3 `k03hc-workflow` | new `.github/workflows/k03-heap-cluster-trial.yml`; `.github/workflows/scenario-rehearsal.yml`; `infra/scripts/lifecycle/check-offline.sh`, `infra/scripts/lifecycle/dispatch-state.py`; `infra/scripts/phase/phase.py` (`REHEARSAL_GATED` and its comment); new `infra/scripts/tests/test_k03_heap_cluster_trial_workflow.py`; `infra/scripts/tests/test_dispatch_state.py`; `infra/scripts/phase/tests/test_storage_readiness_workflow.py`, `test_workflow.py`, `test_phase.py`; `docs/operations/rehearsal.md`, `docs/operations/k03-heap-cluster-trial.md`; `docs/adr/review-map.md` | 560 lines, 13 files | Hari: `.github/workflows/` and `docs/adr/` are protected |

Must not change: `src/`, `scenarios/`, `results/`, `infra/ephemeral/`, `infra/cluster/`, `infra/persistent/`, `infra/scripts/phase/k03_heap_trial.py`, `infra/scripts/phase/k03_producer_run.py`, `tests/Parchwell.Verifier.Tests/`, every workflow not named above, and any `packages.lock.json`. The worker already accepts this scenario with either stall mode (`src/Parchwell.LoadGen/ProducerSubject/ProducerSubjectOptions.cs` lines 119 to 131).

#1023 is adding its own workflow to several of the same lists. Where a list below has gained another entry, `K03-heap-limit` or the new workflow goes after it, and nothing else changes.

## 4. External contracts

### 4.1 Chart (enforced check 1)

- `scenario_id` accepts `K03-heap-limit`, added at the end of both lists in the schema. It is a harness name for K03, as `K03-producer` is, not a new inventory item.
- `K03-heap-limit` renders mode `producer-subject` only. It has no judge Job. `configuration_id` and `phase` are equal, and `repeat` is required, 1 to 31 as the schema already allows.
- For `K03-heap-limit`, `runtime.producer_subject` has `memory_limit_mib`, `stall_mode`, `queue_limit_kbytes` (integer, 65536 to 1048576) and optionally `heap_limit_percent` (integer, 10 to 90). For `K03-producer` the two new keys are refused, and everything it renders stays byte for byte as it is.
- For `K03-heap-limit` both containers get `ProducerSubject__QueueLimitKbytes` and `ProducerSubject__PayloadMode` `new_per_message`. The worker requires both for either role. `ProducerSubject__ScenarioId` is `K03-heap-limit`.
- Only the `producer` container gets `DOTNET_GCHeapHardLimitPercent`, and only when `heap_limit_percent` is present. The value is `0x` and two uppercase hexadecimal digits, because the runtime reads the variable as hexadecimal (S1). 49 percent is `0x31`.
- The resources, probes, volumes, identity, node pool and security settings are those of the `K03-producer` pod.

### 4.2 Phase script

- `SCENARIOS` gains `"K03-heap-limit": {"C0": "C0"}`.
- `producer_subject` values are accepted for `K03-heap-limit` with exactly the keys `memory_limit_mib`, `stall_mode`, `queue_limit_kbytes` and `heap_limit_percent`, where the last is null for the default. A null is left out of the chart values. Any other combination gives the existing failure `producer_subject_unsupported`.
- New commands: `prepare-k03-heap-cluster-trial`, `run-k03-heap-cluster-trial`, `collect-k03-heap-cluster-trial` and `cleanup-k03-heap-cluster-trial`.
- The run ID is `k03h-<run id>-<attempt>`. `RUN_PATTERN` of `k03_producer_smoke.py` becomes `k03(?:p|h|-producer)-[0-9]+-[0-9]+`, so the existing cleanup accepts it.
- `delete-workload` also deletes the run's network policies for `K03-heap-limit`, as it does for `K03-producer`.

### 4.3 One trial

A trial is one Job, run as the `after_warmup` trials of the producer smoke run (`k03_producer_smoke.py`, `stall_and_wait`, `delete_policy`, `read_publication`), with its caps unchanged: 300 s for the producer to start, the policy 60 s after it is seen, 900 s for the Job. The policy and the Job are deleted and confirmed gone on every path. One that may remain sets the safety stop, and no later trial starts.

Fixed for every trial: pod limit 512 MiB, `after_warmup`, and the worker's load of 65536 bytes, 200 messages per second and 120 s. `repeat` is the trial's number.

- 512 MiB and the load are K03-producer's, so its cluster records can be compared.
- `after_warmup` is the mode that decision 7680537128 point 5 sets and that K03-producer used. The first trial could only use `from_start`.

Timeline of one trial, in seconds from the producer's start: the warm-up is delivered by 45; the policy is applied by 120, or the trial is invalid; the window starts 150 after the delivery; the queue is full 16.6 to 17.9 into the window; the window ends 120 after its start. The container of a surviving producer lived 272 s in the smoke. The longest trial there took 293 s from one policy deletion to the next. The oldest queued message is 120 s old at the end, below `message.timeout.ms` 300000.

### 4.4 The sequence

| Queue limit, MiB (`queue_limit_kbytes`) | Default case | Lowered case | Lowered limit above the queue limit, MiB |
|---|---|---|---|
| 208 (212992) | `q208-default` | `q208-h46`, `0x2E` | 27.5 |
| 212 (217088) | `q212-default` | `q212-h47`, `0x2F` | 28.6 |
| 216 (221184) | `q216-default` | `q216-h47`, `0x2F` | 24.6 |
| 220 (225280) | `q220-default` | `q220-h48`, `0x30` | 25.8 |
| 224 (229376) | `q224-default` | `q224-h49`, `0x31` | 26.9 |

Each lowered percent is the smallest whole percent whose limit is at least 24 MiB above the queue limit. This is the rule that gave the one case that worked in the first trial, `q224-h49`. At the same queue, 51 percent was killed in 2 of 3 runs.

A pair separates when the default trial is `killed` and the lowered trial `survived`, both valid (4.5, 4.6).

1. Trial 1 is `q224-h40` (`0x28`). Its heap limit is 19.2 MiB below its queue limit, so it should end in a managed out-of-memory error. It shows whether that error leaves a usable record on the cluster. It decides nothing else.
2. Round 1, trials 2 to 11: each queue limit in ascending order, the default case and then the lowered case. Both run whatever the first one gives.
3. The queue limits whose first pair separated are the candidates. The lowest goes first, because its lowered case has the most room in the pod. It runs four more pairs, default then lowered. WHEN a trial is invalid or does not end as a separating pair needs, THEN the limit is dropped at once and the next candidate follows.
4. WHEN a queue limit has five separating pairs, THEN the sequence ends. Five is the scenario's repeat count, so the trial asks of the numbers what the scenario will.
5. The sequence also ends when no candidate is left, when 31 trials have started (the schema's largest `repeat`), when the time already used plus 2370 s would pass 12000 s, or at the safety stop. The two times are the smoke's policy values.

Each queue limit then has one `status`:

| `status` | Condition |
|---|---|
| `separated` | five separating pairs |
| `failed` | not `separated`, and at least one valid trial that did not end as a separating pair needs |
| `unsettled` | anything else |

The run has one `outcome`: `separated` when one limit is; `none_separated` when all five are `failed`; otherwise `unsettled`. `run` exits 0 for the first two, else 1.

### 4.5 End states

| `end_state` | Condition on the `producer` container |
|---|---|
| `killed` | terminated with reason `OOMKilled` |
| `managed_oom` | exit code 70, and not reason `OOMKilled` |
| `completed` | exit code 0, and the journal's last record is `producer_end` |
| `other` | none of these |

`queue_full` is true when the journal holds a `synchronous_rejection` with `Local_QueueFull` for a message of the window. A trial `survived` when `end_state` is `completed` and `queue_full` is true.

### 4.6 Validity (enforced check 2)

A trial is invalid with every reason that applies, in this order:

1. `not_observed`: the smoke's sequence gave one of its reasons, kept in `reason`. No other reason is then listed.
2. `end_state_other`.
3. `journal_invalid`: the published journal, manifest and receipt fail the rules of docs/operations/k03-producer-smoke.md "A valid journal".
4. `publisher_failed`: the `publisher` container did not exit 0, or its `oom_kill_after` differs from `oom_kill_before`.
5. `policy_invalid`: the policy was not confirmed, was applied late, or its deletion was not confirmed.
6. `warmup_missing`: no `NoError` terminal for the warm-up message.
7. `delivered`: a `NoError` terminal for a message of the window.
8. `cgroup_mismatch`: `cgroup_v2` is not true, or `memory_max` is not 536870912.
9. `queue_limit_mismatch`: `effective_settings` does not show the case's `queue.buffering.max.kbytes`.
10. `heap_limit_mismatch`: `gc_environment` is not exactly the case's variable, or `gc_total_available_memory_bytes` differs by more than 1048576 from 536870912 times the percent divided by 100, rounded down, with 75 for the default.

An invalid trial is recorded and is not replaced within the run.

### 4.7 Evidence

`collect` writes two files to `k03-heap-cluster-trial/` under the artifact directory. They hold no address and no host name of the Event Hubs namespace.

`k03-heap-cluster-trial.json` is strict JSON with sorted keys and closed keys:

- Top level: `dialect` `"k03_heap_cluster_trial"`, `schema_version` 1, `run_id`, `source_commit`, `scenario`, `bounds` (the values of 4.3 and 4.4, and the smoke's caps), `permissions`, `outcome`, `limits` and `trials`.
- Each of `limits`: `queue_limit_kbytes`, `heap_limit_percent` (the lowered one), `status`, `separating_pairs`.
- Each of `trials`, in start order: `trial`, `case`, `round` (null for trial 1), `queue_limit_kbytes`, `heap_limit_percent` (null for the default), `job`, `outcome`, `reason`, `valid`, `reasons`, `end_state`, `queue_full`, `survived`; `policy`, `pod`, `containers` and `publication` with the smoke's keys; `accepted`, `rejections`, `first_queue_full_ms`, `last_record_ms`, `managed_out_of_memory_record`, `client_errors`; and `registration` and `memory` with the keys that `k03_heap_trial.py` gives them (`REGISTRATION_KEYS`, `MEMORY_KEYS`), the three collection counts included.
- A trial that did not start has no entry.

`k03-heap-cluster-trial.md` has one row for each trial: number, case, round, valid, `end_state`, queue full, survived, accepted, first queue full, last record, greatest `memory_peak` in MiB, the last three collection counts, and whether the managed record exists. Below it stand one line for each invalid trial with its reasons, one line for each queue limit with its `status`, and the `outcome`.

### 4.8 Rehearsal

`rehearsal.py` supports `K03-heap-limit` on Linux, with one configuration, `C0`. It uses the emulation that `K03-producer` uses: the paused broker, the two-container Job, the written cgroup files and the producer's topic. It runs the trial module on the 208 MiB limit only, for one round and without trial 1, and then `collect`.

The scripted kill applies only to a producer that has no `DOTNET_GCHeapHardLimitPercent`. `K03-producer` never has it, so its rehearsal does not change. The kill comes 20 s after `window_start`, and the queue is full after 16.64 s.

The configuration is `counted` when `collect` exits 0, trial `q208-default` is `killed` with `queue_full` true, trial `q208-h46` `survived`, and neither has a reason other than `heap_limit_mismatch`. That one is expected, because the local process has no memory limit for the runtime to take a percent of.

It cannot show: a real memory limit, the kernel's kill or the publisher's survival of it; whether a lowered heap limit changes anything; a managed out-of-memory error or its exit code in a pod; the heap limit that the runtime computes in the pod; whether Cilium enforces the policy; Entra ID, DNS or Blob access; or more than one round. docs/operations/rehearsal.md and the trial's page say so.

### 4.9 Workflow

`.github/workflows/k03-heap-cluster-trial.yml` is `k03-producer-smoke.yml` with only these changes:

- `name: K03 heap-limit cluster trial`. The one input is `confirm_heap_cluster_trial`, a required boolean, default false, with the description `Confirm the K03 heap-limit cluster trial, which applies and destroys the ephemeral environment`. `PARCHWELL_CONFIRM_HEAP_CLUSTER_TRIAL` replaces the smoke's variable in the environment and the guard.
- `PARCHWELL_SCENARIO` is `K03-heap-limit` in both jobs and in the rehearsal step. `PARCHWELL_PURPOSE` is `k03_heap_cluster_trial`.
- The four commands of 4.2 replace the smoke's, in both jobs. The run step is named `Run the heap-limit trials`, and the collect and upload steps say `heap-limit trial evidence`.
- The artifact is `k03-heap-cluster-trial-<run id>-<attempt>`, with the path `k03-heap-cluster-trial` of the artifact directory.
- The `stop` job's `PARCHWELL_RUN_ID` starts `k03h-`.

Triggers, permissions, concurrency, environments, runner, timeouts, action pins and the order and conditions of the steps do not change.

The lists that name `k03-producer-smoke.yml` gain the new file: `check_queue` and both `actionlint` lists of `check-offline.sh`, and `WORKFLOWS` of `dispatch-state.py`, so that the sweeper waits for the run. `REHEARSAL_GATED` and the options of `scenario-rehearsal.yml` gain `K03-heap-limit`. `docs/adr/review-map.md` gains a row for `docs/operations/k03-heap-cluster-trial.md` with the records of the `k03-producer-smoke.md` row.

### 4.10 The runs and what they decide

After pull requests 2 and 3 merge, and while no other dispatch uses the ephemeral environment, the control session does this:

1. It dispatches `scenario-rehearsal.yml` on `main` with `scenario` `K03-heap-limit`, and waits for `success`. Cap: 4 rehearsals in all. They use no Azure. Exhaustion action: `push -wip and hand off to the next session`.
2. It dispatches `k03-heap-cluster-trial.yml` on `main` at the same commit, with `confirm_heap_cluster_trial` true.

Cap: 2 runs of `k03-heap-cluster-trial.yml`. The second is dispatched only when the first has no evidence file or has the outcome `unsettled`. The rules below then read the second run only, and the comment posts both tables. No job is re-run. Exhaustion action: `push -wip and hand off to the next session`; no code is in progress then, so the session posts what it has. Each dispatch is recorded in a `## Control action` comment.

The control session posts the Markdown file of 4.7 on #1024 with the run link, and states which rule holds. The rules are fixed here, before the data exists.

| Rule | Holds when | What follows |
|---|---|---|
| C1 | the outcome is `separated` | A `plan-pr` session of #1024 plans the scenario with that queue limit and percent, 512 MiB and this load. Hari approves the numbers and the expected outcome |
| C2 | the outcome is `none_separated` | The stop rule of decision 8071877889: no scenario run, and the heap limit is published as not tested |
| C3 | the outcome is `unsettled`, or there is no evidence file | After the first run, the second run. After the second, the stop rule, because no queue limit separated the settings within the approved runs |

With C2 or C3 the comment also says whether every default trial was `killed` at 208 MiB or survived at 224 MiB, because then the band may lie outside the limits tried.

The comment states separately what trial 1 showed: the ending, the exit code in the pod's status, and whether the journal and its `managed_out_of_memory` record were published. It also states the collection counts.

A trial is never published as a result, and a limit that separates here is confirmed only by the scenario's own fresh repeats.

Expected time of one run (estimate, 2026-12-25, from smoke run 51425270495: at most 293 s for each trial, 1149 s for the rest of the job and 61 s for the stop job): 19 trials, which is one candidate that holds, take at most 1 h 53 min; 31 trials take at most 2 h 52 min. The job's limit is 6 h.

### 4.11 Documentation text

Pull request 1 makes exactly the replacements of appendix A. It also adds one paragraph to `docs/blueprint.md`, after the paragraph that starts `ADR-024, its entry in section 4,`:

> The K03 note in section 12 and the ADR-024 and ADR-019 text on K03-heap-limit follow [#911 decision 8064350959](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-8064350959), adopted on #1024 by [decision 8064419682](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1024#issuecomment-8064419682), [#1024 approval 8065016157](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1024#issuecomment-8065016157), point 2, and [#1024 decision 8071877889](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1024#issuecomment-8071877889). Hari's merge of its pull request records approval of them.

In `docs/adr/review-map.md`, the rows of records 019 and 024 get the version that `git hash-object` prints for each changed file, and the sentence of 024 becomes the new Scope sentence. The implementer first checks the links of both records, as that file asks.

The frozen inventory row of K03 (line 735) keeps its text. The text holds for every outcome of the trial, because it makes the third dispatch conditional. `scenarios/K03-producer/expected.yaml`, `scenarios/K03/expected.yaml` and `results/` still name the old tests. They are published or protected and stay; `results/K03/2026-12-25.md` line 177 already corrects them.

## 5. Requirements

Pull request 1:

- P1. WHEN the replacements are made, THEN neither ADR nor the blueprint names `K03-heap` as a dispatch or `K03-gcmode`, and `scripts/adr-reading.py` finds records 019 and 024 checked.

Pull request 2:

- S1. WHEN the chart renders `K03-heap-limit`, THEN the Job follows 4.1. WHEN a value is outside 4.1, THEN the render fails and prints no Job.
- S2. WHEN the chart renders `K03-producer`, THEN the output is unchanged.
- S3. WHEN `phase.py` is given subject values outside 4.2, THEN it fails with `producer_subject_unsupported` before any command runs.
- S4. WHEN `run` executes, THEN the trials, their order and the drops follow 4.4.
- S5. WHEN a network policy verb is not permitted, THEN no trial starts and the outcome is `unsettled`.
- S6. WHEN a trial ends on any path, THEN its policy and Job are deleted and confirmed, or the safety stop is set and no later trial starts.
- S7. WHEN a trial's evidence is read, THEN `end_state`, `queue_full`, `survived` and `reasons` follow 4.5 and 4.6.
- S8. WHEN `collect` runs after a complete, a cut-off or a missing `run`, THEN it writes both files of 4.7 and exits 0. With no saved trial, `trials` is empty and the outcome is `unsettled`.
- S9. WHEN the rehearsal runs `K03-heap-limit`, THEN it follows 4.8, and the `K03-producer` rehearsal behaves as before.

Pull request 3:

- W1. WHEN the workflow is compared with `k03-producer-smoke.yml`, THEN it differs only as 4.9 lists.
- W2. WHEN no passing `Rehearsal K03-heap-limit` run exists for the commit, THEN the gate fails before the Azure login.
- W3. WHEN a run is active, THEN the sweeper's dispatch lookup sees it.

## 6. Invariants and safety rules

- One ephemeral environment at a time: the workflow shares the concurrency group `parchwell-ephemeral`. The job destroys its ephemeral layer on every path, and the `stop` job stops AKS.
- No role, identity, network or Terraform change. The producer sends only to the existing topic `k03-producer`, under the grant that `TF_VAR_k03_producer_topic_enabled` already gives.
- `K03-producer`, its published result and the first trial's script behave as before.
- No Kafka baseline setting changes. `queue.buffering.max.kbytes` is inventoried for K03 and set for `K03-heap-limit` only.
- Standing fixture rule. When an existing test's fixture is rejected by a check this plan adds, the implementer does exactly one of: (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce. It never permits removing a case, loosening an assertion or changing a check. The implementation notes list each change with the check that forces it ([#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567) point 2).

## 7. Test map

Pull request 1:

- P1: `test_review_reading.py` `test_table_is_valid` and `test_each_sentence_stands_in_its_record`, unchanged, and acceptance command A1.

Pull request 2:

- S1 `test_producer_subject_chart.py`: `queue_limit_kbytes` 229376 with percent 49 gives `0x31` on the producer only; without a percent neither container has a `DOTNET_` variable; percent 10 gives `0x0A`. Accepted: 65536, 1048576, 10, 90, `repeat` 31. Refused: 65535, 1048577, 9, 91, `repeat` 32, a missing `queue_limit_kbytes`, mode `judge`, mode `loadgen`. `test_loadgen_host.py`: the built worker accepts the rendered environment of both containers. `ChartContractTests`: the list ends with the new name.
- S2 the same chart test: every existing case unchanged, and each new key refused for `K03-producer`.
- S3 `test_phase.py`: the exact key set for each of the two scenarios is accepted, each other's set is refused, and a null percent is absent from the values. `test_workflow.py` line 141: the sorted list of `SCENARIOS` gains `'K03-heap-limit'` between `'K03'` and `'K03-producer'`.
- S4 `test_k03_heap_cluster_trial.py`, with scripted endings:
  - only 216 separates in every pair: 19 trials, in the order trial 1, 208, 212, 216, 220, 224, then four pairs at 216; outcome `separated`;
  - no pair separates: 11 trials, `none_separated`, exit 0;
  - 212 and 216 are candidates and 212 fails at its last lowered trial: 27 trials, 212 `failed`, 216 `separated`;
  - 212, 216 and 220 are candidates, and the first two fail at their last lowered trial: 31 trials, 220 `unsettled`, outcome `unsettled`, exit 1;
  - a candidate's default trial survives in round 2: its lowered trial does not run;
  - an invalid trial in round 1 with no other fault at that limit: that limit `unsettled`, outcome `unsettled`;
  - used time 9630 s starts a trial and 9631 s does not;
  - a table test gives each percent as the smallest whole percent that leaves at least 24 MiB.
- S5, S6 the same file: one `no` answer starts nothing; a policy whose deletion is not confirmed stops the sequence; a render failure, an apply failure and a producer that never starts each still delete the policy and the Job.
- S7 the same file, one journal for each: `OOMKilled` with a torn last line (valid, `killed`); exit code 137 with reason `Error` (`end_state_other`); exit code 70 with and without the managed record (both valid); exit code 70 with a torn last line (`journal_invalid`); a full queue and then a kill (`queue_full` true, `survived` false); a completed window with no rejection (`survived` false); `oom_kill` 0 then 1 (`publisher_failed`); an application 121 s late (`policy_invalid`) and 120 s (valid); no warm-up delivery; one window delivery; the warm-up delivery alone is not `delivered`; `memory_max` 536870911; a wrong queue limit; a missing and an extra `DOTNET_GC` variable; for 49 percent, 263066746 minus 1048576 (valid) and minus 1048577 (`heap_limit_mismatch`).
- S8 the same file: exact key sets of both levels; a full run, a run cut after trial 5 and no saved state; the namespace name and the endpoint address of the fixture appear in neither file.
- S9 `test_rehearsal.py`: with stand-in hosts the configuration is `counted`; a lowered trial that is killed, and a reason other than `heap_limit_mismatch`, each give `not_counted`; the kill does not reach a producer with the heap variable; the existing `K03-producer` cases stay. In `test_rehearsal_jobs_render_with_pinned_helm` (line 1489), `if scenario == 'K03-producer':` becomes `if scenario in ('K03-producer', 'K03-heap-limit'):`, because that loop renders consumer modes, which 4.1 refuses for the new name.
- `test_k03_producer_smoke.py`: `cleanup` accepts `k03h-1-1` and still refuses `k03x-1-1`.

Pull request 3:

- W1 `test_k03_heap_cluster_trial_workflow.py`: the parsed smoke workflow with the changes of 4.9 applied equals the new file; the guard fails without the confirmation, off `main`, and with an identifier that is not a UUID.
- W2 `test_phase.py`: a run titled `Rehearsal K03-heap-limit` passes; one titled `Rehearsal K03-producer` and an empty list fail. Line 2731 becomes `self.assertEqual(('K03', 'K03-producer', 'K03-heap-limit'), phase.REHEARSAL_GATED[-3:])`; WHEN #1023 has added `K04` first, THEN it is `('K03', 'K03-producer', 'K04', 'K03-heap-limit')` with `[-4:]`. `test_workflow.py`: the rehearsal workflow's option list.
- W3 `test_dispatch_state.py`: the `WORKFLOWS` value, one empty page for the new file, and the call counts that the extra lookup changes. `test_storage_readiness_workflow.py`: one entry, `('k03-heap-cluster-trial.yml', 'smoke'): None`.

## 8. Deployment assumptions

Live facts, read on 2026-12-25 from this repository's records:

| Fact | Read |
|---|---|
| The workflow identity may create, get and delete network policies in `parchwell` | Artifact 17705791859 of run 51425270495 (2026-12-23): `permissions` all `yes` |
| The policy stalls an open, idle connection after a warm-up, before any load | The same artifact, trials 3 and 4: warm-up delivered, 0 deliveries in the window |
| At 512 MiB the pod reports `OOMKilled` and 137, and the publisher survives, under load | The same artifact, trials 2 and 4: publisher `Completed`, exit code 0 |
| The `loadgen` node runs cgroup v2, and the producer reads its limit | The same artifact, trial 2: `cgroup_v2` true, `memory_max` 536870912, heap ceiling 402653184 |
| `parchwell-scenarios` jobs run on runner label `gh-linux` | Job `smoke` of the same run |
| The worker honours the queue limit and the heap percent in a memory-limited Linux container, and a managed out-of-memory error left the record and exit code 70 in 3 of 3 runs | Artifacts of run 51815821638 (2026-12-25), on a hosted runner, with no connection |
| A `K03-heap-limit` journal fits the 64 MiB cap | The same artifacts: the largest of 69 journals is 7599677 bytes |

Assumptions that no test or read covers. Open question 3 asks Hari to accept each by name.

- D1. In the pod, a managed out-of-memory error ends the container with exit code 70, and the publisher then uploads the journal. It is seen only without Kubernetes. It would happen under load, on a connection stalled after a warm-up. Trial 1 shows it. A failure costs only that answer.
- D2. The runtime in the pod takes the percent of the container's limit when the variable is set. On the cluster only the default was read, at process start before any connection. Check 2 reason 10 stops a wrong limit from counting.
- D3. The band lies between 208 and 224 MiB and is wide enough for a step of 4 MiB. Section 2 gives the evidence, taken under load. If it fails, the stop rule applies.
- D4. When both workflow jobs are lost, a network policy can remain until the next run resets the namespace. The producer smoke run had the same risk (docs/operations/k03-producer-smoke.md, "Workflow").

## 9. Acceptance commands

- A1 (PR 1): `git grep -nE 'K03-gcmode|K03-heap([^-]|$)' -- docs/adr/ADR-019.md docs/adr/ADR-024.md docs/adr/review-map.md docs/blueprint.md`, evidence: no line; and `python3 -I -m unittest discover -s scripts/tests -p test_review_reading.py`, evidence: all pass.
- A2 (PR 2 and 3): `python3 -m unittest discover -s infra/scripts/phase/tests`, `python3 -m unittest discover -s infra/scripts/tests` and `bash infra/scripts/lifecycle/check-offline.sh`. Evidence: all pass.
- A3 (PR 2): `bash charts/parchwell/tests/check-loadgen-host.sh` and `./scripts/verify-dotnet.sh --project Parchwell.ArchitectureTests`. Evidence: all pass.
- A4 (PR 2): one local rehearsal, `PARCHWELL_SCENARIO=K03-heap-limit python3 infra/scripts/phase/phase.py rehearse`, on Linux with Docker, set up as docs/operations/rehearsal.md says. Evidence: result `pass`.
- A5 (all): `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --base $(git merge-base origin/main HEAD) --head HEAD --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`. Evidence: `not_applicable` with empty `reasons`, or `qualified`. On anything else the implementer stops.
- A6: the required checks of each pull request.

### Plan-check questions

- (a) The number of trials is unknown beforehand. Its cap is 31 trials and 12000 s for each run, and the exhaustion action is the outcome `unsettled`. Runs are capped at 2 and rehearsals at 4, with their actions in 4.10.
- (b) Stricter than the authority: five repeats, where the decision leaves the number open, and `survived` needs a finished window, which approval 8065016157 point 2 set. "About 49 percent" is read as the rule that gave 49 percent at 224 MiB, which gives 46 to 49 percent. Narrower: the decision says "around 224 MiB", and no limit above 224 is tried, for the reason in F1 and because every setting was killed at 228 MiB and above in the first trial. Broader: trial 1, which serves the fourth criterion. The stop rule is quoted. C3 applies it to an unsettled second run too, because the decision says "within the approved runs".
- (c) Pull request 3 needs the commands of pull request 2. The worker, the journal format, the smoke's trial sequence and the first trial's keys are on `main`. The rest is D1 to D4.
- (d) Routes, read at the base commit. (1) `.github/workflows/dotnet-verification.yml` lines 88, 323, 418, 426 and 430 run the .NET, review-map, script, offline and chart host tests. (2) `infra/scripts/lifecycle/check-offline.sh` lines 58, 166 and 169 need the new file, which pull request 3 adds. (3) `scripts/azure-trigger-gate.py` forbids only pull request and merge group events. (4) `test_storage_readiness_workflow.py` line 40 pins the jobs that apply the ephemeral layer; pull request 3 adds one. (5) `require_rehearsal` in `phase.py` needs the name in `REHEARSAL_GATED` and the option in `scenario-rehearsal.yml`; pull request 3 adds both. Without the first the gate prints `not_applicable` and passes, so W2 tests it. (6) `dispatch-state.py` line 19 needs the file, or the sweeper could destroy a running trial's environment. (7) The C5 qualification: `input_maps` in `c5_runtime.py` lines 878 to 930 selects the verifier projects' closure, `scenarios/profiles/` and named files, none of which change. (8) `infra/scripts/tests/test_phase_bridge.py` lines 1 to 9 run the phase tests in CI, which pin the scenario lists: `test_workflow.py` line 141, `test_rehearsal.py` line 1489 and `test_phase.py` line 2731, each changed in the pull request that changes its list. (9) The `parchwell-scenarios` environment admits `main` only, and the control session dispatches on `main`.
- (e) Check 1 reads its names and ranges from schema constants. It selects its rule by `scenario_id`, which is in the judged values; the S1 and S2 tests show that each mixed set is refused. Check 2 takes the case, the limits and the expected heap limit from the module's table and its own sequence, never from the journal. The rehearsal's rule reads constants of `rehearsal.py`.
- (f) `none`.

## 10. Sources

- S1: [Runtime configuration options for garbage collection](https://learn.microsoft.com/en-us/dotnet/core/runtime-config/garbage-collector), read 2026-12-25 with WebFetch. "Heap hard limit percent": "If the process runs inside an environment with a set memory limit (for example, a container), that limit is treated as the total physical memory", "In such environments, the default value is 75%", and "If you're setting the option as an environment variable, specify a hexadecimal value."
- S2: the double copy of a queued message, and its Confluent.Kafka 2.16.0 sources, are in the first trial's plan, [sections 2 and 10](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/d465547c0cc6ac89793ca3b65de42d200d705e54/items/1024/plan-k03-heap-trial.md). They were not read again.
- S3: `message.timeout.ms` 300000 "limits the time a produced message waits for successful delivery": source S6 of `docs/blueprint.md`, as ADR-024 cites it.
- Repository records: runs 51425270495, 51756467980 and 51815821638, their artifacts, and `results/K03/2026-12-25.json`. Figures were computed by script.

## Reading list

```reading-list
base ecd01f43d2854034a8e6cf0ceefdab0f06ebefab
change docs/adr/ADR-024.md
change docs/adr/ADR-019.md
change docs/adr/review-map.md
change docs/blueprint.md
change charts/parchwell/values.schema.json
change charts/parchwell/templates/_producer-subject.tpl
change charts/parchwell/tests/test_producer_subject_chart.py
change charts/parchwell/tests/test_loadgen_host.py
change tests/Parchwell.ArchitectureTests/DeploymentContracts/ChartContractTests.cs
change infra/scripts/phase/phase.py
change infra/scripts/phase/rehearsal.py
change infra/scripts/phase/k03_producer_smoke.py
change infra/scripts/phase/k03_heap_cluster_trial.py
change infra/scripts/phase/tests/test_phase.py
change infra/scripts/phase/tests/test_rehearsal.py
change infra/scripts/phase/tests/test_k03_producer_smoke.py
change infra/scripts/phase/tests/test_k03_heap_cluster_trial.py
change infra/scripts/phase/tests/test_storage_readiness_workflow.py
change infra/scripts/phase/tests/test_workflow.py
change infra/scripts/tests/test_dispatch_state.py
change infra/scripts/tests/test_k03_heap_cluster_trial_workflow.py
change infra/scripts/lifecycle/check-offline.sh
change infra/scripts/lifecycle/dispatch-state.py
change .github/workflows/k03-heap-cluster-trial.yml
change .github/workflows/scenario-rehearsal.yml
change docs/operations/chart-contract.md
change docs/operations/rehearsal.md
change docs/operations/k03-heap-cluster-trial.md
section docs/adr/ADR-024.md lines 1-49
section docs/adr/ADR-019.md lines 20-37
section docs/adr/review-map.md lines 1-45
section docs/adr/review-map.md lines 196-202
section docs/blueprint.md lines 20-24
section docs/blueprint.md line 275
section docs/blueprint.md line 735
section docs/blueprint.md line 750
section charts/parchwell/values.schema.json lines 20-46
section charts/parchwell/values.schema.json lines 150-160
section charts/parchwell/values.schema.json lines 696-710
section charts/parchwell/values.schema.json lines 996-1034
section charts/parchwell/values.schema.json lines 1264-1290
section charts/parchwell/templates/_producer-subject.tpl lines 1-112
section charts/parchwell/templates/jobs.yaml lines 1-16
section charts/parchwell/tests/test_producer_subject_chart.py lines 1-112
section charts/parchwell/tests/test_loadgen_host.py lines 205-245
section tests/Parchwell.ArchitectureTests/DeploymentContracts/ChartContractTests.cs lines 12-50
section infra/scripts/phase/phase.py lines 26-44
section infra/scripts/phase/phase.py lines 733-748
section infra/scripts/phase/phase.py lines 1843-1862
section infra/scripts/phase/phase.py lines 1900-1945
section infra/scripts/phase/phase.py lines 1964-1988
section infra/scripts/phase/rehearsal.py lines 1-75
section infra/scripts/phase/rehearsal.py lines 410-440
section infra/scripts/phase/rehearsal.py lines 512-610
section infra/scripts/phase/rehearsal.py lines 1005-1045
section infra/scripts/phase/rehearsal.py lines 1104-1210
section infra/scripts/phase/k03_producer_smoke.py lines 1-601
section infra/scripts/phase/k03_heap_trial.py lines 36-110
section infra/scripts/phase/k03_heap_trial.py symbol evidence
section infra/scripts/phase/k03_producer_run.py lines 1-40
section infra/scripts/phase/tests/test_phase.py lines 945-983
section infra/scripts/phase/tests/test_phase.py lines 2728-2750
section infra/scripts/phase/tests/test_storage_readiness_workflow.py lines 30-51
section infra/scripts/phase/tests/test_workflow.py line 141
section infra/scripts/phase/tests/test_workflow.py lines 1047-1072
section infra/scripts/phase/tests/test_rehearsal.py lines 1478-1500
section infra/scripts/tests/test_phase_bridge.py lines 1-9
section infra/scripts/tests/test_dispatch_state.py lines 80-96
section infra/scripts/tests/test_dispatch_state.py line 195
section infra/scripts/tests/test_k03_producer_smoke_workflow.py lines 1-110
section infra/scripts/lifecycle/check-offline.sh lines 55-62
section infra/scripts/lifecycle/check-offline.sh lines 164-180
section infra/scripts/lifecycle/dispatch-state.py lines 15-20
section .github/workflows/k03-producer-smoke.yml lines 1-307
section .github/workflows/scenario-rehearsal.yml lines 1-35
section .github/workflows/dotnet-verification.yml lines 80-90
section .github/workflows/dotnet-verification.yml lines 320-325
section .github/workflows/dotnet-verification.yml lines 415-431
section scripts/azure-trigger-gate.py lines 1-40
section scripts/adr-reading.py lines 1-40
section charts/parchwell/tests/check-loadgen-host.sh lines 1-10
section README.md line 81
section scripts/tests/test_review_reading.py lines 1358-1380
section docs/operations/chart-contract.md lines 183-220
section docs/operations/rehearsal.md lines 108-200
section docs/operations/k03-producer-smoke.md lines 1-173
section docs/operations/k03-producer-subject.md lines 24-75
section docs/operations/k03-heap-trial.md lines 1-103
section src/Parchwell.LoadGen/ProducerSubject/ProducerSubjectOptions.cs lines 18-155
section src/Parchwell.LoadGen/ProducerSubject/ProducerSubjectRun.cs lines 90-165
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol input_maps
section tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json lines 1-20
section results/K03/2026-12-25.md lines 1-90
section results/K03/2026-12-25.md line 177
section results/K03/2026-12-25.json lines 1-20
section scenarios/K03-producer/expected.yaml lines 100-112
section scenarios/K03/expected.yaml lines 143-150
section docs/agents/factory-control.md heading Scenario workflow dispatch
section AGENTS.md heading Hard safety rules
section AGENTS.md heading Handoffs
```

## Open questions for Hari

The text above already carries each recommended answer.

1. **The cases and the sequence (4.4).** Recommended: queue limits of 208, 212, 216, 220 and 224 MiB; the default against the smallest percent that leaves 24 MiB above the queue; one pair at each limit, then up to five pairs at the limits that separate. Alternative: 49 percent at every limit. That leaves 42.9 MiB above a 208 MiB queue instead of 27.5, and at 224 MiB the higher of the two percents tried failed in 2 of 3 runs.
2. **The runs and the Azure time (4.10).** Recommended: at most 2 runs of `k03-heap-cluster-trial.yml`, the second only for an unsettled first, and at most 4 rehearsals without Azure. One run takes about 2 hours, and at most about 3 (estimate, 2026-12-25). No cost in money is given, because none was measured. Alternative: 1 run, with an unsettled run treated as the stop.
3. **Risks D1 to D4 (section 8).** Recommended: accept each by name for this trial. The largest is D3: the band may be missed, and then the answer is "not tested".
4. **The ADR and blueprint text (4.11 and appendix A).** Recommended: approve it as written, now. It is true whichever way the trial ends. Alternative: hold pull request 1 until the trial has ended; only the scenario dispatch needs it.

## 11. Deferred work

| Item | On the verdict path? | Why deferral is permitted | Responsible step and stage | Completion evidence | Gate it blocks |
|---|---|---|---|---|---|
| The scenario, its expected outcome, the judge and its endings, and mutation acceptance | Yes | They need this trial's numbers, and exist only under rule C1 | A `plan-pr` session of #1024, after rule C1 holds | An approved plan, with its thumbs-up, and passing runs on `main` | The scenario dispatch and publication |
| Publishing the heap limit as not tested, in the K03 row of `README.md` | Yes, under C2 or C3 only | Its text depends on the outcome | A session that the control session starts after the outcome is posted. Hari merges | The merged pull request | The close of #1024 |

## 12. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a literal of section 4 or appendix A, a requirement or the file scope; when A5 reports anything but the two accepted results; or when a test of section 7 cannot pass on the pinned contracts.

## Appendix A. Replacements of pull request 1

Each old text occurs exactly once in its file at the base commit when the replacements are made in this order (checked by script). The spaces at the start and end of a text belong to it: replacement 8 starts with two spaces, after the three that indent each block here, and replacement 16 starts with one.

1. `docs/adr/ADR-024.md`

   Old:

   ```text
   K03's producer, heap and GC mode dispatches run a producer subject
   ```

   New:

   ```text
   K03's producer and heap-limit dispatches run a producer subject
   ```

2. `docs/adr/ADR-024.md`

   Old:

   ```text
   Three of K03's four dispatches ask about a producer.
   ```

   New:

   ```text
   Two of K03's three dispatches ask about a producer.
   ```

3. `docs/adr/ADR-024.md`

   Old:

   ```text
   K03-heap and K03-gcmode ask, at K03-producer's lower memory limit, whether a lower GC heap hard limit percent, or server GC against workstation GC, changes that outcome (K-18, K-19). They run on the producer subject, in that order after K03-producer ([#911 decision 7680537128](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680537128), point 1).
   ```

   New:

   ```text
   K03-heap-limit asks, for a producer whose queue limit is sized to fit its pod and that creates a new payload for each message, whether the default GC heap hard limit still lets the container be killed for memory, and whether a lower percent prevents that (K-18). It replaces two planned dispatches that did not run, one for the heap hard limit and one for server GC against workstation GC (K-19). The GC mode is not tested ([#911 decision 8064350959](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-8064350959)). K03-heap-limit runs on the producer subject after K03-producer, and only if a trial on the cluster finds a queue limit at which the two heap settings end differently in every repeat ([#1024 decision 8071877889](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1024#issuecomment-8071877889)).
   ```

4. `docs/adr/ADR-024.md`

   Old:

   ```text
   , adopted on #912 by [decision 7688751460](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/912#issuecomment-7688751460). ADR-021 is unchanged.
   ```

   New:

   ```text
   , adopted on #912 by [decision 7688751460](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/912#issuecomment-7688751460). K03-heap-limit follows [#911 decision 8064350959](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-8064350959), adopted on #1024 by [decision 8064419682](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1024#issuecomment-8064419682). ADR-021 is unchanged.
   ```

5. `docs/adr/ADR-024.md`

   Old:

   ```text
   These bullets apply to repeats of K03-producer, K03-heap and K03-gcmode, the producer-subject dispatches, only.
   ```

   New:

   ```text
   These bullets apply to repeats of K03-producer and K03-heap-limit, the producer-subject dispatches, only.
   ```

6. `docs/adr/ADR-024.md`

   Old:

   ```text
   and the configuration's GC environment variables: in K03-heap `DOTNET_GCHeapHardLimitPercent`, in K03-gcmode `DOTNET_gcServer`. In K03-heap and K03-gcmode the memory limit is K03-producer's lower limit.
   ```

   New:

   ```text
   and the configuration's GC environment variable, which only K03-heap-limit's lowered configuration has: `DOTNET_GCHeapHardLimitPercent`. In K03-heap-limit both configurations have the same memory limit and the same `queue.buffering.max.kbytes`, below the baseline's, and every message gets a payload array of its own. Its item plan fixes those values from the trial on the cluster.
   ```

7. `docs/adr/ADR-024.md`

   Old:

   ```text
   and K03-heap and K03-gcmode use the same mode (decision 7680537128, point 5).
   ```

   New:

   ```text
   and K03-heap-limit uses the same mode (decision 7680537128, point 5).
   ```

8. `docs/adr/ADR-024.md`

   Old:

   ```text
     The memory records, the queue sizes and the times of each ending's evidence are recorded with it.
   ```

   New:

   ```text
     These four endings are K03-producer's. In K03-heap-limit a repeat survives only when the journal holds a `Local_QueueFull` rejection and a `producer_end` record and the `producer` container exited 0 ([#1024 approval 8065016157](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1024#issuecomment-8065016157), point 2). A container that terminated with reason `OOMKilled`, or exited with code 70, did not survive, whether or not its queue had filled. A managed out-of-memory error is kept apart from a kill by the kernel. Its item plan names its endings.
     The memory records, the queue sizes and the times of each ending's evidence are recorded with it.
   ```

9. `docs/adr/ADR-024.md`

   Old:

   ```text
   Whether server GC is on must match the configuration in K03-gcmode. The GC's total available memory is recorded only.
   ```

   New:

   ```text
   Whether server GC is on, and the GC's total available memory, are recorded only.
   ```

10. `docs/adr/ADR-024.md`

   Old:

   ```text
   K03-heap's smoke shows how often.
   ```

   New:

   ```text
   The trials of issue #1024 record what happens.
   ```

11. `docs/adr/ADR-019.md`

   Old:

   ```text
   For K03-producer, K03-heap and K03-gcmode it covers
   ```

   New:

   ```text
   For K03-producer and K03-heap-limit it covers
   ```

12. `docs/adr/ADR-019.md`

   Old:

   ```text
   For K03-producer, K03-heap and K03-gcmode, which run no load generator,
   ```

   New:

   ```text
   For K03-producer and K03-heap-limit, which run no load generator,
   ```

13. `docs/adr/ADR-019.md`

   Old:

   ```text
   and for K03-producer, K03-heap and K03-gcmode the producer subject's settings
   ```

   New:

   ```text
   and for K03-producer and K03-heap-limit the producer subject's settings
   ```

14. `docs/blueprint.md`

   Old:

   ```text
   K03's producer, heap and GC mode dispatches run a producer subject
   ```

   New:

   ```text
   K03's producer and heap-limit dispatches run a producer subject
   ```

15. `docs/blueprint.md`

   Old:

   ```text
   K03 runs four dispatches of two configurations each: the consumer's memory limit; the producer's memory limit while its delivery to Event Hubs is stalled; and, on the producer at that dispatch's lower limit, the GC heap hard limit percent, and workstation against server GC. Not tested: memory limits
   ```

   New:

   ```text
   K03 runs three dispatches of two configurations each: the consumer's memory limit; the producer's memory limit while its delivery to Event Hubs is stalled; and, on a producer whose queue limit is sized to fit its pod, the default GC heap hard limit percent against a lower one ([#911 decision 8064350959](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-8064350959), adopted on #1024 by [decision 8064419682](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1024#issuecomment-8064419682)). The third dispatch runs only if a trial on the cluster finds a queue limit at which the two heap settings end differently in every repeat; otherwise the heap hard limit is published as not tested ([#1024 decision 8071877889](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1024#issuecomment-8071877889)). Not tested: workstation against server GC; memory limits
   ```

16. `docs/blueprint.md`

   Old:

   ```text
    server GC with DATAS off;
   ```

   New: nothing; the old text is deleted.
