# Plan: H02 rule change, evidence pack and verdict (h02-verdict)

This plan publishes the finished H02 run as `confirmed`, under an H1 rule that Hari changed after the run. Two pull requests do it: the first adds the one exception that lets the rule change, the second changes the rule and publishes the result. Nothing runs on Azure, and Hari merges both.

Revision: 3. Base commit: `main` at `19b886cdf2e0139c4c0b4cd25f94374d7cd7bbce`. Every repository citation is read there unless another commit is named. Plan branch `claude/1078-plan`. "Run plan" means `items/1078/plan-h02-run.md` at `aebce808389a73a52a3f8f33cf8351ed16b94a43`. "C09 plan" means `items/1066/plan-c09-verdict.md` at `c92824714bf0b29584a3d99d349eace82e3a051e`. "Run head" means `93b8c55b5cd6c112825aefeb7e91d738193b9215`.

**Read this first.**
- **What the data support.** No compared row disagrees, and all 168 judged rows of the stopped groups (repeats 1 to 4) show exactly one less than the client's definition. But 79 of the 88 compared rows agree only with the range that starts a minute before the row's event time. That range is 14 to 62 messages wide, against a highest client lag of 80 to 95. The report says so in its title.
- **What the rule change does.** Under the rule approved before the run, H1 is inconclusive and there is no verdict. Under the changed rule it holds. The published text gives both outcomes.
- **AGENTS.md has 53 free bytes** below the 14085-byte limit of `scripts/docs-rules.mjs` line 7. So AGENTS.md gets two short pointers, 51 bytes together, and the exception stands in docs/agents/factory-scenarios.md.

## 1. Goal and authority

The issue's `Outcome`, quoted:

> A published result says whether the client's `consumer_lag` agrees with the lag that Azure logs for the same partition and consumer group, while a consumer falls behind and catches up, and what each of the two reports after the consumer group stops.

The issue's `Acceptance criteria`, quoted, with where each is met:

