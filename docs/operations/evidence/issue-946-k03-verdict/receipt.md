# K03-consumer verdict receipt

This receipt records how the K03-consumer evidence pack and proposed verdict were produced (issue 946). The proposed verdict is `confirmed`, recomputed from the two candidates of `scenario.yml` run 51026268123 by `make_results.py`. All values below were read or produced on 2026-12-22.

The specification is the k03-verdict contract-grade plan, revision 2 (`items/946/plan-k03-verdict.md` at `2817b5658a09f8403815eb987fbe708a84c2d8cf`; [plan comment](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/946#issuecomment-7952712930)), approved in [approval 7954637933](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/946#issuecomment-7954637933) with option (A) of each open question. The two findings that [plan check 7952982055](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/946#issuecomment-7952982055) marked `apply in implementation`, P2-A and P2-B, are applied in the report.

## Inputs

Downloaded with `gh api repos/collaborationwithothers/eventhubs-kafka-dotnet/actions/artifacts/<id>/zip` and `gh api --allow-escape-sequences .../actions/jobs/<id>/logs` into a directory outside the repository. `make_results.py` checks every pin below before it writes anything. The JSON `inputs` list gives each artifact and job ID.

```
baea953b78c297f99657dd41be72dc685d3e16f84f7f9d2d5e726e1e78049ace  k03-C0-candidate-51026268123-1.zip
dcb01ad234f3db5f0bf188021b6252e97ae95c1e9fb157720065873ec65ead7e  k03-C1-candidate-51026268123-1.zip
21af0070a89e74b655878420770f172b68f793fc1c6a764b279abee37f032710  k03-C0-archive-51026268123-1.zip
9031d7b1d320f897ac4c4d3b45f3b8d6e351e3250318dd6cb92f9bff2878b5b7  k03-C1-archive-51026268123-1.zip
dcbbc75968df77d3ec0305ba8731bec55e75e7fe879c1e9441240f29ff919bdd  k03-C0-pods-51026268123-1.zip
e403d750c221aefd7a1d70773e8ccb9ed442ba68393a21a6420f9dcb43496276  k03-C1-pods-51026268123-1.zip
34a4b0e7668f6ae09a6fd51e7d3f8e45b6c2be9e1cdb44d8ebed0cad6ed92fdc  probe.log
69c79cba7e4d91ce3c60f8fe69cecca9b74e302d4aa71c0e4256c7f72fa4dd66  full-C3.log
4bdc6890526d2595d43add3800c4a262a9f6cd021358d9d9a4ca842f649aeb7a  c5-summary-51015676009-1.zip
28b8623f6aeb69d6d26ea82c70f8b3478ec733593f1a19b1d3237b84f3f1ae39  c5-summary-51067286155-1.zip
```

The first nine pins are the plan's. The last one is not in the plan, which was written while that run was in progress. The plan expected [control action 7958297895](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/946#issuecomment-7958297895) to record it, and that comment does not. So the pin is the `digest` that GitHub lists for artifact 17565785310, `c5-summary-51067286155-1`, which equals the SHA-256 of the downloaded ZIP. The `summary.json` inside agrees with the control action: commit `fd1084d1623f31835d7d8e13dc4f641b7911d38f`, `suite` `full`, Killed 12619, Timeout 1, Survived 1910, NoCoverage 1565.

The environment lines were checked in both job logs (colour escapes stripped). `probe.log` line 1604 and `full-C3.log` line 1393 name the resource `module.eventhubs.azurerm_eventhub_namespace.this[0]`; the log masks the closing bracket as `***`. Under them stand `capacity = 1` (lines 1607 and 1396), `location = "uksouth"` (1616 and 1405) and `sku = "Premium"` (1622 and 1411). `infra/cluster/aks.tf` line 44 at `98de1552` holds the `workload` pool with `vm_size = "Standard_D4ds_v5"`.

## Generator runs

- `python3 -I make_results.py --inputs "$IN"`: wrote `results/K03/2026-12-22.json`, `results/K03/2026-12-22.md` and README.md line 81.
- `--check --inputs "$IN"`: `PASS check`, byte equality with the committed files.
- `--self-test`: `PASS self-test: 37 predicate checks`. It covers H1, H2, the verdict, the `committed_never_processed` finding, the partition rows and the MiB rounding at, below and above each boundary, with empty input and four counted repeats.
- `python3 -m json.tool results/K03/2026-12-22.json`: exit 0.

The generator holds the table and outcomes of [control action 7952327706](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/946#issuecomment-7952327706) as check R5 and fails if its own recomputation differs. It agreed. It also fails when any outcome differs from the one the literal text of the README row and the report opening assumes (R7).

## Partition rows (Q1, option A)

`scenarios/K03/expected.yaml` asks for the partitions of the messages marked done without being processed. The run's public artifacts hold only the counts. Hari downloaded the 18 objects of [download list 7954647065](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/946#issuecomment-7954647065) from the private archive by hand. The control session checked their hashes, derived the rows and recorded them in [control action 7954863737](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/946#issuecomment-7954863737). No agent session read Azure (AGENTS.md hard safety rule 3). `make_results.py` holds the rows in `PARTITION_ROWS` as typed constants and checks that each repeat's rows add up to the candidate's count, that each partition is from 0 to 31 and that each count is at least 1. The report also takes from that control action that the witness started partition 12 at 40 messages past the start of each repeat's window (offsets 40, 100 and 160 against window starts 0, 60 and 120). That 40 is typed into the report's text, and no check covers it.

## Mutation acceptance

- Acceptance run 51015676009 (`verifier-c5-mutation.yml`, `suite` `fast`) on `98de1552251e51ebf25544ce02df58135b6c0de8`: `measurement_complete` true, `break_passed` true, no incomplete reasons, 12620 of 16095.
- Full-suite check run 51067286155 (`suite` `full`) on `fd1084d1623f31835d7d8e13dc4f641b7911d38f`: `measurement_complete` true, `break_passed` true, no incomplete reasons, 12620 of 16095. `prove` reported `equivalent` with `lost` 0, recorded in control action 7958297895.
- [Decision 7952368404](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/946#issuecomment-7952368404) point 1 treats the full-suite run as covering `98de1552`. `git diff --name-only 98de1552 fd1084d1` lists 10 paths, none of them a mutation input.
- `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --base $(git merge-base origin/main HEAD) --head HEAD --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` printed `{"reasons": [], "status": "not_applicable"}`. This pull request changes no mutation input.
- `git diff --name-only fd1084d1623f31835d7d8e13dc4f641b7911d38f origin/main` listed no path at the start of the build (plan R10).

## Sources read for the report

Read on 2026-12-22 with `curl`; each quote was checked in the downloaded text, and each hash equals the plan's where the plan gives one.

- Kubernetes, resource management page: SHA-256 `e042d98d9fe3be576ef8240ba8472db7d293c830b6a36ed4048879261ee4359b`.
- Linux `cgroup-v2.rst` at `e1a93c19`: SHA-256 `0778b37810a75c6b32975413333fdfe328df7ade2c81bd029ea8acf06961d6ad`.
- .NET garbage collection configuration page: SHA-256 `75b6af5c961ddc53b564f957cb69238f4544167b316642c48c604b4b010455eb`.
- .NET pages for `GCMemoryInfo.TotalCommittedBytes` and `GCMemoryInfo.TotalAvailableMemoryBytes`: page text.
- librdkafka v2.16.0 `CONFIGURATION.md`: SHA-256 `b68b3e195018f0b77f32ddf9f2dde9c71642631e963571e5e382255a5d326f89`.

## Unreachable cases

- The generator cannot detect a candidate that was changed after the run and still hashes to its pin; the pins are of the downloaded bytes.
- The `prove` output is held from control action 7958297895 and not recomputed.
- The archive objects behind the partition rows were read by Hari and the control session, not by this pull request. The generator checks only that the rows agree with the candidates.
- The artifact expiry dates, the job windows and the cited source line numbers are recorded from reads, not recomputed. The Terraform plan lines of the job logs and `aks.tf` line 44 are checked for their tokens.
- Anything that only the Azure archive holds, such as the commit rows that would show why partition 12 was skipped, is not read here.

## Wording correction (issue 989)

One sentence of the report's partition 12 paragraph was replaced and one item was added to "Sources", as section 4 of the plan at `755faab8c98cad43f9a1eeec5e2942b77e6cb606` gives them. The K03 text is the same in both variants of that section. No verdict, expected outcome or measured number changed. [Decision 8186301202](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/989#issuecomment-8186301202) changed how the generator treats README.md: it no longer writes the file, and `--check` judges only the consumer text, verdict entry and report link on line 81.

Typed numbers added to the report: 113 skipped messages, and 39, 36 and 38 per C1 repeat, from the issue 977 [analysis](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/977#issuecomment-7968124545). `--check` does not guard them.

Run on 2026-12-29 with inputs that matched their pins:

- Before the change, on `main` at `5299ee53`: `--check` printed `FAIL check: differs: README.md line 81`.
- After the change: `--check` printed `PASS check`, and `--self-test` printed `PASS self-test: 54 predicate checks`.
