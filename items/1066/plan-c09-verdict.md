# Plan: C09 evidence pack and proposed verdict (c09-verdict)

This plan publishes the C09 run: a consumer that committed after every message went over the offset commit rate that Microsoft documents, and its client saw no throttling. One pull request, labelled `verdict`, adds the report, its data, the generator and the README row. The approved rules give `contradicted`; the verdict and the merge are Hari's.

Revision: 2. Base commit: `main` at `93b8c55b5cd6c112825aefeb7e91d738193b9215`. Every repository citation is read there unless another commit is named. Plan branch `claude/1066-plan`. "Run plan" means `items/1066/plan-c09-run.md` at `7dc139238a0c856555ebcc9a533109aaca54da3d`. "ADR" means docs/adr/ADR-022.md, Amendment 4. "Run head" means `81d5eb0f3dcd5a6efb2663bd0a0679aed85c7dc3`.

**Read this first.** One point needs a decision that no approved text settles (Q2). The full-suite mutation run tested a later commit than the fast run, and H02's verifier changes lie between them. The runbook asks for both on one commit. Section 1.3 shows why the evidence still covers the code that judged C09.

## 1. Goal and authority

The issue's `Outcome`, quoted:

> A published result says what a consumer sees when it commits more often than 2 times per second on a partition, and what happens to its last commit at shutdown with auto-commit on and off. Separately, the project knows whether the older log format lets a lag row be matched to a partition and a consumer group.

The issue's `Acceptance criteria`, quoted, with where each is met:

| # | Criterion | Met by |
|---|---|---|
| 1 | A smoke has shown more than 2 commit calls per second on at least one partition before the full dispatch. | Smoke [52369573744](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/52369573744): 85 and 86 successful calls in 10 s ([control action 8163353614](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1061#issuecomment-8163353614)) |
| 2 | The dispatch has two configurations, as [decision 8143867528](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1061#issuecomment-8143867528) point 2 sets, and the two-configuration limit of the scenario workflow is unchanged. | 1.1: C0 and C1, one dispatch |
| 3 | The result rests on a measured commit rate. If the limit was exceeded and the client saw nothing, the result says so. | 3.3 |
| 4 | The result states what happened to the last commit in each configuration. | 3.3 |
| 5 | The smoke's log format test has a recorded yes or no for each of partition and consumer group. | [Comment 8165621164](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1066#issuecomment-8165621164): yes and yes |
| 6 | The log format is back to its current setting after that smoke, whether the smoke passed or failed, and no later run uses the older format without a further decision. | 1.2: both jobs of this run applied `Dedicated` |
| 7 | The plan shows by search what reads the current log tables. | The smoke plan, section 1c (approved) |
| 8 | Every Azure run is named, with its cap, in an approved plan or in a decision by Hari, and followed a passing local rehearsal of the same `main` commit. | 1.2 |
| 9 | The result states as not tested the 1 MB internal log size. | 3.3 |
| 10 | Hari has approved the expected outcome before the dispatch, and the verdict after it. | [Approval 8166239672](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1066#issuecomment-8166239672) point 1; the merge of this pull request |

Goal. After the merge, `results/C09/` holds the evidence pack and README.md shows the verdict. Issue #1066 can then close.

### 1.1 The run

[Run 52565347642](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/52565347642): `scenario.yml`, scenario `C09`, event `workflow_dispatch`, ref `main`, attempt 1, head the run head, conclusion `success`, created 2026-12-29T16:36:09Z, updated 2026-12-29T20:52:33Z (`GET actions/runs/52565347642`, read 2026-12-29). Its six artifacts were downloaded through `GET actions/artifacts/<id>/zip` on 2026-12-29. Each ZIP's SHA-256 equals the `digest` GitHub lists. All expire at 2027-03-29T16:36:11Z.

| Artifact ID | Name | SHA-256 of the ZIP |
|---|---|---|
| 18172626097 | `c09-C0-candidate-52565347642-1` | `2ee45693c20aeff0a926d6f7ce8beed135cba4565ff9b0df204268e7be2ec0ce` |
| 18181820934 | `c09-C1-candidate-52565347642-1` | `14497d88d1e2387cb24e85b82a2e2cc1d8496164de8cf9b27d0a8626484abbde` |
| 18172033581 | `c09-C0-archive-52565347642-1` | `8e6530091ff987bd1c7aec1787478ea848705f80532840c9405d84c87ea58aad` |
| 18183900092 | `c09-C1-archive-52565347642-1` | `832f8ee7b1ffd0343b7b4a1d41a1f5bcc28623ef172a638d0513c7352867c477` |
| 18173070351 | `c09-C0-pods-52565347642-1` | `2c264e2fa82b8764f411890c40af440f0f2c32e1b570d9c8d359f66ff71fc36f` |
| 18181231877 | `c09-C1-pods-52565347642-1` | `dfd8a27d07d99e84b6f0e916556853faee63b16aeb8d866d4994deaf965cf595` |

Its two job logs, saved unchanged from `GET actions/jobs/<id>/logs` on 2026-12-29:

| Job | Phase | Window | File and SHA-256 |
|---|---|---|---|
| 162643025000 `probe` | C0 | 2026-12-29T16:56:15Z to 18:48:22Z | `probe.log` `aba2626c005617b0c057eebe948ca8dc2a35ed79f5ca59978185468b903184b0` |
| 162727034033 `full-C3` | C1 | 2026-12-29T19:08:27Z to 20:52:33Z | `full-C3.log` `65df3b117c63f04eaf03fdaa1600ed8cb1b7e9faed903062eca1d48e8f78d36d` |

What they hold, computed by this session's scripts on 2026-12-29:

- Both candidates: `status` `complete_valid`, `gate` null, no reasons, `synthetic` true, `scenario_id` `C09`, `run_id` `c09-52565347642-1`, `source_commit` the run head, and equal `versions` and `image_digests`. Each has five repeats, all `complete_valid` with no reasons at either level.
- Every repeat: `ok` 1320 and `processed_once` 1320; `loss`, `phantom`, `reported_failure`, `duplicate`, `processed_again` and `committed_never_processed` 0; no consumer error for either member; `kill_count` null; `shutdown_outcome` `ok`; broker connections `maximum` 2, `first_post_drain` 2, `lower_bound` true. Partition events: subject 0 assigned, 1 revoked, 0 lost; witness 1 assigned, 2 revoked, 0 lost.
- C1: `rate.state` `above_limit`, `failed` empty and `throttle_time.state` `none_recorded` with `max_ms` null in all five.
- The OffsetCommit version: `infra/scripts/phase/commit_version.py`, the same file at the run head and at the base, gives broker range 0 to 8 and `used` 8 for all 20 members. That is the version the client would choose from the broker's offer and its own range. It was not read from a request.
- Pods: all 20 member pods ended with phase `Succeeded`, `Completed`, exit code 0 and 0 restarts, on node `aks-workload-29100019-vmss00002a`. The subject's record is in `pods.stop.json`, because the workflow deleted its pod. Its `pods.json` is empty, `collection-status.json` gives the gap `no_pods`, and `phase-status.json` marks `collect_gap` for that Job. Its log comes from the stream. This is how a stop scenario is collected, and it is no gap in the archive.
- Archives: `archive_complete` true, `gaps` empty and 221 objects in each. Manifest SHA-256 `07c17a4e032dbbfe6239959475621f23b4e1dccdd6374815e2c34fac48d6a837` (C0) and `50a4fb15c7880a6a1724a8b2cb66b37c6da755e8365af324385c8b1d131ce70b` (C1).

Table T1, C1, per repeat, member and partition. "Seconds" and "Average per second" follow 3.4.

| Repeat | Member | Partition | Calls | Successful | Most successful in 10 s | `span_microseconds` | Seconds | Average per second |
|---|---|---|---|---|---|---|---|---|
| 1 | subject | 0 | 456 | 456 | 83 | 56547181 | 56.5 | 8.1 |
| 1 | witness | 0 | 204 | 204 | 82 | 25237446 | 25.2 | 8.1 |
| 1 | witness | 16 | 660 | 660 | 84 | 80959564 | 81.0 | 8.2 |
| 2 | subject | 0 | 474 | 474 | 85 | 56980742 | 57.0 | 8.3 |
| 2 | witness | 0 | 186 | 186 | 83 | 22524712 | 22.5 | 8.3 |
| 2 | witness | 16 | 660 | 660 | 84 | 80837309 | 80.8 | 8.2 |
| 3 | subject | 0 | 472 | 472 | 83 | 58170468 | 58.2 | 8.1 |
| 3 | witness | 0 | 188 | 188 | 82 | 23014193 | 23.0 | 8.2 |
| 3 | witness | 16 | 660 | 660 | 84 | 80358753 | 80.4 | 8.2 |
| 4 | subject | 0 | 468 | 468 | 83 | 57175215 | 57.2 | 8.2 |
| 4 | witness | 0 | 192 | 192 | 85 | 22817310 | 22.8 | 8.4 |
| 4 | witness | 16 | 660 | 660 | 84 | 102935384 | 102.9 | 6.4 |
| 5 | subject | 0 | 474 | 474 | 84 | 57257078 | 57.3 | 8.3 |
| 5 | witness | 0 | 186 | 186 | 83 | 22484315 | 22.5 | 8.3 |
| 5 | witness | 16 | 660 | 660 | 85 | 79552312 | 79.6 | 8.3 |

Table T2, C1, per repeat. A last report is `statistics.last_report_time` as UTC. "Requests" is `offset_commit_requests_max` against the member's `explicit_rows`.

| Repeat | Most successful in 10 s | Median call (us) | Longest call (us) | Subject's last report | Requests | Witness's last report | Requests |
|---|---|---|---|---|---|---|---|
| 1 | 84 | 6640 | 278677 | 2026-12-29T19:16:33Z | 365 of 456 | 2026-12-29T19:30:04Z | 864 of 864 |
| 2 | 85 | 6289 | 351755 | 2026-12-29T19:32:01Z | 419 of 474 | 2026-12-29T19:45:32Z | 846 of 846 |
| 3 | 84 | 6433 | 358708 | 2026-12-29T19:47:29Z | 417 of 472 | 2026-12-29T20:01:00Z | 848 of 848 |
| 4 | 85 | 5921 | 101714 | 2026-12-29T20:02:58Z | 418 of 468 | 2026-12-29T20:16:29Z | 852 of 852 |
| 5 | 85 | 5897 | 103432 | 2026-12-29T20:18:26Z | 378 of 474 | 2026-12-29T20:31:57Z | 846 of 846 |

Table T3, the subject's last commit and the stop. Each repeat has one `last_commit` entry, for partition 0.

| | Highest processed | Highest committed | `processed_not_committed` | `not_processed_by_subject` | Commit entries after the stop | Last commit (us) | Successful in last 10 s | Reassignment (us) | Receipt margin (us) | Process end margin (us) | Callback rows, subject/witness | `reorder` |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C0 1 | 509 | 510 | 0 | 150 | 1 | - | - | 3060020 | 107815 | 384439 | 12/20 | 0 |
| C0 2 | 1192 | 1193 | 0 | 127 | 1 | - | - | 2367714 | 139769 | 230389 | 13/20 | 0 |
| C0 3 | 1852 | 1853 | 0 | 127 | 1 | - | - | 527353 | 136925 | -409540 | 13/20 | 0 |
| C0 4 | 2512 | 2513 | 0 | 127 | 1 | - | - | 574771 | 120121 | 51680 | 13/20 | 0 |
| C0 5 | 3165 | 3166 | 0 | 134 | 1 | - | - | 1935648 | 103055 | 479589 | 12/20 | 14 |
| C1 1 | 455 | 456 | 0 | 204 | 0 | 7466 | 80 | 1393997 | 59498 | 172097 | 0/0 | 1 |
| C1 2 | 1133 | 1134 | 0 | 186 | 0 | 5772 | 82 | 3080578 | 43107 | 272436 | 0/0 | 0 |
| C1 3 | 1791 | 1792 | 0 | 188 | 0 | 6858 | 82 | 2788450 | 80846 | -239411 | 0/0 | 1 |
| C1 4 | 2447 | 2448 | 0 | 192 | 0 | 6440 | 82 | 448438 | 152374 | -109610 | 0/0 | 0 |
| C1 5 | 3113 | 3114 | 0 | 186 | 0 | 27740 | 83 | 1194503 | 138944 | -551361 | 0/0 | 0 |

### 1.2 Rehearsals, log format and cleanup

| Azure dispatch | Passing rehearsal of the same commit |
|---|---|
| Smoke [52369573744](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/52369573744), `746687b4e9afeb48d300496a02858a66859d5152`, created 2026-12-28T19:33:03Z | [52366232496](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/52366232496), ended 2026-12-28T19:32:20Z |
| Scenario run 52565347642, the run head, created 2026-12-29T16:36:09Z | [52556923501](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/52556923501), ended 2026-12-29T16:23:49Z |

Heads, times and conclusions were read through `GET actions/runs` on 2026-12-29. Every rehearsal concluded `success`.

- Environment (colour escapes stripped): `probe.log` line 1597 holds `module.eventhubs.azurerm_eventhub_namespace.this[0` and `will be created`, 1600 `capacity` with value 1, 1609 `uksouth`, 1615 `Premium`. `full-C3.log` holds the same at 1407, 1410, 1419 and 1425.
- Log format: `log_analytics_destination_type = "Dedicated"` at `probe.log` line 1221 and `full-C3.log` line 1031.
- Cleanup: `Destroy complete! Resources: 40 destroyed.` at `probe.log` line 5246 and `full-C3.log` line 5024, and `aks_stopped` at `full-C3.log` line 5086. The steps `Destroy ephemeral infrastructure` (32 of `probe`, 31 of `full-C3`) and `Stop the cluster at dispatch end` (35 of `full-C3`) succeeded.

### 1.3 Mutation gates (Q2)

| | Fast suite | Full suite |
|---|---|---|
| Run | [52545189248](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/52545189248) | [52569151756](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/52569151756) |
| Commit | `3612bc4ef389868e6579a8375302ab8ea6f5dc4c` | `6d79aa6ab4f5f866a8b6cc3d7a475ea64f9b226a` |
| Summary artifact | 18158817209 `c5-summary-52545189248-1` | 18177967735 `c5-summary-52569151756-1` |
| ZIP SHA-256, equal to GitHub's digest | `b03649f35f06a1a98f1bcde537a62dfc7dd495f408a252f84c9635106b93e0a4` | `b2c47ac4da8c89ab7825e7f8f5aa83ea0584f983b7f4771bf7e748e4fa66893b` |
| `suite`, `measurement_complete`, `break_passed`, `incomplete_reasons` | `fast`, true, true, empty | `full`, true, true, empty |
| `numerator` / `denominator` | 13973 / 17471 | 13972 / 17471 |

- `input_maps` in `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py` is equal at the fast run's commit and the run head. So the fast run measured the verifier that judged C09.
- It is equal at the full run's commit and the base commit. So the full run covers `main` as it is now.
- It differs between the run head and the full run's commit, by the H02 changes of pull request 1113. `git diff` over `src/Parchwell.Verifier/VerifyRun` and `src/Parchwell.Verifier/Judge` between those two commits is empty. So the code that judges a repeat and a phase did not change.
- `prove`, run by this session on 2026-12-29 with `c5_equivalence.py` and `c5-fast-suite-excluded.json` of the full run's commit, over the 80 `c5-mutation-52569151756-1-<shard>` artifacts: exit 0, `status` `equivalent`, 278 reports, 13967 Killed identities, 12 excluded methods, 0 lost, 5 Timeout identities, output SHA-256 `4b577a9e023230e7af89ccb1e7fdbe00a966a1176422cacef3862ecf24624b4f`. All 80 ZIPs equal GitHub's digests.
- Completeness (docs/operations/verifier-mutation.md line 861, under "Issue 602 fast-suite equivalence check"): `measurement_complete` true, no incomplete reasons, `campaign.json` `commit` equal to the run's head, `suite` `full`, and the 80 shards of `campaign.json`, of the workflow matrix at that commit and of the artifacts are the same set.
- Timeouts are outside the proof. Two are known: `src/Parchwell.Verifier/Judge/PhaseJudge.cs` line 46, `number--`, and `src/Parchwell.Verifier/VerifyRun/ProducerSubject/ProducerSubjectJudgement.cs` line 288, `length - 1`. Three are new and are in the code that judged this run, `src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/C09Judgement.cs`: line 125 columns 54 to 60, `last--`; line 127 columns 20 to 98, the negated `while` condition; line 127 columns 100 to 108, `;`. The same three are `Timeout` in the fast run (artifact 18154729004, ZIP SHA-256 `7e89e561dba32adb6618b4211dce8584c12d6025aecdc69e35d6b62febaa9d99`) and in the full run (18165619341, `59e0ca6c2efb8f8ac420ad545ed1f0fef194bf6277b4169b4788e8dd3b90bcaf`). In the `consumer-c09` shard, no mutant of `C09Judgement.cs` has a different status in the two runs. So the fast suite detects what the full suite detects there.
- One mutant that both runs hold has a different status: `src/Parchwell.Verifier/Judge/PhaseCandidateCodec.cs` lines 229 to 230, columns 12 to 86, `Logical mutation`, is `Timeout` in the fast run and `Survived` in the full run, both in shard `phase-candidate-codec-p3`. The file is equal at both commits. This is the difference between 13973 and 13972. The fast run counted a Timeout as a detection there, and the full run did not detect the mutant. `prove` reads Killed rows only, so it does not show this. The plan check of revision 1 found it.

What the rules ask. docs/agents/factory-scenarios.md "Evidence pack" accepts "a passing full `verifier-c5-mutation.yml` run", and a later change to a mutation input needs a later passing run. The full run is that later run. But docs/operations/verifier-mutation.md "Full-suite check before publication" step 1 puts the full run "on the `main` commit of that publication's acceptance campaign", and step 5 says that acceptance runs use `suite: fast`. No fast run exists on the full run's commit. The run plan's section 9, approved, lets a passing run of "the same workflow and suite that other work makes on a later commit" serve as its run 5, but it does not mention a change of inputs in between. Hari settled two nearby cases. For K03-producer he accepted a full run on a later commit while the inputs were equal ([decision 8063201964](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/982#issuecomment-8063201964)). For K04 the verifier had changed after the run, and he had both a fast and a full run made on the later commit ([approval 8114571240](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1023#issuecomment-8114571240) point 4). Here the inputs changed and only the full run exists on the later commit. Neither decision covers that, so this one is his: Q2.

### 1.4 Authority, in creation order

Read on 2026-12-29 through GitHub REST (35 comments, all by `haripraghash-bot`, the newest updated 2026-12-29T15:13:55Z) and `python3 scripts/decision-log.py --issue 1066 --issue 1061`. The log exits 3 for one reason: comment 8186032164, which a #1061 decision links, returns 404. That decision, [8186072059](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1061#issuecomment-8186072059), was read directly. It starts the wording fix of #989 and does not concern C09.

- The issue body of #1066, split entry 4 of #1061. `ready-for-agent` is on #1061 (applied by `haripraghash`, 2026-12-28T11:23:09Z). Its predecessor has merged (run plan, section 1).
- [Decision 8147203951](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1066#issuecomment-8147203951), which adopts #1061 decisions 8143867528 points 1 and 2 and 8147126914 points 1, 3 and 4.
- [Approval 8152061944](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1066#issuecomment-8152061944) of the smoke plan and [approval 8165583797](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1066#issuecomment-8165583797) of the records plan. Both are built.
- [Approval 8166239672](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1066#issuecomment-8166239672) of the run plan, with Hari's thumbs-up: the expected outcome (point 1), the published pod logs (point 3), risks D1 to D5 for this run, and the runs. It approves no verdict. The run plan's section 12 gives the verdict pull request to a plan of its own, which is this one. Its four pull requests have merged.
- Decisions 8186025808, 8187823691 and 8189140599 concern the building of those pull requests only.
- The ADR; docs/agents/factory-scenarios.md "Evidence pack"; AGENTS.md "Verdict integrity".

Evidence, not authority: [control action 8199598893](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1061#issuecomment-8199598893), the control session's reading of the run. Its table agrees with 1.1.

The question that [handoff 8168388214](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1066#issuecomment-8168388214) left for this plan, how values of incomplete repeats appear, does not arise: no repeat is incomplete.

Approval route. Reserved to Hari (docs/agents/factory-control.md "Plan approval", reserved items 2 and 3): the pull request is labelled `verdict` and changes `results/` and README.md. The plan names no run in `parchwell-scenarios`, so its approval needs no thumbs-up.

## 2. Scope

### 2.1 Files allowed to change

One pull request, labelled `verdict`, from branch `claude/1066-c09-verdict`:
1. `results/C09/2026-12-29.json` (new): 3.2.
2. `results/C09/2026-12-29.md` (new): 3.3.
3. `README.md`: the C09 row (line 38) and nothing else: 3.1.
4. `docs/operations/evidence/issue-1066-c09-verdict/make_results.py` (new): 3.5.
5. `docs/operations/evidence/issue-1066-c09-verdict/receipt.md` (new): 3.6.

The date is the UTC date of the run's creation, as in the precedents.

### 2.2 Paths that must not change

Everything else. In particular every existing file under `results/`, `scenarios/`, `docs/blueprint.md`, `docs/adr/`, `docs/research/`, and everything under `src/`, `tests/`, `infra/`, `charts/`, `.github/` and `scripts/`.

## 3. External contracts

### 3.1 README.md, the C09 row (Q1)

The one line that starts `| C09 |` becomes exactly:

```
| C09 | Offset commit throttling | A consumer that committed after every message made 84 or 85 successful commits in 10 s on one partition, in all five repeats; Microsoft documents a throttle at 2 calls per second. It got no error, and its client recorded no throttle time above zero, which is not a measured zero. Each member committed on a partition for 22.5 to 102.9 s, at 6.4 to 8.4 successful commits per second on average. Microsoft names no interval, so a limit that acts over a longer time, or that allows a longer burst, is not excluded. When the consumer was stopped with `Close`, the last message it had processed was committed in all five repeats with auto-commit on and in all five with an explicit commit. Not tested: the 1 MB internal log size, asynchronous commits, a commit after every several messages, and a stop without `Close`. Load on two partitions; synthetic workload. | contradicted | [Report](results/C09/2026-12-29.md) |
```

Every other byte of README.md stays.

### 3.2 `results/C09/2026-12-29.json`

UTF-8, `json.dumps(..., indent=2, ensure_ascii=True)` plus one final newline. Two top-level keys, `publication` then `candidates`. `candidates` holds `C0` and `C1`, each the candidate JSON unchanged as a JSON value. `publication` has these keys in this order:

1. `item` `"C09"`; `workload` `"synthetic"`.
2. `run`: `workflow_run_id`, `attempt`, `event`, `ref`, `head_sha`, `created_at`, `conclusion`, `run_id`, with the values of 1.1.
3. `expected_outcome`, `scenario_definition`, `profile`: each `path` and `sha256`, from R1.
4. `proposed_verdict`, from R4, and `rule`: `"scenarios/C09/expected.yaml verdict.contradicted_when: all 5 repeats of C0 and of C1 counted, and at least one of H1, H2 and H3 is contradicted."`
5. `hypotheses`: `H1_commits_over_the_limit_are_throttled`, `H2_close_commits_the_last_message` and `H3_last_explicit_commit_is_in_place`, each `holds`, `contradicted` or `inconclusive`, from R3.
6. `commit_rate`: for C1, a list of five objects `repeat`, `state`, `max_successful_in_10_s`, `interval_seconds` 10, and `partitions`, a list of objects `member`, `partition`, `calls`, `successful`, `max_successful_in_10_s`, `span_microseconds` and `average_successful_per_second` (a string of 3.4), subject first. Beside the list, `average_in_expected_outcome` false and `average_formula` `"successful * 1000000 / span_microseconds"` (Q1).
7. `client`: for C1, a list of five objects `repeat`, `failed`, `duration_microseconds_median`, `duration_microseconds_max`, `throttle_time`, and `last_reports`, which holds `subject` and `witness`, each with `last_report_utc`, `offset_commit_requests_max` and `explicit_rows`.
8. `offset_commit_version`: per configuration and repeat, for each member, `broker_min`, `broker_max` and `used`; and `method` `"the lower of the broker's highest offered version and the client's highest supported version, from the client's log; not read from a request"`.
9. `last_commit`: per configuration, a list of five objects `repeat`, `subject_commit_entries_after_stop`, and `entries`, copied from the candidate's `c09.last_commit`.
10. `recorded_only`: per configuration and repeat, `processed_again`, `consumer_errors` with both members' counts and codes, `shutdown_margin`, `reassignment_microseconds`, `partition_events` and `callback_rows` per member; and `unfinished_commits_at_the_stop` 0.
11. `findings`: `committed_never_processed` and `automatic_commit`, each with `mode` `"finding"`, `present` false and the value per repeat.
12. `producer_counts` and `broker_connection_counts`: per configuration and repeat, copied from the candidate's `counts` and `broker_count`.
13. `validity`: per configuration, `candidate_status`, `gate`, and per repeat `status`, `reasons`, `consumer_status` and `consumer_reasons`, and for each member the paths inside the pods artifact of its pod JSON and log, `phase`, `reason`, `exit_code` and `restart_count`. The subject's pod JSON is `pods.stop.json`, and it also has the path of `pod-stop.json`.
14. `archives`: per configuration, `archive_complete`, `gaps`, the object count and the manifest's SHA-256.
15. `environment`: `namespace_sku` `"Premium"`, `processing_units` 1, `region` `"uksouth"`; `node_size` `"Standard_D4ds_v5"` with `node_size_source` `"inferred from infra/cluster/aks.tf (the workload pool) at the run head; not captured by the run"`; `nodes` from the member pod JSON.
16. `versions`: the candidates' `versions`.
17. `timings`: per configuration, the candidate's `timings` and the job window of 1.1.
18. `rehearsals`: the two pairs of 1.2, each with both run IDs and the commit.
19. `mutation_acceptance`: `run_verifier` (the fast run) and `full_suite` (the full run), each with `run`, `commit`, `suite`, `measurement_complete`, `break_passed`, `numerator`, `denominator` and `summary_zip_sha256`; `full_suite` also with `prove` `"equivalent"` and `source`, the URL of the P1 control action; `timeout_identities`, the five that both runs hold (1.3), each with `file`, `line` and `replacement`; `status_difference`, with `file`, `lines` `"229-230"`, `mutator` `"Logical mutation"`, `fast` `"Timeout"` and `full` `"Survived"`; `coverage_decision`, the URL of Hari's approval of this plan; and `relevance_check`, the output of A3.
20. `not_tested`: the seven items of 3.3 section 12, as strings.
21. `inputs`: one entry per pinned input of R1, with `name`, `source` and `sha256`.

### 3.3 `results/C09/2026-12-29.md`

The first line is exactly:

```
# C09: a consumer that made 84 or 85 commits in 10 s on one partition, over the documented 2 per second, got no error and recorded no throttle time above zero; when it was stopped with `Close`, the last message it had processed was committed, with auto-commit on and off
```

Then an empty line and exactly this paragraph:

```
In run 52565347642 on Event Hubs Premium, a consumer that committed after every message made 84 or 85 successful commits in 10 s on one partition in all five repeats, got no error, and recorded no throttle time above zero, although Microsoft documents that offset commits are throttled to 2 calls per second per partition, so the proposed verdict is `contradicted`. This is not a measured zero, and Microsoft names no interval: each member committed on a partition for 22.5 to 102.9 s, so a limit that acts over a longer time, or that allows a longer burst, is not excluded. When the consumer was stopped with `Close`, the last message it had processed was committed in all five repeats with auto-commit on and in all five with an explicit commit after each message; the load reached two partitions only and is synthetic.
```

Then an empty line and ``Proposed verdict: `contradicted`.`` on its own line. Then these sections, in this order. Each says at least what is listed.

1. `## In plain words`. For a reader new to Kafka consumers. It defines an offset commit, auto-commit and a throttle time in one sentence each. It says what the result means for a reader: in this run, no commit was refused, the client recorded no throttle time above zero, and the commits were not held to 2 per second; the longest single commit took 358.7 ms, and the run does not show why. It says that this is no advice to commit after every message, and that Microsoft's documented limit still stands as documented.
2. `## What was tested`. The two configurations; subject and witness; the load of 1320 messages at 44 per second to partitions 0 and 16; the stop 60 s after the start line with a 30 s grace; the window and the 10 s interval as policy values. It says that the hypotheses were approved after smoke 52369573744 had already gone over the limit without a visible throttle, and that a smoke gives no verdict.
3. `## What Microsoft, librdkafka and Confluent.Kafka say`. P1 to P5 of section 9. It says that Microsoft describes `throttle_time_ms` for produce and fetch responses, and does not say what a client sees for a commit.
4. `## Results by repeat: the commit rate`. Table T1 without the microsecond column, and the rate state per repeat. It says that the 10 s interval is this project's choice, because Microsoft names none; that the average is an added figure that the expected outcome does not hold and the verdict does not use (Q1); and for how long each member committed on a partition. It adds: "In repeat 4 the witness's 102.9 s on partition 16 include the time it also worked on partition 0 (inference: without the 22.8 s of partition 0 it is 80.1 s, as in the other repeats), so the average of 6.4 does not show slower commits." The 80.1 is the difference of the two `span_microseconds`, under 3.4.
5. `## What the client saw`. Table T2 with the durations in milliseconds. It says:
   - no commit failed, so there is no error code to report;
   - no report of either member held a throttle time above 0 for the group coordinator. The client records only values above 0, so this is not a measured zero;
   - the OffsetCommit version is 8 for every member, and how it was derived. At version 3 or later the client reads a throttle time from the response, so the service returned none above 0 for the calls that the reports cover;
   - the time of each member's last report. The throttle time does not cover later calls. In C1 the subject's last report counts 365 to 419 of its 456 to 474 commit requests, so the commits just before the stop are not covered. The witness's last report counts all of its requests;
   - a recorded throttle time would have come from the group coordinator, not necessarily from a commit;
   - the median and the longest call per repeat, and that no duration counts as throttling on its own. The longest call of a repeat was 101.7 to 358.7 ms. The run does not show why.
6. `## The last commit at the stop`. Table T3 without the last five columns. For C0: `Close` made one commit entry after the stop in each repeat, and nothing processed was left uncommitted. For C1: the explicit commit of the last message was in place, and no commit entry followed the stop. For C1 it gives the successful commits in the 10 s before the stop, 80 to 83, so the last commit was made while the subject was over the limit. It says that the subject still had 127 to 204 messages of its partition left at the stop.
7. `## Hypotheses`. H1, H2 and H3, each with its question and its rule quoted from `expected.yaml`, the values it reads and its outcome. It says that H2 and H3 hold beside the verdict.
8. `## Recorded only and findings`. `automatic_commit`: none, no callback row in C1. `committed_never_processed`: none. Unfinished commits at the stop: 0. Processed again: 0. Consumer errors: 0. The shutdown margins against the 30 s grace, with the statement that the process end margin compares two clocks, one of them in whole seconds, so it can be negative. The reassignment time per repeat.
9. `## Producer side and broker connections`. The six counts per repeat, `reorder` included, and the broker counts with their definition from docs/operations/verifier-contract.md "Statistics and configuration".
10. `## Run validity and evidence`. Per-repeat validity; the pod JSON and log paths; why the subject's record is in `pods.stop.json`; links to the six artifacts and two job logs; the expiry; the archive state; the rehearsals and cleanup of 1.2, and that a rehearsal is never evidence about C09.
11. `## Environment, versions and mutation acceptance`. 3.2 items 15 to 17, with the tier and its one processing unit, and the node size stated as inferred. The facts of 1.3, with the two commits, the difference between them, the one mutant with a different status and Hari's answer to Q2.
12. `## Not tested`. The 1 MB internal log size; asynchronous commits; a commit after every several messages; the shutdown with auto-commit on while over the limit; a shutdown without `Close`; several consumer groups on one partition; another Event Hubs tier. It adds one sentence: the C18 report lists the shutdown commit with auto-commit off as not tested, and this run tests it, with `Close`.
13. `## Sources`.

Sections 2 to 6, 11 and 12 together state every item of `expected.yaml` `verdict.text_must_state` that applies. "Any failed commit" is stated as none.

### 3.4 Numbers and units

A ratio, and a conversion from microseconds to seconds or milliseconds, is computed with `decimal.Decimal`, rounded to one decimal place with `ROUND_HALF_UP` and printed with one decimal. An average is computed from `successful` and `span_microseconds`, never from rounded seconds. A range is `<lowest> to <highest>`. "84 or 85" is the set of the five `rate.max_successful_in_10_s` values. A report time is `last_report_time`, seconds since the Unix epoch, as `YYYY-MM-DDTHH:MM:SSZ`.

No number appears that is not a candidate, pod, status or archive value, a value the generator computes from those, a value of section 1 with its read, a policy value of `expected.yaml` or `scenario.yaml`, or a cited source line. No sentence gives a cause for a duration or for the missing throttle time, except as labelled inference. The word "unlimited" and any statement that Event Hubs does not enforce its limit do not appear.

### 3.5 Generator `make_results.py`

Python 3 standard library only, run as `python3 -I`. `--inputs DIR` checks everything and writes 2.1 items 1 to 3. `--check --inputs DIR` renders in memory, compares the two results files byte for byte and the C09 row of README.md, prints `PASS check` and exits 0, or names each difference and exits 1. It reads the starting row from the base commit with `git show`, so `--check` still works after the merge. `--self-test` runs the cases of section 6 and prints `PASS self-test: <n> predicate checks`, or the failing case and exits 1. A failed check prints `FAIL <check>: <reason>`, exits 1 and writes nothing. The generator reads no network. The inputs are not committed.

### 3.6 `receipt.md`

How the pack was produced: this plan revision and its approval; the inputs with hashes and sources; the generator commands with their output; the mutation evidence; the sources read, with date and tool; every typed value that `--check` does not guard; and the unreachable cases of R8.

## 4. Requirements

- R1 Inputs. WHEN the generator runs with `--inputs`, THEN it checks the SHA-256 of the six artifact ZIPs, the two job logs and the two mutation summary ZIPs against section 1. WHEN a file is missing or a hash differs, THEN it fails naming the file. It also reads, with `git show <run head>:<path>`:
  - `scenarios/C09/expected.yaml`, SHA-256 `13aafa507a4e76bb0c774f981c3ca72a60f31b2ea7f1dcca54474154cfb3aa7b`;
  - `scenarios/C09/scenario.yaml`, SHA-256 `53bab307f4aafc68642e79dcfc0c32aa06e920f461625f1c4ea83dba22ce61d0`;
  - `scenarios/profiles/c09-consumer.yaml`, SHA-256 `5405a44c0b794eecb99080ec149e65af94268026fc7c03669180e23386e927fc`.

  It reads the environment, log format and cleanup lines of 1.2 from the job logs with colour escapes stripped. WHEN a hash or token differs, THEN it fails.
- R2 Validity. The generator fails WHEN any of these is false:
  - each candidate has the header values of 1.1, and five repeats numbered 1 to 5, each `complete_valid` at both levels with no reasons;
  - each member's pod has phase `Succeeded`, reason `Completed`, exit code 0 and 0 restarts, read from `pods.stop.json` for a subject and `pods.json` for a witness, and the subject's pod UID equals the one in `pod-stop.json`;
  - every member's log gives one OffsetCommit version by the rule of `offset_commit_version` in `infra/scripts/phase/commit_version.py` at the run head, and it is broker 0 to 8, used 8;
  - each archive has `archive_complete` true, no gaps, and the manifest SHA-256 of 1.1;
  - each mutation summary has the values of 1.3.
- R3 Hypotheses, as `expected.yaml` states them. A repeat is counted when its `status` is `complete_valid`.
  - H1. WHEN fewer than 5 repeats of C1 are counted, THEN `inconclusive`. WHEN in each the throttle state is `recorded` or `failed` holds code 89, THEN `holds`. WHEN in each the rate state is `above_limit`, the throttle state is `none_recorded` and `failed` does not hold 89, THEN `contradicted`. Otherwise `inconclusive`.
  - H2 for C0 and H3 for C1. WHEN fewer than 5 repeats of the configuration are counted, THEN `inconclusive`. WHEN `processed_not_committed` is 0 for every entry of every repeat, THEN `holds`. Otherwise `contradicted`.
- R4 Verdict. WHEN H1, H2 and H3 all hold, THEN `confirmed`. WHEN all 10 repeats are counted and at least one hypothesis is `contradicted`, THEN `contradicted`. Otherwise no verdict.
- R5 Findings. WHEN a counted repeat of C1 has `callback_rows` of 1 or more for a member, THEN `automatic_commit` is present. WHEN a counted repeat has `committed_never_processed` of 1 or more, THEN that finding is present.
- R6 Outcome. The generator holds T1, T2 and T3, without the derived columns, as typed constants. WHEN a recomputed value differs, or H1 is not `contradicted`, or H2 or H3 is not `holds`, or the verdict is not `contradicted`, or a finding is present, or a value that 1.1 states for every repeat differs, THEN it fails naming the value. The literal text of 3.1 and 3.3 assumes this outcome.
- R7 README. WHEN README.md at the base commit does not hold exactly one line that starts `| C09 |`, or that line is not `| C09 | Offset commit throttling | Unpublished. | - | [Inventory](docs/blueprint.md#frozen-inventory) |`, THEN it fails. In write mode, WHEN the working file's C09 row is neither the base row nor the new row, THEN it fails. The numbers of the row, the title and the opening come from computed values.
- R8 Unreachable cases, stated in the receipt: a candidate changed after the run that still hashes to its pin; the `prove` output and the Timeout statuses, held from section 1.3 and P1; the job windows, artifact expiry, rehearsal records and cited source lines, recorded from reads; and the members' own rows, which only the private archive holds.
- R9 Mutation cover. WHEN `input_maps` at `6d79aa6ab4f5f866a8b6cc3d7a475ea64f9b226a` and at `origin/main` differ, when the implementer starts building or again before it marks the pull request ready, THEN it stops (section 12). Basis: docs/agents/factory-scenarios.md "Evidence pack".
- R10 Pull request. The description follows the template and docs/agents/pull-requests.md rule 7. "Least sure about" lists at least: that Microsoft names no interval, so the verdict word rests on this run's rate and time only; that the subject's last commits are not covered by a statistics report; that the OffsetCommit version is derived, not read from a request; that the average per second is an added figure; and the coverage answer to Q2. The session applies the `verdict` label when it creates the pull request and leaves the merge to Hari.

## 5. Invariants and safety rules

- No expected outcome, scenario file or verdict rule changes. An outcome that differs from R6 is a finding for Hari, never a reason to edit a rule or a value.
- No smoke or rehearsal value is published as a result.
- No agent session reads Azure (AGENTS.md hard safety rule 3). The pull request dispatches no workflow.
- The published files copy no storage account name, registry name, namespace name, client ID, tenant ID or subscription ID from a log or manifest (AGENTS.md hard safety rule 7). The member logs hold the namespace name, so no line of them is quoted.
- The results files are written by the committed generator. No other program output is committed.
- ASCII punctuation, metric units, one idea per sentence (AGENTS.md "Writing standards").

## 6. Test map

`--self-test` covers each row. Each case takes this run's values for everything the case does not name. "Outcome" lists H1, H2, H3 and the verdict. This session ran the R3 and R4 cases with a scratch copy of the rules on the run's candidates, and got these outcomes.

| Requirement | Case | Expected |
|---|---|---|
| R1 | a synthetic input file whose SHA-256 equals its pin | accepted |
| R1 | the same file with one byte changed; the same file missing | fails, naming the file, each |
| R1 | the environment lines with `capacity` 2; with `AzureDiagnostics` for `Dedicated` | fails, each |
| R2 | C1 repeat 2 `status` `invalid`; consumer status `incomplete`; C1 with four repeats | fails, each |
| R2 | a subject exit code 137; a witness restart count 1; a subject pod UID that differs from `pod-stop.json` | fails, each |
| R2 | a member log with no version line; with two different ranges; with broker range 0 to 2 | fails, each |
| R2 | an archive with one entry in `gaps`; with `archive_complete` false | fails, each |
| R2 | full summary with `break_passed` false; fast summary with `measurement_complete` false | fails, each |
| R3, R4 | this run | `contradicted`, `holds`, `holds`; `contradicted` |
| R3, R4 | all 5 C1 repeats `recorded` with `max_ms` 1 | `holds`, `holds`, `holds`; `confirmed` |
| R3, R4 | all 5 C1 repeats with one failed commit of code 89 | `holds`, `holds`, `holds`; `confirmed` |
| R3, R4 | C1 repeat 3 only `recorded`; only code 89 | `inconclusive`, `holds`, `holds`; no verdict, each |
| R3, R4 | C1 repeat 3 with one failed commit of code 88 | `contradicted`, `holds`, `holds`; `contradicted` |
| R3, R4 | C1 repeat 3 `demand_above_limit`; throttle state `unavailable` | `inconclusive`, `holds`, `holds`; no verdict, each |
| R3, R4 | C0 repeat 3 `processed_not_committed` 1 | `contradicted`, `contradicted`, `holds`; `contradicted` |
| R3, R4 | C1 repeat 3 `processed_not_committed` 1 | `contradicted`, `holds`, `contradicted`; `contradicted` |
| R3, R4 | C1 repeat 3 with a second `last_commit` entry whose `processed_not_committed` is 1 | `contradicted`, `holds`, `contradicted`; `contradicted` |
| R3, R4 | all 5 C1 repeats `recorded`, C1 repeat 3 `processed_not_committed` 1 | `holds`, `holds`, `contradicted`; `contradicted` |
| R3, R4 | C0 repeat 2 not counted | `contradicted`, `inconclusive`, `holds`; no verdict |
| R3, R4 | C1 repeat 2 not counted | `inconclusive`, `holds`, `inconclusive`; no verdict |
| R5 | C1 repeat 1 witness `callback_rows` 0, 1 | absent, present |
| R5 | C0 repeat 1 `committed_never_processed` 0, 1 | absent, present |
| R5 | C0 repeat 1 subject `callback_rows` 12 | `automatic_commit` absent |
| R6 | C1 repeat 1 `max_successful_in_10_s` 83, 84, 85 | fails, accepted, fails |
| R6 | C1 repeat 4 witness partition 16 `span_microseconds` 102935383, 102935384, 102935385 | fails, accepted, fails |
| R7 | a README with no `\| C09 \|` line; with two; with a base row that has one byte changed | fails, each |
| R7 | a working README whose C09 row is the base row; the new row; another text | accepted; accepted; fails |
| 3.4 | microseconds to seconds: 56547181, 102935384, 49999, 50000 | `56.5`, `102.9`, `0.0`, `0.1` |
| 3.4 | microseconds to milliseconds: 6640, 6650, 358708 | `6.6`, `6.7`, `358.7` |
| 3.4 | averages: 660 over 102935384 us; 192 over 22817310 us | `6.4`, `8.4` |
| 3.4 | 102935384 us less 22817310 us, in seconds | `80.1` |
| 3.4 | report time 1798571793 | `2026-12-29T19:16:33Z` |

The plan adds no check to repository code outside the generator, and no existing test changes. So the standing fixture rule has nothing to apply to.

## 7. Deployment assumptions

None. Every published fact is read from pinned artifacts, `git` objects, cited documentation or section 1.

## 8. Acceptance commands

- A1. `python3 -I docs/operations/evidence/issue-1066-c09-verdict/make_results.py --inputs "$IN"`, then `--check --inputs "$IN"`, then `--self-test`. Evidence: exit 0 each, `PASS check`, and `PASS self-test: <n> predicate checks` with n at least the number of cases in section 6.
- A2. `python3 -m json.tool results/C09/2026-12-29.json > /dev/null`. Evidence: exit 0.
- A3. `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --base $(git merge-base origin/main HEAD) --head HEAD --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`. Evidence: `not_applicable` with no reasons.
- A4. `git diff --name-only $(git merge-base origin/main HEAD) HEAD` lists exactly the five files of 2.1. The same diff of README.md shows one changed line.
- A5. The comparison of R9, by a script that imports `c5_runtime`. Evidence: equal, at both times R9 names.
- A6. A search of the two results files and the receipt for `servicebus`, `core.windows.net`, `azurecr` and IPv4 addresses. Evidence: no match, except the version `1.0.0.0`.
- A7. `npm run check:docs`. Evidence: no warning in a changed file, or each explained in the pull request.
- A8. `python3 infra/scripts/phase/commit_version.py <directory>` on each unpacked pods artifact. Evidence: ten members each, all `{"broker_max": 8, "broker_min": 0, "used": 8}`, equal to the generator's values.

This session ran A3 (with the base commit as base and head), A5 and A8 on 2026-12-29 and got the stated results. The others need the new files; they were traced.

## 9. Sources

Read on 2026-12-29 with `curl`; no other documentation tool was used.
- P1: Microsoft, [Apache Kafka troubleshooting guide for Event Hubs](https://learn.microsoft.com/en-us/azure/event-hubs/apache-kafka-troubleshooting-guide), page text. Limits: "Offset commits are throttled to 2 calls/second per partition with a maximum internal log size of 1 MB". "Server Busy exception": "The delay length is returned in milliseconds as throttle_time_ms in the produce/fetch response." The page names no interval for the commit limit and does not say what the client sees.
- P2: librdkafka v2.16.0 [src/rdkafka_request.c](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_request.c), SHA-256 `090f77f880e6f8ad66af86252a9dce436ce6d378ddc31f7e3462211c3ddc2e92`: lines 1713 and 1714 read the throttle time of an OffsetCommit response from version 3; lines 1818 and 1819 give the client's range, 0 to 9.
- P3: librdkafka v2.16.0 [src/rdkafka_op.c](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_op.c), SHA-256 `6fdcbcc4e76adb7260de0572e48ed53986414ece262009d1b7e2a04dc202c554`, lines 1027 to 1031: a throttle time is added to the statistic only when it is above 0. [src/rdkafka_buf.h](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_buf.h), SHA-256 `bcc81548e9a105d5106673cbde7d47800c4053ef50d3b4865dcbf3f4cbc1fec4`, lines 833 to 840: the reader passes the value of the broker handle that sent the request. [STATISTICS.md](https://github.com/confluentinc/librdkafka/blob/v2.16.0/STATISTICS.md), SHA-256 `a59fa89d915006a205f26e4894ae5962157112776863b8e88782395dc5f516d5`: line 106, `req`, "value is the number of requests sent"; line 115, `throttle`, "Broker throttling time in milliseconds."
- P4: librdkafka v2.16.0 [src/rdkafka.h](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka.h), SHA-256 `09f5d9bf81240b985d1adb83d1cb4e84faa7d0591de01478b2a47e776550cd1a`, line 623: `RD_KAFKA_RESP_ERR_THROTTLING_QUOTA_EXCEEDED = 89`.
- P5: Confluent.Kafka v2.16.0 [IConsumer.cs](https://github.com/confluentinc/confluent-kafka-dotnet/blob/v2.16.0/src/Confluent.Kafka/IConsumer.cs), SHA-256 `62b8b6c187aae66cfc987d2333e0ab7fd2025913013009aef54a39cfac781b73`: lines 448 and 449, `Commit` of a consume result commits its offset plus 1; line 670, `Close` "Commits offsets (if auto commit is enabled)".
- Repository: the reading list, and the run, job and artifact reads of section 1. The implementer reads each source again at its pinned version before citing it.

## 10. Open questions for Hari

The text above already carries each recommended answer.

1. Q1, the published wording. Recommended: the texts of 3.1 and 3.3, with one added figure. The approved rules publish the rate in the busiest 10 s and how long each member committed. The text adds the average over that whole time, 6.4 to 8.4 commits per second. It answers the first objection a reader will have, that 10 s might be a short burst. It is computed from two published values, is marked as added, and does not touch the verdict. Alternative: leave the average out and give only the approved figures; the text is then shorter, and the objection is answered only by the time.
2. Q2, which mutation runs cover this publication (1.3). The fast run measured the verifier that judged C09. The full run is on a later commit with H02's changes to other parts of the verifier. The runbook asks for both on one commit.
   - (A) Recommended: accept these two runs, as an exception to "Full-suite check before publication" steps 1 and 5 for this publication only. The reasons: the judging code is the same at both commits; every mutant of `C09Judgement.cs` has the same status in both runs; and `prove` found that no kill depends on the tests that the fast suite leaves out. What stays unmeasured: no fast run has tested H02's changes to the shared verifier files. From `prove` it follows that the fast suite would kill the same mutants there (inference, Timeouts excepted). One mutant of the phase codec was detected by timeout in the fast run only (1.3); neither run's pass depends on it.
   - (B) Also dispatch one `verifier-c5-mutation.yml` run with `suite: fast` on `main` before the pull request opens. No Azure. The last one took 56 minutes. It gives a fast run whose mutation inputs equal the full run's, as you had for K04, but not on the same commit, so an exception of the #982 kind remains. The H02 verdict will meet the same question, because the h02-run plan also names a full run only, and this run could serve it too while the inputs stay equal. It needs your decision, because the run plan's one fast run is used, and a new revision of this plan, which pins the run.

## 11. Deferred work

| Item | On the verdict path? | Why deferral is permitted | Responsible step and stage | Bound and exhaustion action | Completion evidence | Gate it blocks |
|---|---|---|---|---|---|---|
| P1: the record of the full-suite check | Yes | "Full-suite check before publication" step 2 gives the record to the control session. This session's own run (1.3) shows the expected result | The control session of #1061, before building starts | It applies the completeness check and runs `prove` itself, as step 2 sets. 1.3 is evidence that it can pass, not a replacement. On another result than `equivalent`: hand off to Hari | A `## Control action` on #1066 with the run, commit, completeness values and `prove` output | Building this pull request |
| No merge that changes a mutation input until this pull request merges | Yes | It holds only while this pull request is open | The control session of #1061, by a merge hold; the build of #1102 is the known case | If such a merge happens, R9 stops the work, and Hari decides on another run | R9 passes at both times | Publication |
| Closing #1066 | No | It follows Hari's merge | The control session of #1061, after the merge | None | The closed issue | None |
| A stale sentence of docs/operations/consumer-workflow.md, line 115, that speaks of a C09 pull request as future | No | Outside a verdict pull request's files; no reader of the result meets them | A later docs change, if Hari wants it | None | None | None |

## 12. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it would need to change a contract, a requirement or the scope; when P1 is not recorded; when R1, R2, R6, R7 or R9 fails; when a source of section 9 no longer says what this plan quotes; or when `main` has changed `scenarios/C09/` or the C09 row of README.md since the base commit, or holds a `results/C09/`.

## 13. Plan-check answers

(a) None. Ten repeats, ten pinned inputs and fixed self-test cases. No run is dispatched under the recommended answers. The cold review is capped by docs/agents/pull-requests.md rule 8.

(b) Stricter: R2 and R6 fail on any other outcome, because the pinned text assumes this one. Beyond `expected.yaml`: the average per second (Q1), and the count of requests in each last report, which shows how many calls the throttle time does not cover. Both are recorded only. Narrower than the issue: none. Broader: none; the README row is part of publication (run plan, section 12).

(c) The run's artifacts and logs, and both mutation summaries, read and hashed in 1.1 and 1.3. `prove` was run by this session. The version rule depends on `commit_version.py`, on `main` and equal at the run head. Only P1 is pending.

(d) Routes, at the base commit:
- `.NET verification` (`.github/workflows/dotnet-verification.yml`): `scripts/docs-skip-gate.py` lines 136 to 138 admit only root docs and `docs/**.md`, so `results/*.json` and a `.py` file make every test run. Gates G2 to G5 judge tests, mutation inputs and build files (docs/agents/factory-merge-autonomy.md, the gate table), and this pull request changes none. Pull requests 1054 and 1057 had the same file classes and the label `verdict`, and merged.
- `Lifecycle verification` (the same workflow, line 382) judges `infra/`, which does not change.
- Mutation acceptance and the full-suite check (docs/agents/factory-scenarios.md "Evidence pack"; docs/operations/verifier-mutation.md "Full-suite check before publication"): no mutation input changes here (A3). The source does not show that step 1 accepts the two commits, so the route is open until Q2 is answered.
- The Codex review and Hari's merge are judgements, not routes.

(e) R1: downloaded bytes against constants of this plan. R2: candidate, pod, status, archive and summary values against constants of this plan, and the pod UID of one workflow file against another. R3 to R5: candidate values against rules fixed from `expected.yaml`, whose hash R1 checks. R6: constants of this plan. R7: constants of 3.1 and R7 against the row at the base commit. R9: `git` objects at a commit this plan names and at `main`. No check takes its rule or expected value from the data it judges.

(f) `none`: no rule text moves.

## 14. Size estimate

Estimate, dated 2026-12-29, from the K04 and K03 heap-limit precedents (1051 and 1265 generator lines, 261 and 223 report lines, 61 and 69 receipt lines) and the 3438 lines that the two candidates take in this format (by script): about 1000 generator lines, 5000 JSON lines, 230 report lines, 65 receipt lines and 1 README line, in 5 files.

## Reading list

```reading-list
base 93b8c55b5cd6c112825aefeb7e91d738193b9215
change results/C09/2026-12-29.json
change results/C09/2026-12-29.md
change README.md
change docs/operations/evidence/issue-1066-c09-verdict/make_results.py
change docs/operations/evidence/issue-1066-c09-verdict/receipt.md
section README.md line 38
section AGENTS.md heading Verdict integrity
section scenarios/C09/expected.yaml lines 1-184
section scenarios/C09/scenario.yaml lines 1-47
section scenarios/profiles/c09-consumer.yaml lines 1-22
section docs/adr/ADR-022.md lines 184-232
section docs/blueprint.md line 654
section docs/blueprint.md line 772
section docs/operations/verifier-contract.md heading C09 consumer verify
section docs/operations/verifier-contract.md heading Statistics and configuration
section docs/operations/verifier-mutation.md heading Full-suite check before publication
section docs/operations/verifier-mutation.md heading Issue 602 fast-suite equivalence check
section docs/operations/verifier-mutation.md heading Fast suite record
section docs/operations/consumer-workflow.md line 115
section docs/operations/c09-commit-smoke.md lines 1-20
section docs/operations/rehearsal.md heading The C09 rehearsal
section docs/agents/factory-scenarios.md heading Evidence pack
section docs/agents/factory-control.md heading Plan approval
section docs/agents/factory-merge-autonomy.md lines 14-22
section docs/agents/pull-requests.md heading Rules
section infra/scripts/phase/commit_version.py lines 1-58
section infra/ephemeral/variables.tf lines 90-94
section infra/ephemeral/observability.tf lines 1-12
section infra/cluster/aks.tf lines 40-47
section src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/C09Judgement.cs lines 118-131
section src/Parchwell.Verifier/Judge/PhaseJudge.cs lines 46-46
section src/Parchwell.Verifier/Judge/PhaseCandidateCodec.cs lines 226-231
section src/Parchwell.Verifier/VerifyRun/ProducerSubject/ProducerSubjectJudgement.cs lines 288-288
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol input_maps
section tests/Parchwell.Verifier.Tests/Mutation/c5_equivalence.py lines 1-20
section tests/Parchwell.Verifier.Tests/Mutation/c5-fast-suite-excluded.json lines 1-14
section tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json lines 1-10
section scripts/docs-skip-gate.py symbol is_allowlisted_doc
section scripts/decision-log.py lines 1-20
section .github/workflows/scenario.yml lines 1-40
section .github/workflows/verifier-c5-mutation.yml lines 1-40
section .github/workflows/dotnet-verification.yml lines 1-46
section .github/workflows/dotnet-verification.yml lines 382-400
section .github/pull_request_template.md lines 1-18
section docs/operations/evidence/issue-1023-k04-verdict/make_results.py lines 1-140
section docs/operations/evidence/issue-1023-k04-verdict/receipt.md lines 1-61
section docs/operations/evidence/issue-1024-k03-heap-limit-verdict/make_results.py lines 1-60
section docs/operations/evidence/issue-1024-k03-heap-limit-verdict/receipt.md lines 1-69
section results/K03/2026-12-27.md lines 1-30
section results/C18/2026-11-29.md heading Not tested
```

Read outside the block, because it is not on `main`: the run plan (sections 1, 1c, 3A.4, 7, 9, 11 and 12).
