# Rehearsal and fail-fast: contract-grade plan (issue #736)

Revision: r4. Base commit: `27e8dc70825ed79bee03b54bbc0663f92d7070a0` (`main`).

This plan adds a local rehearsal of a consumer scenario's configurations, a dispatch gate that requires a passing rehearsal, a fail-fast stop for consumer repeats on Azure, and a repeat-timeline rule for scenario plans. It is a split of six pull requests, ordered so the rehearsal (issue item 1) lands first. Nothing here tests Event Hubs or Kubernetes: a rehearsal result is never evidence, and nothing in `results/` cites it.

## 1. Goal and authority

Goal: find, before an Azure dispatch, the defects of a consumer scenario's design, workers and repeat sequence that show on execution against a Kafka broker, and bound the cost of a defect that only Azure shows to one repeat per configuration. Kubernetes behaviour (pod security settings, resource limits, real pod status) is emulated, not rehearsed (5.6).

Authority, in creation order:

- Issue #736 body (author `haripraghash-bot`, `MEMBER`): proposal items 1 to 3 and three open points.
- [Decision 7437946136](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/736#issuecomment-7437946136): proceed; plan approval stays with Hari; item 1 lands first where possible.
- [Decision 7439120105](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/736#issuecomment-7439120105), answering handoff 7438482470 on r2: points 1 to 8, applied as listed below.
- [Decision 7439387174](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/736#issuecomment-7439387174), answering handoff 7439380887 on r3: points 1 to 4, applied as listed after the first table. It was recorded by the issue 651 control session from Hari's instruction to proceed, and it states that each choice is the check's recommended option and that none accepts a risk or relaxes a gate. Whether it records Hari's own choice is for Hari to confirm; his approval of r4, which the decision reserves to him, does that either way.

Plan comments and `## Plan check` comments are not authority. `scripts/decision-log.py --issue 736` exits 0 at the snapshot. The issue has no parent items.

How r3 and r4 apply decision 7439120105:

| Point | Applied in |
|---|---|
| 1, production protocol, SASL_SSL broker with OAUTHBEARER; settle the bootstrap-suffix question | 3, 5.1, 5.3, 5.7; section 2 settles the suffix question |
| 2, finding 2 (broker start) | 5.7 |
| 2, finding 3 (mutation qualification) | 5.3, 13, 11, R1.9 |
| 2, finding 5 (Hari merges pull requests 2 and 4) | 4 |
| 2, finding 6 (rule once) | R5.1, R5.2 |
| 2, finding 7 (cap on the post-merge dispatch) | 10 (a), 11 |
| 2, finding 8 (360-minute timeout) | 5.8 |
| 3, plan-text findings for implementation | finding 9 (D3 text) and the two P2s are applied in this revision; finding 4's row is not carried, because point 6 changes the rule it presupposed (section 8, R4.1) |
| 4, Q1, Q2, Q4, Q6, Q7 as recommended | 3, 13, 5.8, R4.1, R5 |
| 5, Q3 gate reach | R3.2, R3.3 |
| 6, Q5 fail-fast on the first repeat only | R4.1 to R4.3 |
| 7, Q8 | section 9: the plan no longer depends on D2 or on D3 in an agent session, so it does not act on point 7's risk acceptance (see below) |
| 8, Q9 deferred | 16 |

How r4 applies decision 7439387174:

| Point | Applied in |
|---|---|
| 1, image references | 5.6 |
| 2, `docker cp` and the render test | 5.7, R2.9, R2.10, section 8, section 9 |
| 3, split of pull request 3 into 3a and 3b | 4, 6, 8, 10, 11, 13 |
| 4, findings 4 to 6 of check 7439369800 and its P2 | 11 (rows of pull request 1), 16, 5.6 |

Point 7 of decision 7439120105 accepts deployment assumptions D2 and D3 by name. docs/agents/factory.md "Item lifecycle" step 3 requires a decision that accepts a risk by name to carry the line `Confirmation: thumbs-up required` and a thumbs-up from `haripraghash` before any session acts on it; decision 7439120105 has no such line. r4 therefore takes point 7's own alternative: pull request 2's acceptance rehearsals run through `scenario-rehearsal.yml` after pull request 3a merges, and a local rehearsal in an agent session is diagnostic only. No requirement or acceptance command of r4 depends on D2, or on D3 in an agent session; pull request 1's local acceptance runs `--tier fast` (section 11).

## 2. What runs locally today, and the bootstrap-suffix question

Read on `main` at the base commit. Nothing of a consumer scenario's pipeline runs end to end against a local broker today:

- Every worker builds its Kafka client with `sasl_ssl` and OAUTHBEARER, `bootstrap.servers` `<namespace>.servicebus.windows.net:9093`, and a token from `WorkloadIdentityCredential` (src/Parchwell.Kafka/Configuration/KafkaRequiredInput.cs:17-20; src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs:47-64).
- Every worker writes its evidence to Azure Blob over HTTPS with a workload identity (src/Parchwell.Enrichment/ConsumerProcessing/BlobConsumerRecordStore.cs:11-66; src/Parchwell.LoadGen/Program.cs:401-420; src/Parchwell.Verifier/Program.cs:358-370). All three hosts also register Azure Monitor telemetry and a native-monitoring Blob store.
- The repeat sequence is `infra/scripts/phase/consumer_repeat.py`. It issues every external action as an argv list through `Phase.run` (infra/scripts/phase/phase.py:364-375).

What exists: the broker image `confluentinc/cp-kafka:7.5.12@sha256:997883c60e6f1207fb5f779c7a8fdae57312a17f446fd5ea3eb8b73f52d4a1cf`; a SASL_SSL broker with OAUTHBEARER and an unsecured-token validator, started from a properties file with `kafka-server-start` (tests/Parchwell.Verifier.Tests/Component/OAuthKafkaFixture.cs:25-99); a test that runs the production OAuth factory, refresh handler and verifier session against it with only a synthetic `IKafkaTokenProvider`, `BootstrapServers` and `SslCaPem` changed (tests/Parchwell.Verifier.Tests/Component/VerifierOAuthComponentTests.cs:37-55, 158-169); DI seams registered with `TryAdd` in each host; the argv fakes of the existing tests (infra/scripts/phase/tests/test_consumer_repeat.py:43-92); and the precedent of starting a built test assembly as a subprocess with `dotnet <assembly> -class <class>` (tests/Parchwell.Verifier.Tests/Support/B10AbruptVerifyEvidence.cs:173-183).

Broker names. The start line names each broker `sasl_ssl://<host>:<port>/<id>` from broker metadata (src/Parchwell.Verifier/StartLine/BrokerInventoryCodec.cs:33), and check 24 requires those names among the producer's statistics broker keys (src/Parchwell.Verifier/VerifyRun/Judgement/StatisticsChecks.cs:139-151). librdkafka prefixes the protocol for every broker that is not plaintext or logical (librdkafka v2.16.0 src/rdkafka_broker.c:203-214). With a SASL_SSL listener advertised as `127.0.0.1:<port>`, both sides name the broker `sasl_ssl://127.0.0.1:<port>/1`.

The bootstrap-suffix question (decision 7439120105 point 1). Three places read a bootstrap value:

- The producer's setting metadata comes from the configuration catalogue built from `NamespaceName` (src/Parchwell.LoadGen/Run/Execution/RunSessionFactory.cs:57-64), and src/Parchwell.LoadGen/Run/Evidence/RunEvidenceReader.cs:723-729 requires `<label>.servicebus.windows.net:9093`.
- The consumer member writes its registration, with every key of its configuration, at src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingWorker.cs:55, before the consumer factory builds the client at line 65.
- The verifier compares each member's registered settings, including `bootstrap.servers`, with the plan's settings and with its own consumer configuration's `BootstrapServers` (src/Parchwell.Verifier/VerifyRun/Consumer/Judgement/ConsumerJudgement.cs:147-151; src/Parchwell.Verifier/Program.cs:204), and flags any key on one side only.

So the rehearsal changes no recorded and no compared setting: it gives every worker the synthetic namespace `rehearsal` and applies its transform only where a client object is built (5.1). The recorded value is `rehearsal.servicebus.windows.net:9093` everywhere, which line 725's suffix check accepts and which the verifier compares with itself. No verifier judgement seam is needed.

## 3. Design

The rehearsal runs the live repeat code, not a copy of it. A new Python module replaces `Phase.run` with a local command emulator, as the existing tests replace it with fakes, and calls `ConsumerRepeats` for one repeat per configuration. The emulator runs `helm template` for real against the real chart, reads each rendered Job, and starts the matching role as a local process: a host class in that role's existing test project, launched as `dotnet <test assembly> -class <host class>`. The host builds the production worker through its existing seams, with the production protocol against the local broker, a synthetic token, and a file store in place of Blob. Production images and their code paths do not change.

The rehearsal reaches C01, C03, C10 and C04 (decision 7439120105 point 4, Q2). C18 and C06 are deferred (section 16).

## 4. Pull requests, in order

| # | Short name | What | Item | Merged by |
|---|---|---|---|---|
| 1 | `rehearsal-hosts` | Four host classes in the existing test projects, the file store, the transform, the qualification renewal | 1 | Hari |
| 2 | `rehearsal-runner` | `phase.py rehearse`: the command emulator, the local broker, one repeat per configuration, the report | 1 | Hari (decision 7439120105 point 2) |
| 3a | `rehearsal-workflow` | `scenario-rehearsal.yml` and the ADR-016 paragraph | 1 | Hari |
| 3b | `rehearsal-gate` | the gate step in `scenario.yml` and the ADR-023 paragraph; opened only after a recorded C01 rehearsal `pass` on `main` | 1 | Hari |
| 4 | `fail-fast` | Stop a consumer configuration on Azure when its first repeat is not counted | 2 | Hari (decision 7439120105 point 2) |
| 5 | `plan-walk` | A repeat-timeline field and the plan rule and check that use it | 3 | Hari |

Pull requests 1, 2, 3a and 3b depend on each other in that order. Pull request 3b is opened only after a `scenario-rehearsal.yml` run on `main` for C01 has concluded `success` and the run's link is recorded in a comment on the issue (decision 7439387174 point 3); until then nothing blocks an Azure dispatch. Pull requests 4 and 5 depend on none of the others; they come after 3a because decision 7437946136 orders item 1 first. Each pull request merges green on its own. Pull requests 1, 3a, 3b and 5 touch Hari-only paths. Pull requests 2 and 4 touch only unowned paths but wait for Hari's merge (decision 7439120105 point 2): the implementing session enables no auto-merge and does not enqueue them.

Size, each an estimate under AGENTS.md hard safety rule 11, made on 2026-12-05 from the files read for this plan, not measured: pull request 1, about 1400 changed lines in about 18 files, plus the regenerated qualification file; pull request 2, about 1300 lines in about 6 files; pull request 3a, about 250 lines in about 5 files; pull request 3b, about 250 lines in about 7 files; pull request 4, about 200 lines in 3 files; pull request 5, about 20 lines in 3 files. Size is reported, not enforced.

## 5. External contracts

### 5.1 The transform T and the synthetic token (pull request 1)

T takes a librdkafka configuration and two inputs, the local bootstrap address `B` and the rehearsal CA certificate in PEM form `P`, and returns a new configuration with `bootstrap.servers` = `B` and `ssl.ca.pem` = `P`. Every other key and value is unchanged; `security.protocol` stays `sasl_ssl`, `sasl.mechanism` stays `OAUTHBEARER`, and certificate and hostname verification stay on.

T is applied to a copy of the configuration at the moment a Kafka client object is built, and nowhere else. No recorded setting, registration, setting metadata or compared value sees T's output (section 2).

The token provider: every host replaces the `IKafkaTokenProvider` registration (and, in the verifier, `VerifierKafkaTokenProvider`, src/Parchwell.Verifier/Common/Kafka/VerifierKafkaTokenProvider.cs) with one that returns an unsecured token: header `{"alg":"none"}`, payload `{"sub":"rehearsal-workload-client","exp":<now + 30 minutes, Unix seconds>}`, each base64url without padding, joined as `<header>.<payload>.`, expiring at that `exp`. This is the form of VerifierOAuthComponentTests.cs:158-169. The production OAuth factory, refresh handler and token install run unchanged.

### 5.2 The file store (pull request 1)

The store root is the directory named by `PARCHWELL_REHEARSAL_STORE`. A blob named `N` in container `K` is the file `<root>/K/N`, with `/` in `N` as a directory separator. A block-blob upload writes the whole file; an upload with an if-none-match condition fails when the file exists. An append with an expected append position fails unless the file length equals that position, then appends. A list with prefix `X` returns every file under `<root>/K/` whose relative name starts with `X`, in ordinal order. A delete removes the file. Each host implements the store interfaces it uses over this layout, so a file one host writes is what another reads. The native-monitoring store is a file store too, under container `native-monitoring`, so statistics capture runs as in production.

### 5.3 The hosts (pull request 1)

| Host class | Test assembly | Role |
|---|---|---|
| `Parchwell.LoadGen.Tests.Rehearsal.LoadGenRehearsalHost` | `Parchwell.LoadGen.Tests.dll` | load generator |
| `Parchwell.Enrichment.Tests.Rehearsal.EnrichmentRehearsalHost` | `Parchwell.Enrichment.Tests.dll` | consumer member (`--consumer-processing`) and storage check (`--consumer-storage-check`) |
| `Parchwell.Verifier.Tests.Component.Rehearsal.VerifierRehearsalHost` | `Parchwell.Verifier.Tests.dll` | verifier modes `start-line` and `consumer-verify` (`Verifier__Mode`) |
| `Parchwell.Verifier.Tests.Component.Rehearsal.RehearsalCertificateHost` | `Parchwell.Verifier.Tests.dll` | writes the rehearsal key and certificate |

The verifier's two host classes live under `tests/Parchwell.Verifier.Tests/Component/`, which the mutation runtime check excludes from its inputs (tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py:375).

Each host class has one test method, `Given_RehearsalHost_When_Started_Then_RunsRoleOrReturns`. When `PARCHWELL_REHEARSAL_HOST` is not `1`, the method returns at once and the test passes, with no worker started and no connection opened. It never reports skipped, because the .NET verification report check fails a skipped test (scripts/dotnet-verification.proj:42 and 56); tests/Parchwell.LoadGen.Tests/Host/B10TimeoutEvidenceExportTests.cs:22-23 uses the same form.

Variables, in addition to the rendered container environment:

| Variable | Value |
|---|---|
| `PARCHWELL_REHEARSAL_HOST` | `1` |
| `PARCHWELL_REHEARSAL_BOOTSTRAP` | `127.0.0.1:<port>` of the local broker (B) |
| `PARCHWELL_REHEARSAL_CA` | absolute path of the certificate PEM file (P's source) |
| `PARCHWELL_REHEARSAL_STORE` | absolute path of the store root |
| `PARCHWELL_REHEARSAL_ARGS` | a JSON array of strings: the rendered container's `args` |
| `PARCHWELL_REHEARSAL_CERTIFICATE_DIR` | certificate host only: the directory it writes to |

The certificate host writes `key.pem` (PKCS#8 private key, RSA 2048) and `ca.pem` (a self-signed certificate, subject `CN=localhost`, subject alternative names DNS `localhost` and IP `127.0.0.1`, basic constraints CA true, valid from 1 minute before now for 12 hours), the shape of OAuthKafkaFixture.cs:27-36.

With `PARCHWELL_REHEARSAL_HOST` = `1`, a role host builds the role's production host or worker with these replacements and no others:

1. T at client build: the Enrichment consumer factory (registered with `TryAdd`, src/Parchwell.Enrichment/Program.cs:277-295), the LoadGen producer factory delegate (src/Parchwell.LoadGen/Program.cs:428-439, replaceable through `configureTestServices` at line 457), and the verifier's Kafka session factory and committed-offset reader (src/Parchwell.Verifier/Common/Kafka/VerifierKafkaSessionFactory.cs; src/Parchwell.Verifier/VerifyRun/Consumer/Offsets/ConsumerCommittedOffsetReader.cs), through their existing internal constructors or a seam in src/Parchwell.Verifier/Program.cs.
2. The synthetic token provider of 5.1.
3. The file store for every Blob store the role uses, native monitoring included.
4. No Azure Monitor telemetry registration.
5. The workload-identity inputs (`AZURE_TENANT_ID`, `AZURE_CLIENT_ID`, `AZURE_FEDERATED_TOKEN_FILE`) set to the synthetic values `rehearsal-tenant`, `rehearsal-workload-client` and the path `<PARCHWELL_REHEARSAL_STORE>/rehearsal-token-file` (an empty file the host creates; no worker reads it, because item 2 replaces the token provider), so the production validators run unchanged.

The load generator's worker admission check (src/Parchwell.LoadGen/Run/Execution/IWorkerAdmission.cs:14-27) runs unchanged on the production configuration. The real self-signal of the consumer is kept, so a C04 subject instance ends by SIGKILL of its host process. The host ends the process with `Environment.Exit(code)`, where `code` is the exit code the production entry point returns for the same run.

Where a replacement needs a seam that does not exist, the implementer adds an `internal` seam that leaves production behaviour unchanged when not used, in the style of LoadGen's `registerTelemetry` parameter (src/Parchwell.LoadGen/Program.cs:305-306, 342-352), in these files only: src/Parchwell.Enrichment/Program.cs, src/Parchwell.LoadGen/Program.cs, src/Parchwell.Verifier/Program.cs.

### 5.4 The rehearsal command (pull request 2)

`<python> infra/scripts/phase/phase.py rehearse`, where `<python>` is a Python 3.12 with PyYAML 6.0.3 and `helm` 4.3.1 is on `PATH` (both as `install-tools.sh <dir> ci` provides them), with:

| Variable | Meaning |
|---|---|
| `PARCHWELL_SCENARIO` | one of `C01`, `C03`, `C10`, `C04` |
| `PARCHWELL_REHEARSAL_ROOT` | an empty or absent directory; the rehearsal's whole working tree |
| `PARCHWELL_REHEARSAL_BUILD` | the build configuration of the test assemblies it runs, `Release` or `Debug` |

`rehearsal.py` supports Ubuntu and macOS, as docs/blueprint.md:648 requires of scripts under infra/scripts; CI runs it on Ubuntu only.

Per configuration it writes the phase inputs that `Phase.values` and `Phase.blob_host` read (phase.py:633-638, 674-712) under `<root>/<configuration>/private/`: `phase.json` (scenario, configuration, `run_id` `rh<12 lowercase hex>`, `source_commit` = `git rev-parse HEAD`, images per 5.6), `ephemeral-output.json` (Event Hubs namespace name `rehearsal`; blob `account_url` `https://rehearsal.blob.core.windows.net`, which matches the host pattern in `Phase.blob_host` (phase.py:633-638); private endpoint addresses `127.0.0.1`), `persistent-output.json` (Application Insights connection string `InstrumentationKey=00000000-0000-0000-0000-000000000000`, never used, item 4 of 5.3), `cluster-output.json` (service accounts `loadgen`, `verifier`, `enrichment-consumer`, each with name, client ID `rehearsal-workload-client` and a subject), and `<root>/<configuration>/artifacts/phase-status.json` in the shape `Phase.prepare` writes. Each file has the shape `Phase.prepare` and the cluster and ephemeral outputs give it on the base commit; the implementer reads those shapes, and any value not named here is a fixed synthetic value recorded in docs/operations/rehearsal.md.

It writes `<root>/rehearsal-report.json` and exits 0 only when `result` is `pass`:

```json
{"schema_version": 1, "scenario": "C04", "source_commit": "<40 lowercase hex>",
 "configurations": [
   {"configuration": "C0", "outcome": "counted", "verify_wait": 0,
    "root_status": "complete_valid", "consumer_status": "complete_valid", "reasons": []},
   {"configuration": "C1", "outcome": "not_counted", "verify_wait": 1,
    "root_status": "complete_valid", "consumer_status": "incomplete", "reasons": ["consumer_commit_frontier_short"]}],
 "result": "fail", "failure": null}
```

- `configurations` lists the scenario's phases in the order of `SCENARIOS[<scenario>]` in phase.py.
- `outcome` is `counted` when the repeat's `verify` record has `wait` 0 and `result.json` has root `status` and `consumer.status` both `complete_valid`; `not_counted` when `wait` is not 0 or either status is not `complete_valid`; `not_run` when the configuration never reached its verify record.
- `verify_wait` is the `wait` of the repeat's `verify` record, or null. `root_status`, `consumer_status` and `reasons` (the `consumer.reasons`, else the root `reasons`) come from `<root>/<configuration>/store/verifier/<run_id>/<PHASE>/r1/result.json`, or are null when it is absent.
- When `verify_wait` is 0 and either status is not `complete_valid`, or `verify_wait` is not 0 and both are, `outcome` is `not_counted` and `failure` is `rehearsal_status_disagreement`.
- `result` is `pass` only when every configuration is `counted`. `failure` is null or a name in 5.5.

### 5.5 Rehearsal failure names (pull request 2)

| Name | When | Exit |
|---|---|---|
| `rehearsal_scenario_unsupported` | `PARCHWELL_SCENARIO` is not C01, C03, C10 or C04 | 2 |
| `rehearsal_root_not_empty` | the root exists and is not empty | 2 |
| `rehearsal_docker_unavailable` | `docker version` exits other than 0 | 2 |
| `rehearsal_host_assembly_missing` | a host test assembly is absent for the build configuration | 2 |
| `rehearsal_certificate_failed` | the certificate host exits other than 0 or does not write both files | 2 |
| `rehearsal_broker_not_ready` | the broker log has no `Transitioning from RECOVERY to RUNNING` within 120 s, or topic creation exits other than 0 | 1 |
| `rehearsal_command_unsupported` | `consumer_repeat.py` or `phase.py` issued an argv the emulator does not handle | 1 |
| `rehearsal_status_disagreement` | 5.4 | 1 |

The 120 s is a policy value of this plan, not a measurement. A failure at exit 1 during a configuration records that configuration `not_counted` (or `not_run` if its verify record was never written), records later configurations `not_run`, and still writes the report.

### 5.6 The emulated commands (pull request 2)

The emulator handles exactly the argv forms that `Phase.run_mode` and `ConsumerRepeats` issue for C01, C03, C10 and C04 (phase.py:714-841, 1510-1537; consumer_repeat.py: the storage check, member start, readiness, instance chain and member finish), and returns exit 97 with `rehearsal_command_unsupported` for any other argv:

| Live argv | Emulation |
|---|---|
| `helm template parchwell charts/parchwell --values <file>` | runs `helm` for real |
| `kubectl apply -f <rendered> ...` | parses the one Job in the file; starts its container as a host process (5.3), selected by image reference; exit 0, or 1 when a process of that Job name still runs |
| `bash infra/scripts/lifecycle/lifecycle.sh wait-job <job> <seconds>` | 0 when the process ended with exit 0; 1 when it ended otherwise or was ended at its deadline; 124 when it still runs after `<seconds>` |
| `bash infra/scripts/lifecycle/lifecycle.sh collect-job <job> [<label>]` | writes the process's stdout and stderr under `<artifacts>/<label or job>/`; exit 0 |
| `kubectl delete job <job> ...` | SIGKILL to the process group if it runs; forgets the Job; exit 0 |
| `kubectl get pods ... -l job-name=<job> -o json` | `{"items": []}` when no process exists for the Job; else one pod with `metadata.name` and `metadata.uid` as given to the process, `status.phase` `Running`, `Succeeded` (exit 0) or `Failed`, and `status.containerStatuses` with one entry whose `name` equals the rendered container's `name` (for a member, `enrichment-consumer`, as `terminated_state` reads it, infra/scripts/phase/pod_watch.py:23-33); once the process has ended, that entry's `state.terminated` holds `exitCode` (137 for a process ended by SIGKILL, 128 + 9; else its exit code) and `finishedAt` |
| `kubectl logs job/<job> ...` | the process's stdout |
| `az storage blob list/show/download ... --container-name <K> ...` | the file store under `<root>/<configuration>/store`, with the output shapes `Phase.download_blob` and `ConsumerRepeats.poll` read |

Before it starts a host process, the emulator rewrites each environment value of the container: a value exactly `/app` becomes the directory of the host's test assembly; a value that starts with `/work/` becomes `<root>/<configuration>/work/<job>/` followed by the rest after `/work/`, created empty. On the base commit these are `LoadGen__ScenarioSourceRoot` `/app` and `LoadGen__OutputRoot` `/work/loadgen` (charts/parchwell/values.yaml:46-47) and the verifier's `ScenarioRoot` `/app` (values.yaml:74 and 94). `fieldRef` values are filled as: pod name `<job>-` followed by 5 characters from `[a-z0-9]`, pod UID a random UUID, node name `rehearsal-node`. It adds the variables of 5.3. No other value changes. A process is ended with SIGKILL when the Job's `activeDeadlineSeconds` passes. The image references in `phase.json` are `rehearsal.invalid/parchwell/loadgen@sha256:` followed by 64 `1`, `rehearsal.invalid/parchwell/verifier@sha256:` followed by 64 `2` and `rehearsal.invalid/parchwell/enrichment@sha256:` followed by 64 `3`, which match the chart schema's patterns `^[^/ ]+/parchwell/<worker>@sha256:[a-f0-9]{64}$` (charts/parchwell/values.schema.json:143-150, 608-611); each maps to its host class.

### 5.7 The local broker (pull request 2)

The rehearsal runs the certificate host once, into `<root>/certificate/`. For each configuration it chooses a free TCP port `Q` on `127.0.0.1`, writes `<root>/<configuration>/broker/broker.properties` with mode 0644, and starts:

```
docker run -d --name parchwell-rehearsal-<run_id> -p 127.0.0.1:<Q>:9093 --entrypoint /bin/bash <image> -c "while [ ! -f /tmp/rehearsal-broker.properties ]; do sleep 0.1; done; kafka-storage format --ignore-formatted -t 4L6g3nShT-eMCtK--X86sw -c /tmp/rehearsal-broker.properties && exec kafka-server-start /tmp/rehearsal-broker.properties"
docker cp <root>/<configuration>/broker/broker.properties parchwell-rehearsal-<run_id>:/tmp/rehearsal-broker.properties
```

with `<image>` the image of section 2. The file is copied in after start, as OAuthKafkaFixture.cs:48-55 copies its file into a waiting container on `main`; there is no bind mount (decision 7439387174 point 2). `broker.properties` is the configuration of OAuthKafkaFixture.cs:76-99 with these values: `advertised.listeners=OAUTH://127.0.0.1:<Q>,BROKER://localhost:9095`; `log.dirs=/tmp/rehearsal-kafka-data`; `auto.create.topics.enable=false`; added `group.min.session.timeout.ms=6000` and `group.max.session.timeout.ms=300000`; and the key and certificate of `<root>/certificate/` as `listener.name.oauth.ssl.keystore.key` and `listener.name.oauth.ssl.keystore.certificate.chain`, each with newlines written as `\n`. Every other line is the fixture's. Because the broker reads this file directly, the image's environment-variable configuration step is not used. When the log shows `Transitioning from RECOVERY to RUNNING`, it runs `docker exec <name> kafka-topics --bootstrap-server localhost:9095 --create --topic document-events --partitions 32 --replication-factor 1`. It removes the container with `docker rm -f` after the configuration, whatever the outcome. The session-timeout range 6000 to 300000 is the constraint Microsoft gives for `session.timeout.ms` (scenarios/C04/expected.yaml), so C04 C1's 6000 is admitted; nothing about Event Hubs is rehearsed.

### 5.8 The rehearsal workflow (pull request 3a) and the gate (pull request 3b)

`.github/workflows/scenario-rehearsal.yml`, with a byte-identical copy `docs/operations/workflows/scenario-rehearsal.yml.txt`:

- trigger: `workflow_dispatch` only, input `scenario` of type `choice` with options `C01`, `C03`, `C10`, `C04`;
- `run-name: Rehearsal ${{ inputs.scenario }}`;
- `permissions: contents: read`; no `environment`, no secrets, no `id-token`;
- one job on `ubuntu-24.04` with `timeout-minutes: 360`, a policy value of this plan matching the scenario jobs' bound, not a measurement (decision 7439120105 point 2); a rehearsal cut off by it fails closed;
- steps: require `GITHUB_REF` = `refs/heads/main`; check out `github.sha` without persisted credentials; run `install-tools.sh <dir> ci` and append `<dir>` to `$GITHUB_PATH`, as scenario.yml:110-116 does; set up the SDK with the action pin of scenario.yml:118-121; `dotnet build Parchwell.slnx -c Release`; run `<dir>/venv/bin/python infra/scripts/phase/phase.py rehearse` with `PARCHWELL_REHEARSAL_BUILD=Release`; upload `rehearsal-report.json` as artifact `rehearsal-<scenario>-<run_id>-<run_attempt>` with `if: always()`.

`scenario.yml` (and its copy) gains `actions: read` in its top-level `permissions`, and, in job `probe` only, this step after the step with id `select` and before the step named `Install the pinned Terraform`:

```yaml
      - name: Require a passing rehearsal of this commit
        id: rehearsal
        shell: bash
        env:
          GITHUB_TOKEN: ${{ github.token }}
        run: python3 infra/scripts/phase/phase.py require-rehearsal
```

`require-rehearsal` reads `PARCHWELL_SCENARIO`, `GITHUB_REPOSITORY` and `GITHUB_SHA`. For a scenario outside C01, C03, C10 and C04 it prints `rehearsal_gate=not_applicable` and exits 0, with no request. Otherwise it sends one `GET https://api.github.com/repos/<GITHUB_REPOSITORY>/actions/workflows/scenario-rehearsal.yml/runs?head_sha=<GITHUB_SHA>&status=success&event=workflow_dispatch&per_page=100` with Python's `urllib`, with a 60 s bound and the four headers of infra/scripts/lifecycle/dispatch-state.py:83-88 (`Authorization: Bearer <GITHUB_TOKEN>`, `Accept: application/vnd.github+json`, `X-GitHub-Api-Version: 2022-11-28`, `User-Agent: parchwell-lifecycle`). It exits 0, printing `rehearsal_gate=pass run=<id>`, only when some run in `workflow_runs` has `head_sha` = `GITHUB_SHA`, `head_branch` = `main`, `path` = `.github/workflows/scenario-rehearsal.yml`, `conclusion` = `success` and `display_title` = `Rehearsal <scenario>`. Otherwise it prints `rehearsal_gate=fail` and exits 1. A request that fails, times out, or returns a body that is not a JSON object with a `workflow_runs` array exits 1 with `rehearsal_gate=unavailable`.

## 6. Requirements

### Pull request 1: `rehearsal-hosts`

- R1.1 WHEN T is applied to a role's baseline with B = `127.0.0.1:19093` and P = a PEM string THEN the result equals the baseline except `bootstrap.servers` = `127.0.0.1:19093` and `ssl.ca.pem` = P.
- R1.2 WHEN `PARCHWELL_REHEARSAL_HOST` is unset THEN each host method returns and its test passes, with no worker started.
- R1.3 WHEN the Enrichment host runs `--consumer-processing` as subject for a C01 C0 repeat against a SASL_SSL OAUTHBEARER broker THEN it writes `consumer-record/<run>/C0/r1/consumer/<pod>/registration.json` in the store, whose `effective_settings` hold `bootstrap.servers` `rehearsal.servicebus.windows.net:9093` and no `ssl.ca.pem`, and the member is assigned partitions.
- R1.4 WHEN the Enrichment host runs `--consumer-storage-check` THEN it prints one line `consumer_storage_check result=ok` and leaves no probe file in the store.
- R1.5 WHEN the LoadGen host runs a C01 C0 repeat against that broker THEN the admission check has passed on the production configuration, the store holds `ledger/<run>/C0/r1/producer/<pod>/completion.json`, and the process exits 0.
- R1.6 WHEN the Verifier host runs `start-line` against that broker THEN `consumer-start.json` and `start-line.json` are written and each broker name is `sasl_ssl://127.0.0.1:<port>/1`.
- R1.7 WHEN any host's role ends with exit code c THEN the host process exits with c.
- R1.8 WHEN the file store's append is called with a position other than the file's length THEN it fails as the Blob append-position condition does.
- R1.9 WHEN `c5_runtime.py check --base <base> --head <head>` runs on pull request 1's head THEN it reports `status` `qualified`, after `c5_runtime.py renew` with the basis in section 11.
- R1.10 WHEN the certificate host runs with `PARCHWELL_REHEARSAL_CERTIFICATE_DIR` = d THEN d holds `key.pem` and `ca.pem` as 5.3 states.

### Pull request 2: `rehearsal-runner`

- R2.1 WHEN `rehearse` runs for a supported scenario THEN for each phase in `SCENARIOS[<scenario>]`, in order, it starts a fresh broker (5.7), runs `ConsumerRepeats.storage_access()` and then `ConsumerRepeats.repeat(1)` with `Phase.run` replaced by the emulator, and records the configuration's outcome under 5.4.
- R2.2 WHEN every configuration is `counted` THEN `result` is `pass` and the exit code is 0; otherwise `fail` and 1, or the exit code of 5.5.
- R2.3 WHEN `consumer_repeat.py` or `phase.py` issues an argv not listed in 5.6 THEN the emulator returns exit 97 to it, and the rehearsal ends with `rehearsal_command_unsupported`.
- R2.4 WHEN a configuration ends, by any path THEN no host process and no broker container of that configuration remains.
- R2.5 WHEN a Job's `activeDeadlineSeconds` passes while its process runs THEN the process is ended with SIGKILL and its `wait-job` emulation returns 1.
- R2.6 WHEN a C04 C0 subject instance ends by SIGKILL THEN the emulated `kubectl get pods` for its Job returns one pod with `status.phase` `Failed` and a `terminated` state, so `ConsumerRepeats.instance_confirm_end` confirms the end, and the next instance is a new process under the same Job name.
- R2.7 WHEN a 5.5 trigger occurs THEN the named failure and exit code result.
- R2.8 WHEN `phase.py run-repeats`, `judge` or `candidate` run after pull request 2 THEN they issue the same argv as on the base commit, and the existing tests in `infra/scripts/phase/tests/` pass unchanged.
- R2.9 WHEN the rehearsal's phase inputs (5.4) for each of C01, C03, C10 and C04, in each phase, are rendered with the pinned `helm` 4.3.1 for every mode the rehearsal applies (the storage check, both members, start-line, loadgen and verify) THEN each render exits 0 and yields exactly one Job, with the Job name `Phase.render` expects and one `activeDeadlineSeconds` (the checks of phase.py:738-739), and the emulator parses it and selects a host class.
- R2.10 WHEN the rehearsal starts the broker of 5.7 THEN the properties file reaches the container by `docker cp`, and no bind mount is used.

### Pull requests 3a `rehearsal-workflow` and 3b `rehearsal-gate`

- R3.1 (3a) WHEN `scenario-rehearsal.yml` is dispatched on `main` THEN it runs 5.8's steps, and its conclusion is `success` only when `rehearse` exits 0.
- R3.2 (3b) WHEN `scenario.yml` is dispatched for C01, C03, C10 or C04, whatever its `run_kind`, and `require-rehearsal` exits other than 0 THEN no later step of job `probe` runs except those with `always()`, whose conditions keep every Azure step of job `probe` from running because `prepare` did not run; and job `full-C3` decides `workload=false`, because job `probe` published no image digests, so it applies no infrastructure and starts no worker. Job `full-C3` still logs in and runs its dispatch-end AKS stop (scenario.yml:579 and 763), as it does today after any failure of job `probe`.
- R3.3 (3b) WHEN it is dispatched for any other scenario THEN the gate prints `rehearsal_gate=not_applicable` and the job continues as on the base commit.
- R3.4 (3b) WHEN the runs list holds only runs that fail any of 5.8's five field conditions THEN the gate exits 1 with `rehearsal_gate=fail`.
- R3.5 WHEN pull request 3a merges THEN `scenario-rehearsal.yml` and its copy are byte-identical; WHEN pull request 3b merges THEN `scenario.yml` and its copy are byte-identical, and the SHA-256 that `B10AbruptWorkflowTests.BASE_WORKFLOWS` pins for `scenario.yml` (infra/scripts/phase/tests/test_workflow.py:857) equals the new file's.
- R3.6 (3b) WHEN pull request 3b is opened THEN its description links the comment on the issue that records a `scenario-rehearsal.yml` run for C01 on `main` with conclusion `success`.

### Pull request 4: `fail-fast`

- R4.1 WHEN the `verify` record of repeat 1 of a consumer phase has `wait` other than 0 (including null, because verify never ran) THEN repeats 2 to 5 of that phase are each skipped with `skip_repeat(repeat, "consumer_repeat_not_counted")`, which appends its usual six records (seven for C06, eight for C04 in phase C0), each `not_attempted` with that reason.
- R4.2 WHEN repeat 1's `verify` record has `wait` 0 THEN no later repeat is skipped for this rule, whatever later repeats' verify results are (decision 7439120105 point 6).
- R4.3 WHEN more than one skip reason applies to a later repeat THEN `safety_stop` wins, then `consumer_repeat_not_counted`, then `orchestration_deadline`.
- R4.4 WHEN the rule skips a repeat THEN `run()` returns 1, the judge, candidate, archive, delete and destroy steps run as for any `not_attempted` record, and the next configuration (job `full-C3`) still runs.
- R4.5 WHEN the scenario is C01, C03, C04, C06, C10 or C18 THEN the rule applies in both phases; WHEN it is any other scenario THEN it does not apply.

### Pull request 5: `plan-walk`

- R5.1 WHEN pull request 5 merges THEN docs/agents/factory.md "Plan template" holds, after `Repeats:`, the line: `Repeat timeline: <for each configuration, the timeline of one repeat from member start to verify, with each wait, kill, restart and load window in seconds, set against the verifier completion and counting rules it must meet, each cited by file and line>`.
- R5.2 WHEN pull request 5 merges THEN the plan-pr skill's "Plan rules" holds rule 7: `7. **Repeat timeline.** When the plan sets or changes a scenario's configurations, kill or stop sequence, load duration or member windows, it carries the \`Repeat timeline:\` field of docs/agents/factory.md "Plan template", filled as that field states.`
- R5.3 WHEN pull request 5 merges THEN the plan-check skill's step 3 holds the sentence: `For a plan that carries a \`Repeat timeline:\` field, an item plan or a contract-grade plan under the plan-pr skill's "Plan rules" rule 7, check each inference in it against the cited verifier rules and the scenario's load and window values; an inference the sources do not support is a blocking finding.`

## 7. Invariants and safety rules

- No production image changes behaviour: pull requests 1 and 2 change no file under `charts/`, and every seam of 5.3 leaves production behaviour unchanged when not used (R2.8; R1.2).
- The rehearsal reaches no Azure resource and holds no Azure credential (AGENTS.md hard safety rule 3). The workload-identity inputs it sets are synthetic strings (5.3 item 5); `scenario-rehearsal.yml` has no `environment`, no `id-token` and no secret.
- `scenario-rehearsal.yml` triggers only on `workflow_dispatch` (hard safety rule 8 allows an agent to add such a workflow; Hari merges it). No existing workflow's triggers change.
- No verifier judgement code changes; T and the token provider are applied only at client build and token acquisition (section 2).
- A rehearsal result is never evidence. No file under `results/`, no expected outcome and no verdict changes. The archive does not read the report.
- Fail-fast changes no expected outcome, verdict rule or count: a skipped repeat is a `not_attempted` slot, which the judge already treats as incomplete (docs/operations/verifier-contract.md:128, J1).
- A01 keeps "attempts all five repeat slots" (docs/blueprint.md:652): pull request 4 changes only the consumer loop.

## 8. Test map

Standing fixture rule (plan-pr "Plan rules" rule 2), for pull requests 1 to 4: when an existing test's fixture is rejected by a new check, the implementer does exactly one of (a) change the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; or (b) where invalid input is the test's purpose, keep the input and change the expected values to exactly what the plan's checks produce. The rule never permits removing a case, loosening an assertion or changing a check. The PR implementation notes list each change with the check that forces it; the cold review and Codex review check each listed change. Model: [#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567) point 2. For pull request 4, an existing test in `test_consumer_repeat.py` whose repeat 1 `verify` record has `wait` other than 0 and that asserts on repeats 2 to 5 takes (b): those repeats' expected records become exactly R4.1's skip records, and no other assertion changes. Check 7438466710's finding 4 row is not carried: its test fails repeat 2, not repeat 1, so under R4.2 its assertion at test_consumer_repeat.py:225 holds unchanged.

| Req | Test | Inputs | Expected |
|---|---|---|---|
| R1.1 | `Given_RoleBaseline_When_TransformApplied_Then_OnlyBootstrapAndCaChange` (one per test project) | the role's baseline from `AddParchwellKafka`, B = `127.0.0.1:19093`, P = `-----BEGIN CERTIFICATE-----\nAA==\n-----END CERTIFICATE-----\n` | key set = baseline keys plus `ssl.ca.pem`; `bootstrap.servers` = `127.0.0.1:19093`; `ssl.ca.pem` = P; every other key equal to the baseline |
| R1.2 | `Given_RehearsalHost_When_Started_Then_RunsRoleOrReturns` (four, in CI) | no `PARCHWELL_REHEARSAL_HOST` | returns; test passes, not skipped; no file written |
| R1.3 | `Given_C01Subject_When_EnrichmentHostRuns_Then_RegistrationKeepsProductionSettings` (`Tier=Docker`) | OAuthKafkaFixture-shaped broker, 32-partition topic, C01 C0 subject env | `registration.json` exists; `effective_settings["bootstrap.servers"]` = `rehearsal.servicebus.windows.net:9093`; no key `ssl.ca.pem`; one `assigned` row |
| R1.4 | `Given_StorageCheck_When_EnrichmentHostRuns_Then_ResultOk` | temp store | stdout line `consumer_storage_check result=ok`; no file under the probe prefix |
| R1.5 | `Given_C01Repeat_When_LoadGenHostRuns_Then_CompletionWritten` (`Tier=Docker`, `Tier=Slow`) | that broker, c01-consumer profile | `completion.json` exists; exit 0 |
| R1.6 | `Given_LocalBroker_When_VerifierStartLineRuns_Then_BrokerNamesCarrySaslSsl` (`Tier=Docker`, under `Component/Rehearsal/`) | that broker | each `start-line.json` broker name matches `sasl_ssl://127.0.0.1:[0-9]+/1` |
| R1.7 | `Given_RoleExitCode_When_HostEnds_Then_ProcessExitCodeEqual` | host subprocess with a role stub ending 0, 1 and 124 | process exit 0, 1, 124 |
| R1.8 | `Given_AppendAtWrongPosition_When_Appended_Then_ConditionFails` | file of length 10; append at 9 and at 11 | both fail; append at 10 succeeds |
| R1.9 | acceptance command (section 11) | pull request 1 head | `status` `qualified` |
| R1.10 | `Given_CertificateDirectory_When_CertificateHostRuns_Then_PemFilesWritten` | temp directory | `ca.pem` parses as X.509 with SAN DNS `localhost` and IP `127.0.0.1` and CA true; `key.pem` parses as PKCS#8 RSA 2048 |
| R2.1, R2.2 | `test_rehearse_counts_each_configuration` (stdlib `unittest`, emulator with scripted hosts) | C04; scripted verify `wait` 0 and `result.json` both `complete_valid` for C0 and C1 | `result` `pass`, two `counted`; exit 0 |
| R2.2 | `test_rehearse_fails_when_one_configuration_not_counted` | C0 counted; C1 verify `wait` 1, consumer `incomplete`, reasons `["consumer_commit_frontier_short"]` | C1 `not_counted`; `result` `fail`; exit 1 |
| R2.3 | `test_unsupported_argv` | argv `["kubectl", "exec", "x"]` | exit 97 to caller; `failure` `rehearsal_command_unsupported`; exit 1 |
| R2.4 | `test_configuration_cleanup_on_every_path` | success, host crash, unsupported argv | no live process; `docker rm -f` once per configuration |
| R2.5 | `test_active_deadline_kills` | Job deadline 2 s, host sleeps 10 s | SIGKILL; `wait-job` returns 1 |
| R2.6 | `test_c04_instance_end_confirmed` | scripted subject ends by SIGKILL | one pod, `status.phase` `Failed`, `terminated.exitCode` 137; `instance_confirm_end` True; three processes under one Job name |
| R2.7 | `test_failure_names` | each 5.5 trigger | the named failure and exit code |
| 5.6 remap | `test_environment_paths_remapped` | env `{"A": "/app", "B": "/work/loadgen", "C": "/application", "D": "x"}`, configuration `C0`, job `j` | A = the host assembly directory; B = `<root>/C0/work/j/loadgen`, created; C and D unchanged |
| R2.9 | `test_rehearsal_jobs_render_with_pinned_helm` in `test_rehearsal.py`, run by `lifecycle-verification`, which installs the pinned tools (dotnet-verification.yml:188) | the rehearsal phase inputs for C01, C03, C10 and C04, phases C0 and C1, every mode of R2.9 | each render exits 0; one `kind: Job`; the expected Job name; one `activeDeadlineSeconds`; the emulator selects `LoadGenRehearsalHost`, `EnrichmentRehearsalHost` or `VerifierRehearsalHost` by image reference. When `helm` is not on `PATH` the test fails; it is not skipped |
| R2.10 | `test_broker_start_uses_docker_cp` | scripted `docker` | the argv sequence is `docker run ...` without `-v` or `--mount`, then `docker cp <file> <name>:/tmp/rehearsal-broker.properties` |
| 5.7 | `test_broker_properties` | Q = 40001, a scripted certificate | the file equals the fixture configuration with 5.7's replaced and added lines, `advertised.listeners=OAUTH://127.0.0.1:40001,BROKER://localhost:9095` |
| R2.8 | the existing suites `test_phase.py`, `test_consumer_repeat.py`, `test_workflow.py` | unchanged files | pass |
| R3.2, R3.3, R3.4 | `RequireRehearsalTests` in `test_phase.py` (`urllib.request.urlopen` patched) | (a) one run meeting all five conditions; (b) each of the five fields wrong in turn; (c) empty `workflow_runs`; (d) `URLError`; (e) body `[]`; (f) scenario `A01` | (a) exit 0, `rehearsal_gate=pass run=<id>`, one request whose URL and four headers equal 5.8's; (b), (c) exit 1 `rehearsal_gate=fail`; (d), (e) exit 1 `rehearsal_gate=unavailable`; (f) exit 0 `rehearsal_gate=not_applicable`, no request |
| R3.2 | `test_rehearsal_gate_precedes_prepare` in `test_workflow.py` | scenario.yml | step `rehearsal` in job `probe` only, after `select`, before the step named `Install the pinned Terraform`, with no `if`; top-level permissions `actions: read`, `contents: read`, `id-token: write` |
| R3.2 | the existing `test_mirror_and_dispatch_contract` and `test_final_workload_predicates_and_exact_job_order`, updated | scenario.yml | the permissions assertion (test_workflow.py:132) expects `{'actions': 'read', 'contents': 'read', 'id-token': 'write'}`; the `probe` step-ID list (test_workflow.py:309) is the base list with `rehearsal` inserted after `select`; every other assertion of both tests unchanged |
| R3.1 | `test_rehearsal_workflow_contract` in `test_workflow.py` | scenario-rehearsal.yml | only trigger `workflow_dispatch`; choice options exactly `C01`, `C03`, `C10`, `C04`; `run-name` exact; `timeout-minutes: 360`; no `environment`, `id-token` or `secrets.`; copy byte-identical |
| R3.5 | `test_mirror_and_all_preexisting_workflows_unchanged` | updated hash | pass |
| R4.1, R4.4 | `test_first_repeat_not_counted_skips_the_rest` in `test_consumer_repeat.py` | C01 C0; repeat 1 verify wait exit 1 | repeats 2-5: 6 records each, `not_attempted`, reason `consumer_repeat_not_counted`; `run()` returns 1 |
| R4.1 | same, C04 C0 | repeat 1 verify wait exit 124 | repeats 2-5: 8 records each |
| R4.1 | same, verify not attempted | repeat 1 readiness not observed (verify `wait` null) | repeats 2-5 skipped with `consumer_repeat_not_counted` |
| R4.2 | `test_later_uncounted_repeat_does_not_stop` | repeat 1 verify wait 0; repeat 2 verify wait 1 | repeats 3, 4 and 5 each issue their `wait` of `verify`; no record has reason `consumer_repeat_not_counted` |
| R4.3 | `test_safety_stop_wins_over_fail_fast` | repeat 1 verify fails and a safety stop is set | repeats 2-5 reason `safety_stop` |
| R4.2 | the existing `test_every_command_succeeds` and `test_subject_apply_failure_does_not_run_witness` | unchanged | unchanged |
| R5.1-R5.3 | `npm run check:docs` | changed docs | no new warning |

## 9. Deployment assumptions

Each is evidenced from a document or recorded output, not from a live connection, and none is idle-versus-load sensitive (plan-pr "Plan rules" rule 3).

- D1 Docker runs on the `ubuntu-24.04` hosted runner. Evidence: docs/engineering/dotnet-verification.md:181 cites the runner image readme listing Docker Server 28.0.4, and `Tier=Docker` tests already run in `dotnet-verification.yml`. A missing daemon fails the rehearsal with `rehearsal_docker_unavailable`, which fails closed.
- D3 `install-tools.sh <dir> ci` downloads its pinned terraform, helm, actionlint, shellcheck, kubeconform and tflint from `releases.hashicorp.com`, `get.helm.sh` and `github.com`, and the PyYAML wheel from `files.pythonhosted.org`, and requires CPython 3.12 (infra/scripts/lifecycle/install-tools.sh:22-27, 31, 41-42, 114-129). On the hosted runner it already runs in `dotnet-verification.yml` (lines 139, 188, 238), which is the evidence this plan relies on. In an agent session the network policy may refuse it; no requirement or acceptance command of r4 runs it there (section 1).
- D2 (Docker in an agent session) is no longer relied on (section 1).
- D4 The hosts accept the environment the chart renders, after 5.6's remapping, and the broker reads the copied properties file. R2.9 tests the rendering and selection offline; the hosts' acceptance of that environment and the broker start are first exercised by the post-merge C01 rehearsal of pull request 3a (section 11). Nothing depends on them before then: pull request 3b, the only change that blocks an Azure dispatch on a rehearsal, is opened only after that rehearsal passes (decision 7439387174 point 3). This is execution authorized after merge at that stage, under docs/agents/factory.md "Outcome responsibility"; it is not accepted as a risk by name.
- The probe runner (`vars.PARCHWELL_RUNNER_LABEL`, scenario.yml:63) needs only Python 3 with `urllib`, as dispatch-state.py does on the sweeper's runner (sweeper.yml:112-113). The gate's first real call is the first scenario.yml dispatch of C01, C03, C10 or C04 after pull request 3b merges; a failure there fails closed before any Azure step of job `probe`.

## 10. Plan-check questions

(a) Effort that scales with a number unknown at planning time. The rehearsal is bounded: one repeat per configuration, each Job by its deadline, the workflow by its 360-minute timeout. Two loops are capped: the post-merge acceptance dispatches of pull request 3a (section 11), at most 2 dispatches of `scenario-rehearsal.yml` for C01 and 1 for C04, exhaustion action `record the gap and continue` (pull request 3b then stays unopened, because its prerequisite is unmet, and pull requests 4 and 5 continue); and local diagnostic rehearsals in pull request 2's session, at most 2, exhaustion action `record the gap and continue`, since they are not acceptance.

(b) Stricter than a parent plan: there is no parent plan. Against the issue body: the counted rule is the verifier's (root and consumer `complete_valid`, docs/operations/verifier-contract.md:112-113, 128). The rehearsal covers four scenarios and fail-fast six, as decision 7439120105 points 4 and 8 decide.

(c) Tests depending on code, data or behaviour neither on `main` nor in the pull request: pull request 2's tests depend on pull request 1's hosts only through 5.3's contract and run with scripted hosts; pull request 3b's gate tests use fakes of the documented runs-API shape (section 14); its first real call is in section 9. The hosts' acceptance of the rendered environment and the broker start are D4. That `actions: read` lets `GITHUB_TOKEN` list runs is inferred (section 14); the sweeper already lists runs with `actions: read` (sweeper.yml:7-9, 112-113). The real rehearsals depend on D1 and D3 on the hosted runner.

(d) Routes:

| Route | Evidence it accepts the change |
|---|---|
| `.NET verification` `dotnet-tests` legs (.github/workflows/dotnet-verification.yml:15-63, 124-166) | the report check rejects a skipped test (scripts/dotnet-verification.proj:42, 56); the host methods return and pass without the variable (R1.2); new `Tier=Docker` tests run in the existing project legs; new classes run in shard `rest` without a shard line (scripts/dotnet-test-shards.tsv:2-3) |
| "Qualify verifier mutation runtime" (dotnet-verification.yml:141-154; tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py:375-376, 568-613, 1902-1910, 4324-4327) | rejects pull request 1 on the base commit, because `src/Parchwell.Verifier/Program.cs` is a shared input; `Program.cs` is not a mutation target (c5_workflow.py:27-35), so `renew` applies (docs/operations/verifier-mutation.md:89-91); pull request 1 commits the renewed file and R1.9's check. The verifier host files are under `Component/`, which line 375 excludes |
| `lifecycle-verification` (dotnet-verification.yml:167, 188, 209-211) | it installs the pinned tools, `helm` included (line 188), before `unittest discover -s infra/scripts/tests` loads `infra/scripts/phase/tests/test_*.py` through test_phase_bridge.py:5-9, under a 600 s bound the new tests share; for pull request 4, the existing tests whose repeat 1 verify is uncounted take the section 8 rule (b) |
| `check-loadgen-host.sh` (dotnet-verification.yml:218-220) | the default `BuildHost` path (src/Parchwell.LoadGen/Program.cs:302-303) is unchanged under section 7 |
| `check-offline.sh` `check_workflows` (infra/scripts/lifecycle/check-offline.sh:72-119, 152) | the new workflow is not in `expected_triggers`, has no `parchwell-scenarios` job and no pull-request trigger; scenario.yml's triggers do not change |
| Architecture tests (tests/Parchwell.ArchitectureTests/FoundationTests.cs:22-27, 84-92; ProjectModel.cs:58-67) | no project, ProjectReference or package is added |
| Kafka coverage (scripts/verify-kafka-coverage.sh:17-20) | measures only `Parchwell.Kafka.dll`, which this split does not change |
| `test_workflow.py` (lines 105-142, 167-168, 272, 307-309, 857, 987) | lines 132 and 309 reject pull request 3b on the base commit; pull request 3a adds a workflow and changes none of the asserted ones; the section 8 row updates exactly those two values; `select` stays at index 2 (lines 167-168); R3.5 updates the hash |
| The verifier's judgement of a rehearsal repeat | broker names match (section 2); recorded settings are production values (section 2); `RunEvidenceReader.cs:723-729` accepts `rehearsal.servicebus.windows.net:9093`; the namespace label `rehearsal` has no `azure` (src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingOptions.cs:33) |
| The local broker start | the broker starts from a properties file with `kafka-server-start`, as OAuthKafkaFixture.cs:48-54 does on `main`; the image's environment step is not used |
| The scenario workflow on Azure | pull request 3b changes it (R3.2-R3.6); pull request 4 changes the consumer loop (R4.1-R4.5); the judge treats a skipped slot as incomplete (verifier-contract.md:128) and the archive accepts a new reason string (infra/scripts/phase/archive.py:754-789, 1900-1939) |
| Docs advisory (`npm run check:docs`) | advisory; run in each pull request |

## 11. Acceptance commands

| PR | Command | Evidence |
|---|---|---|
| 1 | `./scripts/verify-dotnet.sh --tier fast --project Parchwell.Enrichment.Tests --project Parchwell.LoadGen.Tests --project Parchwell.Verifier.Tests`, then the hosted `.NET verification` check on the pull request head | the local command exits 0 (a partial run that leaves out R1.3, R1.5 and R1.6); the hosted check passes, and the reports of its Enrichment, LoadGen and Verifier legs list the R1.3, R1.5 and R1.6 tests as passed |
| 1 | `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py renew --head <head> --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json --basis "Issue 736 pull request 1 adds internal seams in src/Parchwell.Verifier/Program.cs that run only when a rehearsal host registers them; no mutation target source and no mutation-included test changes, so mutation runtime is not expected to change; the renewal is adopted by decision 7439120105 point 2 (check 7438466710 finding 3)."`, then `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --base <base> --head <head> --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` | `status` `qualified` |
| 2 | `python3 -m unittest discover -s infra/scripts/tests -p 'test_*.py'` | exit 0 |
| 3a, 3b | `cmp` of each changed workflow with its copy | exit 0 |
| 3a | after merge: dispatch `scenario-rehearsal.yml` on `main` for C01, at most twice; then for C04, once | the reports, recorded on the issue. C01 is published and expected `pass`; a C01 `pass` is the prerequisite of pull request 3b (R3.6). A `fail` after 2 dispatches is recorded with its report and the session continues with independent work (`record the gap and continue`); pull request 3b is not opened, and the cause is a finding for Hari. For C04 at the definition then on `main`, the #651 diagnosis (comment 7437798334) predicts C0 `not_counted` with `consumer_commit_frontier_short`; either outcome is recorded, and a C0 `counted` is reported on the issue as a sign the gate would not have caught that cause. Agents may dispatch this workflow: it uses no `parchwell-scenarios` environment (AGENTS.md hard safety rule 8) |
| 4 | `python3 -m unittest discover -s infra/scripts/tests -p 'test_*.py'` | exit 0 |
| 5 | `npm run check:docs` | no new warning |

## 12. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract in section 5, a requirement in section 6 or the scope in section 13; when a host needs a `public` API change or a change to a production code path that runs without a host; when a replacement of 5.3 cannot be made without a new project, ProjectReference or package, or outside the three `Program.cs` files; when `c5_runtime.py renew` refuses; or when a rehearsal's failure is caused by verifier judgement code, which this split does not change.

## 13. Scope

Files allowed to change:

- Pull request 1: new files under `tests/Parchwell.LoadGen.Tests/Rehearsal/`, `tests/Parchwell.Enrichment.Tests/Rehearsal/` and `tests/Parchwell.Verifier.Tests/Component/Rehearsal/`; `src/Parchwell.Enrichment/Program.cs`, `src/Parchwell.LoadGen/Program.cs` and `src/Parchwell.Verifier/Program.cs`, for `internal` seams only (5.3); `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json`, written only by `c5_runtime.py renew`; `docs/operations/rehearsal.md` (new: 5.1 to 5.3 for operators, citing this plan).
- Pull request 2: `infra/scripts/phase/rehearsal.py` (new), `infra/scripts/phase/phase.py` (the `rehearse` entry in `main`, loaded as the smoke modules are, phase.py:1820-1830), `infra/scripts/phase/tests/test_rehearsal.py` (new, R2.9 and R2.10 included), `docs/operations/rehearsal.md`.
- Pull request 3a: `.github/workflows/scenario-rehearsal.yml` (new), `docs/operations/workflows/scenario-rehearsal.yml.txt` (new), `infra/scripts/phase/tests/test_workflow.py` (the R3.1 test only), `docs/operations/rehearsal.md`, and `docs/blueprint.md` ADR-016, gaining one paragraph: that the rehearsal of `docs/operations/rehearsal.md` runs whole consumer configurations against a local SASL_SSL broker, tests harness and design only, and is never evidence.
- Pull request 3b: `.github/workflows/scenario.yml`, `docs/operations/workflows/scenario.yml.txt`, `infra/scripts/phase/phase.py` (`require-rehearsal`), `infra/scripts/phase/tests/test_phase.py`, `infra/scripts/phase/tests/test_workflow.py`, `docs/operations/rehearsal.md`, and `docs/blueprint.md` ADR-023, gaining one paragraph: that `scenario.yml` refuses a dispatch of C01, C03, C10 or C04 unless a `scenario-rehearsal.yml` run on the same commit succeeded.
- Pull request 4: `infra/scripts/phase/consumer_repeat.py`, `infra/scripts/phase/tests/test_consumer_repeat.py`, `docs/operations/consumer-workflow.md` (the repeat-skip bullets at lines 16, 51 and 52 gain the new reason and its precedence).
- Pull request 5: `docs/agents/factory.md` ("Plan template" only), `.agents/skills/plan-pr/SKILL.md` ("Plan rules" only), `.agents/skills/plan-check/SKILL.md` (step 3 only).

Paths that must not change: `charts/`, `infra/ephemeral/`, `infra/persistent/`, `infra/cluster/`, `scenarios/`, `results/`, every `*.csproj`, `Directory.*.props`, `Parchwell.slnx`, `AGENTS.md`, `CLAUDE.md`, every other workflow, `src/Parchwell.Kafka/`, every file under `src/Parchwell.Verifier/` except `Program.cs`, and `tests/Parchwell.Verifier.Tests/Mutation/` except the qualification file.

Out of scope: rehearsal of C18 and C06, A01, B04, B10 and the batch kinds; a judge run in the rehearsal; fail-fast for non-consumer scenarios.

## 14. Sources

Tools: `curl` of pinned raw files and of GitHub's documentation API, and a web-fetch subagent, all on 2026-12-05.

- librdkafka v2.16.0 CONFIGURATION.md, https://github.com/confluentinc/librdkafka/blob/v2.16.0/CONFIGURATION.md: `auto.offset.reset` "Action to take when there is no initial offset in offset store or the desired offset is out of range: ... 'largest','latest' - automatically reset the offset to the largest offset" (line 206); `session.timeout.ms` "If no hearts are received by the broker for a group member within the session timeout, the broker will remove the consumer from the group and trigger a rebalance. The allowed range is configured with the **broker** configuration properties `group.min.session.timeout.ms` and `group.max.session.timeout.ms`." (line 131). Used to explain why the C04 cause is not specific to Event Hubs and to set the broker's range in 5.7.
- librdkafka v2.16.0 src/rdkafka_broker.c lines 203-214, https://github.com/confluentinc/librdkafka/blob/v2.16.0/src/rdkafka_broker.c: "Prepend protocol name to brokername, unless it is a standard plaintext or logical broker in which case we omit the protocol part."
- Apache Kafka 3.5.2 KafkaConfig.scala lines 161-162, https://github.com/apache/kafka/blob/3.5.2/core/src/main/scala/kafka/server/KafkaConfig.scala: defaults `GroupMinSessionTimeoutMs = 6000` and `GroupMaxSessionTimeoutMs = 1800000`; 5.7 sets both explicitly in the properties file. That cp-kafka 7.5.12 ships Apache Kafka 3.5 is inferred from the Confluent 7.5 version line, not read; the plan does not rely on the defaults.
- GitHub REST, "List workflow runs for a workflow", https://docs.github.com/en/rest/actions/workflow-runs: `head_sha` "Only returns workflow runs that are associated with the specified head_sha"; `status` "Can be one of: ... `success` ..."; response schema as "List workflow runs for a repository", whose run object has required `display_title`, `head_sha`, `path` and `conclusion`.
- GitHub, "Permissions required for fine-grained personal access tokens", https://docs.github.com/en/rest/authentication/permissions-required-for-fine-grained-personal-access-tokens, "Repository permissions for Actions": `GET /repos/{owner}/{repo}/actions/workflows/{workflow_id}/runs` needs `read`. That `GITHUB_TOKEN` `actions: read` grants it is inferred from the workflow-syntax `permissions` table (`actions: read|write|none`).
- GitHub workflow syntax, https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax, `run-name`: "This value can include expressions and can reference the `github` and `inputs` contexts."
- Kafka's PEM keystore and unsecured validator, as cited at OAuthKafkaFixture.cs:11-13 (Apache Kafka 3.5.2 `SslConfigs.java` and `OAuthBearerUnsecuredValidatorCallbackHandler.java`); the rehearsal broker uses the same configuration lines.
- Repository files at the base commit, each cited where used. Issue #651 comment 7437798334, read as data.

## 15. Open questions for Hari

None. Decision 7439120105 answers Q1 to Q9 of r2, and decision 7439387174 answers the three design findings of check 7439369800. Its point 7 (D2 and D3) is not acted on, for the reason in section 1; if Hari confirms it with the thumbs-up line, a later revision may allow local acceptance rehearsals in agent sessions, which changes no contract here.

## 16. Deferred work

- Rehearsal of C18 and C06. Evidence: their stop paths use `pod_watch.Watch` and `LogStream`, which start `kubectl --watch` and `kubectl logs -f` outside `Phase.run` (consumer_repeat.py:439-485). Not on the verdict path of this issue: the decision names C04. Responsible: a later plan on this issue or a new issue, after pull request 2 merges. Prerequisite: pull request 2. Completion evidence: a `pass` report for each. Gate it blocks: the gate list of 5.8 would then add C18 and C06. Workload bound: one plan. Exhaustion action: record the gap and continue.
- Rehearsal of A01, B04, B10 and the batch kinds. It needs its own emulation of `phase.py`'s non-consumer modes; not planned until Hari asks.
- Mutation acceptance of pull request 1. When pull request 1 changes `src/Parchwell.Verifier/Program.cs`, a mutation input (tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py:568-613), docs/agents/factory.md "Evidence pack" requires a passing `verifier-c5-mutation.yml` run on `main` whose measured commit includes pull request 1's merge before any later evidence pack is published; the renewal in section 11 is not that acceptance (docs/operations/verifier-mutation.md:89). Not on the verdict path of this issue, which publishes no verdict; on the path of every later verdict. Responsible: the control session of the next verdict issue, under that issue's approved plan or a decision by Hari; this plan authorizes no mutation dispatch. Completion evidence: that run's `summary.json` as "Evidence pack" defines it. Gate it blocks: evidence-pack publication.
- Fail-fast for B04 and B10 (decision 7439120105 point 8). Their repeats run through `Phase.run_repeats`'s generic comprehension (phase.py:856) and `run_b10_repeats`, not the consumer loop. Not on the verdict path. Responsible: a later plan if Hari asks. Completion evidence: tests of the stop in those loops. Gate it blocks: none. Workload bound: one plan. Exhaustion action: record the gap and continue.
