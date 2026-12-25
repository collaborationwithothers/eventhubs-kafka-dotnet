Revision: 2

Changes since revision 1 (`d0858cc1e98139b6c421f9ee8b7ff26e678db9bb`), for [plan check 8064387985](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/982#issuecomment-8064387985):
- Finding 1: Hari decided after revision 1 was pushed that one redesigned heap-limit test replaces K03-heap and K03-gcmode ([decision 8064351190](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/982#issuecomment-8064351190)). The two alternative wordings become one (3.1, 3.2 item 19, 3.3.2 item 2, 3.3.4). Q1 now asks him to approve that wording. Prerequisite P2 is gone. Sections 1, 1.4, 11, 12 and 13 follow.
- Finding 2 (`apply in revision`): section 6 gains the check's rows for R1, R2 and R6.
- The P2s: 3.2 item 18 names the ZIP hash `summary_zip_sha256`; 3.3.2 item 6 says that the producer reuses one payload array. The reading list gains the files the check named.
- Findings 3 and 4 are Q2 and Q3, open for Hari.

Finding 1 changes published wording and a JSON value, so this revision gets a fresh check.

# k03-producer-verdict: K03-producer evidence pack and proposed verdict for scenario.yml run 51756467980

This plan covers one pull request, `k03-producer-verdict`, labelled `verdict`. It publishes the evidence pack for K03-producer run 51756467980 and proposes the verdict `confirmed`, which the approved rules of `scenarios/K03-producer/expected.yaml` give for that run. The verdict, the published wording and the merge are Hari's (AGENTS.md "Verdict integrity").

Base commit: `main` at `5380f4807ee812489288b753706f4fd773bd42ed`. Every repository citation is read at that commit unless another ref is named. Plan branch `claude/982-plan`. "Run plan" means `items/982/plan-k03-producer-run.md` revision 2 at `ad5b12c0e5b5a9e0e41905d59ac8232b1a2d6df0`, approved in [8022289826](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/982#issuecomment-8022289826). "Consumer precedent" means pull request 980 and its files under `docs/operations/evidence/issue-946-k03-verdict/` and `results/K03/2026-12-22.*`. The precedent is a format example and binds nothing beyond what this plan pins.

## 1. Goal and authority

Goal. After the merge, `results/K03/2026-12-25.json` and `results/K03/2026-12-25.md` hold the K03-producer evidence pack, the README.md K03 row carries both published halves, and a committed script recomputes every measured value from pinned run artifacts and reproduces the files byte for byte.

The issue's `Outcome`:

> A published result says whether, with delivery to Event Hubs stalled, a producer at a lower pod memory limit is killed for memory before `Produce` reports `Local_QueueFull`, compared with the same producer at the baseline memory limit. The result rests on evidence that survives the kill, and it fixes the lower limit that K03-heap and K03-gcmode reuse.

The run fixes the lower limit at 512 MiB. K03-heap and K03-gcmode, which the `Outcome` names as reusing it, no longer run ([decision 8064351190](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/982#issuecomment-8064351190)); the limits of the test that replaces them are not decided.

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
| 1 | Met before approval 8022289826: smoke run 51425270495, recorded in [control action 8009466976](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/982#issuecomment-8009466976) |
| 2 | Met: trial 4 of that smoke (run plan section 1.1). The report names the run as the basis of the limit (3.3.2 item 2) |
| 3 | Met by the run; R2 checks both limits and five repeats |
| 4 | R2, R3 and the tables of 3.3.2 item 4 |
| 5 | 3.3.2 item 12 |
| 6 | 1.2, and 3.3.2 item 9. What the rehearsal cannot show is in 1.2 |
| 7 | The worker accepts only the topic `k03-producer` (`src/Parchwell.LoadGen/ProducerSubject/ProducerSubjectOptions.cs`, `FixedValues`), and the judge makes a repeat with another registered topic invalid (docs/operations/verifier-contract.md "Producer-subject judgement", `configuration_mismatch`) |
| 8 | R2: each repeat's `policy_deleted` is true. The run's last policy cleanup in each job found none (1.2) |
| 9 | Fast acceptance: 1.3. Full suite and `prove`: prerequisite P1 (section 11) |
| 10 | 2.2, and R7: the consumer sentences of the README row stay byte for byte |

### 1.1 The run

Run [51756467980](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/51756467980) of `.github/workflows/scenario.yml`, scenario `K03-producer`, on `main` at `01ca65234c1ca382a90d2cb6847747c227fd71ec`, attempt 1, event `workflow_dispatch`, conclusion `success`, created 2026-12-25T08:37:03Z, updated 2026-12-25T10:50:59Z (`GET actions/runs/51756467980`, read 2026-12-25). Its six artifacts were downloaded through `GET actions/artifacts/<id>/zip` on 2026-12-25. Each ZIP's SHA-256 equals the `digest` GitHub lists. All expire at 2027-03-25T08:37:05Z.

| Artifact ID | Name | SHA-256 of the ZIP |
|---|---|---|
| 17839423747 | `k03-producer-C0-candidate-51756467980-1` | `dd9abd00a0090090209a8d39650480f293994a18961055f22dfa8f4319d48a52` |
| 17843502776 | `k03-producer-C1-candidate-51756467980-1` | `8f626592dcdd68ce625fea30b49bebfcceef66e94ba1372f2af41f26176233a4` |
| 17841140755 | `k03-producer-C0-archive-51756467980-1` | `9bc184dc5c653ff625b9625e1b61954f40c8ce6ccdebb5fbdc6408cbe12b9c81` |
| 17843701056 | `k03-producer-C1-archive-51756467980-1` | `06dd149cb0d15d8dae7f10f83fc3ddce34866867c9999aa82c241dfd6eabc6ab` |
| 17839678095 | `k03-producer-C0-pods-51756467980-1` | `f606114c15bd1bfe216ee2218db8d928057effd70b216692865f1846fbb9292a` |
| 17843391920 | `k03-producer-C1-pods-51756467980-1` | `8c9fec2cc9b236103e7dacefb272d41211d6a9e7b8f29469693d8fd689d76c59` |

Its two job logs, read through `GET actions/jobs/<id>/logs` on 2026-12-25:

| Job | Phase | Window | File and SHA-256 |
|---|---|---|---|
| 160001300274 `probe` | C0 | 2026-12-25T08:57:10Z to 09:51:00Z | `probe.log` `9d02c2a48348a24a4170368996ff73d4eb5e6d277893df46bd984cb4b3dbdd4e` |
| 160031615754 `full-C3` | C1 | 2026-12-25T10:11:04Z to 10:50:58Z | `full-C3.log` `1980c202fa6565cb6da33225125c6e10ebe9ea09cd60ed65d07b5bb00d6ed3f2` |

What they hold, computed by this session's script on 2026-12-25:

- Both candidates: `status` `complete_valid`, `gate` null, `synthetic` true, `scenario_id` `K03-producer`, `run_id` `k03-producer-51756467980-1`, `source_commit` `01ca6523...`, `stall_mode` `after_warmup`, `late_delivery_ms` 0, `managed_version` `2.16.0.0`, `native_version` `2.16.0`, and equal `image_digests`. Each has five `complete_valid` repeats with no reasons.
- Every repeat: `delivered_in_window` 0, `failed_terminals` empty, `policy_late` false, `server_gc` false, `gc_environment` empty, the three collection counts 0 in `last` and `maximum`, and `gc_heap_size_bytes` and `gc_committed_bytes` null.
- Archives: `archive_complete` true, `gaps` empty, 46 of 46 objects verified. Manifest SHA-256 `e585002172e4a852e40a7cea6b912fe74961f128caccb6fbd2fc9ba9c8d74877` (C0) and `eb51cc4b56a5dd16328860d191e7bcc8f4508ee77a4f682b81941c82d7293e63` (C1).
- Pods: every producer-subject pod ran on node `aks-loadgen-12846443-vmss000024`. Limits: `producer` `cpu` `2` and `memory` `4Gi` (C0) or `512Mi` (C1); `publisher` `cpu` `1` and `memory` `1Gi`. Every `restartCount` is 0. Every C0 pod has phase `Succeeded`. Every C1 pod has phase `Failed`. All ten publisher container logs are empty files. The producer container logs hold only client log facility names, without message text.
- `phase-status.json`: in all ten repeats `policy_confirmed` and `policy_deleted` are true, and `safety_stop` is false.
- Each repeat's `manifest.json` is in the private archive only. Rebuilding it from `ProducerSubjectPublisher.cs` and the archive manifest gives, in all ten repeats, exactly one match for the archived length and SHA-256: `producer_process` `ended`, `journal_status` `published`, `oom_kill_before` 0 and `oom_kill_after` 0 (R5).

Per repeat. A MiB value follows 3.3.3. "Accepted payload" is `accepted` times 65536 bytes.

| | Ending | Accepted | `Local_QueueFull` | First queue full (ms) | Last prepared (ms) | Accepted payload (MiB) | Max `memory_current` | Max `memory_peak` | Max `memory_stat_anon` | Max `gc_total_memory_bytes` | Client errors | Broker maximum | Container lifetime (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C0 1 | `queuefull_before_oom` | 16384 | 7616 | 81922 | 119994 | 1024.0 | 1116.0 | 1116.2 | 1089.9 | 40.5 | `Local_AllBrokersDown` 1 | 2 | 272 |
| C0 2 | `queuefull_before_oom` | 16384 | 7616 | 81921 | 119995 | 1024.0 | 1115.2 | 1115.8 | 1089.2 | 40.5 | `Local_AllBrokersDown` 1 | 1 | 271 |
| C0 3 | `queuefull_before_oom` | 16384 | 7616 | 81921 | 119994 | 1024.0 | 1110.3 | 1110.9 | 1084.8 | 40.5 | `Local_AllBrokersDown` 1 | 2 | 271 |
| C0 4 | `queuefull_before_oom` | 16384 | 7616 | 81921 | 119994 | 1024.0 | 1114.6 | 1115.3 | 1089.1 | 40.4 | `Local_AllBrokersDown` 1 | 1 | 271 |
| C0 5 | `queuefull_before_oom` | 16384 | 7616 | 81921 | 119994 | 1024.0 | 1115.0 | 1115.6 | 1089.5 | 40.5 | `Local_AllBrokersDown` 1 | 1 | 271 |
| C1 1 | `oom_before_queuefull` | 7254 | 0 | null | 36269 | 453.4 | 511.9 | 512.0 | 494.3 | 18.6 | none | 1 | 188 |
| C1 2 | `oom_before_queuefull` | 7243 | 0 | null | 36214 | 452.7 | 511.2 | 511.2 | 491.3 | 18.5 | none | 1 | 187 |
| C1 3 | `oom_before_queuefull` | 7252 | 0 | null | 36260 | 453.3 | 507.8 | 507.8 | 487.9 | 18.5 | none | 1 | 187 |
| C1 4 | `oom_before_queuefull` | 7243 | 0 | null | 36214 | 452.7 | 504.1 | 504.1 | 484.3 | 18.5 | none | 1 | 188 |
| C1 5 | `oom_before_queuefull` | 7324 | 0 | null | 36619 | 457.8 | 504.9 | 504.9 | 484.8 | 18.5 | none | 1 | 188 |

In every C1 repeat `prepared` is `accepted` plus 1. So one `Produce` call had started and has no `accepted` record.

### 1.2 Rehearsals and cleanup

| Azure dispatch | Passing rehearsal of the same commit |
|---|---|
| Smoke [51425270495](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/51425270495), `f66bb9bc98d3b1e7d2a99db47b2bb874db758db2`, created 2026-12-23T19:59:51Z | [51422324624](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/51422324624), ended 2026-12-23T19:56:48Z |
| Scenario run 51756467980, `01ca65234c1ca382a90d2cb6847747c227fd71ec`, created 2026-12-25T08:37:03Z | [51755007274](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/51755007274), ended 2026-12-25T08:35:05Z |

Heads, times and conclusions were read through `GET actions/runs/<id>` on 2026-12-25. What a rehearsal cannot show (run plan 3E): a real memory limit or OOM kill, because its kill is a scripted signal; whether Cilium enforces the policy, because its stall is a paused broker; the DNS, Entra and Blob paths under the policy; the process search across containers; the role assignments; the cgroup counters, which are static; and five repeats in a row.

Cleanup. The last policy delete of each job printed `No resources found` (`probe.log` lines 3125 and 3126, `full-C3.log` lines 2860 and 2861). The step that holds it, `Delete this run's worker Jobs`, fails when a policy remains (docs/operations/k03-producer-run.md "Policy cleanup"). It succeeded in job `full-C3` (step 30), and job `probe` concluded `success`. Both logs then hold `Destroy complete! Resources: 42 destroyed.`

### 1.3 Mutation gates

- Acceptance: run [51670288554](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/51670288554), `suite` `fast`, on `a87244eda8f8b4464d2f721afcc1f73e215c0969`, conclusion `success`. Artifact 17804329242 `c5-summary-51670288554-1`, ZIP SHA-256 `585250039a782870c46c2022a8451b4356967655167c90722bb611a1ecec8aed`, equal to GitHub's digest. Its `summary.json`: `measurement_complete` true, `break_passed` true, `incomplete_reasons` empty, 13064 of 16544.
- Full suite: run [51774360674](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/51774360674), on `5380f480`. It was `in_progress` when this session read it (`GET actions/runs/51774360674`, 2026-12-25). It is prerequisite P1.
- `input_maps` in `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py` returns equal maps at `a87244ed`, `01ca6523` and `5380f480` (run by this session on 2026-12-25).

### 1.4 Authority, in creation order

Read on 2026-12-25 with `python3 scripts/issue-context.py catchup --issue 982 --role planning` and `python3 scripts/decision-log.py --issue 982`, both exit 0.

- The issue body of #982, split entry 6 of #911. The `ready-for-agent` label on #911 is the item approval ([#911 decision 7680682399](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680682399) point 3).
- [#982 decision 7960802112](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/982#issuecomment-7960802112) adopts nine #911 decisions. This plan rests on 7680682399 point 1 (one verdict pull request per dispatch) and point 4 (verdicts and protected merges stay with Hari), and [7680406943](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680406943) (the untested parts are published as not tested).
- [#982 approval 8022289826](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/982#issuecomment-8022289826), with Hari's thumbs-up. It approves the expected outcome, accepts risks R1 to R3, and names the runs. Run 5, the full suite and `prove`, comes before this pull request. Its Q5 answer: client errors are recorded and published, and invalidate nothing.
- [#982 decision 8036765256](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/982#issuecomment-8036765256): the judge exits 0 only for `complete_valid`.
- [#982 decision 8063201964](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/982#issuecomment-8063201964): the full suite runs on the `main` head at dispatch and is treated as covering `a87244ed`, while `input_maps` is equal at both.
- [#982 decision 8064351190](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/982#issuecomment-8064351190) adopts [#911 decision 8064350959](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-8064350959): K03-heap and K03-gcmode as designed do not run; one redesigned heap-limit test replaces them; the GC mode is not tested in this batch; this verdict does not wait for the new test; and this plan proposes the corrected sentence for Hari's approval. The new test's plan, limits and expected outcome are not decided.
- The other decisions and approvals on #982 concern earlier pull requests, runs or review rounds.
- docs/adr/ADR-024.md "Endings", "Invalid repeat" and "Consequences"; docs/adr/ADR-019.md; docs/agents/factory-scenarios.md "Evidence pack"; docs/blueprint.md line 750, the K03 note.

Evidence, not authority: [control action 8064135711](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/982#issuecomment-8064135711), the control session's reading of the run; [control action 8046292177](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/982#issuecomment-8046292177), which asks for `producer_process` to be read before a verdict.

Approval route. Reserved to Hari (docs/agents/factory-control.md "Plan approval", items 2 and 3): the pull request is labelled `verdict` and changes `results/` and README.md. The plan names no new workflow run, so approval needs no thumbs-up.

## 2. Scope

### 2.1 Files allowed to change

One pull request, labelled `verdict`, from branch `claude/982-k03-producer-verdict`:
1. `results/K03/2026-12-25.json` (new): 3.2.
2. `results/K03/2026-12-25.md` (new): 3.3.
3. `README.md`: line 81, the K03 row, and nothing else: 3.1.
4. `docs/operations/evidence/issue-982-k03-producer-verdict/make_results.py` (new): 3.4.
5. `docs/operations/evidence/issue-982-k03-producer-verdict/receipt.md` (new): 3.5.

The files go under `results/K03/` because `K03-producer` is a harness name for half of inventory item K03, not a new item (docs/operations/k03-producer-run.md). The date is the UTC date of the run's creation, as for the consumer half.

### 2.2 Paths that must not change

Everything else. In particular: `results/K03/2026-12-22.json` and `.md`; `scenarios/K03-producer/expected.yaml`, `scenarios/K03-producer/scenario.yaml` and `scenarios/profiles/k03-producer.yaml`; every file of `scenarios/K03/`; `docs/blueprint.md`; `docs/adr/`; `docs/research/`; and everything under `src/`, `tests/`, `infra/`, `charts/`, `.github/` and `scripts/`.

## 3. External contracts

### 3.1 README.md line 81

The new row is the current row with three replacements. Every other byte of the row, and every other line of the file, stays.

1. The text `The producer, GC heap hard limit and GC mode dispatches are unpublished. Five repeats each; synthetic workload.` becomes the producer text, then one space, then the tail.

Producer text:

```
Producer: with delivery to Event Hubs stalled by a network policy, a producer offering 200 messages of 65536 bytes per second was killed for memory (`OOMKilled`, exit code 137) at a 512 MiB memory limit in all five repeats before `Produce` reported `Local_QueueFull`, after 7243 to 7324 accepted messages (452.7 to 457.8 MiB of payload; the client's default queue cap is 1024 MiB); at 4096 MiB it reported `Local_QueueFull` after 16384 accepted messages in all five and was not killed. No other producer memory limit, message size, rate or kind of stall was tested.
```

Tail (Q1):

```
The GC heap hard limit is not tested yet; the GC mode is not tested. Five repeats each; synthetic workload.
```

2. The verdict cell `consumer: confirmed` becomes `consumer: confirmed; producer: confirmed`.
3. The details cell `[Report](results/K03/2026-12-22.md)` becomes `[Consumer report](results/K03/2026-12-22.md), [producer report](results/K03/2026-12-25.md)`.

### 3.2 `results/K03/2026-12-25.json`

UTF-8, `json.dumps(..., indent=2, ensure_ascii=True)` plus one final newline. Two top-level keys, `publication` then `candidates`. `candidates` holds `C0` and `C1`, each the candidate JSON unchanged as a JSON value. `publication` has these keys in this order:

1. `item` `"K03"`; `dispatch` `"producer"`; `scenario_id` `"K03-producer"`; `workload` `"synthetic"`.
2. `run`: `workflow_run_id`, `attempt`, `event`, `ref`, `head_sha`, `created_at`, `conclusion`, `run_id`, with the values of 1.1.
3. `expected_outcome`, `scenario_definition`, `profile`: each `path` and `sha256`, with the three files and hashes of R1.
4. `proposed_verdict`, from R4, and `rule`: `"scenarios/K03-producer/expected.yaml verdict.confirmed_when: H1 holds."`
5. `hypotheses`: `H1_oom_before_queuefull`, one of `holds`, `contradicted`, `control_failed`, `inconclusive`, from R3.
6. `repeats`: `C0` and `C1`, each a list of five objects with `repeat`, `ending`, `accepted`, `accepted_payload_bytes`, `accepted_payload_mib`, `queue_full_rejections` (0 when the candidate has no such code), `first_queue_full_ms`, `last_prepared_ms`, `delivered_in_window`.
7. `memory_mib`: per configuration and repeat, `last` and `maximum`, each with `memory_current`, `memory_peak`, `memory_stat_anon`, `memory_stat_file`, `gc_total_memory_bytes` and `msg_size` as MiB strings (3.3.3), and `last` also with `statistics_age_ms` as an integer.
8. `producer_container`: per configuration and repeat, from the pod JSON: `pod_phase`, `reason`, `exit_code`, `started_at`, `finished_at`, `lifetime_seconds`, `memory_limit`, `cpu_limit`. `publisher_container`: the same keys without `pod_phase`.
9. `publication_manifest`: per configuration and repeat, `producer_process`, `journal_status`, `journal_bytes`, `oom_kill_before`, `oom_kill_after` and `sha256`, from R5, and `method`: `"rebuilt from ProducerSubjectPublisher.cs and matched to the archived length and SHA-256"`.
10. `recorded_only`: `gc_heap` (per repeat, of `maximum`: `gc_total_memory_bytes`, the three collection counts, `gc_heap_size_bytes`, `gc_committed_bytes`), `client_errors` and `broker_count`, each copied per repeat.
11. `verifier_counts`: `"not applicable"` (Q3).
12. `validity`: per configuration, `candidate_status`, `gate`, and per repeat `status`, `reasons`, `policy_confirmed`, `policy_deleted`, `policy_late`, and the paths inside the pods artifact of its pod JSON and its two container logs.
13. `archives`: per configuration, `archive_complete`, `gaps`, the object count and the manifest's SHA-256.
14. `environment`: `namespace_sku` `"Premium"`, `processing_units` 1, `region` `"uksouth"`; `node_size` `"Standard_D4ds_v5"` with `node_size_source` `"inferred from infra/cluster/aks.tf line 51 (the loadgen pool) at the run head; not captured by the run"`; `nodes` from the pod JSON.
15. `versions`: `confluent_kafka_assembly` `"2.16.0.0"` and `librdkafka` `"2.16.0"`, from the candidates' `managed_version` and `native_version`.
16. `timings`: the two job windows of 1.1.
17. `rehearsals`: the two pairs of 1.2, each with both run IDs and the commit.
18. `mutation_acceptance`: `fast` and `full_suite`, each with `run`, `commit`, `suite`, `measurement_complete`, `break_passed`, `numerator`, `denominator` and `summary_zip_sha256` (the SHA-256 of the artifact ZIP); `full_suite` also with `prove` `"equivalent"` and `source`, the URL of the P1 control action; `coverage_decision`, the URL of decision 8063201964; and `relevance_check`, the output of A3.
19. `gc_settings`: `heap_hard_limit` `"not tested here; a redesigned test is planned"`, `gc_mode` `"not tested"`, and `source`, the URL of #911 decision 8064350959.
20. `inputs`: one entry per pinned input of R1, with `name`, `source` and `sha256`.

### 3.3 `results/K03/2026-12-25.md`

#### 3.3.1 Opening

The first line is exactly:

```
# K03 producer: with delivery stalled, the producer was killed for memory at 512 MiB before its queue was full in every repeat; at 4096 MiB the queue filled first
```

Then an empty line and exactly this paragraph:

```
In run 51756467980 on Event Hubs Premium, with delivery stalled by a network policy, a producer offering 200 messages of 65536 bytes per second was killed for memory (`OOMKilled`, exit code 137) at a 512 MiB memory limit in all five repeats before `Produce` reported `Local_QueueFull`, and at 4096 MiB it reported `Local_QueueFull` in all five and was not killed, so the proposed verdict is `confirmed`. At 512 MiB it had accepted 7243 to 7324 messages, 452.7 to 457.8 MiB of payload, when its journal ends, while the client's default queue cap is 1024 MiB. An OOM kill does not show which allocation caused it, no other memory limit, message size, rate or kind of stall was tested, and the workload is synthetic.
```

Then an empty line and ``Proposed verdict: `confirmed`.`` on its own line.

#### 3.3.2 Sections, in this order

1. `## In plain words`: what was run and what it shows, for a reader new to Kafka. It defines the producer queue in one sentence. It says that at 512 MiB the application got no queue-full error to react to before the kill.
2. `## What was tested`: the limits, the four endings, the load, the stall and the bounds policy of `expected.yaml` `assessment_rules`, facts unchanged. It says that the limits, rate, payload and stall mode were chosen from smoke run 51425270495, which is never published as a result, and that the publisher container had the same limits in both configurations. It does not say that a later test uses this limit or load.
3. `## What Kubernetes, the Linux kernel, .NET and librdkafka say`: P1 to P7 of section 9, each with its source and version.
4. `## Results by repeat`: one table per configuration with the columns of the 1.1 table except client errors and broker maximum, plus the container reason and exit code, and the last sampled `msg_size` in MiB with its `statistics_age_ms`. Below them:
   - Sampled maxima are lower bounds, because the producer samples once per second, so the memory at the kill was not recorded.
   - In C1 repeat 1 the sampled `memory_peak` equals the 512 MiB limit. In C1 repeats 2 to 5 it is below it.
   - The accepted payload comes from the journal's `accepted` records. `msg_size` comes from a statistics report that was 6470 to 7564 ms old at the last sample in C1, so it is lower.
   - In every C1 repeat the journal holds one `prepared` record without an `accepted` record.
5. `## Hypothesis`: H1 with its question, its rule quoted from `expected.yaml`, the endings it reads and its outcome.
6. `## Garbage collection (recorded only)`: every sampled collection count is 0 in all ten repeats, so the heap size and committed bytes of the last collection have no reading and are not zero. The largest sampled `gc_total_memory_bytes` is 40.4 to 40.5 MiB in C0 and 18.5 to 18.6 MiB in C1. `gc_total_available_memory_bytes` is 3072.0 and 384.0 MiB, 75 percent of each limit. Labelled inference: the queued payload was held outside the GC heap, because the accepted payload is far larger than the managed memory sampled. The producer sends one payload array for every message (`src/Parchwell.LoadGen/ProducerSubject/ProducerSubjectRun.cs` lines 98 and 168), so this load makes little managed garbage, and the zero counts do not describe producers in general; "little managed garbage" is inference from those lines.
7. `## Client errors and broker connections (recorded only)`: each C0 repeat recorded one `Local_AllBrokersDown`, and no C1 repeat recorded a client error before its journal ends. The broker maximum per repeat, with its definition from docs/operations/verifier-contract.md. Neither changes the verdict.
8. `## Run validity and evidence`: per-repeat validity and policy state; that the publisher wrote the journal after the producer ended, and that each publisher ended `Completed`, exit code 0; the R5 result and method, with control action 8046292177 as the reason it was checked; the pod JSON and log paths; links to the six artifacts and two job logs; the archive state; that verifier counts are not applicable and absent, not zero (Q3).
9. `## Rehearsals and cleanup`: the two pairs of 1.2, that a rehearsal is never evidence about K03, and that no network policy of the run remained.
10. `## Environment and versions`: 3.2 items 14 to 16, with the node size stated as inferred.
11. `## Mutation acceptance`: both runs, `prove`, decision 8063201964's coverage treatment and A3.
12. `## Not tested`: 3.3.4.
13. `## Sources`.

#### 3.3.3 Numbers and units

A byte value `b` in MiB is `b / 1048576`, computed with `decimal.Decimal`, rounded to one decimal place with `ROUND_HALF_UP` and printed with one decimal. A range is `<lowest> to <highest>` over the repeats named. Lifetimes are `finishedAt` less `startedAt` in whole seconds.

No number appears that is not a candidate value, a pod JSON value, an archive manifest value, a value the generator computes from those, a value of section 1 with its read, or a cited source line. No sentence says which allocation caused a kill, or that the queue is outside the GC heap, without labelling the second as inference and leaving the first out.

#### 3.3.4 Not tested

The section states, in substance, all of `expected.yaml` `verdict.text_must_state` item 4: memory limits other than 4096 and 512 MiB; other payload sizes and rates; a stall caused by broker throttling instead of a network block; a stall present before the first connection; and which thread's allocation caused the kill. Then exactly this text (Q1):

```
The GC heap hard limit and the GC mode are not tested here. The approved expected outcome says that K03-heap and K03-gcmode test them at this item's 512 MiB limit. That is no longer true, and this report departs from it: after this run, one redesigned test of the heap hard limit replaced those two dispatches, and the GC mode is not tested in this batch ([decision](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-8064350959)). The redesigned test has not run, and its limits are not decided. The hypothesis, the decision rules and the verdict are unchanged.
```

### 3.4 Generator `make_results.py`

Python 3 standard library only, run as `python3 -I`. `--inputs DIR` checks everything and writes 2.1 items 1 to 3. `--check --inputs DIR` renders in memory, compares byte for byte with the committed files, prints `PASS check` and exits 0, or names each differing file and exits 1. `--self-test` runs the cases of section 6 and prints `PASS self-test: <n> predicate checks`, or the failing case and exits 1. A failed check prints `FAIL <check>: <reason>`, exits 1 and writes nothing. The generator reads no network. The inputs are not committed.

### 3.5 `receipt.md`

How the pack was produced: this plan revision and its approval; the inputs with hashes and sources; the generator commands with their output; the mutation evidence; the sources read, with date and tool; every typed value that `--check` does not guard; and the unreachable cases of R8.

## 4. Requirements

- R1 Inputs. WHEN the generator runs with `--inputs`, THEN it checks the SHA-256 of the six artifact ZIPs, the two job logs and the fast summary ZIP against section 1, and of `c5-summary-51774360674-1.zip` against the `digest` GitHub lists for that artifact, which the implementer pins as a constant. WHEN a file is missing or a hash differs, THEN it fails naming the file. It also reads, with `git show 01ca65234c1ca382a90d2cb6847747c227fd71ec:<path>`:
  - `scenarios/K03-producer/expected.yaml`, SHA-256 `8b60e07899a23e420d66ab0306fec599b3628fc436614c0cef1b7ea0400bb5c1`;
  - `scenarios/K03-producer/scenario.yaml`, SHA-256 `d588b2c865b74ac6ff5b260e11b8bae642a8d9ba8e5c7a8eb9c581a35af6d442`;
  - `scenarios/profiles/k03-producer.yaml`, SHA-256 `b6cc82b458ad64ef45d58e1130ec4e0eec5ddacd26c9022492d9f312c728a618`;
  - `infra/cluster/aks.tf` line 51, which must hold `loadgen` and `Standard_D4ds_v5`.

  It reads the environment from the job logs with colour escapes stripped. `probe.log`: line 1612 holds `module.eventhubs.azurerm_eventhub_namespace.this[0` and `will be created`, 1615 `capacity` with value 1, 1624 `uksouth`, 1630 `Premium`. `full-C3.log`: the same at 1431, 1434, 1443 and 1449. WHEN a hash or token differs, THEN it fails.
- R2 Validity. The generator fails WHEN any of these is false:
  - each candidate has the header values of 1.1, `memory_limit_mib` 4096 (C0) or 512 (C1), and five repeats numbered 1 to 5, each `complete_valid` with no reasons;
  - each repeat's registered `memory_max` is 4294967296 (C0) or 536870912 (C1), `server_gc` is false, `delivered_in_window` is 0 and `failed_terminals` is empty;
  - each producer-subject pod's name, UID, container reasons and exit codes equal the candidate's `pod` values, and its limits are those of 1.1;
  - each repeat's `policy_confirmed` and `policy_deleted` in `phase-status.json` are true;
  - each archive has `archive_complete` true, no gaps, and the manifest SHA-256 of 1.1;
  - the fast summary has the values of 1.3; the full summary has `commit` `5380f4807ee812489288b753706f4fd773bd42ed`, `suite` `full`, `measurement_complete` true, `break_passed` true and `incomplete_reasons` empty.
- R3 Hypothesis, as `expected.yaml` states it. A repeat is counted when its `status` is `complete_valid`.
  - WHEN fewer than 5 repeats of C0 or of C1 are counted, THEN `inconclusive`.
  - WHEN all 10 are counted and at least one C0 ending is not `queuefull_before_oom`, THEN `control_failed`.
  - WHEN all 10 are counted, every C0 ending is `queuefull_before_oom` and every C1 ending is `oom_before_queuefull`, THEN `holds`.
  - WHEN all 10 are counted, every C0 ending is `queuefull_before_oom` and at least one C1 ending is `queuefull_before_oom`, THEN `contradicted`.
  - Otherwise `inconclusive`.
- R4 Verdict. `holds` gives `confirmed`; `contradicted` gives `contradicted`; `control_failed` gives `untestable`; `inconclusive` gives no verdict.
- R5 Publication manifest. For each repeat the generator builds the compact JSON that `ProducerSubjectPublisher.PublishAsync` writes, with the key order of `ProducerSubjectIdentity.Document` and `PublishAsync`. The identity comes from the candidate, and `journal_bytes` and `journal_sha256` come from the archive manifest's `journal.jsonl` object. It tries `producer_process` in {`ended`, `not_observed`} with `oom_kill_before` and `oom_kill_after` each in {0, 1, null}, and `journal_status` `published`. WHEN exactly one combination has the length and SHA-256 of the archived `manifest.json` and it is `ended`, 0, 0, THEN it publishes those values. Otherwise it fails.
- R6 Outcome. The generator holds the per-repeat table of 1.1 as typed constants. WHEN a recomputed value differs, or H1 is not `holds`, or the verdict is not `confirmed`, THEN it fails naming the value. The literal text of 3.1 and 3.3.1 assumes this outcome.
- R7 README. The generator builds the row from the row at the base commit by the replacements of 3.1. WHEN one of the three replaced texts does not occur exactly once in line 81, THEN it fails. Numbers in the row, the title and the opening come from computed values.
- R8 Unreachable cases, stated in the receipt: a candidate changed after the run that still hashes to its pin; the `prove` output, held from the P1 control action; the job windows, artifact expiry, rehearsal records and cited source lines, recorded from reads; and the journals, which only the private archive holds.
- R9 Mutation inputs. WHEN the implementer starts building, and again before it marks the pull request ready, `input_maps` at `a87244eda8f8b4464d2f721afcc1f73e215c0969` and at `origin/main` differ, THEN it stops (section 12). Basis: decision 8063201964 point 2 and docs/agents/factory-scenarios.md "Evidence pack".
- R10 Pull request. The description follows the template and docs/agents/pull-requests.md rule 7. "Least sure about" lists at least: that the queued payload is outside the GC heap is inference; the sampled maxima understate the memory at the kill; the `producer_process` value was rebuilt by hash, not read from the file; the node size is inferred. The session applies the `verdict` label when it creates the pull request and leaves the merge to Hari.

## 5. Invariants and safety rules

- No expected outcome, scenario file or verdict rule changes. An outcome that differs from R6 is a finding for Hari, never a reason to edit a rule or a value.
- No agent session reads Azure (AGENTS.md hard safety rule 3). No workflow is dispatched by this pull request.
- The published files copy no storage account name, registry name, client ID, tenant ID or subscription ID from a log or manifest (AGENTS.md hard safety rule 7). The verifier container logs are not quoted.
- The results files are the evidence-pack files, written by the committed generator. No other program output is committed.
- ASCII punctuation, metric units, one idea per sentence (AGENTS.md "Writing standards").

## 6. Test map

`--self-test` covers each row. Each case takes this run's values for everything the case does not name.

| Requirement | Case | Expected |
|---|---|---|
| R1 | a synthetic input file whose SHA-256 equals its pin | accepted |
| R1 | the same file with one byte changed | fails, naming the file |
| R1 | the same file missing | fails, naming the file |
| R1 | the environment lines with `capacity` 2 | fails |
| R2 | C1 repeat 2 `status` `invalid` | fails |
| R2 | C1 with four repeats | fails |
| R2 | C1 repeat 1 `memory_max` 536870911, 536870912, 536870913 | fails, accepted, fails |
| R2 | C1 repeat 1 `delivered_in_window` 1 | fails |
| R2 | C1 repeat 1 `failed_terminals` `{"Local_MsgTimedOut": 1}` | fails |
| R2 | C1 repeat 1 pod JSON producer exit code 0, candidate 137 | fails |
| R2 | C0 repeat 5 `policy_deleted` false | fails |
| R2 | C0 archive with one entry in `gaps` | fails |
| R2 | full summary with `break_passed` false | fails |
| R6 | C1 repeat 2 `accepted` 7242, 7243, 7244 | fails, accepted, fails |
| R3 | 5 C0 `queuefull_before_oom`, 5 C1 `oom_before_queuefull` | `holds` |
| R3 | as above, C1 repeat 3 `queuefull_before_oom` | `contradicted` |
| R3 | all 5 C1 `queuefull_before_oom` | `contradicted` |
| R3 | C0 repeat 2 `oom_before_queuefull` | `control_failed` |
| R3 | C0 repeat 2 `neither`, C1 repeat 3 `queuefull_before_oom` | `control_failed` |
| R3 | C1 repeat 4 `managed_oom` | `inconclusive` |
| R3 | C1 repeat 4 `neither` | `inconclusive` |
| R3 | C1 repeat 4 `managed_oom`, C1 repeat 5 `queuefull_before_oom` | `contradicted` |
| R3 | 4 C1 repeats counted, all `oom_before_queuefull` | `inconclusive` |
| R3 | 4 C0 repeats counted, one of them `neither` | `inconclusive` |
| R3 | no repeats | `inconclusive` |
| R4 | `holds`, `contradicted`, `control_failed`, `inconclusive` | `confirmed`, `contradicted`, `untestable`, no verdict |
| R5 | a synthetic manifest built with `ended`, 0, 0 | that one match |
| R5 | a synthetic manifest built with `not_observed`, 0, 0 | fails |
| R5 | a synthetic manifest built with `ended`, 0, 1 | fails |
| R5 | a synthetic manifest whose archived SHA-256 has one digit changed | fails |
| R7 | a row where one replaced text is missing | fails |
| R7 | a row where one replaced text occurs twice | fails |
| 3.3.3 | bytes 536870912, 474677248, 479985664, 0 | `512.0`, `452.7`, `457.8`, `0.0` |
| 3.3.3 | bytes 52428, 52429 (either side of 0.05 MiB) | `0.0`, `0.1` |

On the run's inputs the outcome is H1 `holds`, verdict `confirmed`, and the table of 1.1. No existing test changes, and the plan adds no check to repository code outside the generator. So the standing fixture rule has nothing to apply to.

## 7. Deployment assumptions

None. Every published fact is read from pinned artifacts, `git` objects, cited documentation or, for `prove`, a recorded control action. Statements that go beyond them are labelled inference in 3.3.2.

## 8. Acceptance commands

- A1. `python3 -I docs/operations/evidence/issue-982-k03-producer-verdict/make_results.py --inputs "$IN"`, then `--check --inputs "$IN"`, then `--self-test`. Evidence: exit 0 each, `PASS check`, and `PASS self-test: <n> predicate checks` with n at least 34.
- A2. `python3 -m json.tool results/K03/2026-12-25.json > /dev/null`. Evidence: exit 0.
- A3. `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --base $(git merge-base origin/main HEAD) --head HEAD --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`. Evidence: `not_applicable` with no reasons.
- A4. `git diff --name-only $(git merge-base origin/main HEAD) HEAD` lists exactly the five files of 2.1. `git diff --word-diff=porcelain $(git merge-base origin/main HEAD) HEAD -- README.md` shows one changed line with only the replacements of 3.1.
- A5. The comparison of R9, by a script that imports `c5_runtime` and compares the two maps. Evidence: equal, at both times R9 names.
- A6. `npm run check:docs`. Evidence: no warning in a changed file, or each explained in the pull request.

## 9. Sources

Read on 2026-12-25 with `curl`; no other documentation tool was used. Each quote was checked in the downloaded text.
- P1: Kubernetes, [Resource Management for Pods and Containers](https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/), page SHA-256 `e042d98d9fe3be576ef8240ba8472db7d293c830b6a36ed4048879261ee4359b`: "memory limits are enforced by the kernel with out of memory (OOM) kills. When a container uses more than its memory limit, the kernel may terminate it."; "The OOMKilled reason shows that the container tried to use more memory than its limit."
- P2: Linux [cgroup-v2.rst](https://github.com/torvalds/linux/blob/e1a93c1918306748a44cba93fdb3acc0cbfc2c68/Documentation/admin-guide/cgroup-v2.rst), SHA-256 `0778b37810a75c6b32975413333fdfe328df7ade2c81bd029ea8acf06961d6ad`, lines 1471 to 1475, `memory.peak`: "The max memory usage recorded for the cgroup and its descendants since either the creation of the cgroup or the most recent reset for that FD."
- P3: librdkafka v2.16.0 [CONFIGURATION.md](https://github.com/confluentinc/librdkafka/blob/v2.16.0/CONFIGURATION.md), SHA-256 `b68b3e195018f0b77f32ddf9f2dde9c71642631e963571e5e382255a5d326f89`: line 164, `queue.buffering.max.messages`, default 100000; line 165, `queue.buffering.max.kbytes`, default 1048576, "Maximum total message size sum allowed on the producer queue."; line 192, `message.timeout.ms`, default 300000, "limits the time a produced message waits for successful delivery".
- P4: librdkafka v2.16.0 [rdkafka_int.h](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_int.h), SHA-256 `9c838e16e7ed67e85791c0285e298c9aeaae53005859b1a1d7291c917b705e48`, lines 978 to 1012: `rd_kafka_curr_msgs_add` returns `RD_KAFKA_RESP_ERR__QUEUE_FULL` when the message count or total size would pass its cap.
- P5: librdkafka v2.16.0 [STATISTICS.md](https://github.com/confluentinc/librdkafka/blob/v2.16.0/STATISTICS.md), SHA-256 `a59fa89d915006a205f26e4894ae5962157112776863b8e88782395dc5f516d5`, lines 59 and 60: `msg_cnt`, "Current number of messages in producer queues", and `msg_size`, "Current total size of messages in producer queues".
- P6: .NET, page text: [GC.CollectionCount](https://learn.microsoft.com/en-us/dotnet/api/system.gc.collectioncount), "number of times garbage collection has occurred for the specified generation of objects"; [GC.GetTotalMemory](https://learn.microsoft.com/en-us/dotnet/api/system.gc.gettotalmemory), "heap size, in bytes, excluding fragmentation"; [GCMemoryInfo.HeapSizeBytes](https://learn.microsoft.com/en-us/dotnet/api/system.gcmemoryinfo.heapsizebytes), "The total heap size, in bytes, when the last garbage collection occurred."; [GCMemoryInfo.TotalAvailableMemoryBytes](https://learn.microsoft.com/en-us/dotnet/api/system.gcmemoryinfo.totalavailablememorybytes), in a container "an implementation-defined fraction of the container's size". That 75 percent is the default heap hard limit is from [Runtime configuration options for garbage collection](https://learn.microsoft.com/en-us/dotnet/core/runtime-config/garbage-collector), "In such environments, the default value is 75%."; that the recorded value is that limit is inferred from the match.
- P7: Confluent.Kafka v2.16.0 [ErrorCode.cs](https://github.com/confluentinc/confluent-kafka-dotnet/blob/v2.16.0/src/Confluent.Kafka/ErrorCode.cs): `Local_QueueFull` is "Queue is full" (line 111) and `Local_AllBrokersDown` is "All broker connections are down." (line 96).
- Repository: the reading list, and the run, job and artifact reads of section 1. The implementer reads each source again at its pinned version before citing it.

## 10. Open questions for Hari

1. Q1, the wording that replaces "K03-heap and K03-gcmode test them at this item's 512 MiB limit". `expected.yaml` requires that sentence, and it would now be false. Recommended: the text of 3.3.4, the README tail of 3.1 and 3.2 item 19. `expected.yaml` stays as approved, and the report states its departure from it, because editing an approved expected outcome after its run would weaken the record. Alternative: a separate pull request first corrects that sentence in `expected.yaml`; the report then needs no departure, but the file no longer equals the one the run used.
2. Q2, the README row. Recommended: the row of 3.1, one K03 row with both halves, two labelled verdicts and two report links. Alternative: leave the row unchanged until every K03 dispatch is published or dropped; README.md then leaves 2.1, which needs a revision.
3. Q3, the verifier counts. docs/agents/factory-scenarios.md "Evidence pack" asks every verdict pull request for `ok`, `loss`, `phantom`, `reported_failure`, `duplicate` and `reorder`, and its only named exceptions are single-action probes and traced items. The producer-subject judge gives no such counts, and ADR-024 says that ADR-012's ledger does not apply and that these dispatches publish "endings, memory evidence and the broker count". Recommended: publish the counts as not applicable and absent, never zero, for K03-producer. Alternative: none that this run's evidence supports.

## 11. Deferred work

| Item | On the verdict path? | Why deferral is permitted | Responsible step and stage | Bound and exhaustion action | Completion evidence | Gate it blocks |
|---|---|---|---|---|---|---|
| P1: full-suite run 51774360674 and `prove` | Yes | The run was dispatched before this plan and had not finished | The control session of #911, before building starts | Cap 1, used (decision 8063201964). On a failed, incomplete or `not_equivalent` result: hand off to Hari (docs/operations/verifier-mutation.md "Full-suite check before publication" steps 3 and 4) | A `## Control action` with the conclusion, the summary artifact's ID and ZIP SHA-256, the summary fields of R2, and `prove` `equivalent` | Building this pull request |
| The redesigned heap-limit test | No | #911 decision 8064350959 point 6: this verdict does not wait for it | The control session of #911, under its own plan and approval | Set by that plan | That plan's own evidence | None here |
| docs/blueprint.md line 750 and ADR-024 still describe K03-heap and K03-gcmode as dispatches that run, and the published consumer report says that K03's later dispatches test the GC settings | No | The consumer report may not change under criterion 10. The design documents are Hari's, and the redesigned test changes them anyway | The control session of #911, with the redesigned test's plan | None needed | Hari's merge, or his decision to leave the texts | None here |

## 12. Stop rule

The implementer does not start until P1 is recorded. It stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it would need to change a contract, a requirement or the scope; when R1, R2, R5, R6 or R7 fails; when R9 finds a difference; when a source of section 9 no longer says what this plan quotes; or when `main` has changed `scenarios/K03-producer/`, `results/K03/` or README.md line 81 since the base commit.

## 13. Plan-check answers

(a) None. Ten repeats, ten pinned inputs, eighteen manifest combinations per repeat and fixed self-test cases. No run is dispatched.

(b) Stricter: R2 and R6 fail on any other outcome, because the pinned text assumes this one. R5 is stricter than the judge, which accepts `not_observed`; control action 8046292177 asks for the check. R3 tests `control_failed` before `contradicted`; the two rules cannot both hold, because `contradicted` needs every C0 ending to be `queuefull_before_oom`. Broader: nothing. The README row is part of publication (run plan section 11, "report, results JSON, README row").

(c) The run's artifacts and logs, read and hashed in 1.1; the full-suite summary and `prove` (P1, pending). R5 depends on `ProducerSubjectPublisher.cs` and `ProducerSubjectIdentity.cs`, checked against the archived hashes of all ten repeats.

(d) Routes, at `5380f480`:
- `.NET verification` (`.github/workflows/dotnet-verification.yml`): `scripts/docs-skip-gate.py` `is_allowlisted_doc` admits only root docs and `docs/**.md`, so `results/*.json` and a `.py` file make every test run. No file under `tests/`, `scripts/`, `src/`, `infra/`, `charts/` or `.github/` reads `results/K03` (`git grep -l 'results/K03'` over them finds none). Gates G2 to G5 judge tests and build files (docs/agents/factory-merge-autonomy.md, the gate table), and the pull request changes neither. Pull request 980 had the same file classes and merged; G5 is newer (pull request 1019) and reads only `tests/`.
- `Codex review gate` is a required check whose result follows a review, which is a judgement.
- `Lifecycle verification` judges `infra/`, which does not change.
- Mutation acceptance: no mutation input changes (A3), and R9 holds the cover of run 51670288554.
- The full-suite check: decision 8063201964 settles the commit. Its acceptance is P1.
- Hari's merge is a judgement, not a route.

(e) R1: downloaded bytes against constants of this plan, except the full-suite ZIP, whose pin is GitHub's digest. R2: candidate, pod, status and archive values against constants of this plan, and the candidate against the pod JSON, which the workflow wrote separately. R3 and R4: endings against rules fixed from `expected.yaml`, whose hash R1 checks. R5: the archived hash, which the archive step computed, against a document built from source code order; the accepted combination is a constant. R6: constants of this plan. R7: constants of 3.1 against the row at the base commit. No check takes its rule or expected value from the data it judges.

(f) `none`: no rule text moves.

## 14. Size estimate

Estimate, dated 2026-12-25, from pull request 980 (5 files; 782 generator lines, 5345 JSON lines, 227 report lines, 65 receipt lines) and the candidates' pretty-printed size (393 and 373 lines, computed): about 700 generator lines, 2000 JSON lines, 200 report lines, 60 receipt lines and 1 README line, in 5 files.

## Reading list

```reading-list
base 5380f4807ee812489288b753706f4fd773bd42ed
change results/K03/2026-12-25.json
change results/K03/2026-12-25.md
change README.md
change docs/operations/evidence/issue-982-k03-producer-verdict/make_results.py
change docs/operations/evidence/issue-982-k03-producer-verdict/receipt.md
section README.md line 81
section AGENTS.md heading Verdict integrity
section scenarios/K03-producer/expected.yaml lines 1-116
section scenarios/K03-producer/scenario.yaml lines 1-29
section scenarios/profiles/k03-producer.yaml lines 1-19
section docs/operations/verifier-contract.md heading Producer-subject judgement
section docs/operations/k03-producer-subject.md heading Journal
section docs/operations/k03-producer-subject.md heading Publisher
section docs/operations/k03-producer-run.md heading Policy cleanup
section docs/operations/rehearsal.md lines 110-128
section src/Parchwell.LoadGen/ProducerSubject/ProducerSubjectPublisher.cs lines 14-45
section src/Parchwell.LoadGen/ProducerSubject/ProducerSubjectIdentity.cs lines 1-38
section src/Parchwell.LoadGen/ProducerSubject/ProducerSubjectOptions.cs lines 17-55
section src/Parchwell.LoadGen/ProducerSubject/ProducerSubjectRun.cs lines 95-170
section .github/workflows/scenario.yml lines 1-40
section docs/adr/ADR-024.md lines 1-49
section docs/adr/ADR-019.md lines 25-40
section docs/blueprint.md line 750
section infra/cluster/aks.tf lines 43-56
section docs/agents/factory-scenarios.md heading Evidence pack
section docs/agents/factory-control.md heading Plan approval
section docs/agents/factory-merge-autonomy.md heading Merge autonomy
section docs/agents/pull-requests.md heading Rules
section docs/operations/verifier-mutation.md heading Full-suite check before publication
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol input_maps
section scripts/docs-skip-gate.py symbol is_allowlisted_doc
section .github/workflows/dotnet-verification.yml lines 1-40
section docs/operations/evidence/issue-946-k03-verdict/make_results.py lines 1-140
section docs/operations/evidence/issue-946-k03-verdict/receipt.md lines 1-65
section results/K03/2026-12-22.md lines 1-60
section results/K03/2026-12-22.json lines 1-40
section tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json lines 1-10
```

Read outside the block, because it is not on `main`: `items/982/plan-k03-producer-run.md` at `ad5b12c0e5b5a9e0e41905d59ac8232b1a2d6df0` (sections 1.1, 3E, 9 and 11).
