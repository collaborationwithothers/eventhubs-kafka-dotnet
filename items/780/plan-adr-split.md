# ADR split contract-grade plan

Revision: R2
Issue: #780
Base commit: `2607b9770286927987fbbddf5085a87ea68b0888` (`main`, read 2026-12-06)
Pull requests: one, "ADR split"

This plan moves each of the 23 decision records (ADRs) in docs/blueprint.md section 4 into its own file, `docs/adr/ADR-<NNN>.md`, with its text unchanged. Section 4 becomes an index that keeps every ADR heading, so every existing link to an ADR heading still resolves. Every rule and document that cites an ADR by its place in the blueprint is repointed to the ADR file, except files agents must not edit and five lines kept on purpose, and a fixed search proves it.

## Changes in R2

From plan check 7455395434 (R1):

- Finding 1: `src/Parchwell.Kafka/Configuration/KafkaBaseline.cs` is no longer changed; its line is kept as K5. Section 2 forbids changing any verifier mutation shared input; D1 names the mutation runtime step; T11 added. Design-changing: scope.
- Finding 2: G9 no longer narrows any rubric row; every row reads every ADR in `docs/adr/`, and the "names an ADR" row is dropped as no longer needed. Section 1 records why. Design-changing: a gate.
- Finding 3: sections 8 and 10 now consider the `claude-cloud` adapter. Q1 is answered by Hari's decision 7455409367 ("accept"), so the assumption moves to section 8 with that link and "Open questions for Hari" states `None`.
- Finding 4 (`apply in revision`): the count in section 6 is corrected to the check's literal text.
- P2s: T3's first regex now requires the warning under the ADR-001 file before the ADR-002 file; R1 renames a link whose text is "the blueprint"; R3 covers words between the ID and "in"; D2 cites lines 233 to 286.

## 1. Goal and authority

Goal: make each ADR a separate file so a rule can name only the ADRs that apply, and the factory can reuse decision records in other repositories, with nothing left that points a session at the blueprint for its ADRs.

Authority, in creation order:

1. Issue #780 body (`updated_at` 2026-12-06T09:22:09Z), scope items 1 to 6 and "Measurement". It is the specification.
2. #687 [decision 7455055534](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/687#issuecomment-7455055534), which the issue body opens under and links. Its points 1 and 2 match scope items 1, 3 and 4. Point 3 (order) does not change this plan.
3. #780 comment 7455061559 (`## Control action`) records that the control session started this planning session. It is not a decision.
4. #780 [decision 7455409367](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/780#issuecomment-7455409367) (2026-12-06T09:50:23Z): Hari accepts the measurement risk of R1's Q1.

Decision 7455409367 is the only `## Decision` or `## Approval` comment on #780 (refresh 2026-12-06, 5 comments). #780 is not a child issue under docs/agents/factory.md "Item lifecycle" step 3: its body has no `Parent items:` line. #687 decisions other than 7455055534 are not adopted on #780 and do not bind this plan.

Readings of the issue that this plan takes, each stated so the plan check can test it:

- "Cites an ADR by its blueprint location" means a citation that names docs/blueprint.md, the blueprint, a blueprint anchor or blueprint section 4 as the place to read an ADR. A bare `ADR-<NNN>` with no blueprint location is not such a citation and is not changed: it resolves through the index (requirement R3) and the documentation check (route D3). 183 tracked files name an `ADR-` and three digits on the base commit (`git grep -l -E 'ADR-0[0-9]{2}' | wc -l`); rewriting them all is outside scope item 4.
- A citation pinned to a commit (`blob/<40-hex SHA>/docs/blueprint.md`, or a comment that says "at the cited commit") resolves at that commit and is not changed.
- A receipt under `docs/operations/` records what happened in a past session. Its lines describe that session; they do not tell a session what to read. The two receipt lines the search finds are kept (K1, K2 in section 6).
- "Where a rule can name the specific ADRs that apply, it names them": no rule in scope can do so with a shown, reproducible basis. The R1 revision proposed per-row ADR lists for the `repo-review` rubric; plan check 7455395434, finding 2, showed rows that left out ADRs that apply to them (for example ADR-003 for `charts/parchwell/templates/serviceaccounts.yaml` line 13). A narrower list changes what the cold review checks, so this plan keeps every rubric row reading every ADR, now from `docs/adr/` (G9). Narrowing needs its own selection method and Hari's decision; it is not deferred work of this plan, because nothing here depends on it.

## 2. Scope

### Files allowed to change

New files:

- `docs/adr/ADR-001.md` to `docs/adr/ADR-023.md`, 23 files, one per ADR.

Changed files:

- `docs/blueprint.md` (section 4 only)
- `AGENTS.md`
- `CONTEXT.md`
- `README.md`
- `.agents/skills/repo-review/SKILL.md`
- `docs/agents/factory.md`
- `docs/agents/factory-implementation.md`
- `docs/agents/pull-requests.md`
- `docs/engineering/documentation-checks.md`
- `docs/engineering/dotnet.md`
- `docs/engineering/terraform.md`
- `docs/traces/C11.md`
- `scripts/tests/docs-check.test.mjs` (one added test)
- these 22 files under `docs/operations/`: `a01-runner.md`, `a01-workflow.md`, `b10-abrupt-contract.md`, `b10-workflow.md`, `c06-static-smoke.md`, `c18-stop-smoke.md`, `idle-connection-capture-counter-contract.md`, `idle-connection-capture-design.md`, `idle-connection-capture-flow-label-contract.md`, `idle-observation-contract.md`, `kafka-authentication.md`, `kafka-baseline.md`, `kafka-configuration-explained.md`, `lifecycle.md`, `loadgen-contract.md`, `phantom-spike/README.md`, `probe-v2-smoke-contract.md`, `scenario-contract.md`, `single-action-contract.md`, `statistics-bridge.md`, `terraform.md`, `verifier-contract.md`.

The inventory in section 6 is the complete set of lines to change under `docs/operations/`.

Every other path must not change. In particular:

- `results/`, every `expected.yaml`, `items/` (other than this plan file on the plan branch), and the third-party skills pinned in `skills-lock.json` (`code-review`, `codebase-design`, `diagnosing-bugs`, `domain-modeling`, `grilling`, `improve-codebase-architecture`, `research`, `tdd`, `writing-for-agents`) under `.agents/skills/` and `.claude/skills/`. Scope item 5.
- `.github/`, `docs/operations/workflows/`, `CLAUDE.md`, `.claude/`, `.codex/`, `scripts/docs-rules.mjs`, `scripts/check-docs.mjs`, `.remarkrc.mjs`, `package.json`, `package-lock.json`, every `*.csproj`, `*.sln*` and `packages.lock.json`.
- `docs/operations/factory-overview/receipt.md`, `docs/operations/issue-212-receipt.md`, `tests/Parchwell.Kafka.Tests/Configuration/ApprovedConfigurationContract.cs`, `tests/Parchwell.Scenarios.Tests/ApprovedScenarioConfigurationContract.cs`, `src/Parchwell.Kafka/Configuration/KafkaBaseline.cs` (the kept lines K1 to K5).
- Every path that is a key of `shared_inputs` in `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` (404 keys on the base commit), and that file itself. A change to any of them makes the required step "Qualify verifier mutation runtime" reject the pull request (route D1). No file in "Files allowed to change" is such a key (T11).

