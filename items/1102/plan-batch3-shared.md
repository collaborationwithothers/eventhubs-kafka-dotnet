Revision: 2

Changes since revision 1 (`45ec14150f8ebd042dfed83db9ba34ed7a9e89df`), for its [plan check](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1102#issuecomment-8197722534):
- F1: the stop job of a refused selection would have logged in to Azure. New requirement B11, with its tests, makes it stop first. This adds a requirement, so this revision gets a new check.
- F2: the size claim behind the limit of 32 was not a worst case. The text now says what was counted. The value does not change.
- F3: acceptance command A-1 now covers all of pull request 1.
- F4: D1 states the run records read, and Q1 asks only about what they do not show.
- P2 findings: the second image read (B4) and the place of the connection check (C2) are now stated.
- Section 9a (b) states the reading of "reaches the limit". Section 1 asks the approval to adopt the three #1099 decisions. The reading list names two more files.

# Plan: shared probe path changes for A05, A06, D01 and D03 (batch3-shared)

This plan builds the parts that the next scenario batch shares, and changes the design record. Three pull requests do it: the records, the batch route with a higher error limit, and two observation tools. Nothing here runs in Azure, and no item becomes dispatchable yet.

**Read this first.**
- **The new batch is refused until its items exist.** The route admits a batch named `probe-batch-3`. Every selection of it fails before any Azure login, in the batch job and in the stop job, until #1103 or #1104 adds an item's configurations.
- **The recorded-error limit is 32 for the four new items and stays 8 for the others.** For a send stage without diagnostics, 32 errors fit the existing capture size with the other fields at their limits, and 64 do not (section 4).
- **One addition reaches items that already run.** A repeat that passes the error limit gets one more reason, `v2_client_error_limit`. Such a repeat is already incomplete today, so no status or verdict changes (B7).
- **The Data Owner grant is written into ADR-003 only.** No Terraform for it is built here, because the D01 smoke may show that it is not needed (section 8).

Base commit: `main` at `93b8c55b5cd6c112825aefeb7e91d738193b9215`. Every repository citation is read at that commit. Plan branch: `claude/1102-plan`.

## 1. Goal and authority

The issue's `Outcome`, quoted:

> The probe path can carry the four items of the batch, the design record allows the one extra permission that D01 may need, and the inventory says which two items are no longer to be tested.

The issue's `Acceptance criteria`, quoted and numbered by this plan:

> 1. The parts that more than one of the four items needs exist once, and are tested without Azure.
> 2. Items that the probe path already runs behave as before.
> 3. A repeat that reaches the limit on recorded client errors is visible as such in its evidence.
> 4. The design record states which identity may hold the extra permission, on which namespace, for which runs, and on what condition. It is off by default.
> 5. No SAS key or other secret is added to the cluster or the repository.
> 6. Public access to the namespace stays off, and no private endpoint changes.
> 7. The inventory shows F05 and H08 as not to be tested, each with a link to the decision.
> 8. No Azure run, expected outcome or verdict results from this issue.

Where each is met: 1 in the table below, B1 to B11 and C1 to C8. 2 in B3, B5, B9 and C5. 3 in B6 and B7. 4 in A1. 5 and 6 in section 5. 7 in A2 and A3. 8 in B2, B11 and section 5.

**What the four items share.** The needs come from the acceptance criteria of #1103 and #1104 and from the [proposal](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1099#issuecomment-8188110765).

| Part | Needed by | Built in |
|---|---|---|
| Batch name, selections, admission, archive identity, report | A05, A06, D01, D03 | Pull request 2 |
| Error limit of 32 and its visible reason | the client-side items A05, A06 and D01; set for all four so that the batch has one value | Pull request 2 |
| Which kind of address the pod reached, and whether TCP connected | A05 (port 9092), A06 (public address) | Pull request 3 |
| The event hubs and partitions on the namespace at a given moment | D01, D03 | Pull request 3 |
| Port override, network policy on a probe Job | A05 only | #1103 |
| Host alias and public DNS lookup | A06 only | #1103 |
| Admin calls, capped topic loop, Data Owner switch | D01 only | #1104 |
| Creating event hubs up to 200 partitions | D03 only | #1104 |

Goal. After the three pull requests merge, #1103 and #1104 can each be planned by adding item rows and item-only parts to a route that exists.

Authority, in creation order (`python3 scripts/decision-log.py --issue 1102 --issue 1099`, 2026-12-29, exit 0):
- The issue body of #1102: split entry 1 of #1099. It has no comments.
- [Decision 8188989593](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1099#issuecomment-8188989593), points 1, 2, 4, 5 and 6.
- [Decision 8189109726](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1099#issuecomment-8189109726): F05 is dropped, so point 3 of the decision above no longer applies.
- [Decision 8189140610](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1099#issuecomment-8189140610): the item plan is the proposal's "Order and split" table, read without F05. `haripraghash` applied `ready-for-agent` to #1099 at 14:41:05 UTC on 2026-12-29.

These three decisions are on the parent item, and #1102 has no decision that adopts them. The issue body links all three. The approval of this plan should link and adopt them (docs/agents/factory.md "Item lifecycle" step 3).

Predecessors. Both have merged: `c09-run-rehearsal` as #1106 at 2026-12-29T15:13:33Z, and `h02-run-workflow` as #1115 at 2026-12-29T18:09:21Z.

Approval route. Reserved to Hari (docs/agents/factory-control.md "Plan approval", item 2): the plan changes `docs/adr/`, `docs/blueprint.md`, `README.md`, `.github/` and `src/Parchwell.Verifier/`. It names no Azure run, so its approval needs no thumbs-up.

## 2. Scope

Three pull requests, in this order. Each merges green on its own. Pull request 1 depends on neither of the others. Pull request 3 starts after pull request 2 has merged, because both change `infra/scripts/phase/probe_v2.py`.

### Pull request 1: `batch3-records`

Files: `docs/adr/ADR-003.md`, `docs/adr/review-map.md`, `docs/blueprint.md`, `README.md`.

### Pull request 2: `batch3-route`

- Workflow and its pins: `.github/workflows/scenario.yml`, `infra/scripts/lifecycle/check-offline.sh`, `infra/scripts/phase/tests/test_workflow.py`, `tests/Parchwell.ArchitectureTests/DeploymentContracts/WorkflowAuthenticationContractTests.cs`.
- Scripts: `infra/scripts/phase/phase.py`, `infra/scripts/phase/probe_v2.py`, `infra/scripts/phase/archive.py`, `infra/scripts/phase/archive_nonledger.py`.
- Script tests: `infra/scripts/phase/tests/test_phase.py`, `test_probe_v2.py`, `test_archive_config.py`, `test_archive_nonledger.py` and `test_archive_inventory_integration.py` in the same folder.
- Chart: `charts/parchwell/values.schema.json`, `charts/parchwell/tests/test_probe_v2_chart.py`.
- Limits: the new file `docs/operations/probe-v2-batch-3-limits.json`, and its row in `docs/adr/review-map.md`, with the records and reason of the row for `probe-v2-runtime-limits.json`.
- Probe client: `src/Parchwell.LoadGen/SingleActionV2/ProbeV2Options.cs`, and the tests under `tests/Parchwell.LoadGen.Tests/SingleActionV2/`.
- Verifier: `src/Parchwell.Verifier/VerifyRun/SingleAction/ProbeV2Options.cs`, `src/Parchwell.Verifier/VerifyRun/SingleAction/ProbeV2Handler.cs`, the tests under `tests/Parchwell.Verifier.Tests/SingleAction/`, and `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` (by `renew` only).
- Contracts: `docs/operations/single-action-contract.md`, `probe-v2-smoke-contract.md`, `chart-contract.md`, `loadgen-contract.md`, `verifier-contract.md` and `archive-smoke.md` in the same folder.

### Pull request 3: `batch3-observations`

- New: `infra/scripts/phase/namespace_state.py`, `infra/scripts/phase/tests/test_namespace_state.py`, `src/Parchwell.LoadGen/SingleActionV2/ProbeV2ConnectionCheck.cs`, `tests/Parchwell.LoadGen.Tests/SingleActionV2/ProbeV2ConnectionCheckTests.cs`.
- Changed: `src/Parchwell.LoadGen/SingleActionV2/ProbeV2Worker.cs`, `infra/scripts/phase/probe_v2.py`, `infra/scripts/phase/tests/test_probe_v2.py`, `docs/operations/single-action-contract.md`, `docs/operations/loadgen-contract.md`.

A test or a script that only pins a list this plan extends may also change, by adding the new entry and nothing else. The implementation notes name each such file.

### Paths that must not change

`infra/persistent/`, `infra/cluster/`, `infra/ephemeral/`, `scenarios/`, `results/`, `docs/adr/ADR-002.md`, `src/Parchwell.Kafka/`, `src/Parchwell.Scenarios/`, `charts/parchwell/values.yaml`, `charts/parchwell/templates/`, `docs/operations/probe-v2-runtime-limits.json`, every workflow other than `scenario.yml`, and the two mutation targets `SingleActionRepeatJudgement.cs` and `SingleActionConfigurationJudgement.cs`.

`FrozenInventory.cs` keeps F05 and H08. It lists every ID "to test, trace or rule out", and C13 stayed in it when it went out of scope.

### Size (estimates of 2026-12-29, from the edit sites counted in section 2 and similar merged pull requests; not measurements)

| Pull request | Files | Changed lines |
|---|---|---|
| 1 | 4 | 20 to 40 |
| 2 | 27 to 34 | 500 to 800, plus the generated qualification file |
| 3 | 9 | 450 to 700 |

## 3. External contracts

### 3.1 Workflow input

`scenario` gains the option `probe-batch-3`, directly after `probe-batch-2`. No trigger, other input, default or permission changes. The `items` description becomes exactly:

```text
Probe batch items (probe-batch: all or ordered B01,B03,B05,C08,C12,F04; probe-batch-2: smoke all or authentication-controls; batch all or ordered B08,E01,F06; probe-batch-3: A05, A06 or A05,A06, or D01, D03 or D01,D03; idle-observation: all or ordered A02,A03,A04)
```

The six selections of `probe-batch-3`, for `run_kind` `smoke` and `batch` alike: `A05`, `A06`, `A05,A06`, `D01`, `D03`, `D01,D03`. `all` is refused, because decision 8188989593 point 1 keeps the two pairs in separate dispatches. The three boolean inputs must be false.

In `scenario.yml`, every condition that names `probe-batch-2` as a batch scenario names `probe-batch-3` beside it: the three job conditions that exclude batch scenarios, the batch job's condition, and the three artifact names that map to `probe-batch`. The batch stop job's condition gains exactly this alternative:

```text
(inputs.scenario == 'probe-batch-3' && (inputs.run_kind == 'smoke' || inputs.run_kind == 'batch') && contains(fromJSON('["A05","A06","A05,A06","D01","D03","D01,D03"]'), inputs.items) && !inputs.capture_authentication_metadata)
```

The conditions that belong to the authentication controls, and `S_PROBE_V2_EFFECTIVE_SCOPE`, keep naming `probe-batch-2` only.

### 3.2 Failure and reason names

| Name | Where | Meaning |
|---|---|---|
| `unsupported probe batch selection` (existing) | `phase.py validate-batch`, exit 2 | A `probe-batch-3` selection that is not one of the six, or that names an item with no configurations |
| `v2_client_error_limit` (new) | a repeat's `reasons` in the judge's candidate | The client reported at least one error that the capture could not record |
| `v2_connection_record` (new) | `v2-transfer-gap.json` | The connection record is missing, repeated, out of order or malformed |
| `list_failed`, `invalid_list`, `unexpected_state` (new) | the namespace state record | Section 3.5 |

### 3.3 Error limit

A new file, `docs/operations/probe-v2-batch-3-limits.json`, holds exactly:

```json
{
  "capture": {
    "MaxClientErrors": 32
  }
}
```

`docs/operations/probe-v2-runtime-limits.json` and the chart's default values do not change, so the chart test that compares them stays as it is. For a `probe-batch-3` item the script passes the existing table to the chart with this one value replaced. In `values.schema.json`, `runtime.bounds.probe_v2` changes from one constant to an `enum` of two: first the existing table, then the same table with 32. The environment name `ProbeV2__Limits__MaxClientErrors` does not change.

### 3.4 Connection record

The probe client writes one stdout line for an `action` stage of A05 or A06. The marker is `PARCHWELL_PROBE_V2_CONNECTION ` and closed JSON follows it, in snake case, at most 65536 bytes:

| Key | Value |
|---|---|
| `schema_version` | 1 |
| `mode` | `probe_v2_connection` |
| `synthetic` | true |
| `run_id`, `scenario_id`, `configuration_id`, `stage`, `source_commit`, `job_name`, `pod_name`, `pod_uid`, `service_account` | as in the registration line |
| `port` | the port in the client's resolved `bootstrap.servers` |
| `resolution` | `resolved` or `failed` |
| `address_count` | the number of distinct addresses; 0 when `failed` |
| `attempts` | one entry for each address tried, at most 4 |

Each entry of `attempts` has exactly `ordinal` (from 1), `address_family` (`ipv4` or `ipv6`), `address_class`, `outcome` and `elapsed_ms`.
- `address_class` is `private` for 10.0.0.0/8, 172.16.0.0/12 and 192.168.0.0/16, `other` for loopback, link-local and unspecified addresses, and `public` for every other IPv4 address. For IPv6 it is `private` for fc00::/7, `other` for loopback, link-local and unspecified, and `public` otherwise. An IPv4-mapped IPv6 address is classed as its IPv4 address.
- `outcome` is `connected`, `refused`, `timed_out`, `unreachable` or `failed`.
- The record holds no address and no host name.

Bounds: 10 s for name resolution and 10 s for each attempt, one attempt at a time. The most it can add is 50 s. A produce stage uses at most 1800 s before it (five repeats of 330 s, 20 s of statistics and 10 s of cleanup) and its process limit is 1920 s, so 70 s remain for start-up and host cleanup (by arithmetic from the limits file).

### 3.5 Namespace state record

`infra/scripts/phase/namespace_state.py` runs one read command:

```text
az eventhubs eventhub list --resource-group <group> --namespace-name <name> --query "[].{name:name,partitions:partitionCount}" --output json
```

It writes `namespace-state-<label>.json` to the artifact directory. `<label>` matches `^[a-z0-9](?:[a-z0-9-]{0,38}[a-z0-9])?$`. The JSON is closed:

| Key | Value |
|---|---|
| `schema_version` | 1 |
| `mode` | `namespace_state` |
| `run_id`, `source_commit`, `label` | from the frozen phase and the caller |
| `observed_unix_ms` | when the command returned |
| `status` | `matched`, `mismatched` or `incomplete` |
| `reason` | null, `unexpected_state`, `list_failed` or `invalid_list` |
| `expected` | `event_hub_count` and `partition_count`, from the caller |
| `event_hub_count`, `partition_count` | the observed totals; null when `incomplete` |
| `event_hubs` | `name` and `partitions` of each, sorted by name; null when `incomplete` |

The record holds no namespace name, resource group or subscription ID.

### 3.6 ADR-003 text

Pull request 1 adds this paragraph to `docs/adr/ADR-003.md`, after the paragraph that starts "Test-only exception adopted on":

> Test-only exception for D01, adopted by [#1099 decision 8188989593](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1099#issuecomment-8188989593), point 4: only `probe` may hold Azure Event Hubs Data Owner, only at the scope of the ephemeral Event Hubs namespace, only in the D01 runs that an approved plan names, and only if the D01 smoke shows that permission matters. The role is broad: it allows every `Microsoft.EventHub` management and data action ([built-in role definition](https://github.com/MicrosoftDocs/azure-docs/blob/47d6a8b23699a34e1099a55a192a0595100989f9/articles/role-based-access-control/built-in-roles/analytics.md)). It is off by default. No Terraform configuration grants it until the pull requests of D01 add a switch that defaults to false. The grant ends when the run destroys the namespace. Every other identity and role, Blob permissions, disabled local authentication, disabled public network access and the private endpoint remain unchanged. Terraform remains the way this project creates topics (ADR-002).

The last consequence, "SAS scenarios are out of scope (F05 only tests that SAS is rejected).", becomes:

> SAS scenarios are out of scope. F05, which would have tested only that SAS is rejected, is out of scope too ([#1099 decision 8189109726](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1099#issuecomment-8189109726)).

### 3.7 Inventory text

`docs/blueprint.md` section 12, the two rows:

```text
| F05 | SAS PLAIN attempt with local auth disabled | S1 | X: no point in testing it ([#1099 decision 8189109726](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1099#issuecomment-8189109726)) | - |
| H08 | Scheduled re-validation run fails to start | design | X: scenario runs start only by dispatch ([#1099 decision 8188989593](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1099#issuecomment-8188989593), point 6) | - |
```

`README.md`: in the rows F05 and H08, `Unpublished.` becomes `Unpublished (out of scope).`, as in the C13 row.

## 4. Requirements

### Pull request 1

- **A1.** WHEN pull request 1 merges THEN `docs/adr/ADR-003.md` holds the two texts of 3.6. `docs/adr/review-map.md` records, for record 003, the version that `git hash-object docs/adr/ADR-003.md` prints for the merged text, after the author has checked that record's links as that file asks.
- **A2.** WHEN pull request 1 merges THEN `docs/blueprint.md` holds the two rows of 3.7, and its header sentence "Item types changed since, by Hari's decisions" also names F05 and H08 to X with both decision links. The "Totals" lines do not change: they describe the original inventory and its amendment, and the C13 and K05 changes left them alone.
- **A3.** WHEN pull request 1 merges THEN `README.md` shows both rows as 3.7 states.
- **A4.** `docs/blueprint.md` section 9 says "including its explicitly selected test-only probe exception. No identity can create or delete topics." The D01 exception would make both parts wrong. WHEN pull request 1 merges THEN that text reads "including its explicitly selected test-only probe exceptions. No identity can create or delete topics, except `probe` in a D01 run that uses the D01 exception."
- **A5.** WHEN pull request 1 merges THEN the header of `docs/blueprint.md` has a paragraph, after the one on ADR-022's amendment 4, that names the two #1099 decisions as the basis of the ADR-003 exception and says that Hari's merge records approval of the text.

### Pull request 2

- **B1. Selection.** WHEN `scenario` is `probe-batch-3`, the run kind is `smoke` or `batch`, the items are one of the six selections, the three flags are false and every selected item has at least one configuration THEN the selection is valid, and the frozen phase holds the items, the selector as `probe_v2_selection` and the three flags as false.
- **B2. Refusal.** WHEN any part of B1 fails THEN `validate-batch` prints `unsupported probe batch selection` and exits 2. That step runs before the workflow installs tools or logs in to Azure. After this pull request no item of `probe-batch-3` has a configuration, so all six selections are refused.
- **B3. One table.** `probe_v2.py` holds each batch's items and configurations once. `phase.py` takes its item lists for both V2 batches from there. The last configuration of an item, which today is `C11` for F06 and otherwise `C1`, comes from that table. WHEN the scenario is `probe-batch-2` THEN every selection, stage list, job count, report field and exit code is what it is today.
- **B4. Batch run.** WHEN a valid `probe-batch-3` selection runs THEN `run_batch` uses the report of a scientific batch for `batch` and `probe-v2-smoke.json` for `smoke`, runs only the selected items' stages, passes `probe_namespace_data_roles` false, runs no permission audit, and lists the unselected items of `probe-batch-3` as not selected. The run prefix stays `probe`. Cleanup deletes the run's Jobs and ConfigMaps, and the image digest read gets a second attempt after exit 1 or 124, both as for `probe-batch-2`.
- **B5. Limit.** WHEN the item is A05, A06, D01 or D03 THEN the recorded-error limit is 32 in the probe client, the judge, the chart schema, the transfer check and the archive check. WHEN it is any other V2 item THEN it is 8 in all five. Each place takes the item from its own configuration: the client's and judge's options, the chart's `scenario_id`, the frozen job record, and the archive's unit. None takes it from the capture. The other limit fields do not change.
- **B6. Reaching the limit.** WHEN a client reports exactly the limit of errors THEN all are recorded and the repeat has no limit diagnostic. WHEN it reports one more THEN the repeat keeps the first ones and its `diagnostics` are `capture_limit` and `capture_rejected:MaxClientErrors:observed=33:allowed=32` (or `observed=9:allowed=8`). The repeat then stops, as today.
- **B7. Visible reason.** WHEN a repeat's `diagnostics` hold an entry that starts `capture_rejected:MaxClientErrors:` THEN the judge adds `v2_client_error_limit` to that repeat's `reasons`, beside `v2_capture_limit`. The repeat's status is what it is without the new reason. This applies to every V2 item. The change is in `ProbeV2Handler.cs`, so neither mutation target changes.
- **B8. Archive.** WHEN the scenario is `probe-batch-3` THEN `archive.py` and `archive_nonledger.py` accept the phase `single-action`, the prefix `probe` and the six selections, and treat its units as V2 units. Both files keep their own tables, because the archive checks one against the other. WHEN a selected item has no configuration in either table THEN the archive refuses the phase as it refuses an unknown item. It never reports an empty inventory as complete.
- **B9. Chart.** WHEN the mode is a V2 mode THEN the schema accepts the four new items as `scenario_id`, requires `probe_namespace_data_roles` false for them, and requires `MaxClientErrors` 32 for them and 8 for B08, E01 and F06. The template still fails with `probe-v2 item mismatch` for the four, until #1103 or #1104 adds their stages.
- **B10. Contracts.** The operations documents in section 2 state the batch, the six selections, the two limits, the new reason and the two archive tables. Each fact is stated in the document that owns it, and the others link to it.
- **B11. Stop job.** WHEN the scenario is `probe-batch-3` THEN `prepare-stop` validates the selection by B1 before it creates a directory or writes an output, as it does for `probe-batch-2`. WHEN the selection is refused THEN it prints `unsupported probe batch selection` and exits 2, so the job's later steps, `azure/login` and `stop-cluster` included, do not run. WHEN the selection is valid THEN the stop runs whatever the batch job's result was.

Why 32. A blocked producer reports for up to 350 s (a 330 s window and 20 s of statistics). librdkafka v2.16.0 passes an identical broker error to the application at most once in 30 s for each broker (`src/rdkafka_broker.c` lines 632 to 636 and 679 to 686), which gives about 12, an estimate of 2026-12-29. Errors whose text differs are not held back, so 12 is not a bound. The upper side is the capture limit of 2097152 bytes: counting only the statistics report, the settings, one key and value and the error list at their limits, with plain ASCII error text, five repeats take 2066120 bytes at 32 errors and 2248040 at 64 (by script). This is not a worst case. A read stage with every field at its limit passes the capture limit at 32 errors, and a send stage with 100 diagnostics of 2048 bytes passes it at 8 as well. The capture is then not written, and the transfer fails. The proposal's own inference is only that a blocked client may pass 8.

### Pull request 3

- **C1. Connection check.** WHEN the item is A05 or A06 and the stage is `action` THEN the client resolves the bootstrap host and tries a TCP connection to each of the first four distinct addresses, in the order the resolver gives them, and writes the record of 3.4. It sends no bytes.
- **C2. Order.** The check starts once, after the loop over the five repeats has ended, whether or not a client cleanup failed. It cannot act on a measured first connection. Its line stands between the registration line and the capture line.
- **C3. Isolation.** WHEN the check fails in any way THEN the repeats, the capture and the exit code are what they are without it. A resolution error or timeout gives `resolution` `failed`, `address_count` 0 and no attempts. An error that is not a refusal, a timeout or an unreachable network or host gives `outcome` `failed`. WHEN the process is stopping THEN the check stops and writes no line.
- **C4. Transfer.** WHEN the frozen job record is an `action` stage of A05 or A06 THEN `probe_v2.py` requires exactly one connection line in the order of C2, checks its shape and identity against the frozen record and the pod, and writes it to `<job>/connection.json` in the artifact directory. Otherwise it writes the transfer gap `v2_connection_record`, and the transfer fails.
- **C5. Other items.** WHEN the item is any other THEN the client writes no connection line and the transfer does not look for one.
- **C6. Namespace state.** WHEN `observe(label, expected_event_hubs, expected_partitions)` runs and the list is valid THEN it writes the record of 3.5 with `matched` when both totals equal the expected ones, and otherwise with `mismatched` and `unexpected_state`.
- **C7. Namespace state failures.** WHEN the command fails, times out after 60 s or exceeds 1048576 bytes THEN the record is `incomplete` with `list_failed`. WHEN the output is not a JSON array of objects with exactly a non-empty string `name` and an integer `partitions` of at least 1, or a name repeats, THEN it is `incomplete` with `invalid_list`. An empty array is valid and has totals 0 and 0. It returns true only for `matched`. WHEN a record with that label exists THEN it raises and leaves the file as it is.
- **C8. Coordinates.** The resource group and the namespace name come from `namespace_id` in the Terraform output `probe_v2_role_scope`, which must match the full resource ID form `/subscriptions/<guid>/resourceGroups/<group>/providers/Microsoft.EventHub/namespaces/<name>`. WHEN it does not match THEN the function raises before it runs the command.

No caller of `observe` is added here. #1104 decides when it runs and with which expected totals.

### Standing fixture rule (pull requests 2 and 3)

When an existing test's fixture is rejected by a new check, the implementer does exactly one of:
- (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises;
- (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce.

This never permits removing a case, loosening an assertion or changing a check. The implementation notes list each change with the check that forces it. The cold review and Codex review check each one. Model: [#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567), point 2.

Two existing assertions must change in pull request 2 because they pin exact content, and the change keeps their strength:
- `test_probe_v2_chart.py` line 205 compares the limits file, the chart defaults and the schema's constant. Its last operand becomes the first `enum` entry, and a new assertion compares the second entry with the table that holds 32.
- `test_workflow.py` line 1001 pins the SHA-256 of `scenario.yml`. It becomes the hash of the new file, and the comment above it names this issue, as earlier changes did.

The test gate may send either change to Hari, who merges the pull request in any case.

## 5. Invariants and safety rules

- No workflow is dispatched. No session holds Azure credentials.
- No file under `infra/ephemeral/` or `infra/persistent/` changes, so no identity, network, private endpoint or public access setting changes.
- No secret is added. The two new records hold no address, namespace name, subscription ID or tenant ID.
- No `scenario.yaml` or `expected.yaml` is added or changed.
- The workflow's trigger stays `workflow_dispatch` only (AGENTS.md hard safety rules 8 and 9).
- `probe-batch-2` and the older `probe-batch` keep their selections, jobs, limits and reports.

## 6. Test map

Tests of `probe-batch-3` that need an admitted item add rows to the script's table inside the test: A05 with `C0` and `C1`, each with the stages `action` (loadgen, 1980 s), `read` (probe, 900 s) and `judge` (verifier, 120 s). These rows are test data and decide nothing for #1103.

| Req. | Test (file) | Inputs | Expected | Must reject |
|---|---|---|---|---|
| A1 to A5 | the `git grep` commands of A-1 | the merged text | each text found once, and none of the old texts | a row changed in one file only |
| B1 | `test_probe_batch_3_selection_is_frozen_when_items_have_configurations` (`test_phase.py`) | injected rows; `A05`; both run kinds | items `["A05"]`, `probe_v2_selection` `A05`, three flags false | a freeze that drops the selector |
| B2 | `test_probe_batch_3_refuses_every_selection_without_configurations` (`test_phase.py`) | real table; the six selections, both run kinds | exit 2 and `unsupported probe batch selection`, 12 times | an admission that checks only the names |
| B2 | `test_probe_batch_3_refuses_other_selections` (`test_phase.py`) | rows injected for all four items; `all`, empty, `A06,A05`, `A05,D01`, `a05`, `B08`, `A05,A05`; then `A05` with each flag true | exit 2 each time | a subset check over all four items, which accepts `A05,D01` |
| B4 | `test_image_readback_exhaustion_preserves_status_and_never_publishes_partial_map` (`test_phase.py`), two cases added | `probe-batch-3` with exit 1 and with exit 124 | 2 attempts each | one attempt for the new batch |
| B11 | `test_v2_stop_rejects_case_variants_and_invalid_selection_before_private_or_azure_work` (`test_phase.py`), cases added | real table: the six selections with both run kinds; `all`; `A05,D01` | exit 2, no command run, no directory, no output written | `prepare_stop` left as it is, which accepts `probe-batch-3` without validating it |
| B11 | `test_probe_batch_3_stop_accepts_admitted_selection` (`test_phase.py`) | rows injected for A05; `A05`; both run kinds | exit 0 and a `private_directory` output | a stop that refuses the whole batch and leaves the cluster running |
| B11 | `test_capture_validation_and_actual_stop_prerequisites` (`test_workflow.py`), a third list added | the six selections, both run kinds, real table | the select step exits 2, the stop job's condition is true, and `prepare-stop` exits 2 | a list that treats them as admitted. #1103 and #1104 move their selections to the admitted list |
| B2, 3.1 | `test_workflow.py`, existing condition tests extended | the six selections, `all`, `A05,D01`, capture flag true | stop job runs for the six only; batch job runs for `probe-batch-3`; the three ordinary jobs do not; options and `items` text as in 3.1 | a condition added to the batch job but not to the stop job, which would leave the cluster running |
| 3.1 | `WorkflowAuthenticationContractTests` | `scenario.yml` | the new batch condition; the authentication factors unchanged | `probe-batch-3` admitted to the authentication controls |
| B3 | every existing test in `test_probe_v2.py` | unchanged | unchanged: 49 jobs in a full smoke, 165 admissions | any change to batch 2 |
| B3 | `test_final_configuration_comes_from_the_table` (`test_probe_v2.py`) | B08, E01, F06; A05 with injected rows | `C1`, `C1`, `C11`, `C1` | a number-sorted-as-text rule, which gives `C9` for F06 |
| B4 | `test_probe_batch_3_runs_only_selected_items` (`test_probe_v2.py`) | injected rows; `A05`; both run kinds | 6 jobs, 10 action slots, no audit, `probe_namespace_data_roles` false, not selected `A06`, `D01`, `D03`; the report name of B4 | a run that audits, or that lists batch 2 items |
| B5 | `Given_Item_When_ValidatingErrorLimit_Then_OnlyItsOwnLimitIsAccepted` (LoadGen and Verifier `ProbeV2OptionsTests`) | A05, A06, D01, D03, B08, E01, F06 with 7, 8, 9, 31, 32 and 33 | 32 only for the first four; 8 only for the last three; otherwise `v2_fixed_bounds` | one limit for all items |
| B5 | `test_error_limit_follows_the_frozen_item` (`test_probe_v2.py`) | captures with 8, 9, 32 and 33 errors, frozen item B08 or A05 | B08 accepts 8 and rejects 9; A05 accepts 32 and rejects 33 | a check that reads the item from the capture: a capture that says A05 under frozen item B08 with 9 errors must fail |
| B5 | the same boundary in `test_archive_inventory_integration.py` | B08 unit with 8 and 9 errors | accepted; unavailable projection | an archive call that keeps no item |
| B5, B9 | `test_batch_3_items_need_their_own_limit` (`test_probe_v2_chart.py`) | A05, A06, D01, D03 with 32, 8 and with roles true; B08 with 32 | 32: fails only with `probe-v2 item mismatch`; the other three: a schema error | a schema that accepts either limit for every item |
| B6 | `Given_ErrorsAtAndAboveTheLimit_When_Captured_Then_OnlyTheExcessIsRejected` (`ProbeV2CaptureTests`) | 8 and 9 with the F06 limits; 32 and 33 with the A05 limits | no diagnostics at 8 and 32; the two diagnostics of B6 at 9 and 33; 8 and 32 errors kept | an off-by-one limit |
| B7 | `Given_ErrorLimitDiagnostic_When_JudgeRuns_Then_ReasonNamesTheLimit` (`ProbeV2HandlerTests`) | F06 C0 action, repeat 3 with the diagnostics of B6 at 9; the same with `capture_rejected:MaxErrorBytes:observed=1025:allowed=1024` | the candidate's repeat 3 holds `v2_client_error_limit` and `v2_capture_limit` and is `incomplete`; the second case holds only `v2_capture_limit`; repeats 1, 2, 4 and 5 hold neither | a reason added for any capture limit, or to every repeat |
| B8 | `test_probe_batch_3_archive_identity_and_refusal` (`test_archive_config.py`, `test_archive_nonledger.py`) | injected rows and the real tables; `A05`, `A05,D01` | with rows: 6 units; without rows and for `A05,D01`: refused | an inventory of zero units that passes |
| C1, C3 | `ProbeV2ConnectionCheckTests` with an injected resolver and connector, and one real loopback listener | one address connected; one refused; a connector that never returns, under a test clock at 9999, 10000 and 10001 ms; network unreachable; another error; resolver error; resolver timeout at the same three times; 0, 1, 4 and 5 addresses; a duplicate address | the outcomes of 3.4; `timed_out` from 10000 ms; 0 gives `resolved` with no attempts; 5 gives `address_count` 5 and 4 attempts; the duplicate is tried once | a check that stops at the first address, or that throws |
| C1 | `Given_Address_When_Classified_Then_ClassFollowsItsRange` | 9.255.255.255, 10.0.0.0, 10.255.255.255, 11.0.0.0, 172.15.255.255, 172.16.0.0, 172.31.255.255, 172.32.0.0, 192.167.255.255, 192.168.0.0, 192.168.255.255, 192.169.0.0, 127.0.0.1, 169.254.1.1, 0.0.0.0, ::1, fe80::1, fc00::1, fdff::1, 2001:db8::1, ::ffff:10.0.0.1 | public, private, private, public, public, private, private, public, public, private, private, public, other, other, other, other, other, private, private, public, private | a prefix match on `172.` |
| C2, C5 | `Given_Item_When_WorkerRuns_Then_OnlyTheTwoItemsWriteOneConnectionLine` | the applies-to rule for A05 and A06 with `action` and `read`, and for D01, D03, B08, E01, F06 with `action`; a B08 worker run through the existing fake sessions | true for A05 and A06 `action` only; the B08 run writes no connection line | a line for every item |
| C2, C4 | `test_connection_record_is_required_ordered_and_closed` (`test_probe_v2.py`) | frozen A05 action with injected rows: one valid line; none; two; after the capture; one unknown key; a wrong pod UID; `attempts` of 5; B08 with none | `connection.json` for the first; `v2_connection_record` for the next six; B08 transfers | a transfer that accepts a missing line |
| C6 to C8 | `test_namespace_state.py`, with a fake command | 3 hubs with 32, 32 and 4 partitions, expected 3 and 68; expected 3 and 69; expected 4 and 68; an empty array, expected 0 and 0; exit 1; exit 124; output one byte over the limit; an object; `partitions` 0, 1, null, true and "32"; a repeated name; an extra key; an existing label; a bad label; a malformed resource ID | `matched` with 3 and 68; `mismatched` twice; `matched`; `list_failed` three times; `invalid_list` except for 1; `invalid_list` twice; three raises, with no command run for the last two | a totals check that ignores the hub count, or a boolean read as 1 |

The connection check's call site for A05 and A06 cannot run end to end before #1103 adds their stages. The applies-to rule and the transfer check cover it here, and #1103's plan covers the call (section 8).

## 7. Acceptance commands

Run on Linux from the repository root, with the pinned tools of `infra/scripts/lifecycle/install-tools.sh` on `PATH`. The script needs CPython 3.12.

- **A-1** (pull request 1): `npm run check:docs`, with each warning fixed or explained; and `git grep -c` for `Test-only exception for D01`, for `X: no point in testing it`, for `X: scenario runs start only by dispatch` and for `in a D01 run that uses the D01 exception`. Evidence: a count of 1 in the one file that holds each. The same command gives 1 in `docs/adr/ADR-003.md` for `F05, which would have tested only that SAS is rejected`; 1 each in `README.md` for `Local authentication rejection | Unpublished (out of scope).` and `Scheduled re-validation startup | Unpublished (out of scope).`; and 3 each in `docs/blueprint.md` for `issuecomment-8188989593` and `issuecomment-8189109726` (header sentence, header paragraph and row). `git grep -F` finds nothing in those three files for `F05 only tests that SAS is rejected` or `No identity can create or delete topics. Assignments`. Also `git hash-object docs/adr/ADR-003.md`. Evidence: it equals the version in the row 003 of `docs/adr/review-map.md`.
- **A-2** (2 and 3): `python3 -m unittest discover -s infra/scripts/phase/tests -p 'test_*.py'`. Evidence: `OK`.
- **A-3** (2): `bash infra/scripts/lifecycle/check-offline.sh`. Evidence: exit 0. It includes the chart tests and the pinned workflow inputs.
- **A-4** (2 and 3): `./scripts/verify-dotnet.sh`. Evidence: exit 0.
- **A-5** (2): on the committed head, `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py renew --head <head> --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json --basis <text>`, a commit, then `c5_runtime.py check --base <merge base> --head <head> --qualification <the same file>`. Evidence: `status` is not `rejected`. It needs full git history. Pull request 3 runs the `check`, and `renew` only when the check asks for it.
- **A-6** (2): with `PARCHWELL_SCENARIO=probe-batch-3`, each run kind and each of the six selections, `python3 infra/scripts/phase/phase.py validate-batch`. Evidence: exit 2 and `unsupported probe batch selection`, 12 times.

**Tried on the base commit, 2026-12-29.**
- A-2 in part: `test_probe_v2.py` (54), `test_phase.py` (155), `test_workflow.py` (45), `test_archive_config.py` (30), `test_archive_nonledger.py` (8), `test_archive_inventory_integration.py` (24) and `test_archive_v2_candidate_projection.py` (4) pass. The first two need `helm`: without it 31 to 101 of their cases fail.
- A-3 was traced, not run. `test_probe_v2_chart.py` on its own exits 0 with helm 4.3.1.
- A-4 in part: `ProbeV2CaptureTests` (35), and `ProbeV2OptionsTests` with `ProbeV2HandlerTests` (316), pass.
- A-5 in a scratch clone with full history, with a trial of the two verifier changes: `check` reported `stale_inputs` and `unaccounted_inputs`, `renew` renewed exactly the two changed files, and `check` then accepted the head. In a shallow clone the same steps report `missing_measurement`.
- A-6: exit 2 with `unsupported scenario`, as expected before the change.

## 8. Deferred work

| Item | On the verdict path | Why it may wait | Who and when | Done when |
|---|---|---|---|---|
| Item rows, stages, client actions, chart stages and judge rules of A05 and A06, and the end-to-end test of the connection check's call | Yes, for A05 and A06 | The split puts them in entry 2, and their configurations belong to its plan | #1103's sessions, after pull requests 2 and 3 | #1103's plan and tests |
| The same for D01 and D03, the admin calls, and the caller of `observe` | Yes, for D01 and D03 | Entry 3 | #1104's sessions, after pull requests 2 and 3 | #1104's plan and tests |
| The Terraform switch for Data Owner | Only if the D01 smoke shows that permission matters | Decision 8188989593 point 4 makes the grant conditional, so building it now could add a broad grant that is never needed | #1104's sessions, after that smoke | A switch that defaults to false, with a Terraform test for both values |
| A passing C5 mutation run on `main` | Yes, for the next verdict that relies on a mutation run | docs/agents/factory-scenarios.md "Evidence pack" accepts the run only on `main` after the merge. No target source changes here | The control session of this batch, before the first verdict pull request of #1103 or #1104 | `break_passed` true on a run at or after the merge of pull request 2 |

## 9. Deployment assumptions

Nothing in this issue runs in Azure. Two parts rest on behaviour that no offline test shows. Neither is on a path that can run before #1103 or #1104 adds a caller, and each fails visibly.

- **D1.** The workflow's identity may run `az eventhubs eventhub list`, and the command returns every event hub with `name` and `partitionCount`.
  - Read: `GET /repos/{owner}/{repo}/actions/jobs/161110398734/logs`, job `full-C3` of Scenario run [52096352609](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/52096352609), 2026-12-27, conclusion `success`. The runner had Azure CLI 2.94.1. In that job the same identity created, refreshed and destroyed the event hubs of the namespace through Terraform.
  - Read: the CLI source at tag [`azure-cli-2.94.1`](https://github.com/Azure/azure-cli/blob/azure-cli-2.94.1/src/azure-cli/azure/cli/command_modules/eventhubs/aaz/latest/eventhubs/eventhub/_list.py), 2026-12-29. It pages through all results and flattens `partitionCount`.
  - Not shown by any record: this list command run by that identity. If it fails, the record is `incomplete`.
- **D2.** 32 recorded errors are enough for a blocked client.
  - Read: `results/F02/2026-11-01.md` lines 67 to 71. All five repeats of the `nativejwt` arm passed the limit of 8. That was a failing login, not a blocked port, so it shows that 8 can be passed and not that 32 is enough.
  - Not shown: K03 blocked a connection that was already open, not a first one. If 32 is too low, the repeat is incomplete with `v2_client_error_limit`.

How the evidence would be taken: for D1, by the first smoke of #1104, idle. For D2, by the first smoke of #1103, on a fresh connection, idle. Both need the risk accepted by name until then (Q1).

## 9a. Plan-check questions

(a) **Effort that scales.** None. Every list in this plan is fixed.

(b) **Stricter or broader than the authority.**
- Stricter: `all` is refused for `probe-batch-3`, from decision 8188989593 point 1.
- Broader: a single item of a pair can be selected. The decision sets which items share a dispatch, not that one cannot be repeated alone. An approved plan still names every run.
- Broader: the new reason reaches items that already run (B7). Criterion 3 speaks of "a repeat" with no item limit. Criterion 2 holds because status, outcome and verdict do not change.
- Criterion 3 says "reaches the limit". This plan reads it as one error more than the limit, because at exactly the limit nothing is lost and the capture holds every error.
- The limit applies to D01 and D03 too, although only a blocked client is known to need it.
- The two observation tools are here because criterion 1 asks for every part that more than one item needs. Each is needed by two items of one later entry.
- A4 corrects a sentence that the issue does not name, because the exception would make it false.

(c) **Tests that depend on something not on `main` or in the pull request.** The injected rows are test data in the pull request. The fake `az` output follows the CLI source and is D1.

(d) **Routes.** At the base commit:

| Route | Evidence that it accepts the change |
|---|---|
| `.NET verification`, mutation qualification job | `.github/workflows/dotnet-verification.yml` lines 199 to 245 run `c5_runtime.py check`. The trial in section 7 shows it accepts a renewal of the two verifier files |
| `.NET verification`, verifier test gate and wider test gate | lines 274 to 281. The plan adds tests and cases and removes none |
| `.NET verification`, Azure trigger gate | lines 297 to 313. No trigger changes |
| `Lifecycle verification` | `dotnet-verification.yml` lines 382 to 451 run `check-offline.sh`, which pins the whole input block of `scenario.yml` (lines 86 to 89). It would reject the new option, so pull request 2 changes that pin |
| `Codex review gate` | A judgement, not a route |
| `phase.py` admission | line 97 refuses an unknown scenario and lines 135 to 157 list the items. Requirement B1 changes both |
| The stop job | `phase.py` line 591 names the scenarios that `prepare-stop` validates. Requirement B11 adds the batch |
| `check-loadgen-host.sh` | `dotnet-verification.yml` line 455 runs it. Its test names no probe V2 item or limit |
| The archive | `archive.py` lines 980 to 996, 2107 to 2200, 2367, 2464 to 2478 and 2587 to 2602, and `archive_nonledger.py` lines 118 to 121, name the batches. Requirement B8 changes them. `check_v2_actor_logs` keeps a line it does not know as text, so the connection line passes |
| C5 mutation on `main` | Section 8 |

(e) **Where each check's inputs come from.**

| Check | Inputs and sources |
|---|---|
| Selection (B1, B2, B11) | The dispatch inputs are judged. The table in `probe_v2.py` is a constant |
| Error limit (B5) | The capture is judged. The limit is a constant chosen by the item in the options, the chart values, the frozen job record or the archive's unit. A capture that names another item does not change it, and a test shows that |
| `v2_client_error_limit` (B7) | The repeat's diagnostics are judged. The prefix is a constant |
| Archive refusal (B8) | The frozen phase is judged. The tables are constants |
| Connection record (C4) | The log line is judged. Identity comes from the frozen record and the pod read from Kubernetes. The shape is a constant |
| Namespace state (C6, C7) | The listing is judged. The expected totals come from the caller |

(f) **Rules moved out of a startup file.** None.

## 10. Sources

- Azure CLI source at tag `azure-cli-2.94.1`, linked in D1, read with `curl`; the file is identical on branch `dev` on 2026-12-29.
- librdkafka v2.16.0, [`src/rdkafka_broker.c`](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_broker.c), read 2026-12-29 with `curl`: identical errors are suppressed for 30 s (lines 632 to 636), and an error that is not suppressed goes to the application (lines 679 to 686).
- Azure built-in roles, [`analytics.md`](https://github.com/MicrosoftDocs/azure-docs/blob/47d6a8b23699a34e1099a55a192a0595100989f9/articles/role-based-access-control/built-in-roles/analytics.md) lines 19 to 34, read 2026-12-29 with `curl`: Azure Event Hubs Data Owner has the actions and data actions `Microsoft.EventHub/*`.
- Azure CLI reference, [`az eventhubs eventhub list`](https://learn.microsoft.com/en-us/cli/azure/eventhubs/eventhub?view=azure-cli-latest), read 2026-12-29 with `curl`: the command and its two required parameters.
- Repository files at the base commit, as cited.

## 11. Reading list

```reading-list
base 93b8c55b5cd6c112825aefeb7e91d738193b9215
change docs/adr/ADR-003.md
change docs/adr/review-map.md
change docs/blueprint.md
change README.md
change .github/workflows/scenario.yml
change infra/scripts/lifecycle/check-offline.sh
change infra/scripts/phase/phase.py
change infra/scripts/phase/probe_v2.py
change infra/scripts/phase/archive.py
change infra/scripts/phase/archive_nonledger.py
change infra/scripts/phase/namespace_state.py
change infra/scripts/phase/tests/test_phase.py
change infra/scripts/phase/tests/test_probe_v2.py
change infra/scripts/phase/tests/test_workflow.py
change infra/scripts/phase/tests/test_archive_config.py
change infra/scripts/phase/tests/test_archive_nonledger.py
change infra/scripts/phase/tests/test_archive_inventory_integration.py
change infra/scripts/phase/tests/test_namespace_state.py
change charts/parchwell/values.schema.json
change charts/parchwell/tests/test_probe_v2_chart.py
change docs/operations/probe-v2-batch-3-limits.json
change docs/operations/single-action-contract.md
change docs/operations/probe-v2-smoke-contract.md
change docs/operations/chart-contract.md
change docs/operations/loadgen-contract.md
change docs/operations/verifier-contract.md
change docs/operations/archive-smoke.md
change src/Parchwell.LoadGen/SingleActionV2/ProbeV2Options.cs
change src/Parchwell.LoadGen/SingleActionV2/ProbeV2Worker.cs
change src/Parchwell.LoadGen/SingleActionV2/ProbeV2ConnectionCheck.cs
change src/Parchwell.Verifier/VerifyRun/SingleAction/ProbeV2Options.cs
change src/Parchwell.Verifier/VerifyRun/SingleAction/ProbeV2Handler.cs
change tests/Parchwell.LoadGen.Tests/SingleActionV2/ProbeV2OptionsTests.cs
change tests/Parchwell.LoadGen.Tests/SingleActionV2/ProbeV2CaptureTests.cs
change tests/Parchwell.LoadGen.Tests/SingleActionV2/ProbeV2ConnectionCheckTests.cs
change tests/Parchwell.Verifier.Tests/SingleAction/ProbeV2OptionsTests.cs
change tests/Parchwell.Verifier.Tests/SingleAction/ProbeV2HandlerTests.cs
change tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json
change tests/Parchwell.ArchitectureTests/DeploymentContracts/WorkflowAuthenticationContractTests.cs
section docs/adr/ADR-003.md lines 1-21
section docs/adr/ADR-002.md lines 1-17
section docs/adr/review-map.md lines 1-25
section docs/blueprint.md lines 1-30
section docs/blueprint.md lines 464-466
section docs/blueprint.md lines 672-678
section docs/blueprint.md lines 690-727
section README.md lines 60-80
section .github/workflows/scenario.yml lines 1-75
section .github/workflows/scenario.yml lines 834-900
section .github/workflows/scenario.yml lines 985-1020
section .github/workflows/scenario.yml lines 1055-1125
section .github/workflows/dotnet-verification.yml lines 199-318
section .github/workflows/dotnet-verification.yml lines 380-455
section infra/scripts/lifecycle/check-offline.sh lines 80-95
section infra/scripts/lifecycle/install-tools.sh lines 1-30
section infra/scripts/phase/phase.py lines 65-66
section infra/scripts/phase/phase.py lines 93-170
section infra/scripts/phase/phase.py lines 397-408
section infra/scripts/phase/phase.py lines 432-442
section infra/scripts/phase/phase.py lines 485-575
section infra/scripts/phase/phase.py lines 588-600
section infra/scripts/phase/phase.py lines 1548-1610
section infra/scripts/phase/phase.py lines 1895-1935
section infra/scripts/phase/probe_v2.py lines 12-30
section infra/scripts/phase/probe_v2.py symbol stages
section infra/scripts/phase/probe_v2.py symbol ProbeV2.selection
section infra/scripts/phase/probe_v2.py symbol ProbeV2.values
section infra/scripts/phase/probe_v2.py symbol ProbeV2.scope
section infra/scripts/phase/probe_v2.py symbol ProbeV2.capture_shape
section infra/scripts/phase/probe_v2.py symbol ProbeV2.transfer
section infra/scripts/phase/probe_v2.py symbol ProbeV2.candidate
section infra/scripts/phase/probe_v2.py symbol ProbeV2.assessment_shape
section infra/scripts/phase/probe_v2.py symbol ProbeV2.run_batch
section infra/scripts/phase/archive.py lines 978-1000
section infra/scripts/phase/archive.py symbol check_v2_actor_logs
section infra/scripts/phase/archive.py lines 2360-2372
section infra/scripts/phase/archive.py symbol manifest_run
section infra/scripts/phase/archive.py lines 2582-2606
section infra/scripts/phase/archive_nonledger.py lines 1-45
section infra/scripts/phase/archive_nonledger.py lines 115-205
section infra/ephemeral/identity.tf lines 1-45
section infra/ephemeral/outputs.tf lines 1-50
section infra/ephemeral/eventhubs.tf lines 1-64
section charts/parchwell/values.schema.json lines 1140-1215
section charts/parchwell/values.yaml lines 214-262
section charts/parchwell/tests/test_probe_v2_chart.py lines 200-290
section infra/scripts/phase/tests/test_workflow.py lines 990-1006
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol renewal_citations
section scripts/decision-log.py lines 1-30
section scripts/verify-dotnet.sh lines 1-60
section infra/scripts/phase/tests/test_archive_v2_candidate_projection.py lines 1-20
section results/F02/2026-11-01.md lines 60-72
section infra/scripts/phase/phase.py lines 630-645
section infra/scripts/phase/tests/test_phase.py lines 1159-1184
section docs/agents/factory-control.md heading Plan approval
section AGENTS.md heading Hard safety rules
section charts/parchwell/templates/_probe-v2.tpl lines 1-85
section docs/operations/probe-v2-runtime-limits.json lines 1-56
section docs/operations/single-action-contract.md heading Schema-two live probes
section docs/operations/probe-v2-smoke-contract.md heading Live probe batch 2 smoke
section docs/operations/chart-contract.md heading Schema-two execution
section docs/operations/loadgen-contract.md heading Schema-two capture
section docs/operations/verifier-mutation.md lines 100-108
section docs/agents/factory-scenarios.md lines 18-24
section src/Parchwell.LoadGen/SingleActionV2/ProbeV2Options.cs lines 1-104
section src/Parchwell.LoadGen/SingleActionV2/ProbeV2Capture.cs lines 45-60
section src/Parchwell.LoadGen/SingleActionV2/ProbeV2Worker.cs lines 1-35
section src/Parchwell.Kafka/Configuration/FrozenInventory.cs lines 1-34
section src/Parchwell.Verifier/VerifyRun/SingleAction/ProbeV2Options.cs lines 30-60
section src/Parchwell.Verifier/VerifyRun/SingleAction/ProbeV2Options.cs lines 104-162
section src/Parchwell.Verifier/VerifyRun/SingleAction/ProbeV2Handler.cs lines 112-145
section src/Parchwell.Verifier/VerifyRun/SingleAction/SingleActionRepeatJudgement.cs lines 124-220
section src/Parchwell.Verifier/VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs lines 212-342
section results/K03/2026-12-25.md heading Not tested
```

## 12. Open questions for Hari

**Q1. Do you accept two risks of section 9 by name until the first smokes of #1104 and #1103 test them: D1, that no record shows the event hub list command run by our workflow identity, and D2, that 32 recorded errors may be too few for a blocked client?** Recommended: yes. Neither can affect a run before those issues have their own approved plans, and both fail visibly.

## 13. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract of section 3, a requirement of section 4 or the scope of section 2, when `renew` refuses a file, or when a test of `probe-batch-2` needs a different expected value.
