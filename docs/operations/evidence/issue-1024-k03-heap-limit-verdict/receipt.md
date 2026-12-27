# K03 heap-limit verdict receipt

This receipt records how the K03 heap-limit evidence pack and proposed verdict were produced (issue 1024). The proposed verdict is `confirmed`, recomputed from the two candidates of `scenario.yml` run 52096352609 by `make_results.py`. All values below were read or produced on 2026-12-27.

The specification is the k03-heap-limit-verdict contract-grade plan, revision 1 (`items/1024/plan-k03-heap-limit-verdict.md` at `e8d8eb1df4d9f48b9cf15a9dcd390e71052e363d`; [plan comment](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1024#issuecomment-8121010245)), approved in [approval 8121823280](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1024#issuecomment-8121823280) and [approval 8121826067](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1024#issuecomment-8121826067) with the recommended answer to each open question. The two findings that [plan check 8121098131](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1024#issuecomment-8121098131) marked `apply in implementation` are applied: the report's sentence about the time of the kill, and the added self-test cases.

## Inputs

Downloaded with `gh api repos/collaborationwithothers/eventhubs-kafka-dotnet/actions/artifacts/<id>/zip` and `gh api .../actions/jobs/<id>/logs` into a directory outside the repository. `make_results.py` checks every pin below before it writes anything. The JSON `inputs` list gives each artifact and job ID.

```
1171a39d2edf558774ffc441cdc0aaf4b9048e04cbe3894427bb0faef58668ad  k03-heap-limit-C0-candidate-52096352609-1.zip
13734b2f3fd93e5d923433cb4767c38752e6228114b1e090da29215a15d7fa8a  k03-heap-limit-C1-candidate-52096352609-1.zip
001ab527e75d1f4cf7afea9b66932a14600b667dd1d03c5d9b7812b3bb87741a  k03-heap-limit-C0-archive-52096352609-1.zip
67b66349125562d7d2708e6012c7276261cd6ffe3a210d9aac405193fc6c3dea  k03-heap-limit-C1-archive-52096352609-1.zip
cfba4e2445c1c78545c4464e7271469193139c748061ce58c345d89236df81bd  k03-heap-limit-C0-pods-52096352609-1.zip
8e5769387f570bcb65279b9060f615375de5e3fbf8b0cec7460e982b9e2868bf  k03-heap-limit-C1-pods-52096352609-1.zip
17ace9ea2e29c2a6c4ea95e952a90963400ce71fc7fb1ee1d1d05d91abec52a4  probe.log
879f7597cbfb3acb4a60f4da0130069f13fa17ecc63413a2e8ad0f1cc970bd83  full-C3.log
d460540ff75d9f8d12fa6f711322d78ba43e59596686cad4809b4b6a99ad7d66  c5-summary-52074046038-1.zip
f6a221358905f42e8b4ba7a3f2e75284b65e83bf8a95486b2bbe90a9fc890537  c5-summary-52079986856-1.zip
```

## Generator runs

- `python3 -I make_results.py --inputs "$IN"`: wrote `results/K03/2026-12-27.json`, `results/K03/2026-12-27.md` and the K03 row of README.md.
- `--check --inputs "$IN"`: `PASS check`.
- `--self-test`: `PASS self-test: 96 predicate checks`.
- `python3 -m json.tool results/K03/2026-12-27.json`: exit 0.

## Mutation evidence

- Acceptance run 52074046038 (`suite` `fast`) and full-suite run 52079986856 (`suite` `full`), both on `78819d6ba450e1d67b5fc7804b46aa412be8091f`: `measurement_complete` true, `break_passed` true, no incomplete reasons, 13379 of 16865.
- `prove` reported `equivalent` with 0 lost, held from [control action 8118299579](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1023#issuecomment-8118299579).
- `input_maps` in `c5_runtime.py` returned equal maps at `78819d6b` and at `origin/main` (`8224e52dab052c94884113a8ebe91a4fc8074ae3`) when the build started.

## Sources read

Read on 2026-12-27 with `curl`; no other documentation tool was used. Each quote in the report was found in the downloaded text by script or by reading it. These hashes equal the plan's.

- Kubernetes resource management page: `e042d98d9fe3be576ef8240ba8472db7d293c830b6a36ed4048879261ee4359b`.
- Linux `cgroup-v2.rst` at `e1a93c19`: `0778b37810a75c6b32975413333fdfe328df7ade2c81bd029ea8acf06961d6ad`.
- librdkafka v2.16.0 `CONFIGURATION.md`: `b68b3e195018f0b77f32ddf9f2dde9c71642631e963571e5e382255a5d326f89`.
- librdkafka v2.16.0 `rdkafka_int.h`: `9c838e16e7ed67e85791c0285e298c9aeaae53005859b1a1d7291c917b705e48`.
- librdkafka v2.16.0 `STATISTICS.md`: `a59fa89d915006a205f26e4894ae5962157112776863b8e88782395dc5f516d5`.
- Confluent.Kafka v2.16.0 `ErrorCode.cs`: `99af8c1567302cf14d897c4d00129ba55cf211be7c60c74ec36bd45ea88490b8`.
- Confluent.Kafka v2.16.0 `SafeKafkaHandle.cs`: `c297a0f5963586d1e412ff0560560fc04513f99934ca538947109f551109b116`.
- Confluent.Kafka v2.16.0 `Producer.cs`: `186a63c36c3024ffe7c01d23b05e4d4acdc80d22c33a02ed6f607840f82278af`.
- The Microsoft pages of P3 and P4: page text.

Run, job and artifact records were read with `gh api`.

## Typed values that `--check` does not guard

- The job windows and the artifact expiry date.
- The run's attempt (1), event (`workflow_dispatch`), ref (`main`), creation time and conclusion (`success`).
- The rehearsal run IDs, commits and times, and what a rehearsal cannot show (run plan section 4.5).
- The cleanup lines: `No resources found` (`probe.log` line 3052, `full-C3.log` line 2935), step 30 `success` in both jobs, `Destroy complete! Resources: 42 destroyed.` (`probe.log` line 4358, `full-C3.log` line 4240) and `aks_stopped` (`full-C3.log` line 4305).
- The cited source line numbers and quotes.
- The `prove` result, the two Timeout identities and the relevance result.
- The report's text for the load, the stall, the endings, the bounds policy and the trial's endings at 208 and 216 MiB, taken from `expected.yaml`, whose hash is checked.

## Unreachable cases

- The generator cannot detect a candidate that was changed after the run and still hashes to its pin; the pins are of the downloaded bytes.
- The `prove` output and the Timeout statuses are held from control action 8118299579 and the plan's reads, and not recomputed.
- The trial's endings at other queue limits are held from `expected.yaml` and [result 8089886589](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1024#issuecomment-8089886589).
- The job windows, artifact expiry, rehearsal records, cleanup lines and cited source lines are recorded from reads, not recomputed.
- The journals are only in the private archive. No agent session read Azure (AGENTS.md hard safety rule 3).
