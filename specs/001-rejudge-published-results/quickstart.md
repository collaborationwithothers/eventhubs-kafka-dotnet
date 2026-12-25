# Quickstart: prove the feature works

Formats and exit codes are in [contracts/](./contracts/). Steps 1 to 3 need no Azure access.

## 1. Keep script and list

```bash
python3 -m unittest discover -s infra/scripts/tests -p 'test_rejudge_*.py'
```

```bash
python3 -m unittest discover -s infra/scripts/tests -p 'test_published_runs.py'
```

Expected: a wrong fingerprint, a missing file and each kind of secret are reported by file name, and no test output holds the planted secret.

## 2. Offline command on synthetic evidence

```bash
dotnet test tests/Parchwell.Verifier.Tests --filter FullyQualifiedName~Rejudge
```

Expected:

- Evidence of a C03 repeat with a message list is judged live against the fake Kafka and then offline. The two `candidate.json` files differ only in `timings` and in the hashes of files the judge writes.
- The same evidence without the list gives the same consumer counts, labelled `rebuilt from the producer's list`.
- With one position more than the confirmed sends, the counts are carried over.
- C14 C0 with one zombie message and one never-processed message gives 1 and 1.
- A changed byte in one input gives exit code 4 and the file name, also when `kept-manifest.json` was changed to match.
- With a store whose uploads block, the live judgement is the same as with a fast store.
- The settings of each covered kind pass the real validators with the fixed placeholders.
- `A01` gives exit code 2.

## 3. Terraform

```bash
./scripts/mac-checks.sh --group terraform
```

Expected: the container map has two private containers, and the deletion rule still has the one prefix `run-evidence/`.

## 4. After Hari applies the container

Run the smoke workflow once. Expected: every check passes, and at least 5 GB is free. Then, after PR 2, run the keep workflow. A run that reaches its time limit is started again and continues. Expected in the end: 22 phases `kept`. C04 is `kept` with its recorded gaps.

## 5. Reproduce the 11 old results

Run the re-judge workflow with `all-old`. Expected: 11 reports. Each rechecked or rebuilt value equals the published one, or Hari gets the difference with its explanation. `git status` in the job shows no change under `results/`.

## 6. First covered run after PR 3

Check the archive receipt: message list, settings and live readings are present for all 10 repeats. `git diff <run commit> <main commit> -- src scenarios` shows whether the judge changed since the run. If it did not, every value must be `rechecked` and equal (SC-003). If it did, run the command from a checkout of the run's commit on a machine that Hari chooses, or explain each difference.
