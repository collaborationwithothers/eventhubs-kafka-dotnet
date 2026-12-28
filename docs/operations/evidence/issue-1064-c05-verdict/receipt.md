# C05 verdict receipt

This receipt records how the C05 evidence pack and proposed verdict were produced (issue 1064). The proposed verdict is `untestable`, computed by `make_results.py` from the counters that one read-only extract run copied out of the evidence archive. No load, namespace or ephemeral layer was created for it. All values below were read or produced on 2026-12-28.

The specification is the c05-throttle contract-grade plan, revision 2 (`items/1064/plan-c05-throttle.md` at `5f7cad0180c20276a4023a6f27099fae375416d3`; [plan comment](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1064#issuecomment-8147396988)), pull request 2, approved in [approval 8148359518](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1064#issuecomment-8148359518) with replacement texts T1, T2 and T3 of [the decision request](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1064#issuecomment-8147686616).

## Extract run

[Run 52308901003](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/52308901003), attempt 1, of `c05-throttle-extract.yml` on `main` at `f9de19135348f52640e5c135c9ba267a1b9fea69`, conclusion `success`. The control session dispatched it ([control action 8152462254](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1061#issuecomment-8152462254)). It is the only dispatch used; the cap is two.

## Inputs

Downloaded with `gh api repos/collaborationwithothers/eventhubs-kafka-dotnet/actions/artifacts/<id>/zip` into a directory outside the repository, each saved as `<id>.zip`. `make_results.py` checks every pin before it writes anything.

```
899266e2a9f00050f150719b1d8a9ee94a0e1683b9972593a279eaab2030cf8a  18056723657.zip  c05-throttle rows and receipt
dcbbc75968df77d3ec0305ba8731bec55e75e7fe879c1e9441240f29ff919bdd  17538962499.zip  K03 C0 pods
e403d750c221aefd7a1d70773e8ccb9ed442ba68393a21a6420f9dcb43496276  17546443054.zip  K03 C1 pods
21af0070a89e74b655878420770f172b68f793fc1c6a764b279abee37f032710  17542060369.zip  K03 C0 archive manifest
9031d7b1d320f897ac4c4d3b45f3b8d6e351e3250318dd6cb92f9bff2878b5b7  17547942871.zip  K03 C1 archive manifest
```

The member table, object names, sizes and hashes of plan section 5.2 are read from `infra/scripts/phase/c05_throttle_extract.py`. The extract receipt must equal them. The K03 results JSON and `scenarios/C05/expected.yaml` are pinned by SHA-256 too. K03's artifacts expire on 2027-03-22; the extract artifact expires on 2027-03-28.

## Generator runs

- `python3 -I make_results.py --inputs "$IN"`: wrote `results/C05/2026-12-28.json`, `results/C05/2026-12-28.md` and README.md line 34.
- `--check --inputs "$IN"`: `PASS check`, byte equality with the committed files.
- `--self-test --inputs "$IN"`: `PASS self-test: 18 checks`. It runs the rule on the real inputs with one change per case of plan section 8, plus an empty input. Each stopped case also runs the generator, which must exit 3 and write nothing; the two changed inputs must make it exit 1.
- `git diff origin/main -- results/K03 scenarios/K03`: no output (plan R12).

## Choices and additions

- The report's member table has a disconnects column, and its text places the disconnects against each handle's Fetch requests. Replacement text T3 added the counter to the published fields. A closed connection is how a delayed response could be lost, so the report says what the counter shows. The generator stops if a disconnect is within one report of a Fetch request, or if any request timeout or unmatched response appears, because the report text would then be wrong.
- The results JSON also holds `disconnects` in each member, after `rxcorriderrs`.

## Mutation acceptance

The newest completed `verifier-c5-mutation.yml` run on `main` on 2026-12-28 was 52079986856, `success`, on `78819d6ba450e1d67b5fc7804b46aa412be8091f`. This pull request changes no mutation input, and no verifier output decides C05.

## Sources

The librdkafka 2.16.0 files and the Microsoft guide at `1c70df976690543481b719cf55038106e6eb177b` were downloaded with `curl` on 2026-12-28. Each SHA-256 equals the one in section 15 of the plan.

## Unreachable cases

- The generator cannot detect a value that the client never wrote into its statistics, for example one added after a member's last report.
- The extract run's read of the archive is taken from its receipt. No agent session read Azure.
