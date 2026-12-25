# K03 heap-limit trial

The trial asks whether a lowered .NET heap limit keeps a producer from being killed for memory, when its queue is sized to fit its pod.
It runs the [producer subject](k03-producer-subject.md) in Docker containers on GitHub-hosted runners, with no Azure and no network.
It publishes no result, and nothing on this page is a measured result.

It comes before the trial on the cluster, and it helps to choose that trial's numbers.
The design is plan k03-heap-trial (issue 1024, revision 2), as [the approval](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1024#issuecomment-8065016157) amends it.
The code is `infra/scripts/phase/k03_heap_trial.py` and `.github/workflows/k03-heap-trial.yml`.

## Run it

Dispatch the workflow `K03 heap trial` on `main`.
It has no input.
It runs one job for each group of cases, side by side.
Each job uploads an artifact `k03-heap-trial-<group>-<run id>-<attempt>` with the evidence file and every run's journal.
[The approval](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1024#issuecomment-8065016157), point 4, caps the runs and says when a second one is allowed.

Then download the artifacts into one new directory and print the table:

```bash
gh run download <run id> --dir <new directory>
python3 -I infra/scripts/phase/k03_heap_trial.py summarise <new directory>
```

One group can also run on a machine with Docker, after the LoadGen image is built as the workflow builds it:

```bash
python3 infra/scripts/phase/k03_heap_trial.py run --group control --image parchwell/loadgen:k03h --output <new directory>
```

On a machine with cgroup v1 every run is invalid with `cgroup_mismatch`, because the producer cannot read its memory files there.

## Cases

A case is one queue limit with one heap setting.
Each case runs 3 times, and the cases of a group take turns.
The container limit is 512 MiB, with 2 CPUs and at most 240 s for each run.
The load is the K03 producer's: 65536 bytes, 200 messages each second, 120 s.

| Group | Queue limit, MiB | Heap limit percents |
|---|---|---|
| `control` | baseline (1024), then 224 | unset (scenario `K03-producer`), then 40 |
| `q208` | 208 | unset, 46, 48 |
| `q216` | 216 | unset, 47, 50 |
| `q220` | 220 | unset, 48, 50 |
| `q224` | 224 | unset, 49, 51 |
| `q228` | 228 | unset, 50, 52 |
| `q232` | 232 | unset, 50, 53 |
| `q240` | 240 | unset, 52, 54 |

A case name such as `q224-h49` means a 224 MiB queue with `DOTNET_GCHeapHardLimitPercent` at 49 percent.
The variable is written in hexadecimal, so 49 percent is `0x31`.
Unset means the runtime's default in a container, 75 percent.
The 40 percent case should always end in a managed out-of-memory error, so it shows whether that error leaves a usable record.
The `control` case repeats a setting the cluster has already run.

## Endings

| `end_state` | Condition |
|---|---|
| `killed` | Docker reports `OOMKilled` and the exit code is 137 |
| `managed_oom` | the exit code is 70 |
| `completed` | the exit code is 0 and the journal ends with `producer_end` |
| `other` | anything else |

A run survived when it is `completed` and the producer's queue filled (`Local_QueueFull`).

## Valid runs

An invalid run stays in the evidence file, counts in no total and is not repeated.
It has one or more of these reasons.

| Reason | Meaning |
|---|---|
| `timed_out` | the container did not end within 240 s |
| `end_state_other` | the ending is `other` |
| `journal_unreadable` | the journal is missing, damaged, has a gap, or has a torn last line after an ending other than `killed` |
| `cgroup_mismatch` | the producer did not see cgroup v2 with a 512 MiB limit |
| `queue_limit_mismatch` | the client's queue limit is not the case's |
| `heap_limit_mismatch` | the runtime's heap variable or heap limit is not the case's, within 1 MiB |
| `delivered` | a message was delivered, so delivery was not stalled |

A run with no registration record also has `cgroup_mismatch`, `queue_limit_mismatch` and `heap_limit_mismatch`, because nothing shows the expected values.
Those are reasons other than `end_state_other` and `journal_unreadable`, which matters for whether a second run is allowed.

## Evidence

Each group writes `k03-heap-trial-<group>.json`, with the commit, the image, the constants above, facts about the machine and one entry for each run.
The garbage collector's budgets depend on the machine, so read results with the machine facts.
Times that end in `_ms` count from the journal's `window_start`.

`summarise` prints one row for each case, then one line for each invalid run, then whether the `control` case agrees with the cluster.
It agrees when all 3 control runs are valid and `killed`, with 6812 to 8324 accepted messages.
That is within 10 percent, a policy value, of the 7568 that the same setting accepted on the cluster ([run 51425270495](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/51425270495), trial 2).
It exits 1 when a group is missing, repeated or unreadable, or when the groups name different commits.

## What the trial cannot show

It cannot show the kubelet, containerd or the node's kernel.
It has no publisher container beside the producer, and no NetworkPolicy stall of an open connection.
No connection is authenticated, so their memory is missing.
The runner's processor differs from the node's, and the garbage collector's budgets depend on it.
