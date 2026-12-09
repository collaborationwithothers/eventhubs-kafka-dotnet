# C07 verdict receipt

This receipt records how the C07 evidence pack and proposed verdict were produced (issue 810, control action [7560436732](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/810#issuecomment-7560436732)). The proposed verdict is `confirmed`, recomputed from the two candidates of `scenario.yml` run 48279696553 by `make_results.py`. All values below were produced on 2026-12-09.

Plan `c07-run` revision 7 (`items/810/plan-c07-run.md` at `e0cfc994ad6a6d4be74a14a2c3c3220b0d35be98`) lists the verdict pull request as deferred work (section 12) and does not plan it. The pull request follows factory.md "Item lifecycle" step 5 and factory-scenarios.md "Evidence pack". Its authorization is the instruction that started this session, which names issue 810, the control action above and the branch. The control action is the evidence of the run and a preliminary reading, not an authorization.

## Inputs

Downloaded with `gh api repos/collaborationwithothers/eventhubs-kafka-dotnet/actions/artifacts/<id>/zip` and `gh api .../actions/jobs/<id>/logs` into a directory outside the repository. `make_results.py` checks every pin below before it writes anything. Each artifact ZIP's hash equals the `digest` the artifact API reports (7 of 7 equal).

```
b9157b567259a8621260a2c5106298092b847a43f8ec1330329152f4d1eed235  c07-C0-candidate.zip
f5c2b2f3d5c91737f80dbdd9b0059f8ce26d50b442004656a00b47d7f27cb004  c07-C1-candidate.zip
5698e10798ec2e99050aee11c11ef721e4274b7dea4ba8dc5385c0db23abd3df  c07-C0-archive.zip
13e99eece4fdb473eaf56347404c05757803f584f617a78cbf625c4d191d9b8d  c07-C1-archive.zip
d65a2ac65003674b19533809805355860c937ad74124056b7fce2b60f87cd2aa  c07-C0-pods.zip
df24e7ad6107150d52edacf9f4003311e7a47c66527b32efbe18adf1060abce9  c07-C1-pods.zip
2d0bf2f1b68c05479f63062518777f9035fe1b241c57aa3d9f816815ea510eb2  probe.log
f2697ff1215d705fad3d2d028900f8594dc28eb3c0cac870dee87403c56786ab  full-C3.log
8d5399266ef1193d728451cf8f298b3a962db74274b18f7dbdffcd0971b46d3f  c5-summary.zip
```

## Generator runs

- `python3 -I make_results.py --inputs "$IN"`: wrote `results/C07/2026-12-09.json`, `results/C07/2026-12-09.md` and README.md line 36.
- `--check`: `PASS check`, byte equality with the committed files.
- `--self-test`: the rule predicates of H1 to H5 and the verdict at, below and above each boundary, with empty input, four repeats and a not-counted repeat, then the real inputs, then one changed input that must fail its pin.
- `python3 -m json.tool results/C07/2026-12-09.json`: exit 0.

The generator holds the control session's reading (H1, H2, H3 and H4 hold, H5 inconclusive, nothing not counted, no consumer error, no committed-never-processed finding, verdict `confirmed`) as `PINNED` and fails with G4 if its own recomputation differs. It agreed.

## Mutation acceptance

Run 48235053178 of the C5 mutation coordinator on `main` at `b1ea1a7705071383d36b9b1710e7266e801594da`, which includes the `c07-verifier` merge, completed `success` ([control action 7542488862](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/810#issuecomment-7542488862)). Its `summary.json` reports `measurement_complete` true and `break_passed` true. `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --base b1ea1a7705071383d36b9b1710e7266e801594da --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` printed `{"reasons": [], "status": "not_applicable"}` for `--head 18801c22692c943cff3c6eebbd8cd1d52b9e1860` (the run head) and for `--head origin/main` (the same commit when run). This pull request changes no mutation input.

## Sources read for the report

Read on 2026-12-09: librdkafka v2.16.0 `CONFIGURATION.md` and Confluent.Kafka v2.16.0 `ConsumerBuilder.cs`, from `raw.githubusercontent.com`; the line numbers in the report are from those copies. One Microsoft Learn search (the Microsoft Learn MCP search) for Event Hubs Kafka support of `partition.assignment.strategy` and `cooperative-sticky`; it returned no page naming supported assignment strategies.

## Unreachable cases

- The generator cannot detect a candidate that was changed after the run and still hashes to its pin; the pins are of the downloaded bytes.
- The mutation relevance check and the artifact expiry dates are recorded here and in the report from commands run in the session, not recomputed by the generator.
- The Microsoft search is one query; it does not prove that no Microsoft source names the supported strategies.
