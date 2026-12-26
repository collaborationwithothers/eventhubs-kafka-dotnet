Revision: 2

Changes since revision 1 (`c331bad9a53b791c0ed7c3e80962e64e7823d1f0`), for [plan check 8104716718](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1023#issuecomment-8104716718):
- Finding 1: the README row, the opening and 3.3.2 items 4 and 7 no longer call every reconnect planned or client-caused.
- Finding 2: R9's second comparison covers the whole verifier except the two places that pull request 1047 changes.
- Finding 3: `dns_collection` loses three keys that nothing reads.
- Finding 4: Q2 names the exception it may need, and recommends the route that avoids it. P1 follows. Q1 is unchanged.
- The non-blocking points: seven self-test cases, the wording of 3.3.2 item 1, the P3 quote and the reading list.

Findings 1 to 3 change published wording, a check and a JSON contract, so this revision gets a fresh check.

# k04-verdict: K04 evidence pack and proposed verdict for scenario.yml run 51993562432

This plan covers one pull request, `k04-verdict`, labelled `verdict`. It publishes the evidence pack of the K04 DNS run and proposes the verdict `confirmed`, which the approved rules of `scenarios/K04/expected.yaml` give for that run. The verdict, the published wording and the merge are Hari's (AGENTS.md "Verdict integrity").

Base commit: `main` at `2ac3be69773487fec0fe02e56945d94a925bd5b4`. Every repository citation is read at that commit unless another is named. Plan branch `claude/1023-plan`. "Run plan" means `items/1023/plan-k04-run.md` at `5952237b6e7eb8ff89869ee4e27540baab8e709c`, approved in [8086745406](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1023#issuecomment-8086745406). "Precedent" means the K03 consumer pack: `results/K03/2026-12-22.*` and `docs/operations/evidence/issue-946-k03-verdict/`. It is a format example and binds nothing beyond what this plan pins.

## 1. Goal and authority

Goal. After the merge, `results/K04/2026-12-26.json` and `.md` hold the K04 evidence pack, the K04 row of README.md is published, and a committed script recomputes every measured value from pinned run artifacts and reproduces the files byte for byte.

The issue's `Outcome`:

> A published result says how many DNS queries one resolution of the Event Hubs name costs under `ndots:5` on our cluster, and how many queries follow a reconnect with `broker.address.ttl` at 1000 and at 0.

The issue's `Acceptance criteria`. The issue lists them as bullets; the numbers are this plan's.

> 1. A smoke on our cluster has recorded each open point under "Why" that needs the cluster, before the scenario's reconnect cause and expected outcome are approved.
> 2. The scenario run has two configurations that differ only in the subject's `broker.address.ttl`, 1000 and 0.
> 3. Each counted query is attributed to a member by its pod IP address.
> 4. The published result says how a reconnect was shown, and does not present a disconnection alone as a reconnect.
> 5. Hari has approved what is published from the DNS query logs. No name outside that approval appears in a public artifact, issue or file.
> 6. The plan states whether the query logs are ingested into Log Analytics, and at what cost.
> 7. CoreDNS query logging is off after every run that turned it on, whether the run passed or failed.
> 8. The published result states as not tested: a reduced `ndots` or a trailing-dot name, and an address change behind the Event Hubs name during a run.
> 9. Each Azure dispatch, smokes included, followed a passing rehearsal of the same `main` commit, and the plan states what that rehearsal cannot show.

| Criterion | Where it is met |
|---|---|
| 1 | Smoke run 51834961946, recorded in [8075732942](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1023#issuecomment-8075732942) before approval 8086745406 |
| 2 | `scenarios/K04/scenario.yaml` `configurations`: only C1 sets `broker.address.ttl`; R1 pins the file |
| 3 | docs/adr/ADR-022.md "DNS evidence"; R2 checks each member's pod UID against its evidence |
| 4 | 3.3.2 items 4 and 5 |
| 5 | Approval 8086745406, Q4; section 5; 1.2 |
| 6 | Not measured, as risk D1 accepts by name: no Container Insights agent ConfigMap was present (`agent_config_present` false in both phases), and Microsoft's agent default excludes `kube-system`. So no ingestion and no cost is expected, and the price was not read (run plan section 7, D1). 3.3.2 item 9 says so |
| 7 | 1.2, and R2 |
| 8 | 3.3.4 |
| 9 | 1.2 |

### 1.1 The run

Run [51993562432](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/51993562432) of `.github/workflows/scenario.yml`, scenario `K04`, on `main` at `2ac3be69773487fec0fe02e56945d94a925bd5b4`, attempt 1, event `workflow_dispatch`, conclusion `success`, created 2026-12-26T18:58:57Z, updated 2026-12-26T22:07:52Z. Read through `GET actions/runs/51993562432` on 2026-12-26. The six artifacts were downloaded through `GET actions/artifacts/<id>/zip`. Each ZIP's SHA-256 equals the `digest` GitHub lists. All expire at 2027-03-26T18:58:58Z.

| Artifact ID | Name | SHA-256 of the ZIP |
|---|---|---|
| 17932353906 | `k04-C0-candidate-51993562432-1` | `4c82c74cccf09c24d8eaf55305966b1ca4a9afb3f4f5d3403f964c0082cded4d` |
| 17937297384 | `k04-C1-candidate-51993562432-1` | `4c1a6c98332fb31edfca2aac2d6c03ddedcb86e42ffba375b6ffe397799e2a9e` |
| 17934068162 | `k04-C0-archive-51993562432-1` | `d3fcbec629665da366e879d07a3cdb03421345860e04ad1091c6fe7a3d2b18ad` |
| 17938227997 | `k04-C1-archive-51993562432-1` | `2190fc30ff0a9fffa146626db0f8e08cb3026b3c0aae8d2e9e950ae485ddac09` |
| 17933335993 | `k04-C0-pods-51993562432-1` | `b4dee3a2401a66c472860464058d235a447a90f4b697e19cd668349d96916879` |
| 17937268686 | `k04-C1-pods-51993562432-1` | `efaceeb544c1cf26e2f1ed47937c73623404388dbacdc0b6d03868c896406f13` |

Its two job logs, saved unchanged from `GET actions/jobs/<id>/logs`:

| Job | Phase | Window | File and SHA-256 |
|---|---|---|---|
| 160757178199 `probe` | C0 | 2026-12-26T19:19:03Z to 20:36:00Z | `probe.log` `b3e9c75dcf6fc4d1d98a06071a11c314e84321e4f77f392b91c0184d3410d3a4` |
| 160794263580 `full-C3` | C1 | 2026-12-26T20:56:04Z to 22:07:51Z | `full-C3.log` `99ddb30c3972e339d9d28dc2321d3d7c7e530cf5bf4e7daa49bf0c914f5597c4` |

What they hold, computed by this session's script on 2026-12-26. S is the subject and W the witness. "Attempts" is `connections.connects`, "extra" is attempts less `handles` less `reconnects`.

| | S attempts | S reconnects | S extra | S resolutions | S Event Hubs queries | `queries_per_reconnect` | W attempts | W reconnects | W resolutions | W Event Hubs queries | Other queries S / W |
|---|---|---|---|---|---|---|---|---|---|---|---|
| C0 1 | 61 | 41 | 3 | 62 | 620 | null | 23 | 6 | 24 | 240 | 80 / 80 |
| C0 2 | 59 | 40 | 2 | 60 | 600 | null | 22 | 5 | 23 | 230 | 80 / 80 |
| C0 3 | 61 | 41 | 3 | 62 | 620 | null | 23 | 6 | 24 | 240 | 80 / 80 |
| C0 4 | 57 | 40 | 0 | 58 | 580 | 10.0 | 22 | 5 | 23 | 230 | 80 / 90 |
| C0 5 | 60 | 40 | 3 | 61 | 610 | null | 22 | 5 | 23 | 230 | 90 / 80 |
| C1 1 | 60 | 40 | 3 | 61 | 610 | null | 24 | 7 | 25 | 250 | 80 / 80 |
| C1 2 | 63 | 42 | 4 | 64 | 640 | null | 23 | 6 | 24 | 240 | 80 / 80 |
| C1 3 | 67 | 46 | 4 | 68 | 680 | null | 17 | 0 | 18 | 180 | 90 / 80 |
| C1 4 | 68 | 42 | 9 | 69 | 690 | null | 17 | 0 | 18 | 180 | 90 / 80 |
| C1 5 | 59 | 41 | 1 | 60 | 600 | null | 22 | 5 | 23 | 230 | 80 / 90 |

- All 20 member records: `resolv_ndots` 5, `resolv_search_count` 4, `resolv_nameserver_count` 1, `handles` 17, `final_report` true, `dns.unparsed` 0, `distinct_search_names` 4, 10 Event Hubs queries per resolution, `resolutions` equal to attempts plus 1, and `consumer_errors.rows` 0. Every `search` query returned `NXDOMAIN` and every `absolute` query `NOERROR`. Each subject has 5 pauses started and ended; each witness has none.
- H1 and both H2 rules hold, so the rules give `confirmed`.
- Every repeat: `complete_valid` for the verifier and the consumer block, no reasons, `ok` 600, the five other producer counts 0, `processed_once` 600, `processed_again` 0, `committed_never_processed` 0, broker count `maximum` 16, `first_post_drain` 16, `lower_bound` true.
- Both candidates: `status` `complete_valid`, `gate` null, `synthetic` true, `run_id` `k04-51993562432-1`, `source_commit` the run head, and equal `versions` and `image_digests`.
- In all 20 member records the DNS rows, `distinct_search_names` and `unparsed` equal the workflow's `k04-dns/r<n>.json` in the pods artifact, whose `outcome` is `counted` and whose `pod_uid` is the UID in the member's pod JSON.
- Archives: `archive_complete` true, `gaps` empty, 216 objects each. Manifest SHA-256 `8b37ac65c538add163d950b9188c893a2bb8eeebbeb0d1e1cf3a389860898583` (C0) and `b07341e3a32a4f3f61dc359adc5b1a55c6a92fa8dce8231efac51a7852ab56cf` (C1).
- Pods: every consumer pod ran on `aks-workload-29100019-vmss000027` with limits `cpu` `1500m` and `memory` `4Gi`, and ended `Succeeded`, `Completed`, exit code 0, `restartCount` 0. Of the 20 consumer container logs 19 are empty. The C0 repeat 1 witness's holds 285 bytes: one librdkafka line, `Disconnected: connection reset by peer`, after 462274 ms in state `UP`.

### 1.2 Rehearsals, cleanup and names

| Azure dispatch | Passing rehearsal of the same commit |
|---|---|
| Smoke [51834961946](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/51834961946), `1f7d6e965bf2f62570cc14ebb20e5f922bea759c`, created 2026-12-25T19:15:27Z | [51830735182](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/51830735182), ended 2026-12-25T19:14:17Z |
| Scenario run 51993562432, `2ac3be69773487fec0fe02e56945d94a925bd5b4`, created 2026-12-26T18:58:57Z | [51991226361](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/51991226361), ended 2026-12-26T18:57:52Z |

Heads, times and conclusions were read through `GET actions/runs/<id>` on 2026-12-26. What the rehearsal cannot show is run plan section 3D.2; in short, its DNS log is synthetic, so it shows nothing about CoreDNS or the number of queries.

Cleanup. The step `Turn off CoreDNS query logging` succeeded in both jobs (step 31 of `probe`, step 34 of `full-C3`) and printed `coredns query logging: key_absent=true restart_completed=true` (`probe.log` line 3759, `full-C3.log` line 4790). Both logs hold `Destroy complete! Resources: 40 destroyed.` (lines 4992 and 4742), and `full-C3.log` line 4843 holds `aks_stopped`. In the smoke run the same step succeeded in both jobs (run plan section 7).

Names. A search of both job logs and the two unpacked pods artifacts for `svc.cluster.local`, `cluster.local`, `internal.cloudapp` and `cloudapp.net` finds nothing. `NXDOMAIN` and `NOERROR` occur only in the evidence rows, which hold classes, types, codes and counts.

### 1.3 Mutation gates

- Fast run [51979255185](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/51979255185), `suite` `fast`, on `ac5ce646f6de2e94b1922efc3482b472e637faf2`, conclusion `success`. Artifact 17926573705 `c5-summary-51979255185-1`, ZIP SHA-256 `980358b9f637c822b8195959757a27191ca457cb90ae6250e5e1353fc434362a`, equal to GitHub's digest. Its `summary.json`: `measurement_complete` true, `break_passed` true, `incomplete_reasons` empty, 13359 of 16845.
- `input_maps` in `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py` returns equal maps at `ac5ce646` and at the run head. So this run measured the verifier that judged K04.
- `input_maps` differs at `a3cc9b24d4e1a8f55adb3bdea7f1f18b78697f45`, the head of [pull request 1047](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/1047), which was open when read on 2026-12-26. Under `src/Parchwell.Verifier`, `src/Parchwell.Kafka` and `src/Parchwell.Scenarios` that pull request changes only five files in `VerifyRun/ProducerSubject/` and one `Content` line of `Parchwell.Verifier.csproj`. It changes no file that judges K04.
- The full-suite run has not been dispatched. It is prerequisite P1 (section 11).

### 1.4 Authority, in creation order

Read on 2026-12-26 through GitHub REST (61 comments, all by `haripraghash-bot`, the newest updated 2026-12-26T22:09:50Z) and `python3 scripts/decision-log.py --issue 1023`, exit 0. `scripts/issue-context.py catchup` exited 3, "incomplete read", so its output was not used.

- The issue body of #1023, split entry 7 of #911. Its item approval is the `ready-for-agent` label on #911 ([#911 decision 7680682399](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680682399) point 3).
- [Decision 8064419436](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1023#issuecomment-8064419436) adopts five #911 decisions. This plan rests on 7680682399 point 1 (one verdict pull request per dispatch) and point 4 (verdicts and protected merges stay with Hari), and [7680406943](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680406943) point 2 (the untested parts).
- [Decision 8064895418](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1023#issuecomment-8064895418) point 3: what may be published from DNS logs, for the smoke.
- [Decision 8086197862](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1023#issuecomment-8086197862): the full run is worth making.
- [Approval 8086745406](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1023#issuecomment-8086745406), with Hari's thumbs-up. It approves the expected outcome with one fix, the publication limits of Q4 for this run, risks D1 to D5, and one `suite: full` run "before publication".
- The other decisions concern the smoke, earlier pull requests and review rounds.
- docs/adr/ADR-022.md Amendment 3; docs/adr/ADR-019.md; docs/agents/factory-scenarios.md "Evidence pack"; docs/blueprint.md line 754, the K04 note.

Evidence, not authority: [control action 8104473338](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1023#issuecomment-8104473338), the control session's reading of the run. Every value of its table equals 1.1.

Approval route. Reserved to Hari (docs/agents/factory-control.md "Plan approval", reserved items 2 and 3): the pull request is labelled `verdict` and changes `results/` and README.md. The plan names no run of a workflow that uses `parchwell-scenarios`, so its approval needs no thumbs-up.

## 2. Scope

### 2.1 Files allowed to change

One pull request, labelled `verdict`, from branch `claude/1023-k04-verdict`:
1. `results/K04/2026-12-26.json` (new): 3.2.
2. `results/K04/2026-12-26.md` (new): 3.3.
3. `README.md`: the K04 row (line 82) and nothing else: 3.1.
4. `docs/operations/evidence/issue-1023-k04-verdict/make_results.py` (new): 3.4.
5. `docs/operations/evidence/issue-1023-k04-verdict/receipt.md` (new): 3.5.

The date is the UTC date of the run's creation, as in the precedent.

### 2.2 Paths that must not change

Everything else. In particular: `scenarios/K04/expected.yaml`, `scenarios/K04/scenario.yaml`, `scenarios/profiles/c01-consumer.yaml`, every other file under `results/`, `docs/blueprint.md`, `docs/adr/`, `docs/research/`, and everything under `src/`, `tests/`, `infra/`, `charts/`, `.github/` and `scripts/`.

## 3. External contracts

### 3.1 README.md, the K04 row

The one line that starts `| K04 |` becomes exactly:

```
| K04 | DNS lookup and re-resolution | One resolution of the Event Hubs name cost 10 DNS queries in each of 20 consumer records: the pods had `ndots:5` and 4 search domains, so the resolver asked for 5 names, each as A and AAAA, and all 8 search-domain queries returned `NXDOMAIN`. A consumer that reconnected resolved the name again with `broker.address.ttl` at 1000 (the default) and at 0: in all five repeats of each, there was one resolution for each connection attempt and one more for the bootstrap connection. So each repeated connection attempt cost 10 queries at both settings. The planned reconnects came from the client closing idle connections (`connections.max.idle.ms` 10000, not the baseline 0) in five 20 s pauses, each planned to come more than 1000 ms after the last resolution; the run does not show the cause of every counted reconnect. A faster reconnect, where the cache could be used, was not tested, so the equal cost does not show that the setting has no effect. A reduced `ndots`, a trailing-dot name and an address change during a run were not tested. Five repeats each; synthetic workload. | confirmed | [Report](results/K04/2026-12-26.md) |
```

Every other byte of README.md stays.

### 3.2 `results/K04/2026-12-26.json`

UTF-8, `json.dumps(..., indent=2, ensure_ascii=True)` plus one final newline. Two top-level keys, `publication` then `candidates`. `candidates` holds `C0` and `C1`, each the candidate JSON unchanged as a JSON value. `publication` has these keys in this order:

1. `item` `"K04"`; `workload` `"synthetic"`.
2. `run`: `workflow_run_id`, `attempt`, `event`, `ref`, `head_sha`, `created_at`, `conclusion`, `run_id`, with the values of 1.1.
3. `expected_outcome`, `scenario_definition`, `profile`: each `path` and `sha256`, from R1.
4. `proposed_verdict`, from R4, and `rule`: `"scenarios/K04/expected.yaml verdict.confirmed_when: H1 holds, and H2 holds in C0 and in C1."`
5. `hypotheses`: `H1_search_domains_first`, `H2_reconnect_resolves_again_ttl_1000`, `H2_reconnect_resolves_again_ttl_0`, each `holds`, `contradicted` or `inconclusive`, from R3.
6. `k04`: per configuration, a list of five objects `repeat`, `subject`, `witness`, each member copied unchanged from the candidate's `consumer.k04`.
7. `queries_per_resolution`: per configuration, repeat and member, the string of 3.3.3.
8. `recorded_only`: `queries_per_reconnect` (per configuration and repeat, `reconnects`, `event_hubs` and `value`, a string of 3.3.3 or null by the rule of `expected.yaml`), `witness_accounting` (`connections`, `resolutions` and `unexplained_resolutions`, which is `resolutions` less `connects` less 1), `other_queries` and `consumer_errors` (per member), and `processed_again`.
9. `queries_per_repeated_attempt` (Q1): `in_expected_outcome` false; `formula` `"dns.event_hubs / dns.resolutions * (dns.resolutions - connections.handles - 1) / (connections.connects - connections.handles)"`; and per configuration and repeat, for the subject, `repeated_attempts` (`connects` less `handles`), `uncounted_attempts` ("extra" of 1.1) and `value`, a string of 3.3.3.
10. `committed_never_processed`: `mode` `"finding"`, `present` false, and the count per repeat.
11. `validity`: per configuration, `candidate_status`, `gate`, and per repeat `status`, `consumer_status`, `reasons`, `consumer_reasons`, `dns_outcome`, and for each member the paths inside the pods artifact of its pod JSON and log, the log's size in bytes, `phase`, `reason` and `exit_code`.
12. `producer_counts` and `broker_connection_counts`: per configuration and repeat, as the precedent's keys of those names, the second with `consumer_members` `"see k04 connections"`.
13. `dns_collection`: per configuration, from `phase-status.json` `k04_dns`: `confirmed`, `restart_completed` and `agent_config_present`; and `logging_off_after_run` true, from R2.
14. `archives`: per configuration, `archive_complete`, `gaps`, the object count and the manifest's SHA-256.
15. `environment`: `namespace_sku` `"Premium"`, `processing_units` 1, `region` `"uksouth"`; `node_size` `"Standard_D4ds_v5"` with `node_size_source` `"inferred from infra/cluster/aks.tf line 44 (the workload pool) at the run head; not captured by the run"`; `nodes` from the consumer pod JSON.
16. `versions`: the candidates' `versions`.
17. `timings`: per configuration, the candidate's `timings` and the job window of 1.1.
18. `rehearsals`: the two pairs of 1.2, each with both run IDs and the commit.
19. `mutation_acceptance`: `run_verifier` (run 51979255185), `latest_fast` and `full_suite` (P1), each with `run`, `commit`, `suite`, `measurement_complete`, `break_passed`, `numerator`, `denominator` and `summary_zip_sha256`; `full_suite` also with `prove` `"equivalent"` and `source`, the URL of the P1 control action; `coverage_decision`, the URL of Hari's approval of this plan; and `relevance_check`, the output of A3.
20. `inputs`: one entry per pinned input of R1, with `name`, `source` and `sha256`.

### 3.3 `results/K04/2026-12-26.md`

#### 3.3.1 Opening

The first line is exactly:

```
# K04: one resolution of the Event Hubs name cost 10 DNS queries, and a consumer that reconnected resolved it again with `broker.address.ttl` at 1000 and at 0
```

Then an empty line and exactly this paragraph:

```
In run 51993562432 on Event Hubs Premium, each resolution of the Event Hubs name cost 10 DNS queries under `ndots:5` with 4 search domains, and a consumer that reconnected resolved the name again with `broker.address.ttl` at 1000 and at 0 in all five repeats of each, so the proposed verdict is `confirmed`. Each repeated connection attempt cost 10 queries at both settings; the approved figure per counted reconnect could be computed in only 1 of the 10 repeats, because the count of reconnects is a lower bound. Every planned reconnect was set to come more than 1000 ms after the last resolution, so the equal cost does not show that the setting has no effect, and the workload is synthetic.
```

Then an empty line and ``Proposed verdict: `confirmed`.`` on its own line.

#### 3.3.2 Sections, in this order

1. `## In plain words`: what was run and what it shows, for a reader new to DNS in Kubernetes. It defines search domain, `ndots` and time to live in one sentence each. It says that a reader's own cost is 2 times (the number of search domains plus one) queries, when every search-domain query fails, labelled as inference from this run's counts.
2. `## What was tested`: the two configurations; the subject and witness; the load of `scenarios/profiles/c01-consumer.yaml`; the five pauses of 20 s; `connections.max.idle.ms` 10000 for the subject in both configurations; and the policy values of `expected.yaml` `window_policy`. It says that the reconnect cause was chosen from smoke run 51834961946, which is never published as a result.
3. `## What Kubernetes, the resolver and librdkafka say`: P1 to P5 of section 9, each with its source and version.
4. `## Results by repeat`: the table of 1.1 for each configuration, with queries per resolution for both members. Below it: how a query is attributed to a member; how a reconnect is counted, that the count is a lower bound, and that a disconnection alone is not one; that `handles` was 17 for every member; and that the planned reconnects came from the client's idle close during the pauses, while the run does not show the cause of every counted reconnect, because the witness reconnected without a pause.
5. `## Hypotheses`: H1 and both H2, each with its question, its rule quoted from `expected.yaml`, the values it reads and its outcome. H1's text also says that the evidence is counts, not the order of the queries. That the search domains were asked first is inference: P2 says that the resolver tries the search path until a match is found, and every search-domain query was answered `NXDOMAIN` although the name itself resolved.
6. `## Queries after a reconnect`: 3.3.5.
7. `## Recorded only`: the witness's accounting (0 unexplained resolutions in all ten repeats); that the witness, which never paused, reconnected 0 to 7 times, that the run does not show why, and that the subject can have had such reconnects too (inference); other queries, 80 or 90 per member; consumer errors, 0 rows; and `processed_again`, 0.
8. `## Messages marked done without being processed`: none, in all ten repeats.
9. `## Run validity and evidence`: per-repeat validity; the pod JSON and log paths; the one non-empty witness log of 1.1, described without the host name, with the statement that the client reported no consumer error for it; links to the six artifacts and two job logs; the archive state; that the DNS counts are the workflow's and that the counting code is outside the mutation-tested verifier (approval 8086745406, Q2); that no DNS name, address or raw log is published (Q4); criterion 6 as in section 1; and the cleanup of 1.2.
10. `## Producer side, run timestamps and broker connections`: the producer counts, the broker counts with their definition, and the timings.
11. `## Rehearsals`: the two pairs of 1.2, and that a rehearsal is never evidence about K04.
12. `## Environment and versions`: 3.2 items 15 and 16, with the node size stated as inferred.
13. `## Mutation acceptance`: the runs of 3.2 item 19, `prove`, and the coverage statement of Q2.
14. `## Not tested`: 3.3.4.
15. `## Sources`.

#### 3.3.3 Numbers

A ratio is computed with `decimal.Decimal`, rounded to one decimal place with `ROUND_HALF_UP` and printed with one decimal. A range is `<lowest> to <highest>`.

No number appears that is not a candidate value, a pod JSON or `phase-status.json` value, an archive manifest value, a value the generator computes from those, a value of section 1 with its read, or a cited source line. The report gives no time between a resolution and a reconnect, because the run records none. It says "planned".

#### 3.3.4 Not tested

The section states, in substance: an attempt within 1000 ms of the last resolution, where the cache could be used, so equal counts at 1000 and 0 do not show that the setting has no effect; a reduced `ndots`; a trailing-dot name; an address change behind the Event Hubs name during a run; other values of `broker.address.ttl`; a pod with another number of search domains; and reconnects with the baseline `connections.max.idle.ms` 0 on the subject.

#### 3.3.5 Queries after a reconnect (Q1)

The section holds a table with, per configuration and repeat, for the subject: reconnects counted, repeated attempts, uncounted attempts, `queries_per_reconnect` and `queries_per_repeated_attempt`. Below it, exactly this text:

```
The approved expected outcome defines queries per reconnect only when every connection attempt is either a handle's first or a counted reconnect. That held in 1 of the 10 repeats, C0 repeat 4, where the figure is 10.0. In the other nine, the subject made 1 to 9 more attempts than that. The run does not show whether those were failed attempts or reconnects that fell between two statistics reports, so the figure is null there and no value is put in its place.

This report adds one figure that the expected outcome does not hold: queries per repeated connection attempt. It is 10.0 in all ten repeats. It is not independent evidence: it follows from the two rules above, 10 queries per resolution and one resolution per attempt. A reconnect that took one attempt therefore cost 10 queries, at `broker.address.ttl` 1000 and at 0. The verdict does not use this figure.
```

### 3.4 Generator `make_results.py`

Python 3 standard library only, run as `python3 -I`. `--inputs DIR` checks everything and writes 2.1 items 1 to 3. `--check --inputs DIR` renders in memory, compares byte for byte with the committed files, prints `PASS check` and exits 0, or names each differing file and exits 1. `--self-test` runs the cases of section 6 and prints `PASS self-test: <n> predicate checks`, or the failing case and exits 1. A failed check prints `FAIL <check>: <reason>`, exits 1 and writes nothing. The generator reads no network. The inputs are not committed.

### 3.5 `receipt.md`

How the pack was produced: this plan revision and its approval; the inputs with hashes and sources; the generator commands with their output; the mutation evidence; the sources read, with date and tool; every typed value that `--check` does not guard; and the unreachable cases of R8.

## 4. Requirements

- R1 Inputs. WHEN the generator runs with `--inputs`, THEN it checks the SHA-256 of the six artifact ZIPs, the two job logs and the summary ZIP of run 51979255185 against section 1, and of the P1 summary ZIPs against the `digest` GitHub lists for each, which the implementer pins as constants. WHEN a file is missing or a hash differs, THEN it fails naming the file. It also reads, with `git show 2ac3be69773487fec0fe02e56945d94a925bd5b4:<path>`:
  - `scenarios/K04/expected.yaml`, SHA-256 `d73947de6e79b1770b9e472cb426efad294255b224a18abf4ff678a53c3087c6`;
  - `scenarios/K04/scenario.yaml`, SHA-256 `1150a150e7d3a220c7e8b3f9a868d4101237368ac6830d0630133be74c687e9f`;
  - `scenarios/profiles/c01-consumer.yaml`, SHA-256 `d36530d2cf026b1c7519241f9d613878b9506e20eaecb0d54f36a2be0da67b02`;
  - `infra/cluster/aks.tf` line 44, which must hold `workload` and `Standard_D4ds_v5`.

  It reads the environment from the job logs with colour escapes stripped. `probe.log`: line 1602 holds `module.eventhubs.azurerm_eventhub_namespace.this[0` and `will be created`, 1605 `capacity` with value 1, 1614 `uksouth`, 1620 `Premium`. `full-C3.log`: the same at 1410, 1413, 1422 and 1428. WHEN a hash or token differs, THEN it fails.
- R2 Validity. The generator fails WHEN any of these is false:
  - each candidate has the header values of 1.1 and five repeats numbered 1 to 5, each `complete_valid` for the verifier and the consumer block, with no reasons;
  - for each member record, the DNS rows, `distinct_search_names` and `unparsed` equal those of `k04-dns/r<n>.json`, whose `outcome` is `counted`, and its `pod_uid` equals the member's pod JSON UID;
  - `resolutions` equals the count of the `absolute` `A` rows, and `event_hubs` the sum of the `absolute` and `search` rows;
  - each consumer pod has the ending and limits of 1.1;
  - each phase's `k04_dns` has `confirmed` and `restart_completed` true and `agent_config_present` false;
  - the lines of 1.2 that show logging off hold that text at those line numbers;
  - each archive has `archive_complete` true, no gaps, and the manifest SHA-256 of 1.1;
  - each mutation summary has the suite, `measurement_complete` true, `break_passed` true and no incomplete reasons, and the values of 1.3 for run 51979255185.
- R3 Hypotheses, exactly as `expected.yaml` states them. A repeat is counted when its `status` is `complete_valid`. "Holds" is tested first and "contradicted" second; anything else is `inconclusive`. H1 reads both members of both configurations. H2 reads the subject of one configuration.
- R4 Verdict. WHEN fewer than 5 repeats of either configuration are counted, THEN no verdict. WHEN H1 and both H2 are `holds`, THEN `confirmed`. WHEN H1 or either H2 is `contradicted`, THEN `contradicted`. Otherwise no verdict.
- R5 `queries_per_reconnect`. WHEN `connects` does not equal `handles` plus `reconnects`, or `reconnects` is 0, THEN the value is null, never a number. The second condition only avoids a division by zero and does not occur for a subject here.
- R6 Outcome. The generator holds the table of 1.1 as typed constants. WHEN a recomputed value differs, or a hypothesis is not `holds`, or the verdict is not `confirmed`, or a statement of the bullets of 1.1 that the report repeats is false, THEN it fails naming the value. The literal text of 3.1, 3.3.1 and 3.3.5 assumes this outcome.
- R7 README. WHEN README.md at the merge base does not hold exactly one line that starts `| K04 |`, or that line is not the "Unpublished." row of the base commit, THEN the generator fails. The numbers in the row, the title, the opening and 3.3.5 come from computed values.
- R8 Unreachable cases, stated in the receipt: a candidate changed after the run that still hashes to its pin; the `prove` output, held from the P1 control action; the job windows, artifact expiry, rehearsal records and cited source lines, recorded from reads; and the member records and raw DNS logs, which are not public.
- R9 Mutation cover. The implementer checks this when building starts and again before marking the pull request ready. WHEN `input_maps` is not equal at the commit of `latest_fast`, at the commit of `full_suite` and at `origin/main`, THEN it stops (section 12). WHEN `git diff --quiet 2ac3be69773487fec0fe02e56945d94a925bd5b4 <full_suite commit> -- src/Parchwell.Verifier src/Parchwell.Kafka src/Parchwell.Scenarios ':(exclude)src/Parchwell.Verifier/VerifyRun/ProducerSubject' ':(exclude)src/Parchwell.Verifier/Parchwell.Verifier.csproj'` exits other than 0, THEN it stops, because the measured code may then not be the code that judged K04. The two exclusions are the producer-subject judge, which K04 does not run, and the project file, where the implementer reads the diff and stops when it changes more than `Content` lines of other scenarios.
- R10 Pull request. The description follows the template and docs/agents/pull-requests.md rule 7. "Least sure about" lists at least: that the search domains were asked first is inference from counts; the time between a resolution and a reconnect was planned, not recorded; the figure per repeated attempt is not in the expected outcome; and the DNS counting code is outside the mutation-tested verifier. The session applies the `verdict` label when it creates the pull request and leaves the merge to Hari.

## 5. Invariants and safety rules

- No expected outcome, scenario file or verdict rule changes. An outcome that differs from R6 is a finding for Hari, never a reason to edit a rule or a value.
- No agent session reads Azure (AGENTS.md hard safety rule 3). The pull request dispatches no workflow.
- From the DNS evidence, only counts, query types, response codes and the classes `absolute`, `search` and `other` are published (approval 8086745406, Q4). No DNS name or address is.
- The published files copy no storage account name, registry name, namespace name, client ID, tenant ID or subscription ID from a log, whole or in part (AGENTS.md hard safety rule 7). Terraform's own progress lines in the job logs are not quoted, except the tokens of R1.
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
| R2 | C0 repeat 1 subject evidence row `absolute` `A` 61 where the candidate has 62 | fails |
| R2 | C0 repeat 1 witness `pod_uid` that differs from its pod JSON | fails |
| R2 | C0 repeat 1 subject pod `exit_code` 137 | fails |
| R2 | C1 `k04_dns` `restart_completed` false | fails |
| R2 | `k04-dns` `outcome` other than `counted` | fails |
| R2 | the logging-off line with `key_absent=false` | fails |
| R2 | C0 archive with one entry in `gaps` | fails |
| R2 | full summary with `break_passed` false | fails |
| R3 H1 | this run | `holds` |
| R3 H1 | C1 repeat 5 witness `search_a` 91, 92, 93 (`absolute_a` 23, 4 domains) | `inconclusive`, `holds`, `inconclusive` |
| R3 H1 | C0 repeat 2 witness `distinct_search_names` 3 | `contradicted` |
| R3 H1 | the same with `unparsed` 1 | `inconclusive` |
| R3 H1 | C0 repeat 2 subject `resolv_ndots` 4 | `inconclusive` |
| R3 H1 | C0 repeat 2 subject `absolute_aaaa` 59 | `inconclusive` |
| R3 H1 | C0 repeat 2 subject `search_aaaa` 239 | `inconclusive` |
| R3 H1 | C0 repeat 2 subject `resolutions` 0 and `distinct_search_names` 3 | `inconclusive` |
| R3 H1 | 4 C0 repeats counted | `inconclusive` |
| R3 H2 | C0 repeat 1 subject `resolutions` 61, 62, 63 (`connects` 61) | `inconclusive`, `holds`, `inconclusive` |
| R3 H2 | C0 repeat 1 subject `resolutions` 17, 18, 19 (`handles` 17) | `contradicted`, `contradicted`, `inconclusive` |
| R3 H2 | C0 repeat 1 subject `reconnects` 4, 5 | `inconclusive`, `holds` |
| R3 H2 | C0 repeat 1 subject `resolutions` 18 and `reconnects` 4 | `inconclusive` |
| R3 H2 | C0 repeat 1 subject `final_report` false | `inconclusive` |
| R3 H2 | C0 repeat 1 subject `unparsed` 1 and `resolutions` 18 | `inconclusive` |
| R3 H2 | C0 repeat 1 subject `pauses.started` 4 | `inconclusive` |
| R3 H2 | C0 repeat 1 subject `pauses.ended` 4 | `inconclusive` |
| R3 H2 | C1 repeat 1 subject `resolutions` 18 | C0 `holds`, C1 `contradicted` |
| R3 | no repeats | `inconclusive`, all three |
| R4 | all three `holds`, 5 and 5 counted | `confirmed` |
| R4 | H1 `contradicted`, 5 and 5 counted | `contradicted` |
| R4 | H2 in C1 `contradicted`, 5 and 5 counted | `contradicted` |
| R4 | H2 in C0 `contradicted`, 5 and 4 counted | no verdict |
| R4 | H1 `inconclusive`, both H2 `holds` | no verdict |
| R5 | C0 repeat 4 | `10.0` |
| R5 | C0 repeat 4 with `connects` 58 | null |
| R5 | C0 repeat 4 with `connects` 17 and `reconnects` 0 | null |
| R6 | C1 repeat 4 `connects` 67, 68, 69 | fails, accepted, fails |
| R7 | a README with no `\| K04 \|` line; with two; with one that is already published | fails, each |
| 3.3.3 | 620 / 62; 1005 / 100; 1004 / 100 | `10.0`; `10.1`; `10.0` |

On the run's inputs the outcome is H1 `holds`, both H2 `holds`, verdict `confirmed`, and the table of 1.1. No existing test changes, and the plan adds no check to repository code outside the generator. So the standing fixture rule has nothing to apply to.

## 7. Deployment assumptions

None. Every published fact is read from pinned artifacts, `git` objects, cited documentation or, for `prove`, a recorded control action. Statements that go beyond them are labelled inference or planned in 3.3.

## 8. Acceptance commands

- A1. `python3 -I docs/operations/evidence/issue-1023-k04-verdict/make_results.py --inputs "$IN"`, then `--check --inputs "$IN"`, then `--self-test`. Evidence: exit 0 each, `PASS check`, and `PASS self-test: <n> predicate checks` with n at least the number of expected values in section 6.
- A2. `python3 -m json.tool results/K04/2026-12-26.json > /dev/null`. Evidence: exit 0.
- A3. `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --base $(git merge-base origin/main HEAD) --head HEAD --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`. Evidence: `not_applicable` with no reasons.
- A4. `git diff --name-only $(git merge-base origin/main HEAD) HEAD` lists exactly the five files of 2.1. The same diff of README.md shows one changed line.
- A5. The two comparisons of R9. Evidence: equal maps and exit 0, at both times R9 names.
- A6. A search of the two results files and the K04 row of README.md for `servicebus`, `cluster.local`, `cloudapp` and IPv4 addresses. Evidence: no match except the verifier version `1.0.0.0`.
- A7. `npm run check:docs`. Evidence: no warning in a changed file, or each explained in the pull request.

## 9. Sources

Read on 2026-12-26 with `curl`; no other documentation tool was used. Each quote was checked in the downloaded text.
- P1: Kubernetes, [DNS for Services and Pods](https://github.com/kubernetes/website/blob/9ae9a382993e4ff3809b32d7882189455fd7ec24/content/en/docs/concepts/services-networking/dns-pod-service.md), SHA-256 `29dad6c4a41b72ee310938f10902761877eebe38f5bd548172413b2a4801a568`: "DNS queries may be expanded using the Pod's `/etc/resolv.conf`. kubelet configures this file for each Pod.", with an example that holds `options ndots:5`.
- P2: Linux man-pages 5.13, [resolv.conf(5)](https://github.com/mkerrisk/man-pages/blob/man-pages-5.13/man5/resolv.conf.5), SHA-256 `9fb1a0c23c09b8f9ff41afa475484f9e81f4db18bf720c6a6161e2c91c3cb7ef`, lines 80 to 83: "Resolver queries having fewer than ndots dots (default is 1) in them will be attempted using each component of the search path in turn until a match is found." That our image's resolver follows this page is inference: its base is Ubuntu noble (`src/Parchwell.Enrichment/Parchwell.Enrichment.csproj` line 8).
- P3: librdkafka v2.16.0 [CONFIGURATION.md](https://github.com/confluentinc/librdkafka/blob/v2.16.0/CONFIGURATION.md), SHA-256 `b68b3e195018f0b77f32ddf9f2dde9c71642631e963571e5e382255a5d326f89`: line 32, `broker.address.ttl`, default 1000, "How long to cache the broker address resolving results (milliseconds)."; line 35, `connections.max.idle.ms`, default 0, "Close broker connections after the specified time of inactivity. Disable with 0." The same line describes a heuristic for brokers on Azure when the property is left at its default. The report says that it does not apply here, because the baseline sets 0 explicitly (`src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs` line 71).
- P4: librdkafka v2.16.0 [STATISTICS.md](https://github.com/confluentinc/librdkafka/blob/v2.16.0/STATISTICS.md), SHA-256 `a59fa89d915006a205f26e4894ae5962157112776863b8e88782395dc5f516d5`: line 110, `connects`, "Number of connection attempts, including successful and failed, and name resolution failures."; line 111, `disconnects`, "Number of disconnects (triggered by broker, network, load-balancer, etc.)."
- P5: librdkafka v2.16.0 [rdkafka_broker.c](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_broker.c), SHA-256 `f2e2bed44d741ba3821a1429942133ab263665b55e6f6b471316e7af95c1603d`: lines 1198 to 1232, `rd_kafka_broker_resolve` drops the cached address once it is older than `broker.address.ttl` and then resolves the name; lines 2376 to 2400, `rd_kafka_broker_connect` raises `connects`, and also drops the cached address when the broker's name changed since the last attempt. The report states both causes and that the second needs no expiry.
- Repository: the reading list, and the run, job and artifact reads of section 1. The implementer reads each source again at its pinned version before citing it.

## 10. Open questions for Hari

1. Q1, how the report answers "how many queries follow a reconnect". The approved figure is null in 9 of 10 repeats, by its own rule.
   - (A) Recommended: publish it as it is, and beside it the figure per repeated connection attempt, 10.0 in all ten repeats, with the text of 3.3.5. It answers the issue's question, says that it is not in the expected outcome, and does not enter the verdict. The case against: it is a figure chosen after the run. It follows from the two approved rules, so it adds clarity and no new evidence.
   - (B) Publish only the approved figure, null in nine repeats. 3.2 item 9, the second paragraph of 3.3.5, the second sentence of the opening and one README sentence then go. The Outcome's second half is then answered by one repeat.
2. Q2, which mutation runs cover this publication. docs/operations/verifier-mutation.md "Full-suite check before publication" step 1 asks for the full run "on the `main` commit of that publication's acceptance campaign", and a later change to a mutation input needs a later run (docs/agents/factory-scenarios.md "Evidence pack"). The control session holds the one approved full run until pull request 1047 merges.
   - (A) Recommended: after 1047 merges, the fast run is the one that #1024's approved plan makes, and the full run goes on that same commit. That needs a hold on merges to `main` from the first dispatch to the second, because the second waits for the first to end. No exception to step 1 is then needed. If `main` moves in between without a change to a mutation input, you accept by this answer that the full run on the later commit covers the fast run's commit. That is an exception to step 1, of the kind [#982 decision 8063201964](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/982#issuecomment-8063201964) made. In both cases R9 must pass, and the pack also publishes run 51979255185, because it measured the exact verifier that judged K04.
   - (B) Dispatch the full run now, on the current `main`, and merge this verdict before 1047. The judging code and the measured code are then identical in every input. The full run is on a later commit than fast run 51979255185, with equal inputs, so this needs the same exception. The cost: 1047 waits for the full run and this verdict, and #1024 needs its own full run later.

## 11. Deferred work

| Item | On the verdict path? | Why deferral is permitted | Responsible step and stage | Bound and exhaustion action | Completion evidence | Gate it blocks |
|---|---|---|---|---|---|---|
| P1: the full-suite run with `prove`, and the latest fast run | Yes | The commit they must measure depends on Q2 and on the merge of pull request 1047 | The control session of #911, before building starts | Full run: cap 1 (approval 8086745406, Q7 run 5), on the commit of the fast run where Q2 (A) allows it. Fast run: 51979255185 while the inputs are unchanged, else the one run of #1024's plan; this plan adds none. On a failed, incomplete or `not_equivalent` result: hand off to Hari (docs/operations/verifier-mutation.md "Full-suite check before publication" steps 3 and 4) | A `## Control action` with both runs' conclusions, commits, summary artifact IDs and ZIP SHA-256, the summary fields of R2, and `prove` `equivalent` | Building this pull request |
| No merge that changes a mutation input, from the full run's dispatch until this pull request merges | Yes | It can start only with that dispatch | The control session of #911, by a merge hold | None; if such a merge happens, R9 stops the work and Hari decides on another run | R9 passes at both times | Publication |
| A reconnect within 1000 ms | No | Run plan section 12: no approved mechanism causes one | Hari, if he wants it | None | Not applicable | None |

## 12. Stop rule

The implementer does not start until P1 is recorded. It stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it would need to change a contract, a requirement or the scope; when R1, R2, R6, R7 or R9 fails; when a source of section 9 no longer says what this plan quotes; or when `main` has changed `scenarios/K04/`, `results/K04/` or the K04 row of README.md since the base commit.

## 13. Plan-check answers

(a) None. Ten repeats, 20 member records, a fixed list of pinned inputs and fixed self-test cases. The full run's shards are bounded by its workflow, and its cap is 1.

(b) Stricter: R2 and R6 fail on any other outcome, because the pinned text assumes this one; R9's second comparison is not in the rules, and supports Q2. Different: the commit of the full run, only in the cases Q2 names. Broader: the figure per repeated attempt, which `expected.yaml` does not hold (Q1). `expected.yaml` names the hypothesis "search domains first"; the report says that the order is inferred. The README row is part of publication.

(c) The run's artifacts and logs, read and hashed in 1.1. The P1 summaries and `prove` are pending.

(d) Routes, at `2ac3be69`:
- `.NET verification` (`.github/workflows/dotnet-verification.yml`): `scripts/docs-skip-gate.py` lines 136 to 138 admit only root docs and `docs/**.md`, so `results/*.json` and a `.py` file make every test run. No file under `tests/`, `scripts/`, `src/`, `infra/`, `charts/` or `.github/` names `results/K04` (`git grep`). Gates G2 to G5 judge tests, mutation inputs and build files (docs/agents/factory-merge-autonomy.md, the gate table), and the pull request changes none. Pull request 1029 had the same file classes and merged.
- `Lifecycle verification` judges `infra/`, which does not change.
- Mutation acceptance and the full-suite check (docs/agents/factory-scenarios.md "Evidence pack"; docs/operations/verifier-mutation.md "Full-suite check before publication"): no mutation input changes here (A3); the cover is P1, R9 and Q2.
- `Codex review gate` and Hari's merge follow judgements, not routes.

(e) R1: downloaded bytes against constants of this plan, except the P1 ZIPs, whose pins are GitHub's digests. R2: candidate values against constants, and against the workflow's DNS evidence and the pod JSON, which are written separately from the candidate. The check of `resolutions` and `event_hubs` against the rows compares the block with itself; it shows only that the totals agree, and the rows themselves are checked against the workflow's file. R3 to R5: values against rules fixed from `expected.yaml`, whose hash R1 checks. R6: constants of this plan. R7: the README at the merge base against the row at the base commit. R9: `git` objects at commits that the P1 control action names. No check takes its rule or expected value from the data it judges.

(f) `none`: no rule text moves.

## 14. Size estimate

Estimate, dated 2026-12-26, from the precedent (782 generator lines, 65 receipt lines) and the candidates' size (about 23 KB each): about 750 generator lines, 5000 JSON lines, 230 report lines, 65 receipt lines and 1 README line, in 5 files.

## Reading list

```reading-list
base 2ac3be69773487fec0fe02e56945d94a925bd5b4
change results/K04/2026-12-26.json
change results/K04/2026-12-26.md
change README.md
change docs/operations/evidence/issue-1023-k04-verdict/make_results.py
change docs/operations/evidence/issue-1023-k04-verdict/receipt.md
section README.md line 82
section AGENTS.md heading Verdict integrity
section scenarios/K04/expected.yaml lines 1-176
section scenarios/K04/scenario.yaml lines 1-46
section scenarios/profiles/c01-consumer.yaml lines 1-22
section docs/operations/verifier-contract.md heading K04 consumer verify
section docs/adr/ADR-022.md line 165
section docs/adr/ADR-019.md lines 25-40
section docs/blueprint.md line 754
section infra/cluster/aks.tf lines 42-48
section src/Parchwell.Enrichment/Parchwell.Enrichment.csproj lines 1-12
section .github/workflows/scenario.yml lines 1-40
section .github/workflows/dotnet-verification.yml lines 1-46
section scripts/docs-skip-gate.py symbol is_allowlisted_doc
section scripts/decision-log.py lines 1-20
section scripts/issue-context.py lines 1-20
section src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs lines 66-73
section docs/agents/factory-scenarios.md heading Evidence pack
section docs/agents/factory-control.md heading Plan approval
section docs/agents/factory-merge-autonomy.md heading Merge autonomy
section docs/agents/pull-requests.md heading Rules
section docs/operations/verifier-mutation.md heading Full-suite check before publication
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol input_maps
section docs/operations/evidence/issue-946-k03-verdict/make_results.py lines 1-140
section docs/operations/evidence/issue-946-k03-verdict/receipt.md lines 1-65
section results/K03/2026-12-22.md lines 1-60
section results/K03/2026-12-22.json lines 1-40
section tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json lines 1-10
```

Read outside the block, because it is not on `main`: the run plan (sections 3D.2, 7, 11 and 12), and `items/1024/plan-k03-heap-limit-run.md` at `1b452da2ed7e90b43838e6bd5021173197266f34` (section 9).
