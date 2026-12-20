# K02 verdict receipt

This receipt records how the K02 evidence pack and proposed verdict were produced (issue 922). The proposed verdict is `confirmed`, recomputed from the two candidates of `scenario.yml` run 50249211496 by `make_results.py`. All values below were read or produced on 2026-12-20.

The specification is the k02-verdict contract-grade plan, revision 2 (`items/922/plan-k02-verdict.md` at `1a4ce650cca5c3d643524bdd2d385288b2d4a60a`; [plan comment](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7877924767)), approved in [approval 7881956414](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7881956414). Approval points 2 and 3 (plan-text fixes) are applied: the README row and the report opening say "no member recorded a consumer error in it", and acceptance command A1 requires at least 28 predicate checks.

## Inputs

Downloaded with `gh api repos/collaborationwithothers/eventhubs-kafka-dotnet/actions/artifacts/<id>/zip` and `gh api .../actions/jobs/<id>/logs` into a directory outside the repository. `make_results.py` checks every pin below before it writes anything. Each artifact ZIP's hash equals the plan's pin, which the plan recorded as equal to the `digest` the artifact API reports (8 of 8 pins matched by `sha256sum -c` in this session).

```
d7957b1e8ffe9432436a147201a746bb14155bf751d053ba4c32768854c540ff  k02-C0-candidate-50249211496-1.zip
6dfd4ff142b6462c57b07d140cbee393076f6337773c69504263615706a042c3  k02-C1-candidate-50249211496-1.zip
163ae8cd1b62e86493d337baa4b5815d4e20814194fe949ae31cf68319d7ce3f  k02-C0-archive-50249211496-1.zip
625e2061a9065e42ec744247aa9eda97a19cea9c3f64eab6a6e9b05bb7af8733  k02-C1-archive-50249211496-1.zip
7271c5deb3fa7d5ddc17e359898c3b5053c804ea084ffa20cd7be96478e31ec1  k02-C0-pods-50249211496-1.zip
0b7cd5ff681f715b531e5db569bdfffd0b4ef728d606c52e6d2e057426da4385  k02-C1-pods-50249211496-1.zip
4bd226fa0dcced087a0b730ec6dbf03d6885d3d6e2ab8a19302e9c51eee8ad28  probe.log
4064f7fbdff66a643d0f4ab6e1c0e9d900552b1dd84c304c7cf87ead10700886  full-C3.log
1804231049a06ddcbe1529950c5fcd39e8a82ce7191e9bf001fb3220e6d68ca3  c5-summary-50537578198-1.zip
a864965bb470a519b0c54680eb5ea39f44459e9224cb9f083afcd9599a414de3  c5-summary-50543786091-1.zip
```

The environment lines were checked in both job logs (colour escapes stripped). The `# ... will be created` line above each block (`probe.log` line 1624, `full-C3.log` line 1396) names the resource `module.eventhubs.azurerm_eventhub_namespace.this[0]`; the log masks the closing bracket as `***`. Under it, `capacity = 1` (`probe.log` line 1627, `full-C3.log` line 1399), `location = "uksouth"` (1636, 1408) and `sku = "Premium"` (1642, 1414). `infra/cluster/aks.tf` line 44 at `05cca2dd` holds the `workload` pool with `vm_size = "Standard_D4ds_v5"`.

## Generator runs

- `python3 -I make_results.py --inputs "$IN"`: wrote `results/K02/2026-12-18.json`, `results/K02/2026-12-18.md` and README.md line 80.
- `--check --inputs "$IN"`: `PASS check`, byte equality with the committed files.
- `--self-test`: the predicates of H1, H2, H3, H5, the verdict, the `committed_never_processed` finding and the throttled-share formatting at, below and above each boundary, with empty input and four repeats (`PASS self-test: 33 predicate checks`).
- `python3 -m json.tool results/K02/2026-12-18.json`: exit 0.

The generator holds the control session's reading (the table and outcomes of [control action 7851331158](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7851331158)) as check R5 and fails if its own recomputation differs. It agreed. It also fails when any outcome differs from the one the literal text of the README row and the report opening assumes (R7).

## The witness callbacks (Q1, option B)

The candidates record the witness's last `rebalance_cnt` only, and the per-row records are in the run's Azure archive, which no agent session may read (AGENTS.md hard safety rule 3). `witness-rows.sh` in this directory, which takes the archive's storage account name as its argument, was run by Hari in Azure Cloud Shell. The control session recorded its output in [control action 7882144014](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7882144014). `make_results.py` holds the values in `WITNESS_ROWS` as typed constants and checks only their shape: the callback order and partition counts, that the callbacks precede the start snapshot's last row, the order of the times, and that the candidate's witness statistics read 3 with the reason "rebalance in progress" in repeats 2 to 5. The JSON has no key for them, because the plan's section 3.2 fixes the keys; the report holds them.

## Mutation acceptance

- Acceptance run 50537578198 (`verifier-c5-mutation.yml`, `suite` `fast`) on `998ccc67fc0bf087a90bef60d337e6f0f41a97f2`, concluded `success`. Its `summary.json`, read from the pinned ZIP, reports `commit` `998ccc67...`, `measurement_complete` true, `break_passed` true, no incomplete reasons, 12383 of 15854.
- Full-suite check run 50543786091 (`suite` `full`) on the same commit: `measurement_complete` true, `break_passed` true, 12382 of 15854. `prove` reported `equivalent` with no lost mutants, recorded in [control action 7877787448](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/922#issuecomment-7877787448); no artifact holds that output.
- `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --base $(git merge-base origin/main HEAD) --head HEAD --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` printed `{"reasons": [], "status": "not_applicable"}`. This pull request changes no mutation input.
- `git diff --name-only 998ccc67fc0bf087a90bef60d337e6f0f41a97f2 origin/main` listed no path at the start of the build and when the pull request was prepared (plan R10).

## Sources read for the report

Read on 2026-12-20 with `curl` (no documentation tool was available in this session); each quote was checked in the downloaded text. librdkafka v2.16.0 `STATISTICS.md` (SHA-256 `a59fa89d915006a205f26e4894ae5962157112776863b8e88782395dc5f516d5`; lines 42, 211 and 212), Linux `cgroup-v2.rst` at `e1a93c19` (SHA-256 `0778b37810a75c6b32975413333fdfe328df7ade2c81bd029ea8acf06961d6ad`; lines 1157 to 1159 and 1214 to 1220), librdkafka v2.16.0 `CONFIGURATION.md` (SHA-256 `b68b3e195018f0b77f32ddf9f2dde9c71642631e963571e5e382255a5d326f89`; line 131), and the Microsoft Learn pages for `Environment.ProcessorCount` and the Ddsv5 sizes and the Kubernetes page on resource management, all read as page text.

## Unreachable cases

- The generator cannot detect a candidate that was changed after the run and still hashes to its pin; the pins are of the downloaded bytes.
- The `prove` output is held from control action 7877787448 and not recomputed.
- The artifact expiry dates and the cited source line numbers are recorded from reads, not recomputed; the Terraform plan lines of the job logs and `aks.tf` line 44 are checked for their tokens.
- The witness callback rows come from Azure, which the generator does not read; it checks their shape and their consistency with the candidates only.
- The node size is inferred from `infra/cluster/aks.tf`, not captured by the run.
