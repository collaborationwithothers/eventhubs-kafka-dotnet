Revision: 7

Changes since revision 6 (`3ff328c43d3167212b22001918f7532012a67eb4`), applying Hari's [decision 7526671186](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/810#issuecomment-7526671186) ("A, with the notes") with the literal text of the [revision 6 check 7526233023](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/810#issuecomment-7526233023):
- Finding 1: 3D.7 K3.2 masks the expression `len(physical) == 2` in the runner's `aggregate`, and K3.4 has it read `len(physical) in (2, 3)` at `C07_S`; both clauses of 2.4 item 7 admit the matching runner and `test_c5_workflow.py` changes; 6.4 adds V28; section 10 (d) adds the acceptance aggregate route.
- The notes: section 13 and section 10 (a) name the 50-name stop; 2.4 item 7 admits the companion-limit paragraph of `docs/operations/verifier-mutation.md`.
- P2-1 of that check (a V26 case at exactly 50 added names) is applied in implementation, not written here (decision 7526671186 point 2).
- Sections 1 and 11a record the decision.

This revision changes a contract and the scope, so it gets one fresh check (decision 7526671186 point 3).

Earlier changes, revision 6:

Changes since revision 5 (`c30672f761793dd6fafaaf689ee61108725d3af7`), applying Hari's [decision 7525989300](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/810#issuecomment-7525989300) ("A, and apply 1 and 3") on the [revision 5 check 7521238720](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/810#issuecomment-7521238720), each with the check's literal text:
- Finding 1: 3D.7 K3.6 adds `committed_physical_owners`, which maps `-p1` and `-p2` to three physical cohorts only for declarations with the three-key `"bootstrap"`; section 10 (d) names it; V27 asserts its mapping for the runner at `C02_S` is unchanged.
- Finding 2, option A: 3D.7 K4 bounds the companion workflow at 256 matrix rows, so at most 50 names are added over `C02_S`; the 3D.6 stop and R4-9 stop the re-cut when it adds more than 50 names; V26 adds the 51-name case.
- Finding 3: section 2.4 item 7 adds `tests/Parchwell.Verifier.Tests/Mutation/test_c5_workflow.py` to the files allowed to change.
- Section 1 (authority) and section 11a record the decision.

This revision changes a contract, a stop and the scope, so it gets one fresh check (decision 7525989300 point 3).

Earlier changes, revision 5:

