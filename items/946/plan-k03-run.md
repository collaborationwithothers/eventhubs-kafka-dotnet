Revision: 3

Changes since revision 2 (`cfe61c9123e30b5a733bffbb2b378ec795dd1ae0`, approved in [approval 7891030128](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/946#issuecomment-7891030128)), for [decision 7894102036](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/946#issuecomment-7894102036), which answers [handoff 7894088905](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/946#issuecomment-7894088905) with its option 1:
- C1 is no longer 256 MiB. It is chosen below 256 MiB by a new smoke under the same load (3G). Every place that pinned 256 or 268435456 for C1 now pins `<C1>` or `<C1B>`, filled from the control action that records the smoke's selection (3G.4).
- A new pull request, `k03-run-limits`, sets the new smoke's four candidate limits, 240, 224, 208 and 192 MiB (2.1a, 3G.1; Q9). Section 1 gives their basis in the measured peaks and the GC floor.
- 3G.2 states how a kill before the subject consumes is told apart from a backlog kill; 3G.3 gives the smoke's continue condition and the rule that selects C1 (Q10).
- Section 11: Q1 to Q8 are answered by approval 7891030128 and keep their numbers, because the text cites them; Q1 is replaced by decision 7894102036. The new open questions are Q9 to Q13.
- `k03-run-scenario` now also sets C1 in `scenarios/K03/scenario.yaml`, the loader and their tests and documentation (2.2, 3B.0).
- 3B.1's H1 counts an OOM ending at C1 only when the subject processed at least one message (Q11).
- The runs (Q13): up to 2 rehearsals and 1 limit smoke, then the runs approval 7891030128 named after the confirmation smoke, unchanged.
- `k03-run-member` merged as pull request 957; 3A is its record. The confirmation smoke of 3F ran (run 50668005092); 3F records its result.
- Applied from approval 7891030128 point 1: Fix A (the estimates script, and Q3 (A) and Q7, now 0.87 h, as history), Fix B (section 1, "about 1350 to 1400"), and P2-2 of check 7890289964 (V4 boundary values, now at `<C1B>` minus and plus 1). P2-1 of check 7890454199 and P2-1 of check 7890289964 were applied in pull request 957.
- Base commit moves to `55d1e6d19c0f614f4561669881ab3c18c89b8dc1`.


# k03-run: K03-consumer scenario, member, workflow, verifier and rehearsal

This plan covers the consumer half of K03 ("Native memory against pod memory limits", docs/blueprint.md section 12) as an ordered set of six pull requests: `k03-run-member` (merged as pull request 957), `k03-run-limits`, `k03-run-scenario`, `k03-run-workflow`, `k03-run-verifier` and `k03-run-rehearsal`. Together they let one rehearsal and then one dispatch of `scenario.yml` run five repeats of C0, the subject at the chart's 4096 MiB memory limit, and five of C1, the subject at a lower limit chosen below 256 MiB by the limit smoke of 3G, with the witness at 4096 MiB in both, under a backlog load that the members can still drain inside their windows. The verifier then reports, for each member, how it ended (its completion receipt, or an OOM kill shown by the pod evidence), its consumer errors, and its cgroup and garbage-collector memory figures, including the memory outside the GC heap.

No pull request dispatches anything or publishes a result. The rule that selects C1, the candidate limits, the expected outcome, every run and every protected-path merge are Hari's; section 11 asks each and decides none. The load, the phase budget, the expected outcome's shape and the mutation route were answered in approval 7891030128 and stand.

Base commit: `main` at `55d1e6d19c0f614f4561669881ab3c18c89b8dc1` (the merge of pull request 959). Every repository citation is read at that commit unless another ref is named. Between revision 2's base `f9df0df16fef110976a02a284117af1ba232d12d` and this one, only these files changed (`git diff --stat`): the files of pull request 957 (`scenarios/K03/scenario.yaml`, `scenarios/profiles/k03-consumer.yaml`, `src/Parchwell.Scenarios/Contracts/ScenarioContracts.cs`, `src/Parchwell.Scenarios/Loading/ConsumerProcessingDefinitionReader.cs`, `tests/Parchwell.Scenarios.Tests/K03ConsumerProcessingDefinitionTests.cs`, `docs/operations/scenario-contract.md`, `docs/operations/k03-memory-smoke.md`, `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`), and `.agents/skills/repo-review/SKILL.md`, `docs/agents/factory.md`, `docs/engineering/startup-budgets.md`, `scripts/review-reading.py` and `scripts/tests/test_review_reading.py`, which this plan neither changes nor cites by line. So every line citation of any other file holds at both commits. 3A cites the files of pull request 957 at `f9df0df1`, as their record. Plan branch `claude/946-plan`. "Smoke plan" means `items/946/plan-k03-memory-smoke.md` revision 2 at `45158c17352d8a9a59a6047567c801565f30a163` on this branch. "K02 plan" means `items/922/plan-k02-run.md` revision 5 on branch `claude/922-plan`, whose structure this plan copies; this plan reuses its routes by citation, with K03 in place of K02 where it says so, and changes nothing for K02 except where section 2 lists a K02 line.

The C1 placeholders. `<C1>` is the subject memory limit of C1 in MiB that the control action of 3G.4 records: exactly one of the decimal integers 240, 224, 208 and 192. `<C1B>` is `<C1>` times 1048576, as a decimal integer: 251658240, 234881024, 218103808 or 201326592 respectively. Each pull request from `k03-run-scenario` on writes the recorded value wherever this plan writes `<C1>` or `<C1B>`, and the expressions `<C1>-1`, `<C1>+1`, `<C1B>-1` and `<C1B>+1` as their decimal results; no other text changes. A pull request built before that control action exists stops (section 13).

## 1. Goal and authority

Goal. After the six pull requests merge and mutation acceptance passes, a `Rehearsal K03` run passes on a `main` commit, and one dispatch of `.github/workflows/scenario.yml` with scenario `K03` on that commit runs five repeats of each configuration. In each repeat a subject and a witness consume the `k03-consumer` load as one group, each processing one message at a time with a 200 ms delay. The subject's memory limit is the configuration's; the witness keeps the chart's resources ([#911 decision 7680251244](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680251244) point 4). A subject that the kernel kills for memory ends with ADR-022 Amendment 3's "OOM ending", and the witness takes over its partitions. The verifier's `k03` key reports what the issue asks: "with a backlog and slow processing, is a consumer OOM-killed before any client error, and how much memory sits outside the GC heap?"

What exists on `main` (merged by the smoke plan's pull requests 947, 950 and 954): K03 in the loader (one key per configuration, `resource_interval_ms`), the worker's K03 registration fields and memory resource rows, the chart value `consumer_memory_limit_mib` for a K03 `consumer-subject` (`charts/parchwell/values.schema.json` rule, docs/operations/chart-contract.md line 165), `Phase.values` and `Phase.render` passing `subject_memory_limit_mib` (`infra/scripts/phase/phase.py` lines 700 to 745), K03 in `CONSUMER_SCENARIOS` (line 41) and `REHEARSAL_GATED` (line 1845), the memory smoke, its workflow and its rehearsal.

Pull request 957 (`k03-run-member`, merged 2026-12-20 as `f76cb767`) added the subject memory limit per configuration and the 20 per second load: `scenarios/K03/scenario.yaml` lines 36 to 41 hold `subject_memory_limit_mib` 4096 in C0 and 256 in C1, the reader pins them as `K03C0SubjectMemoryLimitMib` and `K03C1SubjectMemoryLimitMib` (`src/Parchwell.Scenarios/Loading/ConsumerProcessingDefinitionReader.cs` lines 37 and 38), and `scenarios/profiles/k03-consumer.yaml` is 3A.2's profile.

What does not exist yet:
- C1 below 256 MiB. The C1 value 256 on `main` is the one decision 7894102036 replaces (3B.0).
- A smoke at limits below 256 MiB: `infra/scripts/phase/k03_memory_smoke.py` line 41 pins the trial limits `{1: 4096, 2: 1024, 3: 512, 4: 256}`.
- `phase.py` `SCENARIOS["K03"]` is `{"C0": "C0"}`, so phase C1 cannot be prepared. `scenario.yml`, `check-offline.sh` (line 82), `archive.py` (lines 312, 2412 and 2421) and `archive_pack.py` (line 40) do not admit K03.
- The verifier rejects K03 at every gate: `ConsumerPlanValidation.IsConsumerScenario` (`src/Parchwell.Verifier/Common/Consumer/ConsumerVerificationPlan.cs` line 74), `PhaseWireCodec.MatchesPhaseConfiguration` (`src/Parchwell.Verifier/Common/Phase/PhaseWireCodec.cs` line 350), `VerifierHostOptionsValidator` (line 53), `ScenarioConsumerVerificationPlanSource` (line 26), and no `Content` line packages `scenarios/K03/scenario.yaml` for the verifier. A K03 registration fails the closed shape (`ConsumerArtifactCodec.cs` lines 17 to 20), and a K03 `resource` or `consumer_error` row fails the row-kind switch (lines 61 to 102; `ConsumerArtifactReader.cs` lines 24 to 26).
- Nothing reads the OOM ending. A subject without its completion receipt fails the end check (`ConsumerJudgement.cs` line 85, `kills==0&&member.Completion is not null`). No workflow value tells the verifier what the pod evidence shows.
- An OOM-killed subject leaves no native-monitoring index, which the archive records as a gap; only a C10, C01 or C04 subject that ended at its kill-intent row has the expected-absence rule (`archive.py` `configured_self_kill`, lines 1385 to 1412; validation at line 726). That a kernel OOM kill leaves the index absent is inference from that rule's C01 case, where the process also ends by SIGKILL.
- A `Rehearsal K03` rehearses the memory smoke, not the scenario (`infra/scripts/phase/rehearsal.py` lines 36 to 38 and 923 to 925).

The smoke result. Read by this session on 2026-12-20 from run [50638086005](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/50638086005) (concluded `success`, head `fa3178590beee3aa671ad6d091fb5b4786186f30`), artifact `k03-memory-smoke-50638086005-1` (id 17374430110, SHA-256 `fec88f18fbac4d6bc30b0ef1d6df8dfc2845b5169d56b68528abd4466a1f4762`, which equals the digest GitHub lists), file `k03-memory-smoke.json`, through `gh api .../actions/artifacts/17374430110/zip`, by script. Synthetic load; one smoke, not a result. [Control action 7889737369](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/946#issuecomment-7889737369) tabulates it (evidence, not authority); every value below was read from the artifact by `items/946/k03-run-estimates.py` on this branch.

| Trial | Subject limit (MiB) | Subject ending | Processed (subject / witness) | Rows per second from load start (subject) | Subject `memory_current` max (MiB) | Subject `gc_committed_bytes` max (MiB) |
|---|---|---|---|---|---|---|
| 1 | 4096 | exit 0 | 2202 / 2207 | 4.803 | 321.9 | 190.4 |
| 2 | 1024 | exit 0 | 2243 / 2251 | 4.790 | 323.1 | 204.0 |
| 3 | 512 | exit 0 | 2235 / 2237 | 4.792 | 256.9 | 135.0 |
| 4 | 256 | exit 137, `OOMKilled` | 1083 / 2248 | 4.776 | 241.5 | 127.1 |

The gap the control action left open: about 2200 processed rows per member against 7200 load attempts. Explained from the artifact: every member processed between 4.776 and 4.803 messages per second, counted from the load generator's start to the member's last resource row, which is the serial limit of a 200 ms delay (one message at a time, `ConsumerProcessingWorker.cs` awaits each message's processing in the consume loop). Each member was offered about 3600 messages in 240 s, so about 1350 to 1400 remained unprocessed (3600 less each member's processed rows in trials 1 to 3; estimate, assuming an even split of the partitions) when its 480 s window ended. In a scenario repeat that leaves the committed frontier short, so the repeat would be incomplete with `consumer_commit_frontier_short` and decide nothing (ADR-022 "Completion"). The smoke's load is therefore not usable for the scenario as it is (section 3A.2 and Q2).

The confirmation smoke result. Read by this session on 2026-12-20 from run [50668005092](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/50668005092) (`k03-memory-smoke.yml`, `confirm_memory_smoke` true, concluded `success`, head `55d1e6d19c0f614f4561669881ab3c18c89b8dc1`, jobs `smoke` 19:32:49Z to 20:22:08Z and `stop` 20:22:12Z to 20:23:04Z), artifact `k03-memory-smoke-50668005092-1` (id 17385986733, SHA-256 `83f1e140b9d3627db482d2e38ff55535be710b68083531c0bdb76ddf37c9d5bc`, which equals the digest GitHub lists), file `k03-memory-smoke.json` (`source_commit` `55d1e6d1`), through `gh api .../actions/artifacts/17385986733/zip`, by `items/946/k03-run-estimates.py` with both artifacts. Synthetic load; one smoke, not a result. [Handoff 7894088905](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/946#issuecomment-7894088905) tabulates it (evidence, not authority).

| Trial | Subject limit (MiB) | Subject ending | Processed (subject / witness) | Subject `memory_current` max (MiB) | Subject `memory_peak` max (MiB) | Subject `gc_committed_bytes` max (MiB) |
|---|---|---|---|---|---|---|
| 1 | 4096 | exit 0, `Completed` | 900 / 900 | 306.7 | 312.3 | 157.0 |
| 2 | 1024 | exit 0, `Completed` | 900 / 900 | 315.8 | 317.8 | 160.7 |
| 3 | 512 | exit 0, `Completed` | 900 / 900 | 282.0 | 283.9 | 140.9 |
| 4 | 256 | exit 0, `Completed` | 900 / 900 | 244.7 | 246.8 | 118.7 |

Every trial was `observed`, every load generator `complete`, every witness ended `Completed` with its receipt, no member recorded a consumer error row, and every trial processed 1800 rows in all. So the new load drained (D3's drain half holds), but the 256 MiB subject survived with a `memory.peak` of 246.8 MiB, 9.2 MiB under its limit, and the continue condition of 3F failed on trial 4 alone. Under the old load the same limit killed the subject at a last sampled `memory_current` of 241.5 MiB and a `memory.peak` of 242.2 MiB (run 50638086005, trial 4).

The basis of the candidate limits (3G.1), printed by the estimates script from both artifacts (estimates and inference where labelled; not measurements of the candidates):
- The measured peaks. A 256 MiB subject's largest `memory.peak` was 242.2 MiB (killed, old load) and 246.8 MiB (survived, new load). A lower limit lowered the largest `memory_current` in both runs: under the new load, 306.7 MiB at 4096 MiB, 282.0 at 512 and 244.7 at 256. That the kernel reclaims page cache at a lower limit is inference from P1 (the cgroup counts page cache, lines 1303 to 1312); the smoke records no split of `memory.current`. So a candidate below 246.8 MiB is not certain to kill: whether it does is what 3G measures. Every candidate, 240, 224, 208 and 192, is below both measured 256 MiB peaks.
- The start-up footprint. Every member's first resource row, written before its `Subscribe`, held a `memory_current` of 49.8 to 51.4 MiB in both runs. The lowest candidate, 192 MiB, is 3.7 times the largest of these. That no candidate kills the subject before it consumes is inference from that margin; 3G.2 detects it if it happens.
- The GC floor. The .NET GC's heap hard limit is "the maximum commit size, in bytes, for the GC heap and GC bookkeeping", and in a container it defaults to "either 20 MB or the heap hard limit percent of the container limit, whichever is larger", with that percent 75 (P3). The largest `gc_committed_bytes` of a 256 MiB subject was 127.1 MiB (old load) and 118.7 MiB (new load); 127.1 MiB is the GC floor this plan uses. Limits whose 75 percent exceeds it start at 169.4 MiB. The candidates' defaults are 180, 168, 156 and 144 MiB, from 52.9 down to 16.9 MiB above the floor. What the runtime does when the committed size reaches the hard limit is not stated by P3; a managed out-of-memory exit there is inference, and 3G.2 counts any such ending as not a backlog kill. `gc_committed_bytes` is `TotalCommittedBytes` (P2), and whether it equals the commit size the hard limit bounds is not stated by either page (inference).

Measured scenario timing. K02's scenario run [50249211496](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/50249211496) (2026-12-18), pods artifacts 17210601153 (C0) and 17216083892 (C1), read by script: the load generator container started 25 to 35 s after the subject container in C0 and 27 to 38 s after it in C1 (container `startedAt`); consecutive repeats started 507 to 526 s apart; repeat 5 started 2035 s (C0) and 2064 s (C1) after repeat 1. The run took 3 h 07 min from start to end (`run_started_at` 07:34:21Z, `updated_at` 10:41:11Z).

Authority, in creation order (catch-up of #946 with parent #911 on 2026-12-20: `python3 scripts/issue-context.py catchup --issue 946 --role planning`, `complete` true, 41 comments listed, 9 on #911 and 32 on #946; `python3 scripts/decision-log.py --issue 946 --issue 911`, exit 0):
- The issue body of #946 (updated 2026-12-20T15:52:35Z), as the smoke plan section 1 quotes it: split entry 3 of #911; C1 a lower subject memory limit chosen from a smoke; the witness on the baseline; the rehearsal's limits stated; the C5 sizing, acceptance and full-suite runs budgeted; the memory statistics from a primary source; the `Repeat timeline:` field; each Azure dispatch waits for a passing rehearsal of its commit (#736); "The expected outcome, hypotheses, decision rules, verdict, every dispatch not already decided, spend and every protected-path merge are Hari's."
- [#946 decision 7882658832](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/946#issuecomment-7882658832), adopting nine #911 decisions as written there. For this plan: [7680251244](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680251244) points 4 and 5; [7680406943](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680406943) point 1 (two configurations per dispatch) and point 2 (untested parts published as not tested); [7680537128](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680537128) point 3 (K03's untested list); [7680682399](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680682399) (the `ready-for-agent` label on #911, by `haripraghash` at 2026-12-13T21:26:06Z, is the item approval for every child; plans approved by Hari or the control session; Claude Code implements); [7680779863](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680779863) point 4 (the rehearsal runs `containers[0]` as a local process).
- [#946 approval 7883126091](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/946#issuecomment-7883126091) of the smoke plan revision 2, thumbs-up from `haripraghash` at 2026-12-20T08:09:47Z (catch-up confirmation). Its Q1: "the smoke plan first, then a separate K03-consumer scenario plan"; this is that plan. Its Q4 recorded the six extra memory values; its Q5 accepted D1 to D4 for the smoke.
- [#946 decision 7884381404](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/946#issuecomment-7884381404): one more review round on pull request 947; nothing for this plan.
- [#946 approval 7891030128](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/946#issuecomment-7891030128) of this plan's revision 2, thumbs-up from `haripraghash` (decision log). Its answers stand except where the next decision replaces them: Q1 (C1 256 MiB, replaced), Q2 (the load), Q3 (A) (the confirmation smoke, run), Q4 (A) (the phase budget), Q5 (the expected outcome of 3B.1, which this revision changes only at C1 and H1, for Hari's approval again), Q6 (D3, D4 and D5 accepted), Q7 (the runs), Q8 (the mutation route); its point 1 (Fixes A and B and the `apply in implementation` P2s).
- [#946 decision 7894102036](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/946#issuecomment-7894102036), "Plan a lower limit", answering handoff 7894088905 with its option 1: the load of approval 7891030128 Q2 stays; C1 is chosen below 256 MiB from a new smoke under that load; the revision states the candidate limits with their basis in the measured peaks of run 50668005092 and the GC floor, how a kill before the subject consumes is told apart from a backlog kill, the new smoke's continue condition, and the runs with their caps; "The handoff's example candidates, 224 and 192 MiB, are examples, not decided"; it approves no plan, run or spend.
- No `## Control action` on #946 or #911 carries an `Engineering choice`, `Check cap extension` or `Plan approval` line (checked by script over every control action body on #946, including 7891274848, 7892279540, 7892838178 and 7894104517).
- docs/adr/ADR-022.md: the decision (lines 16 to 62, "Completion", "Invalid run", "Stop and observation boundary"), Amendment 1 ("Consumer errors", "Invalid run", lines 64 to 105) and Amendment 3 (lines 148 to 181: "Subject resources", "Resource rows", "Load", "OOM ending", "Configuration fidelity", "Invalid run", and the consequences "The memory outside the GC heap is the difference between `memory.current` and the GC's heap size, as the item plan defines it" and "Whether the rehearsal runner can apply CPU or memory limits ... is not checked. Each item plan states how its rehearsal covers these paths"). docs/blueprint.md section 12, the K03 row (line 735) and the K03 note (line 750).

Evidence, not authority: handoff 7894088905 (the confirmation smoke's table and the three options); control actions 7892279540 and 7892838178 (one rehearsal, run 50664138012, and the confirmation smoke dispatched under approval 7891030128, each within its cap); control action 7889737369 (the smoke table, and "Next: the K03-consumer scenario plan, which chooses C1 and the load. The C1 value is Hari's decision"); [control action 7889741192](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/946#issuecomment-7889741192) ("The plan carries the choice of C1 and the load to Hari as open questions"); the research catalogue rows K-16 to K-19 (`docs/research/kubernetes-kafka-clients.md` lines 41 to 44); the K02 plan; the smoke plan; the published K02 result `results/K02/2026-12-18.md`; the published A01 result `results/A01/2026-10-25.md`.

Approval route. This plan is reserved to Hari (docs/agents/factory-control.md "Plan approval", reserved items 2, 4 and 9): it adds `scenarios/K03/expected.yaml`, changes `scenarios/`, `src/Parchwell.Verifier/`, `.github/workflows/scenario.yml` and mutation files, and names runs of `scenario.yml` and `k03-memory-smoke.yml`, whose jobs use the `parchwell-scenarios` environment. It is a revision of a plan Hari approved, and it changes a gate, a scientific text and the scope. An approval of this plan names such runs, so it needs Hari's thumbs-up (docs/agents/factory.md "Item lifecycle" step 3). Each pull request touches a protected path, so Hari merges each.

## 1a. Plan template

```
Item: K03 native memory and pod limits, consumer half (K03-consumer)
Hypothesis: 3B.1, for Hari's decision (Q5): H1 the subject is OOM-killed at the C1 limit and not at C0; H2 the subject records no consumer error before it is killed. Recorded only: memory outside the GC heap, memory.peak and memory.events counts, GC settings, witness errors, takeover reprocessing.
Decision rules: 3B.1, written into scenarios/K03/expected.yaml.
Configurations: C0 subject memory limit 4096 MiB (the chart's); C1 subject memory limit <C1> MiB, one of 240, 224, 208 and 192, selected by the limit smoke (3G); witness 4096 MiB in both; CPU 1500 millicores for every member; no Kafka setting differs.
Fault injected: none; the subject's memory limit and the backlog are the condition.
Measures: counts and the k03 key (3D.3).
Repeats: 5 per configuration.
Repeat timeline: below.
Harness changes needed: the subject limit in the scenario and loader, the load (3A, merged); the limit smoke's candidates (3G.1); C1 in the scenario and loader (3B.0); the expected outcome (3B); workflow admission, the subject limit at render, eviction, the OOM values for the verifier, a K03 phase budget, archive admission and the OOM index absence (3C); verifier admission, the OOM ending, limits fidelity and the k03 key (3D); the scenario rehearsal (3E).
Enforced checks: (1) the loader's K03 entry gains one literal key (3A.3, merged), whose C1 literal becomes <C1> (3B.0); (2) the verifier's K03 ending rule, reason consumer_stop_invalid (3D.2 R3); (3) the verifier's K03 limits fidelity, reason consumer_configuration_mismatch (3D.2 R4); (4) the verifier's K03 block shape (3D.3); (5) the verifier options rule for the two OOM values (3D.1); (6) the chart schema rule for the two OOM values (3C.4); (7) the archive's expected absence of an OOM-killed subject's native-monitoring index (3C.6). Each extends an existing closed check; no new verifier reason. The limit smoke's continue condition and C1 selection (3G.3) are rule text the control session applies, not code.
Expected outcome file: scenarios/K03/expected.yaml (approved with this plan; content for Hari's decision, Q5)
```

Repeat timeline. Bounds are configured caps, not measurements, cited at the base commit; times are from the subject's apply unless stated. A K03 repeat takes the plain two-member path of `ConsumerRepeats.repeat` (`consumer_repeat.py` lines 507 to 609): K03 is in none of `STOP_SCENARIOS` (line 69), `OVERLAP_SCENARIOS` (line 72), `SUCCESSOR_SCENARIOS` (line 84), `INSTANCE_SCENARIOS` (line 87), `PAUSE_SCENARIOS` (line 121) or `ZOMBIE_SCENARIOS` (line 38), and this plan adds it to none.
- S1, S2: render (120 s, `RENDER_SECONDS`, line 109) and apply (60 s, `APPLY_SECONDS`, line 110) the subject, with `subject_memory_limit_mib` <C1> in C1 and none in C0 (3C.3), then the witness. Each member's 480000 ms window (3A.1, unchanged) starts at its own `Subscribe` (ADR-022 "Stop and observation boundary").
- S3: readiness polls every 5 s, capped at 300 s from the witness apply (lines 46 and 47). In the smoke, readiness took 11 to 16 s (artifact above, `readiness.elapsed_seconds`, trials 1 to 4).
- S4: the start line (Job deadline 150 s, `START_LINE_DEADLINE_SECONDS`, line 113).
- S5: the load generator offers 20 messages per second for 90 s, 1800 messages of 300000 bytes (3A.2), Job deadline 1140 s (line 114). In K02's run the load started 25 to 38 s after the subject container (section 1).
- Drain. Each member processes about 4.776 messages per second (the first smoke's slowest member, section 1; in the confirmation smoke every member processed its 900 rows, so the drain held at every limit). C0: each member's share of about 900 is processed by about 223 s after its start. C1: whatever <C1> is, the subject's queue of `queued.max.messages.kbytes` 65536 (S6; `BaselineSettingsCatalog.cs` line 159) is estimated full from about 43 s to about 142 s after the load starts. If it is killed, its partitions pass to the witness after `session.timeout.ms` 30000 (line 149), while the witness still processes its own backlog. Even if the subject processed nothing, the witness alone processes 1800 messages by about 412 s after its start, 68 s before its 480 s window ends. With C1's largest lead of 38 s it is about 415 s (estimate, same script and basis). All estimates computed by `items/946/k03-run-estimates.py` on 2026-12-20 from the smoke artifact, the profile values, an even split of the 32 partitions and the 35 s lead; not measurements (D3).
- S6, S7: wait for each member's Job (the remaining of `MEMBER_DEADLINE_SECONDS` 1800 s from its apply plus `WAIT_MARGIN_SECONDS` 90 s, lines 112 and 64), collect (210 s, line 65), then the eviction read (3C.3). A subject killed for memory ends its Job as failed (`backoffLimit: 0`, `restartPolicy: Never`, `charts/parchwell/templates/_consumer.tpl` lines 33 and 45); `finish_member` records outcome `failed`, which is not `unknown`, so the repeat goes on to the witness and to verify as after C01's self-kill (lines 1388 to 1415). The witness ends at its window end with its completion receipt.
- S8: verify (Job deadline 750 s, line 115), completion deadline 30000 ms. The verify Job gets the two OOM values (3C.4). With a member evicted, verify is not attempted (3C.3).
- Configured worst case of one repeat: `worst_case_seconds('K03')` takes the plain branch of `consumer_repeat.py` lines 165 to 270, which gives C01's 5042 s (docs/operations/consumer-workflow.md line 67). The member window does not enter it: each member's wait is bounded by `MEMBER_DEADLINE_SECONDS`, which covers 300 s of readiness, the 480 s window and the worker's 120 s watchdog margin. WHEN the computed value differs from `worst_case_seconds('C01')`, THEN the implementer stops (section 13).
- Phase budget. A repeat starts only while at least the reserve remains of the phase budget (`run`, lines 365 to 382): with the default 7200 s and 5100 s, only while at most 2100 s of the phase have passed. K02's repeat 5 started 2035 s (C0) and 2064 s (C1) after repeat 1, so 36 s from being skipped as `orchestration_deadline`; five counted repeats are required for any verdict. K03's repeats have K02's shape and window. Under Q4 (A) K03 gets a phase budget of 7500 s with the default reserve of 5100 s, so a repeat starts while at most 2400 s have passed (3C.3).

## 2. Scope

An ordered set of six pull requests under docs/agents/factory.md "Item lifecycle" step 3 "Split by scope". Each merges green on its own and is built only after the one before it has merged. Merge order: `k03-run-member` (merged as pull request 957), `k03-run-limits`, `k03-run-scenario`, `k03-run-workflow`, `k03-run-verifier`, `k03-run-rehearsal`, as for K02, because the rehearsal runs the verifier. The confirmation smoke of 3F ran after `k03-run-member` merged and failed its continue condition. The limit smoke of 3G runs after `k03-run-limits` merges, and `k03-run-scenario` is built only after the control action of 3G.4 records `<C1>`. Each touches a protected path, so Hari merges each.

### 2.1 Pull request 1: `k03-run-member` (merged as pull request 957)

Its record, as approved in revision 2. It is not built again.

1. `scenarios/K03/scenario.yaml` (3A.1 byte for byte) and `scenarios/profiles/k03-consumer.yaml` (3A.2 byte for byte).
2. `src/Parchwell.Scenarios/Loading/ConsumerProcessingDefinitionReader.cs` and `src/Parchwell.Scenarios/Contracts/ScenarioContracts.cs` (3A.3).
3. Tests: `tests/Parchwell.Scenarios.Tests/K03ConsumerProcessingDefinitionTests.cs` (3A.3 cases; existing cases under section 5's fixture rule).
4. `docs/operations/scenario-contract.md` "Consumer processing declarations" (3A.4) and `docs/operations/k03-memory-smoke.md` lines 22 and 66 (3A.4).
5. `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`, only by what `renew` writes (3A.5).

### 2.1a Pull request 1a: `k03-run-limits`

1. `infra/scripts/phase/k03_memory_smoke.py`: the `LIMITS` constant (line 41) and the comment above it (line 40), only as 3G.1 sets.
2. Tests: `infra/scripts/phase/tests/test_k03_memory_smoke.py` (`LIMITS`, line 45, and every assertion that pins the old trial limits, under section 5's fixture rule; 6.1a) and `infra/scripts/phase/tests/test_rehearsal.py` (the limits assertion at line 511 only).
3. `docs/operations/k03-memory-smoke.md` (3G.1).

### 2.2 Pull request 2: `k03-run-scenario`

1. `scenarios/K03/expected.yaml` (new, protected; 3B.1 byte for byte with `<C1>` filled, as Hari's approval fixes it; compared by A2).
1a. C1 (3B.0): `scenarios/K03/scenario.yaml` (line 41 only), `src/Parchwell.Scenarios/Loading/ConsumerProcessingDefinitionReader.cs` (line 38 only), `tests/Parchwell.Scenarios.Tests/K03ConsumerProcessingDefinitionTests.cs` (the C1 literals of lines 13, 15, 27, 64, 65, 68 to 71, 74 and 103 only) and `docs/operations/scenario-contract.md` (lines 195 and 209, the C1 value only).
2. `tests/Parchwell.Scenarios.Tests/K03ConsumerProcessingDefinitionTests.cs`: one test pinning the SHA-256 of `expected.yaml`, as the K02 test does.
3. `docs/operations/consumer-workflow.md` line 1: one sentence appended: "K03 has its scenario and expected outcome; its workflow admission, verifier and rehearsal come with pull requests 3 to 5 of plan k03-run."
4. `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`, only by what `renew` writes, if A3 reports shared inputs (3A.5). It will: 1a changes `src/Parchwell.Scenarios/` and `scenarios/K03/scenario.yaml`.

### 2.3 Pull request 3: `k03-run-workflow`

1. `.github/workflows/scenario.yml` (protected; AGENTS.md hard safety rule 8), only at the places 3C.1 gives; and `.github/workflows/k03-memory-smoke.yml`, only the three step names of 3C.1.
2. `infra/scripts/lifecycle/check-offline.sh` (the pinned options list, line 82).
3. `infra/scripts/phase/phase.py`: `SCENARIOS` (line 39: `"K03": {"C0": "C0", "C1": "C1"}`), and `Phase.values` and one new method for the two OOM values (3C.4). Nothing else.
4. `infra/scripts/phase/consumer_repeat.py` (3C.3, and K03 in the docstring at line 1 and the `__main__` print).
5. `charts/parchwell/templates/jobs.yaml`, `charts/parchwell/values.schema.json` and `charts/parchwell/tests/test_consumer_chart.py` (3C.4).
6. `infra/scripts/phase/archive.py` and `infra/scripts/phase/archive_pack.py` (3C.5, 3C.6).
7. `infra/scripts/phase/rehearsal.py`: `Rehearsal.phases` only (3C.7).
8. Tests: `infra/scripts/phase/tests/test_consumer_repeat.py` (a K03 test class and the cases of 6.3), `test_phase.py`, `test_workflow.py`, `test_rehearsal.py` (the case of 6.3 W8), `test_archive_consumer.py`, `test_archive_config.py`, `test_archive_pack.py`, `test_k03_memory_smoke.py`, and any test that pins a list this pull request extends, under the fixture rule; `infra/scripts/tests/test_k03_memory_smoke_workflow.py` only where it pins the three step names.
9. `docs/operations/consumer-workflow.md` (K03 in each scenario list; one bullet under "Order of one repeat" for the subject limit, the eviction read and the OOM values; a "K03 budget" bullet), `docs/operations/archive-smoke.md` (one K03 sentence in the K02 paragraph's form), `docs/operations/chart-contract.md` (the two verify values) and `docs/operations/rehearsal.md` (one sentence: "From pull request 3 of plan k03-run, `scenario.yml` offers K03 and the existing K03 gate applies to it; until pull request 5 merges, a `Rehearsal K03` run rehearses the memory smoke, phase C0 only, not the scenario.").

### 2.4 Pull request 4: `k03-run-verifier`

1. `src/Parchwell.Verifier/Common/Consumer/`: `ConsumerVerificationPlan.cs`, `ScenarioConsumerVerificationPlanSource.cs`, `ConsumerArtifactCodec.cs`, `ConsumerArtifactReader.cs`, `ConsumerArtifacts.cs` (3D.1, 3D.2).
2. `src/Parchwell.Verifier/VerifierHostOptions.cs` and `src/Parchwell.Verifier/VerifierHostOptionsValidator.cs` (3D.1).
3. `src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/ConsumerJudgement.cs` (the ending rule and two hook calls, as K02's at lines 67 and 150) and one new file `src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/K03Judgement.cs` (3D.2, 3D.3).
4. `src/Parchwell.Verifier/Judge/ConsumerPhaseEvidence.cs` (3D.3, placed after every existing byte of the K02 members); `src/Parchwell.Verifier/Common/Phase/PhaseWireCodec.cs` (line 350).
5. `src/Parchwell.Verifier/Parchwell.Verifier.csproj`: one `Content` line for `scenarios/K03/scenario.yaml` and one for `scenarios/profiles/k03-consumer.yaml`, in the form of lines 37 and 40.
6. Tests under `tests/Parchwell.Verifier.Tests/`: new files `Consumer/K03ArtifactCodecTests.cs` and `Consumer/K03JudgementTests.cs`; K03 cases in `Consumer/PhaseWireConsumerTests.cs`, `Consumer/HostOptionsTests.cs`, `Consumer/ScenarioRebalanceVerificationPlanSourceTests.cs`, `Judge/ConsumerPhaseJudgeTests.cs`, `Host/ConsumerJudgeOptionsTests.cs`.
7. `docs/operations/verifier-contract.md` (3D.4).
8. Mutation files, only as 3D.5 sets, each with a `change` entry: `tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py` (`TARGETS`, and the cohort pins of 3D.5 M1a; nothing else); `test_c5_cohort_source_pins.py` (one `NATIVE_INVENTORIES` pair); `stryker-c5-config.json` (the end of the `mutate` list); `.github/workflows/verifier-c5-mutation.yml` (one matrix row); `test_c5_workflow.py` (the expected job names, the shard count 76 to 77, the target tables and the two cohort hashes, only as M1 and M1a change them); `infra/scripts/phase/tests/test_workflow.py` (`B10AbruptWorkflowTests.BASE_WORKFLOWS`: the SHA-256 of `verifier-c5-mutation.yml` at the head of `k03-run-verifier`, and `, and the K03 mutation target of issue #946` appended to the list sentence of the comment above the class; nothing else); `c5-sizing-rows.json` (added at `K03_S`, removed in the next commit); `tests/Parchwell.Verifier.Tests/Mutation/layout/946_k03_pertest_qualification.py` (new); `c5_runtime.py` and `test_c5_runtime.py` (the K03 rule and its tests); `c5-runtime-qualification.json` (M6 and `renew`); `scripts/run-mutation-tests.py` (`SLOW_FIRST` gains the new checker test classes, and nothing else); `docs/operations/verifier-mutation.md` (one section, "K03 measurement of the consumer targets", after "K02 measurement of the consumer targets", and the counts "36 verifier targets" to "37 verifier targets" and each "76" to "77" on lines 37 and 40, and nothing else on those lines); `docs/operations/verifier-c5-sizing.md` ("Current campaign" names the K03 campaign; the K02 paragraph moves under "Earlier consumer-verifier sizing runs").

### 2.5 Pull request 5: `k03-run-rehearsal`

1. `infra/scripts/phase/rehearsal.py` (3E.2).
2. `infra/scripts/phase/tests/test_rehearsal.py` (3E.2; the smoke rehearsal tests replaced under section 5's fixture rule; `test_h1_no_smoke_path_remains` as 3E.2 sets).
3. `docs/operations/rehearsal.md` and `docs/operations/k03-memory-smoke.md` (3E.3).

`.github/workflows/scenario-rehearsal.yml` and `REHEARSAL_GATED` do not change: both already hold K03 (`scenario-rehearsal.yml` options; `phase.py` line 1845).

Paths that must not change in any of the six: `infra/persistent/`, `infra/ephemeral/`, `infra/cluster/`, `results/`, every `expected.yaml` other than `scenarios/K03/expected.yaml`, every `scenario.yaml` other than `scenarios/K03/scenario.yaml`, every profile other than `scenarios/profiles/k03-consumer.yaml`, `src/Parchwell.Kafka/` (no Kafka setting changes), `src/Parchwell.Enrichment/` and `src/Parchwell.LoadGen/` (the member and the load generator already admit K03 C0 and C1 and write every row the verifier reads), `infra/scripts/phase/k02_cpu_smoke.py`, `infra/scripts/phase/k03_memory_smoke.py` (except in `k03-run-limits`), every workflow under `.github/workflows/` other than `scenario.yml` and `k03-memory-smoke.yml` (in `k03-run-workflow`) and `verifier-c5-mutation.yml` (in `k03-run-verifier`), `docs/adr/`, `docs/blueprint.md`, `AGENTS.md` and `CLAUDE.md`. `src/Parchwell.Scenarios/` changes only in `k03-run-member` and `k03-run-scenario`; `src/Parchwell.Verifier*/` only in `k03-run-verifier`; `charts/` only in `k03-run-workflow`; `infra/scripts/phase/rehearsal.py` only in `k03-run-workflow` (2.3 item 7) and `k03-run-rehearsal`.

## 3. External contracts

### 3A. `k03-run-member` (merged as pull request 957)

The record of revision 2, as built. Its C1 value 256 is replaced by `k03-run-scenario` (3B.0); nothing else in it changes.

#### 3A.1 Exact content of `scenarios/K03/scenario.yaml`

Lines 1 to 35 of the file at the base commit stay byte for byte, the window included (`window_ms: 480000`, line 33, unchanged). The configuration entries (lines 36 to 39) become (C1's value is Q1):

```yaml
    C0:
      resource_interval_ms: 1000
      subject_memory_limit_mib: 4096
    C1:
      resource_interval_ms: 1000
      subject_memory_limit_mib: 256
```

The file ends with one LF after the last line. Why these values:
- C0 4096 is the chart's limit (`_consumer.tpl` line 71, `4Gi`), so C0's subject has the witness's resources. The workflow renders C0 with no limit value, so the chart's resources stay byte-equal to today's; the value in the file is what the verifier checks (3D.2 R4).
- C1 256 (Q1): the one smoke limit at which the subject was OOM-killed, with no consumer error row (section 1). At 512 MiB it completed with a peak of 259 MiB.
- The window stays 480000 ms. Under the load of 3A.2 both configurations drain inside it (Repeat timeline, "Drain"), so the worst case, the phase budget's repeat length and the smoke's packaged window do not change.

#### 3A.2 Exact content of `scenarios/profiles/k03-consumer.yaml` (Q2 (A))

```yaml
schema_version: 1
id: k03-consumer
seed: 1403
tenants:
  - {id: tenant01, weight: 1}
documents_per_burst: 2000
payloads:
  uploaded:
    - {size_bytes: 300000, weight: 1}
  ocr-started:
    - {size_bytes: 300000, weight: 1}
  ocr-finished:
    - {size_bytes: 300000, weight: 1}
  classified:
    - {size_bytes: 300000, weight: 1}
  indexed:
    - {size_bytes: 300000, weight: 1}
stages:
  - {id: backlog20, offered_attempts_per_second: 20, duration_seconds: 90}
consumer:
  processing_delay_ms: 200
```

Why (Q2):
- The repeat must drain. A count of messages that the two members process at about 4.776 per second each, and that the witness alone processes after a kill, inside its window: 1800 messages, about 412 s for the witness alone (Repeat timeline). The smoke's 7200 messages need about 789 s in C0 and about 1542 s for the witness alone (estimates, same script and basis).
- The backlog must still fill the subject's queue. S6 also states that the queue size "may be overshot by fetch.message.max.bytes", so the queue can hold more than 64 MiB; the estimates below use 64 MiB. With one message per attempt and the five event kinds in a fixed cycle (`WorkloadGenerator.Enumerate`, `src/Parchwell.LoadGen/Run/Workload/WorkloadGenerator.cs` lines 129 to 150), every message is 300000 bytes. The subject is offered about 10 per second and processes about 4.776, so its backlog grows by about 1530 KiB per second, fills the 64 MiB queue about 43 s after the load starts, and keeps it full until about 142 s (estimate). In the smoke, the queue was estimated full from about 203 s, and the 256 MiB subject's last resource row was 226.8 s after the load started (estimate and read, same script).
- Event Hubs throughput: about 6.0 MB per second from one load generator (estimate from the profile values). The published A01 result ran the `saturation-ramp` profile, whose payload mix has a mean of 32319 bytes, at up to 1800 offered attempts per second against the same Premium namespace of one processing unit (`infra/ephemeral/eventhubs.tf` lines 8 and 9), with every attempt terminal and no positive throttle sample (`results/A01/2026-10-25.md` lines 3 and 17). That this load is also accepted is inference from that result (D4).
- Payload size: 300000 bytes is within the 900000-byte payloads the smoke already sent (smoke plan 3A.2). The seed and tenant are unchanged.
- Untested, as the K03 note already lists: "producer payload sizes and rates other than the one each plan sets" (docs/blueprint.md line 750).

#### 3A.3 Loader

`ConsumerProcessingDefinitionReader.ReadMemoryEntry` (lines 300 to 313):
- A K03 entry holds exactly two keys: `resource_interval_ms` (the plain integer 1000) and `subject_memory_limit_mib` (a plain integer). A missing or extra key, or a value of another type, is `consumer_processing_shape`; for `subject_memory_limit_mib`, a value other than 4096 in C0 or other than the C1 literal of 3A.1 in C1 is `consumer_processing_literal`, at the path `consumer_processing.configurations.<id>.subject_memory_limit_mib`. The literals are constants of the reader keyed by configuration ID, not read from the file (as `ReadCpuEntry`, lines 292 to 294).
- `ConsumerProcessingDefinition` (`ScenarioContracts.cs` lines 176 to 185) gains one `init` property: the subject memory limit in MiB per configuration ID, holding `{C0: 4096, C1: 256}` for K03 and empty for every other item. Its name and type are the implementer's; its doc comment cites ADR-022 Amendment 3 "Subject resources" and this plan.
- No new error code. The window literal stays `K03WindowMs` 480000 (line 22).

#### 3A.4 Documentation

`docs/operations/scenario-contract.md` "Consumer processing declarations": the field table gains `| subject_memory_limit_mib, K03, C0 | 4096 |` and `| subject_memory_limit_mib, K03, C1 | 256 |`; the K03 sentence after the table adds that the subject's memory limit is the configuration's and the witness keeps the chart's, citing ADR-022 Amendment 3 "Subject resources" and this plan; rule 6 "Entry shape" states K03's two keys.

`docs/operations/k03-memory-smoke.md`: line 22's profile description ends with " (the profile as of run 50638086005; from pull request 1 of plan k03-run the profile offers 20 attempts per second for 90 s with 300000-byte payloads)". Line 66's estimate sentence gains, at its end: " From pull request 1 of plan k03-run the profile offers about 6.0 MB per second (estimate, 2026-12-20, from the profile's configured values; not measured)." Nothing else in the file changes in this pull request.

#### 3A.5 Mutation runtime qualification

`k03-run-member` changes `src/Parchwell.Scenarios/` and `scenarios/profiles/k03-consumer.yaml` (shared mutation inputs, `c5_runtime.py` line 797 selects every `scenarios/profiles/*.yaml`) and no mutation target. After the cold review clears the pull request, the implementer runs A3. WHEN it reports only shared inputs, THEN it runs `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py renew --head HEAD_SHA --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json --basis "K03 subject limit and load (issue 946, items/946/plan-k03-run.md): shared inputs only; no consumer target changes."` and commits only what it writes, and A3 then reports `qualified`. WHEN A3 reports a target re-measurement, THEN the implementer stops (section 13). `k03-run-scenario` follows the same rule if A3 reports shared inputs. This is the K02 plan's 3A.5 route.

### 3B. `k03-run-scenario`

#### 3B.0 Setting C1

In each place below, the C1 value 256 becomes `<C1>`, and nothing else changes:
- `scenarios/K03/scenario.yaml` line 41: `      subject_memory_limit_mib: <C1>`.
- `ConsumerProcessingDefinitionReader.cs` line 38: `private const int K03C1SubjectMemoryLimitMib = <C1>;`.
- `K03ConsumerProcessingDefinitionTests.cs`: `subject_memory_limit_mib: 256` becomes `subject_memory_limit_mib: <C1>` in the constants `Both` (line 13) and `C1Entry` (line 15) and in the cases of lines 64, 65 and 74; `["C1"] = 256` (line 27) becomes `["C1"] = <C1>`; `"256"` (line 68) becomes `"<C1>"`; `256.5` (line 69) becomes `<C1>.5`; `255` (line 70) becomes `<C1>-1` and `257` (line 71) becomes `<C1>+1`; `` `256` `` in the documentation sentence of line 103 becomes `` `<C1>` ``. Each case keeps its fault: a C0 entry with C1's value (line 74), and C1 values one below and one above the literal (lines 70 and 71). This is section 5's fixture rule (a) and (b); the implementation notes list each.
- `docs/operations/scenario-contract.md`: line 195 becomes `` | `subject_memory_limit_mib`, K03, C1 | `<C1>` | ``, and in line 209 `` `4096` in C0 and `256` in C1 `` becomes `` `4096` in C0 and `<C1>` in C1 ``.

The loader's check is unchanged in form: C1 holds exactly the reader's constant (3A.3). The verifier's expected `memory_max` (3D.2 R4) and the workflow's render value (3C.3) follow from it.

#### 3B.1 Exact content of `scenarios/K03/expected.yaml` (Q5)

Hari decides this content (approval 7891030128 Q5; this revision's changes at C1 and H1 are Q11). The implementer commits the block below byte for byte, as it stands at the commit Hari's approval names, with each `<C1>` replaced by the decimal value the control action of 3G.4 records and nothing else changed, with LF line endings and the final newline the block ends with. It reads `counts` and the `k03` key of 3D.3.

```yaml
schema_version: 1
id: K03
subject: >-
  Kubernetes enforces a container's memory limit with an out-of-memory kill,
  reported with the reason OOMKilled. In a container with a memory limit, the
  .NET garbage collector's heap hard limit defaults to the larger of 20 MB
  and 75 percent of that limit. librdkafka keeps fetched messages in a consumer queue whose size,
  queued.max.messages.kbytes, defaults to 65536 kilobytes. The research
  catalogue infers that this queue is a native allocation outside the GC heap,
  so that the two together can exceed the container limit. K03-consumer asks,
  for a consumer with a backlog and slow processing: is it killed for memory
  before it records any client error, and how much of its memory is outside
  the GC heap?

assessment_rules:
  counted_repeats: complete_valid only
  repeats_per_configuration: 5
  replacements: 0
  evidence: >-
    The verifier consumer block of each repeat: status, counts and k03
    (docs/operations/verifier-contract.md). For the subject and the witness,
    k03 holds what the member's registration recorded at start (cgroup_v2,
    cpu_max, memory_max, server_gc and gc_total_available_memory_bytes); its
    ending, completion_receipt or oom_killed; its processed rows; its
    consumer_error rows over its whole record; and from its resource rows the
    largest memory_current, memory_peak, gc_committed_bytes,
    gc_heap_size_bytes and gc_total_memory_bytes, the memory.events counts of
    its last row, and outside_gc_bytes, memory_current minus
    gc_committed_bytes at the first row with the largest memory_current.
  subject_limit: >-
    The subject's memory limit is 4096 MiB in C0, the chart's limit, and <C1>
    MiB in C1. The witness keeps 4096 MiB in both. Every member has a CPU limit
    of 1500 millicores. A repeat in which a member's registration does not
    record cgroup v2, a cpu.max of 150000 100000 and the memory.max of its
    configured limit is invalid, and a repeat in which a member's pod was
    evicted is invalid (ADR-022 Amendment 3, "Invalid run"); the workflow
    records it with no verifier result, reason consumer_pod_evicted.
  oom_ending: >-
    A subject whose container the workflow's pod evidence shows terminated
    with reason OOMKilled ends with an OOM ending: it has no completion
    receipt, its rows up to the kill are evidence, and the witness takes over
    its partitions. A subject that ends without its completion receipt and
    without that pod evidence, or a witness whose pod evidence shows
    OOMKilled, makes the repeat invalid (ADR-022 Amendment 3).
  outside_gc_heap: >-
    outside_gc_bytes is memory_current, the cgroup's total memory use, minus
    gc_committed_bytes, the committed bytes of the managed heap. The cgroup
    counts page cache, kernel data structures and TCP socket buffers as well
    as process memory, so outside_gc_bytes is not librdkafka's memory alone.
  load: >-
    One load generator offers 20 messages per second for 90 s, 1800 messages
    of 300000 bytes each. Each member processes one message at a time with a
    200 ms delay.
  window_policy: >-
    The 480000 ms member window and the 30000 ms completion deadline are
    policy values, not measurements.

configurations:
  C1:
    H1_subject_oom_killed:
      question: >-
        Is the subject killed for memory at <C1> MiB under this backlog, when
        it is not at 4096 MiB?
      holds_when: >-
        All 5 repeats of C0 and of C1 counted; in each C0 repeat
        k03.subject.ending is completion_receipt, and in each C1 repeat
        k03.subject.ending is oom_killed and k03.subject.processed_rows is at
        least 1.
      contradicted_when: >-
        All 5 repeats of C1 counted, and in at least one C1 repeat
        k03.subject.ending is completion_receipt.
      otherwise: inconclusive
    H2_no_client_error_before_kill:
      question: >-
        Does the subject record no consumer error before it is killed?
      holds_when: >-
        H1 holds, and in each C1 repeat k03.subject.consumer_errors.rows is 0.
      contradicted_when: >-
        H1 holds, and in at least one C1 repeat k03.subject.consumer_errors.rows
        is at least 1.
      otherwise: not_tested
  both:
    outside_gc_heap:
      mode: recorded_only
      value: >-
        Per repeat and member, k03 memory: outside_gc_bytes,
        memory_current_max, gc_committed_bytes_max, gc_heap_size_bytes_max,
        gc_total_memory_bytes_max and memory_peak_max.
    memory_events:
      mode: recorded_only
      value: Per repeat and member, k03 memory.events_last.
    gc_settings:
      mode: recorded_only
      value: >-
        Per repeat and member, k03 server_gc and
        gc_total_available_memory_bytes.
    witness_errors:
      mode: recorded_only
      value: Per repeat, k03.witness.consumer_errors.
    committed_never_processed:
      mode: finding
      when: >-
        In at least one counted repeat, counts.committed_never_processed >= 1.
      text: >-
        A message was marked done without being processed. It is reported on
        its own line, with the partitions concerned, and does not change the
        verdict.
    processed_again:
      mode: recorded_only
      value: >-
        counts.processed_again per repeat; after an OOM ending the witness may
        process again messages the subject processed but had not committed.

verdict:
  confirmed_when: H1 holds and H2 holds.
  contradicted_when: H1 holds and H2 is contradicted.
  untestable_when: >-
    H1 is contradicted, because the subject was not killed at <C1> MiB under
    this load.
  no_verdict_when: >-
    fewer than 5 repeats of either configuration are counted, or H1 is
    inconclusive; the run is investigated, not published.
  smoke_run: never published as a result; it gives no verdict.
  separate_lines: >-
    The memory outside the GC heap, the memory.events counts, the GC
    settings, the witness's errors, the committed_never_processed finding and
    processed_again are published on their own lines and do not change the
    verdict.
  text_must_state:
    - The subject limits, the OOM ending, the outside-GC-heap definition, the load and the window policy in assessment_rules.
    - >-
      An OOM ending shows that the kernel killed the subject's container, not
      which allocation caused it. That librdkafka's queue is outside the GC
      heap is inference; outside_gc_bytes also counts page cache, kernel data
      structures and socket buffers.
    - >-
      Only 4096 and <C1> MiB are tested on the subject; every other memory
      limit is not tested (docs/blueprint.md section 12, K03 note). The
      witness keeps 4096 MiB.
    - >-
      The workload is synthetic, with 300000-byte payloads at one rate;
      other payload sizes and rates, and consumer prefetch settings other
      than the baseline, are not tested (docs/blueprint.md section 12, K03
      note).
    - >-
      The members run workstation GC with no GC setting; the GC heap hard
      limit and GC mode are tested by K03's later dispatches on the producer
      subject, not here.

sources:
  - https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/
  - https://github.com/torvalds/linux/blob/e1a93c1918306748a44cba93fdb3acc0cbfc2c68/Documentation/admin-guide/cgroup-v2.rst
  - https://learn.microsoft.com/en-us/dotnet/core/runtime-config/garbage-collector
  - https://learn.microsoft.com/en-us/dotnet/api/system.gcmemoryinfo.totalcommittedbytes
  - https://github.com/confluentinc/librdkafka/blob/v2.16.0/CONFIGURATION.md
```

Why this shape (Q5):
- The verdict rests on the item's question as the issue states it: an OOM kill at C1 (H1, with C0's completion as the control that the limit, not the load alone, caused it) and no client error before it (H2). How much memory is outside the GC heap has no documented expectation (K-17 and K-18 are "inferred", `docs/research/kubernetes-kafka-clients.md` lines 42 and 43), so it is recorded, as K02 records its heartbeat half.
- `gc_committed_bytes` as "the GC's heap size" (ADR-022 Amendment 3 consequence): it is "the total committed bytes of the managed heap", "the amount of backing store for the memory" (P2), so it is the managed heap's share of what the cgroup can count. The worker reads it, with `gc_heap_size_bytes`, from one `GC.GetGCMemoryInfo()` call (`src/Parchwell.Enrichment/ConsumerProcessing/MemoryReads.cs` lines 31 and 32), and that file records that these GC figures describe the last collection (line 17). So `outside_gc_bytes` sets a cgroup reading taken at the row's time against a GC figure from the last collection before it (inference from those lines; P2 states no time for `TotalCommittedBytes`). `gc_heap_size_bytes` describes the heap "when the last garbage collection occurred" and `gc_total_memory_bytes` excludes fragmentation (P2), so neither is the heap's backing memory (inference from those pages). Q5 offers the alternative.
- The `subject` text paraphrases S59, S62 and S6 and the catalogue rows K-17 and K-18.
- H1's `processed_rows` clause (Q11). An OOM ending of a subject that processed no message is a kill before it consumed (3G.2), not the backlog kill the item asks about. Such a C1 repeat makes H1 neither hold nor be contradicted, so it is `inconclusive` and the run gives no verdict. The scenario's readiness already requires every member to hold disjoint assignments, together covering every partition, before the load starts (`consumer_repeat.py` `readiness`, line 1465; cap and interval at lines 46 and 47), so a subject killed before its first assignment never reaches a counted repeat; the clause covers a kill after assignment and before the first processed message. `processed_rows` is already a key of the `k03` block (3D.3), so no verifier change follows.

### 3C. `k03-run-workflow`

#### 3C.1 Workflows and their pin

`.github/workflows/scenario.yml`, and nothing else in it:
- The `scenario` input's options (lines 10 to 27) gain `- K03` after `- K02` (line 23).
- Each of lines 88 and 547: `|| inputs.scenario == 'K03'` is appended inside the parenthesised list, after `inputs.scenario == 'K02'`.
- Each of lines 236, 246 and 263: `|| inputs.scenario == 'K03' && 'k03-C0'` is inserted after `inputs.scenario == 'K02' && 'k02-C0'`; each of lines 724, 734 and 751: `|| inputs.scenario == 'K03' && 'k03-C1'` after `inputs.scenario == 'K02' && 'k02-C1'`.
- Line 304: `&& inputs.scenario != 'K03'` is inserted after `inputs.scenario != 'K02'`.
- Line 581: the case pattern becomes `B04|B10|C03|C10|C01|C18|C06|C04|C02|C07|C14|K02|K03)`.

The triggers do not change (`workflow_dispatch` only; AGENTS.md hard safety rules 8 and 9). `infra/scripts/lifecycle/check-offline.sh` line 82: the pinned options list gains `'K03'` after `'K02'`, and nothing else in the file changes.

`.github/workflows/k03-memory-smoke.yml`: the step name `Run the four CPU trials` (line 163) becomes `Run the four memory trials`, `Collect the CPU smoke evidence` (line 167) becomes `Collect the memory smoke evidence`, and `Upload the CPU smoke evidence` (line 172) becomes `Upload the memory smoke evidence` (control action 7889737369, last paragraph; plan check 7890289964). Nothing else changes; its trigger and inputs stay.

#### 3C.2 Phase

`phase.py` `SCENARIOS["K03"]` becomes `{"C0": "C0", "C1": "C1"}` (line 39). `scenario()` and `prepare` then accept K03 C1.

#### 3C.3 Repeat

`consumer_repeat.py`:
- One constant, `SUBJECT_MEMORY_LIMITS = {("K03", "C1"): <C1>}` (MiB; name the implementer's), with a comment citing 3B.0. In `start_member` (line 1368), WHEN the mode is `consumer-subject` and `(scenario, phase)` is a key of that constant, THEN `self.p.render(mode, repeat, subject_memory_limit_mib=<value>)`; otherwise the render is exactly today's. K03 C0 passes no value, so its subject has the chart's resources. No scenario is a key of both constants.
- `EVICTION_SCENARIOS` (line 131) becomes `("K02", "K03")`, so a K03 member's eviction skips verify with `consumer_pod_evicted`, as plan k02-run 3C.3 set for K02. The comment at line 132 names K03 too.
- Budget (Q4 (A)): two constants, `K03_REPEAT_RESERVE_SECONDS = 5100` and `K03_PHASE_SECONDS = K03_REPEAT_RESERVE_SECONDS + 4 * 600`, with a comment "policy values of plan k03-run Q4, not measurements: the default reserve, and a phase budget that starts a repeat while at most 2400 s of the phase have passed", and `budget` returns `(K03_PHASE_SECONDS, K03_REPEAT_RESERVE_SECONDS)` for K03 in both phases, before its final return. Under Q4 (B), no constant is added and `budget('K03')` returns the default pair.

#### 3C.4 The two OOM values

`phase.py` gains one method, `consumer_oom_endings(phase, repeat)` (name the implementer's), used by `Phase.values` WHEN the scenario is K03 and the mode is `verify`: it returns `{"consumer_subject_oom_killed": S, "consumer_witness_oom_killed": W}`. S is `"true"` WHEN the file `<artifacts>/<the consumer-subject Job of the repeat>/pods.json` parses as strict JSON, its `items` is a list, and some item has a `status.containerStatuses` entry whose `name` is `enrichment-consumer` and whose `state.terminated.reason` is the string `OOMKilled`; otherwise `"false"`, including a missing, unreadable or malformed file. W is the same for the `consumer-witness` Job. The method never raises. `collect-job` writes that file before verify (`infra/scripts/lifecycle/lifecycle.sh` lines 289 to 307; `finish_member` collects each member before `run_mode("verify")`).

Chart:
- `values.schema.json`: the runtime properties gain `"consumer_subject_oom_killed": { "enum": ["true", "false"] }` and `"consumer_witness_oom_killed": { "enum": ["true", "false"] }` after `consumer_overlap_started_utc` (line 143); one rule in the form of the overlap rule (lines 1250 to 1261): IF `runtime.mode` is `verify` and `scenario_id` is `K03`, THEN `runtime` requires both, ELSE `runtime` holds neither.
- `jobs.yaml`: after the overlap block (lines 198 to 203), WHEN the member is a consumer, the mode is `verify` and `scenario_id` is `K03`, THEN the env gains `Verifier__ConsumerSubjectOomKilled` with `{{ $r.consumer_subject_oom_killed | quote }}` and `Verifier__ConsumerWitnessOomKilled` with `{{ $r.consumer_witness_oom_killed | quote }}`.

Why the workflow and not the verifier reads the pod evidence: ADR-022 Amendment 3 "OOM ending" names "the workflow's pod evidence", the verifier has no Kubernetes read, and C07's overlap pair already reaches the verifier this way (`phase.py` lines 683 to 698; `jobs.yaml` lines 198 to 203).

#### 3C.5 Archive admission

- `archive.py`: `CONSUMER_SCENARIOS` (line 312) gains `'K03'` at its end; `manifest_run`'s `allowed` (line 2412) gains `'K03': ('C0', 'C1')` after `'K02'`; the run-id prefix map (line 2421) gains `'K03': 'k03'` after `'K02': 'k02'`. K03 takes the generic repeat modes (lines 2186 to 2188).
- `archive_pack.py` line 40: the inline tuple gains `'K03'` at its end.

#### 3C.6 The OOM-killed subject's native-monitoring index

`archive.py` gains, beside `configured_self_kill` (lines 1385 to 1405), a predicate that is true WHEN the phase scenario is `K03`, the unit's mode is `consumer-subject`, the unit state is `started` with a pod UID and name, the member's consumer objects hold no `consumer_completion` and at least one record object, every record object is `verified`, no gap names an object under the member's root, and that Job's `pods.json` in the artifact directory meets 3C.4's OOMKilled condition for container `enrichment-consumer`. Where `configured_self_kill` is checked (line 2348), the native-monitoring index's `source_missing` gap of such a subject becomes an expected absence with the new gap code `subject_oom_killed`, by the method `expect_self_kill_absence` uses, with `subject_oom_killed` in place of `configured_self_kill`. `subject_oom_killed` is added to the validation branch at line 726 with exactly the conditions `configured_self_kill` has there. It is not added to `GAP_CODES`, as `configured_self_kill` is not. Every other gap and every other scenario is unchanged.

#### 3C.7 Rehearsal phases until pull request 5

`Rehearsal.phases` (`rehearsal.py` lines 761 to 763) returns `["C0"]` for a scenario in `SMOKE_SCENARIOS` and `list(self.scenarios[selected])` for every other, so that a `Rehearsal K03` keeps rehearsing the smoke once, as phase C0, after `SCENARIOS` gains K03 C1. `k03-run-rehearsal` removes this branch (3E.2). This is plan k02-run 3C.6 with K03.

### 3D. `k03-run-verifier`

#### 3D.1 Admission, options and plan

- `ConsumerPlanValidation.IsConsumerScenario` (line 74) gains `"K03"`; its users then admit it. The message at `VerifierHostOptionsValidator.cs` line 53 names K03 after K02.
- A new predicate `IsMemoryScenario(scenario)`, true for K03 only, beside `IsCpuScenario` (line 80). K03 is not a stop, rebalance, overlap, zombie, fenced or CPU scenario.
- `PhaseWireCodec.MatchesPhaseConfiguration` (line 350) admits K03 with phase C0 or C1 and the configuration equal to the phase.
- `VerifierHostOptions` gains `bool? ConsumerSubjectOomKilled` and `bool? ConsumerWitnessOomKilled` (bound from the two env names of 3C.4). `VerifierHostOptionsValidator`: WHEN the mode is consumer verify and the scenario is K03, THEN each must be set, else the errors `Verifier:ConsumerSubjectOomKilled must be true or false.` and `Verifier:ConsumerWitnessOomKilled must be true or false.`; WHEN either is set in any other run, THEN the error `Verifier:ConsumerSubjectOomKilled and Verifier:ConsumerWitnessOomKilled are for a K03 consumer verify only.` (the rule of line 32 for the overlap pair).
- `ScenarioConsumerVerificationPlanSource` (line 26) admits K03 C0 and C1, with a K03 branch before the fallback: the window is the definition's `WindowMs` (480000), no kill count, no stop, no slow message, no rebalance window, the member settings from the scenario file as for every consumer item, and three new plan fields: the subject's memory limit in MiB from the definition (3A.3), and the two OOM values from the options. `ConsumerPlanValidation.IsValid` accepts a plan with the memory limit only with a window and none of the kill count, slow-message, stop, rebalance, member-window, overlap, zombie, fenced or CPU-limit fields, and with both OOM values set; the OOM values are set only with the memory limit.
- `Parchwell.Verifier.csproj` packages `scenarios/K03/scenario.yaml` and `scenarios/profiles/k03-consumer.yaml` (2.4 item 5; the loader reads the profile the scenario names).

#### 3D.2 Records, ending and limits fidelity

`ConsumerArtifactCodec` and `ConsumerArtifactReader`:
- R1. WHEN the registration's `scenario_id` is `K03`, THEN its closed key set is the existing one plus exactly `cgroup_v2` (boolean), `cpu_max` (string or null), `memory_max` (string or null), `server_gc` (boolean) and `gc_total_available_memory_bytes` (an integer from 0 to 9223372036854775807); a K03 registration without them, or another scenario's with `server_gc` or `gc_total_available_memory_bytes`, fails the shape as today (`consumer_registration_invalid`). A K03 registration with a key of K02's six that K03 does not write (`processor_count`, the two thread pool keys) fails the shape. `ConsumerRegistration` (`ConsumerArtifacts.cs` lines 3 to 6) gains `ServerGc` and `GcTotalAvailableMemoryBytes` as nullable fields, null for every scenario but K03, and K03 fills the existing `CgroupV2`, `CpuMax` and `MemoryMax`. The writer's shape is `ConsumerRecordCodec.cs` lines 47 to 55 (`MemoryRuntimeFacts`, line 12).
- R2. WHEN the registration is K03, THEN the row-kind switch also admits `resource` with exactly the keys of `ConsumerRecordCodec.MemoryResource` (lines 96 to 102): the common prefix, `memory_current`, `memory_peak`, `memory_events_max`, `memory_events_oom` and `memory_events_oom_kill` (each a nonnegative integer or null), `gc_total_memory_bytes`, `gc_heap_size_bytes` and `gc_committed_bytes` (each a nonnegative integer), and `event_utc`; and `consumer_error` (as for K02: `errorRecords` includes K03). A K03 `statistics` row, a K02-shaped `resource` row in a K03 record, or a K03-shaped `resource` row in a K02 record is `consumer_record_invalid`. A K03 record with a stop receipt or a shutdown mode is invalid, by the existing rule at `ConsumerArtifactReader.cs` line 28. `ConsumerRow` gains the eight memory values as nullable fields.
- R3. Ending, in the member loop of `ConsumerJudgement.Evaluate` (the `stopped` expression at line 85), for K03 only: a subject's ending is valid WHEN it has no kill-intent row and either its completion receipt is present and the plan's subject OOM value is false, or its completion receipt is absent and the plan's subject OOM value is true; a witness's ending is valid WHEN its completion receipt is present and the plan's witness OOM value is false. Any other K03 ending adds `consumer_stop_invalid` for that member, the existing reason of line 86. This implements ADR-022 Amendment 3 "OOM ending" and the second "Invalid run" bullet. Every other scenario's expression is unchanged.
- R4. Limits fidelity, in `K03Judgement.MemberMismatches`, called from the member loop as K02's is (line 67): WHEN a K03 member's registration has `cgroup_v2` other than true, or `cpu_max` other than `"150000 100000"`, or `memory_max` other than the expected string, THEN the repeat is invalid with reason `consumer_configuration_mismatch` and a diagnostic whose detail is `Field:cgroup_v2`, `Field:cpu_max` or `Field:memory_max`. The expected `memory_max` is `"<M*1048576>"` with M the plan's subject memory limit for the subject, and `"4294967296"` for the witness (a verifier constant, the chart's `4Gi`). So C0 expects `"4294967296"` for both, and C1 expects `"<C1B>"` for the subject. Basis for the format: S61 `memory.max`; the smokes read `268435456` at 256 MiB and `4294967296` at 4096 MiB, and `150000 100000` for every member (section 1), so `memory.max` is the limit in bytes. The `cpu_max` constant is the chart's `1500m` (`_consumer.tpl` line 73), K02's `WitnessCpuMax`. This implements ADR-022 Amendment 3 "Configuration fidelity" and its first "Invalid run" bullet with the existing reason.

#### 3D.3 Block key `k03`

A complete_valid K03 block carries one more key, `k03`, after every existing key, built by `K03Judgement.Block`, called after the existing block builders (`ConsumerJudgement.cs` line 150 is K02's call). Its shape, pinned (J3 checks it):

```
"k03": {
  "subject": <member>,
  "witness": <member>
}
<member> = {
  "cgroup_v2": bool, "cpu_max": string|null, "memory_max": string|null,
  "server_gc": bool, "gc_total_available_memory_bytes": int,
  "ending": "completion_receipt" | "oom_killed",
  "processed_rows": int,
  "consumer_errors": {"rows": int, "fatal_rows": int, "codes": [int, ...]},
  "memory": {
    "resource_rows": int,
    "memory_current_max": int|null, "memory_peak_max": int|null,
    "gc_committed_bytes_max": int|null, "gc_heap_size_bytes_max": int|null, "gc_total_memory_bytes_max": int|null,
    "outside_gc_bytes": int|null,
    "events_last": {"max": int|null, "oom": int|null, "oom_kill": int|null}
  }
}
```

- The five registration values are copied from the member's registration.
- `ending`: `oom_killed` for the subject WHEN the plan's subject OOM value is true; `completion_receipt` otherwise. (R3 has already made every other ending invalid, so a complete_valid block has one of the two.)
- `processed_rows`: the count of the member's `processed` rows.
- `consumer_errors`: the member's `consumer_error` rows over its whole record: `rows`, `fatal_rows` (those with the fatal flag), and `codes`, the distinct error codes, ascending, at most 64. The whole record, not a steady span: H2 asks about any error before the kill, and every subject row precedes its kill.
- `memory`: over the member's `resource` rows: `resource_rows`; each `_max` the largest non-null value of that row field, or null when none; `outside_gc_bytes`, at the first row (by row sequence) whose `memory_current` equals `memory_current_max`, that row's `memory_current` minus its `gc_committed_bytes`, a signed integer, or null when `memory_current_max` is null; `events_last`, the three `memory.events` values of the last row by row sequence, or three nulls with no row.
- `ConsumerPhaseEvidence`: a predicate `CarriesK03` (K03), a name list `K03Names` = `["k03"]` declared as a property after `K02Names` (line 84), so the bytes before it, which the typed cohorts pin, do not change; the expected key set (line 163) adds `k03` for a complete_valid K03 block; a validator checks the shape above, closed at every level, the counts and every `_max` nonnegative, `outside_gc_bytes` any integer or null, `ending` one of the two strings, `codes` sorted and unique, and `subject` and `witness` the only members; the projection (line 560) writes `k03` after `k02`. An invalid or incomplete K03 block has no `k03` key.

#### 3D.4 Contract text

`docs/operations/verifier-contract.md`: line 97 names K03 among the consumer pairs; line 128 gains one K03 passage after the K02 passage (the registration keys and row kinds of 3D.2, the ending rule and the two OOM options, the limits fidelity rule, the `k03` key of 3D.3, and that J3 checks its shape), and the J10 sentence names K03; line 136 names `k03` last in the projection order.

#### 3D.5 Mutation route (Q8)

`k03-run-verifier` changes two target sources, `ConsumerJudgement.cs` (the ending rule, admission and two hook calls) and `ConsumerPhaseEvidence.cs` (3D.3), and adds a third, `K03Judgement.cs`. A changed target source is `stale_inputs` for each of its shards and `renew` refuses it (docs/operations/verifier-mutation.md line 104), so those shards need fresh hosted timing. The K02 rule (`c5_runtime.py` lines 417 to 520) admits a head only while the runner, `verifier-c5-mutation.yml` and `stryker-c5-config.json` equal their hashes at `K02_S`; this pull request changes all three (M1), so the K03 rule replaces it at heads that descend from `K03_S`. The route is the K02 plan's 3D.5 M1 to M8, with these changes only:
- M1. `TARGETS` gains `"consumer-k03": ("VerifyRun/Consumer/Judgement/K03Judgement.cs", 1)` after `consumer-k02`; `PRIMARY_CUTS` does not change; the `mutate` list of `stryker-c5-config.json` gains `"VerifyRun/Consumer/Judgement/K03Judgement.cs"` at its end; `verifier-c5-mutation.yml` gains `- shard: consumer-k03` with `target: VerifyRun/Consumer/Judgement/K03Judgement.cs` after the `consumer-k02` row (line 177), so it lists 77 shards; `CAMPAIGN_LIMITS[WORKFLOW]` (178, line 330) does not change.
- M1a. As the K02 plan's M1a, for the three typed cohorts of `ConsumerPhaseEvidence.cs`: new `source_sha256` and `inventory_sha256`, a `NATIVE_INVENTORIES` pair, and the two hashes in `test_c5_workflow.py`, through the layout script; at most two local bootstrap invocations; exhaustion: push -wip and hand off to the next session.
- M2. Rows: exactly the 18 shards `consumer-judgement`, the 15 `consumer-phase-evidence` shards, `consumer-k02` and `consumer-k03`, in `SHARDS` order. `consumer-k02` is measured again because its record names `K02_S` pins that no longer hold at the head; its target does not change.
- M3. Layout script `tests/Parchwell.Verifier.Tests/Mutation/layout/946_k03_pertest_qualification.py`, on the model of `922_k02_pertest_qualification.py`, for the 18 rows.
- M4. Source commit `K03_S` on the `k03-run-verifier` branch, `test_c5_*.py` on a clean full-history checkout (docs/agents/factory-scenarios.md "Cohort source pins"), then the handoff for the sizing dispatch; the next commit removes `c5-sizing-rows.json`.
- M5. One `verifier-c5-sizing.yml` dispatch on `main` with `source_sha` `K03_S`: 18 shard jobs, each `local-shard --suite fast` under the workflow's 4500 s and 4540 s deadlines and 90-minute job (`verifier-c5-sizing.yml` lines 64, 122 and 124, as K02's pull request 6 set them).
- M6. `c5_runtime.py` gains a K03 rule: `K03_S`, `K03_RECEIPTS` (18 digests), `K03_SHARED_PINS` (the runner, the workflow and the Stryker configuration at `K03_S`), `K03_LIMIT_SECONDS = 4500` and `K03_TARGET_PATHS` (the four judgement and evidence targets), with K02's checks. At a head that descends from `K03_S`, the K03 rule applies and the K02 rule does not: `K03_S` is admitted as a measurement commit, the three shared files must equal `K03_SHARED_PINS`, and a record that names `K02_S` is not admitted. At a head that does not descend from `K03_S`, every check is as on `main` today. While any K03 constant is None, the K03 rule never applies. Then `renew` once, with the basis "K03 verifier (issue 946, items/946/plan-k03-run.md 3D.5): shared inputs only; the four targets are measured at K03_S.", and A3 reports `qualified`.
- M7. `docs/operations/verifier-mutation.md` gains "K03 measurement of the consumer targets"; `docs/operations/verifier-c5-sizing.md` "Current campaign" names the K03 campaign.
- M8. Acceptance after merge: one `verifier-c5-mutation.yml` run on `main`, `suite: fast` (Q7 run 4), passing as the K02 plan's M8 sets. No `scenario.yml` dispatch until it passes.

The checker code, test names and the script's internals are the implementer's; this plan pins the layout, the rows, the limit, the runs and the stops. WHEN the K03 rule needs a change to `c5_runtime.py` outside the K02 and K03 rules and their tests, or a non-renewable input other than those M1 names changes, or a receipt is above 4500 s so that a cut is needed, THEN the implementer stops (section 13).

### 3E. `k03-run-rehearsal`

#### 3E.1 What the rehearsal must drive

One repeat each of K03 C0 and C1 through `ConsumerRepeats.repeat`, the start line, the load, both member ends, verify and judge, against the local broker and the emulator, counted when both verifier statuses are `complete_valid` (`rehearsal.py` `judge`), as for K02.

#### 3E.2 Runner

- `rehearsal.py`: `SMOKE_SCENARIOS` (line 38), `_SMOKE_MODULES` and `load_smoke_module` (lines 83 and 96 to 104), `smoke`, `smoke_reasons` and `rehearse_smoke` (lines 884 to 921), the branch in `repeat` (lines 924 and 925) and the `phases` branch of 3C.7 are removed, and the docstring (lines 3 to 7) no longer names the smoke. K03 then takes the scenario path for C0 and C1.
- The cgroup files: `write_cgroup` (lines 317 to 341) already writes `memory.max` from the rendered `resources.limits.memory` (`256Mi` gives `268435456`, `<C1>Mi` gives `<C1B>`) and the static memory files for K03; it does not change.
- The OOM values: the emulator's `collect-job` writes no `pods.json`, so both values are `"false"` (3C.4), and both members end with their completion receipts.
- `test_h1_no_smoke_path_remains` (`test_rehearsal.py` lines 365 to 377) keeps its first three assertions, asserts that `rehearsal` has none of `SMOKE_SCENARIOS`, `load_smoke_module`, `SMOKE_SCENARIO`, `SMOKE_EVIDENCE` or `smoke_module`, that the runner has none of `smoke`, `smoke_reasons` or `rehearse_smoke`, and that `runner.phases('K03')` is `['C0', 'C1']`. Its K03-alone assertions (lines 371 to 377) are removed with the path they pin: the smoke plan's 3B.6 and Q7 set that this plan removes them (smoke plan section 11, row 5).
- What a K03 rehearsal can and cannot show: it shows that the scenario's sequence, the subject limit's render, the eviction read and the OOM values when `pods.json` is missing (both false), the member's memory rows and registration fields, the verifier's admission, ending rule, fidelity and `k03` key, and the archive admission work end to end. It cannot show a memory limit, memory growth, an OOM kill or ending (the member runs without a limit and the pods end `Completed` or `Error`, `Emulator.pod_object`), the `workload` pool's cgroup values, or Event Hubs' behaviour (the broker is Apache Kafka). A rehearsal is never evidence about K03.

#### 3E.3 Rehearsal documentation

`docs/operations/rehearsal.md`: "The runner" (line 41) names K03 among the scenarios rehearsed with the live repeat code and drops the smoke sentence; the table rows at lines 52 and 97 drop "(the memory smoke)"; "Limits" replaces the K03 smoke line (line 150) with "A K03 rehearsal writes each member's `memory.max` from its rendered limit, with static memory counters; it shows the scenario's path, not memory growth or an OOM kill." `docs/operations/k03-memory-smoke.md` "Rehearsal" gains one paragraph: from pull request 5 of plan k03-run, `Rehearsal K03` rehearses the scenario, and its success also satisfies the smoke workflow's gate (`phase.py` `require_rehearsal` matches the run title only).

### 3F. The confirmation smoke (Q3 (A)), run

Record. It ran as run 50668005092 on `55d1e6d1` after rehearsal 50664138012 (control actions 7892279540 and 7892838178). Its continue condition failed on trial 4 only (section 1; handoff 7894088905), so this plan was revised, as the last sentence of the condition below requires. It is not run again; 3G replaces it.

After `k03-run-member` merges, and before `k03-run-scenario` is built, the control session of #911 dispatches, under Hari's approval of this plan: up to 2 runs of `scenario-rehearsal.yml` on `main` with `scenario` `K03` (which still rehearse the smoke), then one run of `k03-memory-smoke.yml` on `main` at the commit of a passing rehearsal, with `confirm_memory_smoke` true. Its four trials run the new profile at 4096, 1024, 512 and 256 MiB, with the packaged 480 s window, unchanged code.

Continue condition, read from the evidence file by the control session: every trial is `observed`, each load generator is `complete`, in trial 4 the subject's `container` is `{"state": "terminated", "reason": "OOMKilled", "exit_code": 137}`, in trial 1 the subject's `container` is `{"state": "terminated", "reason": "Completed", "exit_code": 0}` and its `completion_receipt` is true, in every trial the witness's `container.reason` is `Completed`, and in every trial the subject's and witness's `processed.rows` sum to at least 1800. WHEN all hold, THEN the work goes on to `k03-run-scenario`. WHEN any does not, THEN no further pull request of this plan is built, and the control session hands off to Hari with the evidence under AGENTS.md GOVERNANCE "Handoffs"; a changed C1 or load is a revision of this plan.

The sum is a lower bound on what the drain needs, not proof: a message processed twice counts twice. It shows that the members kept pace with 1800 messages within their windows, which is the estimate D3 rests on. Trial 1 is C0's limit, and an OOM-killed witness makes a repeat invalid (3D.2 R3), so both are checked.

### 3G. The limit smoke

#### 3G.1 Candidates (`k03-run-limits`; Q9)

`infra/scripts/phase/k03_memory_smoke.py` lines 40 and 41 become exactly:

```python
# Subject memory limits in MiB, one per trial (plan k03-run revision 3, 3G.1: the candidates for C1 below 256 MiB; plan k03-memory-smoke Q2 set the earlier 4096, 1024, 512 and 256).
LIMITS = {1: 240, 2: 224, 3: 208, 4: 192}
```

Nothing else in the module changes: the trial steps, readiness, bounds, run budget, evidence shapes and exit status stay. `BOUNDS["limits_mib"]` follows from `LIMITS`. The chart accepts each value: `consumer_memory_limit_mib` is an integer from 128 to 4096 (`charts/parchwell/values.schema.json` line 79), and the request is the smaller of the value and 1024 (`charts/parchwell/templates/_consumer.tpl` line 71), so request and limit are equal.

`docs/operations/k03-memory-smoke.md`, and nothing else in it:
- Line 3: "with the subject's memory limit at 4096, 1024, 512 and 256 MiB" becomes "with the subject's memory limit at 240, 224, 208 and 192 MiB".
- Line 17: "4096, 1024, 512 and 256 MiB for trials 1 to 4." becomes "240, 224, 208 and 192 MiB for trials 1 to 4. Runs 50638086005 and 50668005092 ran at 4096, 1024, 512 and 256 MiB; from pull request `k03-run-limits` of plan k03-run (revision 3, section 3G.1) the trials run the candidates for C1."
- Line 33: `` `limits_mib` `[4096, 1024, 512, 256]` `` becomes `` `limits_mib` `[240, 224, 208, 192]` ``.

Why these four (section 1, "The basis of the candidate limits"): every one is below both measured `memory.peak` values of a 256 MiB subject (242.2 and 246.8 MiB); every one keeps the GC heap hard limit default above the GC floor of 127.1 MiB (180 to 144 MiB); the lowest is 3.7 times the start-up footprint. Equal steps of 16 MiB give the selection rule of 3G.3 a margin of one step. Trial order is descending, as the earlier smokes ran; each trial applies its own Jobs, so the order does not change a trial's conditions. The candidates and the step are policy values, not measurements.

#### 3G.2 How a subject ended

The control session reads the evidence file of the limit smoke by script. For trial n, with `t` its trial object and `s` = `t.members.subject`, the subject ended in exactly one of these classes:
- `completed`: `t.outcome` is `observed`, `s.container` is `{"state": "terminated", "reason": "Completed", "exit_code": 0}` and `s.completion_receipt` is true.
- `backlog_kill`: `t.outcome` is `observed`, `s.container` is `{"state": "terminated", "reason": "OOMKilled", "exit_code": 137}`, `s.completion_receipt` is false, and `s.processed.rows` is at least 1.
- `startup_kill`: `t.outcome` is `observed`, `s.container` is the `OOMKilled` object above, and `s.processed.rows` is 0.
- `other`: anything else, including a trial that is `not_attempted` (a subject that ended before readiness gives `readiness_not_observed` with no member objects, docs/operations/k03-memory-smoke.md line 25, so its cause is not recorded), a container `reason` `Error` or any exit code other than 0 and 137 (for example a managed out-of-memory exit at the GC heap hard limit), or a null `container`.

A backlog kill is told apart from a kill before the subject consumes by `processed.rows`: a subject that processed at least one message had joined the group, received its assignment and consumed. The smoke cannot tell a kill caused by the queued backlog from one caused by the memory of steady processing, because it has no trial without a backlog; that the backlog is the cause is inference, from the queue estimate of the Repeat timeline, and the expected outcome says only that the subject was killed with a backlog (3B.1).

#### 3G.3 Continue condition and C1 selection (Q10)

The expected limits are this plan's, `{1: 240, 2: 224, 3: 208, 4: 192}`, not the file's `bounds`. The condition holds WHEN all of these hold:
1. The file's `scenario` is `K03`, its `source_commit` is the dispatched commit, it has exactly 4 trials, and trial n's `subject_memory_limit_mib` is this plan's limit for n.
2. Every trial is `observed`, and every `loadgen.outcome` is `complete`.
3. In every trial the witness's `container` is `{"state": "terminated", "reason": "Completed", "exit_code": 0}` and its `completion_receipt` is true.
4. In every trial the subject's and witness's `processed.rows` sum to at least 1800 (as in 3F, a lower bound, not proof of the drain).
5. Every subject is `completed` or `backlog_kill` (3G.2).
6. The trial 4 subject, at 192 MiB, is `backlog_kill`.

Selection, WHEN the condition holds. Let T be the largest candidate L such that the subject is `backlog_kill` at L and at every candidate below L (T exists by item 6). THEN C1 is the next candidate below T WHEN T is above 192, and 192 WHEN T is 192. For example: kills at 224, 208 and 192 with 240 completed give T 224 and C1 208; kills at all four give C1 224; a kill at 192 alone gives C1 192; kills at 240 and 192 with 224 and 208 completed give T 192 and C1 192. Why one step below: at 256 MiB, two trials ended differently, killed with a `memory.peak` of 242.2 MiB and alive at 246.8 MiB (section 1), so one kill at a limit does not show five in a row; H1 needs a kill in each of 5 C1 repeats. The one-step margin is a policy value, not a measurement. WHEN C1 is 192 because T is 192, the control action states that no margin is left.

WHEN the condition does not hold, THEN no further pull request of this plan is built, and the control session hands off to Hari under AGENTS.md GOVERNANCE "Handoffs" with the evidence and each trial's class; a changed candidate set, rule or load is a revision of this plan.

#### 3G.4 The control action that records C1

The control session of #911 posts one `## Control action` comment on #946 with: the run link, the artifact ID and its SHA-256 checked against the digest GitHub lists, each trial's class with the values 3G.2 reads, the result of each item of 3G.3, T, and the line `C1 selected: <value> MiB` with the decimal value. That line is the only source of `<C1>` for the later pull requests. The control action applies the rule Hari approved; it is not an `Engineering choice` and decides nothing the rule leaves open. WHEN the comment is edited or deleted, THEN no later pull request uses it until the control session posts a new one, which supersedes it.

## 4. Requirements

### 4A. `k03-run-member` (merged as pull request 957; record)
- R1-1. WHEN the loader reads 3A.1's file, THEN the definition's subject memory limits are {C0: 4096, C1: 256}, its window is 480000, its resource intervals are {C0: 1000, C1: 1000}, its CPU limits and CPU-bound set are empty, and every other item's memory limits are empty.
- R1-2. WHEN a K03 entry lacks `subject_memory_limit_mib`, has a third key, or holds a non-integer there, THEN `consumer_processing_shape`; WHEN it holds another integer, THEN `consumer_processing_literal` at that key's path.
- R1-3. WHEN the profile of 3A.2 is loaded, THEN its stage is 20 attempts per second for 90 s and every payload bucket is 300000 bytes with weight 1.
- R1-4. The documentation texts are exactly 3A.4's.

### 4A1. `k03-run-limits`
- R1a-1. WHEN the limit smoke runs, THEN trials 1 to 4 render the subject with `subject_memory_limit_mib` 240, 224, 208 and 192, the witness with none, and the evidence file's `bounds.limits_mib` is `[240, 224, 208, 192]`; every other bound, step and shape is unchanged.
- R1a-2. The documentation texts are exactly 3G.1's.

### 4B. `k03-run-scenario`
- R2-0. WHEN the loader reads `scenarios/K03/scenario.yaml`, THEN the subject memory limits are {C0: 4096, C1: `<C1>`}; WHEN a K03 C1 entry holds `<C1>-1`, `<C1>+1` or 4096, or a C0 entry holds `<C1>`, THEN `consumer_processing_literal` at `consumer_processing.configurations.<id>.subject_memory_limit_mib`. The documentation texts are exactly 3B.0's.
- R2-1. `scenarios/K03/expected.yaml` equals the approved block with `<C1>` filled, byte for byte, and its SHA-256 test passes.

### 4C. `k03-run-workflow`
- R3-1. `scenario.yml`, `k03-memory-smoke.yml` and `check-offline.sh` change exactly as 3C.1 sets; `check-offline.sh` passes.
- R3-2. WHEN a K03 C1 subject is started, THEN render gets `subject_memory_limit_mib` `<C1>`; WHEN a K03 C0 subject, a witness, or any other scenario's member, THEN render gets no memory keyword.
- R3-3. WHEN a collected K03 member's `pods.json` holds a pod with `status.reason` `Evicted`, THEN verify is not attempted and its reason is `consumer_pod_evicted`, as for K02.
- R3-4. WHEN a K03 verify is rendered, THEN its runtime holds both OOM values from the members' `pods.json` by 3C.4's rule; WHEN any other verify or mode is rendered, THEN neither. The chart passes them as the two env values, and the schema refuses a K03 verify without them and any other values document with them.
- R3-5. `SCENARIOS["K03"]` is `{"C0": "C0", "C1": "C1"}`; `worst_case_seconds("K03")` equals `worst_case_seconds("C01")`; under Q4 (A) `budget("K03")` is `(7500, 5100)` for both phases, under Q4 (B) the default pair.
- R3-6. The archive admits K03 C0 and C1 with run prefix `k03`; `archive_pack` requires the `enrichment` image for K03; an OOM-killed K03 subject's missing native-monitoring index is the expected absence `subject_oom_killed` and no gap; with any condition of 3C.6 unmet, the gap stays.
- R3-7. `Rehearsal.phases("K03")` is `["C0"]` until `k03-run-rehearsal`.

### 4D. `k03-run-verifier`
- R4-1. Options, the phase wire codec, the plan source and the packaged files admit K03 C0 and C1; the plan's memory limit is the definition's and its OOM values the options'; the options rule of 3D.1 holds.
- R4-2. A K03 registration with the five keys is read; without one, with a K02-only key, or another scenario's registration with `server_gc`, is `consumer_registration_invalid`.
- R4-3. A K03 record's memory `resource` and `consumer_error` rows are read; malformed ones, a `statistics` row or a CPU-shaped `resource` row make the record `consumer_record_invalid`; another scenario's memory-shaped `resource` row is `consumer_record_invalid`.
- R4-4. The ending rule of 3D.2 R3 and the fidelity rule of R4.
- R4-5. A complete_valid K03 block carries `k03` of 3D.3's shape and values; J3 rejects a block whose `k03` is missing, has an extra or missing key at any level, a negative count, an unknown `ending`, or unsorted `codes`; an invalid K03 block carries no `k03`.
- R4-6. The projection writes `k03` last; every existing scenario's block and projection bytes are unchanged.
- R4-7. A3 reports `qualified` at the head after M1 to M7; `verifier-c5-mutation.yml` lists 77 shards, `consumer-k03` after `consumer-k02`; every receipt of `K03_S` is within 4500 s.

### 4E. `k03-run-rehearsal`
- R5-1. A K03 rehearsal runs C0 and C1 on the scenario path and counts each when both verifier statuses are complete_valid; no smoke path remains.
- R5-2. The documentation texts are exactly 3E.3's.

## 5. Invariants and safety rules

- No pull request dispatches a workflow, applies or destroys infrastructure, or holds Azure credentials (AGENTS.md hard safety rules 2 and 3). `scenario.yml` and `k03-memory-smoke.yml` keep `workflow_dispatch` as their only trigger and their environments (hard safety rules 8 and 9).
- No identity, network, role or private endpoint changes. The subject's limit narrows its resources only.
- The witness keeps the chart's resources in every configuration (#911 decision 7680251244 point 4).
- No Kafka client setting changes; K03's consumer settings are the baseline's.
- Every other scenario's scenario file, profile, worker behaviour, registration, records, chart output, verifier blocks, projection bytes and archive gaps are unchanged.
- No `results/` file and no `expected.yaml` other than K03's changes (AGENTS.md "Verdict integrity"). `k03-run-scenario` adds K03's first `expected.yaml` under this plan's approval (AGENTS.md "Code Review Rules", first bullet's exception).
- Standing fixture rule. When an existing test's fixture is rejected by a check this plan adds or tightens (the loader's second K03 key, the verifier's K03 registration and row shapes, the K03 ending and fidelity rules, the `k03` key in J3, the eviction rule for K03, the chart schema rule for the OOM values, the options rule, the archive rule), the implementer does exactly one of: (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce. The rule never permits removing a case, loosening an assertion or changing a check. A test that pins a list this plan extends (a scenario list, the workflow options, `SCENARIOS`, `EVICTION_SCENARIOS`, the archive lists) gains K03 at the place this plan gives, and nothing else. In `infra/scripts/phase/tests/test_workflow.py`, `B10AbruptWorkflowTests.BASE_WORKFLOWS`, the SHA-256 of `.github/workflows/scenario.yml` changes to the hash of that file at the head of `k03-run-workflow`, and the comment above the class gains `, and the K03 workflow admission of issue #946` before its final period; no other entry changes. Two cases this plan foresees: the existing K03 loader tests that replace a one-key entry (`K03ConsumerProcessingDefinitionTests.cs` `Both` and `BadEntries`, lines 13 and 49 to 62) gain the second key with 3A.1's literal under (a), keeping each case's input fault; and the M1 assertion of the committed file gains the memory limits. The smoke rehearsal tests that `k03-run-rehearsal` replaces are the one removal: each is replaced by a scenario rehearsal test of the same behaviour where one exists (3E.2), and the implementation notes list each removed test with its replacement or the reason none applies. The pull request's implementation notes list each change with the check that forces it; the cold review and Codex review check each ([#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567) point 2).

## 6. Test map

Literal values are the plan's; test names and placement within the allowed files are the implementer's.

### 6.1 `k03-run-member`
- M1 (R1-1). Load 3A.1's file: memory limits {C0: 4096, C1: 256}; intervals {C0: 1000, C1: 1000}; window 480000; CPU limits and CPU-bound set empty. Every other `scenarios/*/scenario.yaml` loads with empty memory limits (one theory).
- M2 (R1-2). In a copy: drop the key from C1 -> `consumer_processing_shape`; add `processing: cpu_bound` -> `consumer_processing_shape`; `"256"` -> `consumer_processing_shape`; C1 255 and 257 -> `consumer_processing_literal`; C0 4095 -> `consumer_processing_literal`; C0 256 -> `consumer_processing_literal`; C1 4096 -> `consumer_processing_literal`.
- M3 (R1-3). The profile loads with stage `backlog20`, 20 attempts per second, 90 s, each of the five event kinds with exactly one bucket `{size_bytes: 300000, weight: 1}`, delay 200 ms.
- M4 (R1-4). `grep -F` of each 3A.4 sentence finds exactly one line of its file (A2).

### 6.1a `k03-run-limits`
- L1 (R1a-1). `test_k03_memory_smoke.py`: `LIMITS` (line 45) becomes `[240, 224, 208, 192]`; the trial-order test (line 438) expects `((1, 240), (2, 224), (3, 208), (4, 192))`; the first-render assertions (lines 479 and 553) expect `('consumer-subject', 1, 240)`; the bounds assertion (line 577) expects `'limits_mib': [240, 224, 208, 192]` with every other bound unchanged. `test_rehearsal.py` line 511 expects `[240, 224, 208, 192]`. These are section 5's fixture rule (b): the inputs stay and the expected values become exactly what 3G.1 produces. Every other test of both files passes unchanged.
- L2 (R1a-2). `grep -F` of each new 3G.1 text finds exactly one line of `docs/operations/k03-memory-smoke.md`, and `grep -F '4096, 1024, 512 and 256 MiB for trials'` finds none (A2).

### 6.2 `k03-run-scenario`
- S0 (R2-0). `K03ConsumerProcessingDefinitionTests.cs` with the changes of 3B.0: the committed-file test expects {C0: 4096, C1: `<C1>`}; the bad-entry cases expect `consumer_processing_literal` for C1 `<C1>-1`, `<C1>+1` and 4096 and for C0 `<C1>` and 4095, and `consumer_processing_shape` for `"<C1>"` and `<C1>.5`; the documentation test finds the new table row once.
- S1 (R2-1). The SHA-256 of `scenarios/K03/expected.yaml` equals the hash of the approved block with `<C1>` filled, LF endings and a final newline; the file holds no CR byte.

### 6.3 `k03-run-workflow`
- W1 (R3-1). `test_workflow.py`: the `scenario` options end `..., C14, K02, K03, probe-batch, ...`; each of the ten expressions of 3C.1 names K03 as given; `test_k03_memory_smoke_workflow.py`: the three step names (its expected file is derived from `k02-cpu-smoke.yml`, so it gains three name assignments); `check-offline.sh` passes (A4).
- W2 (R3-2). A K03 C1 repeat with a fake phase records `render("consumer-subject", 1, subject_memory_limit_mib=<C1>)` and `render("consumer-witness", 1)`; K03 C0, K02 C1 and C02 C1 record no memory keyword; K02 C1 still records `subject_cpu_limit_millicores=200`. A test reads `scenarios/K03/scenario.yaml` as text and asserts the C1 `subject_memory_limit_mib` equals `SUBJECT_MEMORY_LIMITS[("K03", "C1")]`, which is `<C1>`, and C0's is 4096.
- W3 (R3-3). A K03 repeat whose subject `pods.json` holds `{"status": {"phase": "Failed", "reason": "Evicted"}}` -> verify `not_attempted`, reason `consumer_pod_evicted`.
- W4 (R3-4). Subject `pods.json` with an item whose `containerStatuses` holds `{"name": "enrichment-consumer", "state": {"terminated": {"reason": "OOMKilled", "exitCode": 137}}}` and witness with `"reason": "Completed"` -> runtime `consumer_subject_oom_killed` `"true"`, `consumer_witness_oom_killed` `"false"`; reason `OOMKilled` on a container named `other` -> `"false"`; `"reason": "Error"` -> `"false"`; no file, `{"items": "x"}`, invalid JSON -> `"false"`, no exception; a K02 verify and a K03 `consumer-subject` render -> neither key. Chart: a K03 verify renders the two env values with `true` and `false`; schema refuses a K03 verify missing one, a value `"maybe"`, and a K02 verify or K03 `consumer-subject` holding one.
- W5 (R3-5). `SCENARIOS["K03"] == {"C0": "C0", "C1": "C1"}`; `worst_case_seconds("K03") == worst_case_seconds("C01") == 5042`; `budget("K03") == budget("K03", "C1") == (7500, 5100)` under Q4 (A), `(7200, 5100)` under (B); `budget("K02") == (7200, 5100)`.
- W6 (R3-6). `test_archive_config.py`: K03 C0 and C1 accepted with prefix `k03`, K03 C2 rejected; `test_archive_pack.py`: a K03 pack without `enrichment` rejected; `test_archive_consumer.py`: a K03 member whose record holds memory `resource` rows and whose registration holds the five keys archives with no gap; a K03 C1 subject with no completion, verified records and an OOMKilled `pods.json` -> the native index `subject_oom_killed`, `required` false, no gap; the same with `pods.json` reason `Error`, with a completion object, or as the witness -> the `source_missing` gap stays; a C02 subject with an OOMKilled `pods.json` -> the gap stays.
- W7 (R3-7). `Rehearsal.phases("K03") == ["C0"]`; `phases("K02") == ["C0", "C1"]`.
- W8. `test_k03_memory_smoke.py` passes unchanged except where it pins `phase.SCENARIOS['K03']`, which becomes `{'C0': 'C0', 'C1': 'C1'}`.

### 6.4 `k03-run-verifier`
- V1 (R4-1). Host options K03 C0 and C1 with both OOM values validate; K03 consumer verify missing `ConsumerSubjectOomKilled` -> `Verifier:ConsumerSubjectOomKilled must be true or false.`; a K02 verify with `ConsumerWitnessOomKilled` set -> the third error of 3D.1; K03 C2 fails as for every consumer item; the phase wire codec accepts a K03 C1/C1 producer registration; the plan source gives memory limit 256 for C1 and 4096 for C0 and the OOM values of the options.
- V2 (R4-2). The smoke artifact's trial 4 subject registration values (section 1: `cgroup_v2` true, `cpu_max` `"150000 100000"`, `memory_max` `"268435456"`, `server_gc` false, `gc_total_available_memory_bytes` 201326592) read; the same without `server_gc` -> `consumer_registration_invalid`; with `processor_count` 2 added -> invalid; a K02 registration with `server_gc` -> invalid.
- V3 (R4-3). A K03 record with the row `{"memory_current": 253202432, "memory_peak": 253927424, "memory_events_max": 0, "memory_events_oom": 0, "memory_events_oom_kill": 0, "gc_total_memory_bytes": 133375720, "gc_heap_size_bytes": 108617608, "gc_committed_bytes": 133222400}` (the smoke's trial 4 last row) reads; `memory_current` `"1"` -> `consumer_record_invalid`; `gc_committed_bytes` null -> invalid; a K03 record with a `statistics` row or a CPU `resource` row -> invalid; a K02 record with a memory `resource` row -> invalid.
- V4 (R4-4). Endings: C1 subject without completion and subject OOM true -> no `consumer_stop_invalid`; without completion and OOM false -> `consumer_stop_invalid`; with completion and OOM true -> `consumer_stop_invalid`; with completion and OOM false -> valid; with a kill-intent row -> invalid; witness with OOM true -> invalid; witness without completion -> invalid. Fidelity: C1 subject `memory_max` `"<C1B>"` and witness `"4294967296"`, both `cpu_max` `"150000 100000"`, `cgroup_v2` true -> no mismatch; C1 subject `"<C1B>-1"` and `"<C1B>+1"` (as decimal strings) -> each `Field:memory_max` (P2-2 of check 7890289964, at `<C1>`); subject `"268435456"` (256 MiB) in C1 -> `Field:memory_max`; subject `"4294967296"` in C1 -> `Field:memory_max`; subject `"<C1B>"` in C0 -> mismatch; witness `"<C1B>"` -> mismatch; `memory_max` `"max"` or null -> `Field:memory_max`; `cpu_max` `"20000 100000"` -> `Field:cpu_max`; `cgroup_v2` false -> `Field:cgroup_v2`; in C1 the roles swapped (the `<C1>` MiB member registered as witness) -> mismatch `Field:memory_max` for both.
- V5 (R4-5). A complete C1 repeat whose subject (OOM true) has resource rows with `memory_current` 52461568, 253202432 and 253202432 and `gc_committed_bytes` 37744640, 133222400 and 133000000, `memory_peak` null in every row, last row `memory_events` max 2, oom 1, oom_kill 0, 1083 processed rows and no error row -> `k03.subject` = `ending` `oom_killed`, `processed_rows` 1083, `consumer_errors` `{rows: 0, fatal_rows: 0, codes: []}`, `memory` `{resource_rows: 3, memory_current_max: 253202432, memory_peak_max: null, gc_committed_bytes_max: 133222400, ..., outside_gc_bytes: 119980032, events_last: {max: 2, oom: 1, oom_kill: 0}}` (the first of the two maximal rows); a witness with two non-fatal `consumer_error` rows of code -185 and one fatal of code 25 -> `consumer_errors` `{rows: 3, fatal_rows: 1, codes: [-185, 25]}`; a member with no resource row -> every `_max`, `outside_gc_bytes` and `events_last` null; a row whose `memory_current` is below its `gc_committed_bytes` by 1 -> `outside_gc_bytes` -1. J3 rejects the block with `k03.subject.memory` missing, with an extra key in `events_last`, with `ending` `"none"`, with `codes` `[25, -185]`, and with `processed_rows` -1.
- V6 (R4-6). Every existing scenario's projection test passes unchanged; a K03 projection lists `k03` last.
- V7 (R4-7). A3 `qualified`; `test_c5_*.py` pass with the K03 rule's tests; `test_c5_workflow.py` asserts 77 job names with `consumer-k03` last and its target; the K03 rule's tests show a `K03_S` receipt of 4500.0 s accepted and one of 4500.001 s rejected, a head whose `verifier-c5-mutation.yml` differs from the K03 pin by one byte rejected, and a record naming `K02_S` rejected at a head descending from `K03_S`.

### 6.5 `k03-run-rehearsal`
- H1 (R5-1). `test_rehearsal.py`: a K03 rehearsal with fake repeats reports C0 and C1, each `counted` when both statuses are complete_valid; `test_h1_no_smoke_path_remains` as 3E.2 sets.
- H2 (R5-2). `grep -F` of the 3E.3 "Limits" sentence finds exactly one line of `docs/operations/rehearsal.md`.

## 7. Deployment assumptions

Live facts read for this plan (docs/agents/factory-planning.md "Live facts"), each from artifact 17374430110 of smoke run 50638086005 (head `fa317859`, 2026-12-20) and, where stated, artifact 17385986733 of confirmation smoke run 50668005092 (head `55d1e6d1`, 2026-12-20), read through REST as data by script:
- `memory.peak` exists in the `workload` pool's container cgroups (the smoke's D1): every member of the four trials recorded a non-null `memory_peak` (for example 253927424 in trial 4's last subject row). Taken under load on the connections each member opened at start.
- A container the kernel kills for memory is reported in `pods.json` with `state.terminated.reason` `OOMKilled` (the smoke's D3): trial 4's subject `container` is `{"exit_code": 137, "reason": "OOMKilled", "state": "terminated"}`, read from the `pods.json` that `collect-job` wrote. Taken under load.
- An OOM-killed member's record reads without a torn or invalid row: trial 4's subject `record_read` is null and its rows were counted (240 resource rows, 1083 processed rows) with no `row_invalid`. Taken under load.
- `cpu.max` `150000 100000` for every K03 member, and `memory.max` `268435456` at 256 MiB, `536870912` at 512 MiB, `1073741824` at 1024 MiB and `4294967296` at 4096 MiB: every trial's registrations in both runs. Read once at each member's start, idle, before its consumer was built.
- Under the new load, every member processed its share and every witness completed at every limit from 4096 to 256 MiB (run 50668005092, section 1). Taken under load.

Assumptions no test covers and no read shows, for Hari to accept by name (Q6):
- D3. The load of 3A.2 kills the subject at `<C1>` MiB, after it has processed at least one message, in each of the five C1 repeats, and leaves it alive at 4096 MiB; the members drain 1800 messages inside their windows; and no C1 subject ends with a managed out-of-memory exit instead. Approval 7891030128 accepted D3 at 256 MiB; the confirmation smoke showed its drain and C0 halves and contradicted its kill half at 256 MiB. The limit smoke shows one kill at `<C1>` or at the candidate above it (3G.3). That five in a row follow is not shown; if a C1 subject is not killed, the result is `untestable`, and if one ends otherwise, that repeat is invalid (3D.2 R3) and fail-fast applies. For Hari to accept again by name, at `<C1>` (Q12).
- D4. Event Hubs accepts about 6.0 MB per second of produce from one load generator. Evidence: the A01 result (3A.2), on fresh connections under its own load; inference for this load. Under Q3 (A) the confirmation smoke's `loadgen` outcome shows it.
- D5. An OOM-killed subject's native-monitoring index is absent, as a self-killed C01 subject's is. If it is present, the archive copies it and 3C.6 never applies; if it is present but partial, the archive records a `monitoring_incomplete` gap, which 3C.6 does not cover. Not shown: the smoke does not archive.

## 8. Acceptance commands

- A1 (each pull request). `python3 -m unittest discover -s infra/scripts/phase/tests -p 'test_*.py'` and `python3 -m unittest discover -s infra/scripts/tests -p 'test_*.py'` on `k03-run-limits`; `./scripts/verify-dotnet.sh --tier fast` on `k03-run-scenario` and `k03-run-verifier` (partial runs; the architecture tests included through a run with no `--project`); `python3 -B scripts/run-mutation-tests.py --start-dir tests/Parchwell.Verifier.Tests/Mutation --pattern 'test_c5_*.py'` on `k03-run-verifier`, on a clean full-history checkout; `python3 -m unittest discover -s infra/scripts/phase/tests -p 'test_*.py'` and `python3 -m unittest discover -s infra/scripts/tests -p 'test_*.py'` on `k03-run-workflow` and `k03-run-rehearsal`; `bash charts/parchwell/tests/check.sh` on `k03-run-workflow`. Evidence: exit 0, the counts in the implementation notes.
- A2. `k03-run-scenario`: `sha256sum scenarios/K03/expected.yaml` equals the hash of the approved block with each `<C1>` replaced by the value of the 3G.4 control action, computed by script from the plan file at the approved commit; the implementation notes link that control action. `k03-run-limits`, `k03-run-scenario` and `k03-run-rehearsal`: `grep -F` of each documentation text of 3G.1, 3B.0 and 3E.3 finds exactly one line. Evidence: the outputs.
- A3 (`k03-run-limits`, `k03-run-scenario`, `k03-run-verifier`). `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --base $(git merge-base origin/main HEAD) --head HEAD --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`. Evidence: `qualified` or `not_applicable` (3A.5, 3D.5). On `k03-run-limits`, which changes no mutation input that 3A.5 names, the expected evidence is `not_applicable`; WHEN it reports anything else, THEN the implementer stops (section 13).
- A4 (`k03-run-workflow`). `bash infra/scripts/lifecycle/check-offline.sh`. Evidence: exit 0.
- A5 (every pull request). `npm run check:docs` (docs/agents/pull-requests.md rule 8).
- A6 (after merge, Q13). The limit smoke, its continue condition and the 3G.4 control action, the sizing run, the acceptance campaign (its `summary.json` with `measurement_complete: true` and `break_passed: true`, and `c5_campaign.py terminal` output), the `Rehearsal K03` run and the `scenario.yml` run, each concluded `success`. Evidence: the run links in the control actions.

## 9. Sources

Rule 1 tools: the kernel document read by this session on 2026-12-20 with `curl` of the raw file at the pinned commit, line numbers by `sed -n`; the .NET pages read on 2026-12-20 through a web-fetch subagent, whose quotes are given verbatim below; the smoke and K02 artifacts and the run records read through `gh api` by script. Repository sources S6, S59, S61 and S62 are docs/blueprint.md section 13's (lines 867, 924, 926 and 927).
- P1: Linux kernel documentation, [Control Group v2](https://github.com/torvalds/linux/blob/e1a93c1918306748a44cba93fdb3acc0cbfc2c68/Documentation/admin-guide/cgroup-v2.rst) at commit `e1a93c1918306748a44cba93fdb3acc0cbfc2c68` (S61's commit): lines 1303 to 1312, "the following types of memory usages are tracked. - Userland memory - page cache and anonymous memory. - Kernel data structures such as dentries and inodes. - TCP socket buffers."; `memory.current` lines 1328 to 1333, "The total amount of memory currently being used by the cgroup and its descendants."; `memory.peak` lines 1471 to 1475; `memory.events` lines 1499 to 1539 (`max`, `oom`, `oom_kill`).
- P2: .NET API documentation, read 2026-12-20: [GCMemoryInfo.TotalCommittedBytes](https://learn.microsoft.com/en-us/dotnet/api/system.gcmemoryinfo.totalcommittedbytes): "Gets the total committed bytes of the managed heap."; Remarks: "The total committed bytes is the amount of backing store for the memory. ... On Linux, bytes are committed when the page mapping is changed to `PROT_WRITE | PROT_READ`." [GCMemoryInfo.HeapSizeBytes](https://learn.microsoft.com/en-us/dotnet/api/system.gcmemoryinfo.heapsizebytes): "The total heap size, in bytes, when the last garbage collection occurred." [GC.GetTotalMemory](https://learn.microsoft.com/en-us/dotnet/api/system.gc.gettotalmemory): "The heap size, in bytes, excluding fragmentation." None of the three pages states whether native memory is included.
- P3: .NET runtime configuration documentation, [Runtime configuration options for garbage collection](https://learn.microsoft.com/en-us/dotnet/core/runtime-config/garbage-collector), read 2026-12-20 through a web-fetch subagent (page updated 2026-02-09), quotes verbatim: "Heap hard limit": "The heap hard limit is defined as the maximum commit size, in bytes, for the GC heap and GC bookkeeping."; "If running in a memory-constrained environment (e.g., a container) and this value is unset, the default value is either 20 MB or the heap hard limit percent of the container limit, whichever is larger."; "Heap hard limit percent": "If the process runs inside an environment with a set memory limit (for example, a container), that limit is treated as the total physical memory. In such environments, the default value is 75%." The page does not state what happens when the limit is reached.
- S59 (`OOMKilled`), S62 (the GC heap hard limit default of 75 percent; the smoke's `gc_total_available_memory_bytes` read 75 percent of each limit), S6 (`queued.max.messages.kbytes` 65536, "applies to the single consumer queue, regardless of the number of partitions"; `session.timeout.ms` as the baseline sets it). The research catalogue rows K-16 to K-19.
- Repository: the files of section 2 at the base commit; the smoke plan; the K02 plan; `results/A01/2026-10-25.md` lines 3 and 17; the artifacts and runs of section 1; `items/946/k03-run-estimates.py` on this branch, which prints every estimate and derived figure in this plan from the two smoke artifact paths it is given (`python3 -I items/946/k03-run-estimates.py <artifact of run 50638086005> <artifact of run 50668005092>`).

## 10. Plan-check answers

(a) Effort that scales with a number unknown at planning time. Repeats: 5 per configuration, one dispatch, cap 1 (Q7). Rows per member: about 480 resource rows (1000 ms over the 480000 ms window), processed rows bounded by the 1800 messages. Readiness polls: at most 60 per repeat. The confirmation smoke: ran once (3F). The limit smoke: 4 trials, one dispatch, cap 1 (Q13), with at most 2 rehearsals before it. Mutation: 18 sizing rows, fixed by 3D.5 M2; the mutants per shard are unknown until the sizing run; the sizing dispatch is capped at 2, each receipt is judged against 4500 s, and a receipt above it, a needed re-cut or a checker change outside the K02 and K03 rules is a stop (section 13). The acceptance run: one, with at most four re-runs of failed jobs for lost shards only. The full-suite run before publication: one (Q13). Rehearsal dispatches: cap 2 each time. Tests: fixed.

(b) Stricter than the parent. ADR-022 Amendment 3 sets no K03 decision rules; 3B.1 proposes them for Hari. The OOM ending requires the workflow's reading of `pods.json` as true for the subject, and treats an unreadable `pods.json` as not OOMKilled, so a missing pod evidence makes a completion-less subject invalid; the ADR states the condition, not this reading. The witness's expected `memory_max` and every member's `cpu_max` are verifier constants, not read from the scenario. The definition of the GC heap size (`gc_committed_bytes`) is the item plan's, as the ADR leaves it (Q5). The K03 phase budget is a new policy value the parent leaves open (Q4). Revision 3 adds: H1 counts an OOM ending only with at least one processed message (Q11); the limit smoke's continue condition and C1 selection rule, with its one-step margin (3G.3, Q10), which the parent decisions do not set; decision 7680251244 point 5 and decision 7894102036 point 1 set only that C1 comes from a smoke.

(c) Dependencies neither on `main` nor in the pull requests: the deployed cgroup files and the `OOMKilled` reason (shown by the reads of section 7), the new load's kill at `<C1>` in every C1 repeat and its drain (D3; the drain shown by run 50668005092, one kill at or above `<C1>` shown by the limit smoke), the limit smoke's endings at limits below 256 MiB (measured by that smoke, not assumed), Event Hubs throughput (D4; the confirmation smoke's four `complete` load generators show it for this load), the native-monitoring index after an OOM kill (D5), and Event Hubs' group behaviour after the subject's kill (the subject of the test, not an assumption).

(d) Routes, at `55d1e6d1` (equal to `f9df0df1` for every route file, section 1 "Base commit"):
- `.NET verification` (`.github/workflows/dotnet-verification.yml`): its .NET tests, the Python suites (`infra/scripts/tests`, which discovers the phase suite through `infra/scripts/tests/test_phase_bridge.py`), the chart checks, the build-file gate and the mutation qualification step. It runs the phase and lifecycle Python suites, which accept `k03-run-limits` with 6.1a's expected values; `k03-run-limits` changes no input that `c5_runtime.py` selects (lines 780 to 798: the verifier project closure, its packaged content, the runner, the workflow, `scenarios/profiles/*.yaml` and build files), so its qualification step is not applicable. It accepted `k03-run-member` after `renew` and accepts `k03-run-scenario` after `renew` (3A.5), and `k03-run-verifier` only after M1 to M6. Its build-file gate (`scripts/build-file-gate.py`, G4) rejects the two `Content` lines `k03-run-verifier` adds to `Parchwell.Verifier.csproj`; `scripts/gate-route.py` passes it in the merge queue only with Hari's approving review of the head, as for K02 (K02 plan section 10 (d)). Its verifier test gate G2 (`scripts/check-verifier-tests.py`) fails on a changed assertion in `tests/Parchwell.Verifier*/`, which `k03-run-verifier` makes (for example the admission message of 3D.1 in `HostOptionsTests.cs`), and passes only with the same review. Its step "Reject weakened mutation gate inputs" (`scripts/mutation-gate-inputs.py`) accepts a new `mutate` entry while `budget_seconds` is not raised, which 3D.5 does not plan.
- `Lifecycle verification` (`infra/scripts/lifecycle/check-offline.sh`): its pinned `scenario.yml` options (line 82) reject the K03 option unless `k03-run-workflow` changes the pin, which 3C.1 does.
- The rehearsal gate: `phase.py` `require_rehearsal` (lines 1849 to 1865) with K03 in `REHEARSAL_GATED` (line 1845) passes on a successful `Rehearsal K03` of the dispatched commit; `scenario.yml` and `k03-memory-smoke.yml` run it. Until `k03-run-rehearsal`, that run rehearses the smoke (3C.7); after it, the scenario (3E).
- The rehearsal judge counts a configuration only when the verifier's statuses are complete_valid, so it needs `k03-run-verifier`.
- The scenario run: `prepare` needs K03 C1 in `SCENARIOS` (3C.2); `allow-images` at `scenario.yml` line 581 (3C.1); `consumer_repeats().run()` routing for `CONSUMER_SCENARIOS` (already K03); the chart's verify values (3C.4); the verifier's admission (3D.1); the archive (3C.5, 3C.6).
- The smoke workflow for 3G: `k03-memory-smoke.yml` on `main` runs `run-k03-memory-smoke` with the packaged K03 scenario and profile (`k03_memory_smoke.py` step 4, smoke plan 3B.3); run 50668005092 ran it with the new profile at the base commit. After `k03-run-limits` it renders the subject at each new limit through `Phase.render(..., subject_memory_limit_mib=...)` (`k03_memory_smoke.py` line 266), which `Phase.values` admits for a K03 `consumer-subject` (`phase.py` lines 700 to 745), and the chart schema admits 128 to 4096 (`values.schema.json` line 79). The smoke's prepare reads K03 C0 only, which 3B.0 does not change. Its rehearsal (`rehearsal.py` `write_cgroup`, lines 317 to 341) writes `memory.max` from the rendered limit, and `smoke_reasons` reads only trial outcomes (lines 888 to 897), so the new limits pass it as the old ones did. Every key 3G.2 and 3G.3 read is in the evidence file (docs/operations/k03-memory-smoke.md "Evidence file"; both artifacts).
- The sizing workflow (`verifier-c5-sizing.yml`): fast suite, 4500 s, 90-minute job (lines 64, 122 and 124), which accepts the 18 rows by the K02 precedent.
- The mutation checker (`c5_runtime.py`): rejects `k03-run-verifier` until the K03 rule of 3D.5 M6 changes it, because the K02 rule pins the three shared files at `K02_S`.
- Mutation acceptance on `main` (docs/agents/factory-scenarios.md "Evidence pack"): one fast run before the `scenario.yml` dispatch (M8), and before publication one full-suite run on which `prove` reports `equivalent` (docs/operations/verifier-mutation.md "Full-suite check before publication").
- Later step: the verdict pull request (#911 split entries 8 to 13), which reads `expected.yaml` and the `k03` key; not a route this plan's pull requests must pass.

(e) Inputs of each check this plan defines.
- Limit smoke continue condition and C1 selection (3G.3): the expected limits per trial, the candidate set, the step and the class definitions are this plan's constants, not read from the evidence file's `bounds`; item 1 checks the file's per-trial limits against them, so a smoke run with other limits fails the condition rather than selecting from them. The classes read the pod evidence (`container`), the member's record (`processed.rows`, `completion_receipt`) and the load generator's outcome, each judged against constants. The source commit is checked against the dispatched commit, which the control action records independently of the file.
- Loader literal (3A.3): the expected limits are constants of the reader keyed by the configuration ID; the item is the file's `id`, which the loader requires to equal the requested inventory ID.
- Workflow OOM values (3C.4): their input is the workflow's own `pods.json` from `kubectl`, independent of the member's records; the container name and the literal `OOMKilled` are constants.
- Chart schema rule (3C.4): it selects its rule from `scenario_id` and `runtime.mode` in the values document it judges. `Phase.values` writes those two, with the scenario from `phase.json` and the mode from its caller, and adds the OOM values only for a K03 verify, so a document cannot carry the values with another pair except by a `Phase.values` bug that W4 tests.
- Verifier options rule (3D.1): its inputs are the run's scenario and mode, which the options carry from the chart's fixed env values, not from the OOM values.
- Ending rule (3D.2 R3): the OOM values come from the options, set by the workflow from `pods.json`; the completion receipt and kill-intent rows from the member's record. The role comes from the registration; `ConsumerJudgement.cs` lines 38 to 42 require exactly one subject and one witness, so a swapped role pairs the witness's OOM value with the subject's record and fails the ending rule whenever the two values differ (V4).
- Fidelity (3D.2 R4): the expected subject `memory_max` comes from the plan, built from the packaged `scenario.yaml` with the configuration ID from the host options; the witness's and `cpu_max` from verifier constants. A swapped pair in C1 fails both members (V4); in C0 both expectations are equal.
- `k03` shape (3D.3): the key set is constants of `ConsumerPhaseEvidence`; whether it is required comes from the run's scenario and the block's status.
- Registration and row shapes (3D.2 R1, R2): the key sets are constants; which applies comes from the registration's `scenario_id`, which the judgement checks against the run (lines 38 to 42). V2 and V3 show both directions.
- Archive absence (3C.6): its inputs are the phase scenario, the unit's mode and state, the archive's own object list and the workflow's `pods.json`; none is read from the missing index.
- K03 mutation rule (3D.5 M6): its independent inputs are the constants `K03_S`, `K03_RECEIPTS` and `K03_SHARED_PINS`, which the layout script fills from sizing-run artifacts checked against the SHA-256 GitHub lists, and the limit 4500. A record whose source commit is not `K03_S`, or whose receipt digest is not in `K03_RECEIPTS`, is not admitted by the rule (V7).

## 11. Open questions for Hari

Q1 to Q8 were answered by approval 7891030128, each as recommended in revision 2; they keep their numbers because the text above cites them. Q1 (C1 256 MiB) is replaced by decision 7894102036. Their revision 2 text follows, as answered, for reference; it is not open.

<details><summary>Q1 to Q8, answered</summary>


1. C1, the subject memory limit. Recommended: 256 MiB, the one smoke limit at which the subject was OOM-killed (with no consumer error row, after 1083 processed rows); at 512 MiB it completed with a peak of 259 MiB. Alternatives: a value between 256 and 512 (untested, so the kill is less certain), or below 256 (untested; whether .NET with the consumer starts there is not measured). Under another value, every `256` and `268435456` of this plan changes with it.
2. The load. The smoke's load cannot drain inside the members' windows, so its repeats would be incomplete (section 1).
   - (A) Recommended: the profile of 3A.2, 20 messages per second for 90 s, all 300000 bytes, with the window unchanged at 480 s. Estimated: the subject's queue full from about 43 s to about 142 s after the load starts, and a drain within 412 s even if the witness alone processes every message (estimates, Repeat timeline). Cost: about 2.44 h of environment time, as K02's run (Q7).
   - (B) The smoke's profile unchanged, with a window of about 1400 s: the witness alone would need about 1542 s after its start (estimate), beyond the 1800 s member Job deadline less readiness and the watchdog margin, so this needs a chart deadline change and a larger phase budget, and adds 920 s per repeat, about 2.56 h of environment time per dispatch, about 5.0 h in all (estimate, printed by the script from K02's job durations). Not recommended.
   - (C) As (A) with 150000-byte payloads: half the bytes, about 3.0 MB per second; the queue is estimated full only from about 85 s, near the load's end, so the kill is less likely.
3. The confirmation smoke (3F).
   - (A) Recommended: one more run of the existing smoke workflow after `k03-run-member` merges, with its continue condition, before the scenario pull requests are built. It shows D3 and D4 with the new load at four limits for about 0.87 h of environment time (estimate, 2026-12-20, printed by the script: the 3118 s of the `smoke` and `stop` jobs of run 50638086005; each trial waits for both members' 480 s windows, so the shorter load does not shorten it). Without it, a failed kill or drain shows only after the five pull requests and a full scenario run.
   - (B) No confirmation: accept D3 and D4 by name. Saves that environment time; a C1 subject that is not killed makes the result `untestable`, and an undrained repeat 1 makes fail-fast skip repeats 2 to 5.
4. The K03 phase budget (3C.3). K02's repeat 5 started 36 s before the default budget would have skipped it (Repeat timeline), and K03's repeats have the same shape.
   - (A) Recommended: a K03 phase budget of 7500 s with the default reserve of 5100 s (policy values, not measurements), so repeat 5 has 365 s (C0) and 336 s (C1) of room at K02's measured fifth starts (printed by the script). It changes no worst case and no timeout; the `scenario.yml` jobs keep `timeout-minutes: 360`.
   - (B) The default pair, as K02 has.
5. The expected outcome of 3B.1: H1 (OOM kill at C1, completion at C0) and H2 (no consumer error before the kill) decide the verdict; the memory outside the GC heap, `memory.events`, GC settings and the witness's errors are recorded only; `outside_gc_bytes` is defined against `gc_committed_bytes`. Recommended: approve as written. Alternatives: define the GC heap size as `gc_heap_size_bytes` or `gc_total_memory_bytes` (3B.1 "Why this shape" gives why neither is recommended); or make an outside-heap threshold a hypothesis, which has no documented expectation to rest on.
6. Deployment assumptions D3, D4 and D5 (section 7): accept each by name. Under Q3 (A) the confirmation smoke shows D3 and D4 before the scenario dispatch; D5 affects only whether an archive gap needs the rule of 3C.6.
7. The runs this plan names (AGENTS.md hard safety rule 8), each from `main` only, dispatched by the control session of #911 and recorded in a `## Control action` with the run link. Recommended: approve.
   1. Under Q3 (A), after `k03-run-member` merges: `scenario-rehearsal.yml`, input `scenario` `K03` (the smoke path), cap 2, no Azure; then `k03-memory-smoke.yml`, `confirm_memory_smoke` true, on the commit of a passing rehearsal, cap 1, `parchwell-scenarios` environment. Exhaustion of either cap: hand off to Hari with the run links.
   2. After the `k03-run-verifier` implementer hands off at `K03_S`: `verifier-c5-sizing.yml`, `source_sha` `K03_S`, 18 rows. No Azure. Cap 2; a second only after the first failed for a cause that a commit on the `k03-run-verifier` branch fixed, at a new `K03_S`. Exhaustion: hand off to Hari with both run links.
   3. After `k03-run-verifier` merges: `verifier-c5-mutation.yml`, `suite: fast`, once on one `main` commit. No Azure. Cap 1 run; within it, failed jobs may be re-run as docs/operations/verifier-mutation.md line 42 sets (at most four times), only when a shard's job ended without a mutation report, never for a failed score. Exhaustion: open a fix issue and hand off to Hari; no `scenario.yml` dispatch.
   4. After all five merge and run 3 passed: `scenario-rehearsal.yml`, input `scenario` `K03` (the scenario path). No Azure. Cap 2; a second only after the first concluded other than `success` or `main` moved before run 5. Exhaustion: hand off with both links.
   5. `scenario.yml`, input `scenario` `K03`, on the commit of a successful run 4 rehearsal, whose run 3 campaign is the latest applicable. Its jobs use the `parchwell-scenarios` environment. Cap 1. Exhaustion: no second dispatch; hand off to Hari with the run link and the evidence.
   6. Before the verdict pull request: `verifier-c5-mutation.yml`, `suite: full`, once on the `main` commit the verdict will cite, with `c5_equivalence.py prove` reporting `equivalent` (docs/operations/verifier-mutation.md "Full-suite check before publication"). No Azure. Cap 1. Exhaustion: hand off to Hari; no publication.
   Environment time: run 1, about 0.87 h (Q3); run 5, about 2.44 h, with a wall time of about 3.11 h. Estimates dated 2026-12-20, printed by `items/946/k03-run-estimates.py` from the job durations of K02's run 50249211496 (4601 s and 4189 s), whose repeats have the same window, shape and count; each job applies and destroys its own environment, so environment time is the sum of job durations. Q4 (A) adds no expected time: it lets a repeat start up to 300 s later in a phase, it does not lengthen one. Not measured. Failed runs and reruns are not covered: each needs a new decision. Hari's approval of this plan names runs 1 and 5, so it needs his thumbs-up.
8. The mutation route of 3D.5: a K03 rule that replaces the K02 rule at heads descending from `K03_S`, 18 sizing rows including `consumer-k02`, and the 4500 s receipt limit K02's rule has. Recommended: approve. Alternative: keep the K02 rule and widen its pins to admit K03's three shared files, which measures 17 rows but makes the K02 rule admit two different pin sets.

</details>

Open for this revision. Each names the recommended answer, which the literal text above carries, and the main alternatives.

9. The candidate limits of the limit smoke (3G.1).
   - (A) Recommended: 240, 224, 208 and 192 MiB, in four trials. All four are below both measured peaks of a 256 MiB subject and above the GC floor (section 1); 16 MiB steps give the selection rule its margin.
   - (B) A 4096 MiB control in trial 1 and three candidates, 224, 208 and 192. It shows C0's completion a third time, at the cost of one candidate; C0's completion under the new load is already shown by run 50668005092.
   - (C) The handoff's examples, 224 and 192, with two more below 192 (for example 176 and 160). 160 MiB puts the GC heap hard limit default at 120 MiB, below the GC floor of 127.1 MiB, so a managed exit there is more likely and tests the GC limit, not the backlog.
10. The rule that selects C1 (3G.3).
    - (A) Recommended: one candidate below the largest candidate at which, and at every candidate below which, the subject was a backlog kill; 192 when only 192 is. The control session applies it and records C1 (3G.4); `k03-run-scenario` follows with no further decision.
    - (B) No rule: the control session reports the smoke to Hari, who decides C1 in a `## Decision`. One more touchpoint, and the same evidence.
    - (C) The largest such candidate itself, with no margin. A kill in five repeats in a row is less likely, because a 256 MiB subject both survived and was killed (section 1).
11. The expected outcome of 3B.1, changed at C1 and H1 only.
    - (A) Recommended: `<C1>` filled from the 3G.4 control action, and H1 counting an OOM ending only with `k03.subject.processed_rows` at least 1. Hari still merges the pull request that adds the file (protected path), with the value in it.
    - (B) As (A) without the `processed_rows` clause, as approved in revision 2. A C1 subject killed after its assignment and before its first message would then count for H1.
12. Deployment assumption D3 at `<C1>` (section 7): accept by name. The limit smoke shows one kill at or above `<C1>` and the drain; five kills in a row at `<C1>` are not shown.
13. The runs this plan names (AGENTS.md hard safety rule 8), each from `main` only, dispatched by the control session of #911 and recorded in a `## Control action` with the run link. Recommended: approve.
    1. After `k03-run-limits` merges: `scenario-rehearsal.yml`, input `scenario` `K03` (the smoke path), cap 2, no Azure; then `k03-memory-smoke.yml`, `confirm_memory_smoke` true, on the commit of a passing rehearsal, cap 1, `parchwell-scenarios` environment. Exhaustion of either cap: hand off to Hari with the run links. The continue condition and C1 selection of 3G.3 follow; when the condition fails, the control session hands off to Hari and nothing further is built or run.
    2. Unchanged from approval 7891030128, after the 3G.4 control action and in the order it gives: `verifier-c5-sizing.yml` (`source_sha` `K03_S`, cap 2); `verifier-c5-mutation.yml` `suite: fast` (cap 1, with at most four re-runs of failed jobs for lost shards); `scenario-rehearsal.yml` with `scenario` `K03` on the scenario path (cap 2); `scenario.yml` with `scenario` `K03` and every other input at its default, on the commit of a passing rehearsal (cap 1, `parchwell-scenarios`); before publication `verifier-c5-mutation.yml` `suite: full` with `prove` (cap 1). Their caps and exhaustion actions are Q7's items 2 to 6; where Q7 item 4 says "all five", it means all six pull requests of this revision.
    Environment time: the limit smoke about 0.84 h (the 3011 s of the `smoke` and `stop` jobs of run 50668005092, which had the same trials, windows and load), and the scenario run about 2.44 h (Q7). Estimates dated 2026-12-20, printed by `items/946/k03-run-estimates.py`; not measured. Failed runs and reruns are not covered: each needs a new decision. Hari's approval of this revision names the limit smoke and the scenario run, so it needs his thumbs-up.

## 12. Deferred work

- The K03-consumer verdict pull request. Evidence: #911 decision 7680682399 point 1 (entries 8 to 13, one verdict pull request per dispatch). On the verdict path: yes. Why deferral is permitted: it needs the run's evidence. Responsible: the control session of #911, after run 5 of Q7. Execution stage: after that run. Completion evidence: Hari's merge of the verdict pull request. Gate it blocks: publication.
- The full-suite equivalence proof before publication (Q7 run 6). On the verdict path: yes (publication, not dispatch). Why deferral is permitted: it needs a campaign on the final `main` commit, which exists only after the scenario run. Responsible: the control session of #911. Execution stage: before the verdict pull request. Workload bound: one run; exhaustion action: hand off to Hari. Gate it blocks: publication.
- A blueprint section 13 row for P1's `memory.peak` and `memory.events` lines and for P2. Not on the verdict path: the decision rules rest on the pod evidence (S59) and the completion receipt, and the expected outcome cites P1 and P2 by URL. Why deferral is permitted: optional; `docs/blueprint.md` is Hari-only. Responsible: the verdict pull request's session, if Hari wants the rows. Gate it blocks: none.

## 13. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope of this plan: any file outside section 2, any key, literal, value, order, reason, env name, gap code, command line or bound pinned in section 3, a test's literal values in section 6, or a protected path beyond those named. It also stops when A3 reports a target re-measurement on `k03-run-member` or `k03-run-scenario`; when the K03 mutation rule needs a change outside 3D.5's limits; when a `K03_S` receipt is above 4500 s or the layout needs a cut; when `worst_case_seconds("K03")` differs from `worst_case_seconds("C01")`; when the limit smoke's continue condition fails (3G.3); when a pull request from `k03-run-scenario` on is to be built and no 3G.4 control action records `<C1>`, or its value is not one of 240, 224, 208 and 192; when A3 on `k03-run-limits` reports anything but `not_applicable`; and when a fixture change is needed that the standing fixture rule (section 5) does not cover.

## 14. Size estimate

Estimates, dated 2026-12-20, from the K02 pull requests' scope and the files read, not measured:
- `k03-run-member`: merged as pull request 957 (138 insertions and 56 deletions in 8 files, by `git diff --stat f9df0df1 55d1e6d1` over its files).
- `k03-run-limits`: about 20 changed lines in 4 files (the constant 2, tests about 12, docs about 6).
- `k03-run-scenario`: about 240 lines in 7 files (expected.yaml about 200, C1 in the scenario, loader, tests and docs about 25, the hash test and docs about 15).
- `k03-run-workflow`: about 800 lines in about 20 files (workflows and pin about 30, phase and repeat about 80, chart about 40, archive about 60, tests about 520, docs about 70).
- `k03-run-verifier`: about 1600 lines in about 20 files for the verifier, plus about 650 lines in about 12 mutation files, without the 18 qualification records, which the layout script generates.
- `k03-run-rehearsal`: about 250 lines in 4 files (mostly removals).

## Reading list

```reading-list
base 55d1e6d19c0f614f4561669881ab3c18c89b8dc1
change scenarios/K03/scenario.yaml
change scenarios/K03/expected.yaml
change src/Parchwell.Scenarios/Loading/ConsumerProcessingDefinitionReader.cs
change infra/scripts/phase/k03_memory_smoke.py
change tests/Parchwell.Scenarios.Tests/K03ConsumerProcessingDefinitionTests.cs
change docs/operations/scenario-contract.md
change docs/operations/k03-memory-smoke.md
change tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json
change docs/operations/consumer-workflow.md
change .github/workflows/scenario.yml
change .github/workflows/k03-memory-smoke.yml
change infra/scripts/lifecycle/check-offline.sh
change infra/scripts/phase/phase.py
change infra/scripts/phase/consumer_repeat.py
change charts/parchwell/templates/jobs.yaml
change charts/parchwell/values.schema.json
change charts/parchwell/tests/test_consumer_chart.py
change infra/scripts/phase/archive.py
change infra/scripts/phase/archive_pack.py
change infra/scripts/phase/rehearsal.py
change infra/scripts/phase/tests/test_consumer_repeat.py
change infra/scripts/phase/tests/test_phase.py
change infra/scripts/phase/tests/test_workflow.py
change infra/scripts/phase/tests/test_rehearsal.py
change infra/scripts/phase/tests/test_archive_consumer.py
change infra/scripts/phase/tests/test_archive_config.py
change infra/scripts/phase/tests/test_archive_pack.py
change infra/scripts/phase/tests/test_k03_memory_smoke.py
change infra/scripts/tests/test_k03_memory_smoke_workflow.py
change docs/operations/archive-smoke.md
change docs/operations/chart-contract.md
change docs/operations/rehearsal.md
change src/Parchwell.Verifier/Common/Consumer/ConsumerVerificationPlan.cs
change src/Parchwell.Verifier/Common/Consumer/ScenarioConsumerVerificationPlanSource.cs
change src/Parchwell.Verifier/Common/Consumer/ConsumerArtifactCodec.cs
change src/Parchwell.Verifier/Common/Consumer/ConsumerArtifactReader.cs
change src/Parchwell.Verifier/Common/Consumer/ConsumerArtifacts.cs
change src/Parchwell.Verifier/VerifierHostOptions.cs
change src/Parchwell.Verifier/VerifierHostOptionsValidator.cs
change src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/ConsumerJudgement.cs
change src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/K03Judgement.cs
change src/Parchwell.Verifier/Judge/ConsumerPhaseEvidence.cs
change src/Parchwell.Verifier/Common/Phase/PhaseWireCodec.cs
change src/Parchwell.Verifier/Parchwell.Verifier.csproj
change tests/Parchwell.Verifier.Tests/Consumer/K03ArtifactCodecTests.cs
change tests/Parchwell.Verifier.Tests/Consumer/K03JudgementTests.cs
change tests/Parchwell.Verifier.Tests/Consumer/PhaseWireConsumerTests.cs
change tests/Parchwell.Verifier.Tests/Consumer/HostOptionsTests.cs
change tests/Parchwell.Verifier.Tests/Consumer/ScenarioRebalanceVerificationPlanSourceTests.cs
change tests/Parchwell.Verifier.Tests/Judge/ConsumerPhaseJudgeTests.cs
change tests/Parchwell.Verifier.Tests/Host/ConsumerJudgeOptionsTests.cs
change docs/operations/verifier-contract.md
change tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py
change tests/Parchwell.Verifier.Tests/Mutation/test_c5_cohort_source_pins.py
change tests/Parchwell.Verifier.Tests/Mutation/stryker-c5-config.json
change .github/workflows/verifier-c5-mutation.yml
change tests/Parchwell.Verifier.Tests/Mutation/test_c5_workflow.py
change tests/Parchwell.Verifier.Tests/Mutation/c5-sizing-rows.json
change tests/Parchwell.Verifier.Tests/Mutation/layout/946_k03_pertest_qualification.py
change tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py
change tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py
change scripts/run-mutation-tests.py
change docs/operations/verifier-mutation.md
change docs/operations/verifier-c5-sizing.md
section docs/adr/ADR-022.md lines 16-62
section docs/adr/ADR-022.md lines 148-181
section docs/blueprint.md lines 735-750
section docs/research/kubernetes-kafka-clients.md lines 41-44
section results/A01/2026-10-25.md lines 1-20
section infra/ephemeral/eventhubs.tf lines 5-16
section src/Parchwell.LoadGen/Run/Workload/WorkloadGenerator.cs lines 116-160
section src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs lines 145-190
section src/Parchwell.Enrichment/ConsumerProcessing/ConsumerRecordCodec.cs lines 1-105
section src/Parchwell.Enrichment/ConsumerProcessing/MemoryReads.cs lines 1-34
section src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingWorker.cs lines 100-140
section scenarios/profiles/saturation-ramp.yaml lines 1-30
section tests/Parchwell.Scenarios.Tests/K02ConsumerProcessingDefinitionTests.cs lines 1-40
section tests/Parchwell.Verifier.Tests/Mutation/layout/922_k02_pertest_qualification.py lines 1-40
section docs/operations/verifier-mutation.md lines 37-42
section docs/operations/verifier-mutation.md lines 100-106
section .github/workflows/k02-cpu-smoke.yml lines 155-175
section charts/parchwell/templates/_consumer.tpl lines 30-80
section charts/parchwell/values.yaml lines 94-107
section infra/scripts/lifecycle/lifecycle.sh lines 285-312
section infra/scripts/phase/consumer_repeat.py lines 30-140
section infra/scripts/phase/consumer_repeat.py lines 160-290
section infra/scripts/phase/consumer_repeat.py lines 365-392
section infra/scripts/phase/consumer_repeat.py lines 507-625
section infra/scripts/phase/consumer_repeat.py lines 1368-1500
section infra/scripts/phase/phase.py lines 26-45
section infra/scripts/phase/phase.py lines 660-760
section infra/scripts/phase/phase.py lines 1840-1895
section infra/scripts/phase/archive.py lines 305-365
section infra/scripts/phase/archive.py lines 700-740
section infra/scripts/phase/archive.py lines 1275-1415
section infra/scripts/phase/archive.py lines 2175-2200
section infra/scripts/phase/archive.py lines 2300-2360
section infra/scripts/phase/archive.py lines 2405-2425
section infra/scripts/phase/rehearsal.py lines 1-110
section infra/scripts/phase/rehearsal.py lines 300-345
section infra/scripts/phase/rehearsal.py lines 755-770
section infra/scripts/phase/rehearsal.py lines 880-964
section infra/scripts/phase/k03_memory_smoke.py lines 1-60
section .github/workflows/scenario-rehearsal.yml lines 1-30
section .github/workflows/verifier-c5-sizing.yml lines 60-130
section src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/K02Judgement.cs lines 1-110
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py lines 320-520
section docs/operations/verifier-mutation.md heading Full-suite check before publication
section docs/operations/verifier-mutation.md heading K02 measurement of the consumer targets
section docs/operations/k03-memory-smoke.md heading Trials and bounds
section docs/agents/factory-control.md heading Plan approval
section docs/agents/factory.md heading Item lifecycle
section .github/workflows/dotnet-verification.yml lines 200-270
section .github/workflows/dotnet-verification.yml lines 404-420
section infra/scripts/tests/test_phase_bridge.py lines 1-9
section scripts/build-file-gate.py lines 1-20
section scripts/check-verifier-tests.py lines 1-20
section scripts/gate-route.py lines 1-30
section scripts/mutation-gate-inputs.py lines 1-30
section charts/parchwell/tests/check.sh lines 1-16
section results/K02/2026-12-18.md lines 1-20
section docs/agents/factory-planning.md heading Item lifecycle step 1: Plan and plan check
section docs/agents/factory-scenarios.md heading Evidence pack
section docs/agents/pull-requests.md heading Rules
section AGENTS.md heading Hard safety rules
section CLAUDE.md heading Model bindings
section scripts/issue-context.py lines 1-30
section scenarios/profiles/k03-consumer.yaml lines 1-21
section infra/scripts/phase/k02_cpu_smoke.py lines 1-20
section scripts/decision-log.py lines 1-20
section src/Parchwell.Scenarios/Contracts/ScenarioContracts.cs lines 170-195
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py lines 775-800
section charts/parchwell/values.schema.json lines 75-82
section charts/parchwell/values.schema.json lines 1270-1281
section infra/scripts/phase/consumer_repeat.py lines 1460-1470
section docs/operations/k03-memory-smoke.md heading Evidence file
```
