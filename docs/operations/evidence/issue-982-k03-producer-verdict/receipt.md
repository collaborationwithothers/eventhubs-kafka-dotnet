# K03-producer verdict receipt

This receipt records how the K03-producer evidence pack and proposed verdict were produced (issue 982). The proposed verdict is `confirmed`, recomputed from the two candidates of `scenario.yml` run 51756467980 by `make_results.py`. All values below were read or produced on 2026-12-25.

The specification is the k03-producer-verdict contract-grade plan, revision 2 (`items/982/plan-k03-producer-verdict.md` at `81b3244bc7de92e79c98271cabe7a7f5bf4f77ca`; [plan comment](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/982#issuecomment-8064283521)), approved in [approval 8064522692](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/982#issuecomment-8064522692) with the recommended answer to each open question and the added sentence of 3.3.4. The five self-test rows that [plan check 8064493389](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/982#issuecomment-8064493389) marked `apply in implementation` are in the generator. Prerequisite P1 is recorded in [control action 8067094904](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/982#issuecomment-8067094904).

## Inputs

Downloaded with `gh api repos/collaborationwithothers/eventhubs-kafka-dotnet/actions/artifacts/<id>/zip` and `gh api .../actions/jobs/<id>/logs` into a directory outside the repository. `make_results.py` checks every pin below before it writes anything. The JSON `inputs` list gives each artifact and job ID.

```
dd9abd00a0090090209a8d39650480f293994a18961055f22dfa8f4319d48a52  k03-producer-C0-candidate-51756467980-1.zip
8f626592dcdd68ce625fea30b49bebfcceef66e94ba1372f2af41f26176233a4  k03-producer-C1-candidate-51756467980-1.zip
9bc184dc5c653ff625b9625e1b61954f40c8ce6ccdebb5fbdc6408cbe12b9c81  k03-producer-C0-archive-51756467980-1.zip
06dd149cb0d15d8dae7f10f83fc3ddce34866867c9999aa82c241dfd6eabc6ab  k03-producer-C1-archive-51756467980-1.zip
f606114c15bd1bfe216ee2218db8d928057effd70b216692865f1846fbb9292a  k03-producer-C0-pods-51756467980-1.zip
8c9fec2cc9b236103e7dacefb272d41211d6a9e7b8f29469693d8fd689d76c59  k03-producer-C1-pods-51756467980-1.zip
9d02c2a48348a24a4170368996ff73d4eb5e6d277893df46bd984cb4b3dbdd4e  probe.log
1980c202fa6565cb6da33225125c6e10ebe9ea09cd60ed65d07b5bb00d6ed3f2  full-C3.log
585250039a782870c46c2022a8451b4356967655167c90722bb611a1ecec8aed  c5-summary-51670288554-1.zip
8aff12c317e77d8e9b576ecf9e8a30b3b70dbcca9226e9a97d7ceb4d3c3d1845  c5-summary-51774360674-1.zip
```

The first nine pins are the plan's. The last is the `digest` that GitHub lists for artifact 17850047011, `c5-summary-51774360674-1`, which equals the SHA-256 of the downloaded ZIP and the value in control action 8067094904.

## Generator runs

- `python3 -I make_results.py --inputs "$IN"`: wrote `results/K03/2026-12-25.json`, `results/K03/2026-12-25.md` and README.md line 81.
- `--check --inputs "$IN"`: `PASS check`.
- `--self-test`: `PASS self-test: 52 predicate checks`.
- `python3 -m json.tool results/K03/2026-12-25.json`: exit 0.

## Mutation evidence

- Acceptance run 51670288554 (`suite` `fast`) on `a87244eda8f8b4464d2f721afcc1f73e215c0969`: `measurement_complete` true, `break_passed` true, no incomplete reasons, 13064 of 16544.
- Full-suite run 51774360674 (`suite` `full`) on `5380f4807ee812489288b753706f4fd773bd42ed`: `measurement_complete` true, `break_passed` true, no incomplete reasons, 13063 of 16544. `prove` reported `equivalent` with `lost` 0, held from control action 8067094904.
- [Decision 8063201964](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/982#issuecomment-8063201964) treats the full-suite run as covering `a87244ed`.
- `input_maps` in `c5_runtime.py` returned equal maps at `a87244ed` and at `origin/main` (`aca440849febd15919fa0694c8b22e39bac15b46`) when the build started.
- `c5_runtime.py check` (plan A3) printed `{"reasons": [], "status": "not_applicable"}`.

## Sources read

Read on 2026-12-25 with `curl`. Each quote in the report was found in the downloaded text by script. These five hashes equal the plan's.

- Kubernetes resource management page: `e042d98d9fe3be576ef8240ba8472db7d293c830b6a36ed4048879261ee4359b`.
- Linux `cgroup-v2.rst` at `e1a93c19`: `0778b37810a75c6b32975413333fdfe328df7ade2c81bd029ea8acf06961d6ad`.
- librdkafka v2.16.0 `CONFIGURATION.md`: `b68b3e195018f0b77f32ddf9f2dde9c71642631e963571e5e382255a5d326f89`.
- librdkafka v2.16.0 `rdkafka_int.h`: `9c838e16e7ed67e85791c0285e298c9aeaae53005859b1a1d7291c917b705e48`.
- librdkafka v2.16.0 `STATISTICS.md`: `a59fa89d915006a205f26e4894ae5962157112776863b8e88782395dc5f516d5`.
- Confluent.Kafka v2.16.0 `ErrorCode.cs` and the Microsoft pages of P6: page text.

Run, job and artifact records were read with `gh api`.

## Typed values that `--check` does not guard

- The job windows and the artifact expiry date.
- The rehearsal run IDs, commits and times, and what a rehearsal cannot show (run plan section 3E).
- The cleanup lines: `No resources found` (`probe.log` line 3126, `full-C3.log` line 2861), step 30 `success` in both jobs, and `Destroy complete! Resources: 42 destroyed.` (`probe.log` line 4437, `full-C3.log` line 4167).
- The cited source line numbers and quotes.
- The `prove` result and the relevance result.
- The text of the report that states the load, the stall, the endings and the hypothesis, taken from `expected.yaml`, whose hash is checked.

## Unreachable cases

- The generator cannot detect a candidate that was changed after the run and still hashes to its pin; the pins are of the downloaded bytes.
- The `prove` output is held from control action 8067094904 and not recomputed.
- The job windows, artifact expiry, rehearsal records and cited source lines are recorded from reads, not recomputed.
- The journals are only in the private archive. No agent session read Azure (AGENTS.md hard safety rule 3).

## Correction after publication (2026-12-25)

The report `results/K03/2026-12-25.md` was corrected after it was published, under [decision 8067918065](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/982#issuecomment-8067918065). Two paragraphs changed. In "Garbage collection (recorded only)", the source citation now names the run's commit. In "Run validity and evidence", the report now says that the two `oom_kill` values count the publisher container's own cgroup, and not the producer container. No measured value, verdict, JSON text or README.md text changed. The sections above record the first publication.

- `python3 -I make_results.py --self-test`: `PASS self-test: 52 predicate checks`.
- `python3 -I make_results.py --inputs "$IN"`, then `--check`: `PASS check`. All ten inputs were downloaded again and passed their pins.
- `sha256sum` of the report: `bc2ce956101abe43400fedb11012f6c2d5d60981af36a9ec9984c42ecf3cbd1e`. Of the results JSON, unchanged: `90824d49604117806189243570ce105ed276aad0f1c641b375ac71b3523d8f02`.
