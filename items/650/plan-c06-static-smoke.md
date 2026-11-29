Revision: 1

# c06-static-smoke: a live smoke of static group membership for C06

This plan adds one manual workflow that stops a static consumer member, starts a successor with the same `group.instance.id`, and records whether the other member of the group sees a rebalance. It answers the question that ADR-022 "Amendment 1" says C06's first smoke settles before the C06 plan is approved: whether Event Hubs honours `group.instance.id`. It also measures the time from the stop to the successor's assignment, from which the C06 plan sizes `session.timeout.ms`. It changes no worker, chart, scenario, verifier or expected outcome, and it publishes no result.

Base commit: `main` at `a346c0b320fe366f48f5d56a88285f063447b312` (the merge of #659). Pull request 657 (`c06-static-member`, split entry 1) merged before it, at `874261c787e427ea010f5e30fbb40691284c15e7`.

## 1. Goal and authority

Goal. Produce live evidence, from today's enrichment image and chart on `main`, for four facts the C06 design depends on:
- Q1 (D1 of the c06-static-member plan). Whether Event Hubs accepts a JoinGroup that carries `group.instance.id` and honours it: a successor with the same ID that joins within `session.timeout.ms` gets the stopped member's partitions and the other member sees no rebalance. No Microsoft page read states it; two recommend setting it (S1, S2).
- Q2 (D2). Whether librdkafka sent the ID at all. librdkafka v2.16.0 sends `group.instance.id` only at JoinGroup version 5 or later, and below that logs one notice, "Broker does not support KIP-345 ... will not take effect", and raises no error (S4). So the smoke must look for that notice; an absent error proves nothing.
- Q3 (D3). Whether a successor subject Job with the same Job name, applied after the first is deleted and confirmed, starts a pod with a new name and UID and writes its own record under a new prefix (`src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingOptions.cs` line 22).
- Q4. The time from the subject's stop to the successor's first assignment, which ADR-022 "Amendment 1" says is not measured (docs/blueprint.md line 840).

Authority, in creation order:
- The issue body of #650 (split entry 3 of #597; planning by Claude Code with this skill).
- On parent #597: [decision 7235680921](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/597#issuecomment-7235680921) points 1, 3 and 6 (one stop and one rejoin of Job members; the workflow deletes the subject's pod; whether Event Hubs honours `group.instance.id` is settled in C06's own first smoke, before the C06 plan is approved); [decision 7236013792](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/597#issuecomment-7236013792) points 1 and 2 (two configurations; the #597 split).
- #650 [decision 7255375760](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7255375760) (confirmed): point 2 (`120000` is the provisional subject `session.timeout.ms` "for the smoke, to be resized from the smoke's measurement"), point 3 (instance IDs `c06-subject` and `c06-witness`), point 4 (the five-part C06 split, whose entry 2 is this pull request) and point 6 (the approval route, adopting #499 [7234963031](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/499#issuecomment-7234963031) and #597 [7237175612](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/597#issuecomment-7237175612)).
- #650 [decision 7255394781](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7255394781) (confirmed): D1 to D3 accepted by name for the c06-static-member pull request only; "the smoke settles each".
- #650 [approval 7256817108](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/650#issuecomment-7256817108) of the c06-static-member plan, revision 3, at `c9c821a9d10aa461235c43cb64fe61b0372f48c0`. Its section 12 entry 2 describes this pull request: a manual workflow modelled on `c18-stop-smoke.yml`, run-ID prefix `c06s`, identity C06 C1, the trial sequence, the records to keep, "honoured" judged from the witness's rows under D2, C06 admitted in `infra/scripts/phase/phase.py`, and `collect_job` either kept from overwriting the first instance's evidence or not used.
- docs/blueprint.md ADR-022 "Amendment 1: C18, C06 and C04" (lines 804 to 845), in particular "Subject instances", "Static membership", "Consumer errors", "Takeover timing" and the consequences at lines 837 to 840; ADR-017, ADR-019 and ADR-020.
- docs/agents/factory.md "Item lifecycle" step 1: "A plan that changes live infrastructure is not approvable until a live smoke run of that design exists. A smoke-only pull request may precede plan approval for this purpose."

Evidence, not authority: the C18 smoke's result ([control action 7239231113](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/613#issuecomment-7239231113) on #613, run 46142138991): the workflow principal could delete a pod, watch it and stream its logs; the watch delivered the container's `terminated` state in 3 of 3 trials while a 1 s poll saw it in 1 of 3; a single idle member was ready and its trial finished in under one minute; the whole job took about 23.5 minutes. That run had a fresh connection and was idle (no producer).

What the authorities settle for this pull request: identity C06 C1 and prefix `c06s` (approval 7256817108, section 12 entry 2); one stop and one rejoin (decision 7235680921 point 1); the stop is a pod deletion by the workflow (point 3); subject `session.timeout.ms` 120000, witness baseline 30000 (decision 7255375760 point 2; `scenarios/C06/scenario.yaml`; `src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs` line 149). What they leave open is under section 11.

## 2. Scope

This plan covers one pull request, named `c06-static-smoke`. It is pull request 2 of the approved C06 split (section 12).

Files allowed to change:
1. `.github/workflows/c06-static-smoke.yml` (new; protected by `/.*/` in `.github/CODEOWNERS`, so Hari merges this pull request).
2. `docs/operations/workflows/c06-static-smoke.yml.txt` (new; byte-identical copy, AGENTS.md hard safety rule 8).
3. `docs/operations/c06-static-smoke.md` (new; the operations page).
4. `infra/scripts/phase/c06_static_smoke.py` (new; the orchestration).
5. `infra/scripts/phase/phase.py`, three changes and nothing else: `SCENARIOS` (line 22) gains `"C06": {"C0": "C0", "C1": "C1"}` after `"C01"`; `CONSUMER_SCENARIOS` (line 30) becomes `("C01", "C03", "C06", "C10", "C18")`; `main` (lines 1815 to 1821) dispatches the three commands of 3.2.
6. `infra/scripts/phase/tests/test_c06_static_smoke.py` (new).
7. `infra/scripts/tests/test_c06_static_smoke_workflow.py` (new).
8. `infra/scripts/lifecycle/dispatch-state.py`: `"c06-static-smoke.yml"` appended to `WORKFLOWS` (line 19).
9. `infra/scripts/tests/test_dispatch_state.py`: the `WORKFLOWS` assertion at line 190 becomes the seven-tuple of R4; the `evaluate` helper at lines 85 to 88 gains `runs_path("c06-static-smoke.yml"): page("workflow_runs", [])`; each `assertEqual(<n>, len(http.calls))` whose lookup requests `c06-static-smoke.yml` becomes `<n + 1>`, and no other assertion changes. The implementation notes list each changed line with its old and new value.
10. `infra/scripts/lifecycle/check-offline.sh`: `'c06-static-smoke.yml'` appended to the `required` tuple of `check_queue` (line 54); a line `run cmp .github/workflows/c06-static-smoke.yml docs/operations/workflows/c06-static-smoke.yml.txt` after line 171; `.github/workflows/c06-static-smoke.yml` appended to the actionlint list at line 172 and to the `case` pattern at line 175.
11. `infra/scripts/phase/tests/test_storage_readiness_workflow.py`: the expected map at lines 33 to 42 gains `('c06-static-smoke.yml', 'smoke'): None`, and nothing else.
12. `infra/scripts/phase/tests/test_workflow.py`: the assertion at line 140 becomes `self.assertEqual(['A01', 'B04', 'B10', 'C01', 'C03', 'C06', 'C10', 'C18'], sorted(phase.SCENARIOS))`, and nothing else. The `scenario.yml` options assertion at lines 137 to 139 is unchanged.

Paths that must not change: `src/`, `charts/`, `scenarios/`, `tests/`, every `expected.yaml`, `results/`, `docs/blueprint.md`, `AGENTS.md`, `CLAUDE.md`, every other file under `.github/workflows/` and `docs/operations/workflows/` (in particular `scenario.yml`, so no scientific C06 run is admitted), `infra/ephemeral/`, `infra/persistent/`, `infra/cluster/`, `infra/scripts/phase/consumer_repeat.py`, `infra/scripts/phase/c18_stop_smoke.py`, `infra/scripts/phase/pod_watch.py`, `infra/scripts/phase/archive.py`, `infra/scripts/lifecycle/lifecycle.sh`, `infra/scripts/lifecycle/install-tools.sh`.

The module may import and call existing functions of `phase.py`, `consumer_repeat.py` and `pod_watch.py` (for example `storage_access`, `delete_check_job`, `mode_job`, `render`, `download_blob`, `Watch`, `LogStream`, `terminated_state`) without changing them.

Why `phase.py` admits C06. Every `phase.sh` step reads `PARCHWELL_SCENARIO` through `scenario()` (`phase.py` lines 79 to 83), which refuses a scenario outside `SCENARIOS`; the image step builds the enrichment image only for `CONSUMER_SCENARIOS` (line 586); and `values` passes the enrichment image and service account only for `CONSUMER_SCENARIOS` (lines 679 to 693). `scenario.yml` keeps its own closed scenario list (lines 11 to 18), which this pull request does not change, so admitting C06 in `phase.py` starts no scientific C06 run. `archive.py` keeps its own list (line 312), unused by this smoke.

No C5 mutation input changes: none of these files is in the verifier's project closure (`tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py` `input_maps`, lines 509 to 547, read for the c06-static-member plan at `ff68862d`; this pull request touches no file under `src/` or `tests/`).

## 3. External contracts

### 3.1 Workflow

File `.github/workflows/c06-static-smoke.yml`. It is `.github/workflows/c18-stop-smoke.yml` on `main` at the base with exactly these changes:
- First line: `# Installed at .github/workflows/c06-static-smoke.yml; committed copy at docs/operations/workflows/c06-static-smoke.yml.txt; the two are byte-identical (AGENTS.md hard safety rule 8).`
- `name: C06 static smoke`.
- The one input is `confirm_static_smoke`: `description: Confirm the C06 static-membership smoke, which applies and destroys the ephemeral environment`, `type: boolean`, `required: true`, `default: false`.
- `smoke` env: `PARCHWELL_SCENARIO: C06`, `PARCHWELL_PHASE: C1`, `PARCHWELL_CONFIGURATION: C1`, `PARCHWELL_RUN_KIND: smoke`, `PARCHWELL_PURPOSE: c06_static_smoke`, and `PARCHWELL_CONFIRM_STATIC_SMOKE: ${{ inputs.confirm_static_smoke && 'true' || 'false' }}` in place of `PARCHWELL_CONFIRM_STOP_SMOKE`. The `guard` step tests `PARCHWELL_CONFIRM_STATIC_SMOKE` = `true`.
- Step `prepare` runs `bash infra/scripts/phase/phase.sh prepare-c06-static-smoke`; step `smoke_run`, named `Run the three static-membership trials`, runs `run-c06-static-smoke`; step `collect`, named `Collect the static smoke evidence`, runs `collect-c06-static-smoke`.
- Step `upload_smoke`, named `Upload the static smoke evidence`, uploads artifact `c06-static-smoke-${{ github.run_id }}-${{ github.run_attempt }}` from `${{ env.PARCHWELL_ARTIFACT_DIRECTORY }}/c06-static-smoke`, with every other line as in the C18 file (lines 165 to 174).
- `stop` env: `PARCHWELL_SCENARIO: C06`, `PARCHWELL_PHASE: C1`.

Everything else, including the trigger (`workflow_dispatch` only), permissions, concurrency, both jobs' environments and `timeout-minutes: 360`, the step ids and their order, every step's text and `if` conditions and the `report` lists, is byte-for-byte the C18 file's. No `judge`, `archive`, `verify` or load generator step. No `pull_request`, `pull_request_target` or `merge_group` trigger (AGENTS.md hard safety rule 9).

### 3.2 Commands

`phase.py` `main` gains exactly `prepare-c06-static-smoke`, `run-c06-static-smoke` and `collect-c06-static-smoke`, each taking no argument, each calling the `prepare`, `run` or `collect` function of `Smoke(Phase(), Failure)` in `infra/scripts/phase/c06_static_smoke.py`. Code shape: the existing branch at lines 1815 to 1821 becomes a table that maps each of the six smoke commands to its module file and function, loaded with `importlib.util.spec_from_file_location` as today; behaviour for the three C18 commands is unchanged. No `Phase` method is added.

`prepare` calls `prepare_shared("C06", "C1", "C1", "c06s", purpose="c06_static_smoke", run_kind="smoke")` (`phase.py` lines 461 to 530), so the run ID is `c06s-<GITHUB_RUN_ID>-<GITHUB_RUN_ATTEMPT>`.

### 3.3 Trial

One dispatch runs N = 3 trials in sequence in one ephemeral environment (section 11, question 1). Before trial 1 the run performs the existing consumer storage write check (`docs/operations/consumer-workflow.md` "Storage write check"), unchanged. If it ends `not_ready`, no trial starts and every trial is `not_attempted` with reason `safety_stop` when the check set the safety stop, and `consumer_storage_access_not_ready` otherwise.

Trial n (n = 1, 2, 3) is repeat n of scenario C06, configuration C1, phase C1, rendered by the existing chart. Its Jobs are `<run>-c1-r<n>-consumer-subject` and `<run>-c1-r<n>-consumer-witness` (`phase.py` line 230). Its record prefix is `<run>/C1/r<n>/consumer/` and its group is `<run>-c1-r<n>-consumers` (`ConsumerProcessingOptions.cs` lines 21 and 22). No start line, load generator or verifier runs, and the topic has no producer, so the members consume no message.

The bounds below are proposals for Hari (section 11, question 1). Steps, with literal bounds:
1. Render and apply the subject Job, then the witness Job, each with `kubectl apply -f <file> --request-timeout=30s`. `witness_apply_started` is the runner's monotonic time just before the witness apply command starts.
2. Readiness: poll the record prefix every 5 s, for at most 120 s after `witness_apply_started`. Ready when exactly two member prefixes hold `registration.json`, one whose name starts with the subject Job name plus `-` and one with the witness Job name plus `-`; each member's last `partition_event` row has `event` `assigned`; the two partition sets are disjoint; and their union is 0 to 31. Record, for each member, the `row_sequence` and `partitions` of that last row (its readiness row).
3. Read each Job's pods: `kubectl get pods -n parchwell -l job-name=<job> -o json --request-timeout=30s`; exactly one pod each, phase `Running`. Record the subject pod's name, UID and node.
4. Start the subject's log stream and watch exactly as the C18 smoke does (`c18_stop_smoke.py` lines 284 to 288), with the stream written to a private file.
5. Wait D = 30 s after readiness. Then poll the record prefix once: if either member has a `partition_event` row after its readiness row, the trial is `not_attempted` with reason `rebalanced_before_delete`.
6. Delete: record `issued_at` (runner UTC, milliseconds) and run `kubectl delete pod <pod> -n parchwell --wait=false --request-timeout=30s`. No `--grace-period`, so the chart's 30 s grace applies (`charts/parchwell/values.yaml` line 105).
7. Subject end: wait until the watch has delivered an event for the subject pod's UID whose `enrichment-consumer` container has `state.terminated`, or an event of type `DELETED`, or 60 s have passed since `issued_at`. Then stop the watch and log stream, and delete and confirm the subject Job with `ConsumerRepeats.delete_check_job` (`consumer_repeat.py` lines 183 to 201). If that sets the safety stop, the trial is `not_attempted` with reason `subject_end_unconfirmed`. Record `job_confirmed_at` (runner UTC).
8. Job absence: `kubectl get job <subject job> -n parchwell --ignore-not-found -o json --request-timeout=30s` must exit 0 with empty output; otherwise the trial is `not_attempted` with reason `job_still_present`. This is the confirmation ADR-022 "Amendment 1" "Subject instances" requires before the next instance starts.
9. Successor: render the subject Job again and apply it. Record `successor_applied_at` (runner UTC). A failed render or apply makes the trial `not_attempted` with reason `successor_render_failed` or `successor_apply_failed`.
10. Observation: poll the record prefix every 5 s. The successor is the member whose prefix starts with the subject Job name plus `-` and is not the first subject's pod name. Record the runner time of the first poll that saw the successor's `registration.json` (`successor_registered_seen_at`), the first that saw a successor `partition_event` row with `event` `assigned` (`successor_assigned_seen_at`), and the first that saw a witness `partition_event` row after its readiness row (`witness_event_seen_at`). Observation ends at the first of:
    - `quiet`: `successor_assigned_seen_at` is set, at least 60 s have passed since it, and at least 150 s have passed since `issued_at`;
    - `successor_cap`: `successor_assigned_seen_at` is not set and 180 s have passed since the successor apply;
    - `deadline`: 350 s have passed since `witness_apply_started`.
11. Final read: one more poll of the record prefix, then for each of the three members download `registration.json`, and for the first subject `stop-receipt.json` when it exists. Read the logs of the witness and successor pods with `kubectl logs -n parchwell <pod> -c enrichment-consumer --limit-bytes=1048576 --request-timeout=30s` into private files.
12. Delete and confirm the successor Job and the witness Job with `delete_check_job`. A failure sets the safety stop, and every later trial is `not_attempted` with reason `safety_stop`.

Why the bounds fit. Each member's window is 360 s from its own subscribe (`ConsumerProcessingWorker.cs` lines 73 to 79; `scenarios/C06/scenario.yaml` `window_ms: 360000`), and the witness subscribes after its Job is applied, so its window ends later than `witness_apply_started` plus 360 s. The `deadline` of 350 s keeps the whole observation inside the witness's window, so its own end-of-window close is never read as a rebalance. The 150 s after `issued_at` is the subject's `session.timeout.ms` of 120 s plus 30 s: if the broker kept the stopped member and evicted it at its session timeout, the eviction rebalance would fall inside the observation (librdkafka CONFIGURATION.md line 131: with no heartbeat "within the session timeout, the broker will remove the consumer from the group and trigger a rebalance", S3). The readiness cap of 120 s and D of 30 s put the delete at most about 155 s after `witness_apply_started`, so a successful trial needs at most about 305 s, inside the deadline. These are inferences from the cited source, not measurements.

### 3.4 Evidence file

The artifact holds one file, `c06-static-smoke.json`, strict JSON, UTF-8, keys sorted, written to `<artifacts>/c06-static-smoke/`. It never holds blob contents other than the fields named here, tokens, exception messages, consumer-error reason text, log lines, or any identifier that AGENTS.md hard safety rule 7 bars. Shape, with literal key names:

```json
{
  "dialect": "c06_static_smoke",
  "schema_version": 1,
  "run_id": "<run>",
  "source_commit": "<40 lowercase hex>",
  "scenario": "C06",
  "configuration": "C1",
  "grace_seconds": 30,
  "subject_session_timeout_ms": 120000,
  "bounds": {"trials": 3, "readiness_cap_seconds": 120, "poll_interval_seconds": 5, "delay_after_ready_seconds": 30,
             "subject_end_cap_seconds": 60, "successor_cap_seconds": 180, "quiet_seconds": 60,
             "minimum_after_delete_seconds": 150, "deadline_after_witness_apply_seconds": 350, "rebalance_threshold_seconds": 110},
  "consumer_storage_access": {"outcome": "ready", "attempts": 1, "elapsed_seconds": 0, "last_failure": null, "probe_delete_failed": false},
  "trials": [
    {
      "trial": 1,
      "outcome": "observed",
      "reason": null,
      "subject_job": "<run>-c1-r1-consumer-subject",
      "witness_job": "<run>-c1-r1-consumer-witness",
      "readiness": {"outcome": "ready", "polls": 4, "elapsed_seconds": 20, "last_condition": "ready"},
      "delete": {"issued_at": "...", "exit_code": 0, "deletion_timestamp": "...", "deletion_grace_period_seconds": 30},
      "subject_end": {"watch_started": true, "terminated": {"exit_code": 0, "signal": null, "reason": "Completed", "started_at": "...", "finished_at": "..."},
                      "terminated_received_at": "...", "deleted_received_at": "...", "job_confirmed_at": "...", "job_absent": true},
      "successor_applied_at": "...",
      "observation": {"polls": 30, "end_reason": "quiet", "ended_at": "...", "successor_registered_seen_at": "...",
                      "successor_assigned_seen_at": "...", "witness_event_seen_at": null},
      "members": {
        "subject": {
          "pod": "<name>", "pod_uid": "<uid>", "node": "<node>", "registered_utc": "...",
          "group_instance_id": "c06-subject", "session_timeout_ms": "120000",
          "readiness_row": {"row_sequence": 1, "partitions": [0, 1]},
          "partition_events": [{"row_sequence": 1, "event": "assigned", "partitions": [0, 1], "event_utc": "..."}],
          "consumer_errors": [{"row_sequence": 5, "source": "consume", "error_code": -185, "is_fatal": false, "event_utc": "..."}],
          "rows_truncated": false,
          "stop_observed_utc": "...",
          "stop_receipt": {"shutdown_mode": "close", "shutdown_outcome": "ok", "stop_observed_utc": "...", "shutdown_started_utc": "...", "shutdown_ended_utc": "..."},
          "log_read": true, "kip345_notices": 0
        },
        "witness": {"...": "the same keys"},
        "successor": {"...": "the same keys"}
      },
      "member_count": 3,
      "new_pod": true,
      "fidelity": true,
      "kip345_notices": 0,
      "witness_rebalanced": false,
      "same_partitions": true,
      "same_node": true,
      "stop_to_successor_assigned_seconds": 21.457,
      "issued_to_successor_assigned_seen_seconds": 26.1,
      "static_membership": "honoured"
    }
  ]
}
```

The values in the example are illustrative, not expected. Field rules:
- `outcome` is `observed` or `not_attempted`. `reason` is null for `observed`, otherwise one of `run_not_started`, `consumer_storage_access_not_ready`, `safety_stop`, `render_failed`, `apply_failed`, `readiness_not_observed`, `pod_not_running`, `rebalanced_before_delete`, `delete_failed`, `subject_end_unconfirmed`, `job_still_present`, `successor_render_failed`, `successor_apply_failed`.
- Every trial object holds every key of the example, and every member object every key of the subject's. A key whose step did not run is null, except `members`, which always holds the three role keys, each null when that member was never seen, and the lists, which are `[]`. A `not_attempted` trial keeps what its earlier steps recorded.
- When `collect-c06-static-smoke` finds no saved trial state, it writes three `not_attempted` trials with reason `run_not_started` and `consumer_storage_access` null. When saved state holds a final record for fewer than three trials, each trial without one is `not_attempted` with reason `run_not_started`.
- Member fields come from the final read of step 11. `pod`, `pod_uid`, `node` and `registered_utc` are the registration's `pod_name`, `pod_uid`, `node_name` and `registered_utc`. `group_instance_id` and `session_timeout_ms` are the registration's `effective_settings` values for `group.instance.id` and `session.timeout.ms`, as strings, or null when the key is absent (`ConsumerRecordCodec.cs` lines 14 to 31). `readiness_row` is the row recorded at step 2, null for the successor.
- `partition_events` and `consumer_errors` hold the member's rows of kind `partition_event` and `consumer_error`, in `row_sequence` order, each with only the keys shown, at most 64 of each; `rows_truncated` is true when either list was cut. `stop_observed_utc` is the `event_utc` of the member's first `stop_observed` row, or null. `stop_receipt` holds those five fields of `stop-receipt.json`, for the first subject only, or null.
- `kip345_notices` of a member is the number of its log lines that contain the text `Broker does not support KIP-345`, or null when its log was not read (`log_read` false). The first subject's log is the stream of step 4.
- `delete.deletion_timestamp` and `delete.deletion_grace_period_seconds` come from the first watch event received after `issued_at` that carries `metadata.deletionTimestamp`, as in the C18 smoke.
- Times are RFC 3339 UTC strings as Kubernetes or the worker wrote them, or as the runner records them with milliseconds.

### 3.5 Labels

Each `observed` trial gets these labels. They are recorded only: they decide no validity and no verdict.
- `member_count`: the number of member prefixes holding `registration.json` in the final read.
- `new_pod`: the successor's `pod` and `pod_uid` both differ from the first subject's; null when the successor was not seen.
- `fidelity`: true when the subject and successor have `group_instance_id` `c06-subject` and `session_timeout_ms` `120000`, and the witness has `group_instance_id` `c06-witness` and `session_timeout_ms` `30000`; false when any differs; null when any of the three registrations was not read.
- `kip345_notices`: the sum of the three members' counts; null when any is null.
- `witness_rebalanced`: true when the final read holds a witness `partition_event` row whose `row_sequence` is greater than its readiness row's; false when it holds none; null when the witness record was not read.
- `same_partitions`: true when the successor's first `assigned` row has the same partition set as the first subject's readiness row; false when it differs; null when the successor wrote no `assigned` row.
- `same_node`: the successor's `node` equals the first subject's; null when either is null.
- `stop_to_successor_assigned_seconds`: the successor's first `assigned` row's `event_utc` minus the first subject's `stop_observed_utc`, in seconds to 3 decimals; null when either is missing. These are two pods' clocks; read it with `same_node`, as "Takeover timing" in ADR-022 "Amendment 1" does.
- `issued_to_successor_assigned_seen_seconds`: `successor_assigned_seen_at` minus `issued_at`, runner clock only, to 1 decimal; null when not seen. It has the 5 s poll's granularity.
- `static_membership`, the first that matches:
  1. `not_sent` when `kip345_notices` is 1 or more;
  2. `not_honoured` when `fidelity` is true, `member_count` is 3, `witness_rebalanced` is true and `witness_event_seen_at` is earlier than `issued_at` plus 110 s;
  3. `honoured` when `fidelity` is true, `member_count` is 3, `new_pod` is true, `kip345_notices` is 0, `witness_rebalanced` is false, `same_partitions` is true and `observation.end_reason` is `quiet`;
  4. `undetermined` otherwise.

Basis for 110 s in rule 2: the stopped subject's last heartbeat can be at most one `heartbeat.interval.ms` (3000 ms, `BaselineSettingsCatalog.cs` line 151) before `issued_at`, so its session cannot expire before `issued_at` plus about 117 s; a witness rebalance first seen before 110 s therefore cannot be the eviction of the stopped member at its session timeout. The 110 s is a proposed threshold for Hari (section 11, question 1). That a rebalance seen earlier means the ID was not honoured is inference: the members have no other cause to rebalance in an idle group with a fixed subscription, under the librdkafka text "session timeout, change of subscription, or a new group member joining the group, are the only mechanisms that will trigger a group rebalance for static consumer groups" (S6).

### 3.6 Exit status

`run-c06-static-smoke` exits 1 when any trial is `not_attempted` or has `static_membership` `undetermined`, and 0 otherwise. `not_honoured` and `not_sent` are findings, not failures. `collect-c06-static-smoke` writes the evidence file from saved state even after a failure of the run command, and exits 1 only when it cannot write it. Every later step still runs under its `if: always()` condition.

### 3.7 Not scientific

The evidence is a diagnostic. No result is written under `results/`, no `expected.yaml` exists for it, and no archive, judge or candidate is produced. The operations page says so in its first paragraph. Its telemetry in the persistent Application Insights carries `scenario_id` C06 and the run ID `c06s-...`, so a later C06 query must filter on the run ID.

## 4. Requirements

R1. WHEN the workflow is dispatched with `confirm_static_smoke` false, or on a ref other than `refs/heads/main`, THEN step `guard` fails before any Azure login.

R2. WHEN the workflow file is read, THEN it equals the C18 smoke workflow with exactly the changes of 3.1.

R3. WHEN `.github/workflows/c06-static-smoke.yml` and its committed copy are compared, THEN they are byte-identical; `check-offline.sh` runs that `cmp` and runs actionlint on the workflow with the `queue` ignore.

R4. WHEN `dispatch-state.py` loads, THEN `WORKFLOWS` equals `("scenario.yml", "cluster-smoke.yml", "b10-abrupt-trial.yml", "archive-smoke.yml", "configuration-isolation-smoke.yml", "c18-stop-smoke.yml", "c06-static-smoke.yml")`, so the sweeper treats a running smoke as an active dispatch (AGENTS.md hard safety rule 6).

R5. WHEN `prepare-c06-static-smoke` runs, THEN `phase.json` has `scenario` C06, `phase` C1, `configuration` C1, `purpose` `c06_static_smoke`, `run_kind` `smoke` and a run ID that starts `c06s-`.

R6. WHEN the storage write check ends `not_ready`, THEN no member Job is applied, all three trials are `not_attempted` with the reason of 3.3, and the run exits 1.

R7. WHEN trial n starts, THEN the subject Job `<run>-c1-r<n>-consumer-subject` and the witness Job `<run>-c1-r<n>-consumer-witness` are rendered from the unchanged chart and applied, in that order.

R8. WHEN readiness is not met within 120 s of `witness_apply_started`, THEN the trial is `not_attempted` with reason `readiness_not_observed`, no delete is issued, and both Jobs are deleted and confirmed.

R9. WHEN readiness is met, THEN the subject's watch and log stream start before the delete, the pre-delete poll runs 30 s after readiness, and the delete is issued after it with `--wait=false` and no `--grace-period`.

R10. WHEN either member has a `partition_event` row after its readiness row at the pre-delete poll, THEN no delete is issued and the trial is `not_attempted` with reason `rebalanced_before_delete`.

R11. WHEN the subject Job's delete and confirmation fail, or the Job object is still present afterwards, THEN no successor is applied and the trial is `not_attempted` with reason `subject_end_unconfirmed` or `job_still_present`.

R12. WHEN the subject Job is confirmed gone, THEN the successor is rendered with the same Job name and applied, and observation ends at the first of `quiet`, `successor_cap` or `deadline` exactly as 3.3 step 10 sets.

R13. WHEN observation ends, THEN the final read of 3.3 step 11 runs and the labels of 3.5 are computed exactly as set there.

R14. WHEN any Job delete or confirmation fails, THEN the safety stop is set and every later trial is `not_attempted` with reason `safety_stop`.

R15. WHEN the run ends by any path after `prepare` succeeded, THEN `collect-c06-static-smoke` writes `c06-static-smoke.json` with the shape of 3.4, and `delete_workload` and `destroy` run.

R16. WHEN the evidence file is written, THEN it contains no key outside 3.4, no consumer-error reason text and no log text.

R17. WHEN the run command finishes, THEN its exit status follows 3.6.

R18. WHEN the watch fails to start or ends early, or the subject's log stream fails, THEN the trial continues: step 7 ends at its 60 s cap, `subject_end.watch_started` records whether the watch started, and a log that was not read gives `log_read` false and `kip345_notices` null.

## 5. Invariants and safety rules

- The worker, chart, scenario file and image are unchanged; the smoke observes the behaviour of `main` after pull request 657.
- One ephemeral environment, applied and destroyed by this job; the `stop` job stops AKS (AGENTS.md hard safety rules 2, 5 and 6).
- No Azure credentials in any agent session; the workflow reaches Azure only through its OIDC identity (rule 3).
- No secret, tenant ID or subscription ID in any file (rule 7).
- No .NET code uses the Kubernetes API; the workflow alone creates and deletes Jobs and pods (ADR-020).
- The successor starts only after the first subject's Job is deleted with no pod left and the Job object is gone, so two processes never hold `c06-subject` in one group at once, which would fence the first (S6).
- Dispatch only against `main`, only as section 12 sets (rule 8).

## 6. Test map

All tests are offline, with stub commands and a fake clock, in the existing discovery (`infra/scripts/tests/test_phase_bridge.py` exposes the phase suite to `python3 -m unittest discover -s infra/scripts/tests`). Synthetic run ID `smoke1`.

| Requirement | Test | Inputs | Literal expectation |
|---|---|---|---|
| R1 | `test_c06_static_smoke_workflow.GuardTests.test_guard_refuses_without_confirmation_or_main` | the `guard` script with `GITHUB_REF=refs/heads/main`, `PARCHWELL_CONFIRM_STATIC_SMOKE=false`; then `refs/heads/x` with `true`; then main with `true` and synthetic UUID `00000000-0000-0000-0000-000000000001`; then main with `true` and `not-a-uuid` | exit non-zero, non-zero, 0, non-zero |
| R2 | `test_c06_static_smoke_workflow.ShapeTests.test_differs_from_c18_only_as_planned` | both parsed workflows | after replacing in the C18 document exactly the values 3.1 lists, the two documents are equal |
| R2 | `test_c06_static_smoke_workflow.ShapeTests.test_trigger_env_and_commands` | parsed workflow | `on` is the one input of 3.1; `smoke` env values equal 3.1; steps `prepare`, `smoke_run`, `collect` run the three commands of 3.2; artifact name and path equal 3.1 |
| R3 | `test_c06_static_smoke_workflow.ShapeTests.test_committed_copy_is_identical` | both files | equal bytes |
| R4 | `test_dispatch_state` assertion at line 190, updated | `dispatch.WORKFLOWS` | the seven-tuple of R4 |
| R5 | `test_c06_static_smoke.CommandTests.test_prepare_writes_c06_c1` | `phase.main(["prepare-c06-static-smoke"])` with `GITHUB_RUN_ID=123`, `GITHUB_RUN_ATTEMPT=1` and the stub inputs the C18 test uses | exit 0; `phase.json` `scenario` `C06`, `phase` `C1`, `configuration` `C1`, `run_id` `c06s-123-1`, `purpose` `c06_static_smoke`, `run_kind` `smoke` |
| 3.2 | `test_c06_static_smoke.CommandTests.test_main_dispatch` | `phase.main(["run-c06-static-smoke"])` with the module's `run` stubbed to return 1; then `phase.main(["run-c06-static-smoke", "x"])`; then the existing C18 dispatch test unchanged | 1; then 2; C18 test passes |
| R6 | `test_c06_static_smoke.StorageTests.test_not_ready_skips_all_trials` | storage check stub returning `not_ready`; then with its Job delete failing | three trials `not_attempted`, reason `consumer_storage_access_not_ready`; then `safety_stop`; no `kubectl apply` of a member Job; exit 1 |
| R7 | `test_c06_static_smoke.TrialTests.test_jobs_per_trial` | stubs that make every trial `honoured` | apply calls, in order, for trial 1: `smoke1-c1-r1-consumer-subject`, `smoke1-c1-r1-consumer-witness`, `smoke1-c1-r1-consumer-subject` (the successor); the same for r2 and r3 |
| R8 | `test_c06_static_smoke.TrialTests.test_readiness_timeout` | listing never shows two registrations; fake clock | `not_attempted`, reason `readiness_not_observed`; no `kubectl delete pod`; `delete_check_job` called for both Jobs |
| R8 | `test_c06_static_smoke.TrialTests.test_readiness_conditions` | (a) subject 0 to 15, witness 16 to 31; (b) subject 0 to 16, witness 16 to 31; (c) subject 0 to 15, witness 16 to 30; (d) one registration only | (a) ready; (b) `overlap`; (c) `coverage`; (d) `member_count` |
| R9 | `test_c06_static_smoke.TrialTests.test_delete_after_delay_with_streams_started` | ready at t = 20 s | watch and log started before the delete; pre-delete poll at t = 50 s; delete argv `["kubectl", "delete", "pod", <pod>, "-n", "parchwell", "--wait=false", "--request-timeout=30s"]` |
| R10 | `test_c06_static_smoke.TrialTests.test_rebalance_before_delete` | at the pre-delete poll the witness has a `revoked` row with `row_sequence` one above its readiness row | `not_attempted`, reason `rebalanced_before_delete`; no `kubectl delete pod` |
| R11 | `test_c06_static_smoke.TrialTests.test_subject_end_unconfirmed` | the subject Job's confirm returns one pod | `not_attempted`, reason `subject_end_unconfirmed`; no successor apply; later trials `safety_stop` |
| R11 | `test_c06_static_smoke.TrialTests.test_job_still_present` | the Job-absence read returns a Job object | `not_attempted`, reason `job_still_present`; no successor apply |
| R12 | `test_c06_static_smoke.TrialTests.test_observation_end` (theory) | delete at t = 50 s, witness apply started at t = 0: (a) successor assigned first seen at t = 80 s; (b) at t = 160 s; (c) never, successor applied at t = 60 s; (d) at t = 330 s | (a) `quiet`, ended at t = 200 s (150 s after delete); (b) `quiet`, ended at t = 220 s; (c) `successor_cap`, ended at t = 240 s; (d) `deadline`, ended at t = 350 s |
| R13, 3.5 | `test_c06_static_smoke.ClassifyTests` (one case per row below) | label inputs below | as listed |
| R14 | `test_c06_static_smoke.TrialTests.test_cleanup_failure_sets_safety_stop` | trial 1's witness Job confirm returns one pod | trial 1 keeps its labels; trials 2 and 3 `not_attempted`, reason `safety_stop` |
| R15 | `test_c06_static_smoke.CollectTests.test_collect_without_run_state` | no saved trial state | three trials `not_attempted`, reason `run_not_started`; `consumer_storage_access` null; keys equal 3.4 |
| R15, R16 | `test_c06_static_smoke.CollectTests.test_collect_after_failure_and_keys` | saved state for trial 1 only; witness record with a `consumer_error` row whose `reason` is `secret-text`; successor log with the line `%5|1.000|STATICMEMBER|rdkafka#consumer-1| [thrd:x]: Broker does not support KIP-345 (requires Apache Kafka >= v2.3.0): consumer configuration ` + "`group.instance.id` (c06-subject) will not take effect" | file written; top-level, trial and member keys equal 3.4 exactly; `secret-text` and `STATICMEMBER` absent from the file; successor `kip345_notices` 1; trials 2 and 3 `run_not_started` |
| R16 | `test_c06_static_smoke.CollectTests.test_rows_truncated` | witness record with 70 `partition_event` rows | 64 kept, `rows_truncated` true |
| R17 | `test_c06_static_smoke.ExitTests` | label sets below | as listed |
| R18 | `test_c06_static_smoke.TrialTests.test_watch_and_log_not_started` | watch and log stubs exit 1 at start | step 7 ends 60 s after `issued_at`; `subject_end.watch_started` false; subject `log_read` false and `kip345_notices` null; trial label `undetermined` |

`ClassifyTests` cases. Unless a case says otherwise: `issued_at` `2026-12-01T10:00:00.000Z`; fidelity values as 3.5 requires; `member_count` 3; `new_pod` true; all `kip345_notices` 0; witness readiness row sequence 3 and no later row; subject readiness partitions 0 to 15; successor first `assigned` row partitions 0 to 15 at `2026-12-01T10:00:20.500Z`; subject `stop_observed_utc` `2026-12-01T10:00:00.900Z`; `end_reason` `quiet`.
1. Defaults -> `honoured`; `stop_to_successor_assigned_seconds` 19.600.
2. Successor `kip345_notices` 1 -> `not_sent` (rule 1 wins over every other value).
3. Witness row with sequence 4, `witness_event_seen_at` `2026-12-01T10:01:49.999Z` -> `not_honoured`.
4. As case 3 with `witness_event_seen_at` `2026-12-01T10:01:50.000Z` -> `undetermined` (boundary: not earlier than 110 s).
5. Successor `group_instance_id` null -> `fidelity` false, `undetermined`.
6. Witness `session_timeout_ms` `120000` -> `fidelity` false, `undetermined`.
7. Successor partitions 0 to 14 -> `same_partitions` false, `undetermined`.
8. `end_reason` `deadline` -> `undetermined`.
9. `member_count` 2 (no successor) -> `new_pod` null, `same_partitions` null, `undetermined`.
10. Successor `pod_uid` equal to the subject's -> `new_pod` false, `undetermined`.
11. Witness log not read -> `kip345_notices` null, `undetermined`.
12. Witness record not read -> `witness_rebalanced` null, `undetermined`.
13. Successor node `n2`, subject node `n1` -> `same_node` false; `static_membership` still `honoured`.

`ExitTests` cases: three `honoured` -> 0; one `not_honoured` -> 0; one `not_sent` -> 0; one `undetermined` -> 1; one `not_attempted` -> 1.

Existing tests. When an existing test's fixture is rejected by a new check, the implementer does exactly one of: (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce. The rule never permits removing a case, loosening an assertion or changing a check. The pull request's implementation notes list each change with the check that forces it, and the cold review and Codex review check each listed change. Known cases: the four files of section 2 items 9, 11 and 12 and the `WORKFLOWS` tuple, each an added value, changed exactly as those items state. A test that today asserts that `phase.py` refuses C06, if one exists, falls under (b).

## 7. Deployment assumptions

Each assumption is settled or recorded by the smoke itself or by an offline test; none is accepted as a risk by this plan. Q1 to Q3 of section 1 are the smoke's questions, not assumptions it relies on.

| Assumption | How its evidence was taken | Covered by |
|---|---|---|
| A1. A C06 C1 subject and witness both register and hold disjoint assignments covering partitions 0 to 31 within 120 s, with `group.instance.id` set. | C18 run 46239450604 reached two-member readiness in dynamic membership; the C18 smoke had one idle member ready well within its trial time (#613 control action 7239231113). Both on a fresh connection, the smoke idle. Not taken with `group.instance.id` set. | The readiness record and R8; a failure is `readiness_not_observed`. |
| A2. The librdkafka notice of Q2 reaches the container log. librdkafka logs it at `LOG_NOTICE` (S4, `rdkafka_request.c` lines 2117 to 2127); the default `log_level` is 6, which includes notice (S3, CONFIGURATION.md line 45); with no log handler set, Confluent.Kafka uses "a default callback that writes to stderr" (S5); the enrichment consumer sets none (`src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingHandlers.cs` lines 19 to 28, `src/Parchwell.Enrichment/Program.cs` lines 277 to 291); and the worker's own stderr line reached `kubectl logs` in the C18 smoke (`failure_line_reason` in 3 of 3 trials). | Source read; the stderr path observed live in the C18 smoke, fresh connection, idle. That the default callback's line keeps librdkafka's message text is not read. | `kip345_notices` and `log_read` recorded per member; R18. A null count makes the label `undetermined`. |
| A3. A foreground Job delete returns, and the Job object is gone, before step 8 reads it. | Not taken. | Step 8 and R11 make a remaining Job visible as `job_still_present`. |
| A4. The successor pod starts and joins within 180 s of its apply. | Not taken. | `successor_cap` and `successor_registered_seen_at` are recorded. |
| A5. The witness's window ends no earlier than `witness_apply_started` plus 360 s. | Source read (`ConsumerProcessingWorker.cs` lines 41 to 79: the window starts after registration and subscribe, which follow the pod's start, which follows the apply). Not live. | The `deadline` of 350 s keeps a 10 s margin; the witness's `partition_events` list shows any late row. |

## 8. Acceptance commands

Run on the branch before the pull request, each with its evidence in the pull request description:
1. `python3 -m unittest discover -s infra/scripts/tests -p 'test_*.py'` -> all pass, including the new suites.
2. `bash infra/scripts/lifecycle/check-offline.sh` -> exit 0, with the new `cmp` and actionlint lines in its output.
3. `cmp .github/workflows/c06-static-smoke.yml docs/operations/workflows/c06-static-smoke.yml.txt` -> no output, exit 0.
4. `diff <(sed 's/c18-stop-smoke/X/g; s/c06-static-smoke/X/g' .github/workflows/c18-stop-smoke.yml) <(sed 's/c18-stop-smoke/X/g; s/c06-static-smoke/X/g' .github/workflows/c06-static-smoke.yml)` -> only the lines 3.1 changes. The output goes in the description.
5. `git diff --name-only origin/main...HEAD` -> only the files of section 2.
6. An ASCII scan of the changed files -> no character outside ASCII.

## 9. Sources

Tools: Microsoft Learn MCP (search); `curl` of raw files from GitHub at pinned tags; repository files on `main` at the base commit. All read 2026-11-29.
- S1. Microsoft, Apache Kafka client configurations for Azure Event Hubs (https://learn.microsoft.com/azure/event-hubs/apache-kafka-configurations): librdkafka "Consumer only" table, `session.timeout.ms` recommended 30000, constraint 6000 to 300000, `heartbeat.interval.ms` "Don't change this value"; "Troubleshooting common issues", "Frequent consumer rebalancing": "Consider setting unique `group.instance.id` per consumer instance to reduce rebalances from transient disconnections".
- S2. Microsoft, Event Hubs features, "Architecture" (https://learn.microsoft.com/azure/event-hubs/event-hubs-features#architecture): "When a new member joins or an existing member leaves, the group rebalances"; "To reduce unnecessary rebalancing from transient disconnections, set a unique `group.instance.id` per consumer instance (static membership)."
- S3. librdkafka v2.16.0 CONFIGURATION.md: line 45 (`log_level` default 6), line 129 (`group.instance.id`: static members "are able to leave and rejoin a group within the configured `session.timeout.ms` without prompting a group rebalance"; "Requires broker version >= 2.3.0"), line 131 (`session.timeout.ms`: "If no hearts are received by the broker for a group member within the session timeout, the broker will remove the consumer from the group and trigger a rebalance").
- S4. librdkafka v2.16.0 `src/rdkafka_request.c` lines 2062 to 2063 (JoinGroup versions 0 to 5), 2079 to 2080 (the instance ID written only at version 5 or later), 2117 to 2127 (the `STATICMEMBER` notice at `LOG_NOTICE`, "Broker does not support KIP-345 (requires Apache Kafka >= v2.3.0): consumer configuration `group.instance.id` (%s) will not take effect").
- S5. Confluent.Kafka v2.16.0 `src/Confluent.Kafka/ConsumerBuilder.cs` lines 220 to 222: "If not specified, a default callback that writes to stderr will be used."
- S6. librdkafka v2.16.0 INTRODUCTION.md lines 1676 to 1697, "Static consumer groups": static members "will not send a leave group request on close - session timeout, change of subscription, or a new group member joining the group, are the only mechanisms that will trigger a group rebalance for static consumer groups"; a new consumer with the same `group.instance.id` fences the existing one with a fatal error.
- S7. Repository, on `main` at the base: `.github/workflows/c18-stop-smoke.yml`; `infra/scripts/phase/c18_stop_smoke.py`; `infra/scripts/phase/consumer_repeat.py` lines 183 to 201 and 517 to 603; `infra/scripts/phase/phase.py` lines 22 to 30, 79 to 83, 217 to 230, 461 to 530, 586, 679 to 693 and 1801 to 1834; `infra/scripts/lifecycle/dispatch-state.py` line 19; `infra/scripts/lifecycle/check-offline.sh` lines 54 and 166 to 178; `src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingWorker.cs`, `ConsumerProcessingOptions.cs`, `ConsumerRecordCodec.cs`, `ConsumerProcessingHandlers.cs`; `src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs` lines 147 to 154; `scenarios/C06/scenario.yaml`; `.github/CODEOWNERS`.
- docs/blueprint.md S1, S6, S52 and S53, as ADR-022 "Amendment 1" cites them.

## 10. Plan-check answers

(a) Effort that scales with a number unknown at planning time: none. The trial count and every bound are fixed in 3.3 and 3.4 (proposed for Hari, section 11, question 1). The storage check keeps its existing 1800 s cap. Lists in the evidence file are capped at 64 rows per kind per member.

(b) Stricter than the parent: the parent's split entry names the sequence and the records. This plan adds the KIP-345 notice count (Q2), because D2 says no error would show that the ID was not sent; the pre-delete rebalance check (R10), so a rebalance before the stop is not read as a finding; the Job-absence check (R11); a minimum observation of 150 s after the delete, so an eviction at the subject's session timeout falls inside it; and the 110 s threshold, so a late rebalance is not read as non-honour.

(c) Tests that depend on code, data or behaviour neither on `main` nor in this pull request: none offline. The live behaviours are Q1 to Q3, which the smoke records, and A1 to A5 in section 7. A2's claim that the default stderr line keeps the librdkafka message text is settled by no source read; a null or zero count is recorded either way, and the offline test fixes only the matching rule.

## 11. Open questions for Hari

1. Policy values (proposed, not measured): N = 3 trials; readiness cap 120 s, polled every 5 s; D = 30 s after readiness; subject end cap 60 s (the 30 s grace plus 30 s); successor assignment cap 180 s after its apply; quiet period 60 s after the successor's assignment is seen; at least 150 s after the delete (the subject's 120 s session timeout plus 30 s); deadline 350 s after the witness apply (its 360 s window less 10 s); rebalance threshold 110 s for the `not_honoured` label; observation polls every 5 s; `timeout-minutes: 360` for both jobs, as the C18 smoke. The readiness cap is lower than the C18 smoke's 300 s because the 360 s window must hold the whole trial (3.3, "Why the bounds fit"). Decide them, or name others.
2. Dispatch. Merging adds a workflow; running it applies and destroys one ephemeral environment and runs AKS for one job. I recommend one dispatch after merge, by the control session, under section 12 "Smoke dispatch". Estimate, dated 2026-11-29: about 30 to 45 minutes of environment time. Basis: the C18 smoke's measured 23.5 minutes, of which the trials took 2 minutes 35 seconds (#613 control action 7239231113), plus three trials of about 4 to 8 minutes each (readiness, 30 s, at least 150 s of observation, the final read and cleanup). Not measured.
3. No dynamic control trial. The approved split names identity C06 C1 only, so every trial is static. A C0 trial in the same dispatch would show live that the witness-rebalance detector fires when membership is dynamic, but it needs a second phase in one dispatch, which `phase.py` does not support (`phase.json` holds one `phase`; job names carry it, line 230). I recommend no control trial: the offline tests fix the detector, and the C06 scenario's C0 configuration gives the dynamic contrast later. The cost is that an `honoured` label rests on the absence of a witness row with no live positive control in the same run. Decide whether to accept that, or to add a C0 trial, which would widen this pull request into a `phase.py` change for two phases.
4. One limit to accept or reject: the evidence does not show which member led the group. Whether a static leader's rejoin behaves differently on Event Hubs is not known and is not read in any source for this plan. If a trial shows a rebalance only in some trials, this is one candidate cause that the smoke cannot separate.

## 12. Deferred work

Smoke dispatch (execution after merge). On the C06 verdict path, because the C06 plan needs its evidence (ADR-022 "Amendment 1" consequences, lines 839 and 840); it cannot run before merge, because only a merged workflow on `main` may be dispatched (AGENTS.md hard safety rule 8). The workflow has a job in environment `parchwell-scenarios`, so it is dispatched only as rule 8 allows: by the control session of #650 within this approved plan's cap, once Hari answers question 2. Prerequisites: this pull request merged; no other ephemeral environment exists (rule 5); no dispatch active. Cap: one dispatch. Exhaustion action: if the dispatch ends without three `observed` trials, or `run-c06-static-smoke` exits 1, the control session posts the run link and `c06-static-smoke.json` on #650 and hands off to Hari; a second dispatch is Hari's decision. Completion evidence: a `## Control action` comment on #650 with the run link, the artifact ID and digest, and each trial's labels and times. Gate it blocks: the plans of C06 pull requests 3 to 5.

C06 pull requests 3 to 5 of the approved split (approval 7256817108, section 12): the scenario's completion with `session.timeout.ms` sized from this smoke and `scenarios/C06/expected.yaml`; the workflow admission in `scenario.yml`, the successor Job step and a separate evidence destination per subject instance; and the verifier with mutation acceptance on `main`. Deferral is required, not chosen: ADR-022 "Amendment 1" (line 839) and docs/agents/factory.md "Item lifecycle" step 1 hold the C06 plan behind the smoke. Each is on the verdict path. Responsible: a `plan-pr` session on #650 after the smoke evidence is posted. Gate it blocks: the approval of those plans, and so entries 4 and 6 of the #597 split.

The `collect_job` note of approval 7256817108 section 12 entry 2 is met by not using `collect_job`: this smoke keeps its evidence in its own file. The overwrite problem remains for pull request 4, which carries it.

## 13. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract in section 3, a requirement in section 4 or the scope in section 2. That includes any need to change the worker, the chart, the scenario file, `consumer_repeat.py`, `pod_watch.py` or `scenario.yml` to make the smoke run. It also stops if a test cannot express a requirement with the literal values of section 6.

## 14. Size estimate

Estimate, dated 2026-11-29, from the C18 smoke's files on `main` (`c18-stop-smoke.yml` 271 lines, `c18_stop_smoke.py` 466 lines, `test_c18_stop_smoke.py` 598 lines, `test_c18_stop_smoke_workflow.py` 92 lines, `c18-stop-smoke.md` about 50 lines): about 2,000 to 2,600 changed lines in 14 files: workflow and copy about 545, module about 650 to 800, tests about 750 to 1,050, operations page about 70, the rest under 40. Not measured; reported, not enforced.
