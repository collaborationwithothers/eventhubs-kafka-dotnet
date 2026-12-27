# K04 verdict receipt

This receipt records how the K04 evidence pack and proposed verdict were produced (issue 1023). The proposed verdict is `confirmed`, recomputed from the two candidates of `scenario.yml` run 51993562432 by `make_results.py`. All values below were read or produced on 2026-12-27 unless another date is given.

The specification is the k04-verdict contract-grade plan, revision 2 (`items/1023/plan-k04-verdict.md` at `bf87a399b8f479d7ecf391f97716b158212157a3`; [plan comment](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1023#issuecomment-8104621500)), approved in [approval 8114571240](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1023#issuecomment-8114571240). The approval adopts two text fixes. Fix 1 changes the second sentence of the report's opening. Fix 2 changes a plan row that no file here holds. Both questions are answered (A).

## Inputs

Downloaded with `gh api repos/collaborationwithothers/eventhubs-kafka-dotnet/actions/artifacts/<id>/zip` and `.../actions/jobs/<id>/logs` into a directory outside the repository. The JSON `inputs` list gives each artifact and job ID. `make_results.py` checks every pin below before it writes anything.

```
4c82c74cccf09c24d8eaf55305966b1ca4a9afb3f4f5d3403f964c0082cded4d  k04-C0-candidate-51993562432-1.zip
4c1a6c98332fb31edfca2aac2d6c03ddedcb86e42ffba375b6ffe397799e2a9e  k04-C1-candidate-51993562432-1.zip
d3fcbec629665da366e879d07a3cdb03421345860e04ad1091c6fe7a3d2b18ad  k04-C0-archive-51993562432-1.zip
2190fc30ff0a9fffa146626db0f8e08cb3026b3c0aae8d2e9e950ae485ddac09  k04-C1-archive-51993562432-1.zip
b4dee3a2401a66c472860464058d235a447a90f4b697e19cd668349d96916879  k04-C0-pods-51993562432-1.zip
efaceeb544c1cf26e2f1ed47937c73623404388dbacdc0b6d03868c896406f13  k04-C1-pods-51993562432-1.zip
b3e9c75dcf6fc4d1d98a06071a11c314e84321e4f77f392b91c0184d3410d3a4  probe.log
99ddb30c3972e339d9d28dc2321d3d7c7e530cf5bf4e7daa49bf0c914f5597c4  full-C3.log
980358b9f637c822b8195959757a27191ca457cb90ae6250e5e1353fc434362a  c5-summary-51979255185-1.zip
d460540ff75d9f8d12fa6f711322d78ba43e59596686cad4809b4b6a99ad7d66  c5-summary-52074046038-1.zip
f6a221358905f42e8b4ba7a3f2e75284b65e83bf8a95486b2bbe90a9fc890537  c5-summary-52079986856-1.zip
```

The first nine pins are the plan's. The last two were not known when the plan was written. Each is the `digest` GitHub lists for its artifact (17964022215 and 17970651763), equals the SHA-256 of the downloaded ZIP, and equals the value in [control action 8118299579](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1023#issuecomment-8118299579).

## Generator runs

- `python3 -I make_results.py --inputs "$IN"`: wrote `results/K04/2026-12-26.json`, `results/K04/2026-12-26.md` and `README.md`.
- `--check --inputs "$IN"`: `PASS check`.
- `--self-test`: `PASS self-test: 62 predicate checks`.
- `python3 -m json.tool results/K04/2026-12-26.json`: exit 0.

`--check` compares with the README row of the merge base with `origin/main`, as the plan's R7 sets. After this pull request merges, the merge base holds the published row, so the generator then fails with `FAIL R7`. To reproduce the files later, run it in a checkout where `git merge-base origin/main HEAD` is a commit from before the merge.

## Mutation evidence

- Run 51979255185 (`fast`, `ac5ce646`): 13359 of 16845. `input_maps` at that commit equals `input_maps` at the run head.
- Run 52074046038 (`fast`, `78819d6b`): 13379 of 16865.
- Run 52079986856 (`full`, `78819d6b`): 13379 of 16865. `prove` reported `equivalent`, 0 lost, as control action 8118299579 records. That comment lists two Timeout identities that are outside the proof.
- R9, read before the build: `input_maps` is equal at `78819d6b` and at `origin/main` (`7d50e6c4`). The second comparison (`git diff --quiet 2ac3be69 78819d6b` over the three source folders with the two exclusions) exits 0. The excluded project file changes by one `Content` line, for `scenarios/K03-heap-limit/scenario.yaml`.
- A3, `c5_runtime.py check`: `{"reasons": [], "status": "not_applicable"}`.

## Diff from the plan's base

`git diff 2ac3be69 origin/main` over `README.md`, `scenarios/K04`, `results/K04`, `infra/cluster/aks.tf`, `scenarios/profiles`, `docs/agents`, `docs/adr`, `src/Parchwell.Verifier`, `src/Parchwell.Kafka`, `src/Parchwell.Scenarios` and `docs/operations/verifier-mutation.md` shows only pull request 1047: the producer-subject judge, one project-file line and ten added lines of the mutation runbook. Nothing contradicts the plan.

## Sources read

Read on 2026-12-27 with `curl`. P1 to P5 have the SHA-256 values the plan gives, and each quote was found in the downloaded text. Microsoft's agent template, which the report cites for the `kube-system` default, was read at commit `fc0b28972b825c17068f9db7d4e75ad843998471`, SHA-256 `c3d451d32ddb5f43fceaafe8ee61eae515fd6199bd87ee51c2a3476104ea8365`, lines 25 and 37. The plan cites it only through the run plan's D1.

## Typed values that `--check` does not guard

The run's creation time, event, ref, attempt and conclusion; the job names, IDs, windows and cleanup step numbers, and the smoke run's cleanup (jobs 160252209750 step 25 and 160278863864 step 9, both `success`); the artifact expiry; the rehearsal pairs and their commit; the cited source lines and quotes of P1 to P5 and of the agent template; the load and pause values in "What was tested"; the `prove` result and the two URLs that carry it and the coverage decision; the relevance check output; the statement about source changes between the run head and `78819d6b`; and the description of the one witness log beyond its length and two phrases.

## Unreachable cases

- The generator cannot detect a candidate changed after the run that still hashes to its pin.
- The `prove` output is held from the control action and not recomputed.
- The job windows, artifact expiry, rehearsal records and cited source lines are recorded from reads.
- The member records and raw DNS logs are not public.
