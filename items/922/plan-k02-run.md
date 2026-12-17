Revision: 5

Changes since revision 4 (`0a4efae580519839a4eb8aca5121232dcd89821e`), applying [plan check 7798856520](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7798856520):
- Finding 1 (scope): 2.4 item 7 adds the `ConsumerPhaseEvidence.cs` cohort pins and native inventory: the three cohorts' `source_sha256` and `inventory_sha256` in `c5_workflow.py`, a `NATIVE_INVENTORIES` pair in `test_c5_cohort_source_pins.py` and the two hashes of `test_c5_workflow.py` lines 2815 and 2816, each with a `change` entry. 3D.5 gains M1a, which derives the inventory from a report before `K02_S`, and M6 (3) admits those runner bytes.
- Finding 2 (scope): 2.4 item 7 lets `docs/operations/verifier-mutation.md` lines 37 and 40 change their counts to 36 targets and 76 shards.
- Findings 3 to 8 (`apply in revision`): applied with the check's literal text (section 10 (e) last bullet; 3D.5 "59"; section 10 (d) heading; Q8's campaign wall-time sentence; section 2 "any of the six"; section 12's bound).
- The check's non-blocking points: the reading list adds the seven cited paths; 2.4 item 7 pins the `test_workflow.py` comment append to the period that ends line 865. Its two `apply in implementation` P2s are applied in 3F and 6.5 H4 with its literal text.
- Q8 adds, after the check's sentence, one sentence on how the wall-time check bears on each option. No option or recommendation changes.
Findings 1 and 2 change scope, so this revision gets one fresh check (docs/agents/factory-planning.md "Item lifecycle step 1"). Questions Q7 to Q9 stay open for Hari.

Revision 4 (`0a4efae580519839a4eb8aca5121232dcd89821e`) changed, since revision 3 (`cb62e7e49c022a132bb63d0530f1a9537ecf3f68`, approved by [approval 7797303466](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7797303466)), at the request of the control session's [continuation 7798397586](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7798397586): the base commit to `05ba275d`; 3D.5 re-derived for pull request 929's single perTest workflow; a sixth pull request, `k02-sizing-workflow`; Q7 to Q9; and the 360 s correction in `docs/operations/k02-cpu-smoke.md`.

# k02-run: K02 scenario, member, workflow, verifier and rehearsal

This plan covers the K02 scenario ("CPU limits: CFS throttling of librdkafka threads, missed heartbeats, error-free rebalances; `ProcessorCount` under a CPU limit", docs/blueprint.md section 12) as an ordered set of six pull requests: `k02-member`, `k02-scenario`, `k02-workflow`, `k02-verifier`, `k02-rehearsal` and `k02-sizing-workflow`, the last of which may merge at any point before `k02-verifier`'s sizing dispatch. Together they let one rehearsal and then one dispatch of `scenario.yml` run five repeats of C0, the subject at the chart's 1500 millicores, and five of C1, the subject at a lower CPU limit chosen from the smoke, with the witness at 1500 millicores in both. The verifier then reports, for each member, its CPU throttling, its partition events and consumer errors during the steady run, its librdkafka consumer group statistics, and the `Environment.ProcessorCount` and thread pool sizes it read at start.

No pull request dispatches anything or publishes a result. Hari decided the C1 limit and window, the expected outcome's shape, the statistics rows, the mutation route and the runs this plan names in [decision 7796614457](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7796614457); this plan states those answers and decides nothing else. The plan's approval, every dispatch and every protected-path merge stay with Hari.

Base commit: `main` at `05ba275deb8ebb878150636eb7159aae9ad287e8` (the merge of pull request 929). Revisions 1 to 3 were written against `72ad2895444a316905c46e7291bd05058746e3de` (the merge of pull request 930); between the two commits only pull request 929 merged, and it changed no file that sections 1a, 3A to 3C, 3D.1 to 3D.4 or 3E cite except `infra/scripts/phase/tests/test_workflow.py`, where it changed lines 865 and 873 in place (`git diff --stat` of the two commits, read 2026-12-17). Every repository citation is read at the base commit unless another ref is named. "Smoke plan" means `items/922/plan-k02-cpu-smoke.md` revision 3 at `d46b061b8f9b80e0948e636a21e74950329b0354`; "smoke plan 3A.4" and the like name its revision 2 record sections. "C14 plan" means `items/846/plan-c14-run.md` revision 8 at `08d5940274e63b830a89fdc349076d07f15bde60` (branch `claude/846-plan`); this plan reuses its mutation route by citation, with K02 in place of C14 where it says so, and changes nothing for C14.

## 1. Goal and authority