CLAUDE.md has no blueprint or ADR-location citation on the base commit (`git grep -n -i blueprint -- CLAUDE.md` prints nothing), so it does not change. `.claude/agents/` has none either (`git grep -n -i -E 'blueprint|ADR' -- .claude/agents` prints nothing).

### Files agents must not edit that cite ADRs by blueprint location

Scope item 5 asks for this list. The search in section 6 finds 30 lines in 15 such files on the base commit. They keep their text, and each still resolves through the index (R3):

`items/355/receipt.md`, `items/365/b10-late-write-receipt.md`, `items/404/burst-receipt.md`, `items/404/diagnostics-core-receipt.md`, `items/404/execution-loadgen-receipt.md`, `items/404/pr1-receipt.md`, `items/404/pr2-receipt.md`, `items/448/receipt.md`, `results/A01/2026-10-25.md`, `results/B04/2026-10-26.md`, `results/B06/2026-11-04.md`, `results/B07/2026-11-04.md`, `results/B10/2026-11-15.json`, `results/F04/2026-10-28.md`, `scenarios/B10/expected.yaml`.

No third-party skill has a match.

## 3. External contracts

C1. ADR file path: `docs/adr/ADR-<NNN>.md`, where `<NNN>` is the ADR's three-digit number as it appears in its blueprint heading. Why this pattern: every reference in the repository uses the ID `ADR-<NNN>`, so the path follows mechanically from the ID; a title slug would force a rename, and break links, whenever an ADR title is amended; three digits keep the existing IDs. The `domain-modeling` skill's `0001-slug.md` pattern was considered and not taken for those reasons; AGENTS.md "Skills" wins over a third-party skill where they conflict.

C2. ADR file content, exactly, for each ADR:

```
# <heading text after "### ", byte for byte>

Moved from docs/blueprint.md section 4 ("Key decisions") by issue #780, with its text unchanged. Source IDs, failure modes (`FM-` IDs), inventory IDs and section numbers in this file refer to [docs/blueprint.md](../blueprint.md).

<body>
```

`<body>` is the blueprint text from the line after the ADR's heading to the line before the next `### ADR-` heading, or before `## 5. Failure modes` for ADR-023, with leading and trailing blank lines removed. The only change inside `<body>` is that each Markdown link destination that does not start with `http:`, `https:`, `#`, `/` or `mailto:` gets the prefix `../`. On the base commit that is 11 destinations: 1 in ADR-011, 2 in ADR-012, 3 in ADR-019, 3 in ADR-020 and 2 in ADR-021 (counted in the planning prototype). The file ends with one newline.

C3. Blueprint section 4, exactly:

```
## 4. Key decisions

Each architecture decision record (ADR) is in its own file under `docs/adr/`. This section is their index. Each heading keeps the ADR's number and title, so existing links to it still resolve, and is followed by a link to the ADR's file. AGENTS.md "Skills" sets where a new ADR goes and how it is numbered.

### ADR-001: Partition key is `tenantId-documentId`

[docs/adr/ADR-001.md](adr/ADR-001.md)

<the same two-paragraph entry for each of ADR-002 to ADR-023, in order, each heading byte for byte as on the base commit>
```

followed by one blank line and `## 5. Failure modes`. Nothing in docs/blueprint.md outside section 4 changes.

C4. Anchor contract: every heading anchor of the form `#adr-<NNN>-<slug>` that resolves in docs/blueprint.md on the base commit still resolves after the change, because the heading text is unchanged and the file keeps no other heading with the same text.

C5. Governance texts: the literal replacements G1 to G11 in section 4 are contract text.

## 4. Requirements

R1. WHEN the pull request is applied, THEN `docs/adr/` holds exactly the 23 files of C1, each with the content of C2, and nothing else.

R2. WHEN the pull request is applied, THEN docs/blueprint.md section 4 is exactly C3, and docs/blueprint.md outside section 4 is byte-identical to the base commit.

R3. WHEN any tracked Markdown file links to a docs/blueprint.md ADR anchor, THEN the documentation check reports no `missing-heading` or `missing-file` warning that the base commit does not report. A text citation such as `docs/blueprint.md ADR-021` in a protected file resolves by reading the index entry, which links to the file.

R4. WHEN the pull request is applied, THEN AGENTS.md, docs/agents/, the `repo-review` skill, docs/engineering/, CONTEXT.md and README.md carry the literal texts G1 to G11 below in place of the quoted current texts.

G1. AGENTS.md line 8. Current: `- docs/blueprint.md is the design authority. Read it before planning any work. If this file and the blueprint disagree on design, the blueprint wins. If they disagree on process, this file wins.` New:
`- docs/blueprint.md, with the architecture decision records (ADRs) it indexes under `docs/adr/`, is the design authority. Read it, and the ADRs the work depends on, before planning any work. If this file and the blueprint or an ADR disagree on design, the blueprint or the ADR wins. If they disagree on process, this file wins.`
Why "the ADRs the work depends on": docs/agents/factory.md "Authority reads", planning row (line 76), already limits planning to "the docs/blueprint.md sections the plan depends on"; G6c extends that row to ADRs, and G1 states the same rule.

G2. AGENTS.md hard safety rule 8 (line 33). Current fragment: `(docs/blueprint.md ADR-023)`. New fragment: `(docs/adr/ADR-023.md)`.

G3. AGENTS.md "Skills" (line 96). Current: `- Decisions are recorded as ADRs in docs/blueprint.md section 4, numbered from ADR-012, in its format (context, options, decision, consequences). Never create `docs/adr/`.` New:
`- Decisions are recorded as ADRs, one file per decision at `docs/adr/ADR-<NNN>.md`, where `<NNN>` is the next three-digit number after the highest ADR in `docs/adr/`, in the format of the existing ADRs (context, options, decision, consequences). The pull request that adds an ADR also adds its entry to the ADR index in docs/blueprint.md section 4: the level-three heading `### ADR-<NNN>: <title>`, then a line that links to the file. This replaces the file names, numbering and format in the `domain-modeling` skill's ADR-FORMAT.md.`

G4. AGENTS.md "Code Review Rules" (line 140). Current: `- Flag as P1 any new `docs/adr/` file, or any change that applies the `ready-for-agent` label.` New:
`- Flag as P1 an ADR added anywhere but `docs/adr/ADR-<NNN>.md`, an ADR file without its entry in the ADR index in docs/blueprint.md section 4, or any change that applies the `ready-for-agent` label.`

G5. AGENTS.md "Code Review Rules" (line 141). Current fragment: `that contradicts docs/blueprint.md without a linked inventory item.` New fragment: `that contradicts docs/blueprint.md or an ADR under `docs/adr/` without a linked inventory item.`