Changes since revision 4 (`e2c116fecb65766ab4e60638f3c672a436c0397b`), applying Hari's [decision 7520608192](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/810#issuecomment-7520608192) point 1 on the [handoff 7519890430](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/810#issuecomment-7519890430), option B:
- 3D.7 K3 and K4 are written out for C07. The C07 rule admits moved and removed cuts of the two consumer targets, and a third static-field cohort for the cohort groups `consumer-phase-evidence-p1` and `-p2`, so that `consumer-judgement-crossing`, `consumer-phase-evidence-p1-b`, `-p2-a` and `-p2-b` can be split to the 1400 s estimate of [decision 7516040698](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/810#issuecomment-7516040698) point 1. The span table that bounded added cuts (`C07_RECUT_SPANS`) no longer bounds them (3D.7 K3, "Why the span table goes").
- 3D.6 records the sizing route as Hari's decisions since revision 4 set it, and adds the re-cut S5 and the one sizing dispatch of decision 7520608192 points 2 and 3, with a stop when a shard cannot reach 1400 s.
- 2.4 item 7 and the "must not change" paragraph of section 2 name the runner and companion changes those decisions admit.
- 6.4 gains V23 to V27; section 5 names the two test cases whose expected result this revision reverses.
- Sections 1 (authority), 10, 11a, 13 and 14 follow.

Every other section keeps its revision 4 text. Decisions [7472504163](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/810#issuecomment-7472504163), [7473347800](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/810#issuecomment-7473347800) and [7475187019](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/810#issuecomment-7475187019) amend other sections as those decisions state; this revision does not write them in. The text this revision adds was written against `main` at `8484bab7ca86046e7dbb073cb1f4662f3709a420` and the `c07-verifier` branch head S4 `a896884ac9c04042340be78406f40132214977a4`; the unchanged sections keep their citations at `f302391cf3ee02c61292ab29344d8e6695ab578b` and were not re-read.

This revision changes a verifier-route contract (3D.7), so it gets one fresh check (docs/agents/factory.md "Item lifecycle" step 1; decision 7520608192 point 1).

Earlier changes, revision 4:

Changes since revision 3 (`94e0151c4503525b6ce434d5caae6b17f1df84db`), applying Hari's [decision 7466468646](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/810#issuecomment-7466468646) on the [decision request 7466157641](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/810#issuecomment-7466157641), which answers the [revision 3 check 7466144520](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/810#issuecomment-7466144520) finding 1:
- The C07 phase budget changes from `(9400, 6600)` to `(11800, 6600)` in 3C.2 O6 and section 11a Q2; the repeat timeline states "phase budget 11800 s: the 6600 s reserve plus four repeats of 1300 s, a policy value, not a measurement"; T3-2 pins `budget('C07') == (11800, 6600)`.
- The revision 3 check's two P2s marked `apply in implementation` stand, as the decision states; this revision does not write them in.

This revision changes a policy value, so it gets one fresh check (docs/agents/factory.md "Item lifecycle" step 1; decision 7466468646).

Earlier changes, revision 3:

Changes since revision 2 (`7a01b86aa462da51d1dff60214773b70aefc73c6`), applying Hari's [decision 7466001297](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/810#issuecomment-7466001297) on the [decision request 7465653469](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/810#issuecomment-7465653469):
- Point 1: 3B.1 is the decided content, no longer a proposal; its evidence sentence on the join window follows point 2.
- Point 2: option (A) of the revision 2 check finding 2: in 3D.3 `Js` is the overlap instance's registration `registered_utc`; `consumer_overlap_started_utc` is recorded evidence only; V8 and V9 keep their values measured from `Js`.
- Point 3: the revision 2 check finding 1 literal text added to 3D.4, R4-5 and V11 to V14.
- Point 4: the time limits and capacities of 3A.1 and 3C.2 O6 are decided.
- Points 5 to 8: section 11 states `None`; the answers are in section 11a; D1 and D2 are accepted by name (section 7).
- Point 9: the revision 2 check's P2 written into 3A.2.
- Base commit moved to `f302391cf3ee02c61292ab29344d8e6695ab578b`; `git diff --stat fe2e6ac3d9a543d06ca7b30e07e044a3fc66e760 f302391cf3ee02c61292ab29344d8e6695ab578b` lists only `.claude/hooks/factory-telemetry.py`, its test and `docs/operations/factory-braintrust.md`, none of which this plan cites or changes.

This revision applies Hari's answers and changes a verifier contract, so it gets one fresh check (docs/agents/factory.md "Item lifecycle" step 1; `plan-pr` skill step 5).

Earlier changes: revision 2 applied the [revision 1 check 7465461053](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/810#issuecomment-7465461053) findings 1 to 5 and moved the base to `fe2e6ac3d9a543d06ca7b30e07e044a3fc66e760`.

Written in parallel with the C02 pull requests of #806 under [#794 decision 7465075226](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/794#issuecomment-7465075226); it is revised once those pull requests merge, where they change what it plans.

# c07-run: C07 scenario, workflow, verifier and rehearsal

This plan covers C07 ("Eager versus `cooperative-sticky` assignment under bursts") as one ordered set of five pull requests: `c07-member`, `c07-scenario`, `c07-workflow`, `c07-verifier` and `c07-rehearsal`. Together they let one rehearsal and then one dispatch of `scenario.yml` run five repeats of each configuration, in which a second subject instance joins while the first still runs and the first then leaves, under a load burst, and let the verifier report how many partitions the witness gave up and how long it stopped processing. No pull request dispatches anything or publishes a result.

Each C07 pull request builds on the matching C02 pull request of the approved [c02-run plan](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/806#issuecomment-7463064178) (revision 3, `items/806/plan-c02-run.md` at `a231dab7e796eeb3ec49492ccfeac56949b54db7`), which is not on `main` yet. The expected outcome, every hypothesis, decision rule, threshold and verdict rule, the time limits and capacities, the workflow change, the mutation route, every dispatch and two deployment risks are Hari's; he decided them in [decision 7466001297](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/810#issuecomment-7466001297) (section 11a). This plan decides none of them.

Base commit: `main` at `f302391cf3ee02c61292ab29344d8e6695ab578b`, which differs from `fe2e6ac3d9a543d06ca7b30e07e044a3fc66e760` only in files this plan neither cites nor changes (revision 3 changes, above). Revision 1 read the repository at `141da5f81822ca7e856ed84c6234617529369e6e`; `git diff --stat 141da5f81822ca7e856ed84c6234617529369e6e fe2e6ac3d9a543d06ca7b30e07e044a3fc66e760` lists only the 25 files of pull request 809 (`c02-member`). Citations below into those files name the base commit's lines where this revision re-read them; every other citation is unchanged between the two commits. "C02 plan" means `items/806/plan-c02-run.md` at `a231dab7e796eeb3ec49492ccfeac56949b54db7`; "PR 809" means the merged `c02-member` pull request, head `e8d4ed05e6cbabc4d7f2a56caa0cdf133e22ecc7`.

## 1. Goal and authority

Goal. After the five pull requests merge, a rehearsal of C07 passes on the merged `main` commit, and a dispatch of `.github/workflows/scenario.yml` with scenario `C07` runs five repeats of C0 (every member at the baseline `partition.assignment.strategy` `range,roundrobin`) and five of C1 (every member at `cooperative-sticky`). In each repeat the witness and the first subject instance start together; 60 s after the start line the workflow confirms the first instance still runs and starts the second subject instance as a new Job; 180 s after the start line it deletes the first instance's pod, which leaves with `Close`. All of this falls inside a 240 s burst of 30 messages per second. The verifier judges the three members, times the takeover of the first instance's partitions, and reports how many partitions the witness gave up and the longest time it processed nothing, around the join and around the leave. Today none of this runs:
- No `scenarios/C07/` exists, and the consumer path admits C01, C03, C04, C06, C10 and C18 only (C02 plan section 2 cites each list; the C02 pull requests add C02).
- The override policy admits `partition.assignment.strategy` only as an omission, for C08 only (`src/Parchwell.Kafka/Configuration/KafkaScenarioOverrideSetting.cs` line 145), and the worker rejects the key as `consumer_setting_not_supported` (`src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingPlan.cs` lines 44 to 49).
- Three places read an `assigned` row as a member's whole holding, which is wrong under `cooperative-sticky`, where Confluent.Kafka passes "an incremental assignment - are in addition to those already being consumed from" (S56): the verifier's `Held` (`src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/ConsumerJudgement.cs` lines 154 to 158: `if(row.Event=="assigned")held=new HashSet<int>(row.Partitions??[])`), the workflow's readiness check (`infra/scripts/phase/consumer_repeat.py` lines 1279 to 1296: the last `partition_event` row only), and the worker's in-memory set (`ConsumerProcessingWorker.cs` line 220: `held.Clear(); held.UnionWith(partitions)`).
- The takeover rules look for one `assigned` row that holds every partition the stopped instance held (`ConsumerJudgement.cs` lines 337 to 343 and 268 to 278), so a takeover split between two members, or across incremental rows, reads `no_reassignment`.
- No workflow path starts a subject instance while another runs: a later instance reuses the first's Job name and starts only after the first has ended and its Job is deleted (`consumer_repeat.py` lines 832 to 873 and 957 to 1016), and the chart admits only the modes `consumer-subject` and `consumer-witness` (`charts/parchwell/templates/jobs.yaml` line 7).
- Nothing in the verifier counts revoked partitions or measures a pause in processing (`ConsumerJudgement.cs`: the only time arithmetic on processed rows is C03's at line 201).

Authority, in creation order (catch-up of #810 and its parent #794 on 2026-12-06 with `scripts/issue-context.py catchup --issue 810 --role planning --parent 794` and `scripts/decision-log.py --issue 810 --issue 794`, both exit 0):
- The issue body of #810: split entry 3 of #794 ("C07: assignor setting, incremental holdings, burst stage, revoked and gap measures, overlap for the broker-side half of K-22, rehearsal, verifier, scenario and expected outcome"); predecessor #802 merged; the question; plan on top of the C02 plan and state each dependency on a C02 change not on `main` as a predecessor of the affected pull request; settle three open points (every use of partition-event rows in the verifier, whether the consumer path accepts a multi-stage profile, how the rehearsal can drive the overlap); carry the `Repeat timeline:` field; add C07 to the rehearsal runner, `REHEARSAL_GATED` and the rehearsal workflow's input before its first dispatch; the expected outcome, hypotheses, decision rules, verdict, every dispatch and every protected-path merge are Hari's; open points go under "Open questions for Hari".
- [Decision 7465080194](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/810#issuecomment-7465080194) on #810 links and adopts, as written on #794: [7460439937](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/794#issuecomment-7460439937) (the standing decision [#499 7234963031](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/499#issuecomment-7234963031), all four points); [7461393530](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/794#issuecomment-7461393530) (point 4: K-22's broker-side half tested in C07 with overlapping Jobs, the Deployment controller half stated as not tested; point 6: rehearsal entry before the first dispatch; point 7: the narrowing); [7461431864](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/794#issuecomment-7461431864) (the #794 label is the label point 1 of the standing decision reads for this issue); [7465075226](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/794#issuecomment-7465075226) (planned now, in parallel with the C02 pull requests, with #802 as the only predecessor).
- [decision 7466001297](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/810#issuecomment-7466001297) on #810: Hari's answers to the revision 2 decision request (section 11a).
- [Decision 7466468646](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/810#issuecomment-7466468646) on #810: the C07 phase budget `(11800, 6600)`, replacing point 4's `(9400, 6600)` (section 11a, Q2).
- Revision 5 authority, read at the catch-up of 2026-12-08 (`scripts/issue-context.py catchup --issue 810 --role planning` and `scripts/decision-log.py --issue 810`, both exit 0), each a `## Decision` or `## Approval` on #810 in creation order: [approval 7466567971](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/810#issuecomment-7466567971) of revision 4; decisions [7472504163](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/810#issuecomment-7472504163), [7473347800](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/810#issuecomment-7473347800) and [7475187019](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/810#issuecomment-7475187019) (amendments to `c07-member`, the C02 byte copies and `c07-workflow`); [7507421331](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/810#issuecomment-7507421331) (re-cut of the over-limit shards of sizing run 47959645275, one more sizing dispatch, and the #806 companion and limit amendments adopted for C07 where the re-cut needs them); [7510197145](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/810#issuecomment-7510197145) (the 2150 s target holds for `c07-verifier`; re-cut three shards; one more dispatch); [7516040698](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/810#issuecomment-7516040698) (re-cut every shard of both targets to an estimate of at most 1400 s; one more dispatch); [7518523704](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/810#issuecomment-7518523704) (dispatch at S4 with four shards left uncut, as an exception); [7520608192](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/810#issuecomment-7520608192) (revision 5, then the re-cut S5 and one more dispatch); [decision 7525989300](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/810#issuecomment-7525989300) (revision 6: findings 1 to 3 of the [revision 5 check 7521238720](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/810#issuecomment-7521238720), with option A for finding 2); [decision 7526671186](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/810#issuecomment-7526671186) (revision 7: finding 1 of the [revision 6 check 7526233023](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/810#issuecomment-7526233023) and its notes). None of them decides whether the 2650 s ceiling of [#806 decision 7491814030](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/806#issuecomment-7491814030) applies to C07, and this plan does not.
- [#794 decisions 7461409221](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/794#issuecomment-7461409221) and [7461519041](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/794#issuecomment-7461519041) are not adopted on #810; context only.
- docs/adr/ADR-022.md: the decision (lines 16 to 62), Amendment 1 (lines 64 to 105: "Stop", "Subject instances", "Members", "Consumer errors", "Rebalance count", "Takeover timing", "Configuration fidelity") and Amendment 2 (lines 107 to 146): "Group settings" (every C07 member runs the configuration's settings), "Holdings" (cooperative `assigned` rows add, eager rows replace, every holdings rule reads them this way, "Takeover timing" included), "Overlap" (the second instance starts J seconds after the start line while the first runs; T later than J; at most two subject instances at once), "Configuration fidelity", "Invalid run" (lines 127 to 139), and the K-22 consequence (line 142). docs/blueprint.md section 12: the C07 row (line 640) and its fold note (line 751).

Evidence, not authority: [proposal revision 1](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/794#issuecomment-7460519809) (C07 rows); the C02 plan (approved for #806, not for #810: this plan reuses its contracts by citation and changes none of them); `results/C04/2026-12-06.md` line 11 (each later C04 subject instance was assigned partitions 33.336 to 47.791 s after it registered, on Event Hubs, eager, dynamic).

Approval route. Under docs/agents/factory.md "Control session" "Plan approval", this plan is reserved to Hari: its files include protected paths (`expected.yaml`, `Parchwell.Verifier*/`, `/.*/` for the workflows, `*.csproj`, `/scripts/` for `run-mutation-tests.py`), it changes files under `/scenarios/` (reserved item 9), and it names runs of `scenario.yml`, which reaches Azure (reserved item 4). Point 1 of the standing decision approves a revision only when its newest fresh check states `Blocking findings: none` and section 11 states `None`. Section 11 states `None` from this revision; a run of `scenario.yml` still needs its own comment with Hari's thumbs-up (section 11a, Q6).

## 1a. Plan template

```
Item: C07 Eager versus cooperative-sticky assignment under bursts
Hypothesis: as decided (3B.1; [decision 7466001297](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/810#issuecomment-7466001297) point 1): H1 the witness gives up no partition at the leave in C1; H2 it gives up some but not all at the join in C1; H3 it gives up every partition it holds at the join and some at the leave in C0; H4 its longest pause in processing around the leave is shorter in C1 than in C0; H5 the same around the join.
Decision rules: 3B.1 as decided, written into scenarios/C07/expected.yaml.
Configurations: C0 every member at the baseline partition.assignment.strategy range,roundrobin; C1 every member at cooperative-sticky; every other setting at the baseline in both.
Fault injected: the workflow starts the second subject instance 60 s after the start line while the first runs (ADR-022 Amendment 2 "Overlap"), and deletes the first instance's pod 180 s after the start line; it leaves with Close (Amendment 1 "Stop").
Measures: reassignment, overlap_assigned_before_stop, witness_held_at_start, witness_revoked, witness_gap (3D.3), and the stop keys of C18 (docs/operations/verifier-contract.md).
Repeats: 5 per configuration.
Repeat timeline: below.
Harness changes needed: the assignor setting and every-member settings (3A), the burst profile (3A.1), the overlapping Job (3C), cooperative holdings in the readiness check, worker and verifier (3A.4, 3C.2, 3D.2), the verifier keys (3D.3), the rehearsal overlap (3E).
Enforced checks: none new beyond the extensions listed in section 4; one new invalid-run reason, consumer_overlap_unconfirmed, implements ADR-022 Amendment 2's overlap condition (3D.4).
Expected outcome file: scenarios/C07/expected.yaml (approved with this plan; decision 7466001297 point 1)
```

Repeat timeline (C0 and C1 are the same; only the members' assignor differs). Times are from the subject's apply unless stated; bounds are configured caps, not measurements.
- S1, S2: render (bound 120 s) and apply (bound 60 s) the first subject instance, then the witness (`consumer_repeat.py` lines 424 to 425 and 1115 to 1132). Each member's 900000 ms window starts at its own `Subscribe` (3A.1; ADR-022 "Stop and observation boundary").
- S3: readiness polls the member records every 5 s, capped at 300 s from the witness apply (lines 42 to 43), until both members' replayed holdings (3C.2) are disjoint and cover partitions 0 to 31. The start snapshot is taken in S4 (`StartLineHandler.cs` lines 31 to 53).
- S3a: read the first instance's one running pod (bound 30 s, line 95), start its pod watch and log stream (lines 540 to 562), and render the overlap Job to its own file (3C.2 O1).
- S4: the start line (Job deadline 150 s, line 92). `start_line_returned_at` is the runner time when S4 returns (lines 564 to 567); the overlap and the stop are both scheduled from that one value (3C.2 O2).
- S4o: at `start_line_returned_at` + 60 s, read the first instance's pod (bound 30 s) and, when it is still running, apply the overlap Job (bound 60 s), on its own thread while S5 runs (3C.2 O3). The second instance then registers, subscribes and joins. C04's later instances were assigned 33.336 to 47.791 s after they registered (`results/C04/2026-12-06.md` line 11); the time from apply to registration is not measured (D2).
- S4a: at `start_line_returned_at` + 180 s, delete the first instance's pod (`--wait=false`, bound 60 s, line 97) on the stop thread, as C18 does with 60 s (lines 564 to 579). The 120 s from S4o to S4a is a policy value: it is meant to let the join rebalance finish before the leave; `overlap_assigned_before_stop` (3D.3) records whether it did, and the decision rules count only repeats where it did.
- S5: the load generator (Job deadline 1140 s, line 93) offers 30 messages per second for 240 s (`scenarios/profiles/c07-consumer.yaml`, 3A.1; one attempt is one message, `WorkloadGenerator.cs` lines 128 to 157). S4o and S4a fall inside the load when the load starts within 60 s of the start line (inference: the C18 repeat put its 60 s stop inside a 150 s load, `results/C18/2026-11-29.md`). With 100 ms of processing per message one member processes at most 10 messages per second, so 30 per second exceeds what two members can process and the members keep a backlog through both rebalances (arithmetic from the profile, not a measurement; the record append adds time to each message, not measured, ADR-022 "Consequences").
- S6: wait for the first instance (remaining of 1800 s from its apply, line 91, plus the 90 s margin, line 57), collect (210 s, line 58); note `s6_ended_at`. S6o: wait for the overlap instance, anchored to its own apply as the C06 successor's is (lines 920 to 921), collect, delete and confirm. S7: the witness, whose window ends about 900 s after its `Subscribe`.
- Stop evidence: the watch and log stream stop (25 s, line 96) and `pod-stop.json` is written; the end is confirmed only when a `terminated` event of the first pod's uid arrived after the delete and no later than `s6_ended_at` (lines 587 to 602).
- S8: verify (Job deadline 750 s, line 94), completion deadline 30000 ms. Against the verifier's rules: every partition's committed frontier must reach its end offset E[p] (ADR-022 "Completion"). The load is 7200 messages; the backlog drains after the load ends with two members. Estimate, 2026-12-06, computed by script from the profile and the processing delay only, with the load starting at the start line and no pause for rebalances: drained about 300 s after the start line at 100 ms per message and about 480 s at 150 ms with a third member from 60 s to 180 s, and about 360 s and 540 s with two members throughout. Each member's 900 s window starts at its own `Subscribe`, before S3; the witness closes after the drain only when the time from its `Subscribe` to `start_line_returned_at` is below 900 s minus the drain time, which the caps of S3 to S4 do not ensure (`consumer_repeat.py` lines 158 to 162 give up to 960 s from the witness's apply, and the S3a render of 3C.2 O1 adds 120 s). The overlap instance subscribes after S4o, so its window covers the rest of the drain (inference). The window bound is 1620000 ms (`docs/operations/consumer-workflow.md` line 91).
- Configured worst case of one repeat: `worst_case_seconds('C07')` is computed by the implementer from the formula at lines 142 to 197 with the overlap steps added (3C.2 O6); this plan bounds it at 6600 s, the reserve Hari decided (decision 7466001297 point 4).
- Phase budget 11800 s: the 6600 s reserve plus four repeats of 1300 s, a policy value, not a measurement (decision 7466468646). A repeat starts only while more than the reserve remains of the phase budget (`consumer_repeat.py` lines 287 to 298), and each C07 repeat lasts more than 960 s (the overlap Job is applied 60 s after the start line returns and its 900000 ms window runs from its own `Subscribe`), so the 9400 s budget of revision 3 would start only three repeats.

## 2. Scope

An ordered set of five pull requests under docs/agents/factory.md "Item lifecycle" step 3 "Split by scope". Each merges green on its own. Merge order: `c07-member`, `c07-scenario`, `c07-workflow`, `c07-verifier`, `c07-rehearsal`, as for C02 and for the same reason: the rehearsal runs the verifier. Each touches a protected path, so Hari merges each.

Predecessors (issue body; [decision 7465075226](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/794#issuecomment-7465075226)). Each C07 pull request is built only after the C02 pull request it names has merged, because it extends what that pull request adds:
- `c07-member` after `c02-member` (PR 809, merged at the base commit): the `EveryMemberSettings` flag on `ConsumerProcessingDefinition` and its use in the worker plan source and the loader (PR 809, `src/Parchwell.Scenarios/Contracts/ScenarioContracts.cs`), and the integer-with-omission form of the override entries.
- `c07-scenario` after `c02-scenario`: the load generator admission list and its tests.
- `c07-workflow` after `c02-workflow`: C02 in `SCENARIOS`, `STOP_SCENARIOS`, `REHEARSAL_GATED`, the archive lists and `scenario.yml`.
- `c07-verifier` after `c02-verifier`: the verifier's use of `EveryMemberSettings` (C02 plan 3D.2), the C02 keys, and the C02 receipt rule in `c5_runtime.py` (C02 plan 3D.7), which the C07 rule extends (3D.7).
- `c07-rehearsal` after `c02-rehearsal`: the pod-delete form, the emulated watch and log stream (C02 plan 3E.2).

Line numbers below are at the base commit. Where a C02 pull request changes the same lines first, the implementer applies the C07 change at the same member or list as it stands after that merge.

### 2.1 Pull request 1: `c07-member`

Files allowed to change:
1. `scenarios/C07/scenario.yaml` (new; 3A.1 byte for byte) and `scenarios/profiles/c07-consumer.yaml` (new; 3A.1 byte for byte).
2. `src/Parchwell.Kafka/Configuration/KafkaScenarioOverrideSetting.cs`: one new constructor and line 145 (3A.2); `src/Parchwell.Scenarios/Resolution/ScenarioResolver.cs` only if 3A.2's omission test fails without a change there.
3. `src/Parchwell.Scenarios/Loading/ConsumerProcessingDefinitionReader.cs` and `src/Parchwell.Scenarios/Contracts/ScenarioContracts.cs` (3A.3).
4. `src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingPlan.cs` (accepted keys), `ConsumerProcessingOptions.cs` `Validate` (lines 26 to 35: admission and the Job name check), `ScenarioConsumerProcessingPlanSource.cs` (admission, `RecordsConsumerErrors`, doc comment), `ConsumerProcessingWorker.cs` `PartitionEvent` (lines 217 to 230) only (3A.4).
5. `src/Parchwell.Enrichment/Parchwell.Enrichment.csproj`: one `Content` line for `scenarios/C07/scenario.yaml` and one for `scenarios/profiles/c07-consumer.yaml`, in the form of the C18 lines.
6. `charts/parchwell/templates/_consumer.tpl`, `charts/parchwell/templates/jobs.yaml`, `charts/parchwell/values.schema.json`, `charts/parchwell/tests/test_consumer_chart.py` (3A.5).
7. Tests: `tests/Parchwell.Kafka.Tests/Configuration/ScenarioOverrideMetadataTests.cs`; `tests/Parchwell.Scenarios.Tests/` (one new file `C07ConsumerProcessingDefinitionTests.cs`, and existing consumer definition tests under the fixture rule of section 5); `tests/Parchwell.Enrichment.Tests/ConsumerProcessing/` (`ConsumerProcessingWorkerTests.cs`, the every-member plan source tests that PR 809 adds, and one new file `CooperativePartitionEventTests.cs`); `tests/Parchwell.ArchitectureTests/DeploymentContracts/EnrichmentScenarioPackagingTests.cs` and `ChartContractTests.cs`.
8. `docs/operations/scenario-contract.md` and `docs/operations/chart-contract.md` (3A.6).
9. `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`, only by what `renew` writes under 3A.7.

### 2.2 Pull request 2: `c07-scenario`

1. `scenarios/C07/expected.yaml` (new, protected; 3B.1 byte for byte).
2. `src/Parchwell.LoadGen/Run/Input/LoadGenHostOptions.cs` (admission list and summary comment) and `src/Parchwell.LoadGen/Parchwell.LoadGen.csproj` (two `Content` lines, as in 2.1 item 5).
3. `tests/Parchwell.LoadGen.Tests/Host/C03AdmissionTests.cs`: the C07 cases of 6.2.
4. `docs/operations/consumer-workflow.md` line 1: "C07 has its scenario and load generator input; its workflow admission, verifier and rehearsal come with pull requests 3 to 5 of the C07 split." appended as one sentence.
5. `c5-runtime-qualification.json`, only by what `renew` writes under 3A.7.

### 2.3 Pull request 3: `c07-workflow`

1. `.github/workflows/scenario.yml` (protected; hard safety rule 8), only at the places 3C.1 gives (decision 7466001297 point 5).
2. `infra/scripts/lifecycle/check-offline.sh` (the pinned options list, at the place 3C.1 gives C07 in the workflow).
3. `infra/scripts/phase/phase.py`: `SCENARIOS`, `CONSUMER_SCENARIOS`, the stop-verify pair (lines 713 and 726) and its overlap pair (3C.2 O5), `job_name` only if the mode alone does not give the overlap Job its name, `REHEARSAL_GATED` and its comment.
4. `infra/scripts/phase/consumer_repeat.py` (3C.2).
5. `infra/scripts/lifecycle/lifecycle.sh`, only at the `collect-job` destination check (lines 289 to 300), and only if it rejects collecting the overlap Job under its own name.
6. `infra/scripts/phase/archive.py` and `infra/scripts/phase/archive_pack.py` (3C.4).
7. Tests: `infra/scripts/phase/tests/test_workflow.py`, `test_phase.py`, `test_consumer_repeat.py` (a C07 test class, the C07 budget pins, and the readiness cases of 6.3), `test_archive_consumer.py`, `test_archive_config.py`, `test_archive_pack.py`, and any test that pins a list this pull request extends, under the fixture rule.
8. `docs/operations/consumer-workflow.md` (C07 in each list; the overlap step in "Order of one repeat"; the `overlap-start.json` keys) and `docs/operations/archive-smoke.md` (one C07 paragraph, in the C02 paragraph's form); `docs/operations/rehearsal.md` one sentence: "C07 is gated from pull request 3 of the C07 split; until pull request 5 merges, its rehearsal cannot pass, so no C07 dispatch can start."

### 2.4 Pull request 4: `c07-verifier`

1. `src/Parchwell.Verifier/Common/Consumer/ConsumerVerificationPlan.cs`, `ScenarioConsumerVerificationPlanSource.cs`, `ConsumerArtifactCodec.cs` and `ConsumerArtifactReader.cs` (admission lists and doc comments; 3D.1).
2. `src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/ConsumerJudgement.cs` (3D.2, 3D.3, 3D.4). `src/Parchwell.Verifier/VerifyRun/Consumer/ConsumerRepeatExtension.cs` does not change: it is the mutation target `consumer-repeat-extension` (`tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py` line 61), and the overlap evidence reaches the judgement through the plan it already passes (3D.1).
3. `src/Parchwell.Verifier/Judge/ConsumerPhaseEvidence.cs` (predicate, key array and validator, placed after `RebalanceNames` and the C02 array, as C02 plan 3D.3 places its own); `src/Parchwell.Verifier/Common/Phase/PhaseWireCodec.cs` (admission); `src/Parchwell.Verifier/VerifierHostOptions.cs` and `VerifierHostOptionsValidator.cs` (the two overlap options and messages).
4. `src/Parchwell.Verifier/Parchwell.Verifier.csproj`: `Content` lines for the two C07 scenario files.
5. Tests under `tests/Parchwell.Verifier.Tests/`: new files `Consumer/ConsumerCooperativeJudgementTests.cs` and `Consumer/ConsumerOverlapJudgementTests.cs`; C07 cases in `Consumer/PhaseWireConsumerTests.cs`, `Consumer/HostOptionsTests.cs`, `Consumer/ScenarioRebalanceVerificationPlanSourceTests.cs`, `Judge/ConsumerPhaseJudgeTests.cs`, `Host/ConsumerJudgeOptionsTests.cs`; `Consumer/ConsumerHeldSetBoundaryTests.cs` only for the `Held` signature (fixture rule).
6. `docs/operations/verifier-contract.md` (3D.5).
7. Mutation files, only as 3D.6 sets: `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py`, `test_c5_runtime.py`, `c5-runtime-qualification.json`; `tests/Parchwell.Verifier.Tests/Mutation/test_c5_workflow.py` only in the expected `TARGETS` and `PRIMARY_CUTS` values of the two consumer targets, their shard names (cohort names included), the cohort hash values, the `-p1` and `-p2` cohort bounds, suffixes and bootstrap spans in `ProductionLayoutTests.test_consumer_phase_cohorts_cover_their_logical_isolation_plans` and the physical cohorts its helper `consumer_phase_aggregate` builds, and the matrix and job-name counts that follow from them; `scripts/run-mutation-tests.py` (`SLOW_FIRST`, ordering only); `tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py` only in the `TARGETS` and `PRIMARY_CUTS` entries of the two consumer targets, the six cohort hash values of the three typed cohorts of `ConsumerPhaseEvidence.cs`, and the cohort loops and `bootstrap` maps of the `consumer-phase-evidence-p1` and `-p2` groups, the one expression in `aggregate` that 3D.7 K3.2 masks, as 3D.7 K3 admits; `.github/workflows/verifier-c5-mutation-companion.yml` only by the matrix rows 3D.7 K4 admits ([decision 7507421331](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/810#issuecomment-7507421331) point 3, adopting [#806 decision 7483277256](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/806#issuecomment-7483277256) point 4); `tests/Parchwell.Verifier.Tests/Mutation/c5-sizing-rows.json` only in the source commit of each sizing dispatch and removed in the commit after it; `docs/operations/verifier-mutation.md` (one section, "C07 measurement of two consumer targets"), and the companion limit and its history in the "The current limit is" paragraph of "Runtime qualification diagnostics" and `docs/operations/verifier-c5-sizing.md` (the "Current campaign" paragraph names the C07 campaign; the C02 paragraph moves under "Earlier consumer-verifier sizing runs").

### 2.5 Pull request 5: `c07-rehearsal`

1. `infra/scripts/phase/rehearsal.py` (3E.2).
2. `.github/workflows/scenario-rehearsal.yml` (protected): the option `- C07` in the `scenario` input, and nothing else. Decided by [#794 decision 7461393530](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/794#issuecomment-7461393530) point 6.
3. `infra/scripts/phase/tests/test_rehearsal.py` and `test_workflow.py` (the rehearsal options).
4. `docs/operations/rehearsal.md` (3E.3).

Paths that must not change in any of the five: `infra/persistent/`, `infra/ephemeral/`, `infra/cluster/`, `results/`, every `expected.yaml` other than `scenarios/C07/expected.yaml`, every `scenario.yaml` other than `scenarios/C07/scenario.yaml`, every existing file under `scenarios/profiles/`, `src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs` (it already pins `partition.assignment.strategy` `range,roundrobin` tagged C07, line 147), `FrozenInventory.cs`, `KafkaSettingKeys.cs` (the key is at line 228), `src/Parchwell.Enrichment/ConsumerProcessing/ConsumerRecordCodec.cs` (the `partition_event` row already writes exactly the callback's partitions, lines 90 to 95), `docs/blueprint.md`, `docs/adr/`, `src/Parchwell.Verifier/VerifyRun/Consumer/ConsumerRepeatExtension.cs`, every workflow under `.github/workflows/` other than `scenario.yml` (in `c07-workflow`), `scenario-rehearsal.yml` (in `c07-rehearsal`) and `verifier-c5-mutation-companion.yml` (in `c07-verifier`, 2.4 item 7), the mutation coordinator workflow, the mutation companion workflow except in `c07-verifier` as 2.4 item 7 states, `AGENTS.md` and `CLAUDE.md`. `src/Parchwell.Enrichment/`, `src/Parchwell.Scenarios/`, `src/Parchwell.Kafka/` and `charts/` change only in `c07-member`; `src/Parchwell.LoadGen/` only in `c07-scenario`; `src/Parchwell.Verifier*/` only in `c07-verifier`; `infra/scripts/phase/rehearsal.py` only in `c07-rehearsal`.

## 3. External contracts

### 3A. `c07-member`

#### 3A.1 Exact content of `scenarios/C07/scenario.yaml` and `scenarios/profiles/c07-consumer.yaml`

The window, stop and overlap times and the profile are Hari's decision 7466001297 point 4; the implementer commits both files byte for byte.

```yaml
schema_version: 1
id: C07
baseline: Parchwell.Kafka
roles:
  - LoadGenProducer
  - EnrichmentConsumer
  - VerifierConsumer
profile: profiles/c07-consumer.yaml

configurations:
  C0: {}
  C1:
    EnrichmentConsumer:
      partition.assignment.strategy: cooperative-sticky

fault:
  live: {kind: none}
  component: {kind: none}

repeats: 5

gate: {kind: none}

measures:
  - {id: ledger.delivery_error_code, role: LoadGenProducer}
  - {id: client.fatal_error, role: LoadGenProducer}
  - {id: verifier.ok, role: VerifierConsumer}
  - {id: verifier.loss, role: VerifierConsumer}
  - {id: verifier.phantom, role: VerifierConsumer}
  - {id: verifier.reported_failure, role: VerifierConsumer}
  - {id: verifier.duplicate, role: VerifierConsumer}
  - {id: verifier.reorder, role: VerifierConsumer}

consumer_processing:
  window_ms: 900000
  completion_deadline_ms: 30000
  configurations:
    C0:
      stop: {after_start_line_ms: 180000, shutdown_mode: close}
      overlap: {after_start_line_ms: 60000}
      subject_instances: 2
    C1:
      stop: {after_start_line_ms: 180000, shutdown_mode: close}
      overlap: {after_start_line_ms: 60000}
      subject_instances: 2
```

```yaml
schema_version: 1
id: c07-consumer
seed: 1407
tenants:
  - {id: tenant01, weight: 1}
documents_per_burst: 2000
payloads:
  uploaded:
    - {size_bytes: 1024, weight: 1}
  ocr-started:
    - {size_bytes: 1024, weight: 1}
  ocr-finished:
    - {size_bytes: 1024, weight: 1}
  classified:
    - {size_bytes: 1024, weight: 1}
  indexed:
    - {size_bytes: 1024, weight: 1}
stages:
  - {id: burst30, offered_attempts_per_second: 30, duration_seconds: 240}
consumer:
  processing_delay_ms: 100
```

Why these values:
- C0 names nothing: the baseline is `range,roundrobin` (`BaselineSettingsCatalog.cs` line 147), and the resolver rejects `range,roundrobin` as `setting_out_of_range`, because it is not an allowed value (`ScenarioResolver.cs` lines 76 to 78 and 114 to 115). C1 names only the assignor. librdkafka says cooperative and eager strategies "must not be mixed" (S6 line 130), and every C07 member runs the configuration's settings (ADR-022 Amendment 2 "Group settings"), so no group mixes them.
- The multi-stage question of the issue body: the consumer path accepts any nonempty stage list (`ProfileReader.cs` lines 148 to 176; `WorkloadGenerator.ValidateShape` lines 176 to 212; no consumer-path reader inspects the stages), and the verifier result codec rejects a `stages` array longer than 4 (`VerifierResultCodec.cs` line 533). One stage is enough here: the burst is the whole load, so both rebalances fall inside it. A second, quieter stage would add no evidence the decision rules read.
- 1024-byte payloads keep the burst's ingress at about 30 KB/s (arithmetic), so the burst loads the members' processing, not Event Hubs' throughput, which this item does not test.
- 100 ms processing, as C04's profile (`scenarios/profiles/c04-consumer.yaml`): 10 messages per second per member at most (arithmetic), so 30 per second keeps a backlog with two or three members.
- 30 per second for 240 s gives 7200 messages; each member appends at most about 7200 processed rows, below 50,000 appends per blob (ADR-022 "Durability").
- J = 60000 ms and T = 180000 ms: the 120 s between them is more than the 33.336 to 47.791 s from registration to assignment that C04 observed for a dynamic joiner on Event Hubs (`results/C04/2026-12-06.md` line 11), plus the unmeasured time from apply to registration (D2).
- No `debug` contexts, for the reason in C02 plan 3A.1 (the C04 witness log was truncated at 1048576 bytes in 9 of 10 repeats).

#### 3A.2 Override policy

A new constructor of `KafkaScenarioOverrideSetting`: a string entry with allowed values and omission inventory IDs, in the form of the string constructor (lines 41 to 55) plus `omissionInventoryIds`, setting `ValueKind = String` and `OmissionInventoryIds`. Line 145 becomes:
`new(KafkaSettingKeys.PartitionAssignmentStrategy, ["cooperative-sticky"], [KafkaClientRole.EnrichmentConsumer], ["C07", "C08"], ["C08"], [NativeConfiguration, NativeSource]),`
The only allowed value is `cooperative-sticky`; S6 line 130 lists `range`, `roundrobin` and `cooperative-sticky`. C08 keeps its omission. The entry count is unchanged. The doc comment of `OmissionInventoryIds` (line 84) becomes `/// <summary>Gets the inventory IDs whose scenarios may also remove this key with the plain scalar <c>omit</c>; empty for every other entry.</summary>` (revision 2 check P2; decision 7466001297 point 9). The resolver omits a key when `value == "omit" && setting.OmissionInventoryIds.Contains(definition.Id)` whatever its kind (`ScenarioResolver.cs` lines 64 to 65); if a test of 6.1 T1-1 shows the string check (lines 77 to 78) runs first for an omitted string key, the implementer orders the checks so `omit` resolves for C08 and changes nothing else in the resolver.

#### 3A.3 Loader

`ConsumerProcessingDefinitionReader.cs`:
- C07 is its own item kind, read by a new `ReadOverlapEntry`. Each configuration entry has exactly the keys `stop`, `overlap` and `subject_instances`. `stop` is read as for C18 and C02, with the literal `after_start_line_ms` 180000 for C07 and `shutdown_mode` `close` for C0 and C1. `overlap` has exactly the key `after_start_line_ms`, the plain scalar 60000. `subject_instances` is the plain scalar 2. A missing or extra key gives `consumer_processing_shape`; another literal gives `consumer_processing_literal`, at the path of the key, as for the other entries.
- The window literal for C07 is 900000; the deadline 30000.
- `ExpectedOverrides` gains `("C07", "C1") => ["EnrichmentConsumer:partition.assignment.strategy=cooperative-sticky"]`; C07 C0 falls to `_ => []`.
- `EveryMemberSettings` (PR 809) is true for C02 and C07 and false for every other item. Its doc comment names both.
- `ConsumerProcessingDefinition` gains `Overlaps`, an `init` dictionary of a new record `ConsumerOverlapDeclaration(int AfterStartLineMs)`, holding C07's two entries and empty for every other item; `Stops` and `SubjectInstances` hold C07's entries. Doc comments name C07 where they list the items that fill each dictionary.

#### 3A.4 Worker

- `ConsumerProcessingPlan.cs`: the accepted-key switch gains `"partition.assignment.strategy" => value is "cooperative-sticky"`. Any other value of that key throws `consumer_plan_invalid`, as an out-of-range integer does (line 51). Any other key stays `consumer_setting_not_supported`.
- `ConsumerProcessingOptions.cs` line 27 and `ScenarioConsumerProcessingPlanSource.cs` admit C07. `RecordsConsumerErrors` is true for C07. With `EveryMemberSettings` true, the witness and both subject instances carry `{"partition.assignment.strategy": "cooperative-sticky"}` in C1 and an empty map in C0 (PR 809's rule, unchanged).
- The overlap instance is a subject (3A.5: its `Role` is `subject`). `ConsumerProcessingOptions.Validate` (lines 26 to 35) requires `JobName` to equal `{RunId}-{phase}-r{n}-consumer-{Role}`. For C07 with `Role` `subject` it accepts that name or `{RunId}-{phase}-r{n}-consumer-overlap`, and for every other scenario or role it accepts only the existing name; every other identity check is unchanged, including that `PodName` starts with `JobName` and `-`. The worker needs no other knowledge of the overlap. The stop applies to whichever subject instance's pod the workflow deletes; the worker's stop path is unchanged.
- `ConsumerProcessingWorker.PartitionEvent` (lines 217 to 230): WHEN the consumer's effective `partition.assignment.strategy` is `cooperative-sticky`, THEN an `assigned` callback adds its partitions to `held` (`UnionWith`) without clearing it; otherwise it clears and adds, as today. The row written is unchanged. This keeps the in-memory set right for the pause path (lines 266 to 277, 290 to 294), which C07 does not use; it changes no row.
- The worker sets only the `Action` handler variants (`ConsumerProcessingHandlers.cs` lines 22 to 27). Confluent.Kafka throws when a `Func` revoked or lost handler is set under `COOPERATIVE` (S12 lines 196 to 200) and calls `IncrementalAssign` and `IncrementalUnassign` itself after an `Action` handler (S12 lines 229 to 249 and 300 to 306), so no other worker change is needed (K-27 stays not tested, blueprint line 751).

#### 3A.5 Chart

- One new consumer mode, `consumer-overlap`, for the second subject instance. Its Job name is `parchwell.jobName` of that mode (`<run>-<phase>-r<n>-consumer-overlap`, `_helpers.tpl` line 25). It renders as the `consumer-subject` member of the same values in every respect except its name and its `Role` env value, which is `subject`, not the trimmed mode (`_consumer.tpl` line 10).
- `consumer-overlap` is admitted only for scenario C07: `jobs.yaml` line 7's mode list, the schema's mode enums (`values.schema.json` lines 119 to 121, 838, 1240 and 1251) and a schema `if` that rejects the mode for any other scenario.
- `consumerScenarios` (`_consumer.tpl` line 2) lists C07 in sorted position; the fail messages at lines 13 and 138 name it. `jobs.yaml` line 193's stop list and the schema's stop-verify `if` (line 1229) gain C07. The verify Job of C07 also takes `consumer_overlap_confirmed` and `consumer_overlap_started_utc` as `Verifier__ConsumerOverlapConfirmed` and `Verifier__ConsumerOverlapStartedUtc`; the schema requires both for C07 verify and forbids them otherwise.
- The chart passes no Kafka setting to a member (`docs/operations/chart-contract.md` line 159), so no settings plumbing changes.

#### 3A.6 Documentation

`docs/operations/scenario-contract.md`: C07 joins each consumer list; the stop table gains `| stop.after_start_line_ms, C07, both configurations | 180000 |` and `| stop.shutdown_mode, C07 | close for C0 and C1 |`; a row `| overlap.after_start_line_ms, C07, both configurations | 60000 |` and `| subject_instances, C07 | 2 |`; the window row gives 900000 for C07; the override row states that `partition.assignment.strategy` accepts `cooperative-sticky` for C07 and an omission for C08; the every-member sentence that C02 plan 3A.6 adds names C07 too; the overrides table gains `| C07 | none | EnrichmentConsumer partition.assignment.strategy: cooperative-sticky |`. `docs/operations/chart-contract.md`: C07 where it names C02, and the `consumer-overlap` mode with its `Role` `subject` and its scenario restriction.

#### 3A.7 Mutation runtime qualification

As C02 plan 3A.7, with the basis text "C07 admission (issue 810, items/810/plan-c07-run.md): shared inputs only; no consumer target changes." WHEN A3 reports a target re-measurement for `c07-member` or `c07-scenario`, THEN the implementer stops (section 13).

### 3B. `c07-scenario`

#### 3B.1 Exact content of `scenarios/C07/expected.yaml`

This is the content Hari decided in decision 7466001297 point 1, with the join window's start following point 2. It reads only the existing `counts`, `reassignment` and the keys of 3D.3.

```yaml
schema_version: 1
id: C07
subject: >-
  librdkafka v2.16.0 names range, roundrobin and cooperative-sticky as its
  assignment strategies, with range,roundrobin the default, and says
  cooperative and eager strategies must not be mixed. Confluent.Kafka
  v2.16.0 documents that under eager rebalancing the partitions passed to
  the assigned handler are the entire set to consume from, with one revoked
  or lost call for each assigned call, and that under cooperative
  rebalancing they are an incremental assignment, in addition to those
  already being consumed from. No Microsoft source read states which
  strategies Event Hubs supports. This item asks how many partitions the
  member that stays gives up, and how long it stops processing, when a new
  member joins before an old one leaves during a load burst.

assessment_rules:
  counted_repeats: >-
    complete_valid, with overlap_assigned_before_stop true and
    reassignment.microseconds not null
  repeats_per_configuration: 5
  replacements: 0
  evidence: >-
    The verifier consumer block of each repeat: status, counts,
    reassignment, overlap_assigned_before_stop, witness_held_at_start,
    witness_revoked and witness_gap (docs/operations/verifier-contract.md).
    The join window runs from the second subject instance's registration
    to the first instance's stop_observed row; the leave window
    runs from that row to the takeover, the earliest time at which the
    witness and the second instance together hold every partition the first
    instance held at that row. witness_revoked counts the partitions in the
    witness's revoked and lost rows in each window. witness_gap is the
    longest time in each window in which the witness had no message in
    processing; the leave window for witness_gap ends at the start of the
    witness's first message after the takeover.
  stop_point: >-
    Sixty seconds after the start line the workflow confirms that the first
    subject instance still runs and starts the second as a new Job; 180
    seconds after the start line it deletes the first instance's pod, with
    the chart's 30 s termination grace, and that instance leaves with Close
    (ADR-022 Amendments 1 and 2). Every member runs range,roundrobin in C0
    and cooperative-sticky in C1; every other setting is the baseline.
  window_policy: >-
    The 120 s between the join and the leave, the 30 messages per second for
    240 s and the 100 ms processing time are policy values, not
    measurements. A repeat in which the second instance held no partition
    before the stop is not counted, because its join and leave were not
    separate.

configurations:
  C0:
    H3_eager_gives_up_all:
      question: >-
        With range,roundrobin, does the witness give up every partition it
        holds when the second instance joins, and give up partitions again
        when the first leaves?
      holds_when: >-
        All 5 repeats counted, and in each
        witness_revoked.join.revoked_partitions + lost_partitions equals
        witness_held_at_start, and witness_revoked.leave.revoked_partitions
        + lost_partitions is >= 1.
      contradicted_when: >-
        All 5 repeats counted, and in at least one either value is below
        those bounds.
      otherwise: inconclusive
  C1:
    H1_cooperative_leave_keeps_partitions:
      question: >-
        With cooperative-sticky, does the witness keep every partition it
        holds when the first instance leaves?
      holds_when: >-
        All 5 repeats counted, and in each
        witness_revoked.leave.revoked_partitions + lost_partitions is 0.
      contradicted_when: >-
        All 5 repeats counted, and in at least one it is >= 1.
      otherwise: inconclusive
    H2_cooperative_join_gives_up_some:
      question: >-
        With cooperative-sticky, does the witness give up some, but not all,
        of its partitions when the second instance joins?
      holds_when: >-
        All 5 repeats counted, and in each
        witness_revoked.join.revoked_partitions + lost_partitions is >= 1
        and below witness_held_at_start.
      contradicted_when: >-
        All 5 repeats counted, and in at least one it equals
        witness_held_at_start.
      otherwise: inconclusive
  both:
    H4_leave_pause_shorter:
      question: >-
        Is the witness's longest pause in processing around the leave shorter
        with cooperative-sticky than with range,roundrobin?
      holds_when: >-
        All 5 repeats of C0 and of C1 counted, and the largest
        witness_gap.leave_microseconds of C1 is below the smallest of C0.
      contradicted_when: >-
        All 5 repeats of C0 and of C1 counted, and the median
        witness_gap.leave_microseconds of C1 is >= the median of C0.
      otherwise: inconclusive
    H5_join_pause_shorter:
      question: >-
        Is the witness's longest pause in processing around the join shorter
        with cooperative-sticky than with range,roundrobin?
      holds_when: >-
        All 5 repeats of C0 and of C1 counted, and the largest
        witness_gap.join_microseconds of C1 is below the smallest of C0.
      contradicted_when: >-
        All 5 repeats of C0 and of C1 counted, and the median
        witness_gap.join_microseconds of C1 is >= the median of C0.
      otherwise: inconclusive
    not_counted:
      mode: finding
      when: >-
        At least one complete_valid repeat has overlap_assigned_before_stop
        false or reassignment.microseconds null.
      text: >-
        In that repeat the second instance held no partition before the
        first left, or the takeover was not seen, so the join and the leave
        could not be judged apart. It is reported on its own line with the
        repeats concerned.
    reassignment:
      mode: recorded_only
      value: reassignment.microseconds per repeat
    revoked:
      mode: recorded_only
      value: witness_held_at_start and witness_revoked per repeat
    gaps:
      mode: recorded_only
      value: witness_gap per repeat
    consumer_errors:
      mode: finding
      when: In at least one counted repeat, consumer_errors of any member is >= 1.
      text: >-
        A member recorded a consumer error. It is reported on its own line
        with the codes and repeats concerned, and does not change the
        verdict.
    committed_never_processed:
      mode: finding
      when: >-
        In at least one counted repeat, counts.committed_never_processed >= 1.
      text: >-
        A message was marked done without being processed. It is reported on
        its own line, with the partitions concerned, and does not change the
        verdict.

verdict:
  confirmed_when: >-
    H1, H2 and H3 hold, and H4 holds: with cooperative-sticky the witness
    gave up only partitions that moved, and paused for less time around the
    leave, than with range,roundrobin.
  contradicted_when: >-
    H1 or H2 is contradicted, or H4 is contradicted: with cooperative-sticky
    the witness gave up partitions it kept, or did not pause for less time.
  no_verdict_when: neither of the above; the run is investigated, not published.
  smoke_run: never published as a result; it gives no verdict.
  separate_lines: >-
    H5, the reassignment, revoked and gap values, and the not_counted,
    consumer_errors and committed_never_processed findings are published on
    their own lines and do not change the verdict.
  text_must_state:
    - The stop point and window policy in assessment_rules.
    - The workload is synthetic; its burst lasts 240 s at 30 messages per second.
    - The overlap of two subject Jobs stands in for the broker-side half of a
      rolling update surge (K-22); that Jobs look to the broker like a
      Deployment's surge is inference, and the Deployment controller's
      behaviour is not tested (ADR-022 Amendment 2).
    - Eager to cooperative migration (K-26) and Confluent.Kafka handler
      limits under cooperative rebalancing (K-27) are not tested
      (docs/blueprint.md section 12, C07 note).
    - No Microsoft source read states which assignment strategies Event Hubs
      supports.

sources:
  - https://github.com/confluentinc/librdkafka/blob/v2.16.0/CONFIGURATION.md
  - https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_cgrp.c
  - https://github.com/confluentinc/confluent-kafka-dotnet/blob/v2.16.0/src/Confluent.Kafka/ConsumerBuilder.cs
  - https://github.com/confluentinc/confluent-kafka-dotnet/blob/v2.16.0/src/Confluent.Kafka/Consumer.cs
```

Why these hypotheses (sources and inference, as given to Hari before his decision):
- Eager (H3). Confluent.Kafka: "There will be exactly one call to the partitions revoked or partitions lost handler ... corresponding to every call to this handler" and the assigned partitions "represent the entire set of partitions to consume from" (S56). librdkafka's eager rejoin revokes the whole assignment before rejoining (S9 lines 5527 to 5535, 5572 to 5655). So at the join the witness gives up everything it holds. At the leave it gives up everything it holds then, which is at least one partition when the join gave it any (inference).
- Cooperative (H1, H2). librdkafka computes the revoked set as the old assignment minus the new and issues a revoke only when that set is not empty; otherwise it issues an assign of the newly added partitions, which may be empty (S9 lines 5239 to 5310, `rd_kafka_cgrp_handle_assignment_cooperative`). At the leave nothing of the witness's moves (the leaver's partitions are added), so H1 expects 0. At the join the witness holds about half of 32 and a balanced three-member group holds about a third each (inference about the cooperative-sticky assignor's balance, which no source read states), so H2 expects some but not all.
- Pauses (H4, H5). Under eager the witness holds nothing between its revoke and its next assign; under cooperative it keeps processing what it keeps (inference from the two paths above). The strict "largest below smallest" holds rule and the median contradiction rule are policy choices Hari adopted; the gap between them is inconclusive.
- Model, inference not measurement: if the witness has a backlog on every partition it holds, its pause outside a rebalance is one poll and one record append; the burst is sized so that it has one (S5 above), but no measurement says how long an append takes.

#### 3B.2 Load generator admission

`LoadGenHostOptions.cs` admits `"C07"` for phases C0 and C1 with configuration equal to phase, as it does C02 after `c02-scenario`. The load is `profiles/c07-consumer.yaml`.

### 3C. `c07-workflow`

#### 3C.1 Workflow (decision 7466001297 point 5)

At each place `.github/workflows/scenario.yml` names C02 for the consumer route after `c02-workflow` (C02 plan 3C.1: the scenario option, the probe `PARCHWELL_PHASE` condition, the probe upload names, the `full-C0` skip, the `full-C3` phase condition, the case list and the `full-C3` upload names), C07 is added with the same value, and the artifact names use `c07` (`c07-C0`, `c07-C1`). The option `- C07` goes after `- C02`. No trigger, permission, environment, `timeout-minutes` or other job change; the `require-rehearsal` step is unchanged. `check-offline.sh` lists `'C07'` at the same place. The scientific run ID is `c07-<run_id>-<run_attempt>`. Hari approved these changes in decision 7466001297 point 5.

#### 3C.2 Phase and repeat

`phase.py`: `SCENARIOS` gains `"C07": {"C0": "C0", "C1": "C1"}`; `CONSUMER_SCENARIOS` gains `"C07"` in sorted position; the stop-verify pair (lines 713 and 726) admits C07; `REHEARSAL_GATED` gains `"C07"` and its comment cites this plan.

`consumer_repeat.py`. C07 is in `STOP_SCENARIOS` and in a new `OVERLAP_SCENARIOS = ("C07",)`; it is not in `SUCCESSOR_SCENARIOS`, `INSTANCE_SCENARIOS` or `PAUSE_SCENARIOS`.
- O0. Stop time. The stop delay becomes per scenario: 60 s for C18, C06 and C02, as `STOP_AFTER_START_LINE_SECONDS` is today (line 81), and 180 s for C07. `OVERLAP_AFTER_START_LINE_SECONDS = 60`. Both constants are compared with `scenarios/C07/scenario.yaml` by a test, as C04's are (lines 68 and 102 to 103).
- O1. Render early. In S3a, after the first instance's pod read, the overlap Job (mode `consumer-overlap`) is rendered to `rendered-<overlap job>.yaml`, so no render runs on the overlap thread while S5 renders the load generator (the shared `Phase.render_code`, lines 857 to 858 and 998 to 1000). A failed render skips the repeat with reason `consumer_overlap_render_failed`, before the start line.
- O2. One anchor. `stop_schedule` sets `start_line_returned_at` once; the overlap thread and the stop thread both schedule from that value.
- O3. Overlap thread. At `start_line_returned_at` + 60 s it runs `kubectl get pods -n parchwell -l job-name=<first subject job> -o json --request-timeout=30s` (the form `running_pod` uses, lines 522 to 538; bound 30 s). `first_running` is true only when the result holds exactly one pod, its `metadata.uid` equals the pod uid read in S3a, its `status.phase` is `Running`, it has no `metadata.deletionTimestamp`, and its `enrichment-consumer` container status has `state.running` and no `state.terminated`. WHEN `first_running` is true, THEN it applies `rendered-<overlap job>.yaml` with `kubectl apply -f <file> --request-timeout=30s` (bound 60 s) and records `apply_started_at` immediately before the call. WHEN it is false or the read fails, THEN it applies nothing.
- O4. Evidence. The thread writes `<first subject job>/overlap-start.json` with exactly these keys: `schema_version` 1, `dialect` `"c07_overlap_start"`, `first_pod`, `first_pod_uid`, `overlap_job`, `start_line_returned_at`, `scheduled_at`, `read_started_at`, `read_exit_code`, `first_running` (boolean), `apply_started_at` (null when not applied), `apply_exit_code` (null when not applied), `confirmed` (true exactly when `first_running` is true and `apply_exit_code` is 0). Times are UTC with seven fractional digits and `Z`, as `pod-stop.json`'s are. The state record `consumer-overlap` records the overlap Job's apply, wait and collection, as `consumer-successor` does for C06 (lines 268 to 278).
- O5. Verify options. `phase.py` reads `overlap-start.json` and passes `consumer_overlap_confirmed` (`"true"` or `"false"`, from `confirmed`) and `consumer_overlap_started_utc` (`apply_started_at`, or `scheduled_at` when `apply_started_at` is null) to the C07 verify render. When the file cannot be read, the verify render fails, as it does for the stop pair (lines 724 to 729).
- O6. Joins and ends. After S5, the main thread joins the overlap thread and the stop thread. S6 waits for the first instance as C18 does, with `stop_s6_ended`. S6o waits for the overlap Job when it was applied, anchored to its own apply, collects it under its own Job name, and deletes and confirms it as `delete_confirm(persist=False)` does. `skip_modes`, `not_started`, `stop_members` and the safety stop cover the overlap Job. `budget()` gives C07 its own pair, `(11800, 6600)` (decision 7466001297 point 4 as changed by decision 7466468646), and `worst_case_seconds('C07')` adds the overlap steps (pod read 30 s, apply 60 s, its wait, margin, collection and delete-confirm) to C18's sum; WHEN the computed value exceeds the reserve, THEN the implementer stops (section 13).
- O7. Readiness (lines 1237 to 1296). For C07 C1 only, a member's holding is the replay of all its `partition_event` rows in row-sequence order, where `assigned` adds and `revoked` and `lost` remove (ADR-022 Amendment 2 "Holdings"). The member is ready when its last `partition_event` row is `assigned` and the two replayed holdings are disjoint and cover 0 to 31. For every other scenario and phase the rule is unchanged. The count of two members is unchanged; the overlap instance starts after readiness.

#### 3C.3 Records

A C07 repeat appends the records of a C18 repeat plus `consumer-overlap`.

#### 3C.4 Archive

`archive.py` admits C07 as it admits C02 (`CONSUMER_SCENARIOS`, `STOP_SCENARIOS`, `POD_STOP_DIALECTS['C07'] = 'c18_pod_stop'`, the phases map and the run prefix `c07`), archives `overlap-start.json` beside `pod-stop.json`, and archives the overlap Job's collected logs under its Job name. `archive_pack.py` the same list.

### 3D. `c07-verifier`

#### 3D.1 Admission

`IsConsumerScenario` and `IsStopScenario` admit C07; a new `IsOverlapScenario` is true for C07 only. `ScenarioConsumerVerificationPlanSource.cs`, `PhaseWireCodec.cs`, `ConsumerArtifactCodec.cs` and `ConsumerArtifactReader.cs` admit C07 where they admit the stop scenarios. The verification plan for C07 has two subject instances, the stop of 3A.1, and the overlap; its validation admits two instances with a stop and an overlap. The validator requires `consumer_overlap_confirmed` and `consumer_overlap_started_utc` for C07 consumer verify and rejects them otherwise; its messages name C07 where they name the stop scenarios. `ConsumerVerificationPlan` gains two fields, `OverlapConfirmed` (bool?) and `OverlapStartedUtc` (DateTimeOffset?), null for every other scenario. `ScenarioConsumerVerificationPlanSource`, which already receives the `VerifierHostOptions` (its constructor), fills them for C07 from the two options. The judgement reads `OverlapConfirmed` from `request.Plan`; `OverlapStartedUtc` is carried as recorded evidence only and enters no key (decision 7466001297 point 2). So `ConsumerRepeatExtension.cs` does not change.

#### 3D.2 Settings and holdings

- Settings fidelity: `EveryMemberSettings` is true for C07, so every member's expected settings are the configuration's (C02 plan 3D.2's rule, unchanged).
- Holdings. `Held(member, sequence)` takes whether the configuration's `partition.assignment.strategy` is `cooperative-sticky`, from the plan's resolved subject settings. WHEN it is, THEN an `assigned` row adds its partitions; otherwise it replaces them, as today. `revoked` and `lost` remove theirs. Every caller passes the flag; for every scenario other than C07 C1 it is false, so every existing result is unchanged.
- Members. The first instance is the subject the start snapshot names (`FirstInstance`, `ConsumerJudgement.cs` lines 236 to 241); the overlap instance is the other subject. Only the witness and the first instance take part in "Start order" (the `twoSubjects` path, line 82). The first instance's ending is the stop ending (`StopEndingValid`, lines 209 to 215); the overlap instance's is the completion receipt with no kill intent and no `stop_observed` row (`SuccessorEndingValid`, line 243).

#### 3D.3 Block keys

A complete C07 block carries the stop keys of C06 (`reassignment`, `shutdown_margin`, `consumer_errors`, `partition_events` with members `subject`, `successor`, `witness`, `subject_commit_entries_after_stop`), with `successor` naming the overlap instance and `reassignment` redefined below, and does not carry the C06 keys (`successor_same_partitions`, `witness_rebalance` and the others C06 projects) or the C02 keys. After them it carries four keys, in this order: `overlap_assigned_before_stop`, `witness_held_at_start`, `witness_revoked`, `witness_gap`. Let `F` be the first instance, `O` the overlap instance, `W` the witness, `stop` F's single `stop_observed` row, `Js` the overlap instance's registration `registered_utc` (decision 7466001297 point 2: a time written on the node, before O constructs its consumer, ADR-022 "Registration"; `consumer_overlap_started_utc` is recorded evidence only and enters no key), `snap[m]` the member's `FirstReadLastRowSequence` in the start snapshot, and `H(m, t)` the holding of member m replayed by 3D.2 over its `partition_event` rows with `event_utc` at or before t.
- `reassignment` is an object with exactly `microseconds` and `unavailable_reason`. WHEN F, O and W do not all have the same registration `node_name`, THEN `microseconds` is null and the reason `"different_nodes"`. Otherwise let `P` be F's holding replayed up to `stop`'s row sequence, and `A` the earliest `event_utc`, at or after `stop`'s, of an `assigned` row of W or O at which `P` is a subset of the union of `H(W, A)` and `H(O, A)`. `microseconds` is the floor in microseconds of `A` minus `stop`'s `event_utc`, and the reason null; when no such row exists, `microseconds` is null and the reason `"no_reassignment"`. Under eager this gives the same time as one row holding all of `P` when one member takes all of them.
- `overlap_assigned_before_stop`: true exactly when O has a `partition_event` row with `event_utc` earlier than `stop`'s after which O's replayed holding is not empty.
- `witness_held_at_start`: the size of W's holding replayed up to `snap[W]`.
- `witness_revoked` is an object with exactly `join` and `leave`. Each is an object with exactly `revoked_rows`, `revoked_partitions`, `lost_rows` and `lost_partitions`, nonnegative integers, or `leave` is null:
  - `join` counts W's `revoked` and `lost` rows with `event_utc` at or after `Js` and earlier than `stop`'s; `*_rows` is the number of rows of that kind and `*_partitions` the sum of their partition counts.
  - `leave` counts the same with `event_utc` at or after `stop`'s and at or before `A`; null when `reassignment.microseconds` is null.
- `witness_gap` is an object with exactly `join_microseconds` and `leave_microseconds`, each a nonnegative integer or null. For an interval [a, b], the longest idle time is the length, floored to microseconds, of the longest sub-interval of [a, b] that no interval [`processing_started_utc`, `processing_ended_utc`] of W's processed rows overlaps; [a, b] with no such row inside is idle throughout.
  - `join_microseconds` is the longest idle time of [`Js`, `stop`'s `event_utc`].
  - `leave_microseconds` is the longest idle time of [`stop`'s `event_utc`, `B`], where `B` is the `processing_started_utc` of W's first processed row that starts after `A`; null when `reassignment.microseconds` is null or no such row exists.

J3 validation (`ConsumerPhaseEvidence.cs`): a complete C07 block that lacks any of these keys, carries another key, or has a value outside these shapes fails J3, as a missing stop key does today. An incomplete or invalid C07 block carries none of the four new keys.

#### 3D.4 Validity

One new invalid-run reason, `consumer_overlap_unconfirmed`: WHEN the producer side is `complete_valid`, the records are available, and `OverlapConfirmed` is false, THEN the consumer block's `status` is `invalid` and its `reasons` is exactly `["consumer_overlap_unconfirmed"]`, and no later consumer check runs, as the producer-side check skips them today (`ConsumerJudgement.cs` lines 28 to 36). It is checked before the registration check, because a second instance that was never applied makes the member count wrong. WHEN the producer side is not `complete_valid`, THEN `reasons` stays exactly `["producer_side_not_complete_valid"]`, as today (ADR-022 Amendment 2 "Invalid run": "with an overlap configured, the workflow did not confirm that the first subject instance's process was still running when it started the second"). `ConsumerPhaseEvidence.cs` `ReasonNames` gains `consumer_overlap_unconfirmed`, and the closed `reasons` list of J3 in `docs/operations/verifier-contract.md` gains it too. Every other condition of Amendment 2 "Invalid run" applies through the existing checks: one witness and two subject instances; the first instance with a `stop_observed` row and no kill intent, completion or fenced receipt; the overlap instance and the witness with their completion receipts; shutdown mode `close`; settings fidelity.

#### 3D.5 Contract text

`docs/operations/verifier-contract.md`: C07 joins the consumer pairs and the stop keys; one sentence defines the C07 `reassignment` and the four keys as 3D.3 does, citing this plan; one sentence states the cooperative holdings rule (3D.2) and `consumer_overlap_unconfirmed`; the projection order adds the four keys after the C02 keys.

#### 3D.6 Mutation runtime qualification (decision 7466001297 point 6)

`ConsumerJudgement.cs` and `ConsumerPhaseEvidence.cs` are mutation targets and `c07-verifier` changes both, so it cannot qualify by `renew` (`c5_runtime.py` lines 3754 to 3755). The route is C02 plan 3D.6 M1 to M11, applied to `c07-verifier`, with these substitutions: the C02 rule's role is taken by the C07 rule of 3D.7; "`C04_S`" in M3, M4 and M6 reads "`C02_S`"; the shard names at S7 are checked by the name rule of 3D.7 K4, which replaces M4's comparison of N with the shard count at `C02_S` (decisions 7507421331, 7516040698 and 7520608192); the basis text of M9 reads "C07 verifier (issue 810, items/810/plan-c07-run.md): admits C07, adds cooperative holdings and its overlap keys. The two changed consumer targets are measured again at S7."; and S7 names the C07 source commit. Caps and exhaustion actions are as there, except that each sizing dispatch of `verifier-c5-sizing.yml` is the one a decision names (below; ceiling N times 50 job-minutes each): no re-cut without Hari's decision, `push -wip and hand off to the next session` at the first measurement, one dispatch each of `verifier-c5-mutation-companion.yml` and `verifier-c5-mutation.yml` after merge.

Sizing as Hari's decisions since revision 4 set it (each a decision on #810; the M4 comparison of N with the count at `C02_S` is replaced by the name rule of 3D.7 K4):
- Four sizing dispatches ran: run 47959645275, the one this plan names; then runs 48006714482, 48029419468 and 48070910848, each by its own decision ([7507421331](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/810#issuecomment-7507421331), [7510197145](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/810#issuecomment-7510197145), and [7516040698](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/810#issuecomment-7516040698) with [7518523704](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/810#issuecomment-7518523704)). Each shard's receipt is judged against 2150 s, and M6 applies to each as written (decision 7516040698 point 2).
- Live-fact read, 2026-12-08: REST `actions/runs/48070910848` (created 2026-12-08T13:30:36Z, conclusion `success`) and `actions/runs/48070910848/jobs` pages 1 and 2 (101 jobs). "Measure physical shard" step durations: `consumer-judgement-crossing` 2161 s; `consumer-phase-evidence-p1-a` 1402 s, `-p1-b` 1846 s, `-p2-a` 1896 s, `-p2-b` 1658 s, `-p3-a` 939 s, `-p3-b` 997 s; `consumer-phase-evidence-crossing` 1202 s. By script, the two cohorts of `-p1` sum to 3248 s and of `-p2` to 3554 s, each above two times 1400 s, so neither group fits in two cohorts of at most 1400 s; `-p3` sums to 1936 s and fits. Handoff 7519890430 gives receipt `elapsed_seconds` that agree with these durations within 1 s.
- S5 (decision 7520608192 point 2). After this revision is approved, the `c07-verifier` session re-cuts on `claude/810-c07-verifier` on top of S4 `a896884ac9c04042340be78406f40132214977a4`, using only what 3D.7 K3 admits, so that every shard's estimate is at most 1400 s. There is no exception: decision 7518523704's exception for the four uncut shards ends with this revision. The estimate is the method of decision 7516040698 point 1, applied to the receipts of run 48070910848: a shard's tested mutants times the measured seconds per tested mutant of the shard or shards at S4 that its span or cohort comes from; for a cohort shard, whose receipt has no Stryker report, the seconds per mutant are its receipt `elapsed_seconds` divided by its mutant count; where a receipt cannot be read, the "Measure physical shard" step duration stands in and the handoff says so. Neither target source changes. The `-p1` and `-p2` groups each get three cohorts (3D.7 K3); the `-p3` group keeps its two. The commit carries `c5-sizing-rows.json` for every physical shard of the two targets, as M4 sets. S5 is its full SHA. The handoff records S5, N, each shard's estimate with its basis, the cuts moved, removed and added, and each three-cohort split.
- Stop. WHEN a shard's estimate cannot be brought to at most 1400 s under 3D.7 K3, or the re-cut adds more than 50 names to those at `C02_S`, THEN the session pushes its re-cut to `claude/810-c07-verifier-wip`, dispatches nothing and hands off to Hari, naming the shard, its estimate and the K3 condition that blocks it. Exhaustion action: hand off to Hari under AGENTS.md GOVERNANCE "Handoffs".
- Dispatch (decision 7520608192 point 3). One dispatch of `verifier-c5-sizing.yml` on `main` by the control session, input `source_sha` S5, after Hari's thumbs-up on decision 7520608192. Cap: 1 run; ceiling N times 50 job-minutes. Each shard's receipt is judged against 2150 s. WHEN the run fails, or any shard is at or above 2150 s, THEN no further dispatch or re-cut without Hari (M6).
- When the run passes, S5 is the commit that M7 calls S7 and that the constants of 3D.7 K1 name as `C07_S`.

#### 3D.7 C07 receipt rule in `c5_runtime.py`

C02 plan 3D.7 K1, K2 and K5 to K8, with every `C02_` constant read as the matching `C07_` constant, `C02_S` as `C07_S`, and `C04_S` as `C02_S`. So: K1 adds `C07_S`, `C07_RECEIPTS`, `C07_PROVIDER_INVENTORY_SHA256`, `C07_RUNNER_EXECUTION_SHA256` and `C07_COHORT_INVENTORY_SHA256`, all `None` until M7; K2 selects the C07 rule when `C07_S` is set, descends from `C02_S`, and the head descends from `C07_S`; a head that descends from `C02_S` but not `C07_S` keeps the C02 rule; K5 to K7 as there; K8: with the C07 constants `None`, `check` and `renew` give the result they give at `main` `8484bab7ca86046e7dbb073cb1f4662f3709a420` for every head. K3 and K4 are below. They replace the C02 texts and the admissions written on the `c07-verifier` branch under decisions 7507421331, 7510197145 and 7516040698 (`c07_tables_admitted`, `C07_RECUT_SPANS` and `c07_companion_admitted` at S4). Code text, private names and constant names are the implementer's.

"The two targets" are `consumer-judgement` (`VerifyRun/Consumer/Judgement/ConsumerJudgement.cs`) and `consumer-phase-evidence` (`Judge/ConsumerPhaseEvidence.cs`). At `C02_S` `7f113235557cf1089e1d7d09bc7a2d3125e3ba57` their counts are 31 and 23, and the runner's cohort loops are (`c5_workflow.py` at `C02_S`): `consumer-phase-evidence-p1` `range(7991, 7999), range(7999, 8007)`; `-p2` `range(8007, 8015), range(8015, 8022)`; `-p3` `range(8022, 8027), range(8027, 8031)`.

- K3. Runner transition. The C07 rule admits exactly one runner transition, from the runner at `C02_S` to the runner at `C07_S`. It holds only when all of K3.1 to K3.6 hold; any other difference admits no transition.
  - K3.1. Execution. `execution_runner()` of the two runners hashes to `C02_RUNNER_EXECUTION_SHA256` and `C07_RUNNER_EXECUTION_SHA256`.
  - K3.2. Bytes. With `TARGETS` and `PRIMARY_CUTS` masked, the six cohort hash values masked (`c04_cohort_masked`), the `"bootstrap"` values of `CONSUMER_PHASE_EVIDENCE_P1_COHORT` and `CONSUMER_PHASE_EVIDENCE_P2_COHORT` masked, and the `-p1` and `-p2` cohort loops masked, and the expression `len(physical) == 2` in `aggregate` (`c5_workflow.py` line 1903 at `main` `8484bab7ca86046e7dbb073cb1f4662f3709a420`) masked, the two runners are byte-equal. The six values at `C02_S` are the SHA-256 of `ConsumerPhaseEvidence.cs` at `C02_S` and `C02_COHORT_INVENTORY_SHA256`; at `C07_S` each `source_sha256` is the SHA-256 of that file at `C07_S` and each `inventory_sha256` is `C07_COHORT_INVENTORY_SHA256`.
  - K3.3. Tables. The keys of `TARGETS` and `PRIMARY_CUTS` are unchanged, and every entry other than the two targets' is unchanged. For each of the two targets: the path is unchanged; the count is an `int` at least the count at `C02_S` (31 and 23); the cuts are a tuple of `int`s, strictly increasing, one fewer than the count. A cut at `C02_S` may be absent at `C07_S` (removed or moved). Every cut at `C07_S` that is not a cut at `C02_S` is a line start of the target at `C07_S` (`line_starts`), greater than 0 and below its UTF-16 length, and not strictly inside a static field region (`static_regions`). For `consumer-phase-evidence`, the first three cuts at `C07_S` equal the first three at `C02_S` (2081, 2413, 2740), because the first three spans are the spans the three typed cohorts own. No other bound applies to the cuts.
  - K3.4. Cohort loops. At `C07_S` the `-p1` and the `-p2` loop each have exactly the form `for suffix, identifiers in zip(("a", "b", "c"), (range(a, b), range(b, c), range(c, d)), strict=True):` with integers `a < b < c < d`, its body as at `C02_S`; `a` and `d` are 7991 and 8007 for `-p1`, 8007 and 8022 for `-p2`. The `-p3` loop and every other cohort loop are byte-equal to those at `C02_S`. The pair `(b, c)` of each group equals the value that the C07 rule pins for it in `c5_runtime.py`, set in the S5 commit; with that pin unset (`None`) no runner with a three-cohort loop is admitted. In `aggregate`, the masked expression of K3.2 reads `len(physical) in (2, 3)` at `C07_S`.
  - K3.5. Bootstrap. In `CONSUMER_PHASE_EVIDENCE_P1_COHORT` and `CONSUMER_PHASE_EVIDENCE_P2_COHORT` at `C07_S`, `"bootstrap"` has exactly the keys `str(a)`, `str(b)` and `str(c)` of K3.4, in that order. Each value is `((s, e), ())`, where `s` is the UTF-16 offset in `ConsumerPhaseEvidence.cs` at `C07_S` of the start of line `location.start.line` plus `location.start.column` minus 1, taken from that key's entry in the same literal's `"identities"`, and `e` the same for `location.end`; lines and columns count from 1. Every existing entry meets this rule: at S4, `7991` gives `(1511, 1542)` and `8015` gives `(2239, 2256)`, as the runner holds them (computed by script). `"identities"` is byte-equal to that at `C02_S`, inside K3.2.
  - K3.6. Typed-cohort ownership. `runner_literals` accepts the three-key `"bootstrap"` of the `-p1` and `-p2` literals only for the runner at `C07_S` and at a head under the C07 rule, with the reference sets `{str(a), str(b), str(c)}` of K3.4; every other runner keeps the ownership tables it has at `main` `8484bab7ca86046e7dbb073cb1f4662f3709a420`. `committed_physical_owners` (`c5_runtime.py` lines 1132 to 1143 at `main` `8484bab7ca86046e7dbb073cb1f4662f3709a420`), which `consumer_descriptors_at`, `consumer_sizing_descriptors`, `same_selection` and `selected_invocation` use, maps the owners `consumer-phase-evidence-p1` and `consumer-phase-evidence-p2` to the three physical names `-a`, `-b` and `-c` only for declarations whose `-p1` and `-p2` `"bootstrap"` has the three keys this item admits; every other declaration keeps `-a` and `-b`.
  - Why the span table goes. At S4 none of the 30 cuts of `consumer-judgement` at `C02_S` is a line start of `ConsumerJudgement.cs` at S4, and 19 of the 22 cuts of `consumer-phase-evidence` at `C02_S` are not line starts of `ConsumerPhaseEvidence.cs` at S4 (computed by script from the two files at S4 and `PRIMARY_CUTS` at `C02_S`). Inference: mutants that straddle these inherited mid-line cuts fill the crossing shards, which only moving or removing them can shrink (handoff 7516930695). A moved cut is a removal plus an addition anywhere in the target, so a table of spans for added cuts no longer bounds anything once moves are admitted. Decision 7516040698 point 1 already put every shard of both targets in scope. The bounds that stay are K3.3's and K3.4's.
- K4. C07 layout. The rule returns a layout only when all of these hold; otherwise `check` reports `missing_measurement`:
  - every non-renewable input other than the runner and the companion workflow is byte-equal at `C02_S`, at `C07_S` and at the head; the runner is byte-equal at `C07_S` and the head and K3 holds; the head's target sources and matrices equal those at `C07_S`; the coordinator workflow, the campaign validator and the runtime launcher are byte-equal at `C02_S`, `C07_S` and the head;
  - every physical shard outside the two targets has the same name and descriptor at `C02_S`, at `C07_S` and at the head;
  - the shard names of the two targets at `C07_S` are exactly those `SHARDS` of the runner at `C07_S` generates, and include every name at `C02_S`; the added names are those at `C07_S` and not at `C02_S`;
  - the companion workflow is byte-equal at `C07_S` and the head, and differs from that at `C02_S` only by one added matrix row per added name, each naming the target `SHARDS` gives it; the companion limit in `CAMPAIGN_LIMITS` at `C07_S` and the head is the limit at `C02_S` (206) plus the number of added names; the coordinator limit (178) is unchanged; the companion workflow at `C07_S` has at most 256 matrix rows (GitHub: "A matrix will generate a maximum of 256 jobs per workflow run"), so at most 50 names are added;
  - each descriptor of a shard of the two targets at `C07_S` equals its descriptor generated at the head.

Example of K4's arithmetic: with counts 57 and 44 at `C07_S` and three cohorts for `-p1` and `-p2`, the added names are `consumer-judgement-p32` to `-p57` (26), `consumer-phase-evidence-p24` to `-p44` (21), `consumer-phase-evidence-p1-c` and `-p2-c` (2): 49 names and a companion limit of 255.

### 3E. `c07-rehearsal`

#### 3E.1 What the rehearsal must drive

The rehearsal swaps `phase.run` for the emulator (`rehearsal.py` line 680). The overlap uses three command forms: the pod read of 3C.2 O3 (`kubectl get pods -n parchwell -l job-name=<job> -o json --request-timeout=30s`, already a form, lines 183 to 185, returning `Running` with `state.running` for a live host, lines 328 to 330); the apply of the overlap Job (already a form, lines 171 to 172; it starts a second host because the Job name differs, and the guard at lines 233 to 235 refuses only a second apply of the same name while it runs); and the pod delete that C02 plan 3E.2 adds. The emulated watch of C02 plan 3E.2 receives the terminated event from every host's `finish()`; with two subject hosts that is not enough.

#### 3E.2 Rehearsal runner

`rehearsal.py`:
- `SUPPORTED` gains `"C07"`; the docstring names it.
- `pods` reports, for a running host, `metadata.uid` (the host's pod uid), no `metadata.deletionTimestamp` before the delete form names its pod and that timestamp after, and an `enrichment-consumer` container status whose `state` is `running` while the process runs and `terminated` after, so 3C.2 O3's `first_running` reads true for a live first instance and false once its pod is deleted.
- The emulated watch records only events of the pod named in the watch command: the deletion event when the delete form names that pod, and the terminated event of that pod's host. Events of any other host are not recorded. The emulated log stream copies the output of the host whose pod the stream names.
- No other form changes.

#### 3E.3 Rehearsal documentation

`docs/operations/rehearsal.md`: C07 joins each list where C02 is; the table of emulated commands states that the pod read reports container state and deletion, that the watch and log stream follow only their named pod, and that the overlap Job is a second host; "Limits" gains: "A C07 rehearsal runs its members against Apache Kafka; its revoked counts and pauses are not evidence about Event Hubs."

## 4. Requirements

### 4A. `c07-member`

- R1-1. WHEN C07 C1 declares `EnrichmentConsumer: partition.assignment.strategy: cooperative-sticky`, THEN the resolver accepts it; `range` or `roundrobin` gives the resolver's disallowed-value error; `range,roundrobin` gives `setting_out_of_range`; `omit` for C07 is rejected; C08's `omit` still resolves.
- R1-2. WHEN `scenarios/C07/scenario.yaml` is loaded, THEN the definition has, for C0 and C1, stop `(180000, "close")`, overlap 60000, two subject instances, window 900000, deadline 30000, `EveryMemberSettings` true and the overrides of 3A.3. WHEN an entry lacks `overlap`, THEN `consumer_processing_shape`; WHEN `overlap.after_start_line_ms` is not 60000 or `subject_instances` is not 2, THEN `consumer_processing_literal`.
- R1-3. WHEN any other consumer item is loaded, THEN `Overlaps` is empty, and `EveryMemberSettings` is true only for C02.
- R1-4. WHEN the worker builds the plan for C07 C1, THEN subject and witness both carry `{"partition.assignment.strategy": "cooperative-sticky"}`; for C07 C0 both carry an empty map; only the subject carries the stop; both record consumer errors.
- R1-5. WHEN the plan applies `partition.assignment.strategy` with any value other than `cooperative-sticky`, THEN `consumer_plan_invalid`.
- R1-6. WHEN a cooperative worker receives `assigned [0,1]` then `assigned [2]` then `revoked [1]`, THEN its in-memory holding is {0, 2}; an eager worker after `assigned [0,1]` then `assigned [2]` holds {2}. The rows written are the callbacks' partitions in both.
- R1-7. WHEN the chart renders C07, THEN the `consumer-overlap` member equals the `consumer-subject` member except its name and that its `Role` is `subject`; the mode is rejected for every other scenario; the C07 verify Job requires the two stop values and the two overlap values.
- R1-8. WHEN the Enrichment image is built, THEN it contains both C07 files.
- R1-9. WHEN a C07 member starts with `Role` `subject` and `JobName` `<run>-<phase>-r<n>-consumer-overlap`, THEN its identity is valid; WHEN a C18 or C02 member, or a C07 member with `Role` `witness`, starts with that Job name, THEN `consumer_identity_invalid`.

### 4B. `c07-scenario`

- R2-1. `scenarios/C07/expected.yaml` equals 3B.1, byte for byte.
- R2-2. WHEN the load generator starts with scenario C07 and phase C0 or C1 equal to the configuration, THEN it admits it; any other C07 pair is rejected.

### 4C. `c07-workflow`

- R3-1. WHEN `scenario.yml` is dispatched with C07, THEN `probe` runs phase C0, `full-C0` is skipped and `full-C3` runs phase C1, with artifact names `c07-C0-*` and `c07-C1-*`.
- R3-2. WHEN a C07 repeat runs, THEN it takes C18's steps with the stop at 180 s, the overlap of 3C.2 O1 to O6 at 60 s from the same anchor, and the C07 budget.
- R3-3. WHEN the first instance is running at the overlap time, THEN the overlap Job is applied and `overlap-start.json` records `confirmed` true; WHEN its pod has a deletion timestamp, is not `Running`, has a terminated container, has another uid, or the read fails, THEN nothing is applied and `confirmed` is false.
- R3-4. WHEN readiness runs for C07 C1, THEN it replays every `partition_event` row additively; WHEN for any other scenario or phase, THEN its rule is unchanged.
- R3-5. WHEN `require-rehearsal` runs for C07 with no successful `Rehearsal C07` run for the dispatched commit on `main`, THEN the probe job fails at that step.
- R3-6. WHEN the archive builds a C07 run, THEN it reads `pod-stop.json` as `c18_pod_stop`, keeps `overlap-start.json`, and prefixes the run `c07`.

### 4D. `c07-verifier`

- R4-1. WHEN `consumer-verify` runs for C07, THEN it admits the pair and requires the two stop options and the two overlap options; WHEN they are given for another scenario, THEN it rejects them.
- R4-2. WHEN a C07 C1 member's `effective_settings` lack `partition.assignment.strategy` `cooperative-sticky`, THEN `consumer_configuration_mismatch`.
- R4-3. WHEN the configuration is C07 C1, THEN holdings add on `assigned`; WHEN any other, THEN every existing judgement is unchanged.
- R4-4. WHEN `consumer_overlap_confirmed` is false, the producer side is `complete_valid` and the records are available, THEN the consumer `status` is `invalid` and `reasons` is exactly `["consumer_overlap_unconfirmed"]`.
- R4-5. WHEN a C07 block is `complete_valid`, THEN it carries the keys of 3D.3 as defined there; J3 accepts it; WHEN any key is missing, extra or malformed, THEN J3 rejects it; WHEN another scenario's block carries any of the four new keys, THEN J3 rejects it. WHEN an `invalid` C07 block's `reasons` is exactly `["consumer_overlap_unconfirmed"]`, THEN J3 accepts it.
- R4-6. Mutation: 3D.6 and 3D.7.
- R4-7. WHEN the runner at `C07_S` differs from the runner at `C02_S` only as 3D.7 K3.1 to K3.6 admit (moved, removed or added cuts of the two targets; three cohorts for `-p1` and `-p2` with their pinned boundaries and derived bootstrap spans; the six cohort hash values), THEN the C07 runner transition is admitted; WHEN it differs in any other way, THEN it is not, and `check` reports `missing_measurement` for a head under the C07 rule.
- R4-8. WHEN the companion workflow and its limit at `C07_S` differ from those at `C02_S` by exactly the rows and the limit 3D.7 K4 derives from the added names, THEN the layout is returned; WHEN by anything else, THEN `missing_measurement`.
- R4-9. WHEN the S5 re-cut cannot give a shard an estimate of at most 1400 s under 3D.7 K3, or adds more than 50 names to those at `C02_S`, THEN no dispatch runs and the session hands off to Hari (3D.6).

### 4E. `c07-rehearsal`

- R5-1. WHEN the rehearsal runs C07, THEN each configuration's repeat starts the overlap host while the first runs, deletes the first by SIGTERM, confirms its end, and the verifier judges the repeat `complete_valid`.
- R5-2. WHEN two subject hosts run, THEN the watch of the first records no event of the second.
- R5-3. `scenario-rehearsal.yml` offers C07 and nothing else in it changes.

## 5. Invariants and safety rules

- Hard safety rules 1 to 3, 5 to 9 and 12: no pull request applies Terraform, holds Azure credentials or dispatches a workflow. Workflow changes are only those of 2.3 item 1 and 2.5 item 2; no trigger changes.
- Verdict integrity: no `results/` file and no other scenario's expected outcome changes. `scenarios/C07/expected.yaml` is added once, with the content Hari decides.
- Every scenario other than C07 keeps its holdings rule, readiness rule, takeover rule, budget and witness settings (R1-3, R3-4, R4-3).
- Reversed test results, authorized by [decision 7520608192](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/810#issuecomment-7520608192) point 1. On the `c07-verifier` branch at S4, `test_c5_runtime.py` tests the C07 rule of the S4 code: `C07_RECUT_SPANS` and "No cut is removed or moved" (for example the subtests "two cuts inside the span", "a cut below the span", "three cuts after the last cut, one more than the span allows", "a dropped cut" and "a moved existing cut" of `test_recut_runner_transition_admits_cuts_only_inside_the_named_spans` and `test_recut_runner_transition_rejects_other_table_changes`, and `test_the_committed_recut_pins_are_the_decided_ones`). Each case whose expected result rests only on that span table or that clause changes to the result 3D.7 K3.3 gives for its inputs; each case that K3.3 to K3.6 still reject keeps its expected rejection; the pin test pins the K3.4 boundaries and the K4 rows instead. These tests are not on `main`. The implementer lists each changed case with the K3 condition that now decides it, in the PR implementation notes, and the pull request description names this decision as the authority.
- At most two subject instances run at once (ADR-022 Amendment 2 "Overlap"): the overlap Job is applied once per repeat, only while the first runs.
- Standing fixture rule. When an existing test's fixture is rejected by a new check, or names C07 as a non-consumer item, the implementer does exactly one of: (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises, for example replacing C07 with another inventory ID that is in `FrozenInventory.cs` and admitted nowhere on the consumer path, recorded with the reason; (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce. The rule never permits removing a case, loosening an assertion or changing a check. The PR implementation notes list each change with the check that forces it. The cold review and Codex review check each listed change. Basis: [#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567) point 2.

## 6. Test map

### 6.1 `c07-member`

- T1-1 (R1-1), `ScenarioOverrideMetadataTests` and a resolver case: the entry is `String`, allowed `["cooperative-sticky"]`, inventory `["C07", "C08"]`, omission `["C08"]`; C07 C1 `cooperative-sticky` resolves; `range` and `roundrobin` are rejected at `configurations.C1.EnrichmentConsumer.partition.assignment.strategy`; `range,roundrobin` is rejected with `setting_out_of_range` at `configurations.C1.EnrichmentConsumer.partition.assignment.strategy`; C07 `omit` is rejected; C08 `omit` resolves to an omission.
- T1-2 (R1-2), `C07ConsumerProcessingDefinitionTests`: the committed file gives stops `(180000, "close")`, overlaps 60000, instances 2 for C0 and C1, window 900000, deadline 30000, overrides `[]` and `["EnrichmentConsumer:partition.assignment.strategy=cooperative-sticky"]`, flag true; `overlap.after_start_line_ms: 59999` and `60001` give `consumer_processing_literal`; `subject_instances: 1` gives `consumer_processing_literal`; an entry without `overlap` gives `consumer_processing_shape`; `stop.after_start_line_ms: 60000` gives `consumer_processing_literal`.
- T1-3 (R1-3): for C01, C02, C03, C04, C06, C10 and C18, `Overlaps` is empty; the flag is true for C02 only among them.
- T1-4 (R1-4, R1-5): C07 C1 subject and witness `ConsumerSettings` equal `{"partition.assignment.strategy": "cooperative-sticky"}`; C07 C0 both empty; a plan with `range` or `cooperative-sticky,range` throws `consumer_plan_invalid`.
- T1-5 (R1-6), `CooperativePartitionEventTests`: the sequences and expected sets of R1-6.
- T1-6 (R1-7), `test_consumer_chart.py`: `PAIRS` gains C07 C0 and C1; the `consumer-overlap` member equals the `consumer-subject` member with its name changed and `Role` `subject`; `consumer-overlap` for C18 fails to render; the C07 verify Job without either overlap value fails.
- T1-8 (R1-9), `ConsumerProcessingWorkerTests` identity cases, with `RunId` `c07-1-1`, phase `C1`, repeat 1: scenario `C07`, `Role` `subject`, `JobName` `c07-1-1-c1-r1-consumer-overlap`, `PodName` `c07-1-1-c1-r1-consumer-overlap-abcde`: valid; the same with `JobName` `c07-1-1-c1-r1-consumer-subject` and `PodName` `c07-1-1-c1-r1-consumer-subject-abcde`: valid; scenario `C02` with the overlap name: `consumer_identity_invalid`; scenario `C07`, `Role` `witness`, overlap name: `consumer_identity_invalid`; scenario `C07`, `Role` `subject`, `JobName` `c07-1-1-c1-r1-consumer-overlap`, `PodName` `c07-1-1-c1-r1-consumer-subject-abcde`: `consumer_identity_invalid`.
- T1-7 (R1-8), `EnrichmentScenarioPackagingTests` `[InlineData("C07")]`; `ChartContractTests` the new enum order.

### 6.2 `c07-scenario`

- T2-1 (R2-1): A2.
- T2-2 (R2-2), `C03AdmissionTests`: `("C07","C0","C0")` and `("C07","C1","C1")` admitted; `("C07","C0","C1")` and `("C07","C3","C3")` rejected.

### 6.3 `c07-workflow`

- T3-1 (R3-1), `test_workflow.py`: the options, phase expressions, skip, case list and artifact names with C07; `check-offline.sh` passes.
- T3-2 (R3-2), `test_consumer_repeat.py`, a C07 class with a fake `Phase`: the overlap apply is issued at the anchor + 60 s and the delete at the anchor + 180 s from one `start_line_returned_at`; the overlap render happens before S4; `worst_case_seconds('C07')` equals the value the implementer computes and records, which is at most 6600; `budget('C07') == (11800, 6600)`.
- T3-3 (R3-3): a pod list with one `Running` pod of the S3a uid, a `running` container state and no deletion timestamp gives `confirmed` true and one apply; each of: a deletion timestamp, phase `Pending`, a `terminated` container state, another uid, two pods, read exit 1, gives `confirmed` false and no apply; the file has exactly the keys of 3C.2 O4.
- T3-4 (R3-4): C07 C1 rows `assigned [0..15]`, `revoked [8..15]`, `assigned []` for the subject and `assigned [16..31]`, `assigned [8..15]` for the witness give `ready`; the same rows under C07 C0 give `coverage` (the subject's last assigned row is empty); C04 C1 rows keep their existing results.
- T3-5 (R3-5), `test_phase.py`: `require_rehearsal` for C07 passes with a matching `Rehearsal C07` run, fails with none and with `Rehearsal C02`, and reports unavailable on an API failure.
- T3-6 (R3-6), `test_archive_consumer.py`: a C07 phase archives with prefix `c07`, `POD_STOP_DIALECTS['C07'] == 'c18_pod_stop'`, and keeps `overlap-start.json`.

### 6.4 `c07-verifier`

Synthetic records on one node; the stop at T; `Js`, the overlap instance's registration `registered_utc`, at T - 120 s.
- V1 (R4-1): C07 admitted with the four options; without either overlap option rejected; C18 with an overlap option rejected.
- V2 (R4-2): a C07 C1 witness with `range,roundrobin` gives `consumer_configuration_mismatch`; with `cooperative-sticky`, valid.
- V3 (R4-3), `ConsumerCooperativeJudgementTests`: under C07 C1, `assigned [0,1]`, `assigned [2]`, `revoked [1]` give `Held` {0, 2}; under C07 C0 the same rows give {2}; `ConsumerHeldSetBoundaryTests` keeps its expected values with the flag false.
- V4 (R4-4): `consumer_overlap_confirmed` false, with only the witness and the first instance registered: `status` `invalid`, `reasons` exactly `["consumer_overlap_unconfirmed"]`; the same with all three registered: the same `reasons`; with the producer side not `complete_valid` and the overlap unconfirmed: `reasons` exactly `["producer_side_not_complete_valid"]`.
- V5 (R4-5), `ConsumerOverlapJudgementTests`, takeover: F holds {0..10} at `stop`; W `assigned [0..5]` at T + 2 s and O `assigned [6..10]` at T + 3 s under C1 give `reassignment.microseconds` 3000000; with only W's row, `no_reassignment`; O on another node gives `different_nodes`.
- V6: `overlap_assigned_before_stop`: O `assigned [20,21]` at T - 1 tick gives true; at exactly T gives false; O `assigned []` at T - 60 s only gives false.
- V7: `witness_held_at_start` 16 when W's rows up to `snap[W]` replay to {16..31}.
- V8: `witness_revoked.join`: W `revoked [26..31]` at `Js` + 30 s and `lost [25]` at `Js` + 31 s give `revoked_rows` 1, `revoked_partitions` 6, `lost_rows` 1, `lost_partitions` 1; a `revoked` row at exactly `Js` counts and one at `Js` - 1 tick does not; one at exactly T counts in `leave`, not `join`. `leave` is null when `reassignment.microseconds` is null.
- V9: `witness_gap.join_microseconds`: W processed [`Js`+0, `Js`+0.1 s], [`Js`+0.2 s, `Js`+0.3 s], then nothing until [T - 0.1 s, T]: 119600000. No processed row in [`Js`, T]: 120000000. Overlapping rows [a, a + 0.2 s] and [a + 0.1 s, a + 0.3 s] leave no idle time between them.
- V10: `witness_gap.leave_microseconds`: A at T + 3 s; W processed until T + 0.5 s, then its first processed row after A starts at T + 4 s: 3500000; no processed row after A: null.
- V11 to V14 (R4-5), `ConsumerPhaseJudgeTests`: a complete C07 block with every key passes J3; without `witness_gap`, fails; with `witness_revoked.join.revoked_partitions` -1, fails; with `leave` an object while `reassignment.microseconds` is null, fails; a C02 or C18 block carrying `witness_gap` fails; the projection order places the four keys after the C02 keys; an `invalid` C07 block whose `reasons` is `["consumer_overlap_unconfirmed"]`, with no `counts` and none of the stop keys, passes J3.
- V15 to V22 (3D.7), `test_c5_runtime.py`: C02 plan 6.4 V20 to V27 with the substitutions of 3D.7, except that V18's "differing in one `PRIMARY_CUTS` entry: rejected" holds for an entry of a target other than the two, and V19's "a companion workflow differing" means differing other than 3D.7 K4 admits.

V23 to V27 test 3D.7 K3 and K4 in `test_c5_runtime.py`. "Old" is the `TARGETS` and `PRIMARY_CUTS` of the runner at `C02_S` `7f113235557cf1089e1d7d09bc7a2d3125e3ba57`. The targets are the two files as committed at S4 and in the pull request: `ConsumerJudgement.cs` SHA-256 `3f22804435134733697d496c9517e30e4a8538ebcdaac97e0825222092de58c1`, `ConsumerPhaseEvidence.cs` SHA-256 `048383816e4e4f50116d492bd27f2e77c8b5837f7e5804286aebe796d20a7c20`. Each offset below was computed by script from those files. Each case changes only what it names; "admitted" and "rejected" are K3.3's or K3.4 to K3.5's result.
- V23 (K3.3, cuts): `consumer-judgement` with 28443 replaced by 28441 (a line start; count 31): admitted. With 28443 removed and 28577 added (count 31): admitted. With 28443 replaced by 28442 (not a line start): rejected. With 28443 removed and nothing added (count 30, below 31): rejected. With the count 32 and the cuts unchanged: rejected. With 28441 added before 28443 and 28443 kept (28032, 28441, 28443; count 32): admitted. With the cuts not increasing (28441 placed after 28443): rejected. `consumer-phase-evidence` with 2412 added (a line start, below the third cut; count 24): rejected. With 2740 replaced by 2739 (a line start): rejected. With 2900 added (not a line start, inside the static region 2838 to 2961; count 24): rejected. A changed count or cut of `verify-run-handler`: rejected.
- V24 (K3.4, K3.5, `-p1`): the admitted case has, for `-p1`, the pin `(7998, 8003)`, the loop `zip(("a", "b", "c"), (range(7991, 7998), range(7998, 8003), range(8003, 8007)), strict=True)` and `"bootstrap"` `{"7991": ((1511, 1542), ()), "7998": ((1752, 1789), ()), "8003": ((1944, 1975), ())}`, and for `-p2` V25's admitted change: admitted. Each of these `-p1` changes, with everything else as in the admitted case, is rejected: `"8003": ((1945, 1976), ())`; the keys in another order; a fourth key `"8005": ((2010, 2043), ())`; the last range ending at 8006; `range(8003, 8003)` as an empty middle range with the pin `(8003, 8003)`; four suffixes; the pin unset; the pin `(7998, 8004)`; one identity's `column` changed by 1; the two-cohort loop with its boundary moved to 7997 and `"bootstrap"` `{"7991": ((1511, 1542), ()), "7997": ((1717, 1750), ())}`.
- V25 (K3.4, K3.5, `-p2` and `-p3`): with the pin `(8012, 8017)`, the `-p2` loop `range(8007, 8012), range(8012, 8017), range(8017, 8022)` and `"bootstrap"` `{"8007": ((2137, 2145), ()), "8012": ((2199, 2207), ()), "8017": ((2277, 2295), ())}`, together with V24's admitted `-p1` change: admitted. The same `-p2` change with `-p1` left at its two cohorts of `C02_S`: rejected. The admitted case with `-p2` left at its two cohorts of `C02_S`: rejected. The admitted case plus a `-p3` loop with three ranges `range(8022, 8025), range(8025, 8028), range(8028, 8031)` and the matching `"bootstrap"` `{"8022": ((2482, 2498), ()), "8025": ((2538, 2557), ()), "8028": ((2616, 2661), ())}`: rejected.
- V26 (K4): a synthetic C07 layout built by the existing harness with counts 57 and 44 and three cohorts for `-p1` and `-p2` selects the C07 layout when the companion workflow adds exactly the 49 rows of 3D.7's example and the companion limit is 255; without the `consumer-phase-evidence-p2-c` row: `missing_measurement`; with the limit 254 or 256: `missing_measurement`; with a coordinator limit other than 178: `missing_measurement`; with a row for a name that `SHARDS` does not generate: `missing_measurement`; with 51 added names and a companion limit of 257: `missing_measurement`.
- V27 (K3.6, K8): with every C07 constant and pin `None`, a runner with a three-cohort `-p1` loop is rejected by `runner_literals`, and every case of V15 gives its existing result, and `committed_physical_owners` of the runner at `C02_S` returns the mapping it returns at `main` `8484bab7ca86046e7dbb073cb1f4662f3709a420`.
- V28 (K3.2, K3.4, `aggregate`): with the runner at `C07_S`, `test_consumer_phase_cohorts_cover_their_logical_isolation_plans` aggregates `consumer-phase-evidence-p1` and `-p2` over their three physical cohorts: with all three present, result 0; with the `-c` receipt removed, result 1 and `incomplete_reasons` contains `consumer-phase-evidence-p1: physical cohorts incomplete`. In `test_c5_runtime.py`, V24's admitted case with that expression written `len(physical) >= 2`: rejected.

### 6.5 `c07-rehearsal`

- R5-T1 (R5-1), `test_rehearsal.py`: an emulator case with two fake hosts of different Job names: the pod read of the first returns `Running`, its uid, a `running` container state and no deletion timestamp; after the delete form names its pod, the read returns a deletion timestamp, and after its process ends, a `terminated` state.
- R5-T2 (R5-2): with a watch on the first pod, the second host's `finish()` adds no event; the first host's adds its terminated event.
- R5-T3 (R5-3), `test_workflow.py`: options `['C01', 'C03', 'C10', 'C04', 'C02', 'C07']`.

## 7. Deployment assumptions

Each assumption below is not covered by an offline test. Hari accepted D1 and D2 by name, with no smoke run, in decision 7466001297 point 7.
- D1. Event Hubs accepts a classic-protocol group whose members all offer only `cooperative-sticky`, and completes its two-step cooperative rebalances. Evidence: none. No Microsoft source read names assignment strategies (Microsoft Learn search "Event Hubs Kafka partition.assignment.strategy cooperative-sticky incremental rebalance", 2026-12-06: no page names them). In the classic protocol the group leader, a client, computes the assignment (S6 line 130: "The elected group leader will use a strategy supported by all members"), so the coordinator needs only to pass the protocol name through (inference). Every Event Hubs result in `results/` ran the eager default. If it fails, readiness fails or the C1 repeats are not counted; the run is investigated.
- D2. Three consumer pods (the witness and two subject instances, each requesting 500m CPU and 1Gi, `_consumer.tpl` lines 68 to 70) schedule together on the single `workload` node (`infra/cluster/aks.tf`, `Standard_D4ds_v5`, one node), and the overlap instance is assigned partitions within 120 s of its apply. Evidence: no repository run has run three consumer pods at once (C06 and C04 ran two); C04's later instances were assigned 33.336 to 47.791 s after they registered (`results/C04/2026-12-06.md` line 11), on fresh connections under 4 messages per second; the time from apply to registration is not in the results read. Live-fact read (docs/agents/factory.md "Item lifecycle" step 1 "Live facts"): the node's allocatable capacity. Read 1: `git grep -l -i allocatable -- results docs infra` at the base commit: one design document, no record of a run. Read 2: artifact `c04-C0-pods-47620005983-1` of run 47620005983 (C04, 2026-12-06), downloaded through the REST API, 124 files, searched for `allocatable`: no match. The records read do not show it. If the pod does not schedule, `overlap_assigned_before_stop` is false and the repeat is not counted, or the overlap instance's registration is missing and the repeat is invalid.

## 8. Acceptance commands

As C02 plan section 8, A1 to A8, with C07 in place of C02, `items/810/plan-c07-run.md` in place of the C02 plan path, and section 3A.1's two YAML blocks and 3B.1's block compared by A2 in the pull request that adds each file. A4 has no byte copy to compare: pull request #807 removed `docs/operations/workflows/` (`ls docs/operations/workflows` at the base commit: no such directory).

## 9. Sources

Documentation tools used: Microsoft Learn MCP server (`microsoft_docs_search`) for D1; the raw files at their pinned tags, read as text with `curl` from `raw.githubusercontent.com`, for S6, S9, S12 and S56 (Context7 was not used: it serves current documentation, not the pinned tags). Each read 2026-12-06.
- S6. librdkafka v2.16.0 [CONFIGURATION.md](https://github.com/confluentinc/librdkafka/blob/v2.16.0/CONFIGURATION.md) (SHA-256 `b68b3e195018f0b77f32ddf9f2dde9c71642631e963571e5e382255a5d326f89`), line 130: `partition.assignment.strategy`, default `range,roundrobin`; "The elected group leader will use a strategy supported by all members of the group to assign partitions to group members"; "Cooperative and non-cooperative (eager)strategies must not be mixed"; "Available strategies: range, roundrobin, cooperative-sticky".
- S9. librdkafka v2.16.0 [src/rdkafka_cgrp.c](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_cgrp.c) (SHA-256 `4929187b82e7c4baa5e5965bc41e9549d971c0879092959f38d2263b9d7881e1`): lines 5239 to 5310 (`rd_kafka_cgrp_handle_assignment_cooperative`: newly added and revoked sets; a revoke op only when the revoked set is not empty, followed by the assign; otherwise an assign op of the newly added set); lines 4943 to 4963 ("Immediately trigger the assign that follows this revoke. The protocol dictates this should occur even if the new assignment set is empty"); lines 5527 to 5535 and 5572 to 5655 (eager revoke-all and rejoin).
- S12. Confluent.Kafka v2.16.0 [src/Confluent.Kafka/Consumer.cs](https://github.com/confluentinc/confluent-kafka-dotnet/blob/v2.16.0/src/Confluent.Kafka/Consumer.cs) (SHA-256 `0b1b21af9f763a7fc5c81e81fed15a36eadb1c05cd0185a86fb45c6bad6cb3ad`), lines 179 to 330 (`RebalanceCallback`): lines 196 to 200 throw when a `Func` revoked or lost handler is set under `COOPERATIVE`; lines 229 to 249 `IncrementalAssign` after the assigned handler; lines 300 to 306 `IncrementalUnassign` after the revoked handler; the handler receives librdkafka's list as given, with no filter for an empty list.
- S56. Confluent.Kafka v2.16.0 [ConsumerBuilder.cs](https://github.com/confluentinc/confluent-kafka-dotnet/blob/v2.16.0/src/Confluent.Kafka/ConsumerBuilder.cs) (SHA-256 `6b8923eb5d2a1ed6b0e9f61b2c22aa816e8d0d37c84bacf0d67d7aafd5b8a353`), lines 434 to 516: eager, "Partitions passed to the handler represent the entire set of partitions to consume from. There will be exactly one call to the partitions revoked or partitions lost handler ... corresponding to every call to this handler"; cooperative, "Partitions passed to the handler are an incremental assignment - are in addition to those already being consumed from."
- Repository: docs/adr/ADR-022.md with its amendments; docs/blueprint.md section 12; the code and docs cited above at the base commit; `results/C04/2026-12-06.md`, `results/C06/2026-12-03.md` and `results/C18/2026-11-29.md` as named; the C02 plan and PR 809 as named.

Confirmed and inferred. Confirmed by a cited source: S6's default, strategy list and no-mixing rule; S9's eager and cooperative revoke paths; S12's handler and incremental calls; S56's handler semantics. Inferred, and labelled so where used: that the coordinator only passes the protocol name through (D1); that the cooperative-sticky assignor balances three members to about a third each (3B.1); that the witness pauses only between revoke and assign under eager (3B.1); that the burst keeps a backlog (repeat timeline); that overlapping Jobs look to the broker like a surge (ADR-022 Amendment 2).

## 10. Plan-check answers

- (a) Steps whose effort scales with a number unknown at planning time: the mutation sizing of 3D.6, whose shard count N is known only at the source commit; caps and exhaustion actions as C02 plan 3D.6 sets (ceiling N times 50 job-minutes, stop at the first measurement with `push -wip and hand off to the next session`, no re-cut without Hari). Each sizing dispatch is its own decision: four have run, and decision 7520608192 point 3 caps the next at 1 run at S5, with M6 as its exhaustion action (hand off to Hari). The S5 re-cut's effort scales with the shards over 1400 s by estimate (at most N at S4, 100); it is bounded by the S4 receipts it reads and ends at the 3D.6 stop when a shard cannot reach 1400 s or the re-cut adds more than 50 names to those at `C02_S`; the companion matrix then holds at most 256 rows. The acceptance campaign: one dispatch of each workflow. The rehearsal and scientific dispatches: one each (section 11a, Q6). Cold-review rounds follow docs/agents/pull-requests.md rule 8's budget. No other step is runtime-sized: repeats are 5, members 3, messages 7200.
- (b) Stricter than the parent: no approved parent plan exists beyond the split entry and the #794 decisions. Against ADR-022 Amendment 2: 3C.2 O3 requires a running container and no deletion timestamp, not only a running pod, for "still running"; the decision rules count only repeats with `overlap_assigned_before_stop` true, a counting rule, not a validity check; the overlap is not applied when unconfirmed, which the ADR does not say.
- (c) Tests depending on code, data or behaviour neither on `main` nor in the pull request: every C07 pull request depends on its C02 predecessor (section 2), which is approved but not merged; each is built only after that merge. V15 to V22 depend on the C02 rule of C02 plan 3D.7 existing on `main`; it is there at `8484bab7ca86046e7dbb073cb1f4662f3709a420` (`C02_S` set, `c5_runtime.py` line 3162). V23 to V27 depend on the two target files at S4, whose SHA-256 values 6.4 names. The M7 records depend on the sizing run between S7 and the pull request. D1 and D2 are deployment assumptions with no offline test.
- (d) Routes the plan depends on, each read at the base commit unless a C02 pull request changes it first:
  - The required `.NET verification` check, with the C5 runtime qualification step (`c5_runtime.py check`): `c07-member` and `c07-scenario` qualify by `renew` (3A.7); `c07-workflow` and `c07-rehearsal` change no input of the consumer targets; `c07-verifier` qualifies through the C07 rule (3D.6, 3D.7), which needs the C02 rule on `main`.
  - `scenario.yml`'s `validate-scenario` (`phase.py` lines 85 to 89 and 391 to 401: membership in `SCENARIOS`), changed by 3C.2.
  - `require-rehearsal` (`phase.py` lines 1814 to 1856): passes only for a successful `Rehearsal C07` run on the dispatched commit; `scenario-rehearsal.yml` line 2 (`run-name: Rehearsal ${{ inputs.scenario }}`) sets that title; 2.5 and 3E make the run possible.
  - The rehearsal's judge (`rehearsal.py` lines 694 to 710): requires `complete_valid`, which `c07-verifier` provides.
  - The readiness check (`consumer_repeat.py` lines 1237 to 1296): rejects a C07 C1 group today (`coverage` or `not_assigned` on an incremental last row); changed by 3C.2 O7, tested by T3-4.
  - The verifier's start check (`ConsumerJudgement.cs` lines 159 to 168): replays `Held`, which rejects a cooperative start today; changed by 3D.2, tested by V3. It requires two snapshot members, which holds because the overlap starts 60 s after the start line returns.
  - The worker's identity check (`ConsumerProcessingOptions.cs` lines 26 to 35): rejects a Job name other than `...-consumer-{Role}` today; changed by 3A.4, tested by T1-8.
  - The chart's render of the C07 Jobs and of `consumer-overlap` (`jobs.yaml` line 7, `values.schema.json`): changed by 3A.5.
  - `lifecycle.sh collect-job` (lines 289 to 300): collecting the overlap Job under its own name; 2.3 item 5 allows the change if it rejects.
  - `verifier-c5-sizing.yml`, `c5_sizing_rows.py` and the mutation acceptance campaign on `main` (docs/operations/verifier-mutation.md lines 38 to 39): as C02 plan section 10 (d). The sizing route accepted a re-cut C07 runner with 100 shards at S4 (run 48070910848, `success`, 101 jobs, read 2026-12-08), so it accepts a runner whose rows come from `SHARDS`; a three-cohort runner's rows are generated the same way.
  - The C07 runner transition and layout (3D.7 K3, K4) in `c5_runtime.py`, which `check` runs inside the required `.NET verification` check: at S4 they reject a moved or removed cut and a three-cohort loop (`c07_tables_admitted`, `c06_cohort_regions` and `runner_literals`, and `committed_physical_owners`, which names two physical cohorts per owner on `claude/810-c07-verifier` at S4); this revision changes them, and V23 to V27 test the change. The C02 rule they build on is on `main` at `8484bab7ca86046e7dbb073cb1f4662f3709a420` (`C02_S = '7f113235557cf1089e1d7d09bc7a2d3125e3ba57'`, `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py` line 3162; `CAMPAIGN_LIMITS` line 330: 178 and 206).
  - The acceptance aggregate: `verifier-c5-mutation.yml` lines 429 and 494 run `c5_workflow.py aggregate` at the dispatched commit, which on `main` requires two physical cohorts per owner (line 1903, "physical cohorts incomplete"); changed by 3D.7 K3.2 and K3.4, tested by V28.
  - The build-file gate and the verifier-test gate (`dotnet-verification.yml`; `scripts/build-file-gate.py`, `scripts/check-verifier-tests.py`, `scripts/gate-route.py`): the `Content` lines and the fixture-rule edits route to Hari's approving review of the head; every pull request of this plan is Hari-merged.
  - The archive and judge of the scenario workflow (`archive.py`): changed by 3C.4.

## 11. Open questions for Hari

None.

## 11a. Questions answered by Hari

From [decision 7466001297](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/810#issuecomment-7466001297), Hari's answer "yes to all" to the [decision request 7465653469](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/810#issuecomment-7465653469) on revision 2:
- Q1, expected outcome: H1 to H5, the counted-repeat rule and the verdict rule of 3B.1 as proposed, including that a contradicted H3 gives no verdict and that each hypothesis needs all 5 repeats counted (point 1).
- Revision 2 check finding 2: option (A), the join window anchored to the overlap instance's registration (3D.3; point 2).
- Revision 2 check finding 1, adopted with its literal text (3D.4, R4-5, V11 to V14; point 3).
- Q2, time limits and capacities: overlap at 60 s, stop at 180 s, 900000 ms window, profile `c07-consumer`, phase budget `(11800, 6600)` (3A.1, 3C.2 O6; point 4, changed from `(9400, 6600)` by decision 7466468646).
- Q3: the `scenario.yml` changes of 3C.1 (point 5).
- Q4: the mutation route of 3D.6 and 3D.7, with one sizing dispatch of `verifier-c5-sizing.yml` and one dispatch each of the companion and mutation workflows after `c07-verifier` merges (point 6).
- Q5: D1 and D2 accepted by name; no smoke run (section 7; point 7).
- Q6: after all five pull requests merge and mutation acceptance passes, one `scenario-rehearsal.yml` dispatch with C07, then one `scenario.yml` dispatch with C07, both on `main` by the control session. Before the `scenario.yml` dispatch the control session records it in a separate comment carrying the line `Confirmation: thumbs-up required`, and dispatches only after Hari's thumbs-up on it (AGENTS.md hard safety rule 8; docs/agents/factory.md "Item lifecycle" step 3). A second dispatch of either needs a new decision (point 8).
- The revision 2 check's P2, applied with its literal text (3A.2; point 9).

From [decision 7520608192](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/810#issuecomment-7520608192), Hari's answer "B" to [handoff 7519890430](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/810#issuecomment-7519890430): this revision (point 1; 3D.7 K3, K4); after its approval the S5 re-cut (point 2) and one sizing dispatch at S5 with Hari's thumbs-up on that decision (point 3) (3D.6). The sizing decisions before it are listed in section 1 and 3D.6.

From [decision 7525989300](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/810#issuecomment-7525989300), Hari's answer "A, and apply 1 and 3" to [handoff 7521292622](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/810#issuecomment-7521292622): the companion bound of at most 50 added names with its stop (3D.6, 3D.7 K4, R4-9, V26), `committed_physical_owners` (3D.7 K3.6, 10 (d), V27) and `test_c5_workflow.py` in scope (2.4 item 7), each with the [revision 5 check 7521238720](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/810#issuecomment-7521238720)'s literal text.

From [decision 7526671186](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/810#issuecomment-7526671186), Hari's answer "A, with the notes" to [handoff 7526260267](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/810#issuecomment-7526260267): the aggregate expression of 3D.7 K3.2 and K3.4 with V28 and the 10 (d) route, the two `test_c5_workflow.py` and runner clauses of 2.4 item 7, and the three plan-text corrections (sections 13 and 10 (a), 2.4 item 7), each with the [revision 6 check 7526233023](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/810#issuecomment-7526233023)'s literal text; its P2-1 is applied in implementation.

## 12. Deferred work

- Verdict pull request (split entry 6 of #794 proposal revision 1, "One verdict pull request each for C02, C07 and C14"). Not on this plan's path. Responsible: a later session after the C07 run. Gate it blocks: publication of a C07 result.
- Mutation sizing, records and acceptance for `c07-verifier`. On the verdict path; the route, caps and exhaustion actions are in 3D.6, and only execution waits for its stage. Responsible: the `c07-verifier` implementing session, the control session for the dispatches, Hari for any re-cut. Completion evidence: a passing acceptance campaign on `main` that includes the `c07-verifier` merge. Gate it blocks: the dispatches of section 11a, Q6.
- The C07 rehearsal dispatch. On the verdict path; execution after all merges, under section 11a, Q6. Completion evidence: a successful `Rehearsal C07` run on the dispatched commit. Gate it blocks: the `scenario.yml` dispatch (R3-5).
- Revision after the C02 pull requests merge ([decision 7465075226](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/794#issuecomment-7465075226)). Preparation, not deferrable past the build of the first C07 pull request: the planning session revises this plan where a merged C02 pull request changes a file, list or rule it plans on, and names the new base commit. Responsible: the control session starts it. Gate it blocks: each C07 pull request's build.
- K-22's Deployment controller half, K-26 and K-27: not tested, by #794 decision 7461393530 points 4 and 7; the expected outcome states it. No session.

## 13. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope of this plan, the 3D.7 rule included; when a C02 predecessor of the pull request has not merged; when the merged C02 code differs from what section 2 names in a way this plan does not cover; at the 3D.6 stops of C02 plan 3D.6 as substituted, and at the 3D.6 stop when a shard cannot reach an estimate of 1400 s or the re-cut adds more than 50 names to those at `C02_S`; when a mutation target source changes after S7; when A3 reports a target re-measurement for `c07-member`, `c07-scenario`, `c07-workflow` or `c07-rehearsal`; when `worst_case_seconds('C07')` exceeds the approved reserve; or when a fixture change falls outside the standing fixture rule.

## 14. Size estimate

Estimates, 2026-12-06, by analogy with the C02 plan's section 14 and the file lists of section 2, not measured; size is reported, not enforced.
- `c07-member`: about 22 files, about 550 changed lines.
- `c07-scenario`: about 6 files, about 250 changed lines.
- `c07-workflow`: about 16 files, about 700 changed lines (the overlap thread, the readiness replay and their tests).
- `c07-verifier`: about 18 files, about 1000 changed lines, plus the M7 records, whose size scales with N, and the 3D.7 rule: about 150 to 300 lines in `c5_runtime.py` and 300 to 400 lines in `test_c5_runtime.py`, by analogy with the C04 and C02 rules.
- `c07-rehearsal`: about 4 files, about 250 changed lines.
- Revision 5's change to `c07-verifier`, estimate 2026-12-08, by analogy with the S4 rule (the `c07_tables_admitted` and `c07_companion_admitted` code and their tests on the branch), not measured: about 80 to 150 changed lines in `c5_runtime.py`, 200 to 300 in `test_c5_runtime.py`, and in `c5_workflow.py` the two cohort loops, two `bootstrap` maps and the cut tables; the companion workflow gains one row per added name.
