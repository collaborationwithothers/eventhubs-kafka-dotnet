# H02 verdict receipt

This receipt records how the H02 evidence pack and proposed verdict were produced (issue 1078). The proposed verdict is `confirmed`, recomputed from the artifacts of `scenario.yml` run 52611712237 by `make_results.py`. The H1 rule it applies was changed after the run, and under the rule approved before the run there was no verdict. All values below were read or produced on 2026-12-30.

The specification is the h02-verdict contract-grade plan, revision 3 (`items/1078/plan-h02-verdict.md` at `e5ca50da1c0ff30775307ea0ca5afccb1b753b41`; [plan comment](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1078#issuecomment-8212195720)), approved in [approval 8213385502](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1078#issuecomment-8213385502). The one non-blocking finding of [plan check 8212686746](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1078#issuecomment-8212686746), marked `apply in implementation`, is applied: the README row says "after the data were seen".

## Inputs

Downloaded with `gh api repos/collaborationwithothers/eventhubs-kafka-dotnet/actions/artifacts/<id>/zip` and `gh api --allow-escape-sequences .../actions/jobs/<id>/logs` into a new directory outside the repository, and saved under the names below. The JSON `inputs` list gives each artifact and job. `make_results.py` checks every pin before it writes anything.

```
77a1e240ddd5c26017559f89b08605a5b49b3941fb7ee213d6d8137a22f88e85  h02-C0-candidate-52611712237-1.zip
ce62eb71118d01a39328fcd401c75c8b83838cdf0fb5534134378fb96dec46e4  h02-C0-archive-52611712237-1.zip
6dfe3f44f599bd17d3918d5bdec10157a711b564fe977af5ae842eed603321a7  h02-C0-pods-52611712237-1.zip
634c3fe4e44e89a18acfc04916866351aced437933fc4bf74fb672f17e8c7cf0  h02-client-lag-h02-52611712237-1-52637709392-1.zip
229faef2b6c2edb962c35ccc65cc0ab597a5455d4ae4fe8c7c120dd8fba054df  h02-lag-log-h02-52611712237-1-52655490940-1.zip
a5871782ddec050149a1052843498fd0e2069f6ffde080dded8f2ded45e6a347  c5-summary-52617743327-1.zip
b2c47ac4da8c89ab7825e7f8f5aa83ea0584f983b7f4771bf7e748e4fa66893b  c5-summary-52569151756-1.zip
69fa10539643931c5b8d4f3dc02d6e7afb1ee17ae301f7d3ed8060d7ac730ce2  probe-job.txt
70d09b198da2a28fdce469127c01c3942be6471dd9117849d589753b932b273f  full-C3-job.txt
```

## Generator runs

`G=docs/operations/evidence/issue-1078-h02-verdict/make_results.py`

- `python3 -I $G --inputs "$IN"`: wrote `results/H02/2026-12-29.json`, `results/H02/2026-12-29.md` and `README.md`.
- `--check --inputs "$IN"`: `PASS check`.
- `--self-test`: `PASS self-test: 65 predicate checks`.
- `python3 -m json.tool results/H02/2026-12-29.json`: exit 0.
- `shasum -a 256 scenarios/H02/expected.yaml`: `ed3ede0a9ba973b448888d1f5a973c154f829efa989f1d85d9fb48d342fe22c4`.
- A search of the two results files and this receipt for the acceptance command A6's host and path strings, IPv4 addresses and GUIDs: the only matches are the verifier version `1.0.0.0`.

`--check` reads the starting README row and the old `expected.yaml` from the plan's base commit, so it still works after the merge.

## Rehearsal, held here only

The run followed a passing local rehearsal of its commit: [run 52582678933](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/52582678933), `Rehearsal H02`, at `93b8c55b5cd6c112825aefeb7e91d738193b9215`, `success`, ended 2026-12-29T18:27:28Z, before the run was created. A rehearsal result is not evidence for the verdict. These values were read from GitHub and `--check` does not guard them.

The approved plan put this record in both results files. ADR-016 says nothing in `results/` cites a rehearsal, so [decision 8220287004](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1078#issuecomment-8220287004) amends the plan: the JSON `rehearsal` key and the report line are removed.

## Mutation evidence

- Run 52617743327 (`fast`, `9e5385d5`) and run 52569151756 (`full`, `6d79aa6a`): both 13972 of 17471, with equal status counts. `input_maps` of `c5_runtime.py` is equal at both commits, at the run head and at the base commit; the generator checks this.
- The `prove` result, `equivalent`, is held from [control action 8200286616](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1066#issuecomment-8200286616) on issue 1066. It was not run again.
- R9, before the build: `input_maps` is equal at `6d79aa6a` and at `origin/main` (`22d45f7b`). The second reading, before the pull request is ready, is recorded in the pull request.

## Archive controls

`make_results.py` runs `archive_pack.verify_pack` with `archive.verify_controls`, both as the run head holds them, on `archive-manifest.json` and `archive-receipt.json`. In the expected context only the image references come from the candidate and the member pods; the run, phase, commit, scenario, configuration, `run_kind`, `purpose` and `scientific_admissible` values are typed. The completion marker is rebuilt from the receipt and the manifest's totals. It reports complete. No archived object was read again.

## Changes since the plan's base

`git diff 19b886cd origin/main` at `22d45f7b` shows the first pull request of the plan (`AGENTS.md`, `docs/adr/ADR-014.md`, `docs/adr/review-map.md`, `docs/agents/factory-scenarios.md`, `docs/engineering/startup-budgets.md`) and two documents, `docs/operations/c09-commit-smoke.md` and `docs/operations/consumer-workflow.md`, that the plan neither changes nor cites. Nothing contradicts the plan. `scenarios/H02/`, the H02 README row and `h02_lag_compare.py` are unchanged, and no `results/H02/` existed.

## Sources read

The four sources of the plan's section 9 were read with `curl`. The SHA-256 values of the three pinned files equal the plan's, and the cited lines and the 90 minutes sentence say what the plan quotes. The run, job and artifact records of section 1 were read again with `gh api`.

## Choices the plan left to the implementer

- The JSON's `stopped` is a list with one entry per group and partition, keyed `group_of_repeat` and `partition`. `recorded_only.highest_client_lag` is keyed by partition.
- The job windows are a top-level publication key, `jobs`.
- The report states the load on two partitions under "How the two were compared", and says under "After the group stopped" that the case without another group was not tested, so that every item of `verdict.text_must_state` is in the report.

## Typed values that `--check` does not guard

The run's creation time, event, ref, attempt and conclusion; the job names, IDs and windows; the time the environment step ended; the artifact expiry dates; the `prove` result and its URL; the environment's node size; the decision URLs and the date of the rule change; the policy values and the 15 s and one-row-a-minute intervals in the report; the statement that the environment was destroyed and the cluster stopped beyond the two log lines; and the quoted source sentences and their line numbers.

## Unreachable cases

- The generator cannot detect a candidate, client file or log file changed after the run that still hashes to its pin.
- The job windows, artifact expiry and cited source lines are recorded from reads.
- The members' own rows are held only in the private archive.