G6. docs/agents/factory.md:
- G6a, line 21: `docs/blueprint.md ADR-023` becomes `docs/adr/ADR-023.md`.
- G6b, line 39: `docs/blueprint.md (ADRs)` becomes `docs/blueprint.md, docs/adr/ (ADRs)`.
- G6c, line 76: `the docs/blueprint.md sections the plan depends on` becomes `the docs/blueprint.md sections and the ADRs under docs/adr/ the plan depends on`.
- G6d, line 131 ("Stacked pull requests" item 6): `docs/engineering/ docs/blueprint.md .agents/skills/` becomes `docs/engineering/ docs/blueprint.md docs/adr/ .agents/skills/`.
- G6e, line 144: `and docs/blueprint.md ADR-020.` becomes `and docs/adr/ADR-020.md.`
- G6f, line 196 ("Plan revisions" condition 6): `docs/agents/ docs/blueprint.md .agents/skills/plan-pr/` becomes `docs/agents/ docs/blueprint.md docs/adr/ .agents/skills/plan-pr/`.
- G6g, line 245: `Retention follows docs/blueprint.md ADR-020.` becomes `Retention follows docs/adr/ADR-020.md.`
- G6h, line 293: `Since docs/blueprint.md ADR-023,` becomes `Since ADR-023 (docs/adr/ADR-023.md),`.
G6d and G6f keep those checks as wide as they are today: on the base commit an ADR change is a change to docs/blueprint.md, which both lists already name.

G7. docs/agents/pull-requests.md rule 3 (line 17). Current fragment: `against docs/blueprint.md's ADRs, docs/engineering/ and the merge rule.` New fragment: `against the ADRs that the `repo-review` rubric names for it, docs/engineering/ and the merge rule.`

G8. docs/agents/factory-implementation.md:
- G8a, line 85, row H2 of the class table: `` `/docs/blueprint.md`, `` becomes `` `/docs/blueprint.md`, `/docs/adr/`, ``. `docs/adr/` is already protected by the `/docs/` pattern of "Ruleset" and matches no A class, so it stays with Hari either way; G8a names it beside the blueprint it came from. The 15 required-reviewer patterns and `.github/CODEOWNERS` do not change.
- G8b, line 105: `docs/blueprint.md ADR-018 "Consequences"` becomes `docs/adr/ADR-018.md "Consequences"`.

G9. `.agents/skills/repo-review/SKILL.md` rubric, lines 27 to 32 replaced, and one row added, so the rubric rows from `| .NET code or tests |` to `| `charts/`, `infra/scripts/`, `scripts/` |` read exactly:

```
| .NET code or tests | docs/engineering/dotnet.md; every ADR in `docs/adr/` |
| Terraform | docs/engineering/terraform.md; ADR-011; every ADR in `docs/adr/` |
| Kafka client settings | docs/blueprint.md "Workloads (.NET 10, Confluent.Kafka 2.16.0 pinned)": every setting traceable to an inventory item; every ADR in `docs/adr/` |
| `scenarios/`, `results/` | AGENTS.md verdict integrity; every ADR in `docs/adr/` |
| `.github/workflows/` | AGENTS.md safety rules 8 and 9; every ADR in `docs/adr/` |
| `charts/`, `infra/scripts/`, `scripts/` | every ADR in `docs/adr/` |
| `docs/adr/` | each changed ADR file; the ADR index in docs/blueprint.md section 4 |
```

The existing final row (`| a file that a rule elsewhere in the repository cites by name | the citing rule |`) stays after them, unchanged. Each row reads the same ADRs as today; only their location changes. See section 1 for why no row names a narrower list.

G10. CONTEXT.md lines 3 and 4. Current: `The context, glossary, and design for this repo live in [docs/blueprint.md](docs/blueprint.md).` and `docs/blueprint.md is authoritative; if this pointer and the blueprint ever disagree, the blueprint wins.` New:
`The context, glossary, and design for this repo live in [docs/blueprint.md](docs/blueprint.md) and the architecture decision records (ADRs) it indexes under `docs/adr/`.`
`docs/blueprint.md and those ADRs are authoritative; if this pointer and they ever disagree, they win.`

G11. README.md line 98. Current: `- [docs/blueprint.md](docs/blueprint.md): thesis, architecture, decisions, failure modes, the frozen inventory of 66 items plus amendment 1 (10 Kubernetes items), and the estimate.` New, two lines:
`- [docs/blueprint.md](docs/blueprint.md): thesis, architecture, the decision index, failure modes, the frozen inventory of 66 items plus amendment 1 (10 Kubernetes items), and the estimate.`
`- docs/adr/: one file per architecture decision record (ADR), listed in the [ADR index](docs/blueprint.md#4-key-decisions).`

And docs/engineering/documentation-checks.md gets this paragraph directly after the table that ends with the row `| ADR references | ... |`, with a blank line before and after:
`ADR files live in `docs/adr/`. The ADR index in docs/blueprint.md section 4 keeps one level-three heading per ADR, so those headings are the definitions this table names. The level-one heading of an ADR file is a reference, not a definition.`

R5. WHEN the search of section 6 runs on the pull request head, THEN every line it classes `C` either contains the literal text `ADR index` or is one of K1 to K5, and every line it classes `P` is identical, by path, line number and text, to the base commit's `P` lines (30 lines).

R6. WHEN a line of the section 6 inventory has disposition R1, R2-R4 or R5, THEN the implementer rewrites it by these rules, keeping the rest of the line:
- R1. A link destination `<prefix>blueprint.md#adr-<NNN>-<slug>`, where `<prefix>` is one or more `../`, becomes `<prefix>adr/ADR-<NNN>.md`. Where the link text is `the blueprint` or `blueprint`, the link text becomes `ADR-<NNN>`, so the text names what the link opens (for example `docs/operations/terraform.md` line 5).
- R2. A link whose text names one ADR and whose destination is `<prefix>blueprint.md` gets the destination `<prefix>adr/ADR-<NNN>.md`. Where the link text names the blueprint and an ADR, as in `[blueprint workload and ADR-008](../blueprint.md)`, split it into a blueprint link and an ADR link, here `[blueprint workload](../blueprint.md#workload) and [ADR-008](../adr/ADR-008.md)`.
- R3. Plain text: `docs/blueprint.md ADR-<NNN>` becomes `docs/adr/ADR-<NNN>.md`; `ADR-<NNN> in docs/blueprint.md` becomes `docs/adr/ADR-<NNN>.md`; `blueprint ADR-<NNN>`, `Blueprint [ADR-<NNN>](...)`, `ADR-<NNN> in the blueprint`, `ADR-<NNN> in [the blueprint](...)` and `ADR-<NNN> in the [blueprint](...)` become a link `[ADR-<NNN>](<prefix>adr/ADR-<NNN>.md)`. The same holds when words stand between the ID and `in`, as in `ADR-022 "Amendment 1" in [the blueprint](../blueprint.md)` (`docs/operations/c06-static-smoke.md` line 5), which becomes `[ADR-022](../adr/ADR-022.md) "Amendment 1"`.
- R4. Reference-style links: `[ADR-<NNN>][blueprint]` becomes `[ADR-<NNN>][adr-<NNN>]` with the definition `[adr-<NNN>]: ../adr/ADR-<NNN>.md` added beside the file's other definitions; `[ADR-003/013/015][blueprint]` becomes `[ADR-003][adr-003], [ADR-013][adr-013] and [ADR-015][adr-015]`; `[ADRs][blueprint]` becomes `[ADRs][adr-index]` with the definition `[adr-index]: ../blueprint.md#4-key-decisions`. A `[blueprint]: ../blueprint.md` definition that no reference uses afterwards is removed.
- R5. A reference definition whose destination is `<prefix>blueprint.md#adr-<NNN>-<slug>` gets the destination `<prefix>adr/ADR-<NNN>.md`.

