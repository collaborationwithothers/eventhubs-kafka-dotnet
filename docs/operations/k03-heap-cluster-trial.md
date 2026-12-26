# K03 heap-limit cluster trial

This trial looks for a queue limit at which the default .NET heap limit still gets a producer killed for memory in a 512 MiB pod, and a lowered heap limit does not.
It runs on the cluster, and it is never published as a result.
Its design, and the rules that read it, are plan k03-heap-cluster-trial on [#1024](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1024), revision 2 with the approval's replacement texts.

## Commands

The module is `infra/scripts/phase/k03_heap_cluster_trial.py`, and `phase.py` runs it.

| Command | What it does |
|---|---|
| `prepare-k03-heap-cluster-trial` | Prepares the run `k03h-<run id>-<attempt>` for scenario `K03-heap-limit` |
| `run-k03-heap-cluster-trial` | Runs the sequence below. Exits 0 when the outcome is `separated` or `none_separated`, otherwise 1 |
| `collect-k03-heap-cluster-trial` | Writes the two evidence files |
| `cleanup-k03-heap-cluster-trial` | Deletes the run's network policies, as the [producer smoke](k03-producer-smoke.md) does |

`delete-workload` also deletes the run's network policies.
[The workflow](#workflow) calls these commands.

## Workflow

`.github/workflows/k03-heap-cluster-trial.yml` is the [producer smoke](k03-producer-smoke.md#workflow) workflow with the names, commands and scenario of this trial.
It runs only on `workflow_dispatch` from `main`, with the input `confirm_heap_cluster_trial` set to true.
It passes its rehearsal gate only when a run titled `Rehearsal K03-heap-limit` passed for the same commit.
Its job applies and destroys the ephemeral environment, and the `stop` job stops the cluster.
The evidence is the artifact `k03-heap-cluster-trial-<run id>-<attempt>`, kept for 90 days.
The sweeper waits while a run is active.

## One trial

A trial is one Job of the [producer subject](chart-contract.md#producer-subject-job), run as an `after_warmup` trial of the [producer smoke](k03-producer-smoke.md), with its caps unchanged.
The pod limit is 512 MiB, the load is the worker's fixed one, and `repeat` is the trial's number.
The policy and the Job are deleted and confirmed gone on every path.
One that may remain sets the safety stop, and no later trial starts.

## Sequence

Each lowered percent is the smallest whole percent whose limit is at least 24 MiB above the queue limit.

| Queue limit, MiB | Default case | Lowered case |
|---|---|---|
| 208 | `q208-default` | `q208-h46` |
| 212 | `q212-default` | `q212-h47` |
| 216 | `q216-default` | `q216-h47` |
| 220 | `q220-default` | `q220-h48` |
| 224 | `q224-default` | `q224-h49` |

A pair separates when the default trial is `killed` and the lowered trial survived, both valid.

`run` first asks whether it may create, get and delete network policies.
Unless all three answers are `yes`, no trial starts and the outcome is `unsettled`.
It then waits 600 s, because each run creates its own Data Sender grant ([K03 producer run](k03-producer-run.md)).

1. Trial 1 is `q224-h40`. Its heap limit is below its queue limit, so it shows what a managed out-of-memory error leaves behind. It decides nothing else.
2. Round 1: each queue limit in ascending order, the default case and then the lowered case. Both run whatever the first one gives.
3. The limits whose first pair separated are the candidates. The lowest runs four more pairs. A trial that is invalid or does not end as a separating pair needs drops the limit at once, and the next candidate follows.
4. Five separating pairs at one limit end the sequence.
5. It also ends when no candidate is left, after 31 trials, when the time used since the grant wait plus 2370 s would pass 12000 s, or at the safety stop.

Each queue limit has a `status`: `separated` with five separating pairs; else `failed` with a valid trial that did not end as a pair needs; else `unsettled`.
The `outcome` is `separated` when one limit is, `none_separated` when all five are `failed`, and otherwise `unsettled`.

## End states

| `end_state` | The `producer` container |
|---|---|
| `killed` | terminated with reason `OOMKilled` |
| `managed_oom` | exit code 70, and not reason `OOMKilled` |
| `completed` | exit code 0, and the journal's last record is `producer_end` |
| `other` | none of these |

A trial survived when it is `completed` and its journal holds a `Local_QueueFull` rejection for a message of the window.

## Validity

An observed trial is invalid with every reason that applies, in this order.
A trial that the smoke's steps could not observe has the one reason `not_observed`, and the smoke's reason in `reason`.
An invalid trial is recorded and is not replaced within the run.

| Reason | It applies when |
|---|---|
| `end_state_other` | the end state is `other` |
| `journal_invalid` | the publication fails the rules of [A valid journal](k03-producer-smoke.md#a-valid-journal) |
| `publisher_failed` | the `publisher` container did not exit 0, or its `oom_kill_after` differs from `oom_kill_before` |
| `policy_invalid` | the policy was not confirmed, was applied late, or its deletion was not confirmed |
| `warmup_missing` | the warm-up message has no `NoError` terminal |
| `delivered` | a message of the window has a `NoError` terminal |
| `cgroup_mismatch` | `cgroup_v2` is not true, or `memory_max` is not 536870912 |
| `queue_limit_mismatch` | `effective_settings` does not show the case's `queue.buffering.max.kbytes` |
| `heap_limit_mismatch` | `gc_environment` is not exactly the case's variable, or the runtime's heap limit is more than 1048576 bytes from the case's percent of 512 MiB (75 for the default) |

## Evidence

`collect` writes to `k03-heap-cluster-trial/` under the artifact directory.
Neither file holds an address or a host name of the Event Hubs namespace.

- `k03-heap-cluster-trial.json`: the bounds, the permissions, the outcome, one entry for each queue limit, and one entry for each trial that started.
- `k03-heap-cluster-trial.md`: one row for each trial, then the invalid trials, the queue limits and the outcome.

After a cut-off or missing `run`, both files are still written from the trials that were saved.
With none saved, the outcome is `unsettled`.

## Rehearsal

[The K03 heap-limit rehearsal](rehearsal.md#the-k03-heap-limit-rehearsal) says what runs locally.

It cannot show a real memory limit, the kernel's kill or the publisher's survival of it.
It cannot show whether a lowered heap limit changes anything, a managed out-of-memory error or its exit code in a pod, or the heap limit that the runtime computes in the pod.
It cannot show whether Cilium enforces the policy, Microsoft Entra ID, DNS or Blob access, the wait for the role grant, or more than one round.
