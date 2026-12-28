# Plan: redact the Application Insights connection string in uploaded pod snapshots

Every pod snapshot that a workflow uploads will be written without the Application Insights connection string. The pods still receive the string, and every other field of the snapshot stays. A snapshot that cannot be redacted is not published.

Issue: [#1055](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1055). Pull request name: `redact-pod-snapshots`. This is the contract-grade plan for the issue's single pull request. Revision 1. Base: `main` at 7a92498bf2a332b24cd0cdbbae828c20bdb8ed59.

## 1. Goal and authority

The only authority is the issue body (`updated_at` 2026-12-27T12:14:01Z). The issue has no comments. `haripraghash` applied `ready-for-agent` at 2026-12-27T12:14:01Z. No comment names a tool, so Claude Code implements. The body's binding sections are:

> **Outcome.** No artifact that a new run uploads holds the value of the Application Insights connection string. The pods still receive it, and the snapshots still hold the evidence that results are built from.
>
> **Acceptance criteria**
>
> - In the artifacts of a new run, no file holds a connection string or instrumentation key.
> - Every kind of pod snapshot that is uploaded is covered, including stop and restart snapshots.
> - A test fails if a snapshot keeps the value.
> - Pod limits, node, phase, exit code, restart count and pod UID stay in the snapshots.
> - Telemetry still reaches Application Insights.
> - Existing artifacts and published results are not changed.

### Where the string is written today

Four writers put a pod description under the artifact directory without redaction:

| Writer | Files |
|---|---|
| `infra/scripts/lifecycle/lifecycle.sh`, `collect_job` | `<job>/pods.json`, `<job>.successor/pods.json`, `<job>.i2/pods.json`, `<job>.i3/pods.json` |
| `infra/scripts/phase/consumer_repeat.py`, `stop_write` | `<job>/pods.stop.json` |
| `infra/scripts/phase/b10_abrupt.py`, `_observe_timeout_termination` and `observe_first_termination` | `loadgen-pods.json`, `loadgen-restart-pods.json`, `loadgen-successor-pods.json` |
| `infra/scripts/phase/phase.py`, `b10_scientific_observe` when `query` is true | `<job>/pods.json` |

`b10_abrupt.py` also copies a whole `<job>` directory into its own directory with `shutil.copytree`. The copy is clean once its source is.

`probe_v2.py` `collect` is a fifth writer. It already reads into the private directory and publishes a redacted copy, so it is not changed. Its chart template passes the string only as `Telemetry__ConnectionString` (`charts/parchwell/templates/_probe-v2.tpl:204`), which `public_pod` hides.

The other `kubectl get pods` reads in `infra/scripts/phase/` write to the private directory, which no workflow uploads.

### Live reads

Read on 2026-12-28 with `GET /repos/{owner}/{repo}/actions/artifacts/{id}/zip`. A script searched every file for `instrumentationkey=`, ignoring case, and for the key value on its own.

| Run (date) | Artifact | Files with the string | Files |
|---|---|---|---|
| 52096352609 (2026-12-27) | 17976367687 | 1 `pods.json` | 24 |
| 52096352609 (2026-12-27) | 17973755858 | 1 `pods.json` | 24 |
| 51026268123 (2026-12-22) | 17546443054 | 26 `pods.json` | 79 |
| 46239450604 (2026-11-29) | 15303641709 | 21 `pods.json`, 5 `pods.stop.json` | 89 |
| 43322351104 (2026-11-12) | 13991708544 | 4 `pods.json`, `loadgen-pods.json`, `loadgen-restart-pods.json`, `loadgen-successor-pods.json` | 35 |

As of those runs:

- The string occurred only at `items[].spec.containers[].env[].value`.
- It occurred under two names: `Telemetry__ConnectionString` and `LoadGen__ApplicationInsightsConnectionString`. `public_pod` does not know the second name, so reusing it unchanged would leave the string in every load generator snapshot.
- No log or other JSON file held it, and the key value never occurred outside its `InstrumentationKey=` assignment.
- `loadgen-successor-pods.json` also held it. The issue's list omits that file.

## 2. Scope

One pull request. Files it may change:

- `infra/scripts/lifecycle/pod_snapshot.py` (new): the redaction and the publishing function.
- `infra/scripts/lifecycle/lifecycle.sh`: `collect_job` only.
- `infra/scripts/phase/consumer_repeat.py`: `stop_write`, and loading the module.
- `infra/scripts/phase/b10_abrupt.py`: the two functions in the table above, and loading the module.
- `infra/scripts/phase/phase.py`: `b10_scientific_observe`, and loading the module.
- `infra/scripts/tests/test_pod_snapshot.py` (new).
- `infra/scripts/tests/test_lifecycle.py`, `infra/scripts/phase/tests/test_consumer_repeat.py`, `infra/scripts/phase/tests/test_b10_abrupt.py`, `infra/scripts/phase/tests/test_b10_scientific.py`.
- `docs/operations/lifecycle.md` and `docs/operations/b10-abrupt-contract.md`: the statements in section 3.4.

Must not change: `charts/`, `src/`, `tests/`, `.github/`, `results/`, `scenarios/`, `infra/persistent/`, `infra/ephemeral/`, `infra/cluster/`, `scripts/`, `docs/operations/evidence/`, `infra/scripts/phase/probe_v2.py` and `infra/scripts/phase/archive.py`.

No file in scope is on a Hari-only path in `.github/CODEOWNERS`.

Out of scope: the tenant ID and client IDs in these snapshots. The issue asks only for the connection string. Moving the string into a Kubernetes Secret is also out: it would change the chart and the deployed Jobs, and redaction meets the outcome without a live change.

Size (estimate, 2026-12-28, from reading the functions to change): 12 files and about 350 changed lines, most of them tests.

## 3. External contracts

### 3.1 Redaction rule

The input is a parsed JSON document. The output is the same document with these changes and no others:

- **By name.** In any object at any depth, when `name` is one of the three names below and `value` is a string, `value` becomes `[redacted]`.
  - `Telemetry__ConnectionString`
  - `LoadGen__ApplicationInsightsConnectionString`
  - `APPLICATIONINSIGHTS_CONNECTION_STRING`
- **By content.** Any other string value at any depth that contains `instrumentationkey=`, ignoring case, becomes `[redacted]` as a whole.

The function does not change the object the caller passed in. Object key order and list order stay. The names and the marker are constants in the module.

The content rule covers an environment variable added later under a new name. Microsoft states that `InstrumentationKey` is a required field of a connection string ([Connection strings in Application Insights](https://learn.microsoft.com/en-us/azure/azure-monitor/app/connection-strings), "Syntax", read 2026-12-28 with the Microsoft Learn documentation tool).

### 3.2 Published file

- File names and directories stay as in the table in section 1.
- `pods.json` and the three `loadgen*-pods.json` files hold the redacted document as UTF-8 JSON with an indent of 4 and one final newline. The top-level object keeps all its keys, `apiVersion` and `kind` included.
- `pods.stop.json` keeps its present format: sorted keys, an indent of 2 and one final newline.
- File mode is 0600.

### 3.3 Order and failure

- `kubectl get pods` writes to `<private directory>/<job>.raw-pods.json`, never under the artifact directory. The command, its 30 s limit and its 4 MiB limit do not change.
- Before that command runs, any earlier file at the public path is removed. Today the command truncates it.
- The public file is written only after the read exits 0 and the raw file parses and is redacted. Until then no file exists at the public path.
- The raw file must be UTF-8 JSON with no duplicate object key and no `NaN` or `Infinity`. Every rejection reaches the caller as `ValueError`, one for nesting too deep for the parser included.
- No message prints a value from the document.

### 3.4 Documentation

State these facts where the documents describe the snapshots:

- `docs/operations/lifecycle.md`, the paragraph that starts "Collection saves up to four pods": the raw pod JSON stays in the private directory, `pods.json` has the connection string replaced by `[redacted]`, and a read that fails or does not parse leaves no `pods.json`.
- `docs/operations/b10-abrupt-contract.md`, the paragraph that starts "After timeout wait outcome": the output is saved to the private directory, and its redacted copy to `b10-abrupt-diagnostic/loadgen-pods.json`.

## 4. Requirements

- **R1.** WHEN a document holds the string under any name in 3.1, THEN the redacted document holds `[redacted]` there.
- **R2.** WHEN any other string holds the marker, in any letter case, THEN that whole string becomes `[redacted]`.
- **R3.** WHEN a document is redacted, THEN every other value is equal to the input. Resource limits, `nodeName`, `phase`, `exitCode`, `restartCount` and `uid` are included.
- **R4.** WHEN `collect-job` reads pods, THEN `pods.json` in each allowed destination is redacted, and the pod and container selection, the log collection and `collection-status.json` do not change.
- **R5.** WHEN the pod read of `collect-job` exits non-zero, THEN no `pods.json` exists in the destination, and the gaps are `pod_read_failed` and `no_pods` as today.
- **R6.** WHEN the raw file of `collect-job` does not parse under 3.3, THEN no `pods.json` exists in the destination, and the gaps are `invalid_pod_json` and `no_pods` as today.
- **R7.** WHEN the stop step writes `pods.stop.json`, THEN it is redacted, and the watch event it came from is not changed.
- **R8.** WHEN the B10 abrupt trial reads pods after a timeout or a first termination, THEN the file it publishes is redacted, and the outcome, gap and safety stop do not change.
- **R9.** WHEN one of those B10 abrupt reads fails or does not parse, THEN no file exists at the public path, and the present failure outcome applies: `unknown` after a timeout, `b10_abrupt_first_termination_unknown` for a first termination.
- **R10.** WHEN `b10_scientific_observe` queries pods, THEN `pods.json` is redacted and the lifecycle row does not change. WHEN that read fails or does not parse, THEN no `pods.json` exists and the present gap reason is recorded.

## 5. Invariants and safety rules

- Nothing under `charts/` changes, so the pods receive the string exactly as now, and telemetry is configured as now.
- The binding checks on `PARCHWELL_SOURCE_COMMIT`, `PARCHWELL_JOB_NAME`, `B10Abrupt__SourceCommit` and `B10Abrupt__JobName` read values that the rule does not touch.
- Tests use a synthetic string. No commit, comment or log holds the real one.
- The pull request edits no published result, no `expected.yaml` and no existing artifact.
- The pull request dispatches no workflow that reaches Azure.

## 6. Test map

`SECRET` is `InstrumentationKey=00000000-0000-0000-0000-0000000010ab;IngestionEndpoint=https://telemetry.example.invalid/`. "Clean" means that the file's bytes contain neither `InstrumentationKey` nor `00000000-0000-0000-0000-0000000010ab`. Test names may be adapted to the file's style.

The evidence pod is one pod with these values: `metadata.uid` `synthetic-uid`; `spec.nodeName` `node-1`; container limits `{"cpu": "200m", "memory": "192Mi"}`; `status.phase` `Failed`; `restartCount` 2; terminated `exitCode` 137 and `reason` `OOMKilled`; environment `Telemetry__ConnectionString` = `SECRET`, `LoadGen__ApplicationInsightsConnectionString` = `SECRET` and `PARCHWELL_JOB_NAME` = `synthetic-job`.

| Requirement | Test | Input and expected value |
|---|---|---|
| R1 | `test_pod_snapshot.py` `test_each_name_is_redacted` | each of the three names with the value `opaque-value`, in `containers` and in `initContainers`: `[redacted]`. The name `Telemetry__RunId` with `opaque-value`: unchanged. A listed name with `valueFrom` and no `value`: unchanged |
| R2 | `test_marker_is_redacted_under_any_name` | name `New__Setting` with `SECRET`, with `SECRET` in upper case, and with `x;instrumentationkey=1`: `[redacted]`. An annotation that contains `SECRET`: `[redacted]`. `InstrumentationKey` without `=`: unchanged |
| R3 | `test_only_the_string_changes` | the evidence pod: the output equals a deep copy of the input whose two `value` fields are set to `[redacted]`, and the input object still holds `SECRET` |
| 3.2, 3.3 | `test_publish_refuses_what_it_cannot_parse` | `not-json`, the empty file, `{"items":[],"items":[]}`, `{"x":NaN}`, the byte `0xff`, and 100000 nested `[`: `ValueError`, and no public file. `{"items":[]}`: a public file with mode 0600 that parses to `{"items": []}` |
| R4 | `test_lifecycle.py` `test_collected_pods_hold_no_connection_string` | `collect-job` returns the evidence pod for destinations none, `.successor`, `.i2` and `.i3`: exit 0, clean `pods.json`, `complete` true, and each kept field equal to its input value |
| R5 | `test_lifecycle.py` `test_failed_pod_read_publishes_no_pods_file` | an earlier `pods.json` exists; the read prints a partial document that holds `SECRET` and exits 7: `pods.json` does not exist, gap kinds `["pod_read_failed", "no_pods"]`, exit 1 |
| R6 | `test_lifecycle.py` `test_unparsed_pod_read_publishes_no_pods_file` | the read prints `{"items": [` followed by `SECRET` and exits 0: `pods.json` does not exist, gap kinds `["invalid_pod_json", "no_pods"]`, exit 1 |
| R7 | `test_consumer_repeat.py` `test_stop_snapshot_holds_no_connection_string` | the stop watch delivers a pod with both variables: clean `pods.stop.json`, pod name and uid as delivered, and the watch event still holds `SECRET` |
| R8 | `test_b10_abrupt.py`, one test for the timeout read and one for the first-termination read in modes `loadgen-restart` and `loadgen-successor` | a pod with both variables added: clean public file, and the same outcome or observation as without them |
| R9 | `test_b10_abrupt.py`, for both reads | read exit 1 with output that holds `SECRET`, and exit 0 with `not-json`: no public file, and the outcome that R9 names |
| R10 | `test_b10_scientific.py` | a pod with both variables added: clean `pods.json` for a producer and a verifier, and the same lifecycle row. Output `not-json`: no `pods.json`, and the reason `producer_termination_unavailable` or `verifier_termination_unavailable` |

The writer tests for R4, R7, R8 and R10 must fail on the base commit's code. The implementer runs them against it once and records the result in the pull request.

**Existing tests.** Two known changes:

- `test_lifecycle.py` `setUp` copies named scripts into a synthetic repository. It also copies `pod_snapshot.py`.
- `test_b10_abrupt.py` `test_timeout_pod_must_be_observed_terminated` expects the read's output path to be `self.trial.directory / 'loadgen-pods.json'`. The expected path becomes `self.private / (self.run_id + '-c1-r1-loadgen.raw-pods.json')`. Its assertion that the public file exists stays.

**Standing fixture rule.** When a new check rejects another existing fixture, the implementer does exactly one of:

- (a) changes the fixture so that it passes, and keeps every assertion and the boundary the test exercises;
- (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what this plan's checks produce.

This rule never permits removing a case, loosening an assertion or changing a check. The implementation notes list each such change with the check that forces it. Model: [#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567), point 2.

## 7. Plan-check questions

- **(a) Effort that scales.** None before merge. The later scan in section 9 covers the artifacts of one run.
- **(b) Stricter or broader than the outcome.** Two places. The content rule redacts any string that holds the marker, because the acceptance criterion names every file, not one variable. A read that fails or does not parse now leaves no public file, because its text cannot be shown to be clean. The gap is still recorded.
- **(c) Dependencies outside `main` and the pull request.** The shape of a live pod document. The live reads in section 1 show it.
- **(d) Routes**, read at the base commit:
  - `.github/workflows/dotnet-verification.yml:443` runs `infra/scripts/tests`. `infra/scripts/tests/test_phase_bridge.py` adds `infra/scripts/phase/tests` to it, so all tests in section 6 run there.
  - `.github/workflows/scenario.yml` uploads the artifact directory at lines 252, 484, 747 and 997 and does not judge its content. `.github/workflows/cluster-smoke.yml:187` and `.github/workflows/b10-abrupt-trial.yml:173` do the same.
  - `archive.py` `project_pods` (line 896) and `read_pod_inventory` (line 1948) read names, uid, phase, conditions, container names and exit codes. They read no environment value.
  - `phase.py` lines 1044 and 1276 and `b10_abrupt.py` line 451 read environment entries, but only the four binding names in section 5.
  - `phase.py` `require_rehearsal` (line 1935) needs a successful rehearsal of the dispatched commit for the scenarios it gates. That is true of every new commit on `main`. `rehearsal.py` `collect_job` (line 654) writes its own `pods.json` and does not call `lifecycle.sh`.
- **(e) Inputs of each check.** The plan adds one check, the parse rule in 3.3. Its input is the raw file, and its rules are constants in the module. The redaction names and marker are also constants. Neither takes a rule from the document.
- **(f) Moved rule text.** None.

## 8. Deployment assumptions

None is open. The place and the names of the string in a live pod are shown by the live reads in section 1. The private directory is already where these scripts save other pod reads, for example `consumer_repeat.py:780`.

## 9. Deferred work

One item: confirm the first acceptance criterion on a new run.

- **Why it is deferred.** It needs a run of merged code. This plan authorizes no run.
- **Who and when.** The control session of this issue, or the session Hari names, after the first `scenario.yml` run that another approval authorizes and whose commit contains this change.
- **Work and bound.** Read every artifact of that one run and search every file for `instrumentationkey=`, ignoring case.
- **Completion evidence.** A comment on #1055 with the run ID, the artifact IDs, the number of files read, zero matches, and at least one `pods.json` that holds `[redacted]`. The last part shows that the scan met a redacted snapshot.
- **If no such run occurs.** Record the gap and continue.
- **What it blocks.** Closing #1055. It blocks no verdict. The pull request therefore says `Refs #1055`, not a closing keyword.

## 10. Acceptance commands

| Command | Evidence |
|---|---|
| `python3 -m unittest discover -s infra/scripts/tests -p 'test_*.py'` | exit 0, with the phase suite included through the bridge. On a Mac, `./scripts/mac-checks.sh` with `--python` for the changed test files, cited as a partial run |
| `bash infra/scripts/lifecycle/check-offline.sh` | exit 0 in CI |
| `npm run check:docs` | no new warning in the two changed documents |
| `git diff --stat origin/main...HEAD` | only files that section 2 allows |

## 11. Sources

- Repository files at the base commit, cited by path above.
- Workflow artifacts, cited by run and artifact ID in section 1.
- Microsoft Learn, [Connection strings in Application Insights](https://learn.microsoft.com/en-us/azure/azure-monitor/app/connection-strings).

## Reading list

```reading-list
base 7a92498bf2a332b24cd0cdbbae828c20bdb8ed59
change infra/scripts/lifecycle/pod_snapshot.py
change infra/scripts/lifecycle/lifecycle.sh
change infra/scripts/phase/consumer_repeat.py
change infra/scripts/phase/b10_abrupt.py
change infra/scripts/phase/phase.py
change infra/scripts/tests/test_pod_snapshot.py
change infra/scripts/tests/test_lifecycle.py
change infra/scripts/phase/tests/test_consumer_repeat.py
change infra/scripts/phase/tests/test_b10_abrupt.py
change infra/scripts/phase/tests/test_b10_scientific.py
change docs/operations/lifecycle.md
change docs/operations/b10-abrupt-contract.md
section infra/scripts/lifecycle/lifecycle.sh lines 289-371
section infra/scripts/phase/consumer_repeat.py symbol ConsumerRepeats.stop_write
section infra/scripts/phase/consumer_repeat.py symbol load_pod_watch
section infra/scripts/phase/consumer_repeat.py line 780
section infra/scripts/phase/b10_abrupt.py lines 400-468
section infra/scripts/phase/b10_abrupt.py line 1061
section infra/scripts/phase/b10_abrupt.py line 1170
section infra/scripts/phase/phase.py symbol Phase.b10_scientific_observe
section infra/scripts/phase/phase.py symbol Phase.b10_pod_termination
section infra/scripts/phase/phase.py symbol require_rehearsal
section infra/scripts/phase/probe_v2.py symbol public_pod
section infra/scripts/phase/probe_v2.py symbol ProbeV2.collect
section infra/scripts/phase/archive.py symbol project_pods
section infra/scripts/phase/archive.py symbol read_pod_inventory
section infra/scripts/phase/rehearsal.py lines 654-675
section infra/scripts/tests/test_lifecycle.py lines 50-160
section infra/scripts/tests/test_phase_bridge.py lines 1-9
section infra/scripts/phase/tests/test_consumer_repeat.py lines 581-592
section infra/scripts/phase/tests/test_consumer_repeat.py lines 706-710
section infra/scripts/phase/tests/test_b10_abrupt.py lines 187-293
section infra/scripts/phase/tests/test_b10_scientific.py lines 50-125
section docs/operations/lifecycle.md line 87
section docs/operations/b10-abrupt-contract.md line 57
section charts/parchwell/templates/_probe-v2.tpl lines 204-205
section charts/parchwell/templates/jobs.yaml lines 129-165
section .github/workflows/dotnet-verification.yml lines 440-451
section .github/workflows/scenario.yml lines 252-252
section .github/workflows/scenario.yml lines 484-484
section .github/workflows/scenario.yml lines 747-747
section .github/workflows/scenario.yml lines 997-997
section .github/workflows/cluster-smoke.yml lines 187-187
section .github/workflows/b10-abrupt-trial.yml lines 173-173
section .github/CODEOWNERS lines 1-19
section infra/scripts/lifecycle/check-offline.sh lines 170-182
section AGENTS.md heading Handoffs
```

## Open questions for Hari

None.

## Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when the work needs a change to a contract in section 3, a requirement in section 4 or the scope in section 2.