R7. WHEN `npm run test:docs` runs on the pull request head, THEN every existing test passes unchanged, and the added test of the test map (T3) passes. `scripts/docs-rules.mjs` does not change: it reads ADR definitions from level-three headings in docs/blueprint.md (`scripts/docs-rules.mjs` lines 26 to 39 and 62 to 63), which C3 keeps.

R8. WHEN the implementing session starts, THEN it runs the section 6 search on its own base commit `B` (the `origin/main` it branches from). WHEN that run classes a `C` line that the section 6 inventory does not list, THEN the implementer applies R6 to it when one of R1 to R5 fits, and lists it in the PR implementation notes; WHEN none fits, THEN the implementer stops under section 11. WHEN that run classes more than 120 lines `C`, THEN it stops under section 11 without editing.

R9. WHEN the measurement of section 10 runs, THEN it makes exactly two `repo-reviewer` runs and one collector run, and records what section 10 sets. WHEN the collector exits other than 0, THEN the session records the exit status and the report's gap lines and states no usage number. The pull request does not wait on a complete measurement.

Failure paths: R2 and R1 fail when `check_adr_split.py` exits 1; the implementer fixes the files, never the script. R3 fails on a new `missing-heading` or `missing-file` warning; the implementer fixes the link. R5 fails on any other `C` line; the implementer repoints it under R6 or stops under section 11.

## 5. Invariants and safety rules

- Verdict integrity (AGENTS.md GOVERNANCE "Verdict integrity"): nothing under `results/`, no `expected.yaml` and no verdict changes. `git diff --name-only B...HEAD` lists no such path.
- The text of every ADR is unchanged (R1, C2), checked by script, so no decision changes in substance.
- No workflow changes, so AGENTS.md hard safety rules 8 and 9 are untouched.
- No new project, package, assembly reference or script under `scripts/` other than the added test in `scripts/tests/docs-check.test.mjs`. No `.cs` file and no verifier mutation input changes.
- The plan writes no number that was not measured or counted by a command recorded here (AGENTS.md hard safety rule 11).
- The pull request touches Hari-only paths and Hari merges it (AGENTS.md GOVERNANCE "Merge rule"; the issue body).

Standing fixture rule (`plan-pr` "Plan rules" rule 2). When an existing test's fixture is rejected by a check this plan adds or tightens, the implementer does exactly one of: (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce. The rule never permits removing a case, loosening an assertion or changing a check. The PR implementation notes list each change with the check that forces it, and the cold review and Codex review check each listed change. This plan adds no enforced check (G4 is a review rule), so no such change is expected.

## 6. Completeness search (scope item 4)

The search is `adr_refs.py`, run from the repository root as `python3 -I <scratch>/adr_refs.py [<revision>]`. It is not committed. It runs six `git grep -n -I -E` patterns over every tracked file except `docs/blueprint.md` and `docs/adr/`, and classes each matching line `P` (a path agents must not edit: `results/`, `items/`, any `expected.yaml`, a third-party skill in `skills-lock.json`) or `C` (any other path).

```python
#!/usr/bin/env python3
"""Find ADR citations by blueprint location (issue 780). Usage: adr_refs.py [<revision>]. Run from the repository root.
Searches tracked files at <revision> (default: the working tree) with git grep and prints one line per hit:
<class> <pattern ids> <path>:<line>: <text>. class is P for a path agents must not edit, otherwise C."""
import json
import re
import subprocess
import sys

PATTERNS = {
    "F1": r"blueprint\.md#adr-0",
    "F2": r"[Bb]lueprint(\.md)?('s)?\]?(\([^)]*\))? +\[?ADR",
    "F3": r"ADR-0[0-9]{2}[^|]{0,50}\]\((\.\./)+blueprint\.md\)",
    "F4": r"ADR-0[0-9]{2}[^|]{0,30}\b(in|of) \[?(the |docs/)?\[?[Bb]lueprint",
    "F5": r"\[ADR[^]]*\]\[blueprint\]",
    "F6": r"blueprint\.md (section 4\b|\(ADRs\))|Key decisions",
}


def protected(path, third_party):
    return (path.startswith("results/") or path.startswith("items/") or path.endswith("/expected.yaml")
            or any(path.startswith(f".agents/skills/{s}/") or path.startswith(f".claude/skills/{s}/") for s in third_party))


def main():
    rev = sys.argv[1] if len(sys.argv) > 1 else None
    lock = subprocess.run(["git", "show", f"{rev}:skills-lock.json"] if rev else ["cat", "skills-lock.json"],
                          check=True, capture_output=True, text=True).stdout
    third_party = list(json.loads(lock)["skills"].keys())
    hits = {}
    for pid, pat in PATTERNS.items():
        cmd = ["git", "grep", "-n", "-I", "-E", "-e", pat]
        if rev:
            cmd.append(rev)
        cmd += ["--", ".", ":!docs/blueprint.md", ":!docs/adr/"]
        out = subprocess.run(cmd, capture_output=True, text=True)
        if out.returncode not in (0, 1):
            sys.exit(f"git grep failed for {pid}: {out.stderr}")
        for line in out.stdout.splitlines():
            if rev and line.startswith(rev + ":"):
                line = line[len(rev) + 1:]
            path, num, text = line.split(":", 2)
            hits.setdefault((path, int(num)), [set(), text])[0].add(pid)
    counts = {"P": 0, "C": 0}
    for (path, num), (pids, text) in sorted(hits.items()):
        cls = "P" if protected(path, third_party) else "C"
        counts[cls] += 1
        print(f"{cls} {','.join(sorted(pids))} {path}:{num}: {text.strip()[:160]}")
    print(f"TOTAL lines={len(hits)} P={counts['P']} C={counts['C']}")


main()
```

Output counts on the base commit `2607b9770286927987fbbddf5085a87ea68b0888` (planning session, 2026-12-06): `TOTAL lines=121 P=30 C=91`. Lines per pattern, a line counted once per pattern it matches: F1 64, F2 41, F3 10, F4 5, F5 4, F6 3. The same counts and lines were read on `85e5e9b55e0c50fe6fa4f4777f027441576f3df7`; the only change between the two commits is one AGENTS.md line outside these hits.

