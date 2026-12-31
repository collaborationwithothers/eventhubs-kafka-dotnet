Revision: 2

Changes since revision 1 (`4aaf86accfb4da6e0c5695fff32a6365309c6743`), for its [plan check](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1104#issuecomment-8264323997):
- Finding 1: `test_probe_selections.py` joins pull request 2, with its new values.
- Finding 2: the D01 client reports replace the namespace name. A05 and A06 reports do not change.
- Finding 3: no capture limit ends the limit check, and section 7.1 traces the error text and the admin record.
- Finding 4: `limit_check.status` has an order, and the archive gap of a check that does not apply is expected.
- Finding 5: the D01 expected outcome names the scope of each role. Its SHA-256 changed.
- Finding 6: one description in `infra/ephemeral/variables.tf` joins pull request 2.
- P2-1 and the two non-blocking findings are applied. Findings 7 and 8 are Q1 to Q5.
- Findings 1 to 6 change the scope, a contract or a scientific text, so this revision gets a new check.

# Plan: run and judge the D01 and D03 batch (d01-d03-batch)

This plan takes D01 (Kafka admin calls) and D03 (200 partitions for each processing unit) from their successful smokes to one Azure batch run. Two pull requests add the topic limit check, five D03 cycles, both expected outcomes and the admission of the batch. The two verdict pull requests follow in a plan of their own, because their text depends on the run.

**Read this first.**
- **The smokes answered the permission question.** Without Azure Event Hubs Data Owner, CreateTopics and CreatePartitions fail. With it, both work. So the limit check that docs/blueprint.md asks for must run.
- **The proposed D01 verdict rule gives `contradicted`** when either call works, because Microsoft's configuration page lists topic management with the Kafka AdminClient as not available. The proposed D03 rule gives `confirmed` when Azure refuses partition 201 in all five cycles.
- **The rules were written after the smokes were seen.** Both `expected.yaml` files say so. The smokes are not published.
- **No pull request here changes a verifier mutation input,** so the merge hold for A05 does not apply (2.4).

Base commit: `main` at `6dbb2e043c4d4ee3c0ff0279a7c0a3ba0cf8f809`. Every repository citation is read at that commit. Plan branch: `claude/1104-plan`. "Owner plan" means `items/1104/plan-d01-owner-smoke.md` at `cac43b8e035a703bdc8bd0a923dbbea06d9ac0fb`.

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

| Criterion | Where this plan meets it |
|---|---|
| 1 | The outcome file of D01, as today; B3 |
| 2, 3 | `recorded_only` and `limits` of 3.3. The verdict plan writes the published text |
| 4 | L1 to L6, B5, B6 |
| 5 | B4, 3.4 |
| 6 | The state records before every part: B3, B4, B5 |
| 7 | [Approval 8259114367](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1104#issuecomment-8259114367) point 2 changed the first condition to "only if the smoke showed that it matters or could not tell". The [owner smoke](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/53019399220) then showed that it matters. That approval covers D01 smokes, so Q2 asks for the grant in the batch. B2 |
| 8 | Section 5 |
| 9 | Section 7 and Q2 |
| 10 | 3.3, 3.4 and Q1. The verdicts are deferred (section 8) |

Authority, in creation order (`python3 scripts/decision-log.py --issue 1104 --issue 1099`, 2026-12-31, exit 0):
- The issue body of #1104, split entry 3 of #1099. Hari approved that item plan with `ready-for-agent`. The predecessors (#1122, #1126, #1130) have merged.
- [Approval 8234386497](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1104#issuecomment-8234386497). Point 3: a script on the runner judges both items, with no verifier Job and no `scenario.yaml` for D03. Point 6 adopts [8188989593](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1099#issuecomment-8188989593) (its point 5 sets the three limits of the check), [8189109726](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1099#issuecomment-8189109726) and [8189140610](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1099#issuecomment-8189140610).
- [Approval 8259114367](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1104#issuecomment-8259114367) of the owner plan. Row 1 of the result table in its section 7 applies: "Six D01 configurations, whatever CreatePartitions gave, and the conditional check under `probe` within its three limits". Its section 8 hands four items to this plan.
- [8259141305](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1104#issuecomment-8259141305) is a duplicate without a thumbs-up. This plan does not use it.
- Decisions 8245182038, 8245743374 and 8250016394 cover review rounds of merged pull requests. 8250016643 funded two smokes, both used. 8259117882 repeats the role answer.

Approval route. Reserved to Hari (docs/agents/factory-control.md "Plan approval", items 2, 4 and 9). The approval needs his thumbs-up, because it names an Azure run.

### 1.1 What the smokes showed

Read on 2026-12-31 from the artifacts, each ZIP equal to the SHA-256 that GitHub lists.

| Run | Artifacts read | Result |
|---|---|---|
| [53019399220](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/53019399220), D01 | 18354219173, 18353824848, 18355816311 | `complete`, `security_finding` false. `permissions`: `decides`, `decides`, `not_needed`. C0: code -195, local, "Broker transport failure". C1: code -1, broker, "Unknown broker error". C2 to C5 `succeeded`, all five repeats each |
| [52975924166](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/52975924166), D01 and D03 | 18337635187, 18337166285 | One D03 cycle `complete`. The attempt at 200 was refused: `Conflict`, `MessagingGatewayForbidden`, "Maximum allowed partitions per processing unit: 200. Current processing units: 1. Current partition count: 200." C0 to C2 answered as above |

Measured times: the D01 part of run 53019399220 took 18.8 minutes (first listing 19:20:36, last 19:39:28 UTC) of a 39.2 minute job. The D03 cycle took 88 s.

### 1.2 The archive flag

The archive of run 53019399220 has `archive_complete` false. Its only six gaps are `native capture incomplete`, one for each D01 Job. All 45 objects are verified. The flag comes from `capture_complete` in each pod's private monitoring index.

This session built the index of each of the six units from public values and compared the length with the manifest. The hashes cannot be compared, because each index holds the hash of a private statistics report.

| Unit | Length in the manifest | Length with five clients, one report each and no diagnostic | Difference |
|---|---|---|---|
| C0, C1, C2 | 3376 | 3357 | 19 |
| C3, C4, C5 | 3366 | 3347 | 19 |

The 19 bytes fit exactly one client of five with one diagnostic of 15 characters: 17 for the quoted code, and 2 for `true` becoming `false` twice. The calculation assumes a statistics report of 10000 to 99999 bytes. The private logs (225 KB for five reports in base64) fit that.

Inference, by length only: every unit has all five reports, and no report is missing. Of the six 15-character codes in the capture code, `unknown_request` fits best: the parser adds it for a request type that its list does not know (`KafkaNativeMetricParser.cs`, symbol `KafkaNativeMetricParser`). The others report a refused or malformed value or an exceeded limit. Which code it is stays unknown.

The judge of D01 reads the capture and Azure's listing, never this index. Q4 asks what A05's Q1 asked.

## 2. Scope

Two pull requests, in this order. Each merges green on its own. After the first, no selection runs the new stage.

### 2.1 Pull request 1: `d01-limit-client`

- Client, under `src/Parchwell.LoadGen/SingleActionV2/`: `ProbeV2Stage.cs`, `ProbeV2Options.cs`, `ProbeV2Worker.cs`, and the new file `ProbeV2LimitCheck.cs`.
- Chart: `charts/parchwell/templates/_probe-v2.tpl`, `charts/parchwell/values.schema.json`, `charts/parchwell/tests/test_probe_v2_chart.py`.
- Reader: `infra/scripts/phase/probe_v2.py`, `infra/scripts/phase/tests/test_probe_v2.py`.
- Tests: the new file `tests/Parchwell.LoadGen.Tests/SingleActionV2/ProbeV2LimitCheckTests.cs`.
- Contracts, under `docs/operations/`: `single-action-contract.md`, `chart-contract.md`, `loadgen-contract.md`.

### 2.2 Pull request 2: `d01-d03-batch`

- Expected outcomes: the new files `scenarios/D01/expected.yaml` and `scenarios/D03/expected.yaml`.
- Runner, under `infra/scripts/phase/`: `phase.py`, `probe_v2.py`, `namespace_batch.py`, `archive_nonledger.py`, `registry.py`.
- Tests, under `infra/scripts/phase/tests/`: `test_phase.py`, `test_probe_v2.py`, `test_namespace_batch.py`, `test_archive_nonledger.py`, `test_archive_inventory_integration.py`, `test_registry.py`, `test_workflow.py`, `test_probe_selections.py`; and `tests/Parchwell.Scenarios.Tests/ProbeV2DefinitionTests.cs`.
- Records: `docs/adr/ADR-003.md`, `docs/adr/ADR-019.md`, and one description in `infra/ephemeral/variables.tf` (3.7).
- Contracts, under `docs/operations/`: `single-action-contract.md`, `probe-v2-smoke-contract.md`, `archive-smoke.md`, `scenario-contract.md`.

A test or script that only pins a list this plan extends may also change, by adding the new entry and nothing else. The implementation notes name each such file.

### 2.3 Paths that must not change

`.github/`, `infra/persistent/`, `infra/cluster/`, every other line and file under `infra/ephemeral/`, `results/`, `README.md`, `src/Parchwell.Verifier/`, `src/Parchwell.Kafka/`, `src/Parchwell.Scenarios/`, `tests/fixtures/`, `scenarios/D01/scenario.yaml`, every other file under `scenarios/`, every other ADR, `docs/blueprint.md`, `charts/parchwell/scenario-registry.json` and both `probe-v2-*-limits.json` files.

### 2.4 No mutation input

`input_maps` of `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py`, run at the base commit, gives 448 shared inputs and 40 targets. None is a file of 2.1 or 2.2. From `src/Parchwell.LoadGen/` it lists only the package lock file. So the qualification file does not change, and the hold of [approval 8254085313](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1103#issuecomment-8254085313) point 3 does not apply.

### 2.5 Size (estimates of 2026-12-31, from the edit sites above and the sizes of #1174 and #1176; not measurements)

| Pull request | Files | Changed lines |
|---|---|---|
| 1 | 13 to 15 | 450 to 700 |
| 2 | 22 to 25 | 600 to 950 |

## 3. External contracts

### 3.1 The limit stage

D01 C3 gets a second stage, `limit`. It is a stage and not a configuration, so `scenario.yaml` does not change.

| Property | Value |
|---|---|
| Item, configuration, stage, account | `D01`, `C3`, `limit`, `probe` |
| Job name | `<run_id>-d01-c3-limit` |
| Limits | the existing producer limits: 1920 s process, 1980 s Job |
| Action name in the capture | `create_topics_until_error` |
| Window | 1800000 ms |
| Topic of create `n`, for `n` 1 to 133 | `d01-limit-<n>` with `n` as three digits, `d01-limit-001` to `d01-limit-133` |
| Each create | 1 partition, replication factor 1, `ValidateOnly` false, request timeout 60000 ms |
| Client | one producer with the settings of a C3 repeat and `client.id` `<pod>-r1`, with an admin client on its handle |

The creates run one after another. The check ends at the first of:

| `ended_by` | Rule | Capture of repeat 1 |
|---|---|---|
| `error` | a create returns an error of any kind, a local one included | that error, or no terminal result when a capture limit was reached (3.2) |
| `maximum` | create 133 succeeded | `success` |
| `time` | more than 1740000 ms of the window are used before the next create | `success` |
| `incomplete` | a reply without exactly one result, a call that outlives the window, or a client that cannot be built | no terminal result and a diagnostic, as a D01 action has today |

A create starts only with its full 60 s left, so the whole check stays inside the 30 minutes that Hari set.

Repeats 2 to 5 of the capture are skipped slots with the admission and diagnostic `not_applicable_limit`. The stage sends no control message and starts no offer client.

### 3.2 The limit line and the client report

After the loop and before the capture line, the stage writes one stdout line with the prefix `PARCHWELL_PROBE_V2_LIMIT `. The closed JSON is at most 65536 bytes and has `schema_version` 1, `mode` `probe_v2_limit`, `synthetic` true, the identity keys of the admin line from `run_id` to `service_account`, and:

| Key | Value |
|---|---|
| `maximum` | 133 |
| `window_ms` | 1800000 |
| `request_timeout_ms` | 60000 |
| `ended_by` | one of the four values of 3.1 |
| `creates` | one entry for each create that started, in order: `number`, `started_ms`, `ended_ms`, `result` (`created`, `error` or `incomplete`) |
| `error` | null, or for `ended_by` `error` exactly `code`, `origin` (`local` or `broker`) and `reason` (cut at 1024 bytes) |

Only the last entry may have a result other than `created`, and it agrees with `ended_by`: `error` for `error`, `created` for `maximum`, `created` for `time`, `created` or `incomplete` for `incomplete`. `creates` is empty only for `incomplete`, when no client could be built. A stopping process writes no line.

The line does not depend on any limit of the capture. When one is reached, such as the 33rd client error or an error text over 1024 bytes, the loop goes on, and the capture carries `capture_limit` as it does today. `limit_check` is judged from the line, so the capture's exit code does not matter for it.

`probe_v2.py` accepts the stage only with exactly one valid limit line between the registration and capture lines. Otherwise it writes the gap `v2_limit_record` and the transfer fails. It keeps the record in memory for the runner and writes no file of it, because `reason` can hold a private name.

`client-report.json`, today written for the `action` stages of A05 and A06, is also written for the D01 stages `action` and `limit`, with the same schema and the same address masking. In a D01 report, the Event Hubs namespace name in `reason` and `log_lines` is also replaced by `<namespace>`, with case ignored. A05 and A06 reports stay as they are. It gives the published result the time of each answer, the client's log lines and the broker connections.

### 3.3 `scenarios/D01/expected.yaml`

Exactly this text, with a final newline. SHA-256 `3406da73070c3c826a0320d69da22a0056a921f6a7056e79edd4217aeb9a1797`.

```yaml
schema_version: 1
id: D01
assessment_rules:
  observation_unit: fresh_client_single_admin_call
  repeats_per_configuration: 5
  replacement_repeats: 0
  judge: infra/scripts/phase/namespace_batch.py
  evidence: d01-outcome.json of one run with run_kind batch
  run_order: [C2, C5, C3, C4, C0, C1]
  incomplete_outcome: no_verdict
  adr012_counts: not_applicable
  error_text_compared: false
  changed_expectations_require_human_approval: true
hypotheses:
  H_create_topics:
    question: >-
      With Azure Event Hubs Data Owner on the namespace, does the Kafka call
      CreateTopics create event hubs?
    configurations:
    - C3
    holds_when: >-
      The answer of C3 is succeeded and its listing_disagrees is false, so
      Azure's own listing shows the five requested event hubs.
    contradicted_when: >-
      The control of C3 is delivered, no C3 repeat is succeeded, and Azure's
      listing did not change.
  H_create_partitions:
    question: >-
      With Azure Event Hubs Data Owner on the namespace, does the Kafka call
      CreatePartitions add partitions to an event hub?
    configurations:
    - C4
    holds_when: >-
      The answer of C4 is succeeded and its listing_disagrees is false, so
      Azure's own listing shows d01-partitions with 6 partitions.
    contradicted_when: >-
      The control of C4 is delivered, no C4 repeat is succeeded, and Azure's
      listing did not change.
  H_permission:
    question: >-
      Do both calls fail for an identity with Azure Event Hubs Data Sender on
      one event hub and succeed for one with Azure Event Hubs Data Owner on the
      namespace?
    configurations:
    - C0
    - C1
    - C3
    - C4
    holds_when: >-
      permissions gives decides for create_topics and for create_partitions.
    contradicted_when: >-
      permissions gives not_needed, no_effect or changes_error for
      create_topics or for create_partitions.
recorded_only:
- what DescribeConfigs returns to each identity (C2 and C5)
- the error code, origin and text of every failed call, and whether it says not supported, not allowed or neither
- which calls the service offers
- the limit check, with the limit that ended it, the number of topics created and the client's error
verdict:
  subject: >-
    Microsoft's configuration page lists "Kafka AdminClient for topic
    management" among the features that are not available with Event Hubs.
  contradicted: H_create_topics or H_create_partitions holds.
  confirmed: H_create_topics and H_create_partitions are both contradicted.
  no_verdict_when: >-
    The outcome is not complete, or H_create_topics or H_create_partitions is
    undecided. H_permission does not select the verdict. It is published as
    holds, contradicted or undecided.
  precedence: >-
    no_verdict_when first, then contradicted or confirmed.
limits:
- These rules were written after two smokes with the same calls. The smokes are not published as results.
- The result says what the calls do. It does not say that Microsoft supports them.
- The result compares Data Sender on one event hub with Data Owner on the namespace plus Data Receiver on one event hub. It does not separate the role from its scope, and it does not show the minimum permission.
- An error that names neither a missing permission nor a missing feature is reported as such.
- The limit check stops at the first error, at 133 topics or after 30 minutes. An error there is not proof of a documented limit unless its text names one.
- Terraform remains the way this project creates topics, whatever the verdict is.
sources:
- url: https://github.com/MicrosoftDocs/azure-docs/blob/47d6a8b23699a34e1099a55a192a0595100989f9/articles/event-hubs/apache-kafka-configurations.md
  version: 47d6a8b23699a34e1099a55a192a0595100989f9
  read_date: '2026-12-31'
- url: https://github.com/MicrosoftDocs/azure-docs/blob/47d6a8b23699a34e1099a55a192a0595100989f9/articles/event-hubs/dynamically-add-partitions.md
  version: 47d6a8b23699a34e1099a55a192a0595100989f9
  read_date: '2026-12-31'
- url: https://github.com/MicrosoftDocs/azure-docs/blob/47d6a8b23699a34e1099a55a192a0595100989f9/articles/role-based-access-control/built-in-roles/analytics.md
  version: 47d6a8b23699a34e1099a55a192a0595100989f9
  read_date: '2026-12-31'
```

### 3.4 `scenarios/D03/expected.yaml`

Exactly this text, with a final newline. SHA-256 `433c8b43e59a8f37357c7a47d649b97e38dd9744b01b9b9e392ce15e76cce9f3`.

```yaml
schema_version: 1
id: D03
assessment_rules:
  observation_unit: one_create_above_the_limit
  cycles: 5
  replacement_cycles: 0
  judge: infra/scripts/phase/namespace_batch.py
  evidence: d03-outcome.json of one run with run_kind batch
  incomplete_outcome: no_verdict
  adr012_counts: not_applicable
  limit_text: 'Maximum allowed partitions per processing unit: 200.'
  changed_expectations_require_human_approval: true
hypotheses:
  H_partition_limit:
    question: >-
      Does Azure refuse one more partition when a Premium namespace with one
      processing unit holds exactly 200?
    holds_when: >-
      In all five cycles Azure's listing shows 5 event hubs and 200 partitions
      before the attempt, the attempt is refused with a message that contains
      limit_text, and the listing after it still shows 5 and 200.
    contradicted_when: >-
      In all five cycles Azure's listing shows 5 event hubs and 200 partitions
      before the attempt, the attempt is accepted, and the listing after it
      shows 6 and 201.
recorded_only:
- the HTTP reason phrase, the error code and the full error text of each refusal
verdict:
  subject: >-
    Microsoft's quota table gives Premium "a limit of 200 per PU at the
    namespace level".
  confirmed: H_partition_limit holds.
  contradicted: H_partition_limit is contradicted.
  no_verdict_when: >-
    The outcome is not complete, the cycles differ, or a refusal does not
    contain limit_text.
  precedence: >-
    no_verdict_when first, then confirmed or contradicted.
limits:
- These rules were written after one smoke cycle. The smoke is not published as a result.
- The attempts are Azure management calls on one namespace with one processing unit. No Kafka client is part of this item.
- Two or more processing units, and the limit of 100 partitions for one event hub, were not tested.
sources:
- url: https://github.com/MicrosoftDocs/azure-docs/blob/47d6a8b23699a34e1099a55a192a0595100989f9/articles/event-hubs/includes/event-hubs-tier-limits.md
  version: 47d6a8b23699a34e1099a55a192a0595100989f9
  read_date: '2026-12-31'
```

### 3.5 `d01-outcome.json`, version 3

`schema_version` becomes 3 for smoke and batch. Every key of version 2 keeps its name and meaning, and `configurations` stays in the order C0 to C5. Two keys are added at the top level:

| Key | Value |
|---|---|
| `run_order` | `["C2","C5","C3","C4","C0","C1"]` |
| `limit_check` | null for a smoke. For a batch, exactly the keys below |

| Key of `limit_check` | Value |
|---|---|
| `status` | First match wins: `not_applicable` when C3 has an answer other than `succeeded`, `not_attempted` and `incomplete`; `not_attempted` when the check's Job did not start; `complete` when the record was accepted, `ended_by` is `error`, `maximum` or `time`, `after` has a listing and no listing held an unknown hub; otherwise `incomplete` |
| `reason` | null when the Job started. Otherwise, first match wins: `create_topics_not_working` for `not_applicable`; the reason that stopped an earlier part; `create_topics_unknown` when C3 is `not_attempted` or `incomplete`; `start_cap`; `starting_state` |
| `ended_by`, `creates`, `error` | from the limit line, with the names in `error.reason` replaced as in every other reason; null, `[]` and null without an accepted record |
| `created` | the number of `creates` with result `created`; null without an accepted record |
| `before`, `after` | the state records `d01-limit-before` and `d01-limit-after`, each as `label` and `status` |
| `listed` | the number of `d01-limit-` hubs in the `after` listing, or null |
| `listing_disagrees` | whether the names listed differ from the names created, or null when one of the two is not known |

`complete` of D01 in a batch also needs `limit_check.status` to be `complete` or `not_applicable`. In a smoke its rule does not change.

### 3.6 `d03-outcome.json`

The version stays 1. A smoke has one cycle, a batch five. Cycle `n` uses the hubs `d03-r<n>-a`, `-b` and `-c` and the labels `d03-r<n>-start`, `-full`, `-after` and `-clean`. The new reason `previous_cycle` marks a cycle that did not run because an earlier one was not `complete`.

### 3.7 ADR-003 and the Terraform description

In the paragraph "Test-only exception for D01", replace "The phase script sets it for a D01 smoke only." with "The phase script sets it for a `probe-batch-3` smoke or batch with D01 only." Nothing else in that file changes.

In the description of `probe_namespace_owner_enabled` in `infra/ephemeral/variables.tf`, replace "Only the phase script sets it, for a D01 smoke." with "Only the phase script sets it, for a probe-batch-3 smoke or batch with D01." No resource, default or type changes.

### 3.8 ADR-019

In the "Decision" list, add this at the end of the item that starts "Once the removal pull request below merges". It adds no line, because results/H02/2026-12-29.json cites this file by line number:

> For D01 and D03 only, the runner script `infra/scripts/phase/namespace_batch.py` is the judge, and no verifier Job runs. Hari decided this for the smokes ([approval 8234386497](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1104#issuecomment-8234386497), point 3) and for the batch ([approval](<link to the approval of this plan>)). The reason is that both items are answered by Azure's own listing and by error replies, not by Kafka records. The script checks the evidence and writes one outcome file for each item. The verdict pull request applies the item's `expected.yaml` to that file. The two checks that the verifier makes for every item do not run. D03 has no Kafka client. For D01 the evidence pack publishes the broker connection counts from the client report, and says that no independent check compared the client's settings with the baseline.

In the "Consequences" list, add at the end:

> - The D01 and D03 judge is outside the C5 mutation run and is not on a protected path. Its unit tests and Hari's reading of the evidence pack are its checks. This exception is no precedent for another item.

The implementer fills in the approval link. Nothing else in that file changes.

## 4. Requirements

### Pull request 1

- **L1. Stage.** WHEN the stage is `limit` for D01 C3 under `probe` THEN the client, its options check, the chart and the schema accept it with the values of 3.1. WHEN `limit` is asked for any other item, configuration or account THEN each of them refuses it as it refuses an unknown stage today.
- **L2. Loop.** WHEN the stage runs THEN it makes the creates of 3.1 in order, never two at once, never repeats one, and ends by the first rule of 3.1 that applies.
- **L3. Line.** WHEN the loop ends in any of the four ways and the process is not stopping THEN the stage writes the line of 3.2. A failure to write it changes neither the capture nor the exit code, as for the admin line.
- **L4. Limits do not end the check.** WHEN the capture reaches any of its limits THEN the loop goes on, and the line has the true `ended_by`. WHEN the text of the error that ends the check is over 1024 bytes THEN the line holds it cut at 1024 bytes, without a broken character.
- **L5. Transfer.** WHEN a `limit` Job is transferred THEN exactly one valid line is required, checked against the frozen job record and the pod. Any other case gives `v2_limit_record`.
- **L6. Privacy.** The runner never prints the line's text and writes no file of it. The namespace name stands in no D01 `client-report.json` and in no text of `d01-outcome.json`.
- **L7. Client report.** WHEN a D01 `action` or `limit` Job is transferred THEN `client-report.json` is written. WHEN it cannot be written THEN the transfer fails, as for A05 today.

### Pull request 2

- **B1. Admission.** `D01`, `D03` and `D01,D03` are admitted for `smoke` and `batch`. Every other selection keeps its answer of today.
- **B2. Grant.** WHEN `scenario` is `probe-batch-3` and `items` holds `D01` THEN `phase.py` sets `probe_namespace_owner_enabled` true, for both run kinds. For every other selection it writes nothing, and a supplied value other than false still fails before any Azure login.
- **B3. Order.** The D01 part runs C2, C5, C3, C4, C0, C1, in a smoke and in a batch. C3 does not start before 600 s have passed since the D01 part began: the runner sleeps for the rest. The labels, totals and rules of each configuration do not change.
- **B4. Cycles.** WHEN the run kind is `batch` THEN D03 runs five cycles, each with today's steps. Before cycles 2 to 5 the runner waits 60 s. WHEN a cycle is not `complete` THEN the later cycles do not run and get `previous_cycle`, or the reason that stopped the whole batch.
- **B5. Limit check.** WHEN the run kind is `batch` and `items` holds `D01` THEN the check runs after the D01 calls and after D03, when D03 is selected. It needs C3 `succeeded`, no stop reason, 2400 s of batch time, and `d01-limit-before` `matched` at 3 and 68. Otherwise 3.5 gives the status and the reason. 60 s after the Job ended the runner takes `d01-limit-after` once, with the expected totals 3 and 68, each plus `created` (plus 0 when that is not known).
- **B6. No cleanup of the check's topics.** The runner does not delete `d01-limit-` hubs. Nothing runs after the check, and the destroy step deletes the namespace. The hub names `d01-limit-001` to `-133` and `d03-r<1-5>-<a|b|c>` count as known. Every other unknown hub still stops all later creates and deletes.
- **B7. A check that does not start still has a job record.** WHEN the check does not start in a batch THEN `phase-status.json` has its Job as `not_attempted` with the reason, and the archive shows the gap "required job not started". WHEN the status is `not_applicable` THEN that gap is expected and does not hold back the result (section 7).
- **B8. Archive.** WHEN D01 is selected in a batch THEN the archive expects 7 units and 22 runner files: today's 20 and the two `d01-limit-` records. WHEN D03 is selected in a batch THEN it expects 21 files. A smoke keeps 6 units, 20 files and 5 files.
- **B9. Registry.** WHEN `scenarios/D03/` holds `expected.yaml` and no `scenario.yaml` THEN the registry is valid. For every other scenario a directory without `scenario.yaml` stays an error.
- **B10. Expected outcomes.** The two files equal 3.3 and 3.4 byte for byte.
- **B11. Exit.** The step still exits 0 only when each selected outcome is `complete` and `security_finding` is false.
- **B12. Contracts.** The files of 2.2 under `docs/operations/` state the admission, the order, the cycles, the check, the outcome version and the archive counts as this section does. No text there still says that D01 or D03 runs as a smoke only.

### Expected values that change

These tests pin the state before this plan. Their values move to the values above, and no case is removed:
- `test_namespace_batch.py`: the Job order, the labels in time order, `schema_version` 3 and the two new keys, and in the cases that stop early which configurations did not run. The time boundaries 8939, 8940, 1139 and 1140 stay.
- `test_phase.py` (`test_owner_grant_is_set_for_a_d01_smoke_only`, `test_probe_batch_3_admits_network_items`, `test_d01_d03_smoke_is_admitted_and_batch_refused`, `test_probe_batch_3_refuses_every_selection_without_configurations`, and the rejected list of the selection test), `test_workflow.py` (two tests) and `test_registry.py` (the refused D01 batch): the three batch selections move to the admitted cases. The refused list of `test_registry.py` keeps a `probe-batch-3` batch case with `A05,D01`.
- `test_probe_selections.py`: the three batch selections of D01 and D03 move to the complete cases, so `probe-batch-3` has `(6, 6)` selections and the total is 152. The refused case `D01,D03` for a batch becomes `A05,D01` for a batch. The D01 Jobs come in the order of B3. In a batch, D03 has five cycles and their commands. Its synthetic D01 calls all answer -165, so in a batch C3 is `not_supported`, `limit_check` is `not_applicable`, and the one record that is not `complete` is the `limit` Job as `not_attempted`. The outcomes stay `complete` with empty `reasons`.
- `test_probe_v2.py`: the case that D01 and D03 batch selections are refused, and the job order of `test_d01_and_d03_complete_on_a_run_that_made_no_folder_before`.
- `test_probe_v2_chart.py`: the helper that says which stages get the producer limits.

### Standing fixture rule (both pull requests)

When an existing test's fixture is rejected by a new check, the implementer does exactly one of:
- (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises;
- (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce.

This never permits removing a case, loosening an assertion or changing a check. The implementation notes list each change with the check that forces it. The cold review and Codex review check each one. Model: [#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567), point 2.

## 5. Invariants and safety rules

- Data Owner goes to `probe` only, at the temporary namespace only, and ends with it.
- D01 and D03 create test hubs only on the temporary namespace. Terraform stays the way this project creates topics (ADR-002).
- Public access, local authentication, the private endpoint, Terraform files and workflows do not change.
- No secret is added. No agent session holds Azure credentials.
- The two `expected.yaml` files are first versions. After the merge they change only under AGENTS.md "Verdict integrity".
- A result that differs from the expected one is a finding, not a failure to fix.

## 6. Test map

| Req. | Test (file) | Inputs | Expected | Must reject |
|---|---|---|---|---|
| L1 | `Given_LimitStage_When_Resolved_Then_ValuesAreExact` (`ProbeV2LimitCheckTests`) | D01 C3 `limit`; C0, C4 and A05 C0 `limit`; process seconds 1920 and 840 | the values of 3.1; `v2_stage` three times; accepted and `v2_identity` | a stage table that accepts `limit` for every D01 configuration |
| L1 | `test_d01_limit_renders_with_producer_limits` (`test_probe_v2_chart.py`) | C3 `limit` under `probe`; C3 under `loadgen`; C0 `limit`; A05 C0 `limit` | 1980 and 1920, no evidence volume; three failures | a chart that keeps the 900 s Job |
| L2 | `Given_Creates_When_LoopRuns_Then_EndIsExact` (`ProbeV2LimitCheckTests`) | a fake admin client and a test clock: an error at create 1, at 98, and at 133; no error; 1740000 and 1740001 ms used before create 5; an empty reply at create 3 | `error` with 1, 98 and 133 entries and the topic of the last one; `maximum` with 133; create 5 made; `time` with 4; `incomplete` with 3 | a loop that starts create 134, or that retries after an error |
| L2 | same test | a local error -185 at create 2; a broker error 44 at create 2 | `error` with origin `local`; `error` with origin `broker` | a loop that goes on after a timeout |
| L2 | `Given_SlowCreate_When_NextIsDue_Then_CallsDoNotOverlap` (same file) | create 1 pending | create 2 not called until create 1 ends | parallel creates, which would blur the count |
| L3 | `Given_LimitStage_When_WorkerRuns_Then_OneLineFollowsRegistration` (same file) | a full worker run that ends by error 98 | the closed line of 3.2 between registration and capture; slots 2 to 5 `not_applicable_limit`; no control and no offer client; exit code 0 | a line with an extra key; a control send |
| L3 | same test | a client that cannot be built; a stopping process; a writer that fails | `incomplete` with `creates` `[]`; no line; capture and exit code as without the failure | a missing line that looks like success |
| L4 | `Given_CaptureLimit_When_LoopRuns_Then_TheLineIsComplete` (same file) | 32 and 33 error callbacks before create 5, or one callback with a text of 1024 and of 1025 bytes; then an error at create 6 | `error` with 6 entries in all four; `capture_limit` for 33 and for 1025 only | a loop that stops at a capture limit |
| L4 | same test | an error that ends the check, with a text of 1024 and of 1025 bytes, the last with a two-byte character across the cut | the whole text and a terminal error in the capture; the text cut to at most 1024 bytes of valid UTF-8, `capture_limit` and no terminal result | a line that is lost with the capture's result |
| L5 | `test_limit_record_is_required_ordered_and_closed` (`test_probe_v2.py`) | each `ended_by` in its valid form; no line; two lines; the line after the capture; another pod; an extra key; `ended_by` `maximum` with 132 entries; `error` null for `error`; a gap in `number`; a `created` entry after an `error` entry; 65536 and 65537 bytes | accepted four times; `v2_limit_record` for every other case except 65536 bytes, which is accepted | a check that reads the count but not the order |
| L6 | `test_d01_reports_hide_the_namespace` (`test_probe_v2.py`) | the namespace name, in lower and mixed case, in the limit line's reason, in the terminal error, in a client error and in a log line; the same for A05 | the name in no printed text, no `limit.json`, and `<namespace>` in the D01 report; the A05 report as today | masking of the terminal error alone |
| L7 | `test_d01_has_a_client_report` (`test_probe_v2.py`) | D01 `action` and `limit`; F06 `action`; an unwritable report | a closed report for both; none; transfer false | a report for A05 and A06 only |
| B1, B3, B4 | the changed cases of `test_probe_selections.py` | every selection through the real phase files | the values under "Expected values that change" | a batch that is admitted but not run |
| B1 | the changed tests of `test_phase.py`, `test_workflow.py` and `test_registry.py` | the three selections for both kinds; `all`; `A05,D01`; `D03,D01` | admitted six times; refused | an admission by item without the order |
| B2 | `test_owner_grant_is_set_for_a_d01_smoke_only`, renamed `test_owner_grant_is_set_for_d01_only` | today's cases; batch of `D01`, `D01,D03` and `D03` | today's values; true, true, absent | a grant for D03 alone |
| B3 | `test_d01_runs_in_order_and_records_state` (`test_namespace_batch.py`) | an unchanged namespace; Jobs that take 0 s and 400 s each | Jobs C2, C5, C3, C4, C0, C1 with their accounts; C3 starts at 600 s or later in the first case and without a sleep in the second | the old order; a fixed sleep of 600 s |
| B3 | `test_late_loadgen_change_is_a_finding` (same file) | C3 creates its hubs and they are deleted; then C0 creates one | `security_finding` true | a finding rule that reads the run position instead of the identity |
| B4 | `test_d03_batch_runs_five_cycles` (same file) | a batch; a refused fill in cycle 3; an accepted attempt in every cycle; a smoke | 5 `complete` cycles, 20 labels, 4 waits of 60 s; cycles 4 and 5 `previous_cycle` and no command for them; attempts `accepted` and `after` at 6 and 201; one cycle | a run that repeats a failed cycle |
| B5 | `test_limit_check_runs_last` (same file) | `D01,D03` and `D01` batches with C3 `succeeded`; a smoke; C3 `other_error`; C3 `mixed`; C3 `incomplete`; a safety stop in C2; D03 not clean; 2399 and 2400 s left | the `limit` Job is the last command; null; `not_applicable` with `create_topics_not_working` twice; `not_attempted` with `create_topics_unknown`; `not_attempted` with `safety_stop`; `not_attempted` with `starting_state`; `not_attempted` with `start_cap`, then started | a check before D03, which would fill the namespace |
| B5 | `test_limit_check_outcomes` (same file) | ended by `error` with 97 created and 97 listed, once with a capture whose exit code is 1; 97 created and 98 listed; `maximum`; `time`; an `incomplete` line; a failed transfer; no `after` listing; an unknown hub in `after` | `complete`, false, both times; `complete`, true; `complete` twice; `incomplete` four times, and D01 `complete` false | a check that counts as done without Azure's listing |
| B6 | `test_only_test_hubs_are_deleted` (same file), new cases | `d01-limit-001`, `d01-limit-133`, `d01-limit-134`, `d01-limit-1`, `d03-r5-c`, `d03-r6-a` | known, known, unknown, unknown, known, unknown; no delete of a `d01-limit-` hub | a pattern `d01-limit-.*` |
| B7, B8 | `test_batch_3_namespace_records_are_archived`, `test_probe_batch_3_archive_identity_and_refusal` | today's cases; a batch with all files; a batch without `d01-limit-after`; a batch whose `limit` Job did not start | today's values; 7 units, 22 and 21 files; one gap; the gap "required job not started" | an archive that expects the check in a smoke |
| B9 | `test_only_d03_may_have_no_definition` (`test_registry.py`) | `scenarios/D03/` with `expected.yaml` alone; `scenarios/D01/` and `scenarios/A05/` the same way; no `D03` directory | valid; refused twice; valid | a rule that exempts the whole batch |
| B10 | `Given_NetworkItem_When_ExpectedFileIsRead_Then_BytesMatchTheApprovedText` (`ProbeV2DefinitionTests`), two new rows | D01, D03 | the SHA-256 values of 3.3 and 3.4 | any edit of the text |
| B11 | `test_exit_and_outcome_files` (`test_namespace_batch.py`), new cases | a batch with one incomplete limit check; one incomplete cycle; all complete | 1, 1, 0 | an exit code that ignores the check |

## 7. Acceptance commands and the Azure run

Run on Linux from the repository root, with the pinned tools of `infra/scripts/lifecycle/install-tools.sh` on `PATH`.

- **C-1** (both): `python3 -m unittest discover -s infra/scripts/phase/tests -p 'test_*.py'`. Evidence: `OK`.
- **C-2** (both): `PARCHWELL_TOOLS_DIRECTORY=<tools directory> bash infra/scripts/lifecycle/check-offline.sh`. Evidence: exit 0. It includes the chart tests.
- **C-3** (both): `./scripts/verify-dotnet.sh`. Evidence: exit 0. The hosted `.NET verification` check is the gate for it.
- **C-4** (2): `sha256sum scenarios/D01/expected.yaml scenarios/D03/expected.yaml`. Evidence: the values of 3.3 and 3.4.
- **C-5** (2): `PARCHWELL_SCENARIO=probe-batch-3 PARCHWELL_RUN_KIND=batch PARCHWELL_BATCH_ITEMS=D01,D03 python3 infra/scripts/phase/phase.py validate-batch`. Evidence: exit 0. The same command with `A05,D01` exits 2.
- **C-6** (2): `terraform fmt -check -recursive infra tests/terraform`. Evidence: exit 0. The hosted Terraform check validates the changed description.
- **C-7** (both): `npm run check:docs`, with each warning fixed or explained.

**The Azure run.** After pull request 2 has merged, the control session dispatches the workflow `Scenario` (`.github/workflows/scenario.yml`) on `main` with exactly: `issue_number=1104`, `scenario=probe-batch-3`, `run_kind=batch`, `items=D01,D03`, and the three boolean inputs false.
- **Cap: 2 runs.** The second is allowed only when the first ended without two `complete` outcomes and the cause is a failure outside this code or is fixed by a merged pull request. It may select only the item that is not `complete`. Each result comes from one run, never from two joined. Exhaustion action: `record the gap and continue`; the control session then asks Hari about the item that has no complete outcome.
- **A result that differs from the expected one is no reason for a second run.** Neither is `security_finding` true: the control session then hands off to Hari.
- **Budget line.** The approval carries this line on its own, outside a code block:

  `Dispatch extra budget: workflow=scenario.yml scenario=probe-batch-3 run_kind=batch runs=2`

  The gate counts every `probe-batch-3` batch run on `main` that starts at or after that approval, whatever its issue (docs/operations/dispatch-budget-gate.md "Rehearsal and counting rules"). The batch runs of #1103 that started earlier do not count, the one of 2026-12-31T19:47:09Z included. A later one would use up a run of this plan. The gate then refuses before Azure, and the control session asks Hari.
- **Environment.** At most one environment exists at a time, so the run starts after the current #1103 run has ended.
- **Time:** 57 to 95 minutes, an estimate of 2026-12-31. The low end is the 39.2 minute job, plus 3.8 for the 600 s wait, 11.3 for five cycles and 3 for the check. The high end gives the check its 40 minutes. The time of one create is not measured. **Cost:** GBP 1.5 to 2.5, from the GBP 1.56 an hour of docs/blueprint.md section 8, itself an estimate.
- **Evidence to continue:** both outcomes `complete`, the destroy and stop steps successful, and no archive gap other than "native capture incomplete" (Q4). WHEN `limit_check` is `not_applicable`, the gap "required job not started" of the `limit` Job is also expected.

Repeat timeline: in seconds, from the limits of the contracts (limits, not measurements).

| Part | Timeline |
|---|---|
| One repeat, C0 to C5 | construct and call 0 to 120, statistics 20, cleanup 10 |
| One configuration | `before` up to 180; Job up to 900; collection up to 120; wait 60; `after` up to 60: 1320 |
| D01 calls | 6 x 1320, two setups of 60, 12 deletes of 60, `d01-end` up to 180: 8940. The 600 s wait before C3 only fills time that C2 and C5 did not use |
| One D03 cycle | at most 1140, and 60 before cycles 2 to 5: 5940 for five |
| Limit check | `before` up to 180; Job up to 1980; collection up to 120; wait 60; `after` up to 60: 2400 |

The sum of the worst cases is 17280 s, more than the 14400 s of the batch. Each part checks the time it needs before it starts, so a very slow run ends with `start_cap` and not in the middle of a part. The smokes took far less. No verifier completion or counting rule applies, because no measured message is sent.

**Why this order separates time from permission** (S5 of the owner plan). In the batch, `probe` succeeds first (C3, C4), then `loadgen` fails (C0, C1), and `probe` creates topics again in the limit check. The smokes ran `loadgen` first. So neither the age of the namespace nor the order can explain the difference.

**Tried on the base commit, 2026-12-31.**
- C-1 in part: `test_namespace_batch` (35 tests), `test_registry` (10), `test_archive_nonledger` (9), `test_archive_inventory_integration` (27) `test_archive_config` (31) and `test_probe_selections` (156) pass. The rest was traced.
- C-2, C-3, C-6 and C-7 were traced, not run.
- C-4: both files were written in a scratch clone from the text above and hashed. Both parse as YAML and are ASCII.
- C-5: today the command exits 2 for a `D01` batch and 0 for a `D01` smoke.
- B9: in a scratch clone, `scenarios/D03/` with only `expected.yaml` makes today's registry fail with "missing scenarios/D03/scenario.yaml". So pull request 2 must change `registry.py`.

### 7.1 Limits on recorded evidence

| Path and limit | Reached when | Effect | Why it is safe |
|---|---|---|---|
| Client errors of one D01 `action` repeat: 32 (`probe-v2-batch-3-limits.json`) | the 33rd | the repeat is `incomplete` | Observed: in the two smokes all 45 D01 repeats ended without a diagnostic, so none reached it. The 10 repeats of C0, where the connection breaks, are among them. No D01 pod ran longer than 113 s for its five repeats. The batch makes the same calls with the same limits, and the count starts at 0 for each repeat |
| Client errors of the limit stage: 32 in one client over 30 minutes | the 33rd | the capture gets `capture_limit`; the check is judged from its line | New contract 3.2 and test L4, at 32 and 33. The line, its error and the transfer do not need the capture's exit code |
| Error text: 1024 bytes (`MaxErrorBytes`), for a callback error and for the error of a call | 1025 bytes | `action`: the repeat is `incomplete`. Limit stage: the capture gets `capture_limit` and may lose its terminal result | `action`: observed, none of the 45 smoke repeats reached it, and the longest published error of a call has 78 bytes. Limit stage: the text of a quota error through Kafka is not known, so it is taken as reachable. Contract 3.2 and test L4 cover 1024 and 1025 bytes |
| Admin record: 262144 bytes | one byte more | no admin line, and the transfer of the `action` Job fails | Observed: the largest of the nine smoke records has 4056 bytes. The size depends on the configuration entries of one topic, which no call of this item changes, and the calls are the same. The longest possible 64 entries for each repeat could pass the limit, so this rests on the observation |
| Limit line: 65536 bytes | one byte more | `v2_limit_record` | Bounded: 133 entries of at most 90 bytes, one reason of at most 1024 bytes before JSON escaping (at most 6144 after), and identity values. That is below 20000 bytes |
| Capture: 2097152 bytes; container log: 4194304 bytes | one byte more | the transfer fails | One statistics report of at most 262144 bytes for each client and 16384 bytes of client log. The limit stage has one client, an `action` five. Unchanged, and five clients passed in both smokes |
| Error text of an `az rest` command: 65536 bytes private, 1024 bytes published | one byte more | the text is cut | The D03 refusal was 884 bytes after the names were replaced, and `limit_text` stands in its first 300. A cut does not change `refused` |
| Namespace listing: 1048576 bytes | one byte more | `list_failed` | At most 3 + 133 hubs of fewer than 100 bytes each |
| Monitoring index and chunks | counters that go down, or an unknown request type | the archive flag of 1.2 | Q4 |

## 8. Deferred work

| Item | On the verdict path | Why it may wait | Who and when | Done when |
|---|---|---|---|---|
| The two verdict pull requests, one for each item, each with the evidence pack of docs/agents/factory-scenarios.md | Yes | Their text and data come from the run | A `plan-pr` session on #1104, started by the control session after a run with two `complete` outcomes | Hari merges each |
| Mutation cover for those pull requests | Yes | No file of this plan is a mutation input. The `fast` run [53011355368](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/53011355368) at `693150850a454aab2585b3362f84f9e4f2c12c08` has `measurement_complete` and `break_passed` true and contains #1174 (summary artifact 18350994049). docs/operations/verifier-mutation.md "Full-suite check before publication" also asks for a `full` run | The control session. The `full` run that A05 waits for serves here too, when no mutation input changes in between | A passing `full` run that covers `main` at the time of each verdict |
| Copies of the public artifacts, which GitHub keeps for 90 days | Yes | The verdict pull requests embed them | The verdict plan's session | The files are in `results/D01/` and `results/D03/` |
| The cause of "native capture incomplete" | No, when Q4 is answered yes | It does not touch the judged evidence (1.2). A fix would change `src/Parchwell.Kafka/`, a mutation input | No session yet. The verdict plan states what is known | Optional |

## 9. Deployment assumptions

S1 to S3 of the owner plan are shown by run 53019399220: the workflow assigned Data Owner, the control was delivered in C3 to C5, and the calls then worked. A change made through Kafka appeared in Azure's listing within 60 s in C3 and C4. No offline test covers the following. Q3 asks Hari to accept them by name until the batch tests them.

- **T1. Azure frees the partitions of deleted hubs before the next cycle.** The listing was back at 3 and 68 within the check after one cycle. No record shows a second fill after it. If the quota lags behind the listing, a fill is refused, the cycle is `fill_failed`, and D03 has no complete outcome. The 60 s wait makes that less likely.
- **T2. The namespace can be deleted with up to 133 extra hubs in it.** Microsoft says that deleting a namespace "also removes all associated resources under the namespace". No run of ours has done it with extra hubs. The destroy step has 2400 s. If it fails, the sweeper tries again (AGENTS.md hard safety rule 6), and the evidence is already uploaded.
- **T3. A change that appears after 60 s is not seen after C1 and C4.** The runner deletes `d01-partitions` right after the listing. For C1 this could hide a change made by a call that reported an error. Hari accepted the same risk as S4.
- **T4. One client can make admin calls for up to 30 minutes.** No D01 pod so far ran longer than 113 s for five clients. If its token or connection ends, the check ends at that error. The result then gives that error's text and does not call it a limit.

## 10. Plan-check questions

(a) **Effort that scales.** The Azure run: cap 2, exhaustion action in section 7. The limit check: at most 133 creates or 30 minutes, and it records which limit ended it. Every other loop is fixed.

(b) **Stricter or broader than the authority.**
- Added: five D03 cycles. The template asks for at least five repeats, and the owner plan names five.
- Added: B3's order and its 600 s wait. The owner plan's S5 leaves it to this plan to separate time from permission. The wait follows Microsoft's "up to 10 minutes" for a role change.
- Added: the client report for D01, because the evidence pack needs broker connection counts.
- Stricter: an incomplete limit check leaves all of D01 without a verdict, although its result is recorded only. Criterion 4 asks that the check ran when CreateTopics works.
- Narrower: a create starts only with 60 s left, so the check can end after 29 minutes instead of 30.
- Narrower: this plan reaches no published result. Section 8 says who does.
- The grant now also covers a batch. Criterion 7 as changed allows it, for "the runs an approved plan names".

(c) **Tests that depend on something not on `main` or in the pull request.** The fake admin client follows Confluent.Kafka's types, as the tests of #1142 do. The refusal text of D03 is that of run 52975924166. T1 to T4 cover the rest.

(d) **Routes,** at the base commit:

| Route | Evidence that it accepts the change |
|---|---|
| Dispatch gate, `scripts/dispatch-budget-gate.py`, contract `docs/operations/dispatch-budget-gate.md` "Budget declaration syntax" | It accepts the budget line in an approval on this issue with the thumbs-up line and Hari's reaction |
| The `phase` test suite (C-1), run by the hosted lifecycle check | `test_probe_selections.py` lines 58, 506, 575, 620, 624 and 649 pin today's behaviour. "Expected values that change" moves them |
| `Qualify dispatch` in `scenario.yml` | `probe-batch-3` needs no rehearsal. Run 53027935513, a batch of #1103, passed it on 2026-12-31 |
| Admission, `phase.py` lines 166 to 176, and again in `probe_v2.py` symbol `ProbeV2.batch_3_selection` | Both refuse a D01 or D03 batch today. B1 changes both |
| Registry, `registry.py` lines 230 to 234 | It refuses `scenarios/D03/` without `scenario.yaml` today. B9 changes it. `allowed_run_kinds` and `allowed_selections` already hold the batch kind and the three selections |
| Variables, `phase.py` lines 567 to 571 | B2 changes the condition |
| Chart template, `_probe-v2.tpl` lines 40 to 43 and 79, and the stage list in `values.schema.json` lines 666 to 677 | L1 changes them |
| Job runner, `probe_v2.py` symbols `ProbeV2.values` and `ProbeV2.run_stage` | They take the stage from the table that L1 extends, and check the rendered deadline against it |
| Transfer, `probe_v2.py` symbol `ProbeV2.transfer` | L5 and L7 change it. `capture_shape` accepts any admission text and five slots |
| Archive, `archive_nonledger.py` lines 14 to 25 and 192 to 215 | B8 changes the tables. `archive.py` symbol `batch_3_matrix` lists judged units only, and D01 and D03 have none |
| Azure session of the runner | `scenario.yml` step "Enable renewable serialized Azure CLI session" covers the longer batch step. The A05 batch job ran 80 minutes on it |
| Candidate upload and report steps of `scenario.yml` | Unchanged: one outcome file for each selected item |
| Destroy step, `infra/scripts/lifecycle/lifecycle.sh` line 160 | 2400 s. T2 |
| `.NET verification` | No mutation input changes (2.4). No path of classes A1 to A4 changes, so gate G6 has nothing to check |
| Code Review Rules, P0 on `expected.yaml` | Both files are first versions, named here with their content |

(e) **Where each check's inputs come from.**

| Check | Inputs and sources |
|---|---|
| Limit line (L5) | The line is judged. Item, configuration, stage, pod and account come from the frozen job record and the pod. The maximum, window and names are constants |
| `ended_by` against `creates` (L5) | Both come from the line. The rule cannot accept a wrong pair, because each value fixes the form of the last entry. The L5 test covers each wrong pair |
| `limit_check` (B5) | The line and Azure's listing are judged against each other: two independent sources |
| State before each part (B3 to B5) | The listing is judged. The totals are constants |
| `d01-limit-after` | Its expected total uses `created` from the line. It only sets the record's `matched`. `listing_disagrees` compares names, and `complete` needs a listing, not a match |
| Known hub names (B6) | The listing is judged. The pattern is a constant |
| Archive names (B8) | The artifact directory is judged. The names come from the frozen phase and its run kind |
| Registry (B9) | The directory is judged. The exempt item is a constant |

(f) **Rules moved out of a startup file.** none

## 11. Sources

Read on 2026-12-31 with `curl` or the GitHub REST API.
- Microsoft, azure-docs at `47d6a8b23699a34e1099a55a192a0595100989f9`: [`apache-kafka-configurations.md`](https://github.com/MicrosoftDocs/azure-docs/blob/47d6a8b23699a34e1099a55a192a0595100989f9/articles/event-hubs/apache-kafka-configurations.md) ("Configuration not supported": "Kafka AdminClient for topic management", "Use Azure portal, CLI, or ARM templates instead"); [`dynamically-add-partitions.md`](https://github.com/MicrosoftDocs/azure-docs/blob/47d6a8b23699a34e1099a55a192a0595100989f9/articles/event-hubs/dynamically-add-partitions.md) ("Use the `AlterTopics` API"); [`includes/event-hubs-tier-limits.md`](https://github.com/MicrosoftDocs/azure-docs/blob/47d6a8b23699a34e1099a55a192a0595100989f9/articles/event-hubs/includes/event-hubs-tier-limits.md) (100 partitions for each event hub, 200 per PU, 100 event hubs per PU).
- Microsoft, [Namespaces - Delete](https://learn.microsoft.com/en-us/rest/api/eventhub/namespaces/delete?view=rest-eventhub-2024-01-01), API version 2024-01-01 (the sentence in T2).
- The role definition and the "up to 10 minutes" for a role change: owner plan, section 11.
- Runs and artifacts: 1.1, 1.2 and section 8, through `GET actions/runs/<id>`, `GET actions/runs/<id>/artifacts` and `GET actions/artifacts/<id>/zip`.

## 12. Reading list

```reading-list
base 6dbb2e043c4d4ee3c0ff0279a7c0a3ba0cf8f809
change src/Parchwell.LoadGen/SingleActionV2/ProbeV2Stage.cs
change src/Parchwell.LoadGen/SingleActionV2/ProbeV2Options.cs
change src/Parchwell.LoadGen/SingleActionV2/ProbeV2Worker.cs
change src/Parchwell.LoadGen/SingleActionV2/ProbeV2LimitCheck.cs
change tests/Parchwell.LoadGen.Tests/SingleActionV2/ProbeV2LimitCheckTests.cs
change charts/parchwell/templates/_probe-v2.tpl
change charts/parchwell/values.schema.json
change charts/parchwell/tests/test_probe_v2_chart.py
change infra/scripts/phase/probe_v2.py
change infra/scripts/phase/phase.py
change infra/scripts/phase/namespace_batch.py
change infra/scripts/phase/archive_nonledger.py
change infra/scripts/phase/registry.py
change infra/scripts/phase/tests/test_probe_v2.py
change infra/scripts/phase/tests/test_phase.py
change infra/scripts/phase/tests/test_namespace_batch.py
change infra/scripts/phase/tests/test_archive_nonledger.py
change infra/scripts/phase/tests/test_archive_inventory_integration.py
change infra/scripts/phase/tests/test_registry.py
change infra/scripts/phase/tests/test_workflow.py
change infra/scripts/phase/tests/test_probe_selections.py
change infra/ephemeral/variables.tf
change tests/Parchwell.Scenarios.Tests/ProbeV2DefinitionTests.cs
change scenarios/D01/expected.yaml
change scenarios/D03/expected.yaml
change docs/adr/ADR-003.md
change docs/adr/ADR-019.md
change docs/operations/single-action-contract.md
change docs/operations/chart-contract.md
change docs/operations/loadgen-contract.md
change docs/operations/probe-v2-smoke-contract.md
change docs/operations/archive-smoke.md
change docs/operations/scenario-contract.md
section src/Parchwell.LoadGen/SingleActionV2/ProbeV2Stage.cs lines 1-55
section src/Parchwell.LoadGen/SingleActionV2/ProbeV2Options.cs lines 76-110
section src/Parchwell.LoadGen/SingleActionV2/ProbeV2Worker.cs lines 20-160
section src/Parchwell.LoadGen/SingleActionV2/ProbeV2AdminCalls.cs lines 25-100
section src/Parchwell.LoadGen/SingleActionV2/ProbeV2Capture.cs lines 48-70
section src/Parchwell.Kafka/Statistics/KafkaNativeMetricParser.cs lines 165-182
section src/Parchwell.Kafka/Statistics/KafkaNativeMonitoringCapture.cs lines 335-385
section charts/parchwell/templates/_probe-v2.tpl lines 38-48
section charts/parchwell/templates/_probe-v2.tpl lines 76-82
section charts/parchwell/values.schema.json lines 664-680
section charts/parchwell/scenario-registry.json lines 661-711
section charts/parchwell/tests/test_probe_v2_chart.py lines 98-106
section infra/scripts/phase/probe_v2.py lines 12-72
section infra/scripts/phase/probe_v2.py symbol client_report
section infra/scripts/phase/probe_v2.py symbol admin_record
section infra/scripts/phase/probe_v2.py symbol ProbeV2.batch_3_selection
section infra/scripts/phase/probe_v2.py symbol ProbeV2.values
section infra/scripts/phase/probe_v2.py symbol ProbeV2.capture_shape
section infra/scripts/phase/probe_v2.py symbol ProbeV2.transfer
section infra/scripts/phase/probe_v2.py symbol ProbeV2.run_stage
section infra/scripts/phase/phase.py lines 165-178
section infra/scripts/phase/phase.py lines 561-573
section infra/scripts/phase/namespace_batch.py lines 28-65
section infra/scripts/phase/namespace_batch.py symbol NamespaceBatch.d01_outcome
section infra/scripts/phase/namespace_batch.py symbol NamespaceBatch.run_d01
section infra/scripts/phase/namespace_batch.py symbol NamespaceBatch.run_configuration
section infra/scripts/phase/namespace_batch.py symbol NamespaceBatch.finish_d01
section infra/scripts/phase/namespace_batch.py symbol NamespaceBatch.run_d03
section infra/scripts/phase/namespace_batch.py symbol NamespaceBatch.finish_d03
section infra/scripts/phase/namespace_batch.py symbol NamespaceBatch.run
section infra/scripts/phase/namespace_state.py symbol NamespaceState.observe
section infra/scripts/phase/archive.py lines 968-984
section infra/scripts/phase/archive_nonledger.py lines 14-26
section infra/scripts/phase/archive_nonledger.py lines 64-92
section infra/scripts/phase/archive_nonledger.py lines 192-215
section infra/scripts/phase/registry.py lines 228-236
section infra/scripts/phase/tests/test_namespace_batch.py lines 80-235
section infra/scripts/phase/tests/test_phase.py lines 2350-2425
section infra/scripts/phase/tests/test_registry.py lines 453-480
section infra/scripts/phase/tests/test_workflow.py lines 850-885
section infra/scripts/phase/tests/test_workflow.py lines 904-925
section infra/scripts/phase/tests/test_archive_nonledger.py lines 96-125
section infra/scripts/phase/tests/test_probe_selections.py lines 28-70
section infra/scripts/phase/tests/test_probe_selections.py lines 490-651
section infra/ephemeral/variables.tf lines 76-82
section infra/ephemeral/identity.tf lines 1-32
section infra/scripts/phase/tests/test_archive_inventory_integration.py lines 660-708
section infra/scripts/lifecycle/lifecycle.sh lines 156-162
section infra/scripts/lifecycle/install-tools.sh lines 1-30
section infra/scripts/lifecycle/check-offline.sh lines 390-425
section tests/Parchwell.Scenarios.Tests/ProbeV2DefinitionTests.cs lines 103-110
section tests/Parchwell.LoadGen.Tests/SingleActionV2/ProbeV2AdminCallsTests.cs lines 424-480
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol input_maps
section scenarios/A05/expected.yaml lines 1-86
section scenarios/D01/scenario.yaml lines 1-40
section docs/adr/ADR-002.md lines 1-17
section docs/adr/ADR-003.md line 17
section docs/adr/ADR-019.md heading ADR-019: The verifier is the only authoritative judge of a live run's captured evidence; its checks come from the item's decision rules; only checked evidence is published
section docs/adr/ADR-020.md line 30
section results/H02/2026-12-29.json lines 705-715
section docs/blueprint.md lines 672-681
section docs/operations/single-action-contract.md heading Fault records and client report
section docs/operations/single-action-contract.md heading D01 admin calls
section docs/operations/single-action-contract.md heading D01 and D03 runner records
section docs/operations/chart-contract.md line 139
section docs/operations/loadgen-contract.md line 258
section docs/operations/probe-v2-smoke-contract.md heading Dispatch and lifecycle
section docs/operations/archive-smoke.md line 93
section docs/operations/scenario-contract.md heading D01 definition
section docs/operations/dispatch-budget-gate.md heading Budget declaration syntax
section docs/operations/dispatch-budget-gate.md heading Rehearsal and counting rules
section docs/operations/verifier-mutation.md heading Full-suite check before publication
section docs/operations/probe-v2-runtime-limits.json lines 1-56
section docs/operations/probe-v2-batch-3-limits.json lines 1-5
section docs/agents/factory-planning.md heading Item lifecycle step 1: Plan and plan check
section docs/agents/factory-control.md heading Plan approval
section docs/agents/factory-scenarios.md heading Evidence pack
section .github/workflows/scenario.yml lines 948-1070
section scripts/dispatch-budget-gate.py lines 36-50
section scripts/decision-log.py lines 1-30
section AGENTS.md heading Hard safety rules
```

## 13. Open questions for Hari

**Q1. Do you approve the two expected outcomes of 3.3 and 3.4?** Recommended: yes. Three points are yours to judge:
- D01 is `contradicted` when CreateTopics or CreatePartitions works, because Microsoft's configuration page lists topic management with the AdminClient as not available. The strongest objection is that the page may mean "not supported" rather than "does not work". The file's limits say that the result does not claim support. The alternative is `undocumented`, because two Microsoft pages disagree. I prefer `contradicted`: the page makes a claim that a reader can test, and the calls either work or do not.
- D01 compares two identities that differ in role and in scope. `loadgen` holds Data Sender on one event hub, and `probe` holds Data Owner on the whole namespace. The file says that the result does not separate the two. It cannot be corrected after the merge without your decision.
- Both files were written after the smokes, so the expected result is no longer a prediction. They say so.

**Q2. Do you approve the batch run of section 7, with a cap of 2 runs, its budget line, and Data Owner for `probe` in it?** Recommended: yes. It takes 57 to 95 minutes (estimate, 2026-12-31). There is no new smoke: the limit stage would run in Azure for the first time in this batch, after the other measurements. If it fails, the second run is for D01 alone. This part needs your thumbs-up.

**Q3. Do you accept T1 to T4 of section 9 by name until the batch tests them?** Recommended: yes. T1 or T2 can cost a run or some environment time. T3 and T4 are stated in the result.

**Q4. May D01 be published although its private archive reports itself as incomplete, when the only gaps are "native capture incomplete" and, if the limit check did not apply, its Job that never started?** Recommended: yes. You allowed the same for A05. ADR-020 holds a publication on such a gap. By length, no report is missing (1.2), and the judge does not read that index. Any other gap comes back to you. The same answer covers D01 without public pod logs: the client report gives the errors and the log lines.

**Q5. Do you approve the ADR-019 change of 3.8?** Recommended: yes. The script, not the verifier, judges both items, and nothing independent compares the D01 client's settings with the baseline. The alternative is a verifier judge for D01. It would change mutation inputs, need mutation runs and wait for A05.

## 14. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract of section 3, a requirement of section 4 or the scope of section 2, when a test of `probe-batch-2`, A05 or A06 needs a different expected value, or when a file it must change turns out to be a mutation input. No work starts before Hari has answered Q1, Q2 and Q5.
