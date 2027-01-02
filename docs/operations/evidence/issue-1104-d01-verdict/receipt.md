# D01 evidence pack: how it was produced

The generator `make_results.py` builds `results/D01/2027-01-01.json`, `results/D01/2027-01-01.md` and the D01 row of README.md.

## Authority

- Plan: `items/1104/plan-d01-d03-verdicts.md`, revision 2, commit `ed97268652281badd9831ba1c3653b4edd694496` ([plan comment](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1104#issuecomment-8282661099), [check](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1104#issuecomment-8282933227)).
- Approval: [8284626537](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1104#issuecomment-8284626537). It adopts two corrections and answers the three questions with yes.
- Decision: [8301181092](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1104#issuecomment-8301181092). For D01 only, it amends requirement R8 and section 11: the mutation pair counts at its own commit, and a later input change on `main` needs no new pair.

## Inputs

The inputs are not committed. Artifacts came from `GET actions/artifacts/<id>/zip` and job logs from `GET actions/jobs/<id>/logs`, with `gh api`, on 2027-01-02.

| File name in the inputs directory | Source | SHA-256 |
|---|---|---|
| `probe-batch-candidates-53138957306-1.zip` | artifact 18405255896 | `084a5a79025be3ac6acd3494dbde9b2caadca8dfb4c7cc1397dd6e45d1b59497` |
| `probe-batch-pods-53138957306-1.zip` | artifact 18404423559 | `375d3c215aacf01595eca13a103587664d62953ad266b3ffd5ccf332fdce229e` |
| `probe-batch-archive-53138957306-1.zip` | artifact 18405490578 | `28963948d90a606786338a09a485b26e0d867a5c5a288c7797b8e6ced9d93edf` |
| `batch.log` | job 164552316826 | `6208dfbec693ec2758d439d5218d6dc4e679f53235249c90962686b64e296fa0` |
| `stop.log` | job 164579890540 | `74069ddb48b43ba78ae1001973dba63cd8c4eec84eb3cebaf4ee18fd5867d89f` |
| `mutation-fast.zip` | artifact 18412779483 | `1bba2b6e45e2e1934d31bf43bf202e6fb7c543f65958eb654f60bd7bfb9f7d80` |
| `mutation-full.zip` | artifact 18420597489 | `f27137a4503763e1d89c822e805089f4d97aabb3e4f79ff8d69f1e1b73e28dd0` |

`scenarios/D01/expected.yaml` and `scenarios/D01/scenario.yaml` are read from the run head `06558ef42cfd1c1b9e189495db31e7f16d4ddfcd` with `git show`. The README row is compared with the same commit.

## Generator commands and output

`G=docs/operations/evidence/issue-1104-d01-verdict/make_results.py`

```
$ python3 -I $G --inputs "$IN"
wrote results/D01/2027-01-01.json
wrote results/D01/2027-01-01.md
wrote README.md
$ python3 -I $G --check --inputs "$IN"
PASS check
$ python3 -I $G --self-test --inputs "$IN"
PASS self-test: 70 predicate checks
$ python3 -m json.tool results/D01/2027-01-01.json > /dev/null   # exit 0
```

## Identifier check by hand (requirement R7)

The implementing Claude session read every error text and log line of the seven D01 client reports on 2027-01-02, before the files were committed. It printed the distinct values with a script and read them. There are three error texts (11 errors) and five log lines, all from C0. No report has a client error. None holds a GUID, a resource group name, a namespace name or an IP address.

## Archive

`archive_pack.verify_pack` with `archive.verify_controls`, both at the run head, was run on 2027-01-02 on the manifest, the receipt and an empty marker:

```
{"complete": false, "duplicate_expected": [], "duplicate_provided": [], "extra": [], "invalid": ["provided[0]: invalid controls or context mismatch"], "missing": [{"github_run_attempt": 1, "github_run_id": "53138957306", "phase": "single-action", "run_id": "probe-53138957306-1", "source_commit": "06558ef42cfd1c1b9e189495db31e7f16d4ddfcd"}]}
```

## Mutation evidence

[Control action 8289259113](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1104#issuecomment-8289259113) records the pair: `fast` run 53161229687 and `full` run 53168295059, both attempt 1 on `9162c07cd9f5e495638846c5af1f658560d592d4`, with `prove` `equivalent`. The pair of plan section 1.4 stopped covering `main` when [#1184](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/1184) merged.

`c5_runtime.input_maps` was compared between `9162c07` and `origin/main` at `4ac53becd52184a1baefeca068f1488bf8f670cd` on 2027-01-02: equal. Decision 8301181092 ends the later comparison of requirement R8 for D01.

## Sources read

Read on 2027-01-02 with `curl`: S1 to S6 of plan section 9. Each SHA-256 equals the one in the plan. The cited lines were read.

One source was added to the report: Microsoft `built-in-roles/analytics.md` at `47d6a8b23699a34e1099a55a192a0595100989f9`, SHA-256 `05d67398398bfb63b71400bcd5da78e03b8270ca6837fd69716fc1bb075a563e`. It states what the two roles allow. `scenarios/D01/expected.yaml` already lists it.

## Typed values that `--check` does not verify against a pinned input

- The run's attempt, event, ref, creation time, conclusion, run kind and items, read with `GET actions/runs/53138957306`.
- The artifact expiry, the artifact and job IDs, and the two job windows, from plan section 1.1.
- The job log line numbers that `check_logs` and `private_names` read.
- The roles and scopes of the two identities (`infra/ephemeral/identity.tf`). The outcome file holds the role names only.
- The node size, the client versions and the limit check bounds of 133 topics and 30 minutes.
- The `prove` result, typed from the control action, and `inputs_equal`. The input comparison is a separate step.
- The approval, decision and batch plan links.
- The index lengths of 3376 and 3366 bytes, read by script from the pinned manifest.
- The gap cause, the batch plan's inference, the "not tested" list and the prose of the report and the README row.

## Cases no input can reach

- A run file changed after the run whose ZIP still hashes to its pin.
- The `prove` output, which is taken as the control action records it.
- The job windows, the artifact expiry and the cited source lines, which are recorded from reads.
