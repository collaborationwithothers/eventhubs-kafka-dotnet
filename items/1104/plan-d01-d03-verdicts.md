# Plan: D03 and D01 evidence packs and proposed verdicts (d01-d03-verdicts)

This plan publishes the one Azure batch run of D03 (200 partitions for each processing unit) and D01 (three Kafka admin calls). Two pull requests, each labelled `verdict`, each add a report, its data, a generator with its receipt, and one README row. The approved rules give `confirmed` for D03 and `contradicted` for D01; both verdicts and both merges are Hari's.

Revision: 2. Changes since revision 1 (`b4c9d18ed49d6936c615a340d199d0de7956db15`), all from its [plan check](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1104#issuecomment-8282779570):
- Finding 1: the D01 data file no longer says that the run did not capture the client versions (3.2, 13 (b)).
- Finding 2: 1.2 quotes the whole C0 log line, and the six pod GUIDs that R7 lets through are checked against a second file (R2, R7, 13 (e)).
- P2-1 to P2-4: the `azure_cli` value, more self-test cases, and two words in the reports. The reading list gains `archive.py`.

Base commit: `main` at `06558ef42cfd1c1b9e189495db31e7f16d4ddfcd`, which is also the commit that ran ("run head"). Every repository citation is read there. Plan branch `claude/1104-plan`. "Batch plan" means `items/1104/plan-d01-d03-batch.md` at `6cfd01dbc89d29ab21fc9c20b08c322b0b7e8714`.

**Read this first.**
- The evidence is complete for both items. No second run is needed, and none is allowed (1.1).
- D01 disagrees with Microsoft's configuration page. The report says that the calls work, not that Microsoft supports them.
- The D01 limit check ended at what would have been event hub 101. Microsoft documents 100 for one processing unit. The error names no limit, so the report calls the two consistent and claims no more.
- Three questions need Hari (section 10).

## 1. Goal and authority

The issue's `Outcome`, quoted:

> Two published results say what the three Kafka admin calls do on Event Hubs Premium and whether permission decides the answer, and whether Azure enforces 200 partitions on one processing unit and with what error.

The issue's `Acceptance criteria`, quoted, with where each is met:

| # | Criterion | Met by |
|---|---|---|
| 1 | For each of the three admin calls the result gives the client's answer and, from Azure's own listing, whether anything changed on the namespace. | D01 report, section 4 |
| 2 | The D01 result separates "not supported" from "not allowed", or says that it could not. | D01 report, section 5: the error texts do not separate them; the comparison of the two identities does |
| 3 | The D01 result does not claim an exact minimum permission unless a run shows it. | D01 row, opening and section 5 |
| 4 | If CreateTopics works, the conditional check ran within its three limits, and the result says which limit ended it. | D01 report, section 6: the first error ended it, at create 98 of at most 133, after 111.3 s of at most 30 minutes |
| 5 | The D03 result shows that the namespace held exactly 200 partitions before the last attempt, and gives Azure's answer to that attempt, whether it refused or accepted. | D03 report, section 4 |
| 6 | D01 and D03 did not change each other's starting state, and the evidence shows that state before each. | Table T2; both reports, section "Run validity and evidence" |
| 7 | The extra permission is granted only if the smoke showed that it matters, only on the temporary namespace, and only for the runs an approved plan names. | Condition as changed by [approval 8259114367](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1104#issuecomment-8259114367) point 2; the run is named by [approval 8276970858](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1104#issuecomment-8276970858) point 3 |
| 8 | Terraform remains the way this project creates topics. | No infrastructure or ADR change; the D01 report says it |
| 9 | Every Azure run is named, with its cap, in an approved plan or in a decision by Hari. | The same approval. This plan names no Azure run |
| 10 | Hari has approved each expected outcome before the dispatch, and each verdict after it. | The same approval, point 2, posted 08:27:34Z; the run was created 12:32:53Z on the same day. The merge of each pull request |

Goal. After both merges, `results/D03/` and `results/D01/` hold the evidence packs and README.md shows both verdicts.

### 1.1 The run

[Run 53138957306](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/53138957306): `scenario.yml`, scenario `probe-batch-3`, `run_kind` `batch`, `items` `D01,D03`, event `workflow_dispatch`, ref `main`, attempt 1, head the run head, conclusion `success`, created 2027-01-01T12:32:53Z, updated 2027-01-01T13:53:36Z (`GET actions/runs/53138957306`, read 2027-01-01). The three artifacts were downloaded on 2027-01-01 with `GET actions/artifacts/<id>/zip`. Each ZIP's SHA-256 equals the `digest` GitHub lists. All expire at 2027-04-01T12:32:54Z.

| Artifact ID | Name | SHA-256 of the ZIP |
|---|---|---|
| 18405255896 | `probe-batch-candidates-53138957306-1` | `084a5a79025be3ac6acd3494dbde9b2caadca8dfb4c7cc1397dd6e45d1b59497` |
| 18404423559 | `probe-batch-pods-53138957306-1` | `375d3c215aacf01595eca13a103587664d62953ad266b3ffd5ccf332fdce229e` |
| 18405490578 | `probe-batch-archive-53138957306-1` | `28963948d90a606786338a09a485b26e0d867a5c5a288c7797b8e6ced9d93edf` |

Job logs, from `GET actions/jobs/<id>/logs` on 2027-01-01:

| Job | Window (UTC) | File and SHA-256 |
|---|---|---|
| 164552316826 `batch` | 12:53:36 to 13:52:39 | `batch.log` `6208dfbec693ec2758d439d5218d6dc4e679f53235249c90962686b64e296fa0` |
| 164579890540 `batch-stop` | 13:52:44 to 13:53:36 | `stop.log` `74069ddb48b43ba78ae1001973dba63cd8c4eec84eb3cebaf4ee18fd5867d89f` |

With colour escapes stripped, `batch.log` holds: line 1486 `probe_namespace_owner` and `will be created`; 1494 `Azure Event Hubs Data Owner`; 1610 `azurerm_eventhub_namespace.this[0` and `will be created`; 1613 `capacity` 1; 1622 `uksouth`; 1624 the namespace `name`; 1626 `public_network_access_enabled` false; 1627 `resource_group_name`; 1628 `Premium`; 4367 `Destroy complete! Resources: 41 destroyed.` `stop.log` line 343 holds `aks_stopped`.

[Control action 8282515994](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1104#issuecomment-8282515994) records that no further D01 or D03 batch run comes under the approval. Its table agrees with what follows.

### 1.2 What the run holds (recomputed by this session's script, 2027-01-01)

`d01-outcome.json` and `d03-outcome.json` are byte-equal in the candidates and the pods artifact. Both have `complete` true and `reasons` empty.

**Table T1. D01 calls.** Each configuration has five repeats, each with a fresh client. Times are `elapsed_ms` of repeats 1 to 5 in `client-report.json`.

| Configuration | Identity | Call | Answer, all five repeats | Azure's listing before, then after | Times (ms) |
|---|---|---|---|---|---|
| C0 | `loadgen` | CreateTopics | code -195, local: `Failed while waiting for response from broker: Local: Broker transport failure` | 3 hubs, 68 partitions; the same | 800, 440, 276, 344, 286 |
| C1 | `loadgen` | CreatePartitions | code -1, broker: `Unknown broker error` | 4 and 69; the same | 943, 252, 324, 298, 535 |
| C2 | `loadgen` | DescribeConfigs | succeeded | 3 and 68; the same | 1442, 153, 301, 283, 404 |
| C3 | `probe` | CreateTopics | succeeded | 3 and 68; 8 and 73, with `d01-create-r1` to `-r5` | 1816, 1434, 1613, 1162, 1333 |
| C4 | `probe` | CreatePartitions, to 2, 3, 4, 5 and 6 | succeeded | 4 and 69; 4 and 74, `d01-partitions` from 1 to 6 | 594, 458, 376, 342, 372 |
| C5 | `probe` | DescribeConfigs | succeeded | 3 and 68; the same | 1453, 221, 352, 292, 274 |

- **Identities** (`infra/ephemeral/identity.tf` lines 3, 6 and 28). `loadgen`: Azure Event Hubs Data Sender on `document-events`. `probe`: Azure Event Hubs Data Owner on the namespace, and Data Receiver on `document-events`. The control message of C3, C4 and C5 was delivered.
- **Order.** C2, C5, C3, C4, C0, C1. So `probe` succeeded first and `loadgen` failed afterwards, on the same namespace.
- **A difference between the identities besides the role.** The C0 to C2 pods ran on node `aks-loadgen-12846443-vmss00002i`, the C3 to C5 and limit pods on `aks-workload-29100019-vmss00002i`. DescribeConfigs worked from both.
- **C0 log.** One line in each repeat: `FAIL [thrd:sasl_ssl://<namespace>.servicebus.windows.net:9093/0]: sasl_ssl://<namespace>.servicebus.windows.net:9093/0: Disconnected: connection reset by peer (after <n>ms in state UP)`, with `<namespace>` as the report writes it, and n 188, 64, 25, 120, 77. No other D01 repeat has a log line, and none has a client error.
- **Offer.** Each of the six `action` Jobs recorded the same offer: CreateTopics versions 0 to 7, CreatePartitions 0 to 1 and DescribeConfigs 0 to 2.
- **DescribeConfigs** returned the same four entries in all ten repeats: `retention.ms` `604800000`, `cleanup.policy` `delete`, `message.timestamp.type` `LogAppendTime`, `message.timestamp.difference.max.ms` `7776000000`.
- **Judge.** `permissions`: `decides`, `decides`, `not_needed`. `permission_answer` is `unclear`: it speaks about the `loadgen` errors alone. `security_finding` false.
- **Limit check.** `complete`, `ended_by` `error`. Creates 1 to 97 succeeded, in 974 to 1859 ms each. Create 98 ended after 546 ms, 111324 ms into the check, with code 44, broker, `Broker: Policy violation`. Azure's listing then showed 100 hubs and 165 partitions, with `d01-limit-001` to `-097`.
- **Broker connections** (`brokers` in state `UP`): 2 in C2 repeat 1, and 1 in every other attempted repeat and in the limit check. In C0 that broker has `connects` 2 and `disconnects` 1.
- **Pods.** Seven, all `Succeeded`, `Completed`, exit code 0, 0 restarts.

**D03.** Five cycles, each `complete`. In each, Azure's listing showed 3 hubs and 68 partitions at the start, 5 and 200 when full (fills of 100 and 32), 5 and 200 about 60 s after the attempt, and 3 and 68 when clean. Each attempt asked for one hub with one partition and was `refused`: `Conflict`, `MessagingGatewayForbidden`, 883 or 884 bytes. The five messages are equal after the tracking ID, the hub name and the timestamp are replaced. Each contains `Maximum allowed partitions per processing unit: 200. Current processing units: 1. Current partition count: 200.` Azure's own timestamps: 13:31:18, 13:33:42, 13:36:06, 13:38:35, 13:41:06.

**Table T2. The state between the parts** (`observed_unix_ms`, UTC). All four listings show exactly the three Terraform hubs: 32, 4 and 32 partitions.

| Listing | Time | Separates |
|---|---|---|
| `d01-end` | 13:31:07.861 | the D01 calls from D03 |
| `d03-r1-start` | 13:31:08.791 | |
| `d03-r5-clean` | 13:42:16.704 | D03 from the limit check |
| `d01-limit-before` | 13:42:17.729 | |

**Identifier check** ([8280819302](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1104#issuecomment-8280819302) point 2). This session read every text in the seven D01 client reports. There are 11 error texts of three kinds (those of T1 and the limit check) and the five C0 log lines. None holds a GUID, a resource group, a namespace name or an IP address. The implementer repeats the check (R7).

### 1.3 The archive

`archive-receipt.json` has `archive_complete` false, `completion` null and six gaps, all `monitoring_incomplete`, boundary `native capture incomplete`, one for each D01 `action` Job. The limit Job has none. The manifest, SHA-256 `61f5664976db054564f3028c2050c9d668e74248ef7aced48541a18e65017695`, has 73 expected and 73 verified objects. All 21 D03 files are among them.

- **D01.** Approval 8276970858 point 5 allows its publication with exactly these gaps, and without public pod logs. Batch plan 1.2 says what is known: by length only, one client of five in each unit has one unknown diagnostic, and no report is missing. This plan does not establish the cause.
- **D03.** That point names D01 only. The receipt covers the whole run, and docs/adr/ADR-020.md line 30 holds a publication on an archive gap. So D03 needs its own answer (Q1).

`archive_pack.verify_pack` with `archive.verify_controls`, run by this session at the run head on the manifest's `run`, the manifest, the receipt and an empty marker, gives `complete` false, the run's identity in `missing`, `invalid` `["provided[0]: invalid controls or context mismatch"]` and the other lists empty.

### 1.4 Mutation cover

The verifier judged neither item (docs/adr/ADR-019.md, "For D01 and D03 only"). Batch plan section 8 still asks for a passing `full` mutation run that covers `main` at the time of each verdict.

| | Run | Commit | Result | Summary artifact and ZIP SHA-256 |
|---|---|---|---|---|
| `fast` | [53011355368](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/53011355368) | `693150850a454aab2585b3362f84f9e4f2c12c08` | 14162 of 17663, complete, passed | 18350994049, `4252cc85049ffce8d4b87325cbd0120592b49cac07b3f97a641987745e9f8d35` |
| `full` | [53019386448](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/53019386448) | `f99bb8f1fbe351720942df7e3221b6f68dcecf18` | 14162 of 17663, complete, passed; `prove` `equivalent` ([record](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1103#issuecomment-8266274786)) | 18361670502, `80118023a263445c07d3754cff8ade4b31c99c22514ee1f628cdc5e22c79e2e1` |

`input_maps` of `c5_runtime.py` is equal at both commits and at the base commit: 448 shared inputs and 40 targets (run by this session). So the pair covers `main` today. It stops covering it when #1184 or the A06 work merges ([8281433681](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1061#issuecomment-8281433681)). R8 handles that. Two commits for one pair were allowed for A05 only (Q2).

### 1.5 Authority, in creation order

Read on 2027-01-01 through GitHub REST and `python3 scripts/decision-log.py --issue 1104 --issue 1099` (exit 0).
- The issue body of #1104, split entry 3 of #1099; its predecessors have merged (batch plan, section 1).
- Decisions 8188989593, 8189109726 and 8189140610 on #1099, adopted by [approval 8234386497](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1104#issuecomment-8234386497) point 6. Its point 3: a script on the runner judges both items.
- [Approval 8259114367](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1104#issuecomment-8259114367): the role. 8259141305 is a duplicate without a thumbs-up; this plan does not use it.
- [Approval 8276970858](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1104#issuecomment-8276970858), thumbs-up reported: both expected outcomes, the run, D01's archive gaps, and the ADR-019 exception. Batch plan section 8 gives the two verdict pull requests to this plan, "one for each item".
- Decisions [8280819302](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1104#issuecomment-8280819302) and [8280824285](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1104#issuecomment-8280824285): the D01 client report stays as built, and the verdict session checks it by hand before it commits it.
- Decisions 8245182038, 8245743374, 8250016394, 8250016643 and 8259117882 concern work that is finished.
- docs/agents/factory-scenarios.md "Evidence pack"; ADR-019; ADR-020; AGENTS.md "Verdict integrity".

Approval route. Reserved to Hari (docs/agents/factory-control.md "Plan approval", reserved items 2 and 3). The plan names no run that uses `parchwell-scenarios`, so its approval needs no thumbs-up.

## 2. Scope

Two pull requests, both labelled `verdict`, in this order. Each merges green on its own. The second starts from `main` after the first has merged, because both change README.md. WHEN Hari answers Q1 with no, pull request 2 goes first and pull request 1 does not open until he decides otherwise.

| | Pull request 1: `d03-verdict` | Pull request 2: `d01-verdict` |
|---|---|---|
| Branch | `claude/1104-d03-verdict` | `claude/1104-d01-verdict` |
| New | `results/D03/2027-01-01.json`, `results/D03/2027-01-01.md` | `results/D01/2027-01-01.json`, `results/D01/2027-01-01.md` |
| New | `docs/operations/evidence/issue-1104-d03-verdict/make_results.py` and `receipt.md` | `docs/operations/evidence/issue-1104-d01-verdict/make_results.py` and `receipt.md` |
| Changed | README.md, the D03 row (line 51) only | README.md, the D01 row (line 49) only |

The date is the UTC date of the run's creation, as in the precedents.

Must not change: everything else, in particular `scenarios/`, every existing file under `results/`, `docs/adr/`, `docs/blueprint.md`, `docs/traces/`, `src/`, `tests/`, `infra/`, `charts/`, `.github/` and `scripts/`. docs/blueprint.md needs no correction: line 148 (200 per PU) agrees with D03, line 609 (the two Microsoft pages disagree) stays true, and line 682 (the D01 note) is a rule that was followed.

## 3. External contracts

### 3.1 README.md rows (Q3)

The one line that starts `| D03 |` becomes exactly:

```
| D03 | Namespace partition quota | On a Premium namespace with one processing unit that held exactly 200 partitions, Azure refused one more event hub with one partition in all five cycles. The error was `Conflict` with the code `MessagingGatewayForbidden`, and its text names the maximum of 200 partitions per processing unit. Azure's own listing still showed 200 partitions afterwards. The attempts were Azure management calls: no Kafka client took part, and two or more processing units were not tested. | confirmed | [Report](results/D03/2027-01-01.md) |
```

The one line that starts `| D01 |` becomes exactly:

```
| D01 | Kafka topic management APIs | With Azure Event Hubs Data Owner on the namespace, the Kafka calls CreateTopics and CreatePartitions worked five times out of five each, and Azure's own listing showed the changes. With Data Sender on one event hub both failed and changed nothing: the connection was reset on CreateTopics, and CreatePartitions got `Unknown broker error`. Neither error says whether the call was not allowed or not supported. DescribeConfigs worked for both identities. In a further check 97 more topics were created, which made 100 event hubs, and the next create got `Broker: Policy violation`, which names no limit. This shows neither the minimum permission nor that Microsoft supports the calls. | contradicted | [Report](results/D01/2027-01-01.md) |
```

Every other byte of README.md stays.

### 3.2 The JSON files

UTF-8, `json.dumps(..., indent=2, ensure_ascii=True)` plus one final newline. Two top-level keys, in this order: `publication`, `run_files`.

`run_files` is a list in the order given here. Each entry has `path` (inside the pods artifact), `artifact_id` 18404423559, `sha256` of the file's bytes, and `content`, the file unchanged as a JSON value.
- **D03, 22 files:** `d03-outcome.json`; `namespace-state-d01-end.json`; `namespace-state-d03-r<n>-start.json`, `-full`, `-after` and `-clean` for n 1 to 5.
- **D01, 30 files:** `d01-outcome.json`; `namespace-state-d01-c<n>-before.json` and `-after` for n 0 to 5; `namespace-state-d01-end.json`; `namespace-state-d03-r5-clean.json`; `namespace-state-d01-limit-before.json` and `-after`; `admin.json` of the six `action` Jobs, C0 to C5; `client-report.json` of the same six and of the `d01-c3-limit` Job.

`publication` has these keys in this order. "Both" means both files.

| Key | In | Value |
|---|---|---|
| `item` | both | `"D03"` or `"D01"` |
| `workload` | both | D03 `"none"`; D01 `"synthetic"` |
| `run` | both | `workflow_run_id`, `attempt`, `event`, `ref`, `head_sha`, `created_at`, `conclusion`, `run_kind`, `items`, `run_id` `"probe-53138957306-1"` |
| `expected_outcome` | both | `path` and `sha256`, from R1 |
| `scenario_definition` | both | D01 `path` and `sha256`; D03 null, because D03 has none (approval 8234386497 point 3) |
| `proposed_verdict`, `rule` | both | from R3. `rule`: D03 `"scenarios/D03/expected.yaml verdict.confirmed: H_partition_limit holds."`; D01 `"scenarios/D01/expected.yaml verdict.contradicted: H_create_topics or H_create_partitions holds."` |
| `hypotheses` | both | each hypothesis of the file with `holds`, `contradicted` or `undecided` |
| `cycles` | D03 | for each cycle: `cycle`, `status`, `reasons`, `before` and `after` (each `event_hub_count`, `partition_count`), `attempt_outcome`, `status_text`, `code`, `azure_timestamp` |
| `calls` | D01 | for each configuration: `identity`, `call`, `answer`, `changed`, `listing_disagrees`, `control`, `before` and `after` counts, and five `repeats` of `repeat`, `answer`, `code`, `origin`, `reason`, `elapsed_ms` |
| `identities` | D01 | `loadgen` and `probe`, each a list of `role` and `scope` for its Event Hubs roles, scopes as `"event hub document-events"` or `"namespace"` |
| `limit_check` | D01 | `ended_by`, `created`, `listed`, `error`, `ended_ms`, and `bounds` of `maximum` 133 and `window_ms` 1800000 |
| `part_boundaries` | both | the four listings of T2: `label`, `observed_utc`, `event_hub_count`, `partition_count` |
| `judge` | both | `path` `"infra/scripts/phase/namespace_batch.py"`, `commit`, `decision` the URL of approval 8276970858, `verifier_ran` false |
| `broker_connection_counts` | both | D01 for each configuration five numbers, and `limit_check` one; D03 `"not_applicable"` |
| `adr012_counts` | both | `"not_applicable"` |
| `validity` | both | the outcome's `complete` and `reasons`; D01 also, for each of the seven Jobs, its pod JSON path, `node`, `phase`, `reason`, `exit_code`, `restart_count`, start, finish, and `pod_log` null; D03 `pods` `"not_applicable"` |
| `archive` | both | `archive_complete` false, the six `gaps` as the receipt gives them, `expected_objects` 73, `verified_objects` 73, the manifest's SHA-256, `gaps_of_this_item` (D03 0, D01 6), `gap_cause` `"not known"`, and `publication_decision`: D01 the URL of approval 8276970858, D03 the URL of Hari's approval of this plan |
| `environment` | both | `namespace_sku` `"Premium"`, `processing_units` 1, `region` `"uksouth"`, `public_network_access_enabled` false; D01 also `node_size` `"Standard_D4ds_v5"` and `node_size_source` `"inferred from infra/cluster/aks.tf at the run head; not captured by the run"`; D03 `node_size` `"not_applicable"` |
| `versions` | both | D01 `confluent_kafka` `"2.16.0"`, `librdkafka` `"2.16.0"`, `versions_source` `"Directory.Packages.props and src/Parchwell.LoadGen/packages.lock.json at the run head; the run recorded the versions in its private capture, not in a public artifact"`, and the loadgen image digest from the manifest; D03 `azure_cli` `"2.94.1"`, from `transport_versions` of the manifest, and `event_hubs_api_version` `"2024-01-01"` |
| `timings` | both | the two job windows of 1.1 |
| `mutation_acceptance` | both | `fast` and `full`, each with `run`, `commit`, `suite`, `measurement_complete`, `break_passed`, `numerator`, `denominator`, `summary_zip_sha256`; `full` also `prove` and `source`; `inputs_equal` true; `judge_covered` false |
| `not_tested` | both | the items of the report's "Not tested", as strings |
| `inputs` | both | one entry for each pinned input of R1: `name`, `source`, `sha256` |

### 3.3 `results/D03/2027-01-01.md`

The first line is exactly:

```
# D03: Azure refused partition 201 on a Premium namespace with one processing unit, in all five cycles
```

Then an empty line and exactly this paragraph:

```
In run 53138957306 a Premium namespace with one processing unit held exactly 200 partitions in five event hubs, and Azure refused to create one more event hub with one partition, in all five cycles. Each refusal was `Conflict` with the code `MessagingGatewayForbidden` and the text "Maximum allowed partitions per processing unit: 200.", and Azure's own listing still showed 200 partitions about 60 s later, so the proposed verdict is `confirmed`. The attempts were Azure management calls and no Kafka client took part; a namespace with two or more processing units was not tested.
```

Then an empty line and ``Proposed verdict: `confirmed`.`` on its own line. Then these sections, in this order. Each says at least what is listed.

1. `## In plain words`. One sentence each on what a partition and a processing unit are. What an operator sees: a create is refused with a text that names the limit, the current count and the remedy, more processing units. Partitions count across all event hubs of the namespace, so a small new event hub can fail because of large old ones.
2. `## What was tested`. One cycle, step by step: 3 hubs with 68 partitions, fills of 100 and 32, the attempt, the listing about 60 s later, the deletes. Five cycles, one after another, on one namespace. The expected outcome was approved before the run, and was written after one unpublished smoke cycle.
3. `## What Microsoft says`. S3 of section 9.
4. `## Results by cycle`. For each cycle: the listing before, the attempt, Azure's answer with its timestamp, the listing after. The full refusal text once, as `d03-outcome.json` holds it.
5. `## Hypothesis`. Its question and `holds_when` quoted from `expected.yaml`, the values read, the outcome.
6. `## Run validity and evidence`. Completion of each cycle; table T2; that no pod, no Kafka client, no broker count and no ADR-012 count applies, and that they are absent, not zero; that the runner script judged the item and no verifier ran, with the ADR-019 link; links to the artifacts and job logs with their expiry; cleanup. The archive: `archive_complete` is false for the run, its six gaps belong to D01 Jobs, all 21 D03 files are verified, this pack does not claim complete retained evidence for the run, and Hari's answer to Q1.
7. `## Environment, versions and mutation acceptance`. The facts of 1.4, that they do not cover this judge, and Hari's answer to Q2.
8. `## Not tested`. Two or more processing units; the limit of 100 partitions for one event hub; adding partitions to an existing event hub at the limit; a create through Kafka at 200 partitions; another tier.
9. `## Sources`.

### 3.4 `results/D01/2027-01-01.md`

The first line is exactly:

```
# D01: Kafka CreateTopics and CreatePartitions worked on Event Hubs Premium with Azure Event Hubs Data Owner, and failed with Data Sender on one event hub
```

Then an empty line and exactly this paragraph:

```
In run 53138957306 on Event Hubs Premium, an identity with Azure Event Hubs Data Owner on the namespace created event hubs with the Kafka call CreateTopics and added partitions with CreatePartitions, five times out of five each, and Azure's own listing showed both changes. Microsoft's configuration page lists "Kafka AdminClient for topic management" as not supported, so the proposed verdict is `contradicted`; this says what the calls do, not that Microsoft supports them. An identity with Data Sender on one event hub failed at both calls and changed nothing, with errors that name neither a missing permission nor a missing feature, so permission decided the answer here, but the minimum permission is not known.
```

Then an empty line and ``Proposed verdict: `contradicted`.`` on its own line. Then these sections, in this order. Each says at least what is listed.

1. `## In plain words`. One sentence each on the admin client, an event hub as a Kafka topic, and the two roles. What a developer sees: with too little permission CreateTopics looks like a network fault and CreatePartitions like a server fault. Neither text mentions permission.
2. `## What was tested`. The six configurations with identity, role, scope and call; five repeats, each with a fresh client; the run order and why it separates time from permission; the synthetic control message. The expected outcome was approved before the run, and was written after two unpublished smokes with the same calls.
3. `## What Microsoft says`. S1 and S2 of section 9: the two pages disagree, and the configuration page says it twice. The report says that it tested CreatePartitions, and that the partitions page writes `AlterTopics`.
4. `## Results by call`. Table T1; the C0 log line; the offered versions; the four DescribeConfigs entries.
5. `## Permission`. `H_permission` holds. Two things are kept apart. The error texts: neither says not supported, and neither says not allowed. The comparison: the same calls worked for the other identity on the same namespace, so the service does support them technically. Then the limits: the identities differ in role and in scope, and ran on different nodes; the minimum permission is not shown; that the reset connection is how the service rejects the call is an inference from the log line.
6. `## Limit check`. 97 creates, 100 event hubs and 165 partitions listed, the error of create 98, and the time. It says that the first error ended the check, before 133 topics and 30 minutes. It says that create 98 would have been event hub 101, and that Microsoft documents 100 for one processing unit (S3). It says that the two are consistent, that the error names no limit, and that the check therefore does not prove that limit. It links the [D05 report](../D05/2026-10-27.md), which stays `untestable`.
7. `## Hypotheses`. All three, each with its question and `holds_when` quoted from `expected.yaml`, the values read and the outcome; that `H_permission` does not select the verdict.
8. `## Run validity and evidence`. Completion; T2; the broker counts with this definition: "The count is the number of `learned` or `configured` brokers in state `UP` in the statistics report that `client-report.json` uses. It is a lower bound: a connection opened and closed between reports may be unseen."; that C0 shows two connection attempts and one disconnect; that no independent check compared the client's settings with the baseline; that the runner script judged the item (ADR-019 link); that ADR-012 counts do not apply and are absent, not zero; the seven Jobs with pod JSON paths; that no public pod log exists and the client reports hold the errors and log lines; links to artifacts and job logs with their expiry; cleanup. The archive: false, six gaps, cause not known, batch plan 1.2's inference labelled as one, that this pack does not claim complete retained evidence, that the judge does not read the affected index, and approval 8276970858 point 5.
9. `## Environment, versions and mutation acceptance`. As for D03, with node size and client versions stated as read from the repository, and that the run recorded the versions only in its private capture.
10. `## Not tested`. Any role between the two; Data Owner on a smaller scope; DeleteTopics and AlterConfigs; other client libraries; another tier; whether Microsoft supports the calls. It ends with: Terraform remains the way this project creates topics (ADR-002 link).
11. `## Sources`.

Both reports carry every `limits` line of their `expected.yaml` in substance, and give no advice that the run does not support. The smokes are mentioned only as the files' own `limits` do, without a value from them.

### 3.5 Generators

Each `make_results.py` uses the Python 3 standard library only and runs as `python3 -I`. `--inputs DIR` checks everything and writes the two results files and the README row. `--check --inputs DIR` renders in memory, compares the two results files byte for byte and the README row, prints `PASS check` and exits 0, or names each difference and exits 1. It reads the old README row from the plan's base commit with `git show`, so `--check` still works after the merge. `--self-test --inputs DIR` runs the cases of section 6 and prints `PASS self-test: <n> predicate checks`, or the failing case and exits 1. A failed check prints `FAIL <check>: <reason>`, exits 1 and writes nothing. It reads no network. The inputs are not committed.

### 3.6 `receipt.md`

How each pack was produced: this plan revision and its approval; the inputs with hashes and sources; the commands with their output; the `verify_pack` result of 1.3; the mutation evidence; the sources read, with date and tool; for D01, who made the check of R7, when, and its result; every typed value that `--check` does not guard; and the cases no input can reach.

## 4. Requirements

Each applies to both pull requests, for the item of that pull request, unless it names one.

- **R1 Inputs.** WHEN the generator runs, THEN it checks the SHA-256 of the three ZIPs and two job logs of 1.1 and the two summary ZIPs of R8. It reads `scenarios/<ID>/expected.yaml` at the run head with `git show`: D01 `3406da73070c3c826a0320d69da22a0056a921f6a7056e79edd4217aeb9a1797`, D03 `433c8b43e59a8f37357c7a47d649b97e38dd9744b01b9b9e392ce15e76cce9f3`, and `scenarios/D01/scenario.yaml` `706afc74200ecae1e12623141ce6a0762d2de015ea40e49a28883cc82a054265`. WHEN a file is missing, a hash differs, or a job log value of 1.1 differs, THEN it fails naming it.
- **R2 Validity.** The generator fails WHEN any of these is false:
  - the outcome file is byte-equal in both artifacts, and has the run ID and the run head;
  - every run file has the run ID and the run head, and every `admin.json` and `client-report.json` its Job's name;
  - D01: `security_finding` is false, `run_order` is C2, C5, C3, C4, C0, C1, the seven pods ended as 1.2 states, and the `pod_uid` of each `admin.json` equals `metadata.uid` in the `pods.json` of its Job;
  - the receipt and the manifest have the values of 1.3, with exactly the six gaps;
  - D03: the manifest lists 21 D03 files as `verified`.
- **R3 Assessment.** The generator applies `expected.yaml` itself. The first case that applies gives the result.
  - D03: (1) `complete` is not true, or there are not five cycles: no verdict, `undecided`. (2) In every cycle the `full` listing shows 5 and 200, the attempt is `refused`, its message contains `Maximum allowed partitions per processing unit: 200.`, and the `after` listing shows 5 and 200: `confirmed`, `holds`. (3) In every cycle `full` shows 5 and 200, the attempt is `accepted`, and `after` shows 6 and 201: `contradicted`, `contradicted`. (4) Otherwise: no verdict, `undecided`.
  - D01, each of `H_create_topics` (C3) and `H_create_partitions` (C4): `holds` WHEN the answer is `succeeded` and `listing_disagrees` is false; `contradicted` WHEN the control is `delivered`, no repeat is `succeeded` and `changed` is false; otherwise `undecided`. `H_permission`, from the `permissions` answers for CreateTopics and CreatePartitions: `holds` WHEN both are `decides`; `contradicted` WHEN one is `not_needed`, `no_effect` or `changes_error`; otherwise `undecided`.
  - D01 verdict: (1) `complete` is not true: no verdict, all three `undecided`. (2) `H_create_topics` or `H_create_partitions` is `undecided`: no verdict. (3) One of the two holds: `contradicted`. (4) Both are `contradicted`: `confirmed`. `H_permission` never selects it.
- **R4 Independent sources.** The generator fails WHEN a listing does not hold exactly the hubs and partitions that 1.2 states for its label; WHEN, for D01, the `code`, `origin` and `reason` of a repeat in the outcome differ from `error` in that Job's `client-report.json`, or an answer is `succeeded` while the report's `result` is not `success`; or WHEN the limit check's `error` differs from the limit Job's client report, or the `d01-limit-` hubs listed are not `001` to `created`.
- **R5 Outcome.** The generator holds T1, T2, the limit check, the offers, the entries, the broker counts and the D03 facts of 1.2 as typed constants. WHEN a recomputed value differs, or R3 does not give `confirmed` for D03, or `contradicted` with three times `holds` for D01, THEN it fails naming the value. The literal texts of section 3 assume this outcome.
- **R6 README.** WHEN README.md at the base commit does not hold exactly one line that starts `| <ID> |`, or it is not `| D03 | Namespace partition quota | Unpublished. | - | [Inventory](docs/blueprint.md#frozen-inventory) |` or `| D01 | Kafka topic management APIs | Unpublished. | - | [Inventory](docs/blueprint.md#frozen-inventory) |`, THEN it fails. In write mode, WHEN the working file holds neither the old nor the new row exactly once, THEN it fails.
- **R7 Identifiers.** WHEN a rendered results file holds the namespace name or the resource group name, both read from `batch.log` lines 1624 and 1627, an IPv4 address, `azurecr`, `core.windows.net`, or a GUID other than the six `pod_uid` values that R2 checked, THEN the generator fails. WHEN, for D01, an error text in a client report is not one of the three of 1.2, or a log line does not match in full the C0 line of 1.2, n being digits, THEN it fails. Before the D01 files are committed, the session also reads every error text and log line of the seven client reports itself and records the result in the receipt. WHEN it finds an identifier, THEN it commits nothing and hands off to Hari.
- **R8 Mutation cover.** The pair is that of 1.4 while `input_maps` at both its commits equals `input_maps` at `origin/main`. The session compares them when it starts and again before it marks the pull request ready. WHEN they differ, or Hari answers Q2 with no, THEN it uses the newest `fast` and `full` pair that a `## Control action` records with `prove` `equivalent`, both on one commit, whose inputs equal those of `origin/main`; the run, commit, counts and hashes in the files follow from it. WHEN there is no such pair, THEN the pull request does not open or is not marked ready, and the session hands off (section 11). WHEN a summary lacks `measurement_complete` true, `break_passed` true or an empty `incomplete_reasons`, or names another `suite` or commit, THEN the generator fails.
- **R9 Pull request.** The description follows the template and docs/agents/pull-requests.md rule 7. "Least sure about" lists at least: for D03, Hari's answer to Q1; for D01, that the identities differ in role, scope and node, that the limit check's error names no limit, and the unknown cause of the archive gaps. The session applies the label `verdict` when it creates the pull request and leaves the merge to Hari.

## 5. Invariants and safety rules

- No expected outcome, scenario file or verdict rule changes. A result that differs from R5 is a finding for Hari, never a reason to edit a rule or a value.
- No value of a smoke is published.
- No agent session reads Azure or the private archive (AGENTS.md hard safety rule 3). Neither pull request dispatches a workflow.
- No line of a job log is quoted in a published file: the logs hold principal IDs (AGENTS.md hard safety rule 7).
- ASCII punctuation, metric units, one idea per sentence (AGENTS.md "Writing standards").

## 6. Test map

`--self-test` covers each row for its item. Each case takes this run's values for everything it does not name. This session ran the rows marked * with scratch code on the run's files, and got these outcomes.

| Requirement | Item | Case | Expected |
|---|---|---|---|
| R1 | both | a synthetic input whose SHA-256 equals its pin; one byte changed; missing | accepted; fails; fails, naming the file |
| R1 | both | the log lines with `capacity` 2; with `public_network_access_enabled` true; without `Destroy complete! Resources: 41 destroyed.`; without `aks_stopped`; `expected.yaml` with one byte changed | fails, each |
| R2 | both | the outcome of one artifact with one byte changed; a run file with another `run_id`; with `source_commit` `f99bb8f1fbe351720942df7e3221b6f68dcecf18` | fails, each |
| R2 | both | a receipt with five gaps; with seven; with `archive_complete` true; a manifest with 72 verified objects; with one byte changed | fails, each |
| R2 | D01 | `security_finding` true; `run_order` C0 to C5; exit code 137; restart count 1; a client report with another `job_name`; an `admin.json` whose `pod_uid` differs from its `pods.json` | fails, each |
| R2 | D03 | a manifest in which one D03 file is not `verified` | fails |
| R3 | D03 | this run * | `confirmed`; `holds` |
| R3 | D03 | all five attempts `accepted`, each `after` 6 and 201 * | `contradicted`; `contradicted` |
| R3 | D03 | `complete` false *; four cycles *; cycle 3 alone accepted *; the message of cycle 2 `Quota exceeded.` *; `full` of cycle 4 with 199 partitions *; with 201 *; cycle 4 refused but `after` 6 and 201 * | no verdict, `undecided`, each |
| R3 | D01 | this run * | `contradicted`; three times `holds` |
| R3 | D01 | C3 `other_error`, control `delivered`, unchanged *; the same for C3 and C4 * | `contradicted` with `H_create_topics` `contradicted`; `confirmed` with both `contradicted` |
| R3 | D01 | C3 `other_error` with control `failed` *; C3 `other_error` with `changed` true *; C3 `listing_disagrees` true *; C4 `mixed` * | no verdict, that hypothesis `undecided`, each |
| R3 | D01 | `complete` false * | no verdict, all three `undecided` |
| R3 | D01 | `permissions` for CreateTopics `not_needed` *; `unproven` * | `contradicted` each, with `H_permission` `contradicted`; `undecided` |
| R3 | D01 | `permissions` for CreatePartitions `no_effect` *; `changes_error` * | `contradicted`, with `H_permission` `contradicted`, each |
| R4 | both | all listings of this run * | accepted |
| R4 | D03 | `d03-r2-full` with fills of 99 and 33 partitions | fails, although the total is 200 |
| R4 | D01 | a repeat whose `reason` differs from its client report; C4's `after` with `d01-partitions` at 5; the limit listing without `d01-limit-050` and with `d01-limit-098` | fails, each |
| R4 | D01 | C1 repeat 1 `code` -2; its `origin` `local`; C3 repeat 1 `succeeded` with `result` `error` in its client report; `limit_check.error.code` 43 with 44 in the limit Job's client report | fails, each |
| R5 | D01 | C0 repeat 1 `elapsed_ms` 799, 800, 801 | fails, accepted, fails |
| R5 | D01 | `created` 96 with 96 listed; C2 repeat 1 with one broker `UP`; one config entry changed | fails, each |
| R5 | D03 | five `accepted` cycles as above | fails, because R3 gives `contradicted` |
| R6 | both | a README without the row; with two; with one byte changed | fails, each |
| R6 | both | a working row that is the old text; the new text; another text | accepted; accepted; fails |
| R7 | both | a rendered file with the namespace name; the resource group name; `10.0.0.4`; `azurecr`; `core.windows.net`; a GUID outside `pod_uid` | fails, each |
| R7 | D01 | the texts of this run *; a fourth error text; a C0 log line with a word added at its end | accepted; fails; fails |
| R8 | both | a summary with `break_passed` false; with `measurement_complete` false; with `incomplete_reasons` `["x"]`; `suite` `fast` in the `full` place; another commit | fails, each |

The plan adds no check to repository code outside the generators, and no existing test changes. So the standing fixture rule has nothing to apply to.

## 7. Deployment assumptions

None. Every published fact is read from pinned artifacts, job logs, `git` objects, cited sources or section 1.

## 8. Acceptance commands

`ID` is `D03` or `D01`; `G=docs/operations/evidence/issue-1104-<id>-verdict/make_results.py` with `<id>` in lower case.

- A1. `python3 -I $G --inputs "$IN"`, then `--check --inputs "$IN"`, then `--self-test --inputs "$IN"`. Evidence: exit 0 each, `PASS check`, and `PASS self-test: <n> predicate checks` with n at least the number of cases for that item in section 6.
- A2. `python3 -m json.tool results/$ID/2027-01-01.json > /dev/null`. Evidence: exit 0.
- A3. `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --base $(git merge-base origin/main HEAD) --head HEAD --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`. Evidence: `not_applicable` with no reasons.
- A4. `git diff --numstat $(git merge-base origin/main HEAD) HEAD`. Evidence: exactly the five files of section 2 for that pull request, with one line added and one removed in README.md.
- A5. The comparison of R8, by a script that imports `c5_runtime`. Evidence: equal, at both times.
- A6. `npm run check:docs`. Evidence: no warning in a changed file, or each explained in the pull request.

**Tried on the base commit, 2027-01-01.** A3 was run with the base commit as base and head, and gave the stated result. A5's comparison was run and is equal. The R3, R4 and R7 rows marked * were run. A1, A2, A4 and A6 need the new files; they were traced against the merged A05 pull request #1179, which has the same file layout and commands.

## 9. Sources

Read on 2027-01-01 with `curl`; no other documentation tool was used. The implementer reads each again at its pinned version before citing it.
- S1: Microsoft, [`apache-kafka-configurations.md`](https://github.com/MicrosoftDocs/azure-docs/blob/47d6a8b23699a34e1099a55a192a0595100989f9/articles/event-hubs/apache-kafka-configurations.md) at `47d6a8b23699a34e1099a55a192a0595100989f9`, SHA-256 `6f76caf2c011531c6144b14a38c1cff8c849687476c9a3c275e2b619ac03790c`. Lines 144 and 150, under "Configuration not supported": "Kafka AdminClient for topic management", "Use Azure portal, CLI, or ARM templates instead". Line 24: "Partition count and retention set via Azure portal or APIs, not Kafka AdminClient".
- S2: Microsoft, [`dynamically-add-partitions.md`](https://github.com/MicrosoftDocs/azure-docs/blob/47d6a8b23699a34e1099a55a192a0595100989f9/articles/event-hubs/dynamically-add-partitions.md) at the same commit, SHA-256 `3c195276411e1bc7d0c8308f91a7cd65d836f9f350e746ca16dc750c8650e028`, line 57: "Use the `AlterTopics` API (for example, via **kafka-topics** CLI tool) to increase the partition count."
- S3: Microsoft, [`includes/event-hubs-tier-limits.md`](https://github.com/MicrosoftDocs/azure-docs/blob/47d6a8b23699a34e1099a55a192a0595100989f9/articles/event-hubs/includes/event-hubs-tier-limits.md) at the same commit, SHA-256 `cf23862d0f1a729424bdb01a0f2068e8420b3e78b2b7283460c6a001a8a9d836`. Premium: "100 per event hub, but there's a limit of 200 per PU at the namespace level."; "Number of event hubs per namespace": "100 per PU".
- S4: librdkafka v2.16.0 [`src/rdkafka.h`](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka.h), SHA-256 `09f5d9bf81240b985d1adb83d1cb4e84faa7d0591de01478b2a47e776550cd1a`: line 297, `RD_KAFKA_RESP_ERR__TRANSPORT = -195`; line 424, `RD_KAFKA_RESP_ERR_UNKNOWN = -1`; line 525, `RD_KAFKA_RESP_ERR_POLICY_VIOLATION = 44`.
- S5: Apache Kafka 3.9.0 [`Errors.java`](https://github.com/apache/kafka/blob/3.9.0/clients/src/main/java/org/apache/kafka/common/protocol/Errors.java), SHA-256 `53b9dde1b349b6d7a1d8140d3d4acd33bba471a5d388902e803482ecee0e9792`: line 268, `POLICY_VIOLATION(44, "Request parameters do not satisfy the configured policy."`. This is Kafka's meaning of the code; Event Hubs' own meaning is not documented in S1 to S3.
- S6: librdkafka v2.16.0 [`STATISTICS.md`](https://github.com/confluentinc/librdkafka/blob/v2.16.0/STATISTICS.md), SHA-256 `a59fa89d915006a205f26e4894ae5962157112776863b8e88782395dc5f516d5`, line 110, `connects`: "Number of connection attempts, including successful and failed, and name resolution failures."
- Repository: the reading list, and the run, job and artifact reads of section 1.

## 10. Open questions for Hari

The text above carries each recommended answer.

1. **Q1. May D03 be published although the run's private archive reports itself as incomplete?** Recommended: yes. You allowed this for D01 by name, and the same receipt covers both items. None of the six gaps belongs to D03, and all 21 D03 files are verified. Without a yes, pull request 1 cannot open, and D01 goes first.
2. **Q2. May the `fast` and `full` mutation runs of 1.4 serve both verdicts, although they ran on two commits?** Recommended: yes, for D01 and D03 only, while their inputs equal those of `main`. You allowed the same for A05. They measure the verifier, which judged neither item, so they say nothing about these two results. The alternative is one new pair on one commit, about 1 hour and 2 to 3 hours (estimates of 2026-12-31, from the A05 verdict plan, Q2). If #1184 or the A06 work merges first, that new pair is needed in any case.
3. **Q3. Do you approve the published wording,** the two README rows (3.1) and the two titles and openings (3.3, 3.4)? Recommended: yes. Two points to weigh:
   - `contradicted` for D01 follows the rule you approved. The strongest objection is that Microsoft's page may mean "not supported" and not "does not work". The opening and the row both say that the result does not show support.
   - The D01 row reports that the check stopped at 100 event hubs. It leaves the documented limit of 100 to the report, which says "consistent" and not "proven".

## 11. Deferred work

| Item | On the verdict path? | Why deferral is permitted | Responsible step | Bound and exhaustion action | Completion evidence | Gate it blocks |
|---|---|---|---|---|---|---|
| A new `fast` and `full` pair on one `main` commit, no Azure | Only when Q2 is no, or when `main` changes a mutation input before a verdict pull request is ready | The runs start only on `main` | The control session of #1061, which already plans them for A06 | One pair; failed jobs re-run at most four times in each, for lost shards only. When one fails, is incomplete, or `prove` is not `equivalent`: no publication, open a fix issue and hand off to Hari | A `## Control action` with both runs, the completeness values, the `input_maps` comparison and the `prove` output | The pull request that is not ready (R8) |
| A link from docs/traces/D05.md to the D01 limit check | No | D05 stays `untestable`, and its text stays true | No session yet; a documentation pull request that Hari merges | None | Optional | None |
| The cause of "native capture incomplete" | No (approval 8276970858 point 5, and Q1) | A fix changes `src/Parchwell.Kafka/`, a mutation input | No session yet, as in batch plan section 8 | None | Optional | None |

When R8 stops a session, the session pushes its work to `<its branch>-wip` and hands off to the next session.

## 12. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope; when R1 to R7 fails on the real inputs; when a source of section 9 no longer says what this plan quotes; or when `main` has changed `scenarios/D01/`, `scenarios/D03/` or the item's README row since the base commit, or already holds the item's results folder. No work starts before Hari has answered Q3. Pull request 1 also needs Q1, and both need Q2.

## 13. Plan-check answers

(a) **Effort that scales.** None. One run, 52 pinned run files and fixed self-test cases. The cold review is capped by docs/agents/pull-requests.md rule 8. The mutation pair has the cap of section 11.

(b) **Stricter or broader than the authority.**
- Stricter: R4 and R5 fail on any other outcome, because the pinned text assumes this one. R7 turns the check by hand that decision 8280819302 asks for into a generator check as well, and keeps the reading by hand.
- Broader: `admin.json` is published, for the offered versions, the entries and the requested partition counts, which `recorded_only` of `expected.yaml` names.
- Added to the results' limits: the two identities ran on different nodes. `expected.yaml` does not say so.
- Narrower: no public pod log is linked, by approval 8276970858 point 5. Client versions and node size are read from the repository, because no public artifact of the run holds them.
- No qualifier of either `expected.yaml` `limits` is dropped (3.3, 3.4).

(c) **Tests that depend on something not on `main` or in the pull request.** The run's artifacts and logs, read and hashed (1.1). Nothing else.

(d) **Routes,** at the base commit:

| Route | Evidence that it accepts the change |
|---|---|
| `.NET verification`, `Docs skip gate` (`.github/workflows/dotnet-verification.yml`, `scripts/docs-skip-gate.py` lines 136 to 138) | The JSON and Python files are not on the document list, so every test runs. #1179 had the same file classes and the label `verdict`; all its checks succeeded on head `dfc2786bf7d15c6c6f73292ec4ab5f3b774a64c1` |
| `Mutation runtime qualification` | No mutation input changes (A3) |
| `Lifecycle verification`, `Terraform verification`, `Build-file gate`, `Worker image smoke` | `infra/`, `charts/`, `src/` and build files do not change. They succeeded on #1179 |
| `Codex review gate` (`scripts/codex-review-gate.py`) | Reads the review state, not paths |
| Gate G6, `scripts/plan-scope-gate.py` line 1120 | `no admitted gated paths changed`: no file is of classes A1 to A4 |
| Merge | `results/` and README.md are class H1 (docs/agents/factory-merge-autonomy.md, class table), so Hari merges |
| Archive rule, docs/adr/ADR-020.md line 30; docs/operations/archive-smoke.md line 137 | D01: approval 8276970858 point 5. D03: held until Q1 is answered |
| Mutation acceptance, docs/agents/factory-scenarios.md "Evidence pack"; docs/operations/verifier-mutation.md "Full-suite check before publication" | 1.4. The two commits are held until Q2 is answered |
| Pod logs, docs/agents/factory-scenarios.md "Evidence pack" | D01: approval 8276970858 point 5. D03 has no pod |

(e) **Where each check's inputs come from.** R1: downloaded bytes against constants of this plan; the summaries against 1.4, or against the control action of R8. R2: run files against constants; one artifact against the other. R3: run files against rules fixed from `expected.yaml`, whose hash R1 checks. R4: the judge's outcome against two other sources, the client's own report and Azure's listing; the hub names and counts are constants of this plan. R5: constants of this plan. R6: constants against the base commit. R7: the rendered text against names read from `batch.log`, whose hash is a constant, and against fixed patterns, the C0 log line of 1.2 among them. The GUIDs it lets through are the six `pod_uid` values, each checked by R2 against the `pods.json` of its Job. Every other GUID fails, as the R7 case shows. R8: `git` objects at commits that this plan or a control action names, and at `main`. Apart from those six GUIDs, no check takes its rule or expected value from the data it judges. `created` in R4's limit case comes from the client's record and is compared with Azure's listing.

(f) `none`: no rule text moves.

## 14. Size estimate

Estimate, dated 2027-01-01, from #1179 (5564 added lines in 6 files, 1273 of them the generator) and the sizes of this run's files: pull request 1 about 2200 lines in 5 files, 700 of them the generator; pull request 2 about 6500 lines in 5 files, 1100 of them the generator and about 5000 the data file.

## Reading list

```reading-list
base 06558ef42cfd1c1b9e189495db31e7f16d4ddfcd
change results/D03/2027-01-01.json
change results/D03/2027-01-01.md
change results/D01/2027-01-01.json
change results/D01/2027-01-01.md
change README.md
change docs/operations/evidence/issue-1104-d03-verdict/make_results.py
change docs/operations/evidence/issue-1104-d03-verdict/receipt.md
change docs/operations/evidence/issue-1104-d01-verdict/make_results.py
change docs/operations/evidence/issue-1104-d01-verdict/receipt.md
section README.md lines 49-53
section AGENTS.md heading Verdict integrity
section AGENTS.md heading Hard safety rules
section scenarios/D01/expected.yaml lines 1-87
section scenarios/D01/scenario.yaml lines 1-94
section scenarios/D03/expected.yaml lines 1-46
section docs/blueprint.md line 148
section docs/blueprint.md line 609
section docs/blueprint.md lines 676-682
section docs/adr/ADR-002.md lines 1-17
section docs/adr/ADR-003.md line 17
section docs/adr/ADR-019.md lines 21-41
section docs/adr/ADR-020.md line 30
section docs/traces/D05.md lines 1-26
section results/D05/2026-10-27.md lines 1-15
section results/A05/2026-12-31.md lines 1-30
section docs/operations/archive-smoke.md line 137
section docs/operations/single-action-contract.md heading Fault records and client report
section docs/operations/single-action-contract.md heading D01 admin calls
section docs/operations/single-action-contract.md heading D01 limit check
section docs/operations/single-action-contract.md heading D01 and D03 runner records
section docs/operations/verifier-mutation.md heading Full-suite check before publication
section docs/operations/evidence/issue-1103-a05-verdict/make_results.py lines 1-330
section docs/operations/evidence/issue-1103-a05-verdict/receipt.md lines 1-96
section docs/agents/factory-scenarios.md heading Evidence pack
section docs/agents/factory-control.md heading Plan approval
section docs/agents/factory-merge-autonomy.md lines 55-70
section docs/agents/pull-requests.md heading Rules
section infra/scripts/phase/namespace_batch.py lines 28-71
section infra/scripts/phase/namespace_batch.py lines 106-205
section infra/scripts/phase/namespace_batch.py lines 611-641
section infra/scripts/phase/archive_pack.py symbol verify_pack
section infra/scripts/phase/archive.py symbol verify_controls
section infra/ephemeral/identity.tf lines 1-30
section infra/cluster/aks.tf lines 33-52
section src/Parchwell.LoadGen/packages.lock.json lines 30-40
section Directory.Packages.props lines 9-9
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol input_maps
section tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json lines 1-10
section scripts/docs-skip-gate.py symbol is_allowlisted_doc
section scripts/plan-scope-gate.py lines 1116-1122
section scripts/codex-review-gate.py lines 1-20
section scripts/decision-log.py lines 1-20
section .github/workflows/dotnet-verification.yml lines 1-46
section .github/workflows/scenario.yml lines 1-40
section .github/pull_request_template.md lines 1-18
```

Read outside the block, because it is not on `main`: the batch plan (sections 1.2, 7 and 8) and the A05 verdict plan (`items/1103/plan-a05-verdict.md` at `1f2163ceb99aa759f8c69ee41c21140e06dafb87`, sections 3 and 10).