| # | Criterion | Met by |
|---|---|---|
| 1 | Each compared pair of values is for the same consumer group and partition, and the result states how the two times were matched. | `h02_lag_compare.py`; 3.5 section 4 |
| 2 | The result states each side's definition of lag, and separates a difference that the definitions explain from one that they do not. | 3.5 sections 3 and 6 |
| 3 | The result states what the client and the Azure log each report after the group has stopped. | 3.5 section 6 |
| 4 | The result names the log format and table it used, and says that the format the project normally uses does not name the partition or the consumer group. | 3.5 section 4 |
| 5 | The older log format applies only to the H02 runs that an approved plan names, and every other run keeps the current setting. | 1.2; the run plan's 3C.4 (built) |
| 6 | No agent session holds Azure credentials to read the log, and what is published from it holds no subscription or tenant ID. | The two read workflows; A6 |
| 7 | Every Azure run is named, with its cap, in an approved plan or in a decision by Hari, and followed a passing local rehearsal of the same `main` commit. | 1.2; [approval 8174774309](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1078#issuecomment-8174774309) |
| 8 | Hari has approved the expected outcome before the dispatch, and the verdict after it. | Met for the outcome as approved before the run. **Not met for the changed H1 rule**, which decisions 8211890293, 8211916479 and 8212520470 set after it. The later decisions win (docs/agents/factory.md "Item lifecycle" step 3, "Authority"), and the published text says so |

Goal. After both merges, `results/H02/` holds the evidence pack, `scenarios/H02/expected.yaml` holds the changed rule with its history, and README.md shows the verdict. Issue #1078 can then close.

### 1.1 Authority, in creation order

Read on 2026-12-30 through GitHub REST (38 comments, all by `haripraghash-bot`) and `python3 scripts/decision-log.py --issue 1078`, exit 0.

- The issue body, split entry 5 of #1061; `Predecessor PRs: none`. [Decision 8165634851](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1078#issuecomment-8165634851) adopts the #1061 decisions.
- Approvals 8166251036 (log plan), [8174774309](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1078#issuecomment-8174774309) (run plan) and 8176189005 (audience plan). Their pull requests are merged.
- [Decision 8192011994](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1078#issuecomment-8192011994): for H02 only, the result publishes client statistics that a script checks and the verifier does not, a deviation from docs/adr/ADR-019.md line 28. The report states it.
- [Decision 8200465073](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1078#issuecomment-8200465073): one fast mutation run for this verdict. It has run.
- [Decision 8211890293](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1078#issuecomment-8211890293): publish the existing run as `confirmed`; no further Azure run; change the H1 rule after the run; overrule "Verdict integrity" by a change to AGENTS.md that Hari merges. No file under `scenarios/` or `results/` changes before that merge.
- [Decision 8211916479](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1078#issuecomment-8211916479): the three H1 minimums apply only to repeats that begin after the first log row; `live.disagrees = 0` stays required in all five.
- [Decision 8212520470](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1078#issuecomment-8212520470): the four answers to revision 2, listed in section 10. At least 3 repeats must begin after the first log row.

Evidence, not authority: control actions [8203492270](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1078#issuecomment-8203492270), [8203999399](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1078#issuecomment-8203999399) and [8206732943](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1078#issuecomment-8206732943). This session ran the comparison again and got their numbers.

Approval route. Reserved to Hari (docs/agents/factory-control.md "Plan approval", reserved items 2, 3, 8 and 9). The plan names no run, so its approval needs no thumbs-up.

### 1.2 The run

[Run 52611712237](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/52611712237): `scenario.yml`, scenario `H02`, event `workflow_dispatch`, ref `main`, attempt 1, head the run head, conclusion `success`, created 2026-12-29T20:54:13Z, updated 2026-12-29T23:32:24Z. Run ID `h02-52611712237-1`. Each ZIP below was downloaded on 2026-12-30 and its SHA-256 equals GitHub's `digest`.

| Artifact ID | Name | SHA-256 of the ZIP |
|---|---|---|
| 18191358130 | `h02-C0-candidate-52611712237-1` | `77a1e240ddd5c26017559f89b08605a5b49b3941fb7ee213d6d8137a22f88e85` |
| 18190514462 | `h02-C0-archive-52611712237-1` | `ce62eb71118d01a39328fcd401c75c8b83838cdf0fb5534134378fb96dec46e4` |
| 18191955750 | `h02-C0-pods-52611712237-1` | `6dfe3f44f599bd17d3918d5bdec10157a711b564fe977af5ae842eed603321a7` |
| 18193444221 | `h02-client-lag-h02-52611712237-1-52637709392-1` | `634c3fe4e44e89a18acfc04916866351aced437933fc4bf74fb672f17e8c7cf0` |
| 18200804313 | `h02-lag-log-h02-52611712237-1-52655490940-1` | `229faef2b6c2edb962c35ccc65cc0ab597a5455d4ae4fe8c7c120dd8fba054df` |
| 18190105016 | `c5-summary-52617743327-1` | `a5871782ddec050149a1052843498fd0e2069f6ffde080dded8f2ded45e6a347` |
| 18177967735 | `c5-summary-52569151756-1` | `b2c47ac4da8c89ab7825e7f8f5aa83ea0584f983b7f4771bf7e748e4fa66893b` |

The first three and the client lag artifact expire on 2027-03-29, the lag log artifact on 2027-03-30. The two reads are runs [52637709392](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/52637709392) and [52655490940](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/52655490940), both on the base commit, both `success`.

Two job logs, saved with `gh api --allow-escape-sequences repos/<repo>/actions/jobs/<id>/logs`:

| Job | Window | File and SHA-256 |
|---|---|---|
| 162807773467 `probe` | 2026-12-29T21:21:51Z to 23:11:26Z | `probe-job.txt` `69fa10539643931c5b8d4f3dc02d6e7afb1ee17ae301f7d3ed8060d7ac730ce2` |
| 162880172974 `full-C3` (only stops the cluster) | 2026-12-29T23:31:32Z to 23:32:23Z | `full-C3-job.txt` `70d09b198da2a28fdce469127c01c3942be6471dd9117849d589753b932b273f` |

Read by script, colour escapes stripped:
- Candidate: `complete_valid`, `gate` null, `synthetic` true, `source_commit` the run head. All five repeats are `complete_valid` at both levels with no reasons. Each has `ok` 300, `processed_once` 300, every other count 0, and broker connections `maximum` 2, `first_post_drain` 2, `lower_bound` true. Committed offsets rise by 140 on partition 0 and 160 on partition 16 in each repeat.
- Pods: all 20 member, load and verify pods ended `Succeeded`, `Completed`, exit code 0, 0 restarts.
- Archive: `archive_complete` true, no gaps, 216 objects, manifest SHA-256 `ac99d8f88ccd1a7db50d048ed645c49ada33f9f4f23b8a9bcee4a60086736157`. `archive_pack.verify_pack`, called as `verify_archive` in the C09 generator calls it, reports complete.
- Environment, `probe-job.txt`: line 1617 the Event Hubs namespace, 1620 `capacity` 1, 1629 `uksouth`, 1635 `Premium`; line 1241 `log_analytics_destination_type = "AzureDiagnostics"`; line 5255 `Destroy complete! Resources: 40 destroyed.` `aks_stopped` is at `full-C3-job.txt` line 389.
- Step 19 of `probe`, which creates the environment with its diagnostic setting, ended at 2026-12-29T21:32:11Z.
- Rehearsal [52582678933](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/52582678933), `Rehearsal H02`, on the run head: `success`, ended 2026-12-29T18:27:28Z, before the run was created.

### 1.3 The comparison

`infra/scripts/phase/h02_lag_compare.py` at the base commit, on `candidate.json` (SHA-256 `19480c282e2440fc44b10ea3b63cce1e075ffce7d40d57719f3e2bd1a870d859`), `h02-client-lag-rows.json` (`4d85378152d53e40c9372bdb7727c402bdec08e00f24815f465047ef14d8fa8b`) and `h02-lag-log-rows.json` (`337ca1aa2a3c07a4bf1c6a6cee15ce881e531950c1b16362947b62242635b872`): exit 0, output SHA-256 `480f99fd65d85179fb9bf531c60076dd0ac0f71c9c224962381b1dade2507bae`. The log file has 624 rows, none repeated, and none of another partition.

Table T1, live rows. "Caught up" lists count values with their number of rows. They are recorded and not judged.

| Repeat | compared | at_event_time | within_minute | disagrees | narrow | while_growing | not_compared | Caught up |
|---|---|---|---|---|---|---|---|---|
| 1 | 7 | 0 | 7 | 0 | 7 | 0 | `no_bracket` 1 | 0: 4, 6: 1, 9: 1 |
| 2 | 21 | 1 | 20 | 0 | 15 | 6 | none | 0: 5 |
| 3 | 20 | 3 | 17 | 0 | 14 | 6 | `offset_unknown` 1, `no_bracket` 2 | 0: 3, 3: 1, 6: 1 |
| 4 | 20 | 2 | 18 | 0 | 14 | 6 | none | 0: 5, 10: 1 |
| 5 | 20 | 3 | 17 | 0 | 14 | 6 | `offset_unknown` 1, `no_bracket` 1 | 0: 4, 3: 1, 5: 1 |
| All | 88 | 9 | 79 | 0 | 64 | 24 | | |

Range widths over the 88 compared rows (highest less lowest possible count, by `bracket` and `_range` of the same script): at the event time 1 to 19, median 3.5; starting 60 s earlier 14 to 62, median 17. Of the 79 rows, 54 are above and 25 below the range at the event time, by 1 to 22 messages. Every caught-up row, those above 0 included, fits the range that starts 60 s earlier.

Table T2, rows of stopped groups. `different` is 0 everywhere, and every steady row has the difference 1. Every moving row is in its range.

| Group of repeat | Partition | steady | equal | moving | not_compared |
|---|---|---|---|---|---|
| 1 | 0 / 16 | 35 / 32 | 35 / 32 | 20 / 22 | 26 / 27 |
| 2 | 0 / 16 | 26 / 24 | 26 / 24 | 15 / 16 | 25 / 26 |
| 3 | 0 / 16 | 18 / 16 | 18 / 16 | 10 / 11 | 22 / 23 |
| 4 | 0 / 16 | 9 / 8 | 9 / 8 | 5 / 5 | 21 / 22 |
| 5 (not judged) | 0 / 16 | 0 / 0 | 0 / 0 | 0 / 0 | 19 / 19 |

The steady rows are 168 and the moving rows 104.

Table T3, times on 2026-12-29 (UTC) and the highest client lag.

| Repeat | First client report | First log row of its group | Between | Begins after the run's first log row | Last client report | First row after the stop | Last row | Highest lag, partition 0 / 16 |
|---|---|---|---|---|---|---|---|---|
| 1 | 21:34:57 | 21:43:32 | 8 min 35 s | no | 21:49:42 | 21:50:32 | 23:10:32 | 80 / 95 |
| 2 | 21:50:26 | 21:52:32 | 2 min 6 s | yes | 22:04:57 | 22:05:32 | 23:10:32 | 81 / 93 |
| 3 | 22:05:53 | 22:07:32 | 1 min 39 s | yes | 22:20:24 | 22:21:32 | 23:10:32 | 81 / 93 |
| 4 | 22:21:24 | 22:23:32 | 2 min 8 s | yes | 22:36:10 | 22:36:32 | 23:10:32 | 81 / 93 |
| 5 | 22:36:51 | 22:38:31 | 1 min 40 s | yes | 22:51:36 | 22:52:32 | 23:10:32 | 81 / 93 |

The run's first log row is 681 s after step 19 ended. The cause is not known. Microsoft allows up to 90 minutes after a diagnostic setting is created (S4), so a log export that had not started yet fits (inference).

### 1.4 Mutation cover

| | Fast suite | Full suite |
|---|---|---|
| Run | [52617743327](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/52617743327) | [52569151756](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/52569151756) |
| Commit | `9e5385d5351d2aa83394f6385e135918e1e386ca` | `6d79aa6ab4f5f866a8b6cc3d7a475ea64f9b226a` |
| `suite`, `measurement_complete`, `break_passed`, `incomplete_reasons` | `fast`, true, true, empty | `full`, true, true, empty |
| `numerator` / `denominator` | 13972 / 17471 | 13972 / 17471 |

- `input_maps` of `c5_runtime.py` is equal at both commits, at the run head and at the base commit. So both runs measured the verifier that judged H02. Every status count is equal in the two summaries.
- `prove` on the full run reports `equivalent`, 0 lost ([control action 8200286616](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1066#issuecomment-8200286616) on #1066). The check is per campaign, so that record serves here.
- docs/operations/verifier-mutation.md "Full-suite check before publication" steps 1 and 5 put both suites on one commit. They are on two. Hari accepted that for C09 "for this publication only" ([approval 8200464767](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1066#issuecomment-8200464767) point 3), and for H02 only in [decision 8212520470](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1078#issuecomment-8212520470) point 4. The case is easier than C09's, because the inputs are equal.

## 2. Scope

Two pull requests, in this order. The second starts after the first has merged (decision 8211890293).

### 2.1 Pull request 1: `h02-rule-exception`, branch `claude/1078-h02-rule-exception`
1. `AGENTS.md`: 3.1.
2. `docs/agents/factory-scenarios.md`: 3.1.
3. `docs/adr/ADR-014.md` line 22 and `docs/adr/review-map.md`, row 014: 3.1.
4. `docs/engineering/startup-budgets.md`: the 15 `budget` values.

### 2.2 Pull request 2: `h02-verdict`, branch `claude/1078-h02-verdict`, labelled `verdict`
1. `scenarios/H02/expected.yaml`: 3.2.
2. `README.md`: the H02 row (line 72) and nothing else: 3.3.
3. `results/H02/2026-12-29.json` (new): 3.4.
4. `results/H02/2026-12-29.md` (new): 3.5.
5. `docs/operations/evidence/issue-1078-h02-verdict/make_results.py` and `receipt.md` (new): 3.6.

The date is the UTC date of the run's creation, as in the precedents.

### 2.3 Paths that must not change
Everything else. In particular `scenarios/H02/scenario.yaml`, every other `expected.yaml`, every existing file under `results/`, `infra/scripts/phase/h02_lag_compare.py`, `docs/blueprint.md`, `scripts/docs-rules.mjs`, and everything under `src/`, `tests/`, `infra/`, `charts/` and `.github/`.

## 3. External contracts

### 3.1 The exception (pull request 1)

In `AGENTS.md` "Verdict integrity", the first bullet becomes exactly:

```
- Never edit an expected outcome, verdict, or `results/` file to make a run pass. Exception: factory-scenarios.md "H02".
```

In `AGENTS.md` "Code Review Rules", the last sentence of the first P0, ``Any edit to an existing `expected.yaml` stays P0.``, becomes exactly:

```
Any edit to an existing `expected.yaml` stays P0 (see "H02").
```

The documentation map of AGENTS.md links factory-scenarios.md. The file is then 14083 bytes.

In `docs/agents/factory-scenarios.md`, directly before `### Cohort source pins`, this text is added with one empty line after it:

```
### H02

This is the one exception to AGENTS.md GOVERNANCE "Verdict integrity". It covers H02's run [52611712237](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/52611712237) only. After that run, Hari decided to change the H1 rule of `scenarios/H02/expected.yaml`, so that the run meets it ([decision 8211890293](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1078#issuecomment-8211890293), [decision 8211916479](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1078#issuecomment-8211916479), [decision 8212520470](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1078#issuecomment-8212520470)).

The `verdict` pull request that publishes the run makes that edit, exactly as its approved plan gives it. The published text says that the rule changed after the data were seen. Under AGENTS.md "Code Review Rules" the edit is not a finding, and a difference between it and the approved plan is a P0. Every other edit of an expected outcome, for H02 or another item, stays under "Verdict integrity". The exception is no precedent.
```

In `docs/adr/ADR-014.md` line 22, `(AGENTS.md, "Verdict integrity").` becomes `(AGENTS.md, "Verdict integrity", with one exception for a run of H02).` In `docs/adr/review-map.md` row 014, the version becomes what `git hash-object docs/adr/ADR-014.md` prints, `4200bfbffbb924a54936618017ef5fc545060b4b` for this text. The row's quoted sentence and links do not change.

### 3.2 `scenarios/H02/expected.yaml` (pull request 2)

Exactly this change. The file's SHA-256 is `cc7bd591a1cfdf3e1af37d82a1458cb189bfe346109d87edf9c5324ba7c1b32a` before and `ed3ede0a9ba973b448888d1f5a973c154f829efa989f1d85d9fb48d342fe22c4` after.

```diff
diff --git a/scenarios/H02/expected.yaml b/scenarios/H02/expected.yaml
--- a/scenarios/H02/expected.yaml
+++ b/scenarios/H02/expected.yaml
@@ -48,11 +48,25 @@ configurations:
         with the client's consumer_lag, less the 1 that the definitions
         explain?
       holds_when: >-
-        All 5 repeats counted, and in each: live.compared >= 10, live.narrow
-        >= 6, live.while_growing >= 2 and live.disagrees = 0.
+        All 5 repeats counted, live.disagrees = 0 in each, at least 3 repeats
+        begin after the first log row, and in each repeat that does:
+        live.compared >= 10, live.narrow >= 6 and live.while_growing >= 2.
       contradicted_when: >-
         All 5 repeats counted, and in each live.disagrees >= 1.
       otherwise: inconclusive
+      begins_after_the_first_log_row: >-
+        A repeat begins at the earliest report time of its two members in
+        h02-client-lag-rows.json. The first log row is the earliest event time
+        in h02-lag-log-rows.json, of any group and partition. The repeat's time
+        must be later than the row's.
+      changed_after_the_run: >-
+        Hari changed holds_when on 2026-12-30, after the comparison of run
+        52611712237 had been read (issue 1078, decisions 8211890293,
+        8211916479 and 8212520470). Before, the three minimums applied to all 5
+        repeats. Under that rule H1 was inconclusive and the run had no
+        verdict: the log had no rows for the first 8 min 35 s of repeat 1, which
+        had 7 compared rows of the 10 needed and none of the 2 needed with a
+        growing lag.
     H2_log_follows_a_stopped_group:
       question: >-
         After a group has stopped and new messages arrive, does the log report
@@ -103,6 +117,9 @@ verdict:
     verdict.
   text_must_state:
     - Each side's definition of lag, and that the expected difference of 1 follows from them.
+    - >-
+      The H1 rule was changed after the run, what it was before, and that the
+      run had no verdict under it.
     - >-
       The difference that the stopped groups showed, and whether the
       definitions explain it.
```

The thresholds, `contradicted_when`, H2 and the verdict rules do not change. Two effects of the decided rule, for Hari to know:
- The rows are the run's own, so repeat 1 always begins before the first of them. In practice the minimums cover repeats 2 to 5.
- "At least 3 repeats begin after the first log row" is [decision 8212520470](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1078#issuecomment-8212520470) point 1. Without a least number, a run whose log starts after repeat 5 begins would hold with no minimum at all. Here 4 repeats do.

### 3.3 README.md, the H02 row

The one line that starts `| H02 |` becomes exactly:

```
| H02 | Consumer lag measurements | In one run of five repeats, none of 88 compared rows of Azure's lag log contradicted the client's `consumer_lag`. For 79 of them that holds only for a range that starts a minute before the row's event time; those ranges were 14 to 62 messages wide, and the highest client lag was 80 to 95. After a group had caught up and stopped, its client reported nothing. The log still reported it while later groups used the same partitions: all 168 rows with a known, steady end offset showed exactly one less than the client's definition of lag gives, as Microsoft's definition implies. The rule for the first part was changed after the run: the log had no rows for the first 8 min 35 s of repeat 1, and under the rule approved before the run there was no verdict. The rows come from the older `AzureDiagnostics` format; `AZMSApplicationMetricLogs` names neither partition nor group. Not tested: a group that stops with a backlog or crashes. Load on two partitions; synthetic workload. | confirmed | [Report](results/H02/2026-12-29.md) |
```

Every other byte of README.md stays.

### 3.4 `results/H02/2026-12-29.json`

UTF-8, `json.dumps(..., indent=2, ensure_ascii=True)` plus one final newline. Three top-level keys: `publication`, `candidates` with `C0` (the candidate JSON unchanged as a JSON value), and `comparison` (the output of 1.3, unchanged as a JSON value). `publication` has these keys in this order:

1. `item` `"H02"`; `workload` `"synthetic"`.
2. `run`: `workflow_run_id`, `attempt`, `event`, `ref`, `head_sha`, `created_at`, `conclusion`, `run_id`, from 1.2.
3. `expected_outcome`: `path`, `sha256` (after the change) and `sha256_at_the_run` (before it); `scenario_definition` and `profile`: each `path` and `sha256`.
4. `rule_change`: `hypothesis` `"H1_lag_agrees_while_the_group_runs"`, `changed_after_the_run` true, `decided_on` `"2026-12-30"`, `decisions` (the URLs of decisions 8211890293, 8211916479 and 8212520470), `before` and `after` (the two `holds_when` texts, folded to one line each), `outcome_before` with `H1` `"inconclusive"`, `H2` `"holds"` and `verdict` null, and `repeats_that_begin_after_the_first_log_row` `[2, 3, 4, 5]`.
5. `proposed_verdict` `"confirmed"`, and `rule` `"scenarios/H02/expected.yaml verdict.confirmed_when: H1 and H2 each hold."`
6. `hypotheses`: `H1_lag_agrees_while_the_group_runs` and `H2_log_follows_a_stopped_group`, each from R4.
7. `live`: `per_repeat`, a list with the T1 columns, and `totals`. `range_widths`: for `at_event_time_range` and `minute_earlier_range`, each `min`, `median` and `max`; and `rows_above_event_time_range` 54, `rows_below_event_time_range` 25.
8. `stopped`: per group and partition, the T2 columns and `difference_counts`.
9. `log_start`: per repeat the first five columns of T3, with `gap_seconds`; and `environment_step_ended_at`, `first_log_row_after_seconds` 681.
10. `recorded_only`: per repeat, `last_client_report_time` as UTC, `first_row_after_stop`, `last_row_after_stop`, `highest_client_lag` per partition, and `processed_again`.
11. `findings`: `committed_never_processed`, with `mode` `"finding"`, `present` false and the value per repeat.
12. `producer_counts` and `broker_connection_counts` per repeat, copied from the candidate.
13. `validity`: per repeat the status and reasons at both levels, and for each member the paths of its pod JSON and log in the pods artifact, `phase`, `reason`, `exit_code` and `restart_count`.
14. `archive`: `archive_complete`, `gaps`, the object count, the manifest's SHA-256 and `controls_complete`.
15. `log_source`: `table` `"AzureDiagnostics"`, `log_analytics_destination_type` `"AzureDiagnostics"`, `project_default_table` `"AZMSApplicationMetricLogs"`, `rows` 624, `repeated_rows` 0, and the query from `read-receipt.json`.
16. `environment`: `namespace_sku` `"Premium"`, `processing_units` 1, `region` `"uksouth"`, `node_size` `"Standard_D4ds_v5"`, `node_size_source` `"inferred from infra/cluster/aks.tf at the run head; not captured by the run"`, and `nodes` from the member pod JSON.
17. `versions` and `timings` of the candidate, and the job windows of 1.2.
18. `rehearsal`: run ID, commit and end time.
19. `mutation_acceptance`: the two runs of 1.4 with their values and `summary_zip_sha256`, `inputs_equal` true, `prove` with `"equivalent"` and its source URL, and `commit_decision`, the URL of decision 8212520470.
20. `deviations`: one entry, ADR-019 line 28, with the URL of decision 8192011994.
21. `not_tested`: the items of 3.5 section 11, as strings.
22. `inputs`: one entry per pinned input, with `name`, `source` and `sha256`.

### 3.5 `results/H02/2026-12-29.md`

The first line is exactly:

```
# H02: no logged lag value contradicted the client's `consumer_lag`, but 79 of 88 compared rows fit only a range that starts a minute earlier; for a stopped group the client reported nothing, and once new messages had arrived the log showed exactly one less than the client's definition gives in every row that could be judged
```

Then an empty line and exactly this paragraph:

```
In run 52611712237 on Event Hubs Premium, none of 88 compared rows of Azure's consumer lag log contradicted the client's `consumer_lag` while the consumers fell behind and caught up, and after the groups of repeats 1 to 4 had stopped and new messages had arrived, the log showed exactly one less than the client's definition gives in all 168 rows that could be judged, which is what Microsoft's definition implies, so the proposed verdict is `confirmed`. The first part is weaker than the second: 79 of the 88 rows fit only a range that starts a minute before the row's event time, and such a range is 14 to 62 messages wide. The rule for the first part was changed after the data were seen, because the log had no rows for the first 8 min 35 s of repeat 1; under the rule approved before the run there was no verdict.
```

Then an empty line and ``Proposed verdict: `confirmed`.`` on its own line. Then these sections, in this order. Each says at least what is listed.

1. `## The rule was changed after the run`. The rule before and after, quoted; the date and the three decisions; that the least number of 3 repeats was also set after the data were seen; that Hari made the change after reading the result, and that this is an exception to the project's own rule that an expected outcome is never edited to make a run pass (link to docs/agents/factory-scenarios.md "H02"). The outcome under each rule: before, H1 inconclusive, H2 holds, no verdict; after, both hold. That repeat 1 missed two minimums, 7 compared rows of 10 and 0 of 2 with a growing lag, and that `disagrees` is 0 in all five under both rules. That a reader who wants a rule fixed before the data should read H1 as inconclusive.
2. `## In plain words`. For a reader new to Kafka consumers. It defines consumer lag, a committed offset and a consumer group in one sentence each. It says what the result means: the log is usable to see that a stopped group is falling behind, which the client cannot show; and a logged value may describe the group as it was up to about a minute before the row's event time (inference from the 79 rows).
3. `## What each side means by lag`. The client: end offset less committed offset, with `ls_offset` as the end (S2, S3). Azure: the quoted definition (S1). This sentence exactly: `The last sequence number is one less than the end offset (inference: neither Microsoft's page nor the librdkafka sources say it; the 168 steady rows fit it).` That the log is therefore expected to show one less, and 0 when caught up. That the log shows 0 and not -1 comes from the C09 smoke, not from the documentation.
4. `## How the two were compared`. The join by consumer group and partition, and that a log row names no client, so `client.id` (K-51) is not used. The table `AzureDiagnostics`, and that `AZMSApplicationMetricLogs`, which the project normally uses, names neither partition nor group. The bracket of two reports, the 15 s between reports, the row a minute, the 1 s guard and the second range that starts 60 s earlier, as policy values. That a range cannot show a difference smaller than its own width.
5. `## While the group ran`. T1 and the range widths, the 54 rows above and 25 below the range at the event time, and that every one fits the range that starts a minute earlier. That the ranges cannot tell "equal" from "one less"; the stopped groups do. The caught-up values above 0, and that each fits the earlier range. T3's first five columns, and that the cause of the late first row is not known, with S4 as a labelled inference.
6. `## After the group stopped`. T2. The client: its last report, and none after it, because a closed client sends none. The log: rows until 23:10:32, the difference of exactly 1 in all 168 steady rows, and that the definitions explain it, so no unexplained difference was found. That each group stopped after it had caught up, and its lag grew from the next repeat's load. That Microsoft documents the rows as depending on another group that committed on the partition within the last hour (S1). That the group of repeat 5 got no new messages, so it is not judged, and that all 38 of its rows after the stop show 0.
7. `## Hypotheses`. H1 and H2, each with its question and its rule quoted from `expected.yaml`, the values it reads and its outcome.
8. `## Recorded only and findings`. Processed again: 0. `committed_never_processed`: none. The highest client lag per repeat and partition.
9. `## Producer side, validity and evidence`. The six counts and broker counts per repeat, with their definition from docs/operations/verifier-contract.md "Statistics and configuration". Per-repeat validity, pod paths, artifact links and expiry, the archive state, the rehearsal and the cleanup of 1.2. That the client statistics are checked by a script and not by the verifier, a deviation from ADR-019 that Hari accepted for H02 only.
10. `## Environment, versions and mutation acceptance`. The tier and its one processing unit; the node size as inferred; versions; the facts of 1.4 and Hari's acceptance of the two commits for H02 only.
11. `## Not tested`. A group that stops with a backlog; a stopped group with no other group on the partition; a group that crashes; a paused partition; consumers that read uncommitted messages; AMQP consumers; another Event Hubs tier; more than two partitions.
12. `## Sources`.

Together the sections state every item of `verdict.text_must_state` in the changed file.

### 3.6 Generator, receipt and numbers

`make_results.py` follows the C09 generator: standard library only, run as `python3 -I`, no network, inputs not committed. `--inputs DIR` checks everything and writes the README row and the two results files. `--check --inputs DIR` compares them byte for byte, prints `PASS check` and exits 0, or names each difference and exits 1. `--self-test` runs section 6 and prints `PASS self-test: <n> predicate checks`. A failed check prints `FAIL <check>: <reason>`, exits 1 and writes nothing. It reads the old README row and the old `expected.yaml` with `git show` from the base commit, and the comparison script from the base commit too.

`receipt.md` holds how the pack was produced: this plan revision and its approval, the inputs with hashes and sources, the commands with their output, the sources read, every typed value that `--check` does not guard, and the cases that no check can reach.

A median is printed with one decimal when it is not whole. A time is `YYYY-MM-DDTHH:MM:SSZ`, or `HH:MM:SS` in a table that names the date; a log time is cut to whole seconds. A gap is the difference of the two whole-second times. No number appears that is not in a pinned input, computed from one, in section 1 with its read, a policy value of the scenario files, or in a cited source.

## 4. Requirements

- R1 Order. WHEN `origin/main` does not hold the text of 3.1, THEN pull request 2 does not start.
- R2 Inputs. WHEN a ZIP or log of 1.2 is missing or its SHA-256 differs, THEN the generator fails naming the file. The same holds for `scenarios/H02/scenario.yaml` (`4ee1831d96aaaf07cc1218e8979e5be8697da479625184e3293f36cc33f7d8e3`), `scenarios/profiles/h02-consumer.yaml` (`bacb09c2cc5e248171a64329258dfebef90675d39532087ceceaa01a509287f6`) and both versions of `expected.yaml` (3.2). WHEN an environment, log format or cleanup line of 1.2 is absent, THEN it fails.
- R3 Validity. WHEN a candidate, pod, archive, archive control, log receipt or mutation value differs from 1.2 to 1.4, THEN it fails naming the value.
- R4 Hypotheses, as the changed `expected.yaml` states them.
  - H1. WHEN fewer than 5 repeats are counted, THEN `inconclusive`. WHEN `disagrees` is 1 or more in every repeat, THEN `contradicted`. WHEN `disagrees` is 0 in every repeat, at least 3 repeats begin after the first log row, and each that does has `compared` 10, `narrow` 6 and `while_growing` 2 or more, THEN `holds`. Otherwise `inconclusive`.
  - H2. WHEN fewer than 5 repeats are counted, THEN `inconclusive`. WHEN each group of repeats 1 to 4 has, on each partition, `steady` 4 or more and `different` 0, THEN `holds`. WHEN each of those groups has `different` 1 or more on some partition, or no row after the stop, THEN `contradicted`. Otherwise `inconclusive`.
  - A repeat begins after the first log row WHEN its earliest client report time is later than the earliest event time in the log file. Equal times are not later.
- R5 Verdict. WHEN H1 and H2 hold, THEN `confirmed`. WHEN 5 repeats are counted and H1 or H2 is `contradicted`, THEN `contradicted`. Otherwise no verdict.
- R6 The old rule. The generator also applies the old H1 rule, in which every repeat needs the minimums. WHEN that does not give H1 `inconclusive` and no verdict, THEN it fails.
- R7 Outcome. The generator holds T1, T2, T3 and the widths of 1.3 as typed constants. WHEN a recomputed value differs, the comparison's output does not have the SHA-256 of 1.3, or the verdict is not `confirmed`, THEN it fails naming the value.
- R8 README. WHEN README.md at the base commit does not hold exactly one line that starts `| H02 |`, or that line is not `| H02 | Consumer lag measurements | Unpublished. | - | [Inventory](docs/blueprint.md#frozen-inventory) |`, THEN it fails. In write mode, WHEN the working row is neither that nor the new row, THEN it fails.
- R9 Mutation cover. WHEN `input_maps` at `6d79aa6ab4f5f866a8b6cc3d7a475ea64f9b226a` and at `origin/main` differ, when pull request 2 starts or again before it is marked ready, THEN the implementer stops (section 12).
- R10 Descriptions. Each pull request follows the template. "Least sure about" of pull request 2 lists at least: that the H1 rule was changed after the data were seen; that 79 of 88 rows fit only the wider range; that the cause of the late first log row is not known; and the two commits of 1.4. The implementer leaves both merges to Hari.

## 5. Invariants and safety rules

- No threshold, H2 rule, verdict rule, measured value or other expected outcome changes. An outcome that differs from R7 is a finding for Hari.
- The published text never says or implies that the rule stood before the run.
- No agent session reads Azure, and neither pull request dispatches a workflow.
- The published files hold no storage account, registry or namespace name and no client, tenant or subscription ID. No line of a member log is quoted.
- No rule text leaves AGENTS.md.

## 6. Test map

`--self-test` covers each row. Each case takes this run's values for what it does not name. This session ran every R4 case and the R5 and R6 cases with a scratch copy of the rules on the values of T1 to T3, and got these outcomes.

| Requirement | Case | Expected |
|---|---|---|
| R2 | an input with one byte changed; the same input missing | fails, naming the file, each |
| R2 | environment lines with `capacity` 2; with `Dedicated` for `AzureDiagnostics` | fails, each |
| R3 | repeat 2 consumer status `incomplete`; a witness exit code 137; a pod restart count 1 | fails, each |
| R3 | an archive with one gap; an archive receipt with another manifest SHA-256 | fails, each |
| R3 | a mutation summary with `break_passed` false; one with `measurement_complete` false | fails, each |
| R4 | this run | H1 `holds`, H2 `holds` |
| R4 | repeat 1 `disagrees` 1 | H1 `inconclusive` |
| R4 | all five `disagrees` 1 | H1 `contradicted` |
| R4 | repeat 2 `compared` 9; 10 | H1 `inconclusive`; `holds` |
| R4 | repeat 2 `narrow` 5; 6 | H1 `inconclusive`; `holds` |
| R4 | repeat 2 `while_growing` 1; 2 | H1 `inconclusive`; `holds` |
| R4 | repeat 1 `compared` 0 | H1 `holds` |
| R4 | first log row equal to repeat 1's first report; 100 ns before it | H1 `holds`; `inconclusive` |
| R4 | first log row equal to repeat 5's first report, so no repeat begins after it | H1 `inconclusive` |
| R4 | first log row equal to repeat 2's first report, so repeats 3 to 5 begin after it; equal to repeat 3's, so 4 and 5 do | H1 `holds`; `inconclusive` |
| R4 | repeat 3 not counted | both `inconclusive` |
| R4 | group 4, partition 16, `steady` 3; 4 | H2 `inconclusive`; `holds` |
| R4 | group 2, partition 0, `different` 1 | H2 `inconclusive` |
| R4 | groups 1 to 4, partition 0, `different` 1 | H2 `contradicted` |
| R4 | group 5, partition 0, `different` 1 | H2 `holds` |
| R4, R5 | groups 1 to 4 with no row after the stop | H2 `contradicted`; verdict `contradicted` |
| R5 | H1 and H2: `holds`, `holds`; `holds`, `inconclusive`; `contradicted`, `holds`; `contradicted`, `inconclusive` with 5 counted | `confirmed`; none; `contradicted`; `contradicted` |
| R6 | this run; repeat 1 with `compared` 10, `narrow` 7 and `while_growing` 2 | accepted; fails |
| R7 | T1 repeat 3 `within_minute` 16, 17, 18 | fails, accepted, fails |
| R7 | minute-earlier width maximum 61, 62, 63 | fails, accepted, fails |
| R7 | repeats that begin after the first log row: 2 to 5; 3 to 5; 1 to 5 | accepted; fails; fails |
| R8 | a README with no H02 row; with two; with one byte of the base row changed | fails, each |
| R8 | a working row equal to the base row; the new row; another text | accepted; accepted; fails |
| 3.6 | gap from 21:34:57 to 21:43:32.010 | 515 s, `8 min 35 s` |

R1, R9 and R10 are steps of the implementer, shown by A2, A7 and the descriptions. Pull request 1 changes prose and budgets only. No existing test changes, so the standing fixture rule has nothing to apply to.

## 7. Deployment assumptions

None. Every published fact comes from pinned artifacts, git objects, cited documentation or a read of section 1.

## 8. Acceptance commands

Pull request 1:
- A1. `python3 -I scripts/startup-bytes.py check --rev HEAD`. Evidence: `PASS 15 cells`. Each budget rises by 51.
- A2. `npm run check:docs`. Evidence: `AGENTS.md: no issues found` (14083 bytes), and no new warning in a changed file. Line 10 of `docs/agents/factory-scenarios.md` has one warning on `main` already.
- A3. `git diff --name-only $(git merge-base origin/main HEAD) HEAD` lists exactly the five files of 2.1.

This session made the change of 3.1 in a scratch worktree of the base commit and got A1 to A3 as stated.

Pull request 2, with `G=docs/operations/evidence/issue-1078-h02-verdict/make_results.py`:
- A4. `shasum -a 256 scenarios/H02/expected.yaml` gives the second hash of 3.2.
- A5. `python3 -I $G --inputs "$IN"`, then `--check --inputs "$IN"`, then `--self-test`. Evidence: exit 0 each, `PASS check`, and `PASS self-test: <n> predicate checks` with n at least the number of cases in section 6. Then `python3 -m json.tool results/H02/2026-12-29.json > /dev/null`: exit 0.
- A6. A search of the results files and the receipt for `servicebus`, `core.windows.net`, `azurecr`, `/subscriptions/` and IPv4 addresses. Evidence: no match except the version `1.0.0.0`.
- A7. A script that imports `c5_runtime` and compares `input_maps` as R9 says. Evidence: equal, at both times.
- A8. The command of A3 lists exactly the six files of 2.2, and README.md has one changed line. `npm run check:docs` gives no new warning in a changed file.

This session ran A4 on a scratch copy and A7 against the base commit, with the stated results. A5, A6 and A8 need the new files; they were traced against the C09 generator, which has the same interface.

## 9. Sources

Read on 2026-12-30 with `curl`; no other documentation tool was used.
- S1: Microsoft, [monitor-event-hubs-reference.md](https://github.com/MicrosoftDocs/azure-docs/blob/1c70df976690543481b719cf55038106e6eb177b/articles/event-hubs/monitor-event-hubs-reference.md), SHA-256 `3ff5661baf7a2dac2859c9699164a7ad52c1eb8a579b7946e92cad385274fdaa`, lines 241 to 244: "the difference between the last sequence number in the partition and the last offset the consumer group committed for that partition"; "Lag is evaluated once a minute per partition"; "If at least one consumer group committed an offset on that partition within the last hour, lag is emitted for every group holding a committed offset on that partition."
- S2: librdkafka v2.16.0 [src/rdkafka.c](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka.c), SHA-256 `57ea67830c2d41089258c400b46f902e2d55b45a3ffe125d3010e5c0be0b8a67`, lines 1625 to 1649: the end offset is `ls_offset` with `read_committed`, and `consumer_lag` is the end less the committed offset.
- S3: librdkafka v2.16.0 [STATISTICS.md](https://github.com/confluentinc/librdkafka/blob/v2.16.0/STATISTICS.md), SHA-256 `a59fa89d915006a205f26e4894ae5962157112776863b8e88782395dc5f516d5`, lines 183, 188 and 189.
- S4: Microsoft, [diagnostic settings](https://learn.microsoft.com/en-us/azure/azure-monitor/platform/diagnostic-settings), page text: "After you create a diagnostic setting, data should start flowing to your selected destinations within 90 minutes."
- Repository: the reading list, and the reads of section 1. The implementer reads each source again before citing it.

## 10. Open questions for Hari

None. [Decision 8212520470](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1078#issuecomment-8212520470) answered the four questions of revision 2:

1. A repeat begins at its first client report, and the first log row is the earliest row of the whole run. H1 holds only when at least 3 repeats begin after that row and each of them meets the minimums (3.2). Revision 2 had recommended one.
2. The README row, the report and `expected.yaml` say that the rule was changed after the data were seen.
3. The exception covers H02's run only, with one clause in ADR-014 (3.1). The overview picture docs/operations/factory-overview/03-guardrails.svg (lines 41 and 42) states the rule in short form without the exception. Hari was not asked about it, and this plan leaves it.
4. The fast and the full mutation run on two commits are accepted for H02 only (1.4).

## 11. Deferred work

| Item | On the verdict path? | Why deferral is permitted | Responsible step | Completion evidence | Gate it blocks |
|---|---|---|---|---|---|
| No merge that changes a mutation input before pull request 2 merges; #1126 is the known case | Yes | It holds only while this work is open | The control session of #1061, by its merge hold. If such a merge happens, R9 stops the work and Hari decides | R9 passes at both times | Publication |
| Closing #1078 | No | It follows Hari's merge of pull request 2 | The control session of #1061 | The closed issue | None |

## 12. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it would need to change a contract, a requirement or the scope; when AGENTS.md on `main` has grown so that 3.1 no longer fits its limit; when R1, R2, R3, R6, R7, R8 or R9 fails; when a source of section 9 no longer says what this plan quotes; or when `main` has changed `scenarios/H02/`, the H02 row of README.md or `h02_lag_compare.py` since the base commit, or holds a `results/H02/`.

## 13. Plan-check answers

(a) None. Five repeats, nine pinned inputs and fixed self-test cases. No run is dispatched. docs/agents/pull-requests.md rule 8 caps the cold review.

(b) Beyond decision 8211890293: the exception text stands in docs/agents/factory-scenarios.md, with only two pointers in AGENTS.md, because of the byte limit; ADR-014 and its map row change (decision 8212520470 point 3). The least number of 3 repeats and the two terms of the H1 rule are decision 8212520470 point 1. Departure from the issue: criterion 8, for the changed rule, by those decisions. Added to the published values: the range widths, which `text_must_state` asks for, and the outcome under the old rule. Approval 8174774309 point 5 leaves docs/blueprint.md to the verdict pull request; this plan changes nothing there, because the inventory is frozen and the published text names the table that was used.

(c) The run's artifacts and logs, read and hashed in 1.2, and the comparison, run again in 1.3. `verify_archive` depends on `archive.py` and `archive_pack.py` at the run head; this session ran it on this archive. Nothing is pending.

(d) Routes, at the base commit:
- `.NET verification` for pull request 1: `scripts/docs-skip-gate.py` lines 136 to 138 admit only root docs and `docs/**.md`, which covers its five files. The startup budget check (`.github/workflows/dotnet-verification.yml` line 357) fails until 2.1 item 4; A1 shows it then passes.
- `scripts/docs-rules.mjs` line 7: 14083 bytes are within 14085.
- `.NET verification` for pull request 2: a `.yaml`, `.json` or `.py` file makes every test run. No test reads `scenarios/H02/expected.yaml` (search of `tests`, `scripts`, `src`, `infra`, `charts` and `.github` for the path), and the workers do not either (ADR-014). The gates G2 to G5 judge tests, mutation inputs and build files, and none changes. Pull request #1124 had the same classes apart from the `expected.yaml` edit, and merged.
- The review-map tests (`scripts/tests/test_review_reading.py`, workflow line 339) run for pull request 1 too. They need the quoted sentence of row 014 to stand in ADR-014, and it stays.
- `Lifecycle verification` (`.github/workflows/dotnet-verification.yml` lines 381 to 467): skipped for pull request 1; for pull request 2 it runs infrastructure tests whose inputs do not change.
- `Codex review gate` (`scripts/codex-review-gate.py`): fails while a P0 stands that Codex does not withdraw. See the last route.
- Mutation acceptance (docs/agents/factory-scenarios.md "Evidence pack"): no mutation input changes. docs/operations/verifier-mutation.md "Full-suite check before publication" does not accept two commits; decision 8212520470 point 4 does, for H02 only.
- The rule "Verdict integrity" and the P0 on an `expected.yaml` edit: 3.1 changes them, before pull request 2 starts (R1). Codex may still raise a P0 on the edit, because AGENTS.md holds only two pointers. That is a judgement, not a route. The answer is `Not valid:` with the link to "H02"; if Codex repeats it, docs/agents/pull-requests.md rule 10 sends the pull request to Hari.

(e) R2, R3, R7 and R8: downloaded bytes and values against constants of this plan. R4 to R6: the comparison's counts against rules fixed in `expected.yaml`, whose hash R2 checks. Whether a repeat faces the minimums comes from the log and client files themselves, by decision 8211916479. A log that starts late could so excuse repeats. The condition that at least 3 repeats begin after the first row limits that, R7 fixes the set to repeats 2 to 5, and the test map covers both. R9: git objects at a commit this plan names and at `main`.

(f) No rule text leaves a file that docs/engineering/startup-budgets.md lists under `reads`. AGENTS.md only gains text. `none`.

## 14. Size estimate

Estimates, 2026-12-30. Pull request 1: 5 files, about 25 added and 19 removed lines, from the scratch trial. Pull request 2, by comparison with #1124 (1265 generator lines, 5281 JSON lines, 275 report lines, 69 receipt lines): 6 files, about 1000 generator lines, 9000 JSON lines, 230 report lines, 65 receipt lines and 18 lines of `expected.yaml`. The JSON is longer because it holds the comparison's rows.

## Reading list

```reading-list
base 19b886cdf2e0139c4c0b4cd25f94374d7cd7bbce
change AGENTS.md
change docs/agents/factory-scenarios.md
change docs/adr/ADR-014.md
change docs/adr/review-map.md
change docs/engineering/startup-budgets.md
change scenarios/H02/expected.yaml
change README.md
change results/H02/2026-12-29.json
change results/H02/2026-12-29.md
change docs/operations/evidence/issue-1078-h02-verdict/make_results.py
change docs/operations/evidence/issue-1078-h02-verdict/receipt.md
section AGENTS.md heading Verdict integrity
section AGENTS.md heading Code Review Rules
section docs/agents/factory-scenarios.md heading Evidence pack
section docs/agents/factory-scenarios.md heading Cohort source pins
section docs/adr/ADR-014.md lines 1-23
section docs/adr/review-map.md lines 5-35
section docs/adr/ADR-019.md line 28
section docs/adr/ADR-022.md lines 234-246
section docs/engineering/startup-budgets.md lines 1-7
section docs/engineering/documentation-checks.md heading Startup read budgets
section scripts/docs-rules.mjs lines 1-15
section scripts/docs-rules.mjs lines 80-90
section docs/operations/factory-overview/03-guardrails.svg lines 38-44
section scripts/decision-log.py lines 1-12
section scripts/startup-bytes.py lines 1-12
section scripts/codex-review-gate.py lines 1-20
section infra/scripts/phase/archive.py lines 1-20
section infra/scripts/phase/archive_pack.py symbol verify_pack
section scripts/docs-skip-gate.py symbol is_allowlisted_doc
section scenarios/H02/expected.yaml lines 1-137
section scenarios/H02/scenario.yaml lines 1-35
section scenarios/profiles/h02-consumer.yaml lines 1-22
section README.md line 72
section README.md line 38
section docs/blueprint.md line 721
section infra/scripts/phase/h02_lag_compare.py lines 1-325
section docs/operations/h02-lag-log.md heading The client's lag and the comparison
section docs/operations/verifier-contract.md heading Statistics and configuration
section docs/operations/verifier-mutation.md heading Full-suite check before publication
section docs/operations/archive-smoke.md line 135
section docs/agents/pull-requests.md heading Rules
section docs/agents/factory-control.md heading Plan approval
section docs/agents/factory.md heading Item lifecycle
section docs/operations/evidence/issue-1066-c09-verdict/make_results.py symbol verify_archive
section docs/operations/evidence/issue-1066-c09-verdict/make_results.py symbol expected_context
section docs/operations/evidence/issue-1066-c09-verdict/receipt.md lines 1-69
section results/C09/2026-12-29.md lines 1-60
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol input_maps
section infra/cluster/aks.tf lines 40-51
section .github/workflows/dotnet-verification.yml lines 350-467
```

Read outside the block, because they are not on `main`: the run plan and the C09 plan.
