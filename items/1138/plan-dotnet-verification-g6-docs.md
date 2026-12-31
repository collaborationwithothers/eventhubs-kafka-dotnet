# dotnet-verification-g6-docs contract-grade plan

Revision: v2
Issue: #1138
PR short name: `dotnet-verification-g6-docs`
Base commit (`main`): `93d8f8991c81c23e422a2157a6c55fc4186faaa5`
Size estimate: 1 file changed, 10 to 25 lines changed (estimate, based on five targeted edits in `docs/engineering/dotnet-verification.md`, 2026-12-31).

## 1. Goal and authority

Update `docs/engineering/dotnet-verification.md` so its description of the `.NET verification` job includes gate `G6` and its test step `Test the plan scope gate`, and so every `"Merge autonomy"` citation in that file points to `docs/agents/factory-merge-autonomy.md`. Because PR #1139 (`antigravity/1133-plan-scope-gate`, head `4e895a3a472a79b2f72585599f0314b048d01293`) is still open at the base commit, implementation begins only after PR #1139 merges to `main`.

Quoted binding sections from issue #1138 (`https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1138`, author `haripraghash-bot`, `MEMBER`, updated `2026-12-31T06:01:28Z`):

> ## Outcome
>
> `docs/engineering/dotnet-verification.md` accurately describes gate `G6` and its test step in `.NET verification`, and cites `docs/agents/factory-merge-autonomy.md` for `"Merge autonomy"`.
>
> ## Acceptance criteria
>
> - [ ] `docs/engineering/dotnet-verification.md` lists `G6` (`scripts/plan-scope-gate.py` via `scripts/gate-route.py --gate G6`) between `G5` and `Download verification reports`, and `Test the plan scope gate` in the test step list.
> - [ ] Citations to `"Merge autonomy"` point to `docs/agents/factory-merge-autonomy.md`.
> - [ ] `npm run check:docs` reports zero new warnings on `docs/engineering/dotnet-verification.md`.

Authorities in creation order:

1. Issue #1138 body (`2026-12-31T06:01:28Z`, `haripraghash-bot`, trusted): binding `Outcome` and `Acceptance criteria` above.
2. Label event `ready-for-agent` (`2026-12-31T06:01:18Z`, `haripraghash`, event `41335591798`): item-level approval.
3. Comment `8245910621` (`2026-12-31T06:01:28Z`, `haripraghash`, `https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1138#issuecomment-8245910621`): `Tool: Antigravity`.

No `## Decision` or `## Approval` comments exist on issue #1138. No split exists; this single PR covers the whole issue.

## 2. Scope

Allowed files to change:

- `docs/engineering/dotnet-verification.md`

Paths that must not change:

- Every other file in the repository, including `.github/workflows/dotnet-verification.yml`, `.github/workflows/docs-advisory.yml`, `scripts/`, `docs/agents/`, `docs/engineering/startup-budgets.md`, `results/`, and any `expected.yaml`.

Protected-path classification: `docs/engineering/dotnet-verification.md` is a Hari-only path under `.github/CODEOWNERS` (`/docs/`) and class H2 (`/docs/engineering/`) in `docs/agents/factory-merge-autonomy.md` ("Merge autonomy"). Hari retains merge approval under `AGENTS.md` GOVERNANCE "Merge rule".

## 3. External contracts

This change defines no code API, wire format, or CI gate. It pins the exact identifiers, workflow step names, CLI invocation, and relative documentation links that readers and `scripts/check-docs.mjs` verify in `docs/engineering/dotnet-verification.md`:

