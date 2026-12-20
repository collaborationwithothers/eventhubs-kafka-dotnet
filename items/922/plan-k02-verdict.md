Revision: 2

Changes since revision 1 (`dddb3029aac155ff9dbdfcd72ce560d059d80125`), applying [plan check 7878031745](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7878031745):
- Finding 2: the false sentence "Only the subject was limited" is replaced with the check's text in 3.1, 3.3.1 and 3.3.2 item 11. The witness ran at 1500 millicores in every repeat.
- Finding 3: the 3.3.1 title ends "no member's partitions were assigned, revoked or lost during the steady run", as the check suggests.
- Finding 4: a stop when `main` changes a mutation input after `998ccc67` (section 12, R10, A4).
- Finding 5 (`apply in revision`): section 1 says 16 paths.
Findings 2 to 4 change pinned wording and a stop, so this revision gets one fresh check. Q1 stays open for Hari.

# k02-verdict: K02 evidence pack and proposed verdict for scenario.yml run 50249211496

This plan covers one pull request, `k02-verdict`, labelled `verdict`. It publishes the K02 evidence pack for `scenario.yml` run 50249211496 and proposes the verdict `confirmed`, which the approved decision rules of `scenarios/K02/expected.yaml` give for that run. The verdict, the published wording and the merge are Hari's (AGENTS.md "Verdict integrity"); this plan pins what the pull request must compute and say, and decides nothing that the authorities leave open.

Base commit: `main` at `998ccc67fc0bf087a90bef60d337e6f0f41a97f2` (the merge of pull request 944). Every repository citation is read at the base commit unless another ref is named. "Run plan" means `items/922/plan-k02-run.md` revision 5 at `3678db47eeeaac61998bbfc398742481493538e0`. "C14 precedent" means pull request 903, merged as `461efee1`, whose files under `docs/operations/evidence/issue-846-c14-verdict/` are on `main`.

## 1. Goal and authority

Goal. After the pull request merges, `results/K02/2026-12-18.json` and `results/K02/2026-12-18.md` hold the K02 evidence pack under docs/agents/factory-scenarios.md "Evidence pack", the README.md K02 row links the report with the proposed verdict, and every value in them is recomputed from pinned run artifacts by a committed script that `--check` reproduces byte for byte.

What exists. Run 50249211496 of `.github/workflows/scenario.yml`, input `scenario` `K02`, on `main` at `05cca2dd74dcaf2553fcff49819e0a5553e1059e`, attempt 1, concluded `success` (created 2026-12-18T07:34:21Z, updated 2026-12-18T10:41:11Z; read by this session through `GET actions/runs/50249211496` on 2026-12-20). Its six artifacts, read by this session through `GET actions/runs/50249211496/artifacts` and downloaded through `GET actions/artifacts/<id>/zip` on 2026-12-20, each with the SHA-256 of the downloaded ZIP equal to the `digest` GitHub lists (6 of 6, compared by script), all expiring 2027-03-18T07:34:22Z:

| Artifact ID | Name | SHA-256 of the ZIP |
|---|---|---|
| 17209633061 | `k02-C0-candidate-50249211496-1` | `d7957b1e8ffe9432436a147201a746bb14155bf751d053ba4c32768854c540ff` |
| 17215879389 | `k02-C1-candidate-50249211496-1` | `6dfd4ff142b6462c57b07d140cbee393076f6337773c69504263615706a042c3` |
| 17210074792 | `k02-C0-archive-50249211496-1` | `163ae8cd1b62e86493d337baa4b5815d4e20814194fe949ae31cf68319d7ce3f` |
| 17218048584 | `k02-C1-archive-50249211496-1` | `625e2061a9065e42ec744247aa9eda97a19cea9c3f64eab6a6e9b05bb7af8733` |
| 17210601153 | `k02-C0-pods-50249211496-1` | `7271c5deb3fa7d5ddc17e359898c3b5053c804ea084ffa20cd7be96478e31ec1` |
| 17216083892 | `k02-C1-pods-50249211496-1` | `0b7cd5ff681f715b531e5db569bdfffd0b4ef728d606c52e6d2e057426da4385` |

Its two job logs, read through `GET actions/jobs/<id>/logs` on 2026-12-20: job 154980274998 `probe` (phase C0, 2026-12-18T07:54:35Z to 09:11:16Z), SHA-256 `4bd226fa0dcced087a0b730ec6dbf03d6885d3d6e2ab8a19302e9c51eee8ad28`; job 155028373974 `full-C3` (phase C1, `scenario.yml` line 547 runs phase C1 for K02 in that job, 2026-12-18T09:31:21Z to 10:41:10Z), SHA-256 `4064f7fbdff66a643d0f4ab6e1c0e9d900552b1dd84c304c7cf87ead10700886`.

Both candidates have `status` `complete_valid`, `gate` null, `synthetic` true, `source_commit` `05cca2dd...`, and five repeats each with `status` and `consumer.status` `complete_valid` (read from the candidate ZIPs by script on 2026-12-20). Both archive manifests have `archive_complete` true and `gaps` empty. Every consumer pod in both pods artifacts ended with phase `Succeeded`, container reason `Completed`, exit code 0, and no pod has a `status.reason`. Every consumer member ran on node `aks-workload-29100019-vmss00001z`. The 20 consumer container logs are empty files (0 bytes); the other 32 logs are not.

