# D03 evidence pack: how it was produced

Draft. The results files are not built yet, because no mutation pair covers `main`.
The sections marked "Not yet done" are filled when the pair is recorded.

## Authority

- Plan: `items/1104/plan-d01-d03-verdicts.md`, revision 2, commit `ed97268652281badd9831ba1c3653b4edd694496` ([plan comment](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1104#issuecomment-8282661099), [check](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1104#issuecomment-8282933227)).
- Approval: [8284626537](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1104#issuecomment-8284626537). It adopts two corrections and answers the three questions with yes.

## Inputs

The inputs are not committed. Artifacts came from `GET actions/artifacts/<id>/zip` and job logs from `GET actions/jobs/<id>/logs`, with `gh api`, on 2027-01-01.

| File name in the inputs directory | Source | SHA-256 |
|---|---|---|
| `probe-batch-candidates-53138957306-1.zip` | artifact 18405255896 | `084a5a79025be3ac6acd3494dbde9b2caadca8dfb4c7cc1397dd6e45d1b59497` |
| `probe-batch-pods-53138957306-1.zip` | artifact 18404423559 | `375d3c215aacf01595eca13a103587664d62953ad266b3ffd5ccf332fdce229e` |
| `probe-batch-archive-53138957306-1.zip` | artifact 18405490578 | `28963948d90a606786338a09a485b26e0d867a5c5a288c7797b8e6ced9d93edf` |
| `batch.log` | job 164552316826 | `6208dfbec693ec2758d439d5218d6dc4e679f53235249c90962686b64e296fa0` |
| `stop.log` | job 164579890540 | `74069ddb48b43ba78ae1001973dba63cd8c4eec84eb3cebaf4ee18fd5867d89f` |

`scenarios/D03/expected.yaml` is read from the run head `06558ef42cfd1c1b9e189495db31e7f16d4ddfcd` with `git show`. The README row is compared with the same commit.

## Generator commands and output

`G=docs/operations/evidence/issue-1104-d03-verdict/make_results.py`

```
$ python3 -I $G --self-test --inputs "$IN"
PASS self-test: 48 predicate checks
```

Write mode and `--check`: Not yet done. Write mode prints `FAIL R8: no mutation pair is recorded; see MUTATION_PAIR`.

## Archive

`archive_pack.verify_pack` with `archive.verify_controls`, both at the run head, was run on 2027-01-01 on the manifest, the receipt and an empty marker:

```
{"complete": false, "duplicate_expected": [], "duplicate_provided": [], "extra": [], "invalid": ["provided[0]: invalid controls or context mismatch"], "missing": [{"github_run_attempt": 1, "github_run_id": "53138957306", "phase": "single-action", "run_id": "probe-53138957306-1", "source_commit": "06558ef42cfd1c1b9e189495db31e7f16d4ddfcd"}]}
```

## Mutation evidence

Not yet done. The pair of plan section 1.4 stopped covering `main` when [#1184](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/1184) merged. The generator takes the new pair from `MUTATION_PAIR` and reads `mutation-fast.zip` and `mutation-full.zip` from the inputs directory.

## Sources read

Read on 2027-01-01 with `curl`: Microsoft `includes/event-hubs-tier-limits.md` at `47d6a8b23699a34e1099a55a192a0595100989f9`. Its SHA-256 equals the one in plan section 9. Lines 29 and 31 were read.

## Typed values that `--check` does not verify against a pinned input

- The run's attempt, event, ref, creation time, conclusion, run kind and items, read with `GET actions/runs/53138957306`.
- The artifact expiry, the artifact and job IDs, and the two job windows, from plan section 1.1.
- The job log line numbers that `check_logs` and `private_names` read.
- The processing unit count and the Event Hubs management API version (`infra/scripts/phase/namespace_batch.py` line 57).
- The `prove` result and `inputs_equal`, once a pair is recorded. The input comparison is a separate step.
- The approval and decision links.
- The gap cause, the "not tested" list and the prose of the report and the README row.
- The count of destroyed resources in the report, which `check_logs` checks in the log.

## Cases no input can reach

- A run file changed after the run whose ZIP still hashes to its pin.
- The `prove` output, which is taken as the control action records it.
- The job windows, the artifact expiry and the cited source lines, which are recorded from reads.
