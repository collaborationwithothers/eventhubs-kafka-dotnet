# C06 static smoke

The C06 static smoke stops one static consumer member, starts a successor with the same `group.instance.id`, and records whether the other member of the group sees a rebalance and which group role the stopped member held. It is a diagnostic, not a scientific run: it writes nothing under `results/`, has no `expected.yaml`, and produces no archive, judge or candidate. Its telemetry in the persistent Application Insights carries `scenario_id` C06, with run IDs that start `c06s-`, so a query for a scientific C06 run must filter on the run ID and exclude those.

The smoke answers five questions that the C06 design depends on: whether Event Hubs accepts a JoinGroup that carries `group.instance.id` and honours it; whether librdkafka sent the ID at all; whether a successor subject Job with the same Job name starts a pod with a new name and UID and writes its own record; the time from the subject's stop to the successor's first assignment, which ADR-022 "Amendment 1" in [the blueprint](../blueprint.md) says is not measured; and whether the stopped subject was the group leader or a follower. The design is the approved [c06-static-smoke plan, revision 2](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/cb6eaf1183ea4532d9af9649782f43ac19512445/items/650/plan-c06-static-smoke.md) for issue 650, read at its pinned commit `cb6eaf1183ea4532d9af9649782f43ac19512445`; "plan section" below means a section of that file.

## Workflow

[C06 static smoke](../../.github/workflows/c06-static-smoke.yml) has one trigger, `workflow_dispatch`, with one input, `confirm_static_smoke`. A committed copy is at [workflows/c06-static-smoke.yml.txt](workflows/c06-static-smoke.yml.txt) and the two files are byte-identical. The workflow is the [C18 stop smoke](c18-stop-smoke.md) workflow with the changes of plan section 3.1: the scenario is C06, the phase and configuration are C1, and the run kind is `smoke`. The `smoke` job applies and destroys the ephemeral environment in the shared `parchwell-ephemeral` concurrency group, and the `stop` job stops AKS. The sweeper counts a running smoke as an active dispatch.

The workflow has no `pull_request`, `pull_request_target` or `merge_group` trigger (AGENTS.md hard safety rule 9). Its `guard` step fails before any Azure login when the input is false or the ref is not `refs/heads/main`.

Only a merged workflow on `main` may be dispatched, and never against any other ref. One dispatch is authorized, by the control session of issue 650, within the cap of plan section 12. A second dispatch is Hari's decision. If the dispatch ends without three `observed` trials, or `run-c06-static-smoke` exits 1, the control session posts the run link and `c06-static-smoke.json` on issue 650 and hands off to Hari.

## Trials and bounds

After the existing consumer storage write check, the run does three trials in sequence in one ephemeral environment. Trial n is repeat n of scenario C06, configuration C1, phase C1, rendered by the existing chart. Each trial runs a subject member and a witness member in one group, with no start line, load generator or verifier. The topic has no producer, so the members should consume no message.

