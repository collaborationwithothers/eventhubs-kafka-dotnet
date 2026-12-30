Revision: 2

Changes since revision 1 (`409f1b02423a2b29de699adb38589773170fb9b5`), for its [plan check](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1104#issuecomment-8233101559):
- Finding 1: the outcome files now record the create of `d01-partitions` and every delete, with Azure's code and message.
- Finding 2: section 3.4 now gives a value for every part that was skipped, the literal values of `call`, and the files of a one-item selection.
- Finding 3: every `after` listing is now taken 60 s after the call or Job, and R4 names what stays assumed. The time limits of B11 rise with it.
- The five P2 findings and the reading-list gap are applied. The time estimate now covers calls that all time out.
- Findings 1 to 3 change contracts and requirements, so this revision gets a new check.

# Plan: build and run the D01 and D03 smoke (d01-d03-smoke)

This plan builds the code for D01 (Kafka admin calls) and D03 (200 partitions per PU) and names one Azure smoke. The smoke answers the question that everything after it depends on: does permission matter for the admin calls. The expected outcomes, the possible Data Owner grant, the scientific dispatch and the two verdicts come in a second plan, written from the smoke's evidence.

**Read this first.**
- **No extra permission is built or granted.** The smoke uses `loadgen`, which can only send to one event hub. Decision 8188989593 point 4 allows Data Owner only if this smoke shows that permission matters.
- **A timeout would have hidden the answer.** The client looks for a controller before it checks whether the broker offers a call. Offline, all three calls timed out when no controller was found (section 7). So each D01 Job also records which calls the broker offers.
- **D03 needs no Kafka client.** The workflow's runner fills the namespace to 200 partitions, tries one more, and keeps Azure's reply.
- **Both items are judged by a script on the runner, not by a verifier Job.** Question 3 asks Hari to accept that.

Base commit: `main` at `902fa3eb5e2eb94b18f55feeb0bb46db940c1989`. Every repository citation is read at that commit. Plan branch: `claude/1104-plan`.

## 1. Goal and authority

The issue's `Outcome`, quoted:

> Two published results say what the three Kafka admin calls do on Event Hubs Premium and whether permission decides the answer, and whether Azure enforces 200 partitions on one processing unit and with what error.

The issue's `Acceptance criteria`, quoted and numbered by this plan:

> 1. For each of the three admin calls the result gives the client's answer and, from Azure's own listing, whether anything changed on the namespace.
> 2. The D01 result separates "not supported" from "not allowed", or says that it could not.
> 3. The D01 result does not claim an exact minimum permission unless a run shows it.
> 4. If CreateTopics works, the conditional check ran within its three limits, and the result says which limit ended it.
> 5. The D03 result shows that the namespace held exactly 200 partitions before the last attempt, and gives Azure's answer to that attempt, whether it refused or accepted.
> 6. D01 and D03 did not change each other's starting state, and the evidence shows that state before each.
> 7. The extra permission is granted only if the smoke showed that it matters, only on the temporary namespace, and only for the runs an approved plan names.
> 8. Terraform remains the way this project creates topics.
> 9. Every Azure run is named, with its cap, in an approved plan or in a decision by Hari.
> 10. Hari has approved each expected outcome before the dispatch, and each verdict after it.

| Criterion | This plan | Second plan (section 8) |
|---|---|---|
| 1, 2 | The mechanism, tried in the smoke: A1 to A6, B3 to B5 | The scientific run |
| 3, 4, 10 | Not reached | All |
| 5, 6 | The mechanism, tried in the smoke: B2, B6, B7 | The scientific run |
| 7 | No grant is built. The smoke records `permission_answer` (B5) | The grant, only if it is `matters` |
| 8 | Section 5. No Terraform file changes | Unchanged |
| 9 | Section 7, "The Azure run" | Its own runs |

**Why two plans.** docs/agents/factory-planning.md step 1 says that a plan which changes live infrastructure is not approvable until a live smoke of that design exists, and that a smoke may come first. Two parts of the design also depend on the smoke: the grant, and the conditional topic loop, which runs only if CreateTopics works.

Authority, in creation order (`python3 scripts/decision-log.py --issue 1104 --issue 1099`, 2026-12-30, exit 0):
- The issue body of #1104: split entry 3 of #1099. Its one comment, [8232611013](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1104#issuecomment-8232611013), is a status note and evidence. B8 answers it.
- [Decision 8188989593](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1099#issuecomment-8188989593): points 1 (D01 and D03 share a dispatch), 4 (permission) and 5 (limits of the conditional check).
- [Decision 8189109726](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1099#issuecomment-8189109726): F05 is dropped. It changes nothing here.
- [Decision 8189140610](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1099#issuecomment-8189140610): the item plan is approved. `haripraghash` applied `ready-for-agent` to #1099 on 2026-12-29.

These decisions are on the parent item. The approval of this plan should link and adopt them on #1104 (docs/agents/factory.md "Item lifecycle" step 3).

Predecessors. All three pull requests of #1102 have merged: #1122 (2026-12-29T21:13:55Z), #1126 (2026-12-30T13:00:07Z) and #1130 (2026-12-30T19:44:20Z).

Approval route. Reserved to Hari (docs/agents/factory-control.md "Plan approval", items 4 and 9): the plan names an Azure run and changes `scenarios/`. Because it names that run, its approval needs Hari's thumbs-up.

## 2. Scope

Two pull requests, in this order. Each merges green on its own. After the first, no selection is dispatchable yet.

### Pull request 1: `d01-admin-client`

- Definition: the new file `scenarios/D01/scenario.yaml`; `src/Parchwell.Scenarios/Loading/ProbeV2DefinitionReader.cs`; `src/Parchwell.LoadGen/Parchwell.LoadGen.csproj` (one `Content` line for that file, as for F06).
- Client: `ProbeV2Stage.cs`, `ProbeV2Worker.cs`, `ProbeV2SessionFactory.cs`, `ProbeV2Inputs.cs` and `ProbeV2Capture.cs` under `src/Parchwell.LoadGen/SingleActionV2/`, and the new file `ProbeV2AdminCalls.cs` there.
- Chart: `charts/parchwell/templates/_probe-v2.tpl`, `charts/parchwell/values.schema.json`, `charts/parchwell/tests/test_probe_v2_chart.py`.
- Tests: `tests/Parchwell.Scenarios.Tests/` (its `.csproj` gains one `EmbeddedResource` line for the D01 file, as for F06), `tests/Parchwell.LoadGen.Tests/SingleActionV2/`, `tests/fixtures/ProbeV2MockCluster.cs`.
- `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`, by `renew` only.
- Contracts: `docs/operations/scenario-contract.md`, `single-action-contract.md`, `loadgen-contract.md` and `chart-contract.md` in the same folder.

### Pull request 2: `d01-d03-smoke`

- New: `infra/scripts/phase/namespace_batch.py`, `infra/scripts/phase/tests/test_namespace_batch.py`.
- Scripts: `probe_v2.py`, `phase.py`, `namespace_state.py`, `archive.py` and `archive_nonledger.py` under `infra/scripts/phase/`.
- Script tests in `infra/scripts/phase/tests/`: `test_probe_v2.py`, `test_phase.py`, `test_workflow.py`, `test_namespace_state.py`, `test_archive_config.py`, `test_archive_nonledger.py`, `test_archive_inventory_integration.py`.
- Contracts: `docs/operations/single-action-contract.md`, `probe-v2-smoke-contract.md` and `archive-smoke.md` in the same folder.

A test or script that only pins a list this plan extends may also change, by adding the new entry and nothing else. The implementation notes name each such file.

### Paths that must not change

`.github/`, `infra/persistent/`, `infra/cluster/`, `infra/ephemeral/`, `results/`, `src/Parchwell.Verifier/`, `src/Parchwell.Kafka/`, `docs/adr/`, `docs/blueprint.md`, `README.md`, and every `expected.yaml`. `scenario.yml` already admits the selections and the stop job (#1126).

### Size (estimates of 2026-12-30, from the edit sites above and the size of #1130; not measurements)

| Pull request | Files | Changed lines |
|---|---|---|
| 1 | 18 to 22 | 700 to 1000, plus the generated qualification file |
| 2 | 15 to 17 | 900 to 1400 |

## 3. External contracts

### 3.1 D01 definition

`scenarios/D01/scenario.yaml`:

```yaml
schema_version: 1
id: D01
baseline: Parchwell.Kafka
roles:
- LoadGenProducer
profile: profiles/saturation-ramp.yaml
configurations:
  C0: {}
  C1: {}
  C2: {}
fault:
  live:
    kind: none
  component:
    kind: none
repeats: 5
gate:
  kind: none
measures:
- id: single_action.outcome
  role: LoadGenProducer
- id: single_action.client_errors
  role: LoadGenProducer
probe_v2:
  configurations:
    C0:
      action: create_topics
      role: LoadGenProducer
      service_account: loadgen
      topic: d01-create
      partition_mode: none
      partition: null
      value_kind: none
      window_ms: 120000
      key_rule: none
      read_rule: azure_listing
```

C1 is the same with `action: create_partitions` and `topic: d01-partitions`. C2 is the same with `action: describe_configs` and `topic: document-events`. Unlike the other three V2 items, D01 declares one role and two measures, because it has no consumer.

### 3.2 The admin calls

Each of the five repeats uses a fresh producer with the normal `loadgen` settings, and an admin client on the same handle, as the B08 metadata read already does (`ProbeV2SessionFactory.cs` line 76). It makes exactly one call, with a request timeout of 60000 ms.

| Configuration | Call | Repeat `r` asks for |
|---|---|---|
| C0 | `CreateTopicsAsync` | topic `d01-create-r<r>`, 1 partition, replication factor 1, `ValidateOnly` false |
| C1 | `CreatePartitionsAsync` | `d01-partitions` increased to `1 + r` partitions, `ValidateOnly` false |
| C2 | `DescribeConfigsAsync` | the topic resource `document-events`, all entries |

The replication factor is set because the library's default of -1 makes the client itself answer "unsupported feature" when the broker offers CreateTopics below version 4 (`rdkafka_request.c` lines 5203 to 5222). That would look like a missing call.

In the capture, `action` is the action name of 3.1, `requested` is null, and `result` and `error` hold the answer. `error` is the error of the one topic or resource in the reply when there is one, and otherwise the call's own error.

### 3.3 Admin record

An `action` stage of D01 writes one stdout line, after the registration line and before the capture line. The marker is `PARCHWELL_PROBE_V2_ADMIN `. Closed JSON follows it, in snake case, at most 262144 bytes:

| Key | Value |
|---|---|
| `schema_version` | 1 |
| `mode` | `probe_v2_admin` |
| `synthetic` | true |
| `run_id`, `scenario_id`, `configuration_id`, `stage`, `source_commit`, `job_name`, `pod_name`, `pod_uid`, `service_account` | as in the registration line |
| `offer` | `status` (`observed` or `not_observed`), and `metadata`, `create_topics`, `create_partitions`, `describe_configs`: each null, or `min_version` and `max_version` |
| `repeats` | five entries: `repeat`, `call` (the action name of 3.1), `target`, `requested_partitions` (1; `1 + r`; null), `replication_factor` (1 for C0, else null), `request_timeout_ms` (60000), `attempted`, `config_entries`, `config_entries_truncated` |

`config_entries` is null unless DescribeConfigs succeeded. Otherwise it is a list of at most 64 entries in the broker's order, each with `name`, `value`, `is_default`, `is_read_only` and `is_sensitive`. The value of a sensitive entry is null. A name is cut at 128 characters and a value at 256. `config_entries_truncated` is true when anything was cut or left out.

`offer` comes from one more client, started once after the fifth repeat. It has the same settings plus `debug=feature`, and makes no call. The client logs the broker's reply to its version request as one `ApiKey <name> (<number>) Versions <min>..<max>` line for each offered call (`rdkafka_request.c` lines 3304 to 3318). `status` is `observed` when those lines include Metadata (3) within 20 s. The keys are CreateTopics 19, CreatePartitions 37 and DescribeConfigs 32. The measured clients never get the `debug` setting.

### 3.4 Runner records

`namespace_batch.py` writes `d01-outcome.json` when D01 is selected and `d03-outcome.json` when D03 is selected. Each goes to the artifact directory, and the same bytes go to the candidate directory. An unselected item has no file. Both are closed JSON with `schema_version` 1, `run_id`, `source_commit`, `complete` and `reasons`.

**`d01-outcome.json`**, `mode` `d01_admin_outcome`, adds `identity` (`loadgen`), `roles` (the sorted role names that `probe_v2_role_scope` lists for `loadgen`), `permission_answer`, `security_finding`, `setup` (the attempt to create `d01-partitions`), `deletes` and `configurations`. Each of the three configurations has `configuration_id`, `call` (`create_topics`, `create_partitions` or `describe_configs`), `target`, `offered` (true, false or null), `answer`, `changed`, `listing_disagrees`, `before` and `after` (label and status), and five `repeats` with `repeat`, `answer`, `code`, `origin` and `reason`.

Answer of one repeat, first match wins:

| Answer | Rule |
|---|---|
| `not_attempted` | the configuration's Job did not start |
| `incomplete` | no terminal result, a diagnostic, or a failed transfer |
| `succeeded` | `result` is `success` |
| `not_supported` | local code -165, or broker code 35 |
| `not_allowed` | broker code 29 or 31 |
| `no_answer` | any other local code, a timeout (-185) included |
| `other_error` | any other broker code |

Answer of one configuration, first match wins:

| Answer | Rule |
|---|---|
| `not_attempted` | its Job did not start |
| `incomplete` | a repeat is `incomplete` |
| `mixed`, with reason `offer_disagrees` | `offered` is false and a repeat is `succeeded`, `not_allowed` or `other_error`; or `offered` is true and a repeat has code -165 |
| `not_supported` | every repeat is `not_supported`; or `offered` is false and every repeat is `not_supported` or `no_answer` |
| the repeats' answer | all five have the same answer and code |
| `mixed` | anything else |

`permission_answer`, first match wins: `incomplete` when a configuration is `not_attempted` or `incomplete`; `matters` when one is `not_allowed`; `unclear` when one is `no_answer`, `other_error` or `mixed`; otherwise `not_needed`.

`security_finding` is true when a C0 or C1 repeat `succeeded`, or when `changed` is true for any configuration. `loadgen` should not be able to change the namespace (docs/blueprint.md line 467).

**`d03-outcome.json`**, `mode` `d03_partition_outcome`, adds `cycles`. Each cycle has `cycle`, `status` (`complete` or `incomplete`), `reasons`, `fill` (two attempts), `attempt` (one), `deletes`, and the label and status of `start`, `full`, `after` and `clean`.

**Attempts.** `setup`, `fill`, `attempt` and `deletes` use one form: `name`, `partitions` (null for a delete), `outcome`, `status_text`, `code` and `message`. `deletes` lists the deletes that were made, in order.

| `outcome` | Rule |
|---|---|
| `not_made` | the command was not run. `status_text`, `code` and `message` are null |
| `accepted` | a create exits 0 and returns JSON with that name and that partition count; a delete exits 0 |
| `refused` | it exits other than 0, and its error text holds an HTTP reason phrase followed by a body in parentheses. `code` and `message` come from `error` in that body, or are null when it has another form |
| `no_answer` | anything else, a time limit or a failed login included |

**Parts that were skipped.** Every key is always present. A field that an answer or an outcome does not define is null: `code`, `origin` and `reason` of a repeat without an error, and `status_text`, `code` and `message` of an attempt that is `accepted` or `no_answer`.
- A state record that was never taken keeps its label and has the status `not_taken`.
- A configuration that is `not_attempted` has five repeats with the answer `not_attempted` and null `code`, `origin` and `reason`. Its `offered`, `changed` and `listing_disagrees` are null.
- The second fill is made only when the first is `accepted`. Otherwise it is `not_made`.
- `cycles` always holds one cycle in a smoke. When D03 is not started, or its `start` record is not `matched`, that cycle is `incomplete`, its reasons hold the cause, its attempts are `not_made`, each record that was not taken is `not_taken`, and `deletes` is empty.

**Text safety.** In every `reason`, `message` and `status_text`, the namespace name becomes `<namespace>`, the resource group `<resource-group>` and every GUID `<id>`, and the text is cut at 1024 bytes.

### 3.5 Reasons

New reason names: `start_cap`, `starting_state`, `target_setup_failed`, `safety_stop`, `unexpected_hub`, `offer_disagrees`, `fill_failed`, `not_full`, `not_clean`, `after_unexpected`, `attempt_unanswered`. New transfer gap: `v2_admin_record`.

### 3.6 Namespace state

`observe` of `namespace_state.py` gains `wait_seconds`, 0 by default. When it is above 0, the list command repeats every 10 s until both totals match or the time is over. One record is written, of the last listing. The record's format does not change. Every record of B2 that expects a state uses 120. The `d01-c<n>-after` records use 0, because they look for a change.

### 3.7 Azure commands of the runner

| Purpose | Command |
|---|---|
| Create | `az rest --method put --url https://management.azure.com<namespace id>/eventhubs/<name>?api-version=2024-01-01 --body {"properties":{"partitionCount":<n>,"messageRetentionInDays":1}} --output json --only-show-errors` |
| Delete | the same URL with `--method delete` |

`az rest` is used for the attempt, because it sends one request, does not retry, and puts Azure's own error body in its error text (`azure/cli/core/util.py`, `send_raw_request`).

## 4. Requirements

### Pull request 1

- **A1. Definition.** WHEN D01 is loaded THEN it must equal 3.1, with one role and two measures. B08, E01 and F06 still need two roles and four measures.
- **A2. One call.** WHEN a D01 `action` stage runs THEN each repeat makes the one call of 3.2 on a fresh client, within a window of 120000 ms, and then waits 20 s for statistics as other V2 stages do.
- **A3. The real error.** WHEN the broker answers with an error for the topic or resource THEN the capture holds that error, and not the library's wrapper code -158. WHEN the reply does not hold exactly one result THEN the repeat gets the diagnostic `admin_result_count`.
- **A4. Offer.** WHEN the fifth repeat has ended THEN the client records `offer` as 3.3 states. WHEN the lines do not appear within 20 s, or that client fails, THEN `status` is `not_observed` and the four keys are null. No repeat, capture or exit code changes.
- **A5. Record.** WHEN the stage is a D01 `action` THEN the line of 3.3 is written once. WHEN the process is stopping or the record is too large THEN no line is written. No other item writes it. Client log lines of the offer client are never printed, because they hold the host name.
- **A6. Time.** The process limit is 840 s and the Job limit 900 s, the reader limits of the chart. The five repeats take at most 750 s (120, 20 and 10 s each) and the offer client at most 30 s, which leaves 60 s.
- **A7. Chart.** WHEN `scenario_id` is D01, the configuration is C0, C1 or C2, the stage is `action` and the role is `loadgen` THEN the chart renders the Job with the limits of A6 and no evidence mounts. Any other D01 stage, role or configuration fails. D03 still fails with `probe-v2 item mismatch`, because it has no Job.

### Pull request 2

- **B1. Selection.** WHEN `scenario` is `probe-batch-3`, `run_kind` is `smoke` and `items` is `D01`, `D03` or `D01,D03` THEN the selection is admitted. WHEN `run_kind` is `batch` THEN it is refused with `unsupported probe batch selection` and exit 2, in the batch job and in the stop job, before any Azure login. A05 and A06 stay refused.
- **B2. Order and state.** The run does D01 first and then D03. Before each configuration and each D03 cycle, `observe` must return `matched` for the totals below. WHEN it does not, after `wait_seconds` of 120, THEN that part and every later part are not attempted, with reason `starting_state`. WHEN creating `d01-partitions` is not `accepted` THEN C1 and every later part are not attempted, with reason `target_setup_failed`.

  | Label | Expected hubs and partitions |
  |---|---|
  | `d01-c0-before` | 3 and 68 |
  | `d01-c1-before` | 4 and 69 (the runner has created `d01-partitions` with 1 partition) |
  | `d01-c2-before`, `d01-end` | 3 and 68 |
  | `d03-r1-start`, `d03-r1-clean` | 3 and 68 |
  | `d03-r1-full` | 5 and 200 |
  | `d03-r1-after` | 6 and 201 when the attempt was `accepted`, otherwise 5 and 200 |

- **B3. D01 changes.** WHEN a configuration's Job has ended THEN the runner waits 60 s and takes `d01-c<n>-after`, with `wait_seconds` 0 and the totals of its `before` record. The wait gives a change time to appear in Azure's listing (R4). A change that appears later still makes the next `before` record, or `d01-end`, not match. `changed` says whether the list of hubs differs from `before`, and is null when either record is `incomplete`. A `mismatched` record is a finding here, not a failure.
- **B4. Agreement.** `listing_disagrees` is true when the listing does not match the answers: for C0, the hubs `d01-create-r<r>` that exist must be those of the repeats that `succeeded`; for C1, `d01-partitions` must have `1 + r` partitions for the highest `r` that `succeeded`, or 1 when none did; for C2 nothing may change. It is null when `changed` is null.
- **B5. D01 answer.** The answers, `permission_answer` and `security_finding` follow 3.4. WHEN `offer.status` is `not_observed` THEN `offered` is null and only the repeats count.
- **B6. D03 cycle.** A smoke runs one cycle: `start`; create `d03-r1-a` with 100 partitions and `d03-r1-b` with 32; `full`; one attempt to create `d03-r1-c` with 1 partition; a wait of 60 s; `after`; delete `c`, `b` and `a`; `clean`. The attempt is made once and never repeated. WHEN a fill attempt is not `accepted` THEN the reason is `fill_failed`; WHEN `full` is not `matched` THEN it is `not_full`. In both cases the attempt is not made, and the deletes and `clean` still run. One delete is made for each hub that the cycle tried to create, whatever that attempt's outcome was, in the order `c`, `b`, `a`. A failed delete is recorded and is not an error of its own: `clean`, or the next `before` record in D01, decides.
- **B7. D03 status.** A cycle is `complete` when `start`, `full`, `after` and `clean` are `matched` and the attempt is `accepted` or `refused`. A `no_answer` attempt gives `attempt_unanswered`, an `after` that is not `matched` gives `after_unexpected`, and a `clean` that is not `matched` gives `not_clean`. A cycle can have more than one reason. The script does not decide whether a refusal means the limit. The second plan does, from the text that the smoke shows.
- **B8. Archive.** WHEN D01 is selected THEN the archive holds `d01-outcome.json`, the seven `d01-` namespace records and `<job>/admin.json` of the three Jobs. WHEN D03 is selected THEN it holds `d03-outcome.json` and the four `d03-r1-` records. The list of names comes from the frozen phase. A missing file is a `monitoring_incomplete` gap. D01 has three units and no judge objects, and D03 has no unit.
- **B9. Clean-up.** Between parts, the runner deletes only hubs that the last listing holds, or that a D03 cycle tried to create, and whose name matches `^(d01-create-r[1-5]|d01-partitions|d03-r1-[abc])$`. WHEN a listing holds any other hub than those and the three of `infra/ephemeral/eventhubs.tf` THEN nothing more is created or deleted, and the reason is `unexpected_hub`. The run's destroy step removes the namespace in every case.
- **B10. Transfer.** WHEN the frozen job record is a D01 `action` stage THEN `probe_v2.py` requires exactly one valid admin line between the registration and capture lines, checks its identity against the frozen record and the pod, and writes it to `<job>/admin.json`. Otherwise it writes the gap `v2_admin_record`, and the transfer fails.
- **B11. Limits.** Each Azure command stops after 60 s. A part starts only when enough of the 14400 s batch time is left: 4560 s for D01 and 1140 s for a D03 cycle (worst cases, by arithmetic from B2, B6 and the Job limits). Otherwise its reason is `start_cap`. WHEN a pod cannot be confirmed as gone THEN `safety_stop` stops every later part.
- **B12. Private error text.** The error stream of each `az rest` command goes to a private file of at most 65536 bytes and is never printed, because the command line holds the subscription ID.
- **B13. Exit.** The step exits 0 only when each selected item's outcome is `complete` and `security_finding` is false. The kind of answer does not change the exit code. The outcome file of each selected item is written on every path after the selection is accepted, so that the candidate upload always has a file.
- **B14. Other batches.** `probe-batch-2` keeps its selections, jobs, reports and exit codes.

D01 is `complete` when no configuration is `not_attempted` or `incomplete`, every `after` record has a listing, and `d01-end` is `matched`. Otherwise it holds the reason of each part that failed, and `not_clean` for `d01-end`.

### Standing fixture rule (both pull requests)

When an existing test's fixture is rejected by a new check, the implementer does exactly one of:
- (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises;
- (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce.

This never permits removing a case, loosening an assertion or changing a check. The implementation notes list each change with the check that forces it. The cold review and Codex review check each one. Model: [#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567), point 2.

Known cases: `test_batch_3_items_need_their_own_limit` renders D01 C0 `action` and expects `item mismatch`, so D01 moves to the new positive cases and D03 stays. `test_probe_batch_3_refuses_every_selection_without_configurations` keeps its 12 cases except D01, D03 and `D01,D03` with `smoke`, which move to the admitted test. `test_connection_record_is_required_ordered_and_closed` transfers a D01 `action` with no admin line, which B10 refuses, so that case gets one valid admin line and keeps both assertions. The same three selections move in the lists of `test_v2_stop_rejects_case_variants_and_invalid_selection_before_private_or_azure_work` and `test_capture_validation_and_actual_stop_prerequisites`.

## 5. Invariants and safety rules

- No Terraform file changes, so no role, identity, network, private endpoint or public access setting changes.
- Terraform stays the way this project creates topics (ADR-002). The hubs that the runner creates are test objects of D01 and D03. They exist only during the run, and no worker sends to them.
- `document-events`, `document-state` and `document-events-dlq` are never changed or deleted by the runner.
- Only the workflow reaches Azure. No agent session holds credentials (AGENTS.md hard safety rules 2 and 3).
- The outcome files, `admin.json` and the output of the runner's `az rest` commands hold no namespace name, resource group, subscription ID or tenant ID (3.4, A5, B12). Other public output already holds the first two today, such as the Terraform plan in the job log. This plan does not change that.
- No expected outcome or verdict is written.

## 6. Test map

The mock cluster is the client library's own. `tests/fixtures/ProbeV2MockCluster.cs` gains a method that calls `rd_kafka_mock_set_controller_id`. The mock offers none of the three admin calls.

| Req. | Test (file) | Inputs | Expected | Must reject |
|---|---|---|---|---|
| A1 | `Given_D01_When_Loaded_Then_RowsAreExact` (`ProbeV2DefinitionTests`) | the file of 3.1; then one change each: `window_ms: 330000`, `topic: document-state` in C0, a second role, a third measure, no C2 | loads with 3 configurations; each change is an error | a reader that skips the role and measure checks for D01; one that drops the two-role check for F06 |
| A2 | `Given_Configuration_When_CallIsBuilt_Then_RequestIsExact` (new `ProbeV2AdminCallsTests`) | C0, C1 and C2, repeats 1 and 5, with a recording admin client | `d01-create-r1` and `-r5` with 1 partition and factor 1; `d01-partitions` to 2 and 6; `document-events`; 60000 ms each | a call with the default factor -1; one topic name for all repeats |
| A3 | `Given_MockBrokerWithoutAdminCalls_When_Called_Then_ErrorIsUnsupported` | mock with controller 1; the three calls | `error`, code -165, origin `local`, three times | a client that turns every failure into one code |
| A3 | `Given_MockBrokerWithoutController_When_Called_Then_ErrorIsTimeout` | mock with no controller, request timeout 2 s by injection | code -185, origin `local` | a classifier that calls a timeout unsupported |
| A3 | `Given_TopicError_When_Captured_Then_InnerErrorIsKept` | `CreateTopicsException`, `CreatePartitionsException` and `DescribeConfigsException` with one result of code 29; the first with 0 and with 2 results | code 29, origin `broker`, three times; `admin_result_count` twice | a catch of the base exception, which records -158 |
| A4 | `Given_MockBroker_When_OfferIsRead_Then_KeysMatch` | the mock; an unreachable address under a test clock at 19999 and 20000 ms | `observed`, `metadata` present, the other three null; `not_observed` from 20000 ms with four nulls | a reader that reports a missing key as offered; one that reports `observed` with no Metadata line |
| A4 | `Given_LogLines_When_Parsed_Then_VersionsAreRead` | `ApiKey CreateTopics (19) Versions 0..4` and `ApiKey Metadata (3) Versions 0..9`; the text `Feature X: CreateTopics (0..32767) supported by broker` | 0 and 4; 0 and 9; ignored | a match on the name alone |
| A5 | `Given_Item_When_WorkerRuns_Then_OnlyD01WritesOneAdminLine` | D01 `action`; a B08 run through the fake sessions; D01 with 65 entries, a value of 257 characters and a sensitive entry; a stopping token | one line in order; none; 64 entries, 256 characters, null, `truncated` true; none | a line for every item; a sensitive value in the record |
| A5 | same class | the offer client's log with the host name | the host name is in no output | printing the debug log |
| A6, A7 | `test_d01_action_renders_with_reader_limits` (`test_probe_v2_chart.py`) | C0, C1, C2; then C3, stage `read`, stage `judge`, role `probe` | `activeDeadlineSeconds` 900, `ProbeV2__ProcessLifetimeSeconds` 840, no evidence volume; four failures | the producer limits of 1980 and 1920; a chart that accepts C3 |
| B1 | `test_d01_d03_smoke_is_admitted_and_batch_refused` (`test_phase.py`) | three selections with both run kinds, through `validate-batch` and `prepare-stop`; `A05` | exit 0 for `smoke`; exit 2 for `batch` and `A05`, with no directory made | an admission that ignores the run kind; a stop job that refuses the smoke and leaves the cluster on |
| B2, B3 | `test_d01_runs_in_order_and_records_state` (`test_namespace_batch.py`) with a fake phase and fake Azure | unchanged namespace; `d01-c1-before` stuck at 3 and 68; a refused `d01-partitions`; `d01-end` at 4 and 69 | labels and totals of B2 in order; C1, C2 and D03 not attempted with `starting_state`, and the same with `target_setup_failed`; D01 incomplete with `not_clean` and D03 not attempted | a run that goes on from a wrong state |
| B2, 3.4 | `test_setup_and_delete_causes_are_recorded` | `d01-partitions` refused with `Forbidden({"error":{"code":"X","message":"m"}})`; a delete refused the same way; a time limit | `setup` `refused` with `X` and `m`; the same in `deletes`; `no_answer` with nulls | an outcome that holds only `target_setup_failed` |
| 3.4 | `test_skipped_parts_have_fixed_values` | D01 stopped at `d01-c0-before`; first fill refused; `D01`, `D03` and `D01,D03` selected | the values of "Parts that were skipped", key by key; second fill `not_made`; one, one and two files in each directory | a missing key; a file for an unselected item |
| B3, B6 | `test_after_listing_waits` | a fake clock and command log | 60 s between the end of each Job, or the attempt, and its `after` listing | a listing taken at once |
| B4 | `test_listing_must_agree_with_answers` | C0 success for `r` 2 only with that hub listed, with none, and with `r3` listed; C1 success for `r` 1 to 3 with 4 and with 3 partitions; C2 error with a new hub; an `incomplete` listing | false, true, true; false, true; true; null | a check of totals only, which accepts `r3` for `r2` |
| B5 | `test_answer_tables` | codes 0, -165, 35, 29, 31, -185, -195, 42 and a diagnostic; offers true, false and null; five repeats equal, or one different | the tables of 3.4; five -185 with offer false give `not_supported`, with true or null `no_answer`; five -165 with offer true give `mixed` | a rule that calls every -185 unsupported; one that calls code 31 `other_error` |
| B5 | `test_permission_answer_order` | (`not_supported` x3); (`not_allowed`, `no_answer`, `not_supported`); (`other_error`, `not_supported` x2); (`incomplete`, `not_allowed`, `not_supported`); (`succeeded` for C2 only) | `not_needed`; `matters`; `unclear`; `incomplete`; `not_needed` with `security_finding` false | an order that hides `not_allowed` behind `unclear` |
| B6, B7 | `test_d03_cycle` | refused with a `Forbidden({"error":{"code":"X","message":"m"}})` text; accepted; time limit; second fill refused; `full` at 199; refused with `after` at 6 and 201; `clean` stuck | `complete`; `complete` with `after` 6 and 201; `attempt_unanswered`; `fill_failed`; `not_full`, both with no attempt but with deletes of the hubs that were tried; `after_unexpected`; `not_clean` | an attempt made below 200 partitions; a second try after a refusal |
| B6 | `test_refusal_text_forms` | body with `error`; a JSON body without it; a body that is not JSON; no parentheses; 429 `Too Many Requests({...})` | code and message; nulls twice; `no_answer`; `refused` with that `status_text` | a parser that reads a login failure as a refusal |
| B8 | `test_batch_3_namespace_records_are_archived` (`test_archive_inventory_integration.py`), and rows in `test_archive_config.py` and `test_archive_nonledger.py` | `D01,D03` with all files; without `d03-r1-full`; with an extra file; `D03` alone | 11 D01 and 5 D03 names, 3 units, no judge object; one gap; the extra file ignored; no units | an archive that lists the directory and so cannot miss a file |
| B9 | `test_only_test_hubs_are_deleted` | a listing with `d01-create-r1`; one with `other`; `document-events` missing | one delete; no command after it and `unexpected_hub`, twice | a delete of everything that is not in the baseline |
| B10 | `test_admin_record_is_required_ordered_and_closed` (`test_probe_v2.py`) | one valid line; none; two; after the capture; an unknown key; a wrong pod UID; four repeats; B08 with none | `admin.json` for the first; `v2_admin_record` for six; B08 transfers | a transfer that accepts a missing line |
| B11 | `test_parts_start_only_with_time_left` | 4559, 4560, 1139 and 1140 s left | `start_cap`, start, `start_cap`, start | an off-by-one start |
| B12, 3.4 | `test_no_private_name_is_published` | error texts and command lines that hold the namespace, group and a GUID; 1025 bytes | none of the three in any output or public file; 1024 bytes | printing the command, as `Phase.run` does |
| B13 | `test_exit_and_outcome_files` | complete with `not_allowed`; `security_finding`; `incomplete`; an exception in the middle | 0; 1; 1; 1, and both files exist in both directories each time for `D01,D03` | an exit code that depends on the answer |
| B14 | every existing `probe-batch-2` test | unchanged | unchanged | any change to batch 2 |
| 3.6 | `test_observe_waits_for_the_expected_state` (`test_namespace_state.py`) | match on the third list; never; `wait_seconds` 0 | one `matched` record after 20 s; one `mismatched` after 120 s; one command | a record for each try |

## 7. Acceptance commands and the Azure run

Run on Linux from the repository root, with the pinned tools of `infra/scripts/lifecycle/install-tools.sh` on `PATH`.

- **C-1** (both): `python3 -m unittest discover -s infra/scripts/phase/tests -p 'test_*.py'`. Evidence: `OK`.
- **C-2** (both): `PARCHWELL_TOOLS_DIRECTORY=<tools directory> bash infra/scripts/lifecycle/check-offline.sh`, with the tools installed there by `install-tools.sh <tools directory> ci` under CPython 3.12. Evidence: exit 0. It includes the chart tests.
- **C-3** (1): `./scripts/verify-dotnet.sh`. Evidence: exit 0.
- **C-4** (1): on the committed head with full git history, `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py renew --head <head> --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json --basis <text>`, a commit, then `c5_runtime.py check --base <merge base> --head <head> --qualification <the same file>`. Evidence: `status` is not `rejected`.
- **C-5** (2): `PARCHWELL_SCENARIO=probe-batch-3 PARCHWELL_RUN_KIND=<kind> PARCHWELL_BATCH_ITEMS=D01,D03 python3 infra/scripts/phase/phase.py validate-batch`. Evidence: exit 0 for `smoke` and exit 2 for `batch`.
- **C-6** (both): `npm run check:docs`, with each warning fixed or explained.

**The Azure run.** After pull request 2 has merged, the control session dispatches the workflow `Scenario` (`.github/workflows/scenario.yml`) on `main` with exactly: `scenario=probe-batch-3`, `run_kind=smoke`, `items=D01,D03`, and the three boolean inputs false.
- **Cap: 2 runs.** The second is allowed only when the first ended without two `complete` outcomes and its cause is either a failure outside this code or fixed by a merged pull request. Exhaustion action: `record the gap and continue`. The control session then records what is missing on #1104, and the second plan starts from it.
- **Time:** 20 to 61 minutes, an estimate of 2026-12-30. The low end is the [proposal's](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1099#issuecomment-8188110765). The high end is for 15 calls that all time out: 20 minutes of calls and statistics (15 x 80 s), 3 of waits, and the proposal's upper figures of 18 for setup and 20 for D03.
- **Evidence:** both outcome files `complete`, the archive without gaps, and the destroy and stop steps successful.
- **What happens next:**

| Result | Next |
|---|---|
| `permission_answer` `not_needed` | The second plan has three D01 configurations and no grant |
| `matters` | The second plan adds the Data Owner switch and three configurations for `probe` |
| `unclear` | The second plan asks Hari, with the evidence. The grant is not assumed |
| `security_finding` true | The control session hands off to Hari before any plan |

Repeat timeline, in seconds, from the limits of A6 and B2 (limits, not measurements):

| Part | Timeline |
|---|---|
| D01, one repeat | construct and call 0 to 120 (the call itself at most 60), statistics 20, cleanup 10 |
| D01, one configuration | `before` up to 180; five repeats up to 750; offer up to 30; collection up to 120; wait 60; `after` up to 60 |
| D03, one cycle | `start` up to 180; two creates up to 120; `full` up to 180; attempt up to 60; wait 60; `after` up to 180; three deletes up to 180; `clean` up to 180 |

No verifier completion or counting rule applies, because no message is sent.

**Tried on the base commit, 2026-12-30.**
- C-1 in part, with helm 4.3.1: `test_probe_v2`, `test_phase`, `test_workflow`, `test_archive_config`, `test_archive_nonledger`, `test_namespace_state`, `test_archive_inventory_integration` and `test_archive_v2_candidate_projection` pass.
- C-2 was traced. `test_probe_v2_chart.py` alone renders its cases and then stops, because `kubeconform` is not installed here.
- C-3 in part: `tests/Parchwell.LoadGen.Tests` builds. The rest was traced.
- C-4 was traced. `src/Parchwell.Scenarios` and the shared mock fixture are shared inputs and not targets, and neither is in `NON_RENEWABLE` (`c5_runtime.py` line 387).
- C-5: exit 2 for both kinds, as expected before the change.
- **The admin calls, in a scratch project with Confluent.Kafka 2.16.0 and the repository's mock fixture.** With no controller set, all three calls failed after the request timeout with -185, "Failed while waiting for controller". With the controller set, all three failed at once with -165. A client with `debug=feature` logged the mock's offered calls, and none of the three was among them. A `CreateTopicsException` whose one result has code 29 has the outer code -158.

## 8. Deferred work

| Item | On the verdict path | Why it may wait | Who and when | Done when |
|---|---|---|---|---|
| Second plan: both `expected.yaml` files, the `batch` run kind with five D03 cycles, the dispatch and its cap, both verdicts | Yes | The rules need the error texts that the smoke shows, and Hari approves each expected outcome before the dispatch | A `plan-pr` session on #1104, started by the control session after the smoke | Hari's approval of that plan |
| The Terraform switch for Data Owner and the three `probe` configurations | Only if `permission_answer` is `matters` | Decision 8188989593 point 4 makes the grant conditional | The second plan's sessions | A switch that defaults to false, with a Terraform test for both values |
| The conditional check: one-partition topics until the first error, 133 topics or 30 minutes | Only if CreateTopics works for an identity the second plan uses | It runs only in that case (docs/blueprint.md line 680) | The second plan's sessions | The result names the limit that ended it |
| A passing C5 mutation run on `main` | Yes, for the first verdict | Accepted only on `main` after the merge (docs/agents/factory-scenarios.md "Evidence pack"). No target source changes here | The control session, before the first verdict pull request | `break_passed` true at or after the merge of pull request 1 |

## 9. Deployment assumptions

No offline test covers these. Each fails visibly, and the smoke itself is the test: on a fresh connection, idle. Question 2 asks Hari to accept them by name until then.

- **R1. The workflow's identity can create and delete event hubs with `az rest`, and a refusal has the text form of 3.4.**
  - Read: `GET /repos/{owner}/{repo}/actions/jobs/162807773467/logs`, job `probe` of Scenario run [52611712237](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/52611712237), 2026-12-29, `success`, the newest completed run. The runner had Azure CLI 2.94.1, and Terraform created and destroyed event hubs with the same identity.
  - Read: the CLI source at tag `azure-cli-2.94.1`. A failed request raises an error made of the HTTP reason phrase and the body in parentheses.
  - Not shown by any record: this command for an event hub, or the text of a refused partition count.
- **R2. Event Hubs answers the client's version request, so that `offer` is observed.** The client sends that request before it authenticates (`rdkafka_broker.c` lines 2782 to 2795). No record shows the reply, because no run has used the `debug` setting for it. Without it `offered` is null, and a timeout stays `no_answer`.
- **R3. Azure frees the partitions of a deleted event hub within 120 s.** No record shows the time. If it takes longer, the run stops with `starting_state` or `not_clean`.
- **R4. A change to the namespace appears in Azure's listing within 60 s.** No record shows the delay. A later change after C0 or C1 stops the run at the next record. For C0 or C1 the result could be wrong only if a call also got no answer and the change stayed hidden until after that next record.

The risk that the identity cannot list event hubs was accepted as D1 in [approval 8199536733](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1102#issuecomment-8199536733) until this smoke.

## 9a. Plan-check questions

(a) **Effort that scales.** The Azure run is capped at 2, with its exhaustion action in section 7. Every list and loop is fixed. The C5 mutation run of section 8 has a size known only at runtime, and docs/agents/session-rules.md rule 11 governs it.

(b) **Stricter or broader than the authority.**
- Narrower: this plan does not reach the issue's whole outcome. Section 1 says which criteria wait and why.
- Stricter: `run_kind=batch` is refused, so that no scientific run can start before the expected outcomes are approved.
- Different from the [proposal](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1099#issuecomment-8188110765), whose text is not adopted beyond its table "Order and split": it wanted a verifier check for both items (question 3).
- Added: `offer` and `listing_disagrees`. Criterion 2 needs the first, and criterion 1 needs the second.
- Added: the smoke repeats the whole D03 cycle once and all three D01 configurations five times, so that the second plan can rely on the same code.

(c) **Tests that depend on something not on `main` or in the pull request.** The fake Azure replies follow the CLI source and are R1. The mock cluster is part of the pinned client library.

(d) **Routes.** At the base commit:

| Route | Evidence that it accepts the change |
|---|---|
| `phase.py` admission, lines 166 to 172 | B1 changes it |
| Frozen selection, `probe_v2.py` symbol `ProbeV2.batch_3_selection`, called from `phase.py` lines 1578 and 1617 | It refuses an item with no configurations. B1 changes it for D01 and D03 |
| Azure CLI wrapper, `scripts/azure-cli-session/az` | It passes `az rest` through and keeps its exit code and error text |
| Batch and stop jobs of `scenario.yml`, lines 835 and 1059 | They name `probe-batch-3` and the six selections. `validate-batch` and `prepare-stop` (`phase.py` line 611) refuse `batch` |
| Candidate upload, `scenario.yml` lines 985 to 994 | It fails when the directory is empty. B13 always writes a file |
| `phase.py` report, lines 1945 to 1965 | It reads `modes`, `not_selected` and `candidates` of the status. D01 adds only Job records, and D03 adds none |
| Archive, `archive.py` lines 964 to 974 and 995 to 1015, `archive_nonledger.py` lines 14 to 17 and 184 to 197 | They refuse an item with no configurations and expect a judge for each. B8 changes both. `check_v2_actor_logs` keeps an unknown line as text, so the admin line passes |
| Chart, `_probe-v2.tpl` lines 10 to 38 and `values.schema.json` | A7 changes them |
| `check-loadgen-host.sh`, which runs `test_loadgen_host.py` | It asserts 49 V2 cases (line 99). The D01 cases stay out of `positive_cases()` |
| Mutation qualification in `.NET verification` | C-4 |
| Test gates in `.NET verification` | The moved cases and the changed file under `tests/fixtures/` may send a pull request to Hari, who merges both in any case |
| Build-file gate | The `Content` line in `Parchwell.LoadGen.csproj` and the `EmbeddedResource` line in `Parchwell.Scenarios.Tests.csproj` need Hari's review |
| `destroy-ephemeral` | `infra/ephemeral/providers.tf` lets a resource group go with resources in it, and the namespace is deleted with its hubs |

(e) **Where each check's inputs come from.**

| Check | Inputs and sources |
|---|---|
| Definition (A1) | The file is judged. The rows are constants of the reader |
| Selection (B1) | The dispatch inputs are judged. The tables are constants |
| Admin line (B10) | The line is judged. Identity comes from the frozen record and the pod read from Kubernetes |
| Starting state, fullness and clean state (B2, B6, B7) | The listing is judged. The totals are constants, except `after`, which follows the attempt's outcome from the command and not from the listing |
| Answers (B5) | The capture is judged. The codes are constants. `offered` comes from the admin line, a second observation by another client |
| Agreement (B4) | The listing is judged against the capture, which has another source |
| Refusal (3.4) | The command's exit code and error text are judged. The form is a constant |
| Deletable names (B9) | The listing is judged. The pattern is a constant |
| Archive names (B8) | The artifact directory is judged. The names come from the frozen phase |

(f) **Rules moved out of a startup file.** none

## 10. Sources

Read on 2026-12-30 with `curl`, unless noted.
- librdkafka v2.16.0: [`rdkafka_request.c`](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_request.c) lines 3304 to 3318 (the offered calls are logged), 5170 to 5222, 5475 to 5482 and 5767 to 5773 (a call that is not offered is not sent); [`rdkafka_admin.c`](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_admin.c) lines 1127 to 1260 (the controller is looked up before the request is built); [`rdkafka_broker.c`](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_broker.c) lines 2782 to 2800 (versions before authentication).
- Confluent.Kafka v2.16.0: [`AdminClient.cs`](https://github.com/confluentinc/confluent-kafka-dotnet/blob/v2.16.0/src/Confluent.Kafka/AdminClient.cs) lines 735 to 870; [`TopicSpecification.cs`](https://github.com/confluentinc/confluent-kafka-dotnet/blob/v2.16.0/src/Confluent.Kafka/Admin/TopicSpecification.cs) line 56; [`ErrorCode.cs`](https://github.com/confluentinc/confluent-kafka-dotnet/blob/v2.16.0/src/Confluent.Kafka/ErrorCode.cs).
- Microsoft, azure-docs at `47d6a8b23699a34e1099a55a192a0595100989f9`: [`apache-kafka-configurations.md`](https://github.com/MicrosoftDocs/azure-docs/blob/47d6a8b23699a34e1099a55a192a0595100989f9/articles/event-hubs/apache-kafka-configurations.md) line 150 (the AdminClient is not available for topic management); [`dynamically-add-partitions.md`](https://github.com/MicrosoftDocs/azure-docs/blob/47d6a8b23699a34e1099a55a192a0595100989f9/articles/event-hubs/dynamically-add-partitions.md) lines 14 and 57 (partitions can be added in Premium, with `AlterTopics`); [`event-hubs-tier-limits.md`](https://github.com/MicrosoftDocs/azure-docs/blob/47d6a8b23699a34e1099a55a192a0595100989f9/articles/event-hubs/includes/event-hubs-tier-limits.md) lines 29 and 31 (100 partitions for each hub, 200 and 100 hubs for each PU).
- [Event Hubs REST API, Create Or Update, 2024-01-01](https://learn.microsoft.com/en-us/rest/api/eventhub/event-hubs/create-or-update?view=rest-eventhub-2024-01-01): the URL and the two properties. Its text says 1 to 32 partitions, but the tier limits allow 100 in Premium. The first fill of B6 tests that.
- Azure CLI at `azure-cli-2.94.1`: [`util.py`](https://github.com/Azure/azure-cli/blob/azure-cli-2.94.1/src/azure-cli-core/azure/cli/core/util.py), `send_raw_request`.

## 11. Reading list

```reading-list
base 902fa3eb5e2eb94b18f55feeb0bb46db940c1989
change scenarios/D01/scenario.yaml
change src/Parchwell.Scenarios/Loading/ProbeV2DefinitionReader.cs
change src/Parchwell.LoadGen/Parchwell.LoadGen.csproj
change src/Parchwell.LoadGen/SingleActionV2/ProbeV2Stage.cs
change src/Parchwell.LoadGen/SingleActionV2/ProbeV2Worker.cs
change src/Parchwell.LoadGen/SingleActionV2/ProbeV2SessionFactory.cs
change src/Parchwell.LoadGen/SingleActionV2/ProbeV2Inputs.cs
change src/Parchwell.LoadGen/SingleActionV2/ProbeV2Capture.cs
change src/Parchwell.LoadGen/SingleActionV2/ProbeV2AdminCalls.cs
change charts/parchwell/templates/_probe-v2.tpl
change charts/parchwell/values.schema.json
change charts/parchwell/tests/test_probe_v2_chart.py
change tests/fixtures/ProbeV2MockCluster.cs
change tests/Parchwell.Scenarios.Tests/ProbeV2DefinitionTests.cs
change tests/Parchwell.LoadGen.Tests/SingleActionV2/ProbeV2AdminCallsTests.cs
change tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json
change infra/scripts/phase/namespace_batch.py
change infra/scripts/phase/probe_v2.py
change infra/scripts/phase/phase.py
change infra/scripts/phase/namespace_state.py
change infra/scripts/phase/archive.py
change infra/scripts/phase/archive_nonledger.py
change infra/scripts/phase/tests/test_namespace_batch.py
change infra/scripts/phase/tests/test_probe_v2.py
change infra/scripts/phase/tests/test_phase.py
change infra/scripts/phase/tests/test_workflow.py
change infra/scripts/phase/tests/test_namespace_state.py
change infra/scripts/phase/tests/test_archive_config.py
change infra/scripts/phase/tests/test_archive_nonledger.py
change infra/scripts/phase/tests/test_archive_inventory_integration.py
change docs/operations/scenario-contract.md
change docs/operations/single-action-contract.md
change docs/operations/loadgen-contract.md
change docs/operations/chart-contract.md
change docs/operations/probe-v2-smoke-contract.md
change docs/operations/archive-smoke.md
change tests/Parchwell.Scenarios.Tests/Parchwell.Scenarios.Tests.csproj
section src/Parchwell.Scenarios/Loading/ProbeV2DefinitionReader.cs lines 1-120
section src/Parchwell.LoadGen/Parchwell.LoadGen.csproj lines 9-51
section src/Parchwell.LoadGen/SingleActionV2/ProbeV2Stage.cs lines 1-51
section src/Parchwell.LoadGen/SingleActionV2/ProbeV2Worker.cs lines 1-175
section src/Parchwell.LoadGen/SingleActionV2/ProbeV2SessionFactory.cs lines 20-105
section src/Parchwell.LoadGen/SingleActionV2/ProbeV2Inputs.cs lines 1-45
section src/Parchwell.LoadGen/SingleActionV2/ProbeV2Capture.cs lines 44-125
section src/Parchwell.LoadGen/SingleActionV2/ProbeV2Options.cs lines 80-120
section src/Parchwell.LoadGen/SingleActionV2/ProbeV2Host.cs lines 90-165
section src/Parchwell.LoadGen/SingleActionV2/ProbeV2ConnectionCheck.cs lines 1-70
section charts/parchwell/templates/_probe-v2.tpl lines 1-125
section charts/parchwell/values.schema.json lines 1200-1275
section charts/parchwell/tests/test_probe_v2_chart.py lines 205-240
section charts/parchwell/tests/test_loadgen_host.py lines 90-105
section tests/fixtures/ProbeV2MockCluster.cs lines 1-75
section tests/Parchwell.Scenarios.Tests/ProbeV2DefinitionTests.cs lines 1-60
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py lines 385-390
section infra/scripts/phase/namespace_state.py lines 1-83
section infra/scripts/phase/probe_v2.py lines 12-45
section infra/scripts/phase/probe_v2.py symbol stages
section infra/scripts/phase/probe_v2.py symbol connection_record
section infra/scripts/phase/probe_v2.py symbol ProbeV2.batch_3_selection
section infra/scripts/phase/probe_v2.py symbol ProbeV2.values
section infra/scripts/phase/probe_v2.py symbol ProbeV2.transfer
section infra/scripts/phase/probe_v2.py symbol ProbeV2.run_stage
section infra/scripts/phase/probe_v2.py symbol ProbeV2.run_batch
section infra/scripts/phase/phase.py lines 73-79
section infra/scripts/phase/phase.py lines 142-180
section infra/scripts/phase/phase.py lines 413-430
section infra/scripts/phase/phase.py lines 611-622
section infra/scripts/phase/phase.py lines 1571-1630
section infra/scripts/phase/phase.py lines 1940-1970
section infra/scripts/phase/archive.py lines 962-1020
section infra/scripts/phase/archive.py lines 1475-1502
section infra/scripts/phase/archive.py symbol check_v2_actor_logs
section infra/scripts/phase/archive.py lines 2595-2645
section infra/scripts/phase/archive_nonledger.py lines 1-20
section infra/scripts/phase/archive_nonledger.py lines 45-200
section infra/scripts/phase/tests/test_phase.py lines 1159-1200
section infra/scripts/phase/tests/test_phase.py lines 2317-2375
section infra/scripts/phase/tests/test_workflow.py lines 811-860
section infra/scripts/phase/tests/test_workflow.py lines 917-945
section infra/scripts/lifecycle/command.py lines 45-90
section .github/workflows/scenario.yml lines 834-870
section .github/workflows/scenario.yml lines 975-1062
section infra/ephemeral/eventhubs.tf lines 1-64
section infra/ephemeral/identity.tf lines 1-50
section infra/ephemeral/outputs.tf lines 24-50
section infra/ephemeral/providers.tf lines 1-12
section docs/adr/ADR-002.md lines 1-17
section docs/adr/ADR-003.md lines 1-23
section tests/Parchwell.Scenarios.Tests/Parchwell.Scenarios.Tests.csproj lines 10-30
section scripts/azure-cli-session/az lines 376-420
section docs/agents/session-rules.md heading Rules
section docs/blueprint.md lines 465-468
section docs/blueprint.md lines 672-681
section docs/operations/scenario-contract.md lines 105-112
section docs/operations/single-action-contract.md heading Connection record and namespace state
section docs/operations/probe-v2-smoke-contract.md heading Dispatch and lifecycle
section docs/operations/archive-smoke.md lines 88-96
section docs/agents/factory-planning.md heading Item lifecycle step 1: Plan and plan check
section docs/agents/factory-control.md heading Plan approval
section docs/agents/factory.md heading Item lifecycle
section docs/agents/factory-scenarios.md heading Evidence pack
section AGENTS.md heading Hard safety rules
section README.md lines 45-55
section infra/scripts/lifecycle/check-offline.sh lines 80-95
section infra/scripts/lifecycle/install-tools.sh lines 1-30
section infra/scripts/phase/h02_lag_compare.py lines 1-30
section scripts/decision-log.py lines 1-30
```

## 12. Open questions for Hari

**Q1. Do you approve the smoke of section 7, with a cap of 2 runs?** Recommended: yes. It adds no permission. This part of the approval needs your thumbs-up.

**Q2. Do you accept R1, R2, R3 and R4 of section 9 by name until the smoke tests them?** Recommended: yes. The first three end the run or leave an answer empty. R4 could hide a very late change, but only behind a call that got no answer, and the smoke publishes no result.

**Q3. May D01 and D03 be judged by a script on the runner, with no verifier Job and no `scenario.yaml` for D03?** Recommended: yes. H02's comparison is a script of the same kind (`infra/scripts/phase/h02_lag_compare.py`). D03 is a set of Azure calls with no Kafka client, so the scenario format has nothing to describe. The other choice is new verifier code for both items, which touches the judge of every V2 item and costs a mutation measurement if a target file changes.

## 13. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract of section 3, a requirement of section 4 or the scope of section 2, when `renew` refuses a file, or when a test of `probe-batch-2` needs a different expected value.
