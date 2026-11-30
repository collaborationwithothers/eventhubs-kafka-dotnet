Revision: 2

Changes since revision 1, applying #650 [decision 7271619655](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7271619655) (confirmed by Hari's thumbs-up, `scripts/decision-log.py --issue 650`) on the [revision 1 plan check](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7271556902):
- B1 to B4 answered: the design (stop whichever member leads), the 25 s threshold, one dispatch after merge, and A1 to A3 accepted by name for this smoke. Section 11 states `None`; the questions and answers are kept in section 11a. Sections 1, 3.3, 3.6, 5, 7 and 12 cite the decision.
- B5: the basis text for 25 s in section 3.3, replaced with the check's literal text.
- B6: section 3.1 keeps only steps 1 and 2 of the parent sequence, and its rule reference names rule 2 of `static_membership` (3.3), each with the check's literal text.
- The check's P2-1 and P2-2 stay `apply in implementation`; this revision does not change the test map for them.

This revision answers open questions, so it gets a fresh check ([decision 7271619655](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7271619655), last paragraph).

# c06-leader-smoke: the C06 smoke stops the group leader

This plan covers one pull request. It changes the C06 static smoke so that each trial stops whichever member is the group leader, instead of always the subject, and starts a successor for that member with the same `group.instance.id`. It is the level 2 follow-up that Hari's [decision 7260632673](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7260632673) point 6 requires before the C06 `expected.yaml` plan, because in all three trials of the first smoke the stopped subject was a follower. It changes no workflow, worker, chart, scenario, verifier or expected outcome, and publishes no result.

