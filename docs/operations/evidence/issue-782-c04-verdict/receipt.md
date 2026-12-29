# C04 verdict receipt

This receipt records the acceptance evidence for the C04 verdict pull request (issue 782, plan revision 3 at `3161d12fc14815f0824318834eb6837443fd000d`). The proposed verdict is `confirmed`, recomputed from the two candidates of run 47620005983. Inputs are pinned by SHA-256 in `make_results.py`. All values below were produced on 2026-12-06.

## Inputs (acceptance step 1)

The inputs were downloaded with `gh api repos/collaborationwithothers/eventhubs-kafka-dotnet/actions/artifacts/<id>/zip` and `gh api .../actions/jobs/<id>/logs` into a directory outside the repository. `make_results.py` checks every pin in G1; each ZIP hash also equals the `digest` the artifact API reports (7 of 7 equal).

```
af950b62e62331368308efcefed2e796c230ee1c7978e3676c6348c63a20b04b  c04-C0-candidate.zip
a5fd9b34bc5f0abcb53b9d960da95832c6fbf9db6866772c61635ac5eb4abf9d  c04-C1-candidate.zip
582dde23b519082b4ea91047f1388239778849cdae71371b599e9ab436d87812  c04-C0-archive.zip
82a812dbaaf47ba4a4d19ec00a13b5a9da1a299289a0273ea6c0b62efc035e5f  c04-C1-archive.zip
ced77a25a67fdb2bd2088e9af34f1d1742fdd189d29df8fbfd13e65664cad3c5  c04-C0-pods.zip
299e301fd119284b3bc4391cad026784883872a5453ac4fcb3272bfb18551137  c04-C1-pods.zip
c89b1d52114f4ed0b5c284852ca46196859511844324a4eb82ac422ad7ceab61  c5-summary.zip
01be97f87260b521cbd2eeb06679e6fa5c169d1376abac56528e97ba1085ce1e  probe.log
81c675ecddefbb802b99b5c959f198112307c0348e1dbff999a6c911ae73ae89  full-C3.log
```

Pinned members (SHA-256, checked by G1):

```
7c356c52b423873a1052bc6e1d89052f22ff2035420ccaf6586658dc533534c5  c04-C0-candidate.zip:candidate.json
2858ee4781d5f26660b6e3a02103dc211678da4281d4d51764942b300f20f098  c04-C1-candidate.zip:candidate.json
898cc276d9aa74d09b71421e20b094ee4429f698441589678fff3f786bc2c305  c04-C0-archive.zip:archive-receipt.json
4cea1d104abcbd227680d0dc7b6d20902fcc1edf4ffd74ff6ce662b5a5c164d2  c04-C0-archive.zip:archive-manifest.json
fa4d469235fc228415679964ddedc3f1301bbfb870e868a22365c798fbd93555  c04-C1-archive.zip:archive-receipt.json
776aedc752de948a487574d87bddad90cd6e5b9110094b2e297fd6546d141f52  c04-C1-archive.zip:archive-manifest.json
443588b8c8de9cc07fd73863356dcdb8285c3e70e2aa499ee67bced511569251  c5-summary.zip:summary.json
```

The five C1 `pause.json` members have the hashes of plan section 4.1 (checked by G6 against the manifest too).

## Generator runs (acceptance steps 2 to 5)

- `python3 -I make_results.py --inputs "$IN"`: exit 0; wrote the two results files and printed the README row, which equals the row of plan section 4.7 byte for byte.
- `--check`: exit 0, `PASS check`.
- `--self-test`: `PASS real_inputs` and 51 `PASS <case>` lines: the 50 cases of plan section 7 (names compared by script) and one added case, `diagnosis_run_in_json`, for the JSON half of R9, exit 0.
- `python3 -m json.tool results/C04/2026-12-06.json`: exit 0.

## Mutation acceptance (acceptance step 6)

The runs list of `verifier-c5-mutation.yml` on `main` shows 47582836865 (head `8ecbbe26`, `success`, created 2026-12-05T23:30:58Z) as the newest completed run. `c5_runtime.py check --base 8ecbbe26c0b180d97ed6a1fe54a58bb672a35788 --qualification tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` printed `{"reasons": [], "status": "not_applicable"}` for `--head d6cecec5e7b76fbfb7d982d499d22a9d1f5605e8` and for `--head origin/main`.