The patterns find citations by blueprint location. They do not find governance lines that name docs/blueprint.md as the home of design decisions without naming an ADR: those were found by reading every `blueprint` line in AGENTS.md, CLAUDE.md, CONTEXT.md, README.md, docs/agents/, docs/engineering/, `.agents/skills/` and `.claude/agents/` (`git grep -n -i blueprint -- AGENTS.md CLAUDE.md CONTEXT.md README.md docs/agents/ docs/engineering/ .agents/skills/ .claude/agents/`, 82 lines on the base commit, 39 of them README.md inventory links to `#frozen-inventory` or `#inventory-amendment-1-approved-by-hari-2026-10-12`). They add G1, G5, G6c, G6d, G6f, G8a, G10 and G11.

Kept lines (class `C`, unchanged on purpose):

- K1 `docs/operations/factory-overview/receipt.md:92`: a receipt row recording a past confirmation.
- K2 `docs/operations/issue-212-receipt.md:51`: a receipt describing what a past cold review applied.
- K3 `tests/Parchwell.Kafka.Tests/Configuration/ApprovedConfigurationContract.cs:11` and K4 `tests/Parchwell.Scenarios.Tests/ApprovedScenarioConfigurationContract.cs:11`: `// Harness choices and inventory tags: blueprint ADRs and frozen section 12 at the cited commit.` The cited commit is pinned in each file (`Blueprint` constant, `blob/b8a25359c8c531c20b0950f3981b6c22a867df1e/docs/blueprint.md`).
- K5 `src/Parchwell.Kafka/Configuration/KafkaBaseline.cs:13`: `/// with the inventory items it serves. Rule and conflict policy: ADR-015 in docs/blueprint.md.` The file is a key of `shared_inputs` in `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` (line 58), so any edit fails the required step "Qualify verifier mutation runtime" unless the qualification is renewed (plan check 7455395434, finding 1). Renewal is out of proportion to a comment. The line keeps working: the index heading of ADR-015 links to its file.

Inventory of the 91 `C` lines on the base commit, with disposition (R1 to R5: rule of R6; G: literal text of R4; K: kept). 86 lines change and 5 are kept.

| Line | Patterns | Disposition |
|---|---|---|
| `.agents/skills/repo-review/SKILL.md:27` | F2 | G9 |
| `.agents/skills/repo-review/SKILL.md:28` | F2 | G9 |
| `.agents/skills/repo-review/SKILL.md:29` | F2 | G9 |
| `.agents/skills/repo-review/SKILL.md:30` | F2 | G9 |
| `.agents/skills/repo-review/SKILL.md:31` | F2 | G9 |
| `.agents/skills/repo-review/SKILL.md:32` | F2 | G9 |
| `AGENTS.md:33` | F2 | G2 |
| `AGENTS.md:96` | F6 | G3 |
| `docs/agents/factory-implementation.md:105` | F2 | G8b |
| `docs/agents/factory.md:21` | F2 | G6a |
| `docs/agents/factory.md:39` | F6 | G6b |
| `docs/agents/factory.md:144` | F2 | G6e |
| `docs/agents/factory.md:245` | F2 | G6g |
| `docs/agents/factory.md:293` | F2 | G6h |
| `docs/agents/pull-requests.md:17` | F2 | G7 |
| `docs/engineering/dotnet.md:32` | F1,F2 | R2-R4 |
| `docs/engineering/dotnet.md:83` | F1 | R1 |
| `docs/engineering/dotnet.md:85` | F1 | R1 |
| `docs/engineering/dotnet.md:87` | F1 | R1 |
| `docs/engineering/terraform.md:20` | F1 | R1 |
| `docs/engineering/terraform.md:49` | F1 | R1 |
| `docs/engineering/terraform.md:55` | F1 | R1 |
| `docs/engineering/terraform.md:61` | F1 | R1 |
| `docs/operations/a01-runner.md:3` | F1 | R1 |
| `docs/operations/a01-workflow.md:5` | F1 | R1 |
| `docs/operations/a01-workflow.md:75` | F1 | R1 |
| `docs/operations/b10-abrupt-contract.md:5` | F1 | R1 |
| `docs/operations/b10-abrupt-contract.md:478` | F1 | R1 |
| `docs/operations/b10-workflow.md:87` | F1 | R1 |
| `docs/operations/b10-workflow.md:91` | F1 | R1 |
| `docs/operations/b10-workflow.md:101` | F1 | R1 |
| `docs/operations/c06-static-smoke.md:5` | F3,F4 | R2-R4 |
| `docs/operations/c18-stop-smoke.md:3` | F3 | R2-R4 |
| `docs/operations/factory-overview/receipt.md:92` | F2 | K |
| `docs/operations/idle-connection-capture-counter-contract.md:7` | F2,F3 | R2-R4 |
| `docs/operations/idle-connection-capture-design.md:57` | F2 | R2-R4 |
| `docs/operations/idle-connection-capture-flow-label-contract.md:9` | F2,F3 | R2-R4 |
| `docs/operations/idle-observation-contract.md:71` | F3,F4 | R2-R4 |
| `docs/operations/issue-212-receipt.md:51` | F2 | K |
| `docs/operations/kafka-authentication.md:3` | F1 | R1 |
| `docs/operations/kafka-authentication.md:27` | F1 | R1 |
| `docs/operations/kafka-authentication.md:46` | F1 | R1 |
| `docs/operations/kafka-baseline.md:48` | F5 | R2-R4 |
| `docs/operations/kafka-baseline.md:52` | F5 | R2-R4 |
| `docs/operations/kafka-baseline.md:60` | F5 | R2-R4 |
| `docs/operations/kafka-configuration-explained.md:195` | F1 | R5 |
| `docs/operations/kafka-configuration-explained.md:196` | F1 | R5 |
| `docs/operations/kafka-configuration-explained.md:197` | F1 | R5 |
| `docs/operations/kafka-configuration-explained.md:198` | F1 | R5 |
| `docs/operations/kafka-configuration-explained.md:199` | F1 | R5 |
| `docs/operations/kafka-configuration-explained.md:200` | F1 | R5 |
| `docs/operations/kafka-configuration-explained.md:201` | F1 | R5 |
| `docs/operations/lifecycle.md:5` | F1 | R1 |
| `docs/operations/loadgen-contract.md:71` | F1 | R1 |
| `docs/operations/loadgen-contract.md:75` | F1 | R1 |
| `docs/operations/loadgen-contract.md:85` | F3,F4 | R2-R4 |
| `docs/operations/loadgen-contract.md:133` | F1 | R1 |
| `docs/operations/loadgen-contract.md:163` | F1 | R1 |
| `docs/operations/loadgen-contract.md:195` | F1 | R1 |
| `docs/operations/loadgen-contract.md:236` | F1 | R5 |
| `docs/operations/phantom-spike/README.md:175` | F1 | R5 |
| `docs/operations/phantom-spike/README.md:176` | F1 | R5 |
| `docs/operations/phantom-spike/README.md:177` | F1 | R5 |
| `docs/operations/probe-v2-smoke-contract.md:15` | F1 | R1 |
| `docs/operations/probe-v2-smoke-contract.md:43` | F1 | R1 |
| `docs/operations/probe-v2-smoke-contract.md:72` | F1 | R1 |
| `docs/operations/scenario-contract.md:3` | F1 | R1 |
| `docs/operations/scenario-contract.md:7` | F1 | R1 |
| `docs/operations/scenario-contract.md:34` | F1 | R1 |
| `docs/operations/scenario-contract.md:54` | F1 | R1 |
| `docs/operations/scenario-contract.md:67` | F3 | R2-R4 |
| `docs/operations/scenario-contract.md:75` | F1 | R1 |
| `docs/operations/scenario-contract.md:149` | F3 | R2-R4 |
| `docs/operations/single-action-contract.md:236` | F1 | R1 |
| `docs/operations/statistics-bridge.md:89` | F5 | R2-R4 |
| `docs/operations/terraform.md:3` | F1 | R1 |
| `docs/operations/terraform.md:5` | F1 | R1 |
| `docs/operations/terraform.md:44` | F1 | R1 |
| `docs/operations/terraform.md:117` | F1 | R1 |
| `docs/operations/terraform.md:123` | F1 | R1 |
| `docs/operations/verifier-contract.md:31` | F1 | R1 |
| `docs/operations/verifier-contract.md:93` | F1 | R1 |
| `docs/operations/verifier-contract.md:170` | F3 | R2-R4 |
| `docs/operations/verifier-contract.md:224` | F4 | R2-R4 |
| `docs/operations/verifier-contract.md:231` | F1 | R1 |
| `docs/operations/verifier-contract.md:303` | F1 | R1 |
| `docs/operations/verifier-contract.md:412` | F1 | R1 |
| `docs/traces/C11.md:24` | F3 | R2-R4 |
| `src/Parchwell.Kafka/Configuration/KafkaBaseline.cs:13` | F4 | K |
| `tests/Parchwell.Kafka.Tests/Configuration/ApprovedConfigurationContract.cs:11` | F2 | K |
| `tests/Parchwell.Scenarios.Tests/ApprovedScenarioConfigurationContract.cs:11` | F2 | K |

