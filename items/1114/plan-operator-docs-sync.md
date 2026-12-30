# Contract-grade plan: operator-docs-sync (issue #1114)

This plan updates two unprotected operator pages under `docs/operations/` so they match the current workflow, scripts, verifier and tests on `main`. It makes one pull request named `operator-docs-sync` and touches no code, workflow, test, scenario, results or protected path.

## Goal and authority

- **PR name:** `operator-docs-sync` (single pull request; no split needed because both edits are small prose corrections within one documentation sync).
- **Base commit:** `19b886cdf2e0139c4c0b4cd25f94374d7cd7bbce` (`origin/main`).
- **Issue:** #1114 (`docs/operations/c09-commit-smoke.md` and `docs/operations/consumer-workflow.md` stale text).
- **Size estimate (AGENTS.md hard safety rule 11):** estimate dated 2026-12-30; basis: 2 Markdown files (`docs/operations/c09-commit-smoke.md` and `docs/operations/consumer-workflow.md`), 6 lines edited across the two files (~12 lines in unified diff). Size is reported, not enforced.

### Quoted issue authority

Outcome:
> Both operator pages state the current behaviour of the workflow and its tests.

Acceptance criteria:
> - `docs/operations/c09-commit-smoke.md` says which workflow may set the variable, as the test checks it.
> - The three stale sentences in `docs/operations/consumer-workflow.md` agree with `scenario.yml` and `consumer_repeat.py`.

### Authorities in creation order

1. Issue #1114 body (`updated_at` `2026-12-30T06:11:36Z`, author `haripraghash-bot`, `MEMBER`, trusted; `ready-for-agent` label applied `2026-12-30T06:11:28Z` by `haripraghash`).
2. Issue #1114 comment `8211965181` (`2026-12-30T06:11:36Z`, author `haripraghash`, `Tool: Antigravity`, implementing-tool assignment).
- No `## Decision`, `## Approval`, or `## Control action` comments exist (`python3 scripts/decision-log.py --issue 1114` read 0 decision/approval comments). No parent items exist.

## Scope

### Files allowed to change

- `docs/operations/c09-commit-smoke.md`
- `docs/operations/consumer-workflow.md`

### Paths that must not change

Every other path in the repository, including `.github/workflows/scenario.yml`, `infra/scripts/phase/consumer_repeat.py`, `infra/scripts/phase/phase.py`, `infra/scripts/tests/test_log_format_variable.py`, `docs/operations/terraform.md`, `src/`, `tests/`, `scenarios/`, `results/`, `docs/engineering/startup-budgets.md`, and every Hari-only protected path listed in `.github/CODEOWNERS`.

## External contracts

None. Both files are unprotected operator documentation under `/docs/operations/` (`.github/CODEOWNERS` lines 5-6). Preserve all existing Markdown headings (`## Workflow`, `## Route`, `## Storage write check`, `## Order of one repeat`, `## Not yet in place`) so inbound links stay valid, including `consumer-workflow.md#storage-write-check` in `docs/operations/chart-contract.md` line 182 and `c09-commit-smoke.md` in `docs/operations/rehearsal.md` line 223.

## Requirements

### R1: Log-format variable check description in `docs/operations/c09-commit-smoke.md`

- WHEN a reader reads `docs/operations/c09-commit-smoke.md` under `## Workflow` (line 65) regarding what `infra/scripts/tests/test_log_format_variable.py` checks for `TF_VAR_eventhubs_legacy_log_format_enabled`,
- THEN the sentence MUST state that `infra/scripts/tests/test_log_format_variable.py` checks that only `.github/workflows/scenario.yml` names the variable, once, in job `probe`, set to `true` for scenario `H02` and `false` otherwise (`infra/scripts/tests/test_log_format_variable.py` lines 13-36, 40-43; `.github/workflows/scenario.yml` line 96; matching `docs/operations/terraform.md` line 33), and MUST NOT state that no workflow sets it.
- Failure path: leaving `"no workflow sets it"`, or omitting `scenario.yml`, job `probe`, or scenario `H02` (or omitting that it is named once / `true` for `H02` and `false` otherwise), fails R1.

### R2: Artifact name prefixes in `docs/operations/consumer-workflow.md`

