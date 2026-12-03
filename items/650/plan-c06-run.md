Revision: 9

Changes since revision 8 (`eedbac6a6d15a80b9a9301694ea6ceed5ab5fb9b`), applying #650 [decision 7371324158](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7371324158) (confirmed by Hari's thumbs-up, `scripts/decision-log.py --issue 650`), after [decision 7370676190](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7370676190) (route A). The layout is the implementer's [exact 10 percent layout 7371579072](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7371579072), by the method of [projection 7370783965](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7370783965); both are evidence, not authority.
- Point 2: section 3C.7a is replaced. S2 now names the new re-cut commit; the first re-cut commit `4d129d66` and its run 47048840914 are history, and no receipt from them is used.
- Point 1: R2 holds the 10 percent layout at EPYC 7763 speed (P at most 1,954 s): `consumer-judgement` 22 spans, 21 cuts, 23 shards; `consumer-phase-evidence` 15 spans, 14 cuts, 19 shards with the unchanged six cohort shards; 42 shards in all, 367 physical. The Xeon 8370C cohort risk is accepted by name. R3: `CAMPAIGN_LIMITS` companion 189, 43 consumer rows.
- Points 4 and 5: R5, the 42-row sizing pull request and one dispatch, ceiling 2,100 matrix job-minutes, cap one.
- R6 carries the adopted P2-1 of check 7358637970 with this layout's counts, and the line 63 text.
- Counts that follow: M6 to M8f, 2.3 item 13, V15, V32, D2, sections 5, 10, 12 and 14. Base: `main` at `d5be4d9b96b4ecbaa000dfb2cb335dd39f72771d`, which differs from `694f8c57` only in the sizing workflow, its byte copy and `docs/operations/verifier-c5-sizing.md`; new citations are read at `4d129d66b2f63d5fe8810600c0d6d383f0cc3f04`, the head of `claude/650-c06-verifier`.

This revision changes a sizing contract and a job capacity, so it gets exactly one fresh check (decision 7371324158 point 2). A clean check goes to the control session for approval; a blocking finding returns to Hari.

Revision 8 change list, for the record:

Changes since revision 7 (`fda87582228ed743de8173d0c22f0475bc4b4da6`), applying #650 [decision 7359890499](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7359890499) (confirmed by Hari's thumbs-up, `scripts/decision-log.py --issue 650`), route (a) of the [revision 7 check](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7358637970) B1, with the check's literal text:
- 2.3 item 11 adds the two typed cohort name tests in `runner_literals` and the declaration loop of `committed_physical_owners`, which read every cohort table of M8b. In the same item, the test list reads V14 to V33 instead of V14 to V30, because revision 7 added V31 to V33 without widening it; the decision's point 1 names this item, and the tests are those point 1 asks for.
- M8b's cohort tables bullet carries the same sentence.
- V31 gains the two cases of B1, and its 6.3 row the fixture literals.
- Citation fixes N1 and N2 of that check, which decision 7359890499 point 2 allows: the base statement names `docs/operations/workflows/verifier-c5-sizing.yml.txt`; 3C.7a cites `execution_workflow` from line 426.
Nothing else changes. P2-1 and P2-2 of that check apply in implementation (decision 7359890499 point 4). This revision gets the one fresh check of decision 7359890499 point 3.

Revision 7 change list, for the record:

