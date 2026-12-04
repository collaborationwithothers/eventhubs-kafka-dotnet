# ci-verification-gates contract-grade plan

This change removes the mandatory local sandbox suite before a pull request opens. Hosted verification remains the final-head gate, while focused tests, cold review and checks outside required hosted coverage remain required.

Revision: 1.
Base commit: `c0c4b8ef2d3732a3015c44fc31813224aed21eac` (`main`).
Plan branch: `codex/711-plan`.
Implementation: one pull request named `ci-verification-gates`.

## Goal and authority

The authority is [issue 711's body](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/711), including Hari's quoted decision and its Scope section. The issue has no split or predecessor requirement. Hari's [tool comment](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/711#issuecomment-7419617518) names Codex; the latest `ready-for-agent` event is 2026-12-04T17:54:07Z, after that comment. There are no decision or approval comments at this revision's initial authority read.

The [interim decision on issue 651](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/651#issuecomment-7418934071) is explanatory context, not permission to apply its exception to this issue before this change merges. The governance change is approved and merged through the existing factory process; this plan does not bypass approval or merge gates.

The affected route is implementation, cold review, PR publication and final-head CI. There is no scenario run or verdict dependency. Current required workflow source uses unrestricted tiers for each project/shard and aggregates their results; the sandbox tier excludes `Tier=CGroupV2`. The source comparison supports removing the duplicate suite, without a claim about measured savings.

## Scope

Files allowed to change in the implementation pull request:

- `docs/agents/pull-requests.md`, only its Verification gates section.
- `docs/agents/factory.md`, only the verification sentence in Item lifecycle step 3, Stacked pull requests item 6.
- `docs/engineering/dotnet-verification.md`, only the pre-PR gate descriptions in Tiers, partial runs and failure reporting.
- `CLAUDE.md`, only Before opening a pull request item 1.
- `.agents/skills/implement-plan/SKILL.md`, only Timeline record's second paragraph.
- `.agents/skills/control-session/SKILL.md`, only the bullet citing Verification gates steps 3 and 4.
- `scripts/verify-dotnet.sh`, only the sandbox help description.
- `scripts/timeline/render.mjs`, removal of the obsolete gate-declaration option, status line and exit, and its corresponding header/usage text.
- `scripts/tests/timeline.test.mjs`, corresponding expected-output, retired-option and preserved-event coverage.

The plan file stays on the plan branch and is not copied to the implementation PR. Every other path must remain unchanged, including `AGENTS.md`, `docs/blueprint.md`, workflow files and their committed copies, source/test projects, package pins, `results/`, scenario definitions and expected outcomes. `scripts/timeline/event.sh` and `scripts/timeline/render.sh` stay unchanged: their existing event vocabulary and launcher remain valid. The `.claude/skills/` links remain unchanged.

Reference search on the base used `rg` across tracked source and hidden tool folders for `Verification gates`, `pre-PR local`, `local-gate`, and `tier sandbox`, inspecting step-number matches in context. The live callers needing edits are exactly the allowed files above. CLAUDE.md item 1 already cites the owner instead of naming step 3; its small citation clarification below meets the issue's explicitly named scope. Historical receipts in `items/` and `docs/operations/verifier-mutation.md` describe past runs and are retained. Item-lifecycle step 3 references elsewhere are not verification-step references.

Size estimate, 2026-12-04: about 180 changed lines across 9 files, based on the reference search and the existing timeline fixtures. This is an estimate, not a limit.

## External contracts

### Verification rules, owned by docs/agents/pull-requests.md

In Verification gates, replace the opening paragraph with:

> This section owns the order of the verification gates and what each one is. Other files cite it rather than restating it. The order originated in [decision 6847972415](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/440#issuecomment-6847972415) on issue #440. [Issue #711](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/711) removes the pre-PR local sandbox gate. The order is a governance choice; its saving is not measured.

Keep numbered steps 1 and 2 byte for byte. Delete step 3. Keep step 4 byte for byte, including its source number `4.`, B10 offline-image exclusion and merge-rule sentence. References to step 4 remain valid; do not renumber the surviving steps.

Replace the paragraph beginning `No local gate starts` with these paragraphs:

> A required hosted workflow is the gate for a test suite it runs in full. Do not repeat that suite locally as a pre-PR gate. Step 1 focused tests, rule 8 cold review, plan acceptance commands and any check that no required hosted workflow runs remain required. The B10 offline image test remains outside the hosted `.NET verification` check; step 4 names its workflow.
>
> No local gate starts while a review round is open on the same source. A review round is open from the moment its inputs are frozen under rule 5 until its complete report arrives. Authored changes before or after the pull request opens need the cold-review coverage rule 8 requires. Step 4 remains the verification gate on the final head.

In the final paragraph replace only `Steps 1 and 3 apply` with `Step 1 applies`. Preserve its complete path list, rule 13 citation and documentation-check requirement.

### Citing files

Make only these literal changes outside the owning rule:

- In factory.md's stacked continuation, replace `It then runs step 3 of "Verification gates" where that section applies it, pushes S's branch` with `It then applies docs/agents/pull-requests.md "Verification gates", pushes S's branch`. Preserve the surrounding rebase, force-with-lease, review and merge requirements.
- In CLAUDE.md item 1 replace `Run the verification gates in the order docs/agents/pull-requests.md "Verification gates" sets` with `Apply docs/agents/pull-requests.md "Verification gates" for the required checks and their order`. Preserve the rest of the item.
- In control-session's cited bullet replace the whole bullet with `- Apply docs/agents/pull-requests.md "Verification gates" when directing verification.`
- In dotnet-verification.md replace `These options give partial runs, for quicker feedback or, with \`--tier sandbox\`, for the pre-PR local gate, and never replace the full gate:` with `These options give partial runs for quicker feedback and never replace the full gate:`. Replace `It is the pre-PR local gate defined in [Verification gates](../agents/pull-requests.md#verification-gates), which is where the rule lives.` with `Required verification follows [Verification gates](../agents/pull-requests.md#verification-gates).`
- In verify-dotnet.sh's sandbox help line, remove only ` The pre-PR local gate of docs/agents/pull-requests.md "Verification gates".`. Preserve `cgroup v2 memory files.` and every tier, filter, exclusion and execution behavior.
- In implement-plan Timeline record's second paragraph, delete the sentence beginning `Pass \`--local-gate not-applicable\``. Replace the next two sentences, beginning `Put its output` and `State any exit 3`, with `Put its output under the self-review record's "Timeline record" line, as this session's block.` Preserve all evidence collection, per-session block ownership and no-output-commit instructions. The test's exact `SKILL_SECTION` literal must match the resulting skill text.

### Timeline command

The new usage text is exactly:

```text
Usage: scripts/timeline/render.sh --branch <name> --log <file> [--summary <file>]... [--git-range <base>..<head>] [--comments <file>]... [--reviews <file>]... [--jobs <file>]... [--since <UTC>]
```

Remove `--local-gate` from recognized options. Its former values `required`, `not-applicable` and `earlier-session`, an unknown value, duplicate occurrences and a missing value are now ordinary invalid option input: exit 2, empty stdout, and the usage text plus newline on stderr. Do not silently accept the retired option.

For every otherwise valid invocation, write the same timeline block as before except omit the whole `pre-PR local gate: ...` line. Return 0 and empty stderr whether sandbox events exist, are incomplete, or belong outside the selected branch/window. Remove the exit-3 path and its diagnostic. Preserve all existing malformed-input rejections with exit 2 and their existing messages, except the old local-gate value-specific message becomes the usage message.

Keep log JSON schema and vocabulary, sandbox/full/docs command events, event pairing, session and branch windows, source counts, sorting, escaping, summaries and GitHub/git evidence unchanged. Missing evidence still appears through the existing `event log: missing`, `Rows:` and blank-duration fields; success from this renderer does not assert that verification passed.

## Requirements

1. WHEN a session follows Verification gates, THEN no mandatory local sandbox suite runs before PR publication; focused tests, cold review, plan acceptance commands, checks outside required hosted coverage and final-head hosted verification remain required as specified above.
2. WHEN a stacked branch becomes eligible for publication or a tool consults a citing file, THEN it follows the owning section without a stale step-3 mandate or duplicated governance rule.
3. WHEN a valid timeline input lacks a completed sandbox pair, THEN rendering succeeds with the retained evidence fields and no obsolete gate-status line; a missing log is not converted into fabricated timing evidence.
4. WHEN a valid timeline contains historical sandbox/full/docs events or mixed sources, THEN every retained row, count, duration, window and escape is unchanged apart from the removed declaration line.
5. WHEN the retired flag or another invalid input is supplied, THEN the exact rejection contract above applies; an invalid input never produces a timeline block.
6. WHEN sandbox help or verification documentation is read, THEN it describes an available partial-run tier without declaring a mandatory pre-PR gate. The script's runtime behavior remains unchanged.

## Invariants and safety rules

The governing constraints remain AGENTS.md GOVERNANCE, Code Review Rules, and docs/agents/pull-requests.md rules 1 to 10. No workflow dispatch is authorized by this plan. Hari merges this PR. No Azure, Kafka or librdkafka behavior is introduced or changed, so no new external behavior verification is needed.

Existing timeline cases remain. Update their literal expected values only for the expressly changed CLI/output contract; preserve every unrelated assertion and boundary. The old successful declaration cases become retired-option rejection cases, retaining their inputs. Do not delete or skip cases, weaken invalid-input checks, or change event-pairing behavior. The implementation notes identify each expectation change and its requirement. Code Review Rules still apply to review of these test changes.

For any fixture rejected by a new check, follow plan-pr "Plan rules" rule 2: change the fixture while keeping every assertion and exercised boundary, or, when invalid input is its purpose, retain that input and use exactly the expected values specified here. This never permits removing a case, loosening an assertion or changing a check.

## Test map

All timestamps and durations below are synthetic fixture values, not workload measurements. Existing fixture durations must be recomputed by script when editing expectations.

| Requirement | Check/test | Inputs and literal expectations |
|---|---|---|
| 1 | `verification_contract` temporary comparison | Compare the base and candidate owning section. Steps 1, 2 and 4 and the final path list are byte-identical; old step 3 is absent; new paragraphs and opening paragraph match the literal text above. |
| 2 | `verification_references` temporary comparison | Compare each exact citation replacement above and inspect the bounded reference search. No live instruction names the removed sandbox step. The rest of each section is unchanged. |
| 3 | `render_missing_log`, `render_empty`, `render_log_empty_file`, `render_log_other_branch` | Retain original inputs; status 0, stderr empty, no `pre-PR local gate:` line. Preserve exact missing/empty/wrong-branch markers, row counts and existing rows. `render_empty` retains the complete original no-row block minus that one line. |
| 3, 4 | `render_gate_boundaries` | Keep every existing case. At synthetic 10:00:00 start and 10:01:00 end, full/pass, sandbox/fail and sandbox/stop pairs show `60`; an unpaired start or end has blank seconds. A `--since` of 10:00:30 excludes the start and leaves the end's seconds blank; another branch leaves no log rows. Every valid case returns 0, stderr empty, with no gate declaration. |
| 4 | `render_full`, `render_since`, session/window tests, hook and jobs tests | Keep exact existing fixtures and output equality, removing only the declaration line and obsolete option arguments. Session-start same-second and line-order cases now exit 0 with empty stderr while preserving their original row/window assertions. Retain full mixed-source output, including historical gate rows. |
| 5 | `render_empty_declared`, `render_gate_declared`, `render_bad_inputs` | Retain former declaration inputs and assert exit 2, empty stdout and new usage plus newline. Cover each old value, `maybe`, duplicate flag and missing value. Preserve all unrelated invalid-input cases and messages. |
| 2, 4 | `skill_section`, `template_line`, `vocabulary_header`, event serialization tests | Exact skill literal matches the specified edit; template line and event vocabulary remain byte-identical to the base expectations. |
| 6 | existing `scripts/test-verify-dotnet.sh` suite and help comparison | Existing sandbox filtering, partial-run and exclusion tests pass unchanged. `--help` exits 0; its output differs only by the specified obsolete sentence deletion. |

## Deployment assumptions

None. The timeline tools run locally over synthetic fixtures; no container, live service, external dataset or deployed runtime behavior is assumed. Hosted workflow source establishes which suites it invokes, not that a future run has passed. The final-head checks remain mandatory under the existing merge rule.

## Acceptance commands and evidence

Run these from the implementation checkout, retaining outputs outside the repository:

1. `node --test scripts/tests/timeline.test.mjs`: passing timeline tests, with only the pre-existing root-only unreadable-file skip permitted by that existing test.
2. `bash scripts/test-verify-dotnet.sh`: unchanged stub-based script suite passes; no full .NET suite is required by this acceptance command.
3. `./scripts/verify-dotnet.sh --help`: exact help comparison from the test map; no .NET invocation.
4. `npm run check:docs`: completed advisory scan and warning dispositions under docs/agents/pull-requests.md rule 8. Install locked dependencies with `npm ci --ignore-scripts` if absent.
5. `git diff --check`: no whitespace errors. Run temporary comparison scripts for `verification_contract` and `verification_references`, the nine-path allowlist and unchanged workflow/tier/event contracts. Keep scripts and output outside the repository.
6. `rg -n --hidden -g '!.git/**' -g '!items/**' -g '!results/**' 'pre-PR local|local-gate|Verification gates|tier sandbox' .agents CLAUDE.md docs scripts`: inspect remaining hits as historical rationale, intentional negative tests, available tier documentation or valid citations. This is not a zero-hit assertion.

The implementer follows docs/agents/pull-requests.md "Verification gates" and rule 8 at their applicable approved versions. Acceptance here does not waive current governance while this PR is pending. Required hosted final-head CI and Codex review remain separate evidence; record their links and reviewed SHA in the PR under the existing rules.

## Bounds and plan-check questions

The changed-file inventory and replacement sites are fixed by this plan. Authority reads retain their exemption under AGENTS.md "Before opening a pull request" rule 11. For discovered reference or documentation-warning dispositions within the allowed paths, the workload bound is 20 root causes, a planning policy choice dated 2026-12-04; exhaustion action: `push -wip and hand off to the next session`. Outside-file documentation warnings follow rule 8's blanket disposition and do not consume that bound. Existing cold-review budgets and plan-check caps are unchanged; refer to their owning rules rather than resetting them. Other runtime-sized work follows rule 11.

(a) Runtime-sized work is the reference/warning disposition set just bounded. The executable suites are the fixed commands above; no mutation, live-run or expanding investigation is planned.
(b) The plan is not stricter than the issue's scope or retained gates. It pins the removal's observable timeline contract and the minimal consistent caller changes; it preserves checks the issue retained.
(c) No test needs code or data outside `main` and this PR. CLI fixtures are local synthetic inputs, and workflow coverage is checked against its current source. No unresolved deployment assumption is deferred.

## Sources

All repository sources below were read at the base commit named above:

- `docs/agents/pull-requests.md`, Verification gates, lines 60 onward: existing order, applicability and exclusions.
- `docs/agents/factory.md`, Authority reads, Outcome responsibility and Item lifecycle, especially lines 127 to 136: planning authority, stacked continuation and plan/check protocol.
- `docs/blueprint.md`, ADR-018 and ADR-023: tool/review and live-run authority remain unchanged.
- `.agents/skills/implement-plan/SKILL.md`, Timeline record; `.agents/skills/control-session/SKILL.md`, line 82; `CLAUDE.md`, Before opening a pull request item 1: affected guidance.
- `scripts/verify-dotnet.sh`, lines 7 to 25 and 75 to 78; `docs/engineering/dotnet-verification.md`, lines 48 to 69: help, tier filtering and partial-run description.
- `.github/workflows/dotnet-verification.yml`, lines 21 to 63 and 120 to 166: all project/shard jobs and aggregate check; `.github/workflows/b10-offline-image.yml`, lines 3 to 12 and 37 to 57: separate manual image test.
- `scripts/timeline/render.mjs`, lines 13 to 27, 194 to 225 and 353 to 442; `scripts/timeline/event.sh`, lines 18 to 26 and 58 to 65; `scripts/tests/timeline.test.mjs`, rendering, input and text tests: CLI, event and output contracts.
- `scripts/test-verify-dotnet.sh`, sandbox and help cases; `docs/engineering/documentation-checks.md`: acceptance commands and warning semantics.

## Open questions for Hari

None.

## Stop rule

Apply docs/agents/factory.md "Item lifecycle" step 3: "the implementer stops and hands off under AGENTS.md GOVERNANCE \"Handoffs\" when it needs to change a contract, a requirement or the scope." Apply AGENTS.md "Before opening a pull request" rule 11 to runtime-sized work and docs/agents/pull-requests.md rule 8 to cold-review budget exhaustion. No new approval, dispatch, retry or merge authority is supplied by this plan.