- WHEN a reader reads the artifact-naming sentence under `## Route` (line 5) in `docs/operations/consumer-workflow.md`,
- THEN it MUST list all 14 consumer scenario prefixes used in `.github/workflows/scenario.yml` job `probe` (`c03`, `c10`, `c01`, `c18`, `c06`, `c04`, `c02`, `c07`, `c14`, `k02`, `k03`, `k04`, `c09`, `h02`) for `C0` (`c03-C0-candidate-<run_id>-<run_attempt>`, `c03-C0-pods-<run_id>-<run_attempt>`, and `c03-C0-archive-<run_id>-<run_attempt>` as the example, and likewise for the other 13 prefixes), and state that `C1` uses the same naming for all of them except `h02`, which has `C0` only (`.github/workflows/scenario.yml` lines 244, 254, 271, 740, 750, 767).
- Failure path: omitting any of the 14 prefixes or implying `h02` has `C1` artifacts fails R2.

### R3: Phase budget summaries in `docs/operations/consumer-workflow.md`

- WHEN a reader reads the phase-budget summary sentences in `docs/operations/consumer-workflow.md` (`## Storage write check` line 14, `## Order of one repeat` line 69, and the closing sentence of the `C06 budget` bullet on line 77),
- THEN all three sentences MUST agree with `budget(scenario, phase)` in `infra/scripts/phase/consumer_repeat.py` (lines 73-74, 300-349):
  - Default phase budget 7200 s and repeat reserve 5100 s: `C01`, `C02`, `C03`, `C04` phase `C1`, `C10`, `C18`, and `K02`.
  - Own phase budgets (detailed in the per-scenario bullets on lines 71-79): `K03` (7500 s and 5100 s), `K04` (7800 s and 5400 s), `C09` (9100 s and 5100 s), `C06` (9400 s and 6600 s), `H02` (9500 s and 5100 s, phase `C0` only), `C07` (11800 s and 6600 s), `C14` (11800 s and 6600 s), and `C04` phase `C0` (12000 s and 9200 s).
- Exact edits required across the three lines:
  - Line 14: keep `7200 s and 5100 s` as the default and replace the stale parenthetical `(7200 s and 5100 s; C06: 9400 s and 6600 s; C04 phase C0: 12000 s and 9200 s)` with wording that points to the default and the per-scenario budgets listed under "Order of one repeat" below.
  - Line 69: state that a repeat starts only while at least 5100 s remain of a 7200 s consumer phase budget by default, for `C01`, `C02`, `C03`, `C04` phase `C1`, `C10`, `C18` and `K02`, and that `K03`, `K04`, `C09`, `C06`, `H02`, `C07`, `C14` and `C04` phase `C0` use their own budgets listed below (replacing `(C06: 6600 s of a 9400 s budget, and C04 phase C0: 9200 s of a 12000 s budget, below)`).
  - Line 77: update the closing sentence `C01, C03, C10 and C18 keep 7200 s and 5100 s.` to `C01, C02, C03, C04 phase C1, C10, C18 and K02 keep 7200 s and 5100 s.`
- Failure path: leaving any of the three sentences claiming only `C06` and `C04` phase `C0` have non-default budgets, or claiming only `C01`, `C03`, `C10` and `C18` keep 7200 s and 5100 s, fails R3.

### R4: Judge and verifier scenario acceptance in `docs/operations/consumer-workflow.md`

- WHEN a reader reads `## Not yet in place` (line 115) in `docs/operations/consumer-workflow.md`,
- THEN the two stale sentences (`The \`judge\` step accepts C01, C03 and C10 since the consumer phase judge merged.` and `The \`judge\` step and the verifier accept C01, C03, C04, C06, C10 and C18; C02 joins them with pull request 4 of the C02 split, and C09 with the third pull request of the C09 run plan.`) MUST be replaced by a single sentence stating that the `judge` step and the verifier accept `C01`, `C02`, `C03`, `C04`, `C06`, `C07`, `C09`, `C10`, `C14`, `C18`, `H02`, `K02`, `K03` and `K04`, matching `ConsumerPlanValidation.IsConsumerScenario` (`src/Parchwell.Verifier/Common/Consumer/ConsumerVerificationPlan.cs` line 93), `VerifierHostOptionsValidator` (`src/Parchwell.Verifier/VerifierHostOptionsValidator.cs` lines 57, 59, 418), `JudgeHandler` (`src/Parchwell.Verifier/Judge/JudgeHandler.cs` line 47), and `infra/scripts/phase/phase.py` (lines 46, 992). Keep the remaining sentences in line 115 (about the evidence archive and `configured_self_kill`) unchanged.
- Failure path: retaining either stale sentence, retaining `"C02 joins them"` or `"C09 with the third pull request"`, or omitting any of the 14 consumer scenario IDs fails R4.

### R5: Writing standards and Markdown hygiene

