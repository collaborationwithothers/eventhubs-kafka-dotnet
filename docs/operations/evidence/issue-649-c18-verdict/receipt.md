# C18 verdict receipt (issue 649, pull request 2)

This receipt records the inputs, commands and outputs behind the C18 evidence pack in `results/C18/2026-11-29.json` and `.md`. The proposed verdict is `confirmed`; Hari approves or rejects it. The workload is synthetic.

Plan: `items/649/plan-c18-verdict.md` revision 3 at commit `bf146e6a56aa1cb484da5a8caec701fd187c9859`, approved by [approval 7256816895](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/649#issuecomment-7256816895) under [decision 7255375561](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/649#issuecomment-7255375561) and [decision 7255780033](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/649#issuecomment-7255780033). The extract dispatch is recorded in [control action 7258607404](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/649#issuecomment-7258607404) and [7258927565](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/649#issuecomment-7258927565).

## Inputs (acceptance step 1)

Downloaded on 2026-11-29 into one scratch directory outside the repository with `gh api repos/collaborationwithothers/eventhubs-kafka-dotnet/actions/artifacts/<id>/zip` and `gh api .../actions/jobs/<id>/logs`. Each ZIP's SHA-256 equals the `digest` of its artifact in the artifacts API (checked by script). Each hash below equals the plan's section 4.1 and the generator's constant.

| File | Source | SHA-256 |
|---|---|---|
| `c18-C0-candidate.zip` | artifact 15303795772 | `9775ae41bcb4bb7476db53999400ec6e1452f228b34b08c1095eef2f672ac31d` |
| `c18-C1-candidate.zip` | artifact 15305504614 | `6ba3be45016ebb2e0ac864d1f35edca11e0b880e40895180ea5657c5c83ea89f` |
| `c18-C0-archive.zip` | artifact 15303504765 | `1de85e7c720a47275162d7f18cfb4e0a92ea307bcf8608b39cd75f63f71c5424` |
| `c18-C1-archive.zip` | artifact 15306881303 | `a606592e668f0905af4132a43c86742e7e5039c8fb3a907b71e3fbde3ab3ba45` |
| `c18-C0-pods.zip` | artifact 15303641709 | `bf823e3386b9134b5c67af353e6a1ed6c2b09e79d6a81adf52377e15a1e2fae8` |
| `c18-C1-pods.zip` | artifact 15305409764 | `11e938fdf10df69037355c63a37982adb87feef67159ebba59227323882024fe` |
| `probe.log` | job 141272716754 | `8da7fc71625e91d1e4d84d22b2b259289cdf7f2d2449351a4f004d21e3f38d72` |
| `full-C3.log` | job 141293866451 | `383b6a308c7e5c55d3ace93d48ec19f43a0a75d043085cf93ae147e8c254ecca` |
| `c5-summary.zip` | artifact 15301210690, mutation run 46235885927 | `746bc82280530d0c99b2baff7160d6f2b82b8b45dbb20a183418c5b802e5d5e4` |
| `c18-attribution.zip` | artifact 15319471272, extract run 46281980490, attempt 1 | `7b4013218cd20056cb6bddee9e8080b394536b46b56f240cf53596ccacb69186` |
| its member `c18-attribution-rows.json` | | `d0210bbfbb7db5db0e88234bcdaf7ab35125e80b557a19c760ffd792c87cea26` |
| its member `extract-receipt.json` | | `36c6048f68f611358707958718a1eec01131fb24ee3bbc93e7eeaa5089910924` |

The member hashes of the candidates, archive receipts, manifests and mutation summary are in the generator's `MEMBER_PINS` and the JSON `inputs` list. The extract artifact `c18-attribution-46239450604-46281980490-1` expires 2027-02-27T16:05:01Z (artifacts API `expires_at`); the run's own artifacts expire 2027-02-27T07:45:34Z.

## Commands and outputs

From the repository root, with the inputs directory as `$IN`:

| Step | Command | Output |
|---|---|---|
| 2 | `python3 -I docs/operations/evidence/issue-649-c18-verdict/make_results.py --inputs "$IN"` | exit 0; printed the README row, which is now line 47 |
| 3 | the same with `--check` | `PASS check`, exit 0 |
| 4 | the same with `--self-test` | `PASS real_inputs`, 7 attribution cases and 33 single-change cases, each `PASS`; exit 0 |
| 5 | `python3 -m json.tool results/C18/2026-11-29.json > /dev/null` | exit 0 |
| 7 | `npm run check:docs` | no warning on a changed file; the 5 warnings are in `docs/agents/factory.md`, `items/404`, `items/435` and `items/471`, which this pull request does not change |
| 8 | `LC_ALL=C grep -rnP '[^\x00-\x7F]'` on `results/C18/`, this directory, README line 47 and line 57 of `docs/operations/consumer-workflow.md` | no output |

The recomputed values equal section 4.2 of the plan: H1, H2, H3 and H4 hold, `early_removal` has no finding, `committed_never_processed` is `[6, 0, 0, 0, 0]` under Close and `[20, 10, 10, 10, 20]` under Dispose, and the verdict is `confirmed`.

## Attribution

All 76 never-processed messages (6 under Close, 70 under Dispose) get label `A`; none gets `B` or `neither`. The rows come from the extract artifact, and the generator's G6 check compares its receipt with the pinned archive manifests, object by object. The reset to latest is an inference, labelled so in the report.

## Mutation acceptance (acceptance step 6)

Run [46235885927](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/46235885927), commit `fa38b1caa7d9cd64ff6fdbb9d7f38d39e9ecd465`, `measurement_complete` true, `break_passed` true. On 2026-11-29, with full git history, `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --base fa38b1caa7d9cd64ff6fdbb9d7f38d39e9ecd465 --head 0f16553f64a0a636e0699c58c06b9f7f941dc2d4 --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` printed `{"reasons": [], "status": "not_applicable"}`. The same command with `--head` set to `origin/main` at `48b5de75972a3162b11d32a2ef8e01968d02bd57` printed status `qualified` with no reasons, not `not_applicable`: the qualification file changed on `main` after the plan was written (issue 647 renewed it for the verifier test clock change and issue 650 for the C06 change), so the check no longer short-circuits. Run 46282098992 at `874261c7` is the newest passing run and covers `main`: the same command with `--base 874261c7 --head origin/main` printed `not_applicable`. Newer runs of `verifier-c5-mutation.yml` on `main` than 46235885927, runs 46275346210 and 46282098992, both completed `success`; no later run failed.

The self-test case `verifier_term_early` fails at the verbatim check of the report opening, which comes before the check for verifier terms; because the text before `## In plain words` is checked verbatim, the term check cannot fire on its own and is a second guard.

## Choices left to the implementer

- The receipt margin and process-end margin ranges in the plain-words text cover all ten repeats of both configurations (0.020 to 0.274 s and -0.249 to 0.415 s).
- The classification sentences appear twice: after paragraph 3 of the plain words, as plan section 4.6 says, and in the section on messages marked done, as section 4.6 item 4 says.
- The generator writes README line 47 and line 57 of `docs/operations/consumer-workflow.md` as well as the two results files, as the C01 generator did.
