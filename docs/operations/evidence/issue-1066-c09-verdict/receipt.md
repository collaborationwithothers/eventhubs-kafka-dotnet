# C09 verdict receipt

This receipt records how the C09 evidence pack and proposed verdict were produced (issue 1066). The proposed verdict is `contradicted`, recomputed from the two candidates of `scenario.yml` run 52565347642 by `make_results.py`. All values below were read or produced on 2026-12-29.

The specification is the c09-verdict contract-grade plan, revision 2 (`items/1066/plan-c09-verdict.md` at `c92824714bf0b29584a3d99d349eace82e3a051e`; [plan comment](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1066#issuecomment-8199844498)), approved in [approval 8200464767](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1066#issuecomment-8200464767). The approval answers Q1 yes and Q2 (A), and adopts the two text fixes of [plan check 8200220317](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1066#issuecomment-8200220317): the `offset_commit_version.method` value, and "commit calls" in the report's bullet on the last statistics reports.

## Inputs

Downloaded with `gh api repos/collaborationwithothers/eventhubs-kafka-dotnet/actions/artifacts/<id>/zip` and `.../actions/jobs/<id>/logs` into a directory outside the repository, and saved under the names below. The JSON `inputs` list gives each artifact and job ID. `make_results.py` checks every pin before it writes anything.

```
2ee45693c20aeff0a926d6f7ce8beed135cba4565ff9b0df204268e7be2ec0ce  c09-C0-candidate-52565347642-1.zip
14497d88d1e2387cb24e85b82a2e2cc1d8496164de8cf9b27d0a8626484abbde  c09-C1-candidate-52565347642-1.zip
8e6530091ff987bd1c7aec1787478ea848705f80532840c9405d84c87ea58aad  c09-C0-archive-52565347642-1.zip
832f8ee7b1ffd0343b7b4a1d41a1f5bcc28623ef172a638d0513c7352867c477  c09-C1-archive-52565347642-1.zip
2c264e2fa82b8764f411890c40af440f0f2c32e1b570d9c8d359f66ff71fc36f  c09-C0-pods-52565347642-1.zip
dfd8a27d07d99e84b6f0e916556853faee63b16aeb8d866d4994deaf965cf595  c09-C1-pods-52565347642-1.zip
aba2626c005617b0c057eebe948ca8dc2a35ed79f5ca59978185468b903184b0  probe.log
65df3b117c63f04eaf03fdaa1600ed8cb1b7e9faed903062eca1d48e8f78d36d  full-C3.log
b03649f35f06a1a98f1bcde537a62dfc7dd495f408a252f84c9635106b93e0a4  c5-summary-52545189248-1.zip
b2c47ac4da8c89ab7825e7f8f5aa83ea0584f983b7f4771bf7e748e4fa66893b  c5-summary-52569151756-1.zip
```

## Generator runs

- `python3 -I make_results.py --inputs "$IN"`: wrote `results/C09/2026-12-29.json`, `results/C09/2026-12-29.md` and `README.md`.
- `--check --inputs "$IN"`: `PASS check`.
- `--self-test`: `PASS self-test: 78 predicate checks`.
- `python3 -m json.tool results/C09/2026-12-29.json`: exit 0.
- `python3 infra/scripts/phase/commit_version.py` on each unpacked pods artifact: ten members each, all `{"broker_max": 8, "broker_min": 0, "used": 8}`.

`--check` reads the starting README row from the plan's base commit, so it still works after the merge.

## Mutation evidence

- Run 52545189248 (`fast`, `3612bc4e`): 13973 of 17471. `input_maps` at that commit equals `input_maps` at the run head.
- Run 52569151756 (`full`, `6d79aa6a`): 13972 of 17471. The control session ran the completeness check and `prove` ([control action 8200286616](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1066#issuecomment-8200286616)): `equivalent`, 278 reports, 13967 killed identities, 0 lost, 5 timeouts.
- The replacement texts of the five Timeout mutants were read from the full run's shard reports `producer-subject`, `consumer-c09` (artifacts 18166099313 and 18165619341) and `phase` (18170150798).
- R9, before the build: `input_maps` of `c5_runtime.py` is equal at `6d79aa6a` and at `origin/main` (`9e5385d5`). The second reading, before the pull request is ready, is recorded in the pull request.
- A3, `c5_runtime.py check`: recorded in the pull request.

## Archive controls

`docs/operations/archive-smoke.md` asks for `archive_pack.verify_pack` before an evidence pack is prepared. The plan's R2 did not list it; a Codex review of the pull request asked for it. `make_results.py` runs it with `archive.verify_controls`, both as the run head holds them, on each phase's `archive-manifest.json` and `archive-receipt.json`. The expected context comes from the candidate and the member pods, with `run_kind`, `purpose` and `scientific_admissible` typed. The completion marker is rebuilt from the receipt's identity and manifest reference and the manifest's totals; `verify_controls` requires its length and SHA-256 to equal the receipt's `completion` reference. Both phases report complete. The marker blob was not downloaded, and no archived object was read again.

## Diff from the plan's base

`git diff 93b8c55b origin/main` over `README.md`, `scenarios/C09`, `scenarios/profiles/c09-consumer.yaml`, `infra/scripts/phase/commit_version.py`, `docs/operations/verifier-mutation.md`, `docs/operations/verifier-contract.md`, `docs/blueprint.md` and `docs/adr/ADR-022.md` shows changes to `README.md` (the F05 and H08 rows) and `docs/blueprint.md` (F05, H08 and the D01 exception). Nothing contradicts the plan.

## Sources read

The librdkafka and Confluent.Kafka files were read with `curl` at tag v2.16.0. Their SHA-256 values equal the plan's, and the cited lines say what the plan quotes. The Microsoft page was read with `curl`; both quoted sentences were found in its text.

## Choices the plan left to the implementer

- `commit_rate` and `client` are objects with a `C1` key that holds the list. `average_in_expected_outcome` and `average_formula` sit beside that list in `commit_rate`.
- `recorded_only` is `per_repeat` by configuration, plus `unfinished_commits_at_the_stop`.
- The durations of table T3 and the shutdown margins are shown in milliseconds, and the reassignment time in seconds, by the rounding of plan 3.4.

## Typed values that `--check` does not guard

The run's creation time, event, ref, attempt and conclusion; the job names, IDs and windows; the artifact expiry; the rehearsal pairs and commits; the `prove` result, the five Timeout identities, the status difference and the URLs that carry them; the relevance check output; the statement about source changes between the two mutation commits; the environment's node size; the load, delay, stop and window values in "What was tested"; the cited source lines and quotes; and the sentence on the subject's empty `pods.json` and its `no_pods` gap.

## Unreachable cases

- The generator cannot detect a candidate changed after the run that still hashes to its pin.
- The `prove` output and the Timeout statuses are held from plan section 1.3 and the control action.
- The job windows, artifact expiry, rehearsal records and cited source lines are recorded from reads.
- The members' own rows are held only in the private archive.