- WHEN both edited files are checked,
- THEN both files MUST contain ASCII characters only (no em/en dashes), pass `git diff --check`, preserve all existing Markdown headings, pass `python3 -I scripts/startup-bytes.py check --rev HEAD`, and introduce zero new findings in `docs-advisory` (`npm run check:docs`).
- Failure path: any non-ASCII character, whitespace error, renamed/deleted heading, or new `check:docs` finding fails R5.

## Invariants and safety rules

- No code, workflow, test, scenario, `results/`, `expected.yaml`, or Hari-only protected path is modified.
- No unmeasured numbers are stated; every budget number cited comes directly from `infra/scripts/phase/consumer_repeat.py` lines 73-74 and 300-349.
- Neither edited file is listed under `reads` in `docs/engineering/startup-budgets.md`, so startup read budgets remain unchanged.
- External behaviour rule: no Kafka, librdkafka, Confluent.Kafka, or Azure Event Hubs runtime behaviour is relied upon or changed.
- Existing tests rule: no check or test is added or tightened, so the standing fixture rule is not triggered.

## Test map

| ID | Requirement | Check / Test | Inputs and literal expected values | Wrong implementation rejected |
|---|---|---|---|---|
| T1 | R1 | `python3 -m unittest discover -s infra/scripts/tests -p test_log_format_variable.py -v` and Python text assertion on `docs/operations/c09-commit-smoke.md` `## Workflow` | Test suite runs 4 tests (`OK`). Line 65 section contains `` `.github/workflows/scenario.yml` ``, `` `probe` ``, `H02`, `once`, `true`, `false`, and does not contain `"no workflow sets it"`. | Leaving `"no workflow sets it"`, or omitting `.github/workflows/scenario.yml`, `probe`, `H02`, or the `true`/`false` condition. |
| T2 | R2 | Python text assertion on `docs/operations/consumer-workflow.md` `## Route` | The artifact-naming sentence contains the `c03` `C0` examples (`` `c03-C0-candidate-<run_id>-<run_attempt>` ``, `` `c03-C0-pods-<run_id>-<run_attempt>` ``, `` `c03-C0-archive-<run_id>-<run_attempt>` ``), all other 13 backticked prefixes (`` `c10` ``, `` `c01` ``, `` `c18` ``, `` `c06` ``, `` `c04` ``, `` `c02` ``, `` `c07` ``, `` `c14` ``, `` `k02` ``, `` `k03` ``, `` `k04` ``, `` `c09` ``, `` `h02` ``), and states `C1` applies to all except `h02` (`C0` only). | Omitting any prefix (e.g. `c02`, `c07`, `c14`, `k02`, `k03`, `k04`, `h02`) or claiming `h02` has `C1` artifacts. |
| T3 | R3 | Python text assertion on `docs/operations/consumer-workflow.md` lines 14, 69, and 77 compared against `consumer_repeat.budget()` | Absent: `"C06: 9400 s and 6600 s; C04 phase C0: 12000 s and 9200 s)"`, `"(C06: 6600 s of a 9400 s budget, and C04 phase C0: 9200 s of a 12000 s budget, below)"`, `"C01, C03, C10 and C18 keep 7200 s and 5100 s."`. Present on lines 69 and 77: all 7 default-budget entries (`C01`, `C02`, `C03`, `C04` phase `C1`, `C10`, `C18`, `K02`). Present on line 69: all 8 custom-budget entries (`K03`, `K04`, `C09`, `C06`, `H02`, `C07`, `C14`, `C04` phase `C0`). Line 14 points to default 7200 s / 5100 s and per-scenario budgets under "Order of one repeat". | Updating only line 69 while leaving lines 14 or 77 contradicting it, or dropping `K02`/`C02`/`C04` phase `C1` from defaults or any of the 8 custom entries. |
| T4 | R4 | Python text assertion on `docs/operations/consumer-workflow.md` `## Not yet in place` | Absent: `"accepts C01, C03 and C10"`, `"C02 joins them"`, `"C09 with the third pull request"`. Present: single judge-and-verifier acceptance sentence naming all 14 scenario IDs (`C01`, `C02`, `C03`, `C04`, `C06`, `C07`, `C09`, `C10`, `C14`, `C18`, `H02`, `K02`, `K03`, `K04`). Archive and `configured_self_kill` sentences preserved. | Keeping either stale sentence, future-tense wording, or omitting any of the 14 scenarios. |
| T5 | R5 | ASCII check, `git diff --check`, `python3 -I scripts/startup-bytes.py check --rev HEAD`, and PR `docs-advisory` (`npm run test:docs` and `npm run check:docs`) | Zero non-ASCII bytes in both edited files; `git diff --check` exit 0; `startup-bytes: PASS 15 cells`; `docs-advisory` exit 0 with zero new findings on either edited file. (Note: local `node_modules` is absent in this Mac worktree, so `npm run test:docs` and `npm run check:docs` run in PR CI `docs-advisory.yml`.) | Introducing an em/en dash, trailing whitespace, broken heading anchor, or a new Markdown lint finding. |

