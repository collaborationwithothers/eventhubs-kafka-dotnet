# Plan: A05 evidence pack and proposed verdict (a05-verdict)

This plan publishes the A05 run: a producer whose port 9093 was blocked before it started, and a producer that tried port 9092. One pull request, labelled `verdict`, adds the report, its data, the generator, the README row and one corrected sentence in docs/blueprint.md. The approved rules give `confirmed`; the verdict and the merge are Hari's.

Revision: 2. Base commit: `main` at `725c4465ccb26c1048717d309377945e4ee66c67`. Every repository citation is read there unless another commit is named. Plan branch `claude/1103-plan`. "Parent plan" means `items/1103/plan-a05-a06.md` at `59bc252fd85f94863ee252a0758dbd8cb38adb29`. "A06 plan" means `items/1103/plan-a06-error-totals.md` at `f8b14155323c1405411bd054a5edd5f087d12d88`. "Run head" means `9dc28e553be36c8f218b8742608e7abb8c744851`.

**Read this first.** The evidence is complete for the verdict. Two repository rules still stand in the way, and only Hari can settle them:
- The run's private archive reports itself as incomplete, and ADR-020 holds a publication on that. The public artifact also lacks the pod logs of the six client Jobs, which the evidence-pack rule asks for (Q1, section 1.3).
- No mutation run covers the verifier as it is on `main` today (Q2, section 1.4).

## 1. Goal and authority

The issue's `Outcome`, quoted:

> Two published results say what a Kafka client reports, and when, in two network faults: port 9093 is blocked before it first connects, and the namespace name resolves to the public address while public access is off. The first also says whether anything answers on port 9092.

This plan delivers the first of the two results. A06 follows its own approved plan.

The issue's `Acceptance criteria`, quoted, with where each is met for A05:

| # | Criterion | Met by |
|---|---|---|
| 1 | Each fault has a control in the same run that connects normally. | C0: 1.2, 3.3 section 4 |
| 2 | Each result gives the error codes and texts the client reported and the time to the first one. | 3.3 section 4 |
| 3 | The A05 result claims a blocked path only. It says that no NSG was tested, although the inventory row names one. | 3.1, 3.3 opening and section 10 |
| 4 | The A05 result says on which address port 9092 was tried, and does not claim more. | 3.1, 3.3 opening and section 5 |
| 5 | The A06 result shows evidence that the client really used the public address, and says whether a TCP connection to it succeeded. | A06, not this plan |
| 6 | The A06 result says that it tests the effect, not the cause of a wrong DNS answer. | A06, not this plan |
| 7 | Where a result differs from docs/blueprint.md, the difference is reported and not hidden. | 3.3 section 7, 3.4 |
| 8 | Neither fault reaches any pod other than the one under test. Public access stays off, and the real DNS records and private endpoint do not change. | 1.2 "The block"; `public_network_access_enabled = false` in the run's plan output |
| 9 | Every Azure run is named, with its cap, in an approved plan or in a decision by Hari. | [Decision 8251281715](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1103#issuecomment-8251281715) point 1, cap 1. This plan names no Azure run |
| 10 | Hari has approved each expected outcome before the dispatch, and each verdict after it. | [Approval 8234385584](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1103#issuecomment-8234385584) point 1; the merge of this pull request |

Goal. After the merge, `results/A05/` holds the evidence pack and README.md shows the verdict.

### 1.1 The run

[Run 52947705609](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/52947705609): `scenario.yml`, scenario `probe-batch-3`, `run_kind` `batch`, `items` `A05`, event `workflow_dispatch`, ref `main`, attempt 1, head the run head, conclusion `success`, created 2026-12-31T10:25:19Z, updated 2026-12-31T12:07:26Z (`GET actions/runs/52947705609`, read 2026-12-31). Its three artifacts were downloaded through `GET actions/artifacts/<id>/zip` on 2026-12-31. Each ZIP's SHA-256 equals the `digest` GitHub lists. All expire at 2027-03-31T10:25:21Z.

| Artifact ID | Name | SHA-256 of the ZIP |
|---|---|---|
| 18326824146 | `probe-batch-candidates-52947705609-1` | `3f0226bdbaddb2b84345e26c63168994d3f392f9954baddc4908c995f0f1a166` |
| 18326759143 | `probe-batch-pods-52947705609-1` | `d629642f3b4f2fd7ff5ae6b2f067df79d396d87406cfd78349af2a17370d6a55` |
| 18328316707 | `probe-batch-archive-52947705609-1` | `d4efb874fe2bbed33720f2d4e0538291cc3d1ae8eb4c1266be95c9c215f29f1b` |

Its two job logs, from `GET actions/jobs/<id>/logs` on 2026-12-31:

| Job | Window | File and SHA-256 |
|---|---|---|
| 163929491049 `batch` | 10:45:46Z to 12:06:27Z | `batch.log` `e0f2868cd9f3da35481c949c0295a9d558b5f49edf2946893192d9f2fa78fa6d` |
| 163975447137 `batch-stop` | 12:06:32Z to 12:07:25Z | `stop.log` `82bd4bb2cd859a597e715ef93b9d0e463fc6d6db0fe59aa8d454c5429001aeed` |

With colour escapes stripped, `batch.log` holds, in the planned namespace block: line 1586 `azurerm_eventhub_namespace.this[0` and `will be created`, 1589 `capacity` 1, 1598 `uksouth`, 1602 `public_network_access_enabled` false, 1604 `Premium`. Line 4811 holds `Destroy complete! Resources: 40 destroyed.` `stop.log` line 342 holds `aks_stopped`.

### 1.2 What the run holds (computed by this session's scripts on 2026-12-31)

- **Candidates.** Three, each `status` `complete_valid`, `deterministic` true, `security_finding` false, `diagnostics` `["full_experiment"]`, `managed_version` `2.16.0.0`, `native_version` `2.16.0`, and equal image digests. Each has five repeats, all `complete_valid` with no reasons. The C2 candidate holds the item assessment: verdict `confirmed`, `H_blocked_path` and `H_port_9092` both `holds`, reason null. In `phase-status.json` all three are `accepted` and `evidence_valid`.
- **C0, control.** Class `success`. All five messages were delivered to `document-events` partition 0, offsets 0 to 4, and read back with the same value.
- **C1 and C2.** Class `error`, code -192, not fatal, origin `local`, in all ten repeats. No message was delivered, so the `read` stage built no client.

Table T1. Times are milliseconds from the start of the repeat's client, from `client-report.json`.

| Repeat | C0 delivered after | C1 first error | C1 send ended | C2 first error | C2 send ended |
|---|---|---|---|---|---|
| 1 | 1068 | 30497 | 300165 | 30472 | 300164 |
| 2 | 271 | 30052 | 300107 | 30055 | 300108 |
| 3 | 125 | 30048 | 300107 | 30045 | 300109 |
| 4 | 180 | 30050 | 300111 | 30051 | 300110 |
| 5 | 158 | 30043 | 300106 | 30050 | 300110 |

- **Errors.** C0 has none. Each C1 and C2 repeat has exactly ten client errors, all code -187, origin `local`, not fatal, text `1/1 brokers are down`. The tenth came after the send had ended, at 303133 to 303795 ms (C1) and 303139 to 303249 ms (C2). The error that ended the send is code -192, text `Local: Message timed out`.
- **Client log.** Each C1 and C2 repeat has ten lines, not capped. Without the host name, each reads `Connection setup timed out in state CONNECT (after <n>ms in state CONNECT)`, with n 30034 to 30119 in C1 and 30035 to 30057 in C2. C0 has no line.
- **Broker connections** (`broker_count` by client): C0 `action` 1 in each repeat; C0 `read` 3, 2, 3, 3, 2; C1 and C2 `action` 0 in each. In C1 and C2 the only broker entry is `configured`, state `CONNECT`, with 0 requests sent and 0 bytes received.
- **Connection record**, one for each configuration, taken after its five repeats from the same pod. All: name resolved, one address, class `private`.

| Configuration | Port | Outcome | Elapsed (ms) |
|---|---|---|---|
| C0 | 9093 | `connected` | 5 |
| C1 | 9093 | `timed_out` | 10004 |
| C2 | 9092 | `timed_out` | 10004 |

- **The block.** `network-policy.json`: applied 2026-12-31T11:04:51.937Z, `confirmed` true, deleted 11:32:22.923Z, `delete_confirmed` true. The policy selects the C1 `action` Job's pod only, and allows all of its egress except to the private endpoint address (`stall_policy`, `infra/scripts/phase/k03_producer_smoke.py` lines 132 to 142; docs/operations/probe-v2-smoke-contract.md line 19). So it blocks every port at that address, not 9093 alone.
- **Pods.** All nine ended `Succeeded`, `Completed`, exit code 0, with 0 restarts. The three `action` pods ran on node `aks-loadgen-12846443-vmss00002d`, the other six on `aks-workload-29100019-vmss00002d`. Container times: C0 `action` 11:00:43Z to 11:02:27Z, `read` 11:02:45Z to 11:04:28Z; C1 `action` 11:05:24Z to 11:32:16Z; C2 `action` 11:32:53Z to 11:59:45Z.
- **A limit that follows.** The last connection on port 9093 in this run belongs to the C0 `read` pod, which ended at 11:04:28Z. Nothing in the run shows that port 9093 was open for the C2 pod while it tried 9092. What the run shows is that the C1 policy was confirmed as deleted 30 s before the C2 container started, and that it never selected the C2 pod. The report states this limit (3.3 section 5).

### 1.3 The archive flag (Q1)

`archive-receipt.json` has `archive_complete` false, `completion` null and six gaps, all `monitoring_incomplete`, boundary `native capture incomplete`: the `action` and `read` Jobs of C0, C1 and C2. The manifest, SHA-256 `ef459111a0bfd6bd19c1fb860c47ff4da952e0ad8c38fe2a9fe8a789419916ff`, has 50 expected and 50 verified objects.

What the rules say. docs/adr/ADR-020.md line 30: a complete receipt is "required before a future evidence pack claims complete retained evidence. An archive gap holds that publication and reports evidence failure without changing scientific classifications". docs/operations/archive-smoke.md line 137 asks for a `complete` result of `verify_pack` before an evidence pack is prepared. This run cannot give one.

Why the flag is set. The archive takes it from `capture_complete` in each client pod's monitoring index (`infra/scripts/phase/archive.py` lines 2433 and 2434). The indexes are private, but the manifest gives the SHA-256 of each. This session rebuilt four of the six byte for byte from public values and matched those hashes:

| Index | SHA-256 matched | What it holds |
|---|---|---|
| C1 `read`, C2 `read` | yes | No client. The `read` stage builds none when nothing was delivered, and the index code never marks an index without clients as complete (`KafkaNativeMonitoringCapture.cs` line 332) |
| C1 `action`, C2 `action` | yes | Five clients, 21 statistics reports each, numbered 1 to 21 without a hole, all archived. The only diagnostic of each is `counter_reset`: a counter in a later report was lower than before (`KafkaNativeMetricState.cs` lines 71 to 75) |
| C0 `action`, C0 `read` | not rebuilt | The cause is not known. Their lengths, 3376 and 3329 bytes, fit one client of five with one diagnostic of 15 characters (inference, by arithmetic only) |

So in four of the six units no report is missing. In the two C0 units that is not shown.

Why the verdict does not depend on it. The judge reads the captures, the connection record and the messages read back. No file under `src/Parchwell.Verifier/VerifyRun/SingleAction/` names the monitoring index (search for `native-monitoring` and `native_monitoring`, no match). ADR-020 itself says that a gap does not change the scientific classification.

Precedent. C04 was published with both receipts at `archive_complete` false, by Hari's decision for that item (`python3 scripts/decision-log.py --issue 782`, Q2 of the decision of 2026-12-06), with the gaps quoted and the cause stated.

**Pod logs, also in Q1.** docs/agents/factory-scenarios.md "Evidence pack" asks a single-action item to "link one pod log and one pod JSON per configuration Job". The pods artifact has the pod JSON of all nine Jobs, but the logs of the three judge Jobs only. The run keeps the logs of the six `action` and `read` Jobs private. `client-report.json` is the public copy of the client's errors and log lines (docs/operations/single-action-contract.md "Fault records and client report"). It covers the three `action` Jobs. The `read` Jobs have no public log content beyond the candidate.

### 1.4 Mutation cover (Q2)

The newest mutation run is [52910890495](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/52910890495): `suite` `fast`, commit `93d8f8991c81c23e422a2157a6c55fc4186faaa5`, `measurement_complete` true, `break_passed` true, 14165 of 17663 (summary artifact 18310916119, ZIP SHA-256 `060cc40676fc09f1ca0300fd06ff59a83485b90cb5264a03df4e712406fcd699`).

`input_maps` of `c5_runtime.py`, compared by script:
- It is equal at the run head and at the base commit. So `main` still holds the verifier inputs that judged A05.
- Between `93d8f899` and the run head it differs in two files, `src/Parchwell.Scenarios/Loading/ProbeV2DefinitionReader.cs` and `tests/fixtures/ProbeV2MockCluster.cs`, both changed for D01. Every C5 target file, which includes the code that judged A05, is equal.

docs/agents/factory-scenarios.md "Evidence pack" says that after a later change to a mutation input, "acceptance requires a later passing applicable run covering it". So at least one new run is needed whatever happens next. docs/operations/verifier-mutation.md "Full-suite check before publication" also asks for a `suite: full` run on the commit of the acceptance run, and for `prove` to report `equivalent` on it.

The A06 fix is being built, and changes `src/Parchwell.Verifier/`. Its approved plan already names one `fast` run after its merge, and leaves a `full` run to the A06 publication. Runs made before that merge would be out of date for `main` after it. Q2 gives the two orders.

### 1.5 Authority, in creation order

Read on 2026-12-31 through GitHub REST (28 comments, all by `haripraghash-bot`) and `python3 scripts/decision-log.py --issue 1103 --issue 1099` (exit 0, every required thumbs-up reported).

- The issue body of #1103, split entry 2 of #1099. Its predecessors have merged (parent plan, section 1).
- Decisions 8188989593, 8189109726 and 8189140610 on #1099, adopted by approval 8234385584 point 8: a network policy on one pod, published as a "blocked path".
- [Approval 8234385584](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1103#issuecomment-8234385584) of the parent plan. Its section 8 gives the verdict pull request to a plan of its own, which keeps the `limits`, embeds the files of section 3.7 and answers the criteria. Its section 3.7 says to embed those files unchanged, and section 3.6 that the namespace name stays in them.
- [Decision 8251281715](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1103#issuecomment-8251281715): A05 runs alone, once.
- [Approval 8253059294](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1103#issuecomment-8253059294) of the A06 plan, which names the `fast` mutation run.
- Decisions 8245183871, 8247050608 and 8248232261 concern the build and runs that are finished or replaced.
- docs/agents/factory-scenarios.md "Evidence pack"; ADR-020; AGENTS.md "Verdict integrity".

Evidence, not authority: [status note 8253511210](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1103#issuecomment-8253511210). Its table agrees with 1.2.

Approval route. Reserved to Hari (docs/agents/factory-control.md "Plan approval", reserved items 2 and 3): label `verdict`, and paths of classes H1 and H2. The plan names no run that uses `parchwell-scenarios`, so its approval needs no thumbs-up.

## 2. Scope

One pull request, labelled `verdict`, from branch `claude/1103-a05-verdict`. Files allowed to change:
1. `results/A05/2026-12-31.json` (new): 3.2. The date is the UTC date of the run's creation, as in the precedents.
2. `results/A05/2026-12-31.md` (new): 3.3.
3. `README.md`: the A05 row (line 17) and nothing else: 3.1.
4. `docs/blueprint.md`: one sentence of line 152 and nothing else: 3.4.
5. `docs/operations/evidence/issue-1103-a05-verdict/make_results.py` (new): 3.6.
6. `docs/operations/evidence/issue-1103-a05-verdict/receipt.md` (new): 3.7.

Must not change: everything else, in particular `scenarios/`, every existing file under `results/`, `docs/adr/`, `src/`, `tests/`, `infra/`, `charts/`, `.github/` and `scripts/`.

## 3. External contracts

### 3.1 README.md, the A05 row (Q3)

The one line that starts `| A05 |` becomes exactly:

```
| A05 | Kafka ports and network rules | A producer whose path to the private endpoint was blocked before it started got its first error, `1/1 brokers are down`, after 30.0 to 30.5 s, and each of its five sends ended with `Local: Message timed out` after 300.1 to 300.2 s. No error named the port or the block; only the client log said that the connection setup timed out. Nothing accepted a connection on port 9092 at the private endpoint address, and that producer reported the same errors after the same times. In the control on port 9093 all five sends were delivered. A Kubernetes network policy made the block: no NSG was tested, and port 9092 was not tried on the public address. Synthetic workload. | confirmed | [Report](results/A05/2026-12-31.md) |
```

Every other byte of README.md stays.

### 3.2 `results/A05/2026-12-31.json`

UTF-8, `json.dumps(..., indent=2, ensure_ascii=True)` plus one final newline. Four top-level keys, in this order: `publication`, `candidates`, `judge_completions`, `run_files`.

`candidates` and `judge_completions` each hold `C0`, `C1` and `C2`, unchanged as JSON values. `run_files` is a list of the seven files that parent plan 3.7 names: `connection.json` of C0, C1, C2; `client-report.json` of C0, C1, C2; `network-policy.json` of C1. Each entry has `path` (inside the pods artifact), `artifact_id` 18326759143, `sha256` of the file's bytes, and `content`, the file unchanged as a JSON value.

`publication` has these keys in this order:
1. `item` `"A05"`; `workload` `"synthetic"`.
2. `run`: `workflow_run_id`, `attempt`, `event`, `ref`, `head_sha`, `created_at`, `conclusion`, `run_kind`, `items`, `run_id` `"probe-52947705609-1"`.
3. `expected_outcome` and `scenario_definition`: each `path` and `sha256`, from R1.
4. `proposed_verdict`, from R3, and `rule` `"scenarios/A05/expected.yaml verdict.confirmed: H_blocked_path and H_port_9092 both hold."`
5. `hypotheses`: `H_blocked_path` and `H_port_9092`, each `holds`, `contradicted` or `undecided`.
6. `client_errors`: for each configuration, five objects `repeat`, `result`, `first_error_ms`, `ended_ms`, `terminal_error` (`code`, `reason`, or null), `error_counts` (a list of `code`, `reason`, `count`) and `log_line_count`.
7. `connection_attempts`: for each configuration, `port`, `address_class`, `outcome`, `elapsed_ms`.
8. `block`: `kind` `"kubernetes_network_policy"`, `nsg_tested` false, `scope` `"the C1 action pod; all ports at the private endpoint address"`, and `applied_utc`, `deleted_utc`, `confirmed`, `delete_confirmed`.
9. `broker_connection_counts`: for each configuration, repeat and client, copied from the candidate.
10. `adr012_counts` `"not_applicable"`.
11. `validity`: for each configuration the candidate `status`, `accepted`, `evidence_valid` and per repeat `status` and `reasons`; for each of the nine Jobs its pod JSON path, `phase`, `reason`, `exit_code`, `restart_count`, start and finish; and `pod_log` with the log path of each judge Job, null for an `action` or `read` Job.
12. `archive`: `archive_complete` false, the six `gaps` as the receipt gives them, `expected_objects` 50, `verified_objects` 50, the manifest's SHA-256, `gap_causes` (six entries of `unit` and `cause`, from 3.5), and `publication_decision`, the URL of Hari's approval of this plan.
13. `environment`: `namespace_sku` `"Premium"`, `processing_units` 1, `region` `"uksouth"`, `public_network_access_enabled` false, `node_size` `"Standard_D4ds_v5"`, `node_size_source` `"inferred from infra/cluster/aks.tf (the workload and loadgen pools) at the run head; not captured by the run"`, and `nodes`.
14. `versions`: `managed_version`, `native_version` and `image_digests` of the candidates.
15. `timings`: the two job windows of 1.1.
16. `mutation_acceptance`: `fast` and `full`, each with `run`, `commit`, `suite`, `measurement_complete`, `break_passed`, `numerator`, `denominator` and `summary_zip_sha256`; `full` also with `prove` (`status`, `lost`, `timeout_identities`) and `source`, the URL of the P1 control action; `inputs_equal` true; and `order_decision`, the URL of Hari's approval of this plan.
17. `not_tested`: the items of 3.3 section 10, as strings.
18. `inputs`: one entry for each pinned input of R1, with `name`, `source` and `sha256`.

### 3.3 `results/A05/2026-12-31.md`

The first line is exactly:

```
# A05: a producer blocked from port 9093 reported `1/1 brokers are down` after about 30 s and failed its send after about 300 s; nothing accepted a connection on port 9092 at the private endpoint
```

Then an empty line and exactly this paragraph:

```
In run 52947705609 on Event Hubs Premium, a producer whose path to the private endpoint was blocked before it started got its first error, `1/1 brokers are down`, after 30.0 to 30.5 s, and its send ended with `Local: Message timed out` after 300.1 to 300.2 s, in all five repeats. In a pod that the block did not select, nothing accepted a connection on port 9092 at the private endpoint address, and the producer that tried it reported the same errors after the same times, while all five control sends on port 9093 were delivered, so the proposed verdict is `confirmed`. A Kubernetes network policy on one pod made the block, so this result claims a blocked path only: no NSG was tested, although the inventory row names one, port 9092 was not tried on the public address, and the workload is synthetic.
```

Then an empty line and ``Proposed verdict: `confirmed`.`` on its own line. Then these sections, in this order. Each says at least what is listed.

1. `## In plain words`. For a reader new to Kafka clients. It defines bootstrap, private endpoint and `message.timeout.ms` in one sentence each. It says what an operator sees: an application that waits for the send learns of the failure after about 300 s; the client's error callback speaks after about 30 s, and its text does not name a port or a firewall. It says that the client's log line is the nearest hint, and that in this run a producer that tried port 9092 showed the same picture.
2. `## What was tested`. The three configurations with port and path; one synthetic message for each repeat, sent by a fresh producer; five repeats; the 330 s window. That the block was in place before the client started, and was applied as 1.2 "The block" says, on all ports at that address. That the expected outcome was approved on 2026-12-30, before the run.
3. `## What Microsoft and librdkafka say`. S1 to S5 of section 9.
4. `## Results by repeat`. Table T1; the codes, texts and counts of the errors; the log line with the host name left out; the connection record. It says that the tenth error came after the send had ended. It says that the 30 s fit the client's limit for setting up a connection, whose default of 30000 ms the run did not change, and that the 300 s are the `message.timeout.ms` of 300000 that this project's baseline sets. The first is supported by the log line; both are labelled inference.
5. `## Port 9092`. The address, private endpoint only; one pod; the attempt timed out rather than being refused. It says that a timeout and a refusal both mean that nothing accepted the connection, and that the run does not say why. It states the limit of 1.2 "A limit that follows", with its times. It says that the connection record tests TCP only, and that the producer tried SASL_SSL.
6. `## Hypotheses`. Both, each with its question and its `holds_when` text quoted from `expected.yaml`, the values it reads and its outcome.
7. `## Compared with docs/blueprint.md`. Two points. The inventory row names an NSG, and a network policy was used instead. Section 3 "Private endpoints" called the absence of a listener on 9092 an inference; the run agrees with it for the private endpoint address, and says nothing about the public one.
8. `## Run validity and evidence`. Per-repeat validity; the broker connection counts with this definition: "The broker count of a client is the count of broker entries in state UP whose source is learned, configured or logical, in the first statistics report emitted at or after its terminal outcome. Entries with source `internal` are not counted. It is a lower bound: a connection opened and closed between reports may be unseen."; that `connects` in the client reports counts connection attempts, failed ones included ([STATISTICS.md line 110](https://github.com/confluentinc/librdkafka/blob/v2.16.0/STATISTICS.md?plain=1#L110)), and that its value 1 in C1 and C2 does not cover the whole repeat, because the client log has ten failed attempts; that ADR-012 counts do not apply and are absent, not zero; the nine Jobs with pod JSON paths; that the pods artifact holds logs of the judge Jobs only, that this departs from the evidence-pack rule by Hari's answer to Q1, and that the client's log lines are in `client-report.json`; links to the three artifacts and two job logs, and their expiry; cleanup. Then the archive: `archive_complete` is false, the six gaps, their causes from 3.5, that the causes of the two C0 gaps are not known, that this pack does not claim complete retained evidence, why the verdict does not depend on the gaps, and Hari's answer to Q1.
9. `## Environment, versions and mutation acceptance`. 3.2 items 13 to 16, the node size stated as inferred, and the facts of 1.4 with Hari's answer to Q2.
10. `## Not tested`. An NSG or a firewall appliance; port 9092 on the public address; a path that refuses connections instead of dropping them; a block that starts after the client has connected (K03's producer result covers a stall of that kind); a consumer; other client timeouts; another Event Hubs tier.
11. `## Sources`.

The report carries every `limits` line of `expected.yaml` in substance. It mentions no smoke and no rehearsal. It gives no advice that the run does not support.

### 3.4 docs/blueprint.md, line 152 (Q3)

The last sentence of line 152 is now `No source documents a listener on 9092, the Apache Kafka plaintext default; that absence is inference until A05 confirms it.` It becomes exactly:

```
No source documents a listener on 9092, the Apache Kafka plaintext default. Measured in A05: nothing accepted a connection on 9092 at the namespace's private endpoint address, tried from one pod ([report](../results/A05/2026-12-31.md)); the public address was not tried.
```

### 3.5 Causes of the archive gaps

`gap_causes` holds exactly these texts:

| Units | `cause` |
|---|---|
| `...-a05-c1-read`, `...-a05-c2-read` | `no client was built, because nothing was delivered to read; an index without clients is never marked complete` |
| `...-a05-c1-action`, `...-a05-c2-action` | `diagnostic counter_reset on all five clients: a statistics counter was lower in a later report; all 21 reports of each client are archived` |
| `...-a05-c0-action`, `...-a05-c0-read` | `not known: the index is in the private archive and was not read` |

### 3.6 Generator `make_results.py`

Python 3 standard library only, run as `python3 -I`. `--inputs DIR` checks everything and writes scope items 1 to 4. `--check --inputs DIR` renders in memory, compares the two results files byte for byte, the A05 row and the blueprint sentence, prints `PASS check` and exits 0, or names each difference and exits 1. It reads the starting README row and blueprint line from the plan's base commit with `git show`, so `--check` still works after the merge. `--self-test` runs the cases of section 6 and prints `PASS self-test: <n> predicate checks`, or the failing case and exits 1. A failed check prints `FAIL <check>: <reason>`, exits 1 and writes nothing. It reads no network. The inputs are not committed.

Seconds are `decimal.Decimal` milliseconds divided by 1000, rounded to one decimal place with `ROUND_HALF_UP`. A range is `<lowest> to <highest>`.

### 3.7 `receipt.md`

How the pack was produced: this plan revision and its approval; the inputs with hashes and sources; the generator commands with their output; the four rebuilt indexes; the result of the run head's `archive_pack.verify_pack` with `archive.verify_controls` on the manifest, the receipt and an empty marker, which is `complete` false, the run's identity in `missing`, `invalid` `["provided[0]: invalid controls or context mismatch"]` and the other lists empty; the mutation evidence; the sources read, with date and tool; every typed value that `--check` does not guard; and the unreachable cases of R8.

## 4. Requirements

- **R1 Inputs.** WHEN the generator runs with `--inputs`, THEN it checks the SHA-256 of the three artifact ZIPs and two job logs against 1.1, and of the two mutation summary ZIPs against constants taken from P1. WHEN a file is missing or a hash differs, THEN it fails naming the file. It reads from the run head with `git show`: `scenarios/A05/expected.yaml`, SHA-256 `783c10027ccb01e36f039f91fe06946d075262079a7ce2661f06d778ab9f8a40`, and `scenarios/A05/scenario.yaml`, SHA-256 `e63eb3aaf69691bc089b7191f157315c07dbd5ffb8f781c99976aeac81e481b0`. WHEN a hash, or a job log value of 1.1, differs, THEN it fails.
- **R2 Validity.** The generator fails WHEN any of these is false:
  - each candidate has the header values of 1.2, the run ID, the run head and five repeats numbered 1 to 5;
  - each judge completion names its candidate's SHA-256 and has `handler_exit_code` 0 and `cleanup_completed` true;
  - `phase-status.json` has all three candidates `accepted` and `evidence_valid`;
  - all nine pods ended as 1.2 states;
  - the seven run files have the run ID, the run head and their Job's name, and `network-policy.json` has `confirmed` and `delete_confirmed` true;
  - the receipt and manifest have the values of 1.3, with exactly the six gaps.
- **R3 Assessment.** The generator applies `expected.yaml` itself, in its `precedence` order. The first case that applies gives the result; the first four leave both hypotheses `undecided`:
  1. A configuration is missing, or is incomplete: no verdict. A configuration is incomplete WHEN a repeat is not `complete_valid`; WHEN a send succeeded and has no record read back; WHEN its connection record is missing, belongs to another pod, names a port other than 9093 (C0, C1) or 9092 (C2), is not `resolved`, has no attempt, or has an attempt that is `failed` or not `private`; WHEN no C0 attempt is `connected`; or WHEN a C1 attempt is `connected` or a C1 send succeeded.
  2. The five repeats of a configuration do not have one outcome class: no verdict.
  3. A class has origin `construction`: `untestable`, reason `construction_origin`.
  4. A C0 send ended in an error, or a value read back differs: `untestable`, reason `failed_control`.
  5. The C2 class is `success`, or a C2 attempt is `connected`: `contradicted`, with `H_blocked_path` `holds` and `H_port_9092` `contradicted`.
  6. Otherwise `confirmed`, with both `holds`.
- **R4 Agreement.** WHEN the result of R3 differs from `item_assessment` of the C2 candidate, or C0 or C1 holds an `item_assessment` that is not null or absent, THEN the generator fails.
- **R5 Outcome.** The generator holds T1, the errors, the log ranges, the broker counts and the connection table of 1.2 as typed constants. WHEN a recomputed value differs, or the result of R3 is not `confirmed`, THEN it fails naming the value. The literal texts of 3.1, 3.3 and 3.4 assume this outcome. Their numbers come from computed values.
- **R6 Archive indexes.** The generator rebuilds the indexes of the C1 and C2 `action` and `read` Jobs as compact JSON (`KafkaNativeMonitoringCapture.cs` lines 330 to 332, property names in snake case, `source` last in each raw source). An empty index has no clients. An `action` index has five clients of role `LoadGenProducer`, native identity `<client_id>#producer-<repeat>`, `report_count` 21, one `raw_chunk` of rows 1 to 20 with the name, bytes and hash of the manifest, one `existing_capture` of 3469 bytes at ordinal 21, with `source` `runner/probe-v2/raw/<job>/<pod>.containers.loadgen.log` and `sequence` and `raw_sha256` of the candidate, diagnostics `["counter_reset"]`, `capture_complete` false and `export_tail_status` `unknown`. WHEN the SHA-256 of one differs from the manifest's, THEN it fails.
- **R7 README and blueprint.** WHEN README.md at the base commit does not hold exactly one line that starts `| A05 |`, or that line is not `| A05 | Kafka ports and network rules | Unpublished. | - | [Inventory](docs/blueprint.md#frozen-inventory) |`, THEN it fails. WHEN docs/blueprint.md at the base commit does not hold the old sentence of 3.4 exactly once, THEN it fails. In write mode, WHEN a working file holds neither the old nor the new text exactly once, THEN it fails.
- **R8 Unreachable cases,** stated in the receipt: a candidate changed after the run that still hashes to its pin; the content of the two C0 indexes; the `prove` output, held from P1; the job windows, artifact expiry and cited source lines, recorded from reads.
- **R9 Mutation cover.** WHEN P1 is not recorded, THEN the pull request does not open. WHEN `input_maps` at the commits of the P1 `fast` run, the P1 `full` run and `origin/main` are not all equal, when the implementer adds the P1 values or again before it marks the pull request ready, THEN it stops (section 12). WHEN a P1 summary lacks `measurement_complete` true, `break_passed` true or an empty `incomplete_reasons`, or names the wrong `suite` or commit, THEN the generator fails.
- **R10 Pull request.** The description follows the template and docs/agents/pull-requests.md rule 7. "Least sure about" lists at least: that nothing shows port 9093 open for the C2 pod during its test; that the policy blocks every port at the address; the unknown cause of the two C0 archive gaps; and the answers to Q1 and Q2. The session applies the `verdict` label when it creates the pull request and leaves the merge to Hari.

## 5. Invariants and safety rules

- No expected outcome, scenario file or verdict rule changes. A result that differs from R5 is a finding for Hari, never a reason to edit a rule or a value.
- No smoke value is published.
- No agent session reads Azure or the private archive (AGENTS.md hard safety rule 3). The pull request dispatches no workflow.
- The published files hold no storage account name, registry name, client ID, tenant ID or subscription ID (AGENTS.md hard safety rule 7). The judge pod logs hold identifiers, so no line of them is quoted. The namespace host name appears only inside `run_files`, as parent plan 3.6 and 3.7 approve. `archive.gaps` holds no account name.
- ASCII punctuation, metric units, one idea per sentence (AGENTS.md "Writing standards").

## 6. Test map

`--self-test` covers each row. Each case takes this run's values for everything it does not name. This session ran the R3 rows and the R6 rows marked * with scratch code on the run's files, and got these outcomes.

| Requirement | Case | Expected |
|---|---|---|
| R1 | a synthetic input whose SHA-256 equals its pin; one byte changed; the file missing | accepted; fails; fails, naming the file |
| R1 | the namespace lines with `capacity` 2; with `public_network_access_enabled` true | fails, each |
| R2 | C1 repeat 2 with a reason; a candidate with four repeats; a completion with another candidate hash; `accepted` false; an exit code 137; a restart count 1 | fails, each |
| R2 | `delete_confirmed` false; a run file with another `run_id` | fails, each |
| R2 | a receipt with five gaps; with seven; with 49 verified objects | fails, each |
| R3 | this run | `confirmed`; `holds`, `holds` |
| R3 | C2 attempt `refused` | `confirmed`; `holds`, `holds` |
| R3 | C2 attempt `connected` | `contradicted`; `holds`, `contradicted` |
| R3 | all five C2 sends `success` and read back | `contradicted`; `holds`, `contradicted` |
| R3 | no C2; C1 repeat 2 `incomplete`; C1 attempt `connected`; C1 repeat 3 `success`; C0 attempt `timed_out`; C0 attempt `failed`; C2 attempt `public`; C2 port 9093; C2 record missing; C0 record of another pod | no verdict, both `undecided`, each |
| R3 | C2 repeat 5 with code -195; the same with C2 attempt `connected` | no verdict, both `undecided`, each |
| R3 | all C2 sends with origin `construction`; all C1 sends with it and C0 repeat 4 with another value | `untestable`, `construction_origin`, each |
| R3 | all C0 sends with code -192; C0 repeat 4 with another value; the latter with C2 attempt `connected` | `untestable`, `failed_control`, each |
| R4 | the C2 candidate with verdict `contradicted`; with `H_port_9092` `undecided` | fails, each |
| R5 | C1 repeat 1 `first_error_ms` 30496, 30497, 30498 | fails, accepted, fails |
| R5 | C2 repeat 2 with nine client errors; with one text changed | fails, each |
| R6 | the four indexes * | hashes equal |
| R6 | a C1 `action` index with diagnostic `unknown_state` *; with an `existing_capture` of 3470 bytes * | fails, each |
| R7 | a README with no A05 line; with two; with one byte changed. A blueprint without the old sentence; with two | fails, each |
| R7 | a working README row or blueprint sentence that is the old text; the new text; another text | accepted; accepted; fails |
| R9 | a summary with `break_passed` false; with `suite` `fast` in the `full` place; with another commit | fails, each |
| 3.6 | 30043, 30497, 300106, 300165, 30049, 30050 ms | `30.0`, `30.5`, `300.1`, `300.2`, `30.0`, `30.1` |

The plan adds no check to repository code outside the generator, and no existing test changes. So the standing fixture rule has nothing to apply to.

## 7. Deployment assumptions

None. Every published fact is read from pinned artifacts, `git` objects, cited sources or section 1. The mutation runs of P1 have not run yet; section 11 gives their exhaustion action.

## 8. Acceptance commands

`G=docs/operations/evidence/issue-1103-a05-verdict/make_results.py`

- A1. `python3 -I $G --inputs "$IN"`, then `--check --inputs "$IN"`, then `--self-test`. Evidence: exit 0 each, `PASS check`, and `PASS self-test: <n> predicate checks` with n at least the number of cases in section 6.
- A2. `python3 -m json.tool results/A05/2026-12-31.json > /dev/null`. Evidence: exit 0.
- A3. `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --base $(git merge-base origin/main HEAD) --head HEAD --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`. Evidence: `not_applicable` with no reasons.
- A4. `git diff --numstat $(git merge-base origin/main HEAD) HEAD` lists exactly the six files of section 2, with one line added and one removed in README.md and in docs/blueprint.md.
- A5. The comparison of R9, by a script that imports `c5_runtime`. Evidence: equal, at both times.
- A6. A search of the two results files and the receipt for `servicebus`, `core.windows.net`, `azurecr`, GUIDs and IPv4 addresses. Evidence: `servicebus` only in `run_files` of the JSON; pod UIDs only in the JSON; otherwise no match except the version `2.16.0.0`.
- A7. `npm run check:docs`. Evidence: no warning in a changed file, or each explained in the pull request.

This session ran A3 on 2026-12-31 with the base commit as base and head, and got the stated result. The others need the new files; they were traced.

## 9. Sources

Read on 2026-12-31 with `curl`; no other documentation tool was used.
- S1: Microsoft, [Apache Kafka troubleshooting guide for Event Hubs](https://github.com/MicrosoftDocs/azure-docs/blob/47d6a8b23699a34e1099a55a192a0595100989f9/articles/event-hubs/apache-kafka-troubleshooting-guide.md) at `47d6a8b23699a34e1099a55a192a0595100989f9`, SHA-256 `591a8a80f6790aa88785daad5be7a5fbb7589849ac9b212e3e4225b068a6f54a`, line 43: "Make sure that port **9093** isn't blocked by your firewall." The page does not say what a client reports, and does not name port 9092.
- S2: librdkafka v2.16.0 [CONFIGURATION.md](https://github.com/confluentinc/librdkafka/blob/v2.16.0/CONFIGURATION.md), SHA-256 `b68b3e195018f0b77f32ddf9f2dde9c71642631e963571e5e382255a5d326f89`: line 34, `socket.connection.setup.timeout.ms`, default 30000, "Maximum time allowed for broker connection setup"; line 192, `message.timeout.ms`, default 300000, "This value is only enforced locally".
- S3: librdkafka v2.16.0 [src/rdkafka_broker.c](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_broker.c), SHA-256 `f2e2bed44d741ba3821a1429942133ab263665b55e6f6b471316e7af95c1603d`: lines 5081 to 5091, the setup timeout and its text; lines 441 to 451, "brokers are down" is raised only when more than `reconnect.backoff.max.ms` has passed since the last one.
- S4: librdkafka v2.16.0 [src/rdkafka.h](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka.h), SHA-256 `09f5d9bf81240b985d1adb83d1cb4e84faa7d0591de01478b2a47e776550cd1a`: line 303, `RD_KAFKA_RESP_ERR__MSG_TIMED_OUT = -192`; line 316, `RD_KAFKA_RESP_ERR__ALL_BROKERS_DOWN = -187`.
- S5: this repository's baseline sets `message.timeout.ms` 300000 (`src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs` line 101). It does not set `socket.connection.setup.timeout.ms` (search of `src/Parchwell.Kafka/Configuration` and `src/Parchwell.LoadGen/SingleActionV2`, no match).
- S6: librdkafka v2.16.0 [STATISTICS.md](https://github.com/confluentinc/librdkafka/blob/v2.16.0/STATISTICS.md), SHA-256 `a59fa89d915006a205f26e4894ae5962157112776863b8e88782395dc5f516d5`, line 110, `connects`: "Number of connection attempts, including successful and failed, and name resolution failures."
- Repository: the reading list, and the run, job and artifact reads of section 1. The implementer reads each source again at its pinned version before citing it.

## 10. Open questions for Hari

The text above carries each recommended answer.

1. **Q1. May A05 be published although its private archive reports itself as incomplete, and without pod logs for the six client Jobs?** Recommended: yes to both, for A05 only. For the archive, you decided the same for C04. For the logs, the pack links the pod JSON of all nine Jobs, the logs of the three judge Jobs, and the client's errors and log lines in `client-report.json`. The report quotes the six gaps and claims no complete archive. Four gaps are explained, and no data is missing there. The cause of the two gaps of the control is not known. The verdict does not use the files concerned. The other choice is to read those two small files by hand from the archive first (Cloud Shell, about 3 KB each). That could name the cause; it cannot change the verdict.
2. **Q2. Which mutation runs cover this publication?**
   - (A) Recommended: publish A05 after the A06 fix has merged. The `fast` run that the A06 plan already names, and one `full` run right after it, serve A05. The `full` run can also serve the A06 result, if no mutation input changes in between. One new run, no Azure. The cost: A05 waits for the A06 merge and then for both runs, about 1 hour and 2 to 3 hours (estimates of 2026-12-31, from the last `fast` run, 62 minutes, and the last three `full` runs, 119 to 167 minutes). The runs measure the verifier with the A06 change, not the exact one that judged A05. The run of 1.4 measured every judging file as it was then.
   - (B) Run `fast` and `full` on today's `main` now, and hold the A06 merge until A05 has merged. A05 comes first, and the runs measure the exact verifier inputs that judged it. The cost: two extra runs, because A06 needs its own afterwards, and A06 waits.
   - In both, the two runs may be on different commits as long as their mutation inputs are equal. The runbook asks for one commit. This is an exception for A05 only, as you allowed for H02.
3. **Q3. Do you approve the published wording,** the README row (3.1), the title and opening (3.3) and the corrected sentence in docs/blueprint.md (3.4)? Recommended: yes.

## 11. Deferred work

| Item | On the verdict path? | Why deferral is permitted | Responsible step and stage | Bound and exhaustion action | Completion evidence | Gate it blocks |
|---|---|---|---|---|---|---|
| P1: a passing `fast` run, and one `verifier-c5-mutation.yml` run with `suite: full`, no Azure | Yes | They run only on `main`, and under Q2 (A) only after the A06 merge | The control session of #1061. Under (A) the `fast` run is run 1 of the A06 plan, and the `full` run starts when it has passed. Under (B) it dispatches one `fast` run, then one `full` run, now | 1 `full` run, and under (B) also 1 `fast` run; failed jobs re-run at most four times in each, for lost shards only. When one fails, is incomplete, or `prove` is not `equivalent`: no publication, open a fix issue and hand off to Hari | A `## Control action` on #1103 with both runs and commits, the completeness values, the `input_maps` comparison and the `prove` output | The pull request (R9) |
| Merge hold: no merge that changes a mutation input after the P1 `fast` run starts, until this pull request merges. Under (B) that includes the A06 fix | Yes | It holds only while this work is open. The next D01 and D03 work is a known case | The control session of #1061 | When such a merge happens, R9 stops the work, and Hari decides on another run | R9 passes at both times | Publication |
| The archive flag of this route: an index without clients is never complete, and `counter_reset` marks a whole unit | No for A05 (Q1). A06 will meet it, because its blocked reads also build no client | It changes `src/Parchwell.Kafka/`, outside a verdict pull request | The control session of #1061 brings it to Hari as an issue proposal | None | An issue, or his decision not to open one | None |

The implementer may build everything except the P1 values before P1 is recorded. When all else is done and P1 is missing, it pushes to `claude/1103-a05-verdict-wip` and hands off to the next session. When Q2 is answered (A) and the A06 fix is rejected or stopped, the control session brings Q2 to Hari again.

## 12. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it would need to change a contract, a requirement or the scope; when R1 to R7 or R9 fails; when a source of section 9 no longer says what this plan quotes; or when `main` has changed `scenarios/A05/`, the A05 row of README.md or line 152 of docs/blueprint.md since the base commit, or holds a `results/A05/`.

## 13. Plan-check answers

(a) None. Three configurations, 15 repeats, pinned inputs and fixed self-test cases. The mutation runs have a fixed number of shards and the cap of section 11. The cold review is capped by docs/agents/pull-requests.md rule 8.

(b) Stricter: R2, R4 and R5 fail on any other outcome, because the pinned text assumes this one. Broader than parent plan 3.7: the judge completions, the archive gap causes and the errors by count are added; all are recorded only. The blueprint sentence is parent plan section 8, row 3, "In or after each verdict pull request". Narrower: no pod log is linked for the six client Jobs, against docs/agents/factory-scenarios.md "Evidence pack" (Q1); the FM-07 text of that row belongs to A06. No qualifier of `expected.yaml` `limits` is dropped (3.3).

(c) The run's artifacts and logs were read and hashed (1.1). The index layout was checked against the code that writes it and against four recorded hashes (1.3). Only P1 is pending, and R9 checks it.

(d) Routes, at the base commit:
- `.NET verification` (`.github/workflows/dotnet-verification.yml`): the JSON and Python files make every test run (`scripts/docs-skip-gate.py`, `is_allowlisted_doc`). Pull request #1124 had the same file classes and the label `verdict`, and merged. No mutation input changes (A3).
- `Lifecycle verification` (the same workflow) tests `infra/`, `charts/` and `scripts/`, which do not change. `Codex review gate` (`scripts/codex-review-gate.py`) reads the review state, not paths. Both passed on #1124.
- Merge gates: `results/`, README.md and docs/blueprint.md are classes H1 and H2 (docs/agents/factory-merge-autonomy.md lines 65 and 66), so Hari merges. Gate G6 passes with `no admitted gated paths changed`, because no file is of classes A1 to A4 (`scripts/plan-scope-gate.py` lines 1118 to 1120).
- Mutation acceptance and the full-suite check: they reject a publication today (1.4). P1 and Q2 change that.
- The evidence-pack rule on pod logs (docs/agents/factory-scenarios.md "Evidence pack"): it is not met until Q1 is answered.
- The archive rule (docs/adr/ADR-020.md line 30; docs/operations/archive-smoke.md line 137): it holds this publication until Q1 is answered.
- The Codex review and Hari's merge are judgements, not routes.

(e) R1: downloaded bytes against constants of this plan, and of P1 for the summaries. R2: run files against constants of this plan, and the candidate hash of one file against another file. R3: run files against rules fixed from `expected.yaml`, whose hash R1 checks; the ports are constants. R4: the judge's assessment against the generator's own. R5: constants of this plan. R6: the manifest's hashes, whose own hash is a constant of this plan, against bytes rebuilt from the candidates. R7: constants against the base commit. R9: `git` objects at the commits that P1 names and at `main`. No check takes its rule or expected value from the data it judges.

(f) `none`: no rule text moves.

## 14. Size estimate

Estimate, dated 2026-12-31, from the C09 and H02 generators (both about 75 KB) and the smaller A05 evidence: about 800 generator lines, 2500 JSON lines, 200 report lines, 65 receipt lines and 2 changed lines in existing files, in 6 files.

## Reading list

```reading-list
base 725c4465ccb26c1048717d309377945e4ee66c67
change results/A05/2026-12-31.json
change results/A05/2026-12-31.md
change README.md
change docs/blueprint.md
change docs/operations/evidence/issue-1103-a05-verdict/make_results.py
change docs/operations/evidence/issue-1103-a05-verdict/receipt.md
section README.md line 17
section docs/blueprint.md line 152
section docs/blueprint.md line 625
section AGENTS.md heading Verdict integrity
section scenarios/A05/expected.yaml lines 1-86
section scenarios/A05/scenario.yaml lines 1-69
section docs/adr/ADR-020.md line 30
section docs/operations/archive-smoke.md line 137
section docs/operations/probe-v2-smoke-contract.md line 19
section docs/operations/single-action-contract.md heading Fault records and client report
section docs/operations/single-action-contract.md lines 256-261
section docs/operations/single-action-contract.md lines 283-291
section docs/operations/verifier-mutation.md heading Full-suite check before publication
section docs/agents/factory-scenarios.md heading Evidence pack
section docs/agents/factory-control.md heading Plan approval
section docs/agents/factory-merge-autonomy.md lines 63-66
section docs/agents/pull-requests.md heading Rules
section infra/scripts/phase/archive.py lines 2430-2434
section infra/scripts/phase/archive_pack.py symbol verify_pack
section infra/scripts/phase/k03_producer_smoke.py symbol stall_policy
section infra/cluster/aks.tf lines 33-52
section src/Parchwell.Kafka/Statistics/KafkaNativeMonitoringCapture.cs lines 325-351
section src/Parchwell.Kafka/Statistics/KafkaNativeMetricState.cs lines 60-80
section src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs lines 101-101
section src/Parchwell.Verifier/VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs lines 426-475
section src/Parchwell.Scenarios/Loading/ProbeV2DefinitionReader.cs lines 14-20
section tests/fixtures/ProbeV2MockCluster.cs lines 1-20
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol input_maps
section tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json lines 1-10
section scripts/docs-skip-gate.py symbol is_allowlisted_doc
section scripts/plan-scope-gate.py lines 1116-1122
section scripts/decision-log.py lines 1-20
section .github/workflows/dotnet-verification.yml lines 1-46
section .github/workflows/scenario.yml lines 1-40
section .github/workflows/verifier-c5-mutation.yml lines 1-40
section .github/pull_request_template.md lines 1-18
section docs/operations/evidence/issue-1066-c09-verdict/make_results.py lines 1-60
section docs/operations/evidence/issue-1078-h02-verdict/make_results.py lines 1-60
section docs/operations/evidence/issue-1066-c09-verdict/receipt.md lines 1-40
section results/K03/2026-12-25.md lines 1-36
section scripts/codex-review-gate.py lines 1-20
section .github/workflows/dotnet-verification.yml lines 382-400
```

Read outside the block, because it is not on `main`: the parent plan (sections 1, 3 and 8) and the A06 plan (sections 3.4, 8 and 8b).
