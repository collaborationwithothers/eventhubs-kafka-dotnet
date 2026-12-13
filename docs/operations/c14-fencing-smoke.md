# C14 fencing smoke

The C14 fencing smoke starts a second subject instance with the same `group.instance.id` while the first still runs, three times, on Event Hubs, and records which instance gets a fatal consumer error and with what code. It is a diagnostic, not a scientific run, and it writes nothing under `results/`. Its telemetry carries `scenario_id` C06, because it borrows the C06 configuration C1 identity, so a query for a scientific C06 run must filter on the run ID; the smoke's run IDs start `c14f-`.

The smoke has no `expected.yaml` and produces no archive, judge or candidate. The smoke answers the open fact in [ADR-022](../adr/ADR-022.md) Amendment 2, consequences: which subject instance Event Hubs fences on a duplicate `group.instance.id`, if either, and with what error. The C14 scenario plan (zombie role, fenced ending, verifier, scenario, expected outcome) is planned after the result exists.

The sequence, the bounds, the evidence file and the labels are set by plan c14-fencing-smoke of [issue 846](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846), revision 4, `items/846/plan-c14-fencing-smoke.md` at commit `b9709edc8d542a5fb4450e4ed465e6661330cf90` on branch `claude/846-plan`, sections 3.2 to 3.7. The policy values below are decided in [approval 7560970533](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7560970533), question 1; they are not measurements. Revision 4 is approved in [approval 7566728147](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7566728147). The code is `infra/scripts/phase/c14_fencing_smoke.py`. It extends the [C06 static smoke](c06-static-smoke.md) module and reuses its record reads, readiness poll and pod reads.

## Commands

`phase.py` has three commands, each without an argument: `prepare-c14-fencing-smoke`, `run-c14-fencing-smoke` and `collect-c14-fencing-smoke`. `prepare` records scenario C06, phase C1 and configuration C1 with purpose `c14_fencing_smoke` and run kind `smoke`, so the run ID is `c14f-<run id>-<attempt>`. The enrichment image is built and passed, as for any C06 run. The workflow `.github/workflows/c14-fencing-smoke.yml` calls them ("Workflow" below).

## Trials and bounds

After the existing consumer storage write check, the run does three trials in sequence in one ephemeral environment. Trial n is repeat n of scenario C06, configuration C1, phase C1, rendered by the chart. Its Jobs are `<run>-c1-r<n>-consumer-subject`, `<run>-c1-r<n>-consumer-witness` and `<run>-c1-r<n>-consumer-overlap`. No start line, load generator or verifier runs, and the topic has no producer, so the members should consume no message.

1. Apply the subject Job, then the witness Job.
2. Poll the record prefix every 5 s, for at most 120 s after the witness apply started, until exactly two members hold a registration, each member's last partition event is `assigned`, the two partition sets are disjoint and their union is 0 to 31. The loop is the C06 smoke's: `Phase.run` refuses a command with 5 s or less left of the cap, so the last poll that can read the record is at 110 s after the witness apply, not 120 s.
3. Read each Job's pods. Each Job must have exactly one pod, in phase `Running`, or the trial is `not_attempted` with reason `pod_not_running`.
4. Wait 30 s after readiness, then poll once more. A partition event after a member's readiness row makes the trial `not_attempted` with reason `rebalanced_before_overlap` and `pre_overlap_check` `rebalanced`. Otherwise the trial records `pre_overlap_check`: `passed`, or the failure of that read (`list_failed`, `download_failed` or `row_invalid`). A failed read is not retried and does not stop the trial, but the trial's `fenced` label is then `undetermined`.
5. Read the first subject's pod again. It must be in phase `Running`, with its `enrichment-consumer` container running and no deletion timestamp, or the trial is `not_attempted` with reason `first_not_running`. This is the confirmation ADR-022 Amendment 2 "Invalid run" requires for an overlap.
6. Render the overlap Job (mode `consumer-overlap`, same repeat) and apply it. It carries the subject's `group.instance.id`. A failed render or apply makes the trial `not_attempted` with reason `overlap_render_failed` or `overlap_apply_failed`.
7. Observe. Poll every 5 s: the record prefix and the pods of the subject and overlap Jobs. Record the first sighting of each of: the overlap's registration, the overlap's `assigned` row, a fatal consumer error of either instance, the end of either instance's container, and a witness partition event after its readiness row. Observation ends at the first of `settled` (a fatal error or an end seen, and 60 s since the earliest of them), `cap` (150 s since the overlap apply) or `deadline` (330 s since the subject apply). The polls land on those times exactly.
8. Final read, while every pod still exists: the record prefix, each member's `registration.json`, the pods of the three Jobs, and each Job's log with `kubectl logs job/<job>` into a private file of at most 1048576 bytes. Only parsed values are kept.
9. Delete and confirm the overlap, subject and witness Jobs, in that order. A failed delete sets the safety stop, and every later trial is `not_attempted` with reason `safety_stop`.