## Deployment assumptions

None. This PR changes only operator Markdown pages and deploys nothing.

## Plan-check questions

- **(a) Unknown-size scaling steps:** none. The change edits 2 fixed files and 6 fixed lines.
- **(b) Stricter or broader than authority:** none. Issue #1114 asks for `docs/operations/c09-commit-smoke.md` to match `test_log_format_variable.py` and for the three stale sentences in `docs/operations/consumer-workflow.md` to agree with `scenario.yml` and `consumer_repeat.py`. R3 also updates the two duplicate stale budget summary sentences on lines 14 and 77 so `consumer-workflow.md` does not contradict itself after line 69 is updated; that stays strictly inside the same file and directly supports the Outcome (`Both operator pages state the current behaviour of the workflow and its tests.`).
- **(c) Dependencies outside `main` or the PR:** none. Every referenced workflow, script, verifier file and doc exists on `main` at `19b886cdf2e0139c4c0b4cd25f94374d7cd7bbce`.
- **(d) Routes the plan depends on:**
  1. `.github/workflows/dotnet-verification.yml` (lines 15-45, 246-379, 381-467, 468-486, 487-495) and `scripts/docs-skip-gate.py` (lines 135-138): both changed paths match `is_allowlisted_doc` (`docs/*.md` and not `docs/operations/workflows/`), so `docs_only=true` skips heavy .NET, lifecycle and Terraform jobs and runs lightweight gates including `scripts/startup-bytes.py check --rev HEAD` (verified passing on base) and `codex-review-gate`.
  2. `.github/workflows/docs-advisory.yml` (lines 1-23) and `scripts/check-docs.mjs` (lines 1-50): runs `npm run test:docs` and `npm run check:docs` on `pull_request` events; R5 requires zero new findings.
  3. `.github/CODEOWNERS` (lines 5-6): `/docs/operations/` has no owner, so neither edited file is a Hari-only protected path.
- **(e) Inputs of checks the plan defines:** `none` (the plan defines no validator, verifier predicate, shape/schema check, or gate in code, configuration or rule text).
- **(f) Rule text moved out of a startup-read file:** `none` (neither `docs/operations/c09-commit-smoke.md` nor `docs/operations/consumer-workflow.md` appears under `reads` in `docs/engineering/startup-budgets.md`).

## Acceptance commands

Run from the repository root after implementing the edits:

1. `python3 -m unittest discover -s infra/scripts/tests -p test_log_format_variable.py -v`
   - Expected: `Ran 4 tests` and `OK`. (Ran on base: passed, 4 tests OK.)
2. `python3 -I scripts/startup-bytes.py check --rev HEAD`
   - Expected: `startup-bytes: PASS 15 cells`. (Ran on base: passed.)
3. `python3 infra/scripts/phase/consumer_repeat.py`
   - Expected: prints worst-case sums matching the doc (`C01 worst_case_seconds=5042`, `C18 worst_case_seconds=5097`, `C06 worst_case_seconds=6541`, `C04 worst_case_seconds=9151`, `C02 worst_case_seconds=5097`, `C07 worst_case_seconds=5668`, `K02 worst_case_seconds=5042`, `K03 worst_case_seconds=5042`, `K04 worst_case_seconds=5372`, `C09 worst_case_seconds=5097`, `H02 worst_case_seconds=5042`, `C14 C0 worst_case_seconds=5673`, `C14 C1 worst_case_seconds=5643`, `C04 C1 worst_case_seconds=5042`). (Ran on base: passed.)
4. `git diff --check` and ASCII check:
   `python3 -c 'import pathlib; bad=[p for p in ("docs/operations/c09-commit-smoke.md","docs/operations/consumer-workflow.md") if any(b>127 for b in pathlib.Path(p).read_bytes())]; assert not bad, bad; print("ascii: OK")'`
   - Expected: empty output from `git diff --check` (exit 0) and `ascii: OK`.
