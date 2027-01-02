# A06 evidence pack: how it was produced

This receipt records how `results/A06/2027-01-01.json` and `.md` were built.

## Authority

- Plan: `items/1103/plan-a06-verdict.md`, revision 2, commit `b7504e8e87c92a72e75785e957e81c058cc36a1f` ([plan comment](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1103#issuecomment-8287701347), [check](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1103#issuecomment-8287970559)).
- Approval: [8288083992](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1103#issuecomment-8288083992). It adopts corrections to the blueprint line and the README row, and the report sentence on `inputs_equal` (P2-1). After publication, [decision 8304639295](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1103#issuecomment-8304639295) added the sentence on the reconnect setting to the blueprint line.

## Inputs

The inputs are not committed. Artifacts came from `GET actions/artifacts/<id>/zip` and job logs from `GET actions/jobs/<id>/logs`, with `gh api`, on 2027-01-01.

| File name in the inputs directory | Source | SHA-256 |
|---|---|---|
| `probe-batch-candidates-53168397515-1.zip` | artifact 18415329775 | `4717dbc4eb154fbee4d3c5681ba7456eafbf12f3eeab7488a7b0e644cb21f8d7` |
| `probe-batch-pods-53168397515-1.zip` | artifact 18416602140 | `2eca82fd63bdf0226343935ae85ecba487b562cf10fb53b731567a26240352e1` |
| `probe-batch-archive-53168397515-1.zip` | artifact 18415963294 | `de9c7120620f7e4d53e1ded775a067f26e4d0b3f8e58746c0262bfb4151785ca` |
| `batch.log` | job 164644911500 | `913ef87a8da04574c9408d19fcf44bf7f10a0597294eb370981b22619558ec5a` |
| `stop.log` | job 164671863135 | `28695ee1b99cc2f4d74941718a7072523a616f2ce0c82ff0fc317a0dfe1e4f8f` |

The two scenario files are read from the run head `9162c07cd9f5e495638846c5af1f658560d592d4` with `git show`. The README row and the blueprint line are compared with `4b2feb20a6da017abf69dffc47127057baf8a3bd`. Both commands need that history.

## Generator commands and output

`G=docs/operations/evidence/issue-1103-a06-verdict/make_results.py`

```
$ python3 -I $G --inputs "$IN"
wrote results/A06/2027-01-01.json
wrote results/A06/2027-01-01.md
wrote README.md
wrote docs/blueprint.md

$ python3 -I $G --check --inputs "$IN"
PASS check

$ python3 -I $G --self-test --inputs "$IN"
PASS self-test: 111 predicate checks
```

The self-test starts each case from this run's values, so it needs `--inputs`. It also renders both files with made-up mutation facts. It does not call `mutation_facts`, which checks the summary files against their pins. No self-test case covers that function.

## Archive

Two monitoring indexes were rebuilt byte for byte and match the SHA-256 in the archive manifest: C1 `read` and C1 `action`. The two C0 indexes were not rebuilt.

`archive_pack.verify_pack` with `archive.verify_controls` was run on 2027-01-01 on the manifest, the receipt and an empty marker. The files under `infra/` are equal at the run head and at the base commit.

```
{"complete": false, "duplicate_expected": [], "duplicate_provided": [], "extra": [], "invalid": ["provided[0]: invalid controls or context mismatch"], "missing": [{"github_run_attempt": 1, "github_run_id": "53168397515", "phase": "single-action", "run_id": "probe-53168397515-1", "source_commit": "9162c07cd9f5e495638846c5af1f658560d592d4"}]}
```

## Mutation evidence

The control session recorded P1 of plan section 11 in [a control action](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1103#issuecomment-8289258870). The generator reads the two summary artifacts from the inputs directory.

| File name in the inputs directory | Run | Commit | SHA-256 |
|---|---|---|---|
| `mutation-fast.zip` | 53161229687, artifact 18412779483 | `9162c07cd9f5e495638846c5af1f658560d592d4` | `1bba2b6e45e2e1934d31bf43bf202e6fb7c543f65958eb654f60bd7bfb9f7d80` |
| `mutation-full.zip` | 53168295059, artifact 18420597489 | `9162c07cd9f5e495638846c5af1f658560d592d4` | `f27137a4503763e1d89c822e805089f4d97aabb3e4f79ff8d69f1e1b73e28dd0` |

The `prove` result is typed into the generator from that control action. This session did not run `prove`.

`c5_runtime.input_maps` was compared by script on 2027-01-01. It is equal at the run head and at `origin/main` (`f9d9d5b38e72b1ff6396ccb10d3ab152f8dd68c3`): 448 shared inputs and 40 targets.

## Sources read

Read on 2027-01-01 with `curl`. Each file at a pinned version has the SHA-256 that plan section 9 gives, and each quoted line was read. The current private endpoint DNS page held the quoted words.

- Microsoft `private-link-service.md` at `47d6a8b23699a34e1099a55a192a0595100989f9`, line 275.
- [Private endpoint DNS](https://learn.microsoft.com/en-us/azure/private-link/private-endpoint-dns), current version.
- librdkafka v2.16.0: `CONFIGURATION.md` lines 15, 37 and 192; `src/rdkafka_request.c` lines 3492 to 3543; `src/rdkafka_broker.h` lines 43 to 58; `src/rdkafka.c` line 2290; `src/rdkafka_broker.c` lines 426 and 441 to 451; `src/rdkafka.h` lines 303, 316 and 495; `STATISTICS.md` line 110.
- `src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs` line 101.

## Typed values that `--check` does not verify against a pinned input

`--check` compares the files with what the generator renders. It cannot show that these typed values are right.

- The run's attempt, event, ref, creation time and conclusion, from plan section 1.1.
- The artifact expiry, the artifact and job IDs, and the two job windows, from plan section 1.1.
- The job log line numbers that `check_logs` reads.
- The processing unit count, the node size and its source text.
- The run kind `batch` and the item `A06` in the data file.
- The client setting in the data file: the value 2000, its default of 100 and its configurations. The generator pins `scenario.yaml` by hash and does not compare these values with it.
- The earlier run 53027935513, its outcome and the reason the report gives for it.
- The approval date and the decision links.
- The gap causes, the "not tested" list, the public address scope text, `dns_changed` and the prose of the report, the README row and the blueprint line.
- The line numbers of the cited sources.
- `inputs_equal`, which is written as `true` once P1 is set. R9's comparison is a separate step.
- The `prove` status, lost list and timeout identities.

## Cases no input can reach (R8)

- A candidate changed after the run that still hashes to its pin.
- The content of the two C0 monitoring indexes.
- The `prove` output, which is taken from P1 as recorded.
- The job windows, the artifact expiry and the cited source lines, which are recorded from reads.
