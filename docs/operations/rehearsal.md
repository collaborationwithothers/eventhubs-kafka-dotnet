The rehearsal runs a consumer scenario's workers against a local Kafka broker on one machine, so a defect of the scenario design or the harness shows before an Azure dispatch. It tests the harness and the design only, never Event Hubs or Kubernetes behaviour, and its result is never evidence. This page records the worker side of the rehearsal; the runner and the dispatch gate are added by later pull requests of issue 736.

The contract is the approved plan of issue 736, revision r4: [plan comment](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/736#issuecomment-7438121382), file `items/736/plan-rehearsal.md` at commit 16fceb4e45e4ced6bc8414baf5752f74cfbe2ef8. Sections 5.1 to 5.3 of that plan are the source of everything below.

## What a rehearsal host is

A rehearsal host is a test class in a test project of the repository. It starts the production worker of one role in a local process, with the production code paths and these replacements and no others:

1. The Kafka client is built with the production configuration, except that `bootstrap.servers` is the local broker address and `ssl.ca.pem` is the rehearsal certificate. Every other setting, including `security.protocol` `sasl_ssl`, `sasl.mechanism` `OAUTHBEARER` and certificate and hostname verification, is unchanged. The change is made on a copy at the moment the client object is built. No recorded setting, registration or compared value sees it, so the recorded `bootstrap.servers` stays `rehearsal.servicebus.windows.net:9093`.
2. The token provider returns an unsecured token that the local broker accepts: header `{"alg":"none"}`, payload `{"sub":"rehearsal-workload-client","exp":<now + 30 minutes>}`, joined as `<header>.<payload>.`. The production OAuth factory, refresh handler and token install run unchanged.
3. Every Azure Blob store the role uses is a directory tree. Blob `N` in container `K` is the file `<root>/K/N`. A file one host writes is what another host reads.
4. No Azure Monitor telemetry is registered. The production telemetry identity check still runs.
5. The workload-identity inputs are synthetic strings, so the production validators run unchanged. Nothing reaches Azure and no host holds an Azure credential.

| Host class | Test assembly | Role |
|---|---|---|
| `Parchwell.LoadGen.Tests.Rehearsal.LoadGenRehearsalHost` | `Parchwell.LoadGen.Tests.dll` | load generator |
| `Parchwell.Enrichment.Tests.Rehearsal.EnrichmentRehearsalHost` | `Parchwell.Enrichment.Tests.dll` | consumer member (`--consumer-processing`) and storage check (`--consumer-storage-check`) |
| `Parchwell.Verifier.Tests.Component.Rehearsal.VerifierRehearsalHost` | `Parchwell.Verifier.Tests.dll` | verifier modes `start-line` and `consumer-verify` |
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
| `PARCHWELL_REHEARSAL_CERTIFICATE_DIR` | certificate host only: the directory it writes to |

The certificate host writes `key.pem` (a PKCS#8 RSA 2048 private key) and `ca.pem` (a self-signed certificate for subject `CN=localhost` with subject alternative names `localhost` and `127.0.0.1`, valid from 1 minute before now for 12 hours).

## Limits

- A rehearsal result is never evidence, and nothing in `results/` cites it.
- The runner that starts them and the gate that requires a passing rehearsal are separate pull requests of the same plan.