## 7. Test map

| Requirement | Test or command | Input | Expected |
|---|---|---|---|
| R1, R2, C2, C3 | T1 `python3 -I <scratch>/check_adr_split.py B` from the repository root | the pull request head against base `B` | 23 lines `ADR-<NNN> heading=ok body=ok index=ok`, ADR-001 to ADR-023 in order, then `ADRs: 23; mismatches: 0; unexpected files in docs/adr: none; blueprint outside section 4 unchanged: yes`; exit 0 |
| R3, C4 | T2 `npm ci --ignore-scripts && npm run check:docs` on `B` and on the head, both with the change staged or committed | base and head | exit 0 both; the head's warning lines (path, position, message) are exactly the base's. On `85e5e9b5` the base reported 5 warnings: `docs/agents/factory.md` 9:48 and 231:413 `Undefined identifier: S0`; `items/404/pr2-receipt.md` 80:411 missing file; `items/435/plan-verification-speed.md` 80:122 missing heading; `items/471/state.md` 2:1 punctuation. A prototype of R1, R2 and the R1 rewrites on that commit reported the same 5. |
| R7 | T3 the added test in `scripts/tests/docs-check.test.mjs`, named `ADR files under docs/adr resolve through the blueprint index and define nothing` | fixture files: `docs/blueprint.md` = the file's existing `blueprint` constant plus `\n[docs/adr/ADR-001.md](adr/ADR-001.md)\n`; `docs/adr/ADR-001.md` = `# ADR-001: Example\n\nSee ADR-001 and ADR-002. Source S1.\n`; `docs/adr/ADR-002.md` = `# ADR-002: Not indexed\n` | `status` 0; output matches `/docs\/adr\/ADR-001\.md\n[^\n]*Undefined identifier: ADR-002[\s\S]*docs\/adr\/ADR-002\.md\n/` (the warning under the ADR-001 file's own heading line, before the ADR-002 file's) and `/docs\/adr\/ADR-002\.md[\s\S]*Undefined identifier: ADR-002/`; output does not match `/Undefined identifier: ADR-001\|Undefined identifier: S1\b/` (the `\|` is the regex alternation `|`); output does not match `/Duplicate definition\|missing-file\|missing-heading/`. Boundary: ADR-001 is indexed and resolves from an ADR file; ADR-002 has a file but no index heading and is reported, so a missing index entry is caught. In the prototype, removing `and ADR-002` from the ADR-001 fixture made this test fail. |
| R7 | T4 `npm run test:docs` | head | every test passes; the count is the base count plus 1 (28 plus 1 on `85e5e9b5`, counted in the prototype) |
| R5, R6, R8 | T5 `python3 -I <scratch>/adr_refs.py \| grep '^C' \| grep -v -F 'ADR index'` on the head working tree | head | exactly five lines, in path order: K1, K2, K5, K3, K4 (paths and line numbers of section 6) |
| R5 | T6 `diff <(python3 -I <scratch>/adr_refs.py B \| grep '^P') <(python3 -I <scratch>/adr_refs.py \| grep '^P')` | base and head | no output, exit 0 |
| Scope | T7 `git diff --name-only B...HEAD` | head | only paths in section 2 "Files allowed to change"; none under `results/`, `items/`, `.github/`, `docs/operations/workflows/`, `.claude/`, `.codex/`, third-party skills, and no `expected.yaml` |
| R4 | T8 `git diff B...HEAD -- AGENTS.md CONTEXT.md README.md docs/agents/ docs/engineering/documentation-checks.md .agents/skills/repo-review/SKILL.md` read against G1 to G11 | head | each G text present literally; no other line of those files changed |
| Build | T9 docs/agents/pull-requests.md "Verification gates", as they apply to a change with no `.cs` file | head | as that section sets |
| R9 | T10 section 10 | replay | the record section 10 sets |
| Scope, D1 | T11 `python3 -I -c 'import json,subprocess,sys; k=json.load(open("tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json"))["shared_inputs"].keys(); c=subprocess.run(["git","diff","--name-only",sys.argv[1]+"...HEAD"],capture_output=True,text=True,check=True).stdout.split(); bad=sorted(set(c)&set(k)); print("shared inputs changed:", bad or "none"); sys.exit(1 if bad else 0)' B` | head | `shared inputs changed: none`; exit 0 |

`check_adr_split.py`, run from the repository root as `python3 -I <scratch>/check_adr_split.py <base commit>`, not committed:

