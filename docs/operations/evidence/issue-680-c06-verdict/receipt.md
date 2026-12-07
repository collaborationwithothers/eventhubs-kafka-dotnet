# C06 verdict receipt (issue 680)

This receipt records the inputs, commands and outputs behind the C06 evidence pack in `results/C06/2026-12-03.json` and `.md`. The proposed verdict is `confirmed`; Hari approves or rejects it. The workload is synthetic.

Plan: `items/680/plan-c06-verdict.md` revision 3 at commit `cba0603b120078ae4b4f40eeafeced8989000057`, approved by [approval 7403629831](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/680#issuecomment-7403629831) under [decision 7402762348](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/680#issuecomment-7402762348) and [decision 7403462258](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/680#issuecomment-7403462258). Decisions [7403555548](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/680#issuecomment-7403555548) and [7403578259](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/680#issuecomment-7403578259), taken in creation order, leave revision 3 unchanged.

## Inputs (acceptance step 1)

Downloaded on 2026-12-04 into one scratch directory outside the repository with `gh api repos/collaborationwithothers/eventhubs-kafka-dotnet/actions/artifacts/<id>/zip` and `gh api .../actions/jobs/<id>/logs`. Each hash below equals the plan's section 4.1 and the generator's constant (`sha256sum`, and the generator's G1 check on every run).

| File | Source | SHA-256 |
|---|---|---|
| `c06-C0-candidate.zip` | artifact 15779791027 | `3f3e142c804d2f9f7813c070b6f28be3d09870e0f416b0b2d901d1872cc3a53c` |
| `c06-C1-candidate.zip` | artifact 15785132085 | `f48902fbb41ffdcb413acae3ed7b0bb12d1e4a552fb9b7c0fc4ddcf19f2d41be` |
| `c06-C0-archive.zip` | artifact 15777759271 | `d7046d38a05b9c75d680d53760a98a335d84847cf46f03f0e854cac68182a9c4` |
| `c06-C1-archive.zip` | artifact 15786842098 | `872e2a65d65a905950f6268efabc45a84f74ce03bc14391d218772f147a31064` |
| `c06-C0-pods.zip` | artifact 15779816011 | `3b2d55a9dc7a5f2dc0eb60c55ce0836c79555657ac3ae0bfdfc02a85682fb8ab` |
| `c06-C1-pods.zip` | artifact 15785391747 | `067918e1e3f118d4e1892483be3c1bf65ae8c5229af51fc3dea43abdd8fa7e87` |
| `probe.log` | job 144591970822 | `46a943e90462fb78f571987ec65c0ef987f37199baad3baa7c6c7961e514cdf7` |
| `full-C3.log` | job 144653711959 | `78027d978234ab051c4e85df3b0783ea940b4c6e31ad5564ac70e6203b146e7f` |
| `c5-summary.zip` | artifact 15767051505, mutation run 47182649063 | `4d3b265a6e19c705a8b093667d7401c943035734b1e694735cf241f1aa8e3335` |

The member hashes are in the generator's `MEMBER_PINS` and the JSON `inputs` list. On 2026-12-04 `gh api repos/collaborationwithothers/eventhubs-kafka-dotnet/actions/artifacts/<id>` returned a `digest` equal to the SHA-256 of each of the seven ZIPs above.

## Commands and outputs

From the repository root, with the inputs directory as `$IN`:

| Step | Command | Output |
|---|---|---|
| 2 | `python3 -I docs/operations/evidence/issue-680-c06-verdict/make_results.py --inputs "$IN"` | exit 0; printed the README row, now line 35 |
| 3 | the same with `--check` | `PASS check`, exit 0 |
| 4 | the same with `--self-test` | `PASS real_inputs`, 48 cases, each `PASS`; exit 0 |
| 5 | `python3 -m json.tool results/C06/2026-12-03.json > /dev/null` | exit 0 |
| 7 | `npm run check:docs` | no warning on a changed file; the 5 warnings are in `docs/agents/factory.md`, `items/404`, `items/435` and `items/471`, which this pull request does not change |
| 8 | `LC_ALL=C grep -rnP '[^\x00-\x7F]'` on `results/C06/`, this directory and README line 35 | no output |

The recomputed values equal section 4.2 of the plan: H1 and H2 hold, `successor_late` has no finding, `committed_never_processed` is `[0, 2, 0, 0, 0]` under C0 and `[0, 0, 0, 0, 0]` under C1, and the verdict is `confirmed`. G11 reproduced the section 4.3.2 table, line numbers included. G12 held for the four constants.

## Partitions concerned

Partition 12, offsets 15 and 16, C0 repeat 2, from the rows Hari extracted by hand (decision 7402762348 point 1). This session did not read the four archive objects and cannot; G12 checks their manifest entries and their agreement with the candidates. The write times of offsets 15 and 16 are not shown: the producer ledger was not extracted.

## Mutation acceptance (acceptance step 6)

Run [47182649063](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/47182649063), commit `e59c6641598022e9530733a679f4a6cc8c275a91`, `measurement_complete` true, `break_passed` true. On 2026-12-04 `python3 tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py check --base e59c6641598022e9530733a679f4a6cc8c275a91 --head <head> --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` printed `{"reasons": [], "status": "not_applicable"}` for `--head e59c6641598022e9530733a679f4a6cc8c275a91` and for `--head origin/main` (equal to the run head when read). Run 47182649063 is the newest completed `verifier-c5-mutation.yml` run on `main`; the runs list shows it `success`. Pull requests 672, 673 and 674 are merged.

## Cases the self-test cannot reach

- `successor_late` can never be G3's first difference: a C1 value at or above 117000000 already changes H1's row, which G3 compares first (`h1_at_bound`).
- R10's second clause (a non-empty `P0` for every repeat with `committed_never_processed >= 1`) is unreachable as a first failure on these inputs, because the pinned table gives C0 repeat 2 a non-empty `P0` and G11 compares the table first.
- G12 check 2's count and check 6's membership can be reached as first failures only through the constants, because G3 and G11 compare the candidate counts and `P0` first.
- `verifier_term_early` fails at the verbatim check of the report opening, which comes before the check for verifier terms. Once the opening equals the title and summary constants, no change to rendered output can reach the term check, so it is a second guard that the self-test cannot reach on its own.
- G6 is unused, so the numbers match the C18 generator's.

## Choices left to the implementer

- The `partition_evidence.entries` in the JSON are grouped by configuration (`C0`, `C1`), each a list of `{repeat, partitions, lines}`, with `member` naming `successor` or `witness`.
- The report's public-log table has a fifth column naming the log members that contributed lines.
- The generator reads the library `PyYAML` as the C18 generator does.
- `OFFSETFETCH` call lines in `src/rdkafka_assignment.c` are 224 to 229 (check 7403610280 P2); the report cites only lines 215 to 220.
