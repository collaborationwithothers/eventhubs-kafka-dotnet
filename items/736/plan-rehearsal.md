# Rehearsal and fail-fast: contract-grade plan (issue #736)

Revision: r2. Base commit: `d9eb130adbf77bfe148db44f2c90eabf465e0871` (`main`).

This plan adds a local rehearsal of a consumer scenario's configurations, a dispatch gate that requires a passing rehearsal, a fail-fast stop for consumer repeats on Azure, and a plan-walk field for scenario plans. It is a split of five pull requests, ordered so the rehearsal (issue item 1) lands first, as Hari's decision asks. Nothing here tests Event Hubs; a rehearsal result is never evidence and nothing in `results/` cites it.

## 1. Goal and authority

Goal: find, before an Azure dispatch, every defect of a consumer scenario's design or harness that shows on execution and is not specific to Event Hubs; and bound the cost of a defect that only Event Hubs shows to one repeat per configuration.

Authority, in creation order:

- Issue #736 body (author `haripraghash-bot`, `MEMBER`, `updated_at` 2026-12-05T12:21:43Z): proposal items 1 to 3 and its three open points.
- [Decision 7437946136](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/736#issuecomment-7437946136) (2026-12-05T12:26:16Z): proceed; plan approval stays with Hari; item 1 lands first where possible, so the C04 redesign of issue #651 can be rehearsed before its next Azure dispatch.

No other decision, approval or control action exists on the issue at the snapshot (`scripts/decision-log.py --issue 736` exit 0). The issue has no parent items. The plan comment and its `## Plan check` of r1 ([7438269898](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/736#issuecomment-7438269898)) are not authority.

Changes in r2, each answering a finding of check 7438269898: finding 1, the section 8 row for the two existing `test_workflow.py` tests and the section 10 (d) text, as the check gave them; finding 2, 5.3 and R1.2 drop the skip; finding 3, 5.3 names the path remapping and the load generator's admission check, and 5.6 the remapping; finding 4, `require-rehearsal` uses `urllib` as dispatch-state.py does, section 10 (c) names the gate's first real call, and D2 and D3 move to Q8; finding 5, fail-fast for B04 and B10 becomes Q9 and a deferred item, and the plan walk reaches contract-grade plans (R5.2, R5.3, Q7); finding 6, the two sources in section 14 as the check gave them. Non-blocking: section 4's merge route for pull request 2; `PATH` in 5.8; the policy labels of the 120-minute and 120 s bounds; macOS in 5.4; R3.2's wording about job `full-C3`; and a cap on pull request 2's acceptance reruns (section 10 (a)).

## 2. What runs locally today (the issue's first open point)

Read on `main` at the base commit. Nothing of a consumer scenario's pipeline runs end to end against a local broker today:

- Every worker builds its Kafka client with `sasl_ssl` and OAUTHBEARER, `bootstrap.servers` `<namespace>.servicebus.windows.net:9093`, and a `WorkloadIdentityCredential` token; `KafkaAuthenticationConfiguration.Validate` rejects anything else (src/Parchwell.Kafka/Configuration/KafkaRequiredInput.cs:17-20; src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs:47-64; src/Parchwell.Kafka/Authentication/KafkaAuthenticationConfiguration.cs:26-48).
- Every worker writes its evidence to Azure Blob over HTTPS with a workload identity: the producer ledger to `ledger`, member records to `consumer-record`, verifier output to `verifier` (src/Parchwell.Enrichment/ConsumerProcessing/BlobConsumerRecordStore.cs:11-66; src/Parchwell.LoadGen/Program.cs:401-420; src/Parchwell.Verifier/Program.cs:358-370). All three hosts also register Azure Monitor telemetry and a native-monitoring Blob store.
- Every worker validates Kubernetes identities (Job name shape, pod name, pod UID) from `PARCHWELL_*` variables that the chart fills from the downward API (src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingOptions.cs:24-47).
- The repeat sequence is `infra/scripts/phase/consumer_repeat.py`. It issues every external action as an argv list through `Phase.run` (infra/scripts/phase/phase.py:364-375): `helm template`, `kubectl apply/get/logs/delete`, `lifecycle.sh wait-job/collect-job` and `az storage blob list/show/download`. There is no executor interface.

What does exist: a pinned local broker (`confluentinc/cp-kafka:7.5.12@sha256:997883c60e6f1207fb5f779c7a8fdae57312a17f446fd5ea3eb8b73f52d4a1cf`, tests/Parchwell.Enrichment.Tests/ConsumerProcessing/Component/LocalKafkaFixture.cs:13); a test that runs the real `ConsumerProcessingWorker` against it with a plaintext transform of the baseline (tests/Parchwell.Enrichment.Tests/ConsumerProcessing/Component/ConsumerProcessingComponentTests.cs:219-237); DI seams registered with `TryAdd` in each host; the test of `consumer_repeat.py`, which replaces `Phase.run` with fakes matched on argv prefixes (infra/scripts/phase/tests/test_consumer_repeat.py:43-92); and the precedent of a test that starts another project's built test assembly as a subprocess with `dotnet <assembly> -class <class>` (tests/Parchwell.Verifier.Tests/Support/B10AbruptVerifyEvidence.cs:173-183). ADR-020 allows tests to start this repository's own built workers as processes and keeps Kubernetes Job execution with the workflows (docs/blueprint.md:647-648).

## 3. Design (recommended; open question Q1)

The rehearsal runs the live repeat code, not a copy of it. A new Python module replaces `Phase.run` with a local command emulator, exactly as the existing tests do with fakes, and calls `ConsumerRepeats` for one repeat per configuration. The emulator runs `helm template` for real against the real chart, reads each rendered Job, and starts the matching role as a local process. Each role process is a host class in that role's existing test project, launched as `dotnet <test assembly> -class <host class>`. The host builds the production worker through the host's existing `TryAdd` seams, with a plaintext Kafka client against the local broker and a file store in place of Blob. The production images and their configuration paths do not change.

Two alternatives were rejected, and Q1 asks Hari to confirm:

- (B) A local mode in the production workers (plaintext Kafka, local store), selected by configuration. It puts an unauthenticated path into the code under test, and Codex Code Review Rules flag a weakened identity scope as P0.
- (C) A C# test that re-implements the repeat sequence. It would rehearse a copy of the sequence, not the code Azure runs, so a defect in `consumer_repeat.py` would pass.

The design reaches C01, C03, C10 and C04. C18 and C06 also delete a pod and stream `kubectl --watch` and `kubectl logs -f` through `pod_watch.py`, which does not go through `Phase.run`; they are deferred (section 13, Q2).

## 4. Pull requests, in order

| # | Short name | What | Item |
|---|---|---|---|
| 1 | `rehearsal-hosts` | Three role hosts in the existing test projects, the file store and the plaintext transform | 1 |
| 2 | `rehearsal-runner` | `phase.py rehearse`: the command emulator, the local broker, one repeat per configuration, the report | 1 |
| 3 | `rehearsal-gate` | The `scenario-rehearsal.yml` workflow and the gate step in `scenario.yml`; ADR text | 1 |
| 4 | `fail-fast` | Stop a consumer configuration on Azure after its first repeat the verifier does not count | 2 |
| 5 | `plan-walk` | A repeat-timeline field in the plan template and a plan-check step | 3 |

Pull requests 1 to 3 depend on each other in that order. Pull request 4 depends on none of them and pull request 5 on none; they come after pull request 3 because the decision orders item 1 first. Each pull request merges green on its own.

Size, each an estimate under AGENTS.md hard safety rule 11, made on 2026-12-05 from the files read for this plan, not measured: pull request 1, about 1300 changed lines in about 16 files; pull request 2, about 1200 lines in about 6 files; pull request 3, about 450 lines in about 9 files; pull request 4, about 200 lines in 3 files; pull request 5, about 30 lines in 3 files. Size is reported, not enforced.

Merge route: pull requests 1, 3 and 5 touch Hari-only paths (`Parchwell.Verifier*/`, `/.*/`, `/docs/` outside `/docs/operations/`) and wait for Hari's approval under AGENTS.md GOVERNANCE "Merge rule". Pull requests 2 and 4 touch only `infra/scripts/` and `docs/operations/`, which CODEOWNERS leaves unowned (.github/CODEOWNERS; docs/agents/factory-implementation.md:48); each may merge under the merge rule once its gates pass.

## 5. External contracts

### 5.1 The plaintext transform T (pull request 1)

T takes a librdkafka configuration (key to value) and a local bootstrap address `B`, and returns a new configuration:

1. Remove every key that starts with `sasl.` or `ssl.`, and the key `enable.sasl.oauthbearer.unsecure.jwt`.
2. Set `bootstrap.servers` to `B` and `security.protocol` to `plaintext`.
3. Keep every other key and value unchanged.

This is the transform already on `main` in ConsumerProcessingComponentTests.cs:229-233, stated once here. Each host applies T at every point where it builds a Kafka client, and the verifier host applies T to the expected settings it compares with a member's registered `effective_settings` and to the bootstrap value it compares (src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/ConsumerJudgement.cs:143-151). No other key changes.

### 5.2 The file store (pull request 1)

The store root is the directory named by `PARCHWELL_REHEARSAL_STORE`. A blob named `N` in container `K` is the file `<root>/K/N`, with `/` in `N` as a directory separator. A block-blob upload writes the whole file; an upload with an if-none-match condition fails when the file exists. An append-blob append with an expected append position fails unless the file length equals that position, then appends. A list with prefix `P` returns every file under `<root>/K/` whose relative name starts with `P`, in ordinal order of the name. Each host implements the store interfaces it uses over this layout, so a file one host writes is what another reads.

### 5.3 The role hosts (pull request 1)

| Host class | Test assembly | Container args it accepts |
|---|---|---|
| `Parchwell.LoadGen.Tests.Rehearsal.LoadGenRehearsalHost` | `Parchwell.LoadGen.Tests.dll` | the load generator's own (no arguments) |
| `Parchwell.Enrichment.Tests.Rehearsal.EnrichmentRehearsalHost` | `Parchwell.Enrichment.Tests.dll` | `--consumer-processing`, `--consumer-storage-check` |
| `Parchwell.Verifier.Tests.Rehearsal.VerifierRehearsalHost` | `Parchwell.Verifier.Tests.dll` | the verifier's own; modes `start-line` and `consumer-verify` through `Verifier__Mode` |

Each host class has one test method, `Run`. It reads, in addition to the rendered container environment:

| Variable | Value |
|---|---|
| `PARCHWELL_REHEARSAL_HOST` | `1` |
| `PARCHWELL_REHEARSAL_BOOTSTRAP` | `127.0.0.1:<port>` of the local broker |
| `PARCHWELL_REHEARSAL_STORE` | absolute path of the store root |
| `PARCHWELL_REHEARSAL_ARGS` | a JSON array of strings: the rendered container's `args` |

When `PARCHWELL_REHEARSAL_HOST` is not `1`, `Run` returns at once and the test passes, with no worker started and no connection opened; it never reports skipped, because the .NET verification report check fails any skipped test (scripts/dotnet-verification.proj:42 and 56; docs/engineering/dotnet-verification.md:36 and 131), and the repository already uses this form (tests/Parchwell.LoadGen.Tests/Host/B10TimeoutEvidenceExportTests.cs:22-23). Otherwise `Run` builds the role's production host or worker with these replacements and no others: Kafka clients built from T of the production configuration, without an OAuth handler or token install; for the load generator, the worker admission check (src/Parchwell.LoadGen/Run/Execution/IWorkerAdmission.cs:14-27, registered at src/Parchwell.LoadGen/Program.cs:400) runs unchanged on the production configuration before T, and T is applied only where the client is built; the file store for every Blob store the role uses; no Azure Monitor telemetry and no native-monitoring store; no `AZURE_*` precheck. The paths in the rendered environment are remapped by the emulator before the process starts (5.6), so the host reads its scenario files from its own assembly directory, as the production image reads them from `/app` and as tests/Parchwell.Enrichment.Tests/ConsumerProcessing/ConsumerErrorRowTests.cs:30 reads them from `AppContext.BaseDirectory`. Then it runs the role and ends the process with `Environment.Exit(code)`, where `code` is the exit code the production entry point returns for the same run. The real self-signal of the consumer is kept, so a C04 subject instance ends by SIGKILL of its host process. Where a replacement needs a seam that does not exist (for example the inline telemetry registration in the Enrichment and Verifier hosts), the implementer adds an `internal` seam that leaves production behaviour unchanged when not used, in the style of LoadGen's `registerTelemetry` parameter (src/Parchwell.LoadGen/Program.cs:305-306, 342-352).

### 5.4 The rehearsal command (pull request 2)

`python3 infra/scripts/phase/phase.py rehearse`, with:

| Variable | Meaning |
|---|---|
| `PARCHWELL_SCENARIO` | one of `C01`, `C03`, `C10`, `C04` |
| `PARCHWELL_REHEARSAL_ROOT` | an empty or absent directory; the rehearsal's whole working tree |
| `PARCHWELL_REHEARSAL_BUILD` | the build configuration whose test assemblies it runs, `Release` or `Debug` |

`rehearsal.py` supports Ubuntu and macOS, as docs/blueprint.md:648 requires of scripts under infra/scripts; CI runs it on Ubuntu only. It writes `<root>/rehearsal-report.json` and exits 0 only when `result` is `pass`:

```json
{"schema_version": 1, "scenario": "C04", "source_commit": "<40 lowercase hex>",
 "configurations": [
   {"configuration": "C0", "outcome": "counted", "verify_wait": 0,
    "root_status": "complete_valid", "consumer_status": "complete_valid", "reasons": []},
   {"configuration": "C1", "outcome": "not_counted", "verify_wait": 1,
    "root_status": "complete_valid", "consumer_status": "incomplete", "reasons": ["consumer_commit_frontier_short"]}],
 "result": "fail", "failure": null}
```

- `configurations` lists the scenario's phases in the order of `SCENARIOS[<scenario>]` in phase.py (C0 then C1).
- `outcome` is `counted` when the repeat's `verify` record has `wait` 0 and `result.json` has root `status` and `consumer.status` both `complete_valid`; `not_counted` when the record has `wait` other than 0 or either status is not `complete_valid`; `not_run` when the configuration never reached its verify record.
- `verify_wait` is the `wait` value of the repeat's `verify` record, or null. `root_status`, `consumer_status` and `reasons` (the `consumer.reasons`, else the root `reasons`) come from `<root>/<configuration>/store/verifier/<run_id>/<PHASE>/r1/result.json`, or are null when it is absent.
- When `verify_wait` is 0 and either status is not `complete_valid`, or `verify_wait` is not 0 and both are, `outcome` is `not_counted` and `failure` is `rehearsal_status_disagreement`.
- `result` is `pass` only when every configuration is `counted`. `failure` is null or one of the reason names in 5.5.

### 5.5 Rehearsal failure names (pull request 2)

| Name | When | Exit |
|---|---|---|
| `rehearsal_scenario_unsupported` | `PARCHWELL_SCENARIO` is not C01, C03, C10 or C04 | 2 |
| `rehearsal_root_not_empty` | the root exists and is not empty | 2 |
| `rehearsal_docker_unavailable` | `docker version` exits other than 0 | 2 |
| `rehearsal_host_assembly_missing` | a host test assembly is absent for the build configuration | 2 |
| `rehearsal_broker_not_ready` | the broker log has no `Transitioning from RECOVERY to RUNNING` within 120 s (a policy value of this plan, not a measurement), or topic creation fails | 1 |
| `rehearsal_broker_config_mismatch` | the broker does not report `group.min.session.timeout.ms` 6000 and `group.max.session.timeout.ms` 300000 | 1 |
| `rehearsal_command_unsupported` | `consumer_repeat.py` or `phase.py` issued an argv the emulator does not handle | 1 |
| `rehearsal_status_disagreement` | 5.4 | 1 |

A failure at exit 1 during a configuration records that configuration `not_counted` (or `not_run` if its verify record was never written), skips the later configurations as `not_run`, and still writes the report.

### 5.6 The emulated commands (pull request 2)

The emulator handles exactly the argv forms that `Phase.run_mode` and `ConsumerRepeats` issue for C01, C03, C10 and C04 (phase.py:714-841; consumer_repeat.py, the storage check, member start, readiness, instance chain and member finish), and returns `rehearsal_command_unsupported` for any other argv:

| Live argv | Emulation |
|---|---|
| `helm template parchwell charts/parchwell --values <file>` | runs the pinned `helm` for real, same output contract |
| `kubectl apply -f <rendered> ...` | parses the one Job in the file; starts its container as a host process (5.3), mapped by image reference; exit 0, or 1 when the Job's name is already running |
| `bash infra/scripts/lifecycle/lifecycle.sh wait-job <job> <seconds>` | 0 when the process ended with exit 0, 1 when it ended otherwise or was ended at its deadline, 124 when it still runs after `<seconds>` |
| `... lifecycle.sh collect-job <job> [<label>]` | writes the process's stdout and stderr under `<artifacts>/<label or job>/`; exit 0 |
| `kubectl delete job <job> ...` | SIGKILL to the process group if it runs; forgets the Job; exit 0 |
| `kubectl get pods ... -l job-name=<job> -o json` | `{"items": []}` when no process exists for the Job, else one pod whose `metadata.name` and `metadata.uid` are those given to the process, whose `status.phase` is `Running`, `Succeeded` (exit 0) or `Failed`, and whose container has a `terminated` state with `exitCode` and `finishedAt` once the process has ended |
| `kubectl logs job/<job> ...` | the process's stdout |
| `az storage blob list/show/download ... --container-name <K> ...` | the file store under `<root>/<configuration>/store`, with the same output shapes `Phase.download_blob` and `ConsumerRepeats.poll` read |

Before it starts a host process, the emulator rewrites each environment value of the container: a value exactly `/app` becomes the directory of the host's test assembly, and a value that starts with `/work/` becomes `<root>/<configuration>/work/<job>/` followed by the rest of the value after `/work/`, created empty. On the base commit these are `LoadGen__ScenarioSourceRoot` `/app` and `LoadGen__OutputRoot` `/work/loadgen` (charts/parchwell/values.yaml:46-47) and the verifier's `ScenarioRoot` `/app` (values.yaml:74 and 94). No other value changes. A process is ended with SIGKILL when the Job's `activeDeadlineSeconds` passes. A host process's pod name is `<job>-` followed by 5 characters from `[a-z0-9]`, its pod UID a random UUID, and its node name `rehearsal-node`; these fill the container's `fieldRef` variables. The image references the rehearsal writes into `phase.json` are `rehearsal.invalid/loadgen@sha256:` followed by 64 `1`, `rehearsal.invalid/verifier@sha256:` followed by 64 `2` and `rehearsal.invalid/enrichment@sha256:` followed by 64 `3`; the emulator maps each to its host class.

### 5.7 The local broker (pull request 2)

For each configuration the rehearsal starts a fresh container of the image in section 2, with the listener and KRaft environment of LocalKafkaFixture.cs:33-47, plus `KAFKA_GROUP_MIN_SESSION_TIMEOUT_MS=6000` and `KAFKA_GROUP_MAX_SESSION_TIMEOUT_MS=300000`, port 9092 published on `127.0.0.1` at a free port. It creates topic `document-events` with 32 partitions and replication factor 1, checks the two session-timeout values with `kafka-configs --describe --entity-type brokers --entity-name 1 --all`, and removes the container after the configuration, whatever the outcome. The 6000 and 300000 are the constraint Microsoft gives for `session.timeout.ms` (scenarios/C04/expected.yaml subject text), so C04 C1's 6000 is admitted; they rehearse nothing about Event Hubs.

### 5.8 The rehearsal workflow and the gate (pull request 3)

`.github/workflows/scenario-rehearsal.yml`, with a byte-identical copy `docs/operations/workflows/scenario-rehearsal.yml.txt`:

- trigger: `workflow_dispatch` only, input `scenario` of type `choice` with options `C01`, `C03`, `C10`, `C04`;
- `run-name: Rehearsal ${{ inputs.scenario }}`;
- `permissions: contents: read`; no `environment`, no secrets, no `id-token`;
- one job on `ubuntu-24.04`, `timeout-minutes: 120` (a policy value of this plan, not a measurement; the configured C04 C0 repeat reserve of 9200 s at infra/scripts/phase/consumer_repeat.py:154 is computed from command bounds, and a rehearsal cut off by the timeout fails closed), whose steps are: require `GITHUB_REF` = `refs/heads/main`; check out `github.sha` without persisted credentials; install the pinned tools with `install-tools.sh <dir> ci` and append `<dir>` to `$GITHUB_PATH`, as scenario.yml:110-116 does; set up the pinned SDK with the same action pin as scenario.yml:118-121; build the solution in `Release`; run `<dir>/venv/bin/python infra/scripts/phase/phase.py rehearse`; upload `rehearsal-report.json` as artifact `rehearsal-<scenario>-<run_id>-<run_attempt>` with `if: always()`.

`scenario.yml` (and its copy) gains `actions: read` in its top-level `permissions`, and, in job `probe` only, one step after "Validate the selected scenario" and before "Install the pinned Terraform":

```yaml
      - name: Require a passing rehearsal of this commit
        id: rehearsal
        shell: bash
        env:
          GITHUB_TOKEN: ${{ github.token }}
        run: python3 infra/scripts/phase/phase.py require-rehearsal
```

`require-rehearsal` reads `PARCHWELL_SCENARIO` and `GITHUB_SHA`. For a scenario outside C01, C03, C10 and C04 it prints `rehearsal_gate=not_applicable` and exits 0. Otherwise it sends one `GET https://api.github.com/repos/<GITHUB_REPOSITORY>/actions/workflows/scenario-rehearsal.yml/runs?head_sha=<GITHUB_SHA>&status=success&event=workflow_dispatch&per_page=100` with Python's `urllib`, with the headers and the 60 s bound that infra/scripts/lifecycle/dispatch-state.py:65-83 uses (`Authorization: Bearer <GITHUB_TOKEN>`, `Accept: application/vnd.github+json`, `X-GitHub-Api-Version: 2022-11-28`), so the probe runner needs no `gh` CLI, and exits 0, printing `rehearsal_gate=pass run=<id>`, only when some run in `workflow_runs` has `head_sha` = `GITHUB_SHA`, `head_branch` = `main`, `path` = `.github/workflows/scenario-rehearsal.yml`, `conclusion` = `success` and `display_title` = `Rehearsal <scenario>`. Otherwise it prints `rehearsal_gate=fail` and exits 1. A request that fails, times out or returns a body that is not a JSON object with a `workflow_runs` array exits 1 with `rehearsal_gate=unavailable`.

## 6. Requirements

### Pull request 1: `rehearsal-hosts`

- R1.1 WHEN T is applied to the EnrichmentConsumer, LoadGenProducer and VerifierConsumer baselines THEN the result has no key starting `sasl.` or `ssl.`, no `enable.sasl.oauthbearer.unsecure.jwt`, `bootstrap.servers` = B, `security.protocol` = `plaintext`, and every other baseline key with its baseline value.
- R1.2 WHEN `PARCHWELL_REHEARSAL_HOST` is unset THEN each host's `Run` returns and passes, starts no worker and opens no network connection.
- R1.3 WHEN the Enrichment host runs `--consumer-processing` as subject for a C01 C0 repeat against a local broker THEN it writes `consumer-record/<run>/C0/r1/consumer/<pod>/registration.json` in the store, whose `effective_settings` equal T of the plan's subject settings.
- R1.4 WHEN the Enrichment host runs `--consumer-storage-check` THEN it prints one line `consumer_storage_check result=ok` and leaves no probe file in the store.
- R1.5 WHEN the LoadGen host runs a C01 C0 repeat against a local broker THEN the worker admission check has passed on the untransformed configuration, the store holds `ledger/<run>/C0/r1/producer/<pod>/completion.json` and the process exits 0.
- R1.6 WHEN the Verifier host runs `consumer-verify` on store contents in which a member's `effective_settings` equal T of the plan's settings THEN its result has no `consumer_configuration_mismatch` reason; WHEN one setting other than those T changes differs THEN the reason is present.
- R1.7 WHEN any host's role ends with exit code c THEN the host process exits with c.
- R1.8 Failure: WHEN the file store's append is called with a position other than the file's length THEN it fails as the Blob append-position condition does, and the caller's existing failure path runs.

### Pull request 2: `rehearsal-runner`

- R2.1 WHEN `rehearse` runs for a supported scenario THEN for each phase in `SCENARIOS[<scenario>]`, in order, it starts a fresh broker (5.7), runs `ConsumerRepeats.storage_access()` and then `ConsumerRepeats.repeat(1)` with `Phase.run` replaced by the emulator, and records the configuration's outcome under 5.4.
- R2.2 WHEN every configuration is `counted` THEN the report's `result` is `pass` and the exit code is 0; otherwise `fail` and 1, or the exit code in 5.5.
- R2.3 WHEN `consumer_repeat.py` or `phase.py` issues an argv not listed in 5.6 THEN the emulator returns exit 97 to it, and the rehearsal ends with `rehearsal_command_unsupported`.
- R2.4 WHEN a configuration ends, by any path THEN no host process and no broker container of that configuration remains.
- R2.5 WHEN a Job's `activeDeadlineSeconds` passes while its process runs THEN the process is ended with SIGKILL and its `wait-job` emulation returns 1.
- R2.6 WHEN the C04 C0 subject instance kills itself THEN the emulated `kubectl get pods` for its Job returns one pod with `status.phase` `Failed` and a `terminated` container state, so `ConsumerRepeats.instance_confirm_end` confirms the end, and the next instance is a new process under the same Job name.
- R2.7 Failure paths: 5.5, each with its exit code and report.
- R2.8 The live path is unchanged: `phase.py run-repeats`, `judge` and `candidate` issue the same argv as on the base commit; the existing tests in `infra/scripts/phase/tests/` pass unchanged.

### Pull request 3: `rehearsal-gate`

- R3.1 WHEN `scenario-rehearsal.yml` is dispatched on `main` THEN it runs 5.8's steps and its conclusion is `success` only when `rehearse` exits 0.
- R3.2 WHEN `scenario.yml` is dispatched for C01, C03, C10 or C04 and `require-rehearsal` exits other than 0 THEN no later step of job `probe` runs except those with `always()`, and those steps' conditions keep every Azure step of job `probe` from running, because `prepare` did not run; job `full-C3` decides `workload=false` because job `probe` published no image digests, so it applies no infrastructure and starts no worker. Job `full-C3` still logs in and runs its dispatch-end AKS stop (scenario.yml:579 and 763), as it does today after any failure of job `probe`.
- R3.3 WHEN it is dispatched for any other scenario THEN the gate prints `rehearsal_gate=not_applicable` and the job continues as on the base commit.
- R3.4 WHEN the runs list holds only runs that fail any of 5.8's five field conditions THEN the gate exits 1 with `rehearsal_gate=fail`.
- R3.5 The workflow and its copy are byte-identical; the SHA-256 that `B10AbruptWorkflowTests.BASE_WORKFLOWS` pins for `scenario.yml` (infra/scripts/phase/tests/test_workflow.py:857) is updated to the new file.

### Pull request 4: `fail-fast`

- R4.1 WHEN a consumer repeat's `verify` record has `wait` other than 0 (including null, because verify never ran) THEN each later repeat of that phase is skipped with `skip_repeat(repeat, "consumer_repeat_not_counted")`, which appends its usual six records (seven for C06, eight for C04 in phase C0), each `not_attempted` with that reason.
- R4.2 Precedence for a later repeat: `safety_stop`, then `consumer_repeat_not_counted`, then `orchestration_deadline`.
- R4.3 WHEN every repeat's `verify` record has `wait` 0 THEN all five repeats run as on the base commit.
- R4.4 WHEN fail-fast skips a repeat THEN `run()` returns 1, the judge, candidate, archive, delete and destroy steps run as for any `not_attempted` record, and the next configuration (job `full-C3`) still runs.
- R4.5 The rule applies to C01, C03, C04, C06, C10 and C18 in both phases, and to no other scenario.

### Pull request 5: `plan-walk`

- R5.1 docs/agents/factory.md "Plan template" gains, after `Repeats:`, the field: `Repeat timeline: <for each configuration, the timeline of one repeat from member start to verify, with each wait, kill, restart and load window in seconds, set against the verifier completion and counting rules it must meet, each cited by file and line>`.
- R5.2 The plan-pr skill's "Plan rules" gains rule 7: `7. **Repeat timeline.** When the plan sets or changes a scenario's configurations, kill or stop sequence, load duration or member windows, it states, per configuration, the timeline of one repeat from member start to verify, with each wait, kill, restart and load window in seconds, set against the verifier completion and counting rules it must meet, each cited by file and line.`
- R5.3 The plan-check skill's step 3 gains the sentence: `For a plan of a scenario, an item plan or a contract-grade plan under the plan-pr skill's "Plan rules" rule 7, check each inference in its repeat timeline against the cited verifier rules and the scenario's load and window values; an inference the sources do not support is a blocking finding.`

## 7. Invariants and safety rules

- No production image changes behaviour: pull requests 1 and 2 change no file under `charts/` and no production code path that runs when no host replaces it (R2.8; R1.2).
- The rehearsal reaches no Azure resource and holds no Azure credential (AGENTS.md hard safety rule 3). `scenario-rehearsal.yml` has no `environment`, no `id-token` and no secret (5.8).
- `scenario-rehearsal.yml` triggers only on `workflow_dispatch` (hard safety rule 8 allows an agent to add such a workflow; Hari merges it). No existing workflow's triggers change.
- A rehearsal result is never evidence. No file under `results/`, no expected outcome and no verdict changes. The report is not uploaded with phase evidence and the archive does not read it.
- Fail-fast changes no expected outcome, verdict rule or count: a skipped repeat is a `not_attempted` slot, which the judge already treats as incomplete (docs/operations/verifier-contract.md:128, J1).
- A01 keeps "attempts all five repeat slots" (docs/blueprint.md:652): pull request 4 changes only the consumer loop.

## 8. Test map

Standing fixture rule (plan-pr "Plan rules" rule 2), for pull requests 1, 2 and 4: when an existing test's fixture is rejected by a new check, the implementer does exactly one of (a) change the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; or (b) where invalid input is the test's purpose, keep the input and change the expected values to exactly what the plan's checks produce. The rule never permits removing a case, loosening an assertion or changing a check. The PR implementation notes list each change with the check that forces it; the cold review and Codex review check each listed change. Model: [#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567) point 2.

| Req | Test | Inputs | Expected |
|---|---|---|---|
| R1.1 | `Given_EachRoleBaseline_When_TransformApplied_Then_OnlyAuthenticationKeysChange` (one per test project) | the role's baseline from `AddParchwellKafka`, B = `127.0.0.1:19092` | removed set exactly = baseline keys starting `sasl.` or `ssl.` plus `enable.sasl.oauthbearer.unsecure.jwt`; `bootstrap.servers` = `127.0.0.1:19092`; `security.protocol` = `plaintext`; every other key equal |
| R1.2 | `Given_NoRehearsalVariable_When_HostRuns_Then_NoWorkerStarts` (three) | environment without `PARCHWELL_REHEARSAL_HOST` | no store file written; the host method returns and its test passes (not skipped) |
| R1.3 | `Given_C01Subject_When_EnrichmentHostRuns_Then_RegistrationHoldsTransformedSettings` (`Tier=Docker`) | LocalKafkaFixture, 32-partition topic, C01 C0 subject env | `registration.json` exists; `effective_settings` = T of plan settings |
| R1.4 | `Given_StorageCheck_When_EnrichmentHostRuns_Then_ResultOk` | temp store | stdout line `consumer_storage_check result=ok`; no file under the probe prefix |
| R1.5 | `Given_C01Repeat_When_LoadGenHostRuns_Then_CompletionWritten` (`Tier=Docker`, `Tier=Slow`) | LocalKafkaFixture, c01-consumer profile | `completion.json` exists; exit 0 |
| R1.6 | `Given_TransformedSettings_When_VerifierComparesConfiguration_Then_NoMismatch` and `..._OneSettingDiffers_Then_Mismatch` | store with two member registrations; second case changes `session.timeout.ms` from `30000` to `30001` | first: no `consumer_configuration_mismatch`; second: present |
| R1.7 | `Given_RoleExitCode_When_HostEnds_Then_ProcessExitCodeEqual` | host subprocess with a role stub ending 0, 1 and 124 | process exit 0, 1, 124 |
| R1.8 | `Given_AppendAtWrongPosition_When_Appended_Then_ConditionFails` | file of length 10; append at 9 and at 11 | both fail; append at 10 succeeds; file length 10 + appended bytes |
| R2.1, R2.2 | `test_rehearse_counts_each_configuration` (stdlib `unittest`, emulator with scripted hosts) | C04; scripted verify `wait` 0 and `result.json` both `complete_valid` for C0 and C1 | report `result` `pass`, two `counted`; exit 0 |
| R2.2 | `test_rehearse_fails_when_one_configuration_not_counted` | C0 counted; C1 verify `wait` 1, consumer `incomplete`, reasons `["consumer_commit_frontier_short"]` | C1 `not_counted`, `result` `fail`, exit 1 |
| R2.3 | `test_unsupported_argv` | argv `["kubectl", "exec", "x"]` | exit 97 to caller; report `failure` `rehearsal_command_unsupported`; exit 1 |
| 5.6 remap | `test_environment_paths_remapped` | env `{"A": "/app", "B": "/work/loadgen", "C": "/application", "D": "x"}`, configuration `C0`, job `j` | A = the host assembly directory; B = `<root>/C0/work/j/loadgen`, created; C and D unchanged |
| R2.4 | `test_configuration_cleanup_on_every_path` | success, host crash, unsupported argv | no live process; `docker rm -f` issued once per configuration |
| R2.5 | `test_active_deadline_kills` | Job deadline 2 s, host sleeps 10 s | SIGKILL; `wait-job` emulation returns 1 |
| R2.6 | `test_c04_instance_end_confirmed` | scripted subject exits by SIGKILL | pod JSON: one item, `status.phase` `Failed`, `terminated.exitCode` 137 (the emulator's value for a process ended by SIGKILL: 128 + 9), `instance_confirm_end` True, three processes under one Job name |
| R2.7 | `test_failure_names` | each 5.5 trigger | the named failure and its exit code |
| R2.8 | the existing suites `infra/scripts/phase/tests/test_phase.py`, `test_consumer_repeat.py`, `test_workflow.py` | unchanged files | pass |
| R3.2, R3.3, R3.4 | `RequireRehearsalTests` in `infra/scripts/phase/tests/test_phase.py` (`urllib.request.urlopen` patched) | (a) one run meeting all five conditions; (b) each of the five fields wrong in turn; (c) empty `workflow_runs`; (d) `URLError`; (e) body `[]`; (f) scenario `A01`, no request made | (a) exit 0, `rehearsal_gate=pass run=<id>`, one request whose URL and three headers equal 5.8's; (b), (c) exit 1 `rehearsal_gate=fail`; (d), (e) exit 1 `rehearsal_gate=unavailable`; (f) exit 0 `rehearsal_gate=not_applicable` |
| R3.2 | `test_rehearsal_gate_precedes_prepare` in `test_workflow.py` | scenario.yml | step `rehearsal` exists in job `probe` only, after `select`, before `terraform`, with no `if`; top-level permissions `actions: read`, `contents: read`, `id-token: write` |
| R3.2 | the existing `test_mirror_and_dispatch_contract` and `test_final_workload_predicates_and_exact_job_order` in `test_workflow.py`, updated | scenario.yml | the permissions assertion (test_workflow.py:132) expects `{'actions': 'read', 'contents': 'read', 'id-token': 'write'}`; the `probe` step-ID list (test_workflow.py:309) is the base list with `rehearsal` inserted after `select`; every other assertion of both tests unchanged |
| R3.1 | `test_rehearsal_workflow_contract` in `test_workflow.py` | scenario-rehearsal.yml | only trigger `workflow_dispatch`; choice options exactly `C01`, `C03`, `C10`, `C04`; `run-name` exact; no `environment`, `id-token` or `secrets.`; copy byte-identical |
| R3.5 | `test_mirror_and_all_preexisting_workflows_unchanged` | updated hash | pass |
| R4.1, R4.4 | `test_uncounted_repeat_skips_the_rest` in `test_consumer_repeat.py` | C01 C0; repeat 1 verify wait exit 1 | repeats 2-5: 6 records each, `not_attempted`, reason `consumer_repeat_not_counted`; `run()` returns 1 |
| R4.1 | same, C04 C0 | repeat 2 verify wait exit 124 | repeats 3-5: 8 records each; repeat 1 and 2 as run |
| R4.1 | same, verify not attempted | repeat 1 readiness not observed (verify `wait` null) | repeats 2-5 skipped with `consumer_repeat_not_counted` |
| R4.2 | `test_safety_stop_wins_over_fail_fast` | repeat 1 verify fails and a safety stop is set | repeats 2-5 reason `safety_stop` |
| R4.3 | the existing `test_every_command_succeeds` | unchanged | unchanged |
| R5.1, R5.2, R5.3 | `npm run check:docs` | changed docs | no new warning |

## 9. Deployment assumptions

Each is evidenced from a document or recorded output, not from a live connection, and none is idle-versus-load sensitive (plan-pr "Plan rules" rule 3).

- D1 Docker runs on the `ubuntu-24.04` hosted runner. Evidence: docs/engineering/dotnet-verification.md:181 cites the runner image readme listing Docker Server 28.0.4; `Tier=Docker` tests already run in `dotnet-verification.yml`. The image version is not pinned, so this stays an assumption; a missing daemon fails the rehearsal with `rehearsal_docker_unavailable`, which fails closed.
- D2 Docker runs in an agent cloud session through `.claude/hooks/start-dockerd.sh` (docs/engineering/dotnet-verification.md:83). No offline test covers it; it is listed as Q8 until Hari accepts it.
- D3 `install-tools.sh <dir> ci` downloads its pinned `helm` and PyYAML wheel from `get.helm.sh` and `files.pythonhosted.org` (infra/scripts/lifecycle/install-tools.sh:23, 31, 114-129). It does so in CI already; in an agent session the network policy may refuse it. No offline test covers it; it is listed as Q8 until Hari accepts it.
- The probe runner (`vars.PARCHWELL_RUNNER_LABEL`, scenario.yml:63) needs Python 3 with `urllib` only, as dispatch-state.py does on the sweeper's runner (sweeper.yml:112-113); the gate's first real call is the first scenario.yml dispatch of C01, C03, C10 or C04 after pull request 3 merges. A failure there fails closed before any Azure step of job `probe`.

## 10. Plan-check questions

(a) Effort that scales with a number unknown at planning time: the rehearsal itself is bounded, one repeat per configuration, each Job by its deadline and the workflow by its 120-minute timeout. One loop is not: rerunning pull request 2's acceptance rehearsal after a fix. Cap: at most two C01 rehearsal runs and one C04 rehearsal run in pull request 2's session; exhaustion action: `push -wip and hand off to the next session`.

(b) Stricter than a parent plan: there is no parent plan. Against the issue body: the rehearsal requires the counted rule of the verifier (root and consumer `complete_valid`), which is the issue's `complete_valid`, stated for consumer pairs as docs/operations/verifier-contract.md:112-113, 128 states it. It covers four scenarios, not every scenario; Q2 asks Hari.

(c) Tests depending on code, data or behaviour neither on `main` nor in the pull request: pull request 2's tests depend on pull request 1's hosts only through 5.3's contract and run with scripted hosts; pull request 3's gate depends on GitHub's runs API, whose fields are cited in section 14; its tests use fakes of that documented shape. Its first real call is the first scenario.yml dispatch of C01, C03, C10 or C04 after pull request 3 merges (section 9). That `actions: read` lets `GITHUB_TOKEN` list runs is inferred (section 14); the sweeper already lists runs with `actions: read` (sweeper.yml:7-9, 112-113). The rehearsal's real runs depend on D1 to D3.

(d) Routes:

| Route | Evidence it accepts the change |
|---|---|
| `.NET verification` and its `dotnet-tests` legs (.github/workflows/dotnet-verification.yml:15-63, 124-166) | the report check rejects a skipped test (scripts/dotnet-verification.proj:42, 56); the host methods return and pass without `PARCHWELL_REHEARSAL_HOST` (R1.2), so the legs run them as passing no-ops; new `Tier=Docker` tests run in the existing project legs as CT1 to CT4 do; new classes run in shard `rest` without a shard line (scripts/dotnet-test-shards.tsv:2-3) |
| `check-loadgen-host.sh` (dotnet-verification.yml:218-220) | the default `BuildHost` path (src/Parchwell.LoadGen/Program.cs:302-303) is unchanged under section 7's first invariant |
| `check-offline.sh` `check_workflows` (infra/scripts/lifecycle/check-offline.sh:72-119, 152) | the new workflow is not in `expected_triggers`, has no `parchwell-scenarios` job and no pull-request trigger; scenario.yml's triggers do not change; actionlint runs on every workflow |
| `lifecycle-verification` (dotnet-verification.yml:167, 209-211) | `unittest discover -s infra/scripts/tests` loads `infra/scripts/phase/tests/test_*.py` through test_phase_bridge.py:5-9; the new tests are stdlib `unittest` in that directory |
| Architecture tests: fixed project set (tests/Parchwell.ArchitectureTests/FoundationTests.cs:22-27, 84-92) and service references (ProjectModel.cs:58-67) | no project, no ProjectReference and no package is added; each host lives in its role's existing test project |
| Kafka coverage scripts (scripts/verify-kafka-coverage.sh:17-20, scripts/kafka-coverage.config) | they measure only `Parchwell.Kafka.dll` through `Parchwell.Kafka.Tests`, which this split does not change |
| `test_workflow.py` contract tests (lines 105-142, 272, 307, 338, 346, 857, 987) | pull request 3 updates the hash (R3.5) and adds tests; on the base commit the permissions assertion at test_workflow.py:132 and the `probe` step-ID list at test_workflow.py:309 reject the change; the section 8 row for them updates exactly those two expected values; `test_job_topology_routing_and_main_guards` still holds, because `select` stays at index 2 (test_workflow.py:167-168) |
| The scenario workflow on Azure (scenario.yml) | pull request 3 changes it (R3.2-R3.5); pull request 4 changes the consumer loop it calls (R4.1-R4.5), with the judge's `not_attempted` handling at verifier-contract.md:128 and archive's at infra/scripts/phase/archive.py:754-789 and 1900-1939 accepting a new reason string |
| Docs advisory (`npm run check:docs`) | advisory; run in each pull request |

## 11. Acceptance commands

| PR | Command | Evidence |
|---|---|---|
| 1 | `./scripts/verify-dotnet.sh --project Parchwell.Enrichment.Tests`, `--project Parchwell.LoadGen.Tests`, `--project Parchwell.Verifier.Tests` | exit 0; the new tests listed in the run |
| 1 | `./scripts/verify-kafka-coverage.sh` | exit 0 |
| 2 | `python3 -m unittest discover -s infra/scripts/tests -p 'test_*.py'` | exit 0 |
| 2 | `dotnet build Parchwell.slnx -c Release && PARCHWELL_SCENARIO=C01 PARCHWELL_REHEARSAL_ROOT=<scratch>/c01 PARCHWELL_REHEARSAL_BUILD=Release python3 infra/scripts/phase/phase.py rehearse` | the report; C01 is published and expected `pass`. A `fail` is a finding: the PR description records the report and the pull request is not opened until the cause is known to be the harness or the rehearsal (section 12) |
| 2 | the same for C04 at the base-commit definition | the report, recorded in the PR description. The issue predicts C0 `not_counted` with `consumer_commit_frontier_short` and C1 `counted` (the #651 diagnosis, comment 7437798334). Either outcome is recorded; a C0 `counted` is reported on the issue, because the gate would then not have caught the C04 cause. It does not block the merge |
| 3 | dispatch `scenario-rehearsal.yml` on `main` for C01 after merge | a run whose conclusion is `success`; recorded on the issue. Agents may dispatch it: it uses no `parchwell-scenarios` environment (AGENTS.md hard safety rule 8) |
| 3 | `cmp .github/workflows/scenario.yml docs/operations/workflows/scenario.yml.txt` and the same for the new workflow | exit 0 |
| 4 | `python3 -m unittest discover -s infra/scripts/tests -p 'test_*.py'` | exit 0 |
| 5 | `npm run check:docs` | no new warning |

## 12. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract in section 5, a requirement in section 6, or the scope in section 13; when a host needs a `public` API change or a change to a production code path that runs without a host; when a replacement in 5.3 cannot be made without a new project, ProjectReference or package; or when D3's download is refused. A C01 rehearsal `fail` in pull request 2 whose cause is in production code or a scenario definition, not in the hosts or the emulator, is a finding for Hari, not a fix in this split.

## 13. Scope

Files allowed to change:

- Pull request 1: new files under `tests/Parchwell.LoadGen.Tests/Rehearsal/`, `tests/Parchwell.Enrichment.Tests/Rehearsal/`, `tests/Parchwell.Verifier.Tests/Rehearsal/`; `src/Parchwell.Enrichment/Program.cs` and `src/Parchwell.Verifier/Program.cs` for `internal` seams only (5.3); `src/Parchwell.LoadGen/Program.cs` and `src/Parchwell.LoadGen/Run/**` for `internal` seams only; `scripts/dotnet-test-shards.tsv` only if a new test class needs a shard; `docs/operations/rehearsal.md` (new: the contracts of 5.1 to 5.3 for operators, citing this plan).
- Pull request 2: `infra/scripts/phase/rehearsal.py` (new), `infra/scripts/phase/phase.py` (the `rehearse` entry in `main`, loaded as the smoke modules are, phase.py:1820-1830), `infra/scripts/phase/tests/test_rehearsal.py` (new), `docs/operations/rehearsal.md`.
- Pull request 3: `.github/workflows/scenario-rehearsal.yml` (new), `docs/operations/workflows/scenario-rehearsal.yml.txt` (new), `.github/workflows/scenario.yml`, `docs/operations/workflows/scenario.yml.txt`, `infra/scripts/phase/phase.py` (`require-rehearsal`), `infra/scripts/phase/tests/test_phase.py`, `infra/scripts/phase/tests/test_workflow.py`, `docs/operations/rehearsal.md`, and `docs/blueprint.md` ADR-016 and ADR-023, each gaining one paragraph: ADR-016, that the rehearsal of `docs/operations/rehearsal.md` runs whole consumer configurations against the local broker, tests harness and design only, and is never evidence; ADR-023, that `scenario.yml` refuses a dispatch of C01, C03, C10 or C04 unless a `scenario-rehearsal.yml` run on the same commit succeeded.
- Pull request 4: `infra/scripts/phase/consumer_repeat.py`, `infra/scripts/phase/tests/test_consumer_repeat.py`, `docs/operations/consumer-workflow.md` (the repeat-skip bullets at lines 16, 51 and 52 gain the new reason and its precedence).
- Pull request 5: `docs/agents/factory.md` ("Plan template" only), `.agents/skills/plan-pr/SKILL.md` ("Plan rules" only), `.agents/skills/plan-check/SKILL.md` (step 3 only).

Paths that must not change: `charts/`, `infra/ephemeral/`, `infra/persistent/`, `infra/cluster/`, `scenarios/` (definitions and expected outcomes), `results/`, every `*.csproj`, `Directory.*.props`, `Parchwell.slnx`, `AGENTS.md`, `CLAUDE.md`, every other workflow, and `src/Parchwell.Kafka/` (T lives in the test projects).

Out of scope: rehearsal of C18 and C06 (pod delete and watch streams), of A01, B04, B10 and the batch kinds; a judge run in the rehearsal; fail-fast for A01 and non-consumer scenarios.

## 14. Sources

Tools: `curl` of the pinned raw file and of GitHub's documentation API, and a web-fetch subagent, all on 2026-12-05; the two Kafka sources below came from the plan check of r1 and were read again by this session with `curl` on 2026-12-05.

- librdkafka v2.16.0 CONFIGURATION.md, https://github.com/confluentinc/librdkafka/blob/v2.16.0/CONFIGURATION.md: `auto.offset.reset` "Action to take when there is no initial offset in offset store or the desired offset is out of range: ... 'largest','latest' - automatically reset the offset to the largest offset" (line 206); `session.timeout.ms` "If no hearts are received by the broker for a group member within the session timeout, the broker will remove the consumer from the group and trigger a rebalance. The allowed range is configured with the **broker** configuration properties `group.min.session.timeout.ms` and `group.max.session.timeout.ms`." (line 131). The plan relies on these only to explain why the C04 cause is not specific to Event Hubs, and to set the local broker's range explicitly (5.7).
- GitHub REST, "List workflow runs for a workflow", https://docs.github.com/en/rest/actions/workflow-runs: `head_sha` "Only returns workflow runs that are associated with the specified head_sha"; `status` "Can be one of: ... `success` ..."; response schema "Same response schema as List workflow runs for a repository", whose run object has required `display_title`, `head_sha`, `path` and `conclusion`.
- GitHub, "Permissions required for fine-grained personal access tokens", https://docs.github.com/en/rest/authentication/permissions-required-for-fine-grained-personal-access-tokens, "Repository permissions for Actions": `GET /repos/{owner}/{repo}/actions/workflows/{workflow_id}/runs` needs `read`. That `GITHUB_TOKEN` `actions: read` grants this permission is inferred from the workflow-syntax page's `permissions` table, which lists `actions: read|write|none`; it is not stated for this endpoint.
- GitHub workflow syntax, https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax, `run-name`: "The name for workflow runs generated from the workflow ... This value can include expressions and can reference the `github` and `inputs` contexts."
- Confluent Platform 7.5, "Docker Image Configuration Reference", section "Kafka configuration", https://docs.confluent.io/platform/7.5/installation/docker/config-reference.html, read 2026-12-05 with a web-fetch tool: for the cp-kafka image, "Prefix Kafka component properties with KAFKA_", "Convert to upper-case." and "Replace a period (.) with a single underscore (_)."
- Apache Kafka 3.5.2 source, core/src/main/scala/kafka/admin/ConfigCommand.scala line 777, https://github.com/apache/kafka/blob/3.5.2/core/src/main/scala/kafka/admin/ConfigCommand.scala, read 2026-12-05 with curl: "List all configs for the given topic, broker, or broker-logger entity (includes static configuration when the entity type is brokers)". The same version's KafkaConfig.scala lines 161-162 default the two properties to 6000 and 1800000. That cp-kafka 7.5.12 ships Apache Kafka 3.5 is inferred from the Confluent 7.5 version line, not read.
- Repository files at the base commit, each cited where used.
- Issue #651 comment 7437798334 (the C04 C0 diagnosis), read as data.

The rehearsal makes no claim about Event Hubs, so no Event Hubs page is relied on.

## 15. Open questions for Hari

- Q1 Design. Approve section 3's design (the live repeat code with a command emulator and test-project hosts), or choose (B) a local mode in the production workers or (C) a C# copy of the repeat sequence.
- Q2 Scope of the rehearsal. Approve C01, C03, C10 and C04 for this issue, with C18 and C06 deferred (section 16), and A01, B04, B10 and the batch kinds out of the gate.
- Q3 Gate reach (the issue's third open point). The gate as planned applies to every dispatch of C01, C03, C10 and C04, published scenarios and smoke run kinds included. Approve, or name the exemptions.
- Q4 Gate form. Approve a technical gate in `scenario.yml`, which adds `actions: read` to the token of a workflow that reaches Azure, or choose a process rule only (the control session links a passing rehearsal run before dispatch), which leaves `scenario.yml` unchanged.
- Q5 Fail-fast forfeits later repeats. The expected outcomes of C01, C04, C06 and C18 contain rules decided by "at least one counted repeat" (for example scenarios/C04/expected.yaml, H1 `contradicted_when` and `committed_never_processed`). Stopping a configuration after its first uncounted repeat means a contradiction or finding that a later repeat would show is never observed. Approve fail-fast for all six consumer scenarios (R4.5), or limit it.
- Q6 Fail-fast trigger and reach. The trigger is the verify Job's wait exit (0 only for root and consumer `complete_valid`, verifier-contract.md:488 and 128); a `collect_error` after a wait exit of 0 does not trigger it. The next configuration still runs, as the issue says "stops a configuration". Approve, or ask that C1 be skipped after a C0 fail-fast (that needs a `scenario.yml` change).
- Q7 Plan walk. Approve R5.1 to R5.3's literal text. The issue says "the plan states" without limiting the kind of plan. A field in the item-plan template alone would not reach a contract-grade plan that sets a scenario's run design, such as `items/651/plan-c04-run.md` on branch `claude/651-plan`, so R5.2 adds the rule for contract-grade plans too. Approve, or limit it to item plans.
- Q8 Deployment assumptions D2 and D3. Pull request 2's acceptance rehearsals need Docker in the agent session and the pinned `helm` and PyYAML downloads through the session's network policy. Neither has an offline test. Accept both by name, or direct that pull request 2's acceptance rehearsals run only through `scenario-rehearsal.yml` after pull request 3 merges (pull request 2 then merges on its unit tests alone).
- Q9 Fail-fast beyond consumer scenarios. Issue item 2 does not limit fail-fast to consumer scenarios. A01 is excluded by docs/blueprint.md:652 ("attempts all five repeat slots"). No authority read excludes B04 or B10. The plan covers the six consumer scenarios only, with B04 and B10 deferred (section 16), because their repeats run through `phase.py`'s generic loop and the B10 loop, whose behaviour after a failed verify is pinned by existing tests (test_phase.py:1274, `test_failed_mode_continues`). Approve the deferral, or ask for B04 and B10 in this split.

## 16. Deferred work

- Rehearsal of C18 and C06. Evidence: their stop paths use `pod_watch.Watch` and `LogStream`, which start `kubectl --watch` and `kubectl logs -f` outside `Phase.run` (consumer_repeat.py:439-485). Not on the verdict path of this issue: the decision names C04. Responsible: a later plan on this issue or a new issue, after pull request 2 merges. Prerequisite: pull request 2. Completion evidence: a `pass` report for each. Gate it blocks: R3 would then add C18 and C06 to the gate list. Workload bound: one plan. Exhaustion action: record the gap and continue.
- Rehearsal of non-consumer scenarios (A01, B04, B10, the batch kinds). Same fields as above, except that it needs its own emulation of `phase.py`'s non-consumer modes; not planned until Hari asks.
- Fail-fast for B04 and B10 (Q9). Evidence: their repeats run through `Phase.run_repeats`'s generic comprehension (phase.py:856) and `run_b10_repeats`, not the consumer loop. Not on the verdict path of this issue's decision. Responsible: a later plan on this issue if Hari asks under Q9. Prerequisite: none. Completion evidence: tests of the stop in those loops. Gate it blocks: none. Workload bound: one plan. Exhaustion action: record the gap and continue.