```python
#!/usr/bin/env python3
"""Check the issue 780 ADR split. Usage: check_adr_split.py <base commit>. Run from the repository root.
Prints one line per ADR and exits 1 on any mismatch."""
import re
import subprocess
import sys
from pathlib import Path

base = sys.argv[1]
old = subprocess.run(["git", "show", f"{base}:docs/blueprint.md"], check=True, capture_output=True, text=True).stdout.split("\n")
start = old.index("## 4. Key decisions")
end = next(i for i in range(start + 1, len(old)) if old[i].startswith("## "))
heads = [i for i in range(start, end) if re.match(r"^### ADR-\d{3}\b", old[i])]
new_bp = Path("docs/blueprint.md").read_text(encoding="utf-8").split("\n")
bad = 0
UNDO = re.compile(r"\]\(\.\./((?!https?:|#|/|mailto:)[^)\s]+)\)")
PREAMBLE = ("Moved from docs/blueprint.md section 4 (\"Key decisions\") by issue #780, with its text unchanged. "
            "Source IDs, failure modes (`FM-` IDs), inventory IDs and section numbers in this file refer to "
            "[docs/blueprint.md](../blueprint.md).")
for n, h in enumerate(heads):
    stop = heads[n + 1] if n + 1 < len(heads) else end
    heading = old[h]
    adr = re.match(r"^### (ADR-\d{3})", heading).group(1)
    body = old[h + 1:stop]
    while body and not body[-1].strip():
        body.pop()
    while body and not body[0].strip():
        body.pop(0)
    f = Path(f"docs/adr/{adr}.md")
    got = f.read_text(encoding="utf-8").split("\n") if f.exists() else []
    if got and got[-1] == "":
        got = got[:-1]
    ok_head = got[:4] == ["# " + heading[4:], "", PREAMBLE, ""]
    ok_body = [UNDO.sub(lambda m: "](" + m.group(1) + ")", l) for l in got[4:]] == body
    ok_index = new_bp.count(heading) == 1 and f"[docs/adr/{adr}.md](adr/{adr}.md)" in new_bp
    print(f"{adr} heading={'ok' if ok_head else 'MISMATCH'} body={'ok' if ok_body else 'MISMATCH'} index={'ok' if ok_index else 'MISMATCH'}")
    bad += not (ok_head and ok_body and ok_index)
extra = sorted(p.name for p in Path("docs/adr").glob("*") if not re.fullmatch(r"ADR-\d{3}\.md", p.name) or p.stem not in [re.match(r"^### (ADR-\d{3})", old[h]).group(1) for h in heads])
nstart = new_bp.index("## 4. Key decisions")
nend = next(i for i in range(nstart + 1, len(new_bp)) if new_bp[i].startswith("## "))
outside = new_bp[:nstart] == old[:start] and new_bp[nend:] == old[end:]
print(f"ADRs: {len(heads)}; mismatches: {bad}; unexpected files in docs/adr: {extra if extra else 'none'}; blueprint outside section 4 unchanged: {'yes' if outside else 'NO'}")
sys.exit(1 if bad or extra or not outside else 0)
```

T1 does not check the index paragraph of C3 or the order of entries; T8's reading of the blueprint diff does. T1 also does not catch a relative destination left without its `../` prefix; T2 does, as a `missing-file` warning.

The planning session ran a prototype of R1, R2 and the R1 rewrites on `85e5e9b5` in a scratch worktree, outside the repository: T1 printed 23 `ok` lines and the summary with exit 0, T2 reported the same 5 warnings as the base, and T4, with T3 added, passed 29 of 29.

## 8. Deployment assumptions

None for the documentation change: no container, image, chart or runtime behaviour is involved.

The measurement (section 10) assumes that `scripts/session-usage.py` can read the implementing session's transcript with its `claude-local` adapter at source version 2.1.337. Its `claude-cloud` adapter (`scripts/session-usage.py` line 21, source `braintrust-whole-v1` at 2.1.337) reads a Braintrust capture instead; the #687 control session's handoff 7455073859 reports that no Braintrust capture has landed yet, so section 10 uses `claude-cloud` only if the implementing session has a complete Braintrust export, and `claude-local` otherwise. Evidence: this planning session's container ran Claude Code 2.1.337 (`claude --version`, 2026-12-06); `scripts/session-usage.py --help` lists `claude-local 2.1.337` as supported. The collector was not run in this session. The assumption has no offline test. Hari accepted this risk by name in [decision 7455409367](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/780#issuecomment-7455409367), answering Q1 of R1: if the collector cannot read the implementing session's usage, the pull request records the gap and states no before-and-after number, and the split still ships. R9 sets that.

## 9. Routes (plan-check question (d))

D1. Required status check `.NET verification` (`.github/workflows/dotnet-verification.yml` lines 158 to 232, at the base commit), which needs `.NET tests`, `Worker image smoke` and `Build-file gate`. The change touches no `.cs`, `*.csproj`, `*.sln*` or `packages.lock.json` file. `Build-file gate` (lines 120 to 157) judges only those build files. "Reject weakened mutation gate inputs" (lines 175 to 185) and "Check verifier tests against main" (lines 186 to 189) judge only the mutation inputs and `tests/Parchwell.Verifier*/`, none touched. "Qualify verifier mutation runtime" (lines 219 to 232) runs `c5_runtime.py check` and rejects when a key of `shared_inputs` in `tests/Parchwell.Verifier.Tests/Mutation/c5-runtime-qualification.json` changes hash (`tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py` lines 3446 to 3447 add `stale_inputs`; line 4379 exits 1); the R1 revision's edit of `KafkaBaseline.cs` would have tripped it (plan check 7455395434, finding 1), so R2 keeps that line (K5), and T11 shows no changed path is such a key. Of the 404 keys on the base commit, the only ones under `docs/` or ending `.md` are `docs/operations/a01-runtime-limits.json` and `tests/fixtures/verifier-v1/README.md`, neither changed. No test reads a file this plan changes, except `scripts/tests/test_session_usage.py` lines 855 to 856, which hash AGENTS.md at test time and so accept any content.

D2. Required status check `Lifecycle verification` (lines 233 to 286): unit tests under `infra/scripts/tests` and `scripts/tests/test_azure_cli_session.py`, and `infra/scripts/lifecycle/check-offline.sh`. None reads a file this plan changes (`git grep -n -E '\.md' -- infra/scripts/tests` prints only AGENTS.md text inside expected strings and `summary.md`).

D3. The documentation check `npm run check:docs` and `npm run test:docs` (`package.json` lines 7 and 8; `scripts/docs-rules.mjs`; `.remarkrc.mjs`), run by `.github/workflows/docs-advisory.yml` lines 21 to 23 (advisory, not required) and by docs/agents/pull-requests.md "Verification gates" before the cold review. `scripts/docs-rules.mjs` lines 26 to 39 register ADR definitions only from level-three headings in docs/blueprint.md, and lines 62 to 64 and 83 to 86 resolve every other file's ADR and source references against them; C3 keeps those headings, and the ADR files define no sources, so their source IDs resolve against the blueprint. The prototype in section 7 shows it accepts the change.