Goal. After the six pull requests merge and mutation acceptance passes, a `Rehearsal K02` run passes on a `main` commit, and one dispatch of `.github/workflows/scenario.yml` with scenario `K02` on that commit runs five repeats of each configuration. In each repeat a subject and a witness consume the `c01-consumer` load as one group. The subject spends each message's 200 ms processing delay computing on the CPU (ADR-022 Amendment 3 "CPU-bound processing", built by smoke plan 3A.3); the witness waits. The subject's CPU limit is the configuration's; the witness keeps the chart's resources ([#911 decision 7680251244](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680251244) point 4). The verifier's `k02` key reports what docs/blueprint.md's K02 note names as tested: "CPU throttling, rebalances, consumer errors and heartbeat-related statistics at two CPU limits, under a CPU-bound processing load, with `Environment.ProcessorCount` and the thread pool sizes recorded".

What exists. The smoke plan's pull requests 925 to 927 and 930 are merged: the member's CPU-bound processing, cgroup reads, six registration keys and `resource` rows for scenario K02; the chart value `consumer_cpu_limit_millicores` for a K02 `consumer-subject`; `Phase.values` and `Phase.render` passing it (`infra/scripts/phase/phase.py` lines 699 to 701 and 736 to 737); K02 in `CONSUMER_SCENARIOS` (line 40), `REHEARSAL_GATED` (line 1837), the chart, the loader, the load generator and `scenario-rehearsal.yml`; the CPU smoke and its workflow.

What does not exist yet:
- `scenarios/K02/scenario.yaml` names no CPU limit: C0 and C1 are `{}` with the same `consumer_processing` entry (lines 10 to 12 and 35 to 41), and the loader accepts exactly two keys per entry (`src/Parchwell.Scenarios/Loading/ConsumerProcessingDefinitionReader.cs` lines 260 to 278).
- `phase.py` `SCENARIOS` holds `"K02": {"C0": "C0"}` (line 38), so phase C1 cannot be prepared. `scenario.yml`, `check-offline.sh` (line 82), `archive.py` (lines 312, 2411 and 2420) and `archive_pack.py` (line 40) do not admit K02.
- The verifier rejects K02 at every gate: `ConsumerPlanValidation.IsConsumerScenario` (`src/Parchwell.Verifier/Common/Consumer/ConsumerVerificationPlan.cs` line 67), `PhaseWireCodec.MatchesPhaseConfiguration` (`src/Parchwell.Verifier/Common/Phase/PhaseWireCodec.cs` lines 349 to 351), `VerifierHostOptionsValidator` (lines 51 to 53), `ScenarioConsumerVerificationPlanSource` (line 25), and the verifier project packages no `scenarios/K02/scenario.yaml` (`src/Parchwell.Verifier/Parchwell.Verifier.csproj`, whose `Content` lines end with C14 at line 36). A K02 registration fails the closed registration shape (`ConsumerArtifactCodec.cs` line 18), and a `resource` row or a K02 `consumer_error` row fails the row-kind switch (`ConsumerArtifactCodec.cs` lines 56 to 90; `ConsumerArtifactReader.cs` line 24).
- Nothing checks a member's limits or eviction, and no row records librdkafka statistics.
- The scenario repeat's record poll reads each record blob with `Phase.download_blob` (`infra/scripts/phase/consumer_repeat.py` lines 1500 to 1508), the `show` then `--if-match` read whose race failed three trials of the smoke ([smoke plan R3.1](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/d46b061b8f9b80e0948e636a21e74950329b0354/items/922/plan-k02-cpu-smoke.md); R3.12 defers its fix to this plan).
- A `Rehearsal K02` rehearses the CPU smoke, not the scenario (`infra/scripts/phase/rehearsal.py` lines 32 and 864 to 865).

The smoke result. Read by this session on 2026-12-17 from run [49924099533](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/49924099533) (concluded `success`, head `72ad2895`), artifact `k02-cpu-smoke-49924099533-1` (id 17062250715, `k02-cpu-smoke.json`, `source_commit` `72ad2895`), through `gh api .../actions/artifacts/17062250715/zip`, by script. Synthetic load; one smoke, not a result. Both members of every trial ran on node `aks-workload-29100019-vmss00001y`; every member's `cgroup_v2` is true, `memory_max` `4294967296`, `job_end` `complete`, container `terminated`/`Completed`/exit 0, pod phase `Succeeded`, `pod_reason` null, consumer errors 0, and the witness `cpu_max` `150000 100000`, `processor_count` 2, thread pool minimum 2 and maximum 32767, 300 processed rows.

| Trial | Subject limit | Subject `cpu_max` | `processor_count` | Pool min / max | Throttled periods (share) | Longest message | Subject processed | Partition events, each member (assigned/revoked/lost) |
|---|---|---|---|---|---|---|---|---|
| 1 | 1500 m | `150000 100000` | 2 | 2 / 32767 | 5 of 2361 (0.2 %) | 0.202 s | 300 | 1/1/0 |
| 2 | 400 m | `40000 100000` | 1 | 1 / 32767 | 1545 of 2678 (57.7 %) | 0.554 s | 300 | 1/1/0 |
| 3 | 200 m | `20000 100000` | 1 | 1 / 32767 | 2956 of 3423 (86.4 %) | 1.075 s | 300 | 2/2/0 |
| 4 | 100 m | `10000 100000` | 1 | 1 / 32767 | 3594 of 3685 (97.5 %) | 2.092 s | 166 | 2/2/0 |

The throttled periods and their shares are from [control action 7789910232](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7789910232) (evidence, not authority), divided by script; every other value in the table and the sentence above it was read from the artifact. The smoke's partition events are counted over the member's whole record, start and close included, so the second assignment in trials 3 and 4 may have come before readiness (when one member joined after the other) or during the steady run; the smoke's fields do not say which (inference; the scenario's `k02.steady_events` separates them, 3D.3).

Authority, in creation order (catch-up of #922 with parent #911 on 2026-12-17: `python3 scripts/issue-context.py catchup --issue 922 --role planning`, exit 0, `complete` true, 37 comments on #922 and 9 on #911 listed; `python3 scripts/decision-log.py --issue 922 --issue 911`, exit 0, 17 entries, each count by script):
- The issue body of #922: split entry 2 of #911 ("K02: per-configuration subject CPU limit, CPU-bound processing, cgroup reader, smoke, rehearsal and gate entry, verifier, scenario and expected outcome"); "C0 is the baseline subject CPU limit. C1 is a lower subject limit, chosen from a smoke"; the witness stays on the baseline; the `Repeat timeline:` field; the item adds itself to the rehearsal runner, `REHEARSAL_GATED` and the rehearsal workflow's input before its first dispatch; each Azure dispatch waits for a passing rehearsal of the dispatched `main` commit (#736); the plan states what the rehearsal can and cannot show; "The expected outcome, hypotheses, decision rules, verdict, every dispatch not already decided, spend and every protected-path merge are Hari's."
- [#922 decision 7747858892](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7747858892), adopting nine #911 decisions as written there. For this plan: [7680251244](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680251244) points 4 and 5 (limits on the subject only; C1 from a smoke); [7680406943](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680406943) point 2 (for K02, "every CPU limit other than the two tested, and production-shaped CPU load (the load is synthetic)" are published as not tested); [7680682399](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680682399) (the `ready-for-agent` label on #911, event by `haripraghash` at 2026-12-13T21:26:06Z, is the item approval for every child; a plan is approved by Hari's `## Approval` or the control session; implementation by Claude Code); [7680779863](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680779863) point 4 (the rehearsal runs `containers[0]` as a local process).
- [#922 approval 7760241445](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7760241445) of the smoke plan revision 2, thumbs-up reported. Its point 1 sets "two plans: this smoke now, and the K02 scenario plan after its result"; this is the second. Its point 2 accepted D1, D2 and D3 by name for the smoke.
- [#922 decision 7782990216](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7782990216) and [approval 7785811152](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7785811152): the smoke's re-dispatches and revision 3. The approval's "Deferred" line: "the scenario repeat record poll has the same race, and the K02 scenario plan fixes it before any K02 scenario dispatch."
- [#922 decisions 7786575968](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7786575968) and [7786869911](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7786869911): pull request 930's review rounds and merge; nothing for this plan. [Decision 7786880714](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7786880714) raises the smoke's dispatch cap; `scripts/decision-log.py` now reports Hari's thumbs-up on it; nothing for this plan.
- [decision 7796614457](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7796614457) on revision 2 of this plan: questions 1 to 6 answered as recommended (point 1); the H1 threshold stays at one half (point 2); scope findings 2 and 3 of [plan check 7790792937](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7790792937) allowed (point 3); its plan-text findings 1, 4, 5, 6 and 7 applied with its literal text (point 4); the ADR-022 "Resource rows" citation at line 162 (point 5); the Q5 environment-time estimate of about 2.5 to 2.75 hours (point 6). It does not approve the plan, and needs no thumbs-up because it authorizes no run.
- [Approval 7797303466](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7797303466) of revision 3, thumbs-up reported by `scripts/decision-log.py`. Its point 1 allowed the mutation-file scope of 2.4 item 7, its point 2 the plan-text items, and its point 3 four runs. This revision replaces 2.4 item 7, 3D.5 and point 3 runs 1 and 2 (section 11 Q9); everything else that approval adopts stands.
- [Continuation 7798397586](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7798397586) of the control session (evidence and the request for this revision, not authority): pull request 929 merged after revision 3's base and replaced the mutation layout that 3D.5 relied on; it limits this revision to the mutation route of `k02-verifier`, the approval's runs 1 and 2, and the 360 s mention in `docs/operations/k02-cpu-smoke.md` ([handoff 7798084149](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7798084149) reported both).
- No `## Control action` on #922 or #911 carries an `Engineering choice`, `Check cap extension` or `Plan approval` line (checked by script on 2026-12-17 over every control action of both issues).
- docs/adr/ADR-022.md: the decision (lines 16 to 62), Amendment 1 (lines 64 to 105; "Consumer errors", "Rebalance count", "Configuration fidelity", "Invalid run") and Amendment 3 (lines 148 to 181: "Subject resources", "CPU-bound processing", "Resource rows", "Configuration fidelity", "Invalid run", and the consequences). docs/blueprint.md section 12: the K02 row (line 734) and the K02 note (line 748).

Evidence, not authority: [control action 7789910232](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7789910232) (the smoke table, and "Next, the K02 scenario plan is drafted ... It must fix the scenario repeat record poll race ... It must also choose the C1 limit from this table, with the extra rebalance at 200 and 100 millicores and Hari's chat notes in control action 7760436167 as inputs"); [control action 7760436167](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7760436167) (Hari's chat notes: "At 100 millicores the smoke may show heavy throttling without partition loss. All threads share the quota, so the heartbeat thread still runs each period."); [proposal revision 2](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680483441) (K02 row; environment-time estimate); the C14 plan; the smoke plan.

Approval route. This plan is reserved to Hari (docs/agents/factory-control.md "Plan approval", reserved items 2, 4 and 9): it adds `scenarios/K02/expected.yaml`, changes `scenarios/`, `src/Parchwell.Verifier/`, `.github/workflows/scenario.yml`, `docs/adr/ADR-022.md` and `docs/blueprint.md` (3A.3) and mutation files, and names runs of `scenario.yml`; `k02-sizing-workflow` changes `.github/workflows/verifier-c5-sizing.yml` (AGENTS.md hard safety rule 8). An approval of this revision names a `scenario.yml` run, so it needs Hari's thumbs-up: docs/agents/factory.md "Item lifecycle" step 3 (line 129) requires one for "an `## Approval` of a plan revision that names such a run, its `Deferred work` included", whether or not the run changes. Continuation 7798397586 says the approval needs none unless the run changes; the rule text says otherwise, and this plan follows the rule.

## 1a. Plan template

```
Item: K02 CPU limits: CFS throttling of librdkafka threads, missed heartbeats, error-free rebalances; ProcessorCount under a CPU limit
Hypothesis: 3B.1, as decision 7796614457 decides it (Q2): H1 the subject is throttled at the C1 limit; H2 the group rebalances or loses partitions during the steady run at C1 and not at C0; H3 no member records a consumer error in a repeat that shows such a rebalance; H5 Environment.ProcessorCount is the CPU limit rounded up (2 at 1500 m, 1 at the C1 limit). Recorded only: throttling at C0, partitions lost, statistics, thread pool sizes.
Decision rules: 3B.1, written into scenarios/K02/expected.yaml.
Configurations: C0 subject CPU limit 1500 millicores (the chart's); C1 subject CPU limit 200 millicores (Q1 (A), decision 7796614457); witness 1500 millicores in both; no Kafka setting differs.
Fault injected: none; the subject's CPU limit and its CPU-bound processing are the condition.
Measures: counts and the k02 key (3D.3).
Repeats: 5 per configuration.
Repeat timeline: below.
Harness changes needed: the subject limit in the scenario and loader, statistics rows (3A); the expected outcome (3B); workflow admission, the subject limit at render, eviction, the race-free record poll, archive admission (3C); verifier admission, limits fidelity and the k02 key (3D); the scenario rehearsal (3E).
Enforced checks: (1) the loader's K02 entry gains one literal key (3A.2); (2) the verifier's K02 limits fidelity, reason consumer_configuration_mismatch (3D.2); (3) the verifier's K02 block shape (3D.3); (4) the workflow's eviction rule, verify skipped with reason consumer_pod_evicted (3C.3). Each extends an existing closed check; no new verifier reason.
Expected outcome file: scenarios/K02/expected.yaml (approved with this plan; content decided by decision 7796614457, Q2)
```

Repeat timeline. Bounds are configured caps, not measurements, cited at the base commit; times are from the subject's apply unless stated. A K02 repeat takes the plain two-member path of `ConsumerRepeats.repeat` (`consumer_repeat.py` lines 502 to 602): no stop, kill, overlap, pause, successor or zombie applies, because K02 is in none of `STOP_SCENARIOS` (line 66), `OVERLAP_SCENARIOS` (line 69), `SUCCESSOR_SCENARIOS` (line 81), `INSTANCE_SCENARIOS` (line 84), `PAUSE_SCENARIOS` (line 118) or `ZOMBIE_SCENARIOS` (line 38), and this plan adds it to none.
- S1, S2: render (120 s, `RENDER_SECONDS`, line 106) and apply (60 s, `APPLY_SECONDS`, line 107) the subject, with `subject_cpu_limit_millicores` 200 in C1 and none in C0 (3C.2), then the witness. Each member's 480000 ms window (3A.1, Q1 (A)) starts at its own `Subscribe` (`scenarios/K02/scenario.yaml` line 33; ADR-022 "Stop and observation boundary").
- S3: readiness polls every 5 s (`READINESS_INTERVAL_SECONDS`, line 47), capped at 300 s from the witness apply (`READINESS_CAP_SECONDS`, line 46), until both members are registered, each last `partition_event` row is `assigned`, and the two sets are disjoint and cover 0 to 31 (`poll`, lines 1483 to 1555, with the range read of 3C.4). In the smoke, readiness took 17, 11, 20 and 28 s at 1500, 400, 200 and 100 millicores (artifact above, `readiness.elapsed_seconds`).
- S4: the start line (Job deadline 150 s, `START_LINE_DEADLINE_SECONDS`, line 110). The start snapshot's second read fixes, for each member, the row sequence after which `k02.steady_events` counts (3D.3).
- S5: the load generator offers 4 messages per second for 150 s, 600 messages (`scenarios/profiles/c01-consumer.yaml` lines 20 and 22), Job deadline 1140 s (`LOADGEN_DEADLINE_SECONDS`, line 111). At 200 millicores the subject's messages took 0.946 to 1.075 s each in the smoke (artifact above, `processed.duration_microseconds_min` and `_max`), so its share of about 300 messages takes about 284 to 323 s of processing (computed by script, 2026-12-17; estimate, one trial, synthetic).
- C1 margin (plan check 7790530037 finding 1). The smoke ran no start line (`k02_cpu_smoke.py` line 384 runs the load straight after readiness); the scenario runs the start-line Job first (`consumer_repeat.py` lines 550 and 559). In smoke trial 3 the load started 16.97 s after the subject's first resource row; in the C14 C0 run 49096081010 the load generator started 9 to 16 s after the start-line container started, over five repeats. With a 360000 ms window the C1 subject's margin to its window end is then about 5 to 51 s; with 480000 ms it is about 125 to 171 s (each 120 s more; estimates computed by script on 2026-12-17 from that one smoke trial and that other scenario's run, as the check gives them, not measurements of K02). A subject that has not processed its share when its window ends leaves its partitions' committed frontiers short, so the repeat is not counted (ADR-022 "Completion"); if that is repeat 1 and its verify ends with a non-zero `wait`, fail-fast records repeats 2 to 5 `not_attempted` (docs/operations/consumer-workflow.md line 65). Whether an incomplete consumer block gives a non-zero `wait` is not checked here.
- S6, S7: wait for each member's Job (the remaining of `MEMBER_DEADLINE_SECONDS` 1800 s from its apply plus `WAIT_MARGIN_SECONDS` 90 s, lines 109 and 61), collect (210 s, `COLLECT_SECONDS`, line 62), then the eviction read of 3C.3. Each member ends at its window end with its completion receipt.
- S8: verify (Job deadline 750 s, `VERIFY_DEADLINE_SECONDS`, line 112), completion deadline 30000 ms (`scenario.yaml` line 34). With a member evicted, verify is not attempted (3C.3).
- Steady span (3D.3): from each member's start-snapshot row sequence to the earliest member registration plus 480000 ms. Each member's close comes after its own window end, which is at least 480000 ms after its own registration, so no close is in the span (inference from ADR-022 "Stop and observation boundary"; as C04's `rebalance_events` boundary, `scenarios/C04/expected.yaml` lines 19 to 22).
- Configured worst case of one repeat: `worst_case_seconds('K02')` takes the plain branch of `consumer_repeat.py` lines 160 to 251, which gives C01's 5042 s (docs/operations/consumer-workflow.md line 67, computed by its tests). It is within `CONSUMER_REPEAT_RESERVE_SECONDS` 5100 (line 45, a policy value Hari set in decision 6925863575), and `budget('K02')` returns that default pair (lines 268 to 278). The member window does not enter that formula: each member's wait is bounded by `MEMBER_DEADLINE_SECONDS` 1800 s, which covers 300 s of readiness, the 480 s window and the worker's 120 s watchdog margin after it (`ConsumerProcessingWorker.cs`, the watchdog at `WindowMs + 120000`). WHEN the computed value differs from `worst_case_seconds('C01')`, THEN the implementer stops (section 13).

## 2. Scope

An ordered set of six pull requests under docs/agents/factory.md "Item lifecycle" step 3 "Split by scope". Each merges green on its own and is built only after the one before it has merged, except pull request 6. Merge order: `k02-member`, `k02-scenario`, `k02-workflow`, `k02-verifier`, `k02-rehearsal`, as for C14 (C14 plan section 2), because the rehearsal runs the verifier. Pull request 6, `k02-sizing-workflow`, depends on no other pull request of the set; it may be built at any time and must merge before the sizing dispatch of `k02-verifier` (3D.5 M5), because that dispatch runs the workflow from `main`. Pull request numbers 1 to 5 keep their revision 3 meaning. Each touches a protected path, so Hari merges each.

### 2.1 Pull request 1: `k02-member`

1. `scenarios/K02/scenario.yaml` (protected; 3A.1 byte for byte).
2. `src/Parchwell.Scenarios/Loading/ConsumerProcessingDefinitionReader.cs` and `src/Parchwell.Scenarios/Contracts/ScenarioContracts.cs` (3A.2).
3. `src/Parchwell.Enrichment/ConsumerProcessing/`: `ConsumerProcessingPlan.cs`, `ScenarioConsumerProcessingPlanSource.cs`, `ConsumerProcessingWorker.cs`, `ConsumerProcessingHandlers.cs`, `ConsumerRecordCodec.cs`, and one new file for the statistics field read (3A.3); `src/Parchwell.Enrichment/Program.cs` only where the statistics handler is composed (lines 291 to 299).
4. Tests: `tests/Parchwell.Scenarios.Tests/K02ConsumerProcessingDefinitionTests.cs` (3A.2 cases; existing cases under section 5's fixture rule); `tests/Parchwell.Enrichment.Tests/ConsumerProcessing/K02CpuBoundProcessingTests.cs`, line 43 only, where `360000` becomes `480000` and nothing else in the file changes ([plan check 7790792937](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7790792937) finding 2, allowed by decision 7796614457 point 3); `tests/Parchwell.Enrichment.Tests/ConsumerProcessing/` (one new file `K02StatisticsRowTests.cs`, and cases in `ConsumerRecordCodecTests.cs`) and `ConsumerTestHarness.cs` only where a fake consumer must raise a statistics callback.
5. `docs/operations/scenario-contract.md` "Consumer processing declarations" (3A.4).
6. `docs/adr/ADR-022.md` (one sentence, 3A.3) and `docs/blueprint.md` (the S68 row of section 13, 3A.3).
7. `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`, only by what `renew` writes (3A.5).

### 2.2 Pull request 2: `k02-scenario`

1. `scenarios/K02/expected.yaml` (new, protected; 3B.1 byte for byte, as Hari's approval fixes it; compared by A2).
2. `tests/Parchwell.Scenarios.Tests/K02ConsumerProcessingDefinitionTests.cs`: one test pinning the SHA-256 of `expected.yaml`, as `StopConsumerProcessingDefinitionTests.cs` lines 85 to 93 pins C18's.
3. `docs/operations/consumer-workflow.md` line 1: one sentence appended: "K02 has its scenario and expected outcome; its workflow admission, verifier and rehearsal come with pull requests 3 to 5 of plan k02-run."

### 2.3 Pull request 3: `k02-workflow`

1. `.github/workflows/scenario.yml` (protected; AGENTS.md hard safety rule 8), only at the places 3C.1 gives.
2. `infra/scripts/lifecycle/check-offline.sh` (the pinned options list, line 82).
3. `infra/scripts/phase/phase.py`: `SCENARIOS` only (line 38: `"K02": {"C0": "C0", "C1": "C1"}`).
4. `infra/scripts/phase/consumer_repeat.py` (3C.2 to 3C.4, and K02 in the `__main__` print at lines 1560 to 1564 and the docstring at line 1).
5. `infra/scripts/phase/archive.py` and `infra/scripts/phase/archive_pack.py` (3C.5).
6. `infra/scripts/phase/rehearsal.py`: `Rehearsal.phases` only (3C.6).
7. Tests: `infra/scripts/phase/tests/test_consumer_repeat.py` (a K02 test class and the cases of 6.3), `test_phase.py`, `test_workflow.py`, `test_rehearsal.py` (the case of 6.3 W9), `test_archive_consumer.py`, `test_archive_config.py`, `test_archive_pack.py`, and any test that pins a list this pull request extends, under the fixture rule; `infra/scripts/phase/tests/test_k02_cpu_smoke.py`, line 335 only, where `{'C0': 'C0'}` becomes `{'C0': 'C0', 'C1': 'C1'}` and nothing else in the file changes ([plan check 7790792937](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7790792937) finding 3, allowed by decision 7796614457 point 3).
8. `docs/operations/consumer-workflow.md` (K02 in each scenario list; one bullet under "Order of one repeat" for the subject limit and the eviction read; the budget line names K02 with C01's 5042 s; "Readiness poll" states the range read), `docs/operations/archive-smoke.md` (one K02 sentence in the C14 paragraph's form) and `docs/operations/rehearsal.md` (one sentence: "From pull request 3 of plan k02-run, `scenario.yml` offers K02 and the existing K02 gate applies to it; until pull request 5 merges, a `Rehearsal K02` run rehearses the CPU smoke, phase C0 only, not the scenario.").

### 2.4 Pull request 4: `k02-verifier`

1. `src/Parchwell.Verifier/Common/Consumer/`: `ConsumerVerificationPlan.cs` (admission and plan fields), `ScenarioConsumerVerificationPlanSource.cs`, `ConsumerArtifactCodec.cs`, `ConsumerArtifactReader.cs`, `ConsumerArtifacts.cs` (3D.1, 3D.2).
2. `src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/ConsumerJudgement.cs` (two hook calls, as C14's at lines 66 and 145) and one new file `src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/K02Judgement.cs` (3D.2, 3D.3).
3. `src/Parchwell.Verifier/Judge/ConsumerPhaseEvidence.cs` (3D.3, placed after every existing byte of the C14 members); `src/Parchwell.Verifier/Common/Phase/PhaseWireCodec.cs` (line 350); `src/Parchwell.Verifier/VerifierHostOptionsValidator.cs` (the admission message, line 53).
4. `src/Parchwell.Verifier/Parchwell.Verifier.csproj`: one `Content` line for `scenarios/K02/scenario.yaml`, in the form of line 36.
5. Tests under `tests/Parchwell.Verifier.Tests/`: new files `Consumer/K02ArtifactCodecTests.cs` and `Consumer/K02JudgementTests.cs`; K02 cases in `Consumer/PhaseWireConsumerTests.cs`, `Consumer/HostOptionsTests.cs`, `Consumer/ScenarioRebalanceVerificationPlanSourceTests.cs`, `Judge/ConsumerPhaseJudgeTests.cs`, `Host/ConsumerJudgeOptionsTests.cs`.
6. `docs/operations/verifier-contract.md` (lines 97, 128 and 136; 3D.4).
7. Mutation files, only as 3D.5 sets (Q4, re-derived in revision 4), each with a `change` entry: `tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py` (`TARGETS`, M1, and the `source_sha256` and `inventory_sha256` of `CONSUMER_PHASE_EVIDENCE_P1_COHORT`, `_P2_COHORT` and `_P3_COHORT`, lines 1061 and 1062, 1122 and 1123, and 1180 and 1181, M1a; nothing else); `tests/Parchwell.Verifier.Tests/Mutation/test_c5_cohort_source_pins.py` (one `NATIVE_INVENTORIES` pair for the new source hash, under its comment's rule at lines 25 to 30, M1a; nothing else); `tests/Parchwell.Verifier.Tests/Mutation/stryker-c5-config.json` (the end of the `mutate` list, M1); `.github/workflows/verifier-c5-mutation.yml` (one matrix row, M1); `tests/Parchwell.Verifier.Tests/Mutation/test_c5_workflow.py` (the expected job names, the shard count 75 to 76 and the target tables, only as M1 changes them, and the two hashes of lines 2815 and 2816, only as M1a changes them); `infra/scripts/phase/tests/test_workflow.py` (`B10AbruptWorkflowTests.BASE_WORKFLOWS`: the SHA-256 of `verifier-c5-mutation.yml` at the head of `k02-verifier`, and `, and the K02 mutation target of issue #922` appended before the period that ends line 865, the list sentence of the comment above the class; nothing else); `tests/Parchwell.Verifier.Tests/Mutation/c5-sizing-rows.json` (added at `K02_S`, removed in the next commit, M4); `tests/Parchwell.Verifier.Tests/Mutation/layout/922_k02_pertest_qualification.py` (new, M3 and M6); `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py` and `tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py` (the K02 rule and its tests, M6); `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` (M6 and `renew`); `scripts/run-mutation-tests.py` (`SLOW_FIRST` gains the new checker test classes, and nothing else, as approval 7797303466 point 1 allowed); `docs/operations/verifier-mutation.md` (one section, "K02 measurement of the consumer targets", after "C14 measurement of the consumer targets", M7; and the counts of lines 37 and 40, "35 verifier targets" to "36 verifier targets" and each "75" to "76", and nothing else on those lines); `docs/operations/verifier-c5-sizing.md` ("Current campaign" names the K02 campaign, and the C14 paragraph moves under "Earlier consumer-verifier sizing runs", M7). Approval 7797303466 point 1 named `test_c5_workflow.py`'s "cuts, shard names and `mutate` list" and the second companion; pull request 929 removed the companion, so its scope is this list.

### 2.5 Pull request 5: `k02-rehearsal`

1. `infra/scripts/phase/rehearsal.py` (3E.2).
2. `infra/scripts/phase/tests/test_rehearsal.py` (3E.2; the smoke rehearsal tests replaced under section 5's fixture rule).
3. `tests/Parchwell.Enrichment.Tests/Rehearsal/EnrichmentRehearsalHost.cs` and `EnrichmentRehearsalHostTests.cs` (3E.2, the cgroup root variable).
4. `docs/operations/rehearsal.md` (3E.3) and `docs/operations/k02-cpu-smoke.md` (one paragraph, and the two sentences of lines 27 and 29, 3E.3).

`.github/workflows/scenario-rehearsal.yml` does not change: its options already hold K02 (line 19).

### 2.6 Pull request 6: `k02-sizing-workflow`

1. `.github/workflows/verifier-c5-sizing.yml` (protected; AGENTS.md hard safety rule 8): the three values of 3F, and nothing else. Its trigger and its one input stay as they are.
2. `tests/Parchwell.Verifier.Tests/Mutation/test_c5_sizing_rows.py`: the pinned workflow text (lines 340 and 342) and any assertion on the job limit, only to the values of 3F.
3. `docs/operations/verifier-c5-sizing.md`: the paragraph that starts "Each shard has a separate standard `ubuntu-24.04` job." (line 17) states the 3F values and the sentence of 3F.


Paths that must not change in any of the six: `infra/persistent/`, `infra/ephemeral/`, `infra/cluster/`, `results/`, every `expected.yaml` other than `scenarios/K02/expected.yaml`, every `scenario.yaml` other than `scenarios/K02/scenario.yaml`, `scenarios/profiles/`, `src/Parchwell.Kafka/` (no Kafka setting changes: every consumer already has `statistics.interval.ms` 15000, `src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs` line 143), `src/Parchwell.LoadGen/` (it already admits K02 C0 and C1, `LoadGenHostOptions.cs` line 67), `charts/` (the chart already takes the subject limit, smoke plan 3A.5), `infra/scripts/phase/k02_cpu_smoke.py` and its tests, except that one line (2.3 item 7), `.github/workflows/k02-cpu-smoke.yml`, every workflow under `.github/workflows/` other than `scenario.yml` (in `k02-workflow`), `verifier-c5-mutation.yml` (in `k02-verifier`, 3D.5 M1) and `verifier-c5-sizing.yml` (in `k02-sizing-workflow`, 3F), `AGENTS.md` and `CLAUDE.md`. `docs/adr/` and `docs/blueprint.md` change only as 2.1 item 6 sets. `src/Parchwell.Enrichment/` and `src/Parchwell.Scenarios/` change only in `k02-member`; `src/Parchwell.Verifier*/` only in `k02-verifier`; `infra/scripts/phase/rehearsal.py` only in `k02-workflow` (2.3 item 6) and `k02-rehearsal`.

## 3. External contracts

### 3A. `k02-member`

#### 3A.1 Exact content of `scenarios/K02/scenario.yaml`

Lines 1 to 32, 34 and 35 of the file at the base commit stay byte for byte. Line 33 becomes `  window_ms: 480000`. Lines 36 to 41, the two configuration entries, become (the C1 value and the window are Q1 (A), decision 7796614457):

```yaml
    C0:
      processing: cpu_bound
      resource_interval_ms: 1000
      subject_cpu_limit_millicores: 1500
    C1:
      processing: cpu_bound
      resource_interval_ms: 1000
      subject_cpu_limit_millicores: 200
```

The file ends with one LF after the last line. Why these values:
- C0 1500 is the chart's limit (`charts/parchwell/templates/_consumer.tpl` line 73), so C0's subject has the witness's resources and differs from it only in CPU-bound processing. The workflow renders C0 with no limit value, so the chart's resources stay byte-equal to today's (smoke plan 3A.5); the value in the file is what the verifier checks.
- C1 200 (Q1 (A)): in the smoke the subject was throttled in 86.4 % of periods, its longest message took 1.075 s against 0.202 s at 1500 m, it still processed all 300 of its messages within its window, and both members were assigned and revoked twice. At 100 m it processed 166 of about 300, so a repeat's committed frontiers would likely not reach the end within the 30000 ms completion deadline and the repeat would not be counted (inference from ADR-022 "Completion"). At 400 m it was throttled in 57.7 % of periods with no second assignment.
- `window_ms` 480000 (Q1 (A)): the C1 subject's estimated margin to its window end is about 5 to 51 s at 360000 ms and about 125 to 171 s at 480000 ms (Repeat timeline, "C1 margin"). Both configurations use it, as the loader fixes one window per item (`ConsumerProcessingDefinitionReader.cs` line 69; C04 has 420000 and C07 900000, lines 11 and 20). The longer window also lengthens the steady span of 3D.3 by 120 s for both configurations. `k02_cpu_smoke.py`, which reads the packaged K02 window, is not run again under this plan; its member-end cap of 900 s (smoke plan 3B.3) would then have no spare beyond 300 s of readiness, the 480 s window and the 120 s watchdog margin.

#### 3A.2 Loader

`ConsumerProcessingDefinitionReader.ReadCpuEntry` (lines 260 to 278):
- A K02 entry holds exactly three keys: `processing` (the string `cpu_bound`), `resource_interval_ms` (the plain integer 1000) and `subject_cpu_limit_millicores` (a plain integer). A missing or extra key, or a value of another type, is `consumer_processing_shape`; for `subject_cpu_limit_millicores`, a value other than 1500 in C0 or other than the C1 literal of 3A.1 in C1 is `consumer_processing_literal`, at the path `consumer_processing.configurations.<id>.subject_cpu_limit_millicores`. The literals are constants of the reader, keyed by configuration ID, not read from the file.
- `ConsumerProcessingDefinition` (`ScenarioContracts.cs` lines 176 to 180) gains one `init` property: the subject CPU limit in millicores per configuration ID, holding `{C0: 1500, C1: 200}` for K02 and empty for every other item. Its name and type are the implementer's; its doc comment cites ADR-022 Amendment 3 "Subject resources" and this plan.
- The K02 window literal becomes 480000: a new constant beside `C04WindowMs` and `C07WindowMs` (lines 11 and 20), selected for K02 at line 69 as those are for their items; another `window_ms` in a K02 file is `consumer_processing_literal`, as today for every item.
- No new error code.

#### 3A.3 Statistics rows (Q3 (A))

The consumer already receives librdkafka statistics every 15000 ms (`BaselineSettingsCatalog.cs` line 143) through `NativeClientCapture.ConsumerHandler` (`Program.cs` lines 291 to 297). STATISTICS.md v2.16.0 documents no heartbeat counter or heartbeat latency; its `cgrp` object holds the consumer group handler's `state`, `stateage`, `join_state`, `rebalance_age`, `rebalance_cnt`, `rebalance_reason` and `assignment_size` (P1). Confluent.Kafka runs the statistics handler on the thread that calls `Consume`, as a side effect of it (P2).
- WHEN the plan's resource interval is set (K02 only), THEN for each statistics callback the member appends one row of kind `statistics`, through the worker's `Append` under its lock, in addition to the existing native capture, which is unchanged.
- The row has exactly these keys, in this order: `schema_version` 1, `kind` `"statistics"`, `instance_id`, `row_sequence`, `cgrp_state` (string or null), `cgrp_join_state` (string or null), `cgrp_stateage_ms` (integer or null), `cgrp_rebalance_cnt` (integer or null), `cgrp_rebalance_age_ms` (integer or null), `cgrp_rebalance_reason` (string or null, cut to its first 256 UTF-16 units, by the method the `consumer_error` row uses for its reason, `ConsumerRecordCodec.cs` lines 101 to 103, with 256 in place of its 1024), `cgrp_assignment_size` (integer or null), `event_utc` (the time the row is built, the codec's UTC format). A field is null when the JSON has no `cgrp` object, the field is absent, or its value is not the documented type (a JSON string, or a JSON integer within the 64-bit signed range). A callback whose text is not a JSON object appends a row with all seven `cgrp_` fields null. The read never throws to the consume loop.
- No statistics row is appended after the consumer's close returns; a callback after that point is ignored. Statistics rows, like resource rows, decide no validity on their own (ADR-022 Amendment 3 "Resource rows").
- With 15000 ms and a 480000 ms window, a member writes about 33 statistics rows (estimate from the configured values, 2026-12-17), far below the 40000 rows per record blob (`BlobConsumerRecordStore.cs` line 27).
- `docs/adr/ADR-022.md` Amendment 3 "Resource rows" (line 162) gains, at its end, this sentence: "In K02 each member also appends a statistics row for each librdkafka statistics callback it receives, with its instance ID, row sequence number, time, and the consumer group fields `state`, `join_state`, `stateage`, `rebalance_cnt`, `rebalance_age`, `rebalance_reason` and `assignment_size` (Fact: S68); statistics rows decide no validity on their own." ADR-022 "Record" (line 21) lists the row kinds, and Amendment 3 names no statistics row, so the row kind needs this sentence.
- `docs/blueprint.md` section 13, row S68 (line 933): its description becomes "librdkafka v2.16.0 [STATISTICS.md](https://github.com/confluentinc/librdkafka/blob/v2.16.0/STATISTICS.md), top-level fields `msg_cnt` and `msg_size` (lines 59 and 60) and the `cgrp` fields (lines 203 to 213)"; its date column is unchanged.

#### 3A.4 Documentation

`docs/operations/scenario-contract.md` "Consumer processing declarations": the field table gains `| subject_cpu_limit_millicores, K02, C0 | 1500 |` and `| subject_cpu_limit_millicores, K02, C1 | 200 |`; the K02 sentence after the table adds that the subject's CPU limit is the configuration's and the witness keeps the chart's, citing ADR-022 Amendment 3 "Subject resources" and this plan; one sentence states the statistics row of 3A.3.

#### 3A.5 Mutation runtime qualification

`k02-member` changes `src/Parchwell.Scenarios/` (shared mutation inputs) and no mutation target (the four consumer targets are `ConsumerJudgement.cs`, `ConsumerPhaseEvidence.cs`, `ConsumerRepeatExtension.cs` and `C14Judgement.cs`, `tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py` lines 59 to 62). After the cold review clears the pull request, the implementer runs A3. WHEN it reports only shared inputs (`stale_inputs`), THEN it runs `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py renew --head HEAD_SHA --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json --basis "K02 subject limit (issue 922, items/922/plan-k02-run.md): shared inputs only; no consumer target changes."` and commits only what it writes, and A3 then reports `qualified`. WHEN A3 reports a target re-measurement, THEN the implementer stops (section 13). `k02-scenario` follows the same rule if A3 reports shared inputs. This is C14 plan 3A.7's route.

### 3B. `k02-scenario`

#### 3B.1 Exact content of `scenarios/K02/expected.yaml` (Q2, decision 7796614457)

Hari decided this shape in decision 7796614457 points 1 and 2 (Q2; the H1 threshold of one half kept). The implementer commits the block below byte for byte, as it stands at the commit Hari's approval names, with LF line endings and the final newline the block ends with. It reads `counts` and the `k02` key of 3D.3.

```yaml
schema_version: 1
id: K02
subject: >-
  Kubernetes enforces a container's CPU limit by CPU throttling. The research
  catalogue records the claim that throttled librdkafka threads may miss
  heartbeats and exceed session.timeout.ms, so that a consumer short of CPU
  could leave its group with no error; no primary source read links CPU
  throttling to librdkafka heartbeats. On Linux, Environment.ProcessorCount
  returns the CPU utilization limit rounded up to the next whole number when
  that is below the processor count; whether a Kubernetes CPU limit is such a
  limit, and whether the .NET thread pool sizes from it, is not stated. K02
  asks, for a consumer whose CPU-bound processing needs more CPU than its
  limit: is it throttled, does the group rebalance or lose partitions during
  a steady run, does any member record a consumer error, and does
  Environment.ProcessorCount follow the limit?

assessment_rules:
  counted_repeats: complete_valid only
  repeats_per_configuration: 5
  replacements: 0
  evidence: >-
    The verifier consumer block of each repeat: status, counts and k02
    (docs/operations/verifier-contract.md). For the subject and the witness,
    k02 holds what the member's registration recorded at start (cpu_max,
    memory_max, processor_count and the thread pool's minimum and maximum
    worker threads); throttling, the increase of nr_periods, nr_throttled and
    throttled_usec from the member's first to its last resource row;
    steady_events and steady_errors, the member's partition_event rows by kind
    and its consumer_error rows after its last row in the start snapshot and
    before the earliest registration time of any member plus the 480000 ms
    window, so that neither the start nor any member's final close is
    counted; and statistics, the last rebalance_cnt and the distinct
    non-empty rebalance_reason values of its librdkafka statistics rows in
    the same span.
  subject_limit: >-
    The subject's CPU limit is 1500 millicores in C0, the chart's limit, and
    200 millicores in C1. The witness keeps 1500 millicores in both. Every
    member has a 4Gi memory limit. A repeat in which a member's registration
    does not record cgroup v2, the cpu.max of its configured limit and a
    memory.max of 4294967296 is invalid, and a repeat in which a member's pod
    was evicted is invalid (ADR-022 Amendment 3, "Invalid run"); the
    workflow records it with no verifier result, reason consumer_pod_evicted.
  processing: >-
    The subject spends each message's 200 ms processing delay computing on
    the CPU until its process has used 200 ms of CPU time, so a throttled
    subject takes longer per message; the witness waits 200 ms.
  window_policy: >-
    The 480000 ms member window and the 30000 ms completion deadline are
    policy values, not measurements. The window is longer than the C-series
    360000 ms so that the throttled subject can process its share after the
    start line.

configurations:
  C0:
    throttling_at_baseline:
      mode: recorded_only
      value: >-
        Per repeat, k02.subject.throttling and k02.witness.throttling.
  C1:
    H1_subject_throttled:
      question: >-
        Is the subject throttled at 200 millicores under this load?
      holds_when: >-
        All 5 repeats counted, and in each, k02.subject.throttling.nr_throttled
        is at least half of k02.subject.throttling.nr_periods.
      contradicted_when: >-
        All 5 repeats counted, and in at least one,
        k02.subject.throttling.nr_throttled is less than half of
        k02.subject.throttling.nr_periods.
      otherwise: inconclusive
    H2_steady_rebalance:
      question: >-
        While the subject is throttled, does the group rebalance or lose
        partitions during the steady run, when it does not at the baseline?
      holds_when: >-
        H1 holds; all 5 repeats of C0 counted, and in each, every member's
        k02 steady_events assigned + revoked + lost is 0; and in at least one
        counted C1 repeat, some member's k02 steady_events assigned + revoked
        + lost is at least 1.
      contradicted_when: >-
        H1 holds, and in all 5 counted C1 repeats every member's k02
        steady_events assigned + revoked + lost is 0.
      otherwise: inconclusive
    H3_no_error_during_rebalance:
      question: >-
        In a C1 repeat that shows a steady rebalance, does every member record
        no consumer error during the steady run?
      holds_when: >-
        At least one counted C1 repeat shows a steady rebalance (some member's
        k02 steady_events assigned + revoked + lost >= 1), and in every such
        repeat every member's k02 steady_errors.rows is 0.
      contradicted_when: >-
        In at least one counted C1 repeat that shows a steady rebalance, some
        member's k02 steady_errors.rows is at least 1.
      otherwise: not_tested
    H4_partitions_lost:
      mode: recorded_only
      value: >-
        Per repeat, k02 steady_events.lost of each member. A session timeout
        on the coordinator would show as a lost assignment (inference from the
        client's lost-partitions handler); a cooperative or eager rebalance
        as revoked and assigned rows.
    statistics:
      mode: recorded_only
      value: >-
        Per repeat and member, k02 statistics: the last rebalance_cnt and the
        distinct rebalance_reason values in the steady span.
  both:
    H5_processor_count:
      question: >-
        Does Environment.ProcessorCount follow the CPU limit, rounded up?
      holds_when: >-
        All 5 repeats of C0 and of C1 counted, and in each, the witness's
        k02 processor_count is 2, the subject's is 2 in C0 and 1 in C1.
      contradicted_when: >-
        All 5 repeats of C0 and of C1 counted, and in at least one, a member's
        k02 processor_count differs from that.
      otherwise: inconclusive
    thread_pool:
      mode: recorded_only
      value: >-
        Per repeat and member, k02 thread_pool_min_worker_threads and
        thread_pool_max_worker_threads.
    steady_errors_at_baseline:
      mode: recorded_only
      value: Per C0 repeat, k02 steady_errors of each member.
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
      value: counts.processed_again per repeat

verdict:
  confirmed_when: H1 holds and H5 holds.
  contradicted_when: H1 holds and H5 is contradicted.
  untestable_when: >-
    H1 is contradicted, because the subject was not throttled at 200
    millicores under this load.
  no_verdict_when: >-
    fewer than 5 repeats of either configuration are counted, or H1 is
    inconclusive; the run is investigated, not published.
  smoke_run: never published as a result; it gives no verdict.
  separate_lines: >-
    H2, H3 and H4 with their counts, the statistics, the thread pool sizes,
    the baseline throttling and errors, the committed_never_processed
    finding and processed_again are published on their own lines and do not
    change the verdict.
  text_must_state:
    - The subject limits, processing and window policy in assessment_rules.
    - >-
      The verdict covers the documented half of the item, ProcessorCount
      under a CPU limit. The heartbeat half has no documented expectation:
      H2 and H3 report what happened at two limits, and no primary source
      read links CPU throttling to librdkafka heartbeats.
    - >-
      Missed heartbeats are not observed directly: librdkafka's statistics
      document no heartbeat counter or latency. A steady rebalance or lost
      assignment, with the rebalance reason librdkafka reports, is the
      evidence; that a late heartbeat caused it is inference.
    - >-
      The workload is synthetic: 4 messages per second for 150 s with 200 ms
      of CPU-bound processing per message on the subject. Production-shaped
      CPU load is not tested (docs/blueprint.md section 12, K02 note).
    - >-
      Only 1500 and 200 millicores are tested on the subject; every other
      CPU limit is not tested (docs/blueprint.md section 12, K02 note). The
      witness keeps 1500 millicores, so a rebalance shows the effect of one
      throttled member, not of a throttled group.
    - >-
      Each node is a Standard_D4ds_v5 with 4 vCPUs, so the processor count
      is the limit rounded up, not the node's count, only because the limit
      is below 4 cores.

sources:
  - https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/
  - https://learn.microsoft.com/en-us/dotnet/api/system.environment.processorcount
  - https://github.com/torvalds/linux/blob/e1a93c1918306748a44cba93fdb3acc0cbfc2c68/Documentation/admin-guide/cgroup-v2.rst
  - https://github.com/confluentinc/librdkafka/blob/v2.16.0/STATISTICS.md
  - https://github.com/confluentinc/librdkafka/blob/v2.16.0/CONFIGURATION.md
  - https://learn.microsoft.com/en-us/azure/virtual-machines/sizes/general-purpose/ddsv5-series
```

Why this shape (Q2, decided as revision 2 recommended):
- The verdict rests on H5, the one half with a documented expectation (S60), and on H1, which shows that C1's condition held. The heartbeat half (H2, H3) has none (ADR-022 Amendment 3 consequence: "The result reports what happened at two limits"), so it is published on its own lines as C04 publishes H1 and H2 (`scenarios/C04/expected.yaml` `separate_lines`). Hari chose this over making H2 and H3 the verdict (Q2).
- H1's threshold, half of the periods, is a policy value that Hari kept (decision 7796614457 point 2): the smoke's 200 m trial showed 86.4 % and 400 m 57.7 % (section 1). The smoke ran a 360000 ms window. Under Q1 (A) each member runs about 120 s longer, mostly after the subject has processed its share, and idle periods count in `nr_periods` (smoke trial 3: 3366 periods over 360.6 s of resource rows). If every added 100 ms period counted and none was throttled, the 200 m share would fall from 86.4 % to about 63.9 % (2956 of 4623; computed by script on 2026-12-17 from one smoke trial; an estimate, not a measurement), still above half. H2's baseline condition keeps a rebalance that C0 also shows from being credited to throttling.
- The node size is from `infra/cluster/aks.tf` lines 43 to 55 (`Standard_D4ds_v5`, the `workload` pool); 4 vCPUs is from the Ddsv5 size page (read 2026-12-17); the node's own count was not read.
- The `subject` text paraphrases S59, S60 and the research catalogue rows K-14 and K-15 (`docs/research/kubernetes-kafka-clients.md` lines 39 and 40; "Not found in a primary source", line 91).

### 3C. `k02-workflow`

#### 3C.1 Workflow and its pin

`.github/workflows/scenario.yml`, and nothing else in it:
- The `scenario` input's options (lines 10 to 26) gain `- K02` after `- C14` (line 22).
- Each of lines 87 and 546: `|| inputs.scenario == 'K02'` is appended inside the parenthesised list, after `inputs.scenario == 'C14'`.
- Each of lines 235, 245 and 262: `|| inputs.scenario == 'K02' && 'k02-C0'` is inserted after `inputs.scenario == 'C14' && 'c14-C0'`; each of lines 723, 733 and 750: `|| inputs.scenario == 'K02' && 'k02-C1'` after `inputs.scenario == 'C14' && 'c14-C1'`.
- Line 303: `&& inputs.scenario != 'K02'` is inserted after `inputs.scenario != 'C14'`.
- Line 580: the case pattern becomes `B04|B10|C03|C10|C01|C18|C06|C04|C02|C07|C14|K02)`.

The triggers do not change (`workflow_dispatch` only; AGENTS.md hard safety rules 8 and 9). `infra/scripts/lifecycle/check-offline.sh` line 82: the pinned options list gains `'K02'` after `'C14'`, and nothing else in the file changes.

#### 3C.2 Subject CPU limit at render

`consumer_repeat.py` gains one constant, `SUBJECT_CPU_LIMITS = {("K02", "C1"): 200}` (millicores; name the implementer's), with a comment citing 3A.1. In `start_member` (line 1364), WHEN the mode is `consumer-subject` and `(scenario, phase)` is a key of that constant, THEN `self.p.render(mode, repeat, subject_cpu_limit_millicores=<value>)`; otherwise `self.p.render(mode, repeat)` exactly as today. K02 C0 passes no value, so its subject has the chart's resources, 1500 m. No other mode, scenario or phase passes the keyword, so every other render is unchanged, and `Phase.values` keeps refusing it outside a K02 subject (line 700).

#### 3C.3 Eviction

After `finish_member` collects a member of a K02 repeat (`lifecycle.sh collect-job` writes `<artifacts>/<job>/pods.json`, `infra/scripts/lifecycle/lifecycle.sh` lines 304 to 307), the repeat reads that file. WHEN any pod object in its `items` has `status.reason` equal to the string `Evicted`, THEN the repeat's verify is not attempted, with `skip_reason` `consumer_pod_evicted` (constant `POD_EVICTED`, beside `PAUSE_FAILED` at line 127), as a failed pause skips it (lines 593 to 602), unless `WAIT_EXHAUSTED` applies, which keeps its precedence. A missing or malformed `pods.json` is not an eviction (collect-job already records `pod_read_failed`, `invalid_pod_json` or `no_pods` as gaps, lines 289 to 307). This implements ADR-022 Amendment 3 "Invalid run", "any member's pod evidence shows the pod was evicted from its node", for K02 only: the repeat has no verifier result, as C04's failed pause has none (ADR-022 Amendment 1 "Pause"). Other scenarios are unchanged.

#### 3C.4 Race-free record poll

`ConsumerRepeats.poll` (lines 1500 to 1508) reads each record blob with a new method of `ConsumerRepeats`, not `self.p.download_blob`: the read of smoke plan R3.4.1, which `k02_cpu_smoke.py` `Smoke.read_range` (lines 450 to 480) implements, with `CONTAINER` (`consumer-record`, line 42) and `RECORD_BLOB_MAXIMUM`: `show` with `--query properties`, L = `contentLength`, failure unless L is an `int` with 0 <= L <= `RECORD_BLOB_MAXIMUM`; WHEN L is 0, no download; WHEN L > 0, `az storage blob download ... --start-range 0 --end-range <L-1> --overwrite false --only-show-errors -o none`, failure unless exit 0 and the file's size is L; the partial file removed on every path; no exception escapes. Both commands go through `self.p.run`, so `self.p.command_deadline` still bounds them. A failed read gives `download_failed`, as today. The command lines are byte-equal to `Smoke.read_range`'s, so the rehearsal emulator's range form answers them (`rehearsal.py` `Emulator.blob`, lines 514 to 564).

This applies to every consumer scenario's poll, not K02 only. Choice (docs/agents/factory.md "Act or ask": reversible, supported by evidence): an append blob's existing bytes never change (smoke plan S68), so the first L bytes are the rows the old read returned whenever it succeeded, and the race the smoke measured (smoke plan R3.1: about 16 % of downloads succeeded with resource rows appended every second) exists for any member that appends during readiness. One read path keeps one emulator form in use. `k02_cpu_smoke.py` is not changed and keeps its own copy. `Phase.download_blob` is unchanged and still reads every other blob.

#### 3C.5 Archive

- `archive.py`: `CONSUMER_SCENARIOS` (line 312) gains `'K02'` at its end; `manifest_run`'s `allowed` (line 2411) gains `'K02': ('C0', 'C1')` after `'C18'`; the run-id prefix map (line 2420) gains `'K02': 'k02'` after `'C18': 'c18'`. K02 takes the generic repeat modes (lines 2186 to 2188).
- `archive_pack.py` line 40: the inline tuple gains `'K02'` at its end.
- Nothing else: the archive copies record blobs by name and checks only identity fields of a registration (`archive.py` lines 1277 to 1363 and 1285 to 1295), so `resource` and `statistics` rows and the six K02 registration keys are no gap. A K02 member writes no kill, stop, overlap or pause file.

#### 3C.6 Rehearsal phases until pull request 5

`Rehearsal.phases` (`rehearsal.py` lines 701 to 703) returns `["C0"]` for `SMOKE_SCENARIO` and `list(self.scenarios[selected])` for every other scenario, so that a `Rehearsal K02` keeps rehearsing the smoke once, as phase C0, after `SCENARIOS` gains K02 C1. `k02-rehearsal` removes this branch (3E.2).

### 3D. `k02-verifier`

#### 3D.1 Admission and plan

- `ConsumerPlanValidation.IsConsumerScenario` (line 67) gains `"K02"`; its users (`VerifierHostOptionsValidator.cs` lines 51, 53, 89 and 406; `JudgeHandler.cs` line 47; `PhaseCandidateCodec.cs` line 70; `Program.cs` line 186; `StartLineHandler.cs` line 31; `RegisteredProducerConfigurationResolver.cs` line 22) then admit it. The message at `VerifierHostOptionsValidator.cs` line 53 names K02 after C18.
- A new predicate `IsCpuScenario(scenario)`, true for K02 only, beside `IsRebalanceScenario` (line 70). K02 is not a stop, rebalance, overlap, zombie or fenced scenario.
- `PhaseWireCodec.MatchesPhaseConfiguration` (lines 349 to 351) admits K02 with phase C0 or C1 and the configuration equal to the phase.
- `ScenarioConsumerVerificationPlanSource` (line 25) admits K02 C0 and C1, with a K02 branch before the fallback at lines 63 to 64: the window is the definition's `WindowMs` (480000, 3A.2), no kill count, no stop, no slow message, no rebalance window, the member settings from the scenario file as for every consumer item (lines 35 to 45; K02 configurations are `{}`), and one new plan field: the subject's CPU limit in millicores from the definition (3A.2). The plan carries `RebalanceWindowMs` null, so C04's `RebalanceBlock` does not run.
- `Parchwell.Verifier.csproj` packages `scenarios/K02/scenario.yaml`.

#### 3D.2 Records and limits fidelity

`ConsumerArtifactCodec` and `ConsumerArtifactReader`:
- R1. WHEN the registration's `scenario_id` is `K02`, THEN its closed key set is the existing one plus exactly `cgroup_v2` (boolean), `cpu_max` (string or null), `memory_max` (string or null), `processor_count`, `thread_pool_min_worker_threads` and `thread_pool_max_worker_threads` (each an integer from 1 to 2147483647); a K02 registration without them, or another scenario's with any of them, fails the shape as today (`consumer_registration_invalid`). `ConsumerRegistration` (`ConsumerArtifacts.cs` lines 3 to 6) gains the six as nullable fields, null for every other scenario. The writer's shape is `ConsumerRecordCodec.cs` lines 32 to 44.
- R2. WHEN the registration is K02, THEN the row-kind switch also admits `resource` (exactly the keys of `ConsumerRecordCodec.Resource`, lines 75 to 80: the common prefix, `usage_usec`, `nr_periods`, `nr_throttled`, `throttled_usec`, each a nonnegative integer or null, and `event_utc`) and `statistics` (exactly the keys of 3A.3, each of the stated type or null), and `consumer_error` (as for C04 and C14: `errorRecords` at line 24 includes K02). A K02 record with a stop receipt or a shutdown mode is invalid, by the existing rule at line 27. For every other scenario a `resource` or `statistics` row is `consumer_row_kind` as today.
- R3. Limits fidelity, in `K02Judgement.MemberReasons`, called from the member loop as C14's is (`ConsumerJudgement.cs` line 66): WHEN a K02 member's registration has `cgroup_v2` other than true, or `memory_max` other than `"4294967296"`, or `cpu_max` other than the expected string, THEN the repeat is invalid with reason `consumer_configuration_mismatch` and a diagnostic whose detail is `Field:cgroup_v2`, `Field:memory_max` or `Field:cpu_max`. The expected `cpu_max` is `"<L*100> 100000"` with L the plan's subject limit (3D.1) for the subject, and `"150000 100000"` for the witness (the chart's `1500m`, `_consumer.tpl` line 73; a verifier constant). So C0 expects `"150000 100000"` for both, and C1 with 200 expects `"20000 100000"` for the subject. Basis for the format: S61 `cpu.max` "$MAX $PERIOD"; the smoke read `20000 100000` at 200 m and `150000 100000` at 1500 m (section 1). This implements ADR-022 Amendment 3 "Configuration fidelity" and its first "Invalid run" bullet with the existing reason; no reason name is added.

#### 3D.3 Block key `k02`

A complete_valid K02 block carries one more key, `k02`, after every existing key, built by `K02Judgement.Block`, called after the existing block builders (`ConsumerJudgement.cs` line 145 is C14's call). Its shape, pinned (J3 checks it):

```
"k02": {
  "subject": <member>,
  "witness": <member>
}
<member> = {
  "cgroup_v2": bool, "cpu_max": string|null, "memory_max": string|null,
  "processor_count": int, "thread_pool_min_worker_threads": int, "thread_pool_max_worker_threads": int,
  "throttling": {"resource_rows": int, "usage_usec": int|null, "nr_periods": int|null, "nr_throttled": int|null, "throttled_usec": int|null},
  "processing": {"rows": int, "duration_microseconds_max": int|null},
  "steady_events": {"assigned": int, "revoked": int, "lost": int},
  "steady_errors": {"rows": int, "fatal_rows": int, "codes": [int, ...]},
  "statistics": {"rows": int, "last_rebalance_cnt": int|null, "rebalance_reasons": [string, ...]}
}
```

- The six registration values are copied from the member's registration.
- `throttling`: `resource_rows` is the count of the member's `resource` rows. Each of the four counters is the last minus the first (by row sequence) of the member's `resource` rows, or null when it has fewer than two, either value is null, or the difference is negative.
- `processing`: the count of `processed` rows and the largest `processing_ended_utc` minus `processing_started_utc` over them, floored to microseconds, or null with no row.
- Span: a row is in the member's steady span when its row sequence is greater than the member's `SecondReadLastRowSequence` in the start snapshot (as C02's `steady_run`, `ConsumerJudgement.cs` lines 265 to 279) and its time is before B, the earliest `registered_utc` of the two members plus the plan's window (480000 ms), as C04's boundary (`ConsumerJudgement.cs` line 456).
- `steady_events`: the member's `partition_event` rows in its span, by `event`.
- `steady_errors`: the member's `consumer_error` rows in its span: `rows`, `fatal_rows` (those with the fatal flag), and `codes`, the distinct error codes, ascending, at most 64.
- `statistics`: `rows`, the member's `statistics` rows in its span; `last_rebalance_cnt`, the `cgrp_rebalance_cnt` of the last of them (by row sequence) whose value is not null, or null; `rebalance_reasons`, the distinct non-empty `cgrp_rebalance_reason` values among them, ordinal ascending, at most 16.
- `ConsumerPhaseEvidence`: a predicate `CarriesK02` (K02), a name list `K02Names` = `["k02"]` declared as a property after `C14ReasonNames` (line 78), so the bytes before it, which the typed cohorts pin, do not change (C14 plan 3D.6 M1; `ConsumerPhaseEvidence.cs` lines 62 to 72); the expected key set (lines 142 to 154) adds `k02` for a complete_valid K02 block; a validator checks the shape above, closed at every level, integers nonnegative, `codes` and `rebalance_reasons` sorted and unique, and `subject` and `witness` the only members; the projection (lines 491 to 507) writes `k02` after the C14 or overlap group. An invalid or incomplete K02 block has no `k02` key.

#### 3D.4 Contract text

`docs/operations/verifier-contract.md`: line 97 names K02 among the consumer pairs; line 128 gains one K02 passage after the C04 passage (the registration keys and row kinds of 3D.2, the limits fidelity rule, the `k02` key of 3D.3 with its span, and that J3 checks its shape), and the J10 sentence names K02; line 136 names `k02` last in the projection order.

#### 3D.5 Mutation route (Q4, re-derived for pull request 929)

What changed. Pull request 929 (issue 914) merged after revision 3's base. On `main` at the base commit, C5 mutation is one workflow, `.github/workflows/verifier-c5-mutation.yml`, whose `mutation` job matrix lists the 75 shards of `SHARDS` (from line 26, `consumer-c14` last at line 175; docs/operations/verifier-mutation.md line 37), with `coverage-analysis` `perTest` on Stryker.NET 5.2.0. The two companion workflows, `c5_resize.py` and the coverage trial workflow that measured the perTest receipts are deleted (pull request 929 description; `git diff --stat 72ad2895 05ba275`). Every shard's estimate is bound to a measurement at one of the two commits of `PERTEST_MEASUREMENT_COMMITS` (`c5_runtime.py` lines 397 to 400), and `budget_seconds` is 4500 (`c5-runtime-qualification.json`; docs/operations/verifier-mutation.md line 74). The consumer targets now have 18 shards: `consumer-judgement` (one span, estimate 2102 s), `consumer-phase-evidence` (15 shards: three typed cohort groups of eight shards, `-p4` to `-p9` and `-crossing`; estimates 108 to 2532 s), `consumer-repeat-extension` and `consumer-c14` (one each) (`c5_workflow.py` lines 59 to 62 and 71; the qualification records, read by script on 2026-12-17). Revision 3's M1 to M7, which pinned the C14 rule's companion layout, a 1400 s aim and a 2650 s receipt ceiling, no longer describe a route on `main`.

Why the route still needs a measurement. `k02-verifier` changes two target sources, `ConsumerJudgement.cs` (two hook calls and admission, 3D.1 and 3D.3) and `ConsumerPhaseEvidence.cs` (3D.3), and adds a third, `K02Judgement.cs`. A changed target source is `stale_inputs` for each of its shards (`c5_runtime.py` `provenance_errors`, line 2161), and `renew` refuses a changed target source (docs/operations/verifier-mutation.md line 94: "It refuses a changed target source"), so the 16 shards of the two changed targets and the new target's shard need fresh hosted timing. The other 59 shards keep their records; their contexts see only shared-input changes, which `renew` handles, and three non-renewable changes (the runner, the workflow and the Stryker configuration, `NON_RENEWABLE`, line 386), which the K02 rule admits (M6). So a sizing run is still needed: one, of 17 rows.

The route, with K02 in place of the C14 rule:
- M1. Layout. `TARGETS` in `c5_workflow.py` gains `"consumer-k02": ("VerifyRun/Consumer/Judgement/K02Judgement.cs", 1)` after `consumer-c14`, so the new shard is `consumer-k02`. `PRIMARY_CUTS` does not change: no cut is added, moved or removed. The `mutate` list of `stryker-c5-config.json` gains `"VerifyRun/Consumer/Judgement/K02Judgement.cs"` at its end, after the C14 entry (line 52, the last entry). `verifier-c5-mutation.yml` gains one matrix row, `- shard: consumer-k02` with `target: VerifyRun/Consumer/Judgement/K02Judgement.cs`, after the `consumer-c14` row, so it lists 76 shards; `CAMPAIGN_LIMITS[WORKFLOW]` (178, line 330) does not change. Every byte of `ConsumerPhaseEvidence.cs` before its typed cohorts stays as it is (3D.3); the cohorts' `source_sha256` pins and literals change only as the layout script of M3 computes them (docs/agents/factory-scenarios.md "Cohort source pins").
- M1a. Cohort pins and native inventory. `k02-verifier` changes `ConsumerPhaseEvidence.cs`, so the three typed cohorts' `source_sha256` (the SHA-256 of the new file) and `inventory_sha256` change, or `resolve_cohort` fails each cohort shard with "cohort source mismatch" or "cohort native geometry mismatch" (`c5_workflow.py` lines 1247 and 1250), as C14's first sizing run did ([#846 decision 7652305904](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7652305904) point 1). The bootstrap offsets and reference identities do not change, because every byte before the cohorts stays (M1). Before committing `K02_S`, on a clean committed checkout of the candidate source, the implementer takes the new inventory as `test_c5_cohort_source_pins.py` lines 25 to 30 require: it runs the bootstrap invocation of one cohort mutant (the cohort shard's `config.json` `mutate` entry of that one mutant), reads its report with `workflow.report_records`, and takes `native_inventory_digest(rows)`. It writes that value as `inventory_sha256` of the three cohorts, the new file's SHA-256 as their `source_sha256`, the pair in `NATIVE_INVENTORIES`, and both hashes in `test_c5_workflow.py` lines 2815 and 2816, all through the layout script of M3, which prints them and the command that produced the report. At most two local bootstrap invocations; exhaustion: push -wip and hand off to the next session (docs/agents/pull-requests.md rule 11). A report whose inventory needs any change to the cohort definitions other than those two hashes is a stop (section 13).
- M2. Rows. The sizing rows are exactly the 17 shards of the three targets at `K02_S`: `consumer-judgement`, the 15 `consumer-phase-evidence` shards and `consumer-k02`, in `SHARDS` order, each with its target and the target's SHA-256 at `K02_S`.
- M3. Layout script. `tests/Parchwell.Verifier.Tests/Mutation/layout/922_k02_pertest_qualification.py` (docs/agents/factory-scenarios.md "Layout scripts"), on the model of `914_c5_pertest_qualification.py`: it prints the cohort pins, the rows of M2 and, from the sizing run's artifacts in a directory given as an argument, each named by run ID and artifact name and checked against the SHA-256 GitHub lists, the 17 records and timing evidence of M6. Each estimate is its receipt's elapsed seconds, rounded up, as the 914 records are (for example 2101.469 s to 2102).
- M4. Source commit. The implementer commits M1, the rows file and the script at a source commit `K02_S` on the `k02-verifier` branch, runs `test_c5_*.py` on a clean full-history checkout of it (A1; docs/agents/factory-scenarios.md "Cohort source pins"), and hands off for the sizing dispatch (Q9 item 1). The next commit removes `c5-sizing-rows.json`.
- M5. Sizing. One `verifier-c5-sizing.yml` dispatch on `main`, after `k02-sizing-workflow` has merged (3F), with `source_sha` `K02_S`: 17 shard jobs, each `local-shard --suite fast` under the 3F deadlines. Each receipt is judged against the limit of Q8.
- M6. Checker. `c5_runtime.py` gains a K02 rule, with its tests in `test_c5_runtime.py` and their classes in `SLOW_FIRST`. The rule: (1) `K02_S` and `K02_RECEIPTS` (the 17 receipt digests) are constants filled by the script of M3; while either is None the rule never applies; (2) a shard of the three targets whose record names `K02_S` as its source commit links to its receipt as the 914 records link to theirs, with the receipt's elapsed seconds within the limit of Q8 and at most the record's `estimated_seconds`, and `observed_workers` 1 or 2; (3) at a head that descends from `K02_S`, the runner, `verifier-c5-mutation.yml` and `stryker-c5-config.json` may differ from the 914 pins (`PERTEST_MIGRATION_SHARED_PINS`, lines 401 to 407) only by M1's and M1a's changes, checked by pinning their hashes at `K02_S` and requiring byte-equality at the head; (4) no other shard, cut, cohort, budget or path is admitted. The existing rules and `consumer_timing_within_limits` (line 3413) do not change. Then `renew` once, with the basis "K02 verifier (issue 922, items/922/plan-k02-run.md 3D.5): shared inputs only; the three targets are measured at K02_S.", and A3 reports `qualified` at the head before the pull request is published for merge.
- M7. Records. `docs/operations/verifier-mutation.md` gains "K02 measurement of the consumer targets": the layout of M1, the run link, the slowest receipt, and the 17 records' derivation by the script of M3; "Current campaign" of `docs/operations/verifier-c5-sizing.md` names the K02 campaign, and its C14 paragraph moves under "Earlier consumer-verifier sizing runs".
- M8. Acceptance after merge: one `verifier-c5-mutation.yml` run on `main`, `suite: fast` (Q9 item 2). It passes when its `summary.json` names a `main` commit whose history includes the merge of `k02-verifier`, with `measurement_complete: true` and `break_passed: true` (docs/agents/factory-scenarios.md line 20), and `c5_campaign.py terminal` reports on it (docs/operations/verifier-mutation.md line 41). No `scenario.yml` dispatch until it passes.

The checker code, test names and the script's internals are the implementer's; this plan pins the layout, the rows, the limit, the runs and the stops. WHEN the K02 rule needs a change to `c5_runtime.py` outside the K02 rule and its tests, or a non-renewable input other than those M1 names changes, or a receipt is above the limit of Q8 so that a cut is needed, THEN the implementer stops (section 13).

### 3E. `k02-rehearsal`

#### 3E.1 What the rehearsal must drive

One repeat each of K02 C0 and C1 through `ConsumerRepeats.repeat`, the start line, the load, both member ends, verify and judge, against the local broker and the emulator, counted when both verifier statuses are `complete_valid` (`rehearsal.py` `judge`, lines 888 to 904), as for C14.

#### 3E.2 Runner and host

- `rehearsal.py`: `SMOKE_SCENARIO` (line 32), `SMOKE_EVIDENCE` (line 33), `smoke_module` (lines 85 to 92), `smoke`, `smoke_reasons` and `rehearse_smoke` (lines 824 to 861), the branch in `repeat` (lines 864 to 865) and the `phases` branch of 3C.6 are removed, and the docstring (lines 3 to 5) no longer names the smoke. K02 then takes the scenario path for C0 and C1.
- The cgroup files. A rehearsal member runs on the runner host, whose own cgroup has no `cpu.max` of the member's limit, so the limits fidelity of 3D.2 R3 would fail every repeat. For each K02 member host it starts, the runner writes a directory under the repeat's private directory holding `cgroup.controllers` (empty), `cpu.max` (`"<L*100> 100000\n"` with L the millicores of the rendered container's `resources.limits.cpu`), `memory.max` (the bytes of `resources.limits.memory`, `4Gi` = `4294967296`, followed by `\n`) and `cpu.stat` (the four keys with value 0, one per line), and passes its path in a new variable `PARCHWELL_REHEARSAL_CGROUP`. `EnrichmentRehearsalHost` registers `new CgroupReader(<that path>)` as the `ICgroupReader` when the variable is set (`Program.cs` line 304 uses `TryAddSingleton`, so the host's registration wins), and the production reader otherwise. A limit the runner cannot read from the rendered Job makes it write no directory and pass no variable, so the fidelity check fails that repeat.
- What a K02 rehearsal can and cannot show: it shows that the scenario's sequence, the subject limit's render, the eviction read when `pods.json` is missing (the emulator's `collect-job` writes only the host's logs, `rehearsal.py` lines 375 to 384), which 3C.3 treats as no eviction, the range read, the member's statistics rows (the local broker emits statistics, inference from P1), the verifier's admission, fidelity and `k02` key, and the archive admission work end to end. It cannot show a CPU limit, throttling (the cgroup files it writes hold zeros), `ProcessorCount` under a limit (the host's own count), eviction, or Event Hubs' group behaviour (the broker is Apache Kafka, docs/operations/rehearsal.md "Limits"). A rehearsal is never evidence about K02.

#### 3E.3 Rehearsal documentation

`docs/operations/rehearsal.md`: "The runner" drops the K02 smoke sentence and states the K02 cgroup directory and variable; "Limits" replaces the K02 smoke line with "A K02 rehearsal writes each member's cgroup files from its rendered limits, with zero counters; it shows the scenario's path, not throttling or `ProcessorCount` under a limit." `docs/operations/k02-cpu-smoke.md` gains one paragraph: from pull request 5 of plan k02-run, `Rehearsal K02` rehearses the scenario, and its success also satisfies the smoke workflow's gate (`phase.py` `require_rehearsal`, lines 1876 to 1878, matches the title only). Lines 27 and 29 change only in their window sentences (continuation 7798397586 item 3; handoff 7798084149). Line 27's last sentence becomes: "The expected time was about 10 min per trial with the 360 s window of the 2026-12-16 runs (estimate, 2026-12-15, from that window plus readiness and collection; not measured); from pull request 1 of plan k02-run the packaged K02 window is 480 s, which adds about 2 min (estimate, 2026-12-17, from the 120 s difference)." Line 29's first two sentences become: "Whether the load falls inside both members' windows is not guaranteed. The windows start before readiness, and the 150 s of load lies inside both only when the time from the later member's `Subscribe` to the start of the load is at most the window less 150 s: 210 s with the 360 s window of the 2026-12-16 runs, and 330 s with the 480 s window that pull request 1 of plan k02-run packages (computed by script)." The rest of both lines, including the 900 s member cap and the 4410 s worst case, is unchanged: the smoke is not run again under this plan (3A.1).

### 3F. `k02-sizing-workflow`

The sizing workflow on `main` measures with the full mutation suite under an inner deadline of 2650 s, an outer one of 2690 s and a 50-minute job (`verifier-c5-sizing.yml` lines 64 and 122 to 124). The perTest receipts that qualify the acceptance layout were measured with the fast suite, which is the suite of acceptance runs (docs/operations/verifier-mutation.md "Full-suite check before publication" step 5), by `local-shard` with a 16200 s inner deadline in a 300-minute job of the deleted coverage trial workflow (`verifier-c5-coverage-trial.yml` lines 18 and 201 to 209 at `72ad2895`). Their consumer shards took up to 2532 s (3D.5). A full-suite measurement under 2650 s is therefore not shown to complete for the consumer shards, and it would not measure the configuration that acceptance runs (inference from those sources; not measured).

Under Q7 (A), the `diagnostic` job changes in exactly three values:
- the measuring command runs `local-shard` with `--timeout 4500 --suite fast` in place of `--timeout 2650 --suite full`;
- its wrapper is `timeout --signal=TERM --kill-after=10s 4540s` in place of `2690s`;
- the job's `timeout-minutes` is `90` in place of `50`.

4500 s is the perTest `budget_seconds` (3D.5); 4540 s keeps the existing 40 s between inner and outer deadline; 90 minutes keeps the existing room for checkout, restore and upload (50 minutes for a 2690 s step leaves about 5 minutes; 90 for 4540 leaves about 14; computed by script, 2026-12-17). The trigger, the `source_sha` input, the permissions, the `rows` job and the upload steps do not change, so the workflow still uses no environment, secrets or Azure. `docs/operations/verifier-c5-sizing.md` line 17: "Its inner deadline is 2,650 seconds, the outer deadline including the termination grace is 2,700 seconds, and the job limit is 50 minutes." becomes "Its inner deadline is 4,500 seconds, the outer deadline including the termination grace is 4,550 seconds, and the job limit is 90 minutes." (the 10 s `--kill-after` grace counted, as today), and the paragraph adds: "Since issue 922, the diagnostic measures the fast suite, the suite of acceptance runs, because the perTest qualification of issue 914 is bound to fast-suite receipts." That pull request changes no mutation input (`WORKFLOW` is `verifier-c5-mutation.yml` only, `c5_runtime.py` line 328), so A3 reports `not_applicable` on it.

## 4. Requirements

### 4A. `k02-member`
- R1-1. WHEN the loader reads 3A.1's file, THEN the definition's subject CPU limits are {C0: 1500, C1: 200}, its window is 480000, its CPU-bound set and resource intervals are unchanged, and every other item's limits are empty.
- R1-2. WHEN a K02 entry lacks `subject_cpu_limit_millicores`, has a fourth key, or holds a non-integer there, THEN `consumer_processing_shape`; WHEN it holds another integer, THEN `consumer_processing_literal` at that key's path.
- R1-3. WHEN a K02 member receives a statistics callback before its close returns, THEN it appends exactly one `statistics` row of 3A.3's keys and order, with `row_sequence` dense among all its rows; WHEN after, THEN none.
- R1-4. WHEN the callback text lacks `cgrp`, a field, or holds a value of another type, or is not a JSON object, THEN the affected fields are null and no exception reaches the consume loop.
- R1-5. WHEN the member is not K02, THEN no `statistics` row is written and the native capture is unchanged.
- R1-6. The ADR-022 and S68 texts are exactly 3A.3's.

### 4B. `k02-scenario`
- R2-1. `scenarios/K02/expected.yaml` equals the approved block byte for byte, and its SHA-256 test passes.

### 4C. `k02-workflow`
- R3-1. `scenario.yml` and `check-offline.sh` change exactly as 3C.1 sets; `check-offline.sh` passes.
- R3-2. WHEN a K02 C1 subject is started, THEN render gets `subject_cpu_limit_millicores` 200; WHEN a K02 C0 subject, a witness, or any other scenario's member, THEN render gets no such keyword.
- R3-3. WHEN a collected K02 member's `pods.json` holds a pod with `status.reason` `Evicted`, THEN verify is not attempted and its record's reason is `consumer_pod_evicted`; WHEN the file is missing, malformed or holds no eviction, THEN verify runs as today; WHEN wait exhaustion also applies, THEN the reason is `consumer_wait_exhausted` (the existing `WAIT_EXHAUSTED`).
- R3-4. WHEN `poll` reads a record blob that grows between `show` and `download`, THEN it returns the rows of the first L bytes with no `download_failed`; WHEN L is 0, THEN no download runs; WHEN `show` or the download fails, or the size is not L, THEN `download_failed` and no partial file remains.
- R3-5. `phase.py` `SCENARIOS["K02"]` is `{"C0": "C0", "C1": "C1"}`; `worst_case_seconds("K02")` equals `worst_case_seconds("C01")` and is at most `CONSUMER_REPEAT_RESERVE_SECONDS`; `budget("K02")` returns the default pair.
- R3-6. The archive admits K02 C0 and C1 with run prefix `k02`, and `archive_pack` requires the `enrichment` image for K02.
- R3-7. `Rehearsal.phases("K02")` is `["C0"]` until `k02-rehearsal`.

### 4D. `k02-verifier`
- R4-1. Options, the phase wire codec, the plan source and the packaged file admit K02 C0 and C1; the plan's subject limit is the definition's.
- R4-2. A K02 registration with the six keys is read; without one of them, or another scenario's registration with one, is `consumer_registration_invalid`.
- R4-3. A K02 record's `resource`, `statistics` and `consumer_error` rows are read; malformed ones make the record `consumer_record_invalid`; another scenario's `resource` or `statistics` row is `consumer_record_invalid`.
- R4-4. WHEN a K02 member's `cgroup_v2`, `cpu_max` or `memory_max` differs from 3D.2 R3's expectation, THEN the repeat is invalid with `consumer_configuration_mismatch` and the field's diagnostic.
- R4-5. A complete_valid K02 block carries `k02` of 3D.3's shape and values; J3 rejects a block whose `k02` is missing, has an extra or missing key at any level, a negative integer, or unsorted lists; an invalid K02 block carries no `k02`.
- R4-6. The projection writes `k02` last; every existing scenario's block and projection bytes are unchanged.
- R4-7. A3 reports `qualified` at the head after M1 to M7 (3D.5); `verifier-c5-mutation.yml` lists 76 shards, `consumer-k02` after `consumer-c14`; every receipt of K02_S is within the limit of Q8.

### 4E. `k02-rehearsal`
- R5-1. A K02 rehearsal runs C0 and C1 on the scenario path and counts each when both verifier statuses are complete_valid; no smoke path remains.
- R5-2. WHEN `PARCHWELL_REHEARSAL_CGROUP` is set, THEN the rehearsal host's member reads its cgroup files there; WHEN not, THEN from `/sys/fs/cgroup`.
- R5-3. The runner's cgroup files hold 3E.2's values for the rendered limits: `20000 100000` for a 200 m subject, `150000 100000` for a 1500 m member, `4294967296` for 4Gi.
- R5-4. `docs/operations/k02-cpu-smoke.md` lines 27 and 29 read as 3E.3 gives them.

### 4F. `k02-sizing-workflow`
- R6-1. `verifier-c5-sizing.yml` differs from its base text only by the three values of 3F; its trigger, inputs, permissions, `rows` job and artifact steps are byte-identical.
- R6-2. `test_c5_sizing_rows.py` pins the new values, and `python3 -m unittest discover -s tests/Parchwell.Verifier.Tests/Mutation -p 'test_c5_sizing_rows.py'` passes.
- R6-3. `docs/operations/verifier-c5-sizing.md` states the three values and the reason of 3F.

## 5. Invariants and safety rules

- No pull request dispatches a workflow, applies or destroys infrastructure, or holds Azure credentials (AGENTS.md hard safety rules 2 and 3). `scenario.yml` keeps `workflow_dispatch` as its only trigger and its environment (hard safety rules 8 and 9).
- No identity, network, role or private endpoint changes. The subject's limit narrows its resources only.
- The witness keeps the chart's resources and the wait path in every configuration (#911 decision 7680251244 point 4).
- Every other scenario's scenario file, worker behaviour, registration, records, chart output, verifier blocks and projection bytes are unchanged; their record poll changes only in how it reads the same bytes (3C.4).
- No `results/` file and no `expected.yaml` other than K02's changes (AGENTS.md "Verdict integrity"). `k02-scenario` adds K02's first `expected.yaml` under this plan's approval (AGENTS.md "Code Review Rules", first bullet's exception).
- Standing fixture rule. When an existing test's fixture is rejected by a check this plan adds or tightens (the loader's third K02 key, the verifier's K02 registration and row shapes, the K02 fidelity rule, the `k02` key in J3, the eviction rule, the record poll's commands), the implementer does exactly one of: (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce. The rule never permits removing a case, loosening an assertion or changing a check. A test that pins a list this plan extends (a scenario list, the workflow options, `SCENARIOS`, the archive lists) gains K02 at the place this plan gives, and nothing else. In `infra/scripts/phase/tests/test_workflow.py`, `B10AbruptWorkflowTests.BASE_WORKFLOWS`, the SHA-256 of `.github/workflows/scenario.yml` changes to the hash of that file at the head of `k02-workflow`, and the comment above the class gains `, and the K02 workflow admission of issue #922` before its final period; no other entry changes. Two cases this plan foresees: the K02 loader tests that build an entry of exactly two keys (`K02ConsumerProcessingDefinitionTests.cs`) gain the third key with 3A.1's literal under (a), and a test that asserts the poll's `download --if-match` command line changes to the range command line under (b). The two single-line test changes of 2.1 item 4 and 2.3 item 7 are scope, not fixture changes, and change nothing else. The smoke rehearsal tests that `k02-rehearsal` replaces are the one removal: each is replaced by a scenario rehearsal test of the same behaviour where one exists (3E.2), and the implementation notes list each removed test with its replacement or the reason none applies. The pull request's implementation notes list each change with the check that forces it; the cold review and Codex review check each ([#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567) point 2).

## 6. Test map

Literal values are the plan's; test names and placement within the allowed files are the implementer's.

### 6.1 `k02-member`
- M1 (R1-1). Load 3A.1's file: limits {C0: 1500, C1: 200}; CPU-bound set {C0, C1}; intervals {C0: 1000, C1: 1000}; window 480000 (`K02CpuBoundProcessingTests.cs` line 43, `Assert.Equal(360000, plan.WindowMs)`, becomes `Assert.Equal(480000, plan.WindowMs)`, the value this plan sets, 2.1 item 4); `window_ms: 360000` in a copy -> `consumer_processing_literal`. Every other `scenarios/*/scenario.yaml` loads with empty limits (one theory).
- M2 (R1-2). In a copy: drop the key from C1 -> `consumer_processing_shape`; add `zombie: true` -> `consumer_processing_shape`; `"200"` -> `consumer_processing_shape`; C1 199 and 201 -> `consumer_processing_literal`; C0 1499 -> `consumer_processing_literal`; C0 200 -> `consumer_processing_literal`.
- M3 (R1-3). A fake consumer raises three statistics callbacks between two processed messages and one after close: three `statistics` rows with dense sequences among the others, none after the close; a callback with `{"cgrp": {"state": "up", "stateage": 1200, "join_state": "steady", "rebalance_cnt": 2, "rebalance_age": 900, "rebalance_reason": "group is rebalancing", "assignment_size": 16}}` -> those seven values in 3A.3's keys and order.
- M4 (R1-4). `{}` -> seven nulls; `{"cgrp": {"rebalance_cnt": "2", "state": 5}}` -> both null; `[1]` and `not json` -> seven nulls, no exception; a `rebalance_reason` of 300 characters -> its first 256.
- M5 (R1-5). A C02 member that receives a statistics callback writes no `statistics` row; the native capture receives the callback in both cases.
- M6 (R1-6, A2 form). The ADR-022 sentence and the S68 row text match 3A.3 exactly (checked by `grep -F` in A2).

### 6.2 `k02-scenario`
- S1 (R2-1). The SHA-256 of `scenarios/K02/expected.yaml` equals the hash of the approved block with LF endings and a final newline; the file holds no CR byte.

### 6.3 `k02-workflow`
- W1 (R3-1). `test_workflow.py`: the `scenario` options end `..., C14, K02, probe-batch, ...`; each of the ten expressions of 3C.1 names K02 as given; `check-offline.sh` passes (A4).
- W2 (R3-2). A K02 C1 repeat with a fake phase records `render("consumer-subject", 1, subject_cpu_limit_millicores=200)` and `render("consumer-witness", 1)`; K02 C0 and C02 C1 record no keyword. A test reads `scenarios/K02/scenario.yaml` as text and asserts the C1 `subject_cpu_limit_millicores` value equals `SUBJECT_CPU_LIMITS[("K02", "C1")]` and C0's is 1500.
- W3 (R3-3). `pods.json` with one pod `{"status": {"phase": "Failed", "reason": "Evicted"}}` for the subject -> verify `not_attempted`, reason `consumer_pod_evicted`; for the witness -> the same; `{"status": {"phase": "Succeeded"}}` -> verify runs; no file -> verify runs; `{"items": "x"}` -> verify runs; eviction plus an exhausted wait -> `consumer_wait_exhausted`; a C02 repeat with an evicted pod -> verify runs (rule is K02 only).
- W4 (R3-4). The fake store holds 120 bytes at `show` and 180 at download (the fake appends a row between them) -> the poll reads the 2 rows of the first 120 bytes; the recorded download command holds `--start-range 0 --end-range 119` and no `--if-match`; `contentLength` 0 -> no download command; `show` exit 1, `contentLength` `"120"`, `RECORD_BLOB_MAXIMUM + 1`, download exit 1, a 119-byte file for L 120 -> `download_failed`, no partial file left.
- W5 (R3-5). `SCENARIOS["K02"] == {"C0": "C0", "C1": "C1"}`, asserted by the new K02 class and by `test_k02_cpu_smoke.py` line 335 as 2.3 item 7 changes it; `worst_case_seconds("K02") == worst_case_seconds("C01") == 5042`; `budget("K02") == (7200, 5100)`.
- W6 (R3-6). `test_archive_config.py`: K02 C0 and C1 accepted with prefix `k02`, K02 C2 rejected; `test_archive_pack.py`: a K02 pack without `enrichment` rejected; `test_archive_consumer.py`: a K02 member whose record holds `resource` and `statistics` rows and whose registration holds the six keys archives with no gap.
- W7 (R3-7). `Rehearsal.phases("K02") == ["C0"]`; `phases("C14") == ["C0", "C1"]`.

### 6.4 `k02-verifier`
- V1 (R4-1). Host options K02 C0 and C1 validate; K02 C2 fails as for every consumer item; the phase wire codec accepts a K02 C1/C1 producer registration; the plan source gives subject limit 200 for C1 and 1500 for C0.
- V2 (R4-2). The smoke artifact's trial 3 subject registration keys (section 1) read; the same without `processor_count` -> `consumer_registration_invalid`; a C02 registration with `cgroup_v2` -> invalid.
- V3 (R4-3). A K02 record with a `resource` row `{"usage_usec": 1000, "nr_periods": 0, "nr_throttled": 0, "throttled_usec": 0}`, a `statistics` row and a `consumer_error` row reads; `nr_throttled` `"4"` -> `consumer_record_invalid`; a C04 record with a `resource` row -> `consumer_record_invalid`.
- V4 (R4-4). C1 subject `cpu_max` `"20000 100000"` and witness `"150000 100000"`, both `memory_max` `"4294967296"`, `cgroup_v2` true -> no mismatch; subject `"150000 100000"` in C1 -> mismatch `Field:cpu_max`; subject `"20000 100000"` in C0 -> mismatch; witness `"20000 100000"` -> mismatch; `memory_max` `"max"` -> `Field:memory_max`; `cpu_max` null -> `Field:cpu_max`; In C1, the registration holding `cpu_max` `"20000 100000"` has role `witness` and the one holding `"150000 100000"` has role `subject` -> mismatch `Field:cpu_max` for both members; `cgroup_v2` false -> `Field:cgroup_v2`.
- V5 (R4-5). A complete K02 repeat whose subject has resource rows `nr_periods` 0 then 3423, `nr_throttled` 0 then 2956, `throttled_usec` 0 then 107200000, `usage_usec` 1000 then 61001000, three processed rows of 200000, 1075018 and 946414 microseconds, one `assigned` row at sequence 2 (inside the start snapshot) and one `revoked` and one `assigned` row after the snapshot before B, one `revoked` row after B (its close), one non-fatal `consumer_error` code -185 after the snapshot, and three statistics rows after the snapshot with, in row order, `cgrp_rebalance_cnt` 1, null and 3 and `cgrp_rebalance_reason` `"group is rebalancing"`, `""` and `"group is rebalancing"` -> `k02.subject` = throttling `{resource_rows: 2, usage_usec: 61000000, nr_periods: 3423, nr_throttled: 2956, throttled_usec: 107200000}`, processing `{rows: 3, duration_microseconds_max: 1075018}`, steady_events `{assigned: 1, revoked: 1, lost: 0}`, steady_errors `{rows: 1, fatal_rows: 0, codes: [-185]}`, statistics `{rows: 3, last_rebalance_cnt: 3, rebalance_reasons: ["group is rebalancing"]}`. One resource row -> four nulls; a decreasing `nr_periods` -> null. A row at exactly B is outside the span; one microsecond before it is inside. J3 rejects the block with `k02.subject.statistics` missing, with an extra key in `throttling`, with `codes` `[25, -185]`, and with `steady_events.lost` -1.
- V6 (R4-6). Every existing scenario's projection test passes unchanged; a K02 projection lists `k02` last.
- V7 (R4-7). A3 `qualified`; `test_c5_*.py` pass with the K02 rule's tests (3D.5 M6); `test_c5_workflow.py` asserts 76 job names with `consumer-k02` last and target `VerifyRun/Consumer/Judgement/K02Judgement.cs`; the K02 rule's tests show a K02_S receipt of 4500.0 s accepted and one of 4500.001 s rejected under Q8 (A), or 2650.0 and 2650.001 under Q8 (B), and a head whose `verifier-c5-mutation.yml` differs from the K02 pin by one byte rejected.

### 6.5 `k02-rehearsal`
- H1 (R5-1). `test_rehearsal.py`: a K02 rehearsal with fake repeats reports C0 and C1, each `counted` when both statuses are complete_valid; no `smoke` attribute remains.
- H2 (R5-2). `EnrichmentRehearsalHostTests`: with the variable set to a directory holding `cpu.max` `20000 100000`, the member's registration records it; unset -> the production root.
- H3 (R5-3). The runner writes `20000 100000`, `150000 100000` and `4294967296` for rendered limits `200m`, `1500m` and `4Gi`, and no directory for a container without `resources.limits.cpu`.
- H4 (R5-4). A2-style check: `grep -F` of each of the two replacement sentences of 3E.3 finds exactly one line of `docs/operations/k02-cpu-smoke.md`, and `grep -c '360 s' docs/operations/k02-cpu-smoke.md` prints `2`.

### 6.6 `k02-sizing-workflow`
- Z1 (R6-1, R6-2). `test_c5_sizing_rows.py`: the workflow text holds `timeout --signal=TERM --kill-after=10s 4540s`, `--timeout 4500 --suite fast` and `timeout-minutes: 90` for the `diagnostic` job, and no `2650`, `2690s` or `--suite full`; the `rows` job keeps `timeout-minutes: 10`.
- Z2 (R6-3). `grep -F` of the 3F sentence finds exactly one line of `docs/operations/verifier-c5-sizing.md`.

## 7. Deployment assumptions

- D1. The member container's own cgroup v2 is at `/sys/fs/cgroup` on the `workload` pool. Shown by a read (docs/agents/factory-planning.md "Live facts"): the smoke artifact of run 49924099533 (2026-12-16, section 1) records `cgroup_v2` true and the configured `cpu_max` for every member of four trials on node `aks-workload-29100019-vmss00001y`; read at each member's process start, before its consumer was built, so idle and on no connection. Accepted for the smoke by name in approval 7760241445; shown here, not raised again.
- D2. `Environment.CpuUsage.TotalTime` counts the process's CPU time under throttling. Evidence: the smoke's subject durations grew with throttling (longest 0.202, 0.554, 1.075 and 2.092 s at 1500, 400, 200 and 100 m, section 1), as D2 predicts; how taken: under the `c01-consumer` load on fresh connections. Not covered by a test on a node. Accepted for the smoke by name in approval 7760241445, and for this plan by name in decision 7796614457 point 1 (Q6).
- D3. The worker is the only CPU consumer in its container's cgroup. Evidence: none beyond the smoke's consistency (D2); how taken: as D2. Accepted for the smoke, and for this plan by name in decision 7796614457 point 1 (Q6).
- D4. AKS evicts a pod with `status.reason` `Evicted`. No record of this repository shows an eviction (no run read shows one; the smoke's eight pods all have `pod_reason` null). Inference from Kubernetes' node-pressure eviction; not verified against documentation in this session. If an evicted pod carried another reason, 3C.3 would let its repeat be verified, and the member's missing completion receipt makes it invalid anyway (ADR-022 "Invalid run"; `ConsumerJudgement.cs` lines 84 to 85), so the rule only adds a clearer reason. Accepted by name in decision 7796614457 point 1 (Q6). [plan check 7790792937](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7790792937) read the Kubernetes "Node-pressure Eviction" page, which states that the kubelet sets the phase of an evicted pod to `Failed`, not its reason.

## 8. Acceptance commands

- A1 (each pull request). `python3 -B scripts/run-mutation-tests.py --start-dir tests/Parchwell.Verifier.Tests/Mutation --pattern 'test_c5_*.py'` on `k02-sizing-workflow` and `k02-verifier`, on a clean full-history checkout (docs/agents/factory-scenarios.md "Cohort source pins"); `./scripts/verify-dotnet.sh --tier fast` on `k02-member` and `k02-verifier` (partial runs; the architecture tests included through a run with no `--project`); `python3 -m unittest discover -s infra/scripts/phase/tests -p 'test_*.py'` and `python3 -m unittest discover -s infra/scripts/tests -p 'test_*.py'` on `k02-workflow` and `k02-rehearsal`; `./scripts/verify-dotnet.sh --project Parchwell.Enrichment.Tests` on `k02-rehearsal`. Evidence: exit 0, the counts in the implementation notes.
- A2. `k02-scenario`: `sha256sum scenarios/K02/expected.yaml` equals the approved block's hash, computed by script from the plan file at the approved commit. `k02-member` under Q3 (A): `grep -F` of the ADR sentence and the S68 text of 3A.3 each finds exactly one line. Evidence: the outputs.
- A3 (`k02-member`, `k02-scenario`, `k02-verifier`). `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --base $(git merge-base origin/main HEAD) --head HEAD --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`. Evidence: `qualified` or `not_applicable` (3A.5, 3D.5).
- A4 (`k02-workflow`). `bash infra/scripts/lifecycle/check-offline.sh`. Evidence: exit 0.
- A5 (every pull request). `npm run check:docs` (docs/agents/pull-requests.md rule 8).
- A6 (after merge, Q5 and Q9). The sizing run (with `k02-sizing-workflow` merged), the acceptance campaign (its `summary.json` with `measurement_complete: true` and `break_passed: true` and `c5_campaign.py terminal` output, docs/agents/factory-scenarios.md line 20 and docs/operations/verifier-mutation.md lines 40 and 41), the `Rehearsal K02` run and the `scenario.yml` run, each concluded `success`. Evidence: the run links in the control actions.

## 9. Sources

Read with WebFetch through a fetch subagent on 2026-12-17, its quotes checked against the headings it named; STATISTICS.md also read with `curl` of the raw file at tag v2.16.0 for line numbers. No Context7 tool is available in this session. Repository sources S6, S59, S60, S61 and S68 are docs/blueprint.md section 13's.
- P1: librdkafka v2.16.0 [STATISTICS.md](https://github.com/confluentinc/librdkafka/blob/v2.16.0/STATISTICS.md) (S68), "cgrp", lines 203 to 213: `state` "Local consumer group handler's state."; `stateage` "Time elapsed since last state change (milliseconds)."; `join_state` "Local consumer group handler's join state."; `rebalance_age` "Time elapsed since last rebalance (assign or revoke) (milliseconds)."; `rebalance_cnt` "Total number of rebalances (assign or revoke)."; `rebalance_reason` "Last rebalance reason, or empty string."; `assignment_size` "Current assignment's partition count." The page has no field for heartbeats (the word does not occur).
- P2: Confluent.Kafka [ConsumerBuilder<TKey, TValue>](https://docs.confluent.io/platform/current/clients/confluent-kafka-dotnet/_site/api/Confluent.Kafka.ConsumerBuilder-2.html), `SetStatisticsHandler`, remarks: "Executes as a side-effect of the Consume method (on the same thread)."; "Any exception thrown by your statistics handler will be wrapped in a ConsumeException ... and thrown by the initiating call to Consume." The page names no version.
- P3: librdkafka v2.16.0 [CONFIGURATION.md](https://github.com/confluentinc/librdkafka/blob/v2.16.0/CONFIGURATION.md) (S6): `statistics.interval.ms` "The granularity is 1000ms"; `session.timeout.ms` "If no hearts are received by the broker for a group member within the session timeout, the broker will remove the consumer from the group and trigger a rebalance."
- S59, S60, S61 as cited in 3B.1. The research catalogue rows K-14 and K-15 (`docs/research/kubernetes-kafka-clients.md` lines 39 and 40).
- Repository: the files of section 2 at the base commit; the smoke plan; the C14 plan; the smoke artifact and control actions of section 1.

## 10. Plan-check answers

(a) Effort that scales with a number unknown at planning time. Repeats: 5 per configuration, one dispatch, cap 1 (Q5). Rows per member: about 480 resource rows and about 33 statistics rows (estimates from the configured intervals and the 480000 ms window of Q1 (A)), processed rows bounded by the 600 messages. Readiness polls: at most 60 per repeat. Mutation: 17 sizing rows, fixed by the layout of 3D.5 M2 (1 + 15 + 1); the mutants per shard are unknown until the sizing run; the sizing dispatch is capped at 2 (Q9), each receipt is judged against the limit of Q8, and a receipt above it, a needed re-cut or a checker change outside the K02 rule is a stop (section 13). The acceptance run: one, with at most four re-run attempts of failed jobs for lost shards only (Q9). Rehearsal dispatches: cap 2. Tests: fixed.

(b) Stricter than the parent. The parent (ADR-022 Amendment 3 and the smoke plan) sets no K02 decision rules; 3B.1 proposes them for Hari. The record poll's range read (3C.4) applies to every consumer scenario, which the smoke plan's R3.12 asked for K02 only; it reads the same bytes. The eviction rule skips verify rather than marking an invalid block, the C04 pause precedent; the ADR states the condition, not its mechanism. The witness's expected `cpu_max` is a verifier constant, not read from the scenario. H1's threshold of half the periods is a new policy value the parent leaves open; Hari kept it (decision 7796614457 point 2).

(c) Dependencies neither on `main` nor in the pull requests: the deployed cgroup layout (D1, shown by a read), `Environment.CpuUsage` (D2), the container's processes (D3), AKS's eviction reason (D4), Event Hubs' group behaviour under a throttled member (the subject of the test, not an assumption), and librdkafka's statistics fields (P1, documentation; the rehearsal exercises them against Apache Kafka).

(d) Routes, at `05ba275d`:
- `.NET verification` (`.github/workflows/dotnet-verification.yml`): its .NET tests, the Python suites (line 408 runs `infra/scripts/tests`, which discovers the phase suite through `infra/scripts/tests/test_phase_bridge.py` line 9), the build-file gate and the mutation qualification step (lines 219 to 233). It accepts `k02-member` and `k02-scenario` after `renew` (3A.5), and `k02-verifier` only after M1 to M6 (3D.5). Its build-file gate (`scripts/build-file-gate.py`, G4, docstring lines 7 to 10) rejects the `Content` line that `k02-verifier` adds to `src/Parchwell.Verifier/Parchwell.Verifier.csproj`, because only allowlisted reference lines pass. `scripts/gate-route.py` reports that to Hari on the pull request, and in the merge queue passes it only with Hari's approving review of the head; `k02-verifier` therefore needs that review before it enters the queue. Its step "Reject weakened mutation gate inputs" (lines 203 to 213, `scripts/mutation-gate-inputs.py`) accepts a new `mutate` entry and holds while `budget_seconds` in `c5-runtime-qualification.json` is not raised, which 3D.5 does not plan (plan check 7790530037, route (d) 1). On push and merge groups the step validates the whole head (lines 229 to 233), so `qualified` must hold there too. Its verifier test gate G2 (line 265, `scripts/gate-route.py --gate G2` over `scripts/check-verifier-tests.py`, docstring lines 2 to 14) fails on a changed assertion in `tests/Parchwell.Verifier*/`; `k02-verifier` changes such assertions, for example `tests/Parchwell.Verifier.Tests/Consumer/HostOptionsTests.cs` line 429, whose admission message 3D.1 changes. `gate-route.py` passes it in the merge queue only with the same approving review of the head by Hari that G4 needs ([plan check 7790792937](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7790792937), route (d) 1). Its Python suites run `test_k02_cpu_smoke.py`, which passes once 2.3 item 7 changes line 335; its .NET tests run `K02CpuBoundProcessingTests.cs`, which passes once 2.1 item 4 changes line 43.
- `Lifecycle verification` (`infra/scripts/lifecycle/check-offline.sh`): its pinned `scenario.yml` options (line 82) reject the K02 option unless `k02-workflow` changes the pin, which 3C.1 does; lines 95 to 96 raise on a mismatch.
- The rehearsal gate: `phase.py` `require_rehearsal` (lines 1841 to 1883) with K02 in `REHEARSAL_GATED` (line 1837) passes on a successful `Rehearsal K02` of the dispatched commit; `scenario.yml` runs it at line 113. After `k02-rehearsal`, that run rehearses the scenario (3E).
- The rehearsal judge (`rehearsal.py` lines 888 to 904) counts a configuration only when the verifier's statuses are complete_valid, so it needs `k02-verifier` and the cgroup files of 3E.2.
- The scenario run: `phase.py` `prepare` (line 447) needs K02 C1 in `SCENARIOS` (3C); `allow-images` at `scenario.yml` line 580 (3C.1); `consumer_repeats().run()` routing for `CONSUMER_SCENARIOS` (line 885, already K02); the verifier's admission (3D.1); the archive (3C.5).
- The sizing workflow (`.github/workflows/verifier-c5-sizing.yml` at the base commit): its `rows` job accepts a source commit on a branch of this repository whose `c5-sizing-rows.json` names shards of that commit's `SHARDS` (lines 15 to 58; docs/operations/verifier-c5-sizing.md line 5); its `diagnostic` job runs `local-shard` with `--timeout 2650 --suite full` and a 50-minute job (lines 64 and 122 to 124). The perTest fast-suite receipts on `main` reach 2532 s (`consumer-phase-evidence-p7`, `c5-runtime-qualification.json`, run 49737864170), and a full-suite shard runs more tests than a fast-suite one (docs/operations/verifier-mutation.md "Full-suite check before publication"), so the route as it stands is not shown to accept the 17 rows; `k02-sizing-workflow` changes it (3F, Q7).
- The mutation checker (`c5_runtime.py` at the base commit): it admits perTest timing only from the two commits of `PERTEST_MEASUREMENT_COMMITS` (lines 397 to 400) and a changed workflow or runner only at the hashes of `PERTEST_MIGRATION_SHARED_PINS` (lines 401 to 407; `provenance_errors`, lines 2151 to 2197), and a changed target source is `stale_inputs` (line 2161). It therefore rejects `k02-verifier` until the K02 rule of 3D.5 M6 changes it.
- Mutation acceptance on `main` (docs/agents/factory-scenarios.md line 20): one `verifier-c5-mutation.yml` run, M8 of 3D.5, before the `scenario.yml` dispatch.
- Later step: the verdict pull request (#911 split entries 8 to 13), which reads `expected.yaml` and the `k02` key; not a route this plan's pull requests must pass.

(e) Inputs of each check this plan defines.
- Loader literal (3A.2): the expected limits are constants of the reader, keyed by the configuration ID from the fixed set C0, C1; the item is the file's `id`, which the loader requires to equal the requested inventory ID. No expected value comes from the entry it judges.
- Verifier fidelity (3D.2 R3): the expected subject `cpu_max` comes from the plan, built from the packaged `scenario.yaml` (the configuration ID from the host options, not from the record); the witness's and `memory_max` from verifier constants; the role from the registration, which nothing binds to its Job name. The role cannot select an expectation that accepts wrongly formed data: `ConsumerJudgement.cs` lines 38 to 42 require exactly one `subject` and one `witness`; in C1 a swapped pair has the 200 m member expected at `150000 100000` and the 1500 m member at `20000 100000`, so both fail `Field:cpu_max`; in C0 both expectations are `150000 100000`, so the role selects nothing. Test V4 shows the swap.
- `k02` shape (3D.3): the key set is constants of `ConsumerPhaseEvidence`; whether it is required comes from the run's scenario (`options.ScenarioId`) and the block's status, not from the `k02` value.
- Registration and row shapes (3D.2 R1, R2): the key sets are constants; whether they apply comes from the registration's `scenario_id`, which the reader checks against the run (`ConsumerJudgement.cs` lines 38 to 42 compare registration identity with the plan). A non-K02 registration that carries the K02 keys fails the closed shape, and a K02 registration in a non-K02 run fails the identity check. Test V2 and V3 show both directions.
- Eviction (3C.3): its input is the workflow's own `pods.json` from `kubectl`, independent of the member's records; the literal `Evicted` is a constant.
- K02 mutation rule (3D.5 M6): its independent inputs are the constants `K02_S` and `K02_RECEIPTS` in `c5_runtime.py`, which the layout script of M3 fills from sizing-run artifacts after checking each against the SHA-256 GitHub lists, the limit of Q8 (a constant), and the hashes of the runner, `verifier-c5-mutation.yml` and `stryker-c5-config.json` at `K02_S` (constants). From the qualification it judges, it reads each record's source commit, receipt link, `estimated_seconds` and `observed_workers`. A record whose source commit is not `K02_S`, or whose receipt digest is not in `K02_RECEIPTS`, is not admitted by the rule, so a wrongly formed record cannot select it. Test V7 shows the limit boundary and the one-byte workflow difference.

## 11. Open questions for Hari

Open: Q7, Q8 and Q9, below. [decision 7796614457](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7796614457) point 1 answered questions 1 to 6 of revision 2 as recommended, and [approval 7797303466](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7797303466) approved revision 3 with them. They are kept below, each with its answer, because the plan cites them as Q1 to Q6; Q4's route and Q5 items 1 and 2 are re-derived in Q7 to Q9.

Answers: Q1 (A); Q2 approved as written, with the H1 threshold of one half kept (point 2); Q3 (A); Q4 a mutation route for the K02 judgement, as C14 had (its layout is now 3D.5's); Q5 items 3 and 4 as listed, with item 4's estimate of point 6; Q6 D2, D3 and D4 accepted by name.

1. C1 subject CPU limit and the K02 window. The smoke ran no start line and the scenario does, so the C1 subject has less time to process its share after the load than it had in the smoke (Repeat timeline, "C1 margin"; plan check 7790530037 finding 1). Estimates, computed by script on 2026-12-17 from smoke trial 3 and the C14 C0 run 49096081010, not measurements: at 200 m the subject needs about 284 to 323 s of processing, leaving about 5 to 51 s before a 360000 ms window ends and about 125 to 171 s before a 480000 ms window ends. A subject that misses its window end leaves the repeat uncounted, and in repeat 1 fail-fast may skip repeats 2 to 5 (docs/operations/consumer-workflow.md line 65), which under the cap of one `scenario.yml` dispatch (Q5 item 4) ends K02 with no verdict. The rehearsal cannot show this (3E.2).
   - (A) Recommended: 200 millicores with `window_ms` 480000 for K02 (3A.1, 3A.2). The smoke's 200 m subject was throttled in 86.4 % of periods, was the only tested limit with a second assignment, and processed every message; the longer window keeps the estimated margin above 2 minutes. Cost: about 2 more minutes per repeat, 20 minutes per dispatch (estimate from 10 repeats); the steady span grows by 120 s in both configurations.
   - (B) 200 millicores with `window_ms` 360000, as the C-series: an estimated margin of 5 to 51 s, with the fail-fast risk above.
   - (C) 400 millicores with `window_ms` 360000: about 126 to 166 s of processing (0.420 to 0.554 s per message in smoke trial 2), so a margin well above a minute; throttled in 57.7 % of periods with no second assignment in the smoke, so H2 is more likely contradicted.
   100 m is not offered: its smoke subject processed 166 of about 300 messages. Under (B) or (C), every `480000` of this plan becomes `360000`, and under (C) every C1 `200` becomes `400` and the C1 `cpu_max` `20000 100000` becomes `40000 100000`; the C1 `processor_count` stays 1.
2. The expected outcome of 3B.1: hypotheses H1 to H5, the recorded values and finding, and the verdict built on H1 and H5 with H2 and H3 on separate lines. Recommended: approve as written. Alternative: the verdict on H2 and H3 (a steady rebalance with no error at C1), as C04 puts its verdict on H3.
3. Heartbeat-related statistics. (A) recommended: each K02 member records a `statistics` row of the librdkafka consumer group fields at each statistics callback (3A.3), the verifier reports the rebalance count and reasons in the steady span (3D.3), and `k02-member` adds the ADR-022 sentence and the S68 row change of 3A.3 (protected; Hari merges). The documentation has no heartbeat counter, so missed heartbeats are still inferred, not observed (3B.1 `text_must_state`). (B) no statistics rows: drop 3A.3 and the `statistics` key; the K02 note's "heartbeat-related statistics" is then published as not tested, which narrows the tested scope the blueprint states and needs Hari's decision on that text.
4. Mutation route for `k02-verifier`. Revision 2 asked whether the K02 judgement gets a mutation route as C14's did (a new target `K02Judgement.cs`, one sizing dispatch, a K02 checker rule and an acceptance campaign), or none; decision 7796614457 chose the route. The cheaper alternative, judgement code outside every mutation target with `renew` only, leaves the K02 judgement unmutated, against docs/engineering/dotnet.md "Testing" and factory.md "Modes of work" ("its judgement logic is also covered by mutation testing"). Revision 4 re-derives the route's layout and runs for pull request 929 (3D.5, Q7 to Q9).
5. The runs this plan names (AGENTS.md hard safety rule 8), each from `main` only, dispatched by the control session of #911 and recorded in a `## Control action` with the run link:
   1. and 2. Replaced by Q9 in revision 4: the sizing run and the acceptance campaign of revision 3 named the companion workflows that pull request 929 removed.
   3. After all six merge and the campaign of Q9 item 2 passed: `scenario-rehearsal.yml`, input `scenario` `K02`. No Azure. Cap 2; a second only after the first concluded other than `success` or `main` moved before item 4. Exhaustion: hand off with both links.
   4. `scenario.yml`, input `scenario` `K02`, on the commit of a successful item 3 rehearsal, whose campaign of Q9 item 2 is the latest applicable. Its jobs use the `parchwell-scenarios` environment. Cap 1. Exhaustion: no second dispatch; hand off to Hari with the run link and the evidence.
   Environment time for item 4: about 2.5 to 2.75 hours. Estimate dated 2026-12-17 (decision 7796614457 point 6). Basis: proposal revision 2's estimate of about 2 to 2.5 hours, dated 2026-12-13 ("A steady two-member consumer run, like C02, C04 and C14", from the C02, C04, C07 and C14 final runs' measured job times of 2.15 to 2.4 hours), which assumed 360 s windows; the 480 s window adds about 20 minutes per dispatch, 10 repeats each about 2 minutes longer. That basis gives about 2.33 to 2.83 hours, computed by script; the decision's range lies inside it. Each `scenario.yml` job has `timeout-minutes: 360` (lines 68, 306, 532, 800 and 1024). Hari's approval of this plan names item 4, so it needs his thumbs-up.
6. Accept by name deployment assumptions D2, D3 and D4 for this plan (section 7). Recommended: accept; D2 and D3 were accepted for the smoke and the smoke's numbers fit them, and D4 only changes which reason an evicted repeat carries.
7. How the 17 perTest receipts of 3D.5 are measured. The workflow that measured pull request 929's receipts is deleted, and `verifier-c5-sizing.yml` measures the full suite under a 2650 s deadline in a 50-minute job, while perTest fast-suite consumer receipts on `main` already reach 2532 s (3F, section 10 (d)). The sizing dispatch runs the workflow from `main`, so whatever changes it must merge before the dispatch, not inside `k02-verifier`.
   - (A) Recommended: pull request 6, `k02-sizing-workflow` (2.6, 3F): three values of the existing workflow change (fast suite, 4500 s and 4540 s deadlines, 90-minute job), with its pinned test and documentation. Smallest change; every later perTest campaign then measures the acceptance configuration. It is a protected workflow change that Hari merges; it changes no trigger or input (AGENTS.md hard safety rule 8).
   - (B) A new workflow whose only trigger is `workflow_dispatch`, which an agent may add and Hari merges (hard safety rule 8), measuring as the deleted coverage trial did, and leaving `verifier-c5-sizing.yml` as it is. More text to review (the deleted trial was 415 lines, `git diff --stat 72ad2895 05ba275`), and two sizing workflows to keep.
   - (C) Keep `verifier-c5-sizing.yml` as it is and dispatch it. Not recommended: a full-suite consumer shard is not shown to finish in 2650 s, its receipts would not measure the acceptance configuration, and the K02 rule would need a basis for accepting full-suite receipts against a fast-suite qualification (inference from 3F's sources).
   Not an option: no fresh measurement. `k02-verifier` changes two target sources, which `renew` refuses (3D.5).
8. The timing limit a K02_S receipt is judged against (3D.5 M6 (2)). The consumer rules before pull request 929 judge receipts against 2650 s (`consumer_timing_within_limits`, `c5_runtime.py` line 3413, from [decision 7491814030](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/806#issuecomment-7491814030)); the perTest qualification of issue 914 uses `budget_seconds` 4500, which pull request 929's description states Hari approved on 2026-12-16. On `main`, `consumer-phase-evidence-p7` is at 2532 s, `-p9` at 2116 s and `consumer-judgement` at 2102 s by their perTest receipts, and `k02-verifier` adds code to `consumer-judgement` and to the span of `-p9` (3D.3 places the K02 members after the C14 ones), so their new receipts will be longer by an amount not measured. Separately, `c5_campaign.py terminal` reports a campaign as `missed` when its wall time is above 4,200 s (`c5_campaign.py` line 17 and lines 387 to 388; docs/operations/verifier-mutation.md line 37). Under (A), one K02 shard near 4,500 s would make the acceptance run of Q9 item 2 report `missed`, and 3D.5 M8 does not treat that as a failure. Under (B), no K02 shard can approach 4,200 s; under (A), Hari may also decide whether a `missed` report on the acceptance run blocks the `scenario.yml` dispatch.
   - (A) Recommended: 4500 s, the perTest budget, for K02_S receipts only; the older rules keep 2650 s. A receipt above 4500 s stops the implementer (section 13).
   - (B) 2650 s, as for the earlier consumer campaigns. A receipt above it needs a re-cut, which this plan does not allow, so the implementer would stop and hand off for a decision on cuts and another sizing dispatch.
9. The runs that replace approval 7797303466 point 3 runs 1 and 2 (AGENTS.md hard safety rule 8), each from `main` only, dispatched by the control session of #911 and recorded in a `## Control action` with the run link. Recommended: approve.
   1. After `k02-sizing-workflow` merges and the `k02-verifier` implementer hands off at `K02_S` (3D.5 M4): `verifier-c5-sizing.yml`, `source_sha` `K02_S`, 17 rows (3D.5 M2). No Azure. Cap 2; a second only after the first failed for a cause that a commit on the `k02-verifier` branch fixed, at a new `K02_S`. Ceiling under Q7 (A): 17 shard jobs of 90 minutes and the `rows` job of 10 minutes. Exhaustion: hand off to Hari with both run links.
   2. After `k02-verifier` merges: `verifier-c5-mutation.yml`, `suite: fast`, once on one `main` commit (3D.5 M8). No Azure. Cap 1 run. Within it, failed jobs may be re-run as docs/operations/verifier-mutation.md line 42 sets (at most four times, attempt 5 at most), only when a shard's job ended without a mutation report (a lost runner, a missing artifact), never for a failed score. Exhaustion: open a fix issue and hand off to Hari; no `scenario.yml` dispatch.
   Items 3 and 4 of Q5 stand as approved. Their order is unchanged: the rehearsal after the campaign of item 2 passes, then the `scenario.yml` run.

## 12. Deferred work

- The K02 verdict pull request. Evidence: #911 decision 7680682399 point 1 (entries 8 to 13, one verdict pull request per dispatch). On the verdict path: yes. Why deferral is permitted: it needs the run's evidence. Responsible: the control session of #911, after the `scenario.yml` run of Q5 item 4. Execution stage: after that run. Completion evidence: Hari's merge of the verdict pull request. Gate it blocks: publication.
- The full-suite equivalence proof before publication (docs/operations/verifier-mutation.md "Full-suite check before publication", `c5_equivalence.py prove` on a `suite: full` campaign; that section still says "paired campaign", written before pull request 929 made a campaign one `verifier-c5-mutation.yml` run, so the campaign is one run with `suite: full`, inference from docs/operations/verifier-mutation.md line 37). Evidence: that document's publication rule. On the verdict path: yes (publication, not dispatch). Why deferral is permitted: it is a publication gate that the verdict step owns, and it needs a campaign on the final `main` commit. Responsible: the control session of #911. Execution stage: before the verdict pull request. Workload bound: one `verifier-c5-mutation.yml` run with `suite: full`; exhaustion action: hand off to Hari. Gate it blocks: publication.

## 13. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope of this plan: any file outside section 2, any key, literal, value, order, reason, command line or bound pinned in section 3, a test's literal values in section 6, or a protected path beyond those named. It also stops when A3 reports a target re-measurement on `k02-member` or `k02-scenario` (3A.5); when the K02 mutation rule needs a change outside 3D.5's limits; when a K02_S receipt is above the limit of Q8 or the layout needs a cut (3D.5 M3); when the sizing dispatch is due and `k02-sizing-workflow` has not merged; when `worst_case_seconds("K02")` differs from `worst_case_seconds("C01")` (section 1a); and when a fixture change is needed that the standing fixture rule (section 5) does not cover.

## 14. Size estimate

Estimates, dated 2026-12-17, from the C14 pull requests' scope and the files read, not measured:
- `k02-member`: about 450 changed lines in about 15 files (statistics row about 150, loader about 40, tests about 220, docs and ADR about 40).
- `k02-scenario`: about 230 lines in 3 files (expected.yaml about 210).
- `k02-workflow`: about 700 lines in about 16 files (workflow and pin about 30, consumer_repeat about 120, archive about 15, tests about 450, docs about 60).
- `k02-verifier`: about 1800 lines in about 20 files for the verifier, plus about 600 lines in about 10 mutation files (the K02 rule and its tests about 400, the layout script about 150, the workflow row, tables and docs about 50), without the 17 qualification records, which the layout script generates (estimate from pull request 929's `914_c5_pertest_qualification.py`, 296 lines, and the C14 route).
- `k02-sizing-workflow`: about 15 lines in 3 files.
- `k02-rehearsal`: about 400 lines in 6 files.

## Reading list

```reading-list
base 05ba275deb8ebb878150636eb7159aae9ad287e8
change scenarios/K02/scenario.yaml
change scenarios/K02/expected.yaml
change src/Parchwell.Scenarios/Loading/ConsumerProcessingDefinitionReader.cs
change src/Parchwell.Scenarios/Contracts/ScenarioContracts.cs
change src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingPlan.cs
change src/Parchwell.Enrichment/ConsumerProcessing/ScenarioConsumerProcessingPlanSource.cs
change src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingWorker.cs
change src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingHandlers.cs
change src/Parchwell.Enrichment/ConsumerProcessing/ConsumerRecordCodec.cs
change src/Parchwell.Enrichment/Program.cs
change tests/Parchwell.Scenarios.Tests/K02ConsumerProcessingDefinitionTests.cs
change docs/operations/scenario-contract.md
change docs/adr/ADR-022.md
change docs/blueprint.md
change .github/workflows/scenario.yml
change infra/scripts/lifecycle/check-offline.sh
change infra/scripts/phase/phase.py
change infra/scripts/phase/consumer_repeat.py
change infra/scripts/phase/archive.py
change infra/scripts/phase/archive_pack.py
change infra/scripts/phase/rehearsal.py
change docs/operations/consumer-workflow.md
change docs/operations/archive-smoke.md
change docs/operations/rehearsal.md
change docs/operations/k02-cpu-smoke.md
change src/Parchwell.Verifier/Common/Consumer/ConsumerVerificationPlan.cs
change src/Parchwell.Verifier/Common/Consumer/ScenarioConsumerVerificationPlanSource.cs
change src/Parchwell.Verifier/Common/Consumer/ConsumerArtifactCodec.cs
change src/Parchwell.Verifier/Common/Consumer/ConsumerArtifactReader.cs
change src/Parchwell.Verifier/Common/Consumer/ConsumerArtifacts.cs
change src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/ConsumerJudgement.cs
change src/Parchwell.Verifier/Judge/ConsumerPhaseEvidence.cs
change src/Parchwell.Verifier/Common/Phase/PhaseWireCodec.cs
change src/Parchwell.Verifier/VerifierHostOptionsValidator.cs
change src/Parchwell.Verifier/Parchwell.Verifier.csproj
change docs/operations/verifier-contract.md
change tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py
change tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py
change tests/Parchwell.Verifier.Tests/Mutation/stryker-c5-config.json
change tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json
change .github/workflows/verifier-c5-mutation.yml
change .github/workflows/verifier-c5-sizing.yml
change tests/Parchwell.Verifier.Tests/Mutation/test_c5_sizing_rows.py
change docs/operations/verifier-c5-sizing.md
change tests/Parchwell.Verifier.Tests/Mutation/test_c5_workflow.py
change docs/operations/verifier-mutation.md
change scripts/run-mutation-tests.py
change tests/Parchwell.Verifier.Tests/Mutation/layout/922_k02_pertest_qualification.py
change tests/Parchwell.Verifier.Tests/Mutation/test_c5_cohort_source_pins.py
change tests/Parchwell.Enrichment.Tests/Rehearsal/EnrichmentRehearsalHost.cs
change infra/scripts/phase/tests/test_consumer_repeat.py
change infra/scripts/phase/tests/test_rehearsal.py
change infra/scripts/phase/tests/test_phase.py
change infra/scripts/phase/tests/test_workflow.py
change infra/scripts/phase/tests/test_archive_consumer.py
change infra/scripts/phase/tests/test_archive_config.py
change infra/scripts/phase/tests/test_archive_pack.py
change tests/Parchwell.Verifier.Tests/Consumer/PhaseWireConsumerTests.cs
change tests/Parchwell.Verifier.Tests/Consumer/HostOptionsTests.cs
change tests/Parchwell.Verifier.Tests/Consumer/ScenarioRebalanceVerificationPlanSourceTests.cs
change tests/Parchwell.Verifier.Tests/Judge/ConsumerPhaseJudgeTests.cs
change tests/Parchwell.Verifier.Tests/Host/ConsumerJudgeOptionsTests.cs
change tests/Parchwell.Verifier.Tests/Consumer/K02ArtifactCodecTests.cs
change tests/Parchwell.Verifier.Tests/Consumer/K02JudgementTests.cs
change src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/K02Judgement.cs
change tests/Parchwell.Enrichment.Tests/ConsumerProcessing/ConsumerRecordCodecTests.cs
change tests/Parchwell.Enrichment.Tests/ConsumerProcessing/ConsumerTestHarness.cs
change tests/Parchwell.Enrichment.Tests/ConsumerProcessing/K02StatisticsRowTests.cs
change tests/Parchwell.Enrichment.Tests/Rehearsal/EnrichmentRehearsalHostTests.cs
change tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py
change tests/Parchwell.Verifier.Tests/Mutation/c5-sizing-rows.json
change tests/Parchwell.Enrichment.Tests/ConsumerProcessing/K02CpuBoundProcessingTests.cs
change infra/scripts/phase/tests/test_k02_cpu_smoke.py
section scenarios/K02/scenario.yaml lines 1-41
section src/Parchwell.Scenarios/Loading/ConsumerProcessingDefinitionReader.cs lines 255-282
section src/Parchwell.Scenarios/Contracts/ScenarioContracts.cs lines 150-182
section src/Parchwell.Enrichment/Program.cs lines 285-306
section src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingHandlers.cs lines 1-30
section src/Parchwell.Enrichment/ConsumerProcessing/ConsumerRecordCodec.cs lines 28-46
section src/Parchwell.Enrichment/ConsumerProcessing/ConsumerRecordCodec.cs lines 74-80
section src/Parchwell.Enrichment/ConsumerProcessing/BlobConsumerRecordStore.cs lines 20-30
section src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs lines 139-155
section docs/adr/ADR-022.md lines 16-24
section docs/adr/ADR-022.md lines 148-181
section docs/blueprint.md lines 734-748
section docs/blueprint.md lines 924-933
section docs/research/kubernetes-kafka-clients.md lines 39-40
section docs/research/kubernetes-kafka-clients.md lines 85-93
section scenarios/C04/expected.yaml lines 1-140
section .github/workflows/scenario.yml lines 5-26
section .github/workflows/scenario.yml lines 85-90
section .github/workflows/scenario.yml lines 230-265
section .github/workflows/scenario.yml lines 300-305
section .github/workflows/scenario.yml lines 544-548
section .github/workflows/scenario.yml lines 575-584
section .github/workflows/scenario.yml lines 720-752
section infra/scripts/lifecycle/check-offline.sh lines 78-97
section infra/scripts/lifecycle/lifecycle.sh lines 285-310
section infra/scripts/phase/phase.py lines 24-42
section infra/scripts/phase/phase.py lines 695-740
section infra/scripts/phase/phase.py lines 1830-1885
section infra/scripts/phase/consumer_repeat.py lines 30-130
section infra/scripts/phase/consumer_repeat.py lines 155-280
section infra/scripts/phase/consumer_repeat.py lines 500-615
section infra/scripts/phase/consumer_repeat.py lines 1355-1410
section infra/scripts/phase/consumer_repeat.py lines 1455-1564
section infra/scripts/phase/k02_cpu_smoke.py symbol Smoke.read_range
section infra/scripts/phase/archive.py lines 310-326
section infra/scripts/phase/archive.py lines 1277-1300
section infra/scripts/phase/archive.py lines 2180-2200
section infra/scripts/phase/archive.py lines 2405-2428
section infra/scripts/phase/archive_pack.py lines 36-44
section infra/scripts/phase/rehearsal.py lines 1-40
section infra/scripts/phase/rehearsal.py lines 80-95
section infra/scripts/phase/rehearsal.py lines 510-565
section infra/scripts/phase/rehearsal.py lines 695-705
section infra/scripts/phase/rehearsal.py lines 820-904
section src/Parchwell.Verifier/Common/Consumer/ConsumerVerificationPlan.cs lines 60-86
section src/Parchwell.Verifier/Common/Consumer/ScenarioConsumerVerificationPlanSource.cs lines 20-72
section src/Parchwell.Verifier/Common/Consumer/ConsumerArtifactCodec.cs lines 10-30
section src/Parchwell.Verifier/Common/Consumer/ConsumerArtifactCodec.cs lines 54-92
section src/Parchwell.Verifier/Common/Consumer/ConsumerArtifactReader.cs lines 18-72
section src/Parchwell.Verifier/Common/Consumer/ConsumerArtifacts.cs lines 1-10
section src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/ConsumerJudgement.cs lines 36-100
section src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/ConsumerJudgement.cs lines 140-200
section src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/ConsumerJudgement.cs lines 255-282
section src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/ConsumerJudgement.cs lines 450-482
section src/Parchwell.Verifier/Judge/ConsumerPhaseEvidence.cs lines 25-185
section src/Parchwell.Verifier/Judge/ConsumerPhaseEvidence.cs lines 485-510
section src/Parchwell.Verifier/Common/Phase/PhaseWireCodec.cs lines 340-352
section src/Parchwell.Verifier/VerifierHostOptionsValidator.cs lines 25-56
section src/Parchwell.Verifier/Parchwell.Verifier.csproj lines 10-42
section docs/operations/verifier-contract.md lines 95-97
section docs/operations/verifier-contract.md lines 128-136
section docs/operations/consumer-workflow.md lines 1-107
section docs/operations/rehearsal.md heading The runner
section tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py lines 27-72
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py lines 326-410
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py lines 3190-3215
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py lines 3413-3414
section .github/workflows/dotnet-verification.yml lines 200-235
section .github/workflows/dotnet-verification.yml lines 404-410
section docs/agents/factory-scenarios.md lines 18-33
section tests/Parchwell.Enrichment.Tests/Rehearsal/EnrichmentRehearsalHost.cs lines 18-80
section charts/parchwell/templates/_consumer.tpl lines 70-76
section infra/cluster/aks.tf lines 43-55
section scenarios/profiles/c01-consumer.yaml lines 16-22
section docs/operations/verifier-mutation.md lines 1-45
section docs/operations/verifier-mutation.md lines 74-74
section docs/operations/verifier-mutation.md heading C14 measurement of the consumer targets
section docs/engineering/dotnet.md lines 50-58
section infra/scripts/tests/test_phase_bridge.py lines 1-9
section .github/workflows/scenario-rehearsal.yml lines 1-20
section tests/Parchwell.Scenarios.Tests/StopConsumerProcessingDefinitionTests.cs lines 84-93
section docs/adr/ADR-022.md lines 64-105
section src/Parchwell.LoadGen/Run/Input/LoadGenHostOptions.cs lines 60-68
section src/Parchwell.Verifier/Common/Consumer/ConsumerArtifactReader.cs lines 20-22
section infra/scripts/phase/tests/test_workflow.py lines 860-875
section infra/scripts/phase/tests/test_workflow.py lines 998-1004
section scripts/build-file-gate.py lines 1-12
section scripts/gate-route.py lines 16-40
section scripts/mutation-gate-inputs.py lines 1-40
section infra/scripts/phase/k02_cpu_smoke.py lines 380-388
section src/Parchwell.Scenarios/Loading/ConsumerProcessingDefinitionReader.cs lines 8-22
section src/Parchwell.Scenarios/Loading/ConsumerProcessingDefinitionReader.cs lines 60-72
section docs/agents/factory-control.md heading Plan approval
section docs/agents/factory.md heading Act or ask
section tests/Parchwell.Enrichment.Tests/ConsumerProcessing/K02CpuBoundProcessingTests.cs lines 40-45
section infra/scripts/phase/tests/test_k02_cpu_smoke.py lines 333-336
section src/Parchwell.Verifier/Judge/JudgeHandler.cs lines 45-49
section src/Parchwell.Verifier/Judge/PhaseCandidateCodec.cs lines 68-72
section src/Parchwell.Verifier/Program.cs lines 184-188
section src/Parchwell.Verifier/StartLine/StartLineHandler.cs lines 29-33
section src/Parchwell.Verifier/VerifyRun/Configuration/RegisteredProducerConfigurationResolver.cs lines 20-24
section src/Parchwell.Verifier/VerifierHostOptionsValidator.cs lines 87-91
section src/Parchwell.Verifier/VerifierHostOptionsValidator.cs lines 404-408
section docs/operations/scenario-contract.md heading Consumer processing declarations
section docs/operations/archive-smoke.md lines 115-119
section docs/operations/k02-cpu-smoke.md lines 1-20
section src/Parchwell.Enrichment/ConsumerProcessing/ConsumerRecordCodec.cs lines 13-16
section src/Parchwell.Enrichment/ConsumerProcessing/ConsumerRecordCodec.cs lines 99-104
section .github/workflows/dotnet-verification.yml lines 260-266
section scripts/check-verifier-tests.py lines 1-14
section tests/Parchwell.Verifier.Tests/Consumer/HostOptionsTests.cs lines 427-430
section .github/workflows/scenario.yml lines 64-68
section infra/scripts/phase/rehearsal.py lines 372-386
section docs/operations/rehearsal.md lines 36-40
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol is_pertest_single_workflow
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol pertest_selection_matches
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol provenance_errors
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py lines 5810-5820
section .github/workflows/verifier-c5-mutation.yml lines 1-30
section .github/workflows/verifier-c5-mutation.yml lines 185-200
section .github/workflows/verifier-c5-sizing.yml lines 1-146
section tests/Parchwell.Verifier.Tests/Mutation/test_c5_sizing_rows.py lines 330-345
section tests/Parchwell.Verifier.Tests/Mutation/test_c5_workflow.py lines 54-130
section tests/Parchwell.Verifier.Tests/Mutation/test_c5_workflow.py lines 2850-2862
section tests/Parchwell.Verifier.Tests/Mutation/stryker-c5-config.json lines 1-56
section tests/Parchwell.Verifier.Tests/Mutation/layout/914_c5_pertest_qualification.py lines 1-60
section scripts/run-mutation-tests.py lines 15-35
section docs/operations/verifier-c5-sizing.md lines 1-20
section docs/operations/verifier-mutation.md lines 811-825
section docs/operations/k02-cpu-smoke.md lines 25-30
section docs/agents/factory.md lines 129-129
section tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py lines 1058-1064
section tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py lines 1120-1124
section tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py lines 1178-1182
section tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py symbol resolve_cohort
section tests/Parchwell.Verifier.Tests/Mutation/test_c5_cohort_source_pins.py lines 20-40
section tests/Parchwell.Verifier.Tests/Mutation/test_c5_cohort_source_pins.py lines 135-142
section tests/Parchwell.Verifier.Tests/Mutation/test_c5_workflow.py lines 2810-2818
section tests/Parchwell.Verifier.Tests/Mutation/c5_campaign.py lines 15-20
section tests/Parchwell.Verifier.Tests/Mutation/c5_campaign.py lines 385-390
section .github/workflows/k02-cpu-smoke.yml lines 1-20
section AGENTS.md heading Hard safety rules
section CLAUDE.md heading Model bindings
section docs/agents/factory-planning.md heading Item lifecycle step 1: Plan and plan check
section docs/agents/pull-requests.md heading Rules
section scripts/decision-log.py lines 1-20
section scripts/issue-context.py lines 1-20
```
