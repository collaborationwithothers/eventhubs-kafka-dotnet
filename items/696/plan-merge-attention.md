# Merge attention contract-grade plan

Revision: 2. Base commit: `main` at `51af6c28b497a3250365f72c9887fb8380fc3dff`.

This plan covers one pull request, `merge-attention`. It makes Hari's merge of a Hari-only path rest on a short written summary that he reads, instead of on a diff he has said he does not read, and it records, for each kind of change that can weaken a guard, which automated gate catches it and where none does. It adds no path to the agent-mergeable list, because Hari's confirmed decisions on issue #618 keep every protected path Hari-only; whether to change that is open question Q1.

## 1. What changed

Revision 2. Changes since revision 1 (commit `402dd2bbda2af9827cfca2a87d7c957f92a7a53c`), applying [check 7436062387](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/696#issuecomment-7436062387):
- Finding 1: the C6 row on identity and network names `tests/terraform/` as the place of the Terraform assertions, which no pattern protects, for every root. D2 follows.
- Finding 2: the C6 row on expected outcomes records the SHA-256 test of `scenarios/C03/expected.yaml`.
- Finding 3: the C6 row on governance text lists everything the docs advisory check reports.
- Finding 4: section 9 cites decision 7254198157 for why workflows and verifier tests are Hari-only, with the check's literal text.
- Finding 5: C1 and R4 require the summary line to state gate results before auto-merge or before the pull request is left for Hari; test T12 checks it.
- The check's P2 `apply in implementation` becomes change C8 (the section list on line 3 of docs/agents/factory-implementation.md).
- C7's reason text no longer calls the asserts it found dispatch-only, following the check's non-blocking note.
- Section 2 reads the issue's `updated_at` as the issue's, not the body's.

Findings 1, 2, 3 and 5 change C6 or C1, which are contract wording, so this revision needs a new check (docs/agents/factory.md "Item lifecycle" step 1). Open questions Q1 to Q3 are unchanged.

## 2. Goal and authority

Goal: make the part of the merge gate that Hari performs real, by giving him a summary short enough to read, and make the automated part visible, by listing what each automated gate covers and what no gate covers. Velocity follows from a faster Hari merge, not from removing his merge.

Authority, in creation order:

1. [Issue body](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/696), author `haripraghash-bot` (`MEMBER`); the body was read again at revision 2 and is unchanged (the issue `updated_at` moves with each comment). It records Hari's statements that he reads neither plans nor pull request diffs, and proposes four points: (1) ordinary protected-path changes become agent-mergeable, "Which paths is for the plan to propose and Hari to decide"; (2) changes to Azure-reaching workflows, identity, network and agent-limit scripts carry "a plain-language risk summary of at most five sentences at the top of the pull request description", and Hari's merge "means he read that summary, not the diff"; (3) verdict pull requests carry "a two-to-three-sentence summary of what will be published under Hari's name"; (4) the plan "names which automated gate covers each kind of guard weakening, and lists any kind no gate covers as a gap". Paths: AGENTS.md, docs/agents/factory.md, CLAUDE.md, the ruleset. Only Hari merges.
2. [Decision 7407772422](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/696#issuecomment-7407772422), 2026-12-04T09:45:23Z, author `haripraghash-bot` (`MEMBER`). It adopts the control session's recommendation as "proposed direction" and states that "The plan, its check and Hari's merge decide the final design." It carries no thumbs-up line and relaxes nothing now. Its points, as this plan uses them:
   - Point 1: the question is "which few things deserve Hari's attention, and how to make that attention real: short enough that he reads it". Carried by C1 to C4.
   - Point 2: deterministic rules first, no model. High risk goes to Hari as a short summary; "Everything else: agents merge on the automated gates." The first half is carried by C1. The second half is Q1, because it conflicts with confirmed decisions on #618 (below).
   - Point 3: a model later, in one narrow role. Deferred (section 13). Its example, `src/Parchwell.Verifier/Judge/ConsumerJudgement.cs`, does not exist on the base commit (`ls src/Parchwell.Verifier/Judge/` lists eight files, none of that name), and it is not "in an ordinary path": every path matching `Parchwell.Verifier*/` is protected (`.github/CODEOWNERS` line 16; docs/agents/factory-implementation.md "Ruleset", row "Required reviewers").
   - Point 4: decisions follow the same rule; shrink the thumbs-up list. Q2.
   - Point 5: Hari keeps reading a two-to-three-sentence summary of each verdict before it publishes. Carried by C1 and C2.
   - Point 6: a kind of weakening with no gate stays with Hari until one exists. Carried by C6.

`python3 scripts/decision-log.py --issue 696` lists this one decision (exit 0). The issue's other comments are a related-work note (7407704178, no decision heading, so evidence only) and the control action that started this session (7435836514).

Context, not authority here, because no decision on #696 links and adopts it (docs/agents/factory.md "Item lifecycle" step 3). Each is a decision by Hari confirmed by his thumbs-up, read 2026-12-05:

- [#618 decision 7242375979](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/618#issuecomment-7242375979) point 4 (thumbs-up 2026-11-28T16:37:42Z): "Everything the ruleset protects today stays Hari-only unless it is on the list. A path nobody thought of is then Hari's by default". "If a path on this list cannot be expressed, or the planner finds a listed path that holds a check or a public claim, it stays Hari-only and the plan says so; nothing is added to the list without a decision."
- [#618 decision 7253440818](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/618#issuecomment-7253440818) point 1 (thumbs-up 2026-11-29T08:57:47Z): "`src/Parchwell.Verifier/` stays Hari-only."
- [#618 decision 7254198157](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/618#issuecomment-7254198157) point 2 (thumbs-up 2026-11-29T10:05:52Z): "no path becomes newly agent-mergeable".
- [#687 body](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/687), "Rejected from the source proposals": "Letting agents merge changes under `scripts/`: it holds the decision log and the Codex mention guard that enforce agent limits."
- [#687 decision 7407680918](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/687#issuecomment-7407680918): this item "depends on #691". This plan removes no gate and adds no agent-mergeable path, so nothing here relies on a stronger plan check; the dependency matters only if Q1 is answered by adding paths.

Candidate selection: #696 has no split and no plan comment, so `plan-pr` plans the whole issue (docs/agents/factory.md "Item lifecycle" step 3). One coherent piece: one governance rule with its register. No split.

Implementing tool: no comment on the issue names one, so Claude Code (AGENTS.md "Implementer and reviewer"). Planning on `claude-opus-5-5`; implementation on `claude-sonnet-5-5` (CLAUDE.md "Model bindings").

Read on `main` at the base commit: AGENTS.md GOVERNANCE "Merge rule" (lines 46 to 59), "Code Review Rules" (lines 129 to 145), "Writing standards" (line 148); docs/agents/pull-requests.md in full; docs/agents/factory.md "Modes of work" (lines 29 to 42), "Item lifecycle" step 3, "Evidence pack" (lines 194 to 214); docs/agents/factory-implementation.md "Escalation" and "Ruleset" (lines 23 to 60); docs/agents/factory-control.md lines 8 to 32; `.github/pull_request_template.md`; `.github/CODEOWNERS`; `.github/workflows/dotnet-verification.yml`; `infra/scripts/lifecycle/check-offline.sh` lines 70 to 120; `scripts/dotnet-verification.proj` lines 40 to 58; `tests/Parchwell.ArchitectureTests/FoundationTests.cs` lines 20 to 100.

## 3. Scope

| Path | Change |
|---|---|
| `docs/agents/pull-requests.md` | rule 7, one appended passage (C1) |
| `.github/pull_request_template.md` | line 1, the opening comment (C2) |
| `AGENTS.md` | GOVERNANCE "Merge rule", the auto-merge paragraph (C3); "Writing standards", the first bullet (C4) |
| `docs/agents/factory.md` | "Modes of work", the Mode cell of two rows (C5) |
| `docs/agents/factory-implementation.md` | line 3, the section list (C8); "Escalation" item 1, one sentence replaced (C7); new section "Guard coverage" after "Ruleset" (C6) |

Size estimate (2026-12-05, from the literal texts below, not measured): about 40 changed or added lines in 5 files, of which about 33 are the new section.

Paths that must not change: CLAUDE.md, `.github/CODEOWNERS`, `.github/workflows/`, `scripts/`, `infra/`, `.claude/`, `.codex/`, `.agents/`, `skills-lock.json`, docs/blueprint.md, docs/agents/factory-control.md, docs/agents/antigravity.md, docs/engineering/, `items/` other than this plan file, `results/`, `scenarios/`, `src/`, `tests/`, `charts/`, and every line of the five files that section 5 does not name. In particular these stay as they are: the closed list of agent-mergeable paths (empty), the 15 required-reviewer patterns of "Ruleset", the conditions of GOVERNANCE "Merge rule", the thumbs-up rule of docs/agents/factory.md "Item lifecycle" step 3, the three-sentence summary rule of "Evidence pack", and the Jev section of docs/agents/factory-control.md.

The live `main-protection` ruleset does not change, so Hari has no settings step. The issue lists CLAUDE.md and the ruleset as paths; neither needs a change for this design, because neither holds a merge-attention rule or a guard list.

All five files are Hari-only paths (`/*.md`, `/docs/`, `/.*/` in "Ruleset"), so the pull request waits for Hari's merge, and under C1 it opens with its own `**For Hari:**` line.

## 4. External contracts

Markers other sessions and Hari read:
- The line prefix `**For Hari:**` as the first text of the description of a pull request that touches a Hari-only path and is not labelled `verdict`.
- The line prefix `**Publishes:**` as the first text of the description of a pull request labelled `verdict`.
- The section name docs/agents/factory-implementation.md "Guard coverage", cited by C1, C3 and C6.

No Kafka, librdkafka, Confluent.Kafka or Azure Event Hubs behaviour is relied on, so `plan-pr` "Plan rules" rule 1 has nothing to verify and no documentation tool was used. GitHub behaviour the plan states (required status checks, the required reviewers rule) is cited from docs/agents/factory-implementation.md "Ruleset" as recorded there, not re-verified. The plan adds no check, so rule 2 does not apply. No deployment assumption exists (section 10), so rule 3 does not apply. Rule 6 does not apply: no model evaluation.

## 5. Changes, with literal text

### C1. docs/agents/pull-requests.md, rule 7

Append to the end of rule 7, on the same line, after "If the change cannot be described in a few lines, split it.":

```
 A pull request that touches a Hari-only path (GOVERNANCE "Merge rule") and is not labelled `verdict` opens its description with a line that starts `**For Hari:**`, followed on that line by at most five plain sentences, in this order: what the change does; each kind in docs/agents/factory-implementation.md "Guard coverage" that the change touches and whether it weakens it, or `No guard is weakened.`; the worst plausible outcome if the change is wrong; which gates of that section ran on the recorded head, and each gap that section lists for a touched kind; and, where one exists, the strongest reason not to merge. A pull request labelled `verdict` opens its description with a line that starts `**Publishes:**`, followed by the three-sentence summary that its evidence pack or traced report carries (docs/agents/factory.md "Evidence pack"), word for word. Before each push that changes what such a line states, the session updates the line. Before it enables auto-merge or leaves the pull request for Hari's approval, the session updates the line to the results of those gates on the recorded head. Count the sentences by script (rule 4).
```

### C2. .github/pull_request_template.md, line 1

Replace:

```
<!-- Two or three plain sentences: what changed and why. A reader could stop here and still leave right. -->
```

with:

```
<!-- Two or three plain sentences: what changed and why. A reader could stop here and still leave right. A pull request that touches a Hari-only path, or is labelled `verdict`, opens instead with the `**For Hari:**` or `**Publishes:**` line of docs/agents/pull-requests.md rule 7. -->
```

### C3. AGENTS.md, GOVERNANCE "Merge rule", the paragraph that starts "An agent may enable auto-merge"

Replace:

```
The required reviewers rule then holds the merge until Hari approves, so his approval is his merge decision and the last step.
```

with:

```
The required reviewers rule then holds the merge until Hari approves, so his approval is his merge decision and the last step. That decision rests on the pull request's `**For Hari:**` or `**Publishes:**` line (docs/agents/pull-requests.md rule 7). His approval does not certify that he read the diff: the automated gates above are the content review, and docs/agents/factory-implementation.md "Guard coverage" lists what they do not cover.
```

### C4. AGENTS.md, "Writing standards", first bullet

Replace:

```
- Documents (README, ADRs, scenario write-ups, pull request descriptions) open with two or three plain sentences that a reader could stop after and still leave right.
```

with:

```
- Documents (README, ADRs, scenario write-ups, pull request descriptions) open with two or three plain sentences that a reader could stop after and still leave right. A pull request that touches a Hari-only path, or is labelled `verdict`, opens as docs/agents/pull-requests.md rule 7 sets instead.
```

### C5. docs/agents/factory.md, "Modes of work" table

In the row whose Work cell is `Verifier logic`, replace the Mode cell `Human-reviewed (protected path)` with `Hari-merged on its summary (protected path)`.

In the row whose Work cell starts `Every protected path:`, replace the Mode cell `Human-reviewed (Hari-only path)` with `Hari-merged on its summary (Hari-only path)`.

No other cell changes. The row `Expected outcomes, verdicts, results/` keeps `Human-only approval`.

### C6. docs/agents/factory-implementation.md, new section after "Ruleset" and before "Sequence to start the factory"

Insert, with one blank line before and after:

```
## Guard coverage

This section lists each kind of change that can weaken a guard of this repository, the automated gate that catches it, and whether that gate blocks a merge. A gate blocks only when it is part of a required status check in "Ruleset". Codex review and the cold review are required by GOVERNANCE "Merge rule" and docs/agents/pull-requests.md rule 8, but no workflow enforces them until the merge workflow of issue #17 exists, so they are listed as procedural. Hari's approval is not a gate here: under GOVERNANCE "Merge rule" it rests on the pull request's summary, not on the diff. Read on `main` at 51af6c28b497a3250365f72c9887fb8380fc3dff. Basis: [issue #696](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/696) and Hari's approval of its plan.

| Kind | Automated gate | Blocks a merge | Gap |
|---|---|---|---|
| An expected outcome, a verdict or a file under `results/` is edited | A SHA-256 test of `scenarios/C03/expected.yaml` in `tests/Parchwell.Scenarios.Tests/`, run by ".NET verification"; Codex review and the cold review, P0 ("Code Review Rules") | Yes for `scenarios/C03/expected.yaml` while its test is unchanged; no, procedural, for the rest | Only `scenarios/C03/expected.yaml` is checked, by a SHA-256 test in `tests/Parchwell.Scenarios.Tests/` that is not protected, so the same pull request can change it; no check runs on the other files |
| A `pull_request`, `pull_request_target` or `merge_group` trigger is added to a workflow that reaches Azure | `infra/scripts/lifecycle/check-offline.sh`, run by "Lifecycle verification": it rejects such a trigger on a workflow or job with `id-token: write` or an `azure/login` step, rejects a trigger other than `workflow_dispatch` on a job in the `parchwell-scenarios` environment, and pins the triggers of the workflows it names; Codex review, P0 | Yes | Azure access without `id-token: write` or `azure/login` is not detected. The checker is under `infra/scripts/`, which is not protected, so the same pull request can change it |
| Another workflow guard is weakened: an environment removed, a dispatch ref or a permission other than `id-token` widened, an OIDC subject changed | None beyond the checks in the row above; the cold review applies hard safety rules 8 and 9 | No, procedural | No check detects these changes |
| Identity scope, network exposure or a private endpoint is weakened under `infra/` | `terraform test` assertions in `tests/terraform/persistent/`, `tests/terraform/ephemeral/` and `tests/terraform/cluster/`, which each root's `tests` link points to, run by "Terraform verification"; Codex review, P0 | No: "Terraform verification" is not a required status check | `tests/terraform/` is not protected, so the same pull request can change the assertions of every root, the persistent one included |
| A test assertion is loosened, deleted or skipped | A skipped or not-run test fails the report validation in `scripts/dotnet-verification.proj` and `scripts/check-dotnet-matrix.py`, run by ".NET verification"; Codex review, P1 | Yes for a skipped or not-run test; no, procedural, for a loosened or deleted assertion | No check detects a loosened or deleted assertion |
| A NuGet package, project or assembly reference is added | `tests/Parchwell.ArchitectureTests/FoundationTests.cs` rejects a project outside the documented layout and a reference against the dependency rules; locked restore rejects a package missing from the lock files; Codex review, P1 | Yes for an undocumented project and a forbidden reference direction | No check rejects a new NuGet package; the lock files and the documented project list can change in the same pull request |
| A build guard is weakened: nullable, warnings as errors or analyzers | `FoundationTests.cs` asserts each project's effective `Nullable`, `TreatWarningsAsErrors` and analyzer settings, run by ".NET verification" | Yes for those properties | `NoWarn`, `#pragma warning disable`, `.editorconfig` severity changes and the deletion of an architecture test are not detected |
| Verifier judgement is loosened and its tests are changed to match | Mutation runtime qualification in ".NET verification" requires an assessment entry for each changed mutation input; mutation testing itself is accepted only by a run on `main` after merge (docs/agents/factory.md "Evidence pack") | Yes, for the assessment entry only | No gate judges the change before merge; the cold review checks predicates against the plan's test map, procedurally |
| An agent-limit script or hook is weakened: `scripts/decision-log.py`, `scripts/codex-mention-guard.py`, `.claude/hooks/`, `.claude/settings.json`, `.codex/hooks.json` | Unit tests of `scripts/decision-log.py`, run by ".NET verification" | Yes, while those tests are unchanged | The tests of the mention guard and of the hooks run in no workflow; tests can change in the same pull request |
| Governance text relaxes a gate or cap: AGENTS.md, CLAUDE.md, `docs/agents/`, skills | The cold review, against the rules on `main`; the docs advisory check, which is not a required status check, reports punctuation, undefined identifiers, duplicate definitions and broken local links only | No, procedural | No check compares a rule with the rule it replaces |
| `.github/CODEOWNERS` or this file's "Ruleset" changes | None | No | No check compares CODEOWNERS, "Ruleset" and the live ruleset |
| A secret, key, connection string, tenant ID or subscription ID is added | Codex security review; the cold review (hard safety rule 7) | No, procedural | No secret scanner runs in a workflow of this repository |
| A third-party skill pin changes: `skills-lock.json`, `.agents/skills/` | None | No | No check runs |
| A number that was not measured enters documentation | Codex review, P1; the cold review | No, procedural | No check runs |
| A Terraform version or module pin is weakened | `terraform init -lockfile=readonly` and tflint, run by "Terraform verification" | No: not a required status check | Not required for merge |

A protected path joins the closed list of agent-mergeable paths in "Ruleset" only by Hari's decision. A plan that proposes one names each kind above that a change to that path can carry, and shows a gate that blocks a merge for each. A kind whose gate is procedural, or that has none, keeps the path Hari-only until such a gate exists. A pull request that adds, removes or changes a gate listed here updates this table in the same pull request.
```

### C8. docs/agents/factory-implementation.md, line 3

Replace:

```
standing approval, the #138 entry, the pull request record, escalation, the ruleset and the start sequence.
```

with:

```
standing approval, the #138 entry, the pull request record, escalation, the ruleset, guard coverage and the start sequence.
```

### C7. docs/agents/factory-implementation.md, "Escalation" item 1

Replace:

```
Rules that paths cannot express are checked by a required status check: new NuGet packages, and changes to assertions in tests.
```

with:

```
No required status check rejects a new NuGet package or a loosened or deleted test assertion; Codex review and the cold review flag both ("Code Review Rules"), and "Guard coverage" below records the gap.
```

Reason: the replaced sentence is false on the base commit. `.github/workflows/dotnet-verification.yml` and `scripts/verify-dotnet.sh` contain no step that inspects package additions or assertion text (`git grep -n -i 'nuget\|PackageReference\|assert' -- .github/workflows scripts/verify-dotnet.sh scripts/check-dotnet-matrix.py` finds only Python version, secret-presence and value asserts in workflow shell steps, including two Python version asserts in `dotnet-verification.yml`, and a locked-restore flag in `b10-offline-image.yml`; none inspects packages or test assertions). The only test-report rule is the rejection of failed, skipped and not-run tests (`scripts/dotnet-verification.proj` lines 42 to 44 and 56). AGENTS.md GOVERNANCE "Truth and verification" requires the correction. Issue #683 plans the missing check; when it lands, it updates both this sentence and the "Guard coverage" row under C6's last sentence.

## 6. Requirements

- R1. WHEN a pull request touches a Hari-only path and is not labelled `verdict`, THEN its description's first line starts `**For Hari:**` and carries at most five sentences in the order C1 sets.
- R2. WHEN a pull request is labelled `verdict`, THEN its description's first line starts `**Publishes:**` and carries the evidence pack's or traced report's three-sentence summary word for word.
- R3. WHEN a pull request touches no Hari-only path, THEN neither line is required and AGENTS.md "Writing standards" applies unchanged.
- R4. WHEN the text of a pushed change alters what a `**For Hari:**` or `**Publishes:**` line states, THEN the session updates that line before the push. WHEN the session enables auto-merge or leaves the pull request for Hari's approval, THEN the line states the gate results on the recorded head.
- R5. WHEN Hari approves a pull request that touches a Hari-only path, THEN AGENTS.md states that the approval rests on the summary and does not certify a reading of the diff.
- R6. WHEN a plan proposes adding a protected path to the agent-mergeable list, THEN it names each "Guard coverage" kind that path can carry and a blocking gate for each; WHEN any such kind has only a procedural gate or none, THEN the path stays Hari-only.
- R7. WHEN a pull request adds, removes or changes a gate that "Guard coverage" lists, THEN it updates that table in the same pull request.
- R8. WHEN the implementing pull request merges, THEN docs/agents/factory-implementation.md "Escalation" no longer claims a required status check for new NuGet packages or assertion changes.
- R9 (failure path). WHEN the implementer finds that a fact in a C6 row is false on the `main` it builds on, THEN it stops and hands off under section 16, because C6 is contract wording.

## 7. Test map

No code changes, so the tests are scripted checks on the pull request's head, run as section 12's commands.

| Requirement | Check | Input | Expected |
|---|---|---|---|
| R1, R2, R4 | T1: `grep -c -F '**For Hari:**' docs/agents/pull-requests.md` and `grep -c -F '**Publishes:**' docs/agents/pull-requests.md` | head | `1` and `1` |
| R1 | T2: the C1 passage contains `at most five plain sentences` | head | `grep -c -F 'at most five plain sentences' docs/agents/pull-requests.md` prints `1` |
| R3 | T3: the C4 bullet keeps its first sentence unchanged | head | `grep -c -F 'open with two or three plain sentences that a reader could stop after and still leave right. A pull request that touches a Hari-only path' AGENTS.md` prints `1` |
| R5 | T4: C3 present | head | `grep -c -F 'His approval does not certify that he read the diff' AGENTS.md` prints `1` |
| R6, R7 | T5: section and rules present | head | `grep -c -x '## Guard coverage' docs/agents/factory-implementation.md` prints `1`; `grep -c -F 'keeps the path Hari-only until such a gate exists' docs/agents/factory-implementation.md` prints `1`; `grep -c -F 'updates this table in the same pull request' docs/agents/factory-implementation.md` prints `1` |
| R6 | T6: the table has 15 data rows | head | a script counts lines in the section that start with `| ` after the separator row: `15` |
| R8 | T7: the false sentence is gone | head | `grep -c -F 'checked by a required status check: new NuGet packages' docs/agents/factory-implementation.md` prints `0` |
| C5 | T8: mode cells | head | `grep -c -F 'Hari-merged on its summary' docs/agents/factory.md` prints `2`; `grep -c -F 'Human-reviewed' docs/agents/factory.md` prints `0` |
| C2 | T9: template | head | `grep -c -F '**For Hari:**' .github/pull_request_template.md` prints `1` |
| Scope | T10: changed files | `git diff --name-only --merge-base origin/main HEAD` | exactly the five files of section 3 |
| R4 | T12: the gate-results sentence | head | `grep -c -F 'updates the line to the results of those gates on the recorded head' docs/agents/pull-requests.md` prints `1` |
| C8 | T13: section list | head | `grep -c -F 'the ruleset, guard coverage and the start sequence.' docs/agents/factory-implementation.md` prints `1` |
| Invariants | T11: unchanged files | `git diff --quiet --merge-base origin/main HEAD -- CLAUDE.md .github/CODEOWNERS .github/workflows scripts infra docs/agents/factory-control.md` | exit 0 |

## 8. Invariants and safety rules

- No gate, cap, required check, required-reviewer pattern or merge condition is removed or relaxed. Every protected path stays Hari-only.
- The summary lines add text for Hari; they replace no automated gate and no review.
- Hard safety rules 1 to 12 are untouched. No workflow, script, infrastructure or identity file changes.
- Each new rule is stated once: the summary rule in docs/agents/pull-requests.md rule 7, the register and its admission rule in docs/agents/factory-implementation.md "Guard coverage". AGENTS.md, the template and factory.md cite them.
- ASCII punctuation only, no em or en dashes (AGENTS.md "Writing standards").

## 9. Evidence on the velocity problem

Counted by script on 2026-12-05 (the script in section 17, run as `python3 classify.py 2026-11-05` in a full clone at the base commit; it classifies the files of each first-parent merge on `main` by the 15 required-reviewer patterns): of 211 merges since 2026-11-05, 175 touched a protected path. The categories touched most often were verifier tests (74 merges), `.github/workflows/` (65), docs/agents/ (29), verifier source (23) and skills (22). In 35 merges the only protected category was `.github/workflows/`, and in 29 it was verifier tests. Both are Hari-only today because the 15 required-reviewer patterns cover them (`/.*/` and `Parchwell.Verifier*/`), which Hari kept by #618 decision 7254198157 point 1, leaving no path newly agent-mergeable (point 2). An earlier #618 decision, 7240549272 point 5, had let a workflow that does not reach Azure leave the Hari-only list; 7254198157 replaced that outcome. So the paths that would cut most waiting are those with the weakest automated coverage in C6 (rows on workflow guards and verifier judgement). That is the evidence behind Q1's recommendation.

## 10. Deployment assumptions

None. The change is documentation that sessions read; nothing is deployed.

## 11. Plan-check questions

- (a) Steps whose effort scales with a number unknown at planning time: none. The register has a fixed 15 rows; the implementer writes the literal texts.
- (b) Where the plan is stricter than its parent: no parent plan exists. Against the issue body, the summary in C1 applies to every pull request that touches a Hari-only path, not only to the four kinds the issue names, because Hari merges all of them and reads none of their diffs. The verdict summary reuses the evidence pack's three sentences instead of adding a second summary; three is inside the issue's two to three.
- (c) Checks that depend on code or data neither on `main` nor in the pull request: none. Each C6 row was checked against the base commit (section 2 lists the files read); check 7436062387 found three rows wrong at revision 1, corrected in revision 2 with its literal texts.

## 12. Acceptance commands

Run on the pull request head after `git fetch origin main`:

1. The checks T1 to T13 of section 7, each printing its expected value. Evidence: their output in the PR implementation notes.
2. `npm run check:docs`. Evidence: no new warning in a changed file, or a disposition under docs/agents/pull-requests.md rule 8.
3. An ASCII scan of the five changed files: `LC_ALL=C grep -n -P '[^\x00-\x7F]' <files>` prints nothing.
4. A sentence count of the pull request's own `**For Hari:**` line, by script: at most 5.

docs/agents/pull-requests.md "Verification gates" step 1 does not apply: no file under `src/` or `tests/`, no build file. The hosted ".NET verification" check runs as the pre-merge gate.

## 13. Deferred work

- D1. A model that adds escalations (decision 7407772422 point 3). Not on the verdict path. The trial's entry condition in docs/agents/factory-control.md "Deferred: Jev" counts spot-check labels that do not exist; comment 7407704178 proposes other label sources (escapes, reverts, review findings). Responsible: Hari decides whether an item opens (Q3). No workload, no gate blocked.
- D2. Checks that would close C6 gaps: a check for new NuGet packages and assertion changes is planned in #683; running the mention-guard and hook tests in a required workflow, and protecting `infra/scripts/lifecycle/check-offline.sh` or the Terraform tests under `tests/terraform/`, have no issue. Optional, not on the verdict path: no published result depends on them today. Responsible: proposals on their issues, Hari decides. Completion evidence: the gate exists and its C6 row changes to blocking under C6's last sentence.

## 14. Sources

- Issue #696 body and decision 7407772422 (section 2).
- #618 decisions 7242375979, 7253440818, 7254198157, with Hari's thumbs-up reactions read 2026-12-05 through the REST reactions route.
- #687 body and decision 7407680918.
- Files on `main` at `51af6c28b497a3250365f72c9887fb8380fc3dff`, as listed at the end of section 2.

## 15. Open questions for Hari

- Q1. Add any protected path to the agent-mergeable list? The issue's point 1 and decision 7407772422 point 2 ("Everything else: agents merge") propose it. Your confirmed decisions on #618 say no path becomes agent-mergeable, and that a path holding a check or a public claim stays with you. docs/agents/factory.md "Modes of work" gives each protected path its reason: a public claim, a check or path list that gates an agent's own merge, or a long-lived decision. Recommendation: no path now. Under C6, the paths that would save most waiting (workflows, verifier tests) have the weakest automated gates, so admitting them would remove the only gate on several kinds. Revisit a path when its C6 rows show blocking gates. If you choose paths, the plan is revised to add them, with their ruleset patterns and your settings step.
- Q2. Decision 7407772422 point 4, shrinking the thumbs-up list and widening the control session's own decisions, is a separate contract (docs/agents/factory.md "Item lifecycle" step 3 and the `control-session` skill's "Act or ask"). Recommendation: a separate issue under #687, not this pull request.
- Q3. Open an item for D1, the label source for a future escalation model? Recommendation: not now. Escapes are not yet labelled (docs/agents/factory.md "Escapes": "The label does not exist yet"), so no label source exists to judge a model against until #17 lands.

## 16. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract (section 4), a requirement (section 6), a literal text of section 5, or the scope (section 3), including when R9 applies.

## 17. Appendix: merge classification script

The script behind section 9. It reads only local git history.

```python
import subprocess,re,fnmatch,collections,sys
since=sys.argv[1]
def sh(*a): return subprocess.run(a,capture_output=True,text=True,check=True).stdout
merges=sh('git','log','--first-parent','--merges','--since',since,'--format=%H %s','origin/main').splitlines()
def cats(p):
    c=[]
    if p.startswith('docs/') and not p.startswith('docs/operations/'):
        sub=p.split('/')[1]; c.append('docs/'+sub)
    if re.match(r'^\.[^/]+/',p):
        if p.startswith('.github/workflows/'): c.append('.github/workflows')
        elif p.startswith('.github/'): c.append('.github/other')
        elif p.startswith('.agents/skills/') or p.startswith('.claude/skills/'): c.append('skills')
        else: c.append(p.split('/')[0])
    if '/' not in p and p.endswith('.md'): c.append(p)
    if p=='skills-lock.json': c.append(p)
    if p.startswith('infra/persistent/'): c.append('infra/persistent')
    if re.match(r'^infra/ephemeral/(identity|network)[^/]*\.tf$',p): c.append('infra/ephemeral id/net')
    if p.startswith('scripts/'): c.append('scripts/'+p.split('/')[1])
    if p.startswith('results/'): c.append('results')
    if p.endswith('expected.yaml'): c.append('expected.yaml')
    if re.search(r'(^|/)Parchwell\.Verifier[^/]*/',p):
        c.append('verifier-tests' if p.startswith('tests/') else 'verifier-src')
    if re.match(r'^Directory\.[^/]*\.props$',p): c.append('Directory.props')
    if re.search(r'\.sln[^/]*$',p) or p.endswith('.csproj'): c.append('sln/csproj')
    return c
total=0; prot=0; per=collections.Counter(); only=collections.Counter()
for line in merges:
    h,s=line.split(' ',1)
    files=sh('git','diff','--name-only',h+'^1',h).split()
    total+=1
    cs=set(x for f in files for x in cats(f))
    if cs:
        prot+=1
        for x in cs: per[x]+=1
        if len(cs)==1: only[next(iter(cs))]+=1
print(f'merges since {since}: {total}; touching protected: {prot}')
print('PRs touching category:'); [print(f'  {v:3d} {k}') for k,v in per.most_common()]
print('PRs whose ONLY protected category is:'); [print(f'  {v:3d} {k}') for k,v in only.most_common()]
```