The mutation gates of this publication, each read by this session on 2026-12-20:
- Acceptance: `verifier-c5-mutation.yml` run 50537578198, `suite: fast`, on `998ccc67`, concluded `success`; artifact 17331327595 `c5-summary-50537578198-1`, ZIP SHA-256 `1804231049a06ddcbe1529950c5fcd39e8a82ce7191e9bf001fb3220e6d68ca3` (equal to GitHub's digest), `summary.json`: `commit` `998ccc67...`, `suite` `fast`, `measurement_complete` true, `break_passed` true, `incomplete_reasons` empty, 12383 of 15854.
- Full-suite check: run 50543786091, `suite: full`, on `998ccc67`, concluded `success`; artifact 17338247323 `c5-summary-50543786091-1`, ZIP SHA-256 `a864965bb470a519b0c54680eb5ea39f44459e9224cb9f083afcd9599a414de3` (equal to GitHub's digest), `summary.json`: `commit` `998ccc67...`, `suite` `full`, `measurement_complete` true, `break_passed` true, `incomplete_reasons` empty, 12382 of 15854. `prove` reported `equivalent` (`lost` 0), as [control action 7877787448](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7877787448) records; no artifact holds the `prove` output, so the report cites that comment for it.
- `git diff --name-only 05cca2dd 998ccc67` lists 16 paths, none under `src/`, `scenarios/`, `infra/`, `charts/` or `.github/` (run by this session on 2026-12-20). So the verifier, the scenario files and the workflow that produced the run are unchanged between the run head and the acceptance commit.

`scenarios/K02/expected.yaml` on `main` has SHA-256 `c2fc103f87f3992b0645d1137ce67fe97a94c46fee555bbd2c2c415858e29eb3`, equal to the hash of the block of run plan 3B.1 at `3678db47` (computed by script on 2026-12-20), which approval 7797303466 approved "as the plan pins it" and approval 7799938092 kept. `scenarios/K02/scenario.yaml` has SHA-256 `182f264fdbfbaba040d41311c57bff4856b61c8c01a3d8c8aea2317411398761`. Neither changed between `05cca2dd` and `998ccc67`.

What does not exist yet: `results/K02/`, the evidence folder of 2.1, and a K02 README row other than "Unpublished." (README.md line 80).

Authority, in creation order (catch-up of #922 with parent #911 on 2026-12-20: `python3 scripts/issue-context.py catchup --issue 922 --role planning`, exit 0, `complete` true; `python3 scripts/decision-log.py --issue 922 --issue 911`, exit 0, 30 entries, counted by script):
- The issue body of #922: split entry 2 of #911; "The expected outcome, hypotheses, decision rules, verdict, every dispatch not already decided, spend and every protected-path merge are Hari's."
- [#911 decision 7680682399](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680682399), adopted on #922 by [decision 7747858892](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7747858892): point 1 orders "entries 8 to 13, one verdict pull request per dispatch" after the scenario entries; point 3 makes the `ready-for-agent` label on #911 the item approval for this child; point 4 keeps verdicts and protected-path merges with Hari and implementation with Claude Code.
- [#911 decision 7680406943](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680406943) point 2, adopted by 7747858892: for K02, "every CPU limit other than the two tested, and production-shaped CPU load (the load is synthetic)" are published as not tested.
- [Approval 7797303466](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7797303466): "The expected outcome `scenarios/K02/expected.yaml` is approved here as the plan pins it."
- [Approval 7799938092](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7799938092) of run plan revision 5, thumbs-up reported by `scripts/decision-log.py`: point 5 names the one `scenario.yml` run, cap 1. Run plan section 12 lists "The K02 verdict pull request" as deferred work: responsible, the control session of #911 after the run; completion evidence, "Hari's merge of the verdict pull request"; gate it blocks, publication. The same section lists the full-suite proof as a publication gate.
- Decisions [7851359774](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7851359774), [7861944568](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7861944568), [7862099542](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7862099542), [approval 7862640420](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7862640420), decisions [7865991281](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7865991281), [7867934256](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7867934256), [7870457037](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7870457037), [approval 7872656403](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7872656403) and [decision 7873957938](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7873957938): the mutation route to publication. 7862099542 and 7872656403 state that "The K02 verdict pull request waits for `prove` to report `equivalent`" on the full-suite campaign; 7872656403 names DW1 as "mutation acceptance on `main`" and DW2's `prove` as the gate "before the K02 verdict pull request".
- [Control action 7877787448](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7877787448) (evidence, not authority): DW1 and DW2 passed and "The K02 publication gates are now met". [Control action 7877790344](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7877790344) (evidence): started this planning session.
- No `## Control action` on #922 or #911 carries an `Engineering choice`, `Check cap extension` or `Plan approval` line (the catch-up's candidate list, 2026-12-20).

Evidence, not authority: [control action 7833659133](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7833659133) (the dispatch, rehearsal 50244726006 of `05cca2dd` concluded `success`); [control action 7851331158](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7851331158) (the run's completion, cleanup and the control session's reading). Its reading says the witness's statistics show `rebalance_cnt` 3 "in the steady span"; section 3.4 explains why that value does not show a rebalance in the span. The C14 precedent is the format example; nothing in it binds this plan beyond what this plan pins.

Approval route. This plan is reserved to Hari (docs/agents/factory-control.md "Plan approval", reserved items 2 and 3): its pull request is labelled `verdict` and changes `results/` and README.md, which are protected. It names no workflow run. Its approval needs no thumbs-up (docs/agents/factory.md "Item lifecycle" step 3, line 129: no run of a workflow with a `parchwell-scenarios` job is named).

## 2. Scope

### 2.1 Files allowed to change

One pull request, `k02-verdict`, labelled `verdict`, from branch `claude/922-k02-verdict`, built on `main` at or after the base commit:
1. `results/K02/2026-12-18.json` (new): 3.2.
2. `results/K02/2026-12-18.md` (new): 3.3.
3. `README.md`: line 80, the K02 row, and nothing else: 3.1.
4. `docs/operations/evidence/issue-922-k02-verdict/make_results.py` (new): the generator, 3.5.
5. `docs/operations/evidence/issue-922-k02-verdict/receipt.md` (new): 3.6.
6. Under Q1 (B) only: `docs/operations/evidence/issue-922-k02-verdict/witness-rows.sh` (new), 3.4 (B).

The date `2026-12-18` is the UTC date of the run's creation (`2026-12-18T07:34:21Z`), so the file name does not depend on the day the pull request is built.

### 2.2 Paths that must not change

Everything else, in particular `scenarios/K02/expected.yaml` and `scenarios/K02/scenario.yaml` (AGENTS.md "Verdict integrity"), every file under `src/`, `tests/`, `infra/`, `charts/`, `.github/`, `scripts/`, `docs/adr/`, `docs/blueprint.md`, every other README row and every other file under `results/`.

## 3. External contracts

### 3.1 README.md line 80

The row becomes exactly this line (one line in the file):

```
| K02 | CPU limits and client behaviour | At a 200 millicore CPU limit, a consumer whose processing spent 200 ms of CPU time per message was throttled in 50.2 % to 78.2 % of its CPU periods in all five repeats, and `Environment.ProcessorCount` read 1 there and 2 at the chart's 1500 millicores: the CPU limit rounded up, as Microsoft documents for a CPU utilization limit. Neither member's partitions were assigned, revoked or lost during the steady run at either limit, and no member recorded a consumer error; missed heartbeats are not observed directly. Only the subject's limit was lowered, from 1500 to 200 millicores; the witness kept 1500 millicores, and no other limit was tested. Five repeats each; synthetic workload. | confirmed | [Report](results/K02/2026-12-18.md) |
```

The generator writes it, with the two percentages computed as in 3.3.3. Every other line of README.md is unchanged.

### 3.2 `results/K02/2026-12-18.json`

UTF-8, `json.dumps(..., indent=2, ensure_ascii=True)` plus one final newline, keys in the order below. Two top-level keys, `publication` then `candidates`, as the C14 precedent (`results/C14/2026-12-13.json`).

`candidates`: `C0` and `C1`, each the candidate JSON from its candidate ZIP, unchanged as a JSON value.

`publication`, keys in this order:
1. `item`: `"K02"`; `workload`: `"synthetic"`.
2. `run`: `workflow_run_id` 50249211496, `attempt` 1, `event` `"workflow_dispatch"`, `ref` `"main"`, `head_sha` `"05cca2dd74dcaf2553fcff49819e0a5553e1059e"`, `created_at` `"2026-12-18T07:34:21Z"`, `conclusion` `"success"`, `run_id` `"k02-50249211496-1"`.
3. `expected_outcome`: `path` `"scenarios/K02/expected.yaml"`, `sha256` the value of section 1. `scenario_definition`: `path` `"scenarios/K02/scenario.yaml"`, `sha256` the value of section 1.
4. `proposed_verdict`: the value of R4 (`"confirmed"` for this run). `rule`: `"scenarios/K02/expected.yaml verdict.confirmed_when: H1 holds and H5 holds."` when the verdict is `confirmed`; for any other outcome the generator fails (R7).
5. `hypotheses`: `H1_subject_throttled`, `H2_steady_rebalance`, `H3_no_error_during_rebalance`, `H5_processor_count`, each one of `holds`, `contradicted`, `inconclusive`, `not_tested`, from R3. `hypotheses_note`: `"H2 and H3 are published on their own lines and do not change the verdict (verdict.separate_lines)."`
6. `k02`: `C0` and `C1`, each a list of five objects `{ "repeat": n, "subject": ..., "witness": ... }` copying the candidate's `repeats[n-1].consumer.k02` members unchanged, plus `subject_throttled_share_percent`, the string of 3.3.3.
7. `recorded_only`: `H4_partitions_lost` (per configuration, per repeat, each member's `steady_events.lost`), `statistics` (per configuration, per repeat, each member's `statistics`), `thread_pool`, `throttling_at_baseline` (C0, per repeat, each member's `throttling`), `steady_errors_at_baseline` (C0, per repeat, each member's `steady_errors`), `processed_again` (per configuration, per repeat, `consumer.counts.processed_again`).
8. `committed_never_processed`: `mode` `"finding"`, `separate_line` true, `present` (R3.6), `per_repeat` (per configuration, per repeat, `consumer.counts.committed_never_processed`).
9. `validity`: per configuration, `candidate_status`, `gate`, and per repeat `status`, `consumer_status`, `reasons`, and the pods artifact path of each member's pod JSON and log.
10. `producer_counts`: per configuration, per repeat, `ok`, `loss`, `phantom`, `reported_failure`, `duplicate`, `reorder` from `repeats[n-1].counts`.
11. `broker_connection_counts`: per configuration, per repeat, the candidate's `broker_count` without `client_id`; plus `consumer_members`: `"not captured"` (the candidates record no consumer broker count; the members' `statistics` rows hold only consumer group fields, docs/operations/verifier-contract.md line 128).
12. `archives`: per configuration, `archive_complete`, `gaps`, the count of `expected_units`, and the manifest's SHA-256.
13. `environment`: `namespace_sku` `"Premium"`, `processing_units` 1, `region` `"uksouth"`, each read from the job log lines of R1.3; `node_size` `"Standard_D4ds_v5"` with `node_size_source` `"inferred from infra/cluster/aks.tf line 44 (the workload pool) at the run head; not captured by the run"`; `nodes_by_configuration` from the pods artifacts.
14. `versions`: the candidates' `versions`, which must be equal across C0 and C1.
15. `timings`: per configuration, the candidate's `timings`, and the two job windows of section 1.
16. `mutation_acceptance`: `fast` (run 50537578198, commit, `suite`, `measurement_complete`, `break_passed`, numerator, denominator, summary ZIP SHA-256) and `full_suite` (run 50543786091, the same fields, and `prove` `"equivalent"` with `source` the URL of control action 7877787448), and `relevance_check`, the output of acceptance command A3 as the implementer ran it (held as a typed value, as the C14 precedent's `MUTATION_RELEVANCE`).
17. `inputs`: one entry per pinned input of R1.1, `name`, `source`, `sha256`.

### 3.3 `results/K02/2026-12-18.md`

#### 3.3.1 Opening

The first line is exactly:

```
# K02: at a 200 millicore CPU limit the consumer was throttled in every repeat and `Environment.ProcessorCount` followed the limit; no member's partitions were assigned, revoked or lost during the steady run
```

Then one empty line and exactly this paragraph (three sentences, docs/agents/factory-scenarios.md "Evidence pack" and AGENTS.md "Writing standards"), with the percentages computed as in 3.3.3:

```
In run 50249211496 on Event Hubs Premium, a consumer whose processing spent 200 ms of CPU time per message was throttled in 50.2 % to 78.2 % of its CPU periods at a 200 millicore limit in all five repeats, and `Environment.ProcessorCount` read 1 there and 2 at 1500 millicores, the limit rounded up, so the proposed verdict is `confirmed`. Neither member's partitions were assigned, revoked or lost during the steady run in any of the ten repeats, and no member recorded a consumer error, so H2 is contradicted and H3 is not tested; missed heartbeats are not observed directly. Only the subject's limit was lowered, from 1500 to 200 millicores, with the witness kept at 1500 millicores, and the workload is synthetic.
```

Then one empty line and `Proposed verdict: \`confirmed\`.` on its own line.

#### 3.3.2 Sections, in this order

1. `## In plain words`: what was run and what it shows, with no number that the tables below do not hold.
2. `## What was tested`: the configurations (C0: subject 1500 millicores; C1: subject 200 millicores; witness 1500 millicores in both; 4Gi memory), the processing, the 480000 ms window and 30000 ms completion deadline as policy values, and the five repeats per configuration, from `scenarios/K02/expected.yaml` `assessment_rules`.
3. `## What Microsoft, Kubernetes, the Linux kernel and librdkafka say`: the statements of section 9, each with its source and pinned version.
4. `## Results by repeat`: one table per configuration, one row per repeat, with for each member: `cpu_max`, `processor_count`, thread pool minimum and maximum, `nr_throttled`, `nr_periods`, the throttled share (3.3.3), `throttled_usec`, processed rows, longest processing in milliseconds to one decimal, steady assigned/revoked/lost, steady error rows, statistics rows, last `rebalance_cnt` and its reasons.
5. `## Hypotheses`: H1, H2, H3 and H5, each with its question, its rule as `expected.yaml` states it, the values it reads, and its outcome. H1 also states the narrowest margin: in C1 repeat 1, `nr_throttled` 1989 against a threshold of 1982 (half of 3964), which the generator computes.
6. `## Recorded only`: H4 (lost partitions), the librdkafka statistics (3.4), the thread pool sizes, the baseline throttling and baseline steady errors, `processed_again`, and the `committed_never_processed` finding (absent for this run, stated as absent).
7. `## Producer side, run timestamps and broker connections`: the producer counts per repeat; that broker connection counts are the load generator producer's only and lower bounds; that consumer broker counts are not captured.
8. `## Run validity and evidence`: per repeat validity; links to the six artifacts and two job logs of section 1, by URL; each member's pod JSON and log path inside the pods artifact; that the 20 consumer container logs are empty files and the exit outcomes come from the pod JSON.
9. `## Environment and versions`: the values of 3.2 items 13 and 14, with the node size stated as inferred, not captured.
10. `## Mutation acceptance`: the fast and full-suite runs of section 1, the `prove` result with its source comment, and the relevance check.
11. `## Not tested`: every CPU limit other than 1500 and 200 millicores; production-shaped CPU load; a throttled witness or a throttled group (only the subject's limit was lowered); missed heartbeats directly (no librdkafka statistic counts them).
12. `## Sources`.

#### 3.3.3 Required statements

The report states each item of `expected.yaml` `verdict.text_must_state` (lines 154 to 179 at the base commit) in substance, each in one place, with the item's facts unchanged: the subject limits, processing and window policy; that the verdict covers the documented half (`ProcessorCount` under a CPU limit) and that H2 and H3 report what happened at two limits with no primary source linking CPU throttling to librdkafka heartbeats; that missed heartbeats are not observed directly and a steady rebalance or lost assignment with its reason is the evidence; the synthetic workload of 4 messages per second for 150 s with 200 ms of CPU-bound processing per message on the subject; that only 1500 and 200 millicores are tested on the subject and the witness keeps 1500 millicores, so a rebalance would show the effect of one throttled member; that each node is a Standard_D4ds_v5 with 4 vCPUs, so the processor count is the limit rounded up only because the limit is below 4 cores.

Percentages: the throttled share of a member in a repeat is `nr_throttled * 100 / nr_periods`, computed with `decimal.Decimal` from the two integers and rounded to one decimal place with `ROUND_HALF_UP`, printed with one decimal and followed by ` %`. The README and opening range is the lowest and highest C1 subject share, written `<low> % to <high> %`. For this run: C1 subject shares 50.2, 71.0, 73.6, 78.2 and 76.2; range `50.2 % to 78.2 %`.

Words: no number that is not a candidate value, a value computed from candidate values by the generator, a pinned source line, or a value of section 1 with its read (AGENTS.md hard safety rule 11). No sentence says that a rebalance happened during the steady run.

### 3.4 The librdkafka statistics (Q1)

Facts the report states, each computed by the generator from the candidates: in C1 repeats 2 to 5 the witness's last `rebalance_cnt` in its span is 3 with reasons `["rebalance in progress"]`; in C1 repeat 1, in every C0 repeat, and for the subject in every repeat, it is 1 with no reason; in every repeat both members' steady `assigned`, `revoked` and `lost` are 0.

Sources the report cites: librdkafka v2.16.0 STATISTICS.md line 211, `rebalance_cnt` "Total number of rebalances (assign or revoke).", of type `int`, which line 42 defines as "Integer counter (64 bits wide). Ever increasing."; line 212, `rebalance_reason` "Last rebalance reason, or empty string."; docs/operations/verifier-contract.md line 128, `last_rebalance_cnt` is "the `cgrp_rebalance_cnt` of the last of them", the member's statistics rows in its span. So the value counts every rebalance since the client started, including those before the steady span, and the reason is the last one, whenever it happened.

Statement the report makes, labelled inference: the witness's two further assign or revoke callbacks in C1 repeats 2 to 5 happened before the steady span, because the member appends one `partition_event` row for each assigned, revoked or lost callback (`src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingWorker.cs` lines 75 to 77 and 315 to 332) and neither member has such a row in the span. A likely cause, also inference: in those repeats the throttled subject joined the group after the witness had been assigned every partition, so the witness gave up half of them once before readiness. The run's candidates do not record when the callbacks happened; the per-row records are in the run's Azure archive, which no agent session reads (AGENTS.md hard safety rule 3).

Under Q1 (A), recommended, that is the whole treatment. Under Q1 (B), before the pull request is built, Hari runs `witness-rows.sh` (2.1 item 6), a read-only Azure CLI script in the form of the C14 precedent's `double-processed-partitions.sh`, which takes the archive's storage account name as its argument and prints, for the witness of each C1 repeat 2 to 5 under prefix `v1/05cca2dd74dcaf2553fcff49819e0a5553e1059e/50249211496/1/k02-50249211496-1/C1/`, the `row_sequence`, `time` and `event` of every `partition_event` row and the `row_sequence`, `time` and `cgrp_rebalance_cnt` of every `statistics` row, and the member's start-snapshot row sequence. The control session records the output in a `## Control action`; the generator holds those values as typed constants, checks their shape and cites that comment, and the report states the measured times in place of the first inference. The implementer writes the script and hands off to Hari to run it; it never reads Azure.

### 3.5 Generator `make_results.py`

Python 3 standard library only, run as `python3 -I`. Command line, as the C14 precedent: `--inputs DIR` writes the three outputs of 2.1 items 1 to 3; `--check` regenerates in memory and compares byte for byte with the committed files, printing `PASS check` and exiting 0, or naming each differing file and exiting 1; `--self-test` runs the predicate cases of section 6 and prints `PASS self-test: <n> predicate checks`, or the failing case and exit 1. `--check` reads the same inputs directory as `--inputs` (the inputs are not committed).

### 3.6 `receipt.md`

As the C14 precedent's receipt: how the evidence was produced; the inputs with their SHA-256 values and sources; the generator commands and their outputs; the mutation acceptance and relevance check; the sources read for the report with the date and tool; the unreachable cases (R8). It names this plan as the specification.

## 4. Requirements

- R1 Inputs.
  - R1.1 WHEN the generator runs with `--inputs DIR`, THEN it reads exactly these files from DIR and checks each SHA-256 against its pin before writing anything: the six artifact ZIPs of section 1, the two job logs of section 1, and the two mutation summary ZIPs of section 1. WHEN any file is missing or its hash differs, THEN it prints the file name and exits 1 and writes nothing.
  - R1.2 It reads `scenarios/K02/expected.yaml`, `scenarios/K02/scenario.yaml` and `infra/cluster/aks.tf` with `git show 05cca2dd74dcaf2553fcff49819e0a5553e1059e:<path>` and checks the two scenario hashes of section 1. WHEN a hash differs, THEN it exits 1.
  - R1.3 It reads the namespace capacity, region and SKU from the job logs, with colour escapes stripped, at these lines, each of which must hold its token: `probe.log` 1627 `capacity` with value 1, 1636 `uksouth`, 1642 `Premium`; `full-C3.log` 1399 `capacity` with value 1, 1408 `uksouth`, 1414 `Premium` (read by this session on 2026-12-20). The implementer confirms that each line belongs to the Event Hubs namespace resource in the Terraform plan and records the resource address line in the receipt. WHEN a token is absent, THEN the generator exits 1.
  - R1.4 It reads `infra/cluster/aks.tf` line 44 and requires the tokens `workload` and `Standard_D4ds_v5`.
- R2 Validity. WHEN either candidate's `status` is not `complete_valid`, its `gate` is not null, its `synthetic` is not true, its `source_commit` is not the run head, its `run_id` is not `k02-50249211496-1`, it has other than five repeats numbered 1 to 5, or any repeat's `status` or `consumer.status` is not `complete_valid`, THEN the generator exits 1. WHEN either archive manifest's `archive_complete` is not true or its `gaps` is not empty, THEN it exits 1. WHEN any consumer pod's phase is not `Succeeded`, or its container did not end `Completed` with exit code 0, THEN it exits 1. (Each holds for this run; a failure means the inputs are not the ones this plan read, and the implementer stops, section 11.)
- R3 Hypotheses, exactly as `scenarios/K02/expected.yaml` states them, from candidate values only. A repeat is counted when its `status` is `complete_valid` (`assessment_rules.counted_repeats`). For a member m in a repeat, `events(m)` is `steady_events.assigned + steady_events.revoked + steady_events.lost`.
  - R3.1 H1. WHEN all 5 C1 repeats are counted and in each `2 * subject.throttling.nr_throttled >= subject.throttling.nr_periods`, THEN `holds`. WHEN all 5 are counted and in at least one `2 * nr_throttled < nr_periods`, THEN `contradicted`. Otherwise `inconclusive`. Integer arithmetic only.
  - R3.2 H2. WHEN H1 holds, all 5 C0 repeats are counted with `events(m)` 0 for both members in each, and in at least one counted C1 repeat some member has `events(m) >= 1`, THEN `holds`. WHEN H1 holds and in all 5 counted C1 repeats both members have `events(m)` 0, THEN `contradicted`. Otherwise `inconclusive`.
  - R3.3 H3. A C1 repeat shows a steady rebalance when it is counted and some member has `events(m) >= 1`. WHEN at least one C1 repeat shows one and in every such repeat both members have `steady_errors.rows` 0, THEN `holds`. WHEN in at least one such repeat some member has `steady_errors.rows >= 1`, THEN `contradicted`. Otherwise `not_tested`.
  - R3.4 H5. WHEN all 5 repeats of C0 and of C1 are counted and in each the witness's `processor_count` is 2 and the subject's is 2 in C0 and 1 in C1, THEN `holds`. WHEN all are counted and in at least one a member's `processor_count` differs from that, THEN `contradicted`. Otherwise `inconclusive`.
  - R3.5 H4, statistics, thread pool, baseline throttling, baseline steady errors and `processed_again` are recorded only, as 3.2 item 7 lists, and enter no outcome.
  - R3.6 `committed_never_processed`: WHEN at least one counted repeat has `consumer.counts.committed_never_processed >= 1`, THEN `present` true, and the report states it on its own line with the repeats and counts and that it does not change the verdict (the candidates hold no partitions for it; the report says so). Otherwise `present` false and the report states it as absent.
- R4 Verdict, as `expected.yaml` `verdict` states it, evaluated in this order: WHEN fewer than 5 repeats of either configuration are counted, or H1 is `inconclusive`, THEN no verdict; WHEN H1 is `contradicted`, THEN `untestable`; WHEN H1 holds and H5 holds, THEN `confirmed`; WHEN H1 holds and H5 is `contradicted`, THEN `contradicted`. WHEN none applies, THEN no verdict. The predicate function returns all five outcomes; R7 decides what the generator does with them.
- R5 Control-session reading as a check. The generator holds, as typed constants, the values of the table of control action 7851331158 (per repeat: subject `cpu_max`, subject `processor_count`, subject `nr_throttled` and `nr_periods`, witness `processor_count`, steady events sum per member, steady error rows per member, witness last `rebalance_cnt` and reasons) and its reading (H1 holds, H2 contradicted, H3 not_tested, H5 holds). WHEN its own recomputation differs from any of them, THEN it exits 1 naming the value.
- R6 Outputs. The generator writes 3.1, 3.2 and 3.3 exactly. The numbers in the README row and the report are formatted from computed values, not typed in; the literal sentences of 3.1 and 3.3.1 are templates whose only variable parts are the two percentages.
- R7 Outcome for this run. WHEN the computed verdict is `confirmed` and the hypotheses are H1 `holds`, H2 `contradicted`, H3 `not_tested`, H5 `holds`, THEN the generator writes the outputs. WHEN any differs, THEN it exits 1 and the implementer stops (section 11): the literal text of 3.1 and 3.3.1 assumes these outcomes.
- R8 Unreachable cases, stated in the receipt: a candidate changed after the run that still hashes to its pin; the `prove` output (held from control action 7877787448, not recomputed); the artifact expiry dates and the cited source line numbers (recorded from reads, not recomputed except the job log and `aks.tf` tokens); anything only the Azure archive holds.
- R10 Mutation inputs on `main`. WHEN the implementer starts building, and again before it marks the pull request ready, `git diff --name-only 998ccc67fc0bf087a90bef60d337e6f0f41a97f2 origin/main` lists a mutation input, THEN it stops (section 12). A mutation input here is any path or file that [decision 7873957938](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7873957938) lists, or that docs/agents/factory-scenarios.md "Evidence pack" (line 20 at the base commit) names as a mutation input. Basis: that paragraph requires "a later passing applicable run" after such a change, and docs/operations/verifier-mutation.md line 839 places the full-suite check on the acceptance campaign's commit.
- R9 Pull request. The description follows the template and docs/agents/pull-requests.md rule 7, links this plan revision and its approval, and lists under "Least sure about" at least: the H1 margin of 7 periods in C1 repeat 1; the inference of 3.4; that the node size is inferred, not captured. It asks for the `verdict` label (the session applies it when creating the pull request) and leaves the merge to Hari.

## 5. Invariants and safety rules

- No file outside 2.1 changes; `scenarios/K02/expected.yaml` and every verdict rule stay byte for byte as on `main` (AGENTS.md "Verdict integrity"). A computed outcome that differs from R7 is a finding for Hari, never a reason to edit a rule or a value.
- No session reads Azure or holds Azure credentials (AGENTS.md hard safety rule 3). No workflow is dispatched by this pull request or its session.
- The results files are the evidence-pack files docs/agents/factory-scenarios.md "Evidence pack" requires, written by the committed generator and reproduced by `--check`, as in the C14 precedent; no other program output is committed (docs/agents/pull-requests.md rule 8).
- Every number in the published files traces to a pinned input, a computation over pinned inputs, or a cited source line (AGENTS.md hard safety rule 11; "Code Review Rules", the P1 on untraceable numbers).
- ASCII punctuation only, metric units, one idea per sentence (AGENTS.md "Writing standards").

## 6. Test map

The generator's `--self-test` covers each predicate below, at, below and above each boundary, with empty input. Each case builds synthetic repeats in which every value the predicate does not test is the valid value of this run, so another field cannot mask the case.

| Requirement | Case | Expected |
|---|---|---|
| R3.1 | 5 C1 repeats counted, each `(nr_throttled, nr_periods)` = (1982, 3964) | `holds` (boundary equal) |
| R3.1 | as above, one repeat (1981, 3964) | `contradicted` |
| R3.1 | as above, one repeat (1983, 3964) | `holds` |
| R3.1 | 4 C1 repeats counted, all (3000, 4000) | `inconclusive` |
| R3.1 | no repeats | `inconclusive` |
| R3.2 | H1 holds; C0 all `events` 0; C1 repeat 3 subject `events` 1 | `holds` |
| R3.2 | H1 holds; C0 and C1 all `events` 0 | `contradicted` |
| R3.2 | H1 holds; C0 repeat 2 witness `events` 1; C1 repeat 3 subject `events` 1 | `inconclusive` |
| R3.2 | H1 holds; C0 repeat 2 witness `events` 1; C1 all 0 | `contradicted` |
| R3.2 | H1 `contradicted`; C1 repeat 3 subject `events` 1 | `inconclusive` |
| R3.3 | no C1 repeat with `events` >= 1 | `not_tested` |
| R3.3 | C1 repeat 2 witness `events` 2, all `steady_errors.rows` 0 | `holds` |
| R3.3 | C1 repeat 2 witness `events` 2, subject `steady_errors.rows` 1 | `contradicted` |
| R3.3 | C1 repeat 2 `events` 0 and subject `steady_errors.rows` 1; no repeat with `events` >= 1 | `not_tested` |
| R3.4 | all 10 counted, witness 2, subject 2 in C0 and 1 in C1 | `holds` |
| R3.4 | as above, C1 repeat 5 subject 2 | `contradicted` |
| R3.4 | as above, C0 repeat 1 witness 1 | `contradicted` |
| R3.4 | 4 C0 repeats counted | `inconclusive` |
| R4 | H1 holds, H5 holds, 10 counted | `confirmed` |
| R4 | H1 holds, H5 contradicted | `contradicted` |
| R4 | H1 contradicted, H5 holds | `untestable` |
| R4 | H1 inconclusive | no verdict |
| R4 | 4 C0 repeats counted, H1 holds | no verdict |
| R3.6 | every `committed_never_processed` 0 | `present` false |
| R3.6 | C0 repeat 4 `committed_never_processed` 1 | `present` true |
| 3.3.3 | (1989, 3964), (1, 2919), (0, 2896), (3115, 3984), (1, 20) | `50.2`, `0.0`, `0.0`, `78.2`, `5.0` |
| 3.3.3 | (1, 8) (12.5 exactly), (1, 3) | `12.5`, `33.3` |
| 3.3.3 | (1, 16) (6.25, half up) | `6.3` |

On the run's inputs (`--inputs`), the generator's outcome is: H1 `holds`, H2 `contradicted`, H3 `not_tested`, H5 `holds`, verdict `confirmed`, `committed_never_processed` `present` false, every `processed_again` 0, C1 subject shares `50.2`, `71.0`, `73.6`, `78.2`, `76.2`, C0 subject shares `0.0`, `0.1`, `0.0`, `0.0`, `0.0`, witness shares `0.0` in every repeat, and R5 passes. These values were computed by this session from the candidate ZIPs on 2026-12-20.

No existing test changes, and the plan adds no check to repository code: the generator's checks guard only its own inputs. The standing fixture rule of plan rule 2 does not apply.

## 7. Deployment assumptions

None. Every fact the pull request publishes is read from pinned run artifacts, `git` objects or cited documentation; no deployed behaviour is assumed beyond what the run recorded. The one point the records cannot show is the timing of the witness's pre-span callbacks (3.4), which is Q1, not an assumption: the report states it as inference under (A) or as a measured value under (B).

## 8. Acceptance commands

- A1. `python3 -I docs/operations/evidence/issue-922-k02-verdict/make_results.py --inputs "$IN"`, then `--check --inputs "$IN"` and `--self-test`. Evidence: `PASS check`; `PASS self-test: <n> predicate checks` with n at least 29 (the rows of section 6); exit 0 each.
- A2. `python3 -m json.tool results/K02/2026-12-18.json > /dev/null`. Evidence: exit 0.
- A3. `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --base $(git merge-base origin/main HEAD) --head HEAD --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`. Evidence: `"status": "not_applicable"` (the pull request changes no mutation input).
- A4. `git diff --name-only $(git merge-base origin/main HEAD) HEAD` lists exactly the files of 2.1 items 1 to 5 (and item 6 under Q1 (B)); `sha256sum scenarios/K02/expected.yaml` prints the hash of section 1; `git diff --name-only 998ccc67fc0bf087a90bef60d337e6f0f41a97f2 origin/main`, run at the start of the build and before marking the pull request ready, lists no mutation input (R10). Evidence: the outputs.
- A5. `npm run check:docs` (docs/agents/pull-requests.md rule 8). Evidence: no warning in a changed file, or each explained in the pull request.
- A6. `grep -c '^| K02 |' README.md` prints 1, and `sed -n 80p README.md` equals 3.1. Evidence: the outputs.

## 9. Sources

Read on 2026-12-20 with `curl` by this session (no Context7 or other documentation tool is available here); each quote checked in the downloaded text.
- P1: librdkafka v2.16.0 [STATISTICS.md](https://github.com/confluentinc/librdkafka/blob/v2.16.0/STATISTICS.md), raw file SHA-256 `a59fa89d915006a205f26e4894ae5962157112776863b8e88782395dc5f516d5`: line 42 "int - Integer counter (64 bits wide). Ever increasing."; line 211 `rebalance_cnt | int | | Total number of rebalances (assign or revoke).`; line 212 `rebalance_reason | string | | Last rebalance reason, or empty string.`
- P2: [Environment.ProcessorCount](https://learn.microsoft.com/en-us/dotnet/api/system.environment.processorcount), Remarks: "On Linux and macOS systems for all .NET versions ... this API returns the minimum of: The number of logical processors on the machine. ... If the process is running with a CPU utilization limit, the CPU utilization limit rounded up to the next whole number." and "The value returned by this API is fixed at .NET runtime startup for the process lifetime." Page text, no version.
- P3: Kubernetes [Resource Management for Pods and Containers](https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/): "cpu limits are enforced by CPU throttling. When a container approaches its cpu limit, the kernel will restrict access to the CPU corresponding to the container's limit." Page text, no version.
- P4: Linux [cgroup-v2.rst](https://github.com/torvalds/linux/blob/e1a93c1918306748a44cba93fdb3acc0cbfc2c68/Documentation/admin-guide/cgroup-v2.rst) at `e1a93c19`, raw file SHA-256 `0778b37810a75c6b32975413333fdfe328df7ade2c81bd029ea8acf06961d6ad`: `cpu.stat` lists `nr_periods`, `nr_throttled` and `throttled_usec` (lines 1157 to 1159); `cpu.max` "The maximum bandwidth limit. It's in the following format:: $MAX $PERIOD" (lines 1214 to 1220).
- The remaining `expected.yaml` sources (librdkafka CONFIGURATION.md v2.16.0 and the Ddsv5 size page) are cited by the report as run plan section 9 and 3B.1 read them; the implementer re-reads each at its pinned version before citing a line (docs/agents/pull-requests.md rule 1).
- Repository: the files of section 1 and the reading list at the base commit; the run, job, artifact and mutation reads of section 1.

## 10. Plan-check answers

(a) Effort that scales with an unknown number: none. Ten repeats, two members, two job logs, ten pinned inputs, fixed self-test cases. No run is dispatched.

(b) Stricter than the parent: R2 fails the generator on any invalid candidate, repeat, archive or pod, where `expected.yaml` would count fewer repeats; that is a stop for a different input set, not a different rule (the run plan sets no verdict-step rule). R7 fails on any other outcome because 3.1 and 3.3.1 are literal text for this outcome.

(c) Dependencies neither on `main` nor in the pull request: the run's artifacts and job logs (section 1, read and hashed by this session), retained until 2027-03-18T07:34:22Z (artifacts) and as GitHub keeps job logs; the mutation summary artifacts (expiring 2027-03-19); the `prove` output, which only control action 7877787448 records. Under Q1 (B), the archive rows Hari reads.

(d) Routes, at `998ccc67`:
- `.NET verification` (`.github/workflows/dotnet-verification.yml`): `scope-gate` runs `scripts/docs-skip-gate.py`, whose docs-only rule admits only root docs and `docs/**.md` (lines 17 and 137 to 138), so a `.py` under `docs/operations/evidence/` and `results/*.json` make the run not docs-only and every test runs; no test reads `results/K02/` or the evidence folder (`git grep -l 'results/K02\|issue-922-k02-verdict'` over `tests/`, `scripts/`, `src/` finds none, run 2026-12-20). The gate-route gates G2 to G4 (`scripts/gate-route.py` line 82) cover verifier tests, and build files; the pull request touches neither. The C14 precedent, pull request 903 with the same file classes (`results/C14/*`, README.md, `docs/operations/evidence/issue-846-c14-verdict/*`), merged as `461efee1`, so the route accepted that shape.
- `Lifecycle verification` and `Codex review gate`: required status checks (docs/agents/factory-implementation.md line 36). Lifecycle verification judges `infra/`, which the pull request does not change; the Codex review gate depends on review outcomes, which are judgements, not a route.
- Mutation acceptance (docs/agents/factory-scenarios.md "Evidence pack"): `results/` and README.md are not mutation inputs, so the latest applicable run is DW1 (50537578198 on `998ccc67`), which passed; A3 shows `not_applicable` for this pull request.
- The full-suite check (docs/operations/verifier-mutation.md "Full-suite check before publication" steps 1 and 2, lines 839 to 840): `prove` `equivalent` on DW2 (50543786091) on the acceptance campaign's commit `998ccc67`.
- Merge: `results/` and README.md are protected, so Hari's approving review and merge (AGENTS.md GOVERNANCE "Merge rule").

(e) Checks this plan defines: R1 (hash pins; inputs are the downloaded bytes, the pins are constants of the generator fixed from this plan), R2 (validity; it reads the candidates, archive manifests and pod JSON and compares with constants), R3 and R4 (the hypothesis predicates; inputs are candidate values, and the rules and thresholds are constants from `expected.yaml`, read independently of the data by hash pin), R5 (constants from control action 7851331158), R7 (constants of this plan). No check selects its rule or expected value from the data it judges.

## 11. Open questions for Hari

1. How the report treats the witness's librdkafka statistics in C1 repeats 2 to 5 (3.4). The value 3 is a counter since the client started, so it does not by itself show a rebalance in the steady span, and neither member has a partition event row there.
   - (A) Recommended: publish the facts and sources of 3.4 and label as inference that the two further callbacks came before the steady span, most likely when the subject joined late. No Azure read; the verdict, H2 and every published number are unaffected.
   - (B) Before building, the implementer writes `witness-rows.sh` and hands off; Hari runs it in Azure Cloud Shell against the C1 archive, as for C14; the report then states the measured callback times. Cost: one handoff and Hari's time; it turns an inference into a measurement on a recorded-only line.

## 12. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope: any file outside 2.1, any literal of 3.1 or 3.3.1, any key or order of 3.2, any predicate or verdict rule of R3 and R4, any pinned hash of section 1. It also stops when R1 to R5 fail on the downloaded inputs, when R7 finds another outcome, when a source of section 9 no longer says what this plan quotes, and when `main` has changed `scenarios/K02/`, `results/K02/` or README.md line 80 since the base commit. It also stops when R10 finds a mutation input changed on `main` since `998ccc67`: the publication then needs a later passing acceptance run and full-suite check, which the control session dispatches only under a new decision, and the generator's pinned mutation inputs change.

## 13. Size estimate

Estimate dated 2026-12-20, from the C14 precedent's files (`git diff --stat` of `461efee1`: 6 files, 5071 insertions) and the K02 candidates' size, not measured: about 550 lines of generator, about 3600 lines of results JSON (the two candidates pretty-printed are 1659 and 1667 lines, computed by script), about 150 lines of report, about 50 lines of receipt and 1 README line; 5 files (6 under Q1 (B), with about 40 lines of script).

## Reading list

```reading-list
base 998ccc67fc0bf087a90bef60d337e6f0f41a97f2
change results/K02/2026-12-18.json
change results/K02/2026-12-18.md
change README.md
change docs/operations/evidence/issue-922-k02-verdict/make_results.py
change docs/operations/evidence/issue-922-k02-verdict/receipt.md
change docs/operations/evidence/issue-922-k02-verdict/witness-rows.sh
section README.md lines 9-12
section README.md line 80
section scenarios/K02/expected.yaml lines 1-186
section docs/agents/factory-scenarios.md heading Evidence pack
section docs/agents/factory-control.md heading Plan approval
section docs/agents/factory.md lines 128-133
section docs/agents/pull-requests.md heading Rules
section docs/agents/factory-implementation.md line 36
section docs/operations/verifier-mutation.md heading Full-suite check before publication
section docs/operations/verifier-contract.md line 128
section src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/K02Judgement.cs lines 47-100
section src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingWorker.cs lines 70-80
section src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingWorker.cs lines 315-332
section infra/cluster/aks.tf lines 35-51
section .github/workflows/scenario.yml lines 545-547
section .github/workflows/dotnet-verification.yml lines 15-38
section scripts/docs-skip-gate.py lines 130-140
section scripts/gate-route.py lines 80-83
section docs/operations/evidence/issue-846-c14-verdict/make_results.py lines 62-97
section docs/operations/evidence/issue-846-c14-verdict/receipt.md lines 1-51
section results/C14/2026-12-13.md lines 1-6
section AGENTS.md heading Verdict integrity
section docs/blueprint.md line 748
section scenarios/K02/scenario.yaml lines 1-43
section results/C14/2026-12-13.json lines 1-40
section scripts/decision-log.py lines 1-20
section scripts/issue-context.py lines 1-20
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py lines 5973-5990
section tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json lines 1-10
```