- Workflow step name for `G6`: `Check admitted-path plan scope and provenance` (source: PR #1139 commit `4e895a3a472a79b2f72585599f0314b048d01293`, `.github/workflows/dotnet-verification.yml`).
- Gate invocation: `scripts/plan-scope-gate.py check` through `scripts/gate-route.py --gate G6`, placed directly after `Check other tests against main` (`G5`) and directly before `Download verification reports`, with no `scope-gate` `if:` condition (runs on full, docs-only, and reused runs).
- Unit test step name for `G6`: `Test the plan scope gate`, running `scripts/tests/test_plan_scope_gate.py` directly after `Test the wider test gate` and directly before `Test the aggregate checker`.
- `"Merge autonomy"` citation targets from `docs/engineering/dotnet-verification.md`:
  - Plain path citations: `docs/agents/factory-merge-autonomy.md "Merge autonomy"`.
  - Markdown relative link: `[Merge autonomy](../agents/factory-merge-autonomy.md#merge-autonomy)` and `[factory-merge-autonomy.md](../agents/factory-merge-autonomy.md#merge-autonomy)` (heading `## Merge autonomy` verified at `docs/agents/factory-merge-autonomy.md` line 5).
- `npm run check:docs` (`scripts/check-docs.mjs`, `.remarkrc.mjs`, `scripts/docs-rules.mjs`) reports zero warnings on `docs/engineering/dotnet-verification.md`.

## 4. Numbered requirements

R1. **PR #1139 merge prerequisite.** WHEN an implementing session starts work on this plan, THEN it first fetches `origin/main` and verifies that PR #1139 has merged and that `.github/workflows/dotnet-verification.yml` on `origin/main` contains:
- step `Check admitted-path plan scope and provenance` running `python3 -I scripts/gate-route.py --gate G6 -- python3 -I scripts/plan-scope-gate.py check` directly after `Check other tests against main` (`G5`) and directly before `Download verification reports`, with no `scope-gate` `if:` condition;
- step `Test the plan scope gate` running `python3 -I -m unittest discover -s scripts/tests -p test_plan_scope_gate.py -v` directly after `Test the wider test gate` and directly before `Test the aggregate checker`;
- and `docs/agents/factory-merge-autonomy.md` on `origin/main` contains the `G6` row under `## Merge autonomy`.
WHEN PR #1139 is not yet merged on `origin/main`, OR when any of those three merged details differs from PR #1139 commit `4e895a3a472a79b2f72585599f0314b048d01293`, THEN the implementer does not edit files or open a pull request, and instead stops and hands off under `AGENTS.md` GOVERNANCE "Handoffs" with the observed `origin/main` commit SHA and mismatch details.

R2. **Update `"Merge autonomy"` citations.** WHEN editing `docs/engineering/dotnet-verification.md` under `## Hosted CI and completion`, THEN update all three stale `"Merge autonomy"` citations from `factory-implementation.md` to `factory-merge-autonomy.md`:
- paragraph 1 (base line 177): change `docs/agents/factory-implementation.md "Merge autonomy"` to `docs/agents/factory-merge-autonomy.md "Merge autonomy"`;
- `Build-file gate` bullet (base line 185): change `docs/agents/factory-implementation.md "Merge autonomy"` to `docs/agents/factory-merge-autonomy.md "Merge autonomy"`;
- `.NET verification` bullet (base line 187): change `[Merge autonomy](../agents/factory-implementation.md#merge-autonomy)` to `[Merge autonomy](../agents/factory-merge-autonomy.md#merge-autonomy)`.
WHEN any other `"Merge autonomy"` citation to `factory-implementation.md` remains in `docs/engineering/dotnet-verification.md`, THEN verification fails.

R3. **Add `G6` to the docs-only summary.** WHEN editing paragraph 3 of `## Hosted CI and completion` (base line 181), THEN update the `.NET verification` docs-only gate list from `G3, G2, G5` to `G3, G2, G5, G6` while preserving the rest of the paragraph's facts.

R4. **Describe `G6` and `Test the plan scope gate` in the `.NET verification` bullet.** WHEN editing the `.NET verification` bullet of `## Hosted CI and completion` (base line 187), THEN:
- directly after the `G5` sentence and before the sentence stating that the report-download and `scripts/check-dotnet-matrix.py` steps come next, add a sentence stating that directly after `G5`, `.NET verification` runs `scripts/plan-scope-gate.py check` through `scripts/gate-route.py --gate G6` (step `Check admitted-path plan scope and provenance`) to check plan scope and provenance when a pull request touches an admitted gated path (G6 in `[factory-merge-autonomy.md](../agents/factory-merge-autonomy.md#merge-autonomy)`);
- update the scope-gate independence sentence (`Neither step depends on the scope gate, so both also run for a docs-only change.`) so it covers all three steps (`G2`, `G5`, and `G6`) rather than only two;
- after the sentence describing `Test the wider test gate`, add a sentence stating that `Test the plan scope gate` runs the `G6` tests (`scripts/tests/test_plan_scope_gate.py`) after `Test the wider test gate` (and before `Test the aggregate checker`).

R5. **Add `G6` to the merge-group reuse summary.** WHEN editing paragraph 4 of `### Merge-group reuse` (base line 210), THEN update the `.NET verification` reused-run gate list from `G3, G2, G5` to `G3, G2, G5, G6`.

R6. **Documentation hygiene and zero new warnings.** WHEN `npm run test:docs` and `npm run check:docs` run on the edited file, THEN `npm run test:docs` exits 0 and `npm run check:docs` exits 0 with `docs/engineering/dotnet-verification.md: no issues found` (ASCII punctuation only, valid relative links and heading anchors, no undefined `ADR-NNN` or `S<N>` identifiers). WHEN `npm run check:docs` reports any warning on `docs/engineering/dotnet-verification.md`, THEN the implementer fixes it before cold review.

## 5. Invariants and safety rules

- Hard safety rules 1 to 12 of `AGENTS.md` apply unchanged: no Azure access, no workflow edits, no secrets, no unmeasured numbers.
- Scope invariant: `git diff --name-only origin/main...HEAD` equals exactly `docs/engineering/dotnet-verification.md`.
- Truth invariant: `G6` is not described on `main` before PR #1139 merges (enforced by R1).
- Writing standards (`AGENTS.md` "Writing standards"): ASCII punctuation only, no em/en dashes, plain sentences.
- Merge rule (`AGENTS.md` GOVERNANCE "Merge rule"): because `docs/engineering/dotnet-verification.md` is a Hari-only path, the implementer does not merge on its own; after checks and Codex review pass, it may enable auto-merge or hand off to Hari as `docs/agents/antigravity.md` "Merging" allows.

## 6. Test map

| ID | Requirement | Verification check | Input | Literal expected result and boundary | Wrong implementation rejected |
|---|---|---|---|---|---|
| T1 | R1 | Prerequisite check script against `origin/main` | `origin/main:.github/workflows/dotnet-verification.yml` and `origin/main:docs/agents/factory-merge-autonomy.md` | Exit 0 only when `Check admitted-path plan scope and provenance` (`--gate G6` + `scripts/plan-scope-gate.py check`) appears between `Check other tests against main` and `Download verification reports` with no `if:` line, `Test the plan scope gate` appears between `Test the wider test gate` and `Test the aggregate checker`, and `\| G6 ` appears in `docs/agents/factory-merge-autonomy.md`; exit 1 otherwise | Proceeding to edit `docs/engineering/dotnet-verification.md` while PR #1139 is still unmerged on `origin/main` |
| T2 | R2 | Content check on `docs/engineering/dotnet-verification.md` | Edited `docs/engineering/dotnet-verification.md` | `0` matches for `factory-implementation\.md.*merge.autonomy` (case-insensitive); `>= 5` matches for `factory-merge-autonomy\.md` paired with `Merge autonomy` or `#merge-autonomy` (lines 177, 185, and G2, G5, G6 in line 187) | Updating only lines 177 and 185 while leaving `../agents/factory-implementation.md#merge-autonomy` on line 187 |
| T3 | R3, R5 | Content check on docs-only and merge-group reuse paragraphs | Sections `## Hosted CI and completion` and `### Merge-group reuse` of edited `docs/engineering/dotnet-verification.md` | Both paragraphs contain `G3, G2, G5, G6` and `0` occurrences of `G3, G2, G5` not followed by `, G6` remain | Adding `G6` only in `## Hosted CI and completion` (line 181) and forgetting `### Merge-group reuse` (line 210) |
| T4 | R4 | Order and presence check in `.NET verification` bullet | `.NET verification` bullet in edited `docs/engineering/dotnet-verification.md` | Substring offsets satisfy `0 <= offset("--gate G5") < offset("--gate G6") < offset("The steps that download the test reports")`, both `scripts/plan-scope-gate.py` and `Check admitted-path plan scope and provenance` appear in the bullet, `Neither step depends on the scope gate` is absent, and `0 <= offset("Test the wider test gate") < offset("Test the plan scope gate")` | Mentioning `G6` after the download/matrix sentence, omitting `Test the plan scope gate`, or leaving `Neither step depends on the scope gate` unchanged |
| T5 | R6 | `npm ci --ignore-scripts && npm run test:docs && npm run check:docs` | Repository working tree with edited `docs/engineering/dotnet-verification.md` | `test:docs` exits 0; `check:docs` exits 0 and prints `docs/engineering/dotnet-verification.md: no issues found` | Broken relative link target (for example, `factory-merge-autonomy.md#wrong-anchor`) or non-ASCII punctuation in added prose |
| T6 | Scope & startup budget | `git diff --name-only origin/main...HEAD` and `python3 -I scripts/startup-bytes.py check --rev HEAD` | Branch diff and `HEAD` | Diff lists only `docs/engineering/dotnet-verification.md`; `startup-bytes.py` exits 0 with `startup-bytes: PASS 15 cells` | Accidental edit to a second file outside scope |

## 7. Deployment assumptions

None. This PR changes only Markdown documentation and introduces no container, image, chart, infrastructure, or runtime dependency. The upstream prerequisite (PR #1139 merging to `main`) is not assumed; R1 verifies it directly on `origin/main` before implementation starts.

## 8. Acceptance commands

Run from the repository root after `git fetch origin main`:

1. **R1 prerequisite check (must exit 0 before editing):**

```bash
python3 -I - <<'PY'
import subprocess, sys
wf = subprocess.check_output(["git", "show", "origin/main:.github/workflows/dotnet-verification.yml"], text=True)
ma = subprocess.check_output(["git", "show", "origin/main:docs/agents/factory-merge-autonomy.md"], text=True)
i_g5 = wf.find("- name: Check other tests against main")
i_g6 = wf.find("- name: Check admitted-path plan scope and provenance")
i_dl = wf.find("- name: Download verification reports")
i_t5 = wf.find("- name: Test the wider test gate")
i_t6 = wf.find("- name: Test the plan scope gate")
i_agg = wf.find("- name: Test the aggregate checker")
g6_block = wf[i_g6:i_dl] if (0 <= i_g6 < i_dl) else ""
ok = (
    0 <= i_g5 < i_g6 < i_dl
    and "scripts/gate-route.py --gate G6 -- python3 -I scripts/plan-scope-gate.py check" in g6_block
    and "\n        if:" not in g6_block
    and 0 <= i_t5 < i_t6 < i_agg
    and "test_plan_scope_gate.py" in wf[i_t6:i_agg]
    and "| G6 " in ma
)
print("PR1139_PREREQ_OK" if ok else "PR1139_PREREQ_MISSING")
sys.exit(0 if ok else 1)
PY
```

Expected evidence: `PR1139_PREREQ_OK` and exit 0. (On base commit `93d8f8991c81c23e422a2157a6c55fc4186faaa5`, this prints `PR1139_PREREQ_MISSING` and exits 1, confirming PR #1139 is not yet merged.)

2. **T2, T3, T4 content check:**

```bash
python3 -I - <<'PY'
import pathlib, re, sys
text = pathlib.Path("docs/engineering/dotnet-verification.md").read_text(encoding="utf-8")
errors = []
if re.search(r"factory-implementation\.md[^\n]*merge.autonomy", text, re.I):
    errors.append("stale factory-implementation.md Merge autonomy citation remains")
if len(re.findall(r"factory-merge-autonomy\.md(?:#merge-autonomy| \"Merge autonomy\")", text)) < 5:
    errors.append("expected at least 5 factory-merge-autonomy.md Merge autonomy citations")
if text.count("G3, G2, G5, G6") < 2 or re.search(r"G3, G2, G5(?!, G6)\b", text):
    errors.append("docs-only or merge-group reuse list missing G6")
bullet_start = text.find("- `.NET verification`, a required check")
bullet_end = text.find("\n\n", bullet_start)
bullet = text[bullet_start:bullet_end] if bullet_start >= 0 else ""
for token in [
    "scripts/plan-scope-gate.py",
    "scripts/gate-route.py --gate G6",
    "Check admitted-path plan scope and provenance",
    "Test the plan scope gate",
    "scripts/tests/test_plan_scope_gate.py",
]:
    if token not in bullet:
        errors.append(f"missing token in .NET verification bullet: {token}")
if "Neither step depends on the scope gate" in bullet:
    errors.append("stale two-step scope-gate wording remains")
if not (0 <= bullet.find("--gate G5") < bullet.find("--gate G6") < bullet.find("The steps that download the test reports")):
    errors.append("G6 is not positioned between G5 and download/matrix steps")
if not (0 <= bullet.find("Test the wider test gate") < bullet.find("Test the plan scope gate")):
    errors.append("Test the plan scope gate is not positioned after Test the wider test gate")
if errors:
    print("\n".join(errors))
    sys.exit(1)
print("CONTENT_CHECKS_PASS")
PY
```

Expected evidence: `CONTENT_CHECKS_PASS` and exit 0.

3. **T5 documentation checks (Node >=24 on macOS or Linux):**

```bash
npm ci --ignore-scripts && npm run test:docs && npm run check:docs
```

Expected evidence: `test:docs` exits 0; `check:docs` exits 0 and prints `docs/engineering/dotnet-verification.md: no issues found`.

4. **T6 scope and startup-budget checks:**

```bash
git diff --name-only origin/main...HEAD && python3 -I scripts/startup-bytes.py check --rev HEAD
```

Expected evidence: single line `docs/engineering/dotnet-verification.md`, followed by `startup-bytes: PASS 15 cells` and exit 0.

## 9. Plan-check questions (a) to (f)

- **(a) Effort scaling with unknown runtime counts:** None. The change edits one Markdown file (`docs/engineering/dotnet-verification.md`) at five known locations, and every verification command runs over a fixed repository file set.
- **(b) Strictness or breadth vs authority:** Matches issue #1138's `Outcome` and `Acceptance criteria` without dropping qualifiers or broadening scope. R1 enforces the ordering prerequisite on PR #1139 so `main` never documents an unmerged gate; it adds no extra files or behavioural changes.
- **(c) Dependencies neither on `main` nor in the PR:** Gate `G6` (`scripts/plan-scope-gate.py`, `scripts/gate-route.py --gate G6`, workflow steps `Check admitted-path plan scope and provenance` and `Test the plan scope gate`) and the `G6` row in `docs/agents/factory-merge-autonomy.md` are introduced by open PR #1139 (checked against PR #1139 commit `4e895a3a472a79b2f72585599f0314b048d01293`) and are not yet on `main` (`93d8f8991c81c23e422a2157a6c55fc4186faaa5`). R1 gates implementation on PR #1139 merging to `main` first, so no unverified assumption remains.
- **(d) Routes on `main` (`93d8f8991c81c23e422a2157a6c55fc4186faaa5`):**
  1. `Docs skip gate` (`.github/workflows/dotnet-verification.yml` lines 15-46; `scripts/docs-skip-gate.py` lines 136-138): `is_allowlisted_doc("docs/engineering/dotnet-verification.md")` returns `True`, setting `docs_only=true` and skipping `.NET tests`, `Worker image smoke`, `Build-file gate`, and `Terraform verification`.
  2. `Mutation runtime qualification` (`.github/workflows/dotnet-verification.yml` lines 199-245): checks out the repository and runs `G3` (`scripts/mutation-gate-inputs.py` lines 113-117), which inspects only mutation input files and `tests/Parchwell.Verifier.Tests/`; skips tool installation and qualification when `docs_only == 'true'` (lines 222-245); accepts.
  3. `.NET verification` required check (`.github/workflows/dotnet-verification.yml` lines 246-382):
     - `G3` (`scripts/mutation-gate-inputs.py` lines 113-117): inspects only mutation config/qualification/excluded files and `tests/Parchwell.Verifier.Tests/`; accepts a docs-only diff.
     - `G2` (`scripts/check-verifier-tests.py` lines 148-150): `in_scope` matches only `tests/Parchwell.Verifier*/`; accepts.
     - `G5` (`scripts/check-tests.py` lines 67-80): `path_class` returns `None` outside `tests/`; accepts.
     - `G6` (once PR #1139 merges): `docs/engineering/dotnet-verification.md` is class H2 (not admitted `A1` to `A4`) and is listed in this plan's `reading-list` `change` entry; accepts.
     - `Check Azure workflow triggers` (`scripts/azure-trigger-gate.py` lines 285-295): scans only `.github/workflows/`; unaffected and accepts.
     - `Check startup read budgets` (`scripts/startup-bytes.py` lines 273-287; `docs/engineering/startup-budgets.md` lines 1-537): `docs/engineering/dotnet-verification.md` is not listed in any cell's `reads`; accepts.
     - Fast Python unit tests (`.github/workflows/dotnet-verification.yml` lines 310-343, 352-357, 360-361): `scripts/pin-search.py` at `93d8f8991c81c23e422a2157a6c55fc4186faaa5` shows no Python test reads or pins prose in `docs/engineering/dotnet-verification.md`; accepts.
     - `Report docs-only verification skip` (lines 369-373): passes when `scope-gate` succeeds with `docs_only == 'true'`.
  4. `Lifecycle verification` required check (`.github/workflows/dotnet-verification.yml` lines 383-469): `Report docs-only lifecycle skip` (lines 397-401) runs and heavy steps (lines 402-469) skip when `docs_only == 'true'`; accepts.
  5. `Codex review gate` required check (`.github/workflows/dotnet-verification.yml` lines 470-488; `scripts/codex-review-gate.py`): checks Codex review state on the PR head; accepts once Codex review has no unresolved P0/P1/security findings.
  6. `docs-advisory` workflow and acceptance commands (`.github/workflows/docs-advisory.yml` lines 1-23; `package.json` lines 6-8; `scripts/check-docs.mjs` lines 1-50; `.remarkrc.mjs` lines 1-7; `scripts/docs-rules.mjs` lines 1-129): validates Markdown links, heading anchors, ASCII punctuation, and identifiers; accepts when R2 and R6 hold.
- **(e) Inputs of checks the plan defines:** `none` (this plan defines no validator, verifier predicate, schema check, or gate in code, configuration, or rule text).
- **(f) Moved rule text from startup-read files:** `none` (`docs/engineering/dotnet-verification.md` is not listed under `reads` in any cell of `docs/engineering/startup-budgets.md` at `93d8f8991c81c23e422a2157a6c55fc4186faaa5`).

## 10. Sources

- Issue #1138: `https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1138` (body updated `2026-12-31T06:01:28Z`, comment `8245910621`).
- Open PR #1139 (`antigravity/1133-plan-scope-gate`, commit `4e895a3a472a79b2f72585599f0314b048d01293`): `https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/1139`.
- Repository files read at `main` commit `93d8f8991c81c23e422a2157a6c55fc4186faaa5` (listed in `## Reading list` below).
- External Kafka, librdkafka, Confluent.Kafka, or Azure Event Hubs behaviour relied on: none.

## 11. Reading list

```reading-list
base 93d8f8991c81c23e422a2157a6c55fc4186faaa5
change docs/engineering/dotnet-verification.md
section docs/engineering/dotnet-verification.md heading Hosted CI and completion
section docs/engineering/dotnet-verification.md heading Merge-group reuse
section .github/workflows/dotnet-verification.yml lines 15-46
section .github/workflows/dotnet-verification.yml lines 199-488
section .github/workflows/docs-advisory.yml lines 1-23
section .github/CODEOWNERS lines 1-19
section docs/agents/factory-merge-autonomy.md heading Merge autonomy
section docs/agents/factory-implementation.md heading Merge autonomy
section docs/engineering/startup-budgets.md lines 1-20
section package.json lines 1-18
section scripts/docs-skip-gate.py lines 134-139
section scripts/mutation-gate-inputs.py lines 113-118
section scripts/check-verifier-tests.py lines 146-152
section scripts/check-tests.py lines 67-81
section scripts/azure-trigger-gate.py lines 285-296
section scripts/startup-bytes.py lines 273-288
section scripts/check-docs.mjs lines 1-50
section .remarkrc.mjs lines 1-7
section scripts/docs-rules.mjs lines 1-129
section scripts/gate-route.py lines 1-25
section scripts/codex-review-gate.py lines 1-25
section AGENTS.md heading GOVERNANCE (approved by Hari; agents may propose changes in a pull request, which only Hari merges)
section docs/agents/antigravity.md heading Merging
section scripts/pin-search.py lines 1-20
section scripts/check-dotnet-matrix.py lines 1-20
```

## 12. Open questions for Hari

None.

## 13. Stop rule

The implementer stops and hands off under `AGENTS.md` GOVERNANCE "Handoffs" when:

- PR #1139 has not yet merged to `main`, or its merged `.github/workflows/dotnet-verification.yml` / `docs/agents/factory-merge-autonomy.md` differs from R1;
- implementing the change requires altering any external contract, numbered requirement, or file scope outside `docs/engineering/dotnet-verification.md`;
- or `npm run check:docs` or any required check fails in a way that cannot be resolved within `docs/engineering/dotnet-verification.md`.
