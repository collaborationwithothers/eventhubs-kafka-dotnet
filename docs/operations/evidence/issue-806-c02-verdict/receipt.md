# C02 verdict receipt

This receipt records how the C02 evidence pack and proposed verdict were produced (issue 806, control action [7512946943](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/806#issuecomment-7512946943)). The proposed verdict is `confirmed`, recomputed from the two candidates of `scenario.yml` run 48003688179 by `make_results.py`. All values below were produced on 2026-12-08.

No approved plan names this pull request. Plan `c02-run` revision 3 lists the verdict pull request as deferred work for a later session on a child issue; no such child issue exists, and the work runs on issue 806. The pull request follows factory.md "Item lifecycle" step 5 and factory-scenarios.md "Evidence pack". Its authorization is the instruction that started this session, which names issue 806, the control action above and the branch. The control action is the evidence of the run and a preliminary reading, not an authorization.

## Inputs

Downloaded with `gh api repos/collaborationwithothers/eventhubs-kafka-dotnet/actions/artifacts/<id>/zip` and `gh api .../actions/jobs/<id>/logs` into a directory outside the repository. `make_results.py` checks every pin below before it writes anything. Each ZIP's hash equals the `digest` the artifact API reports (7 of 7 equal).

```
4691b8c4ad3727c8585ef88cfe591c8187dcfeced921ea95fddbe6d9294ebe4c  c02-C0-candidate.zip
008e94458ad27366eba9cc8877168ca3b2b3b787717d418dd3a3fc72f6aa237d  c02-C1-candidate.zip
3c2ffb7e1c47dc6ad6a3d39bc8260ff8d6014c6eb70a07a170a2f3304357ef69  c02-C0-archive.zip
3f5ab752219bc36aae9dc2aa599c86e01eee1c3d87bc2c57ba50c4572177d612  c02-C1-archive.zip
4cac979d3b894f3afedafc73ebee28a64cc9880765fdae6d141446303300f18b  c02-C0-pods.zip
2b949b00162f9508a273e44505ad94d1125e1a010852ea80ee9bc7a6ec8401d1  c02-C1-pods.zip
ce71ca8bc216704473590b6cc37235c65d98913974ecc0d0da4e934b82c9ce53  probe.log
06b32834da04d50f8316eae6a3d270ed1163137ffd723070f0fdc2558f39fdfb  full-C3.log
5074c078759de94c0cbece20b86a860a17687cc0d04ffb03a0a038e53d512917  c5-summary.zip
```

## Generator runs

- `python3 -I make_results.py --inputs "$IN"`: wrote `results/C02/2026-12-08.json`, `results/C02/2026-12-08.md` and README.md line 31.
- `--check`: `PASS check`, byte equality with the committed files.
- `--self-test`: the rule predicates at, below and above each boundary (8000000, 15000000 and 4000000 microseconds), with empty input, four repeats and null values, then the real inputs, then one changed input that must fail its pin.
- `python3 -m json.tool results/C02/2026-12-08.json`: exit 0.

The generator holds the control session's reading (H1 holds in C0 and C1, H2 holds, H3 holds, no commit rejoin signal, no committed-never-processed finding, verdict `confirmed`) as `PINNED` and fails with G4 if its own recomputation differs. It agreed.

## Mutation acceptance

Run 47940464826 of `verifier-c5-mutation.yml` on `main` at `428f9023b6cd9ef2b82a9de39e174cf04f2c24f8`, the merge commit of the verifier pull request (831), completed `success`, attempt 1. Its `summary.json` reports `measurement_complete` true and `break_passed` true. `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --base 428f9023b6cd9ef2b82a9de39e174cf04f2c24f8 --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` printed `{"reasons": [], "status": "not_applicable"}` for `--head ecf3a1bbbc94548f2064e9bf09e6c87dc330e76b` and for `--head origin/main` (`d2e560e0`). This pull request changes no mutation input.

## Sources read for the report

Read on 2026-12-08: Microsoft's client configurations page (through the Microsoft Learn MCP fetch); Apache Kafka `CommonClientConfigs.java` at `57babd98dbd6c80b55d98790ec29f25ff88bc09e`, and librdkafka v2.16.0 `CONFIGURATION.md` and `src/rdkafka_cgrp.c`, from `raw.githubusercontent.com`. The line numbers in the report are from those copies.

## Unreachable cases

- The generator cannot detect a candidate that was changed after the run and still hashes to its pin; the pins are of the downloaded bytes.
- The mutation relevance check and the artifact expiry dates are recorded here and in the report from commands run in the session, not recomputed by the generator.
