Revision: 8

Revision 8 is the amendment of [decision 7654868604](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7654868604). It lets pull request 883 (`c14-verifier`) change the rules of the mutation check `c5_runtime.py` for exactly the four gaps that [handoff 7654831462](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7654831462) found at the M6 step, so that `check` can report `qualified` for the C14 re-measurement. Nothing outside those four gaps, their tests and the steps that apply them changes.

Changes since revision 7 (`45e59cd1a1490cb5318ecf7931656055b6832644`):
- 3D.7 gains K9 to K13. K9: the additive bridge's layout check under the C14 rule (the second companion and the fixed limit of K4). K10: K7's admission on the additive path, with the second companion as a non-renewable input. K11: the `stryker-c5-config.json` change in the `consumer-repeat-extension` timing context. K12: `renew` writes the assessments the C14 change needs, so no assessment is written by hand. K13: the test fallout of setting the C14 constants. K7's text points to K10 for the additive path.
- 3D.6 gains the finding of sizing run 48983120817 (five shards measured above 1400 s, all under M5's 2150 s) and names commit `2aa82ec30b16c934950e19943cdca77f8499606f` as M6's starting work.
- 3D.10 (new): how one `implement-plan` session applies revision 8 to pull request 883, with one focused cold review, and how `qualified` is shown before the merge.
- Follow-on edits: section 1 (authority since revision 7), 2.4 item 7, 4D (R4-11 to R4-14), section 5 (fixture instances 8 to 10), 6.4 (V10), 8 (A10), 10, the reading list, 11 (Q13 and Q14 recorded as answered; no open question), 12, 13 and 14.

Revision 8 changes a gate (the rules of the required "Mutation runtime qualification" check) and the scope of `c14-verifier`, so it gets one fresh plan check (docs/agents/factory-planning.md step 1; decision 7654868604 point 3). Its approval goes to Hari (decision 7652315005 point 4; decision 7654868604 point 3). An approval of revision 8 names the dispatches of Q7, a `scenario.yml` run included, so it needs Hari's thumbs-up (docs/agents/factory.md "Item lifecycle" step 3).

Revision 7's changes since revision 6 (`256e1111f66201454ca75042754c2af59f9aaaa9`), each from [plan check 7649615689](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7649615689), each with the check's literal text:
- Finding 3: three amendments that [approval 7613840328](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7613840328) adopted are written in: Q7's sizing-run wording (a plain `## Decision`), fixture instance (6)'s P2-1 text, and M3's stop in section 13.
- Finding 4 (`apply in revision`): Q13 and 3D.4 cite `ScenarioConsumerProcessingPlanSource.cs` line 52 for "only a C14 C1 subject instance's plan sets `FencedEnding`", and state that `FencedEndingTests.cs` line 183 tests C06 and C07, not C02; the reading list gains that line.
- Finding 2's added fact: Q14 states that under (A) `scenarios/C14/expected.yaml` does not name `partition_events`, so "recorded only" rests on the plan's words.
- Non-blocking findings: the reading list gains `change` entries for `JudgeHandler.cs`, `VerifierHostOptions.cs`, `test_c5_campaign.py` and `test_c5_companion_artifacts.py`, and a section for `scripts/check-verifier-tests.py`.
- P2-1 to P2-3: 3D.8's summary names U1 to U3; 3D.8's scope names `ConsumerPhaseEvidence.cs`; R4-10 names the reason for each record defect.

Why none is design-changing (docs/agents/factory-planning.md step 1): each restores text Hari already approved, corrects a citation or a reason name to what the code and V9 already state, or adds a fact to an open question without changing its options. No protocol sequence, gate, policy value, verdict rule, safety property, external contract or scope changes, and no open question is added, removed or answered. So check 7649615689 stays the newest check of this plan; its findings 1 and 2 (Q13, Q14) remain open for Hari.

Revision 6 was the validity audit that Hari's [decision 7649307020](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7649307020) point 2 asks for, and the one revision that closes its gaps (point 3). The audit is the new section 3D.8: every requirement that ADR-022 (the decision, Amendment 1 and Amendment 2), docs/blueprint.md section 12, `scenarios/C14/expected.yaml` and the decisions on this issue place on a C14 C0 or C1 subject, witness, zombie or overlap instance, with the plan rule that covers it, the test that shows it, the code at the pull request 883 branch, and the gap where there is one. It found two gaps against ADR-022 and five untested branches; everything else matches.

Changes since revision 5 (`a33296e0acab743e062c1542c97823443ee36db4`):
- 3D.8 (new): the audit table, with the code and tests read at `84b8ac63`, pull request 883's head after its round 9 cold review found nothing ([handoff 7649457202](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7649457202)).
- Gap 1, ADR-022 Amendment 1 "Rebalance count" (the verifier counts each member's partition-event rows per repeat, by kind), which Amendment 2 keeps for C14: a C14 block counts only the witness's `revoked` and `lost` rows in the join window. 3D.3 gains `partition_events` for every member, in the shape C18, C06 and C07 blocks already carry, and J3 checks it (Q14).
- Gap 2, ADR-022 Amendment 2 "Invalid run" ("a member to which 'Fenced ending' does not apply wrote a fenced receipt"), which binds C02 and C07 as well as C14: the reader reads `fenced-receipt.json` for C14 only, while revision 5's 3D.4 said "any member outside C14 C1". 3D.4 now states the rule for C14 members only and records how C02 and C07 meet the ADR condition (Q13).
- Five tests added for branches the audit found untested (V9).
- The amendments Hari decided after revision 5 approval are written into the sections they amend, so the plan reads as one text: [decision 7617624743](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7617624743) (two legacy mutation test files, 2.4 item 8); [decision 7627134722](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7627134722) (J3 reads the configuration, `JudgeHandler.cs` and the `VerifierHostOptions.cs` doc comments, 2.4 items 3 and 9, 3D.3); [decision 7628830597](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7628830597) (the J3 shape check lives in `ConsumerPhaseEvidence.cs`, 3D.3); [decision 7645346927](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7645346927) (a fenced instance holds nothing from its receipt time, 3D.3); [decision 7647236126](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7647236126) (a C14 C1 subject instance with a fatal row and no fenced receipt is `consumer_fenced_receipt_invalid`, 3D.4).
- 3D.9 (new): how one `implement-plan` session applies revision 6 to pull request 883, with one review (decision 7649307020 point 4).
- Follow-on edits: section 1 (authority), 2.4, 4D (R4-9, R4-10), 6.4 (V5, V8, V9), section 5 (fixture instance 7), 8 (A9), 9 (S60's line 203), 10, the reading list, 11 (Q13, Q14), 12, 13 and 14.

Nothing else changes. 3B.1 (the expected outcome, already on `main`), every pull request merged before, 3D.6 and 3D.7 (the mutation route) and the Q7 dispatches are as revision 5 states them.

Revision 6 changes verifier predicates, a block key and the scope, so it gets one fresh check (docs/agents/factory-planning.md step 1). Decision 7649307020 point 3 allows that check beyond the `plan-pr` skill's check cap. Its approval goes to Hari with the thumbs-up the Q7 dispatches need (point 3).

Revision 5's changes since revision 4 (`93f2c05bd883f960a4e34ead0f642c6f2c70d439`), applying Hari's [decision 7612689430](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7612689430), which answers Q10 and Q12 and directs a revision for the two blocking findings of [plan check 7612680898](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7612680898):
- Q10 and Q12 are recorded as answered (section 11; decision points 1 and 2); D4 moves to accepted by name (section 7).
- Check finding 1: a `## Reading list` section is added before section 11.
- Check finding 2 (decision point 3): Q11 is restated with the receipts at `C07_S`: the four shards revision 3 excepted measured 1183.4, 1207.8, 1192.6 and 689.9 s, under 1400 s, and six other shards measured above it. 3D.6 M3 states the exception through Q11 only, and gains a stop for a shard whose estimate cannot be brought to 1400 s or below by an allowed cut.
- The check's P2-1 and P2-2, with their exact text: section 5 fixture instance (5) passes the declared targets without `consumer-c14`, and new instance (6) covers `test_c5_workflow.py`'s matrix partition assertion.
- The approval-route paragraph counts one open question.

Revision 5 changes an open question and adds a stop to M3, so it gets one fresh check (docs/agents/factory-planning.md step 1; decision 7612689430 point 4), and its approval goes to Hari with the thumbs-up the Q7 dispatches need.

Revision 4's changes since revision 3 (`95d16e99a514af259c13021355f662b773514ea0`), each applying Hari's [decision 7599444627](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7599444627), which replaces route (A) of Q5 with route (B), after the second-companion item merged ([pull request 876](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/876), `5cc7a17f02a50da936a1ca416fbbe65095011779`; [control action 7612333404](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7612333404)):
- 3D.6 is rewritten for route (B): every added shard name goes into a new second companion workflow, `.github/workflows/verifier-c5-mutation-companion2.yml`, which `c14-verifier` creates with those rows; the coordinator and first companion matrices and `CAMPAIGN_LIMITS` do not change. The 9-name bound of M2 goes; the new bound is the sizing run's row limit (256 rows for all shards of the three targets, so at most 156 added names). M3's estimate no longer uses a local mutant count (decision 7599444627 point 1): it scales C07's receipts by characters (Q10). M7 becomes three dispatches (Q7 (2)).
- 3D.7 is rewritten for route (B): K4 admits the second companion's appearance instead of added companion rows, and the raw-byte, input and timing-context rules state how the issue 875 pins and the new non-renewable input are admitted (K4, K7).
- Follow-on edits: 2.4 items 2 and 7 and the paths that must not change; R4-7; V7; section 5's fixture rule gains item 5 (the issue 875 equality test); section 7 gains D4; A3, A5 and A8; section 9 gains S61; section 10 (a), (c) and (d); section 11 (Q5, Q7 and new Q10 to Q12); sections 12 to 14.
- The base-commit paragraph names `main` at `ce4a53ed2223c3fef05d351ed9a0a4e05f93e655` for the sections this revision changes.

Nothing else changes. In particular 3B.1, every verifier predicate of 3D.1 to 3D.5, and the other four pull requests (three of them merged: [864](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/864), [866](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/866), [868](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/868)) are as revision 3 states them.

Revision 4 changed a gate, policy values, dispatches and the mutation route, so it got one fresh check, [plan check 7612680898](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7612680898) (two blocking findings).

Revision 3's changes since revision 2 (`020fb7c5b14ac905f13a6fbeea3e4be379077860`), each applying a point of Hari's [decision 7580778876](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7580778876), which answers [handoff 7579398411](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7579398411) on revision 2 and its [plan check 7579379822](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7579379822):
- Point 1 (D-F1, check finding 1): `witness_revoked` (3D.3) gains the end bound B, the earliest `registered_utc` of F, O and W plus `window_ms`; V4 gains the cases at B minus 1 microsecond (counted), at B (not counted) and at W's close (not counted).
- Point 2 (D-F2, check finding 2, option (b)): T2-1 becomes "A2", and A2 gains a byte comparison of the committed `scenarios/C14/expected.yaml` with 3B.1's block at the approved commit (section 8).
- Point 3 (P2-1 to P2-5 of the handoff): V4 case (ix); Q4's wording; 3E.2's `_SMOKE_MODULE` line 73; V4 (i) with O registered at T - 3 s; section 10 (d)'s gate line ranges in the order of their names.
- Point 4 (Q1): 3B.1 as written, except H2, which is never contradicted and is inconclusive when any application member records a consumer error, and the verdict, which is contradicted only when H1 is contradicted; H1 holding with H2 inconclusive gives no verdict.
- Point 5 (Q9): the `fence_takeover` rule of 3D.3 as written; `text_must_state` gains the line on a negative `fence_takeover`.
- Points 6 to 12 (Q2 to Q8): each answered as the plan recommended; section 11 records each answer, D1 and D2 move to section 7 as accepted by name, and Q5's exception for the four C07 shards is adopted in 3D.6 M3.

Revision 3 changes a verifier predicate and the expected outcome, so it gets one fresh check (docs/agents/factory-planning.md step 1), and its approval goes to Hari (decision 7580778876, "Next").

Revision 2's changes since revision 1 (`8e00a9fc0f4ad741c070f5066fbfde89b04abb37`), each from [plan check 7579162257](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7579162257):
- Finding 1: `fence_takeover` (3D.3) becomes a signed interval from F's fatal row, with the assigned row taken at or after O's registration, because in every smoke trial O held F's partitions about 2 s before F's fatal row; the rule is put to Hari as Q9. The S4o timeline text now states the fatal rows' times (4.133 to 4.384 s after the overlap apply), not the poll's. V4 gains the smoke-shaped case.
- Finding 2: 2.1 item 6 gains the three `IConsumerRecordStore` implementers, with the check's text; T1-10 added.
- Finding 3: 3D.2 gains the snapshot rule, with the check's text; section 10 (d) names the start-line route.
- Finding 4: Q4 names the gate window between `c14-workflow` and `c14-rehearsal`.
- Finding 5 (`apply in revision`): its four literal replacements.
- Not blocking, taken: 3D.3 states that a fenced instance's projected `ending` stays `none`; Q1 notes H2's missing baseline; section 10 (d) names the merge-autonomy gates G2, G3 and G4; Z5 orders C14's budget branch before the `OVERLAP_SCENARIOS` branch.

Revision 2 changed a verifier predicate and the scope, so it got one fresh check (docs/agents/factory-planning.md step 1).

# c14-run: C14 scenario, worker, workflow, verifier and rehearsal

This plan covers C14 ("Zombie consumer sharing a `group.id`") as an ordered set of five pull requests: `c14-member`, `c14-scenario`, `c14-workflow`, `c14-verifier` and `c14-rehearsal`. Together they let one rehearsal and then one dispatch of `scenario.yml` run five repeats of C0, in which a third member that consumes but never processes shares the group, and five of C1, in which a second subject instance with the same `group.instance.id` starts while the first runs. The verifier then reports what the application missed and which instance was fenced. No pull request dispatches anything or publishes a result.

The expected outcome, every hypothesis, decision rule and verdict rule, the time limits and capacities, the workflow changes, the mutation route, every dispatch and each deployment risk are Hari's. Hari answered each of them in [decision 7580778876](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7580778876), approved revision 3 in [approval 7583272575](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7583272575), and replaced the mutation route in [decision 7599444627](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7599444627). This revision applies those answers (section 11), applies Hari's answers to Q10 and Q12 in [decision 7612689430](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7612689430) and to Q11 in [approval 7613840328](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7613840328), writes in the later amendments of that approval, adds the validity audit of [decision 7649307020](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7649307020) (3D.8), puts the two gaps it found to Hari as Q13 and Q14, and decides nothing else.

Revision 8 base commit: `main` at `f912b68791f5589ad17ad9331821368431b48d11` (the merge of pull request 891) for 3D.6's finding, 3D.7 K7 and K9 to K13, 3D.10 and every line revision 8 changes. Between `a7b77415` and `f912b687` no file under `tests/Parchwell.Verifier.Tests/Mutation/`, `.github/workflows/` or `src/Parchwell.Verifier/`, and neither `docs/operations/verifier-mutation.md` nor `docs/agents/factory-scenarios.md`, changed (`git diff --stat a7b77415 f912b687 -- <those paths>`, empty, run in this revision's session). The rules revision 8 amends exist only on the pull request branch: they are read at `2aa82ec30b16c934950e19943cdca77f8499606f` (`claude/846-c14-verifier-wip`, the M6 work of handoff 7654831462, one commit on top of pull request 883's head `a308ae135ddd2c33301c006494e847fa43e7b8a6`, whose merge base with `main` is `6a1c5b0`); every line number of `c5_runtime.py` and `test_c5_runtime.py` that revision 8 cites is at that commit.

Revision 6 base commit: `main` at `a7b7741576eda5dc40ef992b3c50db3b6323481f` (the merge of pull request 882) for 3D.8, 3D.9 and every line revision 6 changes. Between `ce4a53ed` and `a7b77415` no file under `src/Parchwell.Verifier/`, `tests/Parchwell.Verifier.Tests/`, `src/Parchwell.Enrichment/` or `.github/workflows/`, and none of `docs/operations/verifier-contract.md`, `verifier-mutation.md`, `verifier-c5-sizing.md`, `scripts/run-mutation-tests.py` or `infra/scripts/phase/rehearsal.py`, changed (`git diff --stat ce4a53ed a7b77415 -- <those paths>`, empty, run in this revision's session). The pull request 883 work is read at `84b8ac63bba26b680d9ccca0a72cd1dbbdfdb14d`, its head since round 9, whose merge base with `main` is `6a1c5b0`.

Base commit: `main` at `ce4a53ed2223c3fef05d351ed9a0a4e05f93e655` (the merge of pull request 877) for 3D.6, 3D.7 and every line revision 4 changes; there, every file and line is read at that commit unless stated. The other sections were written against `main` at `09b5d7165bcbb5699136f8b710ab6f6bb29bc365` (the merge of pull request 862), and their citations are read at that commit unless stated; between the two commits no file that `c14-verifier` or `c14-rehearsal` changes changed, except the mutation files of pull request 876 (`c5_runtime.py`, `c5_campaign.py`, `c5_companion_artifacts.py`, `c5-runtime-qualification.json`, their tests, `verifier-c5-mutation.yml` and `docs/operations/verifier-mutation.md`) and the C14 files of pull requests 864, 866 and 868 (`git diff --stat 09b5d716 ce4a53ed`, run in this revision's session). "Smoke plan" means `items/846/plan-c14-fencing-smoke.md` revision 4 at `b9709edc8d542a5fb4450e4ed465e6661330cf90`. "C07 plan" means `items/810/plan-c07-run.md` revision 7 at `e0cfc994ad6a6d4be74a14a2c3c3220b0d35be98`; this plan reuses its contracts by citation, with C14 in place of C07 where it says so, and changes none of them for C07.

## 1. Goal and authority

Goal. After the five pull requests merge and mutation acceptance passes, a `Rehearsal C14` run passes on a `main` commit, and one dispatch of `.github/workflows/scenario.yml` with scenario `C14` on that commit runs five repeats of each configuration:
- C0. The witness, the subject and a zombie member start together, every one with the baseline consumer settings and no `group.instance.id`. The zombie consumes, writes a zombie-consumed row for each message and stores its offset, but processes nothing (ADR-022 Amendment 2 "Zombie"). The verifier counts the messages the zombie consumed and no application member processed ("Zombie class"), the partitions it held, and each member's consumer-error rows. This tests Microsoft's row "Not receiving all data from all partitions", likely cause "Zombie consumer application running in your environment with the same `group.id`" (S1).
- C1. The subject and the witness are static members with their own `group.instance.id` values. 60 s after the start line the workflow confirms the first subject instance still runs and starts a second subject instance with the same `group.instance.id` (ADR-022 Amendment 2 "Overlap"). An instance that receives a fatal error writes a fenced receipt and ends ("Fenced ending"). The verifier reports which instance was fenced, the error code, how long the other members took to hold the fenced instance's partitions, and whether the witness gave up any partition (K-24, the consequence of K-08).

Today none of this runs:
- No `scenarios/C14/` exists, and no list of consumer scenarios names C14: the loader (`src/Parchwell.Scenarios/Loading/ConsumerProcessingDefinitionReader.cs` lines 33 to 39), the worker (`ConsumerProcessingOptions.cs` line 30, `ScenarioConsumerProcessingPlanSource.cs` lines 26 and 49), the load generator (`LoadGenHostOptions.cs` line 67), the chart (`_consumer.tpl` line 2), the workflow (`phase.py` lines 26 to 38; `consumer_repeat.py` line 62 and 64; `scenario.yml` lines 10 to 21) and the verifier (`ConsumerVerificationPlan.cs` line 62; `PhaseWireCodec.cs` line 350).
- The worker knows only the roles `subject` and `witness` (`ConsumerProcessingOptions.cs` line 31), and the verifier rejects any other role as `consumer_artifact_invalid` (`ConsumerArtifactCodec.cs` line 98). No row records a message consumed without processing.
- A fatal consume error ends the worker with `Close`, no receipt and exit 1 (`ConsumerProcessingWorker.cs` lines 56, 99 to 105, 135 to 151, 184 to 187, 244), which ADR-022 makes an invalid repeat. The smoke shows that this is exactly what the first instance does on Event Hubs (control action 7578645464).
- The workflow's overlap runs only beside a stop: `overlap_prepare` reads the first pod from the stop record (`consumer_repeat.py` line 765) and `overlap_schedule` anchors on it (lines 772 to 774). The verifier's plan validation rejects an overlap without a shutdown mode (`ConsumerVerificationPlan.cs` lines 47 to 49).
- Readiness admits exactly two members (`consumer_repeat.py` lines 1486 to 1493), and the start check exactly two snapshot members (`ConsumerJudgement.cs` `ValidStart`, line 178).

Authority, in creation order (catch-up of #846 with parent #794 on 2026-12-10 for this revision: `python3 scripts/issue-context.py catchup --issue 846 --role planning`, exit 0, `complete` true, 38 comments listed; `python3 scripts/decision-log.py --issue 846 --issue 794`, exit 0):
- The issue body of #846: split entry 4 of #794 (C14: zombie role, overlap reuse from C07, fenced ending, fencing smoke, rehearsal, verifier, scenario and expected outcome); the C0 and C1 questions; reuse of the C07 overlap; "Where C14 changes a mutation target, the plan states how the target is sized with margin and how it fits that limit, and raises any choice for Hari"; the item adds itself to the rehearsal runner, `REHEARSAL_GATED` and the rehearsal workflow's input before its first dispatch, and each Azure dispatch waits for a passing rehearsal of the dispatched `main` commit (#736); the `Repeat timeline:` field; the expected outcome, hypotheses, decision rules, verdict, every dispatch and every protected-path merge are Hari's.
- #794 [decision 7460439937](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/794#issuecomment-7460439937), adopting the standing decision [#499 7234963031](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/499#issuecomment-7234963031), all four points. Point 3 sends to Hari "scope, money and dispatches not already decided, expected outcomes and verdicts, gate meaning, thresholds and the test set, job capacities and time limits, new NuGet packages, workflow changes beyond those already decided".
- #794 [decision 7461393530](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/794#issuecomment-7461393530): point 1 (order C02, C07, C14), point 5 (the smoke before this plan is approved), point 6 (rehearsal entry before the first dispatch), point 7 (the narrowing: K-24's consequence tested, K-08's cause and KIP-848 fencing not tested).
- #794 [decision 7461431864](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/794#issuecomment-7461431864): the #794 `ready-for-agent` label is the label point 1 of the standing decision reads for every child.
- #794 [decision 7547814561](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/794#issuecomment-7547814561): split entry 4 starts; the order C02, C07, C14 for dispatch and verdicts holds.
- #846 [decision 7547824082](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7547824082): adopts the four #794 decisions above; "The decisions on #806 and #810 are not adopted: the 2650 s ceiling, the re-cut allowances and the C07 sizing targets, among others. The plan states which of them it needs, as an open question for Hari."
- #846 [approval 7560970533](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7560970533), [decision 7565757519](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7565757519) and [approval 7566728147](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7566728147): the smoke plan and its revisions. They bind the smoke, not this plan, except that the smoke plan's section 12 names this plan as deferred work and its section 3.9 states what the smoke result changes.
- #846 [decision 7577319752](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7577319752): the one smoke dispatch, used ([control action 7577375808](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7577375808)).
- #846 control actions [7578645464](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7578645464) (the smoke result; smoke plan 3.9's first case) and [7578652940](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7578652940) (this planning session). Neither carries an engineering-choice, check-cap or plan-approval line, so neither is authority; both are evidence.
- #846 [decision 7580778876](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7580778876): Hari's answers to revision 2's open questions Q1 to Q9 and to the two design findings of [check 7579379822](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7579379822), and adoption of P2-1 to P2-5 "as the handoff lists them" ([handoff 7579398411](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7579398411), linked and adopted for those points only). It approves no plan and dispatches nothing. [Control action 7581968490](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7581968490) starts this session; it carries no authority line, so it is evidence.
- #846 [approval 7583272575](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7583272575): Hari approved revision 3, its five pull requests, the expected outcome of 3B.1 and the dispatches of Q7, with option (a) for the sizing run's decision form; thumbs-up required.
- #846 [decision 7594930508](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7594930508): amends 3C.4 for `fenced-receipt.json` in the archive, in pull request 868 (merged). Not changed by revision 4.
- #846 [decision 7599444627](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7599444627): point 1, no further local count of `C14Judgement.cs` mutants, and the estimate of handoff 7597401392 taken as the M2 stop; point 2, Q5 route (B) replaces route (A) of decision 7580778876 point 9; point 3, `c14-verifier` pauses on `claude/846-c14-verifier-wip` at `2cafb7fc`, and after the companion item merges this plan gets a revision of 3D.6 and 3D.7 with a fresh check and Hari's approval. Revision 4 is that revision.
- #846 [control action 7612333404](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7612333404): the companion item merged and its acceptance passed; it starts this planning session. It carries no authority line, so it is evidence. Issue 875's plan and [approval 7602307731](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/875#issuecomment-7602307731) are on another issue and no decision here adopts them, so they are evidence; the code they produced is on `main`.
- #846 [decision 7612689430](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7612689430): Q10 and Q12 accepted; Q11 not answered, to be restated and returned to Hari; not an approval; a revision fixes the two findings of check 7612680898 and gets a fresh check. Catch-up refresh for revision 5, 2026-12-11: `python3 scripts/issue-context.py refresh`, exit 0, `complete` true (changes: this decision, the check, the plan comment edit, and a trailing-newline edit of the issue body).
- #846 [approval 7613840328](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7613840328) (thumbs-up from `haripraghash`, reported by `scripts/decision-log.py`): Hari approved revision 5 at `a33296e0acab743e062c1542c97823443ee36db4`, Q11 option (A), and the remaining pull requests `c14-verifier` and `c14-rehearsal` with the Q7 dispatches.
- #846 [decision 7617624743](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7617624743): `c14-verifier` may add one `COMPANION2_PATH` patch to `test_c5_campaign.py` and `test_c5_companion_artifacts.py` (2.4 item 8).
- #846 [decision 7627134722](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7627134722): point 1, J3 checks a C14 block's shape against the run's configuration through `JudgeHandler.cs` and a configuration parameter of `ReadBlock` (3D.3, 2.4 item 3); point 2, two doc-comment changes in `VerifierHostOptions.cs` (2.4 item 9); point 3, one patch line in `SecondCompanionDownloadTests`; point 4, the sizing dispatch may run while exactly seven named `ConsumerTargetBridgeTests` fail, all of which must pass after M6 and before merge.
- #846 [decision 7628830597](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7628830597): the J3 shape check lives in `ConsumerPhaseEvidence.cs`, so `Parchwell.ArchitectureTests` passes unchanged (3D.6 M1; 3D.3); layout and pins are redone by script; a third comprehensive cold review was approved.
- #846 [decision 7645346927](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7645346927): point 1, an instance holds nothing from its fenced receipt time in `fence_takeover` (3D.3; V4 (x)); point 2, three pre-pin assertions switch on at M6 and must pass before merge.
- #846 [decision 7646949605](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7646949605): one focused round for boundary tests; a P0 or P1 stops the session.
- #846 [decision 7647236126](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7647236126): point 1, a C14 C1 subject instance with a fatal consumer-error row and no fenced receipt is invalid (3D.4; the implementing session chose `consumer_fenced_receipt_invalid`, [handoff 7649254803](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7649254803)); point 2, the additive bridge stays until M6; point 3, the nine assertions that G2 reports as removed are restored or replaced and tabled on the pull request.
- #846 [decision 7649275974](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7649275974): round 9 for one witness test; the possible worker defect is issue 886, settled before any C14 `scenario.yml` dispatch and not blocking the sizing dispatch.
- #846 [decision 7649307020](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7649307020): this revision. Point 1, round 9 finishes, and the M5 sizing dispatch waits for point 4; point 2, the audit (3D.8); point 3, one revision and one fresh check beyond the check cap, approved by Hari with the thumbs-up; point 4, one `implement-plan` session applies revision 6 to pull request 883 with one review (3D.9), then posts the M4 handoff; point 5, issue 886 stays separate, and the audit names any other worker-side gap as a candidate for it or a new issue (3D.8 "Worker-side"); point 6, evidence to issue 881 (done by the control session, [control action 7649311425](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7649311425), evidence, not authority).
- #846 [approval 7649666009](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7649666009) (thumbs-up from `haripraghash`, reported by `scripts/decision-log.py`): Hari approved revision 7 at `45e59cd1`, Q13 option (A), Q14 option (A), 3D.9 with one comprehensive cold review, and the remaining pull request `c14-rehearsal` with the Q7 dispatches.
- #846 [decision 7650373851](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7650373851), amended by [decision 7650687306](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7650687306): the plain `## Decision` for the M5 sizing run and its conditions (a) to (d). [Decision 7650585225](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7650585225): the P1 and P2 fixes of the 3D.9 review and one focused round.
- #846 [decision 7652305904](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7652305904): point 1, the cohort inventory pins and a local check that fails when a cohort inventory pin does not match its source (the implementing session put it in `test_c5_cohort_source_pins.py`, [handoff 7652908108](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7652908108)); point 2, one focused review; point 3, one more sizing run, used as [run 48983120817](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/48983120817) at `a308ae13` ([control action 7652918389](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7652918389), evidence), which succeeded ([control action 7653537732](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7653537732), evidence).
- #846 [decision 7652315005](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7652315005): point 1, up to 3 more focused cold-review rounds per pull request for fixes of findings, without a new decision each; point 3, up to 2 more sizing runs under the same conditions; point 4, plan approvals, Hari-only merges, `scenario.yml` dispatches, verdicts and issue 886 stay with Hari.
- #846 [decision 7654868604](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7654868604): this revision. Point 1, route (a) of [handoff 7654831462](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7654831462) (linked and adopted for its four gaps only): revision 8 amends 3D.7, and only what it needs elsewhere, so `c14-verifier` may change `c5_runtime.py` rules for exactly those four gaps and the test fallout of that handoff's item 5, and no other scope; point 2, how each change is tested, how `qualified` is shown before the merge, commit `2aa82ec3` as the starting M6 work, and the five shards above 1400 s recorded as a finding; point 3, one fresh plan check, and approval by Hari; point 4, the artifacts of run 48983120817 expire 2026-12-13T14:34Z, and a re-derivation after that needs a new sizing run under decision 7652315005 point 3.
Catch-up for revision 8: `python3 scripts/issue-context.py catchup --issue 846 --role planning --parent 794`, 2026-12-12, exit 0, `complete` true; 100 comments on #846 read by REST (`per_page=100`, pages 1 and 2); `python3 scripts/decision-log.py --issue 846`, exit 0, 26 entries, the newest decision 7654868604; [control action 7654873288](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7654873288) starts this session and carries no authority line. The only `## Control action` on #846 that carries an engineering-choice, check-cap or plan-approval line is 7566263241, a check-cap extension of the smoke plan (read by script).
Catch-up for revision 6: `python3 scripts/issue-context.py catchup --issue 846 --role planning`, 2026-12-12, exit 0, `complete` true; 80 comments on #846 read by REST (`per_page=100`, pages 1 and 2); `python3 scripts/decision-log.py --issue 846 --issue 794`, exit 0, 26 entries; control action 7649311425 starts this session; refreshed before the push (`python3 scripts/issue-context.py refresh`, exit 0, `complete` true): one new comment, [handoff 7649457202](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7649457202) (round 9 clean; pull request 883 pushed at `84b8ac63`; cold-review budget comprehensive 3 of 3, focused 6), evidence, not authority; the issue body is unchanged. No `## Control action` comment on #846 after revision 5 carries an engineering-choice, check-cap or plan-approval line (read by script).
Catch-up for revision 4: `python3 scripts/issue-context.py catchup --issue 846 --role planning`, 2026-12-11, exit 0, `complete` true, 58 comments listed across #846 and its linked items; `python3 scripts/decision-log.py --issue 846 --issue 794`, exit 0, 16 entries, approval 7583272575 with Hari's thumbs-up.
- docs/adr/ADR-022.md: the decision (lines 16 to 62), Amendment 1 (lines 64 to 105: "Subject instances", "Members", "Static membership", "Consumer errors", "Rebalance count", "Configuration fidelity") and Amendment 2 (lines 107 to 146: "Group settings" (in C14 the witness keeps the baseline), "Overlap", "Zombie", "Zombie class", "Fenced ending", "Members", "Configuration fidelity", "Invalid run" and the consequences at lines 143 and 144). docs/blueprint.md section 12: the C14 row (line 647) and its fold note (line 754).
- #794 decisions [7461409221](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/794#issuecomment-7461409221), [7461519041](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/794#issuecomment-7461519041) and [7465075226](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/794#issuecomment-7465075226) are not adopted on #846; context only.

Evidence, not authority: [proposal revision 1](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/794#issuecomment-7460519809) (C14 rows); the smoke result (section 7, D2); the C07 plan.

Approval route. This plan is reserved to Hari (docs/agents/factory-control.md "Plan approval"): it adds an `expected.yaml`, changes `Parchwell.Verifier*/`, workflows under `/.*/`, `*.csproj` files and `/scripts/` paths, and names runs of `scenario.yml`. Section 11 holds no open question, the plan carries an expected outcome, which point 3 of the standing decision keeps with Hari, and decision 7654868604 point 3 and decision 7652315005 point 4 send this revision's approval to Hari, so point 1 of the standing decision does not approve it by the label. An approval of this revision names the dispatches of Q7, including a `scenario.yml` run, so it needs Hari's thumbs-up (docs/agents/factory.md "Item lifecycle" step 3).

## 1a. Plan template

```
Item: C14 Zombie consumer sharing a group.id
Hypothesis: 3B.1, as Hari decided it (Q1): H1 a zombie with the same group.id takes partitions and the application never processes the messages it consumes (C0); H2 no application member records a consumer error while it does (C0; never contradicted, inconclusive on any such error); H3 Event Hubs fences the existing subject instance with error code 82 and not the newcomer (C1); H4 the witness gives up no partition when the duplicate instance joins (C1).
Decision rules: 3B.1, written into scenarios/C14/expected.yaml.
Configurations: C0 every member at the baseline, dynamic membership, plus the zombie; C1 static membership (c14-subject, c14-witness), subject session.timeout.ms 120000, two subject instances overlapping (Q2).
Fault injected: C0 a zombie member Job started with the others; C1 a second subject Job with the same group.instance.id, applied 60 s after the start line while the first runs.
Measures: counts (with committed_never_processed excluding the zombie class), partition_events (Q14), zombie, member_errors, fenced, fence_takeover, witness_revoked (3D.3).
Repeats: 5 per configuration.
Repeat timeline: below.
Harness changes needed: the zombie role and fenced ending (3A), the chart modes (3A.5), the no-stop overlap and three-member readiness (3C), the verifier's zombie class, fenced receipt and keys (3D), the scenario rehearsal (3E).
Enforced checks: no new check beyond the extensions of sections 3A and 3D; two new reasons implement ADR-022 Amendment 2 "Invalid run": consumer_zombie_invalid and consumer_fenced_receipt_invalid (3D.4).
Expected outcome file: scenarios/C14/expected.yaml (approved with this plan; Q1)
```

Repeat timeline. Times are from the subject's apply unless stated. Bounds are configured caps, not measurements; every policy value is one Hari decided under Q2 or Q3 (decision 7580778876 points 6 and 7).

C0:
- S1, S2, S2z: render (bound 120 s) and apply (bound 60 s) the subject, the witness and then the zombie (`consumer_repeat.py` lines 462 to 465, with the zombie added to the member tuple for C14 C0; 3C.2 Z1). Each member's 360000 ms window starts at its own `Subscribe` (3A.1).
- S3: readiness polls every 5 s, capped at 300 s from the zombie apply (the anchor moves from the witness apply to the last member apply, 3C.2 Z2), until three members are registered, each last `partition_event` row is `assigned`, the three sets are pairwise disjoint and their union is 0 to 31.
- S4: the start line (Job deadline 150 s). The start snapshot holds all three members ("Zombie": the zombie "takes part in Start order").
- S5: the load generator offers 4 messages per second for 150 s (`scenarios/profiles/c01-consumer.yaml`, 600 messages; 200 ms processing per message, so one member processes at most 5 per second). With 32 partitions shared by three members, each partition gets about 19 messages and the zombie's share is about a third (arithmetic from the profile; the share follows the assignor, inference).
- S6, S7, S7z: wait for each member's window end (remaining of 1800 s from its apply, plus the 90 s margin), collect, delete. Each member ends with its completion receipt.
- S8: verify (Job deadline 750 s), completion deadline 30000 ms. Every partition's committed frontier must reach E[p] (ADR-022 "Completion"). The zombie stores the offset of each message it consumes and auto commit is on (`BaselineSettingsCatalog.cs` lines 179 and 183), so its partitions' frontiers advance with no processing (inference from the commit path; the verifier's commit agreement reads every member's commit rows, `ConsumerJudgement.cs` line 104).

C1:
- S1, S2: render and apply the first subject instance, then the witness. Each member's 360000 ms window starts at its own `Subscribe`.
- S3: readiness, as today for two members, capped at 300 s from the witness apply.
- S3a: read the first instance's one running pod (bound 30 s, `running_pod`, lines 577 to 593) and render the overlap Job to its own file (C07 plan 3C.2 O1). No pod watch and no log stream start, because no pod is deleted (3C.2 V1).
- S4: the start line. `start_line_returned_at` is the runner time when S4 returns.
- S4o: at `start_line_returned_at` + 60 s, read the first instance's pod (bound 30 s) and, when it still runs, apply the overlap Job (bound 60 s), on its own thread while S5 runs (C07 plan 3C.2 O3). In the smoke the first instance's fatal `consume` row (code 82) is 4.133 to 4.384 s after the overlap apply (row `event_utc` on the pod clock against `overlap_applied_at` on the runner clock), and the overlap instance's `assigned` row holding the first instance's partitions 0 to 15 is 2.033 to 2.521 s before that fatal row (computed by script from artifact 16375373477, section 7); idle, so under load this is inference.
- S5: the load as in C0, 150 s. S4o falls inside it when the load starts within 90 s of the start line (inference, as C07 plan S5).
- Fence: the fenced instance appends its fatal consumer-error row, disposes its consumer without `Close`, writes its fenced receipt and exits 0 (3A.4 F1 to F5). The other instance continues until its window ends.
- S6: wait for the first instance (remaining of 1800 s from its apply, plus 90 s), collect, delete. S6o: wait for the overlap instance, anchored to its own apply (C07 plan 3C.2 O6), collect under its own Job name, delete and confirm. S7: the witness.
- S8: verify, as C0. The overlap instance subscribes about 60 s after the start line and its window covers the drain of the load (inference: the load ends 150 s after it starts and 600 messages at two members' 10 per second at most drain in about 60 s more).

Configured worst case of one repeat: `worst_case_seconds('C14')` is computed by the implementer from the formula at `consumer_repeat.py` lines 153 to 221 with the C14 steps of 3C.2 Z5. This plan bounds it by the reserve Hari decided, 6600 s (Q3); WHEN the computed value exceeds that reserve, THEN the implementer stops (section 13).

## 2. Scope

An ordered set of five pull requests under docs/agents/factory.md "Item lifecycle" step 3 "Split by scope". Each merges green on its own and is built only after the one before it has merged. Merge order: `c14-member`, `c14-scenario`, `c14-workflow`, `c14-verifier`, `c14-rehearsal`, as for C07, because the rehearsal runs the verifier. Each touches a protected path, so Hari merges each.

Predecessors: #802 and the five C07 pull requests, all merged (issue body; checked on `main` at the base commit: `scenarios/C07/expected.yaml` exists and `OVERLAP_SCENARIOS` holds C07).

### 2.1 Pull request 1: `c14-member`

1. `scenarios/C14/scenario.yaml` (new; 3A.1 byte for byte).
2. `src/Parchwell.Scenarios/Loading/ConsumerProcessingDefinitionReader.cs` and `src/Parchwell.Scenarios/Contracts/ScenarioContracts.cs` (3A.3).
3. `src/Parchwell.Enrichment/ConsumerProcessing/`: `ConsumerProcessingOptions.cs`, `ScenarioConsumerProcessingPlanSource.cs`, `ConsumerProcessingPlan.cs` (the `GroupInstanceId` and zombie fields only), `ConsumerProcessingWorker.cs`, `ConsumerRecordCodec.cs`, `IConsumerRecordStore.cs` and `BlobConsumerRecordStore.cs` (3A.4).
4. `src/Parchwell.Enrichment/Parchwell.Enrichment.csproj`: one `Content` line for `scenarios/C14/scenario.yaml`, in the form of line 17. No new profile file: C14 uses `profiles/c01-consumer.yaml`, already packaged (line 20).
5. `charts/parchwell/templates/_consumer.tpl`, `charts/parchwell/templates/jobs.yaml`, `charts/parchwell/values.schema.json`, `charts/parchwell/tests/test_consumer_chart.py` (3A.5).
6. Tests: `tests/Parchwell.Scenarios.Tests/` (one new file `C14ConsumerProcessingDefinitionTests.cs`, and existing consumer definition tests under the fixture rule of section 5); `tests/Parchwell.Enrichment.Tests/ConsumerProcessing/` (`ConsumerProcessingWorkerTests.cs`, and new files `ZombieMemberTests.cs` and `FencedEndingTests.cs`); `tests/Parchwell.Enrichment.Tests/ConsumerProcessing/ConsumerTestHarness.cs` and `tests/Parchwell.Enrichment.Tests/ConsumerProcessing/Component/ConsumerProcessingComponentTests.cs` (the new `IConsumerRecordStore` method only); `tests/Parchwell.Enrichment.Tests/Rehearsal/FileConsumerRecordStore.cs` (writes `fenced-receipt.json` with create-only semantics, as it writes `completion.json`); `tests/Parchwell.ArchitectureTests/DeploymentContracts/EnrichmentScenarioPackagingTests.cs` and `ChartContractTests.cs`.
7. `docs/operations/scenario-contract.md` and `docs/operations/chart-contract.md` (3A.6).
8. `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`, only by what `renew` writes (3A.7).

### 2.2 Pull request 2: `c14-scenario`

1. `scenarios/C14/expected.yaml` (new, protected; 3B.1 byte for byte, compared by A2).
2. `src/Parchwell.LoadGen/Run/Input/LoadGenHostOptions.cs` (admission line 67 and its summary comment, line 61) and `src/Parchwell.LoadGen/Parchwell.LoadGen.csproj` (one `Content` line for `scenarios/C14/scenario.yaml`).
3. `tests/Parchwell.LoadGen.Tests/Host/C03AdmissionTests.cs`: the C14 cases of 6.2.
4. `docs/operations/consumer-workflow.md` line 1: one sentence appended: "C14 has its scenario and load generator input; its workflow admission, verifier and rehearsal come with pull requests 3 to 5 of the C14 split."
5. `c5-runtime-qualification.json`, only by what `renew` writes (3A.7).

### 2.3 Pull request 3: `c14-workflow`

1. `.github/workflows/scenario.yml` (protected; hard safety rule 8), only at the places 3C.1 gives (Q4).
2. `infra/scripts/lifecycle/check-offline.sh` (the pinned options list, line 82).
3. `infra/scripts/phase/phase.py`: `SCENARIOS`, `CONSUMER_SCENARIOS`, the overlap values of the verify Job (line 734) and its failure tuple (line 747), and the `REHEARSAL_GATED` comment (line 1830). `REHEARSAL_GATED` (line 1831) already holds C14 and does not change.
4. `infra/scripts/phase/consumer_repeat.py` (3C.2).
5. `infra/scripts/phase/archive.py` and `infra/scripts/phase/archive_pack.py` (3C.4).
6. Tests: `infra/scripts/phase/tests/test_workflow.py`, `test_phase.py`, `test_consumer_repeat.py` (a C14 test class, the C14 budget pins and the readiness cases of 6.3), `test_archive_consumer.py`, `test_archive_config.py`, `test_archive_pack.py`, and any test that pins a list this pull request extends, under the fixture rule.
7. `docs/operations/consumer-workflow.md` (C14 in each list; the zombie and no-stop overlap steps in "Order of one repeat"; the `c14_overlap_start` keys; the budget line) and `docs/operations/archive-smoke.md` (one C14 paragraph in the C07 paragraph's form); `docs/operations/rehearsal.md` one sentence: "From pull request 3 of the C14 split, `scenario.yml` offers C14 and the existing C14 gate applies to it; until pull request 5 merges, a `Rehearsal C14` run rehearses the fencing smoke, not the scenario."

### 2.4 Pull request 4: `c14-verifier`

1. `src/Parchwell.Verifier/Common/Consumer/`: `ConsumerVerificationPlan.cs` (admission, plan fields, validation), `ScenarioConsumerVerificationPlanSource.cs`, `ConsumerArtifactCodec.cs`, `ConsumerArtifactReader.cs`, `ConsumerArtifacts.cs` (3D.1, 3D.2).
2. `src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/ConsumerJudgement.cs` and one new file `src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/C14Judgement.cs` (3D.3, 3D.4; 3D.6 M1). `ConsumerRepeatExtension.cs` does not change.
3. `src/Parchwell.Verifier/Judge/ConsumerPhaseEvidence.cs` (predicate, key array, reason array and validator, placed after `OverlapNames` and `OverlapReasonNames`, as C07 placed its own after `HeartbeatNames`); `src/Parchwell.Verifier/Common/Phase/PhaseWireCodec.cs` (admission, line 350); `src/Parchwell.Verifier/VerifierHostOptionsValidator.cs` (admission messages and the overlap options for C14 C1); `src/Parchwell.Verifier/Judge/JudgeHandler.cs` (passes `options.ConfigurationId` to `ReadBlock`, 3D.3; [decision 7627134722](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7627134722) point 1).
4. `src/Parchwell.Verifier/Parchwell.Verifier.csproj`: one `Content` line for `scenarios/C14/scenario.yaml`.
5. Tests under `tests/Parchwell.Verifier.Tests/`: new files `Consumer/ConsumerZombieJudgementTests.cs`, `Consumer/ConsumerFencedJudgementTests.cs` and `Consumer/C14ArtifactCodecTests.cs`; C14 cases in `Consumer/PhaseWireConsumerTests.cs`, `Consumer/HostOptionsTests.cs`, `Consumer/ScenarioRebalanceVerificationPlanSourceTests.cs`, `Judge/ConsumerPhaseJudgeTests.cs`, `Host/ConsumerJudgeOptionsTests.cs`.
6. `docs/operations/verifier-contract.md` (3D.5).
7. Mutation files, only as 3D.6 and 3D.7 set: `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py`, `test_c5_runtime.py`, `c5-runtime-qualification.json`, `c5_workflow.py`, `test_c5_workflow.py`, `stryker-c5-config.json` (the `mutate` list gains the new file, 3D.6 M1), `c5-sizing-rows.json` (only in the source commit of the sizing dispatch, removed in the commit after it); one new file `.github/workflows/verifier-c5-mutation-companion2.yml` (protected; its only trigger `workflow_dispatch`, AGENTS.md hard safety rule 8), in exactly the form 3D.6 M2 sets; `scripts/run-mutation-tests.py` (`SLOW_FIRST`, ordering of new checker test classes only); `docs/operations/verifier-mutation.md` (one section, "C14 measurement of the consumer targets", and the current limit paragraph, line 70, gains one sentence naming the second companion and its row count) and `docs/operations/verifier-c5-sizing.md` ("Current campaign" names the C14 campaign; the C07 paragraph moves under the earlier runs). Revision 8: `c5_runtime.py` and `test_c5_runtime.py` change for 3D.7 K9 to K13 only, and `c5-runtime-qualification.json` gains the assessments that `renew` writes under K12; `tests/Parchwell.Verifier.Tests/Mutation/test_c5_cohort_source_pins.py` changes only as decision 7652305904 point 1 already allows (handoff 7652908108).
8. `tests/Parchwell.Verifier.Tests/Mutation/test_c5_campaign.py` and `test_c5_companion_artifacts.py`: only the `c5_campaign.COMPANION2_PATH` patch in the `setUp` of each failing class, or one shared fixture helper, that [decision 7617624743](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7617624743) allows, and the one patch line in `SecondCompanionDownloadTests` that decision 7627134722 point 3 accepts; no other line of either file.
9. `src/Parchwell.Verifier/VerifierHostOptions.cs`: only the two doc-comment changes ("C07 and C14 C1") of decision 7627134722 point 2.

### 2.5 Pull request 5: `c14-rehearsal`

1. `infra/scripts/phase/rehearsal.py` (3E.2).
2. `infra/scripts/phase/tests/test_rehearsal.py` (3E.2; the smoke tests replaced under section 5's fixture rule, item 3).
3. `docs/operations/rehearsal.md` (3E.3) and `docs/operations/c14-fencing-smoke.md` (one paragraph, 3E.3).

`.github/workflows/scenario-rehearsal.yml` does not change: its options already hold C14 (lines 11 to 18).

Paths that must not change in any of the five: `infra/persistent/`, `infra/ephemeral/`, `infra/cluster/`, `results/`, every `expected.yaml` other than `scenarios/C14/expected.yaml`, every `scenario.yaml` other than `scenarios/C14/scenario.yaml`, every file under `scenarios/profiles/`, `src/Parchwell.Kafka/` (no override entry changes: `session.timeout.ms` is already set by C06 and C04 through the same entry, `KafkaScenarioOverrideSetting.cs` line 154, and `group.instance.id` reaches members only through the static-membership declaration, docs/operations/scenario-contract.md line 149), `FrozenInventory.cs`, `docs/blueprint.md`, `docs/adr/`, `src/Parchwell.Verifier/VerifyRun/Consumer/ConsumerRepeatExtension.cs`, `.github/workflows/c14-fencing-smoke.yml`, `infra/scripts/phase/c14_fencing_smoke.py` and its tests, every workflow under `.github/workflows/` other than `scenario.yml` (in `c14-workflow`) and the new `verifier-c5-mutation-companion2.yml` (in `c14-verifier`), so `verifier-c5-mutation.yml`, `verifier-c5-mutation-companion.yml` and `verifier-c5-sizing.yml` do not change; `tests/Parchwell.Verifier.Tests/Mutation/c5_campaign.py`, `c5_companion_artifacts.py` and `c5_sizing_rows.py`; `AGENTS.md` and `CLAUDE.md`. `src/Parchwell.Enrichment/`, `src/Parchwell.Scenarios/` and `charts/` change only in `c14-member`; `src/Parchwell.LoadGen/` only in `c14-scenario`; `src/Parchwell.Verifier*/` only in `c14-verifier`; `infra/scripts/phase/rehearsal.py` only in `c14-rehearsal`. The C06 C1 overlap admission of the smoke (`ConsumerProcessingOptions.cs` line 29; `values.schema.json` lines 1246 to 1253) stays (Q6).

## 3. External contracts

### 3A. `c14-member`

#### 3A.1 Exact content of `scenarios/C14/scenario.yaml`

The values are Q2's recommendation, which Hari adopted (decision 7580778876 point 6: "as 3A.1, with subject `session.timeout.ms` 120000 in C1"); the implementer commits the file byte for byte.

```yaml
schema_version: 1
id: C14
baseline: Parchwell.Kafka
roles:
  - LoadGenProducer
  - EnrichmentConsumer
  - VerifierConsumer
profile: profiles/c01-consumer.yaml

configurations:
  C0: {}
  C1:
    EnrichmentConsumer:
      session.timeout.ms: 120000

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
  window_ms: 360000
  completion_deadline_ms: 30000
  configurations:
    C0:
      zombie: true
    C1:
      overlap: {after_start_line_ms: 60000}
      subject_instances: 2
      static_membership: {subject: c14-subject, witness: c14-witness}
```

Why these values (each proposed under Q2 and adopted):
- C0 names no setting: the question is about a zombie under the defaults, and ADR-022 Amendment 2 "Zombie" gives the zombie the baseline. Membership is dynamic, so no member sets `group.instance.id` (Amendment 1 "Static membership").
- C1's static membership and subject `session.timeout.ms` 120000 copy the smoke's shape (scenario C06 C1, `scenarios/C06/scenario.yaml` lines 13 to 15 and 45 to 48) with C14's own instance IDs, so the smoke's result transfers with one difference fewer (D2). The witness keeps the baseline settings (Amendment 2 "Group settings") with its own `group.instance.id` (Amendment 1 "Static membership"). The alternative is the baseline 30000 for the subject too; the smoke's fatal rows were 4.133 to 4.384 s after the overlap apply, below either value.
- No `debug` contexts: the C04 witness log was truncated at 1048576 bytes in 9 of 10 repeats (C07 plan 3A.1), and the fenced receipt, not a log line, carries the evidence.
- The profile `c01-consumer` (4 per second for 150 s, 200 ms processing) is already packaged in every image that reads scenarios (`Parchwell.Enrichment.csproj` line 20), and 600 messages keep each member's appends far below 50,000 per blob (ADR-022 "Durability").
- `window_ms` 360000 is the loader's default (`ConsumerProcessingDefinitionReader.cs` line 10), as C06 uses: the load ends about 150 s after the start line, and S4o is at 60 s.
- J = 60000 ms: after the start line, so the start snapshot holds the first instance only, and within the load.

#### 3A.2 Override policy

No change. `("C14", "C1") => ["EnrichmentConsumer:session.timeout.ms=120000"]` is added to `ExpectedOverrides` (3A.3); the resolver accepts the value through the existing entry (`KafkaScenarioOverrideSetting.cs` line 154: range 1 to 3600000), as for C06 and C04.

#### 3A.3 Loader

`ConsumerProcessingDefinitionReader.cs`:
- C14 is its own item kind (`isZombieItem = definition.Id == "C14"`, included in `declares`, line 39), read by a new `ReadZombieEntry`. C0 has exactly the key `zombie`, the plain scalar `true`. C1 has exactly the keys `overlap` (a map with exactly `after_start_line_ms`, the plain scalar 60000), `subject_instances` (the plain scalar 2) and `static_membership` (a map with exactly `subject` `c14-subject` and `witness` `c14-witness`). A missing or extra key gives `consumer_processing_shape`; another literal gives `consumer_processing_literal`, at the path of the key, as for the other entries. C1 has no `stop` and no `debug`.
- The window literal for C14 is 360000 (the default arm of line 63); the deadline 30000.
- `ExpectedOverrides` gains `("C14", "C1") => ["EnrichmentConsumer:session.timeout.ms=120000"]`; C14 C0 falls to `_ => []`.
- `EveryMemberSettings` stays false for C14 (line 134).
- `ConsumerProcessingDefinition` gains `Zombies`, an `init` set (or dictionary to `true`) of the configuration IDs that name a zombie, holding `C0` for C14 and empty for every other item; `Overlaps`, `SubjectInstances` and `StaticMemberships` hold C14 C1's entries. Doc comments (`ScenarioContracts.cs` lines 153 to 176) name C14 where they list the items that fill each dictionary.

#### 3A.4 Worker

Admission and identity:
- `ConsumerProcessingOptions.cs` line 30 and `ScenarioConsumerProcessingPlanSource.cs` line 26 admit C14. `RecordsConsumerErrors` (line 49) is true for C14.
- `Role` accepts `zombie` only for scenario C14, phase C0; the Job name for it is `{RunId}-c0-r{n}-consumer-zombie`, by the existing rule `...-consumer-{Role}` (line 26). Every other role check is unchanged.
- The overlap Job name (line 29) is admitted for C14 C1 as for C07: `(ScenarioId == "C07" || ScenarioId == "C14" && Phase == "C1" || ScenarioId == "C06" && Phase == "C1") && Role == "subject" && ...`.
- `ScenarioConsumerProcessingPlanSource`: `GroupInstanceId` is the subject's value for role `subject`, the witness's for role `witness`, and null for role `zombie` in every case (today lines 50 to 52 give any non-subject role the witness value). A zombie's settings are the baseline (the empty replacement branch, lines 54 to 56). The plan carries `Zombie = true` for role `zombie` and `FencedEnding = true` for role `subject` in C14 C1, both false otherwise.

Zombie (ADR-022 Amendment 2 "Zombie"):
- Z1. WHEN the plan's `Zombie` is true, THEN for each message `Consume` returns, the worker appends one `zombie_consumed` row, then stores that message's offset (`StoreOffset`, as line 292 does, with the same `Local_State` catch), and does no processing: no delay, no `processed` row, no slow or kill logic.
- Z2. The `zombie_consumed` row has exactly the keys `schema_version` (1), `kind` (`"zombie_consumed"`), `instance_id`, `row_sequence`, `partition`, `offset` and `event_utc` (the time the row is built, the form of the other rows' times), in that order as the codec writes the other rows.
- Z3. The zombie writes `partition_event`, `commit` and `consumer_error` rows as every member does, and ends at its window end with its completion receipt, whose `messages_processed` is 0. A zombie in which `RecordsConsumerErrors` is false is not reachable (C14 sets it).

Fenced ending (ADR-022 Amendment 2 "Fenced ending"):
- F1. WHEN the plan's `FencedEnding` is true and `Consume` raises a `ConsumeException` whose `Error.IsFatal` is true, THEN the worker appends its `consumer_error` row with source `consume` (as line 243 does) and does not rethrow; it ends its consume loop.
- F2. WHEN `FencedEnding` is true and the error handler receives an `Error` whose `IsFatal` is true, THEN the worker appends its `consumer_error` row with source `error_handler` (as line 63 does) and marks the instance fenced. After each `Poll` returns, a fenced instance ends its consume loop without processing the message `Poll` returned, if any, and writes no row for it.
- F3. The first fatal row (by row sequence) is the fatal error of the receipt: its `error_code`, `reason` and `event_utc`.
- F4. A fenced instance disposes its consumer without calling `Close` (S57: "the application should simply destroy the consumer instance"), closes its record so no later callback appends, and writes its fenced receipt as its last action. It writes no completion receipt.
- F5. The fenced receipt is the blob `fenced-receipt.json` in the member's record prefix, written with `IfNoneMatch=*` as the other receipts are (`BlobConsumerRecordStore.cs` lines 67 to 75). It has exactly the keys of the completion receipt (`ConsumerRecordCodec.cs` lines 379 to 387) with `kind` `"consumer_fenced_receipt"` and without `closed_utc`, plus `error_code` (integer), `error_reason` (string, at most 1024 UTF-16 units, cut as the `consumer_error` row cuts it), `fatal_utc` (the `event_utc` of F3) and `receipt_written_utc`. `messages_processed` is the count of the instance's `processed` rows; `rows` and `record_blobs` as in the completion receipt.
- F6. After a written fenced receipt the worker returns 0 (a fenced receipt "stands where ADR-020 reads a completion receipt for worker success"). If the receipt cannot be written, the failure is `consumer_fenced_receipt_failed` and the worker returns 1 with the existing failure line.
- F7. WHEN `FencedEnding` is false, THEN every fatal error keeps today's path (lines 99 to 105, 135 to 151, 244). A fatal error before `Subscribe` returns keeps today's path too.

`IConsumerRecordStore` gains one method for the fenced receipt; `ConsumerRecordCodec` gains `ZombieConsumed` and `FencedReceipt`.

#### 3A.5 Chart

- One new consumer mode, `consumer-zombie`, admitted only for scenario C14, configuration C0: `jobs.yaml` line 7's mode list; the schema's runtime mode enum (`values.schema.json` lines 121 to 124), the repeat rule (line 843), the consumer mode enum (line 1261) and the `else` forbid list (line 1272); and a new `allOf` rule: if not (`scenario_id` C14 and `configuration_id` C0), then `runtime.mode` is not `consumer-zombie`. Its Job name is `parchwell.jobName` of that mode (`_helpers.tpl` line 25); its `Role` is `zombie` by line 11's existing `trimPrefix`. It renders as the `consumer-witness` member of the same values in every other respect.
- `consumer-overlap` is admitted for C14 C1: the `anyOf` at `values.schema.json` lines 1248 to 1251 gains `{ "properties": { "scenario_id": { "const": "C14" }, "configuration_id": { "const": "C1" } }, "required": ["scenario_id", "configuration_id"] }`, and its `$comment` (line 1247) and `_consumer.tpl` line 10 name C14 C1.
- C14 joins the scenario enums (lines 11 to 38 and about 1196 to 1208), the consumer-scenario `if` (line 1255) and `consumerScenarios` (`_consumer.tpl` line 2); the fail messages at `_consumer.tpl` lines 14 and 139 name it.
- The verify Job of C14 C1 takes `consumer_overlap_confirmed` and `consumer_overlap_started_utc` as C07's does: `jobs.yaml` line 199's condition and the schema rule at lines 1240 to 1245 admit C07 and C14 (C1 only), and forbid them otherwise. C14 is not in the stop-verify list (line 1236; `jobs.yaml` line 193).

#### 3A.6 Documentation

`docs/operations/scenario-contract.md`: C14 joins each consumer list (line 149); the entry shapes (line 151) and the literal table (lines 155 to 184) gain `| zombie, C14 C0 | true |`, `| overlap.after_start_line_ms, C14 C1 | 60000 |`, `| subject_instances, C14 C1 | 2 |`, `| static_membership, C14 C1 | subject c14-subject, witness c14-witness |`, and the window row 360000 for C14; the overrides table gains `| C14 | none | EnrichmentConsumer session.timeout.ms: 120000 |` in C1's column. `docs/operations/chart-contract.md`: C14 where it names C07 (lines 11, 155); the role list (line 159) gains `zombie` for C14 C0; `consumer-zombie` and its restriction; `consumer-overlap`'s restriction (line 165) names C14 C1.

#### 3A.7 Mutation runtime qualification

`c14-member` and `c14-scenario` change shared mutation inputs only (the scenario contracts, packaging); no consumer target changes. WHEN A3 reports `stale_inputs`, THEN the implementer runs `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py renew` with the basis text "C14 admission (issue 846, items/846/plan-c14-run.md): shared inputs only; no consumer target changes." and commits only what it writes. WHEN A3 reports a target re-measurement, THEN the implementer stops (section 13).

### 3B. `c14-scenario`

#### 3B.1 Exact content of `scenarios/C14/expected.yaml` (Q1)

It reads the existing `counts` and the keys of 3D.3. This is revision 2's proposal with the changes of decision 7580778876 point 4 (H2 never contradicted and inconclusive on any application consumer error; the verdict contradicted only when H1 is contradicted; H1 holding with H2 inconclusive gives no verdict) and point 5 (the `text_must_state` line on a negative `fence_takeover`). The implementer commits the block below byte for byte, as it stands at the commit Hari's approval names, with LF line endings and the final newline the block ends with; A2 compares the bytes.

```yaml
schema_version: 1
id: C14
subject: >-
  Microsoft lists the symptom "Not receiving all data from all partitions"
  with the likely cause "Zombie consumer application running in your
  environment with the same group.id", and the solution "Isolate and kill
  the zombie application". librdkafka v2.16.0 states that if a new consumer
  joins the group with the same group.instance.id as an existing consumer,
  the existing consumer will be fenced and raise a fatal error, after which
  it stops consuming. Both describe the client; no Microsoft source read
  states what Event Hubs does with a zombie member or a duplicate
  group.instance.id. This item asks what the application misses while a
  zombie member shares its group, and which of two subject instances with
  one group.instance.id Event Hubs fences.

assessment_rules:
  counted_repeats: complete_valid
  repeats_per_configuration: 5
  replacements: 0
  evidence: >-
    The verifier consumer block of each repeat: status, counts, zombie,
    member_errors, fenced, fence_takeover and witness_revoked
    (docs/operations/verifier-contract.md). A message counts as consumed by
    the zombie when the ledger records it delivered, the verifier consumed it
    in the run window, no member processed it, the zombie wrote a
    zombie-consumed row for it, and the observed group offset of its
    partition is greater than its offset (ADR-022 Amendment 2). Such a
    message is not counted as committed but never processed.
  stop_point: >-
    C0: the witness, the subject and the zombie start together and run to
    their window ends; no member is stopped. C1: sixty seconds after the
    start line the workflow confirms that the first subject instance still
    runs and starts a second subject instance with the same
    group.instance.id; no member is stopped, and an instance that receives a
    fatal error ends with a fenced receipt.
  window_policy: >-
    The 60 s overlap time, the 4 messages per second for 150 s, the 200 ms
    processing time, the 360 s member window and the subject
    session.timeout.ms of 120000 in C1 are policy values, not measurements.

configurations:
  C0:
    H1_zombie_takes_data:
      question: >-
        Does a zombie member with the same group.id take partitions, so that
        the application never processes some delivered messages?
      holds_when: >-
        All 5 repeats counted, and in each zombie.held_at_start >= 1 and
        zombie.consumed_messages >= 1.
      contradicted_when: >-
        All 5 repeats counted, and in at least one zombie.consumed_messages
        is 0.
      otherwise: inconclusive
    H2_no_application_error:
      question: >-
        While the zombie consumes, does no application member record a
        consumer error?
      holds_when: >-
        All 5 repeats counted, and in each member_errors.subject.rows and
        member_errors.witness.rows are 0.
      contradicted_when: >-
        never; no baseline separates consumer errors the zombie causes from
        other consumer errors, so one unrelated error must not contradict H2.
      inconclusive_when: >-
        All 5 repeats counted, and in at least one member_errors.subject.rows
        or member_errors.witness.rows is >= 1.
      otherwise: inconclusive
  C1:
    H3_existing_instance_fenced:
      question: >-
        When a second subject instance joins with the same group.instance.id,
        does Event Hubs fence the existing instance, with error code 82
        (FENCED_INSTANCE_ID), and not the new one?
      holds_when: >-
        All 5 repeats counted, and in each fenced.first.error_code is 82 and
        fenced.overlap is null.
      contradicted_when: >-
        All 5 repeats counted, and in at least one fenced.first is null or
        fenced.overlap is not null.
      otherwise: inconclusive
    H4_witness_keeps_partitions:
      question: >-
        Does the witness give up no partition when the duplicate instance
        joins?
      holds_when: >-
        All 5 repeats counted, and in each witness_revoked.revoked_partitions
        + lost_partitions is 0.
      contradicted_when: >-
        All 5 repeats counted, and in at least one it is >= 1.
      otherwise: inconclusive
  both:
    zombie_partitions:
      mode: recorded_only
      value: zombie.partitions and zombie.consumed_messages per C0 repeat
    fence_takeover:
      mode: recorded_only
      value: fence_takeover.microseconds per C1 repeat
    fenced_codes:
      mode: recorded_only
      value: fenced per C1 repeat, both instances
    loss_and_duplicates:
      mode: finding
      when: >-
        In at least one counted repeat, counts.committed_never_processed >= 1,
        or in C1 counts.processed_again >= 1.
      text: >-
        A message was marked done without being processed, or processed
        twice. It is reported on its own line with the repeats and
        partitions concerned, and does not change the verdict.

verdict:
  confirmed_when: >-
    H1 and H2 hold: a zombie with the same group.id took partitions, the
    application did not process the messages it consumed, and no application
    member recorded an error, as Microsoft's troubleshooting row describes.
  contradicted_when: >-
    H1 is contradicted. H2 is never contradicted.
  no_verdict_when: >-
    Neither of the above, including H1 holding with H2 inconclusive; the run
    is investigated, not published.
  smoke_run: never published as a result; it gives no verdict.
  separate_lines: >-
    H3 and H4 (the duplicate group.instance.id fold, K-24), the zombie's
    partitions, the takeover time, the fenced codes and the
    loss_and_duplicates finding are published on their own lines and do not
    change the verdict.
  text_must_state:
    - The stop point and window policy in assessment_rules.
    - The workload is synthetic; 4 messages per second for 150 s.
    - The zombie is a member started by the workflow that consumes and
      commits without processing; the application code that would make a
      real zombie is not modelled.
    - Two subject Jobs started by the workflow stand in for a Kubernetes Job
      started twice (K-08); the double start itself is not caused, and that
      the broker sees the same thing is inference (ADR-022 Amendment 2).
    - A negative fence_takeover means both subject instances were assigned
      the same partitions at once, not that both processed them;
      counts.processed_again is the evidence for processing.
    - Fencing under the KIP-848 consumer protocol is not tested
      (docs/blueprint.md section 12, C14 note).
    - The fencing smoke of issue 846 (run 48487255371) is a diagnostic, not
      a result.

sources:
  - https://learn.microsoft.com/azure/event-hubs/apache-kafka-configurations#troubleshooting-common-issues
  - https://github.com/confluentinc/librdkafka/blob/v2.16.0/INTRODUCTION.md
  - https://github.com/confluentinc/confluent-kafka-dotnet/blob/v2.16.0/src/Confluent.Kafka/ErrorCode.cs
  - https://kubernetes.io/docs/concepts/workloads/controllers/job/
```

Why these hypotheses (sources and inference, as revision 2 put them to Hari; decision 7580778876 point 4 adopted them with the H2 and verdict change above):
- H1 and H2 are Microsoft's row read literally: data not received, a zombie as the cause (S1); "no error" is implied by the row being a troubleshooting row rather than an error message (inference). The member-error count is the existing evidence of "no error" (Amendment 1 "Consumer errors": "A member record with no consumer-error row is the evidence of 'no error'"). No baseline separates consumer errors the zombie causes from others (C01 records no consumer-error rows to compare), so H2 is never contradicted; an application consumer error makes it inconclusive (decision 7580778876 point 4).
- H3 is the smoke's result on Event Hubs, idle, three trials, all `first` with `[82]` (control action 7578645464), and S53's text for Apache Kafka's coordinator. Code 82 is `FencedInstanceId` (S59). Under load H3 can fail; that would be a finding.
- H4: in the smoke the witness recorded no rebalance in any trial (`witness_rebalanced` false). Static membership is documented to let a known instance rejoin "without a rebalance" (S6, S53, Amendment 1 context); that a replacing instance does the same is inference.
- The verdict reads C0 only, because Microsoft's claim is the C0 symptom; C1 is the K-24 fold (blueprint line 754), published on its own lines, as C07 published its H5. Hari chose the verdict on C0 only (Q1).

#### 3B.2 Load generator admission

`LoadGenHostOptions.cs` line 67 admits `"C14"` for phases C0 and C1 with configuration equal to phase; the summary comment (line 61) names it. The load is `profiles/c01-consumer.yaml`.

### 3C. `c14-workflow`

#### 3C.1 Workflow (Q4)

At each place `.github/workflows/scenario.yml` names C07 for the consumer route (the option at line 21, the C0 and C1 phase selectors at lines 86 and 545, the artifact names at lines 234, 244, 261, 722, 732 and 749, the `full-C0` exclusion list at line 302 and the `allow-images` case at line 579), C14 is added with the same value, and the artifact names use `c14` (`c14-C0`, `c14-C1`). The option `- C14` goes after `- C07`. No trigger, permission, environment, `timeout-minutes` or other job change; the `require-rehearsal` step (lines 107 to 112) is unchanged. `check-offline.sh` line 82 lists `'C14'` after `'C07'`. The scientific run ID is `c14-<run_id>-<run_attempt>`.

#### 3C.2 Phase and repeat

`phase.py`: `SCENARIOS` gains `"C14": {"C0": "C0", "C1": "C1"}`; `CONSUMER_SCENARIOS` gains `"C14"` in sorted position; line 734 passes the overlap values for C07 and for C14 phase C1; line 747's tuple admits C14 phase C1 so a failed overlap read becomes verify `render_failed`, as for C07; the `REHEARSAL_GATED` comment names this plan for C14's scenario gate.

`consumer_repeat.py`. C14 is in a new `ZOMBIE_SCENARIOS = ("C14",)` (phase C0) and in `OVERLAP_SCENARIOS` (phase C1 only); it is not in `STOP_SCENARIOS`, `SUCCESSOR_SCENARIOS`, `INSTANCE_SCENARIOS` or `PAUSE_SCENARIOS`. Keeping it out of `STOP_SCENARIOS` matters: a fenced first instance ends by itself and would never be confirmed as stopped (`stop_end`, lines 655 to 656; docs/operations/consumer-workflow.md line 46).
- Z1. Members. For C14 C0 the member tuple is `MEMBERS` plus `("zombie", "consumer-zombie")`, applied in that order; every loop that uses `MEMBERS` (lines 432 to 435, 462 to 469, 523 to 527, 552 to 556, 1354 to 1365) uses the repeat's tuple. Every other scenario and phase keeps `MEMBERS`.
- Z2. Readiness. The anchor is the last member's apply (the zombie's in C14 C0, the witness's otherwise). The rule becomes N-way, with N the number of members in the repeat's tuple: N members and N `registration.json` files; every last `partition_event` row `assigned`; the N sets (C07 C1's replayed holdings, otherwise the last row's list) pairwise disjoint; their union 0 to 31. For N = 2 every result equals today's (the reasons `member_count`, `not_assigned`, `overlap`, `coverage` unchanged).
- V1. No-stop overlap. For C14 C1, S3a reads the first instance's running pod with `running_pod` (lines 577 to 593) into the overlap record's own `first_pod` and `first_pod_uid`, and renders the overlap Job, with no stop record: no pod watch, no log stream, no `pod-stop.json`. The anchor `start_line_returned_at` is set when S4 returns, as `pause_schedule` does (line 902). A failed render skips the repeat with `consumer_overlap_render_failed` before the start line, and stops the members as the C07 path does, without touching a stop record. O3 (the pod read, `first_running`, the apply) and O6 (the overlap's own wait, collect, delete and confirm) are C07's, unchanged.
- V2. Evidence. The thread writes `<first subject job>/overlap-start.json` with the keys of C07's `OVERLAP_KEYS` (line 72), unchanged, and `dialect` `"c14_overlap_start"`; C07 keeps `"c07_overlap_start"`. `phase.py` `consumer_overlap_start` (lines 680 to 695) accepts the dialect of the run's scenario.
- V3. Ends. A first instance that ends with exit 0 after its fenced receipt is `complete` (line 1337), and with exit 1 `failed`, which runs verify as today (line 548); the verifier judges the ending (3D.4). No end confirmation by pod read is added.
- Z5. Budget. `budget()` gives C14 its own pair for both phases, tested before the `OVERLAP_SCENARIOS` branch (line 242 returns C07's pair for any member of that tuple), Q3's decided values `(11800, 6600)`, as C07 (decision 7580778876 point 7). `worst_case_seconds('C14')` has its own branch that does not index `STOP_AFTER_START_LINE_SECONDS`: C0 adds a third member's render, apply and `wait_end` to the C01 sum; C1 adds C07's overlap steps (render 120 s, pod read 30 s, apply 60 s, the overlap's wait anchored to its apply, collect 210 s, delete-confirm 150 s) without the stream stop and the stop delay. Both constants and the worst case are pinned by tests, as C07's are (`test_consumer_repeat.py` lines 2241 to 2250).

#### 3C.3 Records

A C14 C0 repeat appends one record more than a C01 repeat (`consumer-zombie`); a C14 C1 repeat appends `consumer-overlap` as C07 does, and no stop record.

#### 3C.4 Archive

`archive.py` admits C14 (`CONSUMER_SCENARIOS` line 312; `OVERLAP_SCENARIOS` line 319 for C1; the phases map line 2370; the run prefix `c14`, line 2379; `repeat_modes` lines 2137 to 2147 with `consumer-zombie` for C0 and `consumer-overlap` for C1; the required-started list line 2176; the member lists lines 2237 and 2255), archives `overlap-start.json` with dialect `c14_overlap_start` (lines 1763 to 1786), and the role map (line 1263) maps `consumer-zombie` to `zombie`. C14 is not in `STOP_SCENARIOS` (line 315) or `POD_STOP_DIALECTS` (line 1739). `archive_pack.py` line 40 gains C14.

### 3D. `c14-verifier`

#### 3D.1 Admission and plan

- `IsConsumerScenario` (`ConsumerVerificationPlan.cs` line 62), `ScenarioConsumerVerificationPlanSource.cs` line 24 and `PhaseWireCodec.cs` line 350 admit C14. `IsOverlapScenario` is true for C07, and for C14 when the configuration is C1 (its callers pass the configuration; the predicate's doc comment names both). A new `IsZombieScenario(scenario, configuration)` is true for C14 C0 only. A new `IsFencedScenario(scenario, configuration)` is true for C14 C1 only.
- `ConsumerVerificationPlan` gains `ZombieSettings` (the baseline map, no `group.instance.id`; null except C14 C0) and `FencedEnding` (bool). Plan validation (lines 36 to 52) admits, for C14 C1 only, two subject instances with the overlap values and no shutdown mode; every other combination keeps today's rule.
- The validator (`VerifierHostOptionsValidator.cs` lines 30 to 33, 53) requires the two overlap options for C14 C1 verify and rejects them for C14 C0; its messages name C14 where they name C07.

#### 3D.2 Records

`ConsumerArtifactCodec.cs` and `ConsumerArtifactReader.cs` (shared mutation inputs, not targets):
- Role `zombie` is admitted in a registration, completion receipt or fenced receipt only when that document's own `scenario_id` is C14 and `configuration_id` is C0 (line 98's check); any other role stays `consumer_artifact_invalid`.
- Row kind `zombie_consumed` with exactly the keys of 3A.4 Z2 is admitted for C14 C0 only; elsewhere it is `consumer_row_kind` as today (line 74). `consumer_error` rows are admitted for C14 (the `errorRows` predicate, reader lines 23 to 24).
- `fenced-receipt.json` is read for C14 C1 subject instances; its shape is 3A.4 F5. `ConsumerMember` gains `FencedReceipt`. The reader checks, as it checks a completion receipt (reader lines 51 to 52): identity, `rows`, `record_blobs`, `messages_processed` equal to the processed rows. A member with both a completion receipt and a fenced receipt keeps both for the judgement (3D.4 decides).
- A completion receipt of a zombie has `messages_processed` 0, so line 51's rule holds unchanged.
- `ReadSnapshot` admits role `zombie` in a member entry for any scenario, because it has no scenario; `ValidStart`'s comparison of each snapshot role with that member's registration role (`ConsumerJudgement.cs` line 182) confines it to C14 C0. Registrations, completion receipts and fenced receipts admit `zombie` only when their own `scenario_id` is C14 and `configuration_id` is C0. So `ConsumerRepeatExtension.cs`, which calls `ReadSnapshot` with the bytes only (line 42), does not change, and the start-line mode (`StartLineHandler.cs` lines 31 to 53) writes the zombie into the snapshot from its registration.

#### 3D.3 Block keys

A complete C14 block carries the projected keys every consumer block carries, `partition_events` (below; Q14), and none of the other stop, successor, C02, C04 or C07 keys. After `OverlapNames` it carries, in this order, the keys of a new array `C14Names`: `zombie`, `member_errors`, `fenced`, `fence_takeover`, `witness_revoked`. A key that does not apply to the configuration is null (each shape below). Let `Z` be the zombie, `F` the first subject instance (the subject in the start snapshot, `FirstInstance`, `ConsumerJudgement.cs` lines 294 to 299), `O` the other subject instance, `W` the witness.
- `counts`: as today, except that in C14 C0 a message in the `count == 0` branch (line 135) that has a `zombie_consumed` row at its partition and offset and whose partition's observed group offset is greater than its offset is counted in `zombie.consumed_messages`, not in `committed_never_processed`. Every other scenario's counts are unchanged.
- `partition_events` (Q14; ADR-022 Amendment 1 "Rebalance count", which Amendment 2 keeps for C14): in C0 and C1 an object with exactly one key per member role present, the same keys as `member_errors` (`subject`, `witness`, and `zombie` in C0 or `overlap` in C1, where `subject` is F), each an object with exactly `assigned`, `revoked` and `lost`: the member's `partition_event` rows of that kind with a row sequence after its first `assigned` row, all zero when it has no `assigned` row. This is the per-member shape and count rule that C18, C06 and C07 blocks already carry (`ConsumerJudgement.cs` `PartitionEvents`, line 484 at `84b8ac63`). It is a name of `ProjectedNames` (`ConsumerPhaseEvidence.cs` line 38), so the array that typed cohorts pin does not change and the projection writes it at that name's place. The judgement adds it to a complete C14 block after `counts` and before `zombie`. It is recorded only: no hypothesis, decision rule or published line of 3B.1 reads it, and `scenarios/C14/expected.yaml` does not change.
- `zombie`: in C0 an object with exactly `held_at_start` (the size of Z's holding replayed up to its snapshot row sequence), `partitions` (the sorted distinct partitions of Z's `zombie_consumed` rows), `consumed_rows` (the number of Z's `zombie_consumed` rows) and `consumed_messages` (the count above); null in C1.
- `member_errors`: an object with exactly one key per member role present (`subject`, `witness`, and `zombie` in C0 or `overlap` in C1, where `subject` is F), each an object with exactly `rows` (consumer-error rows), `fatal_rows` (those with the fatal flag) and `codes` (sorted distinct `error_code` values).
- `fenced`: in C1 an object with exactly `first` and `overlap`, each null when that instance has no fenced receipt, otherwise an object with exactly `error_code` and `fatal_utc` from its fenced receipt; null in C0.
- `fence_takeover`: in C1 an object with exactly `microseconds` and `unavailable_reason`; null in C0. WHEN `fenced.first` is null, THEN `microseconds` is null and the reason `"not_fenced"`. WHEN F, O and W do not all have the same registration `node_name`, THEN null and `"different_nodes"`. Otherwise let `f` be F's first `consumer_error` row with the fatal flag, `P` F's holding replayed up to `f`'s row sequence, and `A` the earliest `event_utc`, at or after O's registration `registered_utc`, of an `assigned` row of W or O at which `P` is a subset of the union of their holdings at `A`. `microseconds` is `A` minus `f`'s `event_utc`, in whole microseconds truncated toward zero, and may be negative: negative means the other members held F's partitions before F's fatal error, as in every smoke trial (about -2.0 to -2.5 s). The reason is then null; when no such row exists, null and `"no_reassignment"`. Hari chose this anchor (Q9; decision 7580778876 point 5). In the union, an instance holds no partition at or after its fenced receipt's `receipt_written_utc`, whatever its partition-event rows say (ADR-022 Amendment 2 "Fenced ending": "After its fenced receipt the instance holds no partition"; [decision 7645346927](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7645346927) point 1); an instance without a fenced receipt holds what its rows leave it at `A`.
- `witness_revoked`: in C1 an object with exactly `revoked_rows`, `revoked_partitions`, `lost_rows` and `lost_partitions`, counting W's `revoked` and `lost` rows with `event_utc` at or after O's registration `registered_utc` (the C07 join anchor, C07 plan 3D.3) and before B, where B is the earliest `registered_utc` of F, O and W plus `window_ms` (the C04 boundary, `ConsumerJudgement.cs` lines 443 to 444, "because no member closes its consumer before it"); null in C0. The end bound keeps out W's own close at its window end, whose `revoked` row the worker records while its record is still open (`ConsumerProcessingWorker.cs` lines 139 and 150; Confluent.Kafka v2.16.0 `ConsumerBuilder.cs`, `SetPartitionsRevokedHandler` remarks: the handler "Executes as a side-effect of the Consumer.Consume/Close/Dispose call"). Decision 7580778876 point 1.

J3 validation (`ConsumerPhaseEvidence.cs`): a complete C14 block that lacks any of the five keys or `partition_events`, carries another key, or has a value outside these shapes fails J3. `partition_events` must have exactly the member keys of `member_errors` in the same block, each with exactly `assigned`, `revoked` and `lost`, each a nonnegative integer. When `ReadBlock` is given the run's configuration (`JudgeHandler.cs` passes `options.ConfigurationId`), a block with `zombie` an object in C1, or `zombie` null in C0, fails J3 ([decision 7627134722](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7627134722) point 1). The shape checks live in `ConsumerPhaseEvidence.cs`, beside `ValidOverlapKeys`, and `C14Judgement.cs` references nothing in the Judge slice ([decision 7628830597](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7628830597) point 1). An incomplete or invalid C14 block carries none of the five keys and no `partition_events`. A fenced instance's projected `members[].ending` (`ConsumerJudgement.cs` line 119) stays `none`, because the values that J3 admits are cohort-pinned bytes; `fenced` names the instance, and the contract text (3D.5) states it.

#### 3D.4 Validity (ADR-022 Amendment 2 "Invalid run")

- Members. C0: exactly one witness, one subject and one zombie registered; C1: one witness and two subject instances. Otherwise `consumer_registration_invalid` (line 37's shape, with the zombie counted).
- Overlap. C1 with `OverlapConfirmed` not true: `consumer_overlap_unconfirmed`, checked as for C07 (line 33).
- Start. The start snapshot holds every member that takes part in "Start order": in C0 three, in C1 two (`ValidStart`, line 178, takes the expected count).
- Endings, C0. Every member has its completion receipt and no `kill_intent`; otherwise `consumer_stop_invalid` (the existing reason for a wrong ending, line 80).
- Endings, C1. Each subject instance has no `kill_intent` and no `stop_observed` row, and exactly one of a completion receipt and a fenced receipt; the witness has its completion receipt. Otherwise `consumer_stop_invalid`.
- `consumer_fenced_receipt_invalid` (new): WHEN a C14 member to which "Fenced ending" does not apply (the witness, the zombie, or any C14 C0 member) has a fenced receipt; or a fenced receipt's `error_code` and `fatal_utc` do not equal those of the member's first `consumer_error` row with the fatal flag, or there is no such row; or the member has a `processed` or `zombie_consumed` row after that row; or a C14 C1 subject instance has a `consumer_error` row with the fatal flag and no fenced receipt ("Fenced ending": it "writes a fenced receipt as its last action"; [decision 7647236126](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7647236126) point 1; with a completion receipt this is the only reason, and with no receipt at all `consumer_stop_invalid` is reported too), THEN the block is `invalid` with this reason. A C14 C1 witness, and every C14 C0 member, with a fatal row and its completion receipt is not invalid by this rule: "Fenced ending" does not apply to them, and "everywhere else a fatal error keeps its present effect" (ADR-022 Amendment 2).
- Fenced receipts outside C14 (Q13). The reader reads `fenced-receipt.json` for C14 records only, as today (`Given_FencedReceiptBlobOfAnotherScenario_When_Loaded_Then_ItIsNotRead`). ADR-022 Amendment 2 "Invalid run" also binds C02 and C07 ("a member to which 'Fenced ending' does not apply wrote a fenced receipt"); for them the worker meets it: it writes a fenced receipt only when its plan's `FencedEnding` is set (`ConsumerProcessingWorker.cs` lines 89 to 92, 115 and 188 on `main`: `fenced` is set only under `plan.FencedEnding`), which only a C14 C1 subject instance's plan sets (`src/Parchwell.Enrichment/ConsumerProcessing/ScenarioConsumerProcessingPlanSource.cs` line 52 on `main`; tested for C06 C1 and C07 C1 subjects by `tests/Parchwell.Enrichment.Tests/ConsumerProcessing/FencedEndingTests.cs`, `Given_another_item_When_planned_Then_no_zombie_and_no_fenced_ending`, line 183; no test covers C02). Q13 asks Hari to accept that by name, or to add the check for C02 and C07, which is outside this item's scope.
- `consumer_zombie_invalid` (new): WHEN the zombie has a `processed` row, or another member has a `zombie_consumed` row, THEN `invalid` with this reason.
- Fidelity. The zombie's effective settings must equal `ZombieSettings` plus the reserved keys (`CheckSettings`, lines 148 to 157), with no `group.instance.id`; the subject instances and the witness as today, with C1's instance IDs.
- Which instance was fenced, and whether both or neither were, decides no validity (Amendment 2).

The two new reasons go in a new array beside `OverlapReasonNames` (`ConsumerPhaseEvidence.cs` line 65), and line 147's check admits it, so the bytes before `RebalanceNames` that the typed cohorts pin by coordinates do not change (the C07 placement rule, lines 61 to 64). The contract's closed reason list gains both.

#### 3D.5 Contract text

`docs/operations/verifier-contract.md`: C14 joins the consumer pairs (line 97); one sentence defines the zombie class and the five keys as 3D.3 does, citing this plan; one sentence states the fenced receipt, the two reasons, and that a fenced instance's `ending` stays `none`; the projection order adds the five keys after the C07 keys; and (revision 6, Q14 (A)) one sentence states that a complete C14 block carries `partition_events` for every member, with the keys of `member_errors`, counted as for C18, C06 and C07, recorded only.

#### 3D.6 Mutation route (Q5, route (B))

Facts (at `main` `ce4a53ed2223c3fef05d351ed9a0a4e05f93e655`, file `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py` unless stated):
- `ConsumerJudgement.cs` and `ConsumerPhaseEvidence.cs` are the mutation targets `consumer-judgement` and `consumer-phase-evidence` (`c5_workflow.py` lines 59 to 60), with 54 and 46 shards (counted by script from `c5_workflow.SHARDS`); the codec and reader are not targets (`stryker-c5-config.json` lines 49 to 51). Any byte change to either target breaks the C07 rule's layout, which requires the head's target sources to equal those at `C07_S` (`c07_measurement_layout`, line 3037), so `check` reports `missing_measurement`; `renew` refuses a target change (lines 4666 to 4667). Any byte change to `ConsumerPhaseEvidence.cs` breaks the three typed cohorts' `source_sha256` pins (`c5_workflow.py` lines 1250, 1311, 1369; docs/agents/factory-scenarios.md "Cohort source pins").
- The coordinator matrix has 178 rows and the first companion's 247 (counted by script: the `- shard:` entries of `.github/workflows/verifier-c5-mutation.yml` and `verifier-c5-mutation-companion.yml`), equal to `CAMPAIGN_LIMITS` (line 330). Their union is the 425 names of `SHARDS`, and the companion's rows are in `SHARDS` order (checked by script).
- Pull request 876 (issue 875) added support for a second companion workflow and no such file: its path `COMPANION2_WORKFLOW` and limit `COMPANION2_LIMIT = 256` (lines 334 to 335); `companion2_template_matches` (lines 482 to 490): the file equals the first companion with its first line `name: C5 verifier mutation companion 2` and its own non-empty rows, at most 256; `workflow_layout` (lines 578 to 595) returns the three-way union and rejects overlapping rows; `COMPANION2_WORKFLOW` is non-renewable (line 386) and `input_maps` hashes it through `execution_workflow`, which drops the matrix (lines 495 and 673 to 674, 703 to 704); `matrix_limit` adds 256 when it is present (line 4313); `raw_unchanged` admits the issue 875 coordinator and validator bytes only when every earlier ref carries the pre-875 bytes and the last ref the pinned bytes (`COMPANION2_SUPPORT_PINS`, lines 377 to 380 and 651 to 659). The campaign validator (`c5_campaign.py`) and the coordinator workflow run three pinned runs when the file exists (docs/operations/verifier-mutation.md lines 44 to 47). Its acceptance campaign ran the two-run path only ([control action 7612329036](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/875#issuecomment-7612329036)).
- `C07_S` is `eae288655fe5ea7ead74341271e4f6971c80926a` (line 3509). It predates pull request 876, so its coordinator workflow and campaign validator carry the pre-875 bytes; a `C14_S` on top of `main` carries the pinned bytes.
- The sizing workflow measures at most 256 rows in one run (`c5_sizing_rows.py` line 28, `MAX_ROWS = 256`), and its shard jobs have `timeout-minutes: 50` (`.github/workflows/verifier-c5-sizing.yml` line 64).
- C07's final sizing run 48182415397 at `C07_S` measured all 100 shards of the two targets; the slowest took 1715.6 s and six were above 1400 s by receipt (docs/operations/verifier-mutation.md line 403). Their `observed_seconds` in `c5-runtime-qualification.json` `timing_evidence` sum to 55591.8 s for `consumer-judgement` and 45818.1 s for `consumer-phase-evidence`, against 49875 and 32013 UTF-16 code units of the two targets at `C07_S`: 1.1146 and 1.4312 s per code unit (computed by script in this revision's session). Per-shard times varied 25 to 60 percent between hosted runs (issue body).
- Two `implement-plan` sessions could not count tested mutants of `C14Judgement.cs` locally ([handoffs 7597401392](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7597401392) and [7598171980](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7598171980)), and Hari decided that no further local count is attempted (decision 7599444627 point 1). The file at `claude/846-c14-verifier-wip` `2cafb7fc4c77933e2d1638471148008c0686e39b` has 13972 UTF-16 code units.

- Finding of the sizing run (revision 8; decision 7654868604 point 2). [Run 48983120817](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/48983120817) of `verifier-c5-sizing.yml` at `C14_S` = `a308ae135ddd2c33301c006494e847fa43e7b8a6` succeeded, 126 of 126 jobs ([control action 7653537732](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7653537732)). Its 125 shard receipts, as pinned in `c5-runtime-qualification.json` `timing_evidence` at `2aa82ec3` (read by script in this revision's session: 125 entries of the three targets, every `source_commit` `a308ae13`, every `observed_workers` 2), measured five shards above 1400 s: `consumer-phase-evidence-p38` 1854.9 s, `consumer-judgement-p12` 1812.2 s, `consumer-c14-p2` 1618.5 s, `consumer-phase-evidence-p18` 1530.1 s and `consumer-phase-evidence-p37` 1498.4 s. Their M3 estimates were 1238.2, 1197.0, 1243.9, 1186.1 and 873.7 s ([handoff 7652908108](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7652908108)). So M3's scaling of C07's receipts by span length under-estimated these shards by 29 to 72 percent (computed by script: observed divided by estimate, minus 1). The slowest, 1854.9 s, is under M5's 2150 s, so M5 holds and no re-cut follows; the finding is recorded, not acted on. It is evidence for issue 834 (sizing from measured times), not a change to this plan's caps.

Route (B) (decision 7599444627 point 2; Q5):
- M1. Placement, as revision 3. New C14 logic (the zombie class count, the C14 endings and reasons, the five keys and their J3 shapes) goes into the new file `VerifyRun/Consumer/Judgement/C14Judgement.cs`, a new mutation target `consumer-c14`, added to `TARGETS`, `PRIMARY_CUTS` and the `mutate` list of `stryker-c5-config.json`. `ConsumerJudgement.cs` and `ConsumerPhaseEvidence.cs` change only by admission predicates, the member count, the C14 calls into the new file, and in `ConsumerPhaseEvidence.cs` the key and reason arrays placed after `OverlapNames` and `OverlapReasonNames`.
- M2. Layout. Every shard name at `C14_S` that is not a name at `C07_S` (an "added name") is a row of the new file `.github/workflows/verifier-c5-mutation-companion2.yml`, and that file has no other row. Its bytes are those of `.github/workflows/verifier-c5-mutation-companion.yml` at `C14_S` with the first line `name: C5 verifier mutation companion` replaced by `name: C5 verifier mutation companion 2` and the rows between `        include:\n` and `    env:\n` replaced by one row per added name, in `SHARDS` order, each in the companion's row form (`          - shard: <name>\n            target: <target path>\n`, the target path as `SHARDS` gives it), so `companion2_template_matches` holds. The coordinator and first companion workflows, and `CAMPAIGN_LIMITS`, do not change. The shards of the three targets at `C14_S` number at most 256, because one sizing run measures all of them (fact above); with the 100 names at `C07_S`, at most 156 names are added. WHEN a layout under M3 needs more, THEN the session stops before any sizing dispatch and hands off to Hari.
- M3. Cuts and estimates, without a local mutant count (Q10). Every shard of the three targets has an estimate of at most 1400 s, computed by script:
  - For each shard of the two existing targets at `C14_S`: its receipt `observed_seconds` at `C07_S` (run 48182415397) times the UTF-16 length of its span at `C14_S` divided by that span's length at `C07_S`. A cut at `C07_S` is moved to the line start that the same line has at `C14_S` (all 52 and 39 cuts of the two targets at `C07_S` are line starts, checked by script in this revision's session). A cohort shard (`c5_workflow.py` lines 1250 to 1405) uses the ratio of the span its cohort group owns. A shard whose estimate exceeds 1400 s is split by an added cut at a line start inside its span, outside a static field region, so that each part's estimate, by the same ratio, is at most 1400 s. No shard is excepted from the 1400 s estimate target unless Hari's answer to Q11 names it. At `C07_S` six shards measured above 1400 s (`consumer-judgement-p14` 1425.6 s and `-p41` 1562.7 s; `consumer-phase-evidence-p15` 1550.4 s, `-p26` 1578.1 s, `-p38` 1432.6 s and `-p40` 1715.6 s; `observed_seconds` in `c5-runtime-qualification.json`, read by script; docs/operations/verifier-mutation.md line 403), so with a length ratio of at least 1 each is split. WHEN a shard's estimate cannot be brought to 1400 s or below by cuts that 3D.7 K3 admits, and Q11's answer does not except it, THEN the session stops before any sizing dispatch, pushes its layout to `claude/846-c14-verifier-wip`, and hands off to Hari, naming the shard, its estimate and the K3 condition that blocks it.
  - For `consumer-c14`: k spans, where k is the smallest integer with 1.1146 times the UTF-16 length of `C14Judgement.cs` at `C14_S`, divided by k, at most 1400. Its k minus 1 cuts are line starts outside static field regions, each chosen so that every span's length is within one line of the file's length divided by k. Estimate, 2026-12-11, from the file at `2cafb7fc` (13972 code units, so 15573 s): k = 12, so a `TARGETS` count of 12 and 13 names, because a target with a count above 1 gets one name per span plus a crossing name (`c5_workflow.py` line 281). Not measured; the per-code-unit rate includes each shard's fixed setup time, so it overstates (inference).
  - The handoff of M4 lists each shard of the three targets with its span, estimate and basis, and the cuts moved and added.
- M4. Stop at S. The implementer commits the layout, the second companion file and `c5-sizing-rows.json` (every physical shard of the three targets, in the form `c5_sizing_rows.py` checks) at source commit `C14_S`, runs `python3 -m unittest discover -s tests/Parchwell.Verifier.Tests/Mutation -p 'test_c5_*.py'` on a clean checkout with full history (docs/agents/factory-scenarios.md "Cohort source pins"), pushes, and hands off (AGENTS.md "Before opening a pull request" rule 11: the receipts are the first measurement).
- M5. Sizing dispatch. One dispatch of `verifier-c5-sizing.yml` on `main` with `source_sha` `C14_S`, by the control session, after its own `## Decision` (Q7 (1); a plain decision, [approval 7583272575](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7583272575) option (a)). Cap: 1 run; job ceiling N times 50 job-minutes, N the number of rows. Each receipt is judged against 2150 s (the C07 aim; the checker's limit is 2650 s). WHEN the run fails or any shard is at or above 2150 s, THEN no re-cut or further dispatch without Hari. Exhaustion action: `push -wip and hand off to the next session` for the records, and hand off to Hari for any re-cut.
- M6. Records. When the run passes, the receipts are pinned under the C14 rule of 3D.7, as C07's were (docs/operations/verifier-mutation.md line 403 states the steps for C07). Revision 8: the starting M6 work is commit `2aa82ec30b16c934950e19943cdca77f8499606f` on `claude/846-c14-verifier-wip` (the five C14 constants, 125 shard records and the documentation paragraph, handoff 7654831462), which 3D.10 applies with K9 to K13.
- M7. Acceptance. After `c14-verifier` merges, on one `main` commit that includes the merge, by the control session: one dispatch each of `verifier-c5-mutation-companion.yml` and `verifier-c5-mutation-companion2.yml`, then one of `verifier-c5-mutation.yml` with `companion_run_id`, `companion_run_attempt`, `companion2_run_id` and `companion2_run_attempt` of those two runs; `suite` `fast` in all three (docs/operations/verifier-mutation.md lines 44 to 47). Passing means the coordinator's `summary.json` reports `measurement_complete: true` and `break_passed: true` on a commit that includes the merge (docs/agents/factory-scenarios.md "Evidence pack"). Cap: 1 dispatch of each. Exhaustion action: open a fix issue and hand off to Hari; no `scenario.yml` dispatch until it passes.

#### 3D.7 C14 receipt rule in `c5_runtime.py`

C07 plan 3D.7, with every `C07_` constant read as the matching `C14_` constant, `C07_S` as `C14_S` and `C02_S` as `C07_S`, plus the changes below. So: K1 adds `C14_S`, `C14_RECEIPTS`, `C14_PROVIDER_INVENTORY_SHA256`, `C14_RUNNER_EXECUTION_SHA256` and `C14_COHORT_INVENTORY_SHA256`, all `None` until M6; K2 selects the C14 rule when `C14_S` is set, descends from `C07_S`, and the head descends from `C14_S`; a head that descends from `C07_S` but not `C14_S` keeps the C07 rule; with the C14 constants `None`, `check` and `renew` give the result they give at `main` `ce4a53ed2223c3fef05d351ed9a0a4e05f93e655` for every head (K8).
- K3 (runner transition) as C07's, with these changes: `TARGETS` and `PRIMARY_CUTS` gain exactly one key, `consumer-c14`, with the path of M1, a count that is an `int` of at least 1 and cuts under K3.3's rule for added cuts; every other key's entry other than the two consumer targets' is unchanged; the two consumer targets keep K3.3's rules against their entries at `C07_S`; the cohort loops and `bootstrap` maps are byte-equal to those at `C07_S`, except that the six cohort hash values are those of `ConsumerPhaseEvidence.cs` at `C14_S` and `C14_COHORT_INVENTORY_SHA256`. The `mutate` list of `stryker-c5-config.json` gains exactly the new file; the rule admits that one difference in that non-renewable input. The runner at `C14_S` joins the reviewed runners of `campaign_validator_is_reviewed` (lines 712 to 729) as `C07_RUNNER_EXECUTION_SHA256` did.
- K4 (layout) as C07's, with these changes in place of its companion and campaign-limit items:
  - The coordinator workflow, the first companion workflow and `CAMPAIGN_LIMITS` are byte-equal at `C14_S` and the head; the first companion workflow and `CAMPAIGN_LIMITS` are also byte-equal to those at `C07_S`.
  - The coordinator workflow and the campaign validator: byte-equal at `C14_S` and the head, and `raw_unchanged(path, C07_S, C14_S)` holds (the pre-875 bytes at `C07_S`, the pinned bytes at `C14_S`). `raw_unchanged` is not called with all three refs, because it admits the pinned bytes at the last ref only.
  - `COMPANION2_WORKFLOW` is absent at `C07_S`, present and byte-equal at `C14_S` and the head, `companion2_template_matches(companion at C14_S, companion2 at C14_S)` holds, and its rows are exactly the added names of M2 in `SHARDS` order, each naming the target `SHARDS` gives it, with at most 156 added names.
  - In the equality of every non-renewable input at `C07_S`, `C14_S` and the head, the runner (K3), `stryker-c5-config.json` (K3), the coordinator workflow and the campaign validator (the raw rule above; their `input_maps` hashes are equal at all three by issue 875's mapping, lines 495 to 500 and 706 to 707) and `COMPANION2_WORKFLOW` (the rule above) are the only exceptions.
  - The runtime launcher (`consumer_launcher`) is byte-equal at `C07_S`, `C14_S` and the head.
  - Every physical shard outside the three targets has the same name and descriptor at `C07_S`, at `C14_S` and at the head. The shard names of the three targets at `C14_S` are exactly those `SHARDS` of the runner at `C14_S` generates, and include every name at `C07_S`. Each descriptor of a shard of the three targets at `C14_S` equals its descriptor generated at the head.
- K5 and K6 as C07's: the C14 rule also covers `consumer-c14` in `consumer_receipt_inventory` and `consumer_timing_linked` (`c5_runtime.py` lines 3112 and 3163), and in `exact_timing_pairs`.
- K7. New shared input. A timing context recorded before `C14_S` has no `COMPANION2_WORKFLOW` key in its `shared_inputs`. At a head under the C14 rule, that key's appearance, with the value `input_maps` computes at `C14_S`, is admitted for every such context, the contexts of every other target included, by the mechanism the implementer chooses (for example as `provenance_errors` admits the first companion's appearance, lines 2041 to 2042, or as a renewal assessment whose basis cites this plan and decision 7599444627); no other shared-input change is admitted by it, and at a head not under the C14 rule the key's appearance is not admitted. On the additive path K10 states the same admission (revision 8). WHEN `check --head <C14 head>` cannot report `qualified` without admitting a difference beyond K3 to K13, THEN the implementer stops (section 13).
- K8 as above. The pins `COMPANION2_SUPPORT_PINS`, `CAMPAIGN_VALIDATOR_COMPANION2_PIN` and the issue 875 mapping in `execution_workflow` stay as they are (pull request 876's "Permanent pins").

Revision 8 (decision 7654868604 point 1). At `2aa82ec3`, with the five C14 constants set, `check` reports `{"reasons": ["missing_measurement", "unaccounted_inputs"], "status": "rejected"}` (handoff 7654831462, which the implementing session re-ran). K9 to K12 close the four gaps that handoff names, and K13 its test fallout. Each applies only at a head under the C14 rule (`c14_descends(head)`, `c5_runtime.py` lines 3095 to 3105 at `2aa82ec3`); at any other head every function named below gives the result it gives at `main` `f912b687` (K8). Line numbers are at `2aa82ec3`.
- K9 (gap 1, the additive bridge's layout). Today `additive_bridge(head, CONSUMER_BRIDGE)` (lines 4494 to 4554) sets `layout_matches` only when the first companion's rows are the prior's rows followed by every shard of the bridge paths, and `CAMPAIGN_LIMITS` gives the first companion the prior's limit plus that count (lines 4537 to 4539). Under the C14 rule the bridge paths are the three of `CONSUMER_BRIDGE` and `C14_TARGET_PATH` (line 4500), whose 126 shards at `2aa82ec3` (57, 57, 1 and 11) would need a first-companion limit of 146 + 126 = 272, while K4 keeps 247. At a head under the C14 rule, those two items are replaced by:
  - K9.1. The first companion's rows equal the prior's first-companion rows followed by every shard of the bridge paths whose name is a row of the first companion at `C07_S`, in `SHARDS` order, each with its `SHARDS` target; and `CAMPAIGN_LIMITS` equals `{WORKFLOW: <the prior's>, COMPANION_WORKFLOW: <the prior's> + <that number>}`. At `2aa82ec3`: the prior `a346c0b3` has 146 first-companion rows, `C07_S` has 247 and they begin with the prior's 146; 101 shards of the bridge paths keep a name at `C07_S`; 146 + 101 = 247 (counted by script in this revision's session).
  - K9.2. The second companion's rows at the head are exactly the other shards of the bridge paths, in `SHARDS` order, each with its `SHARDS` target, and `c14_measurement_layout(head)` (lines 3148 to 3209) is not `None`, so K4 holds. At `2aa82ec3`: 25 rows (3 of `consumer-judgement`, 11 of `consumer-phase-evidence`, 11 of `consumer-c14`).
  Every other item of `layout_matches` is unchanged: the `TARGETS` order and entries, `PRIMARY_CUTS`, `config_matches` (the prior's `mutate` list followed by the four bridge paths), `raw_unchanged` of the coordinator workflow and the campaign validator from the prior to the head, `runner_matches` and `outside_matrix` of the first companion.
- K10 (gap 2, K7 on the additive path). Today `additive_assessment_errors` (lines 4624 to 4685) reports `unaccounted_inputs` for the key `COMPANION2_WORKFLOW` of every retained context, with or without an assessment (line 4683), because it is a non-renewable input that the prior's ledger does not hold. When `bridge.c14` is true, that key is admitted, and no error is added for it, when all of these hold: the prior's ledger `shared_inputs` (`old_shared`) has no `COMPANION2_WORKFLOW` key; the previous context's assessments (`old`) have no item for it; `current.get(COMPANION2_WORKFLOW)` equals `c14_companion2_digest(head)` (lines 2037 to 2045); and the context's assessment item for it exists, its `current_sha256` equals that value, and each citation of `C14_RUNNER_CITATIONS` (line 3928) appears in a line of its `basis`. Otherwise the key keeps today's result. No other key's handling changes. The non-additive path keeps K7 as implemented (`c14_companion2_appearance`, lines 2048 to 2052, used at line 2085).
- K11 (gap 3, the extension's configuration change). The timing context of `consumer-repeat-extension` was recorded at `CONSUMER_S4` (`db5e87e7546d6874f0234c2ed0ad6e72c79b73fa`), where `stryker-c5-config.json` is byte-equal to the file at `C07_S` (`git diff --stat db5e87e7 eae28865 -- <that file>`, empty, run in this revision's session). At `C14_S` the file gains exactly `VerifyRun/Consumer/Judgement/C14Judgement.cs` at the end of `mutate` (3D.7 K3). Today `provenance_errors` (lines 2055 to 2092) reports `invalid_renewal` for that change, because `CONFIG_PATH` is non-renewable and the pair is not an exact timing pair (line 2086). At a head under the C14 rule, that change is not `invalid_renewal` when all of these hold: `shard` is `consumer-repeat-extension`; the context's `source_commit` is `CONSUMER_S4`; the measured value equals the `CONFIG_PATH` value of `input_maps(C07_S)`; the current value equals that of `input_maps(C14_S)`; and `c14_measurement_layout(head)` is not `None` (it proves the `mutate` change and the head's equality with `C14_S`, lines 3176 to 3180). The assessment item stays required, as for every change (`set(changes) != expected`, line 2068). No other shard, context, path or pair is admitted by K11.
- K12 (gap 4, how the assessments are written). Today `renew_v2` (lines 5137 to 5177) refuses with `not renewable: ` and the second companion's path, so no assessment can be written by the tool. At a head under the C14 rule:
  - K12.1. Its `blocked` set (line 5144) does not hold `COMPANION2_WORKFLOW` when `c14_companion2_appearance(head, COMPANION2_WORKFLOW, <old value>, <new value>)` holds, and does not hold `CONFIG_PATH` when the old value is the `CONFIG_PATH` value of `input_maps(C07_S)`, the new value that of `input_maps(C14_S)`, and `c14_measurement_layout(head)` is not `None`. Every other non-renewable change stays blocked.
  - K12.2. The stale target assessments it writes (`c06_target_assessment_changes`, lines 5123 to 5134) also cover `C14_TARGET_PATH`, in the form that function uses for `C06_TARGET_PATHS`.
  - K12.3. It still writes only through `write_qualification` with `accept` (lines 5149 to 5152 and 5176), so a candidate that `check` rejects is not written.
  - K12.4. The implementer runs `renew` once at the final head, with one basis string that contains every citation that `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py renewal-citations --head <head>` reports in `bridge_target_and_config_citations`, in each list of `renewable_shared_input_citation_sets` and in `runner_citations`, and also `items/846/plan-c14-run.md` and `issues/846#issuecomment-7654868604`. No `assessments` entry of `c5-runtime-qualification.json` is written or edited other than by `renew`. The shard records, receipts and timing evidence of M6 are not assessments; they come from commit `2aa82ec3` as derived there.
- K13 (the test fallout of handoff 7654831462 item 5). The three tests it names change exactly as section 5 instances (8) to (10) state. The seven `ConsumerTargetBridgeTests` of decision 7627134722 point 4 pass after K9 to K12, with no change to them.
- Stop. WHEN, after K9 to K13, `check --head <head>` does not report `qualified`, or `renew` refuses, THEN the implementer stops, pushes its work to `claude/846-c14-verifier-wip`, and hands off to Hari with the reasons `check` gives and the rule each would need; it makes no further rule change (section 13).

#### 3D.8 Validity audit (decision 7649307020 point 2)

Scope: every requirement of ADR-022 (the decision, lines 16 to 62; Amendment 1, lines 64 to 105; Amendment 2, lines 107 to 146), docs/blueprint.md section 12 (the C14 row, line 647, and its fold note, line 754), `scenarios/C14/expected.yaml` on `main`, and the decisions on this issue, that a C14 C0 or C1 subject, witness, zombie or overlap instance can meet or break. For each: the plan rule, the test that shows it, and the code at `84b8ac63` where it differs or matters. Test names are those at `84b8ac63` in `tests/Parchwell.Verifier.Tests/Consumer/ConsumerFencedJudgementTests.cs` ("Fenced"), `ConsumerZombieJudgementTests.cs` ("Zombie"), `C14ArtifactCodecTests.cs` ("Codec") and `tests/Parchwell.Verifier.Tests/Judge/ConsumerPhaseJudgeTests.cs` ("Phase"), and in `tests/Parchwell.Enrichment.Tests/ConsumerProcessing/` on `main` ("Worker"). Code references are to `C14Judgement.cs`, `ConsumerJudgement.cs`, `ConsumerArtifactReader.cs` and `ConsumerPhaseEvidence.cs` at `84b8ac63`; `ConsumerPhaseEvidence.cs` differs from 3D.3's J3 rules only by G1. Read by this session, 2026-12-12; no code was built or run.

Summary: two gaps (G1, G2), five untested branches in three rows (U1, three cases; U2; U3), and no place where the code at `84b8ac63` differs from the plan's rules other than G2's wording and the amendments that revision 6 writes into 3D.3 and 3D.4. Worker-side: one candidate, issue 886's path, with source evidence for its question 2 (W1).

The decision's conditions (kept for C14 by Amendment 2, "the decision's other conditions stay"):

| ID | Requirement | Plan rule | Test | Status |
|---|---|---|---|---|
| A1 | Producer side invalid or incomplete: no consumer counts | generic | existing generic tests (V6) | covered |
| A2 | A member's record missing, with a gap or a repeated row sequence | generic; 3D.2 | existing generic tests; Codec `Given_ZombieConsumedRowOfAnotherInstance_When_Loaded_Then_TheRecordIsInvalid` | covered |
| A3 | "Start order": at the start line every partition is held by exactly one member; C0 snapshot holds three members, C1 two | 3D.4 Start | Zombie `Given_StartSnapshotWithoutTheZombie_When_Judged_Then_InvalidWithTheStartReason`, `Given_StartSnapshotWithTheZombieUnderAnotherRole_...`, `Given_PartitionHeldByTheZombieAndTheSubject_...`; Fenced `Given_StartSnapshotWithTheOverlapInstance_...` | covered (`ValidStart(request,startMembers,zombieScenario?3:2)`, `ConsumerJudgement.cs` line 92) |
| A4 | A processed row outside the window, unjoined, or disagreeing with its ledger row | generic | existing generic tests (V6) | covered |
| A5 | Configuration fidelity of every member, `debug` contexts included; static `group.instance.id` values in C1, none in C0 | 3D.4 Fidelity | Zombie `Given_ZombieWithAGroupInstanceId_...`, `Given_ZombieWithASettingOtherThanTheBaseline_...`; Fenced `Given_SubjectInstanceWithTheWrongGroupInstanceId_...` | covered (`CheckSettings` reads `ZombieSettings`, a copy of the witness's baseline map with its `debug` value, `ScenarioConsumerVerificationPlanSource.cs`) |
| A6 | Commit agreement over every member's commit rows, the zombie's included ("Zombie class") | generic | Zombie `Given_ZombieThatCommittedNothing_When_Judged_Then_TheOtherMembersCommitsDecideAgreement` | covered |
| A7 | Completion, frontier, deadline, unavailable read | generic | existing generic tests (V6) | covered |
| A8 | Classes, with "consumed by a zombie" in place of "committed but never processed" | 3D.3 `counts`; R4-2 | Zombie `Given_ObservedGroupOffsetOf12_When_Classified_Then_OnlyAZombieRowBelowItIsInTheClass` (10, 11, 12, 13), `Given_ZombieRowForAMessageTheSubjectProcessed_...`, `Given_NoGroupOffsetYet_...` | covered |

Amendment 1's bullets that Amendment 2 keeps for C14:

| ID | Requirement | Plan rule | Test | Status |
|---|---|---|---|---|
| B1 | "Consumer errors": every member writes a `consumer_error` row for every `ConsumeException` and error-handler call | 3D.2; 3D.3 `member_errors` | Codec `Given_ConsumerErrorRowInAC14Record_When_Loaded_Then_ItIsRead`; Zombie `Given_MemberErrorRowsOfEachMember_When_Judged_Then_TheyAreCountedPerMemberWithSortedDistinctCodes`; Worker `ZombieMemberTests.Given_a_non_fatal_consume_error_When_zombie_runs_Then_one_error_row_and_it_goes_on` | covered |
| B2 | "Rebalance count": "The verifier counts each member's partition-event rows per repeat, by kind" | none: revision 5's 3D.3 counts only W's `revoked` and `lost` rows in the join window (`witness_revoked`) and excludes `partition_events` | none | **G1**. Closed by 3D.3 `partition_events` (Q14 (A)), R4-9, V8 |
| B3 | Shutdown mode in a registration, stop receipt, stop-observed row: C14 names no stop, so each is a wrong record | 3D.2 (`ConsumerArtifactReader.cs` line 27 marks a C14 record with a shutdown mode or `stop-receipt.json` invalid; the codec's registration shape has no `shutdown_mode` outside stop and C04 scenarios, and `stop_observed` rows are admitted only in stop scenarios) | none for C14 | **U1**: V9 (a) to (c) |
| B4 | "Stop", "Shutdown margin", "Missing stop receipt", "Takeover timing", "Crash in sequence", "Pause" | none: C14 configures no stop, kill count or pause | none needed | not applicable |

Amendment 2:

| ID | Requirement | Plan rule | Test | Status |
|---|---|---|---|---|
| C1 | "Group settings": in C14 the witness keeps the baseline | 3D.1 plan source | A5's tests | covered |
| C2 | "Holdings": eager baseline, an `assigned` row replaces the holding | 3D.3 | V4 (iii), Fenced `Given_EagerAssignmentInTwoSteps_...` | covered |
| C3 | "Overlap": the workflow confirmed the first instance still ran; at most two subject instances | 3D.4 Overlap, Members | Fenced `Given_OverlapNotConfirmed_When_Judged_Then_InvalidWithTheOverlapReasonOnly`; Zombie `Given_WrongNumberOfRegistrations_...` | covered |
| C4 | "Zombie": role `zombie`, same `group.id`, baseline, no `group.instance.id`, in "Start order", a `zombie_consumed` row per message, no processing, then the offset store, completion receipt | 3D.2, 3D.4 | Codec `Given_C14C0RecordsWithAZombie_...`, `Given_ZombieRegistrationOutsideC14C0_...`, `Given_MalformedZombieConsumedRow_...`; Zombie `Given_ZombieWithAProcessedRow_...`, `Given_C0MemberWithoutACompletionReceipt_...` (zombie); A3, A5; Worker `ZombieMemberTests.Given_three_messages_When_zombie_runs_Then_three_zombie_rows_three_stores_and_no_processing` (row before store); the same image and identity: `charts/parchwell/tests/test_consumer_chart.py` (T1-8) | covered |
| C5 | "Zombie class" | 3D.3 `counts`, `zombie` | A8's tests; Zombie `Given_ZombieThatConsumedEveryMessage_...`, `Given_ZombieAssignedNothingAtStart_...` | covered |
| C6 | "Fenced ending" (i): the fatal row, and a receipt that names its code and time | 3D.4 | Fenced `Given_FenceReceiptWithAnotherCodeThanTheFatalRow_...`, `...WithAnotherTimeThanTheFatalRow_...`, `...WithoutAFatalRow_...`, `...BesideANonFatalErrorRowOnly_...`, `...BesideTheSecondFatalRowsCode_...` | covered |
| C7 | (ii) "consumes no further message" | 3D.4 | Fenced `Given_ProcessedRowAfterTheFatalRow_...`, `Given_ProcessedRowBeforeTheFatalRow_...`, `Given_ZombieConsumedRowAfterTheFatalRow_...` | covered; W2 |
| C8 | (iii) "disposes its consumer without calling `Close`" | worker (3A.4) | Worker `FencedEndingTests` (`CloseCalls` 0, lines 39 and 65) | covered by the worker; no row records `Close`, and the worker closes the record before `Dispose` (`ConsumerProcessingWorker.cs` line 118 on `main`), so the verifier has no evidence of it |
| C9 | (iv) "writes a fenced receipt as its last action" | 3D.2 (`rows`, `record_blobs`, `messages_processed` equal the record) | Codec `Given_FencedReceiptThatDisagreesWithItsRecord_When_Loaded_Then_TheRecordIsInvalid` (rows, blobs, processed, identity) | covered |
| C10 | (v) "After its fenced receipt the instance holds no partition" | 3D.3 `fence_takeover` (decision 7645346927) | Fenced `Given_BothInstancesFencedAndTheWitnessReceivesTheRestAfterTheOverlapsReceipt_...`, `...AtTheOverlapsReceiptTime_...`, `...OneTickBeforeTheOverlapsReceiptTime_...` | covered; no other C14 key reads a fenced instance's holding |
| C11 | (vi) a C1 subject instance that a fatal error ends has a fenced receipt | 3D.4 (decision 7647236126) | Fenced `Given_FatalRowAndOnlyACompletionReceipt_...`, `Given_FatalRowAndNoReceiptAtAll_...`, both on the first instance | covered for F; **U2**: the overlap instance, V9 (e) |
| C12 | (vii) "Everywhere else a fatal error keeps its present effect" | 3D.4 | Fenced `Given_WitnessWithAFatalRowAndItsCompletionReceipt_When_Judged_Then_TheBlockIsCompleteValid` (round 9); C0: only implicit, through `Given_MemberErrorRowsOfEachMember_...`, which reads a complete block with a fatal subject row | **U3**: explicit C0 case, V9 (d) |
| C13 | Invalid run: other than one witness, S subject instances and, in C0, one zombie | 3D.4 Members | Zombie `Given_WrongNumberOfRegistrations_...` (2, 4), `Given_C0WithTwoSubjectsAndNoZombie_...`; Fenced `Given_RoleZombieInC1_...` | covered |
| C14 | Invalid run: a kill-intent row; a subject instance without its completion receipt or, under "Fenced ending", its fenced receipt; the witness or the zombie without its completion receipt | 3D.4 Endings (stricter: exactly one receipt in C1) | Fenced `Given_AMemberWithAKillIntent_...`, `Given_SubjectInstanceWithBothReceipts_...`, `Given_SubjectInstanceWithNeitherReceipt_...`, `Given_WitnessWithoutACompletionReceipt_...`; Zombie `Given_C0MemberWithAKillIntent_...`, `Given_C0MemberWithoutACompletionReceipt_...` (zombie, witness, subject) | covered |
| C15 | Invalid run: "a member to which 'Fenced ending' does not apply wrote a fenced receipt" | 3D.4 (C14 members) | Fenced `Given_WitnessWithAFencedReceipt_...`; Zombie `Given_C0MemberWithAFencedReceipt_...` (zombie, witness, subject) | covered for C14. **G2**: the condition also binds C02 and C07, and revision 5's 3D.4 said "any member outside C14 C1", but the reader reads `fenced-receipt.json` for C14 records only (`ConsumerArtifactReader.cs` lines 63 to 69; Codec `Given_FencedReceiptBlobOfAnotherScenario_When_Loaded_Then_ItIsNotRead`). 3D.4 now says what holds; Q13 |
| C16 | Invalid run: the zombie wrote a processed row, or another member a `zombie_consumed` row | 3D.4 `consumer_zombie_invalid`; in C1 the codec rejects the row kind (`consumer_record_invalid`), 3D.2 | Zombie `Given_ZombieWithAProcessedRow_...`, `Given_NonZombieWithAZombieConsumedRow_...` (witness, subject); Codec `Given_ZombieConsumedRowInAC07Record_...` | covered |
| C17 | Invalid run: a shutdown mode other than the configuration's | 3D.2 | none for C14 | B3 (U1) |
| C18 | "which subject instance was fenced, and whether both or neither were, decides no validity" | 3D.4 | Fenced `Given_NeitherInstanceFenced_When_Judged_Then_TheBlockIsCompleteAndBothFencedObjectsAreNull`, `Given_BothInstancesFenced_When_Judged_Then_BothFencedObjectsAreSet` | covered |
| C19 | The role of each instance: F is the subject in the start snapshot, O the other | 3D.3 | A3's tests; Fenced `Given_StartSnapshotWithTheOverlapInstance_...` | covered |

`scenarios/C14/expected.yaml`, the blueprint and the decisions:

| ID | Requirement | Plan rule | Test | Status |
|---|---|---|---|---|
| D1 | Counted repeats are `complete_valid`; evidence keys `status`, `counts`, `zombie`, `member_errors`, `fenced`, `fence_takeover`, `witness_revoked` | 3D.3; J3 | V5; Phase `Given_ValidC14Blocks_When_Judged_Then_J3PassesAndTheProjectionPlacesTheFiveKeysAfterCounts` and its rejection cases | covered |
| D2 | H1 reads `zombie.held_at_start` and `zombie.consumed_messages`; H2 `member_errors.subject.rows` and `.witness.rows`; H3 `fenced.first.error_code` and `fenced.overlap`; H4 `witness_revoked.revoked_partitions` and `lost_partitions`; the recorded lines `zombie.partitions`, `fence_takeover.microseconds` and `fenced`; `loss_and_duplicates` reads `counts` | 3D.3 | V2, V4; Zombie and Fenced key tests | covered |
| D3 | `witness_revoked` window from O's registration to B ([decision 7580778876](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7580778876) point 1) | 3D.3 | V4's six boundary cases | covered |
| D4 | The `fence_takeover` anchor (point 5) | 3D.3 | V4 (i) to (x) | covered |
| D5 | J3 checks a block's shape against the configuration ([decision 7627134722](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7627134722) point 1) | 3D.3 | Fenced `Given_CompleteC0ShapedBlock_When_ReadAsC1_Then_ItFails`, `Given_CompleteC1ShapedBlock_When_ReadAsC0_Then_ItFails` | covered |
| D6 | The blueprint: K-24's consequence tested in C1; K-08's cause and KIP-848 fencing not tested | 3B.1 `text_must_state`; scope | none needed: no verifier rule | covered by the expected outcome |

Worker-side (decision 7649307020 point 5; not part of pull request 883):
- W1. Issue 886's path: a fatal error that the error handler reports during `Close` would leave a fatal row and a completion receipt, which 3D.4 makes `consumer_fenced_receipt_invalid`. Source evidence for issue 886's question 2, not a decision: Confluent.Kafka v2.16.0 `ConsumerBuilder.cs` line 203 states that the error handler "Executes as a side-effect of the Consume method (on the same thread)", while line 552 states that the revoked handler executes as a side effect of "Consumer.Consume/Close/Dispose" (S60). That `Close` does not run the error handler is inference from the difference between those two remarks; librdkafka's `Close` path was not read. Issue 886 decides it.
- W2. The same line 203 settles one point for C7's rule: the error handler runs on the thread that calls `Consume`, which is the worker's loop thread, so no fatal row can be appended while that thread processes a message, and a processed row after the fatal row is a wrong ending, not a message already in progress (confirmed by S60 for the thread; the worker's single loop, `ConsumerProcessingWorker.cs` lines 79 to 97 on `main`, read in this session).
- No other worker-side gap was found.

Not adopted (each is a check that no source above requires; listed so that Hari sees them, not proposed): the fenced receipt's `error_reason` equal to the fatal row's `reason`; `receipt_written_utc` at or after `fatal_utc`; in J3, `fatal_rows` at most `rows`, and `codes` empty exactly when `rows` is 0. Each would change a mutation target's bytes for no requirement.

#### 3D.9 Applying revision 6 to pull request 883 (decision 7649307020 point 4)

- After Hari's approval of this revision, with his thumbs-up, one `implement-plan` session applies every change of revision 6 to pull request 883 at once. It starts from pull request 883's head, `84b8ac63bba26b680d9ccca0a72cd1dbbdfdb14d` on `claude/846-c14-verifier`, pushed after round 9 ([handoff 7649457202](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7649457202)); if the head has moved, it hands off instead of rebasing this revision onto unaudited code (section 13).
- The changes: 3D.3 `partition_events` and its J3 check (under Q14 (A)); 3D.5's added sentence; V8 and V9; section 5 fixture instance (7). 3D.4's rules are already implemented at `84b8ac63`; revision 6 changes their text, not their behaviour, so no code changes for them.
- `partition_events` changes the bytes of `C14Judgement.cs` and `ConsumerPhaseEvidence.cs`, and of `ConsumerJudgement.cs` if the implementer widens `PartitionEvents` to `internal`, all mutation targets. So the M2 and M3 layout, estimates, `c5-sizing-rows.json` and the cohort `source_sha256` pins are redone by script under 3D.6, any estimate above 1400 s stops under M3, and the clean-checkout run of the `test_c5_*.py` folder at the new source commit shows exactly the seven named `ConsumerTargetBridgeTests` failures and no other (decision 7627134722 point 4). Under Q14 (B), no mutation target changes, and the layout of `7a7d69bb` stands if the review confirms that.
- One review under docs/agents/pull-requests.md rule 8: one comprehensive cold review of the whole pull request diff (the fourth comprehensive pass on pull request 883; Hari's approval of this revision is the explicit decision that rule 8 requires for a pass beyond the third), with this plan revision, 3D.8 included, as its specification. A comprehensive pass, not a focused one, because the revision's purpose is that every C14 validity rule is checked against its source in one pass. The focused-round budget is unchanged. If that review reports a P0 or P1, the session stops and hands off; no further round runs without a new decision. P2s follow rule 8's first-clean-round rule and rule 10.
- Then, as decision 7649307020 point 4 sets: push to `claude/846-c14-verifier`, request a Codex review of the head, and post the M4 handoff. The M5 sizing dispatch waits for that handoff.

#### 3D.10 Applying revision 8 to pull request 883 (decision 7654868604)

- After Hari's approval of this revision, with his thumbs-up, one `implement-plan` session continues pull request 883. It starts from the head `a308ae135ddd2c33301c006494e847fa43e7b8a6` of `claude/846-c14-verifier` (handoff 7654831462); if the head has moved, it hands off instead (section 13). It applies commit `2aa82ec30b16c934950e19943cdca77f8499606f` (the M6 work), then K9 to K13 with the tests of V10 and section 5 instances (8) to (10), then runs `renew` once under K12.4. `C14_S` stays `a308ae13`: no mutation target source changes after it (section 13), so the receipts of run 48983120817 stay bound to it. `c5-sizing-rows.json` is removed in the first commit after `C14_S` that the pull request keeps, as 2.4 item 7 requires.
- If the M6 records of `2aa82ec3` must be derived again after the artifacts of run 48983120817 expire (2026-12-13T14:34Z), the session stops and hands off; a new sizing run follows only under decision 7652315005 point 3 (decision 7654868604 point 4).
- One focused cold review under docs/agents/pull-requests.md rule 8 of the changes since `a308ae13`, the last reviewed revision, with the full pull request diff as context and this revision as its specification. It is one of the focused rounds that decision 7652315005 point 1 allows for pull request 883 (cap: 3 more rounds, for fixes of findings, without a new decision each). A P0 or P1 is fixed, and the fix reviewed, within that cap; when the cap is used up with a P0 or P1 open, or a fix needs a plan change, the session hands off to Hari (rule 8's review-budget handoff). P2s follow rule 8's first-clean-round rule and rule 10.
- How `qualified` is shown before the merge (decision 7654868604 point 2): acceptance A10 at the final head, recorded in the implementation notes and the handoff; and the required hosted `.NET verification` check green on that head, whose "Mutation runtime qualification" job runs the `test_c5_*.py` folder and `c5_runtime.py check` (section 10 (d)). Then: push to `claude/846-c14-verifier`, request a Codex review of the head in the form AGENTS.md hard safety rule 10 allows, and hand off to Hari for the merge with the A10 evidence. M7 follows the merge (Q7 (2)).

### 3E. `c14-rehearsal`

#### 3E.1 What the rehearsal must drive

The emulator keys hosts by Job name and refuses only a second apply of a running name (`rehearsal.py` lines 287 to 334), so the zombie and the overlap Jobs run as further hosts with no new command form. The C1 overlap uses the pod read form C07 uses (`pod_object`, lines 394 to 414). No pod delete, watch or log stream is used in C14. A host that exits 0 after a fenced receipt is `complete`; one that exits 1 is `failed`, and verify still runs. The rehearsal broker is Apache Kafka (`confluentinc/cp-kafka:7.5.12`, line 47; classic group coordinator, no `group.protocol` setting, lines 752 to 770), so a C1 rehearsal shows Apache Kafka's fencing (S53 describes that coordinator fencing the existing member; that this image's broker version does so is inference, not tested by any test of this plan).

#### 3E.2 Rehearsal runner

`rehearsal.py`:
- C14 rehearses the scenario, as C07: the smoke branch goes (`SMOKE_SCENARIO`, `BORROWED_SCENARIO`, `SMOKE_EVIDENCE` and `_SMOKE_MODULE`, lines 32 to 34 and 73; `smoke_module`, lines 86 to 93; the `phases` exception, lines 688 to 690; `smoke`, `smoke_reasons` and `rehearse_smoke`, lines 811 to 850; the switch at lines 852 to 854); the docstring (lines 3 to 6) names C14 as a scenario.
- No other form changes.

`test_rehearsal.py`: the C14 smoke tests (lines 252 to 348 and 1023 to 1061, and the import at line 25) are replaced by C14 scenario tests (6.5); the render loop (lines 979 to 1020) renders C14 with C14's own modes; `OVERLAP_SCENARIOS` (line 1065) gains C14. The stub host (`test_rehearsal.py` lines 63 to 64) gains a behaviour for the zombie Job, chosen by `"zombie"` in `PARCHWELL_JOB_NAME`, as `"overlap"` is today.

#### 3E.3 Rehearsal documentation

`docs/operations/rehearsal.md`: the C14 exception paragraph (line 39), the smoke notes (lines 50, 95, 131 and 141) and the scenario counts (line 58) are rewritten so that C14 is a scenario like C07; the table of emulated commands (lines 63 to 70) names C14 where it names C07; "Limits" gains: "A C14 rehearsal runs its members against Apache Kafka; which instance it fences is not evidence about Event Hubs." `docs/operations/c14-fencing-smoke.md` gains one paragraph: "From pull request 5 of plan c14-run, `Rehearsal C14` rehearses the C14 scenario, not this smoke, and this workflow's gate step passes on such a rehearsal. The smoke ran once (run 48487255371) and is not dispatched again without a decision."

## 4. Requirements

### 4A. `c14-member`

- R1-1. WHEN `scenarios/C14/scenario.yaml` is loaded, THEN the definition has window 360000, deadline 30000, `Zombies` `{C0}`, C1's overlap 60000, two subject instances and static membership `c14-subject`/`c14-witness`, no stop, no debug, and `ExpectedOverrides` as 3A.3.
- R1-2. WHEN a C14 entry has a missing or extra key, a `stop`, a `debug`, or another literal, THEN the loader fails with `consumer_processing_shape` or `consumer_processing_literal` at that key's path.
- R1-3. WHEN the worker starts with role `zombie` for C14 C0 and Job `<run>-c0-r<n>-consumer-zombie`, THEN it validates; for any other scenario, phase or Job name, role `zombie` throws `consumer_identity_invalid`.
- R1-4. WHEN the zombie consumes a message, THEN it appends exactly one `zombie_consumed` row (3A.4 Z2), stores the offset, and appends no `processed` row; its completion receipt has `messages_processed` 0.
- R1-5. WHEN a C14 C1 subject receives a fatal error from `Consume` or from the error handler, THEN F1 to F6 hold: one fatal row, no further message processed, no `Close` call, the fenced receipt as the last write, exit 0.
- R1-6. WHEN a fatal error occurs for any member to which `FencedEnding` does not apply, THEN today's path runs unchanged.
- R1-7. WHEN the zombie's plan is built, THEN its `group.instance.id` is null and its settings are the baseline, in C0 and in any configuration.
- R1-8. WHEN the chart renders C14 C0 `consumer-zombie`, THEN it renders one Job named `<run>-c0-r<n>-consumer-zombie` with `ConsumerProcessing__Role` `zombie`, equal to the witness Job of the same values except name and role; WHEN any other scenario or C14 C1 is given that mode, THEN the schema rejects it. WHEN C14 C1 is given `consumer-overlap`, THEN it renders; C14 C0 with that mode is rejected.

### 4B. `c14-scenario`

- R2-1. WHEN `scenarios/C14/expected.yaml` is read, THEN its bytes equal 3B.1's block in this plan file at the commit Hari's approval names; WHEN they differ by any byte, THEN A2 fails.
- R2-2. WHEN the load generator starts for C14 C0 or C1 with configuration equal to phase, THEN it accepts; another configuration is rejected as today.

### 4C. `c14-workflow`

- R3-1. WHEN a C14 C0 repeat runs, THEN the subject, witness and zombie Jobs are applied in that order, readiness requires three disjoint assigned sets covering 0 to 31, and all three are waited for, collected and deleted.
- R3-2. WHEN readiness runs with two members, THEN every result equals today's for the same rows.
- R3-3. WHEN a C14 C1 repeat runs, THEN no pod watch, log stream, pod delete or `pod-stop.json` occurs; the overlap is scheduled 60 s after `start_line_returned_at`, applied only when `first_running` is true, and `overlap-start.json` has C07's keys with dialect `c14_overlap_start`.
- R3-4. WHEN the overlap render fails in C14 C1, THEN the repeat is skipped with `consumer_overlap_render_failed` before the start line and the members are stopped.
- R3-5. WHEN the C14 C1 verify Job is rendered, THEN it carries `consumer_overlap_confirmed` and `consumer_overlap_started_utc` from that file; an unreadable file gives verify `render_failed`.
- R3-6. WHEN `budget('C14', phase)` and `worst_case_seconds('C14')` are read, THEN they equal Q3's decided values and the computed sum is at most the reserve.
- R3-7. WHEN `scenario.yml` is read, THEN C14 appears at exactly the places of 3C.1, and nothing else changed.
- R3-8. WHEN a C14 repeat is archived, THEN the zombie's records are archived with role `zombie` and the overlap evidence with its dialect.

### 4D. `c14-verifier`

- R4-1. WHEN a C14 C0 record set holds a `zombie` registration, `zombie_consumed` rows and completion receipts for all three members, THEN it reads; a zombie role or row elsewhere is `consumer_artifact_invalid` or `consumer_row_kind` as today.
- R4-2. WHEN a delivered, consumed message in the window has no processed row, a zombie-consumed row, and an observed group offset above its offset, THEN it counts in `zombie.consumed_messages` and not in `committed_never_processed`; WHEN the observed offset is at or below its offset, or it has no zombie-consumed row, THEN it counts in `committed_never_processed`.
- R4-3. WHEN the endings, members, fidelity or fenced receipts break 3D.4, THEN the reason is exactly as 3D.4 names it.
- R4-4. WHEN a C14 C1 block is complete, THEN `fenced`, `fence_takeover` and `witness_revoked` follow 3D.3 exactly, including the `not_fenced`, `different_nodes` and `no_reassignment` cases.
- R4-5. WHEN J3 reads a complete C14 block, THEN it requires the five keys in order with 3D.3's shapes; an incomplete or invalid block carries none.
- R4-6. WHEN any other scenario is judged, THEN every block, count, key and reason is unchanged.
- R4-7. WHEN the mutation route runs, THEN 3D.6 M1 to M7 and 3D.7 hold: every added shard name is a row of `verifier-c5-mutation-companion2.yml` and of no other workflow, at most 156 names are added, and the coordinator and first companion workflows and `CAMPAIGN_LIMITS` are unchanged.
- R4-8. WHEN `check` runs at a head under the C14 rule whose second companion, coordinator, validator, companion or limits differ from 3D.7 K4 by any byte or row, or at a head not under the C14 rule that has a second companion, THEN it does not report `qualified`.
- R4-9 (Q14 (A)). WHEN a C14 block is complete, THEN it carries `partition_events` with exactly the member keys of its `member_errors`, each with exactly `assigned`, `revoked` and `lost` counted as 3D.3 states; WHEN J3 reads a complete C14 block without it, with other member keys, or with a count that is not a nonnegative integer, THEN J3 fails; an incomplete or invalid C14 block carries no `partition_events`.
- R4-11 (K9). WHEN `additive_bridge(head, CONSUMER_BRIDGE)` runs at a head under the C14 rule, THEN `layout_matches` is true exactly when K9.1, K9.2 and every other item of `layout_matches` hold; WHEN it runs at a head not under the C14 rule, THEN `layout_matches` is computed as at `main` `f912b687`.
- R4-12 (K10, K11). WHEN a retained context on the additive path at a head under the C14 rule holds a `COMPANION2_WORKFLOW` assessment that meets every condition of K10, THEN `additive_assessment_errors` adds no error for that key; WHEN any condition fails, or `bridge.c14` is false, THEN it returns `{'unaccounted_inputs'}` as today. WHEN the `consumer-repeat-extension` context's `CONFIG_PATH` change meets every condition of K11, THEN `provenance_errors` adds no `invalid_renewal` for it; WHEN any condition fails, THEN it adds `invalid_renewal` as today.
- R4-13 (K12). WHEN `renew` runs at a head under the C14 rule whose only non-renewable changes are the two K12.1 admits, THEN it writes every assessment `check` needs and reports `renewed`, and the written file makes `check` report `qualified`; WHEN any other non-renewable input changed, THEN it raises `not renewable: ` with that path; WHEN the head is not under the C14 rule, THEN it raises as today.
- R4-14 (K13, A10). WHEN pull request 883's final head is checked, THEN `c5_runtime.py check` reports `qualified`, with and without `--base`, and the `test_c5_*.py` folder runs with no failure and no error, the seven `ConsumerTargetBridgeTests` of decision 7627134722 point 4 included.
- R4-10. WHEN a C14 record has a registration with `shutdown_mode`, a `stop-receipt.json`, or a `stop_observed` row, THEN the reader marks it invalid: a registration with `shutdown_mode` fails the codec's closed shape (`consumer_registration_invalid`), and a stop receipt or a `stop_observed` row makes the record invalid (`consumer_record_invalid`); WHEN a C14 C0 member or a C14 C1 witness has a fatal `consumer_error` row and its completion receipt and nothing else is wrong, THEN the block is `complete_valid`; WHEN the C14 C1 overlap instance has a fatal row and only a completion receipt, THEN the reasons are exactly `consumer_fenced_receipt_invalid`.

### 4E. `c14-rehearsal`

- R5-1. WHEN the rehearsal runs C14, THEN it rehearses C0 and C1 of the scenario through `consumer_repeat` and the verifier, as C07, and counts a configuration only when verify returns 0 and both statuses are `complete_valid`.
- R5-2. WHEN the rehearsal runs, THEN every command the C14 repeat issues is an existing emulated form.

## 5. Invariants and safety rules

- No pull request dispatches a workflow. Every dispatch is Q7's, after the merges, with its own decision and thumbs-up where AGENTS.md hard safety rule 8 requires.
- At most two subject instances run at once (ADR-022 Amendment 2 "Overlap"); the overlap Job is applied only after `first_running` is true.
- The zombie never writes a `processed` row; no other member writes a `zombie_consumed` row (enforced by the worker's role and by 3D.4).
- No secret, token, connection string, tenant or subscription ID enters any record, receipt or evidence file (hard safety rule 7). The fenced receipt's `error_reason` is librdkafka's reason text, as the existing `consumer_error` row's `reason` is.
- Every existing scenario's behaviour, records and verifier output are unchanged (R1-6, R3-2, R4-6).
- Standing fixture rule (plan-pr skill "Plan rules" 2): when an existing test's fixture is rejected by a check this plan adds or extends, the implementer does exactly one of (a) change the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; (b) where invalid input is the test's purpose, keep the input and change the expected values to exactly what the plan's checks produce. No case is removed, no assertion loosened and no check changed beyond this plan. The implementation notes list each change with the check that forces it; the cold review and Codex review check each. Planned instances: (1) `test_consumer_chart.py`'s member and verifier case counts gain the C14 cases; (2) `test_rehearsal.py` line 330's `assertNotIn('C14', phase.SCENARIOS)` becomes `assertIn`, because 3C.2 adds C14; (3) the C14 smoke rehearsal tests of `test_rehearsal.py` (3E.2) assert behaviour this plan removes, so they are replaced, not loosened: each smoke test's purpose (counting rule, failed run, unsupported command, emulated forms) gets a C14 scenario test with the same purpose in 6.5; (4) every test that pins a list this plan extends (scenario lists, mode enums) changes only by the added entry; (5) `test_c5_runtime.py` `SecondCompanionSupportTests.test_input_maps_of_the_head_equal_the_base_maps_while_the_second_companion_is_absent` (lines 308 to 312 at `ce4a53ed`) compares `input_maps('HEAD')` and the working-tree `c5-runtime-qualification.json` with those at `fc5a74902935d1436a9358438c3c587b4bf4981b`, which `c14-verifier` changes by design (3D.6, 3D.7). Under (a), with the check's P2-1 text: both calls become `profile_module.input_maps(ref, {key: value for key, value in profile_module.workflow.TARGETS.items() if key != 'consumer-c14'})` for `ref` in `('5cc7a17f02a50da936a1ca416fbbe65095011779', self.BASE)`, because `input_maps` otherwise reads `C14Judgement.cs` at commits where it does not exist (`c5_runtime.py` lines 662 to 666); and the qualification comparison reads `profile_module.blob('5cc7a17f02a50da936a1ca416fbbe65095011779', qualification)` in place of the working-tree file. Both `assertEqual`s keep their meaning and hold, as they did at `5cc7a17f` (the merge of pull request 876), the boundary the test was written for; (6) `test_c5_workflow.py`'s matrix partition assertion (lines 1440 to 1448 at `ce4a53ed`: `self.assertEqual([178, 146 + 101], list(map(len, matrices)))` and the loop that puts every shard of an `EXPECTED_COMPANION_TARGETS` target in the first companion), with the check's P2-2 text: `matrices` also reads `.github/workflows/verifier-c5-mutation-companion2.yml`; the expected coordinator rows are unchanged; the expected first-companion rows are the shards of `EXPECTED_COMPANION_TARGETS` targets whose names exist at `C07_S`; the expected second-companion rows are the added names of 3D.6 M2 in `SHARDS` order, each with its `SHARDS` target; the length assertion becomes `[178, 146 + 101, <number of added names, as M4's handoff lists it>]`; the `shards` literal of the same test gains only the added entries. Also (check 7612889612 P2-1, adopted by approval 7613840328): `CommittedContractTests.test_literal_targets_parts_and_shards_match_code_config_and_workflow`'s `targets` literal entries `('VerifyRun/Consumer/Judgement/ConsumerJudgement.cs', 53)` and `('Judge/ConsumerPhaseEvidence.cs', 40)` become the counts `TARGETS` has at `C14_S`, and the literal gains the `consumer-c14` entry with M1's path and its count; `EXPECTED_PRIMARY_CUTS`'s `consumer-judgement` and `consumer-phase-evidence` entries become the cuts `PRIMARY_CUTS` has at `C14_S`, and it gains the `consumer-c14` entry with M3's cuts; in `test_exact_unmocked_layout_selectors_and_static_owners`, `self.assertEqual(324 + 101, len(set(EXPECTED_JOB_NAMES)))` becomes `self.assertEqual(324 + 101 + <number of added names, as M4's handoff lists it>, len(set(EXPECTED_JOB_NAMES)))`, `self.assertEqual(34, len(set(original_paths)))` becomes `35`, the partition loop also reads `.github/workflows/verifier-c5-mutation-companion2.yml` with the expected rows of this instance, and `EXPECTED_JOB_NAMES` gains only the added names, at the positions `SHARDS` gives them. (7) (revision 6, under Q14 (A) only) every existing test that builds a complete C14 block, or asserts the key list of a judged complete C14 block, changes only by the added `partition_events` key: a fixture gains it with the V8 shape, and a key-list assertion gains `partition_events` at its place, after `counts` (for example `Given_ValidC1_When_Judged_Then_CompleteWithTheFiveKeysAndZombieNull`, `Given_ValidC0_When_Judged_Then_CompleteWithTheFiveKeysAndTheThreeC1KeysNull`, and the C14 block builder of `ConsumerPhaseJudgeTests.cs`). Revision 8 (K13; handoff 7654831462 item 5), each test at `2aa82ec3`: (8) `C06LedgerTests.test_exact_runner_pair_exists_only_with_the_pin` (`test_c5_runtime.py` lines 8509 to 8535), under (a): `unset()` also patches `C14_RUNNER_EXECUTION_SHA256` to `None`, so its first assertion keeps its boundary (no pin, no added pair); and the test gains, after its C07 block, one block in the same form: with the C06, C04, C02 and C07 pins `'a' * 64` to `'d' * 64` and `C14_RUNNER_EXECUTION_SHA256` `'e' * 64`, each of `CONSUMER_RUNNER_EXECUTION_SHA256`, `'a' * 64`, `'b' * 64`, `'c' * 64` and `'d' * 64` paired with `'e' * 64` is in `exact_timing_pairs(RUNNER)`. (9) `RenewalCitationsTests.test_renewal_citations_reports_exact_bridge_rules_by_head` (line 8549): the `'HEAD'` case's `runner_citations` gain, at the end, `'items/846/plan-c14-run.md'` and `'issues/846#issuecomment-7599444627'` (`C14_RUNNER_CITATIONS`, which `consumer_runner_citations` adds for a head under the C14 rule); no other expected value changes. (10) `ConsumerTargetBridgeTests.test_consumer_bridge_replaces_no_module_global` (lines 5345 to 5355): `count` counts only the shards of `self.paths` whose name is a row of the first companion at `C07_S` (`runtime.workflow_matrix(runtime.blob(runtime.C07_S, runtime.COMPANION_WORKFLOW))`), and the test gains `self.assertEqual(101, count)`; the assertion `{runtime.WORKFLOW: 178, runtime.COMPANION_WORKFLOW: 146 + count}` keeps its form (247); and it gains an assertion that the rows of `runtime.COMPANION2_WORKFLOW` at `self.head` are exactly the other shards of `self.paths` and of `consumer-c14`, in `SHARDS` order (25 rows). Instances (9) and (10) change expected values because K9 and the C14 constants change what the code returns at `HEAD`, not because a fixture was rejected; each keeps its assertion exact and removes no case.

## 6. Test map

### 6.1 `c14-member`

- T1-1 (R1-1), `C14ConsumerProcessingDefinitionTests.cs`: load the committed file; assert each value of R1-1, `EveryMemberSettings` false, and the overrides `["EnrichmentConsumer:session.timeout.ms=120000"]` for C1, `[]` for C0.
- T1-2 (R1-2): one case each: C0 `zombie: false` (`consumer_processing_literal`); C0 with an extra `stop` (`consumer_processing_shape`); C1 without `static_membership` (shape); C1 `subject: c06-subject` (literal); C1 `overlap.after_start_line_ms: 59999` (literal); C1 `subject_instances: 3` (literal); C1 with `debug: cgrp` (shape).
- T1-3 (R1-3), `ConsumerProcessingWorkerTests.cs`, a theory: (`C14`, `C0`, `zombie`, `c14-1-1-c0-r2-consumer-zombie`, pod `...-abcde`) passes; (`C14`, `C1`, `zombie`, `c14-1-1-c1-r2-consumer-zombie`) throws `consumer_identity_invalid`; (`C07`, `C0`, `zombie`, `...-c0-r2-consumer-zombie`) throws; (`C14`, `C1`, `subject`, `c14-1-1-c1-r2-consumer-overlap`) passes; (`C14`, `C0`, `subject`, `...-c0-r2-consumer-overlap`) throws.
- T1-4 (R1-4), `ZombieMemberTests.cs`, with the existing fake consumer and store: three messages (partitions 3, 3, 7; offsets 10, 11, 4) give three `zombie_consumed` rows with those partitions and offsets, row sequences contiguous, `StoreOffset` called three times in order, no `processed` row, no delay elapsed on the fake clock, and a completion receipt with `messages_processed` 0. A non-fatal consume error (code -185) gives one `consumer_error` row and the zombie goes on.
- T1-5 (R1-5), `FencedEndingTests.cs`: (a) `Consume` throws a fatal `ConsumeException` with code 82 after two processed messages: rows end with one `consumer_error` (`consume`, 82, `is_fatal` true); `Close` is not called; `Dispose` is called once; `fenced-receipt.json` holds `error_code` 82, `fatal_utc` equal to the row's `event_utc`, `messages_processed` 2; no `completion.json`; exit 0. (b) The error handler receives a fatal `Error` (82) while `Consume` returns a message: that message is not processed and has no row; the receipt names the handler row; exit 0. (c) Two fatal rows (handler then consume): the receipt names the first. (d) The fenced receipt upload fails: exit 1 with `consumer_fenced_receipt_failed`.
- T1-6 (R1-6): the same fatal `ConsumeException` for a C14 C1 witness, a C14 C0 member and a C07 subject: today's path (one row, `Close` attempted, no receipt, exit 1, `consumer_fatal_error`).
- T1-7 (R1-7): plan source for role `zombie` in C14 C0 gives `GroupInstanceId` null and the baseline settings; for role `witness` in C14 C1, `c14-witness`; for role `subject`, `c14-subject` and `session.timeout.ms` 120000.
- T1-8 (R1-8), `test_consumer_chart.py`: `member_cases` yields C14 C0 `consumer-subject`, `consumer-witness`, `consumer-zombie` and C14 C1 `consumer-subject`, `consumer-witness`, `consumer-overlap` for repeats 1 and 5; a new `c14_zombie_render` asserts the R1-8 equality; bad cases: `case('C14', 'C1', 'consumer-zombie')`, `case('C07', 'C0', 'consumer-zombie')`, `case('C14', 'C0', 'consumer-overlap')`; the C14 C1 verify case requires the two overlap values and C14 C0 verify rejects them.
- T1-9: `EnrichmentScenarioPackagingTests` and `ChartContractTests` admit C14 (fixture rule item 4).
- T1-10: `FileConsumerRecordStore` writes `fenced-receipt.json` once with the F5 content, and a second write of it fails as a second `completion.json` write does.

### 6.2 `c14-scenario`

- T2-1 (R2-1): A2 (its byte comparison of `scenarios/C14/expected.yaml` with 3B.1's block; decision 7580778876 point 2, option (b)).
- T2-2 (R2-2), `C03AdmissionTests.cs`: (`C14`, `C0`, `C0`) and (`C14`, `C1`, `C1`) accepted; (`C14`, `C1`, `C0`) rejected.

### 6.3 `c14-workflow`

`test_consumer_repeat.py`, a C14 test class with the existing scripted runner and fake clock:
- T3-1 (R3-1): C0 applies subject, witness, zombie in that order; readiness with three disjoint sets covering 0 to 31 is ready; with sets {0..10}, {11..21}, {21..31} it is `overlap`; with {0..10}, {11..21}, {22..30} it is `coverage`; with two registrations it is `member_count`; the zombie is waited for, collected and deleted.
- T3-2 (R3-2): every existing readiness case keeps its result (unchanged tests).
- T3-3 (R3-3): C1 issues no `--watch`, no `kubectl logs -f`, no pod delete, writes no `pod-stop.json`; the overlap pod read runs at `start_line_returned_at` + 60 s; `first_running` false applies nothing and writes `confirmed` false; the file has C07's keys and dialect `c14_overlap_start`.
- T3-4 (R3-4): a failed overlap render skips with `consumer_overlap_render_failed` before the start line.
- T3-5 (R3-6): `budget('C14', 'C0')` and `budget('C14', 'C1')` equal Q3's values; `worst_case_seconds('C14')` equals the implementer's computed value and is at most the reserve.
- T3-6 (R3-5), `test_phase.py`: C14 C1 verify values carry the two overlap values from a written file; an unreadable file gives `render_failed`; C14 C0 verify carries none.
- T3-7 (R3-7), `test_workflow.py`: the options list and each place of 3C.1.
- T3-8 (R3-8), `test_archive_consumer.py`, `test_archive_config.py`, `test_archive_pack.py`: C14 C0 archives the zombie with role `zombie`; C14 C1 archives `overlap-start.json`.

### 6.4 `c14-verifier`

Each case builds records with the existing test builders; "valid C0" means three registrations, the zombie with baseline settings, completion receipts, and a start snapshot of three members; "valid C1" means two subject instances and the witness on one node, `OverlapConfirmed` true.
- V1 (R4-1): valid C0 reads; a `zombie_consumed` row in a C07 record is `consumer_record_invalid`; role `zombie` in C14 C1 is `consumer_registration_invalid`.
- V2 (R4-2), boundaries: observed offset of partition 3 is 12; zombie rows at (3, 10) and (3, 11): both count as zombie (`consumed_messages` 2); at (3, 12) with a zombie row: observed 12 is not greater than 12, so `committed_never_processed` 1; a message at (5, 4) with no zombie row and no processed row: `committed_never_processed`; a C07 block with the same rows except role: unchanged counts.
- V3 (R4-3): one case each: the zombie with a `processed` row (`consumer_zombie_invalid`); the witness with a `zombie_consumed` row (`consumer_zombie_invalid`); the witness with a fenced receipt (`consumer_fenced_receipt_invalid`); a C0 member with a fenced receipt (`consumer_fenced_receipt_invalid`); a fenced receipt with `error_code` 25 and a fatal row with 82 (`consumer_fenced_receipt_invalid`); a fenced receipt and a `processed` row after the fatal row (`consumer_fenced_receipt_invalid`); a C1 subject with both a completion and a fenced receipt (`consumer_stop_invalid`); a C1 subject with neither (`consumer_stop_invalid`); a zombie with `group.instance.id` set (`consumer_configuration_mismatch`); C0 with two registrations (`consumer_registration_invalid`); C1 with `OverlapConfirmed` false (`consumer_overlap_unconfirmed`).
- V4 (R4-4): valid C1, F fenced (82) at T (its fatal row). (i) Smoke shape: O registered at T - 3 s and assigned F's partitions 0 to 15 at T - 2.058 s: `fenced.first` `{82, T}`, `overlap` null, `fence_takeover.microseconds` -2058000, reason null. (ii) O assigned 0 to 15 at T + 2.5 s: 2500000. (iii) O assigned 0 to 14 at T + 2 s and 0 to 15 at T + 3 s (eager: each row replaces; the earliest row whose union holds 0 to 15 counts): 3000000. (iv) An assigned row of O before O's registration time is not considered (boundary: at the registration time it counts). (v) Neither fenced: `not_fenced`. (vi) F on another node: `different_nodes`. (vii) Nobody ever assigned 0 to 15: `no_reassignment`. (viii) Both fenced: both objects set. (ix) O registered at T - 6 s and assigned 0 to 15 at T - 2.0580005 s (an `event_utc` with a 100-nanosecond digit): `fence_takeover.microseconds` -2058000 and reason null (truncation toward zero; a floor would give -2058001). `witness_revoked`, with F, O and W registered at R_F, R_O and R_W, R_F the earliest, and B = R_F + 360000 ms: a W `revoked` row of one partition at R_O (lower boundary, counted: `revoked_rows` 1, `revoked_partitions` 1); one at R_O minus 1 microsecond (not counted: 0, 0); one at B minus 1 microsecond (counted: 1, 1); one at B (not counted: 0, 0); W's close-time `revoked` row of its 16 partitions at R_W + 360000 ms + 0.5 s, after B (not counted: 0, 0); a W `lost` row of one partition at B minus 1 microsecond (counted: `lost_rows` 1, `lost_partitions` 1). Each case holds one such row beside W's start `assigned` row.
- V5 (R4-5): J3 accepts the complete C0 and C1 blocks of V2 and V4; rejects a block missing `zombie`, one with an extra key, one with `zombie` present in C1, and an invalid block carrying `fenced`. Revision 6, under Q14 (A): J3 also rejects a complete C14 block without `partition_events`, one whose `partition_events` in C0 has the key `overlap` in place of `zombie`, one with `lost` -1, one with a fourth count key, and an `invalid` block that carries `partition_events`.
- V6 (R4-6): the existing verifier tests pass unchanged.
- V7 (R4-7, R4-8): `test_c5_runtime.py` cases for the C14 rule, in the form of the C07 rule's, with synthetic commits: with the constants `None`, every head gives the result at `ce4a53ed`; a runner that adds a key other than `consumer-c14` is rejected; a changed cohort loop is rejected. Layout (K4): a second companion with exactly the added names in `SHARDS` order is admitted; one missing an added name, one with an extra row, one with the rows out of `SHARDS` order, one whose name line is unchanged, and one with 157 added names are each rejected; a first companion with one added row is rejected; a `CAMPAIGN_LIMITS` value other than 178 and 247 is rejected; a coordinator or validator whose bytes at the head differ from those at `C14_S` by one byte is rejected; a tree whose `C07_S` carries the pinned bytes instead of the pre-875 bytes is rejected. K7: a timing context of a target outside the three, recorded before `C14_S`, links at a head under the C14 rule, and the same context with one other shared input changed does not; a head with a second companion that is not under the C14 rule is not `qualified`.
- V8 (R4-9, Q14 (A)). Valid C0 in which, after the start snapshot, the subject has a `revoked` row of its partitions and then an `assigned` row, the witness has a `lost` row of one partition, and the zombie has only its first `assigned` row: `partition_events` is `{"subject": {"assigned": 1, "revoked": 1, "lost": 0}, "witness": {"assigned": 0, "revoked": 0, "lost": 1}, "zombie": {"assigned": 0, "revoked": 0, "lost": 0}}`, keys in that order. Valid C1 of V4 (i), with O's second `assigned` row (0 to 14) after its first and W's close-time `revoked` row: `{"subject": {"assigned": 0, "revoked": 0, "lost": 0}, "witness": {"assigned": 0, "revoked": 1, "lost": 0}, "overlap": {"assigned": 1, "revoked": 0, "lost": 0}}`. The block's keys run `counts`, `partition_events`, `zombie`, `member_errors`, `fenced`, `fence_takeover`, `witness_revoked` (3D.3); the projection (J3) writes `partition_events` at its `ProjectedNames` place.
- V9 (R4-10; 3D.8 U1 to U3). Five cases: (a) `C14ArtifactCodecTests.cs`: a C14 C1 subject registration that carries `shutdown_mode` `close` is read as invalid (`RegistrationInvalid` true, diagnostic `consumer_registration_invalid`); (b) a C14 C0 witness with `stop-receipt.json` beside its completion receipt: `RecordInvalid` true (diagnostic `consumer_record_invalid`); (c) a C14 C1 subject record with a `stop_observed` row: `RecordInvalid` true; (d) `ConsumerZombieJudgementTests.cs`: valid C0 in which the subject has one `consumer_error` row (source `consume`, code -168, fatal) and its completion receipt: status `complete_valid`, reasons empty, `member_errors.subject.fatal_rows` 1; (e) `ConsumerFencedJudgementTests.cs`: valid C1 with F fenced as in V4 (i), and the overlap instance with one fatal `consumer_error` row (code 82) and only its completion receipt: reasons exactly `["consumer_fenced_receipt_invalid"]`. None of the five changes a mutation target's bytes.
- V10 (R4-11 to R4-14; revision 8), in `test_c5_runtime.py`, in the form of the existing `ConsumerTargetBridgeTests` and C07 rule tests, with the real head or synthetic commits as those tests use:
  - K9: at the C14 head, `additive_bridge(head, CONSUMER_BRIDGE).layout_matches` is `True`; it is `False` when the second companion lacks one added name; when one added name is moved from the second companion into the first and the first companion's limit is raised by 1 (248); when `CAMPAIGN_LIMITS` gives the first companion 248 with the rows unchanged; and when the second companion's rows are out of `SHARDS` order. At the same head with `c14_descends` patched to return `False`, `layout_matches` is `False` (the rule of `main` needs 272 rows), which shows the old rule is unchanged.
  - K10: for the retained context of `b10-final-projection-codec-crossing` at the C14 head, with a `COMPANION2_WORKFLOW` assessment whose `current_sha256` is `c14_companion2_digest(head)` and whose basis holds both `C14_RUNNER_CITATIONS`: `additive_assessment_errors` returns `set()`. Each of these returns `{'unaccounted_inputs'}`: `current_sha256` with its last hex digit changed; a basis without `issues/846#issuecomment-7599444627`; no assessment item; `bridge.c14` false; the prior ledger holding a `COMPANION2_WORKFLOW` value.
  - K11: for the `consumer-repeat-extension` context at the C14 head with its `CONFIG_PATH` assessment, `provenance_errors` has no `invalid_renewal`; it has `invalid_renewal` with `shard` `consumer-judgement-p1` and the same change; with the measured `CONFIG_PATH` value replaced by `'f' * 64`; and with `c14_measurement_layout` patched to return `None`.
  - K12: on a copy of the qualification file at the C14 head with the K10 and K11 assessments removed, `renew` returns status `renewed`, lists `COMPANION2_WORKFLOW` and `CONFIG_PATH` among `renewed`, and the written file gives `check` `qualified`; with `.config/dotnet-tools.json` also changed it raises `ValueError` `not renewable: .config/dotnet-tools.json`; with `c14_descends` patched to return `False` it raises `ValueError` starting `not renewable: ` and naming `COMPANION2_WORKFLOW`'s path.
  - K13: section 5 instances (8) to (10), and the seven named `ConsumerTargetBridgeTests`, pass.

### 6.5 `c14-rehearsal`

- T5-1 (R5-1), `test_rehearsal.py`: a C14 runner with stub hosts (`subject`, `witness`, `zombie` exit 0 in C0; in C1 `subject` exits 0 after a scripted fenced receipt, `overlap` and `witness` exit 0) and a scripted verdict `complete_valid` gives `counted` for both configurations and `result` `pass`; with the subject exiting 1 and a scripted `invalid` verdict, `not_counted`.
- T5-2 (R5-2): every argv of one scripted C0 and one C1 repeat passes `dispatch` of an emulator subclass without returning 97 (`UNSUPPORTED_EXIT`), in the form of the removed `C14EmulatedFormsTests`.
- T5-3: `test_rehearsal_jobs_render_with_pinned_helm` renders C14 C0 with `consumer-zombie` and C14 C1 with `consumer-overlap`.

## 7. Deployment assumptions

How evidence was taken: the smoke was idle (no producer) on fresh connections; the C07 run was under load (30 per second) on fresh connections. A C14 run is under load (4 per second) on fresh connections.
- D1. Three consumer pods (each requesting 500m CPU and 1Gi, `_consumer.tpl` resources) schedule together on the single `workload` node. Evidence, live-fact reads (docs/agents/factory-planning.md "Live facts"): REST `actions/runs/48487255371` (the C14 smoke, created 2026-12-10T06:25:41Z, `success`, head `3902ed53`), artifact 16375373477 downloaded through the REST API and read 2026-12-10 by the revision 2 planning session and again by [check 7579379822](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7579379822) (not repeated in this revision's session): in each of the three trials the first, witness and overlap members ran on node `aks-workload-29100019-vmss00001u`. The smoke plan's D1 records the same for the C07 run 48279696553 under load. `infra/cluster/aks.tf` lines 43 to 45 make `workload` one node. That C14 C0's zombie and C1's overlap schedule the same way is inference from those runs. If a pod does not schedule, the repeat is invalid (`consumer_registration_invalid`), not wrong. Accepted by name by Hari ([decision 7580778876](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7580778876) point 12, Q8).
- D2. The smoke's fencing result transfers to C14 C1: the smoke used scenario C06 C1's shape (subject `session.timeout.ms` 120000, `debug` `cgrp`, idle, instance IDs `c06-subject`/`c06-witness`); C14 C1 differs by its instance IDs, no `debug`, and load. Evidence: none beyond the smoke; inference. H3 is the test of it, so a different result is a finding, not a wrong publication. Accepted by name by Hari ([decision 7580778876](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7580778876) point 12, Q8).
- D4. A three-run mutation campaign (coordinator, first and second companion) completes on hosted runners, and its first live run is the acceptance of 3D.6 M7. Evidence: none live; the issue 875 acceptance campaign ran the two-run path only (control action 7612329036, run 48721431206, 2026-12-11, conclusion `success`, `measurement_complete` true); the three-run path is covered offline by pull request 876's tests (`test_c5_campaign.py`, `test_c5_companion_artifacts.py`, `test_c5_workflow.py` at `ce4a53ed`). A slower campaign is still valid mutation evidence (docs/operations/verifier-mutation.md line 37). Accepted by name by Hari on this issue ([decision 7612689430](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7612689430) point 2, Q12), as on issue 875 ([approval 7602307731](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/875#issuecomment-7602307731) point 4, A2).
- D3. In the smoke the fatal error reached the worker through `Consume` (every trial's first-instance `consumer_errors` hold source `consume` only; artifact 16375373477, read above) and no error-handler row was written. F2 covers the handler path anyway; which path Event Hubs' fence takes under load is not known, and both are tested offline (T1-5).

## 8. Acceptance commands

- A1 (`c14-member`): `./scripts/verify-dotnet.sh --project Parchwell.Scenarios.Tests`, `--project Parchwell.Enrichment.Tests` and `--project Parchwell.ArchitectureTests`, cited as partial runs (docs/agents/pull-requests.md "Verification gates" step 1); `bash charts/parchwell/tests/check.sh` with `PARCHWELL_TOOLS_DIRECTORY` set by `bash infra/scripts/lifecycle/install-tools.sh <directory> ci`, ending with `consumer chart acceptance passed: ...`; `npm run check:docs`.
- A2 (`c14-scenario`): `./scripts/verify-dotnet.sh --project Parchwell.LoadGen.Tests` (partial run); `npm run check:docs`; and the byte comparison of R2-1 (decision 7580778876 point 2), run from the repository root with `APPROVED` set to the full commit SHA that Hari's approval of this plan names, after `git fetch origin claude/846-plan`:

  ```
  APPROVED=<commit SHA named by Hari's approval> python3 -I - <<'EOF'
  import os, re, subprocess, sys
  plan = subprocess.run(["git", "show", os.environ["APPROVED"] + ":items/846/plan-c14-run.md"], capture_output=True, check=True).stdout
  section = plan.split(b"\n#### 3B.1 ", 1)[1].split(b"\n#### 3B.2 ", 1)[0]
  block = re.search(rb"\n```yaml\n(.*?)```\n", section, re.S).group(1)
  committed = open("scenarios/C14/expected.yaml", "rb").read()
  if committed != block:
      sys.exit("scenarios/C14/expected.yaml differs from 3B.1 at " + os.environ["APPROVED"])
  print("scenarios/C14/expected.yaml equals 3B.1 at " + os.environ["APPROVED"] + ", " + str(len(block)) + " bytes")
  EOF
  ```

  It must print `scenarios/C14/expected.yaml equals 3B.1 at <SHA>, <n> bytes` and exit 0; the implementation notes record the output.
- A3 (each): `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --base BASE_SHA --head HEAD_SHA --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` prints `not_applicable` or, after `renew` (3A.7), `qualified`, for every pull request except `c14-verifier`; for `c14-verifier` it prints `qualified` only after M6, and also without `--base`, as on `main`. Recorded in the implementation notes.
- A4 (`c14-workflow`, `c14-rehearsal`): `python3 -m pytest infra/scripts/phase/tests infra/scripts/tests -q`; `bash infra/scripts/lifecycle/check-offline.sh`; `npm run check:docs`.
- A5 (`c14-verifier`): `./scripts/verify-dotnet.sh --project Parchwell.Verifier.Tests` (partial run); `python3 -m unittest discover -s tests/Parchwell.Verifier.Tests/Mutation -p 'test_c5_*.py'` on a clean checkout of `C14_S` with full history (M4), and again at the final head; `git diff --exit-code ce4a53ed2223c3fef05d351ed9a0a4e05f93e655 HEAD -- .github/workflows/verifier-c5-mutation.yml .github/workflows/verifier-c5-mutation-companion.yml .github/workflows/verifier-c5-sizing.yml tests/Parchwell.Verifier.Tests/Mutation/c5_campaign.py tests/Parchwell.Verifier.Tests/Mutation/c5_companion_artifacts.py tests/Parchwell.Verifier.Tests/Mutation/c5_sizing_rows.py` exits 0; and a script, recorded in the implementation notes, that rebuilds the second companion file from the first companion and the added names as 3D.6 M2 states and compares it byte for byte with the committed file.
- A6 (`c14-rehearsal`): a local `PARCHWELL_SCENARIO=C14 python3 infra/scripts/phase/phase.py rehearse` where Docker is available, exit 0 with C0 and C1 `counted`; where it is not, the implementer records that and the first `Rehearsal C14` dispatch (Q7) is the first such run.
- A7 (each): the hosted `.NET verification` check green on the final head.
- A8 (each): `git diff --name-only <merge base>` lists only the files the pull request's part of section 2 allows; an ASCII scan of the changed text finds nothing outside ASCII.
- A9 (`c14-verifier`, revision 6, 3D.9): `./scripts/verify-dotnet.sh --project Parchwell.Verifier.Tests` and `--project Parchwell.ArchitectureTests` at the revision 6 head, cited as partial runs; the clean-checkout run of A5 at the new source commit, with exactly the seven named `ConsumerTargetBridgeTests` failures; and, in the implementation notes, the 3D.8 row IDs (B2, B3, C11, C12, C15) each new test or change covers, and the M3 figures recomputed by script.
- A10 (`c14-verifier`, revision 8, 3D.10), at the final head, each output recorded in the implementation notes: `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py renewal-citations --head HEAD` and the one `renew` call of K12.4 with its JSON result (`"status": "renewed"`); `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --head <final head> --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` and the same with `--base <merge base with main>`, each printing a result whose `status` is `qualified`; `python3 -m unittest discover -s tests/Parchwell.Verifier.Tests/Mutation -p 'test_c5_*.py'` on a clean checkout of the final head with full history, ending `OK` with no failure and no error; `./scripts/verify-dotnet.sh --project Parchwell.Verifier.Tests` (partial run); `git diff --exit-code a308ae135ddd2c33301c006494e847fa43e7b8a6 HEAD -- src/` exits 0 (no target source changed after `C14_S`); and the hosted `.NET verification` check green on the final head.

## 9. Sources

Documentation tools used: the Microsoft Learn MCP server (`microsoft_docs_search`, query "Event Hubs Kafka troubleshooting not receiving all data from all partitions zombie consumer same group.id", 2026-12-10), and the raw files at their pinned tags, read as text with `curl` from `raw.githubusercontent.com`, 2026-12-10, with their SHA-256 computed in this session.
- S1. Microsoft Learn, [Apache Kafka client configurations for Azure Event Hubs, "Troubleshooting common issues"](https://learn.microsoft.com/azure/event-hubs/apache-kafka-configurations#troubleshooting-common-issues): "Not receiving all data from all partitions | Zombie consumer application running in your environment with the same `group.id` | Isolate and kill the zombie application"; and "Consider setting unique `group.instance.id` per consumer instance to reduce rebalances from transient disconnections". No page returned states what Event Hubs does with a zombie member or a duplicate `group.instance.id`.
- S6. ADR-022 Amendment 1's static-membership facts as cited there (S6, S53 of docs/blueprint.md).
- S52. Confluent.Kafka v2.16.0 `src/Confluent.Kafka/Impl/SafeKafkaHandle.cs` (SHA-256 `c297a0f5963586d1e412ff0560560fc04513f99934ca538947109f551109b116`), lines 197 to 221: `CreatePossiblyFatalMessageError` and `CreatePossiblyFatalError` return `CreateFatalError()` for `Local_Fatal`, which reads `rd_kafka_fatal_error` and builds `new Error(err, reason, true)`. `src/Confluent.Kafka/Consumer.cs` (SHA-256 `0b1b21af9f763a7fc5c81e81fed15a36eadb1c05cd0185a86fb45c6bad6cb3ad`), lines 104 to 110: the error callback passes `CreatePossiblyFatalError(err, reason)` to the error handler.
- S53. librdkafka v2.16.0 `INTRODUCTION.md` (SHA-256 `109a00994a9c8eed91564b11af7b95251363dac6e514740563fb4f69b378de31`), lines 1693 to 1697: "If a new consumer joins the group with same `group.instance.id` as an existing consumer, the existing consumer will be fenced and raise a fatal error."
- S57. The same file, lines 2394 to 2412: the fatal error is propagated through `error_cb` and `rd_kafka_consumer_poll()`; "The consumer will automatically stop consuming when a fatal error has occurred ... At this point the application should simply destroy the consumer instance and terminate the application since it has been replaced by a newer instance."
- S59. Confluent.Kafka v2.16.0 `src/Confluent.Kafka/ErrorCode.cs` (SHA-256 `99af8c1567302cf14d897c4d00129ba55cf211be7c60c74ec36bd45ea88490b8`), lines 770 to 773: "Static consumer fenced by other consumer with same group.instance.id." `FencedInstanceId = 82`.
- S60. Confluent.Kafka v2.16.0 `src/Confluent.Kafka/ConsumerBuilder.cs` (SHA-256 `6b8923eb5d2a1ed6b0e9f61b2c22aa816e8d0d37c84bacf0d67d7aafd5b8a353`, fetched and read as text in this revision's session, 2026-12-10), line 552, the remarks of `SetPartitionsRevokedHandler` (line 560): "Executes as a side-effect of the Consumer.Consume/Close/Dispose call (on the same thread)." Used for 3D.3's `witness_revoked` end bound. Revision 6 reads the same file (SHA-256 recomputed 2026-12-12, equal) at line 203, the remarks of `SetErrorHandler`: "Executes as a side-effect of the Consume method (on the same thread)." Used in 3D.8 W1 and W2.
- S61. GitHub Docs, the 256-job matrix limit (https://docs.github.com/en/actions/reference/limits, "Job Matrix"), as quoted by `c5_runtime.py` and by plan companion2-support S1 (`items/875/plan-companion2-support.md` at `604504027c1e0209198893a8b7ab9db7c3551ada`, read 2026-12-10). Not re-read in this revision's session; 3D.6 relies on the limits as the code enforces them (`COMPANION2_LIMIT`, `MAX_ROWS`), not on the page.
- S24. Kubernetes Jobs, as cited by ADR-022 Amendment 2: "the same program may sometimes be started twice".
- Repository, at the base commit: docs/adr/ADR-022.md, docs/blueprint.md section 12, the code, charts, workflows and documents cited above; the smoke evidence (run 48487255371, artifact 16375373477).

Confirmed and inferred. Confirmed by a cited source: S1's symptom, cause and solution; S52's fatal-error mapping; S53's fencing of the existing consumer with Apache Kafka's coordinator; S57's propagation, stop and "destroy the consumer instance"; S59's code 82; S60's revoked handler running as a side effect of `Close`. Inferred from S60 and the worker (`ConsumerProcessingWorker.cs` lines 139 and 150): that W's close at its window end writes a `revoked` row, which 3D.3's end bound excludes. Observed once, idle, on Event Hubs: the smoke's fence of the first instance with code 82 through `Consume`. Inferred, and labelled where used: that the zombie's partitions' frontiers advance through its stored offsets (S8); that the result transfers to a loaded C14 C1 (D2); that the witness keeps its partitions when a static instance is replaced (H4); that the rehearsal broker fences the existing member (3E.1); the load arithmetic of the timeline.

## 10. Plan-check answers

- (a) Effort that scales with a number unknown at planning time: the mutation sizing (shards, mutants, receipts) is capped by 3D.6 M2 (at most 156 added names, all shards of the three targets at most 256), M3 (estimate at most 1400 s, computed by script without a mutant count), M5 (one sizing dispatch, ceiling N times 50 job-minutes) and M7 (one dispatch of each of the three acceptance workflows), with their exhaustion actions; the K7 work is bounded by the stop of section 13; cold-review rounds follow docs/agents/pull-requests.md rule 8's budget; repeats are 5 per configuration; the dispatches are Q7's, cap 1 each. Fixture changes are bounded by section 5's list.
- (b) Stricter than the parent: no approved parent plan exists beyond the split entry and decisions. Against ADR-022 Amendment 2: 3D.4's `consumer_fenced_receipt_invalid` checks that a fenced receipt matches the member's first fatal row and that nothing was consumed after it, which the ADR implies ("consumes no further message") but does not name as a check; the zombie gets `group.instance.id` null in every configuration, not only where the scenario names none.
- (c) Tests depending on code, data or behaviour neither on `main` nor in the pull request: each pull request depends on the one before it by merge order; `c14-verifier`'s M5 and M7 depend on dispatches after their stages; D1 and D2 have no offline test and Hari accepted both by name (decision 7580778876 point 12); D4 (the three-run campaign) has offline tests from pull request 876 and no live run, and Hari accepted it by name (decision 7612689430 point 2); D3's both paths are tested offline (T1-5). H4's evidence depends on W's close-time `revoked` row falling at or after B: settled by source (ADR-022 line 37, `ConsumerProcessingWorker.cs` lines 139 and 150, S60), not a deployment assumption, and tested by V4's cases at B and at W's close.
  - The expected outcome's bytes: R2-1 is tested by A2's byte comparison (section 8), not by a .NET test.
- (d) Routes the plan depends on:
  - The required `.NET verification` check with `c5_runtime.py check` (`.github/workflows/dotnet-verification.yml`): A3; for `c14-verifier`, 3D.6 and 3D.7 change the route so it accepts the change after M6.
  - The scenario loader, worker identity check and plan source (lines cited in 3A): changed by 3A.3 and 3A.4, tested by T1-1 to T1-7.
  - The chart schema and templates: changed by 3A.5, tested by T1-8.
  - `phase.py` `SCENARIOS`, `CONSUMER_SCENARIOS`, verify values (lines 26 to 38, 734, 747): changed by 3C.2, tested by T3-6.
  - `consumer_repeat.py` readiness, members, overlap and budget: changed by 3C.2, tested by T3-1 to T3-5.
  - `require-rehearsal` (`phase.py` lines 1835 to 1876) with C14 already in `REHEARSAL_GATED` (line 1831): accepts a `Rehearsal C14` run on the dispatched commit; `scenario.yml`'s gate step (lines 107 to 112) runs it with the dispatched scenario.
  - The rehearsal runner and emulator (`rehearsal.py` lines 287 to 434, 852 to 893): changed by 3E.2, tested by T5-1 to T5-3.
  - The archive (`archive.py`): changed by 3C.4, tested by T3-8.
  - The verifier admission, reader, judgement and J3 (lines cited in 3D): changed by 3D, tested by V1 to V6.
  - The mutation route, at `ce4a53ed`: `c5_runtime.py` `check` (the rule chain at lines 4324 to 4335): rejects the planned change today, because the target sources differ from `C07_S` (line 3037) and `COMPANION2_WORKFLOW` is a non-renewable input absent at `C07_S` (lines 386 and 3035); changed by 3D.7 K3 to K8 so that it accepts, tested by V7 and by A3 after M6. `workflow_layout` and `companion2_template_matches` (lines 482 to 490, 578 to 595): accept a second companion of M2's form (pull request 876's tests, `test_c5_runtime.py` `SecondCompanionSupportTests`); checked again by A5's rebuild script. `c5_workflow.py` (`SHARDS`, line 281): changed by M1 and M3. `verifier-c5-sizing.yml` with `c5_sizing_rows.py` (line 28, at most 256 rows; it reads `SHARDS` from the source commit, lines 37 to 43): accepts M4's rows file when the three targets have at most 256 shards (M2). `verifier-c5-mutation.yml` with `c5_campaign.py` and `c5_companion_artifacts.py`: accept a three-run campaign when the second companion exists (docs/operations/verifier-mutation.md lines 44 to 47; offline tests of pull request 876); not changed by this plan; live acceptance by M7 is deployment assumption D4. The required `.NET verification` job "Mutation runtime qualification" runs the `test_c5_*.py` suite and `check` (`.github/workflows/dotnet-verification.yml` lines 188 and 226 to 232; route above; A3, A5). G3 `mutation-gate-inputs.py`: the `mutate` entry is added, not removed (as revision 3).
  - Routes that read the new second companion file (revision 5, from check 7612680898's route list, each re-read in this session at `ce4a53ed`): `infra/scripts/lifecycle/check-offline.sh` runs `actionlint` on every workflow it does not skip (lines 162 to 171), and the new file differs from the first companion, which passes today, only in its name line and matrix rows (inference from identical structure; checked by the hosted `Lifecycle verification` run of the pull request); `scripts/azure-trigger-gate.py` reads every workflow (`workflow_files`, line 284), and the new file, like the first companion, has only `workflow_dispatch` and no Azure step; `infra/scripts/phase/tests/test_workflow.py` `BASE_WORKFLOWS` (lines 868 to 875) pins only the files it lists, so a new file does not fail it.
  - The start-line verifier mode (`StartLineHandler.cs` lines 31 to 53, 109 to 110): writes the snapshot from the registrations it reads; accepts C14 C0 once the codec admits the zombie registration and `ReadSnapshot` the zombie entry (3D.2).
  - The merge-autonomy gates G2 `check-verifier-tests.py` (`dotnet-verification.yml` lines 262 to 265), G3 `mutation-gate-inputs.py` (lines 203 to 212 and 251 to 260) and G4 `build-file-gate.py` (lines 168 to 184), run through `scripts/gate-route.py`: G4 fails each added `Content` line in a `*.csproj`, so `c14-member`, `c14-scenario` and `c14-verifier` pass only on Hari's approving review of the head, which fits "Hari merges each"; G3 accepts an added `mutate` entry that does not start with "!" and an unraised `budget_seconds`.
  - The `.NET verification` step "Check Azure workflow triggers" (`scripts/azure-trigger-gate.py`): `scenario.yml`'s triggers do not change.
  - The `parchwell-scenarios` environment admits only `main` (ADR-023; AGENTS.md hard safety rule 8): every dispatch is on `main`.

- Revision 6 (3D.8, 3D.9). (a) No new effort scales with an unknown number: the audit is one pass over named sources; the mutation re-layout is capped by M2 and M3 as before; the review is one comprehensive pass, with a stop on a P0 or P1. (b) Stricter than the parent: none added; `partition_events` follows ADR-022 Amendment 1 "Rebalance count", and Q13 states where the plan is narrower than ADR-022 Amendment 2 (C02 and C07 fenced receipts). (c) No new dependency outside `main` and the pull request; issue 886 (W1) is a separate item that gates the `scenario.yml` dispatch, not this pull request (decision 7649275974 point 3). (d) Routes: J3 (`ConsumerPhaseEvidence.cs` `Read`, the `expected` list, line 147 at `84b8ac63`, and `ValidC14Keys`) rejects a complete C14 block with `partition_events` today (`HasExactly`), and R4-9 changes it so it accepts, tested by V5 and V8; the projection writes `partition_events` from `ProjectedNames` (line 38), unchanged; the mutation route (`c5_runtime.py check`, 3D.6, 3D.7) rejects any target byte change after `C14_S` until the layout and pins are redone, which 3D.9 requires; G2 `check-verifier-tests.py` routes fixture edits of section 5 instance (7) to Hari's review of the head, as for instance (6).

## Reading list

The places revisions 4 to 6 change or cite for `c14-verifier` and `c14-rehearsal`, the two pull requests not yet merged. The first three pull requests merged and are read at their merge commits, not here. Revision 6 moved the base to `a7b77415` (no listed file changed since `ce4a53ed`). Revision 8 moves it to `f912b687` (no listed file changed since `a7b77415`) and adds the places K9 to K13 change or cite; read those, and every C14 line, with `--rev 2aa82ec30b16c934950e19943cdca77f8499606f`, the M6 work on top of pull request 883's head. The sections in `C14Judgement.cs`, and the C14 lines of the other verifier files, exist only on the pull request branch: read them with `--rev 84b8ac63bba26b680d9ccca0a72cd1dbbdfdb14d`, which also holds every other listed file at its `main` text except those the pull request changes.

```reading-list
base f912b68791f5589ad17ad9331821368431b48d11
change src/Parchwell.Verifier/Common/Consumer/ConsumerVerificationPlan.cs
change src/Parchwell.Verifier/Common/Consumer/ScenarioConsumerVerificationPlanSource.cs
change src/Parchwell.Verifier/Common/Consumer/ConsumerArtifactCodec.cs
change src/Parchwell.Verifier/Common/Consumer/ConsumerArtifactReader.cs
change src/Parchwell.Verifier/Common/Consumer/ConsumerArtifacts.cs
change src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/ConsumerJudgement.cs
change src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/C14Judgement.cs
change src/Parchwell.Verifier/Judge/ConsumerPhaseEvidence.cs
change src/Parchwell.Verifier/Common/Phase/PhaseWireCodec.cs
change src/Parchwell.Verifier/VerifierHostOptionsValidator.cs
change src/Parchwell.Verifier/Parchwell.Verifier.csproj
change tests/Parchwell.Verifier.Tests/Consumer/ConsumerZombieJudgementTests.cs
change tests/Parchwell.Verifier.Tests/Consumer/ConsumerFencedJudgementTests.cs
change tests/Parchwell.Verifier.Tests/Consumer/C14ArtifactCodecTests.cs
change tests/Parchwell.Verifier.Tests/Consumer/PhaseWireConsumerTests.cs
change tests/Parchwell.Verifier.Tests/Consumer/HostOptionsTests.cs
change tests/Parchwell.Verifier.Tests/Consumer/ScenarioRebalanceVerificationPlanSourceTests.cs
change tests/Parchwell.Verifier.Tests/Judge/ConsumerPhaseJudgeTests.cs
change tests/Parchwell.Verifier.Tests/Host/ConsumerJudgeOptionsTests.cs
change docs/operations/verifier-contract.md
change tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py
change tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py
change tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json
change tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py
change tests/Parchwell.Verifier.Tests/Mutation/test_c5_workflow.py
change tests/Parchwell.Verifier.Tests/Mutation/stryker-c5-config.json
change tests/Parchwell.Verifier.Tests/Mutation/c5-sizing-rows.json
change .github/workflows/verifier-c5-mutation-companion2.yml
change scripts/run-mutation-tests.py
change docs/operations/verifier-mutation.md
change docs/operations/verifier-c5-sizing.md
change infra/scripts/phase/rehearsal.py
change infra/scripts/phase/tests/test_rehearsal.py
change docs/operations/rehearsal.md
change docs/operations/c14-fencing-smoke.md
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py lines 330-386
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol companion2_template_matches
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol execution_workflow
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol workflow_layout
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol raw_unchanged
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol input_maps
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol campaign_validator_is_reviewed
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol provenance_errors
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol c07_companion_admitted
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol c07_measurement_layout
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol consumer_receipt_inventory
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol consumer_timing_linked
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol matrix_limit
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py lines 4316-4340
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol renew
section tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py lines 55-62
section tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py line 281
section tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py lines 1250-1405
section tests/Parchwell.Verifier.Tests/Mutation/c5_sizing_rows.py lines 25-43
section .github/workflows/verifier-c5-sizing.yml lines 60-70
section tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py symbol SecondCompanionSupportTests
section tests/Parchwell.Verifier.Tests/Mutation/test_c5_workflow.py lines 1436-1449
section .github/workflows/dotnet-verification.yml lines 186-233
section .github/workflows/verifier-c5-mutation-companion.yml lines 1-30
section docs/operations/verifier-mutation.md heading Runtime qualification diagnostics
section docs/operations/verifier-mutation.md heading C07 measurement of two consumer targets
section docs/agents/factory-scenarios.md heading Cohort source pins
section tests/Parchwell.Verifier.Tests/Mutation/c5_campaign.py symbol validate_layout
section tests/Parchwell.Verifier.Tests/Mutation/c5_companion_artifacts.py lines 1-40
section .github/workflows/verifier-c5-mutation.yml lines 1-30
section infra/scripts/lifecycle/check-offline.sh lines 160-172
section scripts/azure-trigger-gate.py symbol workflow_files
section infra/scripts/phase/tests/test_workflow.py lines 864-876
section docs/adr/ADR-022.md lines 16-62
section docs/adr/ADR-022.md lines 64-105
section docs/adr/ADR-022.md lines 107-146
section docs/blueprint.md line 647
section docs/blueprint.md line 754
section scenarios/C14/expected.yaml lines 1-148
section src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingWorker.cs lines 79-125
section src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingWorker.cs lines 185-202
section tests/Parchwell.Enrichment.Tests/ConsumerProcessing/FencedEndingTests.cs lines 25-70
section tests/Parchwell.Enrichment.Tests/ConsumerProcessing/FencedEndingTests.cs lines 180-195
section tests/Parchwell.Enrichment.Tests/ConsumerProcessing/ZombieMemberTests.cs lines 20-50
section src/Parchwell.Verifier/Judge/ConsumerPhaseEvidence.cs lines 36-40
section src/Parchwell.Verifier/Judge/ConsumerPhaseEvidence.cs lines 132-185
section src/Parchwell.Verifier/Judge/ConsumerPhaseEvidence.cs lines 346-392
section src/Parchwell.Verifier/Judge/ConsumerPhaseEvidence.cs lines 233-255
section src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/ConsumerJudgement.cs lines 484-489
section src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/ConsumerJudgement.cs lines 20-152
section src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/C14Judgement.cs lines 1-143
section src/Parchwell.Verifier/Common/Consumer/ConsumerArtifactReader.cs lines 20-75
section src/Parchwell.Verifier/Common/Consumer/ConsumerArtifactCodec.cs lines 47-90
section src/Parchwell.Verifier/Common/Consumer/ScenarioConsumerVerificationPlanSource.cs lines 22-70
section docs/operations/verifier-contract.md line 97
section src/Parchwell.Enrichment/ConsumerProcessing/ScenarioConsumerProcessingPlanSource.cs lines 50-54
section scripts/check-verifier-tests.py lines 1-40
change src/Parchwell.Verifier/Judge/JudgeHandler.cs
change src/Parchwell.Verifier/VerifierHostOptions.cs
change tests/Parchwell.Verifier.Tests/Mutation/test_c5_campaign.py
change tests/Parchwell.Verifier.Tests/Mutation/test_c5_companion_artifacts.py
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol additive_bridge
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol additive_assessment_errors
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol renew_v2
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol c06_target_assessment_changes
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol c14_descends
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol c14_measurement_layout
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol c14_second_companion_admitted
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol c14_companion2_digest
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol c14_companion2_appearance
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol renewal_citations
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol consumer_runner_citations
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py lines 3921-3932
section tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py symbol C06LedgerTests.test_exact_runner_pair_exists_only_with_the_pin
section tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py symbol RenewalCitationsTests.test_renewal_citations_reports_exact_bridge_rules_by_head
section tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py symbol ConsumerTargetBridgeTests.test_consumer_bridge_replaces_no_module_global
section tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py lines 5226-5262
section tests/Parchwell.Verifier.Tests/Mutation/stryker-c5-config.json lines 40-56
section .github/workflows/verifier-c5-mutation-companion2.yml lines 1-20
```
- Revision 8 (3D.7 K9 to K13, 3D.10). (a) Effort that scales with a number unknown at planning time: none new. The assessments `renew` writes scale with the timing contexts in the ledger, a count fixed by the file at `2aa82ec3`, and `renew` writes them in one call; review rounds are capped by decision 7652315005 point 1 (3 focused rounds), with the handoff of 3D.10 as the exhaustion action; a further sizing run is capped by decision 7652315005 point 3 (2 runs). (b) Stricter than the parent: K10 requires the basis of the second companion's assessment to cite `C14_RUNNER_CITATIONS`, where K7 on the non-additive path requires no citation; reason: every assessment the additive path admits cites its authority (lines 4648 to 4682), and K10 follows that path's rule. (c) Dependencies outside `main` and the pull request: the receipts and records of `2aa82ec3`, derived from the artifacts of run 48983120817, which expire 2026-12-13T14:34Z; 3D.10 sends any re-derivation after that to a new sizing run (decision 7654868604 point 4). No deployment assumption is added: every rule is tested offline (V10) and checked by A10. (d) Routes: `c5_runtime.py check` at the pull request head (the "Mutation runtime qualification" job of `.NET verification`, `.github/workflows/dotnet-verification.yml` lines 188 and 226 to 232 at `ce4a53ed`, unchanged at `f912b687`) rejects the planned change at `2aa82ec3` with `missing_measurement` and `unaccounted_inputs` (handoff 7654831462); K9 to K12 change it so it accepts, shown by A10 and tested by V10; a route that still rejects after them is the stop of 3D.7. `renew` and `renewal-citations` (`c5_runtime.py` `renewal_citations`, lines 4589 to 4620, and `renew` and `renew_v2`, lines 5068 to 5177, at `2aa82ec3`) are the tools K12.4 runs; K12 changes `renew` so it accepts. G2 `check-verifier-tests.py` routes the test changes of section 5 instances (8) to (10) and V10 to Hari's review of the head, as for instance (6); G3 `mutation-gate-inputs.py` sees no `mutate` or `budget_seconds` change beyond revision 7's.

## 11. Open questions for Hari

No question is open in revision 8. Hari answered Q13 and Q14, option (A) each, in [approval 7649666009](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7649666009); their text below is kept because 3D.4, 3D.8 and 3D.9 cite them. Decision 7654868604 settles revision 8's scope and route, and revision 8 decides nothing it leaves open: K12 is the route that point 1 (4) asks the plan to state, and Hari's approval of this revision adopts or rejects it. Hari answered Q11 in [approval 7613840328](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7613840328). Hari answered Q10 and Q12 in [decision 7612689430](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7612689430). Hari answered revision 2's questions Q1 to Q9 in [decision 7580778876](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7580778876), and decision 7599444627 replaced the answer to Q5; the labels stay, because the sections above cite them. Each answer as this revision applies it:
- Q1 (point 4). The expected outcome of 3B.1: H1 to H4, the counted-repeat rule and the `loss_and_duplicates` finding as revision 2 proposed, the verdict on C0 only, H3 and H4 on their own lines, with one change: H2 is never contradicted, its `holds_when` is unchanged, and H2 is inconclusive when all 5 repeats are counted and in at least one `member_errors.subject.rows` or `member_errors.witness.rows` is at least 1; the verdict is contradicted only when H1 is contradicted, and H1 holding with H2 inconclusive gives no verdict. Reason recorded by the decision: no baseline separates consumer errors the zombie causes from others, so one unrelated error must not publish "contradicted".
- Q2 (point 6). As 3A.1, with subject `session.timeout.ms` 120000 in C1.
- Q3 (point 7). `(11800, 6600)` for both phases, with the stop of section 13 when `worst_case_seconds('C14')` exceeds 6600.
- Q4 (point 8). The `scenario.yml` and `check-offline.sh` changes of 3C.1 are accepted, and so is the gate window: from `c14-workflow`'s merge until `c14-rehearsal`'s, a passing `Rehearsal C14` run rehearses the fencing smoke and still satisfies `scenario.yml`'s C14 gate (`phase.py` lines 1870 to 1875; `rehearsal.py` lines 852 to 854). Q7 dispatches no `scenario-rehearsal.yml` or `scenario.yml` run in it (Q7 (3) and (4) follow all five merges).
- Q5 (point 9, replaced by decision 7599444627 point 2). Route (B): the second companion workflow, added by pull request 876, takes C14's added shard names (3D.6, 3D.7). Whether the exception of point 9 for the four C07 shards still stands is Q11.
- Q6 (point 10). The smoke workflow, module and C06 C1 overlap admission stay.
- Q7 (point 11). The dispatches, each on `main` by the control session of this issue, each after its predecessor: (1) after `c14-verifier`'s M4 handoff, one `verifier-c5-sizing.yml` run with `source_sha` `C14_S`; (2) after `c14-verifier` merges, one `verifier-c5-mutation-companion.yml` and one `verifier-c5-mutation.yml` run, made three runs with one `verifier-c5-mutation-companion2.yml` run by Q10 (c) (decision 7612689430 point 1); (3) after all five merge and acceptance passes, one `scenario-rehearsal.yml` run with C14, plus one re-dispatch of a failed or cancelled rehearsal on the same commit; (4) one `scenario.yml` run with C14 on the same commit, after the C07 run's order holds. Cap: as listed. Exhaustion: post the evidence on this issue and hand off to Hari. The sizing run (1) needs its own plain `## Decision` without the confirmation line ([approval 7583272575](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7583272575) option (a); 3D.6 M5), and the `scenario.yml` run (4) needs its own `## Decision` with Hari's thumbs-up; an approval of this plan, which names these runs, needs Hari's thumbs-up too (docs/agents/factory.md "Item lifecycle" step 3).
- Q8 (point 12). D1 and D2 accepted by name (section 7); D3 is covered by offline tests.
- Q9 (point 5). The `fence_takeover` rule of 3D.3: the signed interval from F's fatal row to the first assigned row of O or W, at or after O's registration, whose union holds F's partitions. `text_must_state` gains the line that a negative `fence_takeover` means both subject instances were assigned the same partitions at once, not that both processed them, and that `counts.processed_again` is the evidence for processing (3B.1).

Answered in revision 5 ([decision 7612689430](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7612689430)):
- Q10 (point 1). Accepted as 3D.6 writes it: (a) at most 156 added shard names, with the stop of M2; (b) estimates from C07's receipts scaled by span length, and 1.1146 s per UTF-16 code unit for `consumer-c14`, with no local mutant count; (c) Q7 (2) is three dispatches, `verifier-c5-mutation-companion.yml`, `verifier-c5-mutation-companion2.yml`, then `verifier-c5-mutation.yml` with the four companion run inputs, `suite` `fast`, cap 1 each, exhaustion as M7. None uses the `parchwell-scenarios` environment.
- Q12 (point 2). D4 accepted by name (section 7).

Answered in revision 6 ([approval 7613840328](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7613840328)):
- Q11, option (A): no shard is excepted from M3's 1400 s estimate target; a shard that no allowed cut brings to 1400 s or below stops under M3 and returns to Hari with its figures.

Revision 5's text of Q11, kept because 3D.6 cites it:
- Q11. Exceptions to M3's 1400 s estimate target. [Decision 7580778876](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7580778876) point 9 kept the C07 estimate of "the four C07 shards that could not reach 1400 s" as an exception; revision 3 M3 named them from the fourth C07 sizing run 48070910848 (`consumer-phase-evidence-p1-b`, `-p2-a`, `-p2-b`, `-p5`; docs/operations/verifier-mutation.md line 394). Decision 7599444627 point 2 replaced route (A) of that point and did not say whether the exception goes with it. Facts, from the receipts of the fifth run 48182415397 at `C07_S`, the basis M3 now uses (`observed_seconds` in `c5-runtime-qualification.json`, read by script): those four measured 1183.4, 1207.8, 1192.6 and 689.9 s, all under 1400 s, so by M3's length ratio the exception changes nothing for them unless a span grows by more than about 16 percent (1400 / 1207.8). Six other shards measured above 1400 s: `consumer-judgement-p14` (1425.6 s) and `-p41` (1562.7 s), `consumer-phase-evidence-p15` (1550.4 s), `-p26` (1578.1 s), `-p38` (1432.6 s) and `-p40` (1715.6 s); no exception covers them, so M3 splits each, and a shard that no allowed cut brings to 1400 s or below stops the session to Hari (M3). Options: (A, recommended) no exception: the four are already under 1400 s, and the stop of M3 brings any shard that cannot be split back to Hari with its figures; (B) keep the four C07 shards excepted, at their fifth-run times; (C) except any of the six by name, at their fifth-run times.

Answered in revision 8 (approval 7649666009), text as revision 7 put them:
- Q13 (3D.8 G2). ADR-022 Amendment 2 "Invalid run" makes a repeat of C02, C07 or C14 invalid when "a member to which 'Fenced ending' does not apply wrote a fenced receipt". The verifier checks this for C14 only: it reads `fenced-receipt.json` only in C14 records. For C02 and C07 the worker cannot write one: it writes a fenced receipt only under its plan's `FencedEnding`, which only a C14 C1 subject instance's plan sets (`ConsumerProcessingWorker.cs` lines 89 to 92, 115 and 188; `ScenarioConsumerProcessingPlanSource.cs` line 52; `FencedEndingTests.cs` line 183 tests C06 and C07, not C02). Options: (A, recommended) accept by name that for C02 and C07 the worker, not the verifier, meets this condition; 3D.4 records it, and nothing in pull request 883 changes. (B) add the check for C02 and C07 as a separate item with its own issue: it changes their judgement and the C07 mutation targets, which this item's scope does not cover. Either way the C14 rule of 3D.4 stands.
- Q14 (3D.8 G1). ADR-022 Amendment 1 "Rebalance count" ("The verifier counts each member's partition-event rows per repeat, by kind"), kept for C14 by Amendment 2, is not met: a C14 block counts only the witness's rows in the join window. Options: (A, recommended) add `partition_events` as 3D.3 states: every member's `assigned`, `revoked` and `lost` rows after its first assignment, the shape C18, C06 and C07 blocks already carry; recorded only, with `scenarios/C14/expected.yaml` unchanged, so ADR-022's "Each item plan's decision rules say how a count is judged" is met by 3D.3's words "recorded only", not by the expected outcome: `scenarios/C14/expected.yaml` names `partition_events` neither in its `evidence` list nor as a `recorded_only` line, as `scenarios/C06/expected.yaml` does (lines 21 and 130 to 134) and C02's and C07's do not; changing the C14 file would need Hari and a `verdict` pull request (AGENTS.md "Code Review Rules") (plan check 7649615689 finding 2); it changes mutation target bytes, so the layout and pins are redone by script and M3's stop applies (3D.9). (B) no change, which needs an amendment of ADR-022 by Hari, because a plan cannot contradict the ADR (AGENTS.md). (C) another shape, named by Hari.

The two design findings of check 7579379822 are decided too: finding 1 by point 1 (the `witness_revoked` end bound B, 3D.3, V4) and finding 2 by point 2 (option (b): T2-1 is A2, and A2 compares the bytes, section 8). Point 3 adopts the check's five P2s, applied in this revision: V4 (ix), Q4's wording above, 3E.2's line 73, V4 (i)'s T - 3 s, and section 10 (d)'s gate order.

## 12. Deferred work

- Mutation sizing, records and acceptance for `c14-verifier`. On the verdict path; route, caps and exhaustion actions in 3D.6; only execution waits for its stage. Responsible: the `c14-verifier` implementing session (M1 to M4, M6), the control session (M5, M7). Completion evidence: a passing acceptance campaign on `main` that includes the merge. Gate it blocks: the dispatches of Q7 (3) and (4). Starting point: the work on `claude/846-c14-verifier-wip` at `2cafb7fc4c77933e2d1638471148008c0686e39b` (handoffs 7597401392 and 7598171980), rebased onto a `main` that includes `5cc7a17f02a50da936a1ca416fbbe65095011779`; its draft C14 rule, which adds companion rows (`c14_companion_admitted`), is replaced by 3D.7 K4 and K7.
- The C14 rehearsal and scenario dispatches. On the verdict path; execution after all merges under Q7. Completion evidence: a successful `Rehearsal C14` run and a `scenario.yml` run on the same commit. Gate it blocks: the C14 verdict pull request.
- Verdict pull request (split entry 7 of #794 proposal revision 1). Not on this plan's path. Responsible: a later session after the C14 run. Gate it blocks: publication.
- Retiring the smoke workflow and module, and the C06 C1 overlap admission (Q6 alternative). Optional, not on the verdict path. No session unless Hari decides it.
- K-08's cause and KIP-848 fencing: not tested, by #794 decision 7461393530 point 7; the expected outcome states it. No session.

- Issue 886 (3D.8 W1): the worker path that could write a completion receipt after a fatal error during `Close`. On the verdict path; not part of pull request 883. Responsible: the session of issue 886 under its own plan. Completion evidence: a merged fix or a recorded finding that the path cannot occur. Gate it blocks: any C14 `scenario.yml` dispatch (decision 7649275974 point 3). Revision 6 supplies source evidence for its question 2 (3D.8 W1).
- Sizing from measured times (issue 834). The finding of 3D.6 (five shards above 1400 s by receipt, under-estimated by 29 to 72 percent) is evidence for it. Not on the C14 verdict path: every receipt is under M5's 2150 s. Responsible: the session of issue 834. No gate.
- Q13 option (B), if Hari chooses it: the fenced-receipt check for C02 and C07, as its own item. Not on the C14 verdict path. No session unless Hari decides it.

## 13. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope of this plan, the 3D.7 rule included; when the predecessor pull request has not merged; at 3D.6 M2 (more than 156 added names needed), M3 (a shard whose estimate no cut that 3D.7 K3 admits brings to 1400 s or below) and M4 (the first measurement); when 3D.7 K7 cannot make `check` report `qualified` without admitting a difference beyond K3 to K7; when `verifier-c5-mutation.yml`, `verifier-c5-mutation-companion.yml`, `verifier-c5-sizing.yml`, `c5_campaign.py`, `c5_companion_artifacts.py` or `c5_sizing_rows.py` would need to change; when a mutation target source changes after `C14_S`; when A3 reports a target re-measurement for any pull request other than `c14-verifier`; when `worst_case_seconds('C14')` exceeds the approved reserve; when a fixture change falls outside the standing fixture rule; or when any pull request would need to dispatch a workflow. From revision 6: when the 3D.9 review reports a P0 or P1; when pull request 883's head is not `84b8ac63` when the session starts, or a 3D.8 row turns out wrong against its source at that head; or when a change of revision 6 would need a file outside section 2.4. From revision 8: when pull request 883's head is not `a308ae13` when the 3D.10 session starts; when `check` does not report `qualified` after K9 to K13, or `renew` refuses (3D.7 "Stop"); when any rule change beyond K9 to K13 would be needed; when the M6 records must be derived again after the artifacts expire; and when the focused-round cap of decision 7652315005 point 1 is used up with a P0 or P1 open.

## 14. Size estimate

Estimates, 2026-12-10, by analogy with the C07 plan's section 14 and the file lists of section 2, not measured; size is reported, not enforced.
- `c14-member`: about 22 files, about 800 changed lines (the zombie path, the fenced ending and their tests).
- `c14-scenario`: about 5 files, about 250 changed lines.
- `c14-workflow`: about 14 files, about 700 changed lines (the N-way readiness, the no-stop overlap and their tests).
- `c14-verifier`: about 20 files, about 1200 changed lines, plus the C14 rule (about 150 to 300 lines in `c5_runtime.py` and 300 to 400 in `test_c5_runtime.py`, by analogy with the C07 rule), the new second companion workflow (about 90 lines: the first companion's 63 lines outside its matrix, counted by script, plus two per added name, about 13 names by 3D.6 M3's estimate) and the records, whose size scales with the shard count. Revision 4 estimate, 2026-12-11.
- `c14-rehearsal`: about 4 files, about 300 changed lines.
- Revision 6 changes to `c14-verifier`: about 7 files, about 200 to 300 changed lines (`partition_events` and its J3 check, V8, V9, the fixture instance (7) edits, one contract sentence), plus the redone layout records, whose size scales with the shard count. Estimate, 2026-12-12, by analogy with the decision 7647236126 change (7 files, 30 insertions and 17 deletions between `79e6ed65` and `84b8ac63`, counted by `git diff --stat`); not measured.
- Revision 8 changes to `c14-verifier`: 3 files beyond commit `2aa82ec3` (`c5_runtime.py`, `test_c5_runtime.py`, `c5-runtime-qualification.json`), about 80 to 150 changed lines in `c5_runtime.py` and 250 to 400 in `test_c5_runtime.py`, plus the assessments `renew` writes, whose size scales with the timing contexts. Estimate, 2026-12-12, by analogy with the C14 rule of `2aa82ec3` (136 changed lines in `c5_runtime.py` between `a308ae13` and `2aa82ec3`, counted by `git diff --stat`); not measured.
