Revision: 2

Changes since revision 1 (`4643a6c1b52fd3ff332f7afb52a90f0d54dc5167`), on the [revision 1 check 7548453225](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7548453225):
- Finding 1: D1 (section 7) now states the read of the newest completed `scenario.yml` run, 48003688179, whose pods show 2 CPU and 4Gi of requests on the one workload node at once; D1 stays a deployment assumption with that evidence, and the former Q4 is dropped. The former Q5 is now Q4.
- Finding 2: the `Consume` path of the fatal-error mapping is cited (sections 3.4 and 9, S52), with the check's literal text.
- Finding 3: the timeline sentence on the 330 s deadline (section 3.3) is corrected, with the check's literal text.
- The check's two P2s marked `apply in implementation` are written in with their literal text: the chart-contract link (3A.3) and line 108 of `docs/operations/rehearsal.md` (3B.2, 3C.3).
- Section 10 (d) adds the two routes the check found: the Azure trigger step of `.NET verification` and `Lifecycle verification`.

Finding 1 removes an open question, so this revision gets one fresh check.

# c14-fencing-smoke: the fencing smoke that comes before the C14 plan

This plan covers the fencing smoke that [#794 decision 7461393530](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/794#issuecomment-7461393530) point 5 requires before the C14 plan is approved. It is an ordered set of three pull requests that let one manual workflow start a second subject instance with the same `group.instance.id` while the first still runs, three times, on Event Hubs, and record which instance gets a fatal error and with what code. No pull request of this plan dispatches anything, changes a verifier or an expected outcome, or publishes a result.

The C14 scenario plan (zombie role, fenced ending, verifier, scenario, expected outcome) is not this plan. It is planned after the smoke result exists, as the C18 and C06 smokes were planned before their scenario plans (#613 `c18-stop-smoke`, #650 `c06-static-smoke`). Section 3.9 states what each smoke result changes for that plan.

Base commit: `main` at `18801c22692c943cff3c6eebbd8cd1d52b9e1860` (the merge of pull request 845, the last C07 pull request). Every file and line cited below is read at that commit unless stated.

## 1. Goal and authority

Goal. After the three pull requests merge, a `Rehearsal C14` run passes on a `main` commit, and one dispatch of `.github/workflows/c14-fencing-smoke.yml` on that commit produces `c14-fencing-smoke.json` with three trials. In each trial a subject and a witness run as a static-membership group (borrowed identity: scenario C06, configuration C1, instance IDs `c06-subject` and `c06-witness`); 30 s after readiness the workflow applies a second subject Job (mode `consumer-overlap`) with the same `group.instance.id` `c06-subject` while the first still runs; it then records, for 150 s at most, which subject instance gets a consumer-error row with the fatal flag, its error code, whether either instance's container ends, whether the witness sees a rebalance, and whether the instance that stays holds the first instance's partitions. The evidence answers the open fact in ADR-022 Amendment 2's consequences: "Which subject instance Event Hubs fences on a duplicate `group.instance.id`, if either, and with what error, is not verified. A smoke before the C14 plan is approved settles it" (docs/adr/ADR-022.md line 144).

Today none of this runs:
- The worker admits the overlap Job name for a C07 subject only (`src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingOptions.cs` lines 27 to 33), and the chart schema rejects mode `consumer-overlap` for every scenario but C07 (`charts/parchwell/values.schema.json` lines 1246 to 1249).
- No script starts a second subject instance of a static-membership group while the first runs. The C06 smoke starts its successor only after the first Job is confirmed gone (`infra/scripts/phase/c06_static_smoke.py` lines 766 to 792; docs/operations/c06-static-smoke.md step 9).
- The rehearsal runner and its workflow offer C01, C03, C10, C04, C02 and C07 only (`infra/scripts/phase/rehearsal.py` line 29; `.github/workflows/scenario-rehearsal.yml` lines 11 to 17), and `REHEARSAL_GATED` holds the same six (`infra/scripts/phase/phase.py` line 1831).

Authority, in creation order (catch-up of #846 with parent #794 on 2026-12-09: `python3 scripts/decision-log.py --issue 846 --issue 794`, exit 0, 18 comments read):
- The issue body of #846: split entry 4 of #794 (C14: zombie role, overlap reuse from C07, fenced ending, fencing smoke, rehearsal, verifier, scenario and expected outcome); predecessors #802 and the five C07 pull requests of #810, the last #845; the fencing smoke "runs before the C14 plan is approved. The plan defines that smoke as its own step: what it runs, its inputs, its cap, and what each result changes in the expected outcome. The smoke reaches Azure, so it needs its own `## Decision` with Hari's thumbs-up before it is dispatched"; reuse of the C07 overlap and the C02 and C07 rehearsal support; mutation sizing where C14 changes a mutation target; the item adds itself to the rehearsal runner, `REHEARSAL_GATED` and the rehearsal workflow's input before its first dispatch, and each Azure dispatch waits for a passing rehearsal of the dispatched `main` commit (#736); the expected outcome, hypotheses, decision rules, verdict, every dispatch and every protected-path merge are Hari's; open points go under "Open questions for Hari".
- #794 [decision 7460439937](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/794#issuecomment-7460439937): adopts the standing decision [#499 7234963031](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/499#issuecomment-7234963031), all four points (label as plan approval; literal in-scope fixes; what still goes to Hari: "scope, money and dispatches not already decided, expected outcomes and verdicts, gate meaning, thresholds and the test set, job capacities and time limits, new NuGet packages, workflow changes beyond those already decided"; implementing tool Claude Code).
- #794 [decision 7461393530](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/794#issuecomment-7461393530): point 5 ("C14: a fencing smoke before the C14 plan is approved"); point 6 ("each item adds itself to the rehearsal runner, `REHEARSAL_GATED` and the rehearsal workflow's input before its first dispatch, smoke runs included"); point 7 (narrowing).
- #794 [decision 7461431864](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/794#issuecomment-7461431864): the #794 `ready-for-agent` label is the label point 1 of the standing decision reads for every child.
- #794 [decision 7547814561](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/794#issuecomment-7547814561): split entry 4 starts now; "The fencing smoke of point 5 of that decision still comes before the C14 plan is approved, and it needs its own decision with Hari's thumbs-up before any dispatch."
- #846 [decision 7547824082](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7547824082): links and adopts the four #794 decisions above for this issue; the #806 and #810 decisions are not adopted.
- #794 decisions [7461409221](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/794#issuecomment-7461409221), [7461519041](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/794#issuecomment-7461519041) and [7465075226](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/794#issuecomment-7465075226) are not adopted on #846; context only.
- docs/adr/ADR-022.md Amendment 2 (lines 107 to 146): "Overlap" (line 121: "At most two subject instances run at once ... Each runs the subject's configuration, `group.instance.id` included when the configuration names one"), "Fenced ending" (line 124), and the consequences (lines 143 and 144). docs/blueprint.md section 12: the C14 row (line 647) and its fold note (line 754).

Predecessors. Pull requests #802 (merged 2026-12-06T18:46:48Z) and #845 (merged 2026-12-09T08:23:53Z) were read through the REST API; decision 7547814561 records all five C07 pull requests merged, the last #845 at the base commit.

Evidence, not authority: [proposal revision 1](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/794#issuecomment-7460519809) (C14 rows); the approved C06 smoke plans ([c06-static-smoke r2](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/cb6eaf1183ea4532d9af9649782f43ac19512445/items/650/plan-c06-static-smoke.md), [c06-leader-smoke r2](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/8327915ebc130c15f738fe682854c0b0baeab011/items/650/plan-c06-leader-smoke.md)), whose workflow and module this plan copies; `results/C06/2026-12-03.md` (on Event Hubs, a static member that stopped and came back as a new Job with the same `group.instance.id` got its partitions back 7.392 to 7.652 s after the stop, and the other member saw no rebalance; run 47200909496); the C07 plan ([c07-run r7](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/e0cfc994ad6a6d4be74a14a2c3c3220b0d35be98/items/810/plan-c07-run.md)) for the overlap Job.

Reading taken. The issue body says "the plan defines that smoke as its own step". I read that as: the smoke is planned first, as its own contract-grade plan with its own pull requests and approval, and the C14 scenario plan follows its result. A smoke-only pull request may precede plan approval for this purpose (docs/agents/factory-planning.md "Item lifecycle step 1", last paragraph). This matches #613 and #650. Section 3.9 carries "what each result changes".

Approval route. This plan names a run of a workflow whose job uses the `parchwell-scenarios` environment, so its `## Approval` needs Hari's thumbs-up (docs/agents/factory.md "Item lifecycle" step 3), and it changes `.github/workflows/` (pull request 3), which Hari merges. Section 11 holds open questions, so the label alone does not approve it (standing decision point 1).

## 1a. Plan template

```
Item: C14 Zombie consumer sharing a group.id: fencing smoke (diagnostic, before the C14 plan)
Hypothesis: none decided. The smoke records which of two subject instances with one group.instance.id Event Hubs fences; librdkafka documents that "the existing consumer will be fenced and raise a fatal error" (S53) with Apache Kafka's coordinator. Recorded only.
Decision rules: recorded only; the labels of 3.5 decide no validity and no verdict.
Configurations: one: the borrowed scenario C06, configuration C1 (static membership, subject session.timeout.ms 120000, witness at the baseline 30000, every member debug cgrp).
Fault injected: a second subject Job (mode consumer-overlap) with the same group.instance.id, applied while the first runs.
Measures: the evidence file of 3.4.
Repeats: 3 trials in one dispatch (a diagnostic, not a scientific run; open question Q1).
Repeat timeline: section 3.3, "Timeline".
Harness changes needed: overlap admission for C06 C1 (3A); the smoke module and its rehearsal (3B); the smoke workflow, the rehearsal option and the gate (3C).
Enforced checks: the worker identity check and the chart schema rule of 3A, each extended, not new; none new.
Expected outcome file: none; the smoke is not scientific (3.8).
```

## 2. Scope

Three pull requests, merged in this order. Each has its own files, contracts, requirements and tests, and each merges green on its own. Pull request n is built only after pull request n - 1 has merged.

### 2.1 Pull request 1: `c14-smoke-overlap`

Files allowed to change:
1. `src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingOptions.cs`: `Validate` (lines 24 to 39) and its comment, only as 3A.1 states.
2. `charts/parchwell/values.schema.json`: the rule at lines 1246 to 1249 and the `$comment` at line 1241, only as 3A.2 states.
3. `charts/parchwell/templates/_consumer.tpl`: the comment at line 10, only as 3A.2 states.
4. `tests/Parchwell.Enrichment.Tests/ConsumerProcessing/ConsumerProcessingWorkerTests.cs`: new cases (6.1).
5. `charts/parchwell/tests/test_consumer_chart.py`: new cases (6.1).
6. `docs/operations/chart-contract.md` line 165 (3A.3).

No path in this list is in `.github/CODEOWNERS`. No C5 mutation input changes: `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` names neither `ConsumerProcessingOptions` nor any chart file (searched by `grep -c`, 0 matches each, at the base commit); its only Enrichment entries are lock files (lines 43 and 233).

### 2.2 Pull request 2: `c14-smoke-script`

Files allowed to change:
1. `infra/scripts/phase/c14_fencing_smoke.py` (new; 3.2 to 3.7).
2. `infra/scripts/phase/phase.py`: the `smoke` table in `main` (lines 1894 to 1897) gains the three commands of 3.2, and nothing else.
3. `infra/scripts/phase/rehearsal.py` (3B.1).
4. `infra/scripts/phase/tests/test_c14_fencing_smoke.py` (new).
5. `infra/scripts/phase/tests/test_rehearsal.py`: new C14 cases (6.2) and the loop change of section 5.
6. `docs/operations/c14-fencing-smoke.md` (new; 3.10) and `docs/operations/rehearsal.md` (3B.2).

No path in this list is protected.

### 2.3 Pull request 3: `c14-smoke-workflow`

Files allowed to change:
1. `.github/workflows/c14-fencing-smoke.yml` (new; 3C.1). Protected by `/.*/`, so Hari merges this pull request. Its only trigger is `workflow_dispatch` (AGENTS.md hard safety rule 8).
2. `.github/workflows/scenario-rehearsal.yml`: the option `- C14` after `- C07` in the `scenario` input, and nothing else (#794 decision 7461393530 point 6).
3. `infra/scripts/phase/phase.py`: `REHEARSAL_GATED` (line 1831) becomes `("C01", "C03", "C10", "C04", "C02", "C07", "C14")`, and the comment above it (line 1830) gains `; C14 from pull request 3 of plan c14-fencing-smoke, for the fencing smoke workflow`. Nothing else.
4. `infra/scripts/lifecycle/dispatch-state.py`: `"c14-fencing-smoke.yml"` appended to `WORKFLOWS` (line 19).
5. `infra/scripts/tests/test_dispatch_state.py`: the `WORKFLOWS` assertion at line 191 gains `"c14-fencing-smoke.yml"` at its end; the `evaluate` helper (lines 84 to 89) gains `runs_path("c14-fencing-smoke.yml"): page("workflow_runs", [])`; each `assertEqual(<n>, len(http.calls))` whose lookup requests `c14-fencing-smoke.yml` becomes `<n + 1>`, and no other assertion changes. The implementation notes list each changed line with its old and new value.
6. `infra/scripts/lifecycle/check-offline.sh`: `'c14-fencing-smoke.yml'` appended to the `required` tuple of `check_queue` (line 54); `.github/workflows/c14-fencing-smoke.yml` appended to the actionlint list at line 161 and to the `case` pattern at line 164.
7. `infra/scripts/phase/tests/test_storage_readiness_workflow.py`: the expected map (lines 34 to 44) gains `('c14-fencing-smoke.yml', 'smoke'): None`, and nothing else.
8. `infra/scripts/phase/tests/test_workflow.py`: the rehearsal options assertion (line 1022) becomes `['C01', 'C03', 'C10', 'C04', 'C02', 'C07', 'C14']`, and nothing else.
9. `infra/scripts/phase/tests/test_phase.py`: one new test (6.3).
10. `infra/scripts/tests/test_c14_fencing_smoke_workflow.py` (new).
11. `docs/operations/c14-fencing-smoke.md` ("Workflow" section) and `docs/operations/rehearsal.md` ("The gate" and the runner's lists) (3C.3).

Paths that must not change in any of the three: `scenarios/` (every `scenario.yaml` and `expected.yaml`), `results/`, `src/` other than 2.1 item 1, `src/Parchwell.Verifier*/`, `tests/Parchwell.Verifier.Tests/`, every `.csproj` and `Directory.*.props`, `charts/` other than 2.1 items 2, 3 and 5, `.github/workflows/scenario.yml` (so no scientific run of any scenario changes), every other workflow, `infra/scripts/phase/consumer_repeat.py`, `c06_static_smoke.py`, `c18_stop_smoke.py`, `pod_watch.py`, `archive.py`, `infra/scripts/lifecycle/lifecycle.sh`, `install-tools.sh`, `infra/persistent/`, `infra/ephemeral/`, `infra/cluster/`, `docs/adr/`, `docs/blueprint.md`, `AGENTS.md`, `CLAUDE.md`. `rehearsal.py` changes only in pull request 2; `phase.py` only as 2.2 item 2 and 2.3 item 3 state.

The module may import and call existing functions and classes of `phase.py`, `consumer_repeat.py`, `pod_watch.py` and `c06_static_smoke.py` (for example `prepare_shared`, `render`, `mode_job`, `blob_host`, `download_blob`, `ConsumerRepeats.storage_access`, `ConsumerRepeats.delete_check_job`, and the C06 module's `parse_rows`, `parse_time`, `stamp`, `clean` and `read_record`) without changing them.

## 3A. External contracts of `c14-smoke-overlap`

### 3A.1 Worker identity

In `ConsumerProcessingOptions.Validate`, the overlap instance is admitted when the scenario is C07, or when the scenario is C06 and the phase is C1, with role `subject` and the Job name `<run>-<lowercase phase>-r<repeat>-consumer-overlap` exactly. Code shape: `bool overlapInstance = (ScenarioId == "C07" || ScenarioId == "C06" && Phase == "C1") && Role == "subject" && StringComparer.Ordinal.Equals(JobName, overlapJob);`. Every other clause is unchanged. The comment above it becomes: `// C07's second subject instance, and in C06 C1 the C14 fencing smoke's second subject instance, runs as its own Job, so its Job name ends in "overlap", not in its role (ADR-022 Amendment 2, "Overlap"; plan c14-fencing-smoke 3A.1).` No failure name changes.

The plan source is unchanged: an overlap instance of C06 C1 is a subject, so it gets `group.instance.id` `c06-subject`, `session.timeout.ms` 120000 and `debug` `cgrp` (`ScenarioConsumerProcessingPlanSource.cs` lines 36 to 56; `scenarios/C06/scenario.yaml` lines 14 to 16 and 44 to 48).

### 3A.2 Chart

`values.schema.json`, the object at lines 1246 to 1249 becomes exactly:

```json
    {
      "$comment": "consumer-overlap is the second subject instance of C07, and of C06 configuration C1 for the C14 fencing smoke only (plan c14-fencing-smoke 3A.2).",
      "if": { "anyOf": [
        { "properties": { "scenario_id": { "const": "C07" } }, "required": ["scenario_id"] },
        { "properties": { "scenario_id": { "const": "C06" }, "configuration_id": { "const": "C1" } }, "required": ["scenario_id", "configuration_id"] }
      ] },
      "else": { "properties": { "runtime": { "properties": { "mode": { "not": { "const": "consumer-overlap" } } } } } }
    },
```

The rule at lines 1240 to 1245 (the two overlap values only on the C07 verify Job) is unchanged except its `$comment` (line 1241), which becomes `"The two overlap values belong to the C07 verify Job only; consumer-overlap is the second subject instance of C07, and of C06 C1 for the C14 fencing smoke."`, so a C06 Job that carries those values is still rejected. `_consumer.tpl` line 10 becomes `{{- /* The overlap instance of C07, and of C06 C1 in the C14 fencing smoke, is a second subject: its Job name differs, its role does not. */ -}}`. No template logic changes.

### 3A.3 Documentation

`docs/operations/chart-contract.md` line 165: "renders the second subject instance of C07" becomes "renders the second subject instance of C07, and of C06 configuration C1 for the C14 fencing smoke only ([plan c14-fencing-smoke](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846); the operations page is [c14-fencing-smoke.md](c14-fencing-smoke.md))"; "so the worker's identity check admits that name for a C07 subject only" becomes "so the worker's identity check admits that name for a C07 subject and a C06 C1 subject only"; "The schema rejects the mode for every other scenario" becomes "The schema rejects the mode for every other scenario and for C06 configuration C0". The link to `c14-fencing-smoke.md` is added in pull request 2, when that page exists; pull request 1 writes the sentence without it.

## 3B. External contracts of `c14-smoke-script`

### 3.2 Commands

`phase.py` `main`'s `smoke` table (lines 1894 to 1897) gains `"prepare-c14-fencing-smoke": ("c14_fencing_smoke.py", "prepare")`, `"run-c14-fencing-smoke": ("c14_fencing_smoke.py", "run")` and `"collect-c14-fencing-smoke": ("c14_fencing_smoke.py", "collect")`. Each takes no argument and calls that function of `Smoke(Phase(), Failure)`, as the six existing smoke commands do.

`prepare` calls `prepare_shared("C06", "C1", "C1", "c14f", purpose="c14_fencing_smoke", run_kind="smoke")` (`phase.py` line 469), so the run ID is `c14f-<GITHUB_RUN_ID>-<GITHUB_RUN_ATTEMPT>`. `scenario()` (line 87) admits C06, which is in `SCENARIOS` (line 32), and C06 is in `CONSUMER_SCENARIOS` (line 38), so the enrichment image is built and passed.

### 3.3 Trial

One dispatch runs N = 3 trials in sequence in one ephemeral environment. Before trial 1 the run performs the existing consumer storage write check, unchanged. If it ends `not_ready`, no trial starts, and every trial is `not_attempted`: with reason `safety_stop` when the check set the safety stop, and `consumer_storage_access_not_ready` otherwise.

Trial n (n = 1, 2, 3) is repeat n of scenario C06, configuration C1, phase C1, rendered by the chart. Its Jobs are `<run>-c1-r<n>-consumer-subject`, `<run>-c1-r<n>-consumer-witness` and `<run>-c1-r<n>-consumer-overlap`. Its record prefix is `<run>/C1/r<n>/consumer/` and its group is `<run>-c1-r<n>-consumers` (`ConsumerProcessingOptions.cs` lines 21 and 22). No start line, load generator or verifier runs. The topic has no producer, so the members consume no message (inference from the environment being created by the same job, as in the C06 smoke).

Steps, with literal bounds. Every bound is a proposed policy value, not a measurement (open question Q1):
1. Render and apply the subject Job, then the witness Job, each with `kubectl apply -f <file> --request-timeout=30s`. `subject_apply_started` and `witness_apply_started` are the runner's monotonic times just before each apply command starts.
2. Readiness, as the C06 smoke's step 2 (docs/operations/c06-static-smoke.md "Trials and bounds" step 2): poll the record prefix every 5 s, for at most 120 s after `witness_apply_started`, until exactly two member prefixes hold `registration.json` (one starting with the subject Job name plus `-`, one with the witness Job name plus `-`), each member's last `partition_event` row is `assigned`, the two sets are disjoint and their union is 0 to 31. Record each member's readiness row (`row_sequence`, `partitions`). Otherwise `not_attempted`, reason `readiness_not_observed`.
3. Pod read: `kubectl get pods -n parchwell -l job-name=<job> -o json --request-timeout=30s` for both Jobs. Each must have exactly one pod, in phase `Running`; otherwise `not_attempted`, reason `pod_not_running`. Record the first subject's pod name, UID and node.
4. Wait 30 s after readiness, then poll the record prefix once. A `partition_event` row after either member's readiness row makes the trial `not_attempted`, reason `rebalanced_before_overlap`.
5. Read the first subject's pod again (the form of step 3). It must be in phase `Running`, its `enrichment-consumer` container in state `running`, and with no `metadata.deletionTimestamp`; otherwise `not_attempted`, reason `first_not_running`. This is the confirmation ADR-022 Amendment 2 "Invalid run" requires for an overlap (line 130).
6. Render the overlap Job (mode `consumer-overlap`, repeat n) and apply it. Record `overlap_applied_at` (runner UTC, milliseconds) and its monotonic time. A failed render or apply makes the trial `not_attempted`, reason `overlap_render_failed` or `overlap_apply_failed`; the subject and witness Jobs are then deleted and confirmed as in step 9.
7. Observation: every 5 s, poll the record prefix and read the pods of the subject and overlap Jobs. Record the runner time (UTC, milliseconds) of these first sightings: `overlap_registered_seen_at` (the overlap member's `registration.json`), `overlap_assigned_seen_at` (an overlap `partition_event` row with `event` `assigned`), `first_fatal_seen_at` and `overlap_fatal_seen_at` (a `consumer_error` row of that instance with `is_fatal` true), `first_ended_seen_at` and `overlap_ended_seen_at` (that instance's `enrichment-consumer` container in state `terminated`), and `witness_event_seen_at` (a witness `partition_event` row after its readiness row). Observation ends at the first of:
   - `settled`: at least one of `first_fatal_seen_at`, `overlap_fatal_seen_at`, `first_ended_seen_at` and `overlap_ended_seen_at` is set, and 60 s have passed since the earliest of them;
   - `cap`: 150 s have passed since the overlap apply;
   - `deadline`: 330 s have passed since `subject_apply_started`.
   Record `end_reason`, `ended_at`, the number of polls, and whether the last poll's pod reads showed each subject instance's container `running`.
8. Final read, while every pod still exists: poll the record prefix once; download each of the three members' `registration.json`; read the pods of the three Jobs; read each Job's log with `kubectl logs job/<job> -n parchwell --request-timeout=30s` into a private file of at most 1048576 bytes (the form the rehearsal emulator handles, `rehearsal.py` line 238). Parse each log under 3.4 and keep only the parsed values.
9. Delete and confirm the overlap, subject and witness Jobs, in that order, with `ConsumerRepeats.delete_check_job` (`consumer_repeat.py` line 410). A failure sets the safety stop, and every later trial is `not_attempted` with reason `safety_stop`.

Timeline (repeat timeline of the template). Times from `subject_apply_started`, configured bounds, not measurements. Render and apply of two Jobs (each render bounded at 120 s and apply at 60 s by `Phase.run` timeouts, as in the C06 smoke); readiness at most 120 s after `witness_apply_started`; 30 s wait; one pod read (30 s bound); render and apply of the overlap Job; observation at most 150 s from the overlap apply, and never past 330 s from `subject_apply_started`; the final read and three Job deletes (each `delete_check_job` bounded by its own 90 s wait). The first subject's 360000 ms window runs from its own `Subscribe`, which follows its apply (`ConsumerProcessingWorker.cs` lines 65 to 79; `scenarios/C06/scenario.yaml` line 37), so no observation poll starts once 330 s have passed, at least 30 s before that window can end; the last poll can still run past 360 s within its own command bounds. A member at its window end leaves its consume loop and ends without a fatal error (lines 79 to 97), so without the deadline a window end inside observation could read as `neither` or as an end; the deadline makes such an end unlikely, and rule 5 of 3.5, which gives `neither` only at `cap`, keeps it from reading as `neither`. The witness's window starts later than the subject's. Each instance's container end is read from the pod, not from a watch, so no `kubectl ... --watch` and no log stream is used.

Why 150 s. librdkafka fences the existing member when the new member joins (S53), which needs no session to expire. The cap still covers the case where Event Hubs keeps the first member until its session times out: the subject's `session.timeout.ms` is 120000 and its last heartbeat can be up to one `heartbeat.interval.ms` (3000) before the overlap apply, so an eviction at session timeout falls before 150 s (inference from S53 and librdkafka CONFIGURATION.md's session timeout text cited by the C06 smoke plan, S3 there). Whether Event Hubs does either is what the smoke measures.

### 3.4 Evidence file

`collect` writes one file, `c14-fencing-smoke.json`: strict JSON, UTF-8, keys sorted, to `<artifacts>/c14-fencing-smoke/`. It never holds blob contents beyond the fields named here, tokens, exception messages, consumer-error reason text, log lines, member IDs, or any identifier AGENTS.md hard safety rule 7 bars. Shape, with literal key names (values illustrative):

```json
{
  "dialect": "c14_fencing_smoke",
  "schema_version": 1,
  "run_id": "<run>",
  "source_commit": "<40 lowercase hex>",
  "scenario": "C06",
  "configuration": "C1",
  "subject_session_timeout_ms": 120000,
  "witness_session_timeout_ms": 30000,
  "bounds": {"trials": 3, "readiness_cap_seconds": 120, "poll_interval_seconds": 5, "delay_after_ready_seconds": 30,
             "observation_cap_seconds": 150, "settle_seconds": 60, "deadline_after_subject_apply_seconds": 330},
  "consumer_storage_access": {"outcome": "ready", "attempts": 1, "elapsed_seconds": 0, "last_failure": null, "probe_delete_failed": false},
  "trials": [
    {
      "trial": 1,
      "outcome": "observed",
      "reason": null,
      "subject_job": "<run>-c1-r1-consumer-subject",
      "witness_job": "<run>-c1-r1-consumer-witness",
      "overlap_job": "<run>-c1-r1-consumer-overlap",
      "readiness": {"outcome": "ready", "polls": 4, "elapsed_seconds": 20, "last_condition": "ready"},
      "overlap_applied_at": "...",
      "observation": {"polls": 20, "end_reason": "settled", "ended_at": "...",
                      "overlap_registered_seen_at": "...", "overlap_assigned_seen_at": "...",
                      "first_fatal_seen_at": "...", "overlap_fatal_seen_at": null,
                      "first_ended_seen_at": "...", "overlap_ended_seen_at": null, "witness_event_seen_at": null,
                      "first_running_at_end": false, "overlap_running_at_end": true},
      "members": {
        "first": {
          "pod": "<name>", "pod_uid": "<uid>", "node": "<node>", "registered_utc": "...",
          "group_instance_id": "c06-subject", "session_timeout_ms": "120000", "debug": "cgrp",
          "readiness_row": {"row_sequence": 1, "partitions": [0, 1]},
          "partition_events": [{"row_sequence": 1, "event": "assigned", "partitions": [0, 1], "event_utc": "..."}],
          "consumer_errors": [{"row_sequence": 3, "source": "error_handler", "error_code": 82, "is_fatal": true, "event_utc": "..."}],
          "rows_truncated": false,
          "fatal_error_codes": [82],
          "container": {"state": "terminated", "exit_code": 1, "reason": "Error", "finished_at": "..."},
          "log_read": true, "log_truncated": false, "kip345_notices": 0
        },
        "witness": {"...": "the same keys"},
        "overlap": {"...": "the same keys"}
      },
      "member_count": 3,
      "new_pod": true,
      "fidelity": true,
      "kip345_notices": 0,
      "first_fatal": true,
      "overlap_fatal": false,
      "overlap_assigned": true,
      "witness_rebalanced": false,
      "survivor_holds_first_partitions": true,
      "overlap_to_first_fatal_seen_seconds": 5.2,
      "fenced": "first"
    }
  ]
}
```

Field rules:
- `outcome` is `observed` or `not_attempted`. `reason` is null for `observed`; otherwise one of `run_not_started`, `consumer_storage_access_not_ready`, `safety_stop`, `render_failed`, `apply_failed`, `readiness_not_observed`, `pod_not_running`, `rebalanced_before_overlap`, `first_not_running`, `overlap_render_failed`, `overlap_apply_failed`.
- Every trial object holds every key of the example, and every member object every key of `first`'s. A key whose step did not run is null, except that `members` always holds its three keys (each null when that member was never seen) and lists are `[]`. A `not_attempted` trial keeps what its earlier steps recorded.
- When `collect` finds no saved trial state, it writes three `not_attempted` trials with reason `run_not_started` and `consumer_storage_access` null. A trial without a final record is `not_attempted` with reason `run_not_started`.
- Member fields come from the final read of step 8. `pod`, `pod_uid`, `node`, `registered_utc`, `group_instance_id`, `session_timeout_ms` and `debug` follow the C06 smoke's rules (docs/operations/c06-static-smoke.md, evidence file field rules): the registration's identity fields and its `effective_settings` values, as strings, or null when absent. `readiness_row` is null for `overlap`.
- `partition_events` and `consumer_errors` keep only the keys shown, in `row_sequence` order, at most 64 rows each; `rows_truncated` is true when either list was cut. `fatal_error_codes` is the sorted list of distinct `error_code` values of the member's `consumer_error` rows with `is_fatal` true, from the uncut rows.
- `container` is read from the pod of step 8: `state` is `running`, `terminated`, `waiting` or null when no pod was read; `exit_code`, `reason` and `finished_at` come from `state.terminated` and are null otherwise.
- `log_read`, `log_truncated` and `kip345_notices` follow the C06 smoke's rules: `kip345_notices` counts the log lines that contain `Broker does not support KIP-345`; it is null when the log was not read. A log of 1048576 bytes or more is truncated.
- Times are RFC 3339 UTC strings. Worker and runner times are parsed as the C06 module does (`c06_static_smoke.py` `parse_time`, line 130): 0 to 7 fractional digits and a trailing `Z`, never `datetime.fromisoformat`.

Why the record is the fencing evidence. The worker records consumer errors for C06 (`ScenarioConsumerProcessingPlanSource.cs` line 49). It appends a `consumer_error` row from its error handler (`ConsumerProcessingWorker.cs` lines 61 to 63) and from `Consume` (lines 239 to 245), each with `error_code` and `is_fatal` (`ConsumerRecordCodec.cs` lines 54 to 58), and rethrows a fatal `Consume` error, so the process ends with `consumer_fatal_error` (line 56). Confluent.Kafka passes a fatal error to the error handler and to `Consume` with the original fatal code and `IsFatal` true (S52: `CreatePossiblyFatalError` for the error handler and `CreatePossiblyFatalMessageError` for `Consume` replace `Local_Fatal` with `rd_kafka_fatal_error`'s code). librdkafka propagates the fencing error to `error_cb` and to the consumer poll (S57). No worker change is needed for the evidence.

### 3.5 Labels

Each `observed` trial gets these labels. They are recorded only and decide no validity and no verdict; the classifier is new code in `c14_fencing_smoke.py`, tested by its unit tests.
- `member_count`: member prefixes that hold `registration.json` in the final read.
- `new_pod`: true when the overlap member's `pod` and `pod_uid` both differ from the first's; null when the overlap was not seen.
- `fidelity`: true when `first` and `overlap` both have `group_instance_id` `c06-subject`, `session_timeout_ms` `120000` and `debug` `cgrp`, and `witness` has `c06-witness`, `30000` and `cgrp`; false when any differs; null when any registration was not read. (The witness value 30000 is the baseline, `results/C06/2026-12-03.md`, "What was tested"; the C06 smoke checks the same values, `c06_static_smoke.py` lines 56 to 57 and 72 to 73.)
- `kip345_notices`: the sum of the three members' counts; null when any is null.
- `first_fatal`, `overlap_fatal`: true when that member's `fatal_error_codes` is not empty; false when it is empty; null when its record was not read.
- `overlap_assigned`: true when the overlap member wrote an `assigned` row; false when not; null when its record was not read.
- `witness_rebalanced`: true when the final read holds a witness `partition_event` row after its readiness row; false when none; null when not read.
- `survivor_holds_first_partitions`: only when `fenced` is `first` or `second`, else null. The survivor is the instance not fenced. Its holding is replayed from its `partition_events` (an `assigned` row replaces the holding, as C06 C1 is eager; a `revoked` or `lost` row removes its partitions). True when that holding at the final read equals the first's `readiness_row.partitions`; false otherwise; null when `rows_truncated` is true for the survivor.
- `overlap_to_first_fatal_seen_seconds`: the earliest of `first_fatal_seen_at` and `overlap_fatal_seen_at` minus `overlap_applied_at`, runner clock, 1 decimal; null when neither is set. It has the 5 s poll's granularity.
- `fenced`, the first rule that matches:
  1. `undetermined` when `fidelity` is not true, `member_count` is not 3, `new_pod` is not true, or `kip345_notices` is not 0;
  2. `both` when `first_fatal` and `overlap_fatal` are both true;
  3. `first` when `first_fatal` is true and `overlap_fatal` is false;
  4. `second` when `overlap_fatal` is true and `first_fatal` is false;
  5. `neither` when both are false, `observation.end_reason` is `cap`, and `first_running_at_end` and `overlap_running_at_end` are both true;
  6. `undetermined` otherwise.

That a fatal consumer-error row means "fenced" is inference from S53 and S57, which name fencing as the cause of a fatal consumer error for a static member; `fatal_error_codes` records the code so the reader can check it.

### 3.6 Exit status

`run-c14-fencing-smoke` exits 1 when any trial is `not_attempted` or has `fenced` `undetermined`, and 0 otherwise. `first`, `second`, `both` and `neither` are findings, not failures. `collect-c14-fencing-smoke` writes the evidence file from saved state even after a failed run command, and exits 1 only when it cannot write it.

### 3.7 Rehearsal of the smoke

#### 3B.1 Runner

`rehearsal.py`:
- `SUPPORTED` (line 29) gains `"C14"`; the module docstring names it.
- A rehearsal of `C14` rehearses the fencing smoke, not a scenario: it has one configuration, named `C1`, for which the runner writes the phase inputs of scenario C06, phase C1, configuration C1 (with whatever keys `prepare_shared` writes that the module reads), sets `PARCHWELL_SCENARIO` to `C06`, builds `Smoke(phase, Failure)` from `c14_fencing_smoke.py` with `phase.run` replaced by the emulator as `repeat` does (line 802), and calls `run` and then `collect`. It does not call `prepare`.
- The report entry for that configuration is `{"configuration": "C1", "outcome": <o>, "verify_wait": null, "root_status": null, "consumer_status": null, "reasons": <r>}`: `<o>` is `counted` when `run` and `collect` both returned 0, `not_counted` when either did not, and `not_run` when the broker did not start; `<r>` lists, in trial order, the `fenced` label of each `observed` trial and `not_attempted:<reason>` for the others, read from the written evidence file, or null when no file was written. The report's `schema_version` stays 1 and its other keys keep their meaning. `rehearsal_command_unsupported` applies as today.
- The emulator gains a command form only when the module issues it and no existing form matches; each added form gets a row in docs/operations/rehearsal.md and a test (6.2). The module should use the existing forms (record list, show and download as `consumer_repeat.py` issues them, `kubectl apply`, `kubectl get pods -l job-name=`, `kubectl logs job/<job>`, `kubectl delete job`, `helm template`), so that no form is added; the implementation notes state which, if any, was added.

The rehearsal broker is Apache Kafka (`confluentinc/cp-kafka:7.5.12`, `rehearsal.py` line 42), with `group.max.session.timeout.ms=300000` (line 756), so the subject's 120000 ms is admitted. A C14 rehearsal therefore shows Apache Kafka's fencing (ADR-022 line 144); that its coordinator fences the existing member is what S53 describes (inference for this broker version, not tested by any test of this plan). A rehearsal counts whatever determined label it sees; it is never evidence.

#### 3B.2 Rehearsal documentation

`docs/operations/rehearsal.md`: "The runner" states that `C14` rehearses the fencing smoke as above, and each list of rehearsable scenarios gains C14 with that note; "Limits" gains "A C14 rehearsal runs the fencing smoke against Apache Kafka; which member it fences is not evidence about Event Hubs." Pull request 2 leaves line 108 ("The workflow", the input options) unchanged.

### 3.8 Not scientific

The smoke is a diagnostic. It writes nothing under `results/`, has no `expected.yaml`, and produces no archive, judge or candidate. Its telemetry in the persistent Application Insights carries `scenario_id` C06, with run IDs that start `c14f-`; a query for a scientific C06 run must filter on the run ID (open question Q2).

### 3.9 What each result changes

This is the input the C14 scenario plan takes from the smoke. It proposes; the expected outcome, hypotheses and decision rules stay Hari's, decided on that plan.
- All three trials `first`: Event Hubs behaves as S53 describes for Apache Kafka. The C14 C1 design applies ADR-022 "Fenced ending" to the first subject instance; the C14 plan proposes a C1 hypothesis that the existing instance is fenced, with the observed `fatal_error_codes` as the expected fenced-receipt code, and that the overlap instance takes over its partitions where `survivor_holds_first_partitions` was true.
- All three `second`: Event Hubs fences the newcomer. The same, with "Fenced ending" applied to the overlap instance and the first instance surviving.
- All three `both`: no subject instance survives; the C14 plan proposes that the witness then holds every partition, and the design covers a repeat with two fenced receipts.
- All three `neither`: no instance was fenced within 150 s. "Fenced ending" never applies; under ADR-022 Amendment 2 both instances then end with completion receipts (line 133). The C14 plan raises to Hari whether C1 publishes "not fenced" as its finding or changes its question, and whether ADR-022 needs an amendment.
- Labels that differ across trials: the C14 plan proposes an expected outcome that allows either member to be fenced and decision rules that report which instance was fenced in each repeat (the alternative named in the [decision request](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/794#issuecomment-7460522589) point 5).
- Any trial `undetermined` or `not_attempted`: nothing changes; the control session posts the run link and the evidence file on #846 and hands off to Hari, whose decision any further dispatch is.
- In every case `overlap_to_first_fatal_seen_seconds` and `witness_rebalanced` inform the C14 C1 timeline (when the fence happens relative to the overlap, and whether the witness rebalances) and the verifier's rebalance count. The smoke is idle and short, so transferring these to a loaded C14 run is inference.

### 3.10 Operations page

`docs/operations/c14-fencing-smoke.md` (new) opens with two or three plain sentences: what the smoke does, that it is a diagnostic and not a scientific run, and the telemetry filter of 3.8. It then describes the trial (3.3), the evidence file (3.4), the labels (3.5), the exit status (3.6) and the rehearsal (3.7), citing this plan by path and revision on the plan branch. Pull request 3 adds the "Workflow" section (3C.3).

## 3C. External contracts of `c14-smoke-workflow`

### 3C.1 Workflow

File `.github/workflows/c14-fencing-smoke.yml`. It is `.github/workflows/c06-static-smoke.yml` at the base commit with exactly these changes:
- `name: C14 fencing smoke`.
- The one input is `confirm_fencing_smoke`: `description: Confirm the C14 fencing smoke, which applies and destroys the ephemeral environment`, `type: boolean`, `required: true`, `default: false`.
- Top-level `permissions` become `actions: read`, `contents: read`, `id-token: write`, in that order, as `scenario.yml` lines 54 to 57.
- `smoke` env: `PARCHWELL_PURPOSE: c14_fencing_smoke`, and `PARCHWELL_CONFIRM_FENCING_SMOKE: ${{ inputs.confirm_fencing_smoke && 'true' || 'false' }}` in place of `PARCHWELL_CONFIRM_STATIC_SMOKE`; the `guard` step tests `PARCHWELL_CONFIRM_FENCING_SMOKE` = `true`. `PARCHWELL_SCENARIO: C06`, `PARCHWELL_PHASE: C1`, `PARCHWELL_CONFIGURATION: C1` and `PARCHWELL_RUN_KIND: smoke` are unchanged.
- A new step directly after `checkout` and before `Install the pinned Terraform`:
  ```yaml
      - name: Require a passing rehearsal of this commit
        id: rehearsal
        shell: bash
        env:
          GITHUB_TOKEN: ${{ github.token }}
          PARCHWELL_SCENARIO: C14
        run: python3 infra/scripts/phase/phase.py require-rehearsal
  ```
- Step `prepare` runs `bash infra/scripts/phase/phase.sh prepare-c14-fencing-smoke`; step `smoke_run`, named `Run the three fencing trials`, runs `run-c14-fencing-smoke`; step `collect`, named `Collect the fencing smoke evidence`, runs `collect-c14-fencing-smoke`.
- Step `upload_smoke`, named `Upload the fencing smoke evidence`, uploads artifact `c14-fencing-smoke-${{ github.run_id }}-${{ github.run_attempt }}` from `${{ env.PARCHWELL_ARTIFACT_DIRECTORY }}/c14-fencing-smoke`; its other lines are unchanged.
- The `smoke` job's `report` step's `REQUIRED_STEPS` becomes `guard checkout rehearsal tools prepare azure_session`.

Everything else is byte-for-byte the C06 file's: the trigger (`workflow_dispatch` only), concurrency, both jobs' environments and `timeout-minutes: 360`, the other steps, their ids, order, text and `if` conditions, and the `stop` job. There is no `pull_request`, `pull_request_target` or `merge_group` trigger (AGENTS.md hard safety rule 9).

The gate. `require-rehearsal` reads `PARCHWELL_SCENARIO` (`phase.py` line 1837), so the step-level `C14` overrides the job's `C06` for that step only. With C14 in `REHEARSAL_GATED` it passes only when a `scenario-rehearsal.yml` run with `display_title` `Rehearsal C14`, `head_sha` equal to the dispatched commit, branch `main` and conclusion `success` exists (lines 1836 to 1876). On exit 1 no later step of the job runs except those with `always()`; `collect` and `upload_smoke` need `steps.prepare.outcome == 'success'`, which is false, and `delete_workload` and `destroy` need `azure_session`, which did not run, so nothing reaches Azure from the `smoke` job. The `stop` job still runs and stops AKS, as after any `smoke` failure.

### 3C.2 Rehearsal workflow and gate list

`scenario-rehearsal.yml` gains the option `- C14` after `- C07`; its `run-name: Rehearsal ${{ inputs.scenario }}` (line 2) then titles a C14 rehearsal `Rehearsal C14`. `REHEARSAL_GATED` gains `"C14"` (2.3 item 3). `scenario.yml` cannot select C14 (its options, `check-offline.sh` line 82 and `test_workflow.py` line 119), so this changes no scenario dispatch.

### 3C.3 Documentation

`docs/operations/c14-fencing-smoke.md` gains "Workflow": the file, its one input, the guard, the rehearsal gate step and what an operator must do (dispatch `scenario-rehearsal.yml` with C14 on `main` and wait for `success` before dispatching the smoke on the same commit), the shared concurrency group, the sweeper's `WORKFLOWS` entry, and that only a merged workflow on `main` is dispatched, under a `## Decision` with Hari's thumbs-up (Q3). `docs/operations/rehearsal.md` line 108 ("The workflow"): `(`C01`, `C03`, `C10`, `C04`, `C02` or `C07`)` becomes `(`C01`, `C03`, `C10`, `C04`, `C02`, `C07` or `C14`)`. "The gate" gains one paragraph: the C14 fencing smoke workflow runs the same gate as a step of its `smoke` job with `PARCHWELL_SCENARIO` `C14`; the scenario list "C18, C06, B04, B10 and the other scenarios are not gated" is unchanged in meaning, and C14's gate is described.

## 4. Requirements

### 4A. `c14-smoke-overlap`

- R1-1. WHEN `Validate` runs for scenario C06, phase C1, role `subject`, Job `<run>-c1-r<n>-consumer-overlap` and a pod name that starts with that Job name and `-`, THEN it passes.
- R1-2. WHEN it runs for C06 with phase C0 and the Job `<run>-c0-r<n>-consumer-overlap`, or for C06 C1 with role `witness` and the overlap Job name, THEN it throws `consumer_identity_invalid`. Every existing case of the C07 overlap theory keeps its expected result.
- R1-3. WHEN the chart renders scenario C06, configuration C1, mode `consumer-overlap`, THEN it renders one Job that equals the `consumer-subject` Job of the same values with every `consumer-subject` replaced by `consumer-overlap`, and `ConsumerProcessing__Role` is `subject`.
- R1-4. WHEN the chart is given C06 C0 with mode `consumer-overlap`, or any scenario other than C06 and C07 with that mode, THEN the schema rejects it. WHEN a C06 C1 `consumer-overlap` Job carries either overlap value, THEN the schema rejects it.

### 4B. `c14-smoke-script`

- R2-1. WHEN `prepare-c14-fencing-smoke` runs, THEN `phase.json` has scenario C06, phase C1, configuration C1, purpose `c14_fencing_smoke`, run kind `smoke`, and a run ID that starts `c14f-`.
- R2-2. WHEN the storage write check ends `not_ready`, THEN no member Job is applied, all three trials are `not_attempted` with the reason of 3.3, and the run exits 1.
- R2-3. WHEN trial n starts, THEN the subject Job and then the witness Job of repeat n are rendered by the chart and applied, in that order.
- R2-4. WHEN readiness is not met within 120 s of `witness_apply_started`, THEN the trial is `not_attempted` with `readiness_not_observed`, no overlap Job is applied, and both Jobs are deleted and confirmed.
- R2-5. WHEN a partition event follows a readiness row at the step 4 poll, THEN the trial is `not_attempted` with `rebalanced_before_overlap` and no overlap Job is applied.
- R2-6. WHEN the step 5 pod read shows the first subject not running, a terminated container or a deletion timestamp, THEN the trial is `not_attempted` with `first_not_running` and no overlap Job is applied.
- R2-7. WHEN readiness holds and the first subject runs, THEN the overlap Job `<run>-c1-r<n>-consumer-overlap` is rendered with mode `consumer-overlap` and applied 30 s or more after readiness, while the first subject's pod is running.
- R2-8. WHEN observation runs, THEN it ends `settled`, `cap` or `deadline` by the rules of 3.3 step 7, at the boundaries 60 s, 150 s and 330 s exactly.
- R2-9. WHEN observation ends, THEN the final read, the log reads and the three Job deletes run in the order of steps 8 and 9, and a failed delete sets the safety stop for later trials.
- R2-10. WHEN `collect` runs, THEN it writes `c14-fencing-smoke.json` with exactly the keys of 3.4, keys sorted, and none of the excluded content.
- R2-11. WHEN the labels are computed, THEN each follows 3.5 exactly, `fenced` by the first matching rule.
- R2-12. WHEN any trial is `not_attempted` or `undetermined`, THEN `run` exits 1; otherwise 0.
- R2-13. WHEN the rehearsal runs `C14`, THEN it rehearses the smoke as 3B.1 sets and writes the report entry of 3B.1, and `result` is `pass` only when that entry is `counted` and no failure is set.
- R2-14. WHEN the module runs under the rehearsal emulator, THEN it issues no command the emulator does not handle.

### 4C. `c14-smoke-workflow`

- R3-1. WHEN the workflow is dispatched with `confirm_fencing_smoke` false, or on a ref other than `refs/heads/main`, THEN step `guard` fails before any Azure login.
- R3-2. WHEN the workflow file is read, THEN it equals `c06-static-smoke.yml` with exactly the changes of 3C.1.
- R3-3. WHEN no successful `Rehearsal C14` run of the dispatched commit exists, or the lookup fails, THEN step `rehearsal` exits 1 before any tool install or Azure login.
- R3-4. WHEN `dispatch-state.py` loads, THEN `WORKFLOWS` ends with `"c06-static-smoke.yml", "c14-fencing-smoke.yml"`, so the sweeper treats a running smoke as an active dispatch (AGENTS.md hard safety rule 6).
- R3-5. WHEN `check-offline.sh` runs, THEN it checks the new workflow's concurrency and runs actionlint on it with the `queue` ignore.
- R3-6. WHEN `scenario-rehearsal.yml` is read, THEN its options are `C01, C03, C10, C04, C02, C07, C14` and nothing else in it changed.
- R3-7. WHEN `require-rehearsal` runs with `PARCHWELL_SCENARIO=C14`, THEN it passes only on a run titled `Rehearsal C14`.

## 5. Invariants and safety rules

- No pull request dispatches a workflow. The smoke and its rehearsal are dispatched after pull request 3 merges, only as Q3 decides.
- At most two subject instances run at once in a trial (ADR-022 Amendment 2 "Overlap"); the overlap Job is applied only after step 5 confirms the first runs.
- Each trial deletes and confirms its three Jobs before the next trial starts; a failed delete stops every later trial.
- No secret, token, connection string, tenant or subscription ID, consumer-error reason text, log line or member ID enters the evidence file (hard safety rule 7).
- The scientific C06 path does not change: `consumer_repeat.py` renders `consumer-overlap` for C07 only, `scenario.yml` is unchanged, and the schema still rejects `consumer-overlap` for C06 C0.
- Standing fixture rule (plan-pr skill "Plan rules" 2), for pull request 1's extended checks and any existing test that a change of this plan rejects: the implementer does exactly one of (a) change the fixture so it passes, keeping every assertion and the boundary the test exercises; (b) where invalid input is the test's purpose, keep the input and change the expected values to exactly what the plan's checks produce. No case is removed, no assertion loosened and no check changed beyond this plan. The implementation notes list each change with the check that forces it; the cold review and Codex review check each. One change is planned: `test_rehearsal.py` line 890 loops `phase.SCENARIOS[scenario]` for every `rehearsal.SUPPORTED` scenario, which raises `KeyError` for C14; the loop takes C14's configurations from the runner (`['C1']`, rendered as C06 C1) and keeps every assertion for the other six.

## 6. Test map

### 6.1 `c14-smoke-overlap`

- T1-1 (R1-1, R1-2), `ConsumerProcessingWorkerTests.cs`, a new theory beside the C07 overlap theory, with a phase parameter, run ID `c14f-1-1`: (`C06`, `C1`, `subject`, `c14f-1-1-c1-r2-consumer-overlap`, pod `c14f-1-1-c1-r2-consumer-overlap-abcde`) passes; (`C06`, `C0`, `subject`, `c14f-1-1-c0-r2-consumer-overlap`, `...-abcde`) throws `consumer_identity_invalid`; (`C06`, `C1`, `witness`, `c14f-1-1-c1-r2-consumer-overlap`, `...-abcde`) throws; (`C06`, `C1`, `subject`, `c14f-1-1-c1-r2-consumer-overlap`, pod `c14f-1-1-c1-r2-consumer-subject-abcde`) throws; (`C06`, `C1`, `subject`, `c14f-1-1-c1-r2-consumer-subject`, `...-consumer-subject-abcde`) passes. The existing C07 theory (lines 63 to 72) is unchanged and passes.
- T1-2 (R1-3), `test_consumer_chart.py`: `member_cases` also yields `case('C06', 'C1', 'consumer-overlap', repeat)` for repeats 1 and 5; a new `c06_overlap_render(directory)` asserts, for C06 C1, what `c07_overlap_render` asserts for C07 (lines 410 to 422).
- T1-3 (R1-4): the bad cases keep `case('C06', 'C0', 'consumer-overlap')` (line 375's loop, unchanged) and gain `case('C06', 'C1', 'consumer-overlap')` with `OVERLAP_VALUES` set, and `case('C04', 'C1', 'consumer-overlap')`.

### 6.2 `c14-smoke-script`

`test_c14_fencing_smoke.py`, a scripted command runner and a fake clock, modelled on `test_c06_static_smoke.py`:
- T2-1 (R2-1): `prepare-c14-fencing-smoke` writes the phase identity `('C06', 'C1', 'C1', 'c14f-123-1', 'c14_fencing_smoke', 'smoke')` for run ID 123, attempt 1; each of the three commands with an argument exits 2.
- T2-2 (R2-2): storage check `not_ready`: no `kubectl apply`; three `not_attempted` trials; exit 1; once with the safety stop set (reason `safety_stop`) and once without (`consumer_storage_access_not_ready`).
- T2-3 (R2-3, R2-7): the command sequence of a successful trial: subject apply, witness apply, polls, pod reads, the step 4 poll at readiness plus 30 s, the step 5 pod read, the overlap render with mode `consumer-overlap` and repeat n, the overlap apply, observation polls, the final read, three log reads in the form `kubectl logs job/<job> -n parchwell --request-timeout=30s`, and the deletes in the order overlap, subject, witness.
- T2-4 (R2-4): readiness not met at 120 s after the witness apply: `readiness_not_observed`; at 119.9 s met: the trial goes on.
- T2-5 (R2-5): a witness `partition_event` with `row_sequence` one above its readiness row at the step 4 poll: `rebalanced_before_overlap`; no overlap apply.
- T2-6 (R2-6): three cases at step 5: pod phase `Succeeded`; container `terminated`; a `deletionTimestamp`. Each `first_not_running`, no overlap apply.
- T2-7 (R2-8): observation boundaries: a first fatal row seen at overlap + 10 s ends `settled` at the first poll at or after overlap + 70 s, not at 69.9 s; no sighting ends `cap` at the first poll at or after 150 s, not before; with `subject_apply_started` placed so that 330 s falls before overlap + 150 s, the end is `deadline` at the first poll at or after 330 s.
- T2-8 (R2-11), `ClassifyTests`, each from a built trial, one rule per case: (1) fidelity false gives `undetermined`; (2) `member_count` 2 gives `undetermined`; (3) `new_pod` false; (4) `kip345_notices` 1; (5) `kip345_notices` null; each `undetermined` even with a fatal row; (6) both fatal: `both`; (7) first only: `first`; (8) overlap only: `second`; (9) neither, `cap`, both running at end: `neither`; (10) neither, `deadline`: `undetermined`; (11) neither, `cap`, first not running at end: `undetermined`; (12) a non-fatal error row only (`is_fatal` false, code -185): not fatal; (13) `survivor_holds_first_partitions` true for `first` with the overlap's replayed holding equal to the first's readiness set, false when one partition differs, null for `neither`, null when the survivor's rows were truncated; (14) `fatal_error_codes` `[82]` from two fatal rows with code 82 and one non-fatal row with code -185; (15) a worker time with seven fractional digits `2026-12-09T10:00:00.1234567Z` parses; (16) `overlap_to_first_fatal_seen_seconds` 5.2 from sightings 5.2 s apart.
- T2-9 (R2-10): the evidence file has exactly the keys of 3.4, sorted; a trial state holding an extra key or a reason text is not copied into the file; missing saved state gives three `run_not_started` trials.
- T2-10 (R2-12): exit 0 for three `first` trials; exit 1 for one `undetermined` among them; exit 1 for one `not_attempted`.
- T2-11 (R2-9): a failed `delete_check_job` in trial 1 makes trials 2 and 3 `not_attempted` with `safety_stop`.

`test_rehearsal.py`:
- T2-12 (R2-13): a `ScriptedRehearsal` for `C14` with a fake smoke whose `run` and `collect` return 0 and whose evidence file holds three `first` trials writes `{"configuration": "C1", "outcome": "counted", "verify_wait": null, "root_status": null, "consumer_status": null, "reasons": ["first", "first", "first"]}` and `result` `pass`; with `run` returning 1 and one trial `not_attempted` with `readiness_not_observed`, the entry is `not_counted` with that reason as `not_attempted:readiness_not_observed`, and `result` `fail`.
- T2-13 (R2-14): the real module, run against `rehearsal.Emulator` with scripted hosts, records no unsupported command for one trial (the helm render test at lines 879 to 900 extended to C14's three modes).

### 6.3 `c14-smoke-workflow`

- T3-1 (R3-1), `test_c14_fencing_smoke_workflow.py`: the guard refuses without confirmation or off `main`.
- T3-2 (R3-2): the file equals `c06-static-smoke.yml` with the changes of 3C.1 applied, compared as parsed YAML and as the list of step ids `guard checkout rehearsal tools ...` in order.
- T3-3 (R3-3): the `rehearsal` step's `env` is exactly `{GITHUB_TOKEN: ${{ github.token }}, PARCHWELL_SCENARIO: C14}`, it has no `if`, and it precedes every step that installs a tool, logs in or applies infrastructure.
- T3-4 (R3-4), `test_dispatch_state.py`: the 2.3 item 5 edits.
- T3-5 (R3-5): `check-offline.sh` run as acceptance (A4).
- T3-6 (R3-6), `test_workflow.py`: the options list of 2.3 item 8.
- T3-7 (R3-7), `test_phase.py`: `test_c14_needs_a_rehearsal_titled_for_c14`, the C07 test's shape (lines 2516 to 2525) with C14: `'C14' in phase.REHEARSAL_GATED`; pass on `Rehearsal C14`; fail on `[]` and on `Rehearsal C07`; `unavailable` on a URL error.
- `test_storage_readiness_workflow.py`: the map entry of 2.3 item 7.

## 7. Deployment assumptions

How evidence was taken: the C06 smokes and the C06 run ran on fresh connections; the smokes were idle. This smoke is idle too (no producer), on fresh connections.
- D1. Three consumer pods (the witness and two subject instances, each requesting 500m CPU and 1Gi, `_consumer.tpl` resources) schedule together on the single `workload` node. Evidence, a live-fact read (docs/agents/factory-planning.md "Live facts"): the newest completed `scenario.yml` run, 48003688179 (C02, created 2026-12-08, `success`), artifact 16150633538 (`c02-C1-pods-48003688179-1`), downloaded through the REST API and read 2026-12-09. In repeat 1, `c02-...-c1-r1-consumer-subject/pods.stop.json` shows the subject pod (requests 500m CPU, 1Gi, started 08:32:04 UTC), `c02-...-c1-r1-consumer-witness/pods.json` the witness pod (500m, 1Gi, started 08:32:05) and `c02-...-c1-r1-start-line/pods.json` the start-line pod (1 CPU, 2Gi, container 08:32:19 to 08:32:26), all on node `aks-workload-29100019-vmss00001s`. `infra/cluster/aks.tf` lines 43 to 45 make `workload` one `Standard_D4ds_v5` node with autoscaling off. So that node held 2 CPU and 4Gi of requests at once in a completed run, against 1.5 CPU and 3Gi for this smoke's three consumer pods. That the scheduler places the three pods follows from the requests (inference: no run has scheduled three consumer pods). The earlier read of the C07 run 48279696553 (`status` `waiting`, no artifacts, 2026-12-09) shows nothing. If a pod does not schedule, the overlap is never registered and the trial is `undetermined` (`member_count` 2), and the control session hands off under Q3's exhaustion action.
- D2. The borrowed group shape (C06 C1: subject `session.timeout.ms` 120000, witness baseline, every member `debug` `cgrp`, idle) gives the same fencing behaviour as the C14 C1 configuration, which is not yet designed. Evidence: none; inference. The C14 plan states what it reuses. Open question Q2.

## 8. Acceptance commands

- A1 (`c14-smoke-overlap`): `./scripts/verify-dotnet.sh --project Parchwell.Enrichment.Tests`, cited as a partial run (docs/agents/pull-requests.md "Verification gates" step 1); `python3 -m pytest charts/parchwell/tests -q`; `npm run check:docs`.
- A2 (`c14-smoke-script`, `c14-smoke-workflow`): `python3 -m pytest infra/scripts/phase/tests infra/scripts/tests -q`; `bash infra/scripts/lifecycle/check-offline.sh`; `npm run check:docs`.
- A3 (each): `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --base BASE_SHA --head HEAD_SHA --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` prints `"status": "qualified"`; recorded in the implementation notes. A target re-measurement or renewal requirement is a stop (section 13).
- A4 (`c14-smoke-script`): a local `PARCHWELL_SCENARIO=C14 python3 infra/scripts/phase/phase.py rehearse` on the pull request head, where Docker is available, exits 0 with the C1 entry `counted`; its report is summarized in the implementation notes. Where Docker is not available, the implementer records that, and the first `Rehearsal C14` dispatch (Q3) is the first such run.
- A5 (each): the hosted `.NET verification` check green on the final head.
- A6 (each): `git diff --name-only <merge base>` lists only the files the pull request's part of section 2 allows; an ASCII scan of the changed text finds nothing outside ASCII.

## 9. Sources

Documentation tools used: the Microsoft Learn MCP server (`microsoft_docs_search`, query "Event Hubs Kafka group.instance.id static membership fenced instance duplicate consumer", 2026-12-09) and the raw files at their pinned tags, read as text with `curl` from `raw.githubusercontent.com`, 2026-12-09.
- S1. Microsoft Learn, [Apache Kafka client configurations for Azure Event Hubs, "Troubleshooting common issues"](https://learn.microsoft.com/azure/event-hubs/apache-kafka-configurations#troubleshooting-common-issues): "Not receiving all data from all partitions | Zombie consumer application running in your environment with the same `group.id` | Isolate and kill the zombie application". [Event Hubs features, "Architecture"](https://learn.microsoft.com/azure/event-hubs/event-hubs-features#architecture): "set a unique `group.instance.id` per consumer instance (static membership)". No page returned states what Event Hubs does with a duplicate `group.instance.id`.
- S52. Confluent.Kafka v2.16.0 [src/Confluent.Kafka/Impl/SafeKafkaHandle.cs](https://github.com/confluentinc/confluent-kafka-dotnet/blob/v2.16.0/src/Confluent.Kafka/Impl/SafeKafkaHandle.cs) (SHA-256 `c297a0f5963586d1e412ff0560560fc04513f99934ca538947109f551109b116`), lines 207 to 221: `CreatePossiblyFatalError` returns `CreateFatalError()` for `Local_Fatal`, which reads `rd_kafka_fatal_error` and builds `new Error(err, reason, true)`. [src/Confluent.Kafka/Consumer.cs](https://github.com/confluentinc/confluent-kafka-dotnet/blob/v2.16.0/src/Confluent.Kafka/Consumer.cs) (SHA-256 `0b1b21af9f763a7fc5c81e81fed15a36eadb1c05cd0185a86fb45c6bad6cb3ad`), lines 104 to 110: the error callback passes `CreatePossiblyFatalError(err, reason)` to the error handler. The same file, lines 997 to 1012: `Consume` throws `ConsumeException` with `kafkaHandle.CreatePossiblyFatalMessageError(msgPtr)`; `SafeKafkaHandle.cs` lines 197 to 205: that method returns `CreateFatalError()` for a message whose error is `Local_Fatal`. The package version is pinned at `Directory.Packages.props` line 9 (`2.16.0`).
- S53. librdkafka v2.16.0 [INTRODUCTION.md](https://github.com/confluentinc/librdkafka/blob/v2.16.0/INTRODUCTION.md) (SHA-256 `109a00994a9c8eed91564b11af7b95251363dac6e514740563fb4f69b378de31`), lines 1693 to 1697: "If a new consumer joins the group with same `group.instance.id` as an existing consumer, the existing consumer will be fenced and raise a fatal error. The fatal error is propagated as a consumer error with error code `RD_KAFKA_RESP_ERR__FATAL`, use `rd_kafka_fatal_error()` to retrieve the original fatal error code and reason."
- S57. The same file, lines 2394 to 2412 ("Fatal consumer errors"): the fatal error "is propagated on the fenced existing consumer" through `error_cb` and through `rd_kafka_consumer_poll()`; "The consumer will automatically stop consuming when a fatal error has occurred".
- Repository, at the base commit: docs/adr/ADR-022.md Amendment 2; docs/blueprint.md section 12; `results/C06/2026-12-03.md`; the code, charts, workflows and documents cited above.

Confirmed and inferred. Confirmed by a cited source: S1's symptom and recommendation; S52's fatal-error mapping; S53's fencing of the existing consumer with Apache Kafka's coordinator; S57's propagation and stop. Inferred, and labelled where used: that a fatal consumer-error row for a static member means it was fenced (3.5); that the rehearsal's Apache Kafka 3.5 broker fences the existing member (3B.1); that the 150 s cap covers an eviction at session timeout (3.3); that the members consume no message (3.3); that the result transfers to C14 C1 (D2, 3.9). Not known: what Event Hubs does, which is the smoke's question.

## 10. Plan-check answers

- (a) Effort that scales with a number unknown at planning time: none in the build. Trials are 3, members 3 per trial, rows kept at most 64 per list, logs at most 1048576 bytes. Dispatches: one `Rehearsal C14` and one smoke after pull request 3 merges, each cap 1 (Q3), exhaustion action: hand off to Hari with the run link and the evidence. Cold-review rounds follow docs/agents/pull-requests.md rule 8's budget.
- (b) Stricter than the parent: no approved parent plan exists beyond the split entry and decisions. Against ADR-022 Amendment 2 "Overlap": step 5 requires a running container and no deletion timestamp, not only a running pod, as C07's overlap read does (c07-run 3C.2 O3); step 9 confirms every Job gone before the next trial, which the ADR does not require of a smoke.
- (c) Tests depending on code, data or behaviour neither on `main` nor in the pull request: pull request 2 depends on pull request 1 (the C06 C1 overlap admission) and pull request 3 on pull request 2 (the module, the commands and the rehearsal support); each is built after its predecessor merges. D1 and D2 have no offline test.
- (d) Routes the plan depends on, each read at the base commit:
  - The required `.NET verification` check with `c5_runtime.py check` (`.github/workflows/dotnet-verification.yml`): no C5 input changes in any pull request (2.1; A3).
  - The worker's identity check (`ConsumerProcessingOptions.cs` lines 26 to 35): rejects a C06 overlap Job name today; changed by 3A.1, tested by T1-1.
  - The chart schema (`values.schema.json` lines 1246 to 1249): rejects C06 `consumer-overlap` today; changed by 3A.2, tested by T1-2 and T1-3. `jobs.yaml` line 7 already dispatches `consumer-overlap` to the consumer Job for any scenario, and `_consumer.tpl` lines 11 and 14 admit C06 as a consumer scenario and set the overlap role to `subject`.
  - `phase.py` `scenario()` (line 87) and `SCENARIOS` (line 32): admit C06; `CONSUMER_SCENARIOS` (line 38) builds the enrichment image for C06; `main`'s smoke table (lines 1894 to 1904) loads a module's `Smoke`; changed by 2.2 item 2.
  - `require-rehearsal` (`phase.py` lines 1835 to 1876): reads `PARCHWELL_SCENARIO`, so the step-level `C14` applies; passes only for `Rehearsal C14` once C14 is in `REHEARSAL_GATED` (2.3 item 3, T3-7). `scenario-rehearsal.yml` line 2 sets that title; 3C.2 adds the option.
  - The rehearsal runner (`rehearsal.py` lines 598 to 834) and emulator (lines 217 to 244): reject C14 today (`rehearsal_scenario_unsupported`); changed by 3B.1, tested by T2-12 and T2-13. The emulator handles `kubectl apply` of a second Job name as a second host (docs/operations/rehearsal.md "The runner"), the pod read with container state (`rehearsal.py` lines 235 to 237 and 378 to 405), and `kubectl logs job/<job>` (line 238).
  - `ConsumerRepeats.storage_access` and `delete_check_job` (`consumer_repeat.py` lines 345 and 410): reused unchanged.
  - The sweeper's dispatch lookup (`dispatch-state.py` line 19): changed by 2.3 item 4 so a running smoke counts as active (AGENTS.md hard safety rule 6).
  - `check-offline.sh` `check_queue` and actionlint (lines 52 to 58, 161 to 170): changed by 2.3 item 6; its loop otherwise runs plain actionlint on every workflow, which rejects `queue`.
  - The `parchwell-scenarios` environment admits only `main` (ADR-023; AGENTS.md hard safety rule 8): the guard and the dispatch rule match.
  - The `.NET verification` step "Check Azure workflow triggers" (`scripts/azure-trigger-gate.py` lines 17 and 286 to 296): fails only a workflow with an Azure marker that also has a `pull_request`, `pull_request_target` or `merge_group` trigger; the new workflow has `workflow_dispatch` only, so it passes.
  - The required `Lifecycle verification` check (docs/agents/factory-implementation.md line 36): runs `infra/scripts/tests` by unittest discovery, which includes the phase tests through `infra/scripts/tests/test_phase_bridge.py`, `check-offline.sh` (changed by 2.3 item 6) and `charts/parchwell/tests/check.sh` (which runs `test_consumer_chart.py`); these accept the change once the planned edits and tests land, and the fixture and stop rules cover a rejection.
  - The verifier and the mutation routes: not on this plan's route; no verifier runs.

## 11. Open questions for Hari

- Q1. Policy values and label rules (standing decision point 3: thresholds and time limits). Proposed: 3 trials; readiness cap 120 s after the witness apply; poll 5 s; wait 30 s after readiness before the overlap; observation cap 150 s after the overlap apply; settle 60 s after the first fatal row or end seen; deadline 330 s after the subject apply; job `timeout-minutes: 360` (as the C06 smoke); the `fenced` rules of 3.5 (fatal consumer-error row means fenced; `neither` only at `cap` with both running); the rehearsal counting rule of 3B.1 (counted when `run` and `collect` exit 0, whatever determined label Apache Kafka gives). Alternatives: fewer trials (1) at lower cost and less evidence of consistency; a longer cap (for example 300 s, which needs a shorter wait or another identity, because the first subject's 360000 ms window bounds the trial).
- Q2. Borrowing the C06 C1 identity. (a) Admitting `consumer-overlap` for C06 C1 in the worker and chart (3A), a harness change to a scenario whose verdict is published, used by the smoke only. (b) The telemetry risk: the smoke's records in the persistent Application Insights carry `scenario_id` C06, filtered by run IDs that start `c14f-` (3.8); Hari accepted the same kind of risk by name for the C18 smoke borrowing C03 ([#613 decision 7237226936](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/613#issuecomment-7237226936) point 4). (c) D2, the transfer from the borrowed shape to C14 C1, accepted by name. Alternative: add a minimal `scenarios/C14/scenario.yaml` now with its own static membership and overlap; that fixes C14 C1 settings before the scenario plan exists and touches the scenario contract, reader, worker admission, chart lists and packaging (my estimate, 2026-12-09, from the C07 member pull request's file list: about 20 files more).
- Q3. Dispatches (AGENTS.md hard safety rule 8; standing decision point 3). Proposed: after pull request 3 merges, one `scenario-rehearsal.yml` dispatch with C14 on `main`, then, once it concludes `success`, one `c14-fencing-smoke.yml` dispatch with `confirm_fencing_smoke` true on the same commit, both by the control session of #846. The smoke dispatch is recorded first in a `## Decision` carrying `Confirmation: thumbs-up required` and waits for Hari's thumbs-up (the issue body; decision 7547814561). Cap: one each; a failed or cancelled rehearsal may be dispatched once more on the same commit. Exhaustion: post the run link and the evidence on #846 and hand off to Hari.
- Q4. The split into three pull requests (section 2): pull requests 1 and 2 touch no protected path and merge under the merge rule; pull request 3 is Hari's. Alternative: one pull request, all Hari-merged.

## 12. Deferred work

- The smoke and rehearsal dispatches. On the C14 verdict path; execution only after pull request 3 merges, under Q3. Responsible: the control session of #846. Completion evidence: a successful `Rehearsal C14` run and a smoke run whose artifact holds `c14-fencing-smoke.json`, both on the same `main` commit. Gate it blocks: the C14 scenario plan's approval.
- The C14 scenario plan (zombie role, fenced ending, verifier, scenario, expected outcome, mutation sizing). On the verdict path; planned after the smoke result, under 3.9. Responsible: a planning session on #846 started by the control session. It also decides whether `Rehearsal C14` then rehearses the scenario instead of the smoke, whether the smoke workflow stays, and whether the C06 C1 overlap admission of 3A is removed. Gate it blocks: every C14 scenario pull request.
- The C07 `scenario.yml` run 48279696553: not this plan's work.

## 13. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope of this plan; when the predecessor pull request has not merged; when an existing offline check or test rejects a planned file in a way the standing fixture rule (section 5) does not cover, for example a check that refuses `actions: read` in a workflow other than `scenario.yml`; when the module needs a command form the emulator lacks and adding it would change an existing form; when A3 reports a mutation input change; or when any pull request would need to dispatch a workflow.

## 14. Size estimate

Estimates, 2026-12-09, by analogy with the C06 smoke's module and tests (`c06_static_smoke.py` 902 lines; `test_c06_static_smoke.py` about 1130 lines) and the C07 rehearsal pull request, not measured; size is reported, not enforced.
- `c14-smoke-overlap`: 6 files, about 80 changed lines.
- `c14-smoke-script`: 6 files, about 1800 changed lines (module about 650, its tests about 900, rehearsal runner and tests about 200, documentation about 100).
- `c14-smoke-workflow`: 11 files, about 550 changed lines (workflow 280, its test about 150, the rest small).