5. Content verification script for T1-T4 checking all required and forbidden strings directly against `consumer_repeat.budget()` and the 14 consumer scenario IDs.
   - Expected: exit 0 with `T1-T4: OK`.
6. PR CI checks on the opened pull request: `.NET verification` (`docs_only=true`, `startup-bytes.py`, `codex-review-gate`) and `docs-advisory` (`npm run test:docs` and `npm run check:docs`, because local `node_modules` is not installed in this Mac worktree).
   - Expected: all green, with zero new findings on either edited file.

## Sources

All sources read on `main` at commit `19b886cdf2e0139c4c0b4cd25f94374d7cd7bbce`:

- `docs/operations/c09-commit-smoke.md` (`## Workflow`, line 65)
- `docs/operations/consumer-workflow.md` (`## Route` line 5, `## Storage write check` line 14, `## Order of one repeat` lines 69 and 77, `## Not yet in place` line 115)
- `infra/scripts/tests/test_log_format_variable.py` (lines 13-43, 67-71)
- `.github/workflows/scenario.yml` (lines 96, 244, 254, 271, 740, 750, 767)
- `docs/operations/terraform.md` (line 33)
- `infra/scripts/phase/consumer_repeat.py` (lines 73-74, 300-349)
- `src/Parchwell.Verifier/Common/Consumer/ConsumerVerificationPlan.cs` (line 93)
- `src/Parchwell.Verifier/VerifierHostOptionsValidator.cs` (lines 57-59, 418)
- `src/Parchwell.Verifier/Judge/JudgeHandler.cs` (line 47)
- `infra/scripts/phase/phase.py` (lines 46, 992)
- `docs/operations/chart-contract.md` (line 182)
- `docs/operations/rehearsal.md` (line 223)
- `.github/workflows/dotnet-verification.yml` (lines 15-45, 246-379, 381-467, 468-486, 487-495)
- `scripts/docs-skip-gate.py` (lines 135-138)
- `.github/workflows/docs-advisory.yml` (lines 1-23)
- `scripts/check-docs.mjs` (lines 1-50)
- `.github/CODEOWNERS` (lines 5-6)
- `docs/engineering/startup-budgets.md` (lines 1-10)

## Reading list

```reading-list
base 19b886cdf2e0139c4c0b4cd25f94374d7cd7bbce
change docs/operations/c09-commit-smoke.md
change docs/operations/consumer-workflow.md
section docs/operations/c09-commit-smoke.md heading Workflow
section docs/operations/consumer-workflow.md heading Route
section docs/operations/consumer-workflow.md heading Storage write check
section docs/operations/consumer-workflow.md heading Order of one repeat
section docs/operations/consumer-workflow.md heading Not yet in place
section infra/scripts/tests/test_log_format_variable.py lines 13-43
section infra/scripts/tests/test_log_format_variable.py lines 67-71
section .github/workflows/scenario.yml lines 96-96
section .github/workflows/scenario.yml lines 244-271
section .github/workflows/scenario.yml lines 740-767
section docs/operations/terraform.md line 33
section infra/scripts/phase/consumer_repeat.py lines 73-74
section infra/scripts/phase/consumer_repeat.py lines 300-349
section src/Parchwell.Verifier/Common/Consumer/ConsumerVerificationPlan.cs lines 93-93
section src/Parchwell.Verifier/VerifierHostOptionsValidator.cs lines 57-59
section src/Parchwell.Verifier/VerifierHostOptionsValidator.cs lines 418-418
section src/Parchwell.Verifier/Judge/JudgeHandler.cs lines 47-47
section infra/scripts/phase/phase.py lines 46-46
section infra/scripts/phase/phase.py line 992
section docs/operations/chart-contract.md line 182
section docs/operations/rehearsal.md line 223
section .github/workflows/dotnet-verification.yml lines 15-45
section .github/workflows/dotnet-verification.yml lines 246-379
section .github/workflows/dotnet-verification.yml lines 381-467
section .github/workflows/dotnet-verification.yml lines 468-486
section .github/workflows/dotnet-verification.yml lines 487-495
section scripts/docs-skip-gate.py lines 135-138
section .github/workflows/docs-advisory.yml lines 1-23
section scripts/check-docs.mjs lines 1-50
section .github/CODEOWNERS lines 5-6
section docs/engineering/startup-budgets.md lines 1-10
section AGENTS.md heading GOVERNANCE (approved by Hari; agents may propose changes in a pull request, which only Hari merges)
section scripts/decision-log.py lines 1-10
section scripts/startup-bytes.py lines 1-10
```

## Open questions for Hari

None.

## Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement, or the scope.