1. Apply the subject Job, then the witness Job. The start order does not choose the group leader; the role is observed.
2. Poll the record prefix every 5 s, for at most 120 s after the witness apply started, until both members hold a registration, each member's last partition event is `assigned`, the two partition sets are disjoint and their union is 0 to 31 (the topic has 32 partitions: `infra/ephemeral/eventhubs.tf` line 15, `partition_count = 32`).
3. Read each Job's pods. Start the subject's log stream and pod watch.
4. Wait 30 s after readiness, then poll once more. A partition event after a member's readiness row makes the trial `not_attempted` with reason `rebalanced_before_delete`.
5. Delete the subject's pod with `--wait=false` and no `--grace-period`, so the chart's 30 s grace applies (`charts/parchwell/values.yaml` line 105). Wait for the container's terminated state, the pod's `DELETED` event, or 60 s after the delete.
6. Delete and confirm the subject Job, then confirm the Job object is gone. The successor starts only after that confirmation, so two processes never hold `c06-subject` in one group at once.
7. Render and apply the subject Job again, with the same Job name. Poll every 5 s. Observation ends at the first of `quiet` (the successor's assignment seen, at least 60 s since, and at least 150 s since the delete), `successor_cap` (no successor assignment 180 s after the successor apply) or `deadline` (350 s after the witness apply).
8. Read the three members' records and the witness and successor logs while their pods still exist, then delete and confirm the successor Job and the witness Job. A failed delete or confirmation sets the safety stop, and every later trial is `not_attempted` with reason `safety_stop`.

The instance IDs are `c06-subject` and `c06-witness`. The subject's `session.timeout.ms` is 120000 for the smoke, to be resized from the smoke's measurement ([decision 7255375760](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7255375760), point 2; `scenarios/C06/scenario.yaml` lines 13 and 16), and each member's librdkafka `debug` is `cgrp` so that its log shows its group role after each join.

The bounds above (3 trials, 120 s readiness cap, 5 s poll, 30 s delay, 60 s subject end cap, 180 s successor cap, 60 s quiet, 150 s minimum after the delete, 350 s deadline, 110 s rebalance threshold, and `timeout-minutes: 360`) are policy values set by Hari in [decision 7260632673](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7260632673), point 2 (see plan section 11a). They are not measurements. The reasons the bounds fit are inferences from cited sources, not measurements (plan section 3.3, "Why the bounds fit").

Each member's pod log is read while its pod exists, because a pod's container log goes when the pod is deleted. Only the parsed values are kept (plan section 3.3, "Why the logs survive the pod deletion").

## Evidence

The artifact `c06-static-smoke-<run id>-<attempt>` holds one strict JSON file, `c06-static-smoke.json`, with the keys of plan section 3.4. It holds no blob content beyond the fields named there, no token, exception message, consumer-error reason text, log line or member ID.

A trial that did not run is `not_attempted` with one reason of `run_not_started`, `consumer_storage_access_not_ready`, `safety_stop`, `render_failed`, `apply_failed`, `readiness_not_observed`, `pod_not_running`, `rebalanced_before_delete`, `delete_failed`, `subject_end_unconfirmed`, `job_still_present`, `successor_render_failed` or `successor_apply_failed`.

Each `observed` trial gets these labels (plan section 3.5). They decide no validity and no verdict.

- `member_count`, `new_pod`, `fidelity` and `kip345_notices` record how many members registered, whether the successor is a new pod, whether all three members carry the settings the plan expects, and the number of log lines, summed over the three members, that carry the librdkafka notice that the broker does not support KIP-345 (so 2 can be two lines from one member).
- `witness_rebalanced`, `same_partitions` and `same_node` record whether the witness saw a partition event after readiness, whether the successor got the first subject's partitions, and whether it ran on the same node.
- `stop_to_successor_assigned_seconds` is the successor's first `assigned` event time minus the first subject's `stop_observed_utc`. These are two pods' clocks, so read it with `same_node`. `issued_to_successor_assigned_seen_seconds` is on the runner clock only and has the 5 s poll's granularity.
- `stopped_subject_role` is `leader` or `follower` from the last JoinGroup line in the first subject's log, or `unknown` when that log was not read, was truncated or has no such line. It does not change `static_membership`.
- `static_membership` is the first rule that matches: `not_sent` when `kip345_notices` is 1 or more; `not_honoured` when the witness saw a rebalance first seen before 110 s after the delete, with `fidelity` true, all three members registered and `kip345_notices` exactly 0; `honoured` when `fidelity` is true, all three registered, the successor is a new pod with the first subject's partitions, `kip345_notices` is exactly 0, the witness saw no rebalance, and observation ended `quiet`; otherwise `undetermined`. A null `kip345_notices` therefore blocks both `not_honoured` and `honoured`. The 110 s is a policy value set by Hari. That an earlier rebalance means the ID was not honoured is an inference that holds only if Event Hubs behaves as librdkafka's documentation describes, which is what the smoke tests (plan section 3.5).

The labels come from new code in `infra/scripts/phase/c06_static_smoke.py`, not from the C18 verifier, and the C18 run does not test it; its unit tests do (plan section 3.5).

## Exit status

`run-c06-static-smoke` exits 1 when any trial is `not_attempted` or has `static_membership` `undetermined`, and 0 otherwise. `not_honoured`, `not_sent` and any `stopped_subject_role` are findings, not failures. `collect-c06-static-smoke` writes the file from saved state even after a failed run, and exits 1 only when it cannot write it (plan section 3.6).

## Offline checks

`infra/scripts/phase/tests/test_c06_static_smoke.py` runs the module against stub commands and a fake clock. `infra/scripts/tests/test_c06_static_smoke_workflow.py` checks the workflow's shape and its committed copy. `infra/scripts/lifecycle/check-offline.sh` compares the copy and runs actionlint on the workflow.
