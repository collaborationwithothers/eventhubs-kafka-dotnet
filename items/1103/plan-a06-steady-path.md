Revision: 2

Changes since revision 1 (`b7f6aeb393794dd495ca01972109eec6c81834d3`), for its [plan check](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1103#issuecomment-8277314114):
- Finding 1: two pull requests. The expected outcome goes first and alone, labelled `verdict`, as #768 did. Without that, a required check could block the merge.
- Finding 2: the rate text says "not up to 20 times a second", so the SHA-256 of 3.3 changed.
- Finding 3: gate point 5 also needs at least 240 refusals in each repeat.
- Finding 4: one comment line of `probe_v2.py` joins the scope.
- P2-1, the old reason for the order, and the reading list are applied.

Findings 1 to 3 change the scope, a scientific text and a gate, so this revision gets a new check.

# Plan: keep the A06 network path working for all five repeats

The A06 batch run ended as "untestable", because our refused client wore out the public path before we checked it. This plan checks the connection first, and makes the client retry about once a second instead of up to 20 times a second. Two pull requests do that. One new Azure run then gives the evidence for the A06 verdict.

**Read this first.**
- **Moving the check alone is not enough.** It would give `confirmed`, but repeats 2 to 5 would again mostly meet a dead path, and their errors would not show a refusal.
- **A pause between repeats is not a supported fix.** In the last run the path stayed bad through about 15 minutes in which the client tried only about once every 30 s.
- **One Kafka client setting changes, for A06 only, in both configurations:** `reconnect.backoff.ms` is 2000 instead of the default 100.
- **No hypothesis, verdict rule or precedence changes.** `scenarios/A06/expected.yaml` changes in its limits and sources only.
- **The run must wait its turn.** The budget gate would otherwise take one of the two runs planned for D01 and D03 (section 8).

Base commit: `main` at `087f22e96771950b065836af81f130c609bbd505`. Every repository citation is read at that commit. Plan branch: `claude/1103-plan`.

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

A05 is published, so criteria 3 and 4 are done. This plan serves A06: criterion 1 by C0 in the same run, 2 by the client report (unchanged), 5 by 3.2 and the gate of section 8, 8 by section 5, 9 by section 8, and 10 by Q1. Criteria 6 and 7 bind the verdict plan.

Goal. After both pull requests merge and the run ends, the evidence for the A06 verdict exists, or the reason why it does not is recorded.

Authority, in creation order (`python3 scripts/decision-log.py --issue 1103 --issue 1099`, 2027-01-01, exit 0):
- The issue body.
- [Approval 8234385584](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1103#issuecomment-8234385584): the [a05-a06 plan](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1103#issuecomment-8232994298) and both expected outcomes. This plan changes the A06 one.
- [Approval 8253059294](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1103#issuecomment-8253059294): the [a06-error-totals plan](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1103#issuecomment-8250995655). Its one A06 run is used: "If it fails, there is no second dispatch, and the control session hands off to Hari." Its code is on `main` and stays.
- AGENTS.md GOVERNANCE "Verdict integrity": "Investigate inconclusive reruns. Hari may approve scenario changes for a clear answer; published results show the final run only. This does not permit changing expectations to pass."

Evidence, not authority: [request 8265551840](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1103#issuecomment-8265551840) and [control action 8276994623](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1103#issuecomment-8276994623). Hari has not chosen an option of that request. Publishing `untestable` or stopping A06 stays open to him. Approval of this plan chooses option 1.

Approval route. Reserved to Hari (docs/agents/factory-control.md "Plan approval", items 2, 4 and 9). The approval needs his thumbs-up, because it authorizes a run that uses `parchwell-scenarios`.

### What the last run shows

Run [53027935513](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/53027935513), 2026-12-31, commit `6dbb2e043c4d4ee3c0ff0279a7c0a3ba0cf8f809`; artifact 18358907759, SHA-256 `1d6a2e77cb76ff5df1ca660921b96fa620dfb188895b7ed6c13c23c1c9dea710`; file `client-report.json` of the C1 `action` Job; computed by script.

| Repeat of C1 | Answers "rejected by firewall checks" (code 29) | Last one, ms | Send ended, ms |
|---|---|---|---|
| 1 | 4641, a mean of 68.3 ms apart | 317423 | 300241 |
| 2 | 27 | 181293 | 300113 |
| 3 | 0 | none | 300106 |
| 4 | 1 | 121138 | 300113 |
| 5 | 0 | none | 300109 |

- In repeats 3 to 5 every other attempt ended as "Connection setup timed out in state CONNECT", about 30 s each. The connection check then ran and timed out.
- In the smoke [52926437930](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/52926437930), each repeat stopped after its 33rd error, within 2.7 s. The check after it connected in 4 ms (artifact 18319022057).
- **Inference.** The large number of connections wore out the path. Both records fit that.
- **Not known: where.** It can be the outbound (SNAT) ports of our node, or a limit on the Azure side. Ports alone fit badly: repeat 1 made 4641 connections without running dry, and repeats 3 to 5 did not recover. The fix below does not depend on the answer.

## 1a. Plan template

```
Item: A06 Private DNS resolves the public address with public access disabled
Hypothesis: H_tcp_open and H_kafka_refused, as scenarios/A06/expected.yaml holds them, unchanged
Decision rules: scenarios/A06/expected.yaml, unchanged
Configurations: C0 control, normal resolution; C1 the namespace name mapped to its public address in the action pod. Both set reconnect.backoff.ms to 2000
Fault injected: C1 only, the existing host alias in the action Job's pod
Measures: unchanged
Repeats: 5 per configuration, no replacement
Repeat timeline: section 8
Harness changes needed: 3.1 and 3.2
Enforced checks: 3.1, points 1 and 2
Expected outcome file: scenarios/A06/expected.yaml (3.3, approved with this plan)
```

The run budget is a `Dispatch extra budget:` line in the approval (section 8).

## 2. Scope

Two pull requests, in this order. Each is green on its own, and no A06 run starts between them.

**Pull request 1, `a06-expected`, labelled `verdict`.** The label goes on when it is opened. AGENTS.md "Code Review Rules" makes any edit of an existing `expected.yaml` a P0 outside a pull request with that label. Precedent: [#768](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/768). It proposes no verdict. Its description says so, links this plan and its approval, and says that the hypotheses and verdict rules keep every word. Files allowed to change:
- `scenarios/A06/expected.yaml`, as 3.3 gives it.
- `tests/Parchwell.Scenarios.Tests/ProbeV2DefinitionTests.cs`: the SHA-256 of the A06 row, and the comment above it, which names where the text was approved.

**Pull request 2, `a06-steady-path`,** after the first has merged. The declaration, the client and the judge change together, because the judge refuses a client whose settings it does not expect. Files allowed to change:
- `scenarios/A06/scenario.yaml`.
- `src/Parchwell.Scenarios/Contracts/ScenarioContracts.cs`, `src/Parchwell.Scenarios/Loading/ProbeV2DefinitionReader.cs`.
- `src/Parchwell.LoadGen/SingleActionV2/ProbeV2Worker.cs`, `src/Parchwell.LoadGen/SingleActionV2/ProbeV2ConnectionCheck.cs` (comments only).
- `src/Parchwell.Verifier/VerifyRun/SingleAction/ProbeV2Matrix.cs`, `src/Parchwell.Verifier/VerifyRun/SingleAction/ProbeV2Handler.cs`.
- `tests/Parchwell.Scenarios.Tests/ProbeV2DefinitionTests.cs`, `tests/Parchwell.LoadGen.Tests/SingleActionV2/ProbeV2ConnectionCheckTests.cs`, `tests/Parchwell.LoadGen.Tests/SingleActionV2/ProbeV2LifecycleTests.cs`, `tests/Parchwell.Verifier.Tests/SingleAction/ProbeV2HandlerTests.cs`, `tests/Parchwell.Verifier.Tests/SingleAction/ProbeV2ConnectionJudgementTests.cs`.
- `docs/operations/scenario-contract.md`, `docs/operations/single-action-contract.md`.
- `infra/scripts/phase/probe_v2.py`: the comment on line 59 only.
- `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`, by `renew` only.

Paths that neither may change: everything under `.github/`, `charts/`, `results/`, `docs/adr/` and `src/Parchwell.Kafka/`; everything under `infra/` except that one comment; `docs/blueprint.md`; every other folder under `scenarios/`; both limits files (`docs/operations/probe-v2-runtime-limits.json`, `docs/operations/probe-v2-batch-3-limits.json`); and the mutation targets `SingleActionRepeatJudgement.cs` and `SingleActionConfigurationJudgement.cs`.

Size: 2 files and about 10 changed lines in the first, 16 files and 180 to 320 changed lines in the second (estimate of 2027-01-01, from a trial that changed 95 lines in 10 files without the new tests and documents).

**Order with other open work.** Neither #1104 nor #1161 is a predecessor.
- The [d01-d03-batch plan](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1104#issuecomment-8264160256) also changes `ProbeV2Worker.cs`, `ProbeV2DefinitionTests.cs`, `probe_v2.py` and both contract documents. The [evidence-limits plan](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1161#issuecomment-8259679970) also changes `ProbeV2Handler.cs`, `ProbeV2HandlerTests.cs`, `ProbeV2LifecycleTests.cs`, `probe_v2.py`, `single-action-contract.md` and the qualification file.
- Preferred merge order: the two pull requests of #1104, then the two of this plan, then pull requests 2 and 3 of #1161. None waits for another that is not ready. Whichever merges later takes `main` in, runs its acceptance commands again and, where it changes a mutation input, runs `renew` again.

## 3. External contracts

### 3.1 The setting and its declaration

1. **Declaration.** In `scenarios/A06/scenario.yaml`, the rows C0 and C1 of `probe_v2.configurations` each get one more key, `reconnect_backoff_ms: 2000`, after `network_path`. The top-level `configurations` stay `C0: {}` and `C1: {}`. The loader requires the key on both A06 rows, with exactly that plain integer, and refuses it on every row of every other item. Each refusal is the existing `probe_v2_literal`.
2. **Judge.** For the `action` stage of A06, in C0 and C1, the judge expects the resolved settings plus `reconnect.backoff.ms` = `2000`. The value is a constant of the judge, not read from the capture or the scenario file. Any other value, or a missing one, is the existing reason `v2_configuration`, which makes the repeat invalid. For every other stage and item, the expected settings are what they are today.
3. **Client.** The `action` stage of A06 gives its five Kafka clients `reconnect.backoff.ms` = `2000`. It is in the recorded `settings` of each repeat. The `read` stage and every other item keep their settings.

The value is not a scenario override. `ScenarioResolver` can only replace a key that the baseline emits or lists as omitted (docs/operations/scenario-contract.md "Composition and output"), and `reconnect.backoff.ms` is neither. Adding it to the baseline would change the recorded settings of every scenario. `bootstrap_port` already sets the same pattern: a row declares it, the client applies it, and the judge has its own constant.

**Why 2000.** While no broker is up, librdkafka asks for a new connection at an interval of half of `reconnect.backoff.ms`, and never more than 1000 ms (S1). So 2000 gives the longest interval that this setting can give. It must not be above `reconnect.backoff.max.ms`, which is 10000 by default (S1, S2).

### 3.2 The order of the connection check

For A06, the `action` stage resolves the host and tries the addresses after the registration line and before the first Kafka client is built. For A05 it stays after the fifth repeat. The record, its line, its place between the registration and capture lines, its limits and its reader do not change. A check that fails or writes no line changes no repeat, as today; the transfer then refuses the stage with `v2_connection_record`, as today.

The check ran last "so that the check cannot act on a measured first connection" (`ProbeV2Worker.cs` line 42). For A06 that protection is given up: the first repeat of C0 and of C1 now follows one name lookup and one TCP connection from the same pod, which sends no byte and is closed. Both configurations have it, so they stay comparable. In the smoke and the last run the first repeat had nothing before it, and it was refused like the later ones that reached the service.

### 3.3 The expected outcome

`scenarios/A06/expected.yaml` changes in exactly these places. Every other byte stays.

Under `limits`, this line:

```text
- The connection record shows one resolution and one TCP attempt for each address, after the five repeats, from the same process as the Kafka clients.
```

becomes these two lines:

```text
- The connection record shows one resolution and one TCP attempt for each address, before the first repeat, from the same process as the Kafka clients.
- In C0 and C1 the producer sets reconnect.backoff.ms to 2000. The librdkafka default is 100. A refused client then tries to connect about once a second, not up to 20 times a second. The number of errors therefore does not describe a client with the default.
```

At the end of `sources`, which is the end of the file, these lines are added:

```text
- url: https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_conf.c
  version: v2.16.0
  read_date: '2027-01-01'
```

SHA-256 of the file: `f539fa55e4d35d055e9b8f7dbba8edea109fe6dcf08bf4dd75fe28a89a104e09` after the change, `4540c2520af0e07e17ca6cdc08d67984bc2eee65c737a5fa273476085e79b749` before it.

### 3.4 What the A06 result will say

The verdict plan adds to what the a06-error-totals plan, section 3.4, already requires: the setting, its default and why it was changed; that the connection check came first; and that the number of errors does not describe a client with the default setting. It shows the final run only.

## 4. Requirements

S-6 belongs to pull request 1, and every other requirement to pull request 2.

- **S-1.** WHEN the loader reads A06 THEN both rows carry `reconnect_backoff_ms` 2000 (3.1, point 1). WHEN the key is missing, has another value or is quoted, or another item has it, THEN loading fails with `probe_v2_literal`.
- **S-2.** WHEN an A06 `action` stage builds a client THEN its settings hold `reconnect.backoff.ms` `2000`. WHEN any other stage or item builds one THEN the key is absent.
- **S-3.** WHEN an A06 `action` stage runs THEN the connection check ends before the first client is built. WHEN an A05 `action` stage runs THEN it starts after the fifth repeat.
- **S-4.** WHEN the A06 check throws or cannot write its line THEN all five repeats still run, and the exit code is what it is today.
- **S-5.** WHEN the judge reads an A06 `action` repeat THEN it applies 3.1, point 2.
- **S-6.** WHEN `expected.yaml` is read THEN its SHA-256 is that of 3.3.
- **S-7.** The documents state the change once each. `scenario-contract.md`, the A05 and A06 paragraphs after line 115: A06 rows have `reconnect_backoff_ms`, and why. `single-action-contract.md` "Connection record and namespace state": the check starts before the first repeat for A06 and after the five repeats for A05. The comments in `ProbeV2Worker.cs` line 42, `ProbeV2ConnectionCheck.cs` lines 20 and 21, and `probe_v2.py` line 59 are corrected, so that each is true for both items.

**Standing fixture rule.** When an existing test's fixture is rejected by a new check, the implementer does exactly one of:
- (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises;
- (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce.

This never permits removing a case, loosening an assertion or changing a check. The implementation notes list each change with the check that forces it. The cold review and Codex review check each one. Model: [#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567), point 2. Known cases, from the trial: the fixture of `ProbeV2HandlerTests` needs the setting on A06 `action` rows (three tests fail without it), and `ProbeV2DefinitionTests` needs the new row value and the new SHA-256 (two cases).

## 5. Invariants and safety rules

- No agent session holds Azure credentials or dispatches a workflow, except the control session's dispatches of section 8.
- Public access stays off. No DNS record, private endpoint, Terraform file, workflow or chart changes, and no run script changes what it does. The alias stays in one pod's own specification.
- No hypothesis, `holds_when`, `contradicted_when`, `verdict` or `precedence` text changes.
- C0 and C1 have the same Kafka settings, so the network path stays the only difference between them.
- No other item's client, capture or judgement changes. A05 is published and keeps its order.

## 6. Test map

| Req. | Test (file) | Inputs | Expected | Must reject |
|---|---|---|---|---|
| S-1 | `Given_ProbeFile_When_LoadingAndResolving_Then_PreservesExactRowsAndBaselineDeltas` (`ProbeV2DefinitionTests`), changed | A06 and the other items | A06 C0 and C1 have 2000; every other row has null; the resolved Kafka settings equal the baseline | the value put in as an override |
| S-1 | `Given_ReconnectBackoff_When_Changed_Then_RejectsLiteral` (same) | A06 C0 and A06 C1, each: `1999`, `2001`, `'2000'`, key removed. A05 C0 and B08 C0: key added with 2000 | `probe_v2_literal` each time | a check of C1 only; a key that any item may carry |
| S-6 | `Given_NetworkItem_When_ExpectedFileIsRead_Then_BytesMatchTheApprovedText` (same), A06 row | the file | the new SHA-256 of 3.3 | any other edit of the text |
| S-2 | `Given_Stage_When_Captured_Then_OnlyA06ActionSetsReconnectBackoff` (`ProbeV2LifecycleTests`) | full worker runs of A06 C0 and C1 `action`, A06 C1 `read`, A05 C1 `action`, B08 C0 `action` | the settings given to all five clients and the recorded `settings` hold `"2000"` for the first two; the key is absent in both for the others | a setting that is recorded but not given to the client; one on C1 only; one on `read` |
| S-3 | `Given_NetworkItem_When_WorkerRuns_Then_TheCheckHasItsPlace` (`ProbeV2ConnectionCheckTests`) | A06 C0, A06 C1 and A05 C1; the connector records how many clients were built before it was called | 0, 0 and 5; one connection line, between the registration and capture lines | the old order for A06; the new order for A05; a check at both places |
| S-4 | `Given_FailingCheck_When_A06Runs_Then_TheRepeatsStillRun` (same) | A06 C1; a clock that throws inside the check, so that the check itself fails | five `required` repeats, exit code 0, no connection line, one log line that starts `probe_v2_connection_check_failed:` | an exception that ends the stage before the first repeat |
| S-5 | `Given_ReconnectBackoff_When_Judged_Then_OnlyTheDeclaredValueIsAccepted` (`ProbeV2HandlerTests`) | A06 C0 and C1 `action` with `2000`, `100` and no key in repeat 3; A06 C1 `read` and A05 C1 `action` with the key added in repeat 3 | no `v2_configuration` for `2000`; `v2_configuration` and `invalid` for repeat 3 in every other case | a judge that takes the value from the capture |
| S-5 | the matrix test at line 222 (`ProbeV2ConnectionJudgementTests`), extended | every stage of A05 and A06 | 2000 for A06 `action`, null for the rest | a value left on `read` |
| S-7 | none; A-4, the cold review and Codex review | both documents | 3.1 and 3.2 | - |

The S-4 test may use another injected failure that leaves `CheckAsync` by an exception. The expected values stay.

## 7. Acceptance commands

Run on Linux from the repository root with full git history. A-1, A-4 and A-5 apply to both pull requests, A-2 to the first and A-3 to the second.

- **A-1**: `./scripts/verify-dotnet.sh`. Evidence: exit 0. The hosted `.NET verification` check is the gate for it.
- **A-2**: `sha256sum scenarios/A06/expected.yaml`. Evidence: the value of 3.3.
- **A-3**: `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py renew --head <head> --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json --basis <text>`, a commit, then `check` with `--base <merge base> --head <head>` and the same file. Evidence: `status` is `qualified`.
- **A-4**: `npm run check:docs`. Evidence: each warning is fixed or explained.
- **A-5**: `git diff --name-only <merge base> <head>`. Evidence: only files of section 2.

**Tried on `bfb0d1253b45b282a15cc41f6450710ab98854a3`, 2027-01-01,** in a scratch clone with a trial of 3.1 to 3.3. The base commit differs from it only in documents (#1178), none of which this plan changes:
- All 924 tests of `Parchwell.Scenarios.Tests` pass, and all 2110 `SingleAction` tests of `Parchwell.Verifier.Tests`, after the fixture changes named in section 4. All 435 `SingleActionV2` tests of `Parchwell.LoadGen.Tests` pass.
- A-2 gives the value of 3.3. Pull request 1 alone was tried with that exact text: all 924 tests of `Parchwell.Scenarios.Tests` pass. The trial of both together had an earlier wording of one line of `expected.yaml`, with its own SHA-256. A-3: `renew` accepted six files, and `check` gave `qualified`. It needs full history; in a shallow clone it reports `missing_measurement`.
- A-1 was run only in the parts above. A-4 and A-5 were traced. The new tests were traced against their wrong implementations, not written.
- **The setting, with a real client.** librdkafka 2.16.0 (Python package `confluent-kafka` 2.16.0) against a local server that answers SaslAuthenticate with code 29 and closes:

| `reconnect.backoff.ms` | Connections | Mean gap, ms | Send ended |
|---|---|---|---|
| not set | 291 in 15 s | 51.8 | -192 at its 10 s limit |
| 1000 | 30 in 15 s | 501.8 | -192 at its 10 s limit |
| 2000 | 31 in 30 s | 1000.7 | -192 at its 20 s limit |
| 10000 | 31 in 30 s | 1000.8 | -192 at its 20 s limit |

The first row agrees with the smoke (51.3 to 68.8 ms). The trial used PLAIN without TLS and short message timeouts, so it shows the retry interval and nothing about Azure.

## 8. The runs

Each is on `main`, dispatched by the control session and recorded in a `## Control action` with its link.

| | Run | When | Cap | Exhaustion action |
|---|---|---|---|---|
| 1 | `verifier-c5-mutation.yml`, `suite: fast`. No Azure | After pull request 2 merges, because it changes mutation inputs | 1; failed jobs re-run at most four times, for lost shards only | open a fix issue and hand off to Hari; no publication |
| 2 | `scenario.yml`: `issue_number` `1103`, `scenario` `probe-batch-3`, `run_kind` `batch`, `items` `A06`, and the three boolean inputs `capture_authentication_metadata`, `test_handler_refresh_path` and `test_native_authentication` `false`, which is their default. Uses `parchwell-scenarios` | After both merges, after run 1 has passed, after the reading of the diff, and after the last D01/D03 batch run (below) | 1 | no second dispatch; hand off to Hari with the evidence |

A passing run of the same workflow and suite on a later `main` commit serves as run 1 when it covers this change.

**Reading of the diff, before run 2.** The control session reads `git diff 6dbb2e043c4d4ee3c0ff0279a7c0a3ba0cf8f809 <commit of run 2>` over `src`, `infra`, `charts`, `scenarios`, `.github/workflows/scenario.yml` and the two limits files. That is the commit of the last A06 run, which passed gate points 1 to 3 below. For each changed file on the A06 route it records why the change cannot give a wrong result. When it cannot say that for a file, run 2 does not start, and it hands off to Hari. These paths are the experiment inputs and dependencies for docs/agents/factory-control.md "Scenario workflow dispatch", "Separate smoke and science". A change outside them needs no reading, and no merge is held for this run.

**Rehearsal.** None. `scenario-registry.json` has `rehearsal` false for A06, so `qualify` only checks authority and budget. A failed or refused run is never re-run: any retry is a fresh dispatch that Hari has approved.

**Budget.** The approval carries this line on its own, outside a code block and without the backticks: `Dispatch extra budget: workflow=scenario.yml scenario=probe-batch-3 run_kind=batch runs=1`.

The gate counts runs by workflow, scenario and run kind, whatever their issue or items, from the earliest grant of the issue that dispatches (`scripts/dispatch-budget-gate.py`, `read_grants` and `staged_consumption`).
- **Why A06 waits for D01 and D03.** [Approval 8276970858](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1104#issuecomment-8276970858) allows two such runs on #1104, counted from 2027-01-01T08:27:34Z. An A06 run before them would use up one. So run 2 starts only after the control session has recorded on #1104 that no further D01/D03 batch run is to come under that approval.
- **What the gate will then see on #1103.** Four runs allowed: three from earlier decisions, one of which was withdrawn and never used, and this one. Used: two (52947705609 and 53027935513), plus the D01/D03 runs. With one D01/D03 run, run 2 passes. With two, the gate refuses with `budget_exhausted` before any Azure access, and the control session asks Hari for one more budget line.
- **If D01 and D03 stall,** the control session may ask Hari to let A06 go first. That needs a compensating budget line on #1104, with his thumbs-up.
- The cap of 1 holds even where the gate would admit more. The control session enforces it.

**Gate between run 2 and a verdict plan.** The control session reads the artifacts. When a point fails, no verdict plan starts, and the handoff to Hari names the point.
1. Both A06 candidates are accepted, and all ten repeats are `complete_valid`.
2. No candidate has `security_finding` true, and no A06 C1 repeat has `result` `success` in `client-report.json`. The control session tells Hari at once when either fails, and also when the C1 report or candidate is missing.
3. `public-address.json` has `status` `resolved`.
4. When a C1 repeat has an entry with code 29 whose text contains "SASL authentication error", the connection record has a `connected` attempt. That answer arrives over an open connection, so otherwise the two disagree.
5. **New: the path worked for most of every repeat, and near its end.** In `client_error_totals` of each of the five C1 repeats, take the entries with code 29 whose text contains "SASL authentication error". Their `count` values add up to at least 240, and the latest `last_elapsed_ms` is at least 270000.
   - **240:** at one attempt a second, a repeat makes about 320 attempts in its 300 s send and the 20 s after it (estimate of 2027-01-01). So at least three quarters of them were answered.
   - **270000:** the send ends at about 300000 ms, and an attempt that gets no answer takes 30000 ms.
   - **Assumption:** librdkafka holds back no identical errors here. Its source can do that for 30 s (`rdkafka_broker.c` lines 633 to 672). The trial of section 7 raised 31 such errors for 31 connections at this setting, and the last run shows none held back. If it did, the count would be too low, and the gate would stop good evidence, not pass bad evidence.
   - In the last run only repeat 1 would pass. Repeat 4, with one answer, would fail on the count alone.

**Repeat timeline** (bounds from `docs/operations/probe-v2-runtime-limits.json` and `ProbeV2Stage.cs`; only the place of the check is new).

| Phase of the `action` Job | C0 | C1 |
|---|---|---|
| Connection check, before repeat 1 | at most 50 s; 5 ms in the last run | at most 50 s |
| Client start to the terminal outcome | 132 to 1134 ms in the last run; at most 330 s | 300106 to 300241 ms in the last run; at most 330 s |
| Statistics after the terminal outcome | 20 s | 20 s |
| Client cleanup | at most 10 s | at most 10 s |
| Repeat, at most | 360 s | 360 s |

Five repeats take at most 1800 s and the check at most 50 s, inside the 1920 s process limit. Each repeat has its own clock, so the check takes nothing from a repeat's window. The judge needs a terminal result inside the 330 s window and one statistics report after it (`SingleActionRepeatJudgement.cs`, `JudgeV2Slot`). There is no kill or restart.

**Time and cost.** The `batch` job of the last run took 51.1 minutes, which is about GBP 1.33 at the GBP 1.56 an hour of docs/blueprint.md section 8, itself an estimate. With its wait before that job and the stop job, it was 72.8 minutes, or about GBP 1.89. Run 2 should take the same (estimate of 2027-01-01), without log ingestion and private endpoints.

### 8.1 Limits on recorded evidence

The fault is a refused client in C1. The rate that matters is one connection attempt, with one error and one log line, about each second: about 320 in a repeat of at most 350 s (estimate of 2027-01-01, from the 1000.7 ms gap of section 7). All sources are at the base commit.

| Limit | Trigger | Effect and why the evidence survives |
|---|---|---|
| Errors kept in full | the 33rd error of a repeat | It is only counted. `Given_ThousandsOfErrors_When_Counted_Then_TheRepeatReachesItsTerminalResult` and `Given_ErrorsAroundTheLimit_When_Counted_Then_RowsStopAndTheSumGoesOn` on `main` show that the repeat goes on |
| Distinct texts | a 17th text in a repeat | The repeat stops and is incomplete. Measured: at most 2 in each repeat of the last run, at up to 4641 errors |
| Client log | 16384 bytes for each repeat | Further lines are dropped and `log_capped` is true (`ProbeV2Capture.cs` lines 186 to 198). The judge reads no log line. Repeat 1 of the last run passed it and stayed valid |
| Container log | 4194304 bytes for the Job | The transfer fails above it. Five capped logs, one capture of at most 2097152 bytes and the small lines stay below it |
| Capture | 2097152 bytes | At most 160 error rows and 80 totals entries. The last run, with the same limits and more errors, passed |
| Connection record | 65536 bytes | At most four attempts |

The setting lowers the load on each of these. None is new.

## 8a. Deployment assumptions

- **R1. The public path lasts through five repeats at one connection a second.**
  - Read: run 53027935513 answered 4641 connections in one repeat before the path failed. The five planned repeats make about 1600 in all (estimate of 2027-01-01), 0.35 times that number, at about a fifteenth of the rate.
  - Read: Azure Load Balancer gives an instance 1,024 ports by default in a pool of 1 to 50, and "retries without decay and back-off logic cause exhaustion to occur or persist" (S3, S4). Neither page gives a time for the release after a close. At one a second, a port would have to stay taken for about 1000 s before the ports run out.
  - Not known: the limit itself, or where it is. No record of this repository shows outbound port use.
  - If it is wrong: gate point 5 stops the evidence before a verdict plan. The connection record is then still sound, because it was taken first.
  - Evidence would come from run 2, on fresh connections, under the load of the retries.
- **R2. The service refuses in the same way at the slower rate.** The smoke and the last run show the refusal from the first connection on, so it does not depend on the rate. If it is wrong, gate point 2 or 5 shows it. Evidence would come from run 2, as for R1.

Settled by run 53027935513, so no longer assumed: a refused client ends its send inside 330 s, and it reports no more than 16 texts.

## 8b. Deferred work

| Item | On the verdict path | Why it may wait | Who and when | Done when |
|---|---|---|---|---|
| Runs 1 and 2 | Yes | They are allowed only on `main` after the merge | The control session | Section 8 |
| `suite: full` mutation run | Yes | docs/operations/verifier-mutation.md "Full-suite check before publication" ties it to the publication's commit | The control session, before the A06 verdict pull request publishes | `prove` reports `equivalent` |
| The A06 verdict pull request | Yes | Its content is the evidence of run 2 | A planning session after the gate of section 8. It applies 3.4 and compares with FM-07. It opens before the artifacts expire, 90 days after run 2 | Hari merges it |
| Why the path wore out | No | The A06 question does not need it, and no record shows it | Nobody, unless gate point 5 fails; then it is part of the handoff to Hari | - |

## 8c. Plan-check questions

(a) **Effort that scales.** The number of errors in a repeat. It is bounded by 32 rows, 16 entries and a count. Repeats, configurations and runs are fixed.

(b) **Stricter or broader than the authority.**
- Broader: a second A06 batch run. Approval 8253059294 allowed one, and hands the next step to Hari (Q2).
- Broader: a client setting differs from the default. The a06-error-totals plan said: "The retry rate is part of what A06 observes, so the harness does not slow it." This plan reverses that for A06, because the rate destroyed the path the item is about (Q1).
- Different: for A06 the check no longer runs last (3.2).
- Stricter: gate point 5. It can stop evidence that the judge calls `confirmed`. It changes no verdict.
- No acceptance criterion loses a condition.

(c) **Tests that depend on something not on `main` or in the pull request.** None. The error text in gate point 5 is from the recorded output of both runs.

(d) **Routes.** At the base commit:

| Route | Evidence that it accepts the change |
|---|---|
| Scenario loader | `ProbeV2DefinitionReader.cs` refuses an unknown row key today. S-1 changes it |
| Judge settings | `SingleActionRepeatJudgement.cs` lines 168 and 169 compare the recorded settings with the expected ones exactly. `ProbeV2Handler.cs` line 142 builds those. S-5 changes it |
| Transfer and archive | `probe_v2.py` line 623 accepts up to 128 text settings with any key. `connection_record`, lines 189 to 201, needs the line between the registration and capture lines, and 3.2 keeps it there |
| Registry and `scenario.yml` | `charts/parchwell/scenario-registry.json` lists A06 and `batch` for `probe-batch-3`, with `rehearsal` false for A06. `registry.py` line 231 needs only that `scenario.yaml` exists |
| Dispatch budget gate | Section 8, "Budget" |
| Mutation qualification in `.NET verification` | Section 7, A-3: the trial was accepted |
| Mutation run on `main` | Section 8, run 1. No mutation target changes |
| `Codex review gate`, required on the merge group | `scripts/codex-review-gate.py` fails on a standing P0 and reads no label or approval. AGENTS.md line 121 makes the edit of `expected.yaml` a P0 only outside a `verdict`-labelled pull request, so pull request 1 carries the label and nothing else. Pull request 2 does not touch that file. #768 merged this way |
| Merge gates G2 to G6 | `expected.yaml` and every `verdict` pull request are class H1, and `src/Parchwell.Verifier*/` is class H4 (docs/agents/factory-merge-autonomy.md). Hari reviews and merges both pull requests. A failing gate goes to him and passes with his approving review (`scripts/gate-route.py`) |
| Worker images | Both project files already package `scenarios/A06/scenario.yaml` |

(e) **Where each check's inputs come from.**

| Check | Inputs and sources |
|---|---|
| Loader, `reconnect_backoff_ms` | The value is read from the scenario file that is checked. The expected value and the items that need it are constants of the loader |
| Judge, `reconnect.backoff.ms` | The recorded value is read from the capture that is judged. The expected value is a constant of the judge, chosen by its own `ScenarioId` option and its own stage table |

(f) **Rules moved out of a startup file.** None.

## 9. Sources

librdkafka files read with `curl`, Azure pages with the web-fetch agent, all on 2027-01-01.

- **S1.** librdkafka v2.16.0. [`src/rdkafka_conf.c`](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_conf.c) lines 4667 to 4676: the maximum must not be below `reconnect.backoff.ms`, and the sparse connection interval is half of `reconnect.backoff.ms`, at least 11 and at most 1000 ms. [`src/rdkafka_broker.c`](https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_broker.c), `rd_kafka_connect_any`: a connection is asked for at that interval while no broker is up. The handler of that request sets `rkb_ts_reconnect` to 0 ("Expedite next reconnect"), so the growing backoff does not apply. That these lines explain the measured gaps is an inference; the trial of section 7 agrees with it.
- **S2.** [`CONFIGURATION.md`](https://github.com/confluentinc/librdkafka/blob/v2.16.0/CONFIGURATION.md): `socket.connection.setup.timeout.ms` 30000, `reconnect.backoff.ms` 0 to 3600000 with default 100, `reconnect.backoff.max.ms` 10000, `message.timeout.ms` 300000.
- **S3.** Microsoft, [Outbound connections for Azure Load Balancer](https://learn.microsoft.com/en-us/azure/load-balancer/load-balancer-outbound-connections), "Default port allocation table" and "Port exhaustion". `infra/cluster/aks.tf` line 31 sets `outbound_type` `loadBalancer`.
- **S4.** Microsoft, [Troubleshoot Azure Load Balancer outbound connectivity](https://learn.microsoft.com/en-us/troubleshoot/azure/load-balancer/troubleshoot-outbound-connection), "Modify the application to use less aggressive retry logic".
- Repository files, issues and runs, as cited.

## 10. Open questions for Hari

**Q1. Do you approve the slower retry setting for A06 and the new text of its expected outcome (3.1 and 3.3)?** Recommended: yes.
- **What you gain.** Each of the five repeats can show the service's refusal, not a dead path.
- **What you give up.** The result no longer describes how often a client with the default setting retries. It still gives the error codes, the texts and the time to the first error.
- **Is this changing the expectation to pass?** No. The hypotheses and the verdict rules keep every word. But it is a change after a run was seen, so it is yours to make. You merge it first and alone, as the pull request `a06-expected` with the label `verdict`. It proposes no verdict.
- **The other choice** is to move the check and keep the default setting. That needs no setting and no verifier change. The verdict would then likely be `confirmed`, but four of five repeats would likely again meet a dead path, and the result would have to say so.

**Q2. Do you approve one more A06 batch run without a new smoke, about GBP 1.33 to 1.89 and 73 minutes?** Recommended: yes. It starts after the D01 and D03 batch. A smoke would cost the same and could not be published.

**Q3. Do you accept risks R1 and R2 by name until that run tests them?** Recommended: yes. R1 is that the path wears out even at one connection a second. R2 is that the service answers differently at the slower rate. In both cases gate point 2 or 5 stops the evidence before a verdict.

## 11. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract of section 3, a requirement of section 4 or the scope of section 2, when `renew` refuses a file, or when a test of another item needs a different expected value.

## 12. Reading list

```reading-list
base 087f22e96771950b065836af81f130c609bbd505
change scenarios/A06/scenario.yaml
change scenarios/A06/expected.yaml
change infra/scripts/phase/probe_v2.py
change src/Parchwell.Scenarios/Contracts/ScenarioContracts.cs
change src/Parchwell.Scenarios/Loading/ProbeV2DefinitionReader.cs
change src/Parchwell.LoadGen/SingleActionV2/ProbeV2Worker.cs
change src/Parchwell.LoadGen/SingleActionV2/ProbeV2ConnectionCheck.cs
change src/Parchwell.Verifier/VerifyRun/SingleAction/ProbeV2Matrix.cs
change src/Parchwell.Verifier/VerifyRun/SingleAction/ProbeV2Handler.cs
change tests/Parchwell.Scenarios.Tests/ProbeV2DefinitionTests.cs
change tests/Parchwell.LoadGen.Tests/SingleActionV2/ProbeV2ConnectionCheckTests.cs
change tests/Parchwell.LoadGen.Tests/SingleActionV2/ProbeV2LifecycleTests.cs
change tests/Parchwell.Verifier.Tests/SingleAction/ProbeV2HandlerTests.cs
change tests/Parchwell.Verifier.Tests/SingleAction/ProbeV2ConnectionJudgementTests.cs
change docs/operations/scenario-contract.md
change docs/operations/single-action-contract.md
change tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json
section scenarios/A06/scenario.yaml lines 1-55
section scenarios/A06/expected.yaml lines 1-86
section src/Parchwell.Scenarios/Contracts/ScenarioContracts.cs lines 158-168
section src/Parchwell.Scenarios/Loading/ProbeV2DefinitionReader.cs lines 12-100
section src/Parchwell.Scenarios/Loading/ProbeV2DefinitionReader.cs lines 140-159
section src/Parchwell.Scenarios/Resolution/ScenarioResolver.cs lines 85-100
section src/Parchwell.LoadGen/SingleActionV2/ProbeV2Worker.cs lines 20-75
section src/Parchwell.LoadGen/SingleActionV2/ProbeV2Worker.cs lines 140-185
section src/Parchwell.LoadGen/SingleActionV2/ProbeV2ConnectionCheck.cs lines 12-83
section src/Parchwell.LoadGen/SingleActionV2/ProbeV2Capture.cs lines 180-200
section src/Parchwell.LoadGen/SingleActionV2/ProbeV2Stage.cs lines 15-45
section src/Parchwell.Verifier/VerifyRun/SingleAction/ProbeV2Matrix.cs lines 7-60
section src/Parchwell.Verifier/VerifyRun/SingleAction/ProbeV2Handler.cs lines 133-158
section src/Parchwell.Verifier/VerifyRun/SingleAction/SingleActionRepeatJudgement.cs lines 129-220
section src/Parchwell.Verifier/VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs lines 164-173
section src/Parchwell.Verifier/VerifyRun/SingleAction/SingleActionConfigurationJudgement.cs lines 463-482
section tests/Parchwell.Scenarios.Tests/ProbeV2DefinitionTests.cs lines 14-125
section tests/Parchwell.LoadGen.Tests/SingleActionV2/ProbeV2ConnectionCheckTests.cs lines 228-300
section tests/Parchwell.LoadGen.Tests/SingleActionV2/ProbeV2CaptureTests.cs lines 10-50
section tests/Parchwell.LoadGen.Tests/SingleActionV2/ProbeV2LifecycleTests.cs lines 627-662
section tests/Parchwell.Verifier.Tests/SingleAction/ProbeV2HandlerTests.cs lines 418-446
section tests/Parchwell.Verifier.Tests/SingleAction/ProbeV2ConnectionJudgementTests.cs lines 205-230
section infra/scripts/phase/probe_v2.py symbol connection_record
section infra/scripts/phase/probe_v2.py symbol ProbeV2.capture_shape
section infra/scripts/phase/probe_v2.py lines 57-62
section src/Parchwell.LoadGen/Parchwell.LoadGen.csproj lines 20-30
section src/Parchwell.Verifier/Parchwell.Verifier.csproj lines 1-60
section scripts/verify-dotnet.sh lines 1-40
section scripts/codex-review-gate.py lines 1-40
section tests/Parchwell.LoadGen.Tests/SingleActionV2/ProbeV2CaptureTests.cs lines 68-89
section tests/Parchwell.LoadGen.Tests/SingleActionV2/ProbeV2CaptureTests.cs lines 95-116
section AGENTS.md heading Code Review Rules
section infra/scripts/phase/registry.py lines 225-240
section charts/parchwell/scenario-registry.json lines 645-712
section scripts/dispatch-budget-gate.py symbol read_grants
section scripts/dispatch-budget-gate.py symbol staged_consumption
section scripts/gate-route.py lines 1-30
section .github/workflows/scenario.yml lines 1-120
section .github/workflows/verifier-c5-mutation.yml lines 1-40
section infra/cluster/aks.tf lines 24-36
section docs/operations/probe-v2-runtime-limits.json lines 1-56
section docs/operations/probe-v2-batch-3-limits.json lines 1-5
section docs/operations/scenario-contract.md lines 105-130
section docs/operations/scenario-contract.md heading Composition and output
section docs/operations/single-action-contract.md heading Connection record and namespace state
section docs/operations/dispatch-budget-gate.md heading Rehearsal and counting rules
section docs/operations/verifier-mutation.md heading Full-suite check before publication
section docs/blueprint.md lines 339-345
section docs/blueprint.md line 442
section docs/agents/factory-control.md heading Plan approval
section docs/agents/factory-control.md heading Scenario workflow dispatch
section docs/adr/ADR-023.md heading Rehearsal gate
section docs/agents/factory-merge-autonomy.md lines 60-80
section scripts/decision-log.py lines 1-20
section tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py lines 2690-2740
section AGENTS.md heading Verdict integrity
section AGENTS.md heading Handoffs
```
