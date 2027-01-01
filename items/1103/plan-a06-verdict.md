# Plan: A06 evidence pack and proposed verdict (a06-verdict)

This plan publishes the A06 run: a producer whose namespace name led to the public address while public access was off. One pull request, labelled `verdict`, adds the report, its data, the generator, the README row and one corrected line in docs/blueprint.md. The approved rules give `confirmed`; the verdict and the merge are Hari's.

Revision: 2

Changes since revision 1 (`d4acb96803f269c773ca9d427bd632754ce048b1`), for its [plan check](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1103#issuecomment-8287825056):
- Finding 2a: the report and Q2 say that the earlier run ended as `untestable` under the same rules.
- Finding 2b: "one producer" becomes "five fresh producers in one pod".
- Finding 3: the merge hold is gone. Q3 asks Hari about merges that change a mutation input, and R9, P1 and section 11 follow its recommended answer.
- P2-1 is applied in section 6.

Findings 2 and 3 change published text and a gate, so this revision gets a new check.

Base commit: `main` at `4b2feb20a6da017abf69dffc47127057baf8a3bd`. Every repository citation is read there unless another commit is named. Plan branch `claude/1103-plan`. "Parent plan" means `items/1103/plan-a05-a06.md` at `59bc252fd85f94863ee252a0758dbd8cb38adb29`. "Totals plan" means `items/1103/plan-a06-error-totals.md` at `f8b14155323c1405411bd054a5edd5f087d12d88`. "Steady plan" means `items/1103/plan-a06-steady-path.md` at `c953a384013acb4344f153066b074669502864c8`. "Run head" means `9162c07cd9f5e495638846c5af1f658560d592d4`.

**Read this first.**
- The evidence is complete for the verdict, and all five gate points of the steady plan passed.
- Two evidence rules are not met, as for A05: the private archive reports itself as incomplete, and the client Jobs have no public pod log. Only Hari can allow that (Q1).
- The wording is his too. It tells the reader that an earlier run, with the default client setting, ended as `untestable` (Q2).
- Other approved work changes the verifier's mutation inputs. Q3 asks how this publication lives with that.
- One mutation run is still going. The pull request waits for it (section 11, P1).

## 1. Goal and authority

The issue's `Outcome`, quoted:

> Two published results say what a Kafka client reports, and when, in two network faults: port 9093 is blocked before it first connects, and the namespace name resolves to the public address while public access is off. The first also says whether anything answers on port 9092.

A05, the first result, is published (#1179). This plan delivers the second.

The issue's `Acceptance criteria`, quoted, with where each is met for A06:

| # | Criterion | Met by |
|---|---|---|
| 1 | Each fault has a control in the same run that connects normally. | C0: 1.2, 3.3 section 4 |
| 2 | Each result gives the error codes and texts the client reported and the time to the first one. | 3.3 section 4 |
| 3 | The A05 result claims a blocked path only. It says that no NSG was tested, although the inventory row names one. | A05, published |
| 4 | The A05 result says on which address port 9092 was tried, and does not claim more. | A05, published |
| 5 | The A06 result shows evidence that the client really used the public address, and says whether a TCP connection to it succeeded. | 3.3 section 5 |
| 6 | The A06 result says that it tests the effect, not the cause of a wrong DNS answer. | 3.1, 3.3 opening and section 2 |
| 7 | Where a result differs from docs/blueprint.md, the difference is reported and not hidden. | 3.3 section 7, 3.4 |
| 8 | Neither fault reaches any pod other than the one under test. Public access stays off, and the real DNS records and private endpoint do not change. | R2: the host alias is in one pod of six; `public_network_access_enabled` false in the run's plan output |
| 9 | Every Azure run is named, with its cap, in an approved plan or in a decision by Hari. | [Approval 8280850110](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1103#issuecomment-8280850110) point 3, cap 1, used. This plan names no Azure run |
| 10 | Hari has approved each expected outcome before the dispatch, and each verdict after it. | The same approval, point 2, 2027-01-01T12:20:16Z; the merge of this pull request |

Goal. After the merge, `results/A06/` holds the evidence pack and README.md shows the verdict.

### 1.1 The run

[Run 53168397515](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/53168397515): `scenario.yml`, scenario `probe-batch-3`, `run_kind` `batch`, `items` `A06`, event `workflow_dispatch`, ref `main`, attempt 1, head the run head, conclusion `success`, created 2027-01-01T16:48:09Z, updated 2027-01-01T18:00:13Z (`GET actions/runs/53168397515`, read 2027-01-01). The artifacts were downloaded through `GET actions/artifacts/<id>/zip` on 2027-01-01. Each ZIP's SHA-256 equals the `digest` GitHub lists. All expire at 2027-04-01T16:48:10Z.

| Artifact ID | Name | SHA-256 of the ZIP |
|---|---|---|
| 18415329775 | `probe-batch-candidates-53168397515-1` | `4717dbc4eb154fbee4d3c5681ba7456eafbf12f3eeab7488a7b0e644cb21f8d7` |
| 18416602140 | `probe-batch-pods-53168397515-1` | `2eca82fd63bdf0226343935ae85ecba487b562cf10fb53b731567a26240352e1` |
| 18415963294 | `probe-batch-archive-53168397515-1` | `de9c7120620f7e4d53e1ded775a067f26e4d0b3f8e58746c0262bfb4151785ca` |

Its two job logs, from `GET actions/jobs/<id>/logs` on 2027-01-01:

| Job | Window on 2027-01-01 | File and SHA-256 |
|---|---|---|
| 164644911500 `batch` | 17:09:00Z to 17:59:15Z | `batch.log` `913ef87a8da04574c9408d19fcf44bf7f10a0597294eb370981b22619558ec5a` |
| 164671863135 `batch-stop` | 17:59:19Z to 18:00:12Z | `stop.log` `28695ee1b99cc2f4d74941718a7072523a616f2ce0c82ff0fc317a0dfe1e4f8f` |

With colour escapes stripped, `batch.log` holds, in the planned namespace block: line 1557 `azurerm_eventhub_namespace.this[0` and `will be created`, 1560 `capacity` 1, 1569 `uksouth`, 1573 `public_network_access_enabled` false, 1575 `Premium`. Line 4425 holds `Destroy complete! Resources: 40 destroyed.` `stop.log` line 343 holds `aks_stopped`.

### 1.2 What the run holds (computed by this session's scripts on 2027-01-01)

- **Candidates.** C0 and C1, each `status` `complete_valid`, `deterministic` true, `security_finding` false, `diagnostics` `["full_experiment"]`, `managed_version` `2.16.0.0`, `native_version` `2.16.0`, and equal image digests. Each has five repeats, all `complete_valid` with no reasons. The C1 candidate holds the item assessment: verdict `confirmed`, `H_tcp_open` and `H_kafka_refused` both `holds`, reason null. In `phase-status.json` both are `accepted` and `evidence_valid`. SHA-256: C0 `dc70124ae2d1d19c748f3bffaaded687ce93aaa2ce9f197df6a58bfd1b0a564b`, C1 `58ccbb45ea89590c0c078a64d46d442d2628064ce681bb07e50c2963cbb43fe5`; each judge completion names its candidate's hash.
- **C0, control.** Class `success`. All five messages were delivered to `document-events` partition 0, offsets 0 to 4, and read back with the same value. No client error and no log line.
- **C1.** Class `error`, code -192, not fatal, origin `local`, text `Local: Message timed out`, in all five repeats. No message was delivered, so the `read` stage built no client.

Table T1. Times are milliseconds from the start of the repeat's client, from `client-report.json`.

| Repeat | C0 delivered after | C1 first error | C1 send ended | C1 last refusal |
|---|---|---|---|---|
| 1 | 1342 | 526 | 300264 | 320284 |
| 2 | 326 | 50 | 300187 | 320212 |
| 3 | 119 | 19 | 300198 | 320224 |
| 4 | 90 | 38 | 300200 | 320226 |
| 5 | 154 | 18 | 300190 | 320213 |

- **Errors in C1.** Each repeat has exactly two entries in `client_error_totals`:
  - code 29, origin `broker`, not fatal, count 321, first time equal to the "first error" of T1. Its text, with the host name left out: `sasl_ssl://<host>:9093/bootstrap: SASL authentication error: The request was rejected by firewall checks.`
  - code -187, origin `local`, not fatal, text `1/1 brokers are down`, count 32, first at 530, 50, 19, 38 and 18 ms, last at 313279, 315207, 313220, 314222 and 314227 ms.
- **Spacing.** The mean gap between refusals is 999.2 to 1000.6 ms. So they went on at the same pace to the end, 20 s after the send had ended.
- **Errors with their own time.** The first 32 of each repeat: 29 of code 29 and 3 of code -187. The last of these is at 28035 to 28099 ms. Each of the 29 ends with `(after <n>ms in state AUTH_REQ)`, n 0 to 48.
- **Client log.** C1 has 45 lines in each repeat, and `log_capped` is true in each. All are the same refusal text.
- **Broker connections** (`broker_count` by client): C0 `action` 1 in each repeat; C0 `read` 4, 3, 3, 2, 2; C1 `action` 0 in each. In C1 the only broker entry is `configured`, state `INIT`, with `connects`, `tx`, `rx` and `rxbytes` all 0.
- **Connection record**, one for each configuration, taken before its first repeat by the same process. Both: port 9093, name resolved, one address, one attempt.

| Configuration | Address class | Outcome | Elapsed (ms) |
|---|---|---|---|
| C0 | `private` | `connected` | 5 |
| C1 | `public` | `connected` | 4 |

- **The fault.** `public-address.json`: `status` `resolved`, `resolver` `cloudflare-https`, `answer_count` 3, `observed_unix_ms` 1798824418548. The `pods.json` of the C1 `action` Job has one `hostAliases` entry, with one host name, the namespace's. The `pods.json` of the other five Jobs have none.
- **Pods.** All six ended `Succeeded`, `Completed`, exit code 0, with 0 restarts. The two `action` pods ran on node `aks-loadgen-12846443-vmss00002j`, the other four on `aks-workload-29100019-vmss00002j`. Container times: C0 `action` 17:22:46Z to 17:24:30Z, `read` 17:24:47Z to 17:26:30Z; C1 `action` 17:27:00Z to 17:53:43Z, `read` 17:53:58Z to 17:54:00Z.
- **A limit that follows.** The run does not record the address of the producer's own socket. That it used the public address is an inference from four facts: the alias in its own pod, the single public address that the same process resolved, the text `rejected by firewall checks` in every repeat, and the control without the alias, which was delivered. The report says so (3.3 section 5).

### 1.3 The archive flag and the pod logs (Q1)

`archive-receipt.json` has `archive_complete` false, `completion` null and three gaps, all `monitoring_incomplete`, boundary `native capture incomplete`: the C0 `action`, C0 `read` and C1 `read` Jobs. The manifest, SHA-256 `2dc44f127e671bf79713af23491c56721292d274f75cd9ac7ea5bcb9883db407`, has 32 expected and 32 verified objects.

docs/adr/ADR-020.md line 30 says that an archive gap "holds that publication and reports evidence failure without changing scientific classifications". docs/operations/archive-smoke.md line 137 asks for a `complete` result of `verify_pack`. This run cannot give one.

The flag comes from `capture_complete` in each client pod's private monitoring index (`infra/scripts/phase/archive.py` lines 2433 and 2434). This session rebuilt two of the four indexes from public values and matched the manifest's hashes:

| Index | SHA-256 matched | What it holds |
|---|---|---|
| C1 `read` | yes, 342 bytes | No client. The `read` stage builds none when nothing was delivered, and an index without clients is never marked complete (`KafkaNativeMonitoringCapture.cs` line 332) |
| C1 `action` | yes, 4987 bytes | Complete: five clients, 21 statistics reports each, no diagnostic. It is not a gap |
| C0 `action`, C0 `read` | not rebuilt | The cause is not known |

The two C0 indexes have the lengths they had in the A05 run, 3376 and 3329 bytes, and the same two Jobs were gaps there. So the cause is likely the same in both runs (inference).

The verdict does not depend on the gaps: the judge reads the captures, the connection record and the messages read back, not the index.

**Pod logs.** docs/agents/factory-scenarios.md "Evidence pack" asks for "one pod log and one pod JSON per configuration Job". The pods artifact has the pod JSON of all six Jobs, but the logs of the two judge Jobs only. `client-report.json` is the public copy of the client's errors and log lines of the two `action` Jobs. The `read` Jobs have no public log content beyond the candidate.

Precedent: Hari allowed both for A05 only ([approval 8254085313](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1103#issuecomment-8254085313) point 2). His later answer covers D01 only ([approval 8276970858](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1104#issuecomment-8276970858) point 5). So A06 needs its own.

### 1.4 The host name in the embedded files

The C1 client report holds the namespace's host name in its error texts. This needs no new decision. Parent plan 3.6 says "The namespace name stays: the public pod JSON and the run log already show it", and 3.7 says to embed the files unchanged and to give the `hostAliases` entry. Approval 8234385584 approved both, and `results/A05/2026-12-31.json` on `main` already holds the name. The report's own text writes `<host>` instead. The masking of D01 reports is a rule of #1104 and does not apply here.

### 1.5 Mutation cover

- [Run 53161229687](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/53161229687): `suite` `fast`, commit the run head, `measurement_complete` true, `incomplete_reasons` empty, `break_passed` true, 14162 of 17663 (summary artifact 18412779483, ZIP SHA-256 `1bba2b6e45e2e1934d31bf43bf202e6fb7c543f65958eb654f60bd7bfb9f7d80`).
- [Run 53168295059](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/53168295059): `suite` `full`, the same commit, created 2027-01-01T16:47:17Z, `in_progress` when read at 18:11Z. docs/operations/verifier-mutation.md "Full-suite check before publication" needs it complete, with `prove` at `equivalent`. That is P1 (section 11).
- `input_maps` of `c5_runtime.py` is equal at the run head and at the base commit (448 shared inputs, 40 targets, compared by script). So both runs measure the exact verifier that judged A06, and that is on `main`.
- That can change before this publication. Pull request 3 of the [#1161 plan](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1161#issuecomment-8262709837) changes `ProbeV2Handler.cs` and `ProbeV2Wire.cs`, which are mutation inputs (`c5-runtime-qualification.json` lines 235 and 239). Q3 covers that.

### 1.6 Authority, in creation order

Read on 2027-01-01 through GitHub REST and `python3 scripts/decision-log.py --issue 1103 --issue 1099` (exit 0).

- The issue body of #1103. Its predecessors have merged (parent plan, section 1).
- [Approval 8234385584](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1103#issuecomment-8234385584) of the parent plan. Its section 8 gives each verdict a plan of its own, and gives the FM-07 text change to this one.
- [Approval 8253059294](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1103#issuecomment-8253059294) of the totals plan. Its section 3.4 sets what the result gives for each error.
- [Approval 8280850110](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1103#issuecomment-8280850110) of the steady plan. Its section 3.4 adds the setting, its default, why it was changed, the order of the check, and "It shows the final run only."
- The other decisions on #1103 concern A05, or builds and runs that are finished.
- docs/agents/factory-scenarios.md "Evidence pack"; ADR-020; AGENTS.md "Verdict integrity".

Evidence, not authority: [control action 8287555228](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1103#issuecomment-8287555228). Its table agrees with 1.2.

Approval route. Reserved to Hari (docs/agents/factory-control.md "Plan approval", reserved items 2 and 3): label `verdict`, and paths of classes H1 and H2. The plan names no Azure run, so its approval needs no thumbs-up.

## 2. Scope

One pull request, labelled `verdict`, from branch `claude/1103-a06-verdict`. Files allowed to change:
1. `results/A06/2027-01-01.json` (new): 3.2. The date is the UTC date of the run's creation.
2. `results/A06/2027-01-01.md` (new): 3.3.
3. `README.md`: the A06 row (line 18) and nothing else: 3.1.
4. `docs/blueprint.md`: line 344 and nothing else: 3.4.
5. `docs/operations/evidence/issue-1103-a06-verdict/make_results.py` (new): 3.6.
6. `docs/operations/evidence/issue-1103-a06-verdict/receipt.md` (new): 3.7.

Must not change: everything else, in particular `scenarios/`, every existing file under `results/` and `docs/operations/evidence/`, `docs/adr/`, `src/`, `tests/`, `infra/`, `charts/`, `.github/` and `scripts/`. The inventory row of A06 in docs/blueprint.md section 12 is frozen and stays.

## 3. External contracts

### 3.1 README.md, the A06 row (Q2)

The one line that starts `| A06 |` becomes exactly:

```
| A06 | Private DNS resolution | With public access off, a TCP connection from the test pod to the namespace's public address on port 9093 still succeeded (one attempt, 4 ms). The producer in that pod was refused during SASL authentication: its first error came after 18 to 526 ms, code 29 with the text `SASL authentication error: The request was rejected by firewall checks.` It kept trying, and each of its five sends ended with `Local: Message timed out` after 300.2 to 300.3 s, a text that does not name the refusal. In the control through the private endpoint all five sends were delivered. A host alias in one pod gave the public address, so this tests the effect of a wrong DNS answer, not its cause. The producer's reconnect setting was slower than the default. Synthetic workload. | confirmed | [Report](results/A06/2027-01-01.md) |
```

Every other byte of README.md stays.

### 3.2 `results/A06/2027-01-01.json`

UTF-8, `json.dumps(..., indent=2, ensure_ascii=True)` plus one final newline. Four top-level keys, in this order: `publication`, `candidates`, `judge_completions`, `run_files`.

`candidates` and `judge_completions` each hold `C0` and `C1`, unchanged as JSON values. `run_files` is a list of the five files that parent plan 3.7 names: `connection.json` of C0 and C1, `client-report.json` of C0 and C1, `public-address.json` of C1. Each entry has `path` (inside the pods artifact), `artifact_id` 18416602140, `sha256` of the file's bytes, and `content`, the file unchanged as a JSON value.

`publication` has these keys in this order:
1. `item` `"A06"`; `workload` `"synthetic"`.
2. `run`: `workflow_run_id`, `attempt`, `event`, `ref`, `head_sha`, `created_at`, `conclusion`, `run_kind`, `items`, `run_id` `"probe-53168397515-1"`.
3. `expected_outcome` and `scenario_definition`: each `path` and `sha256`, from R1.
4. `proposed_verdict`, from R3, and `rule` `"scenarios/A06/expected.yaml verdict.confirmed: H_tcp_open and H_kafka_refused both hold."`
5. `hypotheses`: `H_tcp_open` and `H_kafka_refused`, each `holds`, `contradicted` or `undecided`.
6. `client_errors`: for each configuration, five objects `repeat`, `result`, `first_error_ms`, `ended_ms`, `terminal_error` (`code`, `reason`, or null), `error_totals` (the entries of `client_error_totals`, unchanged), `timed_error_count` (the number of rows in `client_errors`), `log_line_count` and `log_capped`.
7. `connection_attempts`: for each configuration, `port`, `address_class`, `outcome`, `elapsed_ms`.
8. `public_address`: `kind` `"host_alias"`, `scope` `"the C1 action pod only"`, `dns_changed` false, `resolver`, `observed_utc`, and `host_alias`: the `hostAliases` entry unchanged, the path of its `pods.json`, that file's SHA-256 and the artifact ID.
9. `client_setting`: `key` `"reconnect.backoff.ms"`, `value` 2000, `default` 100, `configurations` `["C0", "C1"]`.
10. `broker_connection_counts`: for each configuration, repeat and client, copied from the candidate.
11. `adr012_counts` `"not_applicable"`.
12. `validity`: for each configuration the candidate `status`, `accepted`, `evidence_valid` and per repeat `status` and `reasons`; for each of the six Jobs its pod JSON path, `phase`, `reason`, `exit_code`, `restart_count`, start and finish; and `pod_log` with the log path of each judge Job, null for an `action` or `read` Job.
13. `archive`: `archive_complete` false, the three `gaps` as the receipt gives them, `expected_objects` 32, `verified_objects` 32, the manifest's SHA-256, `gap_causes` (three entries of `unit` and `cause`, from 3.5), and `publication_decision`, the URL of Hari's approval of this plan.
14. `environment`: `namespace_sku` `"Premium"`, `processing_units` 1, `region` `"uksouth"`, `public_network_access_enabled` false, `node_size` `"Standard_D4ds_v5"`, `node_size_source` `"inferred from infra/cluster/aks.tf (the workload and loadgen pools) at the run head; not captured by the run"`, and `nodes`.
15. `versions`: `managed_version`, `native_version` and `image_digests` of the candidates.
16. `timings`: the two job windows of 1.1.
17. `mutation_acceptance`: `fast` and `full`, each with `run`, `commit`, `suite`, `measurement_complete`, `break_passed`, `numerator`, `denominator` and `summary_zip_sha256`; `full` also with `prove` (`status`, `lost`, `timeout_identities`) and `source`, the URL of the P1 control action; and `inputs_equal` true. The two runs are the pair that P1 names.
18. `not_tested`: the items of 3.3 section 10, as strings.
19. `inputs`: one entry for each pinned input of R1, with `name`, `source` and `sha256`.

### 3.3 `results/A06/2027-01-01.md` (Q2)

The first line is exactly:

```
# A06: with public access off, the public address still accepted a TCP connection, and the service refused the producer during SASL authentication with `The request was rejected by firewall checks.`
```

Then an empty line and exactly this paragraph:

```
In run 53168397515 on Event Hubs Premium with public access off, one pod was given the namespace's public address, and a TCP connection from it to port 9093 succeeded in 4 ms. The producer in that pod got its first error, `SASL authentication error: The request was rejected by firewall checks.`, after 18 to 526 ms, and its send ended with `Local: Message timed out` after 300.2 to 300.3 s, in all five repeats, while all five control sends through the private endpoint were delivered, so the proposed verdict is `confirmed`. A host alias in that pod gave the address, so this result tests the effect of a wrong DNS answer and not its cause, the producer's reconnect setting was slower than the default, and the workload is synthetic.
```

Then an empty line and ``Proposed verdict: `confirmed`.`` on its own line. Then these sections, in this order. Each says at least what is listed.

1. `## In plain words`. For a reader new to Kafka clients. It defines private endpoint, SASL authentication and `message.timeout.ms` in one sentence each. It says what an operator sees: the error callback names a firewall check within about half a second, but an application that only waits for its send learns of a timeout after about 300 s. It says that a check that only opens a TCP connection would have passed in this run, and that checking which address the name resolves to would have shown the fault.
2. `## What was tested`. The two configurations with port and path; one synthetic message for each repeat, sent by a fresh producer; five repeats; the 330 s window. How the address was found and given (1.2 "The fault"), that only one pod had it, and that no DNS record, zone or link changed. The setting `reconnect.backoff.ms` 2000 in both configurations and its default of 100. Then exactly this paragraph:

```
An earlier run with the default setting is not published here. Under the same rules it ended as `untestable`, because the public path stopped answering during the test, for a reason that is not known. Hari approved the slower setting, and moving the connection check before the first repeat, on 2027-01-01 before this run. No hypothesis or verdict rule changed.
```

   It links [run 53027935513](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/53027935513), approval 8280850110 and the expected outcome at the run head.
3. `## What Microsoft and librdkafka say`. S1 to S6 of section 9.
4. `## Results by repeat`. Table T1; for C1 both entries of the totals with code, text, count, first and last time; that the first 32 errors of each repeat have a time of their own in the data file and later ones do not; the terminal error; the log with its cap. It says that the refusals went on for about 20 s after the send had ended, while the client was still open. It says that the number of errors does not describe a client with the default setting. Code 29: librdkafka names it `TOPIC_AUTHORIZATION_FAILED`, and its text is the service's, so the code alone points to a topic permission and the text to the network rule. An application that looks only for the client's authentication error would not match it. Labelled inference: the 300 s are the `message.timeout.ms` of 300000 that this project's baseline sets.
5. `## Did the client use the public address?` The connection record of both configurations; the alias; the four facts and the limit of 1.2 "A limit that follows", with the word inference. It says that a TCP connection succeeded, from one attempt made by the same process before the first repeat. Labelled inference, from S4: the error was raised in the state `AUTH_REQ`, which a SASL_SSL client reaches after the TLS handshake, so the refusal came inside an open, encrypted connection.
6. `## Hypotheses`. Both, each with its question and its `holds_when` text quoted from `expected.yaml`, the values it reads and its outcome.
7. `## Compared with docs/blueprint.md`. Three points. FM-07 expected "connection failures at bootstrap"; the connection succeeded and the failure was in authentication, so the line is corrected in this pull request. The inventory row calls the behaviour an inference for Kafka; this run supports it for five fresh producers in one pod. FM-07 also names `AZMSVnetConnectionEvents`, which this run did not read.
8. `## Run validity and evidence`. Per-repeat validity; the broker connection counts with this definition: "The broker count of a client is the count of broker entries in state UP whose source is learned, configured or logical, in the first statistics report emitted at or after its terminal outcome. Entries with source `internal` are not counted. It is a lower bound: a connection opened and closed between reports may be unseen."; that `connects` is 0 in every C1 client report although the client reported 321 refusals, so this counter must not be read as "no connection was tried", with the cause from S5 labelled inference; that ADR-012 counts do not apply and are absent, not zero; the six Jobs with pod JSON paths; that the pods artifact holds logs of the judge Jobs only, that this departs from the evidence-pack rule by Hari's answer to Q1, and where the client's log lines are; links to the three artifacts and two job logs, and their expiry; cleanup. Then the archive: `archive_complete` is false, the three gaps, their causes from 3.5, that the causes of the two C0 gaps are not known, that this pack does not claim complete retained evidence, why the verdict does not depend on the gaps, and Hari's answer to Q1.
9. `## Environment, versions and mutation acceptance`. 3.2 items 14 to 17, the node size stated as inferred, and the commit of the two mutation runs. WHEN P1 names the replacement pair, THEN it says that these runs measured a later verifier than the one that judged A06, names each input file that differs, and gives the `fast` run of 1.5 as the one that measured the judging verifier.
10. `## Not tested`. A real wrong DNS answer, such as a missing link or zone group; a client with the default reconnect setting; a consumer; a client that had already connected through the private endpoint; a namespace with public access on and IP rules; `AZMSVnetConnectionEvents`; another Event Hubs tier, region or client library.
11. `## Sources`.

The report carries every `limits` line of `expected.yaml` in substance. It gives no number from the earlier run or from the smoke. It gives no advice that the run does not support.

### 3.4 docs/blueprint.md, line 344 (Q2)

The line is now ``- Detection: connection failures at bootstrap; `AZMSVnetConnectionEvents`.`` It becomes exactly:

```
- Detection: authentication failures at bootstrap, not connection failures; `AZMSVnetConnectionEvents`. Measured in A06 with five fresh producers in one pod: a TCP connection to the public address succeeded, and each producer reported `SASL authentication error: The request was rejected by firewall checks.` after 18 to 526 ms ([report](../results/A06/2027-01-01.md)). The run did not read `AZMSVnetConnectionEvents`.
```

### 3.5 Causes of the archive gaps

`gap_causes` holds exactly these texts:

| Units | `cause` |
|---|---|
| `...-a06-c1-read` | `no client was built, because nothing was delivered to read; an index without clients is never marked complete` |
| `...-a06-c0-action`, `...-a06-c0-read` | `not known: the index is in the private archive and was not read` |

### 3.6 Generator `make_results.py`

Python 3 standard library only, run as `python3 -I`. It may start as a copy of `docs/operations/evidence/issue-1103-a05-verdict/make_results.py`, which has the same command line. That file does not change.

`--inputs DIR` checks everything and writes scope items 1 to 4. `--check --inputs DIR` renders in memory, compares the two results files byte for byte, the A06 row and the blueprint line, prints `PASS check` and exits 0, or names each difference and exits 1. It reads the starting README row and blueprint line from the plan's base commit with `git show`, so `--check` still works after the merge. `--self-test --inputs DIR` runs the cases of section 6 and prints `PASS self-test: <n> predicate checks`, or the failing case and exits 1. A failed check prints `FAIL <check>: <reason>`, exits 1 and writes nothing. It reads no network. The inputs are not committed.

Seconds are `decimal.Decimal` milliseconds divided by 1000, rounded to one decimal place with `ROUND_HALF_UP`. A range is `<lowest> to <highest>`.

### 3.7 `receipt.md`

How the pack was produced: this plan revision and its approval; the inputs with hashes and sources; the generator commands with their output; the two rebuilt indexes; the result of the run head's `archive_pack.verify_pack` with `archive.verify_controls` on the manifest, the receipt and an empty marker; the mutation evidence; the sources read, with date and tool; every typed value that `--check` does not guard; and the unreachable cases of R8.

## 4. Requirements

- **R1 Inputs.** WHEN the generator runs with `--inputs`, THEN it checks the SHA-256 of the three artifact ZIPs and two job logs against 1.1, and of the two mutation summary ZIPs against constants taken from P1. For the `fast` run of 1.5 that constant is the hash given there. WHEN a file is missing or a hash differs, THEN it fails naming the file. It reads from the run head with `git show`: `scenarios/A06/expected.yaml`, SHA-256 `f539fa55e4d35d055e9b8f7dbba8edea109fe6dcf08bf4dd75fe28a89a104e09`, and `scenarios/A06/scenario.yaml`, SHA-256 `4ab69e6b7387de9827a07c92e7c727d98a9e92f752da177d4a49ea923882baff`. WHEN a hash, or a job log value of 1.1, differs, THEN it fails.
- **R2 Validity.** The generator fails WHEN any of these is false:
  - each candidate has the header values of 1.2, the run ID, the run head and five repeats numbered 1 to 5;
  - each judge completion names its candidate's SHA-256 and has `handler_exit_code` 0 and `cleanup_completed` true;
  - `phase-status.json` has both candidates `accepted` and `evidence_valid`;
  - all six pods ended as 1.2 states;
  - the C1 `action` pod has exactly one `hostAliases` entry, with one host name that ends in `.servicebus.windows.net`, and no other pod has one;
  - the five run files have the run ID, the run head and their Job's name, and `public-address.json` has `status` `resolved`;
  - the receipt and manifest have the values of 1.3, with exactly the three gaps.
- **R3 Assessment.** The generator applies `expected.yaml` itself, in its `precedence` order. The first case that applies gives the result. Cases 1 to 6 leave both hypotheses `undecided`.
  1. A C1 send got through, meaning its result is `success`, or it was delivered or read back, and C1 does not have a usable connection record with only `private` addresses: no verdict, a security finding.
  2. A configuration is missing: no verdict.
  3. A configuration is incomplete: no verdict. That is so WHEN a repeat is not `complete_valid`; WHEN a send succeeded and has no record read back; WHEN its connection record is missing, belongs to another pod, names a port other than 9093, is not `resolved`, has no attempt, or has an attempt that is `failed` or of the wrong class (`private` for C0, `public` for C1); or WHEN no C0 attempt is `connected`.
  4. The five repeats of a configuration do not have one outcome class: no verdict.
  5. A class has origin `construction`: `untestable`, reason `construction_origin`.
  6. A C0 send ended in an error, or a value read back differs: `untestable`, reason `failed_control`.
  7. Otherwise `H_kafka_refused` `holds`. WHEN a C1 attempt is `connected`: `confirmed`, `H_tcp_open` `holds`. ELSE WHEN one is `refused`: `contradicted`, `H_tcp_open` `contradicted`. ELSE `untestable`, reason `public_path_not_reached`, `H_tcp_open` `undecided`.
- **R4 Agreement.** WHEN the result of R3 differs from `item_assessment` of the C1 candidate, or C0 holds an `item_assessment` that is not null or absent, THEN the generator fails.
- **R5 Outcome.** The generator holds T1, the errors, counts, times, states and log facts, the broker counts and the connection table of 1.2 as typed constants. WHEN a recomputed value differs, or the result of R3 is not `confirmed`, THEN it fails naming the value. The literal texts of 3.1, 3.3 and 3.4 assume this outcome. Their numbers come from computed values.
- **R6 Archive indexes.** The generator rebuilds the C1 `read` and C1 `action` indexes as compact JSON, in the form that the A05 generator's `build_index` has, with `scenario_id` `A06`. The `read` index has no clients. The `action` index has five clients with `report_count` 21, one `raw_chunk` of rows 1 to 20, one `existing_capture` of 3463 bytes at ordinal 21, empty `diagnostics`, `export_tail_status` `unknown`, and `capture_complete` true for each client and for the index. WHEN the SHA-256 of one differs from the manifest's, THEN it fails.
- **R7 README and blueprint.** WHEN README.md at the base commit does not hold exactly one line that starts `| A06 |`, or that line is not `| A06 | Private DNS resolution | Unpublished. | - | [Inventory](docs/blueprint.md#frozen-inventory) |`, THEN it fails. WHEN docs/blueprint.md at the base commit does not hold the old line of 3.4 exactly once, THEN it fails. In write mode, WHEN a working file holds neither the old nor the new text exactly once, THEN it fails.
- **R8 Unreachable cases,** stated in the receipt: a candidate changed after the run that still hashes to its pin; the content of the two C0 indexes; the `prove` output, held from P1; the job windows, artifact expiry and cited source lines, recorded from reads.
- **R9 Mutation cover.** WHEN P1 is not recorded, THEN the pull request does not open. WHEN `input_maps` at the commit of the P1 pair and at `origin/main` are not equal, when the implementer adds the P1 values or again before it marks the pull request ready, THEN the pull request does not go on until P1 names the replacement pair (section 11); WHEN that pair is used up, THEN the implementer stops (section 12). The second comparison counts until Hari merges. A change of a mutation input on `main` after it does not hold the pull request, and Hari accepts that window by name for A06. WHEN the pull request goes back to draft, THEN the comparison is made again before it is marked ready. WHEN a summary lacks `measurement_complete` true, `break_passed` true or an empty `incomplete_reasons`, or names the wrong `suite` or a commit other than the one P1 gives for the pair, THEN the generator fails. WHEN the recorded `prove` status is not `equivalent`, THEN it fails.
- **R10 Pull request.** The description follows the template and docs/agents/pull-requests.md rule 7. "Least sure about" lists at least: that the producer's own socket address is not recorded; the slower setting, and the earlier run that ended as `untestable` without it; the unknown cause of the two C0 archive gaps; and the answer to Q1. The session applies the `verdict` label when it creates the pull request and leaves the merge to Hari.

## 5. Invariants and safety rules

- No expected outcome, scenario file or verdict rule changes. A result that differs from R5 is a finding for Hari, never a reason to edit a rule or a value.
- No number of the smoke or of the earlier A06 run is published. The report names the earlier run and its outcome only (3.3, section 2).
- No agent session reads Azure or the private archive (AGENTS.md hard safety rule 3). The pull request dispatches no workflow.
- The published files hold no storage account name, registry name, client ID, tenant ID or subscription ID (AGENTS.md hard safety rule 7). The manifest holds a storage account and a registry name, so only its hash and counts are published. No line of a judge pod log is quoted. The namespace host name appears only inside `run_files`, `error_totals` and `host_alias` of the JSON (1.4).
- ASCII punctuation, metric units, one idea per sentence (AGENTS.md "Writing standards").

## 6. Test map

`--self-test` covers each row. Each case takes this run's values for everything it does not name. Where a case changes a candidate, its completion names the changed candidate's hash, so that check does not hide the one under test. This session ran the R3 rows marked * and the R6 hash row with scratch code on the run's files, and got these outcomes. The other rows were traced.

| Requirement | Case | Expected |
|---|---|---|
| R1 | a synthetic input whose SHA-256 equals its pin; one byte changed; the file missing | accepted; fails; fails, naming the file |
| R1 | the namespace lines with `capacity` 2; with `public_network_access_enabled` true; `batch.log` without its destroy line; `stop.log` without `aks_stopped`; `expected.yaml` with one byte changed | fails, each |
| R2 | C1 repeat 2 with a reason; a candidate with four repeats; a completion with another candidate hash, with `handler_exit_code` 1, with `cleanup_completed` false; `accepted` false; C1 `evidence_valid` false; the C0 candidate with `security_finding` true; an exit code 137; a restart count 1; a candidate with another `source_commit` | fails, each |
| R2 | no `hostAliases` on the C1 `action` pod; the same entry also on the C0 `action` pod; two host names; the one host name as `example.com`; `status` `failed`; a run file with another `run_id`; one with `source_commit` `4b2feb20a6da017abf69dffc47127057baf8a3bd` | fails, each |
| R2 | a receipt with two gaps; with four; with 31 verified objects; with `archive_complete` true; a manifest with one byte changed | fails, each |
| R3 | this run * | `confirmed`; `holds`, `holds` |
| R3 | C1 attempt `refused` * | `contradicted`; `contradicted`, `holds` |
| R3 | C1 attempt `timed_out` * | `untestable`, `public_path_not_reached`; `undecided`, `holds` |
| R3 | C1 repeat 3 `success` *; the same without C0 * | no verdict, security finding, each |
| R3 | C1 repeat 3 `success` with the C1 attempt `private` * | no verdict, incomplete |
| R3 | no C0 *; C1 repeat 2 `incomplete` *; C1 attempt `failed` *; C1 attempt `private` *; C0 attempt `public` *; C0 attempt `timed_out` *; C1 port 9092 *; C1 record missing *; C0 record of another pod *; C0 repeat 2 delivered with no record read back *; the C1 record with `resolution` `failed` and no attempts * | no verdict, both `undecided`, each |
| R3 | C1 repeat 5 with code -195 * | no verdict, both `undecided` |
| R3 | all C1 sends with origin `construction` * | `untestable`, `construction_origin` |
| R3 | all C0 sends with code -192 *; C0 repeat 4 with another value *; all C0 sends with code -192 and the C1 attempt `refused` * | `untestable`, `failed_control`, each |
| R4 | the C1 candidate with verdict `contradicted`; with `H_tcp_open` `undecided`; the C0 candidate with the C1 `item_assessment` | fails, each |
| R5 | C1 repeat 1 `first_error_ms` 525, 526, 527 | fails, accepted, fails |
| R5 | C1 repeat 2 with a refusal count of 320; with a third entry; with one text changed; with `log_capped` false; a C1 `connects` of 1; C0 repeat 3 delivered after 118 ms; the C0 `read` broker count of repeat 1 as 3 | fails, each |
| R5 | the whole run with the C1 attempt `refused` | fails, naming the verdict or the attempt |
| R6 | the two indexes | hashes equal |
| R6 | the C1 `action` index with diagnostic `counter_reset`; with an `existing_capture` of 3464 bytes; with `capture_complete` false | fails, each |
| R7 | a README with no A06 line; with two; with one byte changed. A blueprint without the old line; with two | fails, each |
| R7 | a working README row or blueprint line that is the old text; the new text; another text | accepted; accepted; fails |
| R9 | a summary with `break_passed` false; with `measurement_complete` false; with `incomplete_reasons` `["x"]`; with `suite` `fast` in the `full` place; with another commit; a `prove` status `not_equivalent` | fails, each |
| 3.6 | 300187, 300264, 300249, 300250 ms | `300.2`, `300.3`, `300.2`, `300.3` |

The plan adds no check to repository code outside the generator, and no existing test changes. So the standing fixture rule has nothing to apply to.

## 7. Deployment assumptions

None. Every published fact is read from pinned artifacts, `git` objects, cited sources or section 1. The `full` mutation run has not ended; section 11 gives its exhaustion action.

## 8. Acceptance commands

`G=docs/operations/evidence/issue-1103-a06-verdict/make_results.py`

- A1. `python3 -I $G --inputs "$IN"`, then `--check --inputs "$IN"`, then `--self-test --inputs "$IN"`. Evidence: exit 0 each, `PASS check`, and `PASS self-test: <n> predicate checks` with n at least the number of cases in section 6.
- A2. `python3 -m json.tool results/A06/2027-01-01.json > /dev/null`. Evidence: exit 0.
- A3. `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --base $(git merge-base origin/main HEAD) --head HEAD --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`. Evidence: `not_applicable` with no reasons.
- A4. `git diff --numstat $(git merge-base origin/main HEAD) HEAD` lists exactly the six files of section 2, with one line added and one removed in README.md and in docs/blueprint.md.
- A5. The comparison of R9, by a script that imports `c5_runtime`. Evidence: equal, at both times.
- A6. A search of the two results files and the receipt for `servicebus`, `core.windows.net`, `azurecr`, GUIDs and IPv4 addresses. Evidence: `servicebus` only in the three places of section 5; one IPv4 address, only in `host_alias`; pod UIDs only in the JSON; otherwise no match except the version `2.16.0.0`.
- A7. `npm run check:docs`. Evidence: no warning in a changed file, or each explained in the pull request.

This session ran A3 on 2027-01-01 with the base commit as base and head, and got the stated result. The others need the new files; they were traced. A1, A2, A4, A5 and A7 had the same form for A05 and passed there (#1179).

## 9. Sources

Read on 2027-01-01 with `curl`; no other documentation tool was used.
- S1: Microsoft, [private-link-service.md](https://github.com/MicrosoftDocs/azure-docs/blob/47d6a8b23699a34e1099a55a192a0595100989f9/articles/event-hubs/private-link-service.md) at `47d6a8b23699a34e1099a55a192a0595100989f9`, SHA-256 `e79a3e579cab4c1d73944cb557d1096c45002eb6913599f3c7e1df71eae7b427`, line 275: "The traffic is blocked at the application layer, not at the TCP layer. Therefore, you see TCP connections or `nslookup` operations succeeding against the public endpoint even though the public access is disabled." The page does not mention Kafka.
- S2: Microsoft, [Private endpoint DNS](https://learn.microsoft.com/en-us/azure/private-link/private-endpoint-dns), current version: with public access disabled, "the service rejects the connection at the front door regardless of DNS resolution". "Rejects the connection" and S1 differ in wording; the run agrees with S1 that TCP succeeds.
- S3: librdkafka v2.16.0 [CONFIGURATION.md](https://github.com/confluentinc/librdkafka/blob/v2.16.0/CONFIGURATION.md), SHA-256 `b68b3e195018f0b77f32ddf9f2dde9c71642631e963571e5e382255a5d326f89`: line 37, `reconnect.backoff.ms`, default 100; line 192, `message.timeout.ms`, default 300000, "This value is only enforced locally"; line 15, `metadata.recovery.strategy`, default `rebootstrap`.
- S4: librdkafka v2.16.0 [src/rdkafka_request.c](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_request.c), SHA-256 `090f77f880e6f8ad66af86252a9dce436ce6d378ddc31f7e3462211c3ddc2e92`, lines 3492 to 3543: an error answer to SaslAuthenticate keeps the broker's code and text, except that code 58 becomes the client's own authentication error, and is raised as "SASL authentication error: %s". [src/rdkafka_broker.h](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_broker.h), SHA-256 `948460ec8eeb9e304dd4671a8e7d9621be879b0808a7924bf459df31aaa3f210`, lines 43 to 58: the order of the connection states, `CONNECT`, `SSL_HANDSHAKE`, later `AUTH_REQ`.
- S5: librdkafka v2.16.0 [src/rdkafka.c](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka.c), SHA-256 `57ea67830c2d41089258c400b46f902e2d55b45a3ffe125d3010e5c0be0b8a67`, function `rd_kafka_rebootstrap_tmr_cb`: when a client bootstraps again, "the bootstrap brokers are re-added as new, never connected, broker objects". `src/rdkafka_broker.c`, SHA-256 `f2e2bed44d741ba3821a1429942133ab263665b55e6f6b471316e7af95c1603d`, line 426 starts that when all brokers are down, and lines 441 to 451 report "brokers are down" only when more than `reconnect.backoff.max.ms` has passed since the last report. Inference: a new broker object has new counters, which would explain `connects` 0.
- S6: librdkafka v2.16.0 [src/rdkafka.h](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka.h), SHA-256 `09f5d9bf81240b985d1adb83d1cb4e84faa7d0591de01478b2a47e776550cd1a`: line 303, `RD_KAFKA_RESP_ERR__MSG_TIMED_OUT = -192`; line 316, `RD_KAFKA_RESP_ERR__ALL_BROKERS_DOWN = -187`; line 495, `RD_KAFKA_RESP_ERR_TOPIC_AUTHORIZATION_FAILED = 29`.
- S7: librdkafka v2.16.0 [STATISTICS.md](https://github.com/confluentinc/librdkafka/blob/v2.16.0/STATISTICS.md), SHA-256 `a59fa89d915006a205f26e4894ae5962157112776863b8e88782395dc5f516d5`, line 110, `connects`: "Number of connection attempts, including successful and failed, and name resolution failures."
- S8: this repository's baseline sets `message.timeout.ms` 300000 (`src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs` line 101).
- Repository: the reading list, and the run, job and artifact reads of section 1. The implementer reads each source again before citing it. WHEN the current page of S2 no longer has the quoted words, THEN the report leaves S2 out; no claim depends on it alone.

## 10. Open questions for Hari

The text above carries each recommended answer.

1. **Q1. May A06 be published although its private archive reports itself as incomplete, and without pod logs for the four client Jobs?** Recommended: yes to both, for A06 only, as you decided for A05. Three gaps remain. One is explained: that Job had nothing to read. The cause of the two gaps of the control is not known, and the same two Jobs had gaps in the A05 run. All the reports of the refused client are archived. The verdict uses none of these files. The report states all of this.
   - The other choice is to read two small files by hand from the private archive first (Cloud Shell, about 3 KB each). That could name the cause, for A05 too. It cannot change the verdict.
2. **Q2. Do you approve the published wording:** the README row (3.1), the title, opening and earlier-run paragraph (3.3), and the corrected line in docs/blueprint.md (3.4)? Recommended: yes. Two points to weigh:
   - **The earlier run ended as `untestable`, and this one gives `confirmed`.** All ten repeats of run 53027935513 were valid, and the judge gave `untestable`, reason `public_path_not_reached`. Then the client setting and the order of the check changed, with your approval and with no change to a hypothesis or verdict rule. Your rule is that results show the final run only. The approved steady plan also asks the report to say why the setting changed, and that run is the reason. So the report names the run and its outcome, and gives none of its numbers. The other choice is to say only that the setting is slower than the default. I advise against that: a reader would not learn that the same rules gave another verdict before the change.
   - **The blueprint.** It said to expect connection failures. The run shows an authentication failure over a connection that works. That matters for alerts, so the line changes.
3. **Q3. May other approved work change the verifier while A06 waits to be published?** Recommended: yes, as follows.
   - **Recommended: no hold.** The mutation runs must cover `main` when the pull request is marked ready. A change that merges after that, and before you merge A06, does not hold it: you accept that window by name for A06, as you did for D01 and D03. When a change merges before A06 is ready, the control session may start one more `fast` and one more `full` run on a later commit, without Azure. That costs about 3 to 4 hours of waiting (estimate of 2026-12-31 from the a05-verdict approval request), and the report then says that the runs measured a later verifier.
   - **The other choice: hold.** No pull request that changes a mutation input merges before A06, as you decided for A05. It would hold pull request 3 of #1161, which you have already approved.

## 11. Deferred work

| Item | On the verdict path? | Why deferral is permitted | Responsible step and stage | Bound and exhaustion action | Completion evidence | Gate it blocks |
|---|---|---|---|---|---|---|
| P1: the `full` mutation run 53168295059 ends, and `prove` runs on it. No Azure. The P1 pair is this run and the `fast` run of 1.5, unless the next row replaces both | Yes | It is already running on `main` | The control session of #1061 | This one run; failed jobs re-run at most four times, for lost shards only. When it fails, is incomplete, or `prove` is not `equivalent`: no publication, open a fix issue and hand off to Hari | A `## Control action` on #1103 with the run, commit, completeness values, summary artifact and hash, and the `prove` output | The pull request (R9) |
| P1, replacement pair: one `fast` and one `full` run of `verifier-c5-mutation.yml`, both on one later `main` commit, then `prove`. No Azure. Only WHEN R9 finds the inputs unequal (Q3) | Yes, in that case | It is needed only when other work merges first | The control session of #1061, after the change has merged | One pair; failed jobs re-run at most four times in each run, for lost shards only. When a run fails or is incomplete, `prove` is not `equivalent`, or the inputs change once more before the pull request is ready: no publication, and hand off to Hari | The same record as for P1, for both runs, with the input files that differ from the run head | The pull request (R9) |
| The cause of the C0 archive gaps, and an index without clients that is never complete | No (Q1) | It changes `src/Parchwell.Kafka/`, outside a verdict pull request. It has now recurred in A05 and A06 | The control session of #1061 brings it to Hari as an issue proposal, unless the one that the a05-verdict plan deferred exists | None | An issue, or his decision not to open one | None |
| Why the public path stopped answering in the earlier run | No | The A06 question does not need it (steady plan, section 8b) | Nobody | None | - | None |

The implementer may build everything except the P1 values before P1 is recorded. When all else is done and P1 is missing, it pushes to `claude/1103-a06-verdict-wip` and hands off to the next session. The pull request opens before the artifacts expire on 2027-04-01.

## 12. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it would need to change a contract, a requirement or the scope; when R1 to R7 fails; when R9 stops it, or a mutation summary or `prove` result fails R9; when a pinned source of section 9 does not say what this plan quotes; or when `main` has changed `scenarios/A06/`, the A06 row of README.md or the FM-07 detection line of docs/blueprint.md since the base commit, or holds a `results/A06/`.

## 13. Plan-check answers

(a) None. Two configurations, ten repeats, pinned inputs and fixed self-test cases. P1 and its replacement pair have the caps of section 11. The cold review is capped by docs/agents/pull-requests.md rule 8.

(b) Stricter: R2, R4 and R5 fail on any other outcome, because the pinned text assumes this one. Broader than parent plan 3.7: the judge completions, the archive gap causes and the error totals are added; all are recorded only. The blueprint line is parent plan section 8, row 3. Narrower: no pod log for the four client Jobs, and no complete archive (Q1). The report names the earlier run and its outcome, beside the steady plan's "final run only" (Q2). Broader: one replacement pair of mutation runs, and the window between ready and merge (Q3). No qualifier of `expected.yaml` `limits` is dropped (3.3).

(c) The run's artifacts and logs were read and hashed (1.1). The index layout was checked against the code that writes it and against two recorded hashes (1.3). Only P1 is pending, and R9 checks it.

(d) Routes, at the base commit. #1179 had the same six kinds of files and the same label, and merged on 2027-01-01 with all 19 check runs green. Of the scripts that judge a pull request, `gate-route.py`, `factory-queue.py` and the new `workflow-gate.py` changed after it.
- `.NET verification` (`.github/workflows/dotnet-verification.yml`): the JSON and Python files make every test run (`scripts/docs-skip-gate.py` lines 136 to 138 and 164). No mutation input changes (A3).
- Gate G6 passes with `no admitted gated paths changed` (`scripts/plan-scope-gate.py` lines 1118 to 1121), and gate G7 with `no workflow files changed` (`scripts/workflow-gate.py` line 1235).
- `Lifecycle verification` (the same workflow) tests `infra/`, `charts/` and `scripts/`, which do not change. `Codex review gate` (`scripts/codex-review-gate.py`) reads the review state, not paths.
- Merge: `results/`, README.md and every `verdict` pull request are class H1, and docs/blueprint.md is class H2 (docs/agents/factory-merge-autonomy.md, class table). Hari merges.
- Mutation acceptance: the `fast` run meets docs/agents/factory-scenarios.md "Evidence pack" today (1.5). The full-suite check does not until P1. A later change of a mutation input needs a later passing run by the same section; R9 and Q3 cover that.
- The evidence-pack rule on pod logs and the archive rule (docs/adr/ADR-020.md line 30; docs/operations/archive-smoke.md line 137) hold this publication until Q1 is answered.

(e) R1: downloaded bytes against constants of this plan, and of P1 for the `full` summary. R2: run files against constants of this plan, and the candidate hash of one file against another file. R3: run files against rules fixed from `expected.yaml`, whose hash R1 checks; the port and address classes are constants. R4: the judge's assessment against the generator's own. R5: constants of this plan. R6: the manifest's hashes, whose own hash is a constant of this plan, against bytes rebuilt from the candidate. R7: constants against the base commit. R9: `git` objects at the commit of the P1 pair and `main`, and summaries against constants. No check takes its rule or expected value from the data it judges.

(f) `none`: no rule text moves.

## 14. Size estimate

Estimate, dated 2027-01-01, from the merged A05 pack (1273 generator lines, 96 receipt lines, 5564 added lines in all): about 1300 generator lines, 4500 JSON lines, 230 report lines, 90 receipt lines and 2 changed lines in existing files, in 6 files.

## Reading list

```reading-list
base 4b2feb20a6da017abf69dffc47127057baf8a3bd
change results/A06/2027-01-01.json
change results/A06/2027-01-01.md
change README.md
change docs/blueprint.md
change docs/operations/evidence/issue-1103-a06-verdict/make_results.py
change docs/operations/evidence/issue-1103-a06-verdict/receipt.md
section README.md lines 17-18
section docs/blueprint.md lines 341-347
section docs/blueprint.md line 628
section AGENTS.md heading Verdict integrity
section scenarios/A06/expected.yaml lines 1-90
section scenarios/A06/scenario.yaml lines 1-56
section docs/adr/ADR-020.md line 30
section docs/operations/archive-smoke.md line 137
section docs/operations/single-action-contract.md lines 119-149
section docs/operations/single-action-contract.md lines 364-372
section docs/operations/verifier-mutation.md heading Full-suite check before publication
section docs/agents/factory-scenarios.md heading Evidence pack
section docs/agents/factory-control.md heading Plan approval
section docs/agents/factory-merge-autonomy.md lines 62-75
section docs/agents/pull-requests.md heading Rules
section docs/operations/evidence/issue-1103-a05-verdict/make_results.py symbol build_index
section docs/operations/evidence/issue-1103-a05-verdict/receipt.md lines 1-96
section results/A05/2026-12-31.md lines 1-20
section results/A05/2026-12-31.json lines 1-40
section results/B10/2026-11-15.md line 36
section infra/scripts/phase/archive.py lines 2430-2434
section infra/scripts/phase/archive_pack.py symbol verify_pack
section infra/cluster/aks.tf lines 33-52
section src/Parchwell.Kafka/Statistics/KafkaNativeMonitoringCapture.cs lines 325-351
section src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs lines 101-101
section src/Parchwell.Verifier/VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs lines 430-483
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py symbol input_maps
section tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json lines 1-10
section tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json lines 233-240
section scripts/docs-skip-gate.py symbol is_allowlisted_doc
section scripts/docs-skip-gate.py line 164
section scripts/plan-scope-gate.py lines 1116-1122
section scripts/workflow-gate.py lines 1230-1237
section scripts/codex-review-gate.py lines 1-20
section scripts/gate-route.py lines 1-30
section scripts/factory-queue.py lines 1-30
section scripts/decision-log.py lines 1-20
section .github/workflows/dotnet-verification.yml lines 1-46
section .github/workflows/dotnet-verification.yml lines 280-300
section .github/workflows/scenario.yml lines 1-40
section .github/pull_request_template.md lines 1-18
```

Read outside the block, because it is not on `main`: the parent plan (sections 3.3, 3.6, 3.7 and 8), the totals plan (section 3.4) and the steady plan (sections 3.4, 8 and 8b).
