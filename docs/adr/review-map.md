# Which decision records a change must be read against

This file links the decision records in this folder to the files that they bear on. `scripts/adr-reading.py` reads it and prints the records that the author and the reviewer of a change must read. When this file does not cover a changed file, or a record has changed since its links were checked, the script tells you to read more, never less.

## How the links are used

- A path that ends in `/` covers everything below it. In any other path, `*` stands for any characters except `/`.
- When several rows cover a file, all their records are read.
- `none` means that no record bears on these files. A more exact row can still add records.
- A number with `?` is read only when the file or its path, before or after the change, holds one of the record's scope words. Upper and lower case are the same.
- A record that a changed file names is read too, except where every row that covers the file says `none`.
- A changed record is read, with every record that it names.
- Every review reads a record that has no row under "Records", or whose version there is not its version on `main`. To change that, check its links and set the version that `git hash-object docs/adr/ADR-<NNN>.md` prints for the text that will be merged.

## Records

Each row quotes one sentence that a change could contradict. Only records that limit themselves to named scenarios have scope words.

| Record | Links checked at version | Scope words | Sentence that a change could contradict |
|---|---|---|---|
| 001 | `a12389fe961010e0ea4dcff4e802235725da8c35` | | Key by document (`tenantId-documentId`) |
| 002 | `f1409bb348b59414cbc6bf77989fb9a19179b558` | | Partition count on `document-state` is fixed at creation |
| 003 | `a3dc4b802611297f3cefbc0b106939065133a107` | | Local authentication disabled on the namespace. One user-assigned identity per workload |
| 004 | `b78603d48f50f3a6a447e937ada194bb829f5ee4` | | All clients, including the test runner, must be inside the VNet or peered. |
| 005 | `8eb1b6b46a118c1ebde584d5525dadf39a6de45e` | | Exactly-once claims are explicitly not made. |
| 006 | `be5a79e1929b7fe5daaf5ac6b0c25c0f9de4e66b` | | Blob access is Entra-only with shared key disabled, over private endpoint. |
| 007 | `82ea576e6b8b493c59b675a6ebc3480c76917bfd` | | Managed Prometheus is deferred |
| 008 | `0733297bf8e57cd473c84d432121f6e0f476ecbb` | | Load pods cannot steal CPU or network from clients under test on the same node. |
| 009 | `6909f578dde8b356e9e4f30c841ad502fcdd00eb` | | Recorded, not built in v1. |
| 010 | `e5ba08236592d03173d59d300551937c1dbf1634` | | This repo's Terraform reads the zones as data sources |
| 011 | `b87091bdbbd72e3d33a07d83b8d47359d8b46dab` | | Every module is pinned to an exact version. |
| 012 | `d1b15b1473c9ee7f18fbd8f543a1b195664da0dd` | | The handler only appends the row to an in-memory buffer |
| 013 | `00167ea6a56b6a189614000bc358d83d4712e3bd` | | The verifier therefore sets `auto.offset.reset = error` |
| 014 | `4200bfbffbb924a54936618017ef5fc545060b4b` | | expected.yaml is used only to assess results after the run and cannot affect deployment. |
| 015 | `978fafe76fe632803bcfd36575d7a237ade84b5d` | | Preview features never enter the baseline. |
| 016 | `c27eb089ce9fa1606688b475a37ad6d84914ab1b` | | nothing in `results/` cites it |
| 017 | `990454f67817c3ed5b5d2a931d274cc3a314d338` | | Each Job sets `backoffLimit: 0` and `restartPolicy: Never`. |
| 018 | `26b6a959eba72492e6b3f9db29c73fe48bcd9925` | | The merge rule requires a completed Codex review of the head commit |
| 019 | `e22e6e0c0287ac7644c885946fb5eafd691b2f68` | | no new content check is added to `Parchwell.LoadGen` |
| 020 | `0b51bde8faa6559a313605ea10f46b15290b29df` | | No production .NET code in this repository starts a CLI tool or uses the Kubernetes API in any form. |
| 021 | `cd03c6683a624e0e3c20175be170f939eb6fceae` | B10, abrupt, restart, self-kill, selfkill, successor | This ADR applies only to repeats of scenario B10. |
| 022 | `b1fa51046ca9a3994b16b37a2f4a8e31a1e007ef` | C01, C02, C03, C04, C06, C07, C09, C10, C14, C18, H02, K02, K03, K04, consumer, enrichment | Every other scenario keeps ADR-012, ADR-013, ADR-019 and ADR-020 unchanged. |
| 023 | `b06c1025ddfcb9a17cdae3d001325d6a7cf8af66` | | the environment admits only `main` |
| 024 | `ef0bde09892864a0e46174330703517c851fdf00` | K03, producer-subject, producersubject, producer_subject, stall | These bullets apply to repeats of K03-producer and K03-heap-limit, the producer-subject dispatches, only. |