A failed render or apply, or any reason above, leaves the trial `not_attempted`; the Jobs it created are deleted and confirmed on every path out.

## Evidence file

`collect` writes `c14-fencing-smoke.json` to `<artifacts>/c14-fencing-smoke/`: strict JSON, UTF-8, keys sorted, `dialect` `c14_fencing_smoke`, `schema_version` 1. It never holds consumer-error reason text, log lines, member IDs, tokens or exception messages. Each trial holds the readiness record, `pre_overlap_check` (`passed`, `rebalanced`, `list_failed`, `download_failed` or `row_invalid`; null when step 4 did not run), `overlap_applied_at`, the observation record with the first sightings and `end_reason`, three member objects (`first`, `witness`, `overlap`) and the labels below. A member object holds its pod, UID and node, its registration settings (`group_instance_id`, `session_timeout_ms`, `debug`), its `partition_events` and `consumer_errors` (at most 64 rows each, with `rows_truncated`), `fatal_error_codes` (the distinct `error_code` values of its fatal rows), its container state, and its log fields (`log_read`, `log_truncated`, `kip345_notices`). A key whose step did not run is null, and lists are empty. A trial that did not run is `not_attempted` with a reason of `run_not_started`, `consumer_storage_access_not_ready`, `safety_stop`, `render_failed`, `apply_failed`, `readiness_not_observed`, `pod_not_running`, `rebalanced_before_overlap`, `first_not_running`, `overlap_render_failed` or `overlap_apply_failed`. When `collect` finds no saved trial state, it writes three `run_not_started` trials and a null `consumer_storage_access`.

## Labels

Each `observed` trial gets these labels. They decide no validity and no verdict.

- `member_count`, `new_pod`, `fidelity` and `kip345_notices` record how many members registered, whether the overlap is a new pod, whether the members carry the settings the plan expects (subject and overlap `c06-subject`, 120000 ms and `debug` `cgrp`; witness `c06-witness`, 30000 ms and `cgrp`), and the summed number of log lines that contain `Broker does not support KIP-345`.
- `first_fatal` and `overlap_fatal` are true when that instance's `fatal_error_codes` is not empty. `overlap_assigned` records whether the overlap wrote an `assigned` row, and `witness_rebalanced` whether the witness saw a partition event after its readiness row.
- `survivor_holds_first_partitions` is set only when exactly one instance was fenced. It is true when the other instance's partitions at the final read, replayed from its `partition_events`, equal the first instance's readiness partitions.
- `overlap_to_first_fatal_seen_seconds` is the earliest sighting of a fatal row minus the overlap apply, with the 5 s granularity of the poll.
- `fenced` is the first rule that matches: `undetermined` when `fidelity` is not true, `member_count` is not 3, `new_pod` is not true, `kip345_notices` is not 0 or the pre-overlap read failed (`pre_overlap_check` not `passed`); `both` when both instances had a fatal error; `first` or `second` when only that instance had one; `neither` when neither had one, observation ended at `cap` and both containers were running at the end; `undetermined` otherwise.

