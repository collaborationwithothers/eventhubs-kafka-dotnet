Revision: 2

Changes since revision 1 (`379a3a0a38c86d74c8738e142689585486d09fab`), applying [plan check 7952982055](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/946#issuecomment-7952982055):
- Finding 4 (`apply in revision`): section 12, P2, gains its exhaustion action, with the check's literal text.
- Finding 5 (`apply in revision`): section 1 gains the `Outcome read from the issue:` paragraph, with the check's literal text.
- Non-blocking finding: the two plan files the check names are not on `main`, so the reading-list block, which reads every file at the base commit, cannot hold them; a paragraph after the block names them with their commits and the places cited.
None of these is design-changing under docs/agents/factory-planning.md step 1: each changes no gate, contract, requirement, scope, policy value or verdict rule, and adds, removes or answers no open question, as the check states for findings 4 and 5. So check 7952982055 still counts for this revision. Its two `apply in implementation` P2s (P2-A and P2-B) apply in implementation as that check gives them. Findings 1 to 3 are Q1 to Q3, open for Hari.

# k03-verdict: K03-consumer evidence pack and proposed verdict for scenario.yml run 51026268123

This plan covers one pull request, `k03-verdict`, labelled `verdict`. It publishes the K03-consumer evidence pack for `scenario.yml` run 51026268123 and proposes the verdict `confirmed`, which the approved decision rules of `scenarios/K03/expected.yaml` give for that run. The verdict, the published wording and the merge are Hari's (AGENTS.md "Verdict integrity"); this plan pins what the pull request must compute and say, and decides nothing that the authorities leave open.

Base commit: `main` at `fd1084d1623f31835d7d8e13dc4f641b7911d38f`. Every repository citation is read at the base commit unless another ref is named. "Run plan" means `items/946/plan-k03-run.md` revision 3 at `e31f98ba2479d5fb13921a86472429ca0f617771` on branch `claude/946-plan`. "K02 precedent" means pull request 945, merged as `f8429459ebc10406601659f03ba65e60ffc581e0`, whose files under `docs/operations/evidence/issue-922-k02-verdict/` are on `main`, and its plan `items/922/plan-k02-verdict.md` revision 2 on branch `claude/922-plan`. "C04 precedent" means `results/C04/2026-12-06.md` and its route on issue 782 for messages marked done without being processed.

## 1. Goal and authority

Goal. After the pull request merges, `results/K03/2026-12-22.json` and `results/K03/2026-12-22.md` hold the K03-consumer evidence pack under docs/agents/factory-scenarios.md "Evidence pack", the README.md K03 row links the report with the proposed verdict, and every value in them is recomputed from pinned run artifacts by a committed script that `--check` reproduces byte for byte.

Outcome read from the issue: the body of #946 has neither an Outcome nor an Acceptance criteria heading, so it is all context (docs/agents/factory.md "Item lifecycle" step 3). This plan reads from it, with #911 decision 7680682399 point 1 as adopted by #946 decision 7882658832 and #946 decision 7952368404 point 2, this outcome: one verdict-labelled pull request that publishes the K03-consumer evidence pack and proposed verdict for scenario.yml run 51026268123, with the verdict, the published wording and the merge left to Hari.

What exists. Run [51026268123](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/51026268123) of `.github/workflows/scenario.yml`, input `scenario` `K03`, on `main` at `98de1552251e51ebf25544ce02df58135b6c0de8`, attempt 1, event `workflow_dispatch`, concluded `success` (created 2026-12-22T09:48:21Z, updated 2026-12-22T12:57:51Z; read by this session through `GET actions/runs/51026268123` on 2026-12-22). Its six artifacts, read through `GET actions/runs/51026268123/artifacts` and downloaded through `GET actions/artifacts/<id>/zip` on 2026-12-22, each with the SHA-256 of the downloaded ZIP equal to the `digest` GitHub lists (6 of 6, compared by script), all expiring 2027-03-22T09:48:22Z:

| Artifact ID | Name | SHA-256 of the ZIP |
|---|---|---|
| 17539217180 | `k03-C0-candidate-51026268123-1` | `baea953b78c297f99657dd41be72dc685d3e16f84f7f9d2d5e726e1e78049ace` |
| 17545804288 | `k03-C1-candidate-51026268123-1` | `dcb01ad234f3db5f0bf188021b6252e97ae95c1e9fb157720065873ec65ead7e` |
| 17542060369 | `k03-C0-archive-51026268123-1` | `21af0070a89e74b655878420770f172b68f793fc1c6a764b279abee37f032710` |
| 17547942871 | `k03-C1-archive-51026268123-1` | `9031d7b1d320f897ac4c4d3b45f3b8d6e351e3250318dd6cb92f9bff2878b5b7` |
| 17538962499 | `k03-C0-pods-51026268123-1` | `dcbbc75968df77d3ec0305ba8731bec55e75e7fe879c1e9441240f29ff919bdd` |
| 17546443054 | `k03-C1-pods-51026268123-1` | `e403d750c221aefd7a1d70773e8ccb9ed442ba68393a21a6420f9dcb43496276` |

Its two job logs, read through `GET actions/jobs/<id>/logs` on 2026-12-22: job 157538587242 `probe` (phase C0, 2026-12-22T10:08:26Z to 11:26:12Z), SHA-256 `34a4b0e7668f6ae09a6fd51e7d3f8e45b6c2be9e1cdb44d8ebed0cad6ed92fdc`; job 157604063442 `full-C3` (phase C1; `scenario.yml` line 548 sets `PARCHWELL_PHASE` `C1` for K03 in that job; 2026-12-22T11:46:16Z to 12:57:51Z), SHA-256 `69c79cba7e4d91ce3c60f8fe69cecca9b74e302d4aa71c0e4256c7f72fa4dd66`.

What the artifacts hold, read by this session's script from the ZIPs on 2026-12-22:
- Both candidates: `status` `complete_valid`, `gate` null, `synthetic` true, `source_commit` `98de1552...`, `run_id` `k03-51026268123-1`, five repeats each with `status` and `consumer.status` `complete_valid`, `versions` equal across C0 and C1 (`confluent_kafka` `2.16.0+56ef87df3402861f0dc72ef921fcfac702ae1f16`, `librdkafka` `2.16.0`, `dotnet` `10.0.13`). Every repeat has `ok` 1800 and `loss`, `phantom`, `reported_failure` and `duplicate` 0.
- Both archive manifests: `archive_complete` true, `gaps` empty; manifest SHA-256 `9ac1747b83ee3cecaa8be891e7781ab3542daa1736849141e6659200ea1ee799` (C0) and `d557e1301ae17a7233ed9649da71a7d6073a2f56e7ba74acc7f74231cd7da26e` (C1). In C1 each subject's `native_monitoring_index` object is `missing` with `gap_code` `subject_oom_killed` and `required` false, so run plan D5 held.
- Pods: every consumer pod ran on node `aks-workload-29100019-vmss000022`. Every C0 member and every C1 witness ended phase `Succeeded`, reason `Completed`, exit code 0, with limits `cpu` `1500m` and `memory` `4Gi`. Every C1 subject ended phase `Failed`, container reason `OOMKilled`, exit code 137, `restartCount` 0, with limits `cpu` `1500m` and `memory` `192Mi`, 60, 55, 61, 53 and 53 s after its container started (`finishedAt` less `startedAt`). The 20 consumer container logs are empty files (0 bytes).
- The `k03` key of each repeat (docs/operations/verifier-contract.md line 128) holds the values 3.3.3 and section 6 list.

The mutation gates of this publication:
- Acceptance: `verifier-c5-mutation.yml` run [51015676009](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/51015676009), `suite: fast`, on `98de1552`, concluded `success`; artifact 17533475899 `c5-summary-51015676009-1`, ZIP SHA-256 `4bdc6890526d2595d43add3800c4a262a9f6cd021358d9d9a4ca842f649aeb7a` (equal to GitHub's digest), `summary.json`: `commit` `98de1552...`, `suite` `fast`, `measurement_complete` true, `break_passed` true, `incomplete_reasons` empty, 12620 of 16095 (read by this session on 2026-12-22).
- Full-suite check: run [51067286155](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/51067286155), `suite: full`, on `fd1084d1`, dispatched under decision 7952368404 point 1 ([control action 7952385529](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/946#issuecomment-7952385529)). It was `in_progress` when this session read it on 2026-12-22 (`GET actions/workflows/verifier-c5-mutation.yml/runs`). Its result and `prove` are prerequisite P1 (section 12).
- `git diff --name-only 98de1552 fd1084d1` lists 10 paths, none under `src/`, `tests/`, `scenarios/`, `infra/`, `charts/` or `.github/workflows/` (run by this session on 2026-12-22). So the verifier, the scenario files and the workflow that produced the run are unchanged between the run head and the base commit.

`scenarios/K03/expected.yaml` has SHA-256 `403f66ad1b7658c701aea748650473c137f9860e65cf2d1af24ff29e14f68eb0` at both `98de1552` and `fd1084d1`. It equals the hash of run plan 3B.1's block with each `<C1>` replaced by `192` (computed by script on 2026-12-22), which approval 7895222114 amendments 1 and 3 approve. `scenarios/K03/scenario.yaml` has SHA-256 `a2d38ca828e6ed56e130475d5faa6b162c91aac555c8c29da3826de2c34adac5` and `scenarios/profiles/k03-consumer.yaml` `485e07ac9d0f31de58ff98adf03e4a2d88a3e657d32c1c9c532008522d53635d`, equal at both commits.

What does not exist yet: `results/K03/`, the evidence folder of 2.1, and a K03 README row other than "Unpublished." (README.md line 81).

A finding the run plan did not foresee. The verifier counts 113 messages in C1 as `committed_never_processed`: 39, 36 and 38 in repeats 1 to 3, and 0 in repeats 4 and 5. C0 has 0 in every repeat. `scenarios/K03/expected.yaml` `committed_never_processed` (lines 100 to 107) makes this a finding "reported on its own line, with the partitions concerned". The candidates hold no per-partition list (the verifier's count is `src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/ConsumerJudgement.cs` lines 134 to 146, which keep only the total). [Control action 7952327706](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/946#issuecomment-7952327706) does not mention it. How the partitions are obtained is Q1.

Authority, in creation order (catch-up of #946 with parent #911 on 2026-12-22: `python3 scripts/issue-context.py catchup --issue 946 --role planning`, exit 0, `complete` true, 68 comments listed, 9 on #911 and 59 on #946, counted by script; `python3 scripts/decision-log.py --issue 946 --issue 911`, exit 0):
- The issue body of #946 (updated 2026-12-22T13:17:55Z): split entry 3 of #911; "The expected outcome, hypotheses, decision rules, verdict, every dispatch not already decided, spend and every protected-path merge are Hari's."
- [#946 decision 7882658832](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/946#issuecomment-7882658832), adopting nine #911 decisions as written there. For this plan: [7680682399](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680682399) point 1 ("entries 8 to 13, one verdict pull request per dispatch"), point 3 (the `ready-for-agent` label on #911 is the item approval for every child) and point 4 (verdicts and protected-path merges stay with Hari; Claude Code implements); [7680406943](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680406943) point 1 (K03 runs four dispatches) and point 2 ("the parts not tested are published as not tested"); [7680537128](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680537128) point 3 (K03's untested list).
- [#946 approval 7891030128](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/946#issuecomment-7891030128), thumbs-up from `haripraghash` (decision log): Q5, "the published K03 report states that `outside_gc_bytes` sets a cgroup reading taken at the row's time against a GC committed figure from the last collection before it ... That is report wording, not `expected.yaml` content"; Q7 item 6, "before publication, 1 `verifier-c5-mutation.yml` run with `suite: full`, then `prove`". Run plan section 12 lists "The K03-consumer verdict pull request" as deferred work: responsible, the control session of #911; completion evidence, "Hari's merge of the verdict pull request"; gate it blocks, publication. It also lists a blueprint section 13 row as optional (Q3).
- [#946 approval 7895222114](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/946#issuecomment-7895222114), thumbs-up from `haripraghash` (decision log), replacing the unconfirmed approval 7895199537: C1 is 192 MiB; `expected.yaml` uses 192 and H1 counts an OOM ending only when `processed_rows` is at least 1; D3 accepted by name ("if a C1 subject is not killed, or is killed before consuming, the result is `untestable`"); the runs, including "1 `verifier-c5-mutation.yml` run with `suite: full` before publication".
- [#946 decision 7943352041](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/946#issuecomment-7943352041): the K03 acceptance run (51015676009 above), then the rehearsal and the scenario run on one `main` commit.
- [#946 decision 7952368404](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/946#issuecomment-7952368404): point 1, the full-suite check runs on the current `main` commit "and is treated as covering the K03 acceptance commit `98de1552`", cap 1, "followed by `prove` with the committed list"; point 2, a planning session for the K03 verdict pull request for run 51026268123; point 3, "The verdict, the published wording and the merge remain Hari's."
- Decisions 7884381404, 7894102036, 7921457601, 7939705182, 7940471700 and 7940493373 and approval 7883126091 bear on earlier pull requests and runs, not on this one.
- No `## Control action` on #946 or #911 carries an `Engineering choice`, `Check cap extension` or `Plan approval` line (the catch-up's candidate list, 2026-12-22).

Evidence, not authority: [control action 7952327706](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/946#issuecomment-7952327706) (the run's completion, cleanup and the control session's reading, H1 and H2 hold); [control action 7952385529](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/946#issuecomment-7952385529) (the full-suite dispatch, and this planning session's start). Every value in control action 7952327706's table equals this session's recomputation from the candidates, rounded half up to whole MiB (checked by script on 2026-12-22); R5 makes the generator repeat that check. The K02 and C04 precedents are format examples; nothing in them binds this plan beyond what this plan pins.

Approval route. This plan is reserved to Hari (docs/agents/factory-control.md "Plan approval", reserved items 2 and 3): its pull request is labelled `verdict` and changes `results/` and README.md, which are protected. It names no workflow run (the full-suite run is already dispatched under decision 7952368404). Its approval needs no thumbs-up (docs/agents/factory.md "Item lifecycle" step 3: no run of a workflow with a `parchwell-scenarios` job is named). Q1 (A) asks Hari to read the private archive by hand; that is not a workflow run.

## 2. Scope

### 2.1 Files allowed to change

One pull request, `k03-verdict`, labelled `verdict`, from branch `claude/946-k03-verdict`, built on `main` at or after the base commit:
1. `results/K03/2026-12-22.json` (new): 3.2.
2. `results/K03/2026-12-22.md` (new): 3.3.
3. `README.md`: line 81, the K03 row, and nothing else: 3.1. Under Q2 (B), README.md does not change.
4. `docs/operations/evidence/issue-946-k03-verdict/make_results.py` (new): the generator, 3.5.
5. `docs/operations/evidence/issue-946-k03-verdict/receipt.md` (new): 3.6.

The date `2026-12-22` is the UTC date of the run's creation (`2026-12-22T09:48:21Z`), so the file name does not depend on the day the pull request is built. The later K03 dispatches publish their own files under `results/K03/` with their own run dates.

### 2.2 Paths that must not change

Everything else, in particular `scenarios/K03/expected.yaml`, `scenarios/K03/scenario.yaml` and `scenarios/profiles/k03-consumer.yaml` (AGENTS.md "Verdict integrity"), every file under `src/`, `tests/`, `infra/`, `charts/`, `.github/`, `scripts/`, `docs/adr/`, `docs/blueprint.md` (Q3), every other README row and every other file under `results/`.

## 3. External contracts

### 3.1 README.md line 81

Under Q2 (A), recommended, the row becomes exactly this line (one line in the file):

```
| K03 | Native memory and pod limits | Consumer: at a 192 MiB memory limit, a consumer with a backlog of 300000-byte messages, processing one at a time with a 200 ms delay, was killed for memory (`OOMKilled`, exit code 137) in all five repeats, 53 to 61 s after it started and after processing 138 to 143 messages, and recorded no consumer error before the kill; at the chart's 4096 MiB it completed in all five. Its cgroup memory use less the GC's committed bytes was 82.5 to 136.1 MiB at 192 MiB and 129.7 to 139.4 MiB at 4096 MiB; that figure also counts page cache, kernel data and socket buffers, so it is not librdkafka's memory alone. In three of the five repeats at 192 MiB, 36 to 39 messages were marked done without being processed. Only the subject's limit was lowered; the witness kept 4096 MiB, and no other limit was tested. The producer, GC heap hard limit and GC mode dispatches are unpublished. Five repeats each; synthetic workload. | consumer: confirmed | [Report](results/K03/2026-12-22.md) |
```

The generator writes it, with every number computed as in 3.3.3. Every other line of README.md is unchanged. Under Q2 (B) the generator writes no README line and `--check` does not compare README.md.

### 3.2 `results/K03/2026-12-22.json`

UTF-8, `json.dumps(..., indent=2, ensure_ascii=True)` plus one final newline, keys in the order below. Two top-level keys, `publication` then `candidates`, as the K02 precedent (`results/K02/2026-12-18.json`).

`candidates`: `C0` and `C1`, each the candidate JSON from its candidate ZIP, unchanged as a JSON value.

`publication`, keys in this order:
1. `item`: `"K03"`; `dispatch`: `"consumer"`; `workload`: `"synthetic"`.
2. `run`: `workflow_run_id` 51026268123, `attempt` 1, `event` `"workflow_dispatch"`, `ref` `"main"`, `head_sha` `"98de1552251e51ebf25544ce02df58135b6c0de8"`, `created_at` `"2026-12-22T09:48:21Z"`, `conclusion` `"success"`, `run_id` `"k03-51026268123-1"`.
3. `expected_outcome`: `path` `"scenarios/K03/expected.yaml"`, `sha256` the value of section 1. `scenario_definition`: `path` `"scenarios/K03/scenario.yaml"`, `sha256` the value of section 1. `profile`: `path` `"scenarios/profiles/k03-consumer.yaml"`, `sha256` the value of section 1.
4. `proposed_verdict`: the value of R4 (`"confirmed"` for this run). `rule`: `"scenarios/K03/expected.yaml verdict.confirmed_when: H1 holds and H2 holds."` when the verdict is `confirmed`; for any other outcome the generator fails (R7).
5. `hypotheses`: `H1_subject_oom_killed` and `H2_no_client_error_before_kill`, each one of `holds`, `contradicted`, `inconclusive`, `not_tested`, from R3.
6. `k03`: `C0` and `C1`, each a list of five objects `{ "repeat": n, "subject": ..., "witness": ... }` copying the candidate's `repeats[n-1].consumer.k03` members unchanged.
7. `k03_mib`: `C0` and `C1`, per repeat and member, `memory_current_max`, `memory_peak_max`, `gc_committed_bytes_max`, `gc_heap_size_bytes_max`, `gc_total_memory_bytes_max`, `outside_gc_bytes` and `gc_total_available_memory_bytes`, each the string of 3.3.3 (MiB, one decimal), or null where the candidate value is null.
8. `subject_container`: `C0` and `C1`, per repeat, from the subject's pod JSON: `phase`, `reason`, `exit_code`, `started_at`, `finished_at`, `lifetime_seconds` (`finishedAt` less `startedAt`, an integer), `memory_limit` and `cpu_limit` (the container's `resources.limits`).
9. `recorded_only`: `outside_gc_heap`, `memory_events`, `gc_settings`, `witness_errors` and `processed_again`, each per configuration and repeat as `expected.yaml` `configurations.both` (lines 82 to 112) lists their values.
10. `committed_never_processed`: `mode` `"finding"`, `separate_line` true, `present` (R3.3), `per_repeat` (per configuration, per repeat, `consumer.counts.committed_never_processed`), `partitions` (Q1: under (A), per C1 repeat with a non-zero count, an object of partition number, as a decimal string, to count, from the constants of R8, and `source` the URL of the control action that records them; under (B), the string `"not extracted"`).
11. `validity`: per configuration, `candidate_status`, `gate`, and per repeat `status`, `consumer_status`, `reasons`, `consumer_reasons`, and the pods artifact path of each member's pod JSON and log.
12. `producer_counts`: per configuration, per repeat, `ok`, `loss`, `phantom`, `reported_failure`, `duplicate`, `reorder` from `repeats[n-1].counts`.
13. `broker_connection_counts`: per configuration, per repeat, the candidate's `broker_count` without `client_id`; plus `consumer_members`: `"not captured"`.
14. `archives`: per configuration, `archive_complete`, `gaps`, the count of `objects`, the manifest's SHA-256, and `subject_native_monitoring_index`: per repeat, the subject index object's `state` and `gap_code`.
15. `environment`: `namespace_sku` `"Premium"`, `processing_units` 1, `region` `"uksouth"`, each read from the job log lines of R1.3; `node_size` `"Standard_D4ds_v5"` with `node_size_source` `"inferred from infra/cluster/aks.tf line 44 (the workload pool) at the run head; not captured by the run"`; `nodes_by_configuration` from the pods artifacts.
16. `versions`: the candidates' `versions`, which must be equal across C0 and C1.
17. `timings`: per configuration, the candidate's `timings`, and the two job windows of section 1.
18. `mutation_acceptance`: `fast` (run 51015676009, commit, `suite`, `measurement_complete`, `break_passed`, numerator, denominator, summary ZIP SHA-256), `full_suite` (run 51067286155, the same fields from its summary, and `prove` `"equivalent"` with `source` the URL of the control action of P1) and `coverage_decision` (the URL of decision 7952368404, which treats the full-suite run on `fd1084d1` as covering `98de1552`), and `relevance_check`, the output of acceptance command A3 as the implementer ran it (held as a typed value, as the K02 precedent's `MUTATION_RELEVANCE`).
19. `inputs`: one entry per pinned input of R1.1, `name`, `source`, `sha256`.

### 3.3 `results/K03/2026-12-22.md`

#### 3.3.1 Opening

The first line is exactly:

```
# K03 consumer: at a 192 MiB memory limit the consumer was killed for memory in every repeat, with no consumer error before the kill; at 4096 MiB it completed
```

Then one empty line and exactly this paragraph (three sentences, docs/agents/factory-scenarios.md "Evidence pack" and AGENTS.md "Writing standards"), with the numbers computed as in 3.3.3:

```
In run 51026268123 on Event Hubs Premium, a consumer with a backlog of 300000-byte messages, processing one at a time with a 200 ms delay, was killed for memory (`OOMKilled`, exit code 137) in all five repeats at a 192 MiB memory limit after processing 138 to 143 messages, completed in all five at 4096 MiB, and recorded no consumer error before any kill, so the proposed verdict is `confirmed`. Its cgroup memory use less the GC's committed bytes was 82.5 to 136.1 MiB at 192 MiB and 129.7 to 139.4 MiB at 4096 MiB, a figure that also counts page cache, kernel data and socket buffers, so that librdkafka's consumer queue accounts for it is inference. Only the subject's limit was lowered, with the witness kept at 4096 MiB; an OOM kill does not show which allocation caused it, and the workload is synthetic.
```

Then one empty line and `Proposed verdict: \`confirmed\`.` on its own line.

#### 3.3.2 Sections, in this order

1. `## In plain words`: what was run and what it shows, with no number that the tables below do not hold.
2. `## What was tested`: the configurations (C0: subject 4096 MiB; C1: subject 192 MiB; witness 4096 MiB in both; every member 1500 millicores), the load (20 messages per second for 90 s, 1800 messages of 300000 bytes), the processing (one message at a time, 200 ms delay), the 480000 ms window and 30000 ms completion deadline as policy values, the 1000 ms resource interval (`scenarios/K03/scenario.yaml` lines 37 and 40), and the five repeats per configuration, from `scenarios/K03/expected.yaml` `assessment_rules`.
3. `## What Kubernetes, the Linux kernel, .NET and librdkafka say`: the statements of section 9, each with its source and pinned version.
4. `## Results by repeat`: one table per configuration, one row per repeat, with for each member: ending, processed rows, consumer error rows, `memory_max` in MiB, `gc_total_available_memory_bytes` in MiB, and `memory_current_max`, `memory_peak_max`, `gc_committed_bytes_max`, `gc_heap_size_bytes_max`, `gc_total_memory_bytes_max` and `outside_gc_bytes` in MiB (3.3.3), and `memory.events` `max`, `oom` and `oom_kill` of the last row; for the C1 subject also its container reason, exit code and lifetime in seconds.
5. `## Hypotheses`: H1 and H2, each with its question, its rule as `expected.yaml` states it, the values it reads, and its outcome.
6. `## Memory outside the GC heap (recorded only)`: the `outside_gc_bytes` definition from `expected.yaml` `assessment_rules.outside_gc_heap` and docs/operations/verifier-contract.md line 128; the approval 7891030128 Q5 statement, in substance, that `outside_gc_bytes` sets a cgroup reading taken at the row's time against a GC committed figure from the last collection before it; the C1 repeat 4 values (82.5 MiB outside, 108.1 MiB committed) stated beside the other four repeats with no cause given; and the statement that each C1 subject's last sampled `memory_peak_max` (189.2 to 191.2 MiB) is below its 192 MiB limit and its last `memory.events` counts are 0, so the kill came after the last 1000 ms sample and the sampled maxima understate the memory at the kill.
7. `## Recorded only`: `memory_events`, `gc_settings` (`server_gc` false for every member; `gc_total_available_memory_bytes` 144.0 MiB for the C1 subject, which is 75 percent of 192 MiB, and 3072.0 MiB for every 4096 MiB member, which is 75 percent of 4096 MiB, as P3 documents for a container), `witness_errors`, `processed_again` (C1 18, 11, 18, 9 and 6; C0 0), each from the candidates.
8. `## Messages marked done without being processed`: R3.3, with the counts per repeat, the partitions under Q1, the expected-outcome text of `expected.yaml` lines 104 to 107 quoted, that it does not change the verdict, and, labelled inference, that the client's documented reset rule (P5, `auto.offset.reset`) applied to a partition with no committed offset when the subject was killed is a likely cause, as in C01's and C04's published results; the run does not record the reset.
9. `## Producer side, run timestamps and broker connections`: the producer counts per repeat, including `reorder` (C0 1, 0, 0, 3, 0; C1 0, 0, 0, 0, 3); that broker connection counts are the load generator producer's only and lower bounds; that consumer broker counts are not captured.
10. `## Run validity and evidence`: per repeat validity; links to the six artifacts and two job logs of section 1, by URL; each member's pod JSON and log path inside the pods artifact; that the 20 consumer container logs are empty files and the exit outcomes come from the pod JSON; that the archive records each C1 subject's native-monitoring index as `missing` with `subject_oom_killed`, not required.
11. `## Environment and versions`: the values of 3.2 items 15 and 16, with the node size stated as inferred, not captured.
12. `## Mutation acceptance`: the fast and full-suite runs, the `prove` result with its source comment, decision 7952368404's coverage treatment, and the relevance check.
13. `## Not tested`: the K03 note's untested list as it bears on this dispatch (docs/blueprint.md line 750): memory limits other than 4096 and 192 MiB; consumer prefetch settings other than the baseline; payload sizes and rates other than this load; GC settings on the consumer (the GC heap hard limit and GC mode are tested by K03's later dispatches on the producer subject); which thread's allocation caused an OOM kill; and a limited witness or group (only the subject's limit was lowered).
14. `## Sources`.

#### 3.3.3 Required statements, numbers and units

The report states each item of `expected.yaml` `verdict.text_must_state` (lines 129 to 148 at the base commit) in substance, each in one place, with the item's facts unchanged: the subject limits, the OOM ending, the outside-GC-heap definition, the load and the window policy; that an OOM ending shows the kernel killed the container, not which allocation caused it, that librdkafka's queue being outside the GC heap is inference, and that `outside_gc_bytes` also counts page cache, kernel data structures and socket buffers; that only 4096 and 192 MiB are tested on the subject and the witness keeps 4096 MiB; the synthetic workload with 300000-byte payloads at one rate, and that other payload sizes and rates and other consumer prefetch settings are not tested; that the members run workstation GC with no GC setting and the GC heap hard limit and GC mode are tested by K03's later dispatches on the producer subject.

MiB: a byte value `b` is written in MiB as `b / 1048576`, computed with `decimal.Decimal` from the integer and rounded to one decimal place with `ROUND_HALF_UP`, printed with one decimal. A range is the lowest and highest such value over the repeats named, written `<low> to <high> MiB`. Processed rows, lifetimes and counts are integers; a range of them is `<low> to <high>`. For this run: C1 subject `outside_gc_bytes` 134.1, 135.7, 136.1, 82.5 and 135.2 (range `82.5 to 136.1`); C0 subject 139.4, 138.9, 129.7, 138.6 and 136.7 (range `129.7 to 139.4`); C1 subject `memory_peak_max` 189.2, 191.0, 191.2, 190.8 and 190.8; C1 subject processed rows 138, 140, 139, 143 and 142 (range `138 to 143`); C1 subject lifetimes 60, 55, 61, 53 and 53 s (range `53 to 61`); C1 `committed_never_processed` 39, 36, 38, 0 and 0 (the non-zero range `36 to 39`, in `three` repeats, written as a word for counts up to ten).

Words: no number that is not a candidate value, a pod JSON value, a value computed from those by the generator, a pinned source line, or a value of section 1 with its read (AGENTS.md hard safety rule 11). No sentence says which allocation caused a kill, or that librdkafka's queue is outside the GC heap, without labelling it inference.

### 3.4 Partition rows for messages marked done without being processed (Q1)

Under Q1 (A), recommended, as the C04 precedent ([decision 7456358983](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/782#issuecomment-7456358983) point 1 and [control action 7456994684](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/782#issuecomment-7456994684)):
1. Hari downloads by hand, from the private run-evidence archive, the 18 objects listed below: per C1 repeat 1 to 3, every consumer record (2), registration (2) and completion (1), and the verifier `result.json` (1). Each name, byte count and SHA-256 is copied by this session's script from the pinned C1 archive manifest (`archive-manifest.json` in artifact `k03-C1-archive-51026268123-1`, manifest SHA-256 of section 1); every object has `state` `verified` there; 3602124 bytes in all. Storage account `stparchwellarca01prod1` (as the manifest's `destination.account_host` states), container `run-evidence`, prefix of every name `v1/98de1552251e51ebf25544ce02df58135b6c0de8/51026268123/1/k03-51026268123-1/`. The commands are those of the C04 download list ([comment 7456397026](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/782#issuecomment-7456397026)) with this prefix and file name `k03-objects.sha256`, holding the lines below.
2. The control session verifies each SHA-256 against these lines, derives per repeat the partitions with at least one window offset that no `processed` row covers, and the count on each, from the verifier `result.json` `partitions` windows and the consumer records, by the C04 method, and posts them in a `## Control action` (prerequisite P2, section 12). Each repeat's total must equal the candidate's `committed_never_processed` (39, 36, 38).
3. The generator holds those rows as typed constants (R8) and the report cites that control action and states that the objects were extracted by Hari by hand and verified against the manifest by hash, as for C04. No agent session reads Azure (AGENTS.md hard safety rule 3).

```
715226356095e9b0bd49c3d06ece860a6f55e60fa3e5b478ce25d6288ff669e1  C1/objects/consumer-record/k03-51026268123-1/C1/r1/consumer/k03-51026268123-1-c1-r1-consumer-subject-wpbw6/record/000000.jsonl
378a7860a2fc939f64ce2b5e9fa5a1df9bcefb828dd4109f1fd97161cfd9e2d2  C1/objects/consumer-record/k03-51026268123-1/C1/r1/consumer/k03-51026268123-1-c1-r1-consumer-subject-wpbw6/registration.json
81f3df40e7056259d57f2aef7ddbb81af6d6487db2412495fe23cce71ecec2e2  C1/objects/consumer-record/k03-51026268123-1/C1/r1/consumer/k03-51026268123-1-c1-r1-consumer-witness-xscgz/completion.json
1c478879fde2352927e21241feeea2e0afd6d9ed533d41981877c9a8117cb9f1  C1/objects/consumer-record/k03-51026268123-1/C1/r1/consumer/k03-51026268123-1-c1-r1-consumer-witness-xscgz/record/000000.jsonl
f0c339038d545a0d680e2ce8a583f5a933fe7f82a4b58572a2135ccc38d2a6e1  C1/objects/consumer-record/k03-51026268123-1/C1/r1/consumer/k03-51026268123-1-c1-r1-consumer-witness-xscgz/registration.json
3b9a2858c0974fcd201f1b0ac2ae96bcf10f421240cce2b9bba44bbc84640a26  C1/objects/consumer-record/k03-51026268123-1/C1/r2/consumer/k03-51026268123-1-c1-r2-consumer-subject-lqj9j/record/000000.jsonl
4d0aa1d7178647e94421af4bf823797daeaff5e7032a87bec866fdfc2ae83310  C1/objects/consumer-record/k03-51026268123-1/C1/r2/consumer/k03-51026268123-1-c1-r2-consumer-subject-lqj9j/registration.json
c3c8635fed3f2f6087f673921f4736f8217f78d6155bcdb1b350f1e66740d0c4  C1/objects/consumer-record/k03-51026268123-1/C1/r2/consumer/k03-51026268123-1-c1-r2-consumer-witness-fcxht/completion.json
2540bdb1e10ae9c74af61f974fdda55719086f83ef14530d33da37bba7f32df6  C1/objects/consumer-record/k03-51026268123-1/C1/r2/consumer/k03-51026268123-1-c1-r2-consumer-witness-fcxht/record/000000.jsonl
519d2c2ca5264ddeb846f5f62f1807d0b93263030dee8651aeba1425707452e9  C1/objects/consumer-record/k03-51026268123-1/C1/r2/consumer/k03-51026268123-1-c1-r2-consumer-witness-fcxht/registration.json
f5551e2a96c2041b807eb60b602d5891bfefaf7bf0a3649d78b0b5dbf35361dd  C1/objects/consumer-record/k03-51026268123-1/C1/r3/consumer/k03-51026268123-1-c1-r3-consumer-subject-xvpbv/record/000000.jsonl
74115d307acf2235a13a5eecf31f92e42206e1449fc0f60546f0d2ccbf2471ee  C1/objects/consumer-record/k03-51026268123-1/C1/r3/consumer/k03-51026268123-1-c1-r3-consumer-subject-xvpbv/registration.json
87541ba5a14397c841f59be04afb12483c9369a07db3e97c209f71ce9193d861  C1/objects/consumer-record/k03-51026268123-1/C1/r3/consumer/k03-51026268123-1-c1-r3-consumer-witness-g8ph8/completion.json
8108c11ac790289d91c5b13a631a9317a3530058497b91feb942181f6018e910  C1/objects/consumer-record/k03-51026268123-1/C1/r3/consumer/k03-51026268123-1-c1-r3-consumer-witness-g8ph8/record/000000.jsonl
49c54cc19f727e9233910d3ac06fb0e4d2780eaa359d94956f98b6aeba45b9ea  C1/objects/consumer-record/k03-51026268123-1/C1/r3/consumer/k03-51026268123-1-c1-r3-consumer-witness-g8ph8/registration.json
4b94c12772199ef9298a7c4ee4bcf8caa138d7e5548d0f39c1cd1c88afd39c4b  C1/objects/verifier/k03-51026268123-1/C1/r1/result.json
62af4dbb67c597fd3f2d2df3d82bcf177e35b97ab122835e8848c69e8532a8a3  C1/objects/verifier/k03-51026268123-1/C1/r2/result.json
e358620458d7a324501572967305212d43ec4e87e6653df329d3d1cce35fc19c  C1/objects/verifier/k03-51026268123-1/C1/r3/result.json
```

The C1 subjects have no completion object, because each was killed; that is why each repeat lists one completion.

Under Q1 (B), the report states the counts per repeat, that the run's public artifacts do not record the partitions, and that this departs from the `expected.yaml` text "with the partitions concerned", as Hari's decision under Q1 accepts. No Azure read.

### 3.5 Generator `make_results.py`

Python 3 standard library only, run as `python3 -I`. Command line, as the K02 precedent: `--inputs DIR` writes the outputs of 2.1 items 1 to 3; `--check --inputs DIR` regenerates in memory and compares byte for byte with the committed files, printing `PASS check` and exiting 0, or naming each differing file and exiting 1; `--self-test` runs the predicate cases of section 6 and prints `PASS self-test: <n> predicate checks`, or the failing case and exits 1. The inputs are not committed.

### 3.6 `receipt.md`

As the K02 precedent's receipt: how the evidence was produced; the inputs with their SHA-256 values and sources; the generator commands and their outputs; the mutation acceptance, full-suite check, coverage decision and relevance check; under Q1 (A), the partition-row route and its control action; the sources read for the report with the date and tool; the unreachable cases (R9). It names this plan revision as the specification.

## 4. Requirements

- R1 Inputs.
  - R1.1 WHEN the generator runs with `--inputs DIR`, THEN it reads exactly these files from DIR and checks each SHA-256 against its pin before writing anything: the six artifact ZIPs of section 1, the two job logs of section 1, the acceptance summary ZIP of section 1, and the full-suite summary ZIP `c5-summary-51067286155-1.zip` with the SHA-256 that the P1 control action records and that equals GitHub's `digest` for that artifact. WHEN any file is missing or its hash differs, THEN it prints the file name, exits 1 and writes nothing.
  - R1.2 It reads `scenarios/K03/expected.yaml`, `scenarios/K03/scenario.yaml`, `scenarios/profiles/k03-consumer.yaml` and `infra/cluster/aks.tf` with `git show 98de1552251e51ebf25544ce02df58135b6c0de8:<path>` and checks the three scenario hashes of section 1. WHEN a hash differs, THEN it exits 1.
  - R1.3 It reads the namespace capacity, region and SKU from the job logs, with colour escapes stripped, at these lines, each of which must hold its token: `probe.log` 1607 `capacity` with value 1, 1616 `uksouth`, 1622 `Premium`, below the resource line 1604 `module.eventhubs.azurerm_eventhub_namespace.this[0` `will be created`; `full-C3.log` 1396 `capacity` with value 1, 1405 `uksouth`, 1411 `Premium`, below line 1393 (read by this session on 2026-12-22). WHEN a token is absent, THEN the generator exits 1.
  - R1.4 It reads `infra/cluster/aks.tf` line 44 and requires the tokens `workload` and `Standard_D4ds_v5`.
- R2 Validity. WHEN either candidate's `status` is not `complete_valid`, its `gate` is not null, its `synthetic` is not true, its `source_commit` is not the run head, its `run_id` is not `k03-51026268123-1`, it has other than five repeats numbered 1 to 5, or any repeat's `status` or `consumer.status` is not `complete_valid`, THEN the generator exits 1. WHEN either archive manifest's `archive_complete` is not true or its `gaps` is not empty, THEN it exits 1. WHEN a C0 consumer pod or a C1 witness pod is not phase `Succeeded` with its container ended `Completed` and exit code 0, or a C1 subject pod is not phase `Failed` with its container ended `OOMKilled` and exit code 137, THEN it exits 1. WHEN a pod's container limits differ from section 1 (`memory` `192Mi` for the C1 subject, `4Gi` for every other consumer, `cpu` `1500m` for all), or a member's `k03.memory_max` differs from its limit in bytes (201326592 or 4294967296), THEN it exits 1. (Each holds for this run; a failure means the inputs are not the ones this plan read, and the implementer stops, section 13.)
- R3 Hypotheses, exactly as `scenarios/K03/expected.yaml` states them, from candidate values only. A repeat is counted when its `status` is `complete_valid` (`assessment_rules.counted_repeats`).
  - R3.1 H1. WHEN all 5 repeats of C0 and of C1 are counted, in each C0 repeat `k03.subject.ending` is `completion_receipt`, and in each C1 repeat `k03.subject.ending` is `oom_killed` and `k03.subject.processed_rows >= 1`, THEN `holds`. WHEN all 5 repeats of C1 are counted and in at least one C1 repeat `k03.subject.ending` is `completion_receipt`, THEN `contradicted`. Otherwise `inconclusive`. The holds rule is tested first.
  - R3.2 H2. WHEN H1 holds and in each C1 repeat `k03.subject.consumer_errors.rows` is 0, THEN `holds`. WHEN H1 holds and in at least one C1 repeat it is at least 1, THEN `contradicted`. Otherwise `not_tested`.
  - R3.3 `committed_never_processed`: WHEN at least one counted repeat has `consumer.counts.committed_never_processed >= 1`, THEN `present` true and the report states it on its own line (3.3.2 item 8). Otherwise `present` false and the report states it as absent.
  - R3.4 `outside_gc_heap`, `memory_events`, `gc_settings`, `witness_errors` and `processed_again` are recorded only, as 3.2 item 9 lists, and enter no outcome.
- R4 Verdict, as `expected.yaml` `verdict` states it, evaluated in this order: WHEN fewer than 5 repeats of either configuration are counted, or H1 is `inconclusive`, THEN no verdict; WHEN H1 is `contradicted`, THEN `untestable`; WHEN H1 holds and H2 holds, THEN `confirmed`; WHEN H1 holds and H2 is `contradicted`, THEN `contradicted`. WHEN none applies, THEN no verdict. The predicate function returns all five outcomes; R7 decides what the generator does with them.
- R5 Control-session reading as a check. The generator holds, as typed constants, the values of the table of control action 7952327706 (per configuration and repeat: subject limit in MiB, subject ending, subject processed rows, subject consumer error rows, subject `memory_peak_max`, `gc_committed_bytes_max` and `outside_gc_bytes` in whole MiB, witness ending, witness processed rows, witness error rows) and its reading (H1 holds, H2 holds). The whole-MiB values are the byte values divided by 1048576 and rounded half up to an integer. WHEN its own recomputation differs from any of them, THEN it exits 1 naming the value.
- R6 Outputs. The generator writes 3.1 (under Q2 (A)), 3.2 and 3.3 exactly. The numbers in the README row and the report are formatted from computed values, not typed in; the literal sentences of 3.1 and 3.3.1 are templates whose only variable parts are the numbers 3.3.3 lists.
- R7 Outcome for this run. WHEN the computed verdict is `confirmed`, H1 and H2 hold, `committed_never_processed` `present` is true with C0 0, 0, 0, 0, 0 and C1 39, 36, 38, 0, 0, and every C1 subject pod ended `OOMKilled`, THEN the generator writes the outputs. WHEN any differs, THEN it exits 1 and the implementer stops (section 13): the literal text of 3.1 and 3.3.1 assumes these outcomes.
- R8 Partition rows (Q1 (A)). The generator holds, as typed constants, the rows of the P2 control action: per C1 repeat 1 to 3, a mapping of partition number to count. WHEN a repeat's counts do not sum to its candidate `committed_never_processed`, a partition number is outside 0 to 31, or a count is below 1, THEN it exits 1. Under Q1 (B) there are no constants and `partitions` is `"not extracted"`.
- R9 Unreachable cases, stated in the receipt: a candidate changed after the run that still hashes to its pin; the `prove` output (held from the P1 control action, not recomputed); under Q1 (A), the archive objects (read by Hari and the control session, not by this pull request); the artifact expiry dates and the cited source line numbers (recorded from reads, not recomputed except the job log and `aks.tf` tokens); anything only the Azure archive holds.
- R10 Mutation inputs on `main`. WHEN the implementer starts building, and again before it marks the pull request ready, `git diff --name-only fd1084d1623f31835d7d8e13dc4f641b7911d38f origin/main` lists a mutation input, THEN it stops (section 13). A mutation input here is any path that docs/agents/factory-scenarios.md "Evidence pack" (line 20 at the base commit) names as one, or any path under `src/Parchwell.Verifier/`, `tests/Parchwell.Verifier.Tests/`, `src/Parchwell.Kafka/` or `src/Parchwell.Scenarios/`, `scenarios/`, or a `.csproj`, `.props`, `.targets` or `Directory.*` file, `global.json`, or a file under `.config/`. Basis: decision 7952368404 point 1 rests on "No verifier source, test-project file or other mutation input changed", and that paragraph requires "a later passing applicable run" after such a change.
- R11 Pull request. The description follows the template and docs/agents/pull-requests.md rule 7, links this plan revision and its approval, and lists under "Least sure about" at least: the inference of the `committed_never_processed` cause; that `outside_gc_bytes` mixes a cgroup reading with a GC figure from an earlier collection and is not librdkafka's memory alone; that the kill came after the last sample; that the node size is inferred, not captured. It asks for the `verdict` label (the session applies it when creating the pull request) and leaves the merge to Hari.

## 5. Invariants and safety rules

- No file outside 2.1 changes; `scenarios/K03/expected.yaml` and every verdict rule stay byte for byte as on `main` (AGENTS.md "Verdict integrity"). A computed outcome that differs from R7 is a finding for Hari, never a reason to edit a rule or a value.
- No agent session reads Azure or holds Azure credentials (AGENTS.md hard safety rule 3). Under Q1 (A) Hari reads the archive by hand. No workflow is dispatched by this pull request or its session.
- The results files are the evidence-pack files docs/agents/factory-scenarios.md "Evidence pack" requires, written by the committed generator and reproduced by `--check`, as in the K02 precedent; no other program output is committed (docs/agents/pull-requests.md rule 8).
- Every number in the published files traces to a pinned input, a computation over pinned inputs, a recorded control action under P1 or P2, or a cited source line (AGENTS.md hard safety rule 11; "Code Review Rules", the P1 on untraceable numbers).
- ASCII punctuation only, metric units, one idea per sentence (AGENTS.md "Writing standards").

## 6. Test map

The generator's `--self-test` covers each predicate below, at, below and above each boundary, with empty input. Each case builds synthetic repeats in which every value the predicate does not test is the valid value of this run, so another field cannot mask the case.

| Requirement | Case | Expected |
|---|---|---|
| R3.1 | 5 C0 `completion_receipt`; 5 C1 `oom_killed` with `processed_rows` 1 | `holds` (boundary equal) |
| R3.1 | as above, C1 repeat 2 `processed_rows` 0 | `inconclusive` |
| R3.1 | as above, all C1 `processed_rows` 2 | `holds` |
| R3.1 | 5 C1 counted, C1 repeat 3 `completion_receipt` | `contradicted` |
| R3.1 | C0 repeat 4 `oom_killed`, C1 all `oom_killed` with rows 140 | `inconclusive` |
| R3.1 | 4 C1 repeats counted, all `oom_killed` | `inconclusive` |
| R3.1 | 4 C1 repeats counted, one `completion_receipt` | `inconclusive` |
| R3.1 | no repeats | `inconclusive` |
| R3.2 | H1 holds; all C1 subject `consumer_errors.rows` 0 | `holds` |
| R3.2 | H1 holds; C1 repeat 5 rows 1 | `contradicted` |
| R3.2 | H1 `inconclusive`; all rows 0 | `not_tested` |
| R3.2 | H1 `contradicted`; C1 repeat 1 rows 1 | `not_tested` |
| R3.2 | H1 holds; C1 witness rows 1, subject rows 0 | `holds` (witness errors are recorded only) |
| R4 | H1 holds, H2 holds, 10 counted | `confirmed` |
| R4 | H1 holds, H2 contradicted | `contradicted` |
| R4 | H1 contradicted | `untestable` |
| R4 | H1 inconclusive | no verdict |
| R4 | 4 C0 repeats counted, C1 all `oom_killed` with rows 1 | no verdict |
| R3.3 | every `committed_never_processed` 0 | `present` false |
| R3.3 | C1 repeat 4 `committed_never_processed` 1 | `present` true |
| R8 | rows {"12": 39} for repeat 1 with candidate count 39 | accepted |
| R8 | rows summing to 38 for a count of 39 | exit 1 |
| R8 | partition 32, or a count 0 | exit 1 |
| 3.3.3 | bytes 86507520 (82.5 exactly), 140603392, 201326592, 150994944, 0 | `82.5`, `134.1`, `192.0`, `144.0`, `0.0` |
| 3.3.3 | bytes 262144 (0.25 MiB exactly, half up), 52428 (0.04999 MiB) | `0.3`, `0.0` |
| R5 | bytes 86507520 to whole MiB | `83` (half up; half even would give 82) |

On the run's inputs (`--inputs`), the generator's outcome is: H1 `holds`, H2 `holds`, verdict `confirmed`, `committed_never_processed` `present` true (C0 0, 0, 0, 0, 0; C1 39, 36, 38, 0, 0), `processed_again` C0 0 in each repeat and C1 18, 11, 18, 9, 6, the values of 3.3.3, and R5 passes. These values were computed by this session from the candidate and pods ZIPs on 2026-12-22.

No existing test changes, and the plan adds no check to repository code: the generator's checks guard only its own inputs. The standing fixture rule of plan rule 2 does not apply.

## 7. Deployment assumptions

None. Every fact the pull request publishes is read from pinned run artifacts, `git` objects, cited documentation or, for P1 and P2, a recorded control action; no deployed behaviour is assumed beyond what the run recorded. The cause of the messages marked done without being processed is stated as inference, not assumed (3.3.2 item 8).

## 8. Acceptance commands

- A1. `python3 -I docs/operations/evidence/issue-946-k03-verdict/make_results.py --inputs "$IN"`, then `--check --inputs "$IN"` and `--self-test`. Evidence: `PASS check`; `PASS self-test: <n> predicate checks` with n at least 26 (the rows of section 6); exit 0 each.
- A2. `python3 -m json.tool results/K03/2026-12-22.json > /dev/null`. Evidence: exit 0.
- A3. `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --base $(git merge-base origin/main HEAD) --head HEAD --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`. Evidence: `"status": "not_applicable"` (the pull request changes no mutation input).
- A4. `git diff --name-only $(git merge-base origin/main HEAD) HEAD` lists exactly the files of 2.1; `sha256sum scenarios/K03/expected.yaml` prints the hash of section 1; `git diff --name-only fd1084d1623f31835d7d8e13dc4f641b7911d38f origin/main`, run at the start of the build and before marking the pull request ready, lists no mutation input (R10). Evidence: the outputs.
- A5. `npm run check:docs` (docs/agents/pull-requests.md rule 8). Evidence: no warning in a changed file, or each explained in the pull request.
- A6. Under Q2 (A): `grep -c '^| K03 |' README.md` prints 1, and `sed -n 81p README.md` equals 3.1. Evidence: the outputs.

## 9. Sources

Read on 2026-12-22 with `curl` by this session (no Context7 or other documentation tool is available here); each quote checked in the downloaded text.
- P1: Kubernetes [Resource Management for Pods and Containers](https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/), page SHA-256 `e042d98d9fe3be576ef8240ba8472db7d293c830b6a36ed4048879261ee4359b` as downloaded: "memory limits are enforced by the kernel with out of memory (OOM) kills. When a container uses more than its memory limit, the kernel may terminate it."; and, in its example, "The OOMKilled reason shows that the container tried to use more memory than its limit." with "Reason: OOMKilled Exit Code: 137". Page text, no version.
- P2: Linux [cgroup-v2.rst](https://github.com/torvalds/linux/blob/e1a93c1918306748a44cba93fdb3acc0cbfc2c68/Documentation/admin-guide/cgroup-v2.rst) at `e1a93c19`, raw file SHA-256 `0778b37810a75c6b32975413333fdfe328df7ade2c81bd029ea8acf06961d6ad`: tracked memory includes "Userland memory - page cache and anonymous memory.", "Kernel data structures such as dentries and inodes." and "TCP socket buffers." (lines 1308 to 1312); `memory.current` "The total amount of memory currently being used by the cgroup" (lines 1328 to 1332); `memory.peak` "The max memory usage recorded for the cgroup and its descendants since either the creation of the cgroup or the most recent reset for that FD." (lines 1471 to 1475); `memory.events` `max`, `oom` and `oom_kill` (lines 1499 to 1539), `oom_kill` "The number of processes belonging to this cgroup killed by any kind of OOM killer."
- P3: .NET [Runtime configuration options for garbage collection](https://learn.microsoft.com/en-us/dotnet/core/runtime-config/garbage-collector), page SHA-256 `75b6af5c961ddc53b564f957cb69238f4544167b316642c48c604b4b010455eb` as downloaded, "Heap hard limit percent": "If the process runs inside an environment with a set memory limit (for example, a container), that limit is treated as the total physical memory. In such environments, the default value is 75%." Page text, no version.
- P4: .NET [GCMemoryInfo.TotalCommittedBytes](https://learn.microsoft.com/en-us/dotnet/api/system.gcmemoryinfo.totalcommittedbytes): "Gets the total committed bytes of the managed heap." Page text, served for `view=net-11.0`.
- P5: librdkafka v2.16.0 [CONFIGURATION.md](https://github.com/confluentinc/librdkafka/blob/v2.16.0/CONFIGURATION.md), raw file SHA-256 `b68b3e195018f0b77f32ddf9f2dde9c71642631e963571e5e382255a5d326f89`: line 142 `queued.max.messages.kbytes` default 65536, "Maximum number of kilobytes of queued pre-fetched messages in the local consumer queue."; line 206 `auto.offset.reset`, "Action to take when there is no initial offset in offset store or the desired offset is out of range: ... 'largest','latest' - automatically reset the offset to the largest offset"; line 140 `enable.auto.offset.store`.
- Repository: the files of section 1 and the reading list at the base commit; `src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs` lines 179 to 186 (the enrichment consumer's `enable.auto.commit` true, `auto.commit.interval.ms` 5000, `enable.auto.offset.store` false, `auto.offset.reset` `latest`); `src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingWorker.cs` lines 424 to 430 (the processed row is appended before `StoreOffset`); the run, job, artifact and mutation reads of section 1. The implementer re-reads each at its pinned version before citing a line (docs/agents/pull-requests.md rule 1).

## 10. Plan-check answers

(a) Effort that scales with an unknown number: none. Ten repeats, two members, two job logs, eleven pinned inputs, at most three partition-row repeats, fixed self-test cases. No run is dispatched.

(b) Stricter than the authority: R2 fails the generator on any invalid candidate, repeat, archive or pod, where `expected.yaml` would count fewer repeats; that is a stop for a different input set, not a different rule. R7 fails on any other outcome because 3.1 and 3.3.1 are literal text for this outcome. R10 stops on a mutation-input change on `main`, which decision 7952368404 point 1 assumes absent. Broader than the authority: the README row's mention of messages marked done without being processed, which `expected.yaml` requires only "on its own line" in the report; it is in the row because operators reading the README would want it, and Hari decides the row's wording with this plan. Nothing broadens the outcome: the plan publishes one dispatch's evidence pack, as #911 decision 7680682399 point 1 orders.

(c) Dependencies neither on `main` nor in the pull request: the run's artifacts and job logs (section 1, read and hashed by this session), retained until 2027-03-22T09:48:22Z (artifacts) and as GitHub keeps job logs; the acceptance summary artifact (expiring 2027-03-22T08:54:06Z); the full-suite run and `prove` (P1, pending); under Q1 (A), the archive objects Hari reads and the P2 control action.

(d) Routes, at `fd1084d1`:
- `.NET verification` (`.github/workflows/dotnet-verification.yml`): `scope-gate` runs `scripts/docs-skip-gate.py`, whose docs-only rule admits only root docs and `docs/**.md` (`is_allowlisted_doc`, lines 137 to 139), so a `.py` under `docs/operations/evidence/` and `results/*.json` make the run not docs-only and every test runs; no test, script or source reads `results/K03/` or the evidence folder (`git grep -l 'results/K03\|issue-946-k03-verdict' -- tests scripts src` finds none, run 2026-12-22). The gate-route gates G2 to G4 (`scripts/gate-route.py` line 82) cover verifier tests and build files; the pull request touches neither. The K02 precedent, pull request 945 with the same file classes, merged as `f8429459`, so the route accepted that shape.
- `Lifecycle verification` and `Codex review gate`: required status checks (docs/agents/factory-implementation.md line 36). Lifecycle verification judges `infra/`, which the pull request does not change; the Codex review gate depends on review outcomes, which are judgements, not a route.
- Mutation acceptance (docs/agents/factory-scenarios.md "Evidence pack"): `results/` and README.md are not mutation inputs, so the latest applicable run is 51015676009 on `98de1552`, which passed; A3 shows `not_applicable` for this pull request.
- The full-suite check (docs/operations/verifier-mutation.md "Full-suite check before publication" steps 1 and 2, lines 849 and 850): step 1 places it "on the `main` commit of that publication's acceptance campaign"; decision 7952368404 point 1 decides that run 51067286155 on `fd1084d1` is treated as covering `98de1552`. Its acceptance is P1, recorded by the control session, not yet shown.
- Merge: `results/` and README.md are protected, so Hari's approving review and merge (AGENTS.md GOVERNANCE "Merge rule").

(e) Checks this plan defines: R1 (hash pins; inputs are the downloaded bytes, the pins are constants of the generator fixed from this plan or, for the full-suite summary, from the P1 control action and GitHub's digest), R2 (validity; it reads the candidates, archive manifests and pod JSON and compares with constants), R3 and R4 (the hypothesis predicates; inputs are candidate values, and the rules and thresholds are constants from `expected.yaml`, read independently of the data and pinned by hash), R5 (constants from control action 7952327706), R7 (constants of this plan), R8 (sums checked against the candidate counts, which come from a different source than the P2 rows). No check selects its rule or expected value from the data it judges.

(f) `none`: the plan deletes no rule text from a file read at startup.

## 11. Open questions for Hari

1. How the report gives the partitions of the messages marked done without being processed (3.4). `expected.yaml` requires them "with the partitions concerned"; the public artifacts hold only the counts (39, 36 and 38 in C1 repeats 1 to 3).
   - (A) Recommended: as for C04, you download the 18 objects of 3.4 from the private archive by hand; the control session verifies their hashes, derives the partition rows and records them in a `## Control action`; the report states them and that they were extracted by hand. Cost: your time for one download of 3602124 bytes and one handoff; the rows become public.
   - (B) Publish the counts only, state that the public artifacts do not record the partitions, and accept by name that the report departs from the `expected.yaml` text. No Azure read.
2. The K03 README row, which K03's three later dispatches will share.
   - (A) Recommended: the row of 3.1, with the verdict cell `consumer: confirmed` (the labelled form of the B10 row, README.md line 28) and the sentence "The producer, GC heap hard limit and GC mode dispatches are unpublished."; each later verdict pull request extends the row.
   - (B) Leave the row "Unpublished." until all four dispatches publish; this pull request publishes only `results/K03/`.
3. Whether this pull request adds the optional blueprint section 13 row for P2's `memory.peak` and `memory.events` lines and for P4 (run plan section 12, third item).
   - (A) Recommended: no; the report cites both sources by URL and line, and `docs/blueprint.md` stays out of scope.
   - (B) Yes; `docs/blueprint.md` joins 2.1 with the row text for your approval in a revision of this plan.

## 12. Deferred work

- P1, the full-suite check and `prove`. Evidence: decision 7952368404 point 1; control action 7952385529 (run 51067286155 dispatched, `in_progress` when read). On the verdict path: yes (publication). Why deferral is permitted: the run was dispatched before this plan and has not finished. Responsible: the control session of #911. Execution stage: before the implementer starts building. Workload bound: cap 1, as decision 7952368404 sets; exhaustion action: docs/operations/verifier-mutation.md "Full-suite check before publication" steps 3 and 4 (a `not_equivalent` result or an incomplete campaign goes to Hari). Completion evidence: a `## Control action` recording the run's conclusion `success`, its summary artifact ID, name and ZIP SHA-256 equal to GitHub's digest, `summary.json` `commit` `fd1084d1...`, `suite` `full`, `measurement_complete` true, `break_passed` true, `incomplete_reasons` empty, its numerator and denominator, and `prove` `equivalent` with `lost` 0. Gate it blocks: building this pull request (section 13).
- P2, the partition rows (Q1 (A) only). Evidence: 3.4. On the verdict path: yes (the report's finding line). Why deferral is permitted: only Hari can read the archive (AGENTS.md hard safety rule 3). Responsible: Hari for the download; the control session of #911 for the hash check and the rows. Execution stage: after this plan's approval, before the implementer starts building. Workload bound: 18 objects, one download. Exhaustion action: when a SHA-256 differs, an object is missing, or a repeat's total differs from its candidate count, the control session posts the evidence on this issue and hands off to Hari; nothing is built. Completion evidence: a `## Control action` with the 18 `sha256sum -c` results `OK` and the rows per repeat, each repeat's total equal to its candidate count. Gate it blocks: building this pull request.
- The K03 producer, heap and GC mode verdict pull requests (#911 decision 7680682399 point 1, entries 8 to 13). Not on this pull request's path; each follows its own run. Responsible: the control session of #911. Gate it blocks: none for this pull request.

## 13. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope: any file outside 2.1, any literal of 3.1 or 3.3.1, any key or order of 3.2, any predicate or verdict rule of R3 and R4, any pinned hash of section 1. It also stops when R1 to R5 or R8 fail on the downloaded inputs, when R7 finds another outcome, when a source of section 9 no longer says what this plan quotes, and when `main` has changed `scenarios/K03/`, `results/K03/` or README.md line 81 since the base commit. It does not start building until P1 is recorded with `prove` `equivalent`, and, under Q1 (A), until P2 is recorded. It also stops when R10 finds a mutation input changed on `main` since `fd1084d1`: the publication then needs a later passing acceptance run and full-suite check, which the control session dispatches only under a new decision.

## 14. Size estimate

Estimate dated 2026-12-22, from the K02 precedent's files (pull request 945: 6 files, 6341 additions; its generator 866 lines and results JSON 5130 lines at `fd1084d1`) and the K03 candidates' size, not measured: about 750 lines of generator, about 4000 lines of results JSON (the two candidates pretty-printed are 1599 lines each, computed by script), about 170 lines of report, about 60 lines of receipt and 1 README line; 5 files.

## Reading list

```reading-list
base fd1084d1623f31835d7d8e13dc4f641b7911d38f
change results/K03/2026-12-22.json
change results/K03/2026-12-22.md
change README.md
change docs/operations/evidence/issue-946-k03-verdict/make_results.py
change docs/operations/evidence/issue-946-k03-verdict/receipt.md
section README.md lines 9-12
section README.md line 28
section README.md line 81
section scenarios/K03/expected.yaml lines 1-155
section scenarios/K03/scenario.yaml lines 32-41
section scenarios/profiles/k03-consumer.yaml lines 1-21
section docs/agents/factory-scenarios.md heading Evidence pack
section docs/agents/factory-control.md heading Plan approval
section docs/agents/factory.md lines 124-127
section docs/agents/pull-requests.md heading Rules
section docs/agents/factory-implementation.md line 36
section docs/operations/verifier-mutation.md heading Full-suite check before publication
section docs/operations/verifier-contract.md line 128
section src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/ConsumerJudgement.cs lines 124-147
section src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingWorker.cs lines 418-432
section src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs lines 175-188
section infra/cluster/aks.tf lines 43-49
section .github/workflows/scenario.yml lines 548-548
section .github/workflows/dotnet-verification.yml lines 15-38
section scripts/docs-skip-gate.py lines 130-140
section scripts/gate-route.py lines 80-83
section docs/operations/evidence/issue-922-k02-verdict/make_results.py lines 30-100
section docs/operations/evidence/issue-922-k02-verdict/receipt.md lines 1-56
section results/K02/2026-12-18.json lines 1-40
section results/C04/2026-12-06.md lines 74-98
section AGENTS.md heading Verdict integrity
section docs/blueprint.md line 735
section docs/blueprint.md line 750
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py lines 5293-5340
section tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json lines 1-10
section scripts/decision-log.py lines 1-20
section scripts/issue-context.py lines 1-20
```

Read outside the block, because neither file is on `main`: `items/946/plan-k03-run.md` at `e31f98ba2479d5fb13921a86472429ca0f617771` on `claude/946-plan` (3B.1, section 11 Q5 and Q7, section 12), and `items/922/plan-k02-verdict.md` revision 2 at `1a4ce650cca5c3d643524bdd2d385288b2d4a60a` on `claude/922-plan` (the K02 precedent's structure; nothing in it binds this plan).
