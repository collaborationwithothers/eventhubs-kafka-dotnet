Revision: 2

Changes since revision 1 (`5c75259a5b5ca458a7e16fc8167f274cf37f479b`), for its [plan check](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1103#issuecomment-8233188383):
- F1: a send that succeeds in A05 C1 now means that the block was not in place, so the configuration is incomplete. It no longer contradicts A05. The policy's start is the named risk D4, and the script waits 30 s after the read-back. This changes a verdict rule, so this revision gets a new check.
- F2: a send that succeeds in A06 C1 is not a security finding when the record shows only private addresses.
- F3: D3 and Q3 name the error-limit risk for A06, and D3 says how its evidence is taken.
- F6: the cross-reference of criterion 5 is corrected.
- Non-blocking findings: the evidence files are named, two gates join the routes, and 9b (a) names the mutants.

# Plan: what a client reports when port 9093 is blocked (A05), and when the name resolves to the public address (A06)

This plan adds the two items to the probe route, one smoke run and one batch run. Four pull requests build it: the scenario files with the expected outcomes, the client, the verifier, and the run route. The two verdict pull requests get their own plans after the batch run.

**Read this first.**
- **The smoke is as long as the batch.** The V2 route has no short smoke: it runs all five repeats of each configuration. Each of the two runs takes about 105 to 118 minutes (estimate, section 9). The proposal's 20 to 50 minutes assumed one repeat.
- **A blocked client tells the application very little.** librdkafka logs a connection setup timeout as a warning and does not raise it as a client error (section 10, L1). The visible symptoms are expected to be one "brokers are down" error and, after 300 s, a message timeout. The results therefore publish the client's log lines too.
- **The judge must read the connection record.** Today it does not. Without it, the judge could confirm "nothing on 9092" while TCP connects there (3.4).
- **A06 can be contradicted in two ways only.** A TCP refusal contradicts Microsoft's statement. A successful send is a security finding, and gives no verdict until Hari decides. A TCP timeout proves nothing, because our own network could cause it (3.3).

Base commit: `main` at `902fa3eb5e2eb94b18f55feeb0bb46db940c1989`. Every repository citation is read at that commit. Plan branch: `claude/1103-plan`.

## 1. Goal and authority

The issue's `Outcome`, quoted:

> Two published results say what a Kafka client reports, and when, in two network faults: port 9093 is blocked before it first connects, and the namespace name resolves to the public address while public access is off. The first also says whether anything answers on port 9092.

The issue's `Acceptance criteria`, quoted and numbered by this plan:

> 1. Each fault has a control in the same run that connects normally.
> 2. Each result gives the error codes and texts the client reported and the time to the first one.
> 3. The A05 result claims a blocked path only. It says that no NSG was tested, although the inventory row names one.
> 4. The A05 result says on which address port 9092 was tried, and does not claim more.
> 5. The A06 result shows evidence that the client really used the public address, and says whether a TCP connection to it succeeded.
> 6. The A06 result says that it tests the effect, not the cause of a wrong DNS answer.
> 7. Where a result differs from docs/blueprint.md, the difference is reported and not hidden.
> 8. Neither fault reaches any pod other than the one under test. Public access stays off, and the real DNS records and private endpoint do not change.
> 9. Every Azure run is named, with its cap, in an approved plan or in a decision by Hari.
> 10. Hari has approved each expected outcome before the dispatch, and each verdict after it.

Where each is met: 1 in 3.1 and C2. 2 in 3.6 and R7. 3, 4, 6 and 7 in the `limits` of 3.3, which bind the verdict pull requests. 5 in 3.4, R6 and C2. 8 in R3 to R6 and section 5. 9 in section 9. 10 in Q1 and section 8.

Goal. After the four pull requests merge and the two runs of section 9 end, the evidence for both verdicts exists, or the reason why it does not is recorded.

Authority, in creation order (`python3 scripts/decision-log.py --issue 1103 --issue 1099 --issue 1102`, 2026-12-30, exit 0):
- The issue body of #1103: split entry 2 of #1099.
- [Decision 8188989593](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1099#issuecomment-8188989593), point 1 as changed below, and point 2: a network policy on one pod, published as a "blocked path".
- [Decision 8189109726](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1099#issuecomment-8189109726): F05 is dropped. A05 and A06 share one dispatch.
- [Decision 8189140610](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1099#issuecomment-8189140610): the item plan is the proposal's "Order and split" table, read without F05. `haripraghash` applied `ready-for-agent` to #1099 at 14:41:05 UTC on 2026-12-29.

These three decisions are on the parent item, and #1103 has no decision that adopts them. The approval of this plan should link and adopt them (docs/agents/factory.md "Item lifecycle" step 3).

Evidence, not authority: [comment 8232610597](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1103#issuecomment-8232610597) says that the archive does not name `connection.json`. Section 3.7 answers it.

Predecessors. The three pull requests of #1102 have merged: #1122, #1126 and #1130, the last at 2026-12-30T19:44:20Z.

Approval route. Reserved to Hari (docs/agents/factory-control.md "Plan approval", items 2, 4 and 9): the plan adds scenario files, changes `src/Parchwell.Verifier/` and project files, and names two runs that reach Azure. The approval needs his thumbs-up, because it names runs that use `parchwell-scenarios`.

## 1a. Plan template

One block for each item. The hypotheses and decision rules are in 3.2 and 3.3, word for word as `expected.yaml` holds them.

```
Item: A05 Port 9093 blocked; confirm no listener on 9092
Hypothesis: H_blocked_path and H_port_9092 (3.2)
Decision rules: 3.2
Configurations: C0 control, port 9093; C1 port 9093 with the path blocked before the client starts; C2 port 9092, path open
Fault injected: C1 only, a Kubernetes network policy on the action Job's pod
Measures: single_action.outcome, single_action.client_errors, the connection record, the client report
Repeats: 5 per configuration, no replacement
Repeat timeline: section 9
Harness changes needed: 3.1, 3.4 to 3.7
Enforced checks: 3.4 and 3.5
Expected outcome file: scenarios/A05/expected.yaml (approved with this plan)
```

```
Item: A06 Private DNS resolves the public address with public access disabled
Hypothesis: H_tcp_open and H_kafka_refused (3.3)
Decision rules: 3.3
Configurations: C0 control, normal resolution; C1 the namespace name mapped to its public address in the action pod
Fault injected: C1 only, a host alias in the action Job's pod
Measures: as A05
Repeats: 5 per configuration, no replacement
Repeat timeline: section 9
Harness changes needed: 3.1, 3.4 to 3.7
Enforced checks: 3.4 and 3.5
Expected outcome file: scenarios/A06/expected.yaml (approved with this plan)
```

## 2. Scope

Four pull requests, in this order. Each merges green on its own. No item is dispatchable before the fourth, because only it adds the rows that admit A05 and A06.

### Pull request 1: `a05a06-scenarios`

- New: `scenarios/A05/scenario.yaml`, `scenarios/A05/expected.yaml`, `scenarios/A06/scenario.yaml`, `scenarios/A06/expected.yaml`.
- Changed: `src/Parchwell.Scenarios/Loading/ProbeV2DefinitionReader.cs`, `src/Parchwell.Scenarios/Contracts/ScenarioContracts.cs`, `tests/Parchwell.Scenarios.Tests/ProbeV2DefinitionTests.cs`, `docs/operations/scenario-contract.md`, and the scenario packaging lines of `src/Parchwell.LoadGen/Parchwell.LoadGen.csproj` and `src/Parchwell.Verifier/Parchwell.Verifier.csproj`.
- `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`, by `renew` only.

### Pull request 2: `a05a06-client`

- `src/Parchwell.LoadGen/SingleActionV2/ProbeV2Stage.cs`, `ProbeV2Worker.cs`, and the tests under `tests/Parchwell.LoadGen.Tests/SingleActionV2/`.
- `docs/operations/loadgen-contract.md`, `docs/operations/single-action-contract.md`.

### Pull request 3: `a05a06-verifier`

- In `src/Parchwell.Verifier/VerifyRun/SingleAction/`: `ProbeV2Matrix.cs`, `ProbeV2Handler.cs`, `ProbeV2Candidate.cs`, `SingleActionConfigurationJudgement.cs`.
- Tests under `tests/Parchwell.Verifier.Tests/SingleAction/`.
- Mutation route, in `tests/Parchwell.Verifier.Tests/Mutation/`: `c5_runtime.py`, `test_c5_runtime.py`, `c5-runtime-qualification.json`, `c5-sizing-rows.json` (present at the measured commit, removed before the merge, as in #1066) and the new `layout/1103_a05a06_pertest_qualification.py`.
- `docs/operations/verifier-contract.md`, `docs/operations/verifier-mutation.md`, `docs/operations/single-action-contract.md`.

### Pull request 4: `a05a06-run`

- `infra/scripts/phase/probe_v2.py`, `phase.py`, `archive.py`, `archive_nonledger.py`, and the new `infra/scripts/phase/public_address.py`.
- In `infra/scripts/phase/tests/`: `test_probe_v2.py`, `test_phase.py`, `test_workflow.py`, `test_archive_config.py`, `test_archive_nonledger.py`, `test_archive_inventory_integration.py`, and the new `test_public_address.py`.
- `charts/parchwell/templates/_probe-v2.tpl`, `charts/parchwell/values.schema.json`, `charts/parchwell/tests/test_probe_v2_chart.py`.
- `docs/operations/probe-v2-smoke-contract.md`, `chart-contract.md`, `single-action-contract.md` and `archive-smoke.md` in the same folder.

A test or a script that only pins a list this plan extends may also change, by adding the new entry and nothing else. The implementation notes name each such file.

### Paths that must not change

Every file under `.github/`, `infra/persistent/`, `infra/cluster/`, `infra/ephemeral/`, `results/`, `docs/blueprint.md`, `docs/adr/`, `src/Parchwell.Kafka/`, `infra/scripts/phase/k03_producer_smoke.py`, `infra/scripts/phase/namespace_state.py`, `docs/operations/probe-v2-runtime-limits.json`, `docs/operations/probe-v2-batch-3-limits.json`, `tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py`, `SingleActionRepeatJudgement.cs`, and every scenario folder other than A05 and A06.

The workflow needs no change: #1126 already added the batch, its six selections and the stop job.

### Size (estimates of 2026-12-30, from the edit sites named above and from the merged pull requests of #1102 and #1066; not measurements)

| Pull request | Files | Changed lines |
|---|---|---|
| 1 | 11 | 450 to 650 |
| 2 | 6 to 8 | 150 to 300 |
| 3 | 14 to 18 | 900 to 1400, about half of it the layout script and the mutation rule, plus the generated qualification file |
| 4 | 18 to 20 | 700 to 1100 |

## 3. External contracts

### 3.1 The fixed matrix

| Item | Configuration | `bootstrap_port` | `network_path` | Role in the item |
|---|---|---|---|---|
| A05 | C0 | 9093 | `private` | control |
| A05 | C1 | 9093 | `blocked` | fault |
| A05 | C2 | 9092 | `private` | question on port 9092 |
| A06 | C0 | 9093 | `private` | control |
| A06 | C1 | 9093 | `public_address` | fault |

Every other field is the same for all five: action `produce_one`, role `LoadGenProducer`, service account `loadgen`, topic `document-events`, partition mode `explicit`, partition 0, value kind `marker`, window 330000 ms, key rule `item_unique`, read rule `delivery_location`. The key and the value are both `<ITEM>:<CONFIG>:<run>:r<repeat>`.

Stages of each configuration, in order: `action` (`loadgen`, 1980 s), `read` (`probe`, 900 s), `judge` (`verifier`, 120 s). The port and the path apply to the `action` stage only. The `read` stage always uses port 9093 and the private path.

`probe_v2.configurations` rows of A05 and A06 have the ten existing fields and, after them, `bootstrap_port` and `network_path`. Rows of B08, E01 and F06 keep exactly the ten fields. The rest of each `scenario.yaml` is that of `scenarios/F06/scenario.yaml`: the same baseline, roles, profile, repeats, gate and measures, `fault` kinds `none`, and each configuration `{}`. `docs/operations/scenario-contract.md` states that these two items declare their fault in `network_path`, because `fault.live` knows only `none` and `throttling`.

### 3.2 `scenarios/A05/expected.yaml`

```yaml
schema_version: 1
id: A05
assessment_rules:
  observation_unit: fresh_client_single_action
  repeats_per_configuration: 5
  replacement_repeats: 0
  outcome_class:
  - result
  - error_code
  - is_fatal
  - origin
  require_one_class_in_all_five: true
  unequal_classes: separate_full_plan_no_verdict
  incomplete_configuration: no_verdict
  construction_origin: untestable
  failed_control: untestable
  adr012_counts: not_applicable
  error_text_compared: false
  changed_expectations_require_human_approval: true
hypotheses:
  H_blocked_path:
    question: >-
      When the path to the namespace's private endpoint is blocked before the
      client starts, does every send on port 9093 fail?
    configurations:
    - C0
    - C1
    holds_when: >-
      All five C0 sends succeed and are read back, and all five C1 sends end
      in an error.
    contradicted_when: >-
      Never. A C1 send that succeeds shows that the path was open, so C1 is
      incomplete and the hypothesis stays undecided.
  H_port_9092:
    question: >-
      Does nothing accept a TCP connection or a Kafka send on port 9092 at the
      namespace's private endpoint address?
    configurations:
    - C0
    - C2
    holds_when: >-
      All five C0 sends succeed and are read back, all five C2 sends end in an
      error, and no attempt of the C2 connection record is connected.
    contradicted_when: >-
      All five C0 sends succeed and are read back, and the C2 sends succeed or
      an attempt of the C2 connection record is connected.
recorded_only:
- the error codes, texts and times of the client errors and the delivery error
- the client's log lines, which carry no time
- the outcome of each connection attempt, refused, timed out or unreachable
verdict:
  confirmed: H_blocked_path and H_port_9092 both hold.
  contradicted: H_blocked_path holds and H_port_9092 is contradicted.
  untestable: >-
    Reason failed_control when a C0 send fails or its value is not read back.
    Reason construction_origin when a client cannot be built.
  no_verdict_when: >-
    A configuration is missing, invalid or incomplete, or its repeats have
    unequal classes. A configuration is incomplete when its connection record
    is missing or malformed, names another port, resolved to an address that is
    not private, or shows that the declared path was not in place: a control
    that did not connect, or a blocked path that did. C1 is also incomplete
    when any of its sends succeeds.
limits:
- The result claims a blocked path. A Kubernetes network policy blocked it. No NSG was tested, although the inventory row names one.
- Port 9092 was tried only on the namespace's private endpoint address, from one pod. The result says nothing about the public address.
- Each configuration has one connection record, taken after its five repeats.
- A timeout and a refusal both mean that nothing accepted the connection. The result does not say why.
- A difference from docs/blueprint.md is reported in the result.
sources:
- url: https://github.com/MicrosoftDocs/azure-docs/blob/47d6a8b23699a34e1099a55a192a0595100989f9/articles/event-hubs/apache-kafka-troubleshooting-guide.md
  version: 47d6a8b23699a34e1099a55a192a0595100989f9
  read_date: '2026-12-30'
- url: https://github.com/confluentinc/librdkafka/blob/v2.16.0/CONFIGURATION.md
  version: v2.16.0
  read_date: '2026-12-30'
- url: https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_broker.c
  version: v2.16.0
  read_date: '2026-12-30'
```

### 3.3 `scenarios/A06/expected.yaml`

```yaml
schema_version: 1
id: A06
assessment_rules:
  observation_unit: fresh_client_single_action
  repeats_per_configuration: 5
  replacement_repeats: 0
  outcome_class:
  - result
  - error_code
  - is_fatal
  - origin
  require_one_class_in_all_five: true
  unequal_classes: separate_full_plan_no_verdict
  incomplete_configuration: no_verdict
  construction_origin: untestable
  failed_control: untestable
  adr012_counts: not_applicable
  error_text_compared: false
  changed_expectations_require_human_approval: true
hypotheses:
  H_tcp_open:
    question: >-
      With public access disabled, does a TCP connection to the namespace's
      public address on port 9093 still succeed, as Microsoft states?
    configurations:
    - C0
    - C1
    holds_when: At least one attempt of the C1 connection record is connected.
    contradicted_when: >-
      No attempt of the C1 connection record is connected and at least one is
      refused.
    undecided_when: >-
      No attempt is connected or refused. Our own network could cause that.
  H_kafka_refused:
    question: >-
      Does every send through the public address fail while public access is
      disabled?
    configurations:
    - C0
    - C1
    holds_when: All five C1 sends end in an error.
    contradicted_when: >-
      Not decided by the judge. A C1 send that succeeds is a security finding,
      unless the C1 connection record shows only private addresses.
recorded_only:
- the error codes, texts and times of the client errors and the delivery error
- the client's log lines, which carry no time
- how the reported symptom compares with FM-07 in docs/blueprint.md, which expects connection failures at bootstrap
verdict:
  confirmed: H_tcp_open and H_kafka_refused both hold.
  contradicted: H_tcp_open is contradicted and H_kafka_refused holds.
  untestable: >-
    Reason failed_control when a C0 send fails or its value is not read back.
    Reason public_path_not_reached when H_tcp_open is undecided.
    Reason construction_origin when a client cannot be built.
  no_verdict_when: >-
    A C1 send succeeds, which is a security finding for Hari unless the C1
    connection record shows only private addresses. Or a configuration is missing, invalid or incomplete, or its repeats have
    unequal classes. A configuration is incomplete when its connection record
    is missing or malformed, names another port, or shows an address of the
    wrong kind: C0 must resolve to private addresses only and connect, and C1
    to public addresses only.
limits:
- The result tests the effect of a wrong DNS answer, not its cause. A host alias in one pod gave the public address. No DNS record, zone or link was changed.
- The connection record shows one resolution and one TCP attempt for each address, after the five repeats, from the same process as the Kafka clients.
- The result covers one namespace, one region and one client library.
- A difference from docs/blueprint.md is reported in the result.
sources:
- url: https://github.com/MicrosoftDocs/azure-docs/blob/47d6a8b23699a34e1099a55a192a0595100989f9/articles/event-hubs/private-link-service.md
  version: 47d6a8b23699a34e1099a55a192a0595100989f9
  read_date: '2026-12-30'
- url: https://learn.microsoft.com/en-us/azure/private-link/private-endpoint-dns
  version: current
  read_date: '2026-12-30'
- url: https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_broker.c
  version: v2.16.0
  read_date: '2026-12-30'
```

### 3.4 Judge input and reasons

The connection record of #1102 (docs/operations/single-action-contract.md "Connection record and namespace state") becomes a judge input for A05 and A06. Its shape does not change.

- Transport: the first evidence ConfigMap of an A05 or A06 `action` Job gains the key `connection.json`, with the bytes that the transfer wrote to `<job>/connection.json`. The chart projects it at `/run/probe-inputs/<job>/connection.json` for those two items only.
- The judge reads it with a limit of 65536 bytes, as one of its counted input files.

New reasons in a repeat's `reasons`. Each is added to all five repeats of the configuration and makes a repeat `incomplete` unless another reason makes it `invalid`:

| Reason | When |
|---|---|
| `v2_connection` | The record is missing, over the limit, not the closed shape, or its identity differs from the judge's own options and the action's pod; or `port` is not the port of 3.1; or `resolution` is `failed`; or `address_count` is 0; or an attempt's `outcome` is `failed` |
| `v2_connection_path` | `v2_connection` does not apply, and one of these holds: an `address_class` is not `private` (`private` and `blocked` rows) or not `public` (`public_address` row); no attempt is `connected` in A05 C0 or A06 C0; an attempt is `connected` in A05 C1; any A05 C1 repeat delivered its message or had it read back |

New assessment labels: A05 `H_blocked_path` and `H_port_9092`; A06 `H_tcp_open` and `H_kafka_refused`. New assessment reason: `public_path_not_reached`. The candidate's keys, its version and the receipt do not change.

### 3.5 Item rules, in this order

The existing precedence stays first (docs/operations/single-action-contract.md "Scientific decision table"): security finding, missing configuration, incomplete configuration, unequal classes, construction origin.

1. Both items: a C0 result other than `success`, or a C0 repeat whose value was not read back exactly, gives `untestable`, reason `failed_control`, both labels `undecided`.
2. A05: `H_blocked_path` is `holds`. A C1 success cannot reach this rule, because 3.4 makes C1 incomplete. `H_port_9092` is `contradicted` when the C2 class is `success` or an attempt of the C2 record is `connected`, otherwise `holds`. The verdict is `contradicted` when `H_port_9092` is, otherwise `confirmed`. The reason is null.
3. A06: a C1 repeat that delivered its message, or whose message was read back, is a security finding for that configuration, as in F06's narrow configurations. The one exception is a record to which `v2_connection` does not apply and whose addresses are all `private`: the sends then used the private endpoint, and the configuration gets `v2_connection_path` alone. A missing or malformed record, or one with any other address, does not remove the finding. Without a finding, `H_kafka_refused` is `holds`. `H_tcp_open` is `holds` when an attempt is `connected`; `contradicted` when none is and one is `refused`; otherwise `undecided`. The verdict is `confirmed`, `contradicted` or `untestable` in that order of cases. Only the last has a reason, `public_path_not_reached`.

Smoke. The positive control rule of the smoke applies to C0 of each item only. An error in A05 C1, A05 C2 or A06 C1 does not add `smoke_controls_failed`. The checks of 3.4 apply to smoke and batch alike. A smoke has no item assessment, as today.

Equality of two successful repeats: delivered partition, consumed partition, value kind and value match, as for an F06 send.

### 3.6 Client report

The transfer of an A05 or A06 `action` stage writes `<job>/client-report.json` to the artifact directory, from the capture and the log that it already reads. Closed JSON:

| Key | Value |
|---|---|
| `schema_version` | 1 |
| `mode` | `probe_v2_client_report` |
| `synthetic` | true |
| `run_id`, `scenario_id`, `configuration_id`, `source_commit`, `job_name` | from the frozen record |
| `repeats` | five entries, by `repeat` |

Each entry has exactly:
- `repeat`, `result`, `elapsed_ms`: from the capture.
- `error`: the terminal error, or null. `client_errors`: the capture's list. Each error has exactly `code`, `is_fatal`, `origin`, `reason` and `observed_elapsed_ms`.
- `first_error_ms`: the smallest `observed_elapsed_ms` among `client_errors` and `error`, or null.
- `log_lines`: the text after `probe_v2_client_log ` and its context fields, for that repeat, in log order. `log_capped`: whether that repeat has a `probe_v2_client_log_capped` line.
- `brokers`: for each broker entry with `source` `configured` or `learned` in the repeat's statistics report, exactly `source`, `state`, `connects`, `disconnects`, `tx`, `rx` and `rxbytes`. Null when there is no readable report.

In `reason` and `log_lines`, each IPv4 address is replaced by `<private-address>`, `<public-address>` or `<other-address>`, by the address classes of the connection record. A log line that matches the credential pattern of `check_v2_actor_logs` (`archive.py`) is replaced by `[withheld]`. The namespace name stays: the public pod JSON and the run log already show it.

### 3.7 Fault records and where evidence is kept

`<job>/network-policy.json`, for A05 C1 `action`: exactly `schema_version` 1, `mode` `probe_v2_network_policy`, `run_id`, `source_commit`, `job_name`, `name`, `applied_unix_ms`, `confirmed`, `deleted_unix_ms` and `delete_confirmed`.

`<job>/public-address.json`, for A06 C1 `action`: exactly `schema_version` 1, `mode` `probe_v2_public_address`, `run_id`, `source_commit`, `job_name`, `status` (`resolved` or `failed`), `resolver` (a name of the table below, or null), `answer_count` and `observed_unix_ms`. It does not hold the address. The pod's `hostAliases` in `pods.json` does.

| Evidence | Pods artifact, 90 days | Private archive |
|---|---|---|
| Connection record | `<job>/connection.json` | The stdout projection keeps the line as text (`archive.py` lines 2192 to 2208). The file is not copied |
| Client errors and log lines | `<job>/client-report.json` | The same projection holds the capture and the lines |
| Policy, public address, host alias | the two files above, and `pods.json` | Not copied, except what `read_job_pods` keeps |

The lasting public copy is `results/<ID>/<utc-date>.json`. Each verdict pull request embeds these files of its item there unchanged: `connection.json` and `client-report.json` of each `action` Job, and `network-policy.json` for A05 or `public-address.json` for A06. That is 7 files for A05 and 5 for A06. It gives the `hostAliases` entry of the A06 C1 pod too, with the SHA-256 of each and the artifact's ID, before the artifact expires (section 8).

### 3.8 Public address lookup

`public_address.py` builds one DNS query for the namespace host, type A, class IN, recursion desired, and sends it to these resolvers in this order until one gives a usable answer. Each attempt has 10 s. There is one round.

| `resolver` | Transport |
|---|---|
| `cloudflare-https` | HTTPS POST to `https://cloudflare-dns.com/dns-query`, content type `application/dns-message` |
| `google-https` | HTTPS POST to `https://dns.google/dns-query`, the same content type |
| `cloudflare-tcp` | DNS over TCP to 1.1.1.1 port 53 |
| `google-tcp` | DNS over TCP to 8.8.8.8 port 53 |

An answer is usable when it is at most 65535 bytes, its question and ID match the query, it is a response without truncation, its response code is 0, and it has at least one A record that is a global unicast address. CNAME records before it are expected and skipped. The first such A record is used. An answer whose A records are all private is not usable: it would mean that the resolver sees our private zone. No name but the namespace host is sent.

### 3.9 Chart values

`runtime.public_bootstrap_ip` is a new optional string, an IPv4 address. It is required for A06 C1 `action` and refused for every other stage, configuration and item. The Job then has exactly one `hostAliases` entry: that address, with the one host name `<namespace_name>.servicebus.windows.net`. The template's stages, roles and dependencies for A05 C0 to C2 and A06 C0 and C1 are those of 3.1. Any other configuration of the two items fails with `probe-v2 configuration mismatch`.

## 4. Requirements

### Pull request 1

- **S1.** WHEN pull request 1 merges THEN the four scenario files hold 3.1, 3.2 and 3.3, and the two `expected.yaml` files hold the text of 3.2 and 3.3 byte for byte, with one final newline.
- **S2.** WHEN a row of A05 or A06 lacks a field, has another field or differs from 3.1 THEN the loader reports `probe_v2_literal`. WHEN a row of B08, E01 or F06 has one of the two new fields THEN it reports the same.
- **S3.** WHEN the loader reads an item THEN `ProbeV2Configuration` carries `BootstrapPort` and `NetworkPath`, which are 9093 and `private` for B08, E01 and F06.
- **S4.** WHEN the worker images are published THEN both contain the two `scenario.yaml` files.

### Pull request 2

- **C1.** WHEN the stage is A05 C2 `action` THEN the client's `bootstrap.servers` and its recorded setting are `<namespace>.servicebus.windows.net:9092`. WHEN it is any other stage of any item THEN the port is 9093. No other setting changes.
- **C2.** WHEN the item is A05 or A06 and the stage is `action` THEN the connection check uses the same port as the client. This is the end-to-end call that #1102 left to this issue.
- **C3.** WHEN the item is A05 or A06 THEN the client runs the stages `action` and `read` of 3.1 with the accounts, topic, partition, window, key and value stated there, and refuses every other stage and configuration with `v2_stage` or `v2_configuration`.

### Pull request 3

- **V1.** WHEN the judge computes the expected settings of a repeat THEN it uses the port of 3.1 from its own matrix, for the stage it judges. A capture that records another port gets `v2_configuration`, as any wrong setting does today.
- **V2.** WHEN the item is A05 or A06 THEN the judge applies 3.4 to its own `action` stage. WHEN it is any other item THEN it does not look for the record.
- **V3.** WHEN the final configuration of A05 or A06 is judged in a batch THEN the item assessment follows 3.5. The A05 C1 check of 3.4 is applied when C1 is judged, so an open path makes C1 incomplete and the item gets no verdict.
- **V4.** WHEN a smoke is judged THEN 3.5 "Smoke" applies.
- **V5.** WHEN the item is B08, E01 or F06 THEN every candidate is what it is today.
- **V6. Mutation route.** `SingleActionConfigurationJudgement.cs` is a mutation target, so its change needs a new measurement. The route is the one of `items/1066/plan-c09-run.md` 3C.6 on branch `claude/1066-plan`, with these values:
  - A new rule in `c5_runtime.py`: `A05A06_S`, `A05A06_RECEIPTS`, `A05A06_SHARED_PINS`, `A05A06_LIMIT_SECONDS` 4500 and `A05A06_TARGET_PATHS`, which is the C09 targets and `VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs`. It has the C09 rule's checks. At a head that descends from `A05A06_S` it replaces every earlier rule of this form.
  - The sizing rows are the 21 shards of `C09_RECEIPTS` and the 4 shards of `single-action-configuration`: `-p1`, `-p2`, `-p3` and `-crossing`. That is 25.
  - No target, cut or shard changes. The first edit is after byte 11241, the last cut of this target, so the cuts keep their places.
  - Only one rule of this form can apply to a head. WHEN a verifier pull request of #1104 is at or past its own measured commit and not merged THEN `a05a06-verifier` waits for it, and its rows become that rule's shards and these four. The control session orders them.
  - At `A05A06_S` some `test_c5_*.py` tests must fail, because the measurement does not exist yet. Sizing run 1 may start WHEN every failing test is in a rule class of this form or in `PerTestSingleWorkflowTests`, and reports that stale or missing measurement. Any other failure stops the step, as docs/agents/factory-scenarios.md "Cohort source pins" says (Q4).

### Pull request 4

- **R1. Admission.** WHEN `scenario` is `probe-batch-3`, the run kind is `smoke` or `batch`, and `items` is `A05`, `A06` or `A05,A06` THEN `validate-batch` and `prepare-stop` accept it. The three selections with D01 or D03 stay refused.
- **R2. Tables.** `probe_v2.py`, `archive.py` and `archive_nonledger.py` hold the configurations and stages of 3.1, and `assessment_shape` holds the four labels of 3.4. The paths of A05 C1 and A06 C1 are in one table of `probe_v2.py`, and a test compares it with the two `scenario.yaml` files.
- **R3. Policy before the Job.** WHEN the stage is A05 C1 `action` THEN the script creates a network policy with the shape of `stall_policy` (`k03_producer_smoke.py` line 132) for exactly that Job name and the private endpoint address, reads it back, waits 30 s, and only then applies the Job. The 30 s is a policy choice, not a measurement: Kubernetes gives no signal that a policy is in force (D4). The policy is confirmed when the read-back has the same name and the same `spec`.
- **R4. Policy failure.** WHEN the policy cannot be created or confirmed THEN the script does not apply the Job, records the stage as `not_attempted` with the reason `network_policy_unconfirmed`, and skips the configuration's `read` stage with the same reason. The judge still runs, and the batch goes on with the next configuration. WHEN an apply may have happened THEN the script still deletes the policy. WHEN the stage is skipped for any other reason, such as the batch clock or a safety stop, THEN no policy is created.
- **R5. Policy end.** WHEN the Job's pod has ended or was removed, or the stage fails at any later point THEN the script deletes the policy and confirms that it is gone, before the next stage. WHEN that is not confirmed THEN `delete_confirmed` is false and the batch does not pass. No safety stop follows, because the policy selects only that Job's pod. `delete-workload` then deletes `jobs,configmaps,networkpolicies` of the run for `probe-batch-3`. WHEN the runner is lost before that THEN the policy can stay until the next dispatch resets the namespace. It selects only a Job name that no later run uses.
- **R6. Host alias.** WHEN the stage is A06 C1 `action` THEN the script looks up the public address by 3.8 directly before it renders the Job, writes `public-address.json`, and passes the address to the chart. WHEN no resolver gives a usable answer, or the address equals the private endpoint address, THEN the stage and the `read` stage are `not_attempted` with the reason `public_address_unavailable`, the judge still runs, and the batch goes on.
- **R7. Client report.** WHEN an A05 or A06 `action` stage is transferred THEN the script writes the file of 3.6. WHEN it cannot THEN the batch does not pass, and the evidence transfer to the judge goes on.
- **R8. Transport.** WHEN an A05 or A06 `action` stage is transferred THEN its first evidence ConfigMap holds `connection.json` (3.4). The transfer checks of #1102 stay as they are.
- **R9. Archive.** WHEN the scenario is `probe-batch-3` with A05 or A06 THEN the archive expects 9 units for A05 and 6 for A06, and accepts the connection line as it does today.
- **R10. Contracts.** The operations documents of section 2 state the matrix, the records, the reasons and where the evidence is kept. `single-action-contract.md` no longer says that the connection record is not an input to the judge. Each fact is stated in the document that owns it.

### Standing fixture rule (all four pull requests)

When an existing test's fixture is rejected by a new check, the implementer does exactly one of:
- (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises;
- (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce.

This never permits removing a case, loosening an assertion or changing a check. The implementation notes list each change with the check that forces it. The cold review and Codex review check each one. Model: [#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567), point 2.

Existing assertions that must change in pull request 4, because they pin the state before this plan:
- The tests that expect `A05`, `A06` or `A05,A06` to be refused by the real tables (`test_phase.py`, `test_workflow.py`) move those three selections to the admitted cases. The D01 and D03 selections stay in the refused cases.
- `test_probe_batch_3_selection_is_frozen_when_items_have_configurations` expects `jobs,configmaps`. It becomes `jobs,configmaps,networkpolicies`.
- Tests that inject A05 rows with `C0` and `C1` keep their rows and their assertions. `patch.dict` replaces the real rows inside the test.
- `test_batch_3_items_need_their_own_limit` expects `probe-v2 item mismatch` for A05 and A06 at 32 errors. For these two it becomes a successful render. D01 and D03 keep the expectation.

## 5. Invariants and safety rules

- No agent session holds Azure credentials or dispatches a workflow, except the control session's dispatches of section 9.
- No Terraform file changes. Public access stays off, and no DNS record, zone, link or private endpoint changes.
- The policy selects one Job name, and that Job has one pod. The host alias is in one pod's own specification.
- The policy is only ever created for A05 C1, and the alias only for A06 C1.
- No secret is added. No credential reaches the client report.
- `probe-batch`, `probe-batch-2` and the D01 and D03 selections behave as before.
- After pull request 1 merges, no session edits either `expected.yaml`. A result that differs is reported.

## 6. Test map

| Req. | Test (file) | Inputs | Expected | Must reject |
|---|---|---|---|---|
| S1 | `Given_NetworkItem_When_ExpectedFileIsRead_Then_BytesMatchTheApprovedText` (`ProbeV2DefinitionTests`) | both `expected.yaml` files | SHA-256 of the text of 3.2 and of 3.3 | a later edit of a rule |
| S1, S3 | `Given_ProbeFile_When_LoadingAndResolving_Then_PreservesExactRowsAndBaselineDeltas`, cases A05 with 3 and A06 with 2 | the files | the rows of 3.1; B08, E01 and F06 give 9093 and `private` | a port kept only in code |
| S2 | `Given_ChangedNetworkField_When_Loading_Then_RejectsLiteral` | A05 with `bootstrap_port` 9092 in C0, 9093 in C2, `'9092'` as text in C2; `network_path` `blocked` in C2, `private` in C1; each field removed; B08 with `bootstrap_port: 9093` | `probe_v2_literal` each time | a reader that ignores unknown fields |
| S4 | `Given_WorkerProjects_When_Packaging_Then_NetworkItemsAreIncluded` (`ProbeV2DefinitionTests`) | the two project files | each names `scenarios/A05/scenario.yaml` and `scenarios/A06/scenario.yaml` once | one image without the files |
| C1 | `Given_NetworkItem_When_ClientIsBuilt_Then_PortFollowsTheMatrix` (`ProbeV2LifecycleTests`) | A05 C0, C1, C2 `action`, A05 C2 `read`, A06 C1 `action`, B08 C0 `action`, through a capturing session factory | 9093, 9093, 9092, 9093, 9093, 9093, in the built client and in the captured `settings` | an override that also moves the `read` stage, or that is not recorded |
| C2 | `Given_NetworkItem_When_WorkerRuns_Then_ConnectionLineUsesTheClientsPort` (`ProbeV2ConnectionCheckTests`) | a full worker run of A05 C2 and A06 C1 `action` with fake sessions and an injected check | exactly one line, between registration and capture, with `port` 9092 and 9093 | a check that reads the port before the override |
| C3 | `Given_NetworkItem_When_StageIsSelected_Then_OnlyTheMatrixIsAccepted` (`ProbeV2OptionsTests`) | A05 C0 to C3, A06 C0 to C2, stages `action`, `read`, `seed` | accepted for 3.1; `v2_configuration` for A05 C3 and A06 C2; `v2_stage` for `seed` | a fallback to F06's rules |
| V1 | `Given_CapturedPort_When_Judged_Then_OnlyTheDeclaredPortIsFaithful` (`ProbeV2HandlerTests`) | A05 C2 `action` captured with 9092 and with 9093; A05 C0 with 9092 | valid; `v2_configuration`; `v2_configuration` | expected settings taken from the capture |
| V2 | `Given_ConnectionRecord_When_Judged_Then_EachProblemIsNamed` (`ProbeV2ConnectionJudgementTests`, new) | A05 C0: valid; missing; 65537 bytes; an extra key; another pod UID; port 9092; `resolution` `failed`; `address_count` 0; outcome `failed`; class `public`; all `timed_out`. A05 C1: all `timed_out`; one of two `connected`; all `timed_out` with one delivered repeat; the same with five. A06 C1: class `public`; one `private` of two; class `other` | no reason; `v2_connection` for the next eight; `v2_connection_path` for the last two of C0; none, then `v2_connection_path` three times; none, `v2_connection_path`, `v2_connection_path`; all five repeats carry it and are `incomplete` | a check of the first attempt only, or one that trusts a late record over a delivered message |
| V2, V5 | `Given_OtherItem_When_Judged_Then_NoConnectionRecordIsRead` (same file) | B08, E01, F06 with no record | today's candidates, and no read of `connection.json` | a check applied to every item |
| V3 | `Given_A05Evidence_When_FinalBatchJudged_Then_AssessmentFollowsTheRules` (same file) | C1 error; C2 error with `refused`, `timed_out`, `unreachable`, `connected`, or C2 success; C0 error; C0 with a wrong value; C1 success with a record that is all `timed_out` | `confirmed` for C1 error with the first three C2 outcomes; `contradicted` with `H_port_9092` contradicted for the next two; `untestable`, `failed_control`; the same; null, `incomplete_configuration`, with both labels `undecided` | a rule that judges 9092 by the sends alone, or that reads a late block as a contradiction |
| V3 | `Given_A06Evidence_When_FinalBatchJudged_Then_AssessmentFollowsTheRules` (same file) | C1 error with `connected`; `refused`; `timed_out`; `unreachable`; `refused` and `connected`; C1 success with a public `connected`; C1 success with no record; C1 success with one private and one public address; C1 success with only private addresses; C0 error | `confirmed`; `contradicted`; `untestable`, `public_path_not_reached`, twice; `confirmed`; null, `security_finding_requires_hari`, with `security_finding` true, three times; null, `incomplete_configuration`, with `security_finding` false and `v2_connection_path`; `untestable`, `failed_control` | a timeout counted as a contradiction, or an alarm for a send over the private endpoint |
| V4 | `Given_ExpectedFaultErrors_When_SmokeJudged_Then_OnlyControlsMustSucceed` (`ProbeV2SmokeControlTests`) | A05 C1, C2 and A06 C1 errors; A05 C0 error; A05 C1 with a `connected` attempt | accepted three times; `smoke_controls_failed`; `incomplete` | a smoke that fails because the fault works |
| V6 | the `A05A06RuleTests` class (`test_c5_runtime.py`), modelled on the C09 rule's class | the pinned commit, receipts and pins; one changed in each case | accepted; rejected for each change | a rule that admits a record of `C09_S` at its heads |
| R1 | `test_probe_batch_3_admits_network_items` (`test_phase.py`) | real tables; the six selections, both run kinds, for `validate-batch` and `prepare-stop` | exit 0 for the three with A05 or A06; exit 2 and `unsupported probe batch selection` for the others | an admission of D01 |
| R2 | `test_network_table_matches_the_scenario_files` (`test_probe_v2.py`) | the table and the two files | equal: `blocked` for A05 C1, `public_address` for A06 C1, `private` for the rest | a table that drifts |
| R3, R5 | `test_blocked_path_is_in_place_before_the_job_and_removed_after` (`test_probe_v2.py`) | A05 C1 `action` through a recorded command list | order: policy apply, policy read, a 30 s wait, Job apply, Job wait, collection, policy delete, policy read; the selector is that one Job name; the exception is `<ip>/32` | a policy applied after the Job |
| R3 to R5 | `test_unconfirmed_policy_stops_only_its_configuration` (same file) | the policy apply fails; the read-back has another `spec`; the Job apply fails; the collection raises; the delete read still shows it | for the first two no Job apply, `network_policy_unconfirmed` for `action` and `read`, the judge runs and C2 runs; a delete in all five; `delete_confirmed` false and exit 1 in the last | a leak on the error path |
| R3, R6 | `test_only_the_two_fault_stages_change_the_network` (same file) | all 15 stages of the two items | one policy, for A05 C1 `action`; one `public_bootstrap_ip`, for A06 C1 `action` | a fault on a control or a `read` stage |
| R6 | `test_public_address.py` | recorded and built DNS messages: CNAME, CNAME, A; a wrong ID; a wrong question; response code 3; the truncation bit; no A record; a private A record; 65536 bytes; a compression pointer loop; a timeout; the first resolver failing and the second answering; all four failing | the address; unusable for the next eight; the next resolver is asked after each; `google-https`; `failed` with `resolver` null | a parser that takes a private address, or that never ends |
| R6 | `test_missing_public_address_skips_only_its_configuration` (`test_probe_v2.py`) | a failed lookup; an address equal to the private endpoint | `public_address_unavailable` for `action` and `read`, the judge runs | a run of A06 C1 without the alias |
| R6 | `test_public_bootstrap_ip_is_for_one_stage` (`test_probe_v2_chart.py`) | A06 C1 `action` with `20.0.0.1`, without it, with `20.0.0.256`; A06 C0, A06 C1 `read`, A05 C1 and B08 with it | one `hostAliases` entry with one host name; each other case fails to render | an alias on another pod |
| R7 | `test_client_report_is_closed_and_redacted` (`test_probe_v2.py`) | a capture with a client error at 30005 ms and a terminal error at 300950 ms; log lines with `ipv4#10.1.2.3:9093`, `ipv4#20.0.0.1:9093` and a line with `access_token=x`; a repeat without errors; an unwritable directory | `first_error_ms` 30005; the two address labels; `[withheld]`; null; exit 1 and the ConfigMaps still written | a time taken from the terminal error only |
| R8 | `test_connection_record_reaches_the_judge` (`test_probe_v2.py`) and a render of each dependent stage (`test_probe_v2_chart.py`) | A05 C2 `action`; B08 `action`; the `judge` stage of A05 C2 and of B08 | the key is in the first ConfigMap and the projection for A05 only, byte for byte | a judge pod that B08 cannot start for a missing key |
| R9 | `test_probe_batch_3_archive_identity_and_refusal`, extended (both archive tests) | real tables; `A05`, `A06`, `A05,A06`, `D01` | 9, 6 and 15 units; refused | an empty inventory that passes |

`charts/parchwell/tests/test_loadgen_host.py` asserts 49 cases from `positive_cases()`. The new chart cases stay outside that function.

## 7. Acceptance commands

Run on Linux from the repository root, with the pinned tools of `infra/scripts/lifecycle/install-tools.sh` on `PATH`.

- **A-1** (all): `./scripts/verify-dotnet.sh`. Evidence: exit 0.
- **A-2** (4): `python3 -m unittest discover -s infra/scripts/phase/tests -p 'test_*.py'`. Evidence: `OK`.
- **A-3** (4): with `PARCHWELL_TOOLS_DIRECTORY` set to the tools folder, `bash infra/scripts/lifecycle/check-offline.sh` and `bash charts/parchwell/tests/check-loadgen-host.sh`. Evidence: exit 0 each.
- **A-4** (1 and 2): on the committed head with full history, `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --base <merge base> --head <head> --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`. Evidence: `status` is not `rejected`. `renew` runs first when the check asks for it.
- **A-5** (3): after sizing run 1, the layout script's `constants --write` and `records --write`, then the check of A-4. Evidence: `status` is not `rejected`. Before the sizing run, `python3 -m unittest discover -s tests/Parchwell.Verifier.Tests/Mutation -p 'test_c5_*.py'` at `A05A06_S`. Evidence: only the failures that V6 allows.
- **A-6** (4): with `PARCHWELL_SCENARIO=probe-batch-3`, both run kinds and the six selections, `python3 infra/scripts/phase/phase.py validate-batch`. Evidence: exit 0 for `A05`, `A06` and `A05,A06`; exit 2 for the other three; 12 results.
- **A-7** (all): `npm run check:docs`. Evidence: each warning is fixed or explained.

**Tried on the base commit, 2026-12-30.**
- A-2 in part: `test_probe_v2.py` (59 tests), `test_phase.py` (160), `test_workflow.py` (46), `test_archive_config.py` (31), `test_archive_nonledger.py` (9), `test_archive_inventory_integration.py` (26) and `test_k03_producer_smoke.py` (27) pass. The first two need `helm` on `PATH`; without it they fail. `install-tools.sh` needs CPython 3.12 as `python3`.
- A-3 in part: `test_probe_v2_chart.py` exits 0 with 153 positive and 138 negative cases. The two scripts were traced, not run.
- A-1 in part: the `ProbeV2` tests of `Parchwell.Scenarios.Tests` (39) and `Parchwell.Verifier.Tests` (1241) pass, and 301 `SingleActionV2` tests of `Parchwell.LoadGen.Tests` pass, without the component tests that need a local Kafka.
- A-4: a trial of pull request 1 in a scratch clone, with one scenario file, both project files and the loader changed. `check` reported `stale_inputs` and `unaccounted_inputs`, `renew` renewed three inputs, and `check` then accepted the head.
- A-5: a trial edit of `SingleActionConfigurationJudgement.cs` was rejected, and `renew` refused it. That is why V6 exists. The rest was traced through #1066.
- A-6: exit 2 for `A05`, `A06` and `A05,A06`, both run kinds, as expected before the change.
- Both `expected.yaml` texts parse as YAML.

## 8. Deferred work

| Item | On the verdict path | Why it may wait | Who and when | Done when |
|---|---|---|---|---|
| Runs 2 to 4 of section 9 | Yes | They are allowed only on `main` after the merge | The control session, in that order | Section 9 |
| The two verdict pull requests, one for each item | Yes | Their content is the evidence of run 4 | A planning session for each, after run 4. Each plan keeps the `limits` of 3.2 or 3.3, embeds the files that 3.7 names in `results/`, and answers criteria 2 to 7 | Hari merges each |
| Text changes in docs/blueprint.md that a verdict makes necessary: line 152 on port 9092, and FM-07 | No | The outcome is not known. Criterion 7 is met by the report | The verdict plan of each item | In or after each verdict pull request |

The artifact with these files expires 90 days after run 4. The verdict pull requests must open before that. When one cannot, its planning session copies the files into its plan branch first.

## 9. The runs

Each is on `main`, dispatched by the control session and recorded in a `## Control action` with its link. No other dispatch uses the ephemeral environment at the time.

| | Run | When | Cap | Exhaustion action |
|---|---|---|---|---|
| 1 | `verifier-c5-sizing.yml` with `source_sha` `A05A06_S`. No Azure | After the `a05a06-verifier` implementer hands off at that commit | 2; the second only after a commit fixed the first one's failure | push -wip and hand off to the next session |
| 2 | `verifier-c5-mutation.yml`, `suite: fast`. No Azure | After `a05a06-verifier` merges | 1; failed jobs re-run at most four times, for lost shards only | open a fix issue and hand off to Hari; no run 4 |
| 3 | `scenario.yml`: `scenario` `probe-batch-3`, `run_kind` `smoke`, `items` `A05,A06`, every other input at its default. Uses `parchwell-scenarios` | After all four pull requests merge | 1 | no run 4; hand off to Hari with the evidence |
| 4 | The same with `run_kind` `batch` | After run 2 passed and run 3 passed the gate below. `git diff --quiet <commit of run 3> <commit of run 4> -- src infra charts scenarios docs/operations/probe-v2-runtime-limits.json docs/operations/probe-v2-batch-3-limits.json` exits 0 | 1 | no second dispatch; hand off to Hari with the evidence |

A passing run of the same workflow and suite that other work makes on a later commit serves as run 2 when it covers these changes. Run 2 is the full workflow and not the scoped one, because pull request 1 changes two `.csproj` files (docs/agents/factory-scenarios.md "Evidence pack").

**Gate between run 3 and run 4.** The control session reads the artifacts of run 3. All of these must hold:
1. All five candidates are `accepted` and `smoke_valid`.
2. `network-policy.json` has `confirmed` and `delete_confirmed` true.
3. `public-address.json` has `status` `resolved`, and the A06 C1 connection record has an attempt that is `connected` or `refused`.
4. No A05 C1 or A06 C1 send succeeded, and no candidate has `security_finding` true. The control session tells Hari at once of a security finding.
5. Each of the five `client-report.json` files exists, and no repeat has `v2_client_error_limit`.

When one fails, run 4 does not start. The handoff to Hari names the failed point. The smoke's outcomes are never published as a result, and they change no expected outcome.

**There is no local rehearsal.** `scenario-rehearsal.yml` does not support the probe batches (`REHEARSAL_GATED` in `phase.py` lists no probe batch). Run 3 is the first live test of the policy, the alias and the lookup on this route.

**Repeat timeline.** Bounds from `docs/operations/probe-v2-runtime-limits.json` and `ProbeV2Stage.cs`; times by script.

| Phase of one `action` repeat | Control (A05 C0, A06 C0) | Fault (A05 C1, A05 C2, A06 C1) |
|---|---|---|
| Wait after the policy read-back, once for each Job | none | 30 s, A05 C1 only |
| Client start to the terminal outcome | seconds; at most 330 s | about 300 s, the `message.timeout.ms` default (CONFIGURATION.md line 192); at most 330 s |
| Statistics after the terminal outcome | 20 s | 20 s |
| Client cleanup | at most 10 s | at most 10 s |
| Repeat, at most | 360 s | 360 s |

- Five repeats take at most 1800 s, and the connection check at most 50 s. That is 1850 s of the 1920 s process limit.
- The statistics interval is 15 s, so the 20 s window holds a report. The judge needs one (`SingleActionRepeatJudgement.cs`, `V2Statistics`).
- The policy exists before the Job, for all five repeats and the connection check. There is no kill or restart.
- A blocked send has no location, so its `read` stage constructs no client and ends at once.
- A configuration starts only when 3360 s of the 14400 s batch clock remain (1980, 900 and 120 s, and 120 s for each of three stages). The last configuration starts after about 4116 s (estimate).

**Time and cost (estimates of 2026-12-30, by script).** A configuration that ends quickly takes 3.3 min: 39.8 min for 12 configurations in run 41302009289. A configuration with a fault takes 28.3 to 31.0 min. The five take 91.6 to 99.6 min. With 13 to 18 min of setup and teardown (the #1099 proposal), one run takes 105 to 118 min. The proposal names one run with 74 min of setup and teardown, unexplained; a repeat of that would add about an hour. Runs 3 and 4 together cost about GBP 5 to 6, at the harness estimate of GBP 1.56 per hour that the proposal cites.

## 9a. Deployment assumptions

- **D1. The runner can reach a public resolver, and the four resolvers of 3.8 answer in the standard format.**
  - Read: `GET /repos/{owner}/{repo}/actions/jobs/162807773467/logs`, job `probe` of run [52611712237](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/52611712237), 2026-12-29, `success`, the newest completed Scenario run. The runner downloaded files over HTTPS from `releases.hashicorp.com`, `get.helm.sh` and `builds.dotnet.microsoft.com`. The log shows no lookup at a public resolver.
  - Read: Microsoft lists the Cloudflare and Google resolvers and their addresses ([DoH client support](https://learn.microsoft.com/en-us/windows-server/networking/dns/doh-client-support), 2026-12-30). The providers' own pages and RFC 8484 could not be read: this session's network refused them. The two HTTPS addresses in 3.8 are therefore unverified.
  - If it is wrong: A06 C1 is not attempted, A05 is not affected, and the gate stops run 4. Evidence would come from run 3, on fresh connections, idle.
- **D2. A pod can open a connection to a public address on port 9093.**
  - Read: `infra/cluster/aks.tf` line 31 sets `outbound_type` `loadBalancer`, and no file under `infra/` defines a network security group or a route table. Rules that a platform team sets outside this repository are not visible in it, and no run record shows such a connection.
  - If it is wrong: the attempts time out, and the gate stops run 4. In a batch the result would be `untestable`, never a false claim. Evidence would come from run 3, on a fresh connection, idle.
- **D3. 32 recorded client errors are enough.** The evidence would come from run 3, on fresh connections, idle.
  - For A05, Hari accepted this risk by name until the first smoke of this issue: "32 recorded errors may be too few for a client whose port is blocked" ([approval 8199536733](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1102#issuecomment-8199536733), point 2). L1 makes it less likely, because the setup timeout does not reach the application.
  - For A06 the risk is new. TCP is expected to connect and the service to refuse, so a client can fail fast and retry. About 36 attempts fit in 300 s (estimate of 2026-12-30 by the plan check, from the default backoff of 100 ms to 10 s, without jitter). librdkafka holds back a repeated error for 30 s only when its text is identical (`rdkafka_broker.c` lines 632 to 636).
  - Read: `results/F02/2026-11-01.md` lines 67 to 71. A failing login passed the limit of 8 in all five repeats. No record shows the number for a refused public address.
  - If it is wrong: the configuration is incomplete with `v2_client_error_limit`, and the gate stops run 4.
- **D4. The network policy is in force 30 s after its read-back.**
  - Kubernetes says that a pod created before the network plugin has handled the policy "may be started unprotected", and that "there is no way to tell from the Kubernetes API when exactly that happens" (section 10).
  - Read: the K03 producer smoke, run 51425270495 of 2026-12-23. In trials 1 and 2 the same policy was applied before the Job on this cluster, and no message was delivered in the window ([record 8009466976](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/982#issuecomment-8009466976)). It also shows that the workflow identity may create, read and delete a policy. Two trials do not prove the timing of a later run.
  - If it is wrong: a send succeeds, A05 C1 is incomplete, and there is no false verdict. In run 3 the gate stops run 4. Evidence would come from run 3, on fresh connections, idle.

Shown, so not assumed:
- **The alias wins over DNS.** The worker image's base layer has `hosts: files dns` in `/etc/nsswitch.conf` (read on 2026-12-30 from the layer of the pinned digest in `Parchwell.LoadGen.csproj` line 8). librdkafka resolves with `getaddrinfo` (`src/rdaddr.c` line 195). The judge checks the address class in every run.

## 9b. Plan-check questions

(a) **Effort that scales.** One: the number of new mutants in the changed target is not known. It is bounded by 25 shards of at most 4500 s each and the caps of runs 1 and 2. Configurations, repeats, resolvers and connection attempts are fixed.

(b) **Stricter or broader than the authority.**
- Broader: the judge reads the connection record. #1102 wrote that it does not. Criteria 4 and 5 rest on that record, so a verdict that ignores it could be wrong.
- Broader: the client report publishes log lines. Criterion 2 asks for what the client reported, and L1 shows that the main symptom of a blocked path is only in the log.
- Stricter: A05 `contradicted` includes a TCP connection on 9092 without a Kafka success. The inventory row asks for "no listener".
- Stricter: `H_blocked_path` can hold or stay undecided, but not be contradicted. A delivered message proves that the path was open.
- Stricter: a failed connection record costs the configuration its verdict, although the sends may be complete.
- The smoke costs as much as the batch. The item plan asks for one.
- The A05 row says "by an NSG". Decision 8188989593 point 2 replaces that.

(c) **Tests that depend on something not on `main` or in the pull request.** The DNS messages of `test_public_address.py` are built in the test, from the message format that D1 assumes. The shape of a real answer is D1.

(d) **Routes.** At the base commit:

| Route | Evidence that it accepts the change |
|---|---|
| Mutation qualification, `dotnet-verification.yml` lines 199 to 245 | Rejects a change to the target today: a trial edit gave `layout_mismatch`, `stale_inputs` and `unaccounted_inputs`, and `renew` refused with `target sources changed`. V6 and run 1 change the route so that it accepts |
| Build-file gate, `dotnet-verification.yml` lines 159 to 196 | It allows only reference changes, so it rejects the `Content` lines of pull request 1. The merge queue then needs Hari's approving review of the head commit. He merges this pull request anyway |
| Mutation gate inputs, lines 215 to 225 and 263 to 273 | They compare the targets, cuts and budgets, and none of these changes. A failure would go to Hari (`scripts/gate-route.py`) |
| `verifier-c5-sizing.yml` | Its jobs run on `ubuntu-24.04` and use no environment. It takes its matrix from `c5-sizing-rows.json` at `source_sha`. C09 measured 21 rows with it in run 52491249521 |
| Verifier and wider test gates, lines 274 to 281 | They may send the changed assertions of section 4 to Hari, who merges the pull requests anyway |
| `Lifecycle verification`, `check-offline.sh` and `charts/parchwell/tests/check-loadgen-host.sh` | They run the chart tests. The 49 cases and the workflow's pinned hash do not change |
| Scenario loader | `ProbeV2DefinitionReader.cs` rejects a `probe_v2` block for an unknown item and any extra field. S2 and S3 change it |
| `phase.py` admission and stop job | They accept an item as soon as `BATCHES` has rows for it (`phase.py` lines 166 to 172; `prepare_stop`). R1 and R2 add them |
| `scenario.yml` | The batch and stop conditions already name the three selections (lines 835 and 1059) |
| Judge | `V2JudgeItem` returns `unknown_item`, `V2Equal` returns false and the smoke control rule covers every item but F06. V2 to V4 change all three |
| `probe_v2.py` candidate check | `assessment_shape` accepts an assessment only for batch 2 items. R2 adds the labels |
| Archive | `archive.py` lines 964 to 974 and `archive_nonledger.py` lines 16 and 184 to 190 refuse an item without rows. R2 and R9 add them |
| Mutation run on `main` | Section 9, run 2 |

(e) **Where each check's inputs come from.**

| Check | Inputs and sources |
|---|---|
| Connection record (3.4) | The record is judged. Port, path and address class come from the judge's own matrix, chosen by its `ScenarioId` and `ConfigurationId` options. Identity comes from the options and the pod envelope that the workflow read from Kubernetes |
| Port fidelity (V1) | The capture's settings are judged. The expected port comes from the matrix |
| Item rules (3.5) | The candidates and the final configuration's record are judged. The rules are constants |
| Scenario rows (S2) | The file is judged. The matrix is a constant in the loader |
| Policy read-back (R3) | The cluster's answer is judged against the policy that the script built. It shows that the policy exists, not that it is in force. The sends and the connection record show that (3.4) |
| Public address (3.8) | The resolver's answer is judged against the query, the address ranges, which are constants, and the private endpoint address from the Terraform output |
| Admission and archive (R1, R9) | The frozen phase is judged against constants |

(f) **Rules moved out of a startup file.** None.

## 10. Sources

Read on 2026-12-30 with `curl` unless a line says otherwise.

- **L1.** librdkafka v2.16.0, [`src/rdkafka_broker.c`](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_broker.c): "Connection setup timed out in state %s" is raised at `LOG_WARNING` (lines 5086 to 5092). Only errors at `LOG_ERR` or more severe go to the application (lines 679 to 686). "brokers are down" goes to the application (lines 415 to 459). A closed connection is raised at info, warning or debug level (lines 872 to 915), so it also stays in the log.
- librdkafka v2.16.0, [`src/rdkafka_transport.c`](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_transport.c) lines 673 to 698: a failed connect names the address in its text.
- librdkafka v2.16.0, [`CONFIGURATION.md`](https://github.com/confluentinc/librdkafka/blob/v2.16.0/CONFIGURATION.md): `socket.connection.setup.timeout.ms` 30000 (line 34) and `message.timeout.ms` 300000 (line 192). [`STATISTICS.md`](https://github.com/confluentinc/librdkafka/blob/v2.16.0/STATISTICS.md) lines 86 to 111: the broker fields of 3.6.
- Microsoft, [`private-link-service.md`](https://github.com/MicrosoftDocs/azure-docs/blob/47d6a8b23699a34e1099a55a192a0595100989f9/articles/event-hubs/private-link-service.md) line 275: "The traffic is blocked at the application layer, not at the TCP layer. Therefore, you see TCP connections or `nslookup` operations succeeding against the public endpoint even though the public access is disabled."
- Microsoft, [`apache-kafka-troubleshooting-guide.md`](https://github.com/MicrosoftDocs/azure-docs/blob/47d6a8b23699a34e1099a55a192a0595100989f9/articles/event-hubs/apache-kafka-troubleshooting-guide.md) line 43: "Make sure that port **9093** isn't blocked by your firewall." It names no symptom.
- Microsoft, [Private endpoint DNS](https://learn.microsoft.com/en-us/azure/private-link/private-endpoint-dns): the public name has a CNAME chain that resolves from anywhere, and with public access disabled "the service rejects the connection at the front door regardless of DNS resolution".
- Kubernetes, [Network Policies](https://kubernetes.io/docs/concepts/services-networking/network-policies/) and [HostAliases](https://kubernetes.io/docs/tasks/network/customize-hosts-file-for-pods/).
- Repository files, issues and runs, as cited.

## 11. Open questions for Hari

**Q1. Do you approve the two expected outcomes of 3.2 and 3.3?** Recommended: yes. Four points carry the judgement. The blocked-path half of A05 can hold or stay undecided, but never be contradicted, because a message that arrives proves that the block was not in place. A05 is `confirmed` only when both parts hold. A TCP connection on 9092 contradicts it even when Kafka fails there. A06 is `untestable`, not `contradicted`, when TCP times out, because our own network could be the cause.

**Q2. Do you approve one smoke and one batch run of `scenario.yml`, each about 105 to 118 minutes?** Recommended: yes. They cost about GBP 5 to 6 together. Skipping the smoke would save half, but the batch would then be the first live test of three new parts and four named risks.

**Q3. Do you accept four risks by name until the smoke tests them: D1, that no public resolver answers; D2, that a pod cannot reach a public address on port 9093; D3 for A06, that 32 recorded errors are too few for a refused client; and D4, that the network policy takes effect late?** Recommended: yes. Each fails visibly, none can give a false verdict, and the gate then stops the batch.

**Q4. Do you accept the mutation route of V6, with the same exception to a stop rule that you gave for C09?** Recommended: yes. Some tests must fail at the measured commit, because the measurement does not exist yet.

**Q5. May the workflow send the namespace's host name to Cloudflare or Google?** Recommended: yes. The public run logs already show that name, and no other data is sent.

## 12. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract of section 3, a requirement of section 4 or the scope of section 2, when a test of `probe-batch-2` needs a different expected value, or when `renew` refuses a file outside V6.

## 13. Reading list

```reading-list
base 902fa3eb5e2eb94b18f55feeb0bb46db940c1989
change scenarios/A05/scenario.yaml
change scenarios/A05/expected.yaml
change scenarios/A06/scenario.yaml
change scenarios/A06/expected.yaml
change src/Parchwell.Scenarios/Loading/ProbeV2DefinitionReader.cs
change src/Parchwell.Scenarios/Contracts/ScenarioContracts.cs
change src/Parchwell.LoadGen/Parchwell.LoadGen.csproj
change src/Parchwell.Verifier/Parchwell.Verifier.csproj
change src/Parchwell.LoadGen/SingleActionV2/ProbeV2Stage.cs
change src/Parchwell.LoadGen/SingleActionV2/ProbeV2Worker.cs
change src/Parchwell.Verifier/VerifyRun/SingleAction/ProbeV2Matrix.cs
change src/Parchwell.Verifier/VerifyRun/SingleAction/ProbeV2Handler.cs
change src/Parchwell.Verifier/VerifyRun/SingleAction/ProbeV2Candidate.cs
change src/Parchwell.Verifier/VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs
change tests/Parchwell.Scenarios.Tests/ProbeV2DefinitionTests.cs
change tests/Parchwell.LoadGen.Tests/SingleActionV2/ProbeV2LifecycleTests.cs
change tests/Parchwell.LoadGen.Tests/SingleActionV2/ProbeV2ConnectionCheckTests.cs
change tests/Parchwell.LoadGen.Tests/SingleActionV2/ProbeV2OptionsTests.cs
change tests/Parchwell.Verifier.Tests/SingleAction/ProbeV2HandlerTests.cs
change tests/Parchwell.Verifier.Tests/SingleAction/ProbeV2SmokeControlTests.cs
change tests/Parchwell.Verifier.Tests/SingleAction/ProbeV2ConnectionJudgementTests.cs
change tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py
change tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py
change tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json
change tests/Parchwell.Verifier.Tests/Mutation/c5-sizing-rows.json
change tests/Parchwell.Verifier.Tests/Mutation/layout/1103_a05a06_pertest_qualification.py
change infra/scripts/phase/probe_v2.py
change infra/scripts/phase/phase.py
change infra/scripts/phase/archive.py
change infra/scripts/phase/archive_nonledger.py
change infra/scripts/phase/public_address.py
change infra/scripts/phase/tests/test_probe_v2.py
change infra/scripts/phase/tests/test_phase.py
change infra/scripts/phase/tests/test_workflow.py
change infra/scripts/phase/tests/test_archive_config.py
change infra/scripts/phase/tests/test_archive_nonledger.py
change infra/scripts/phase/tests/test_archive_inventory_integration.py
change infra/scripts/phase/tests/test_public_address.py
change charts/parchwell/templates/_probe-v2.tpl
change charts/parchwell/values.schema.json
change charts/parchwell/tests/test_probe_v2_chart.py
change docs/operations/scenario-contract.md
change docs/operations/loadgen-contract.md
change docs/operations/single-action-contract.md
change docs/operations/verifier-contract.md
change docs/operations/verifier-mutation.md
change docs/operations/probe-v2-smoke-contract.md
change docs/operations/chart-contract.md
change docs/operations/archive-smoke.md
section scenarios/F06/scenario.yaml lines 1-60
section src/Parchwell.Scenarios/Loading/ProbeV2DefinitionReader.cs lines 1-120
section src/Parchwell.Scenarios/Contracts/ScenarioContracts.cs lines 155-172
section src/Parchwell.LoadGen/Parchwell.LoadGen.csproj lines 1-60
section src/Parchwell.Verifier/Parchwell.Verifier.csproj lines 1-60
section src/Parchwell.LoadGen/SingleActionV2/ProbeV2Stage.cs lines 1-51
section src/Parchwell.LoadGen/SingleActionV2/ProbeV2Worker.cs lines 1-110
section src/Parchwell.LoadGen/SingleActionV2/ProbeV2ConnectionCheck.cs lines 1-110
section src/Parchwell.LoadGen/SingleActionV2/ProbeV2Capture.cs lines 45-160
section src/Parchwell.Verifier/VerifyRun/SingleAction/ProbeV2Matrix.cs lines 1-66
section src/Parchwell.Verifier/VerifyRun/SingleAction/ProbeV2Handler.cs lines 44-198
section src/Parchwell.Verifier/VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs lines 127-162
section src/Parchwell.Verifier/VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs lines 211-438
section src/Parchwell.Verifier/VerifyRun/SingleAction/SingleActionRepeatJudgement.cs lines 124-301
section tests/Parchwell.Verifier.Tests/Mutation/c5_workflow.py lines 26-75
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py lines 556-730
section tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py symbol C09RuleTests
section tests/Parchwell.Verifier.Tests/Mutation/layout/1066_c09_pertest_qualification.py lines 1-60
section infra/scripts/phase/probe_v2.py lines 1-60
section infra/scripts/phase/probe_v2.py symbol connection_record
section infra/scripts/phase/probe_v2.py symbol ProbeV2.values
section infra/scripts/phase/probe_v2.py symbol ProbeV2.transfer
section infra/scripts/phase/probe_v2.py symbol ProbeV2.run_stage
section infra/scripts/phase/probe_v2.py symbol ProbeV2.candidate
section infra/scripts/phase/probe_v2.py symbol ProbeV2.assessment_shape
section infra/scripts/phase/probe_v2.py symbol ProbeV2.run_batch
section infra/scripts/phase/phase.py lines 140-180
section infra/scripts/phase/phase.py symbol Phase.prepare_stop
section infra/scripts/phase/phase.py symbol Phase.check_dns
section infra/scripts/phase/phase.py symbol Phase.delete_workload
section infra/scripts/phase/phase.py lines 1970-1974
section infra/scripts/phase/archive.py lines 960-976
section infra/scripts/phase/archive.py symbol check_v2_actor_logs
section infra/scripts/phase/archive.py symbol read_job_pods
section infra/scripts/phase/archive_nonledger.py lines 10-45
section infra/scripts/phase/archive_nonledger.py lines 118-200
section infra/scripts/phase/k03_producer_smoke.py symbol stall_policy
section infra/scripts/phase/k03_producer_smoke.py symbol Smoke.apply_policy
section infra/scripts/phase/k03_producer_smoke.py symbol Smoke.delete_policy
section infra/scripts/phase/namespace_state.py lines 1-20
section infra/scripts/phase/tests/test_phase.py lines 2310-2375
section infra/scripts/phase/tests/test_probe_v2.py lines 1240-1405
section infra/scripts/lifecycle/install-tools.sh lines 1-30
section infra/scripts/lifecycle/check-offline.sh lines 80-95
section infra/cluster/aks.tf lines 24-36
section infra/ephemeral/eventhubs.tf lines 1-38
section infra/ephemeral/outputs.tf lines 1-30
section charts/parchwell/templates/_probe-v2.tpl lines 1-279
section charts/parchwell/values.schema.json lines 1195-1290
section charts/parchwell/tests/test_probe_v2_chart.py lines 50-120
section charts/parchwell/tests/test_probe_v2_chart.py symbol test_batch_3_items_need_their_own_limit
section charts/parchwell/tests/test_loadgen_host.py lines 90-105
section charts/parchwell/tests/check-loadgen-host.sh lines 1-15
section .github/workflows/scenario.yml lines 834-900
section .github/workflows/scenario.yml lines 980-1062
section .github/workflows/dotnet-verification.yml lines 199-318
section .github/workflows/verifier-c5-sizing.yml lines 1-70
section .github/workflows/verifier-c5-mutation.yml lines 1-40
section .github/workflows/scenario-rehearsal.yml lines 1-40
section docs/operations/probe-v2-runtime-limits.json lines 1-56
section docs/operations/probe-v2-batch-3-limits.json lines 1-5
section docs/operations/single-action-contract.md heading Schema-two live probes
section docs/operations/single-action-contract.md heading Scientific decision table
section docs/operations/probe-v2-smoke-contract.md heading Smoke acceptance
section docs/operations/scenario-contract.md heading Live probe batch 2 definitions
section docs/operations/verifier-contract.md heading Schema-two smoke judgement
section docs/operations/verifier-mutation.md heading C09 measurement of the consumer and producer-subject targets
section docs/blueprint.md line 152
section docs/blueprint.md lines 339-345
section docs/blueprint.md lines 618-626
section AGENTS.md heading Handoffs
section docs/agents/factory.md heading Item lifecycle
section docs/agents/factory-control.md heading Plan approval
section docs/agents/factory-control.md heading Scenario workflow dispatch
section docs/agents/factory-scenarios.md heading Evidence pack
section docs/agents/factory-scenarios.md heading Cohort source pins
section scripts/decision-log.py lines 1-20
section scripts/gate-route.py lines 1-30
section results/F02/2026-11-01.md lines 60-72
section scripts/verify-dotnet.sh lines 1-60
```