Base commit: `main` at `e156f26471b9a1150b31264775fa78947c5675b0` (the merge of #667). Every repository citation below is read at that commit.

## 1. Goal and authority

Goal. Produce live evidence of what happens on Event Hubs when a static member that is the group leader stops and a successor with the same `group.instance.id` rejoins within its session timeout: whether the other member sees a rebalance, and whether the successor gets the stopped member's partitions. The first smoke answered this only for a follower.

Evidence that sets the need (read, not assumed):
- [Control action 7271113925](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7271113925): run [46363532853](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/46363532853), three `observed` trials, each `static_membership` `honoured`, each `stopped_subject_role` `follower`; the control session recorded that the first case of decision 7260632673 point 6 applies.
- The artifact of that run (ID 15353591940, ZIP SHA-256 `f7df6aeecdf4ef1c314f053a11dc6effe86fe281af52f79a7d9617e0b7a3ab90`, matching the digest the control action records), read by this session through the REST API on 2026-11-30. In each trial the subject registered before the witness (by 0.77 s, 0.98 s and 1.15 s: `registered_utc` 06:37:25.610 against 06:37:26.378, 06:41:10.914 against 06:41:11.891, 06:44:52.422 against 06:44:53.574), and the witness was the leader every time (its one join has `leader` true and `member_count` 2). So the earlier member was not the leader in any trial. Inference: changing the start order is not a reliable way to make the subject the leader. That is why this plan chooses the stopped member by role (section 11a, question 1; decision 7271619655 point 1).
- In the same file, the successor's first `assigned` row came 6.07 to 7.60 s after the first subject's `stop_observed_utc`, and the successor's first `assigned` row's `event_utc` was 7.0 to 8.3 s after `delete.issued_at` (06:38:11.859 to 06:38:18.882, 06:41:55.043 to 06:42:02.074, 06:45:36.839 to 06:45:45.123). Those are a pod clock against the runner clock, three trials, idle, on one node.

Authority, in creation order:
- The issue body of #650 (split entry 3 of #597; planning by Claude Code with this skill; the expected outcome, every verdict rule, any workflow change, any policy value or timeout, and every dispatch not named by an approved plan are Hari's).
- On parent #597: [decision 7235680921](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/597#issuecomment-7235680921) points 1, 3 and 6; [decision 7236013792](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/597#issuecomment-7236013792) points 1 and 2.
- #650 [decision 7255375760](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7255375760) (confirmed): point 3 (instance IDs `c06-subject` and `c06-witness`), point 4 (the five-part C06 split) and point 6 (approval route: a revision whose fresh check states `Blocking findings: none` with open questions `None` is approved, and the control session records the `## Approval`; protected-path merges stay with Hari).
- #650 [decision 7260632673](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7260632673) (confirmed): point 2 (the smoke's policy values), point 5 (level 1, and "Level 2 (not now). Choosing the stopped member by role, to test a leader restart on purpose.") and point 6 ("A level 2 follow-up is planned before the C06 `expected.yaml` plan when any of these holds: every trial's stopped subject had the same role; ...").
- #650 [decision 7260728144](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7260728144) (confirmed): `debug: cgrp` on every C06 member; each member's leader line must survive its pod's deletion.
- #650 [approval 7260997523](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7260997523) of the c06-static-smoke plan, revision 2, `items/650/plan-c06-static-smoke.md` at `cb6eaf1183ea4532d9af9649782f43ac19512445`. This plan changes the module that plan's pull request 2 built. Where this plan and that plan's sections 3.3 to 3.6 differ, this plan states the new contract; that plan is not edited.
- docs/blueprint.md ADR-022 "Amendment 1: C18, C06 and C04" (lines 804 to 845), "Subject instances", "Static membership" and "Configuration fidelity".
- #650 [decision 7271619655](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7271619655) (confirmed), on revision 1 at `01f9b0ce1b53fc005e02246cca14c1690847a5f4`: (1) each trial stops whichever member leads, with the witness failure path and 30 s session timeout accepted; (2) `rebalance_threshold_witness_stop_seconds` 25 s, policy, every other bound as decision 7260632673 point 2; (3) one dispatch of `c06-static-smoke.yml` on `main` after merge, by the control session, cap one, exhaustion action as section 12; (4) A1 to A3 accepted by name for this smoke only; B5 and B6 applied with the check's text.

What the authorities settle: everything this plan needs, through the decisions above. Nothing is open (section 11).

## 2. Scope

One pull request, named `c06-leader-smoke`.

Files allowed to change:
1. `infra/scripts/phase/c06_static_smoke.py` (sections 3.1 to 3.5).
2. `infra/scripts/phase/tests/test_c06_static_smoke.py` (section 6).
3. `docs/operations/c06-static-smoke.md` (section 3.6).

Paths that must not change: `.github/`, `docs/operations/workflows/`, `docs/blueprint.md`, `AGENTS.md`, `CLAUDE.md`, `src/`, `tests/`, `charts/`, `scenarios/`, every `expected.yaml`, `results/`, `infra/ephemeral/`, `infra/persistent/`, `infra/cluster/`, `infra/scripts/phase/phase.py`, `infra/scripts/phase/consumer_repeat.py`, `infra/scripts/phase/pod_watch.py`, `infra/scripts/phase/c18_stop_smoke.py`, `infra/scripts/lifecycle/`, `infra/scripts/tests/`.

None of the three files is a protected path. `.github/CODEOWNERS` lists `/docs/` but not `/docs/operations/` (lines 5 and 6), and lists no pattern under `infra/scripts/`. The ruleset's required reviewers patterns are the same (docs/agents/factory.md "Ruleset"). So this pull request may merge under AGENTS.md GOVERNANCE "Merge rule" without Hari's approval, once Codex's reviews complete.

Why no workflow change. `.github/workflows/c06-static-smoke.yml` runs `phase.sh run-c06-static-smoke`, which calls the module's `run` (`phase.py` lines 1815 to 1821). Its step names and its one input (`confirm_static_smoke`) stay true for the new sequence. The workflow test `infra/scripts/tests/test_c06_static_smoke_workflow.py` checks only the workflow file and its copy, which do not change.

No C5 mutation input changes: no file is under `src/` or `tests/`, and `c5_runtime.py` adds inputs only from the verifier's projects (as the c06-static-smoke plan section 2.2 states). No mutation campaign is needed.

## 3. External contracts

### 3.1 Trial

Each trial keeps steps 1 and 2 of the c06-static-smoke plan section 3.3, unchanged, with every bound of that plan's section 11a. The other steps become, with literal bounds:

3. Read each Job's pods as today. Each Job must have exactly one pod, in phase `Running`; otherwise `not_attempted` with reason `pod_not_running`. Record each pod's name, UID and node.
4. Role read (new). For each of the two pods, subject first, run `kubectl logs -n parchwell <pod> -c enrichment-consumer --limit-bytes=1048576 --request-timeout=30s` into the private file `<pod>-role.log`. Parse each file with the existing `scan_log`. A member's role is `leader` when its last join entry has `leader` true, `follower` when false, and `unknown` when the command exited nonzero, the file has 1048576 bytes or more, or it has no join entry. Record `roles_before_delete` as `{"subject": <role>, "witness": <role>}`. The stopped member is the one whose role is `leader`, when the other's role is `follower` and both last join entries have the same `generation_id`. Otherwise the trial is `not_attempted` with reason `leader_not_identified`, and nothing is deleted. Record `stopped_member` as `subject` or `witness`. The other member is the observer.
5. Start the stopped member's log stream and watch, exactly as today's step 4 does for the subject, on the stopped member's pod. The stream file is `<stopped Job>-stream.log`.
6. Wait D = 30 s after readiness, then poll the record prefix once. If either member has a `partition_event` row after its readiness row, the trial is `not_attempted` with reason `rebalanced_before_delete`. Unchanged, except that it now follows step 5.
7. Delete the stopped member's pod as today's step 6 deletes the subject's: `kubectl delete pod <pod> -n parchwell --wait=false --request-timeout=30s`, no `--grace-period`. Both member Jobs get the same grace, `execution.termination_grace_seconds` 30 (`charts/parchwell/templates/_consumer.tpl` lines 47 and 169; `charts/parchwell/values.yaml` line 105).
8. Stopped end: today's step 7 for the stopped member's pod and Job, with the same 60 s cap. A failed confirmation makes the trial `not_attempted` with reason `stopped_end_unconfirmed`.
9. Job absence: today's step 8 for the stopped member's Job.
10. Successor: render the stopped member's Job again (mode `consumer-subject` or `consumer-witness`) with the same name and apply it. Reasons `successor_render_failed` and `successor_apply_failed` as today.
11. Observation: today's step 10, with two changes. The successor is the member whose prefix starts with the stopped Job name plus `-` and is not the stopped member's pod. `observer_event_seen_at` replaces `witness_event_seen_at`: the poll that first saw an observer `partition_event` row after the observer's readiness row. End conditions and bounds are unchanged (`quiet` 60 s and at least 150 s after the delete; `successor_cap` 180 s; `deadline` 350 s after the witness apply started).
12. Final read: today's step 11 for the three members. The observer's and the successor's logs are read with `kubectl logs` while their pods exist; the stopped member's log fields come from its stream (step 8). `stop-receipt.json` is read for the stopped member when it is listed.
13. Delete and confirm the successor Job and the observer Job, as today's step 12.

What a witness stop does in the worker. The witness has no stop declared: the plan source gives a stop to the subject only (`ScenarioConsumerProcessingPlanSource.cs` line 38), and the plan check refuses a stop on any other role (`ConsumerProcessingPlan.cs` line 38). So on SIGTERM the witness's loop throws at `cancellationToken.ThrowIfCancellationRequested()` (`ConsumerProcessingWorker.cs` line 85; `Consume` waits at most 100 ms, line 234), the failure stays `consumer_fatal_error` (line 56), and the `finally` block still calls `Close` within 30 s, then `Dispose` (lines 135 to 147). It writes no `stop_observed` row and no stop receipt, prints one `consumer_processing_failed` line and exits 1 (line 187). The broker sees the same call as for a subject stop with `shutdown_mode: close`: `Close` on a static member. The nonzero exit is expected; it is recorded in `stopped_end.terminated.exit_code` and is not a trial failure. The observer of a witness stop is the subject, whose stop is armed but never fires.

Why the bounds still fit for a witness stop. The witness's `session.timeout.ms` is the baseline 30000 (`BaselineSettingsCatalog.cs` line 149) and its `heartbeat.interval.ms` is 3000 (line 151). Its last heartbeat is at most about 3 s before `issued_at`, so the broker cannot evict it at its session timeout before about `issued_at` plus 27 s (librdkafka CONFIGURATION.md `session.timeout.ms`: "If no hearts are received by the broker for a group member within the session timeout, the broker will remove the consumer from the group and trigger a rebalance", S2). In the first smoke the successor's first assignment came 7.0 to 8.3 s after `issued_at` (section 1), well inside 27 s. The 150 s minimum after the delete puts any eviction inside the observation. The observer is the subject, applied before the witness, so its 360 s window can end before `witness_apply_started` plus 360 s; a revoke at its window end comes more than 300 s after the delete, so it cannot make rule 2 of `static_membership` (3.3) match. These are inferences from cited sources and three idle trials, not measurements.

### 3.2 Evidence file

`c06-static-smoke.json` keeps the c06-static-smoke plan section 3.4 shape and field rules, with exactly these changes:
- `schema_version` is `2`.
- New top-level key `witness_session_timeout_ms`: `30000`.
- `bounds` gains `"rebalance_threshold_witness_stop_seconds": 25`. `rebalance_threshold_seconds` stays 110 and applies to a subject stop.
- Each trial gains `stopped_member` (`"subject"`, `"witness"` or null) and `roles_before_delete` (`{"subject": <role or null>, "witness": <role or null>}`, null before step 4 runs). Roles are `leader`, `follower` or `unknown`.
- Trial key `subject_end` is renamed `stopped_end`, with the same keys. `observation.witness_event_seen_at` is renamed `observer_event_seen_at`. `witness_rebalanced` is renamed `observer_rebalanced`. `stopped_subject_role` is renamed `stopped_member_role`.
- `members` keeps the keys `subject`, `witness` and `successor`; `successor` is the successor of the stopped member. A member's `stop_observed_utc` and `stop_receipt` are as today, for any member.
- `reason` values: `subject_end_unconfirmed` is replaced by `stopped_end_unconfirmed`, and `leader_not_identified` is added after `pod_not_running`. The full list, in order: `run_not_started`, `consumer_storage_access_not_ready`, `safety_stop`, `render_failed`, `apply_failed`, `readiness_not_observed`, `pod_not_running`, `leader_not_identified`, `rebalanced_before_delete`, `delete_failed`, `stopped_end_unconfirmed`, `job_still_present`, `successor_render_failed`, `successor_apply_failed`.
- `subject_job` and `witness_job` are unchanged.
- The pre-delete role logs are parsed and dropped. No log line or member ID enters the file, as today.

### 3.3 Labels

Each `observed` trial gets these labels, recorded only, as today. "Stopped" and "observer" are the members named by `stopped_member`.
- `member_count`, `kip345_notices`: unchanged.
- `new_pod`: true when the successor's `pod` and `pod_uid` both differ from the stopped member's; null when either is missing.
- `fidelity`: true when the subject has `("c06-subject", "120000", "cgrp")`, the witness has `("c06-witness", "30000", "cgrp")`, and the successor has the stopped member's triple, each as `(group_instance_id, session_timeout_ms, debug)`. False when any differs; null when any registration was not read.
- `observer_rebalanced`: true when the final read holds an observer `partition_event` row whose `row_sequence` is greater than its readiness row's; false when none; null when the observer's rows were not read.
- `same_partitions`: the successor's first `assigned` row against the stopped member's readiness row, as today.
- `same_node`: the successor's `node` against the stopped member's.
- `stop_to_successor_assigned_seconds`: the successor's first `assigned` `event_utc` minus the stopped member's `stop_observed_utc`; null when either is missing, so always null for a witness stop.
- `issued_to_successor_assigned_seen_seconds`: unchanged.
- `stopped_member_role`: `leader` or `follower` from the last join entry of the stopped member's stream log, `unknown` when that log was not read, was truncated or has no join entry.
- `static_membership`: the four rules of the c06-static-smoke plan section 3.5, with `observer_rebalanced` for `witness_rebalanced` and `observer_event_seen_at` for `witness_event_seen_at`, and rule 2's threshold T: 110 s when `stopped_member` is `subject`, 25 s when it is `witness`. With `stopped_member` null, `undetermined`.
- `stopped_member_role` does not change `static_membership`.

Basis for 25 s. A witness eviction at its session timeout cannot be seen before about `issued_at` plus 27 s (3.1). A rebalance that the successor's rejoin causes would come at about its assignment, 7.0 to 8.3 s after `issued_at` in the first smoke, and is seen at the next record poll. In that run, the poll that first saw the successor's assignment came 20.5, 20.5 and 21.6 s after `issued_at` (`issued_to_successor_assigned_seen_seconds`), 13.4 to 13.5 s after that row's `event_utc`; the polls after it came on average 11.1 to 11.2 s apart. So a rebalance whose row is written before that poll would be seen at about 20.5 to 21.6 s, and one written after it would be seen one poll later, past 25 s, which makes the trial `undetermined`, not `not_honoured`. 25 s sits between the earlier sighting and the earliest eviction sighting. It is a policy value set by Hari ([decision 7271619655](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7271619655) point 2), not a measurement.

### 3.4 Exit status

`run-c06-static-smoke` exits 1 when any trial is `not_attempted` or has `static_membership` `undetermined`, and 0 otherwise, as today. `not_honoured`, `not_sent` and any `stopped_member_role` are findings, not failures.

### 3.5 Unchanged

The commands, the run-ID prefix `c06s`, the identity C06 C1, the storage check, the readiness rule, the 64-row and 16-join caps, the time parsing rule, the `collect` rules for missing state, and the artifact name and path are unchanged. Telemetry still carries `scenario_id` C06 with run IDs that start `c06s-`.

### 3.6 Operations page

`docs/operations/c06-static-smoke.md` is rewritten to describe this sequence: its first paragraph says the smoke stops the group leader, whichever member it is; its design link points to this plan file at the commit Hari's or the control session's approval names; "Trials and bounds" lists steps 1 to 13 of 3.1 and both thresholds; "Evidence" gives the renamed keys, the new keys and reasons of 3.2 and the labels of 3.3; it states that run 46363532853 used schema version 1, which always stopped the subject, and that its evidence is read with the c06-static-smoke plan. It keeps the "not a scientific run" and telemetry sentences. Its "Workflow" section says that one further dispatch is authorized, by the control session of issue 650, under [decision 7271619655](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7271619655) point 3, cap one, with the exhaustion action of section 12.

## 4. Requirements

- R1. WHEN step 4 finds the subject `leader` and the witness `follower` with the same last `generation_id`, THEN the subject's pod is the only pod deleted in step 7, `stopped_member` is `subject`, and the successor is a second `consumer-subject` apply.
- R2. WHEN step 4 finds the witness `leader` and the subject `follower` with the same last `generation_id`, THEN the witness's pod is the only pod deleted, `stopped_member` is `witness`, the stream and watch run on the witness pod, the witness Job is deleted, confirmed absent and applied again, and the successor is found under the witness Job name.
- R3. WHEN step 4 finds both `leader`, both `follower`, either `unknown`, or different last `generation_id` values, THEN the trial is `not_attempted` with reason `leader_not_identified`, no `kubectl delete pod` runs in it, both Jobs are deleted and confirmed, and the next trial starts.
- R4. WHEN the role read of a pod exits nonzero, or returns 1048576 bytes or more, THEN that member's role is `unknown`.
- R5. WHEN step 4 runs, THEN each pre-delete `kubectl logs` command has no `-f`, writes `<pod>-role.log`, and runs before the stream and watch start.
- R6. WHEN the stopped member is the witness, THEN rule 2 of `static_membership` uses T = 25 s, and an observer event seen at `issued_at` plus 24.999 s gives `not_honoured` and at plus 25.000 s gives `undetermined`, all else as for `not_honoured`.
- R7. WHEN the stopped member is the subject, THEN T = 110 s, as today.
- R8. WHEN the stopped member is the witness and the successor carries `c06-witness`, `30000`, `cgrp`, THEN `fidelity` is true; WHEN the successor carries `c06-subject` in a witness stop, THEN `fidelity` is false.
- R9. WHEN the stopped member is the witness, THEN `stop_to_successor_assigned_seconds` is null and `stopped_end.terminated.exit_code` keeps the value the watch delivered.
- R10. WHEN `collect` writes the file, THEN it has `schema_version` 2, the top-level keys, bounds, trial keys and member keys of section 6, and no log line or member ID.
- R11. WHEN a trial is `not_attempted` for any reason, THEN every Job it may have created is deleted and confirmed before the next trial, as today.
- R12. WHEN `stopped_member` is null in a trial passed to `classify`, THEN `static_membership` is `undetermined`.

## 5. Invariants and safety rules

- The workflow alone creates and deletes every Job and pod (ADR-020). The module deletes only pods and Jobs of the current trial, as today.
- Two processes never hold the same `group.instance.id` in one group at once: the successor of either member starts only after its Job is confirmed absent (ADR-022 "Amendment 1" "Subject instances"; R2).
- No Azure credential, secret or identifier enters the evidence file (AGENTS.md hard safety rule 7).
- Nothing is dispatched by the pull request. The one dispatch is section 12's, after merge ([decision 7271619655](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7271619655) point 3).
- No change to the workflow, its triggers or its copy (AGENTS.md hard safety rules 8 and 9).

## 6. Test map

All tests are in `infra/scripts/phase/tests/test_c06_static_smoke.py` and run offline against the existing fake. Inputs are synthetic.

Literal key lists, replacing the constants at lines 33 to 45:
- `TOP_KEYS = ['bounds', 'configuration', 'consumer_storage_access', 'dialect', 'grace_seconds', 'run_id', 'scenario', 'schema_version', 'source_commit', 'subject_session_timeout_ms', 'trials', 'witness_session_timeout_ms']`
- `BOUND_KEYS = ['deadline_after_witness_apply_seconds', 'delay_after_ready_seconds', 'minimum_after_delete_seconds', 'poll_interval_seconds', 'quiet_seconds', 'readiness_cap_seconds', 'rebalance_threshold_seconds', 'rebalance_threshold_witness_stop_seconds', 'subject_end_cap_seconds', 'successor_cap_seconds', 'trials']`
- `TRIAL_KEYS = ['delete', 'fidelity', 'issued_to_successor_assigned_seen_seconds', 'kip345_notices', 'member_count', 'members', 'new_pod', 'observation', 'observer_rebalanced', 'outcome', 'reason', 'readiness', 'roles_before_delete', 'same_node', 'same_partitions', 'static_membership', 'stop_to_successor_assigned_seconds', 'stopped_end', 'stopped_member', 'stopped_member_role', 'subject_job', 'successor_applied_at', 'trial', 'witness_job']`
- `MEMBER_KEYS` unchanged.

Fixture changes (allowed, listed in the implementation notes):
- `SmokeFake.__call__`'s non-follow `kubectl logs` branch (lines 248 to 251) reads `self.role_logs` (a new dict, pod -> text) when the output file name ends with `-role.log`, and `self.pod_logs` otherwise. `SmokeTestCase.setUp` sets `self.fake.role_logs` to J1_LEADER for each trial's first subject pod and J1 for each witness pod, so existing trial tests keep stopping the subject.
- `World.watch_events` and the delete hook take the deleted pod from the `kubectl delete pod` argument, so a witness delete produces the witness pod's watch events.
- `World` gains a flag `leader = 'subject'`; with `'witness'`, the witness's records stop at its delete, a witness successor (pod `<stem>witness-ddddd`) registers and is assigned the witness partitions 10 s after its apply, and the subject's records continue.
- `ClassifyTests.trial()` gains `'stopped_member': 'subject'` and uses `observer_event_seen_at`; `witness_rebalance` becomes `observer_rebalance` writing the observer's row.

Standing fixture rule: when an existing test's fixture is rejected by a new check of this plan, the implementer does exactly one of: (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what this plan's checks produce. The rule never permits removing a case, loosening an assertion or changing a check. A rename of section 3.2 changes only the key or reason name in an assertion, never its expected value. The PR implementation notes list each change with the check or rename that forces it. The cold review and Codex review check each listed change. (Modelled on [#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567) point 2.)

Existing tests changed only by renames or the key lists: every assertion on `subject_end`, `witness_rebalanced`, `stopped_subject_role`, `witness_event_seen_at` or `subject_end_unconfirmed` uses the new name with the same expected value; `test_collect_without_run_state` expects `schema_version` 2, `witness_session_timeout_ms` 30000 and bounds with `'rebalance_threshold_witness_stop_seconds': 25` added; ClassifyTests cases 1 to 19 keep their expected values.

New tests:
| Req | Test | Input | Expected |
|---|---|---|---|
| R1 | `TrialTests.test_subject_leader_is_stopped` | default fixture | exit 0; `applied()` = for n in 1..3: subject, witness, subject; each trial `stopped_member` `subject`, `roles_before_delete` `{'subject': 'leader', 'witness': 'follower'}`, `static_membership` `honoured`, `stopped_member_role` `leader` |
| R2 | `TrialTests.test_witness_leader_is_stopped` | `role_logs`: subject J1, witness J1_LEADER; `world.leader = 'witness'` | exit 0; `applied()` = for n: subject, witness, witness; the only `kubectl delete pod` argument per trial is the witness pod; watch and stream start on the witness pod with stream file `<witness job>-stream.log`; `stopped_member` `witness`; successor pod `<stem>witness-ddddd`, `group_instance_id` `c06-witness`; `fidelity` true; `stop_to_successor_assigned_seconds` null; `static_membership` `honoured` |
| R3 | `TrialTests.test_leader_not_identified` (subTest per case) | role logs: (J1, J1); (J1_LEADER, J1_LEADER); ('', J1_LEADER); (J1_LEADER, J1 with `GenerationId 5`) | exit 1; every trial `not_attempted`, reason `leader_not_identified`; no `kubectl delete pod` call; `job_deletes` of both Jobs of each trial non-empty |
| R4 | `TrialTests.test_role_read_failure_is_unknown` | `log_codes[subject pod] = 1`, and separately `role_logs[subject pod] = 'x' * 1048576` | `roles_before_delete['subject']` `unknown`; reason `leader_not_identified` |
| R5 | `TrialTests.test_role_read_precedes_streams` | default | for trial 1: both `kubectl logs` calls without `-f`, with `-n parchwell <pod> -c enrichment-consumer --limit-bytes=1048576 --request-timeout=30s`, come before the `START watch` and `START log` calls, which come before the pod delete |
| R6 | `ClassifyTests.test_20_witness_stop_threshold` | `trial()` with `stopped_member` `witness`, members swapped so the witness is stopped and the successor carries the witness triple; observer (subject) event seen at `issued_at` + 24.999 s, then + 25.000 s | `not_honoured`, then `undetermined` |
| R7 | existing `test_3` and `test_4` | unchanged inputs | unchanged (`not_honoured` at 109.999 s, `undetermined` at 110.000 s) |
| R8 | `ClassifyTests.test_21_witness_stop_fidelity` | witness-stop trial; successor `c06-witness` then `c06-subject` | `fidelity` true, then false |
| R9 | `ClassifyTests.test_22_witness_stop_has_no_stop_time` | witness-stop trial, stopped member `stop_observed_utc` null | `stop_to_successor_assigned_seconds` null; `static_membership` `honoured` |
| R9 | `TrialTests.test_witness_exit_code_is_kept` | R2 fixture with the witness's terminated `exitCode` 1 | `stopped_end.terminated.exit_code` 1; outcome `observed` |
| R10 | `CollectTests.test_collect_without_run_state`, `test_collect_after_failure_and_keys` | as today | key lists above; `schema_version` 2; forbidden strings absent |
| R11 | existing cleanup tests | unchanged | unchanged |
| R12 | `ClassifyTests.test_23_no_stopped_member` | `trial()` with `stopped_member` null | `static_membership` `undetermined` |

## 7. Deployment assumptions

Each is checked by the live run, not by an offline test. Hari accepted A1 to A3 by name as risks for this smoke only ([decision 7271619655](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7271619655) point 4).
- A1. A witness that receives SIGTERM with no stop armed calls `Close` before it exits, as the code read in 3.1 shows. Evidence: code reading only; no live run has stopped a C06 witness. Offline, `ConsumerProcessingWorkerTests` asserts `CloseCalls` 1 on failure paths (line 182 and others), but no test in that file cancels the token (a search for "cancel" finds none). The evidence file records the exit code and the observer's rows, so a different behaviour is visible.
- A2. The JoinGroup debug line of each member is in its container log by the time readiness is seen. Evidence: in run 46363532853 every member's log held one such line, read after readiness and before the delete (stream) or at the final read; fresh connection, idle. If not, the trial is `leader_not_identified`, which costs the trial and deletes nothing.
- A3. Event Hubs keeps the leader unchanged between the role read and the delete when no partition event occurs. Evidence: none beyond the first smoke, where each member logged one join in each trial; fresh connection, idle. Step 6's rebalance check would catch a new generation that changed assignments; a leader change without any partition event is not detectable here, and `stopped_member_role`, read from the stream at the stop, records the role at the stop.

## 8. Acceptance commands

Run on the branch before the pull request, each with its evidence in the description:
1. `python3 -m unittest discover -s infra/scripts/phase/tests -p 'test_c06_static_smoke.py' -v` -> all pass, including the tests of section 6.
2. `python3 -m unittest discover -s infra/scripts/tests -p 'test_*.py'` -> all pass.
3. `bash infra/scripts/lifecycle/check-offline.sh` -> exit 0.
4. `git diff --name-only origin/main...HEAD` -> exactly the three files of section 2.
5. An ASCII scan of the changed files -> no character outside ASCII.

## 9. Sources

Tools: a fetch subagent of this session reading raw files at pinned tags; this session's REST reads of the repository and the run artifact. All read 2026-11-30.
- S1. librdkafka v2.16.0 `src/rdkafka_cgrp.c`, `rd_kafka_cgrp_handle_JoinGroup`: the `rd_kafka_dbg(..., CGRP, "JOINGROUP", "JoinGroup response: GenerationId %" PRId32 ", Protocol %.*s, LeaderId %.*s%s, my MemberId %.*s, member metadata count %" PRId32 ": %s", ...)` call, whose fourth argument is `" (me)"` when `MyMemberId` is non-empty and equals `LeaderId`, and whose last is the error string or `"(no error)"`. The c06-static-smoke plan cites it at lines 2358 to 2370 (its S9); this session's read confirmed the text but not the line numbers.
- S2. librdkafka v2.16.0 CONFIGURATION.md: `session.timeout.ms` (default 45000; "If no hearts are received by the broker for a group member within the session timeout, the broker will remove the consumer from the group and trigger a rebalance"); `heartbeat.interval.ms` (default 3000); `group.instance.id` ("Static group members are able to leave and rejoin a group within the configured `session.timeout.ms` without prompting a group rebalance"). Line 131 for `session.timeout.ms` and line 129 for `group.instance.id` per the c06-static-smoke plan's S3; line numbers not re-read.
- S3. kubectl logs reference, kubernetes/website `main`, `content/en/docs/reference/kubectl/generated/kubectl_logs/_index.md`: `--tail` "Defaults to -1 with no selector, showing all log lines otherwise 10, if a selector is provided"; `-f, --follow` "Specify if the logs should be streamed". The c06-static-smoke plan's S8 cites the same text at commit `38552b318453cbf9e282f36262a6f163bb7a8017`.
- S4. Repository on `main` at the base: `infra/scripts/phase/c06_static_smoke.py`; `infra/scripts/phase/tests/test_c06_static_smoke.py` lines 33 to 45 and 179 to 255; `infra/scripts/phase/phase.py` lines 1815 to 1821; `src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingWorker.cs` lines 56, 85, 135 to 147, 187 and 234; `ScenarioConsumerProcessingPlanSource.cs` line 38; `ConsumerProcessingPlan.cs` line 38; `src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs` lines 149 and 151; `charts/parchwell/templates/_consumer.tpl` lines 47 and 169; `charts/parchwell/values.yaml` line 105; `.github/CODEOWNERS` lines 5 and 6; `docs/operations/c06-static-smoke.md`.
- S5. Run 46363532853 artifact `c06-static-smoke-46363532853-1` (ID 15353591940), `c06-static-smoke.json`, read by REST on 2026-11-30: the times quoted in section 1 and 3.3.

## 10. Plan-check answers

(a) Effort that scales with a number unknown at planning time: none in the pull request. The trial count and every bound are fixed. After merge, one dispatch, capped in section 12.

(b) Stricter than the parent. The c06-static-smoke plan stopped the subject and recorded its role. This plan adds: the role read before the delete; the `leader_not_identified` refusal, so no trial stops a member whose role is not known; the same-generation condition, so the two roles come from one join; a separate threshold for a witness stop, because the witness's session timeout is 30 s, not 120 s.

(c) Tests that depend on code, data or behaviour neither on `main` nor in this pull request: none offline. The live behaviours are A1 to A3, which the run records.

## 11. Open questions for Hari

None.

## 11a. Questions answered by Hari

All four were answered by [decision 7271619655](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7271619655), confirmed by Hari's thumbs-up, each as recommended. The questions as put in revision 1, for the record:

1. Design. Stop whichever member is the leader (this plan). Alternative: keep stopping the subject, and apply the witness only after the subject alone holds partitions 0 to 31, hoping the subject stays leader; a trial whose subject is not the leader is refused. This plan recommends the first. Reason: in the first smoke the earlier-registered member was never the leader (section 1), so the alternative may produce no leader trial at all. Cost of the first: a witness stop exercises the witness's failure path and its 30 s session timeout, not the C06 stop path and 120 s, so the result says whether a leader restart rebalances the group, not how the scientific C06 subject behaves when it leads. If the witness leads in every trial, as in the first smoke, the scientific C06 runs will also stop a follower, and the C06 result would say so.
2. Policy value: the rebalance threshold for a witness stop, 25 s (3.3). Every other bound stays as decision 7260632673 point 2 set it.
3. Dispatch: one dispatch of `c06-static-smoke.yml` on `main` with `confirm_static_smoke: true`, after this pull request merges, by the control session, cap one, with the exhaustion action of section 12. The first smoke's one dispatch is used, so a new one needs your decision (#499 decision 7234963031 point 3).
4. Deployment assumptions A1 to A3 (section 7): accept them by name for this smoke, or require an offline worker test of A1 first (a new test in `tests/Parchwell.Enrichment.Tests/ConsumerProcessing/ConsumerProcessingWorkerTests.cs` that cancels the token with no stop and asserts `CloseCalls` 1, which would add that path to this pull request's scope).

## 12. Deferred work

Leader smoke dispatch (execution after this pull request merges; [decision 7271619655](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7271619655) point 3).
- On the C06 verdict path: decision 7260632673 point 6 puts it before the C06 `expected.yaml` plan. It cannot run before merge: only a merged workflow on `main` may be dispatched (AGENTS.md hard safety rule 8). The job uses environment `parchwell-scenarios`, so the control session dispatches only a run an approved plan names, within its cap.
- Prerequisites: this pull request merged; no other ephemeral environment (rule 5); no dispatch active.
- Cap: one dispatch. Exhaustion action: if the run ends without three `observed` trials, or `run-c06-static-smoke` exits 1, the control session posts the run link and `c06-static-smoke.json` on #650 and hands off to Hari; a second dispatch is his decision.
- Completion evidence: a `## Control action` comment on #650 with the run link, the artifact ID and digest, and each trial's `stopped_member`, `roles_before_delete`, labels and times.
- Gate it blocks: the C06 `expected.yaml` plan (split entry 3).

C06 pull requests 3 to 5 of the approved split (scenario completion with `session.timeout.ms` sized from the smoke and `scenarios/C06/expected.yaml`; workflow admission; verifier). Planned after the leader smoke's evidence is posted, not now. Reason: the leader result may change what the C06 hypotheses, takeover timing and invalid-run conditions must cover, for example whether the scientific run must control which member leads. Planning entries 4 and 5 now would risk rework. Responsible: a `plan-pr` session on #650 after that evidence. The telemetry filter of the c06-static-smoke plan section 12 (exclude run IDs that start `c06s-`) still binds those plans; this run's IDs also start `c06s-`. Gate it blocks: approval of those plans.

Not included, optional: the per-read time bound in the observation loop that Codex raised as a P2 on pull request 665 ([note 7263703606](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7263703606)). Not on the verdict path: the evidence records every first-sighting time and `ended_at`, so a late sighting is visible.

## 13. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract in section 3, a requirement in section 4 or the scope in section 2. That includes any need to change the workflow, `phase.py`, `consumer_repeat.py`, `pod_watch.py`, the worker, the chart or the scenario file. It also stops if a test cannot express a requirement with the literal values of section 6.

## 14. Size estimate

Estimate, dated 2026-11-30, not measured, reported and not enforced: about 450 to 750 changed lines in 3 files. Basis: the module is 836 lines and its test file 979 lines on `main`; the module change touches the trial sequence and the classifier (about 120 to 180 lines); the tests add about 9 tests and a fake extension (about 250 to 450 lines) and rename keys in existing ones (about 40 lines); the operations page is 56 lines and is mostly rewritten (about 60).