D4. `Codex review gate` (lines 287 to 305) needs a completed Codex review of the head; that is a review outcome, not a route.

D5. Merge queue and the required reviewers rule (docs/agents/factory-implementation.md "Ruleset"): every changed path under `/docs/`, `/*.md`, `/.*/` and `/scripts/` needs Hari's approval. Hari merges.

D6. `scripts/verification/ValidateKafkaDocumentation.cs` line 72 checks inventory links pinned to `blob/b8a25359.../docs/blueprint.md#L`, not ADR anchors; not affected.

No later step of the goal depends on another route.

## 10. Measurement (issue "Measurement")

The comparable cold review is a paired replay of one past cold review: the review of pull request #652 (merge commit `e316aa1953953ea278b8a9791d7a57ce9eff0741`, 3 test files, 198 added lines), whose files match the rubric row ".NET code or tests". Because G9 keeps every row reading every ADR, the replay measures the change of layout only: the ADRs read from 23 files and a smaller blueprint instead of from one 252,881-byte file. The same review input runs once with the rubric and blueprint of `B` and once with those of the pull request head.

1. Review input, written once to the scratchpad: `git diff e316aa1953953ea278b8a9791d7a57ce9eff0741^1 e316aa1953953ea278b8a9791d7a57ce9eff0741 -- ':(top)' > <scratch>/replay-652.diff`. Specification: `git show 33188c1f9f8512e47ede4689dd5281b35365c7b2:items/647/plan-test-clock-timers.md > <scratch>/replay-647-plan.md` (the head of `origin/claude/647-plan`, the plan revision #652's description names), and the body of issue #647. Mode: comprehensive. Reviewed revision `e316aa1953953ea278b8a9791d7a57ce9eff0741`; comparison revision its first parent.
2. Before: before editing any file, `git worktree add --detach <scratch>/replay-before B`, then spawn the `repo-reviewer` agent without a `model` parameter (CLAUDE.md "Before opening a pull request" item 2) with this prompt, paths filled in: `Measurement replay for issue 780; this is not a review of this session's work. Work only in <scratch>/replay-before: read files there and run git there. Apply .agents/skills/repo-review/SKILL.md as it is in that directory to the review diff <scratch>/replay-652.diff in comprehensive mode, reviewed revision e316aa1953953ea278b8a9791d7a57ce9eff0741, comparison revision its first parent. Specification: <scratch>/replay-647-plan.md and issue 647. Report as the skill sets.`
3. After: when the authored change is committed and before the pull request's own cold review, `git worktree add --detach <scratch>/replay-after <that commit>` and spawn `repo-reviewer` the same way, with `replay-after` in place of `replay-before`.
4. Collect: write a version-1 manifest for `scripts/session-usage.py` naming this session's export, `claude-cloud` with a complete Braintrust export if one exists and `claude-local` at source version 2.1.337 otherwise, and the two replay agents, under the contract `scripts/session-usage.py --help` states and the examples in `scripts/tests/test_session_usage.py`; run `python3 -I scripts/session-usage.py --manifest <absolute path>`.
5. Record, in the pull request description and in the completion or handoff comment: the collector's exit status; for each replay agent, the usage fields the report gives, verbatim; the model each replay ran on, as reported; and each replay's `Findings:` line. Label the numbers "observed in one paired replay on <date>, one run per arm", with no saving claimed beyond them (AGENTS.md hard safety rule 11). With exit 2, 3 or 4, record the exit status and the report's gap lines and state no number.

Cap: two replay runs and one collector run. Exhaustion action: `record the gap and continue`. The replay findings are not acted on and are not rounds of this pull request's cold review under AGENTS.md "Before opening a pull request" rule 8. Cost: not estimated; there is no measured basis for a token count of a `repo-reviewer` run in this repository.

## 11. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract (section 3), a requirement (section 4), a G text, or the scope (section 2), or when R8 says to stop. On stopping it pushes its work to `<branch>-wip` under AGENTS.md "Before opening a pull request" rule 12.

## 12. Plan-check questions

(a) Effort that scales with a number unknown at planning time: the count of `C` lines at the implementing base. It is 91 on the base commit; cap 120 under R8, exhaustion action `push -wip and hand off to the next session`. The measurement: cap of section 10, exhaustion action `record the gap and continue`. Cold-review rounds: the existing budget of AGENTS.md "Before opening a pull request" rule 8.

(b) Stricter than the parent: #780 has no parent plan. Against the issue body, the plan adds: `docs/adr/` in two change-detection lists (G6d, G6f) and in class H2 (G8a), the rubric row for `docs/adr/` (G9), and the review rule G4. Each keeps today's coverage now that ADRs are outside docs/blueprint.md, or enforces the index that R3 depends on.

(c) Tests or checks that depend on code, data or behaviour neither on `main` nor in the pull request: none for T1 to T9; T2 to T4 use the locked `node_modules` from `package-lock.json` on `main`. T10 depends on the collector reading this session's usage (section 8; risk accepted by decision 7455409367).

(d) Routes: section 9.

## 13. Size estimate

Estimate, basis the prototype of 2026-12-06 on `85e5e9b5` (24 files, 737 insertions, 622 deletions for the 23 ADR files and the blueprint) plus the 86 lines that R6 and R4 rewrite: about 69 files, 850 insertions and 710 deletions. Size is reported, not enforced (`plan-pr` "Plan rules" rule 4).

## 14. Sources

- Issue #780 body; #687 decision 7455055534.
- On the base commit: docs/blueprint.md lines 173 to 865 (section 4); AGENTS.md lines 8, 33, 96, 140 and 141; docs/agents/factory.md lines 21, 39, 76, 131, 144, 196, 245 and 293; docs/agents/factory-implementation.md lines 41 to 59 ("Ruleset") and 85 and 105; docs/agents/pull-requests.md line 17; `.agents/skills/repo-review/SKILL.md` lines 22 to 33; CONTEXT.md lines 3 and 4; README.md line 98; docs/engineering/documentation-checks.md lines 9 to 22; `scripts/docs-rules.mjs`; `scripts/tests/docs-check.test.mjs` lines 1 to 45; `.github/workflows/dotnet-verification.yml`; `.github/workflows/docs-advisory.yml`; `.github/CODEOWNERS`; `skills-lock.json`; `.agents/skills/domain-modeling/ADR-FORMAT.md` lines 3 and 27; `scripts/session-usage.py --help`.
- External behaviour (`plan-pr` "Plan rules" rule 1): the plan relies on no Kafka, librdkafka, Confluent.Kafka or Azure Event Hubs behaviour. Heading anchors are checked by the repository's own pinned `remark-validate-links` (docs/engineering/documentation-checks.md "Evidence and dependencies"), which the prototype ran.

## 15. Open questions for Hari

None. Q1 of R1 (the measurement risk) was answered by Hari's [decision 7455409367](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/780#issuecomment-7455409367) ("accept"); section 8 records it.

## 16. Deferred work

None.
