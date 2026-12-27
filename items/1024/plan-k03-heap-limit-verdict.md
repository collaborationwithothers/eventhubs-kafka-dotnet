Revision: 1

# k03-heap-limit-verdict: K03-heap-limit evidence pack and proposed verdict for scenario.yml run 52096352609

This plan covers one pull request, `k03-heap-limit-verdict`, labelled `verdict`. It publishes the evidence pack of the K03 heap-limit run and proposes the verdict `confirmed`, which the approved rules of `scenarios/K03-heap-limit/expected.yaml` give for that run. The verdict, the published wording and the merge are Hari's (AGENTS.md "Verdict integrity").

Base commit: `main` at `8224e52dab052c94884113a8ebe91a4fc8074ae3`. Every repository citation is read at that commit unless another is named. "Run plan" means `items/1024/plan-k03-heap-limit-run.md` revision 2 at `1b452da2ed7e90b43838e6bd5021173197266f34` on this branch, approved in [8090357179](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1024#issuecomment-8090357179). "Precedent" means the K03 producer pack: `results/K03/2026-12-25.*` and `docs/operations/evidence/issue-982-k03-producer-verdict/`. It is a format example and binds nothing beyond what this plan pins.

## 1. Goal and authority

Goal. After the merge, `results/K03/2026-12-27.json` and `.md` hold the heap-limit evidence pack, the K03 row of README.md carries all three published parts, and a committed script recomputes every measured value from pinned run artifacts and reproduces the files byte for byte.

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
| 1 | R1 pins `scenario.yaml`; R2 checks both queue limits, both percents and the registered GC variables |
| 2 | `payload_mode: new_per_message` in the pinned `scenario.yaml`; `src/Parchwell.LoadGen/ProducerSubject/ProducerSubjectRun.cs` lines 125, 160 and 161 at the run head |
| 3 | Trial run 51916273839 and approval 8090357179 point 1, with Hari's thumbs-up, both before the run. The report names the trial as the basis (3.3.2 item 2) |
| 4 | [Result 8089886589](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1024#issuecomment-8089886589): the collection counts of all 19 trials, and trial 1's `managed_out_of_memory` record with exit code 70 |
| 5 | 3.3.2 items 4 and 5 |
| 6 | 3.1 and 3.3.4 |
| 7 | docs/adr/ADR-024.md lines 5, 15, 18 and 27 and docs/blueprint.md line 752 describe the test that ran. Neither file differs between the run head and the base commit |
| 8 | 1.2 |

### 1.1 The run

Run [52096352609](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/52096352609) of `.github/workflows/scenario.yml`, scenario `K03-heap-limit`, on `main` at `7d50e6c4fdac3a20b006238e2b3a1388dc60324f`, attempt 1, event `workflow_dispatch`, conclusion `success`, created 2026-12-27T10:40:43Z, updated 2026-12-27T12:54:43Z (`GET actions/runs/52096352609`, read 2026-12-27). Its six artifacts were downloaded through `GET actions/artifacts/<id>/zip` on 2026-12-27. Each ZIP's SHA-256 equals the `digest` GitHub lists. All expire at 2027-03-27T10:40:44Z.

| Artifact ID | Name | SHA-256 of the ZIP |
|---|---|---|
| 17972723790 | `k03-heap-limit-C0-candidate-52096352609-1` | `1171a39d2edf558774ffc441cdc0aaf4b9048e04cbe3894427bb0faef58668ad` |
| 17976437497 | `k03-heap-limit-C1-candidate-52096352609-1` | `13734b2f3fd93e5d923433cb4767c38752e6228114b1e090da29215a15d7fa8a` |
| 17973019171 | `k03-heap-limit-C0-archive-52096352609-1` | `001ab527e75d1f4cf7afea9b66932a14600b667dd1d03c5d9b7812b3bb87741a` |
| 17977295708 | `k03-heap-limit-C1-archive-52096352609-1` | `67b66349125562d7d2708e6012c7276261cd6ffe3a210d9aac405193fc6c3dea` |
| 17973755858 | `k03-heap-limit-C0-pods-52096352609-1` | `cfba4e2445c1c78545c4464e7271469193139c748061ce58c345d89236df81bd` |
| 17976367687 | `k03-heap-limit-C1-pods-52096352609-1` | `8e5769387f570bcb65279b9060f615375de5e3fbf8b0cec7460e982b9e2868bf` |

Its two job logs, saved unchanged from `GET actions/jobs/<id>/logs` on 2026-12-27:

| Job | Phase | Window | File and SHA-256 |
|---|---|---|---|
| 161086776335 `probe` | C0 | 2026-12-27T11:00:48Z to 11:46:30Z | `probe.log` `17ace9ea2e29c2a6c4ea95e952a90963400ce71fc7fb1ee1d1d05d91abec52a4` |
| 161110398734 `full-C3` | C1 | 2026-12-27T12:06:35Z to 12:54:42Z | `full-C3.log` `879f7597cbfb3acb4a60f4da0130069f13fa17ecc63413a2e8ad0f1cc970bd83` |

What they hold, computed by this session's script on 2026-12-27:

- Both candidates: `status` `complete_valid`, `gate` null, `synthetic` true, `scenario_id` `K03-heap-limit`, `run_id` `k03-heap-limit-52096352609-1`, `source_commit` the run head, `memory_limit_mib` 512, `stall_mode` `after_warmup`, `late_delivery_ms` 0, `managed_version` `2.16.0.0`, `native_version` `2.16.0`, and equal `image_digests`. `heap_limit` has `queue_limit_kbytes` 217088 in both, and `percent` null (C0) and 47 (C1). Each has five `complete_valid` repeats with no reasons.
- Every repeat: `accepted` 3392, `accepted_before_queue_full` 3392 and `outstanding_max` 3392, which is 212.0 MiB of payload; `delivered_in_window` 0; `failed_terminals` empty; `prepared` equal to `accepted` plus the `Local_QueueFull` rejections, with no other rejection code; `memory_max` 536870912; `server_gc` false; `policy_late` false.
- Registered GC variables: none in C0, and exactly `DOTNET_GCHeapHardLimitPercent` `0x2F` in C1. `gc_total_available_memory_bytes` is 402653184 (384.0 MiB, 75 percent of the limit) in C0 and 252329328 (240.6 MiB) in C1.
- Archives: `archive_complete` true, `gaps` empty, 46 of 46 objects verified. Manifest SHA-256 `6188fba626cd6cc7f90eab4ad7a32fd60cef2be8c3a9999eab560b3dc60e016f` (C0) and `1357485789b930bc30adb06c3b217a36fd211da69ca375ecc453d71c5130e3e0` (C1).
- Pods: all ten producer-subject pods ran on node `aks-loadgen-12846443-vmss000028`, with limits `producer` `cpu` `2` and `memory` `512Mi`, and `publisher` `cpu` `1` and `memory` `1Gi`. Every `restartCount` is 0. The C0 pods have phase `Failed`, with the producer container `OOMKilled`, exit code 137. The C1 pods have phase `Succeeded`, with the producer container `Completed`, exit code 0. All ten publishers ended `Completed`, exit code 0. All publisher logs and the C0 producer logs are empty files. The C1 producer logs hold 48, 48, 33, 42 and 48 lines, each only a client log facility, a level and the run's identity.
- `phase-status.json`: in all ten repeats `policy_confirmed` and `policy_deleted` are true; `safety_stop` is false in both phases.
- Each repeat's `manifest.json` is in the private archive only. Rebuilding it from `ProducerSubjectPublisher.cs` and the archive manifest gives, in all ten repeats, exactly one match for the archived length and SHA-256: `producer_process` `ended`, `journal_status` `published`, `oom_kill_before` 0 and `oom_kill_after` 0 (R5).

Per repeat. A MiB value follows 3.3.3. "After full" is `last_prepared_ms` less `first_queue_full_ms`. The memory columns are the largest sampled values. "Collections" are generations 0, 1 and 2.

| | Ending | Prepared | Accepted | `Local_QueueFull` | First queue full (ms) | Last prepared (ms) | After full (ms) | Max `memory_current` (MiB) | Max `memory_peak` (MiB) | Max `memory_stat_anon` (MiB) | Max `gc_total_memory_bytes` (MiB) | Max `gc_heap_size_bytes` (MiB) | Max `gc_committed_bytes` (MiB) | Collections | Client errors | Broker maximum |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C0 1 | `oom_killed` | 4738 | 3392 | 1346 | 16961 | 23684 | 6723 | 510.5 | 510.5 | 491.0 | 244.7 | 217.2 | 240.1 | 15/12/3 | none | 1 |
| C0 2 | `oom_killed` | 4840 | 3392 | 1448 | 16962 | 24195 | 7233 | 510.2 | 510.2 | 490.8 | 248.5 | 216.9 | 244.0 | 15/12/3 | none | 1 |
| C0 3 | `oom_killed` | 4718 | 3392 | 1326 | 16960 | 23585 | 6625 | 511.9 | 512.0 | 492.8 | 246.2 | 217.1 | 240.1 | 15/12/3 | none | 2 |
| C0 4 | `oom_killed` | 4738 | 3392 | 1346 | 16961 | 23684 | 6723 | 511.8 | 512.0 | 494.3 | 248.0 | 217.1 | 240.1 | 15/12/3 | none | 1 |
| C0 5 | `oom_killed` | 4735 | 3392 | 1343 | 16961 | 23669 | 6708 | 511.8 | 512.0 | 495.0 | 248.5 | 217.0 | 240.1 | 15/12/3 | none | 1 |
| C1 1 | `survived` | 24000 | 3392 | 20608 | 16961 | 119994 | 103033 | 497.5 | 497.5 | 475.6 | 229.8 | 215.4 | 237.4 | 99/96/6 | `Local_AllBrokersDown` 1 | 1 |
| C1 2 | `survived` | 24000 | 3392 | 20608 | 16961 | 119994 | 103033 | 499.9 | 500.3 | 477.3 | 230.0 | 215.4 | 237.4 | 99/96/6 | `Local_AllBrokersDown` 1 | 1 |
| C1 3 | `survived` | 24000 | 3392 | 20608 | 16961 | 119994 | 103033 | 496.4 | 496.4 | 473.7 | 229.8 | 215.5 | 237.1 | 102/101/4 | `Local_AllBrokersDown` 1 | 1 |
| C1 4 | `survived` | 24000 | 3392 | 20608 | 16961 | 119994 | 103033 | 499.7 | 500.2 | 477.3 | 229.8 | 215.5 | 237.4 | 99/96/6 | `Local_AllBrokersDown` 1 | 1 |
| C1 5 | `survived` | 24000 | 3392 | 20608 | 16961 | 119995 | 103034 | 499.9 | 499.9 | 477.3 | 230.0 | 215.5 | 237.4 | 99/96/6 | `Local_AllBrokersDown` 1 | 1 |

### 1.2 Rehearsals and cleanup

| Azure dispatch | Passing rehearsal of the same commit |
|---|---|
| Trial [51916273839](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/51916273839), `53df41cecc87a146e7a94855d77767d53b471d17`, created 2026-12-26T07:35:06Z | [51915192453](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/51915192453), ended 2026-12-26T07:34:02Z |
| Scenario run 52096352609, `7d50e6c4fdac3a20b006238e2b3a1388dc60324f`, created 2026-12-27T10:40:43Z | [52089662303](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/52089662303), ended 2026-12-27T09:51:21Z |

Heads, times and conclusions were read through `GET actions/runs` on 2026-12-27. What the rehearsal cannot show (run plan section 4.5): a real memory limit, or the kernel's kill; whether a lowered heap limit changes anything; a managed out-of-memory error or its exit code in a pod; the heap limit that the runtime computes in the pod; whether Cilium enforces the policy; Entra ID, DNS or Blob access; the role grants; or five repeats in a row.

Cleanup. The last policy delete of each job printed `No resources found` (`probe.log` line 3052, `full-C3.log` line 2935). The step that holds it, `Delete this run's worker Jobs`, is step 30 of both jobs and succeeded in both. Both logs then hold `Destroy complete! Resources: 42 destroyed.` (lines 4358 and 4240), and `full-C3.log` line 4305 holds `aks_stopped`.

### 1.3 Mutation gates

Both runs tested `78819d6ba450e1d67b5fc7804b46aa412be8091f`, the merge commit of the pull request that added the heap-limit judge (1047).

| | Acceptance | Full suite |
|---|---|---|
| Run | [52074046038](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/52074046038), `fast` | [52079986856](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/52079986856), `full` |
| Summary artifact | 17964022215 `c5-summary-52074046038-1` | 17970651763 `c5-summary-52079986856-1` |
| ZIP SHA-256, equal to GitHub's digest | `d460540ff75d9f8d12fa6f711322d78ba43e59596686cad4809b4b6a99ad7d66` | `f6a221358905f42e8b4ba7a3f2e75284b65e83bf8a95486b2bbe90a9fc890537` |
| `measurement_complete`, `break_passed`, `incomplete_reasons` | true, true, empty | true, true, empty |
| `numerator` / `denominator` | 13379 / 16865 | 13379 / 16865 |

- `prove` reported `equivalent`, with 0 lost ([control action 8118299579](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1023#issuecomment-8118299579)).
- `input_maps` in `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py` returns equal maps at `78819d6b`, at the run head and at the base commit (run by this session on 2026-12-27). So both runs measured the verifier that judged this run. The full run is on the commit of the acceptance run, as docs/operations/verifier-mutation.md "Full-suite check before publication" step 1 asks, so no exception is needed. It serves as run 5 of the run plan's section 9, which allows a passing full run of the K04 work.
- Two Timeout identities are outside the proof. `src/Parchwell.Verifier/Judge/PhaseJudge.cs` line 46, `number--`, is the one in docs/operations/verifier-mutation.md "Fast suite record". `src/Parchwell.Verifier/VerifyRun/ProducerSubject/ProducerSubjectJudgement.cs` line 288, columns 94 to 104, `length - 1`, is new, and is in the code that judged this run. Its status is `Timeout` in both runs: mutant 28339 in artifacts 17960964742 (fast, ZIP SHA-256 `c8c55a043d0ff61cdfaf18291da58282fa5c393d1c7c073792ac650e6dc2a4b0`) and 17965188593 (full, `5f3104d529e62bbbebc901fe3f1bdb37b6cd9a0321b213183c512d95b09938ce`). So the fast suite detects it as the full suite does.

### 1.4 Authority, in creation order

Read on 2026-12-27 through GitHub REST (62 comments, all by `haripraghash-bot`, the newest updated 2026-12-27T12:59:33Z) and `python3 scripts/decision-log.py --issue 1024 --issue 911`, exit 0.

- The issue body of #1024. Its item approval is the `ready-for-agent` label on #911 (decision 8064419682 point 4).
- [Decision 8064419682](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1024#issuecomment-8064419682) adopts eight #911 decisions. This plan rests on [7680682399](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680682399) (one verdict pull request per dispatch; verdicts and protected merges stay with Hari), [7680406943](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680406943) (the untested parts are published as not tested) and [8064350959](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-8064350959) (the question, the design and the readings).
- [Approval 8065016157](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1024#issuecomment-8065016157) points 1 and 2: the delivery-report setting stays at its baseline, and "survives" means that the producer reaches `Local_QueueFull` and also finishes its window.
- [Approval 8090357179](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1024#issuecomment-8090357179), with Hari's thumbs-up: the numbers, the expected outcome, risks R1 to R4 for this run, and the runs. All the runs it names are used or served, except that run 5 was served by the K04 work's full run.
- The other decisions and approvals on #1024 concern the trials and earlier pull requests.
- docs/adr/ADR-024.md; docs/adr/ADR-019.md; docs/agents/factory-scenarios.md "Evidence pack"; docs/blueprint.md line 752, the K03 note.

Evidence, not authority: [control action 8120817660](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1024#issuecomment-8120817660), the control session's reading of the run. Every value of its tables equals 1.1.

Approval route. Reserved to Hari (docs/agents/factory-control.md "Plan approval", reserved items 2 and 3): the pull request is labelled `verdict` and changes `results/` and README.md. The plan names no run of a workflow that uses `parchwell-scenarios`, so its approval needs no thumbs-up.

## 2. Scope

### 2.1 Files allowed to change

One pull request, labelled `verdict`, from branch `claude/1024-k03h-verdict`:
1. `results/K03/2026-12-27.json` (new): 3.2.
2. `results/K03/2026-12-27.md` (new): 3.3.
3. `README.md`: the K03 row (line 81) and nothing else: 3.1.
4. `docs/operations/evidence/issue-1024-k03-heap-limit-verdict/make_results.py` (new): 3.4.
5. `docs/operations/evidence/issue-1024-k03-heap-limit-verdict/receipt.md` (new): 3.5.

The files go under `results/K03/` because `K03-heap-limit` is a harness name for part of inventory item K03, not a new item (run plan section 4.1). The date is the UTC date of the run's creation, as in the precedent.

### 2.2 Paths that must not change

Everything else. In particular: every existing file under `results/`; `scenarios/`; `docs/blueprint.md`; `docs/adr/`; `docs/research/`; and everything under `src/`, `tests/`, `infra/`, `charts/`, `.github/` and `scripts/`.

## 3. External contracts

### 3.1 README.md, the K03 row (Q1)

The new row is the row of the base commit with three replacements. Every other byte of the row, and every other line of the file, stays.

1. The text `The GC heap hard limit is not tested yet; the GC mode is not tested. Five repeats each; synthetic workload.` becomes:

```
Heap limit: with delivery stalled the same way, a producer that creates a new payload for each message, at a 512 MiB memory limit and with its queue capped at 212 MiB, was killed for memory (`OOMKilled`, exit code 137) in all five repeats with the default .NET GC heap hard limit (75 percent of the memory limit), after `Produce` had reported `Local_QueueFull`; with the heap hard limit at 47 percent it survived its 120 s window in all five, with a largest sampled memory of 496.4 to 500.3 MiB. This holds for these numbers only and is not a rule for sizing a heap limit. The producer kept offering messages after its queue was full; one that slows down or stops then was not tested. Workstation against server GC was not tested. Five repeats each; synthetic workload.
```

2. The verdict cell `consumer: confirmed; producer: confirmed` becomes `consumer: confirmed; producer: confirmed; heap limit: confirmed`.
3. The text `[producer report](results/K03/2026-12-25.md)` becomes `[producer report](results/K03/2026-12-25.md), [heap limit report](results/K03/2026-12-27.md)`.

### 3.2 `results/K03/2026-12-27.json`

UTF-8, `json.dumps(..., indent=2, ensure_ascii=True)` plus one final newline. Two top-level keys, `publication` then `candidates`. `candidates` holds `C0` and `C1`, each the candidate JSON unchanged as a JSON value. `publication` has these keys in this order:

1. `item` `"K03"`; `dispatch` `"heap-limit"`; `scenario_id` `"K03-heap-limit"`; `workload` `"synthetic"`.
2. `run`: `workflow_run_id`, `attempt`, `event`, `ref`, `head_sha`, `created_at`, `conclusion`, `run_id`, with the values of 1.1.
3. `expected_outcome`, `scenario_definition`, `profile`: each `path` and `sha256`, from R1.
4. `proposed_verdict`, from R4, and `rule`: `"scenarios/K03-heap-limit/expected.yaml verdict.confirmed_when: H1 and H2 hold."`
5. `hypotheses`: `H1_default_is_killed` and `H2_lowered_limit_survives`, each an object with `outcome` (`holds`, `contradicted`, `not_decided` or `inconclusive`, from R3) and `endings`, which holds `C0` and `C1`, each with the counts `oom_killed`, `managed_oom`, `survived` and `queue_not_full`, zeros included.
6. `configurations`: `C0` and `C1`, each with `memory_limit_mib`, `queue_limit_kbytes`, `heap_limit_percent` (null in C0), and `heap_limit_source` `"runtime default"` or `"DOTNET_GCHeapHardLimitPercent=0x2F"`.
7. `repeats`: `C0` and `C1`, each a list of five objects with `repeat`, `ending`, `prepared`, `accepted`, `accepted_payload_bytes`, `accepted_payload_mib`, `queue_full_rejections`, `first_queue_full_ms`, `last_prepared_ms`, `after_full_ms` and `delivered_in_window`.
8. `memory_mib`: per configuration and repeat, `last` and `maximum`, each with `memory_current`, `memory_peak`, `memory_stat_anon`, `memory_stat_file` and `msg_size` as MiB strings (3.3.3), and `last` also with `statistics_age_ms` as an integer.
9. `gc_heap`: per configuration and repeat, `server_gc`, `gc_total_available_memory_bytes`, `gc_environment`, and `last` and `maximum`, each with the three collection counts as integers and `gc_total_memory_bytes`, `gc_heap_size_bytes` and `gc_committed_bytes` as MiB strings.
10. `producer_container`: per configuration and repeat, from the pod JSON: `pod_phase`, `reason`, `exit_code`, `started_at`, `finished_at`, `lifetime_seconds`, `memory_limit`, `cpu_limit`. `publisher_container`: the same keys without `pod_phase`.
11. `publication_manifest`: per configuration and repeat, `producer_process`, `journal_status`, `journal_bytes`, `oom_kill_before`, `oom_kill_after` and `sha256`, from R5; and `method` `"rebuilt from ProducerSubjectPublisher.cs and matched to the archived length and SHA-256"`.
12. `recorded_only`: `client_errors` and `broker_count`, each copied per repeat.
13. `verifier_counts`: `"not applicable"` (Q2).
14. `validity`: per configuration, `candidate_status`, `gate`, and per repeat `status`, `reasons`, `policy_confirmed`, `policy_deleted`, `policy_late`, and the paths inside the pods artifact of its pod JSON and its two container logs.
15. `archives`: per configuration, `archive_complete`, `gaps`, the object count and the manifest's SHA-256.
16. `environment`: `namespace_sku` `"Premium"`, `processing_units` 1, `region` `"uksouth"`; `node_size` `"Standard_D4ds_v5"` with `node_size_source` `"inferred from infra/cluster/aks.tf line 51 (the loadgen pool) at the run head; not captured by the run"`; `nodes` from the pod JSON.
17. `versions`: `confluent_kafka_assembly` `"2.16.0.0"` and `librdkafka` `"2.16.0"`, from the candidates.
18. `timings`: the two job windows of 1.1.
19. `rehearsals`: the two pairs of 1.2, each with both run IDs and the commit.
20. `mutation_acceptance`: `fast` and `full_suite`, each with `run`, `commit`, `suite`, `measurement_complete`, `break_passed`, `numerator`, `denominator` and `summary_zip_sha256`; `full_suite` also with `prove` `"equivalent"` and `source`, the URL of control action 8118299579; `timeout_identities`, the two of 1.3, each with `file`, `line` and `replacement`; and `relevance_check`, the output of A3.
21. `gc_mode`: `"not tested"`.
22. `inputs`: one entry per pinned input of R1, with `name`, `source` and `sha256`.

### 3.3 `results/K03/2026-12-27.md`

#### 3.3.1 Opening

The first line is exactly:

```
# K03 heap limit: with a 212 MiB queue in a 512 MiB container, the default .NET heap limit still let the producer be killed for memory in every repeat; a 47 percent limit prevented it
```

Then an empty line and exactly this paragraph:

```
In run 52096352609 on Event Hubs Premium, with delivery stalled by a network policy, a producer with a 512 MiB memory limit and a queue capped at 212 MiB was killed for memory (`OOMKilled`, exit code 137) in all five repeats with the default .NET GC heap hard limit, 75 percent of the memory limit, and survived its 120 s window in all five with the limit at 47 percent, so the proposed verdict is `confirmed`. The finding holds for these numbers only and is not a rule for sizing a heap limit: the surviving producer's largest sampled memory was 496.4 to 500.3 MiB of 512, and in the trial that chose the numbers, a queue limit 4 MiB higher ended the lowered setting in a managed out-of-memory error. An OOM kill does not show which allocation caused it, surviving does not mean that the queued messages were delivered, workstation against server GC was not tested, and the workload is synthetic.
```

Then an empty line and ``Proposed verdict: `confirmed`.`` on its own line.

#### 3.3.2 Sections, in this order

1. `## In plain words`: what was run and what it shows, for a reader new to Kafka and to .NET memory. It defines the producer queue, garbage collection and the heap hard limit in one sentence each. It says that capping the queue was not enough for this load, and that the lower heap limit prevented the kill (`expected.yaml` `readings.killed_and_survived`).
2. `## What was tested`: the heap limits, the fixed limits, the four endings, the load, the stall and the bounds policy of `expected.yaml` `assessment_rules`, facts unchanged. It says that the hypotheses were written after cluster trial run 51916273839 had shown these endings with these numbers; that a trial gives no verdict; that the publisher container had the same limits in both configurations; and that the two configurations ran in separate jobs, one after the other, each with its own ephemeral environment.
3. `## What Kubernetes, the Linux kernel, .NET, librdkafka and Confluent.Kafka say`: P1 to P8 of section 9, each with its source and version.
4. `## Results by repeat`: one table per configuration with the columns of the 1.1 table except collections, client errors and broker maximum, plus the container reason and exit code, the container lifetime, and the last sampled `msg_size` in MiB with its `statistics_age_ms`. Below them:
   - Sampled maxima are lower bounds, because the producer samples once per second, so the memory at the kill was not recorded. In C0 repeats 3 to 5 the sampled `memory_peak` equals the 512 MiB limit; in repeats 1 and 2 it is below it.
   - The kill came after the queue was full: the last message was prepared 6.6 to 7.2 s after the first `Local_QueueFull`. The time of the kill itself was not recorded.
   - In C1 the producer kept offering messages for 103.0 s after the first `Local_QueueFull`, until the window ended. "Survived" covers that time only. A longer stall was not tested.
   - No message of the load was delivered in either configuration. The surviving producer ended without a flush, so its 3392 queued messages were dropped (`ProducerSubjectRun.cs` lines 149 to 152 at the run head). 20608 of its 24000 messages were refused with `Local_QueueFull`.
   - `msg_size` comes from a statistics report that was 9500 to 9573 ms old at the last sample in C0, so it is below 212.0 MiB there.
   - No repeat ended in a managed out-of-memory error. It is a different ending from a kill by the kernel and is counted apart.
5. `## Hypotheses`: H1 and H2, each on its own line with the count of each ending in C0 and C1, then its question, its rule quoted from `expected.yaml`, and its outcome.
6. `## Garbage collection (recorded only)`: a table of the heap limit the runtime reports, the three collection counts, `gc_total_memory_bytes`, and the heap size and committed bytes of the last collection. It says that the counts do not compare equal times, because the C0 producers were killed after about 24 s of load and the C1 producers ran for 120 s. Labelled inference: garbage from refused messages, beside a full queue, brought C0 to its limit, because each refused message had its own payload; the run does not show it. Each queued message is held twice, once by librdkafka and once by the .NET client, because `dotnet.producer.delivery.report.fields` is at its baseline `all`; that the .NET copy stays in use until the delivery report is inference from P8.
7. `## Client errors and broker connections (recorded only)`: each C1 repeat recorded one `Local_AllBrokersDown`, and no C0 repeat recorded a client error before its journal ends. The broker maximum per repeat, with its definition from docs/operations/verifier-contract.md. Neither changes the verdict.
8. `## Run validity and evidence`: per-repeat validity and policy state; that the publisher wrote the journal after the producer ended; the R5 result and method, with the sentence that both `oom_kill` values count the publisher container's own cgroup, not the producer container; the pod JSON and log paths; links to the six artifacts and two job logs; the artifact expiry; the archive state; and that verifier counts are not applicable and absent, not zero (Q2).
9. `## Rehearsals and cleanup`: the two pairs of 1.2, what a rehearsal cannot show, that it is never evidence about K03, and that no network policy of the run remained.
10. `## Environment and versions`: 3.2 items 16 to 18, with the node size stated as inferred.
11. `## Mutation acceptance`: both runs, `prove`, both Timeout identities with the statement that `ProducerSubjectJudgement.cs` is the code that judged this run and that the fast suite detects its mutant too, and A3.
12. `## Not tested`: 3.3.4.
13. `## Sources`.

#### 3.3.3 Numbers and units

A byte value `b` in MiB is `b / 1048576`, computed with `decimal.Decimal`, rounded to one decimal place with `ROUND_HALF_UP` and printed with one decimal. Milliseconds become seconds in the same way, divided by 1000. A range is `<lowest> to <highest>` over the repeats named. Lifetimes are `finishedAt` less `startedAt` in whole seconds.

No number appears that is not a candidate value, a pod JSON value, an archive manifest value, a value the generator computes from those, a value of section 1 with its read, a policy value of `expected.yaml`, or a cited source line. No sentence says which allocation caused a kill, except as labelled inference.

#### 3.3.4 Not tested

The section states, in substance, all of `expected.yaml` `verdict.text_must_state` from "The finding holds for these numbers only" on, where no earlier section has stated it, and its last list in full: workstation against server GC; heap limits other than the default and 47 percent; the absolute `DOTNET_GCHeapHardLimit` form; other pod memory limits, queue limits, payload sizes and rates; a producer that reuses its payload; a stall caused by broker throttling instead of a network block; and which thread's allocation caused a kill. It adds: a producer that slows down or stops on a full queue, and a stall longer than the window. Then exactly this text (Q3):

```
The published [producer report](2026-12-25.md) says that the redesigned test of the heap hard limit has not run and that its limits are not decided. This report replaces that statement. The GC mode is still not tested.
```

### 3.4 Generator `make_results.py`

Python 3 standard library only, run as `python3 -I`. `--inputs DIR` checks everything and writes 2.1 items 1 to 3. `--check --inputs DIR` renders in memory, compares the two results files byte for byte and the K03 row of README.md, prints `PASS check` and exits 0, or names each difference and exits 1. It reads the starting row from the base commit with `git show`, never from the merge base, so `--check` still works after this pull request merges. `--self-test` runs the cases of section 6 and prints `PASS self-test: <n> predicate checks`, or the failing case and exits 1. A failed check prints `FAIL <check>: <reason>`, exits 1 and writes nothing. The generator reads no network. The inputs are not committed.

### 3.5 `receipt.md`

How the pack was produced: this plan revision and its approval; the inputs with hashes and sources; the generator commands with their output; the mutation evidence; the sources read, with date and tool; every typed value that `--check` does not guard; and the unreachable cases of R8.

## 4. Requirements

- R1 Inputs. WHEN the generator runs with `--inputs`, THEN it checks the SHA-256 of the six artifact ZIPs, the two job logs and the two mutation summary ZIPs against section 1. WHEN a file is missing or a hash differs, THEN it fails naming the file. It also reads, with `git show 7d50e6c4fdac3a20b006238e2b3a1388dc60324f:<path>`:
  - `scenarios/K03-heap-limit/expected.yaml`, SHA-256 `f3dc95891ff10460a7cd72c28431a28d5d3b53aacb5920186848fdcbdd28de22`, the hash approval 8090357179 point 6 names;
  - `scenarios/K03-heap-limit/scenario.yaml`, SHA-256 `51c48f7753b50c823e777b5363db2b80c6d45201de3c20188067004015ba0d4c`;
  - `scenarios/profiles/k03-producer.yaml`, SHA-256 `b6cc82b458ad64ef45d58e1130ec4e0eec5ddacd26c9022492d9f312c728a618`;
  - `infra/cluster/aks.tf` line 51, which must hold `loadgen` and `Standard_D4ds_v5`.

  It reads the environment from the job logs with colour escapes stripped. `probe.log`: line 1612 holds `module.eventhubs.azurerm_eventhub_namespace.this[0` and `will be created`, 1615 `capacity` with value 1, 1624 `uksouth`, 1630 `Premium`. `full-C3.log`: the same at 1432, 1435, 1444 and 1450. WHEN a hash or token differs, THEN it fails.
- R2 Validity. The generator fails WHEN any of these is false:
  - each candidate has the header values of 1.1, and five repeats numbered 1 to 5, each `complete_valid` with no reasons;
  - each repeat's `memory_max` is 536870912, `server_gc` is false, `gc_environment` is exactly that of its configuration in 1.1, `gc_total_available_memory_bytes` is its configuration's value, `delivered_in_window` is 0 and `failed_terminals` is empty;
  - each producer-subject pod's name, UID, container reasons and exit codes equal the candidate's `pod` values, its limits are those of 1.1, and its producer container has the `DOTNET_GCHeapHardLimitPercent` variable with value `0x2F` in C1 and no variable whose name contains `GC` in C0;
  - each repeat's `policy_confirmed` and `policy_deleted` in `phase-status.json` are true;
  - each archive has `archive_complete` true, no gaps, and the manifest SHA-256 of 1.1;
  - each mutation summary has the values of 1.3.
- R3 Hypotheses, as `expected.yaml` states them. A repeat is counted when its `status` is `complete_valid`.
  - H1. WHEN fewer than 5 repeats of C0 or of C1 are counted, THEN `inconclusive`. WHEN all 10 are counted and at least one C0 ending is `oom_killed`, THEN `holds`. WHEN all 10 are counted and every C0 ending is `survived`, THEN `contradicted`. Otherwise `inconclusive`.
  - H2. WHEN H1 is `contradicted`, THEN `not_decided`. WHEN H1 `holds` and at least one C1 ending is `oom_killed` or `managed_oom`, THEN `contradicted`. WHEN all 10 are counted, every C0 ending is `oom_killed` and every C1 ending is `survived`, THEN `holds`. Otherwise `inconclusive`.
- R4 Verdict. WHEN H1 and H2 hold, THEN `confirmed`. WHEN H1 or H2 is `contradicted`, THEN `contradicted`. Otherwise no verdict.
- R5 Publication manifest. For each repeat the generator builds the compact JSON that `ProducerSubjectPublisher.PublishAsync` writes, with the key order of `ProducerSubjectIdentity.Document` and `PublishAsync`. The identity comes from the candidate, and `journal_bytes` and `journal_sha256` come from the archive manifest's `producer_journal` object. It tries `producer_process` in {`ended`, `not_observed`} with `oom_kill_before` and `oom_kill_after` each in {0, 1, null}, and `journal_status` `published`. WHEN exactly one combination has the length and SHA-256 of the archived `producer_manifest` object and it is `ended`, 0, 0, THEN it publishes those values. Otherwise it fails.
- R6 Outcome. The generator holds the per-repeat table of 1.1 as typed constants. WHEN a recomputed value differs, or H1 or H2 is not `holds`, or the verdict is not `confirmed`, or a statement of 3.3.2 items 4, 6 and 7 about the values is false, THEN it fails naming the value. The literal text of 3.1 and 3.3.1 assumes this outcome.
- R7 README. The generator builds the row from the K03 row of README.md at the base commit by the replacements of 3.1. WHEN that file does not hold exactly one line that starts `| K03 |`, or one of the three replaced texts does not occur exactly once in it, THEN it fails. In write mode, WHEN the working file's K03 row is neither the base row nor the new row, THEN it fails. Numbers in the row, the title and the opening come from computed values, except the policy values and the trial fact of 3.3.1.
- R8 Unreachable cases, stated in the receipt: a candidate changed after the run that still hashes to its pin; the `prove` output and the Timeout statuses, held from control action 8118299579 and the reads of 1.3; the trial's endings at other queue limits, held from `expected.yaml` and result 8089886589; the job windows, artifact expiry, rehearsal records, cleanup lines and cited source lines, recorded from reads; and the journals, which only the private archive holds.
- R9 Mutation cover. WHEN the implementer starts building, and again before it marks the pull request ready, `input_maps` at `78819d6ba450e1d67b5fc7804b46aa412be8091f` and at `origin/main` differ, THEN it stops (section 12). Basis: docs/agents/factory-scenarios.md "Evidence pack".
- R10 Pull request. The description follows the template and docs/agents/pull-requests.md rule 7. "Least sure about" lists at least: that garbage from refused messages caused the kill is inference; the band is narrow, from one trial pair at each neighbouring queue limit; the sampled maxima understate the memory at the kill; survival was observed for the window only; the `producer_process` value was rebuilt by hash, not read from the file; and the node size is inferred. The session applies the `verdict` label when it creates the pull request and leaves the merge to Hari.

## 5. Invariants and safety rules

- No expected outcome, scenario file or verdict rule changes. An outcome that differs from R6 is a finding for Hari, never a reason to edit a rule or a value.
- No trial value is published as a result. The report names the trial only where `expected.yaml` requires it, as the basis of the numbers and of the narrow band.
- No agent session reads Azure (AGENTS.md hard safety rule 3). The pull request dispatches no workflow.
- The published files copy no storage account name, registry name, namespace name, client ID, tenant ID or subscription ID from a log or manifest (AGENTS.md hard safety rule 7). The verifier container logs are not quoted.
- The results files are written by the committed generator. No other program output is committed.
- ASCII punctuation, metric units, one idea per sentence (AGENTS.md "Writing standards").

## 6. Test map

`--self-test` covers each row. Each case takes this run's values for everything the case does not name.

| Requirement | Case | Expected |
|---|---|---|
| R1 | a synthetic input file whose SHA-256 equals its pin | accepted |
| R1 | the same file with one byte changed; the same file missing | fails, naming the file, each |
| R1 | the environment lines with `capacity` 2 | fails |
| R2 | C1 repeat 2 `status` `invalid` | fails |
| R2 | C1 with four repeats | fails |
| R2 | C1 `heap_limit.percent` 46, 47, 48 | fails, accepted, fails |
| R2 | C0 `heap_limit.queue_limit_kbytes` 217087, 217088, 217089 | fails, accepted, fails |
| R2 | C0 repeat 1 `memory_max` 536870911, 536870912, 536870913 | fails, accepted, fails |
| R2 | C0 repeat 1 `gc_environment` `{"DOTNET_GCHeapHardLimitPercent": "0x2F"}` | fails |
| R2 | C1 repeat 1 `gc_environment` empty; with value `0x30` | fails, each |
| R2 | C1 repeat 1 `gc_total_available_memory_bytes` 402653184 | fails |
| R2 | C1 repeat 1 `server_gc` true | fails |
| R2 | C1 repeat 1 `delivered_in_window` 1 | fails |
| R2 | C1 repeat 1 `failed_terminals` `{"Local_MsgTimedOut": 1}` | fails |
| R2 | C0 repeat 1 pod JSON producer exit code 0, candidate 137 | fails |
| R2 | C1 repeat 1 pod JSON without the GC variable | fails |
| R2 | C1 repeat 1 pod UID that differs from the candidate's | fails |
| R2 | C0 repeat 1 producer memory limit `1Gi` | fails |
| R2 | C0 repeat 5 `policy_deleted` false; `policy_confirmed` false | fails, each |
| R2 | C0 archive with one entry in `gaps`; with `archive_complete` false | fails, each |
| R2 | full summary with `break_passed` false; fast summary with `measurement_complete` false | fails, each |
| R3 | 5 C0 `oom_killed`, 5 C1 `survived` | H1 `holds`, H2 `holds` |
| R3 | 1 C0 `oom_killed` and 4 `survived`, 5 C1 `survived` | `holds`, `inconclusive` |
| R3 | 4 C0 `oom_killed` and 1 `managed_oom`, 5 C1 `survived` | `holds`, `inconclusive` |
| R3 | 5 C0 `oom_killed`, C1 repeat 3 `oom_killed` | `holds`, `contradicted` |
| R3 | 5 C0 `oom_killed`, C1 repeat 3 `managed_oom` | `holds`, `contradicted` |
| R3 | 1 C0 `oom_killed` and 4 `survived`, C1 repeat 3 `managed_oom` | `holds`, `contradicted` |
| R3 | 5 C0 `oom_killed`, C1 repeat 3 `queue_not_full` | `holds`, `inconclusive` |
| R3 | 5 C0 `survived`, 5 C1 `survived` | `contradicted`, `not_decided` |
| R3 | 5 C0 `survived`, C1 repeat 3 `managed_oom` | `contradicted`, `not_decided` |
| R3 | 4 C0 `survived` and 1 `managed_oom`, 5 C1 `survived` | `inconclusive`, `inconclusive` |
| R3 | 4 C0 `survived` and 1 `queue_not_full`, 5 C1 `survived` | `inconclusive`, `inconclusive` |
| R3 | 4 C0 repeats counted, all `oom_killed`, 5 C1 `survived` | `inconclusive`, `inconclusive` |
| R3 | 5 C0 `oom_killed`, 4 C1 repeats counted, one of them `oom_killed` | `inconclusive`, `inconclusive` |
| R3 | no repeats | `inconclusive`, `inconclusive` |
| R4 | (`holds`, `holds`); (`holds`, `contradicted`); (`contradicted`, `not_decided`); (`holds`, `inconclusive`); (`inconclusive`, `inconclusive`) | `confirmed`; `contradicted`; `contradicted`; no verdict; no verdict |
| R5 | a synthetic manifest built with `ended`, 0, 0 | that one match |
| R5 | built with `not_observed`, 0, 0; with `ended`, 0, 1; with the archived SHA-256 changed by one digit | fails, each |
| R6 | C0 repeat 1 `Local_QueueFull` 1345, 1346, 1347 | fails, accepted, fails |
| R6 | C1 repeat 1 `client_errors` empty | fails |
| R7 | a README with no `\| K03 \|` line; with two; with one replaced text missing; with one twice | fails, each |
| R7 | a working README whose K03 row is the base row; the new row; the base row with one byte changed | accepted; accepted; fails |
| 3.3.3 | bytes 536870912, 520536064, 524574720, 252329328 | `512.0`, `496.4`, `500.3`, `240.6` |
| 3.3.3 | bytes 52428, 52429 (either side of 0.05 MiB) | `0.0`, `0.1` |
| 3.3.3 | milliseconds 6625, 7233, 103033 | `6.6`, `7.2`, `103.0` |

On the run's inputs the outcome is H1 `holds`, H2 `holds`, verdict `confirmed`, and the table of 1.1. No existing test changes, and the plan adds no check to repository code outside the generator. So the standing fixture rule has nothing to apply to.

## 7. Deployment assumptions

None. Every published fact is read from pinned artifacts, `git` objects, cited documentation or, for `prove`, a recorded control action. Statements that go beyond them are labelled inference in 3.3.2.

## 8. Acceptance commands

- A1. `python3 -I docs/operations/evidence/issue-1024-k03-heap-limit-verdict/make_results.py --inputs "$IN"`, then `--check --inputs "$IN"`, then `--self-test`. Evidence: exit 0 each, `PASS check`, and `PASS self-test: <n> predicate checks` with n at least the number of cases in section 6.
- A2. `python3 -m json.tool results/K03/2026-12-27.json > /dev/null`. Evidence: exit 0.
- A3. `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --base $(git merge-base origin/main HEAD) --head HEAD --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`. Evidence: `not_applicable` with no reasons.
- A4. `git diff --name-only $(git merge-base origin/main HEAD) HEAD` lists exactly the five files of 2.1. The same diff of README.md shows one changed line.
- A5. The comparison of R9, by a script that imports `c5_runtime`. Evidence: equal, at both times R9 names.
- A6. A search of the two results files for `servicebus`, `core.windows.net`, `azurecr` and IPv4 addresses. Evidence: no match, except the version `2.16.0.0`.
- A7. `npm run check:docs`. Evidence: no warning in a changed file, or each explained in the pull request.

## 9. Sources

Read on 2026-12-27 with `curl`; no other documentation tool was used. Each quote was found in the downloaded text by script or by reading it.
- P1: Kubernetes, [Resource Management for Pods and Containers](https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/), page SHA-256 `e042d98d9fe3be576ef8240ba8472db7d293c830b6a36ed4048879261ee4359b`: "When a container uses more than its memory limit, the kernel may terminate it."; "The OOMKilled reason shows that the container tried to use more memory than its limit."
- P2: Linux [cgroup-v2.rst](https://github.com/torvalds/linux/blob/e1a93c1918306748a44cba93fdb3acc0cbfc2c68/Documentation/admin-guide/cgroup-v2.rst), SHA-256 `0778b37810a75c6b32975413333fdfe328df7ade2c81bd029ea8acf06961d6ad`, lines 1471 to 1475, `memory.peak`: "The max memory usage recorded for the cgroup and its descendants since either the creation of the cgroup or the most recent reset for that FD."
- P3: .NET, [Runtime configuration options for garbage collection](https://learn.microsoft.com/en-us/dotnet/core/runtime-config/garbage-collector), "Heap hard limit percent": "Specifies the heap hard limit as a percentage of total physical memory. If the process runs inside an environment with a set memory limit (for example, a container), that limit is treated as the total physical memory. In such environments, the default value is 75%." The page asks for hexadecimal notation for environment variables. It does not say what happens when the limit is reached.
- P4: .NET, page text: [GC.CollectionCount](https://learn.microsoft.com/en-us/dotnet/api/system.gc.collectioncount), "number of times garbage collection has occurred for the specified generation of objects"; [GC.GetTotalMemory](https://learn.microsoft.com/en-us/dotnet/api/system.gc.gettotalmemory), "heap size, in bytes, excluding fragmentation"; [GCMemoryInfo.HeapSizeBytes](https://learn.microsoft.com/en-us/dotnet/api/system.gcmemoryinfo.heapsizebytes), "The total heap size, in bytes, when the last garbage collection occurred."; [GCMemoryInfo.TotalAvailableMemoryBytes](https://learn.microsoft.com/en-us/dotnet/api/system.gcmemoryinfo.totalavailablememorybytes), in a container "an implementation-defined fraction of the container's size". That the recorded value is the heap hard limit is inferred from the match with 75 and 47 percent.
- P5: librdkafka v2.16.0 [CONFIGURATION.md](https://github.com/confluentinc/librdkafka/blob/v2.16.0/CONFIGURATION.md), SHA-256 `b68b3e195018f0b77f32ddf9f2dde9c71642631e963571e5e382255a5d326f89`: line 165, `queue.buffering.max.kbytes`, default 1048576, "Maximum total message size sum allowed on the producer queue."; line 192, `message.timeout.ms`, default 300000.
- P6: librdkafka v2.16.0 [rdkafka_int.h](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_int.h), SHA-256 `9c838e16e7ed67e85791c0285e298c9aeaae53005859b1a1d7291c917b705e48`, lines 978 to 1012: `rd_kafka_curr_msgs_add` returns `RD_KAFKA_RESP_ERR__QUEUE_FULL` when the message count or total size would pass its cap. [STATISTICS.md](https://github.com/confluentinc/librdkafka/blob/v2.16.0/STATISTICS.md), SHA-256 `a59fa89d915006a205f26e4894ae5962157112776863b8e88782395dc5f516d5`, line 60, `msg_size`: "Current total size of messages in producer queues".
- P7: Confluent.Kafka v2.16.0 [ErrorCode.cs](https://github.com/confluentinc/confluent-kafka-dotnet/blob/v2.16.0/src/Confluent.Kafka/ErrorCode.cs), SHA-256 `99af8c1567302cf14d897c4d00129ba55cf211be7c60c74ec36bd45ea88490b8`: `Local_QueueFull` is "Queue is full" (line 111) and `Local_AllBrokersDown` is "All broker connections are down." (line 96).
- P8: Confluent.Kafka v2.16.0 [SafeKafkaHandle.cs](https://github.com/confluentinc/confluent-kafka-dotnet/blob/v2.16.0/src/Confluent.Kafka/Impl/SafeKafkaHandle.cs), SHA-256 `c297a0f5963586d1e412ff0560560fc04513f99934ca538947109f551109b116`, line 411: `Produce` passes `MSG_F_COPY`, so librdkafka copies the payload. [Producer.cs](https://github.com/confluentinc/confluent-kafka-dotnet/blob/v2.16.0/src/Confluent.Kafka/Producer.cs), SHA-256 `186a63c36c3024ffe7c01d23b05e4d4acdc80d22c33a02ed6f607840f82278af`: `Produce` builds the delivery handler with the message's value when the report includes it (lines 1083 to 1087), and a `GCHandle` keeps the handler (line 323). The baseline sets the report fields to `all` (`src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs` line 129).
- Repository: the reading list, and the run, job and artifact reads of section 1. The implementer reads each source again at its pinned version before citing it.

## 10. Open questions for Hari

The text above already carries each recommended answer.

1. Q1, the README row and the opening. Recommended: the texts of 3.1 and 3.3.1. The K03 row then holds three labelled verdicts and three report links. They say "a 47 percent limit prevented it", which is the reading `expected.yaml` gives, and put the narrow band and the small margin next to it. Alternative: the weaker "survived with a 47 percent limit" in the title too, because the run compares two groups of five and does not show the mechanism. I recommend "prevented", because the issue's question and the approved readings use it, and the only difference between the configurations is the limit.
2. Q2, the verifier counts. docs/agents/factory-scenarios.md "Evidence pack" asks every verdict pull request for `ok`, `loss`, `phantom`, `reported_failure`, `duplicate` and `reorder`. The producer-subject judge gives none. Recommended: publish them as not applicable and absent, never zero, as you decided for K03-producer ([#982 approval 8064522692](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/982#issuecomment-8064522692), Q3). That answer covered K03-producer only. Alternative: none that this run's evidence supports.
3. Q3, the published producer report, which says that this test has not run. Recommended: leave that file as it is, and publish the replacing statement of 3.3.4 in the new report, as the producer report did for the consumer report. Alternative: also edit `results/K03/2026-12-25.md`; that changes a published result file for a dated statement that was true when it was written.

## 11. Deferred work

| Item | On the verdict path? | Why deferral is permitted | Responsible step and stage | Bound and exhaustion action | Completion evidence | Gate it blocks |
|---|---|---|---|---|---|---|
| No merge that changes a mutation input until this pull request merges | Yes | It holds only while this pull request is open | The control session of #911, by a merge hold | If such a merge happens, R9 stops the work. The one unused full run of approval 8090357179 can cover it only together with a fast run on the same commit, which no approval names, so Hari decides | R9 passes at both times | Publication |
| Removing the trial's module and workflow | No | Run plan section 11: unused and harmless | A later issue, if Hari wants it | None | None | None |

## 12. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it would need to change a contract, a requirement or the scope; when R1, R2, R5, R6, R7 or R9 fails; when a source of section 9 no longer says what this plan quotes; or when `main` has changed `scenarios/K03-heap-limit/`, `results/K03/` or the K03 row of README.md since the base commit. A changed page hash of P1 alone is no reason to stop while the quotes stand.

## 13. Plan-check answers

(a) None. Ten repeats, ten pinned inputs, eighteen manifest combinations per repeat and fixed self-test cases. No run is dispatched.

(b) Stricter: R2 and R6 fail on any other outcome, because the pinned text assumes this one; R2 also compares the pod's GC variable with the candidate's. R5 is stricter than the judge, which accepts `not_observed`, as in the precedent. Beyond `expected.yaml`, the report states two limits of "survived": it covers the window only, and no message was delivered. Both narrow the claim. Broader: none. The README row is part of publication (run plan section 11).

(c) The run's artifacts and logs, and both mutation summaries, read and hashed in 1.1 and 1.3. `prove` is a recorded control action. R5 depends on `ProducerSubjectPublisher.cs` and `ProducerSubjectIdentity.cs`, checked against the archived hashes of all ten repeats. Nothing is pending.

(d) Routes, at the base commit:
- `.NET verification` (`.github/workflows/dotnet-verification.yml`): `scripts/docs-skip-gate.py` lines 136 to 138 admit only root docs and `docs/**.md`, so `results/*.json` and a `.py` file make every test run. No file under `tests/`, `scripts/`, `src/`, `infra/`, `charts/` or `.github/` names `results/K03` (`git grep`). Gates G2 to G5 judge tests, mutation inputs and build files (docs/agents/factory-merge-autonomy.md, lines 18 to 21), and the pull request changes none. Pull requests 1029 and 1054 had the same file classes and merged.
- `Lifecycle verification` judges `infra/`, which does not change.
- Mutation acceptance and the full-suite check (docs/agents/factory-scenarios.md "Evidence pack"; docs/operations/verifier-mutation.md "Full-suite check before publication"): no mutation input changes here (A3), and 1.3 and R9 hold the cover.
- `Codex review gate` and Hari's merge follow judgements, not routes.

(e) R1: downloaded bytes against constants of this plan. R2: candidate, pod, status, archive and summary values against constants of this plan, and the candidate against the pod JSON, which the workflow wrote separately. R3 and R4: endings against rules fixed from `expected.yaml`, whose hash R1 checks. R5: the archived hash, which the archive step computed, against a document built from source code order; the accepted combination is a constant. R6: constants of this plan. R7: constants of 3.1 against the row at the base commit. R9: `git` objects at a commit this plan names and at `main`. No check takes its rule or expected value from the data it judges.

(f) `none`: no rule text moves.

## 14. Size estimate

Estimate, dated 2026-12-27, from the precedent (1039 generator lines, 1929 JSON lines, 187 report lines, 76 receipt lines): about 1050 generator lines, 2100 JSON lines, 210 report lines, 75 receipt lines and 1 README line, in 5 files.

## Reading list

```reading-list
base 8224e52dab052c94884113a8ebe91a4fc8074ae3
change results/K03/2026-12-27.json
change results/K03/2026-12-27.md
change README.md
change docs/operations/evidence/issue-1024-k03-heap-limit-verdict/make_results.py
change docs/operations/evidence/issue-1024-k03-heap-limit-verdict/receipt.md
section README.md line 81
section AGENTS.md heading Verdict integrity
section scenarios/K03-heap-limit/expected.yaml lines 1-172
section scenarios/K03-heap-limit/scenario.yaml lines 1-34
section scenarios/profiles/k03-producer.yaml lines 1-19
section docs/operations/verifier-contract.md heading Producer-subject judgement
section docs/operations/k03-producer-subject.md heading Publisher
section docs/operations/k03-producer-run.md lines 1-60
section docs/operations/rehearsal.md heading The K03 producer rehearsal
section src/Parchwell.LoadGen/ProducerSubject/ProducerSubjectPublisher.cs lines 14-45
section src/Parchwell.LoadGen/ProducerSubject/ProducerSubjectIdentity.cs lines 1-38
section src/Parchwell.LoadGen/ProducerSubject/ProducerSubjectRun.cs lines 95-185
section src/Parchwell.Verifier/VerifyRun/ProducerSubject/ProducerSubjectJudgement.cs lines 278-296
section src/Parchwell.Verifier/Judge/PhaseJudge.cs lines 46-46
section src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs lines 129-129
section .github/workflows/scenario.yml lines 1-40
section .github/workflows/dotnet-verification.yml lines 1-46
section docs/adr/ADR-024.md lines 1-50
section docs/adr/ADR-019.md lines 20-40
section docs/blueprint.md line 752
section infra/cluster/aks.tf lines 43-56
section docs/agents/factory-scenarios.md heading Evidence pack
section docs/agents/factory-control.md heading Plan approval
section docs/agents/factory-merge-autonomy.md lines 14-22
section docs/agents/pull-requests.md heading Rules
section docs/operations/verifier-mutation.md heading Full-suite check before publication
section docs/operations/verifier-mutation.md heading Fast suite record
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol input_maps
section tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json lines 1-10
section scripts/docs-skip-gate.py symbol is_allowlisted_doc
section scripts/decision-log.py lines 1-20
section docs/operations/evidence/issue-982-k03-producer-verdict/make_results.py lines 1-160
section docs/operations/evidence/issue-982-k03-producer-verdict/receipt.md lines 1-76
section results/K03/2026-12-25.md lines 1-187
section results/K03/2026-12-25.json lines 1-40
```

Read outside the block, because it is not on `main`: the run plan (sections 4.1, 4.2, 4.5, 8, 9 and 11).
