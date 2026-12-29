The rehearsal runs a consumer scenario's workers against a local Kafka broker on one machine, so a defect of the scenario design or the harness shows before an Azure dispatch. It tests the harness and the design only, never Event Hubs or Kubernetes behaviour, and its result is never evidence. This page records the worker side of the rehearsal and the runner that starts it, and the workflow that runs it on a hosted runner; the dispatch gate that requires a passing rehearsal is described under "The gate".

The contract is the approved plan of issue 736, revision r4: [plan comment](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/736#issuecomment-7438121382), file `items/736/plan-rehearsal.md` at commit 16fceb4e45e4ced6bc8414baf5752f74cfbe2ef8. Sections 5.1 to 5.3 of that plan are the source of the host sections below, sections 5.4 to 5.7 and decision 7444769639 (the exec emulation) are the source of "The runner", and the first half of section 5.8 is the source of "The workflow".

## What a rehearsal host is

A rehearsal host is a test class in a test project of the repository. It starts the production worker of one role in a local process, with the production code paths and these replacements and no others:

1. The Kafka client is built with the production configuration, except that `bootstrap.servers` is the local broker address and `ssl.ca.pem` is the rehearsal certificate. Every other setting, including `security.protocol` `sasl_ssl`, `sasl.mechanism` `OAUTHBEARER` and certificate and hostname verification, is unchanged. The change is made on a copy at the moment the client object is built. No recorded setting, registration or compared value sees it, so the recorded `bootstrap.servers` stays `rehearsal.servicebus.windows.net:9093`.
2. The token provider returns an unsecured token that the local broker accepts: header `{"alg":"none"}`, payload `{"sub":"rehearsal-workload-client","exp":<now + 30 minutes>}`, joined as `<header>.<payload>.`. The production OAuth factory, refresh handler and token install run unchanged.
3. Every Azure Blob store the role uses is a directory tree. Blob `N` in container `K` is the file `<root>/K/N`. A file one host writes is what another host reads.
4. No Azure Monitor telemetry is registered. The production telemetry identity check still runs.
5. The workload-identity inputs are synthetic strings, so the production validators run unchanged. Nothing reaches Azure and no host holds an Azure credential.
6. When `PARCHWELL_REHEARSAL_CGROUP` is set, the member's cgroup reader reads its limits and counters from that directory instead of `/sys/fs/cgroup`, so a K02, K03 or K04 member's registration fields `cgroup_v2`, `cpu_max` and `memory_max` come from files the runner wrote, not from a production read (plan k02-run, section 3E.2, issue 922).

| Host class | Test assembly | Role |
|---|---|---|
| `Parchwell.LoadGen.Tests.Rehearsal.LoadGenRehearsalHost` | `Parchwell.LoadGen.Tests.dll` | load generator |
| `Parchwell.Enrichment.Tests.Rehearsal.EnrichmentRehearsalHost` | `Parchwell.Enrichment.Tests.dll` | consumer member (`--consumer-processing`) and storage check (`--consumer-storage-check`) |
| `Parchwell.Verifier.Tests.Component.Rehearsal.VerifierRehearsalHost` | `Parchwell.Verifier.Tests.dll` | verifier modes `start-line` and `consumer-verify`, and the `K03-producer` phase judge |
| `Parchwell.Verifier.Tests.Component.Rehearsal.RehearsalCertificateHost` | `Parchwell.Verifier.Tests.dll` | writes the rehearsal key and certificate |

Each class has one test method, `Given_RehearsalHost_When_Started_Then_RunsRoleOrReturns`. Without `PARCHWELL_REHEARSAL_HOST` set to `1` it returns at once and passes, so ordinary test runs start no worker. With it set, the method runs the role and ends the process with the exit code the production entry point returns for the same run. When the host's own inputs are missing or invalid, the host ends with its own code before the role starts: 64 for the Enrichment host, 2 for the Verifier host and 1 for the LoadGen host. The LoadGen code equals its production failure code, so a runner cannot tell the two apart by the code alone. These three codes are choices of this pull request, not values of the plan. The certificate host runs no role and ends with the exit code of the test runner.

## Variables

| Variable | Value |
|---|---|
| `PARCHWELL_REHEARSAL_HOST` | `1` |
| `PARCHWELL_REHEARSAL_BOOTSTRAP` | `127.0.0.1:<port>` of the local broker |
| `PARCHWELL_REHEARSAL_CA` | absolute path of the certificate PEM file |
| `PARCHWELL_REHEARSAL_STORE` | absolute path of the store root |
| `PARCHWELL_REHEARSAL_ARGS` | a JSON array of strings: the rendered container's `args` |
| `PARCHWELL_REHEARSAL_CGROUP` | optional: a directory the member reads as its cgroup root; the runner sets it for a K02, K03 or K04 member |
| `PARCHWELL_REHEARSAL_CERTIFICATE_DIR` | certificate host only: the directory it writes to |

The certificate host writes `key.pem` (a PKCS#8 RSA 2048 private key) and `ca.pem` (a self-signed certificate for subject `CN=localhost` with subject alternative names `localhost` and `127.0.0.1`, valid from 1 minute before now for 12 hours).

## The runner

`infra/scripts/phase/rehearsal.py` runs one repeat of every configuration of C01, C03, C10, C04, C02, C07, C14, K02, K03, K04, C09 or H02 with the live repeat code, `ConsumerRepeats` of `infra/scripts/phase/consumer_repeat.py`. For C09 it asks more before it counts a configuration, as "The C09 rehearsal" describes. For `K03-producer` and `K03-heap-limit` it runs the scenario's own repeat and judge instead, as "The K03 producer rehearsal" and "The K03 heap-limit rehearsal" describe. For K04 (plan k04-run, section 3D.1) it runs C0 and C1 with CoreDNS query logging turned on before the storage check, confirmed after it, and turned off after repeat 1 by the code of `disable-dns-logging`. The members run the real worker and librdkafka against the local broker, so the pauses, idle closes, reconnects and connection rows are real. The emulator also answers the `kube-system` commands: `can-i` prints `yes`, the ConfigMap is held in memory and starts absent, and there is one CoreDNS pod whose log holds the `CoreDNS-1.12.1` line, one synthetic query for the blob host from each storage check host and ten synthetic queries for the Event Hubs name from each member host. K04 pods carry a synthetic `podIP`. A K04 configuration is `counted` when both verifier statuses are `complete_valid`, the verdict's `k04.subject` shows 5 pauses started and 5 ended, `final_report` true and at least 5 reconnects, and the emulated ConfigMap is absent at the end. It replaces `Phase.run`, through which the repeat code issues the commands that this rehearsal covers, with a local command emulator. The C02 and C07 stops read a pod watch and a log stream that start `kubectl` outside `Phase.run`; the runner replaces those two starts (`start_watch` and `start_log` of the repeat object) with an emulated watch and an emulated log stream. The C18 and C06 watch and log streams are not rehearsed. It reaches no Azure resource and holds no Azure credential. C14 is rehearsed as a scenario like C07: C0 with a third, zombie member Job beside the subject and the witness, and C1 with the overlap Job applied while the first subject instance runs. The C14 repeat deletes no pod and watches none; a fenced first instance ends by itself. For K02 (plan k02-run, section 3E.2, issue 922) and K04 (plan k04-run, section 3D.1), the runner also writes the cgroup files of each such member host (`--consumer-processing`) it starts, because the host runs on the runner, whose own cgroup holds no limit of the member's. The files go in a directory under the repeat's `private` directory, from the limits of the rendered container: `cgroup.controllers` (empty), `cpu.max`, `memory.max` and `cpu.stat` with every counter 0. The runner passes the directory in the variable `PARCHWELL_REHEARSAL_CGROUP`, and the rehearsal host's member reads its limits and counters there, not from `/sys/fs/cgroup`. A container without a readable `resources.limits.cpu` and `resources.limits.memory` gets no directory and no variable, so the verifier's limits fidelity check fails that repeat. The emulator writes no `pods.json` for `collect-job` of a one-container Job, so a K02 or K04 repeat reads no eviction, which the repeat code treats as no eviction. The runner also writes the cgroup files of each K03 member host, as for K02, and in addition `memory.current` and `memory.peak`, each holding `0`, and `memory.events`, holding the lines `low 0`, `high 0`, `max 0`, `oom 0`, `oom_kill 0` and `oom_group_kill 0`; a K02 or K04 member's directory holds exactly the four files.

Run it from the repository root with Python 3.12, PyYAML 6.0.3 and `helm` 4.3.1 on `PATH` (`install-tools.sh <dir> ci` provides them), a running Docker daemon, and the three test projects built in the chosen configuration (`dotnet build Parchwell.slnx -c Release`):

```
PARCHWELL_SCENARIO=C04 PARCHWELL_REHEARSAL_ROOT=<new directory> PARCHWELL_REHEARSAL_BUILD=Release \
  python3 infra/scripts/phase/phase.py rehearse
```

| Variable | Meaning |
|---|---|
| `PARCHWELL_SCENARIO` | `C01`, `C03`, `C10`, `C04`, `C02`, `C07`, `C14`, `K02`, `K03`, `K03-producer`, `K04`, `K03-heap-limit`, `C09` or `H02` |
| `PARCHWELL_REHEARSAL_ROOT` | an empty or absent directory; the rehearsal's whole working tree |
| `PARCHWELL_REHEARSAL_BUILD` | the build configuration of the test assemblies, `Release` or `Debug` |

It supports Ubuntu and macOS, except `K03-producer` and `K03-heap-limit`, which need Linux. CI runs it on Ubuntu only.

For each configuration it starts a fresh broker (a Docker container of the image pinned in `OAuthKafkaFixture.cs`, with a SASL_SSL listener and OAUTHBEARER), then runs the storage check and repeat 1 (`K04` also turns query logging on and off, `K03-producer` and `K03-heap-limit` create a second topic and run the producer repeat and the judge instead). The broker's properties file is copied into the waiting container with `docker cp`; no bind mount is used. The runner removes the container after the configuration, whatever the outcome.

The emulator handles exactly the commands that `Phase.run_mode` and `ConsumerRepeats` issue for these seven scenarios:

| Live command | Emulation |
|---|---|
| `helm template` | runs `helm` for real against `charts/parchwell` |
| `kubectl apply -f` | parses the one Job and starts its container as a host process, chosen by the image reference; exits 1 while a process of that Job name runs. A Job of another name is another host, so the C07 and C14 overlap Job runs beside the first subject instance as a second subject host, and the C14 zombie Job runs beside the subject and the witness as a third member host |
| `lifecycle.sh wait-job` | 0 when the process ended with exit 0; 1 when it ended otherwise or at its `activeDeadlineSeconds`; 124 when it still runs after the given seconds |
| `lifecycle.sh collect-job` | copies the process's output under the artifact directory |
| `kubectl delete job` | ends the process with SIGKILL and forgets the Job |
| `kubectl delete pod <pod> -n parchwell --wait=false` (the C02, C07 and C09 stop) | finds the running host whose pod name is `<pod>`, records the deletion time, sends it SIGTERM and returns 0 at once; SIGKILL goes to the host's process group when the Job's rendered `terminationGracePeriodSeconds` has passed and the process has not ended. The Job stays known, so the repeat's wait, collection and Job delete find it. Exit 1 when no running host has that pod name or the Job rendered no grace period. Any other `kubectl delete pod` form is unsupported |
| `kubectl get pods` (also the C07 and C14 overlap read) | one pod for the Job, with its uid, the Job's own container (`enrichment-consumer` for a consumer Job, the role name for the load generator and verifier) in a `running` state while the process runs and a `terminated` state once it ended (exit code 137 for SIGKILL), and, after the pod delete form has named that pod and while the process still runs, a `deletionTimestamp` and `deletionGracePeriodSeconds`. The overlap read therefore finds the first instance running until its pod is deleted (C07) or until the process ends (C14, which deletes no pod) |
| `kubectl logs` | the process's standard output, then its standard error |
| `kubectl get pod <pod> --watch --output-watch-events` (the C02, C07 and C09 stop, emulated watch) | no process; it follows only the pod it names, so the events of a second host (the C07 overlap instance) are not recorded: two `MODIFIED` events, one with `deletionTimestamp` and `deletionGracePeriodSeconds` when the pod delete runs and one with a `terminated` state when the process has ended, appended when its end time is set, so the repeat's wait cannot return before it |
| `kubectl logs -f <pod>` (the C02, C07 and C09 stop, emulated log stream) | no process: a file that holds the standard output and standard error of the host whose pod it names, once the stream is stopped |
| `kubectl exec` of the C04 phase C1 pause and resume | the stop script sends SIGSTOP to the Job's host process and prints its process ID and the time (`date +%s.%N` format); the continue script with a PID sends SIGCONT and prints the time, and the continue script without a PID prints the PID and the time as the stop script does. Exit 3 when the Job's pod has no running host process: in the live scripts exit 3 means that no process matched, but kubectl's own failure code for a pod that does not exist is not rehearsed. Any other `kubectl exec` is unsupported |
| `az storage blob list`, `show`, `download` (with `--if-match`, or with an inclusive `--start-range` and `--end-range`) | the file store under `<root>/<configuration>/store` |

Any other command returns exit 97, and the rehearsal ends with `rehearsal_command_unsupported`.

The image references in the synthetic phase inputs are `rehearsal.invalid/parchwell/<worker>@sha256:<64 repeated digits>`: `1` for the load generator, `2` for the verifier and `3` for Enrichment. They match the chart schema, and no image is ever pulled. Environment values that are exactly `/app` become the directory of the host's test assembly, and values that start with `/work/` become a new directory under `<root>/<configuration>/work/<job>/`. Other synthetic values in the phase inputs: the Event Hubs namespace `rehearsal` with bootstrap value `rehearsal.servicebus.windows.net:9093` and topics `document-events`, `document-state` and `document-events-dlq`; the blob account URL `https://rehearsal.blob.core.windows.net` with containers `ledger`, `verifier` and `claim-check`; the private endpoint addresses `127.0.0.1`; the cluster namespace `parchwell` and the service accounts `loadgen`, `verifier` and `enrichment-consumer`, each with the client ID `rehearsal-workload-client` (the all-zero GUID for `K03-producer`, whose judge accepts only a GUID, and for `K03-heap-limit`) and the subject `system:serviceaccount:parchwell:<name>`; and the Application Insights connection string `InstrumentationKey=00000000-0000-0000-0000-000000000000`, which no host uses. A host inherits only `PATH`, `HOME`, `USER`, `LOGNAME`, `TMPDIR`, `LANG`, `LC_ALL`, `LC_CTYPE` and a few `DOTNET_` variables from the runner, plus the rendered container environment.

The runner writes `<root>/rehearsal-report.json` and exits 0 only when `result` is `pass`:

```json
{"schema_version": 1, "scenario": "C04", "source_commit": "<40 lowercase hex>",
 "configurations": [
   {"configuration": "C0", "outcome": "counted", "verify_wait": 0,
    "root_status": "complete_valid", "consumer_status": "complete_valid", "reasons": []},
   {"configuration": "C1", "outcome": "not_counted", "verify_wait": 1,
    "root_status": "complete_valid", "consumer_status": "incomplete", "reasons": ["consumer_commit_frontier_short"]}],
 "result": "fail", "failure": null}
```

`outcome` is `counted` when the repeat's `verify` record has `wait` 0 and the verifier's `result.json` has root and consumer status `complete_valid`. It is `not_counted` when either condition fails. A K04 configuration that meets both is still `not_counted`, with the `failure` null, when it has one of these `reasons`: `pauses_not_five`, `no_final_report`, `reconnects_below_five` or `query_logging_not_off`. So is a C09 configuration that meets both and fails a condition of "The C09 rehearsal". It is `not_run` when the configuration never reached its `verify` record. `root_status`, `consumer_status` and `reasons` are null when the verifier wrote no `result.json`. A repeat where the two conditions disagree is `not_counted` with the failure `rehearsal_status_disagreement`. The report is for the people who read it. No file under `results/` cites it.

| Failure | When | Exit |
|---|---|---|
| `rehearsal_scenario_unsupported` | the scenario is not C01, C03, C10, C04, C02, C07, C14, K02, K03, K03-producer, K04, K03-heap-limit, C09 or H02 | 2 |
| `rehearsal_root_not_empty` | the root exists and is not empty (no report is written into it) | 2 |
| `rehearsal_docker_unavailable` | `docker version` exits other than 0 | 2 |
| `rehearsal_host_assembly_missing` | a host test assembly is absent for the build configuration | 2 |
| `rehearsal_certificate_failed` | the certificate host fails or does not write both files | 2 |
| `rehearsal_broker_not_ready` | the broker log has no `Transitioning from RECOVERY to RUNNING` within 120 s, or topic creation fails | 1 |
| `rehearsal_command_unsupported` | the repeat code issued a command the emulator does not handle | 1 |
| `rehearsal_status_disagreement` | see above | 1 |

The 120 s is a policy value of the plan, not a measurement. A failure at exit 1 during a configuration records that configuration as `not_counted` (or `not_run`), records later configurations as `not_run`, and still writes the report.

## The K03 producer rehearsal

The rehearsal of `K03-producer` or `K03-heap-limit` runs both phases, `C0` and `C1`, against the local emulator (plan k03-producer-run, section 3E; plan k03-heap-limit-run, section 4.5).
In each it runs repeat 1 through the [scenario's run module](k03-producer-run.md) and then the phase judge.
Repeats 2 to 5 are recorded as not attempted.
It waits for no role grant, because the emulator has no role assignment.
There is no storage check and no consumer member.

The judge is the production judge of the verifier, started by the same test host as the other verifier modes.
The host uses the local file store in place of the judge's two Blob stores and sends no telemetry.

The emulator adds these forms for it.

| Live command | Emulation |
|---|---|
| `kubectl auth can-i <verb> networkpolicies.networking.k8s.io` | answers `yes` |
| `kubectl apply -f` of the two-container Job | starts one host for each container, `producer` first, with one shared output directory. The publisher gets the producer's process ID in `PARCHWELL_REHEARSAL_PRODUCER_PID_FILE`. A Job with one failing host is a failed Job |
| `kubectl apply -f` of a NetworkPolicy | `docker pause` of the broker. The policy document is kept |
| `kubectl get networkpolicy <name>` | the kept document, or nothing |
| `kubectl delete networkpolicy <name>` | `docker unpause` of the broker once no policy remains |
| `kubectl get pods`, `lifecycle.sh collect-job` | one pod with both containers. `collect-job` also writes `pods.json`, which the run module reads |

A producer whose rendered memory limit is below 1024 MiB, and that has no `DOTNET_GCHeapHardLimitPercent`, is killed with SIGKILL 20 s after its journal holds `window_start`, and its container reports `OOMKilled`. This is a scripted stand-in for the kernel's kill, not a memory limit, and both numbers are choices of the plan. Each cgroup directory also holds a `memory.stat` with `anon 0` and `file 0`.

A `K03-producer` configuration is `counted` when the candidate's repeat 1 has status `complete_valid` and ending `queuefull_before_oom` in `C0`, or
`oom_before_queuefull` in `C1`.
Otherwise it is `not_counted`, and `reasons` holds the repeat's reasons and its ending.
The judge's exit code is not used: the phase is never complete with one repeat, so the judge always exits 1.

This rehearsal cannot show:

- the real memory limit or the kernel's OOM kill (the kill is a scripted signal);
- whether the publisher survives that kill;
- whether Cilium enforces the policy (the broker is paused);
- DNS, Microsoft Entra ID or Blob access under the policy;
- the search for the producer across containers in `/proc`;
- the role assignments;
- the load generator's real cgroup files (the memory counters are static);
- five repeats in a row, or the wait for the role grant.

It is never evidence about K03.
The publisher reads `/proc`, so this rehearsal needs Linux. The runner does not refuse another platform, and a result from one means nothing.

## The K03 heap-limit rehearsal

`K03-heap-limit` is rehearsed as "The K03 producer rehearsal" describes, with its own counting rule (plan k03-heap-limit-run, section 4.5).
The scripted kill reaches only a producer that has no `DOTNET_GCHeapHardLimitPercent`, so the `C0` producer is killed and the `C1` producer is not.

A configuration is `counted` when repeat 1 has status `complete_valid`, its `produce.first_queue_full_ms` is not null, and its ending is `oom_killed` in `C0` or `survived` in `C1`.
Otherwise it is `not_counted`, and `reasons` holds the repeat's reasons and its ending.
`reasons` also holds `queue_never_full` when `produce.first_queue_full_ms` is null.
That is so when the queue never filled, and also for every repeat that is not `complete_valid`, because the judge then reports no produce counts.

This rehearsal cannot show:

- a real memory limit, the kernel's kill, or the publisher's survival of it;
- whether a lowered heap limit changes anything;
- a managed out-of-memory error, or its exit code in a pod;
- the heap limit that the runtime computes in the pod;
- whether Cilium enforces the policy;
- Microsoft Entra ID, DNS or Blob access;
- the role grants, or the wait for them;
- five repeats in a row.

It is never evidence about K03. Like the `K03-producer` rehearsal, it needs Linux.

## The C09 rehearsal

The rehearsal of `C09` runs repeat 1 of C0 and of C1 through `ConsumerRepeats.repeat`, with the emulated pod watch and log stream that C02 uses for its stop (plan c09-run, section 3D.1, issue 1066). The members run the real worker and librdkafka against the local broker, and the real verifier judges each repeat.

A configuration is `counted` when both verifier statuses are `complete_valid`, as for every scenario, and also:

- the subject has at least one commit entry after the stop in C0, and none in C1 (`subject_commit_entries_after_stop`);
- in C1, the verdict's `c09.rate.state` is `above_limit` and its `c09.client.throttle_time.state` is not `unavailable`;
- in C1, the two members committed on partitions that include 0 and 16, and the subject committed on one partition only;
- `infra/scripts/phase/commit_version.py` reads an OffsetCommit version from the log files of both members.

Otherwise it is `not_counted`, and `reasons` names what failed: `no_commit_after_stop`, `commit_after_stop`, `rate_not_above_limit`, `throttle_time_unavailable`, `commit_partitions` or `offset_commit_version_missing`.

It cannot show the Event Hubs commit limit, a throttle time, any Event Hubs answer or its OffsetCommit version, or commit times over the private endpoints. It is never evidence about C09.

## The workflow

`.github/workflows/scenario-rehearsal.yml` runs the rehearsal on a GitHub-hosted `ubuntu-24.04` runner. It triggers only on `workflow_dispatch`, with one input `scenario` (`C01`, `C03`, `C10`, `C04`, `C02`, `C07`, `C14`, `K02`, `K03`, `K03-producer`, `K04`, `K03-heap-limit`, `C09` or `H02`), and its run name is `Rehearsal <scenario>`. It has `contents: read` permission, no environment, no secret and no `id-token`, so it holds no Azure credential. Only `main` is accepted.

Its single job has a 360-minute timeout, a policy value matching the scenario jobs' bound and not a measurement; a rehearsal cut off by it fails closed. The steps are: require `refs/heads/main`; check out the dispatched commit without persisted credentials; install the pinned tools with `install-tools.sh <dir> ci`, which provides Python 3.12 packages in `<dir>/venv`, `helm` and the rest; set up the SDK from `global.json`; `dotnet build Parchwell.slnx -c Release`; run `phase.py rehearse` with the venv Python; upload `rehearsal-report.json` as artifact `rehearsal-<scenario>-<run id>-<run attempt>`, also after a failure. The run concludes `success` only when `rehearse` exits 0.

A cancelled run: GitHub sends SIGINT to the step's entry process, which for a `run` step is `bash`, not `rehearse`; if that process has not exited after 7500 ms it sends SIGTERM, waits 2500 ms and then kills the process tree ([workflow cancellation](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-cancellation), read 2026-12-05). `rehearsal.py` closes its emulator only on SIGTERM. Whether that handler runs on a cancel is not tested, so a cancel can leave a broker container or host process behind. It affects only that job's runner, because GitHub documents that each GitHub-hosted runner is a new virtual machine ([GitHub-hosted runners](https://docs.github.com/en/actions/concepts/runners/github-hosted-runners), read 2026-12-05); that no state outlives the job is inferred from this.

## The gate

Job `probe` of `.github/workflows/scenario.yml` has a step `rehearsal`, "Require a passing rehearsal of this commit", after the step `select` and before any step that installs a tool, logs in to Azure or applies infrastructure. It runs `python3 infra/scripts/phase/phase.py require-rehearsal` with `GITHUB_TOKEN`, and the workflow's top-level `permissions` gain `actions: read` for it. Section 5.8 of the plan is the source.

For a dispatch of a scenario listed in `REHEARSAL_GATED` in `infra/scripts/phase/phase.py`, whatever its `run_kind`, the gate sends one `GET` of the runs of `scenario-rehearsal.yml` for the dispatched commit (`head_sha`, `status=success`, `event=workflow_dispatch`, `per_page=100`) and prints one of:

| Output | Exit | Meaning |
|---|---|---|
| `rehearsal_gate=pass run=<id>` | 0 | some run has `head_sha` equal to the dispatched commit, `head_branch` `main`, `path` `.github/workflows/scenario-rehearsal.yml`, `conclusion` `success` and `display_title` `Rehearsal <scenario>` |
| `rehearsal_gate=fail` | 1 | the list holds no such run |
| `rehearsal_gate=unavailable` | 1 | the request failed or did not finish within 60 s in total, the body is not a JSON object with a `workflow_runs` array, or `GITHUB_REPOSITORY`, `GITHUB_SHA` or `GITHUB_TOKEN` is missing or malformed |
| `rehearsal_gate=not_applicable` | 0 | any other scenario; no request is sent |

On exit 1 no later step of job `probe` runs except the steps with `always()`, because GitHub applies a default `success()` check to a step unless its `if` uses a status check function ([status check functions](https://docs.github.com/en/actions/reference/workflows-and-actions/expressions), read 2026-12-05), and the conditions of those steps keep every Azure step from running because step `prepare` did not run. Job `full-C3` then finds no image digests from job `probe`, decides `workload=false`, applies no infrastructure and starts no worker. It still logs in and runs the dispatch-end AKS stop, as it does after any other failure of job `probe`.

What an operator must do: the gate looks for a rehearsal of the exact commit the scenario run is dispatched on. After any merge to `main`, dispatch `scenario-rehearsal.yml` for the scenario on `main` and wait for it to conclude `success` before dispatching the scenario run. A rehearsal of an earlier commit does not count. A cancelled or failed rehearsal does not count. C18, C06, B04, B10 and the other scenarios are not gated and are not rehearsed. C02 is gated from pull request 3 of the C02 split, and its rehearsal can pass from pull request 5 of that split, which adds C02 to the rehearsal runner and the rehearsal workflow. C07 is gated from pull request 3 of the C07 split, and its rehearsal can pass from pull request 5 of that split, which adds C07 to the rehearsal runner and the rehearsal workflow.

The C14 fencing smoke workflow, `.github/workflows/c14-fencing-smoke.yml`, runs the same gate as a step of its `smoke` job, with `PARCHWELL_SCENARIO` set to `C14` for that step only. It passes only on a run titled `Rehearsal C14`, which the `C14` option of `scenario-rehearsal.yml` produces. C14 is a gated name because of this smoke and, from pull request 3 of the C14 split, because `scenario.yml` offers C14. From pull request 3 of the C14 split, `scenario.yml` offers C14 and the existing C14 gate applies to it; from pull request 5 of the C14 split, a `Rehearsal C14` run rehearses the C14 scenario, not the fencing smoke, and the smoke's gate step passes on such a run. The list "C18, C06, B04, B10 and the other scenarios are not gated" keeps its meaning; the C06 static smoke is not gated, and the C14 smoke is gated through its own step.

The K02 CPU smoke workflow, `.github/workflows/k02-cpu-smoke.yml`, runs the same gate as a step of its `smoke` job, with `PARCHWELL_SCENARIO` set to `K02`, as the job and the `stop` job also set it. It passes only on a run titled `Rehearsal K02`, which the `K02` option of `scenario-rehearsal.yml` produces. From pull request 5 of plan k02-run, that run rehearses the K02 scenario, not the CPU smoke ([K02 CPU smoke](k02-cpu-smoke.md)), and the smoke's gate step passes on such a run. From pull request 3 of that plan, `scenario.yml` offers K02 and the same gate applies to it.

The K03 memory smoke workflow, `.github/workflows/k03-memory-smoke.yml`, runs the same gate as a step of its `smoke` job, with `PARCHWELL_SCENARIO` set to `K03`, as the job and the `stop` job also set it. It passes only on a run titled `Rehearsal K03`, which the `K03` option of `scenario-rehearsal.yml` produces. From pull request 5 of plan k03-run, that run rehearses the K03 scenario, not the memory smoke ([K03 memory smoke](k03-memory-smoke.md)), and the smoke's gate step passes on such a run.
The K03 producer smoke workflow, `.github/workflows/k03-producer-smoke.yml`, runs the same gate as a step of its `smoke` job, with `PARCHWELL_SCENARIO` set to `K03-producer`. It passes only on a run titled `Rehearsal K03-producer`, which the `K03-producer` option of `scenario-rehearsal.yml` produces. A `Rehearsal K03` run does not count. That run now rehearses the `K03-producer` scenario, not the smoke, and the smoke's gate step passes on it. Plan k03-producer-smoke, section 2.4, added K03-producer to `REHEARSAL_GATED`.
`scenario.yml` offers K04, and its dispatch needs a passing run titled `Rehearsal K04` of the same commit, which the `K04` option of `scenario-rehearsal.yml` produces and which rehearses the scenario.
The K03 heap-limit cluster trial workflow, `.github/workflows/k03-heap-cluster-trial.yml`, runs the same gate as a step of its `smoke` job, with `PARCHWELL_SCENARIO` set to `K03-heap-limit`. It passes only on a run titled `Rehearsal K03-heap-limit`, which the `K03-heap-limit` option of `scenario-rehearsal.yml` produces. Plan k03-heap-cluster-trial, section 4.9, added K03-heap-limit to `REHEARSAL_GATED`. From plan k03-heap-limit-run, that run rehearses the `K03-heap-limit` scenario, not the trial.

`scenario.yml` offers C09, and its dispatch needs a passing run titled `Rehearsal C09` of the same commit, which the `C09` option of `scenario-rehearsal.yml` produces and which rehearses the scenario. The C09 commit smoke and its workflow are removed ([C09 commit smoke](c09-commit-smoke.md)).

From pull request 5 of plan k03-producer-run, `scenario.yml` offers `K03-producer` and the same gate applies to it. For that scenario, job `full-C3` also tries the leftover policy cleanup after a failed gate ([K03 producer run](k03-producer-run.md), "Dispatch").

From pull request 4 of plan k03-heap-limit-run, `scenario.yml` offers `K03-heap-limit`. Its dispatch needs a passing run titled `Rehearsal K03-heap-limit` of the same commit, and it has the same leftover policy cleanup.

`scenario.yml` offers H02, and its dispatch needs a passing run titled `Rehearsal H02` of the same commit, which the `H02` option of `scenario-rehearsal.yml` produces. That run rehearses repeat 1 of C0, and it is `counted` when both verifier statuses are `complete_valid`, as for C01. It shows nothing about the Azure lag log or about the lag that Event Hubs reports.

The gate checks that a rehearsal ran and concluded `success`; it does not read the rehearsal's report. That `GITHUB_TOKEN` with `actions: read` may list workflow runs is inferred, not read: GitHub's [workflow syntax](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax) (`permissions`, `actions: read|write|none`, read 2026-12-05) defines the permission, and the [list workflow runs route](https://docs.github.com/en/rest/actions/workflow-runs) and its [permission table](https://docs.github.com/en/rest/authentication/permissions-required-for-fine-grained-personal-access-tokens) (the route needs Actions `read`, read 2026-12-05) define what the route needs. The sweeper already lists runs with `actions: read` (`.github/workflows/sweeper.yml` lines 7 to 9). The first real call of the gate is the first dispatch of a gated scenario after this change merges, and a failure there fails closed before any Azure step.

## Limits

- A rehearsal result is never evidence, and nothing in `results/` cites it.
- The gate checks the conclusion of a rehearsal run of the dispatched commit, not the content of its report, and a passing rehearsal says nothing about Event Hubs or Kubernetes behaviour.
- The local host is not started as `dotnet /app/Parchwell.Enrichment.dll`, so the rehearsal does not exercise the real process matcher of the C04 pause scripts (issue 651, decision 7443482174). That matcher is covered by the C04 redesign plan's own acceptance. The rehearsal covers the pause timing and the pause and resume behaviour.
- A C07 rehearsal runs its members against Apache Kafka; its revoked counts and pauses are not evidence about Event Hubs.
- A C14 rehearsal runs its members against Apache Kafka; which instance it fences is not evidence about Event Hubs.
- From pull request 3 of plan k02-run, `scenario.yml` offers K02 and the existing K02 gate applies to it; from pull request 5, a `Rehearsal K02` run rehearses the scenario, not the CPU smoke.
- From pull request 3 of plan k03-run, `scenario.yml` offers K03 and the existing K03 gate applies to it; from pull request 5, a `Rehearsal K03` run rehearses the scenario, not the memory smoke.
- A K02 rehearsal writes each member's cgroup files from its rendered limits, with zero counters; it shows the scenario's path, not throttling or `ProcessorCount` under a limit.
- A K03 rehearsal writes each member's `memory.max` from its rendered limit, with static memory counters; it shows the scenario's path, not memory growth or an OOM kill.
- A `K03-producer` rehearsal runs on Linux only. `scenario-rehearsal.yml` offers it, and its hosted runner is Linux.
- A `K03-heap-limit` rehearsal runs on Linux only, and `scenario-rehearsal.yml` offers it. What it cannot show is listed under "The K03 heap-limit rehearsal".
- A C02 rehearsal sends SIGTERM to a local test-host process, not to a container's main process, and its broker is Apache Kafka, so its takeover timings are not evidence about Event Hubs.
- A K04 rehearsal cannot show: a real CoreDNS log or restart, or the `kube-system` permission; `ndots:5`, search domains or any real DNS query; the number of queries per resolution; `resolutions` against `connects`; how Event Hubs or Azure closes connections; log ingestion; or the workflow's cleanup steps. Its DNS counts are synthetic. It is never evidence about K04.
- The emulator does not model Kubernetes: pod security settings, resource limits and real pod status are not rehearsed. The Event Hubs service is not rehearsed either; the local broker is Apache Kafka.
