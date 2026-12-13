# C14 verdict receipt

This receipt records how the C14 evidence pack and proposed verdict were produced (issue 846, control action [7672916477](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7672916477)). The proposed verdict is `confirmed`, recomputed from the two candidates of `scenario.yml` run 49096081010 by `make_results.py`. All values below were produced on 2026-12-13.

Plan `c14-run` revision 8 (`items/846/plan-c14-run.md` at `08d5940274e63b830a89fdc349076d07f15bde60`) lists the verdict pull request as deferred work (section 12) and does not plan its content. The pull request follows factory.md "Item lifecycle" step 5 and factory-scenarios.md "Evidence pack". Its authorization is the instruction that started this session, which names issue 846, the run, the branch and the rules to apply. The control action is the evidence of the run and a preliminary reading, not an authorization.

## Inputs

Downloaded with `gh api repos/collaborationwithothers/eventhubs-kafka-dotnet/actions/artifacts/<id>/zip` and `gh api .../actions/jobs/<id>/logs` into a directory outside the repository. `make_results.py` checks every pin below before it writes anything. Each artifact ZIP's hash equals the `digest` the artifact API reports (7 of 7 equal: the six run artifacts and the mutation summary).

```
370f2a51cdce7dc472089cbab581d9f0d7a65cde357ac3fbc154339f9fbdb76a  c14-C0-candidate.zip
755087f11ac7148b8993800add0da9d5124aa80c8e68bcc3aecabb436aeda5fe  c14-C1-candidate.zip
fa9e3a79944768d3712457bb4bc20c293cfe933f2c3592f6582f399510e74d06  c14-C0-archive.zip
32d4babff2f7e42d113bbc3803f7df93238c54b1d85b6fea129ff700132a7f3a  c14-C1-archive.zip
d66897db43831e8fb54b63c0a96bf25b196a5e2bdd96f26be7fd6d4cab561e22  c14-C0-pods.zip
f3c0b550c558693797b8dfa4898365925f3eb0b753f707839bbd0c2f9f34bf1d  c14-C1-pods.zip
798f4b34fd2e96446a0292e06031046d109d05a5f64c035ea47d4c46948c72ff  probe.log
2dcdd07236ab089c3615ffc51cce34191a8b901c5f696771a2f96329f5e4c545  full-C3.log
c211680482eb88449f0e44d3965552c97c2a20538ca207b7d51901d7b4ed40b6  c5-summary.zip
```

## Generator runs

- `python3 -I make_results.py --inputs "$IN"`: wrote `results/C14/2026-12-13.json`, `results/C14/2026-12-13.md` and README.md line 43.
- `--check`: `PASS check`, byte equality with the committed files.
- `--self-test`: the rule predicates of H1 to H4, the `loss_and_duplicates` finding and the verdict at, below and above each boundary, with empty input and four repeats (`PASS self-test: 28 predicate checks`).
- `python3 -m json.tool results/C14/2026-12-13.json`: exit 0.

The generator holds the control session's reading (H1 to H4 hold, the finding fires, `processed_again` 1, 10, 11, 12 and 10, the five takeover values, verdict `confirmed`) as a check (G8) and fails if its own recomputation differs. It agreed. It also checks that, per C0 repeat, `processed_once` plus the zombie's consumed messages equals the 600 offered, and that the zombie partitions' group offset increase over the previous repeat equals the zombie's consumed messages (the group offsets in the candidate are cumulative over the repeats of the topic).

## The finding's partitions

The candidate records `processed_again` as a count per repeat only (`docs/operations/verifier-contract.md`, the C14 block), and the per-message rows are in the run's Azure archive, which no agent session may read (AGENTS.md hard safety rule 3). The first version of this pull request therefore said the partitions were not known and inferred none.

Hari then measured them in Azure Cloud Shell with `double-processed-partitions.sh` (the copy in this directory differs from the one he ran in one line only: it takes the archive's storage account name as its argument instead of holding it, which is `destination.account_host` in `archive-manifest.json` of the C1 archive artifact, and the name is not stored in the repository). The result is recorded in [control action 7673338822](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7673338822): partitions 6 in repeat 1; 1 and 6 in repeats 2 and 5; 1, 6 and 13 in repeats 3 and 4, with the count of messages processed twice equal to `counts.processed_again` in all five repeats. The report cites that comment. This session did not run the script, did not read Azure and cannot recompute the partitions; `make_results.py` holds them as typed values (`PARTITIONS_C1`) and checks only their shape. The offsets and the instance that processed each message were not shared, so the report states neither.

## Mutation acceptance

Run 49081554681 of the C5 mutation coordinator on `main` at `5976ae97117c9cb94ef704eed4f1097ad83ba864`, the merge of the `c14-verifier` pull request, completed `success` ([control action 7668638802](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/846#issuecomment-7668638802)). Its `summary.json`, read from the pinned ZIP, reports `measurement_complete` true and `break_passed` true. `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --base 5976ae97117c9cb94ef704eed4f1097ad83ba864 --head 6e86c9779601b833f6cdada347bc56225400eb28 --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` printed `{"reasons": [], "status": "not_applicable"}`. `6e86c977` is the run head and the `main` this branch was cut from. This pull request changes no mutation input.

## Sources read for the report

Read on 2026-12-13, with `curl` from `raw.githubusercontent.com` and `learn.microsoft.com`: librdkafka v2.16.0 `INTRODUCTION.md` (SHA-256 `109a00994a9c8eed91564b11af7b95251363dac6e514740563fb4f69b378de31`; lines 1693 to 1694 and 2395 to 2397 are cited), Confluent.Kafka v2.16.0 `ErrorCode.cs` (SHA-256 `99af8c1567302cf14d897c4d00129ba55cf211be7c60c74ec36bd45ea88490b8`; line 773) and the Microsoft Learn page `apache-kafka-configurations` (the troubleshooting row, read as page text).

## Unreachable cases

- The generator cannot detect a candidate that was changed after the run and still hashes to its pin; the pins are of the downloaded bytes.
- The mutation relevance check, the artifact expiry dates and the cited log and source line numbers are recorded from commands and reads in the session, not recomputed by the generator, except the Terraform plan lines and the `aks.tf` lines, which it checks for their tokens.
- The generator reads no Azure data, so it cannot recompute `processed_again`, `consumed_messages` or any partition-level value from the ledger; it relies on the verifier's counts in the candidates and, for the partitions of the messages processed twice, on the values Hari measured (above).
- The Microsoft statement rests on one page read.