That a fatal consumer-error row means "fenced" is inference, not a measurement. librdkafka v2.16.0 [INTRODUCTION.md](https://github.com/confluentinc/librdkafka/blob/v2.16.0/INTRODUCTION.md) lines 1693 to 1697 say that when a new consumer joins with the `group.instance.id` of an existing consumer, the existing consumer is fenced and raises a fatal error, and lines 2394 to 2412 say that error reaches `error_cb` and the consumer poll. That describes Apache Kafka's coordinator; what Event Hubs does is the smoke's question. `fatal_error_codes` records the code so a reader can check it.

## Exit status

`run-c14-fencing-smoke` exits 1 when any trial is `not_attempted` or has `fenced` `undetermined`, and 0 otherwise. `first`, `second`, `both` and `neither` are findings, not failures. `collect-c14-fencing-smoke` writes the file from saved state even after a failed run, and exits 1 only when it cannot write it.

## Rehearsal

`PARCHWELL_SCENARIO=C14 python3 infra/scripts/phase/phase.py rehearse` rehearses the C14 scenario, not this smoke, against a local Apache Kafka broker; [rehearsal](rehearsal.md) describes the runner. The broker's coordinator, not Event Hubs, decides which member it fences, so a rehearsal result is never evidence about Event Hubs.

## Offline checks

`infra/scripts/phase/tests/test_c14_fencing_smoke.py` runs the module against stub commands and a fake clock, and `infra/scripts/phase/tests/test_rehearsal.py` covers the rehearsal of C14.

## Workflow

`.github/workflows/c14-fencing-smoke.yml` is the C06 static smoke workflow with the changes of plan c14-fencing-smoke section 3C.1. It triggers only on `workflow_dispatch`, with one input, `confirm_fencing_smoke`, a boolean that must be true. Its `smoke` job runs in the `parchwell-scenarios` environment, which admits only `main`.

- Step `guard` fails before any Azure login unless the ref is `refs/heads/main`, `confirm_fencing_smoke` is true and the three Azure identifiers are UUIDs.
- Step `rehearsal` follows `checkout` and precedes every step that installs a tool, logs in or applies infrastructure. It runs `python3 infra/scripts/phase/phase.py require-rehearsal` with `PARCHWELL_SCENARIO` set to `C14`, so it passes only when a `scenario-rehearsal.yml` run titled `Rehearsal C14` concluded `success` on the dispatched commit ([rehearsal](rehearsal.md), "The gate"). When it fails, no step that reaches Azure runs, and the `stop` job still stops the cluster, as after any other failure of `smoke`.
- Steps `prepare`, `smoke_run` and `collect` run `prepare-c14-fencing-smoke`, `run-c14-fencing-smoke` and `collect-c14-fencing-smoke`, and the artifact `c14-fencing-smoke-<run id>-<attempt>` holds the `c14-fencing-smoke` directory.
- The workflow shares the concurrency group `parchwell-ephemeral` with the other workflows that apply the ephemeral environment, and `dispatch-state.py` lists it in `WORKFLOWS`, so the sweeper counts a running smoke as an active dispatch.

What an operator must do: after the last pull request of the plan has merged, dispatch `scenario-rehearsal.yml` with `C14` on `main` and wait for `success`. Then dispatch this workflow on the same commit. Only a merged workflow on `main` is dispatched, and the smoke dispatch needs its own `## Decision` with Hari's thumbs-up ([approval 7560970533](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7560970533), question 3).

From pull request 5 of plan c14-run, `Rehearsal C14` rehearses the C14 scenario, not this smoke, and this workflow's gate step passes on such a rehearsal. The smoke ran once (run 48487255371) and is not dispatched again without a decision.