## Download list (acceptance step 10)

The script below re-derives the list from the two pinned manifests and compares it with [comment 7456397026](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/782#issuecomment-7456397026). Output: `derived 78 listed 78 bytes 6124055 equal True`. It reads the comment body from a file saved with `gh api`.

```python
import json, re, sys, zipfile
# usage: python3 -I rederive.py INPUT_DIR COMMENT_BODY_FILE
inp, body = sys.argv[1], open(sys.argv[2], encoding="utf-8").read()
PREFIX = "v1/d6cecec5e7b76fbfb7d982d499d22a9d1f5605e8/47620005983/1/c04-47620005983-1/"
LIMIT = {"C0": range(1, 6), "C1": range(1, 5)}
want = {}
for phase in ("C0", "C1"):
    manifest = json.loads(zipfile.ZipFile(f"{inp}/c04-{phase}-archive.zip").read("archive-manifest.json"))
    for o in manifest["objects"]:
        name = o["destination_name"]
        if not name.startswith(PREFIX) or o["repeat"] not in LIMIT[phase] or o["state"] != "verified":
            continue
        short = name[len(PREFIX):]
        if o["kind"] in ("consumer_record", "consumer_registration", "consumer_completion") \
                or (o["kind"] == "verifier_output" and short.endswith("/result.json")):
            want[short] = (o["sha256"], o["bytes"])
sha, size = {}, {}
for line in body.splitlines():
    m = re.match(r"^([0-9a-f]{64})\s+(\S+)$", line)
    if m:
        sha[m.group(2)] = m.group(1)
    m = re.match(r"^(\d+)\s+(C[01]/\S+)$", line)
    if m:
        size[m.group(2)] = int(m.group(1))
got = {n: (sha[n], size[n]) for n in sha if n in size}
print("derived", len(want), "listed", len(got), "bytes", sum(b for _, b in want.values()), "equal", want == got)
```

## Unreachable cases

- H3's verdict effects in `no_loop_any`, `error_outside_loop` and `c1_four_counted` cannot be G3's first difference, because the H2 row precedes the H3 row in the comparison order; those cases assert the recomputed H3 and verdict values directly. `c1_four_counted` changes the status after G2 runs, because G2 would otherwise fail first.
- `cnp_zero`: raising `processed_once` changes the `records_during_c1` row before the finding is compared, so the case asserts the recomputed finding (no finding) directly.
- `candidate_count_moved` skips G3 and G4, which compare the counts first, and shows that G11 reads the candidate and not a copy of the plan's table.
- The verifier-term predicate of G9 (no verifier term before `## In plain words`) cannot fire: G9 first requires that the text before that heading equals the fixed title, summary and verdict line, which hold no such term. `verifier_term_early` therefore fails at the opening comparison.
- G11 check 3 (each count at most the candidate count, and the row sum equal to the pinned total) cannot fail on any input the generator reads: G3 pins the candidate counts to the same values as the pinned totals, and check 1 fails first. Only an edit of the constants reaches it.

## Limits

The partition rows are constants taken from control action 7456994684. This pull request did not read the private archive objects, so G11 shows that the rows agree with the candidate counts and their pinned totals, not that a partition is right. The report says so.

## Wording correction (issue 989)

The sentence about the reset in "In plain words", the paragraph on the cause and one new item in "Sources" follow section 4 of the plan at `755faab8c98cad43f9a1eeec5e2942b77e6cb606`, variant A. No verdict, expected outcome or previously published number changed. Check G9 requires each of the three paragraphs that replaced the one it required before.

Typed numbers added to the report, none guarded by the inputs of this generator:

- 1941, 1925 and 16 skipped messages with no earlier commit, from the issue 977 [analysis](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/977#issuecomment-7968124545) and [plan check](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/977#issuecomment-7966591046), and the [second reading](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/989#issuecomment-8186481638).
- 14, 11 and 13 messages of K03 C1 repeats 1 to 3, from the same analysis.

The second reading used a rebuilt `c04-archive.zip`, accepted by [decision 8186431093](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/989#issuecomment-8186431093).

Run on 2026-12-29 with inputs that matched their pins:

- Before the change, on `main` at `5299ee53`: `--check` printed `PASS check`.
- After the change: `--check` printed `PASS check`, and `--self-test` printed `PASS real_inputs` and 51 `PASS` case lines.