## Paths

| Path | Records | Why |
|---|---|---|
| `src/Parchwell.Kafka/` | 001 002 003 005 006 007 012 013 014 015 019 020 021 022 024 | Client settings, sign-in, statistics and telemetry that every worker uses |
| `src/Parchwell.LoadGen/` | 001 002 003 005 006 007 008 012 013 014 015 017 019 020 021? 022? 024? | Producer, ledger, manifest and evidence capture |
| `src/Parchwell.LoadGen/Run/` | 021 | Shared run code that B10's exceptions change |
| `src/Parchwell.LoadGen/Common/` | 021 | Monitoring that B10's producer uses too |
| `src/Parchwell.LoadGen/ProducerSubject/` | 024 | K03's producer subject and publisher |
| `src/Parchwell.LoadGen/Program.cs` | 021 024 | Starts every producer mode |
| `src/Parchwell.LoadGen/*.csproj` | 021 024 | Decides what the producer image holds |
| `src/Parchwell.Verifier/` | 001 002 003 005 006 007 012 013 014 015 017 019 020 021? 022? 024? | The judge of a run's evidence |
| `src/Parchwell.Verifier/*.cs` | 021 022 024 | Host files that choose the verifier's mode |
| `src/Parchwell.Verifier/*.csproj` | 021 022 024 | Decides what the verifier image holds |
| `src/Parchwell.Verifier/StartLine/` | 021 | B10's repeats use the same start line |
| `src/Parchwell.Verifier/Common/` | 021 022 024 | Shared code of the judges, those of B10, the consumer items and K03 included |
| `src/Parchwell.Verifier/Judge/` | 021 022 | Judges every scenario's phase |
| `src/Parchwell.Verifier/VerifyRun/` | 021 022 | Checks each repeat, with the exceptions of B10 and the consumer items |
| `src/Parchwell.Verifier/VerifyRun/ProducerSubject/` | 024 | Judges K03's producer subject |
| `src/Parchwell.Enrichment/` | 001 002 003 005 006 007 012 014 015 017 019 020 022 | The consumer under test |
| `src/Parchwell.Scenarios/` | 001 002 003 005 006 007 008 012 013 014 015 016 019 020 021 022 024 | Loads and checks every scenario definition |
| `tests/Parchwell.Kafka.Tests/` | 001 002 003 005 007 012 013 014 015 016 019 020 021 022 024 | As the client code, and component tests |
| `tests/Parchwell.LoadGen.Tests/` | 001 002 003 005 006 007 008 012 013 014 015 016 017 019 020 021? 022? 023 024? | As the load generator, and component tests |
| `tests/Parchwell.LoadGen.Tests/Abrupt/` | 021 | Tests of B10's producer end |
| `tests/Parchwell.LoadGen.Tests/Restart/` | 021 | Tests of B10's restart |
| `tests/Parchwell.LoadGen.Tests/ProducerSubject/` | 024 | Tests of K03's producer subject |
| `tests/Parchwell.LoadGen.Tests/Contracts/` | 021 | Tests of the shared run code that B10's exceptions change |
| `tests/Parchwell.LoadGen.Tests/Evidence/` | 021 | Tests of the shared run code that B10's exceptions change |
| `tests/Parchwell.LoadGen.Tests/Execution/` | 021 | Tests of the shared run code that B10's exceptions change |
| `tests/Parchwell.LoadGen.Tests/Ledger/` | 021 | Tests of the shared run code that B10's exceptions change |
| `tests/Parchwell.LoadGen.Tests/Publication/` | 021 | Tests of the shared run code that B10's exceptions change |
| `tests/Parchwell.LoadGen.Tests/Rehearsal/` | 021 022 | Whole configurations against a local broker |
| `tests/Parchwell.Verifier.Tests/` | 001 002 003 005 006 007 012 013 014 015 016 017 019 020 021? 022? 023 024? | As the verifier, and component tests |
| `tests/Parchwell.Verifier.Tests/Consumer/` | 022 | Tests of the consumer judgement |
| `tests/Parchwell.Verifier.Tests/Judge/` | 021 022 | Tests of the phase judge |
| `tests/Parchwell.Verifier.Tests/Judgement/` | 021 022 | Tests of the repeat judgement |
| `tests/Parchwell.Verifier.Tests/Window/` | 021 022 024 | Tests of the run window |
| `tests/Parchwell.Verifier.Tests/Input/` | 021 022 | Tests of the evidence input |
| `tests/Parchwell.Verifier.Tests/Phase/` | 021 022 024 | Tests of the phase results |
| `tests/Parchwell.Verifier.Tests/Results/` | 021 022 024 | Tests of the result types |
| `tests/Parchwell.Verifier.Tests/A01/` | 021 022 | Tests of a judgement in shared code |
| `tests/Parchwell.Verifier.Tests/B04/` | 021 022 | Tests of a judgement in shared code |
| `tests/Parchwell.Verifier.Tests/LedgerBatch/` | 021 022 | Tests of a judgement in shared code |
| `tests/Parchwell.Verifier.Tests/Storage/` | 021 022 024 | Tests of evidence storage |
| `tests/Parchwell.Verifier.Tests/ProducerSubject/` | 024 | Tests of the K03 judgement |
| `tests/Parchwell.Verifier.Tests/Component/Rehearsal/` | 021 022 | Whole configurations against a local broker |
| `tests/Parchwell.Enrichment.Tests/` | 001 002 003 005 006 007 012 014 015 016 017 019 020 021? 022 023 | As the consumer, and component tests |
| `tests/Parchwell.Enrichment.Tests/Rehearsal/` | 021 | Whole configurations against a local broker |
| `tests/Parchwell.Scenarios.Tests/` | 001 002 003 005 006 007 008 012 013 014 015 016 019 020 021 022 024 | As the scenario loader |
| `tests/Parchwell.ArchitectureTests/` | 003 014 015 016 017 019 020 021 022 023 024 | Rules about processes, identities and deployment |
| `tests/fixtures/` | 001 003 005 012 013 015 016 019 | Saved evidence and a stand-in cluster |
| `tests/terraform/` | 002 003 004 006 007 008 010 011 012 020 022 024 | Checks of the infrastructure code |
| `tests/verification-fixtures/` | none | Inputs for compiler and reference checks; they hold no design |
| `charts/` | 002 003 004 006 007 008 012 013 014 017 019 020 021? 022? 024? | Jobs, identities, node pools, limits and telemetry |
| `charts/parchwell/values*` | 021 022 024 | Limits and switches for every kind of Job |
| `charts/parchwell/Chart.yaml` | 021 022 024 | Version of the chart for every kind of Job |
| `charts/parchwell/templates/serviceaccounts.yaml` | 022 024 | Identities of the consumer and producer pods |
| `scenarios/` | 001 002 003 005 006 008 012 013 014 015 016 019 020 021? 022? 023 024? | What runs and what is predicted |
| `scenarios/B10/` | 021 | The scenario itself |
| `scenarios/K03-producer/` | 022 024 | The scenario itself |
| `results/` | 001 002 003 005 008 012 013 014 015 016 017 019 020 021? 022? 024? | Published results and their evidence |
| `results/B10/` | 021 | The scenario itself |
| `results/K03/` | 022 024 | The scenario itself |
| `scenarios/C01/` | 022 | The scenario itself |
| `scenarios/C02/` | 022 | The scenario itself |
| `scenarios/C03/` | 022 | The scenario itself |
| `scenarios/C04/` | 022 | The scenario itself |
| `scenarios/C06/` | 022 | The scenario itself |
| `scenarios/C07/` | 022 | The scenario itself |
| `scenarios/C10/` | 022 | The scenario itself |
| `scenarios/C14/` | 022 | The scenario itself |
| `scenarios/C18/` | 022 | The scenario itself |
| `scenarios/K02/` | 022 | The scenario itself |
| `scenarios/K03/` | 022 | The scenario itself |
| `results/C01/` | 022 024 | The scenario itself |
| `results/C02/` | 022 024 | The scenario itself |
| `results/C03/` | 022 024 | The scenario itself |
| `results/C04/` | 022 024 | The scenario itself |
| `results/C06/` | 022 024 | The scenario itself |
| `results/C07/` | 022 024 | The scenario itself |
| `results/C10/` | 022 024 | The scenario itself |
| `results/C14/` | 022 024 | The scenario itself |
| `results/C18/` | 022 024 | The scenario itself |
| `results/K02/` | 022 024 | The scenario itself |
| `infra/persistent/` | 003 004 006 007 010 011 012 020 | Network, identities, registry and archive that stay |
| `infra/cluster/` | 003 004 007 008 010 011 020 022 024 | The cluster, its node pools and its monitoring |
| `infra/ephemeral/` | 001 002 003 004 006 007 009 010 011 012 020 022 024 | The namespace, topics, storage and roles of a run |
| `infra/scripts/` | 002 003 004 005 006 007 008 010 011 012 013 014 015 016 017 019 020 021? 022? 023 024? | Runs, waits, collects evidence and cleans up |
| `infra/scripts/phase/phase.py` | 021 022 024 | Runs every kind of repeat |
| `infra/scripts/phase/phase.sh` | 021 022 024 | Runs every kind of repeat |
| `infra/scripts/phase/archive*` | 021 022 024 | Keeps the evidence of every kind of repeat |
| `infra/scripts/phase/pod_watch.py` | 022 | Watches the consumer pods |
| `infra/scripts/phase/rehearsal.py` | 022 | Runs consumer configurations locally |
| `.github/workflows/` | 002 003 004 008 011 012 013 014 015 016 017 018 019 020 021? 022? 023 024? | Runs, checks and reviews; image and Terraform steps |
| `.github/workflows/scenario.yml` | 021 022 024 | Runs every scenario |
| `.github/CODEOWNERS` | 014 018 | Protects the predictions; names the reviewer |
| `.github/ISSUE_TEMPLATE/` | 018 | How work reaches an implementer |
| `.github/pull_request_template.md` | 018 | What a review reads |
| `scripts/` | 018 | Checks and tools of the factory |
| `scripts/verification/` | 015 | Checks that every setting names its inventory item |
| `scripts/test-kafka-documentation.sh` | 015 | Tests that check |
| `scripts/dotnet-verification.proj` | 012 015 016 | Runs that check and publishes the loss trial |
| `scripts/verify-kafka-coverage.sh` | 015 | Coverage of the client settings |
| `scripts/test-kafka-coverage.sh` | 015 | Coverage of the client settings |
| `scripts/kafka-coverage.config` | 015 | Coverage of the client settings |
| `scripts/mac-checks.Dockerfile` | 011 016 017 | The container of the checks |
| `scripts/factory-baseline.py` | 014 | Counts changes to predictions |
| `scripts/tests/test_factory_baseline.py` | 014 | Counts changes to predictions |
| `scripts/tests/test_azure_trigger_gate.py` | 023 | Tests the guard on Azure events |
| `scripts/decision-log.py` | 023 | Reads the approvals of Azure runs |
| `scripts/repository.json` | 023 | Names the account that approves Azure runs |
| `scripts/repository-settings.py` | 023 | Reads the account that approves Azure runs |
| `scripts/prerequisites.ps1` | 003 004 010 011 020 | Creates the shared DNS zones |
| `scripts/azure-trigger-gate.py` | 023 | Guards which events reach Azure |
| `scripts/dispatch-budget-gate.py` | 023 | Verifies authorization, rehearsal, and run budget before Azure access |
| `scripts/tests/test_dispatch_budget_gate.py` | 023 | Tests the pre-environment dispatch budget gate |
| `scripts/verify-worker-images.sh` | 016 017 020 | Checks the worker images |
| `scripts/run-mutation-tests.py` | 016 017 020 | Runs the verifier's tests against mutants |
| `scripts/mac-checks.sh` | 011 016 017 020 | Runs the checks in a container |
| `docs/blueprint.md` | all | The design summary; it holds the index of the records |
| `docs/adr/` | 018 | A changed record is always read, with the records it names |
| `docs/agents/antigravity.md` | 018 | Which tool does and reviews what |
| `docs/agents/claude-operations.md` | 018 | Which tool does and reviews what |
| `docs/agents/factory-edge-cases.md` | 018 | Which tool does and reviews what |
| `docs/agents/factory-stacked.md` | 018 | Which tool does and reviews what |
| `docs/agents/plan-check-moved-rules.md` | 018 | Which tool does and reviews what |
| `docs/agents/session-rules.md` | 018 | Which tool does and reviews what |
| `docs/agents/factory.md` | 014 018 020 021 023 | Review, runs and merges |
| `docs/agents/factory-implementation.md` | 014 018 020 021 023 | Review, runs and merges |
| `docs/agents/factory-merge-autonomy.md` | 014 018 020 021 023 | Review, runs and merges |
| `docs/agents/merge-procedure.md` | 014 018 020 021 023 | Review, runs and merges |
| `docs/agents/history.md` | 014 018 020 021 023 | Review, runs and merges |
| `docs/agents/pull-requests.md` | 014 018 020 021 023 | Review, runs and merges |
| `docs/agents/codex.md` | 014 018 020 021 023 | Review, runs and merges |
| `docs/agents/factory-control.md` | 018 020 023 | How runs are started |
| `docs/agents/factory-planning.md` | 014 018 019 023 024 | What a plan fixes before a run |
| `docs/agents/factory-scenarios.md` | 012 013 014 015 016 019 020 021 | The evidence pack and the verdict |
| `docs/engineering/` | 003 004 005 006 007 010 011 012 014 015 016 017 018 020 | Engineering rules for code and Terraform |
| `docs/networking/` | 003 004 006 007 010 020 | Network layout, and the egress rules for sign-in, blobs and telemetry |
| `docs/operations/kafka-authentication.md` | 001 002 003 005 007 012 013 015 019 020 021 022 | Settings, sign-in and telemetry of the client |
| `docs/operations/kafka-baseline.md` | 001 002 003 005 007 012 013 015 019 020 021 022 024 | Settings, sign-in and telemetry of the client |
| `docs/operations/kafka-configuration-explained.md` | 001 002 003 005 007 012 013 015 019 020 021 022 024 | Settings, sign-in and telemetry of the client |
| `docs/operations/statistics-bridge.md` | 001 002 003 005 007 012 013 015 019 020 021 022 | Settings, sign-in and telemetry of the client |
| `docs/operations/telemetry.md` | 001 002 003 005 007 012 013 015 019 020 021 022 | Settings, sign-in and telemetry of the client |
| `docs/operations/loadgen-contract.md` | 001 002 003 004 005 006 007 008 012 013 014 015 016 017 019 020 021 022 024 | Contract that several records change |
| `docs/operations/verifier-contract.md` | 001 002 003 004 005 006 007 008 012 013 014 015 016 017 019 020 021 022 024 | Contract that several records change |
| `docs/operations/scenario-contract.md` | 001 002 003 004 005 006 007 008 012 013 014 015 016 017 019 020 021 022 024 | Contract that several records change |
| `docs/operations/chart-contract.md` | 001 002 003 004 005 006 007 008 012 013 014 015 016 017 019 020 021 022 024 | Contract that several records change |
| `docs/operations/b10-abrupt-contract.md` | 001 005 012 013 014 015 017 019 020 021 023 | How B10 runs |
| `docs/operations/b10-workflow.md` | 001 005 012 013 014 015 017 019 020 021 023 | How B10 runs |
| `docs/operations/consumer-workflow.md` | 002 013 014 015 016 017 020 022 023 | How the consumer items run |
| `docs/operations/c06-static-smoke.md` | 002 013 014 015 016 017 020 022 023 | How the consumer items run |
| `docs/operations/c14-fencing-smoke.md` | 002 013 014 015 016 017 020 022 023 | How the consumer items run |
| `docs/operations/c18-attribution-extract.md` | 002 004 013 014 015 016 017 020 022 023 | How the consumer items run |
| `docs/operations/c05-throttle-extract.md` | 002 004 013 014 015 016 017 020 022 023 | How the consumer items run |
| `docs/operations/judge-recount.md` | 002 004 012 013 014 015 016 017 019 020 022 023 | How the consumer items run |
| `docs/operations/h02-lag-log.md` | 002 004 007 013 014 015 016 017 020 022 023 | How the consumer items run |
| `docs/operations/c18-stop-smoke.md` | 002 013 014 015 016 017 020 022 023 | How the consumer items run |
| `docs/operations/k02-cpu-smoke.md` | 002 013 014 015 016 017 020 022 023 | How the consumer items run |
| `docs/operations/k03-heap-cluster-trial.md` | 002 014 015 016 017 019 020 022 023 024 | How the producer subject runs |
| `docs/operations/k03-memory-smoke.md` | 002 013 014 015 016 017 020 022 023 | How the consumer items run |
| `docs/operations/k03-producer-run.md` | 002 014 015 016 017 019 020 022 023 024 | How the producer subject runs |
| `docs/operations/k03-producer-smoke.md` | 002 014 015 016 017 019 020 022 023 024 | How the producer subject runs |
| `docs/operations/k03-producer-subject.md` | 002 014 015 016 017 019 020 022 023 024 | How the producer subject runs |
| `docs/operations/terraform.md` | 002 003 004 006 007 008 010 011 012 020 022 023 | Creating and removing the environment |
| `docs/operations/lifecycle.md` | 002 003 004 006 007 008 010 011 012 020 022 023 | Creating and removing the environment |
| `docs/operations/archive-smoke.md` | 003 004 006 012 020 022 024 | Keeping the evidence |
| `docs/operations/rehearsal.md` | 002 003 006 013 016 020 021 022 023 024 | Runs without Azure, and waits |
| `docs/operations/wait-timer-test.md` | 016 023 | Runs without Azure, and waits |
| `docs/operations/dispatch-budget-gate.md` | 023 | Pre-environment dispatch budget gate contract |
| `docs/operations/a01-runner.md` | 001 002 003 012 013 014 015 017 019 020 023 | Contract or runbook of one kind of run |
| `docs/operations/a01-runtime-limits.json` | 001 002 003 012 013 014 015 017 019 020 023 | Contract or runbook of one kind of run |
| `docs/operations/a01-workflow.md` | 001 002 003 004 006 012 013 014 015 017 019 020 023 | Contract or runbook of one kind of run |
| `docs/operations/authentication-lifecycle-observation.md` | 001 002 003 012 013 014 015 017 019 020 023 | Contract or runbook of one kind of run |
| `docs/operations/b04-workflow.md` | 001 002 003 012 013 014 015 017 019 020 023 | Contract or runbook of one kind of run |
| `docs/operations/idle-connection-capture-core-contract.md` | 001 002 003 012 013 014 015 017 019 020 023 | Contract or runbook of one kind of run |
| `docs/operations/idle-connection-capture-counter-contract.md` | 001 002 003 012 013 014 015 017 019 020 023 | Contract or runbook of one kind of run |
| `docs/operations/idle-connection-capture-design.md` | 001 002 003 012 013 014 015 017 019 020 023 | Contract or runbook of one kind of run |
| `docs/operations/idle-connection-capture-file-contract.md` | 001 002 003 012 013 014 015 017 019 020 023 | Contract or runbook of one kind of run |
| `docs/operations/idle-connection-capture-flow-label-contract.md` | 001 002 003 012 013 014 015 017 019 020 023 | Contract or runbook of one kind of run |
| `docs/operations/idle-connection-capture-queue-contract.md` | 001 002 003 012 013 014 015 017 019 020 023 | Contract or runbook of one kind of run |
| `docs/operations/idle-observation-contract.md` | 001 002 003 012 013 014 015 017 019 020 023 | Contract or runbook of one kind of run |
| `docs/operations/idle-observation-runtime-limits.json` | 001 002 003 012 013 014 015 017 019 020 023 | Contract or runbook of one kind of run |
| `docs/operations/ledger-batch-smoke.md` | 001 002 003 012 013 014 015 017 019 020 023 | Contract or runbook of one kind of run |
| `docs/operations/probe-v2-batch-3-limits.json` | 001 002 003 012 013 014 015 017 019 020 023 | Contract or runbook of one kind of run |
| `docs/operations/probe-v2-runtime-limits.json` | 001 002 003 012 013 014 015 017 019 020 023 | Contract or runbook of one kind of run |
| `docs/operations/probe-v2-smoke-contract.md` | 001 002 003 012 013 014 015 017 019 020 023 | Contract or runbook of one kind of run |
| `docs/operations/single-action-contract.md` | 001 002 003 012 013 014 015 017 019 020 023 | Contract or runbook of one kind of run |
| `docs/operations/phantom-spike/` | 005 012 013 015 016 017 | A trial of the loss count |
| `docs/operations/evidence/` | 005 012 013 014 015 017 019 020 021 022 024 | Kept evidence |
| `docs/operations/factory-braintrust.md` | 018 023 | How the factory works |
| `docs/operations/factory-overview/` | 018 023 | How the factory works |
| `docs/operations/usage/` | 018 023 | How the factory works |
| `docs/operations/issue-212-receipt.md` | 018 023 | How the factory works |
| `docs/operations/verifier-c5-sizing.md` | 012 013 016 017 018 019 020 021 022 023 024 | Which verifier tests stay and why |
| `docs/operations/verifier-mutation.md` | 012 013 016 017 018 019 020 021 022 023 024 | Which verifier tests stay and why |
| `docs/research/` | 005 007 008 012 013 015 021 022 024 | Research notes behind the design |
| `docs/traces/` | 002 003 004 005 007 008 010 012 013 015 017 019 022 | Traces of the design in use |
| `items/` | none | Plans and receipts of single items; the plan check covers them |
| `AGENTS.md` | 003 011 014 015 018 019 020 023 | Rules that restate decisions |
| `CLAUDE.md` | 018 | Which tool does what |
| `README.md` | 001 003 005 013 014 015 018 019 020 021 022 024 | Public claims of the project |
| `CONTEXT.md` | none | A pointer to other documents |
| `Directory.Packages.props` | 003 007 013 015 016 018 020 021 | Package versions of the client, telemetry and test tools |
| `Directory.Build.props` | 017 | Settings of every build |
| `global.json` | 017 | The .NET version |
| `Parchwell.slnx` | none | A list of projects |
| `.terraform-version` | 011 | The Terraform version |
| `.tflint.hcl` | 011 | Terraform lint rules |
| `.agents/skills/` | 011 014 015 018 019 023 | Working instructions of the agents |
| `.agents/plugins/` | none | Tool configuration |
| `.claude/` | none | Session tools; the agents' own files have the next row |
| `.claude/agents/` | 018 | Who reviews and checks |
| `.codex/` | 018 | Who reviews and checks |
| `.config/` | none | Tool versions |
| `.editorconfig` | none | Formatting |
| `.gitattributes` | none | Git settings |
| `.gitignore` | none | Git settings |
| `.remarkrc.mjs` | none | Settings of the documentation check |
| `package.json` | none | Tools of the documentation check |
| `package-lock.json` | none | Tools of the documentation check |
| `skills-lock.json` | none | Versions of third-party skills |