Changes since revision 6 (`f8e160734f24645e7eda3409d489b55ccab253b6`), applying #650 [decision 7358215924](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7358215924) points 1 to 4 (confirmed by Hari's thumbs-up, `scripts/decision-log.py --issue 650`). Input: the implementer's [re-cut projection 7358237653](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7358237653) from sizing run 46947045159 (evidence, not authority). It changes only what those points require; every change is listed in the new section 3C.7a, and the places below cite it.
- Point 1: `consumer-phase-evidence-p3` becomes the cohort pair `p3-a` and `p3-b`, in the shape of p1 and p2 (3C.7a R1). M8b, M8c and 2.3 item 10 extend to a third cohort.
- Point 2: `consumer-judgement` gets one more primary span (17 cuts, 19 shards). Every shard of the two changed targets projects at most 2000 s with 190 s setup (3C.7a R2). M2's 2150 s projection rule is replaced for this re-cut.
- Point 3: `CAMPAIGN_LIMITS` companion rises from 181 to 183, exactly the two shards added, and the companion workflow's matrix gains those rows; the coordinator stays 178. The effect on the 4,200 s paired limit is stated with the measured queueing of the last paired campaign (3C.7a R3 and R4). M8d, "Paths that must not change", section 5 and section 13 change to allow exactly that.
- Point 4: the re-cut dispatch measures all 36 shards at S2, ceiling 1,800 matrix job-minutes (M6, 3C.7a R5).
- Base for revision 7: `main` at `694f8c578adb138461f9209fdab701d64de9be64` (the merge of `c06-sizing`, #677), which differs from `d7981f94` under the paths this plan cites only in `.github/workflows/verifier-c5-sizing.yml`, its byte copy `docs/operations/workflows/verifier-c5-sizing.yml.txt` and `docs/operations/verifier-c5-sizing.md` (`git diff --stat`); new citations are read at S `a06a55e985c86de2459301b076174cdc4230afb0`, the head of `claude/650-c06-verifier`.
- Counts that follow from points 1 and 2: 34 becomes 36 receipts and 359 becomes 361 physical shards in M6 to M8, V15, V30, D2, sections 10, 12 and 14. New requirements V31 to V33.

This revision changes a sizing contract, a job capacity and a scope, so it gets the one further fresh check that decision 7358215924 point 5 allows. A clean result is approved under decision 7255375760 point 6; a blocking finding returns to Hari.

Revision 6 change list, for the record:

Changes since revision 5 (`b6140bc42bbfca4b5025840f029b4d9461dd8ab1`), applying #650 [decision 7338367948](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7338367948) (confirmed by Hari's thumbs-up, `scripts/decision-log.py --issue 650`) on the [revision 5 check](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7337769219). A focused revision: it changes only M6, M8f and what they touch.
- Point 1, B1: M6 re-measures all 34 shards at S2 if, and only if, the first sizing run forces a re-cut, with the ceiling of 1,700 matrix job-minutes. M8f replaces S with S2 everywhere and its "keep `source_commit` S" sentence is deleted. Section 12 and section 10 (a) state the same.
- Point 2: new requirement V30 and its 6.3 row: (a) 34 receipts all at S2 pass; (b) one receipt at S fails; (c) `consumer-repeat-extension` keeps its S4 evidence at S2. 2.3 item 11 names V30.
- Point 4: P2-1 to P2-5 of the check are applied with the check's exact text: the V26 third input (P2-1), the V27 launcher case (P2-2), the V18 2651 row (P2-3), the M8b ownership wording (P2-4) and the `verifier-mutation.md` sentence in 2.3 item 12 (P2-5).
- Point 5 (C04 reuse) is a note for issue 651's planning and changes nothing here.

This revision changes a sizing contract and resolves a blocking finding, so it gets the one further fresh check that decision 7338367948 point 3 allows. A clean result is approved under decision 7255375760 point 6; a blocking finding returns to Hari.

Revision 5 change list, for the record:

Changes since revision 4 (`64f9acba96b25ff30e67103deca07ae0b1654daf`), applying #650 [decision 7336543020](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7336543020) point 3 (confirmed by Hari's thumbs-up, `scripts/decision-log.py --issue 650`). It is written from the offline prototype that decision's point 1 authorized: [report 7337389733](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7337389733), its code on `claude/650-c06-verifier-wip` at `27410b478adeb2dfdc72438f111f22619aa6c0d8`, and its diff `git diff ce69fac3 27410b47` (`c5_runtime.py` +308/-36, `test_c5_runtime.py` +394). The prototype is evidence, not authority. Every behaviour pinned below was read in that diff by this session; prototype line numbers are at `27410b47`.
- Revision 4 check B1 (ledger): new step M8g pins which qualification entries change and the tool that writes them; M9's `renew` is extended to write the two targets' assessments, with one exact runner pair; 2.3 item 7 allows exactly those writes. V24 and V28 test it.
- B2 (campaign validator): M8b adds the S runner pin to `campaign_validator_is_reviewed`. V25 tests it.
- B3 (cohort tables): M8b keeps `TYPED_COHORTS` and adds a second table for S; a runner must match one whole table. V26 tests it. This replaces revision 4's in-place edit of lines 998 to 999.
- B4 (extension): M8e links `consumer-repeat-extension` through the S4 maps that the M8d proof returns, and `validate` uses M8d for a head that descends from S. V27 tests it.
- B5 (V18): the accepting case is 2150 / 2150 / 2, with the check's literal text.
- Prototype findings G1 to G5: M9's basis and 3C.7 cite `items/650/plan-c06-run.md`, `issues/650#issuecomment-7305212763` and `issues/650#issuecomment-7336058091` (G1); M3 states that S needs M2's real cuts, and the synthetic test fixtures of 6.3 move each cut (G2); tests of M8d clear its cache (G3); M10 holds only after M7 and M9 (G4); the pins are written in one data-only commit after M5, recomputed by acceptance command C6 (G5).
- The revision 4 check's notes: N2 in M3, N3 in M8c and section 13, N4 in 2.3 item 12. N1 was settled by decision 7336543020, last paragraph.
- Sections 2.3, 4C, 6.3, 8.3, 10, 13 and 14 change to match. Base commit unchanged: `main` at `d7981f945b551e6d5427be8261fd3766b69042f0`, which is still the head of `main`.

This revision changes a checker contract and resolves blocking findings, so it gets the one further fresh check that decision 7336543020 point 3 allows. A clean result is approved under decision 7255375760 point 6; a blocking finding returns to Hari.

Revision 4 change list, for the record:

Changes since revision 3 (`8aab9103236d6ef1ea526166928c22dc3a18e703`), applying #650 [decision 7336058091](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7336058091) (confirmed by Hari's thumbs-up, `scripts/decision-log.py --issue 650`) and the [revision 3 check](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7305623239):
- B1: 3C.7 step M8 is rewritten as M8a to M8f: the exact runner bytes that may change between the merged `main` and S, the pin of the new runner execution hash, the transition check, the layout proof that replaces the #598 one for the two changed targets, and how the #598 bridge chains to it. Revision 3's sentence that the #598 bridge "keeps authenticating" without change is removed; it was wrong.
- B2: 2.3 item 10 now allows the two `COHORTS` loops (`c5_workflow.py` lines 302 to 307) and names every runner line that may change; 2.3 item 11 names the checker additions.
- B3 to B5: questions Q1 to Q3 are answered by decision 7336058091 points 1 to 3 (section 11a). Section 11 states `None`.
- 4C gains V20 to V23 and 6.3 their tests, positive and one byte off.
- 3C.7 step M0 records that [decision 7336092750](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7336092750) meets it.
- The check's notes: section 2 says "four"; section 14's `c06-sizing` estimate is corrected; the unverified "4-core container" sentence is gone with Q1; section 10 (c) lists the hosted receipts.
- "Paths that must not change" adds the coordinator and companion workflows, `stryker-c5-config.json` and `CAMPAIGN_LIMITS`, which M2 already forbade.
- Revision 4 citations are read on `main` at `d7981f945b551e6d5427be8261fd3766b69042f0`. No file under `src/Parchwell.Verifier/`, `tests/Parchwell.Verifier.Tests/Mutation/` or `.github/workflows/` changed between `9cb8e490` and that commit (`git diff --stat`), so every revision 3 line citation holds.

This revision changes a contract and resolves blocking findings, so it gets the one further fresh check decision 7336058091 point 4 allows. A clean result is approved under decision 7255375760 point 6; a blocking finding returns to Hari.

Revision 3 change list, for the record:

Changes since revision 2 (`4a1e0e0fbe9005c6f20098f2e8d3e199cce47387`), applying #650 [decision 7305212763](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7305212763) (confirmed by Hari's thumbs-up, `scripts/decision-log.py --issue 650`) point 2, which replaces section 3C.7 for `c06-verifier`:
- 3C.7 is replaced: the method (hosted full-suite timing of the two changed consumer targets, as the #598 consumer qualification did), its order, its caps and exhaustion actions, and the checker bridge that pins the new receipts. It states the facts that make it necessary, including a probe of this planning session.
- Consequences of that method, each listed so that the check can judge it against "Nothing else in the plan changes": section 2 gains pull request `c06-sizing` (2.4) before `c06-verifier`, and 2.3 gains the mutation helper files the method changes; "Paths that must not change", the invariant in section 5 and the stop rule in section 13 except the two changed targets; 4C gains V14 to V19, 6.3 their tests, 8.3 C2 and C5, and 8.4 the `c06-sizing` commands; section 10 (a), section 12 and section 14 are updated.
- Section 11 lists three open questions for Hari (Q1 to Q3). The method adds a pull request to the approved split, changes a protected workflow and needs a dispatch that no decision names (standing decision [#499 7234963031](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/499#issuecomment-7234963031) point 3).
- Section 1 adds decision 7305212763 to the authority list. The revision 3 base is `main` at `9cb8e4907db9a0fbe6e886b32b999ce1cfba424e` (the merge of #675) for every citation that 3C.7 and section 11 add.

This revision changes a scope and the mutation qualification contract, so it gets the one further fresh check decision 7305212763 point 3 allows. A blocking finding returns to Hari.

Revision 2 change list, for the record:

Changes since revision 1 (`cabfdb98210ceb502ff668274a6b6b9acbe8cdc0`), applying #650 [decision 7277628363](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7277628363) (confirmed by Hari's thumbs-up, `scripts/decision-log.py --issue 650`) on the [revision 1 check](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7275692702):
- Point 1: the expected outcome is approved with the check's B5 corrections. 3A.1 adds the Confluent.Kafka `IConsumer.cs` source (i), rewords the leader-role sentence (ii) and the leader-trial count (iv), and changes H1's `contradicted_when` and `successor_late`'s `when` (iii). `counted_repeats` says which repeats H1's contradiction reads. Section 9 adds S9. The hash and line count are recomputed.
- Point 2: H2's `contradicted_when` gains the `observed_microseconds = 117000000` condition, with the two worked examples of the decision beside the rule in 3A.1, and no verifier test.
- Points 3 to 8: the answers to questions 2 to 7. Section 11 states `None`; the questions and answers are in section 11a. Sections 2.3, 3B.5, 3C.8, 7 and 12 cite the decision.
- The check's B1 (3B.2 stop-thread results, W14), B2 (3B.2 S4c waits for the first Job, W3 and W15), B3 (3C.2 `MemberWindowMs`, V1), B6 (the dispatch estimate, section 11a question 7) and B7 (section 14), each with the literal text the check or the handoff gave. One difference: B7's "about 230 to 290 lines" for `c06-scenario` becomes "about 237 to 297 lines", because the approved corrections make `expected.yaml` 177 lines instead of 169, and the parts listed sum to 237 to 297.
- The check's P2-1 and P2-2 stay `apply in implementation`; this revision does not apply them.
- Section 1 cites [control action 7277631213](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7277631213), which records the level 2 reading (check note N2).

This revision answers open questions and changes requirements, so it gets a fresh check, the last the cap allows (decision 7277628363, last paragraph).

# c06-run: C06 scenario completion, workflow and verifier

This plan covers the last three C06 pull requests of the approved five-part split, as one ordered set: `c06-scenario` (the expected outcome and the load generator admission), `c06-workflow` (the scientific workflow runs C06, including the successor subject Job) and `c06-verifier` (the verifier judges two subject instances). Together they let one dispatch of `scenario.yml` produce a judged C06 run; none of them dispatches anything or publishes a result. The expected outcome, the decision rules, the policy values, the workflow time budget, the blueprint wording, the deployment assumptions and the dispatch were decided by Hari in [decision 7277628363](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7277628363) (section 11a).

Base commit: `main` at `b565e5668c6e3bc7f55e81e0202cc47f56356a7a` (the merge of #669). Every repository citation below is read at that commit unless another ref is named. `main` has since moved to `7d25f8769a9ce994930db28353689ee0b1ce1468` (the merge of #670), which changes only `.github/workflows/verifier-c5-sizing.yml`, its committed copy and `docs/operations/verifier-c5-sizing.md`, none of them a file this plan changes or cites, so every citation holds there too.

## 1. Goal and authority

Goal. After the three pull requests merge, a dispatch of `.github/workflows/scenario.yml` with scenario `C06` runs five repeats of C0 (dynamic membership) and five of C1 (static membership). In each repeat the workflow deletes the first subject instance's pod 60 s after the start line, confirms that its process ended, deletes that Job, and starts a successor subject Job with the same name. The verifier judges the witness and both subject instances, and the judge and archive carry the result to an evidence pack that `scenarios/C06/expected.yaml` assesses. Today none of this runs:
- The workflow has no C06 input (`.github/workflows/scenario.yml` lines 11 to 22) and nothing starts a later subject instance (`infra/scripts/phase/consumer_repeat.py` line 36 `MEMBERS`, line 60 `STOP_SCENARIOS = ("C18",)`).
- The load generator admits C03, C10, C01 and C18 only (`src/Parchwell.LoadGen/Run/Input/LoadGenHostOptions.cs` line 67).
- The verifier admits C01, C03, C10 and C18 only (`src/Parchwell.Verifier/Common/Consumer/ConsumerVerificationPlan.cs` line 38) and requires exactly one subject and one witness (`src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/ConsumerJudgement.cs` line 29).
- No `scenarios/C06/expected.yaml` exists.

Authority, in creation order:
- The issue body of #650 (split entry 3 of #597; planning by Claude Code with this skill).
- On parent #597: the split ([decision 7236013792](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/597#issuecomment-7236013792) point 2); two configurations only (point 1); [decision 7235680921](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/597#issuecomment-7235680921) points 1, 2, 3 and 6 (batch order, the narrowing and its untested folds, the workflow deletes the subject's pod, the smoke settles `group.instance.id`); [decision 7254869823](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/597#issuecomment-7254869823) point 1 (the C06 verdict follows the C06 run).
- #650 [decision 7255375760](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7255375760) (confirmed): point 1, `expected.yaml`, workflow admission and the verifier stay behind the smoke; point 2, `session.timeout.ms` `120000` provisional, "to be resized from the smoke's measurement"; point 3, instance IDs `c06-subject` and `c06-witness`; point 4, the five-part split; point 6, the approval route (the standing decision [#499 7234963031](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/499#issuecomment-7234963031) and the label decision [#597 7237175612](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/597#issuecomment-7237175612)). Point 3 of the standing decision keeps expected outcomes, verdicts, thresholds, the test set, time limits, workflow changes and dispatches with Hari.
- #650 [decision 7260632673](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7260632673) (confirmed) point 6: "Otherwise the C06 result states the roles observed and no level 2 runs."
- #650 [decision 7260728144](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7260728144) (confirmed) point 1: `debug: cgrp` is on in the scientific C06 runs, every member.
- #650 [decision 7271619655](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7271619655) (confirmed) and its [approval 7271828983](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7271828983), whose deferred-work line holds C06 pull requests 3 to 5 behind the leader smoke.
- The approved plans on `claude/650-plan`: c06-static-member revision 3 at `c9c821a9d10aa461235c43cb64fe61b0372f48c0`, section 12 entries 3 to 5 (the content of these three pull requests); c06-static-smoke revision 2 at `cb6eaf1183ea4532d9af9649782f43ac19512445`, section 12 "Telemetry filter" and the paragraph that requires this plan to expect `debug` `cgrp` in every member's settings and to propose the blueprint wording for it; c06-leader-smoke revision 2 at `8327915ebc130c15f738fe682854c0b0baeab011`, section 12.
- docs/blueprint.md ADR-022 "Amendment 1: C18, C06 and C04" (lines 804 to 845), ADR-014 (lines 478 to 499) and section 12, C06 rows (lines 1227 and 1334).
- #650 [decision 7277628363](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7277628363) (confirmed), points 1 to 8: the expected outcome with the B5 corrections, the H2 fix, `session.timeout.ms` 120000, the policy values, the C06 time budget, the blueprint sentence, D1 to D3 accepted by name for pull requests 4 and 5 and the dispatch, and the mutation campaign and dispatch after merge; and the check's B1, B2, B3, B6 and B7 fixes as literal text.
- #650 [decision 7336058091](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7336058091) (confirmed): point 1, route (a), the runner transition and rebuilt consumer bridge for `c06-verifier`, modelled on #598, resolving the revision 3 check's B1 and B2, with the new protected pull request `c06-sizing`, and no job-capacity raise; point 2, one sizing dispatch plus one re-cut and one more dispatch, any further dispatch Hari's; point 3, the #598 policy values (2150 s, the R7 limits, at most 6 `local-shard` runs); point 4, one more fresh check. It keeps decision 7305212763 points 1 and 4.
- #650 [decision 7336092750](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7336092750): Hari's confirmation that both #598 acceptance runs are pinned, which meets 3C.7 step M0. It changes nothing else.
- #650 [decision 7336543020](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7336543020) (confirmed): point 1, the offline prototype of the route (a) checker change on `claude/650-c06-verifier-wip` only; point 2, the reuse report, a report only; point 3, revision 5 written from the prototype, with one more fresh check, a clean result approved under decision 7255375760 point 6 and a blocking finding returned to Hari. It keeps decision 7336058091 points 2 and 3 and decision 7305212763 point 4. The prototype's [report 7337389733](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7337389733) is evidence, not authority; [control action 7337460716](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7337460716) records the control session's rerun of its 19 tests.
- #650 [approval 7339060059](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7339060059) of revision 6, with its `apply in implementation` findings (P2-1 to P2-3 of check 7339034686, which revision 7 keeps).
- #650 [decision 7357935366](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7357935366) (confirmed): one more focused review round for pull request 674, and the 2,000 s planning target for a 34-shard re-cut, which the sizing run could not meet ([control action 7357349234](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7357349234)).
- #650 [decision 7358215924](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7358215924) (confirmed): point 1, p3 split into a cohort pair; point 2, as many extra `consumer-judgement` shards as needed for every shard of the two changed targets to project at most 2,000 s, from the costs of sizing run 46947045159 with setup at the worst observed value; point 3, the job-capacity raise of exactly the added count, with its effect on the 4,200 s paired limit stated here; point 4, one re-cut dispatch of all shards of the two targets at S2, ceiling that count times 50 job-minutes; point 5, one more fresh check. Unchanged: the review budget, the R7 limits, the 2,150 s checker ceiling and the released hold. The 2,000 s target is a planning target, not a checker limit.
- #650 [approval 7360061059](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7360061059) of revision 8, and [decision 7368947943](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7368947943) (confirmed; a review round for pull request 674).
- #650 [decision 7370676190](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7370676190): route A, re-cut for the slowest hosted CPU model; no re-run of the five shards and no change to the 2150 s, 2650 s or 3000 s limits.
- #650 [decision 7371324158](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7371324158) (confirmed): point 1, the 10 percent margin at EPYC 7763 speed, 42 shards, companion limit 189, the cohort split kept and the Xeon 8370C caveat accepted as a known risk, with the implementer's exact layout; point 2, revision 9 replaces 3C.7a, with exactly one fresh check; point 3, a review round for pull request 674; point 4, a new sizing pull request with 42 rows; point 5, one further sizing dispatch, ceiling 2,100 matrix job-minutes, cap one, and no receipts of runs 46947045159 and 47048840914 used at the new commit.
- #650 [decision 7338367948](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7338367948) (confirmed): point 1, a re-cut re-measures all 34 shards at S2 only if the first run forces it, within decision 7336058091 point 2's cap, ceiling 1,700 matrix job-minutes; point 2, a focused revision 6 with tests (a) to (c); point 3, one more fresh check, a clean result approved under decision 7255375760 point 6; point 4, P2-1 to P2-5 of check 7337769219 adopted; point 5, a reuse note for issue 651. It keeps decision 7336058091 points 2 and 3, the P1 waiver and the released hold.
- #650 [decision 7305212763](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7305212763) (confirmed): point 1, nothing from `c06-verifier` (pull request 674) merges and its branch does not merge `main` until Hari confirms on #650 that both #598 acceptance runs are pinned; point 2, this revision replaces 3C.7, measuring the two changed targets by a method docs/operations/verifier-mutation.md accepts for a changed target; point 3, one further fresh check, and a blocking finding returns to Hari; point 4, the chart-assertion waiver for pull request 674.

Smoke evidence this plan uses, recorded by the control session (evidence, not authority): [control action 7271113925](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7271113925) (run 46363532853, three trials, stopped subject a follower, `static_membership` `honoured`, stop-observed to successor assigned 6.074, 6.084 and 7.601 s, delete issued to successor assignment seen 20.5, 20.5 and 21.6 s) and [control action 7274975168](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7274975168) (run 46386950289, three trials, stopped member the leader, `honoured`, `observer_rebalanced` false; subject-stop trial 6.153 s; delete issued to successor assignment seen 20.4 to 20.6 s). The second states that both roles are now observed honoured. [Control action 7277631213](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7277631213) records that level 2 is done under decision 7260632673 point 6, that no further level 2 run is planned, and that the C06 result states the roles observed in the two smokes.

## 2. Scope

An ordered set of three pull requests under docs/agents/factory.md "Item lifecycle" step 3 "Split by scope". Each merges green on its own. All three touch protected paths, so Hari merges each. Revision 3 inserts a fourth, `c06-sizing` (2.4), between `c06-workflow` and `c06-verifier` (decision 7336058091 point 1). `c06-scenario` (#672) and `c06-workflow` (#673) have merged.

### 2.1 Pull request 3: `c06-scenario`

Files allowed to change:
1. `scenarios/C06/expected.yaml` (new, protected; section 3A.1, byte for byte).
2. `src/Parchwell.LoadGen/Run/Input/LoadGenHostOptions.cs`: line 67 gains `or "C06"`; the summary comment at line 61 names C06 with the others.
3. `src/Parchwell.LoadGen/Parchwell.LoadGen.csproj`: one `Content` line for `scenarios/C06/scenario.yaml`, in the form of line 32, and nothing else (protected).
4. `tests/Parchwell.LoadGen.Tests/Host/C03AdmissionTests.cs`: the comment at line 18 names C06; theories 1 (lines 38 to 51), 2 (lines 53 to 66) and 3 (lines 80 to 103) gain the C06 cases of section 6.
5. `tests/Parchwell.Scenarios.Tests/StaticConsumerProcessingDefinitionTests.cs`: one new test, the hash test of section 6.
6. `docs/operations/scenario-contract.md` line 172: the C06 sentence replaces "this is a provisional policy value, not a measurement, to be resized from the static-membership smoke (#650 decision 7255375760, point 2)" with "a policy value sized from the C06 smokes (runs 46363532853 and 46386950289), not a measurement (#650 decision 7277628363 point 3)".
7. `docs/operations/consumer-workflow.md` line 1: "C06 has its scenario and load generator input; its workflow admission and verifier come with pull requests 4 and 5 of the C06 split."
8. `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`, only if acceptance command A3 reports the change relevant, and then only by what `renew` writes (section 3A.4).

### 2.2 Pull request 4: `c06-workflow`

Files allowed to change:
1. `.github/workflows/scenario.yml` and its byte copy `docs/operations/workflows/scenario.yml.txt` (protected), only at the places of section 3B.1.
2. `infra/scripts/lifecycle/check-offline.sh` line 82 (the pinned options list gains `'C06'` after `'C18'`).
3. `infra/scripts/phase/consumer_repeat.py` (sections 3B.2 to 3B.5).
4. `infra/scripts/phase/phase.py` only for the successor record mode of 3B.3 and the collect destination of 3B.4.
5. `infra/scripts/lifecycle/lifecycle.sh` `collect_job` (lines 287 to 365): an optional destination name (3B.4).
6. `infra/scripts/phase/archive.py` and `infra/scripts/phase/archive_pack.py` (3B.6).
7. Tests: `infra/scripts/phase/tests/test_consumer_repeat.py`, `test_phase.py`, `test_workflow.py`, `test_archive_config.py`, `test_archive_consumer.py`, `test_archive_pack.py`; `infra/scripts/tests/test_lifecycle.py`.
8. `docs/operations/consumer-workflow.md` and `docs/operations/archive-smoke.md` (the rule text of 3B; consumer-workflow.md owns the repeat order and budget, archive-smoke.md cites it).

### 2.3 Pull request 5: `c06-verifier`

Files allowed to change:
1. `src/Parchwell.Verifier/Common/Consumer/ConsumerVerificationPlan.cs`, `ScenarioConsumerVerificationPlanSource.cs`, `ConsumerArtifactCodec.cs`, `ConsumerArtifactReader.cs`.
2. `src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/ConsumerJudgement.cs`, `src/Parchwell.Verifier/VerifyRun/Consumer/ConsumerRepeatExtension.cs`.
3. `src/Parchwell.Verifier/Judge/ConsumerPhaseEvidence.cs`, `src/Parchwell.Verifier/Common/Phase/PhaseWireCodec.cs` (line 350), `src/Parchwell.Verifier/VerifierHostOptions.cs` (doc comment), `src/Parchwell.Verifier/VerifierHostOptionsValidator.cs` (lines 28 to 30 and 50).
4. `src/Parchwell.Verifier/Parchwell.Verifier.csproj`: one `Content` line for `scenarios/C06/scenario.yaml`, in the form of line 31.
5. `charts/parchwell/templates/jobs.yaml` line 193 and `charts/parchwell/values.schema.json` line 1227: C06 joins C18 for the two verify runtime values; `infra/scripts/phase/phase.py` `consumer_subject_stop` (lines 658 to 668) and its caller at lines 705 to 706 for C06; `charts/parchwell/tests/test_consumer_chart.py`.
6. Tests under `tests/Parchwell.Verifier.Tests/Consumer/` (new file `ConsumerSuccessorJudgementTests.cs`, and the cases of section 6) and `infra/scripts/phase/tests/test_phase.py`.
7. `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`, by the merge of `main` (M1), the records and the new timing context of M7, and what the `renew` of M9 writes under M8g, and nothing else (revision 5, revision 4 check B1).
8. `docs/operations/verifier-contract.md` (lines 97, 128 and 136), `docs/operations/chart-contract.md` line 163, `docs/operations/consumer-workflow.md` line 57.
9. `docs/blueprint.md` line 826 only, by the literal text of 3C.8 (decision 7277628363 point 6). Protected.
10. `tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py`, only these places, at the lines they hold at `9cb8e490` and `d7981f94` (revision 4, check B2): (a) the `PRIMARY_CUTS` values for `consumer-judgement` and `consumer-phase-evidence` (lines 271 and 272); (b) the four integer arguments of the two `range` pairs in the two `for suffix, identifiers in zip(("a", "b"), ...)` statements whose bodies name `consumer-phase-evidence-p1` and `consumer-phase-evidence-p2` (lines 302 and 305; their bodies, lines 303 to 304 and 306 to 307, stay); (c) the values inside the two annotated literals `CONSUMER_PHASE_EVIDENCE_P1_COHORT` and `CONSUMER_PHASE_EVIDENCE_P2_COHORT` (lines 1247 to 1354), keeping each literal's four keys `source_sha256`, `inventory_sha256`, `bootstrap` and `identities`. Each as 3C.7 steps M2 and M8a set. Revision 7 (3C.7a R1 and R2) also allows, and only at S2 and after: (d) the count of `consumer-judgement` in `TARGETS` (line 59 at S `a06a55e9`), 17 to 18, and at S2 under revision 9 the counts of `consumer-judgement` and `consumer-phase-evidence` (lines 59 and 60), 22 and 15 (3C.7a R2); (e) a third `for suffix, identifiers in zip(("a", "b"), ...)` statement for `consumer-phase-evidence-p3`, directly after the p2 statement, in the p2 statement's form; (f) a third annotated literal `CONSUMER_PHASE_EVIDENCE_P3_COHORT: CohortDefinition`, directly after the p2 literal, with the same four keys; (g) the two lines `    if owner == "consumer-phase-evidence-p3":` and `        return CONSUMER_PHASE_EVIDENCE_P3_COHORT`, directly after the p2 branch of `cohort_definition` (lines 1371 to 1372 at S).
11. `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py` (revision 5; lines at `d7981f94`): new constants and functions of 3C.7 M8b to M8g, and changes only at these existing places: `campaign_validator_is_reviewed` (lines 616 to 621); a second typed cohort table after `TYPED_COHORTS` (lines 994 to 1000), with `TYPED_COHORTS` itself unchanged; the ownership check in `runner_literals` (lines 1044 to 1049); the `EXACT_TIMING_PAIRS` lookup in `provenance_errors` (line 1900) and in `renew_v2` (line 3211); `consumer_sizing_descriptors` (lines 2417 to 2420); `consumer_receipt_inventory` (lines 2550 to 2573); `consumer_timing_linked` (lines 2597 to 2609); `AdditiveBridge` (line 2683), `additive_bridge` (lines 2741 and 2764 to 2768); `additive_assessment_errors` (lines 2793 to 2797 and 2815 to 2817); `validate` (lines 2851 to 2856 and 3005 to 3009); `check` (lines 3104 to 3106 and 3111); `renew` and `renew_v2` (lines 3168 and 3208 to 3236). `tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py` and `test_c5_workflow.py`: the tests of 6.3 V14 to V33. Revision 7 also allows (revision 8, decision 7359890499 point 1): the two typed cohort name tests in `runner_literals` (lines 1015 and 1028 at `d7981f94`) and the declaration loop of `committed_physical_owners` (line 1118) read the declaration names and owners of every table in the cohort tables of M8b, not `TYPED_COHORTS` alone.
12. `docs/operations/verifier-mutation.md`: the "Issue 598 consumer targets" section gains the C06 re-measurement of the two targets, its source S, its run, and one sentence recording the runner transition from S4 to S with the M8b runner pin (revision 3; revision 5, revision 4 check note N4). Beside it (revision 6, P2-5 of check 7337769219): "For a head that descends from S, `renew` also accepts the runner change from `CONSUMER_RUNNER_EXECUTION_SHA256` to the S runner pin, and in every timing context it removes the assessment of each of the two C06 target paths whose measured hash equals the head's, and otherwise writes it with the head's hash and the earlier basis followed by the new `--basis` (issue 650, `items/650/plan-c06-run.md` 3C.7 M8b and M8g)." `docs/operations/verifier-c5-sizing.md` changes in `c06-sizing` only (2.4), and in the re-cut sizing pull request of M6.
13. Revision 7 (3C.7a R3). `.github/workflows/verifier-c5-mutation-companion.yml` (protected; no committed copy under `docs/operations/workflows/`): only its matrix rows (lines 319 to 388 at S), so that its consumer rows are exactly the consumer shards of `c5_workflow.py` `SHARDS` in `SHARDS` order. `c5_runtime.py` line 330: `CAMPAIGN_LIMITS = {WORKFLOW: 178, COMPANION_WORKFLOW: 183}`, and `{WORKFLOW: 178, COMPANION_WORKFLOW: 189}` at S2 (revision 9, 3C.7a R3). `docs/operations/verifier-mutation.md` line 63: "The current limit is 178 coordinator and 183 companion mutation jobs. The expanded classifier used 146 companion jobs before the 35 consumer jobs were added; the C06 re-cut added two more ([issue 650 decision 7358215924](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7358215924) point 3)." followed by the line's existing links.

### 2.4 Pull request 5a: `c06-sizing` (revision 3; decision 7336058091 point 1)

Files allowed to change:
1. `.github/workflows/verifier-c5-sizing.yml` and its byte copy `docs/operations/workflows/verifier-c5-sizing.yml.txt` (protected; hard safety rule 8): the `source_sha` default (line 10 at `9cb8e490`), the pinned source check (line 65), and the matrix (lines 22 to 38), as 3C.7 step M4 sets. Nothing else: triggers, the main-only guards (lines 17 and 64), permissions, timeouts and steps stay.
2. `docs/operations/verifier-c5-sizing.md`: the first paragraph names the C06 re-measurement, its 34 shards and the source S; the #598 paragraphs move under "Earlier consumer-verifier sizing runs".

This pull request changes no mutation input: `c5_runtime.py check` does not hash the sizing workflow (it is absent from `c5-runtime-qualification.json` and from `c5_runtime.py` at `9cb8e490`).

Paths that must not change in any of the four: `infra/persistent/`, `infra/ephemeral/`, `infra/cluster/`, `results/`, every `expected.yaml` other than `scenarios/C06/expected.yaml`, every `scenario.yaml`, `scenarios/profiles/`, `src/Parchwell.Kafka/`, `src/Parchwell.Enrichment/`, `src/Parchwell.Scenarios/`, every other workflow under `.github/workflows/`, `AGENTS.md`, `CLAUDE.md`, and every mutation target source listed in `c5-runtime-qualification.json` `targets` (34 files at `9cb8e490`), except `src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/ConsumerJudgement.cs` and `src/Parchwell.Verifier/Judge/ConsumerPhaseEvidence.cs` in `c06-verifier` (3C.7, revision 3). Also unchanged in all four (revision 4): `.github/workflows/verifier-c5-mutation.yml`, `.github/workflows/verifier-c5-mutation-companion.yml` except its matrix rows (2.3 item 13, revision 7), `tests/Parchwell.Verifier.Tests/Mutation/stryker-c5-config.json`, `CAMPAIGN_LIMITS` except the companion value of 2.3 item 13 (revision 7) (`c5_runtime.py` line 330), and every byte of `c5_workflow.py` outside 2.3 item 10. `c06-sizing` changes only the files of 2.4.

## 3. External contracts

### 3A. `c06-scenario`

#### 3A.1 Exact content of `scenarios/C06/expected.yaml`

The lines between the fences, LF endings, a final newline. SHA-256 `c5e262e6b6d16f1193ae7d7d76d47442498683ea741b2b7d477a652ef233159d`, 177 lines.

```yaml
schema_version: 1
id: C06
subject: >-
  Microsoft suggests a unique group.instance.id per consumer instance to
  reduce rebalances from transient disconnections, and gives
  session.timeout.ms a constraint of 6000 to 300000 on Event Hubs.
  librdkafka v2.16.0 documents that a static member can leave and rejoin
  within session.timeout.ms without a rebalance, keeping its assignment, and
  sends no leave group request on close. A dynamic member that closes
  leaves the group, so the group rebalances.

assessment_rules:
  counted_repeats: >-
    complete_valid only, with reassignment.microseconds not null; H1's
    contradicted_when reads every complete_valid repeat
  repeats_per_configuration: 5
  replacements: 0
  evidence: >-
    The verifier consumer block of each repeat: status, counts,
    reassignment, witness_rebalance, successor_same_partitions,
    shutdown_margin, consumer_errors and partition_events
    (docs/operations/verifier-contract.md). Reassignment runs from the first
    subject instance's stop_observed row to the earliest assigned row, from
    the witness or the successor, that holds every partition the first
    instance held then; reassignment.member names which. witness_rebalance
    counts the witness's partition_event rows by kind from that
    stop_observed row until 117000000 microseconds after it, or until the
    witness's registration time plus its 360000 ms window if that is
    earlier, so the witness's own final close is never counted;
    witness_rebalance.observed_microseconds is the length of that interval.
    The members run on the one workload node. A repeat whose first instance
    wrote no stop receipt is incomplete
    (consumer_stop_receipt_missing) and is not counted.
  stop_point: >-
    The workflow deletes the first subject instance's pod 60000 ms after the
    start line, with the chart's 30 s termination grace. The instance
    finishes the message in progress, appends a stop_observed row, calls
    Close and Dispose, and writes a stop receipt. Once the workflow has
    confirmed that its process ended, it deletes that Job and starts the
    successor, a new Job with the same name, whose 360000 ms window runs
    from its own start (ADR-022 Amendment 1). In C1 the subject instances
    share group.instance.id c06-subject and the witness uses c06-witness;
    in C0 no member sets it. The subject instances run session.timeout.ms
    120000; the witness runs the baseline, including session.timeout.ms
    30000. Every member runs debug cgrp.
  window_policy: >-
    117000000 microseconds is the subject's session.timeout.ms minus
    heartbeat.interval.ms 3000, because the first instance's last heartbeat
    can precede its stop by up to 3000 ms. A successor that is assigned
    later may have rejoined after its session ended, so that repeat neither
    supports nor contradicts H1. The 120000 ms is a policy value sized from
    the C06 smokes, not a measurement of this run.

configurations:
  C1:
    H1_static_successor_rejoins_without_rebalance:
      question: >-
        With static membership, does the successor hold the first subject
        instance's partitions within the session timeout, with no rebalance
        seen by the witness?
      holds_when: >-
        All 5 repeats counted, and in each reassignment.member is successor,
        reassignment.microseconds < 117000000, successor_same_partitions is
        true, witness_rebalance.observed_microseconds = 117000000, and
        witness_rebalance.assigned, witness_rebalance.revoked and
        witness_rebalance.lost are each 0.
      contradicted_when: >-
        In at least one complete_valid repeat,
        witness_rebalance.observed_microseconds = 117000000 and
        witness_rebalance.assigned + witness_rebalance.revoked +
        witness_rebalance.lost >= 1, whatever reassignment is.
      otherwise: inconclusive
    successor_late:
      mode: finding
      when: >-
        In at least one counted repeat, reassignment.microseconds >=
        117000000 and witness_rebalance.assigned, witness_rebalance.revoked
        and witness_rebalance.lost are each 0.
      text: >-
        The successor was assigned later than the session timeout allows for,
        with no partition event at the witness, so that repeat cannot show whether a static member rejoins without a
        rebalance. It is reported on its own line with the times, and H1 is
        then inconclusive unless another repeat contradicts it.
  C0:
    H2_dynamic_stop_rebalances:
      question: >-
        With dynamic membership, does the first subject instance's Close
        make the group rebalance, so that the witness holds its partitions
        before the successor does?
      holds_when: >-
        All 5 repeats counted, and in each reassignment.member is witness,
        reassignment.microseconds < 117000000, and
        witness_rebalance.assigned >= 1.
      contradicted_when: >-
        All 5 repeats counted, and in at least one
        witness_rebalance.observed_microseconds = 117000000 and
        witness_rebalance.assigned, witness_rebalance.revoked and
        witness_rebalance.lost are each 0.
      otherwise: inconclusive
  both:
    committed_never_processed:
      mode: finding
      when: >-
        In at least one counted repeat, counts.committed_never_processed >= 1.
      text: >-
        A message was marked done without being processed. With
        auto.offset.reset latest, a partition that had no committed offset
        when the first subject instance stopped is reset to latest when
        another member takes it, so messages that arrived in between are
        skipped, as in C01's and C18's results (inference from the baseline).
        It is reported on its own line, with the partitions concerned, and
        does not change the verdict.
    processed_again:
      mode: recorded_only
      value: counts.processed_again per repeat
    reassignment:
      mode: recorded_only
      value: reassignment.microseconds and reassignment.member per repeat
    shutdown_margin:
      mode: recorded_only
      value: >-
        Per repeat, shutdown_margin.receipt_microseconds and
        shutdown_margin.process_end_microseconds of the first subject
        instance, each against the 30 s grace.
    consumer_errors:
      mode: recorded_only
      value: >-
        The number of consumer_error rows of the first subject instance, the
        successor and the witness, per repeat.
    partition_events:
      mode: recorded_only
      value: >-
        Per repeat, the number of partition_event rows of the first subject
        instance, the successor and the witness by kind (assigned, revoked,
        lost), each after its own first assigned row. In C0 the successor's
        join and the witness's own close are expected to add rebalances;
        they are not judged.

verdict:
  confirmed_when: H1 and H2 each hold.
  contradicted_when: H1 is contradicted and H2 holds.
  no_verdict_when: >-
    neither of the above, including when H2 is contradicted, because then the
    dynamic control did not show the rebalance that static membership is
    meant to avoid; the run is investigated, not published.
  smoke_run: never published as a result; it gives no verdict.
  separate_lines: >-
    the committed_never_processed and successor_late findings, the
    reassignment values, the shutdown margins, the consumer-error counts and
    the partition-event counts are published on their own lines and do not
    change the verdict.
  text_must_state:
    - The stop point and window policy in assessment_rules.
    - The workload is synthetic and its load lasts 150 s, the same as C01's.
    - The result covers one stop and one rejoin of Job members, not a rolling
      deploy. That a successor Job looks the same to the broker as a rolled
      pod is inference.
    - Deployment versus StatefulSet, rolling update surge, node drain and AKS
      upgrade with a PDB, and duplicate group.instance.id fencing are not
      tested (docs/blueprint.md section 12, C06 row).
    - The scientific run does not judge which member led the group; no step
      reads the role from the members' logs. The two C06 smokes, runs
      46363532853 and 46386950289, saw no rebalance on a static restart in
      three trials with the stopped member a follower and three with the
      stopped member the leader (once the subject, twice the witness through
      its failure path). Those are smoke observations, not this verdict.
    - Microsoft states that Event Hubs does not use Apache Kafka code, so
      librdkafka's description of static membership describes the client,
      not the broker.

sources:
  - https://learn.microsoft.com/en-us/azure/event-hubs/apache-kafka-configurations
  - https://learn.microsoft.com/en-us/azure/event-hubs/event-hubs-features
  - https://learn.microsoft.com/en-us/azure/event-hubs/apache-kafka-frequently-asked-questions
  - https://github.com/confluentinc/librdkafka/blob/v2.16.0/CONFIGURATION.md
  - https://github.com/confluentinc/librdkafka/blob/v2.16.0/INTRODUCTION.md
  - https://github.com/confluentinc/confluent-kafka-dotnet/blob/v2.16.0/src/Confluent.Kafka/IConsumer.cs
```

Basis for the hypotheses (section 9 sources): S1 and S2 for the claim; S3 and S4 for the client behaviour (static members rejoin within `session.timeout.ms` without a rebalance, send no leave group request on close); ADR-022 "Amendment 1" consequences for the narrowing (line 836) and the timing rule (line 825). Why each element:
- H2 is the control. If a dynamic Close does not rebalance the group, the same evidence cannot separate "static membership honoured" from "nothing happened", so a contradicted H2 gives no verdict, not a contradiction of Microsoft's guidance.
- H1 counts a witness partition event only inside 117 s after the stop, and never the witness's own final close: the worker writes a `revoked` row during the witness's Close at the end of its window (`ConsumerProcessingWorker.cs` lines 59 and 136 to 142), and the registration is written before the window starts (lines 55 and 73), so registration time plus 360000 ms is never later than the window end. In C1 the witness's own close also sends no leave request, so the successor sees a rebalance 30 s later (the witness's baseline session); that is outside the interval and only recorded.
- The member names `witness` and `successor` and the field names in `evidence` are new; pull request 5 adds them under exactly these names (3C.5). `counts.*`, `shutdown_margin.*` and `reassignment.microseconds` exist for C18 today (`docs/operations/verifier-contract.md` line 128).
- One workload node (`infra/cluster/aks.tf` line 44, `count_of = 1`), so the `different_nodes` reason of the timing rule is not expected; if it occurs, the repeat is not counted.
- `successor_late` exists because a late successor is a harness delay, not evidence about Event Hubs.

- H1's contradiction reads every `complete_valid` repeat with the full 117 s observed, whatever `reassignment` is (decision 7277628363 point 1 (iii)). If Event Hubs treated the successor as a new member, the witness would see a revoked row inside the interval, but no single assignment might cover the first instance's partitions before about 120 s; the rule still records that as a contradiction, as ADR-022 line 839 requires. `successor_late` applies only when the witness wrote no partition event.
- H2's contradiction needs the full 117 s observed (decision 7277628363 point 2), because the witness interval can end earlier (3C.5; V10 uses 50 s). No code applies these rules: no file under `src`, `scripts`, `infra` or `tests` reads `holds_when` or `contradicted_when` (decision 7277628363 point 2; `git grep` at the base finds none). So there is no verifier test for them. Two worked examples, for the verdict session and the plan check:
  - (a) Five counted C0 repeats; four have `witness_rebalance.assigned` >= 1; the fifth has `assigned`, `revoked` and `lost` each 0 and `observed_microseconds` 60000000. H2 does not hold (that repeat fails `assigned >= 1`) and is not contradicted (no quiet repeat was observed for 117 s): H2 is inconclusive.
  - (b) The same, with the fifth repeat's `observed_microseconds` 117000000: H2 is contradicted.

#### 3A.2 Load generator admission

`IsAcceptedPair` accepts `C06` with phase `C0` or `C1` and the configuration of the same name, as for C18. Its callers (`LoadGenHostOptions.cs` line 103, `src/Parchwell.LoadGen/Run/Publication/ProducerRunContext.cs` line 40) are unchanged. C06's `LoadGenProducer` role resolves to the baseline with no override, because `scenarios/C06/scenario.yaml` replaces only `EnrichmentConsumer` settings (lines 11 to 16).

#### 3A.3 `session.timeout.ms`

Unchanged at `120000` in both configurations, the value sized from the smokes (decision 7277628363 point 3). `ConsumerProcessingDefinitionReader.cs` line 145 pins it; this pull request does not change that file.

#### 3A.4 Mutation runtime qualification

This pull request changes none of the 31 target sources and is not expected to change a shared input: `scenarios/C06/scenario.yaml` is not in `shared_inputs` today (`c5-runtime-qualification.json`), and the LoadGen files it changes are not listed there (`src/Parchwell.LoadGen/packages.lock.json` is, and does not change). Acceptance command A3 runs `check`. If it reports the change relevant, the implementer runs `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py renew --head HEAD_SHA --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json --basis "C06 scenario completion (issue 650): admits C06 in the load generator and adds its expected outcome; no verifier target source changes."` and commits what it writes (docs/operations/verifier-mutation.md line 87).

### 3B. `c06-workflow`

#### 3B.1 Workflow

At each place `.github/workflows/scenario.yml` names C18 for the consumer route, C06 is added with the same value, and the artifact names use `c06`:
- line 18: the option `- C06` after `- C18`;
- line 82: the probe `PARCHWELL_PHASE` condition gains `|| inputs.scenario == 'C06'`;
- lines 224, 234 and 251: the probe upload names gain `inputs.scenario == 'C06' && 'c06-C0' ||` before the C18 term;
- line 292: the `full-C0` skip gains `&& inputs.scenario != 'C06'`;
- line 535: the `full-C3` `PARCHWELL_PHASE` condition gains `|| inputs.scenario == 'C06'`;
- line 569: the case list becomes `B04|B10|C03|C10|C01|C18|C06)`;
- lines 712, 722 and 739: the full-C3 upload names gain `inputs.scenario == 'C06' && 'c06-C1' ||`.

No trigger, permission, environment, `timeout-minutes` or other job changes. The committed copy stays byte-equal. The scientific run ID is `c06-<run_id>-<run_attempt>` (`phase.py` lines 440 and 483).

#### 3B.2 Order of one C06 repeat

C06 runs the C18 steps S1 to S4a unchanged (`docs/operations/consumer-workflow.md` lines 22 to 39), reading 60 s from `STOP_AFTER_START_LINE_SECONDS` (`consumer_repeat.py` line 61), which equals C06's `after_start_line_ms: 60000` (`scenarios/C06/scenario.yaml` lines 41 and 45). Then, on the same thread that deleted the pod:
- S4b. Confirm the end. Poll the pod watch every 1 s until it has delivered a `terminated` state for the recorded pod uid with `received_at` after `issued_at`, at most 60 s after `issued_at`. The end is confirmed when the delete was issued with exit code 0 and that event arrived within the 60 s. Record `end_confirmed_at`, the runner time of the confirmation.
- S4c. Start with `lifecycle.sh wait-job <subject job> <remaining part of its deadline, at least 1 s>`, recorded on the first `consumer-subject` record as S6 records it (`complete`, `failed` or `unknown`); `unknown` takes the `delete_confirm` path, the successor is not applied and its record and verify are `not_attempted` with reason `consumer_wait_exhausted`. Then collect the first subject Job into `<subject job>/` (as C18), then delete that Job and confirm it gone with the existing `delete_confirm` (`consumer_repeat.py` lines 493 to 513).
- S4d. Render and apply the successor: mode `consumer-subject`, the same repeat and the same values, so the same Job name. Record its `applied_at`.

S5 (load generator) runs in parallel as for C18, and S6 waits for the stop thread before it starts.

The stop thread writes nothing to `phase-status.json`. It keeps the results of S4b to S4d in its stop state: `end_confirmed_at`; the first Job's wait outcome and its collect, delete and confirm exit codes; the successor's render and apply exit codes, deadline and `applied_at`; and whether the first Job's delete was confirmed. After S5 returns and the thread has joined, the main thread updates the `consumer-subject` record, appends the `consumer-successor` record and sets `safety_stop` when that delete was not confirmed, because `run_mode` holds its own copy of the state and saves it whole (`phase.py` lines 744 and 756 to 757). S6 waits for the successor Job, anchored to the successor's `applied_at`, and collects it into `<subject job>.successor/` (3B.4). S7 and S8 are unchanged. The watch and log stream of the first instance stop after S4b, not at the end of the repeat.

If S4b does not confirm the end, S4c and S4d do not run, the first subject Job is collected, deleted and confirmed as for C18, the successor record is `not_attempted` with reason `consumer_stop_unconfirmed`, and verify is `not_attempted` with the same reason. If S4c's delete is not confirmed, the existing `delete_confirm` failure path applies, the successor is not applied, and its record is `not_attempted` with reason `consumer_delete_unconfirmed`. If S4d's render or apply fails, the successor record carries that failure (`render_failed` or `apply_failed`) and verify is `not_attempted` with reason `consumer_apply_failed`. `consumer_wait_exhausted` still takes precedence over every reason here. A safety stop set before S4d means the successor is not applied and its record is `not_attempted` with reason `safety_stop`.

#### 3B.3 Records

A C06 repeat appends exactly seven records, in this order: `consumer-subject`, `consumer-witness`, `consumer-readiness`, `start-line`, `loadgen`, `consumer-successor`, `verify`. `consumer-successor` is the state record of the successor; its rendered Job is the `consumer-subject` Job of that repeat. C01, C03, C10 and C18 keep six records.

#### 3B.4 Evidence destinations

`collect_job` takes an optional destination name; without it, the destination stays `artifacts/<job>` (`lifecycle.sh` line 292). The first instance's evidence stays in `<subject job>/`, including `pod-stop.json`, `pods.stop.json` and the streamed log. The successor's evidence is collected into `<subject job>.successor/`, so `pods.json`, `collection-status.json` and the stream marker of the first instance are not overwritten. `pod-stop.json` for C06 holds the C18 keys plus `end_confirmed_at` (ISO 8601 UTC or null), its dialect is `c06_pod_stop`, and its keys stay closed.

#### 3B.5 Budget

For C06 only, the phase budget and repeat reserve are those of decision 7277628363 point 5: `CONSUMER_REPEAT_RESERVE_SECONDS` for C06 equals the worst case of one C06 repeat, computed by script from command timeouts in the same way as the C18 sum (`consumer-workflow.md` line 43), rounded up to the next 100 s; the C06 phase budget equals that reserve plus 2800 s. The additions to the C18 worst case are the bounds of S4b (60 s), S4c (the `COLLECT_SECONDS` 210 s and the `delete_confirm` bounds, lines 497 to 501) and S4d (the existing render and apply timeouts), and the successor's wait anchored to its own apply. The implementer records the computed sum and the script in `consumer-workflow.md`. C01, C03, C10 and C18 keep 7200 s and 5100 s.

#### 3B.6 Archive

`archive.py` admits C06 as it admits C18: `CONSUMER_SCENARIOS` (line 312), the stop branches at lines 1245 and 2054, the phases map (line 2241, `'C06': ('C0', 'C1')`) and the run prefix map (line 2250, `'C06': 'c06'`); `archive_pack.py` line 40. For C06 the archive also admits one `consumer-successor` record per repeat, read from `<subject job>.successor/`, and archives the successor's registration, record and completion receipt as a member, alongside the first instance's from `<subject job>/`. A second `consumer-subject` record in a repeat stays `InvalidArchiveConfig` (line 2036).

### 3C. `c06-verifier`

#### 3C.1 Admission

C06 joins C18 at: `IsConsumerScenario` and `IsStopScenario` (`ConsumerVerificationPlan.cs` lines 38 and 41), `ScenarioConsumerVerificationPlanSource.cs` line 20, `PhaseWireCodec.cs` line 350, `ConsumerArtifactCodec.cs` lines 15 and 25 (the stop scenarios become C18 and C06), `ConsumerArtifactReader.cs` line 23, `ConsumerPhaseEvidence.cs` line 50 (`CarriesStop`), and `VerifierHostOptionsValidator.cs` lines 28 to 30 and 50 (message "Consumer verify requires C01, C03, C06, C10 or C18."; the stop-option message names C18 and C06). The chart passes the two verify runtime values for C06 as for C18 (`jobs.yaml` line 193, `values.schema.json` line 1227), from the first instance's `<subject job>/pod-stop.json` (`phase.py` lines 658 to 668).

#### 3C.2 Plan

`ConsumerVerificationPlan` gains `SubjectInstances` (1 unless the scenario names it; C06: 2), `SubjectInstanceId` and `WitnessInstanceId` (`group.instance.id` values, null in C0) and `DebugContexts` (C06: `cgrp`), read from the C06 declaration (`ScenarioContracts.cs` lines 167 to 169). `ConsumerPlanValidation.IsValid` accepts `SubjectInstances` 1 or 2, and 2 only with a shutdown mode. `ConsumerVerificationPlan` also gains `MemberWindowMs`, the scenario's `window_ms` (C06: 360000), set only when `SubjectInstances` is 2; `IsValid` requires it then, at least 1, and leaves the `WindowMs` and `SlowMessageMode` rule unchanged. 3C.5 uses it for the interval end. For every other scenario the plan is as on `main`.

#### 3C.3 Configuration fidelity

For C06, the expected subject map is the resolved `EnrichmentConsumer` map (as today, `ScenarioConsumerVerificationPlanSource.cs` lines 30 to 31) plus `debug` = `cgrp` and, in C1, `group.instance.id` = `c06-subject`. The expected witness map is the baseline map (lines 32 to 33) plus `debug` = `cgrp` and, in C1, `group.instance.id` = `c06-witness`. The comparison stays exact key-set equality (`ConsumerJudgement.cs` lines 123 to 126); a mismatch stays `consumer_configuration_mismatch` with the key named. Both subject instances are held to the subject map.

#### 3C.4 Validity

For a plan with `SubjectInstances` 2:
- Registrations: exactly three valid registrations, one `witness` and two `subject`; otherwise `consumer_registration_invalid`.
- First instance: the subject whose instance ID is in the start snapshot (`ConsumerStartSnapshot`). The start check (`ValidStart`, lines 134 to 143) runs over the witness and the first instance only. The other subject is the successor. If the snapshot does not hold exactly one of the two subjects, the start check fails.
- The first instance is held to `StopEndingValid` (lines 184 to 190) and, with no stop receipt, makes the repeat incomplete with `consumer_stop_receipt_missing`, as for C18.
- The successor must have its completion receipt, no `kill_intent` row and no `stop_observed` row; otherwise `consumer_successor_invalid`.
- The witness is held to its completion receipt, as today.
- The processed-row, ledger-join and commit-agreement checks run over all three members, as today.
- The workflow's confirmation that the first instance ended before the successor started is enforced by the workflow: it never applies the successor or runs verify without it (3B.2). The verifier requires the two stop runtime values for C06, as for C18.

#### 3C.5 Block keys

A complete C06 block has the C18 keys with these changes, in this order after `counts`: `reassignment`, `shutdown_margin`, `consumer_errors`, `partition_events`, `subject_commit_entries_after_stop`, `witness_rebalance`, `successor_same_partitions`.
- `reassignment`: `{microseconds, unavailable_reason, member}`. Time from the first instance's `stop_observed` row to the earliest `assigned` row, from the witness or the successor, with time at or after it, that holds every partition the first instance held at that row. `member` is `witness` or `successor`, null when `microseconds` is null. `unavailable_reason` is `different_nodes` when the taker's node differs from the first instance's node, or `no_reassignment`.
- `consumer_errors` and `partition_events`: keys exactly `subject`, `successor`, `witness`; `subject` is the first instance. `partition_events` per member as today (`PartitionEvents`, lines 213 to 218).
- `shutdown_margin` and `subject_commit_entries_after_stop`: of the first instance, as for C18.
- `witness_rebalance`: `{assigned, revoked, lost, observed_microseconds}`. Interval start: the first instance's `stop_observed` time. Interval end: the earlier of that time plus `session.timeout.ms` of the subject map minus 3000 ms, and the witness's `registered_utc` plus `MemberWindowMs`. The counts are the witness's `partition_event` rows by kind with time in [start, end). `observed_microseconds` is end minus start, floored to microseconds, and 0 when end is before start.
- `successor_same_partitions`: true when the successor's first `assigned` row holds exactly the partitions the first instance held at its `stop_observed` row; false otherwise; null when the successor has no `assigned` row.

C18 blocks are unchanged, byte for byte. J3 (`ConsumerPhaseEvidence.cs`) checks the C06 key names and shapes; the per-repeat projection (`ProjectedNames`, line 38) carries `witness_rebalance` and `successor_same_partitions` after `subject_commit_entries_after_stop`.

#### 3C.6 Reason names

New: `consumer_successor_invalid`. Unchanged: every other reason, including `consumer_stop_invalid`, `consumer_stop_receipt_missing`, `consumer_registration_invalid`.

#### 3C.7 Mutation runtime qualification (revision 3, decision 7305212763 point 2)

Facts, read on `main` at `9cb8e4907db9a0fbe6e886b32b999ce1cfba424e` (the merge of #675) unless another ref is named:
- `c5-runtime-qualification.json` `targets` holds 34 files. #675 added `Judge/ConsumerPhaseEvidence.cs` (16 shards), `VerifyRun/Consumer/Judgement/ConsumerJudgement.cs` (18 shards) and `VerifyRun/Consumer/ConsumerRepeatExtension.cs` (1 shard) (`c5_workflow.py` lines 59 to 61; docs/operations/verifier-mutation.md "Issue 598 consumer targets", line 332).
- `c06-verifier` at its head `998fdbaa33c1e3dab16ed74d8f718e740ba7c200` changes the first two and not the third. SHA-256 of `ConsumerPhaseEvidence.cs`: `a4bf71eb...` on `main` (314 lines), `db8b6604...` at the head (337 lines). `ConsumerJudgement.cs`: `4b367aa2...` (257 lines) and `1b0ab7e7...` (324 lines). The head adds one string to `ReasonNames` and two to `ProjectedNames`, both `static readonly` arrays (`ConsumerPhaseEvidence.cs` lines 29 and 38).
- "An estimate's own target must match its measured source; an assessment of that target cannot renew it. Changed target estimates need supported new measurement", with "at least one hosted, local-probe or partial-timing evidence entry whose named Git commit contains the recorded target source" (verifier-mutation.md line 99). `renew` "refuses a changed target source" (line 91). So all 34 estimates of the two targets need new timing.
- The checker pins each of the 35 consumer receipts by digest (`c5_runtime.py` lines 2352 to 2387, `CONSUMER_RECEIPTS`) and their provider inventory (line 2526). It accepts a consumer shard's timing only from a `hosted_complete` evidence row at the #598 sizing sources, with `observed_seconds` at most 2650 and `estimated_seconds` at most 2150 (lines 2593 to 2609). So no new measurement of the two targets qualifies without a checker change, whichever evidence kind is used.
- Probe by this planning session on 2026-12-01, in a scratch worktree outside the repository, nothing pushed: the head above merged with `main` `9cb8e490`, `main`'s qualification file taken, then `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --base origin/main --head HEAD --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` returned `{"reasons": ["invalid_input"], "status": "rejected"}`. The exception under it, printed by a scratch copy of the checker, was `ValueError: static field declaration crosses a span boundary` from `c5_workflow.py` line 642: a `PRIMARY_CUTS` offset (lines 271 and 272) falls inside a static field of the changed source. So the cuts must move as well as the timing.
- The companion workflow's matrix names each consumer shard and its target only, with no cut or hash (`.github/workflows/verifier-c5-mutation-companion.yml` lines 319 to 386). New cuts that keep every shard name and count leave it unchanged.
- `verifier-c5-sizing.yml` runs only on `main` (lines 17 and 64) and pins one source commit (line 65); it uses no environment, secret or Azure (docs/operations/verifier-c5-sizing.md line 11).

Method: hosted full-suite timing of the 34 shards of the two changed targets by `verifier-c5-sizing.yml`, recorded by the rules the #598 consumer qualification used ([#598 plan at `8a9fd358`](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/8a9fd358b3473b8c4377da5c230ebb2f7596b70c/items/598/plan-consumer-c5-targets.md), R1, R4, R6 and R7), and a second consumer bridge in the checker that pins the new receipts. Local-probe timing was the alternative not chosen (decision 7336058091 point 1); partial-timing evidence is accepted by the checker for a changed consumer target only through the same bridge change, so it saves no step. Steps, in order:

- M0. Prerequisite: Hari's confirmation on #650 that both #598 acceptance runs are pinned (decision 7305212763 point 1). Met by [decision 7336092750](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7336092750) (revision 4): companion run 46609545054 and coordinator run 46609562815 on `main` at `9cb8e490`, terminal check `met`. It releases the hold on merging `main` into the `c06-verifier` branch; that branch is updated only under this revision once it is approved.
- M1. The implementer merges current `main` into `claude/650-c06-verifier`. In `c5-runtime-qualification.json` it takes `main`'s version, keeping every #675 target, shard, evidence row, timing record and timing context. Every other conflict is resolved to keep both sides; a conflict outside that file is a stop (section 13).
- M2. Cuts. For each of the two targets it sets new `PRIMARY_CUTS` values in `c5_workflow.py`, keeping the count (16 cuts for `consumer-judgement`, 12 for `consumer-phase-evidence`), so that no cut falls inside a static region and each shard's projected estimate is at most 2150 s. The projection is #598 R4's, an estimate: the shard's mutant count, 34.92 s per main mutant, 183 s setup and 127 s per isolated mutant. It re-derives the two phase evidence cohort declarations in `c5_workflow.py` and the S cohort table of M8b from the native inventory of the new source, keeping the four physical names `consumer-phase-evidence-p1-a`, `-p1-b`, `-p2-a` and `-p2-b` and each declaration as one logical owner. `TYPED_COHORTS` (`c5_runtime.py` lines 995 to 1000) keeps its values (revision 5, revision 4 check B3). No shard name, shard count, target, `mutate` entry, companion row or `CAMPAIGN_LIMITS` value changes. To choose cuts it may run at most 6 `c5_runtime.py local-shard` invocations, each with `--suite full` and `--timeout` at most 2700, on candidate commits; their receipts are diagnostic only (#598 R1). Exhaustion action: push -wip and hand off to the next session. WHEN no layout with these counts projects every shard at most 2150 s, or one static declaration alone projects above 2150 s, THEN the implementer stops and hands off to Hari with the mutant counts and projections. For the re-cut of M6, 3C.7a R1 and R2 replace this step's counts, projection method and 2150 s projection rule (revision 7).
- M3. Source S. Before S, the two target sources are in the form the implementer submits for review; a later change to either needs new measurement and is a stop (section 13; revision 4 check note N2). The implementer commits M1 and M2 and pushes the branch. S is that commit's full SHA. S needs M2's real cuts: with the S4 cuts, `primary_spans` raises `static field declaration crosses a span boundary` for both targets at the pull request head (prototype finding G2). A script confirms that the generated `shard_config` of every shard of the other 32 targets at S equals its config at the merged `main`; WHEN any differs, THEN it stops. The checker code of M8 may be committed before or after S: M8d compares only the consumer launcher of `c5_runtime.py` across S4, S and the head, and `c5_runtime.py` is not a shared input.
- M4. `c06-sizing` (2.4) pins S: the `source_sha` default and the line 65 check name S, and the matrix lists exactly the 34 shards of the two targets, each with its `target` and the SHA-256 of that target at S. The implementer opens it; Hari merges it (protected).
- M5. Dispatch (decision 7336058091 point 2). After Hari merges `c06-sizing`, the control session reads the workflow on `main` again, checks the pin and the 34 rows, checks for an existing run for S, and dispatches `verifier-c5-sizing.yml` once on `main` with `source_sha` S. Every artifact is downloaded before its one-day expiry. Cap: one dispatch.
- M6. Re-cut (decision 7336058091 point 2; revision 6, decision 7338367948 point 1). The first sizing run of M5 is unchanged. WHEN a shard's job times out, has no receipt, or yields an estimate above 2150 s, THEN the implementer moves that target's cuts once, commits the new source S2 on `claude/650-c06-verifier`, and re-measures all 36 shards of the two changed targets at S2 (revision 7, 3C.7a), through one further `c06-sizing`-form pull request whose matrix lists the 36 shards of `SHARDS` at S2 for the two targets, each pinned to S2, and one dispatch. S2 here names the C06 re-cut source, not `CONSUMER_S2` of #598. No receipt measured at S is used at S2. S2 then replaces S everywhere, as M8f states. Ceiling of that dispatch: 36 jobs with `timeout-minutes: 50` each (`.github/workflows/verifier-c5-sizing.yml` line 19 on `main`), so at most 1,800 matrix job-minutes; a ceiling, not an elapsed-time estimate (decision 7358215924 point 4). S2 holds the layout, cohort, workflow-row and capacity changes of 3C.7a, so the head's companion matrix and `CAMPAIGN_LIMITS` equal S2's (M8d). Cap: one re-cut and one dispatch. Exhaustion action: push -wip and hand off to Hari, with every receipt and failure. Revision 9: that re-cut ran at `4d129d66` (run 47048840914) and broke the limits; decision 7371324158 allows one further re-cut to S2 with the layout of 3C.7a R2 and one further dispatch of 42 jobs, ceiling 2,100 matrix job-minutes (3C.7a R5), cap one, exhaustion `push -wip and hand off to Hari`. WHEN the shard over the ceiling holds a static declaration no cut can split, THEN no re-cut runs and the implementer hands off to Hari.
- M7. Records. In `c06-verifier`, the 34 receipts (42 after the re-cut, revision 9) replace the measured content of the two targets' records in `c5-runtime-qualification.json`: `source_sha256` is the target's SHA-256 at S; `evidence` holds one `hosted_complete` row per shard with `source_commit` S, the run's artifact locator and the artifact ZIP's SHA-256; `timing_evidence` holds one `kind: measured` entry per shard. Each entry meets #598 R7: 0 < `observed_seconds` <= 2650, `observed_workers` 1 or 2, `observed_seconds` <= `estimated_seconds` <= 2150, and a basis that states `observed_workers=N` and `suite=full`. The 34 shards share one new `timing_inputs` context with `source_commit` S. The `consumer-repeat-extension` record and every other target's record stay as on `main`.
- M8. Runner transition and consumer bridge (revision 4; decision 7336058091 point 1; revision 3 check B1). Facts it rests on, at `d7981f94`: the runner is non-renewable (`c5_runtime.py` lines 373 to 374); `execution_runner` masks only `TARGETS` and `PRIMARY_CUTS` (lines 405 to 416), so M2's cohort edits change the runner's measured hash; `resolve_cohort` enforces each cohort's `source_sha256` (`c5_workflow.py` line 1380); the #598 layout proof requires the head's non-renewable inputs and all 359 physical descriptors to equal those at S4 (`c5_runtime.py` lines 2485 to 2520); and the #598 bridge requires the head runner's masked executable to equal S4's (line 2741, `historical_consumer_runner`, lines 2703 to 2722). #598 added the same kind of proof for its own runner change (`consumer_runner_transition`, lines 2685 to 2701). M8a to M8g are the C06 counterpart. Code text and private names are the implementer's; the bytes allowed, the pins, the inputs each check compares and the outcomes are pinned here.
  - M8a. Runner bytes. Between the runner at the merged `main` (after M1) and the runner at S, only the places of 2.3 item 10 differ. Every other byte is equal.
  - M8b. Pins and tables (revision 5). `c5_runtime.py` gains five constants, unset (`None`, or an empty mapping) until their values exist, and set in one commit that changes only them (prototype finding G5; 8.3 C6): the full SHA of S; the SHA-256 of `execution_runner` applied to the runner at S, called the S runner pin below; the 34 receipt digests of M7, keyed by shard name and computed as `CONSUMER_RECEIPTS` is (`digest(canonical({'target', 'item', 'timing', 'evidence'}))`, line 2608); the digest of the canonical inventory of those 34 plus the existing `consumer-repeat-extension` entry, computed as `CONSUMER_PROVIDER_INVENTORY_SHA256` is (lines 2571 to 2573); and the two C06 target paths, `Judge/ConsumerPhaseEvidence.cs` and `VerifyRun/Consumer/Judgement/ConsumerJudgement.cs`. While the S SHA is unset, every function behaves exactly as on `main`. `CONSUMER_RECEIPTS`, `CONSUMER_PROVIDER_INVENTORY_SHA256`, `CONSUMER_RUNNER_EXECUTION_SHA256`, `CONSUMER_S2` to `CONSUMER_S4` and `TYPED_COHORTS` keep their values. Also:
    - Cohort tables (revision 4 check B3). A second table holds every entry of `TYPED_COHORTS`, with the two consumer phase evidence entries replaced by the ranges and bootstrap IDs that S's cohort literals declare (M2). After the re-cut it also holds `CONSUMER_PHASE_EVIDENCE_P3_COHORT` with owner `consumer-phase-evidence-p3` and the range and bootstrap IDs of S2's p3 literal (3C.7a R1); `TYPED_COHORTS` gains no p3 entry (revision 7). The two typed cohort name tests in `runner_literals` (lines 1015 and 1028 at `d7981f94`) and the declaration loop of `committed_physical_owners` (line 1118) read the declaration names and owners of every table in the cohort tables of M8b, not `TYPED_COHORTS` alone (revision 8). `runner_literals` keeps every per-declaration check it has at lines 1032 to 1067 except the ownership comparison at lines 1046 to 1049, which becomes: some table T in (`TYPED_COHORTS`, the S table) exists such that each typed cohort declaration the runner holds has exactly T's identities and bootstrap for that name; a runner that holds none passes; otherwise `ValueError('invalid typed cohort ownership')`. Its code spans a set initialized before the declaration loop and the comparison after it, which is the ownership-check place of 2.3 item 11 (revision 6, P2-4 of check 7337769219). So the S2, S3, S4 and `9cb8e490` runners parse against `TYPED_COHORTS`, the runner at S parses against the S table, and a runner that declares the S range for p1 and the S4 range for p2, or the reverse, is rejected.
    - Campaign validator (revision 4 check B2). `campaign_validator_is_reviewed` (lines 616 to 621) also accepts the S runner pin, once it is set. `CAMPAIGN_VALIDATOR_PIN`, `CAMPAIGN_VALIDATOR_BASE` and the function's other conditions are unchanged. So `input_maps(S)` records `c5_campaign.py` as `CAMPAIGN_VALIDATOR_BASE`, as at S4.
    - Sizing source. `consumer_sizing_descriptors` (lines 2417 to 2421) also accepts S, once it is set; its cache holds 4 entries instead of 3.
    - Exact runner pair (revision 4 check B1). Wherever `EXACT_TIMING_PAIRS` is read for a path (`provenance_errors` line 1900, `renew_v2` line 3211), the runner path also accepts the one pair (`CONSUMER_RUNNER_EXECUTION_SHA256`, the S runner pin), once the pin is set. `EXACT_TIMING_PAIRS` itself (lines 360 to 365) is unchanged.
  - M8c. Transition check. A function given the runner bytes at S4 and at S returns true only when all of these hold: the S runner pin is set; the SHA-256 of `execution_runner` of the first equals `CONSUMER_RUNNER_EXECUTION_SHA256` (line 369); that of the second equals the S runner pin; and, after `runner_literals(..., mask_names={'TARGETS', 'PRIMARY_CUTS'})` of both, removing from each two regions leaves equal bytes. The first region runs from the start of the first of the two adjacent top-level `for` statements whose source names `consumer-phase-evidence-p` to the end of the second. The second region runs from the start of the annotated assignment `CONSUMER_PHASE_EVIDENCE_P1_COHORT` to the end of the annotated assignment `CONSUMER_PHASE_EVIDENCE_P2_COHORT`, which follows it directly. Each runner must have exactly those two `for` statements, adjacent, each over `zip(("a", "b"), (range(a, b), range(b, c)), strict=True)` with integer literals 0 <= a < b < c and loop target `suffix, identifiers`, the first body naming `consumer-phase-evidence-p1` and the second `consumer-phase-evidence-p2` as at lines 303 to 304 and 306 to 307, with the second statement's a equal to the first's c; and exactly the two annotated literals, adjacent, in that order. Any parse error or other shape makes it return false. A gap between the p1 loop's last ID and the p2 loop's first ID makes it return false; the implementer then stops (section 13; revision 4 check note N3). Revision 7 (3C.7a R1): the runner at S4 keeps exactly the two statements and two literals above; the runner at S2 has exactly three of each, for owners p1, p2 and p3 in that order, each loop's a equal to the previous loop's c, and the literal region runs from `CONSUMER_PHASE_EVIDENCE_P1_COHORT` to the end of `CONSUMER_PHASE_EVIDENCE_P3_COHORT`. Before the comparison, the two `cohort_definition` lines of 2.3 item 10 (g) are also removed from the runner at S2, and only when they are exactly those two lines directly after the line `        return CONSUMER_PHASE_EVIDENCE_P2_COHORT`; any other difference returns false.
  - M8d. Layout proof (revision 5, revision 4 check B4). For a head that descends from S, a function returns the pair (the measured maps at S4, the measured maps at S), each a (shared inputs, target sources) pair, only when all of these hold, else nothing: S4 is an ancestor of S, and S of the head (or the head is S); S4's runner entry is `CONSUMER_RUNNER_EXECUTION_SHA256`, S's is the S runner pin, and the runner bytes at S4 and S pass M8c; the non-renewable entries of S's input map equal S4's, except the runner; the head's non-renewable entries and target-source map equal S's; `.github/workflows/verifier-c5-mutation.yml`, `.github/workflows/verifier-c5-mutation-companion.yml`, `c5_campaign.py`, `c5_equivalence.py` and `c5-fast-suite-excluded.json` are byte-equal at S4, S and the head (as lines 2501 to 2505 require for #598), except that after the re-cut (revision 7, 3C.7a R3) the companion workflow is compared at S4, S2 and the head by `outside_matrix` (line 419 at S), and by its bytes at S2 and the head only, so that its matrix is checked by the existing consumer bridge rule of `additive_bridge` (lines 2947 and 2955 to 2957 at S); the consumer launcher of `c5_runtime.py` is the same at S4, S and the head (line 2506); the runner the checker is running is byte-equal to the head's runner; and the physical descriptors at S4 and S have the same 359 names, those at S equal the head's for all 359, and those at S equal S4's for every shard whose target is not one of the two C06 target paths. After the re-cut (revision 7): the names at S2 are 361 (367 with the revision 9 layout), the names at S4 and S2 whose target is not a C06 target path are the same set with equal descriptors, and the descriptors at S2 equal the head's for all of them. Its result may be cached by head; any test that changes the running checker or its constants clears that cache first (prototype finding G3).
  - M8e. Bridge chaining (revision 5). For a head that descends from S:
    - `additive_bridge` for `CONSUMER_BRIDGE` compares the head runner's masked executable with S's masked executable, which it reads only after M8c has passed for S4 and S, instead of `historical_consumer_runner()` (line 2741). The bridge result records that the head descends from S.
    - `validate` (lines 2853 to 2856) uses the M8d proof instead of `consumer_measurement_layout` and adds `missing_measurement` when it returns nothing.
    - `consumer_receipt_inventory`, in `validate` and in `check` (lines 3104 to 3106), accepts exactly `consumer-repeat-extension` from `CONSUMER_RECEIPTS` and the 34 shards of the M8b receipt pins, with the M8b inventory digest. A duplicate JSON key that names any of those 35 shards is `missing_measurement` (line 3111).
    - `consumer_timing_linked` for each of the 34 requires the M8d maps at S, a context `source_commit` of S, a timing `source_commit` of S, the R7 limits of `consumer_timing_within_limits` (lines 2593 to 2594), one `hosted_complete` row and its M8b digest. For `consumer-repeat-extension` it requires the M8d maps at S4, a context `source_commit` of `CONSUMER_S4`, its timing source as on `main`, the same limits and row rule, and its `CONSUMER_RECEIPTS` digest.
    - The runner assessment in `additive_assessment_errors` (lines 2793 to 2797) requires `current_sha256` equal to the S runner pin, the head's runner hash equal to it, and a basis that cites `items/598/plan-consumer-c5-targets.md`, `issues/598#issuecomment-7263711022`, `items/650/plan-c06-run.md` and `issues/650#issuecomment-7336058091`, each in some line.
    - An appended assessment line (lines 2814 to 2818) passes when it cites the bridge citations as on `main`, or when the bridge records that the head descends from S and the lines appended after the earlier basis cite both `items/650/plan-c06-run.md` and `issues/650#issuecomment-7305212763` (prototype finding G1).
    - The 324 estimates carried by `prior_qualification` (from line 2645) are unchanged. For a head that does not descend from S, or while the S SHA is unset, every function behaves exactly as on `main`.
  - M8f. Re-cut (revision 6, decision 7338367948 point 1). After M6, S2 replaces S everywhere in M7 to M10 and in 8.3 C6: the S SHA, the S runner pin, the 34 receipt digests and the inventory digest of M8b are those of S2; all 34 shards have evidence, timing and context `source_commit` S2, in one new context at S2; M7's records hold no receipt measured at S; the transition check compares S4 with S2, and the layout proof proves S4 to S2. S itself is then not referenced by the checker or the qualification. A receipt set that mixes S and S2 is rejected (V30). The S table of M8b holds the cohort ranges that S2's literals declare. After the re-cut the C06 shards number 42 (revision 9; 36 under revision 7), so every "34" that counts the C06 receipts or shards in M7, M8b, M8e and 8.3 C6 reads 42, and every "359" in M8d reads 367 at S2 as M8d states (3C.7a R2).
  - M8g. Ledger (revision 5, revision 4 check B1). `renew_v2` (lines 3208 to 3236) gains one write, done before its existing shared-input loop and only for a head that descends from S: in every timing context, for each of the two C06 target paths, WHEN the context's measured target hash equals the head's, THEN any assessment of that path is removed; otherwise the assessment becomes `{current_sha256: <head hash>, basis: [<earlier basis lines, if any>, <the M9 basis>]}`. It reports each such write in `renewed` as `<path>@<first 8 hex of the context binding>`. It writes nothing when nothing is stale, so a second `renew` reports `unchanged` and leaves the file byte-identical. With the exact runner pair of M8b, the existing loop then writes the runner's new hash into top-level `shared_inputs` and the runner assessment into every context whose measured runner differs, as it does for any other changed shared input. The result, on the real S: top-level `shared_inputs` takes S's hashes; the S context of M7 holds no assessment of the runner or the two targets; each of the other 8 contexts, the S4 context `17d91e27` included, holds a runner assessment with `current_sha256` the S runner pin and target assessments with the two targets' hashes at S. The prototype's synthetic run of this (report 7337389733, B1) changed 16 top-level entries; the real count depends on S and is not pinned.
- M9. Shared inputs (revision 5). After M7 and M8, the implementer runs `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py renew --head HEAD_SHA --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json --basis "C06 verifier (issue 650, items/650/plan-c06-run.md): admits C06 as a stop scenario with two subject instances and adds its fidelity and block keys. The two changed consumer targets are measured again at S (issues/650#issuecomment-7305212763), after the runner transition of issues/650#issuecomment-7336058091; outside the 34 shards measured at S, these shared inputs change no measured shard's selection (step M3)."` with S written as its SHA, and commits what it writes (verifier-mutation.md line 91). `renew` refuses with `target sources changed` until M7 has replaced the two target records, so M7 comes first (prototype finding G4). The three citation strings in the basis are the ones M8e checks.
- M10. After M7 and M9, `check --base <merged main SHA> --head HEAD` reports `qualified` (8.3 C2). WHEN it reports anything else, THEN the implementer stops (section 13).

Prototype. The checker change of M8 was built and tested offline under decision 7336543020 point 1, with a synthetic S and synthetic receipts (report 7337389733). The implementer may port its code from `claude/650-c06-verifier-wip` at `27410b478adeb2dfdc72438f111f22619aa6c0d8` into `claude/650-c06-verifier`, rewriting its `PROTOTYPE` comments for a reader new to the repository; that branch is never merged, and AGENTS.md "Before opening a pull request" rule 12 applies to it. The prototype did not exercise the real S, the real cuts, the hosted receipts, the re-cut route or `check --base`; those are M2 to M7, M6 and M10.

#### 3C.7a Re-cut layout and capacity (revision 9, decision 7371324158; replaces the revision 7 text of this section)

S2 below names the new re-cut commit of decision 7371324158 point 4, which the implementer commits on `claude/650-c06-verifier` after this revision is approved. The first re-cut commit, `4d129d66b2f63d5fe8810600c0d6d383f0cc3f04`, holds the revision 7 layout; its sizing run 47048840914 broke the limits, and its receipts, like those of run 46947045159, are not used at S2 (decision 7371324158 point 5).

Facts, read at `4d129d66` unless another ref is named, and in the [evidence 7370622155](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7370622155) (corrected by [7370633126](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7370633126)), the [projection 7370783965](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7370783965) (corrected by [7370787221](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7370787221)) and the [exact 10 percent layout 7371579072](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7371579072), all evidence, not authority:
- Run 47048840914 at `4d129d66`: 34 of 36 jobs succeeded; `consumer-judgement-p11` and `consumer-phase-evidence-p6` were killed at the 2650 s deadline, and `consumer-judgement-p16` (2166 s), `consumer-phase-evidence-p7` (2264 s) and `-p13` (2462 s) finished above 2150 s. Within one CPU model the per-mutant rate is close (EPYC 7763 shard means 80.0 to 86.1 s per mutant); across models it differs by about 60 percent (evidence).
- `c5_workflow.py`: `TARGETS` gives `consumer-judgement` 18 and `consumer-phase-evidence` 13 (lines 59 and 60); `PRIMARY_CUTS` lines 271 and 272 hold the revision 7 cuts. The p3 cohort pair, its literal and its `cohort_definition` branch are in place. `c5_runtime.py` line 330: `CAMPAIGN_LIMITS = {WORKFLOW: 178, COMPANION_WORKFLOW: 183}`. The companion workflow holds 37 consumer rows.
- `additive_bridge` requires the companion matrix to equal the one at `a346c0b3` followed by every consumer row of `SHARDS` in `SHARDS` order, and the companion limit to equal 146 plus that row count (lines 2947 and 2955 to 2957 at S `a06a55e9`). The input-map hash of either workflow masks its matrix rows (`execution_workflow`, from line 426 at S).

Requirements:
- R1 (point 1). `consumer-phase-evidence-p3` becomes the cohort pair `consumer-phase-evidence-p3-a` and `-p3-b`, owner `consumer-phase-evidence-p3`, in the form of p1 and p2 (2.3 item 10 (e) to (g)). Its identities are the static mutants of the p3 span in the native inventory at S2, expected `8022` to `8030` because S2 changes no target source (projection). The first half takes the larger share, as p2 does (8 and 7): expected `range(8022, 8027)` and `range(8027, 8031)`, bootstrap `8022` and `8027`. The `PRIMARY_CUTS` that bound p3 (2413 and 2740) are unchanged. Estimates, not measurements: p3-a about 1100 s and p3-b about 880 s, from the measured child times (projection).
  Revision 9: unchanged at S2. The six cohort shards keep the `4d129d66` split, identities and bootstrap; no new cohort literal (layout 7371579072).
- R2 (decision 7371324158 point 1). The projection: every mutant cost normalized to EPYC 7763 speed with the per-model ratios fitted over both sizing runs, P = 190 s setup plus the sum of the shard's 7763-speed mutant costs divided by 2 workers, and a 10 percent margin, so every non-cohort shard projects P at most 2150 / 1.10 = 1,954 s (projection 7370783965 sections 1 and 2). Layout, from comment 7371579072:
  - `consumer-judgement`: `TARGETS` count 22; 21 cuts `2578, 4034, 5167, 5980, 7147, 8041, 9004, 10570, 11768, 13556, 14564, 16291, 17030, 18379, 19410, 21385, 23196, 24920, 26654, 28078, 29863`; shards `-p1` to `-p22` and `-crossing`, 23; projected maximum 1,933 s (p10), 2,126 s with the margin.
  - `consumer-phase-evidence`: `TARGETS` count 15; 14 cuts `2081, 2413, 2740, 5746, 6622, 7990, 9692, 11181, 12359, 13794, 15397, 16393, 17517, 20201`, the first three unchanged; shards `-p1-a`, `-p1-b`, `-p2-a`, `-p2-b`, `-p3-a`, `-p3-b`, `-p4` to `-p15` and `-crossing`, 19; projected maximum 1,940 s (p10), 2,134 s with the margin.
  - Cohort shards at 7763 speed: largest `-p1-a` 1,909 s, 2,100 s with the margin. Accepted by name as a known risk (decision 7371324158 point 1): at the child rate seen on one Xeon 8370C shard, `-p1-a` would be about 2,151 s with no margin.
  - Totals: 42 shards of the two targets (36 at `4d129d66`, 6 added); 367 physical shards (361 at `4d129d66`). All values are estimates from two hosted runs, dated 2026-12-03.
  - Before S2 is pushed, the implementer replays these cuts through `primary_spans`, `shard_config` and the M8d proof at S2. WHEN a cut falls inside a static region or the replay rejects the layout, THEN it may move cuts within the same counts until every non-cohort shard projects at most 1,954 s by this method, and posts the new table on #650 with the method; WHEN no layout with these counts does that, THEN it stops and hands off to Hari. The 2150 s checker ceiling, the 2650 s observed limit and the R7 limits are unchanged (decision 7370676190 point 1).
- R3 (decision 7371324158 point 1). `CAMPAIGN_LIMITS` becomes `{WORKFLOW: 178, COMPANION_WORKFLOW: 189}`: 146 plus 43 consumer rows, and 183 plus the 6 added. The companion matrix's consumer rows become exactly the 43 consumer rows of `SHARDS` in `SHARDS` order: `consumer-judgement-p1` to `-p22`, `consumer-judgement-crossing`, the 19 phase evidence rows in the order of R2, and `consumer-repeat-extension` last. Its other rows, every non-matrix byte (`outside_matrix`) and the coordinator workflow are unchanged. Any other value is a stop (section 13).
- R4 (effect on the 4,200 s paired limit). Measured in the last paired campaign, companion run 46609545054 and coordinator run 46609562815, attempt 1 each, 2026-12-01, on `main` at `9cb8e490` (`gh api` job times, read 2026-12-02): every one of the 359 shard jobs started within 13 s of its run's creation (largest queue 9 s and 5 s); the campaign took about 2041 s of the 4,200 s. The raise adds 8 concurrent jobs to that campaign, 367 in all. Inference, not a measurement: if jobs still start at once at 367, the critical path stays the longest shard plus the aggregate, and every new shard projects within the 2150 s ceiling with the margin. The mutation campaign after merge (section 12) measures the paired elapsed time against 4,200 s, and `c5_campaign.py` reports `missed` if it is over (line 416).
- R5 (decision 7371324158 points 4 and 5). A new `c06-sizing`-form pull request pins `verifier-c5-sizing.yml` and its byte copy to S2 with 42 rows, the shards of the two targets in `SHARDS` at S2, each with its target's SHA-256 at S2; Hari merges it. Then one dispatch of `verifier-c5-sizing.yml` on `main` with `source_sha` S2, 42 jobs, ceiling 42 x 50 = 2,100 matrix job-minutes, by the control session. Cap one; exhaustion action `push -wip and hand off to Hari`. No re-run of any job without a further decision. No receipt from S, `4d129d66` or their runs is used at S2.
- R6 (adopted P2-1 of check 7358637970, with the counts of this layout). `docs/operations/verifier-mutation.md` line 334 reads "The companion runs 43 consumer jobs.", and the two table rows read "| `VerifyRun/Consumer/Judgement/ConsumerJudgement.cs` | `consumer-judgement-p1` through `-p22`, plus `consumer-judgement-crossing` | 23 |" and "| `Judge/ConsumerPhaseEvidence.cs` | `consumer-phase-evidence-p1-a`, `-p1-b`, `-p2-a`, `-p2-b`, `-p3-a`, `-p3-b`, `-p4` through `-p15`, plus `consumer-phase-evidence-crossing` | 19 |". Line 63 reads "The current limit is 178 coordinator and 189 companion mutation jobs. The expanded classifier used 146 companion jobs before the 35 consumer jobs were added; the C06 re-cuts added eight more ([issue 650 decision 7358215924](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7358215924) point 3 and [decision 7371324158](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7371324158) point 1)." followed by the line's existing links. This replaces the line 63 text of 2.3 item 13.

After merge, the mutation campaign of section 12 runs unchanged; it, not this qualification, is mutation acceptance (verifier-mutation.md line 48).

#### 3C.8 Blueprint wording (decision 7277628363 point 6)

`docs/blueprint.md` line 826, the "Configuration fidelity" bullet, appends: "In C06 every member's effective settings must also hold the `debug` contexts its scenario declares (#650 decision 7260728144 point 1)."

## 4. Requirements

### 4A. `c06-scenario`

- S1. WHEN the committed `scenarios/C06/expected.yaml` is read, THEN its SHA-256 is `c5e262e6b6d16f1193ae7d7d76d47442498683ea741b2b7d477a652ef233159d`, it has no CR byte and ends in LF.
- S2. WHEN the load generator gets scenario `C06` with phase `C0` and configuration `C0`, or `C1` and `C1`, THEN it accepts the pair.
- S3. WHEN it gets `C06` with phase `probe` and configuration `C0`, or `C2` and `C2`, THEN it rejects the pair with the same failure name as for C18.
- S4. WHEN the load generator resolves C06 C0 or C1 through the real host from the build output, THEN `LoadGenProducer` equals the baseline with no override.
- S5. WHEN the scenario loader loads C06, THEN it still never opens `expected.yaml` (existing tests unchanged).

### 4B. `c06-workflow`

- W1. WHEN the workflow file is parsed, THEN its `scenario` options contain `C06` after `C18`, and `check-offline.sh` line 82 pins the same list.
- W2. WHEN `scenario` is `C06`, THEN the probe job runs phase `C0`, `full-C0` is skipped, `full-C3` runs phase `C1`, the image step runs `allow-images`, and the artifacts are named `c06-C0-candidate-<id>-<attempt>`, `c06-C0-pods-...`, `c06-C0-archive-...`, and the same with `C1`.
- W3. WHEN a C06 repeat runs with every step succeeding, THEN the commands run in the order of 3B.2 and the state gains seven records in the order of 3B.3.
- W4. WHEN the watch delivers a `terminated` state for the pod uid 59 s after `issued_at`, THEN the end is confirmed; WHEN it delivers it 61 s after, or never, THEN S4c and S4d do not run, the successor and verify records are `not_attempted` with `consumer_stop_unconfirmed`, and the step exits 1.
- W5. WHEN the delete exit code is not 0, THEN the end is not confirmed (as W4).
- W6. WHEN the first Job's delete is not confirmed, THEN the successor is not applied and its record is `not_attempted` with `consumer_delete_unconfirmed`.
- W7. WHEN the successor's apply fails, THEN its record is `apply_failed` and verify is `not_attempted` with `consumer_apply_failed`.
- W8. WHEN the successor's wait is exhausted, THEN verify is `not_attempted` with `consumer_wait_exhausted`, which wins over every other reason.
- W9. WHEN a safety stop is set before S4d, THEN the successor is not applied and its record is `not_attempted` with `safety_stop`.
- W10. WHEN the successor is collected, THEN its files are under `<subject job>.successor/` and the first instance's `pods.json`, `collection-status.json`, `pod-stop.json` and streamed log under `<subject job>/` are unchanged.
- W11. WHEN the scenario is C01, C03, C10 or C18, THEN the order, records, evidence, budget and archive are as on `main` (existing tests pass unchanged except the superseded assertions listed in section 6).
- W12. WHEN the archive reads a complete C06 phase, THEN each repeat archives three consumer members (first instance, successor, witness) and the first instance's stop files; a second `consumer-subject` record in a repeat is `InvalidArchiveConfig`.
- W13. WHEN fewer seconds remain than the C06 reserve, THEN the repeat and every later one are `not_attempted` with `orchestration_deadline`, using the C06 values of 3B.5.
- W14. WHEN `run_mode` for S5 saves its copy of the state after the stop thread has finished S4d, THEN the state still holds the seven records of 3B.3 in order, the first Job's delete and confirm codes, and `safety_stop` true when the first Job's delete was not confirmed.
- W15. WHEN the first Job's wait in S4c returns `unknown`, THEN that Job is deleted and confirmed, the successor is not applied, and the successor and verify records are `not_attempted` with reason `consumer_wait_exhausted`.

### 4C. `c06-verifier`

- V1. WHEN verify runs for C06 C0 or C1 with valid options, THEN the plan loads with `SubjectInstances` 2, `MemberWindowMs` 360000, `DebugContexts` `cgrp`, and in C1 `c06-subject` and `c06-witness`; in C0 both IDs are null.
- V2. WHEN a C06 repeat has three valid registrations (one witness, two subjects), a first instance ending by its stop, a successor with its completion receipt and a witness with its own, and every other existing check passes, THEN the block status is `complete_valid` with the keys of 3C.5 in that order.
- V3. WHEN a C06 repeat has two registrations, or four, THEN `consumer_registration_invalid`.
- V4. WHEN the successor has no completion receipt, or has a `stop_observed` or `kill_intent` row, THEN `consumer_successor_invalid`.
- V5. WHEN the first instance has no stop receipt, THEN the block is incomplete with `consumer_stop_receipt_missing`.
- V6. WHEN a C1 member's `group.instance.id` or any member's `debug` differs from 3C.3, or is missing, THEN `consumer_configuration_mismatch` naming that key.
- V7. WHEN the successor's first `assigned` row comes 6100000 microseconds after the stop with the first instance's partitions and the witness has no `assigned` row covering them, THEN `reassignment` is `{6100000, null, successor}` and `successor_same_partitions` is true.
- V8. WHEN the witness's `assigned` row covering the first instance's partitions comes at 2000000 microseconds and the successor's at 9000000, THEN `reassignment.member` is `witness` and `microseconds` 2000000.
- V9. WHEN the witness has `partition_event` rows at stop + 116999999 microseconds and at stop + 117000000, with `session.timeout.ms` 120000, THEN `witness_rebalance` counts the first only.
- V10. WHEN the witness's `registered_utc` plus 360000 ms falls 50000000 microseconds after the stop, THEN `observed_microseconds` is 50000000 and a row at stop + 50000000 is not counted.
- V11. WHEN the C18 inputs of `main`'s tests are judged, THEN every C18 block is as on `main`; WHEN C01, C03 or C10 inputs are judged, THEN their blocks are as on `main`.
- V12. WHEN J3 reads a C06 block missing `witness_rebalance` or `successor_same_partitions`, or with `consumer_errors` keys other than exactly `subject`, `successor`, `witness`, or with `reassignment.member` other than `witness`, `successor` or null, THEN J3 fails it; WHEN it reads a C18 block with a C06 key, THEN J3 fails it.
- V13. WHEN the options carry the two stop runtime values for scenario C06 in `consumer-verify`, THEN the validator accepts them; for C01, C03 and C10 it rejects them as today.
- V14 (revision 3). WHEN `shard_config` is generated at S for any shard of a target other than the two changed ones, THEN it equals its config at the merged `main`.
- V15 (revision 3). WHEN `primary_spans` runs at S for `consumer-judgement` and `consumer-phase-evidence`, THEN it returns 17 and 13 spans respectively and raises no error. After the re-cut: at S2 it returns 22 and 15 (revision 9; 18 and 13 under revision 7).
- V16 (revision 3). WHEN the qualification of M7 and the bridge of M8 are checked on the `c06-verifier` head, THEN `check` reports `qualified`.
- V17 (revision 3). WHEN one of the 34 new receipt rows differs by one field from its pinned digest, or names a source other than S, THEN `check` rejects with `missing_measurement`.
- V18 (revision 3; revision 5, revision 4 check B5). WHEN a new consumer timing entry has `estimated_seconds` 2151, or `observed_seconds` 2651, or `observed_workers` 3, THEN `check` rejects with `missing_measurement`; WHEN it has `estimated_seconds` 2150, `observed_seconds` 2150 and `observed_workers` 2, THEN that entry is accepted; WHEN it has `estimated_seconds` 2150 and `observed_seconds` 2151, THEN `check` rejects with `missing_measurement`.
- V19 (revision 3). WHEN the #598 qualification at `main` `9cb8e490` is checked by the new checker against its own head, THEN it is still `qualified` (the #598 bridge is unchanged for it).
- V20 (revision 4). WHEN the M8c check is given the runner at S4 and the runner at S, THEN it returns true.
- V21 (revision 4). WHEN the M8c check is given the runner at S4 and a copy of the runner at S changed in one of these ways, THEN it returns false each time: one character changed inside the body of `resolve_cohort`; the line `PARTS = {}`, which follows the first removed region, written `PARTS = { }`; a third suffix `"c"` in the p1 `zip`; a fifth key `"extra"` in `CONSUMER_PHASE_EVIDENCE_P2_COHORT`; the p2 loop's first `range` starting one above the p1 loop's last `range` end. WHEN it is given the runner at S twice, or the runner at S4 and the runner at S with one byte appended, or the runner at S4 and the runner at S while the S runner pin is unset, THEN it returns false each time.
- V22 (revision 4). WHEN the runner assessment's basis omits `issues/650#issuecomment-7336058091`, or its `current_sha256` differs from the M8b pin by one hex digit, THEN `check` rejects with `unaccounted_inputs`.
- V23 (revision 4). WHEN the head's runner differs from S's runner by one byte outside 2.3 item 10, THEN `check` rejects and its reasons include `missing_measurement`.
- V24 (revision 5, B1). WHEN `renew` runs with the M9 basis on a head that descends from S, with `main`'s qualification plus the M7 records and context, THEN it reports `renewed`, `check` then reports `qualified` with no reasons, every context other than the S context holds a runner assessment with `current_sha256` the S runner pin and an assessment of each C06 target path with that target's hash at the head, and a second `renew` with the same basis reports `unchanged` and leaves the file byte-identical. WHEN `check` runs before that `renew`, THEN it reports `rejected`.
- V25 (revision 5, B2). WHEN `input_maps` runs at S with the S runner pin set, THEN it records `c5_campaign.py` as `CAMPAIGN_VALIDATOR_BASE`, in both maps of the M8d result; WHEN the pin is unset, THEN `input_maps(S)` records `CAMPAIGN_VALIDATOR_PIN`.
- V26 (revision 5, B3). WHEN `runner_literals` parses the runner at S4, THEN it succeeds against `TYPED_COHORTS`, whose two consumer entries are still `range(7948, 7963)` with bootstrap `{'7948', '7956'}` and `range(7963, 7976)` with `{'7963', '7970'}`; WHEN it parses the runner at S, THEN it succeeds against the S table; WHEN it parses a runner at S whose p2 literal declares the S4 p2 identities and bootstrap, THEN it raises `ValueError`.
- V27 (revision 5, B4). WHEN the M8d proof runs on S, THEN it returns two maps, the first with runner `CONSUMER_RUNNER_EXECUTION_SHA256` and the second with the S runner pin; WHEN it runs on the merged `main` commit, THEN it returns nothing and that commit does not descend from S; WHEN it runs on a commit after S that changes one of these by one byte, THEN it returns nothing each time: `.github/workflows/verifier-c5-mutation-companion.yml` with `# one byte` and a newline appended, `c5_campaign.py` with `# x` and a newline appended, in `c5_runtime.py`, inside `def local_shard(`, the bound `timeout <= 16200` written `timeout <= 16201` (the first `16200` after `def local_shard(`; the first in the file is in `local_sample`), a change to the consumer launcher, and `ConsumerJudgement.cs` with `// x` and a newline appended; WHEN the running checker is not the head's runner, THEN it returns nothing. WHEN the descriptors at S4 and S are compared, THEN only shards of the two C06 target paths differ.
- V28 (revision 5, B1). WHEN the stale target assessments are computed for the committed qualification at a head treated as descending from S, with head hashes for both C06 targets that no context measured, THEN there are exactly two per timing context, one for each C06 target path; WHEN they are written and computed again, THEN there are none; WHEN the S SHA is unset, THEN there are none.
- V29 (revision 5, B1). WHEN the S runner pin is unset, THEN the runner's accepted pairs equal `EXACT_TIMING_PAIRS` for it; WHEN it is set, THEN they also hold (`CONSUMER_RUNNER_EXECUTION_SHA256`, the pin).
- V30 (revision 6, decision 7338367948 point 2). With the C06 constants set to a synthetic re-cut source S2 that descends from the synthetic S: (a) WHEN the ledger holds one receipt for every shard of the two C06 targets in `SHARDS` (34 in the synthetic fixture; 36 at the real S2, revision 7), all measured at S2 in one context at S2, and `renew` has run with the M9 basis, THEN `check` reports `qualified` with no reasons; (b) WHEN the same set has one receipt whose evidence row, timing entry and context are measured at S instead, with its digest recomputed and pinned so that only the source differs, THEN `check` rejects and its reasons include `missing_measurement`; (c) WHEN (a) is checked, THEN `consumer-repeat-extension` keeps its evidence row, timing entry and context at `CONSUMER_S4` and its `CONSUMER_RECEIPTS` digest, and `check` reports `qualified`; WHEN that entry's context `source_commit` is changed to S2, THEN `check` rejects with `missing_measurement`.
- V31 (revision 7, 3C.7a R1). WHEN M8c is given the runner at S4 and a runner at S2 that adds the p3 loop, the p3 literal and the two `cohort_definition` lines of 2.3 item 10 (e) to (g), THEN it returns true; WHEN that S2 runner instead lacks the two `cohort_definition` lines, or has them after the p1 branch, or has a p3 loop whose first ID is one above the p2 loop's last end, or has the p3 literal before the p2 literal, THEN it returns false each time. WHEN `runner_literals` parses that S2 runner, THEN it succeeds against the S table holding the p3 entry; WHEN it parses the S4 runner, THEN it succeeds against `TYPED_COHORTS`. (Revision 8.) WHEN `runner_literals` parses an S2 runner whose p3 literal declares identities other than the S table's p3 entry, THEN it raises `invalid typed cohort ownership`; WHEN `committed_physical_owners` reads the S2 declarations and the S2 matrix, THEN it maps `consumer-phase-evidence-p3-a` and `-p3-b` to owner `consumer-phase-evidence-p3`.
- V32 (revision 7, 3C.7a R3; counts of revision 9). WHEN `additive_bridge` runs on a head whose companion matrix holds the 43 consumer rows of `SHARDS` in `SHARDS` order and `CAMPAIGN_LIMITS` is 178 and 189, THEN its layout check holds; WHEN the companion limit is 188 or 190, or the `-p3-a` and `-p3-b` rows are swapped, or a `-p3` row remains, THEN it fails and `check` rejects. WHEN `workflow_layout` reads that head with limits 178 and 189, THEN it returns 367 shards.
- V33 (revision 7, M8d). WHEN the M8d proof runs on S2 whose companion workflow differs from S4's only in its matrix rows, THEN it returns the maps; WHEN S2's companion workflow differs from S4's by one byte outside the matrix, or the head's companion matrix differs from S2's by one row, THEN it returns nothing each time; WHEN the names at S2 other than those of the two C06 targets differ from S4's by one name, THEN it returns nothing.

## 5. Invariants and safety rules

- No pull request dispatches a workflow, applies infrastructure or holds Azure credentials (AGENTS.md hard safety rules 2, 3 and 8).
- No trigger changes. `scenario.yml` keeps `workflow_dispatch` only (hard safety rules 8 and 9).
- `scenarios/C06/expected.yaml` is added once, with the approved bytes; no other expected outcome, verdict or `results/` file changes (Verdict integrity).
- C01, C03, C10 and C18 behaviour stays as on `main`: workflow order, records, archive, verifier blocks and J3 shapes.
- At most one ephemeral environment (rule 5) is untouched: the successor is a Job in the existing namespace, after the first Job is confirmed gone.
- No mutation target source changes, except `ConsumerJudgement.cs` and `ConsumerPhaseEvidence.cs` in `c06-verifier`, which are measured again under 3C.7 (revision 3).
- No shard name, shard count, companion row or `CAMPAIGN_LIMITS` value changes (3C.7 M2), except the added shards, the p3 cohort split, their companion rows and the companion limit that 3C.7a sets (revision 7; 42 shards, 43 consumer rows and 189 under revision 9).
- ASCII only in every changed file.

## 6. Test map

Fixture rule. When an existing test's fixture is rejected by a new check, the implementer does exactly one of: (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce. The rule never permits removing a case, loosening an assertion or changing a check. The pull request implementation notes list each change with the check that forces it; the cold review and Codex review check each listed change. Basis: [#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567) point 2.

Superseded assertions. Literal scenario lists and record counts in existing tests that a requirement here changes (for example the six-record order, the options list in `test_workflow.py`, the J3 stop-scenario literal) are updated to the new literal, and each is listed in the implementation notes with the requirement that changes it. Cap: 30 such assertions per pull request; exhaustion action `push -wip and hand off to the next session`.

### 6.1 `c06-scenario`

| Req | Test | Inputs | Literal expectation |
|---|---|---|---|
| S1 | `StaticConsumerProcessingDefinitionTests.Given_ApprovedExpectedOutcome_When_ReadingTheCommittedFile_Then_BytesEqualTheApprovedText` | `scenarios/C06/expected.yaml` | no `\r`; last byte `\n`; SHA-256 `c5e262e6b6d16f1193ae7d7d76d47442498683ea741b2b7d477a652ef233159d` |
| S2 | `C03AdmissionTests` theory 1 | `("C06","C0")`, `("C06","C1")` | accepted |
| S3 | theory 2 | `("C06","probe","C0")`, `("C06","C2","C2")` | the failure name the C18 cases assert |
| S4 | theory 3 | C06 C0, C06 C1 | producer settings equal the baseline, no override |

### 6.2 `c06-workflow`

| Req | Test (file) | Inputs | Literal expectation |
|---|---|---|---|
| W1, W2 | `test_workflow.py` C06 cases beside the C18 ones; `test_tools_offline.py` existing `check_workflows` test | the workflow file | option `C06` after `C18`; names `c06-C0-...`, `c06-C1-...`; `full-C0` skipped |
| W3 | `test_consumer_repeat.py` new `C06SuccessorTests.test_order` | fake kubectl, all steps succeed | command order S1, S2, S3, S3a, S4, S4a, S4b, S4c, S4d, S5, S6 (successor), S7, S8; records `consumer-subject`, `consumer-witness`, `consumer-readiness`, `start-line`, `loadgen`, `consumer-successor`, `verify`; the first `consumer-subject` record's outcome `complete` |
| W4 | `test_end_confirmed_at_59_seconds`, `test_end_not_confirmed_at_61_seconds`, `test_end_never_terminated` | terminated event at 59 s, 61 s, none | confirmed; not confirmed, no successor apply, two `consumer_stop_unconfirmed` records, exit 1 |
| W5 | `test_delete_failure_is_unconfirmed` | delete exit 1 | as W4 not confirmed |
| W6 | `test_job_delete_unconfirmed` | `delete_confirm` fails | successor record `consumer_delete_unconfirmed` |
| W7 | `test_successor_apply_failed` | apply exit 1 | `apply_failed`; verify `consumer_apply_failed` |
| W8 | `test_successor_wait_exhausted_wins` | wait exhausted after an unconfirmed-free run | verify `consumer_wait_exhausted` |
| W9 | `test_safety_stop_before_successor` | safety stop set during S4c | successor `safety_stop` |
| W10 | `test_lifecycle.py` `test_collect_into_named_destination`; `test_consumer_repeat.py` `test_successor_evidence_does_not_overwrite_first` | two collects of one Job name | files under `<job>/` byte-equal before and after; successor under `<job>.successor/` |
| W11 | existing C18 and C01/C03/C10 tests | unchanged inputs | pass, except listed superseded assertions |
| W12 | `test_archive_consumer.py` `test_c06_phase_archives_three_members`, `test_c06_second_subject_record_is_invalid` | fixture phase | three members; `InvalidArchiveConfig` |
| W14 | `test_consumer_repeat.py` `test_c06_stop_thread_results_survive_loadgen_save` | fake `run_mode` for S5 that saves its state copy after S4d; then a variant whose first Job delete is not confirmed | seven records in order; the first Job's delete and confirm codes present; `safety_stop` true in the variant |
| W15 | `test_consumer_repeat.py` `test_c06_first_job_wait_unknown` | first Job's `wait-job` gives `unknown` | `delete_confirm` runs for that Job; no successor apply; successor and verify `not_attempted`, `consumer_wait_exhausted` |
| W13 | `test_consumer_repeat.py` `test_c06_phase_budget` | remaining = C06 reserve minus 1 s, and exactly the reserve | `orchestration_deadline`; repeat runs |

### 6.3 `c06-verifier`

| Req | Test (file) | Inputs | Literal expectation |
|---|---|---|---|
| V1 | `ScenarioSuccessorVerificationPlanSourceTests` (new, in `Consumer/`) | C06 C0, C06 C1 | `SubjectInstances` 2, `MemberWindowMs` 360000, `DebugContexts` `cgrp`; C1 IDs `c06-subject`, `c06-witness`; C0 null |
| V2 | `ConsumerSuccessorJudgementTests.Given_ValidSuccessorRepeat_When_Judged_Then_CompleteWithC06Keys` | three members as V2 | `complete_valid`; key order of 3C.5 |
| V3 | `..._RegistrationCount_When_Judged_Then_ExactlyThree` | 2, 3, 4 registrations | invalid, valid, invalid |
| V4 | `..._SuccessorEnding_When_Judged_Then_Invalid` | no completion; `stop_observed` row; `kill_intent` row | `consumer_successor_invalid` each |
| V5 | `..._FirstInstanceWithoutReceipt_When_Judged_Then_Incomplete` | no stop receipt | incomplete, `consumer_stop_receipt_missing` |
| V6 | `..._Fidelity_When_Judged_Then_Mismatch` | C1 witness `group.instance.id` `c06-subject`; successor without `debug` | `consumer_configuration_mismatch` naming `group.instance.id`; then `debug` |
| V7 | `..._SuccessorTakesOver_When_Judged_Then_Member` | as V7 | `{"microseconds":6100000,"unavailable_reason":null,"member":"successor"}`; `successor_same_partitions` true |
| V8 | `..._WitnessTakesOver_When_Judged_Then_Member` | as V8 | `member` `witness`, `microseconds` 2000000 |
| V9 | `..._WitnessRebalanceBoundary_When_Judged_Then_HalfOpen` | rows at +116999999 and +117000000 | `assigned` 1 (the first row only) |
| V10 | `..._WitnessWindowEnd_When_Judged_Then_Truncated` | registered + 360000 ms = stop + 50 s | `observed_microseconds` 50000000; row at +50000000 not counted |
| V11 | existing C18 and other consumer tests | unchanged | pass unchanged |
| V12 | `ConsumerStopEvidenceTests` new C06 cases | blocks as V12 | J3 rejects each; accepts the V2 block |
| V13 | `HostOptionsTests` C06 cases | C06 with both values; C03 with both | accepted; rejected |
| V14 | M3 script, recorded in the PR notes | 32 other targets at S and at merged `main` | every config equal |
| V15 | `test_c5_workflow.py` new case | the two targets' source at S | 17 and 13 spans; no `ValueError`; at S2 (revision 9): 22 and 15 |
| V16 | 8.3 C2 | the `c06-verifier` head | `{"reasons": [], "status": "qualified"}` plus its `assessed_inputs` |
| V17 | `test_c5_runtime.py` new case | one receipt row with its artifact SHA-256 changed by one hex digit; one row with `source_commit` of `main` | `missing_measurement` each |
| V18 | `test_c5_runtime.py` new case, on `consumer_timing_within_limits` (observed, estimated, workers) and through `check` | (2150, 2150, 2) and (2149.5, 2150, 1); (2151, 2150, 2), (2651, 2150, 2), (2150, 2151, 2), (2650, 2650, 2), (2150, 2150, 3), (0, 2150, 2) | `True` for the first two; `False` for each other; through `check`, rejected `missing_measurement` for each rejected entry |
| V19 | `test_c5_runtime.py` new case, or 8.3 C5 | qualification and head `9cb8e490` | `qualified` |
| V20 | `test_c5_runtime.py` new case | runner bytes at S4 and S | `True` |
| V21 | `test_c5_runtime.py` new cases, one per change | the five one-change copies of V21; then (S, S), (S4, S plus `b'# one byte\n'`), and (S4, S) with the pin unset | `False` each |
| V22 | `test_c5_runtime.py` new cases | basis without the decision citation; pin off by one hex digit | `unaccounted_inputs` each |
| V23 | `test_c5_runtime.py` new case | head runner with one byte changed outside 2.3 item 10 | rejected; reasons include `missing_measurement` |
| V24 | `test_c5_runtime.py` new case on the synthetic S | synthetic ledger: `main`'s qualification with the two targets' records replaced by 34 synthetic receipts at S and one context at S; basis `C06 synthetic basis: items/650/plan-c06-run.md issues/650#issuecomment-7336058091 issues/650#issuecomment-7305212763` | `check` before: `rejected`; `renew`: `renewed`; `check`: `{"status": "qualified", "reasons": []}`; assessments as V24; second `renew`: `unchanged`, file text equal |
| V25 | `test_c5_runtime.py` new cases on the synthetic S | pin set; pin unset | `CAMPAIGN_VALIDATOR_BASE` in both maps; `CAMPAIGN_VALIDATOR_PIN` |
| V26 | `test_c5_runtime.py` new cases | runner at S4; synthetic runner at S; that runner with its whole `CONSUMER_PHASE_EVIDENCE_P2_COHORT` annotated assignment replaced by the S4 runner's assignment of the same name (identities `7963` to `7975`, bootstrap `7963` and `7970`) | parses; parses; `ValueError` |
| V27 | `test_c5_runtime.py` new cases on the synthetic S | S; the merged `main` commit; four commits after S, one per one-byte change of V27; S with the checker not loaded from the head's runner | two maps with runners `048fad80...` and the pin; nothing; nothing each; nothing; changed descriptors only of the two C06 targets |
| V28 | `test_c5_runtime.py` new cases on the committed qualification file | head hashes `e` * 64 for both C06 targets, descent from S patched true; the same after writing; S unset | 2 times the number of timing contexts, both paths; none; none |
| V29 | `test_c5_runtime.py` new case | pin unset; pin `a` * 64 | equal to `EXACT_TIMING_PAIRS[RUNNER]`; contains (`048fad80...`, `a` * 64) |
| V30 | `test_c5_runtime.py` new cases on a synthetic S2: one commit after the synthetic S that moves one `PRIMARY_CUTS` value of `consumer-judgement` to another static declaration end, with the C06 constants set to S2 | (a) one synthetic receipt per shard of the two targets at S2, one context at S2, `renew` with the V24 basis; (b) as (a) with the first `consumer-judgement` shard's evidence, timing and context at S, digest re-pinned; (c) the extension entry of (a); then its context `source_commit` S2 | (a) `{"status": "qualified", "reasons": []}`; (b) rejected, reasons include `missing_measurement`; (c) evidence, timing and context `source_commit` equal `CONSUMER_S4`, digest equal `CONSUMER_RECEIPTS['consumer-repeat-extension']`, `qualified`; then rejected `missing_measurement` |
| V31 | `test_c5_runtime.py` new cases on a synthetic S2 built from the synthetic S | S2 runner with a p3 loop `(range(7979, 7984), range(7984, 7988))` after the synthetic p2 loop, a p3 literal for those identities, and the two `cohort_definition` lines; then the four one-change copies of V31 ; then (revision 8) that S2 runner with a p3 literal for `range(7979, 7987)`; then the S2 declarations with the S2 matrix holding `consumer-phase-evidence-p3-a` and `-p3-b` | `True`; `False` each; `ValueError('invalid typed cohort ownership')`; owner map `{'consumer-phase-evidence-p3-a': 'consumer-phase-evidence-p3', 'consumer-phase-evidence-p3-b': 'consumer-phase-evidence-p3'}` for those two names; `runner_literals` parses S2 against the S table with the p3 entry and S4 against `TYPED_COHORTS` |
| V32 | `test_c5_runtime.py` new cases | a synthetic head with the 43 consumer rows in `SHARDS` order and limits (178, 189); limits (178, 188) and (178, 190); `-p3-a`/`-p3-b` swapped; a leftover `-p3` row | layout check true, `workflow_layout` 367 entries; each other case false and `check` rejected |
| V33 | `test_c5_runtime.py` new cases on the synthetic S2 | companion matrix rows changed only; one byte changed outside the matrix at S2; head matrix one row different from S2; one non-C06 name changed at S2 | maps; nothing; nothing; nothing |

Synthetic S (revision 5). The tests of V20 to V29 that need S build it as the prototype's `SyntheticC06SourceTests` does, in a temporary object directory, never pushed: the pull request head plus a runner made from the S4 runner by replacing `(range(7948, 7956), range(7956, 7963))` with `(range(7948, 7956), range(7956, 7964))` and `(range(7963, 7970), range(7970, 7976))` with `(range(7964, 7972), range(7972, 7979))`, the two cohort literals re-derived for those ranges with bootstraps `(7948, 7956)` and `(7964, 7972)`, and each `PRIMARY_CUTS` value of the two targets that falls inside a static declaration moved to that declaration's end (prototype finding G2). The S table in those tests holds `range(7948, 7964)` with bootstrap `{'7948', '7956'}` and `range(7964, 7979)` with `{'7964', '7972'}`; in the S2 tests of V31 to V33 it also holds the p3 entry `range(7979, 7988)` with `{'7979', '7984'}` (revision 7). These are fixture values, not the real S: the real table and declarations come from M2. The tests run from the repository root, because `project_closure` resolves paths against the working directory, and each test that sets the C06 constants or loads a synthetic runner clears the M8d cache first (prototype finding G3).

## 7. Deployment assumptions

- D1. A deleted subject pod's watch delivers a `terminated` state for its uid within 60 s of the delete. Evidence: the C18 smoke and the C06 smokes (runs 46363532853 and 46386950289) confirmed each stopped pod's end, on an already-open watch, idle (no load generator in the smokes); the C18 scientific run 46239450604 completed `success` with its stop step under load, but this session did not read whether every repeat confirmed. Tested offline by W4; live by the C06 dispatch. Accepted by name for pull requests 4 and 5 and the dispatch (decision 7277628363 point 7). Further evidence under load (check note N1): all ten C18 repeats are `complete_valid` (`results/C18/2026-11-29.md` lines 39 to 53), and C18 runs verify only with a confirmed end, so the terminated state arrived under load in all ten, within S6, not shown to be within 60 s.
- D2. A successor Job with the same name gets a new pod and its own record prefix. Evidence: both C06 smokes, `new_pod` true in all six trials, fresh connections, idle. W3 and W10 cover the workflow's commands, not the cluster; live evidence is the two smokes. Accepted by name for pull requests 4 and 5 and the dispatch (decision 7277628363 point 7).
- D3. The successor's group rejoin in the scientific run takes about as long as in the smokes (stop-observed to successor assigned 6.074 to 7.601 s, idle, fresh connection). The scientific run adds load and S4c's collect and Job delete before the apply, so the time is longer by an amount not measured. `successor_late` and the inconclusive branch of H1 cover a late successor with a quiet witness. Accepted by name for pull requests 4 and 5 and the dispatch (decision 7277628363 point 7): the successor's rejoin under load stays inside 117 s; a miss is never counted as evidence.
- D4. All members run on one node (`infra/cluster/aks.tf` line 44), so `different_nodes` does not occur. Configuration fact, not an assumption; a counted repeat still needs a non-null time.

## 8. Acceptance commands

### 8.1 `c06-scenario`
- A1. `dotnet build -warnaserror` and `dotnet test` exit 0.
- A2. `sha256sum scenarios/C06/expected.yaml` prints `c5e262e6b6d16f1193ae7d7d76d47442498683ea741b2b7d477a652ef233159d`.
- A3. `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --base <base sha> --head HEAD --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` accepts, after a renewal if 3A.4 needed one.
- A4. `git diff --name-only <base>` lists only files of 2.1; an ASCII scan of them finds nothing.

### 8.2 `c06-workflow`
- B1. `python3 -m unittest discover -s infra/scripts/phase/tests` and `-s infra/scripts/tests` exit 0.
- B2. `bash infra/scripts/lifecycle/check-offline.sh` exits 0, or, where `PARCHWELL_TOOLS_DIRECTORY` is unset in the session, the hosted lifecycle check on the head passes and the notes say so.
- B3. `cmp .github/workflows/scenario.yml docs/operations/workflows/scenario.yml.txt` prints nothing.
- B4. The C06 worst-case sum script of 3B.5 prints the sum recorded in `consumer-workflow.md`.
- B5. File list and ASCII scan as A4, for 2.2.

### 8.3 `c06-verifier`
- C1. `dotnet build -warnaserror` and `dotnet test` exit 0.
- C2. `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --base <merged main SHA> --head HEAD --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` prints status `qualified` (3C.7 M10). `provisional`, `not_applicable` or `rejected` fails this command.
- C3. `python3 -m unittest discover -s infra/scripts/phase/tests` and `python3 -m pytest charts/parchwell/tests` exit 0.
- C4. File list and ASCII scan as A4, for 2.3.
- C5. `python3 -m unittest discover -s tests/Parchwell.Verifier.Tests/Mutation -p 'test_c5_*.py'`, run from the repository root, exits 0, and the M3 script prints no differing config (revision 3). The same command runs in the hosted `.NET verification` job (`.github/workflows/dotnet-verification.yml` line 149). A test that fails locally only for the session's network or temporary-directory limits (the prototype saw GitHub 403 rate limits and `FileExistsError` under /tmp, report 7337389733) counts as passing when it passes in that hosted job on the same head; the notes list each such test (revision 5).
- C6 (revision 5, prototype finding G5). A script recomputes each M8b constant from its source and prints one line per constant with `equal` or `differs`: the S SHA from `git rev-parse` of the commit M4 pinned; the S runner pin from `execution_runner` of the runner at S; each of the 34 receipt digests from the committed M7 record by the formula of M8b; the inventory digest from those 34 and the `consumer-repeat-extension` entry. Every line prints `equal`. `git show --stat` of the commit that sets them lists only `c5_runtime.py`, and its diff changes only those constants.

### 8.4 `c06-sizing` (revision 3)
- D1. `cmp .github/workflows/verifier-c5-sizing.yml docs/operations/workflows/verifier-c5-sizing.yml.txt` prints nothing.
- D2. A script reads the matrix and prints 34 rows: the 18 `consumer-judgement` shard names and the 16 `consumer-phase-evidence` names of `c5_workflow.py` `SHARDS`, each with its target's SHA-256 at S; and the `source_sha` default and the line 65 check both equal S. For the re-cut sizing pull request of 3C.7a R5 (revision 9): 42 rows, the 23 `consumer-judgement` names and the 19 `consumer-phase-evidence` names of `SHARDS` at S2, each with its target's SHA-256 at S2, and both pins equal S2.
- D3. `git diff --name-only <base>` lists only the files of 2.4; `git diff` of the workflow shows no change to `on:`, `permissions:`, `if:`, `timeout-minutes` or any step other than the pin; an ASCII scan finds nothing.

## 9. Sources

Tools: Microsoft Learn MCP (search, 2026-11-30); `curl` of raw files from GitHub at tag `v2.16.0` (2026-11-30); repository files at the base commit; `gh api` for run job times. Reader subagents read the repository areas named in section 2; each claim used here was checked at the cited line by this session.
- S1. Microsoft, Apache Kafka client configurations for Azure Event Hubs (https://learn.microsoft.com/azure/event-hubs/apache-kafka-configurations): librdkafka "Consumer only", `session.timeout.ms` default 45000, recommended 30000, constraint 6000 to 300000 (the page writes the range with a dash); `heartbeat.interval.ms` 3000, "Don't change this value"; "Frequent consumer rebalancing": "Consider setting unique `group.instance.id` per consumer instance to reduce rebalances from transient disconnections".
- S2. Microsoft, Event Hubs features, "Architecture" (https://learn.microsoft.com/azure/event-hubs/event-hubs-features#architecture): "When a new member joins or an existing member leaves, the group rebalances"; "To reduce unnecessary rebalancing from transient disconnections, set a unique `group.instance.id` per consumer instance (static membership)."
- S3. librdkafka v2.16.0 CONFIGURATION.md line 129 (`group.instance.id`: "Static group members are able to leave and rejoin a group within the configured `session.timeout.ms` without prompting a group rebalance. This should be used in combination with a larger `session.timeout.ms` ..."), line 131 (`session.timeout.ms`, default 45000, removal and rebalance when no heartbeats arrive within it).
- S4. librdkafka v2.16.0 INTRODUCTION.md lines 1676 to 1697, "Static consumer groups": static members rejoin within `session.timeout.ms` "without triggering a rebalance, retaining their existing partitions assignment"; they "will not send a leave group request on close".
- S5. Microsoft, Event Hubs for Apache Kafka FAQ (https://learn.microsoft.com/azure/event-hubs/apache-kafka-frequently-asked-questions): Event Hubs "doesn't use any Apache Kafka code".
- S6. Repository at the base: the files and lines cited in sections 1 to 3; `src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingWorker.cs` lines 55, 59, 73 and 136 to 142; `infra/cluster/aks.tf` line 44; `docs/operations/consumer-workflow.md` lines 22 to 43; `docs/operations/verifier-mutation.md` lines 10 and 87; `tests/Parchwell.Scenarios.Tests/StopConsumerProcessingDefinitionTests.cs` lines 85 to 93 (the C18 hash test, the model for S1).
- S7. Run 46239450604 (C18), job times by `gh api`: step "Run all five repeat slots" 08:19:37Z to 08:52:16Z (phase C0, 1959 s) and 09:40:41Z to 10:13:00Z (phase C1, 1939 s), each including the storage check.
- S8. The smoke evidence in control actions 7271113925 and 7274975168 (section 1).
- S9. Confluent.Kafka v2.16.0 `src/Confluent.Kafka/IConsumer.cs` lines 669 to 689, read by the plan check on 2026-11-30 (check 7275692702, B5 (i)): `Close` "Commits offsets (if auto commit is enabled), alerts the group coordinator that the consumer is exiting the group then releases all resources". The basis of the `subject` sentence on a dynamic member that closes.

- S10 (revision 5). The offline prototype of decision 7336543020 point 1: report 7337389733 and `git diff ce69fac3 27410b47 -- tests/Parchwell.Verifier.Tests/Mutation/` on `claude/650-c06-verifier-wip`, read in full by this planning session on 2026-12-02. Revision 5 relies on no new Kafka, librdkafka, Confluent.Kafka or Event Hubs behaviour, so it adds no documentation source.

## 10. Plan-check answers

(a) Effort that scales with a number unknown at planning time: revision 9: the R2 replay may move cuts within the fixed counts of 3C.7a R2 until every non-cohort shard projects at most 1,954 s, else a handoff to Hari; the one further sizing dispatch of 42 jobs, capped at one, `push -wip and hand off to Hari`. the superseded assertions of section 6, capped at 30 per pull request, exhaustion action `push -wip and hand off to the next session`; the mutation renewals of 3A.4 and 3C.7, one command per head that changes a renewed file or merges `main`, bounded by the stop rule; after merge, the dispatch and the mutation campaign of section 12, each capped at one. Revision 3 (3C.7): local `local-shard` invocations to choose cuts, capped at 6, `push -wip and hand off to the next session`; the sizing dispatch, capped at one, plus one re-cut and one dispatch of all 34 shards (revision 6: at most 34 jobs of 50 minutes, 1,700 job-minutes, a ceiling), then `push -wip and hand off` to Hari; revision 7: the re-cut measures 36 shards, ceiling 1,800 job-minutes, and the R2 replay may move cuts within fixed counts until every shard projects at most 2000 s, a search over a fixed number of cut positions, then a handoff to Hari; the 34 shard measurements, a fixed count. Revision 5: the M8g ledger writes are bounded by the timing contexts (8 on `main`, 9 after M7) times the two C06 target paths plus the changed shared inputs, written by one `renew` per head under M9; no step loops over an open count. Every other step names its files and cases.

(b) Stricter than the parent plans: revision 9 adds none; the 10 percent margin, 42 shards, the limit of 189 and the 2,100 job-minute ceiling are decision 7371324158's values, and the R2 replay stop keeps the plan to them. Revision 7 adds none; the 2000 s target, the p3 split and the capacity raise are decision 7358215924's own values, and the R2 replay stop and the exact-count raise of R3 only keep the plan to them. H1 requires the witness's quiet interval to be the full 117 s (`observed_microseconds = 117000000`) and the successor to take the same partitions, which the parent's split entry does not name; the verifier adds `consumer_successor_invalid` for a successor with a `stop_observed` row, which ADR-022's list does not name. Both keep a repeat from counting on evidence that does not show the claim. Revision 5: the runner assessment must cite both the #598 sources and this plan with decision 7336058091, and appended lines must cite this plan and decision 7305212763; a runner that mixes cohort tables is rejected; the M8d proof also requires the running checker to be the head's runner. None of the parent decisions names these; they keep the qualification from accepting a ledger line or runner that no reviewed source explains. Looser: none. The appended-line rule of M8e accepts C06 citations in place of the #598 bridge citations only for a head that descends from S, because a path that C06 changes first has no #598 line to cite (prototype finding G1); the earlier basis lines must still be kept unchanged.

(c) Tests that depend on code, data or behaviour neither on `main` nor in the pull request (revision 9 addition first): the real S2, its 42 receipts and the new sizing pull request do not exist yet; they enter the pull request before review, as S's did. V32 uses a synthetic head with the revision 9 counts. R4's inference about 367 concurrent jobs is measured only by the campaign after merge. Revision 7 addition: V31 to V33 use a synthetic S2 built from the synthetic S, so they depend on nothing outside `main` and the pull request; the real S2 runner, its 36 receipts and the re-cut sizing pull request do not exist yet and enter the pull request before review, as S's did. R4's inference about 361 concurrent jobs is not tested offline; the campaign after merge measures it. Revision 5 addition: V24 to V29 run on the synthetic S of section 6.3, built by the tests from the pull request head and the S4 runner at `db5e87e7`, an ancestor of `main`, so they depend on nothing outside `main` and the pull request; the prototype ran their counterparts on 2026-12-02 (19 tests, OK, report 7337389733, rerun by the control session in control action 7337460716). V16, V17, V22 and V23 on the real S, and C6, still depend on S and the 34 hosted receipts. Revision 4 addition: V16 to V18, V20 to V23 and M7 depend on the 34 hosted receipts of the M5 dispatch and on S, neither of which exists yet; M7 commits the receipts and S is a commit on the `c06-verifier` branch before the pull request is reviewed, so both are in the pull request by then. Before that, those tests cannot pass, and section 13 stops the implementer if the receipts fall outside the R7 limits. `c06-verifier`'s tests depend on the record shapes the worker writes on `main` (`ConsumerRecordCodec.cs`), and on `c06-workflow` only for the live order, which no offline verifier test assumes. Live: D1 to D3 (section 7), settled by the dispatch. The H1 and H2 decision rules depend on the verifier keys of 3C.5, which `c06-verifier` adds under exactly those names; `c06-scenario` merges before them, as C18's did.

## 11. Open questions for Hari

None.

## 11a. Questions answered by Hari

Revision 3's three questions were answered by #650 [decision 7336058091](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7336058091), confirmed by Hari's thumbs-up: Q1 (route and scope), route (a) with `c06-sizing` and the runner transition and bridge of 3C.7 M8, with no job-capacity raise; Q2 (dispatch and caps), one sizing dispatch, plus one re-cut and one more dispatch, each with its exhaustion action, any further dispatch Hari's; Q3 (policy values), the 2150 s shard ceiling, the R7 limits and at most 6 `local-shard` runs, as policy values, not measurements.

Revision 2's questions:

All seven were answered by #650 [decision 7277628363](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7277628363), confirmed by Hari's thumbs-up: (1) the expected outcome approved with the check's B5 corrections (i) to (iv), applied in 3A.1, plus the H2 fix of its point 2; (2) `session.timeout.ms` stays 120000 as the value sized from the smokes; (3) the 117000000 microsecond bound, the witness interval end at registration plus 360000 ms, and the 60 s cap and 1 s poll of S4b; (4) the C06 reserve and phase budget of 3B.5; (5) the blueprint sentence of 3C.8; (6) D1 to D3 accepted by name for pull requests 4 and 5 and the dispatch, in the check's B4 wording (section 7); (7) one mutation campaign after `c06-verifier` merges, cap one, then one C06 dispatch, cap one (section 12). Its last paragraph authorizes the check's B1, B2, B3, B6 and B7 fixes as literal text. The questions as put in revision 1, for the record, with B6's corrected estimate in question 7:

1. **Expected outcome.** Approve `scenarios/C06/expected.yaml` as in 3A.1: H1 (C1, static: the successor takes the same partitions within 117 s and the witness sees no partition event in the 117 s after the stop), H2 (C0, dynamic control: the witness takes over first), the verdict rule (confirmed when both hold; contradicted only when H1 is contradicted and H2 holds; otherwise no verdict), the findings `successor_late` and `committed_never_processed`, and the evidence field names. Recommendation: approve. Alternative: drop H2 as a verdict condition and record it only; I do not recommend it, because without the control a quiet witness in C1 cannot be told from a test that exercised nothing.
2. **`session.timeout.ms` for the subject instances.** Recommendation: keep `120000` in both configurations, now as the sized value. Basis: the smokes measured stop-observed to successor assigned of 6.074 to 7.601 s and delete issued to successor assignment of 20.4 to 21.6 s (idle, section 1); 120000 is about 15 times the first and 5 times the second, inside 6000 to 300000 (S1), and librdkafka advises a larger value with static membership (S3). Keeping it changes no reader, test or mutation input. Alternatives: `60000` (about 2.8 times the slower smoke time, closer to Microsoft's 30000), or `30000` (Microsoft's recommended value; about 1.4 times the delete-to-assignment time, so a slower scientific repeat, D3, could be `successor_late`). Either alternative is a plan revision that adds `ConsumerProcessingDefinitionReader.cs` line 145, `scenarios/C06/scenario.yaml` lines 13 and 16, their tests, the docs rows and a mutation renewal to `c06-scenario`, and changes the 117000000 in 3A.1.
3. **Policy values of the judgement and the workflow.** Approve: 117000000 microseconds (session timeout minus heartbeat interval) as the H1 and H2 bound; the witness interval end at registration plus 360000 ms; the 60 s cap and 1 s poll for the end confirmation in S4b (the C06 smokes' cap, `c06_static_smoke.py` line 47). Recommendation: approve; they are policy values, not measurements.
4. **Workflow time budget for C06.** Approve the C06 reserve as the computed worst case rounded up to 100 s, and a C06 phase budget of that reserve plus 2800 s. Basis, an estimate dated 2026-11-30, not measured: C18's repeat step took 1959 s and 1939 s for five repeats including the storage check (S7), about 390 s a repeat; a C06 repeat adds the successor's later start (about 20 s after the delete in the smokes) and its full 360 s window from that start, plus S4c, so about 500 to 550 s. Four such repeats need about 2000 to 2200 s before the fifth starts, more than the 2100 s the 7200/5100 split allows. Job `timeout-minutes: 360` is unchanged and covers it. This is a time-limit change (standing decision point 3).
5. **Blueprint wording.** Approve the sentence of 3C.8 for `docs/blueprint.md` line 826, which the c06-static-smoke plan section 12 asks this plan to propose. Recommendation: approve. Without it, the verifier's `debug` check in 3C.3 has no blueprint source under ADR-012's closed list (line 611).
6. **Deployment assumption D1, by name.** Accept that the watch delivers the terminated state within 60 s under load, tested live only by the dispatch. Recommendation: accept; a miss is not a false result, because the repeat is `not_attempted` and not counted.
7. **Dispatch and mutation campaign after merge.** Approve: one dispatch of `scenario.yml` on `main` with scenario `C06`, after all three pull requests merge and the mutation campaign of `c06-verifier` passes, by the control session, cap one; exhaustion action: if any phase has fewer than five `complete_valid` consumer blocks, the control session posts the run and its candidates on #650 and hands off to Hari, and a second dispatch is his decision. And one mutation campaign after `c06-verifier` merges, as the c06-static-member plan section 12 sets out, cap one, `record the gap and continue`. Estimate, dated 2026-11-30, not measured: about 2.4 to 2.6 hours of job time, from the C18 run's two jobs (3994 s and 3631 s, `gh api` job times of run 46239450604) plus 110 to 160 s for each of the ten repeats (question 4's 500 to 550 s for a C06 repeat against C18's 388 to 392 s); with the two 20-minute environment wait timers, about 3.1 to 3.2 hours from the first job's wait to the end of the second job.

## 12. Deferred work

- Mutation campaign after `c06-verifier` merges (decision 7277628363 point 8). On the verdict path; it must run on `main`, so not before merge. Responsible: the control session of #650. Steps: docs/operations/verifier-mutation.md lines 38 to 41. Cap one; exhaustion `record the gap and continue`, a failed campaign recorded on #650 with a fix issue, a second campaign Hari's decision. Completion evidence: `summary.json` with `measurement_complete: true` and `break_passed: true` on a `main` commit that includes the merge, linked in a `## Control action`. Gate: the C06 evidence pack.
- The C06 dispatch (decision 7277628363 point 8: cap one, after all three pull requests merge and the mutation campaign passes; a second dispatch is Hari's decision). On the verdict path; only a merged workflow on `main` may be dispatched (hard safety rule 8). Responsible: the control session, within the approved cap. Prerequisites: all three pull requests merged; no ephemeral environment or active dispatch (rule 5). Completion evidence: a `## Control action` with the run link, both phase candidates and archives. Gate: the C06 verdict pull request (#597 split entry 6).
- The sizing dispatch of 3C.7 M5 and the re-cut of M6 (revision 3; decision 7336058091 points 1 and 2). On the verdict path: `c06-verifier` cannot pass `check` without the receipts, and only a workflow on `main` can be dispatched (hard safety rule 8), so it runs after `c06-sizing` merges and before `c06-verifier` is reviewed for merge. Responsible: the control session for the dispatch, the implementer for M6 and M7. Prerequisites: M0 (Hari's confirmation), `c06-sizing` merged. Cap: one dispatch, plus one re-cut and one dispatch of all 36 shards (revision 6 and 7; run 47048840914 at `4d129d66`, done), plus one further re-cut and one dispatch of 42 jobs at S2, ceiling 2,100 job-minutes (revision 9, decision 7371324158 point 5). Exhaustion action: push -wip and hand off to Hari. Completion evidence: 42 receipts from S2 within the R7 limits, all from one source, recorded in a `## Control action` with the run link. Gate: `c06-verifier` merge.
- Telemetry filter (c06-static-smoke plan section 12). No step of the workflow, verifier or judge queries Application Insights or Log Analytics today, so no code here filters. Any query that the C06 evidence pack or verdict plan runs filters `run_id` with the prefix `c06-`, which excludes the smoke run IDs that start `c06s-`. Responsible: the C06 verdict planning session. Gate: the C06 evidence pack.
- Not included, optional: recording the group leader role in the scientific run. The expected outcome states the roles the smokes observed instead (decision 7260632673 point 6; control action 7277631213). Not on the verdict path.

## 13. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract in section 3, a requirement in section 4 or the scope in section 2. That includes one byte of the 3A.1 block, any mutation target source other than the two of 3C.7, a shard name or count, a companion row or `CAMPAIGN_LIMITS` beyond what 3C.7a allows (revision 7), `src/Parchwell.Enrichment/`, `src/Parchwell.Scenarios/`, a workflow trigger or `timeout-minutes`, and a C18, C01, C03 or C10 behaviour. It also stops if `renew` refuses or `check` rejects the head, at any stop that 3C.7 M0 to M10 names, if the real S has a gap between the p1 and p2 cohort IDs (M8c), if either C06 target source changes after S (M3), if C6 prints `differs`, if the computed C06 worst case makes the approved budget fit fewer than five repeats under the estimate of decision 7277628363 point 5, or if a test cannot express a requirement with the literal values of section 6.

## 14. Size estimate

Estimate, dated 2026-11-30, not measured; reported, not enforced. Basis: the C18 pull requests 622, 626 and 631 (`gh api` file lists).
- `c06-scenario`: about 237 to 297 lines in 8 files (expected.yaml 177, tests about 40, admission and docs about 20, qualification 0 to 60).
- `c06-workflow`: about 700 to 1100 lines in 14 files (C18's pull request 626 changed 1400 lines, 1114 added and 286 deleted, in 18 files; C06 adds the successor steps and a seventh record, and reuses the stop step).
- `c06-verifier`: about 1100 to 1800 lines in 20 files (C18's pull request 631 changed about 2000 lines including a 786-line qualification change; C06 adds one member and two block keys). Revision 3 adds, estimate dated 2026-12-01: about 600 to 1200 lines of qualification records for 34 shards and about 150 to 300 lines of checker bridge, cuts and tests, in 4 to 6 more files.
- `c06-sizing` (revision 4 estimate, dated 2026-12-02, not measured): about 210 to 260 lines in 3 files. The matrix has 34 rows of 3 lines each, so about 102 lines in the workflow and 102 in its byte copy, less the 15 matrix lines (5 rows) each holds today, plus the pin lines and about 10 to 20 lines of doc.
- `c06-verifier` checker addition for M8 (revision 5 estimate, dated 2026-12-02, not measured): about 300 to 400 lines changed in `c5_runtime.py` and 400 to 500 lines of tests, in 2 files. Basis: the prototype's diff, +308/-36 in `c5_runtime.py` and +394 in `test_c5_runtime.py` (`git diff --stat ce69fac3 27410b47`), plus the real constants and the V18 and V21 additions. Revision 4's estimate (150 to 250 and 100 to 200 lines) was low.
- Revision 7 additions (estimate dated 2026-12-02, not measured; basis: the current p1 and p2 cohort code and literals at S, and the 35 consumer companion rows): about 60 to 90 lines of cohort literal and loop in `c5_workflow.py`, 3 companion rows added and 1 removed, and `CAMPAIGN_LIMITS`, about 30 to 60 lines of checker change and 120 to 200 lines of tests for V31 to V33, about 70 to 110 lines of re-cut sizing workflow and copy, and 2 more qualification records' worth of lines.
- Revision 9 changes against `4d129d66` (estimate dated 2026-12-03, not measured; basis: the revision 7 diff of the same places): the two `PRIMARY_CUTS` lines and two `TARGETS` counts, 12 companion rows added (24 lines), `CAMPAIGN_LIMITS`, the 361 to 367 count and its tests, the docs counts of R6, a 42-row sizing pull request of about 130 to 150 lines in 3 files, and 6 more qualification records' worth of lines.
