# A05 evidence pack: how it was produced

This receipt records how `results/A05/2026-12-31.json` and `.md` were built. The pack is a draft until the two mutation runs of plan section 11 are recorded. A draft must not be published.

## Authority

- Plan: `items/1103/plan-a05-verdict.md`, revision 2, commit `1f2163ceb99aa759f8c69ee41c21140e06dafb87` ([plan comment](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1103#issuecomment-8253744628), [check](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1103#issuecomment-8254046857)).
- Approvals: [8254081579](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1103#issuecomment-8254081579) and the later [8254085313](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1103#issuecomment-8254085313). Both adopt the README row correction and the added self-test cases (P2-1). The data file links the later one.

## Inputs

The inputs are not committed. Artifacts came from `GET actions/artifacts/<id>/zip` and job logs from `GET actions/jobs/<id>/logs`, with `gh api`, on 2026-12-31.

| File name in the inputs directory | Source | SHA-256 |
|---|---|---|
| `probe-batch-candidates-52947705609-1.zip` | artifact 18326824146 | `3f0226bdbaddb2b84345e26c63168994d3f392f9954baddc4908c995f0f1a166` |
| `probe-batch-pods-52947705609-1.zip` | artifact 18326759143 | `d629642f3b4f2fd7ff5ae6b2f067df79d396d87406cfd78349af2a17370d6a55` |
| `probe-batch-archive-52947705609-1.zip` | artifact 18328316707 | `d4efb874fe2bbed33720f2d4e0538291cc3d1ae8eb4c1266be95c9c215f29f1b` |
| `batch.log` | job 163929491049 | `e0f2868cd9f3da35481c949c0295a9d558b5f49edf2946893192d9f2fa78fa6d` |
| `stop.log` | job 163975447137 | `82bd4bb2cd859a597e715ef93b9d0e463fc6d6db0fe59aa8d454c5429001aeed` |

The two scenario files are read from the run head `9dc28e553be36c8f218b8742608e7abb8c744851` with `git show`. The README row and the blueprint sentence are compared with `725c4465ccb26c1048717d309377945e4ee66c67`. Both commands need that history.

## Generator commands and output

`G=docs/operations/evidence/issue-1103-a05-verdict/make_results.py`

```
$ python3 -I $G --inputs "$IN"
wrote results/A05/2026-12-31.json
wrote results/A05/2026-12-31.md
wrote README.md
wrote docs/blueprint.md
DRAFT: P1 is not recorded (R9)

$ python3 -I $G --check --inputs "$IN"
FAIL R9: P1 is not recorded; the files match, and they are a draft that must not be published

$ python3 -I $G --self-test --inputs "$IN"
PASS self-test: 83 predicate checks
```

The self-test starts each case from this run's values, so it needs `--inputs`. It also renders both files with made-up P1 facts. It does not call `mutation_facts`, which reads P1, checks the two summary files and requires `prove` to be `equivalent`. No self-test case covers that function.

## Archive

Four monitoring indexes were rebuilt byte for byte and match the SHA-256 in the archive manifest: C1 `read`, C2 `read`, C1 `action`, C2 `action`. The two C0 indexes were not rebuilt.

`archive_pack.verify_pack` with `archive.verify_controls`, both at the run head, was run on 2026-12-31 on the manifest, the receipt and an empty marker:

```
{"complete": false, "duplicate_expected": [], "duplicate_provided": [], "extra": [], "invalid": ["provided[0]: invalid controls or context mismatch"], "missing": [{"github_run_attempt": 1, "github_run_id": "52947705609", "phase": "single-action", "run_id": "probe-52947705609-1", "source_commit": "9dc28e553be36c8f218b8742608e7abb8c744851"}]}
```

## Mutation evidence

**P1 is pending.** Plan section 11 names one `fast` run and one `full` run of `verifier-c5-mutation.yml` after the A06 fix merges. Neither is recorded.

`c5_runtime.input_maps` was compared on 2026-12-31. It is equal at the run head, at `725c4465` and at `origin/main` (`1ada597f`). It differs at `93d8f899`. This must be repeated with the P1 commits (R9, A5).

## Sources read

Read on 2026-12-31 with `curl` at the pinned versions. Each file's SHA-256 equals the one in plan section 9, and each quoted line was read.

- Microsoft troubleshooting guide at `47d6a8b23699a34e1099a55a192a0595100989f9`, line 43.
- librdkafka v2.16.0: `CONFIGURATION.md` lines 34 and 192; `src/rdkafka_broker.c` lines 441 to 451 and 5081 to 5091; `src/rdkafka.h` lines 303 and 316; `STATISTICS.md` line 110.
- `src/Parchwell.Kafka/Configuration/BaselineSettingsCatalog.cs` line 101.

## Typed values that `--check` does not verify against a pinned input

`--check` compares the files with what the generator renders. It cannot show that these typed values are right.

- The run's attempt, event, ref, creation time and conclusion, read with `GET actions/runs/52947705609` on 2026-12-31.
- The artifact expiry, the artifact and job IDs, and the two job windows, from plan section 1.1.
- The job log line numbers that `check_logs` reads.
- The processing unit count, the node size and its source text.
- The run kind `batch` and the item `A05` in the data file.
- `inputs_equal`, which is written as `true` once P1 is set, and the sentence that both runs have equal mutation inputs. R9's comparison is a separate manual step.
- The earlier mutation run 52910890495, its commit and its counts, and the text on which input files differed.
- The approval date of the expected outcome, and the decision links.
- The gap causes, the "not tested" list, the block's scope text and the prose of the report and the README row.
- The line numbers of the cited sources.

## Cases no input can reach (R8)

- A candidate changed after the run that still hashes to its pin.
- The content of the two C0 monitoring indexes.
- The `prove` output, which is taken from P1 as recorded.
- The job windows, the artifact expiry and the cited source lines, which are recorded from reads.
