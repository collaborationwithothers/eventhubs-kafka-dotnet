# Merge autonomy contract-grade plan

Revision: 2. Base commit: `main` at `51af6c28b497a3250365f72c9887fb8380fc3dff`.

This plan covers one pull request, `merge-autonomy`, four follow-up items it opens under issue #687, and one comment on issue #17. It writes down which protected paths agents may merge on automated gates alone, which gate each one needs first, and which paths stay with Hari. No path becomes agent-mergeable in this pull request, because no automated gate today meets the bar the plan sets; the follow-up items build those gates, and a later small pull request admits each class once its gates exist.

## 1. What changed

Revision 2. Changes since revision 1 (commit `46b787d4bbefb74cfb9ba19063680a5b246494de`), applying [check 7436485841](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/696#issuecomment-7436485841):
- Finding 2: `/docs/research/` moves from A4 to H1, under [#618 decision 7242812866](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/618#issuecomment-7242812866) point 2, now cited in sections 2 and 4.
- Finding 3: C1 gains a gap list ("Kinds only G1 covers"). `/Directory.*.props` moves from A1 to H2, because `Directory.Packages.props` pins the client under test and `Directory.Build.props` sets the repository-wide build guards, `RestorePackagesWithLockFile` included. G4 becomes an allowlist: it rejects every change to a `.csproj` or `*.sln*` file except listed reference changes, which covers a dropped compile item in the verifier test project. Q1 names all six mutation-gate modules.
- Finding 4: C1 and Q1 state that Hari's per-plan `## Approval` and the control session's scope-match control action stay for every admitted class (GOVERNANCE "Merge rule", third bullet).
- Finding 5: C5 adds a comment on #17 carrying G1's acceptance, with R5 and T12 extended.
- P2-a: C3 uses the check's literal text; T8 follows. P2-b: section 9 follows the new A1. P2-c: C1's admission paragraph names the other statements an admission must update.
- The check's note on F1: section 2 states that F1's authority is Hari's approval of this plan.

These change C1, C5 and R5, which are contract wording and scope, so this revision needs a new check (docs/agents/factory.md "Item lifecycle" step 1).

Revision 1 was a new plan. It replaces the rejected merge-attention plan (`items/696/plan-merge-attention.md` at `d6eb37c621f8ec147cdeb59b3e110abf164fafa1`), which [decision 7436287725](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/696#issuecomment-7436287725) point 1 rejected. It is a new plan with a new name, not a revision of that one, because its goal changed (decision 7436287725 point 2). The rejected plan's guard facts that checks 7436062387 and 7436164289 verified are reused where they still hold on the base commit, and are cited to those checks.

## 2. Goal and authority

Goal (decision 7436287725 point 2): agents merge on their own wherever the automated checks are strong enough. The plan names each kind of change, the automated gate that must exist and pass before agents may merge it, the work needed to strengthen each gate that is not strong enough, and what stays with Hari.

Authority, in creation order. `python3 scripts/decision-log.py --issue 696` lists both decisions (exit 0).

1. [Issue body](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/696), author `haripraghash-bot` (`MEMBER`), issue `updated_at` 2026-12-05T10:13:32Z. It records Hari's statements that he reads neither plans nor pull request diffs, so the gates that review content are the automated ones. Its proposal point 1: "Ordinary protected-path changes become agent-mergeable on the automated gates of GOVERNANCE "Merge rule" ... Which paths is for the plan to propose and Hari to decide." Point 4: the plan "names which automated gate covers each kind of guard weakening, and lists any kind no gate covers as a gap." Paths: AGENTS.md, docs/agents/factory.md, CLAUDE.md, the ruleset. Only Hari merges.
2. [Decision 7407772422](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/696#issuecomment-7407772422), 2026-12-04T09:45:23Z: a proposed direction, "The plan, its check and Hari's merge decide the final design." Point 2 (deterministic rules first; high risk to Hari; "Everything else: agents merge on the automated gates") is carried by C1's class table. Point 3 (a model later) is D1. Point 4 (shrink the thumbs-up list) is D2. Point 5 (Hari reads each verdict summary) is carried by class H1. Point 6 (a kind with no gate stays with Hari until one exists) is carried by C1's bar and admission rule. Its point 1 and the summary-line direction of the issue body's points 2 and 3 are replaced by decision 7436287725 point 1 ("Option (a), a summary line for Hari on each pull request, is dropped").
3. [Decision 7436287725](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/696#issuecomment-7436287725), 2026-12-05T10:13:19Z, Hari's words given in chat: "option a is pointless when I dont read the PR or the plans" and "yes go ahead. if automated checks are not strong enough we need to strengthem them for autonomy". Points: (1) the merge-attention plan is rejected; (2) re-plan for agent autonomy in merging, naming each kind of change, its gate, the strengthening work and what stays with Hari; (3) where a gate is not strong enough, the plan strengthens it "as ordered pull requests or as named follow-up items under #687"; (4) pull requests labelled `verdict` stay with Hari. It "changes no gate and adds no agent-mergeable path", and requires the plan to state whether it supersedes #618 decisions 7242375979, 7253440818 and 7254198157. Section 4 states it.

Other comments: 7407704178 (related-work note, no decision heading, evidence only); control actions 7435836514 and 7436290154 (session starts; neither carries a marker line, so neither is authority); plan comment 7435973387, checks 7436062387 and 7436164289, and handoff 7436176561 belong to the rejected plan and are evidence only.

Context, not authority here, because no decision on #696 links and adopts it (docs/agents/factory.md "Item lifecycle" step 3); each was read 2026-12-05 and is confirmed by Hari's thumbs-up as the rejected plan recorded and check 7436164289 verified:
- [#618 decision 7242375979](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/618#issuecomment-7242375979) point 4: the agent-mergeable set is a closed list; "Everything the ruleset protects today stays Hari-only unless it is on the list"; "nothing is added to the list without a decision".
- [#618 decision 7242812866](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/618#issuecomment-7242812866) point 2 (no confirmation line; it keeps paths with Hari): "`docs/research/` stays Hari-only", because the published A02 result links `docs/research/kubernetes-kafka-clients.md` (`results/A02/2026-11-03.md` line 115). Class H1 keeps it.
- [#618 decision 7253440818](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/618#issuecomment-7253440818) point 1: "`src/Parchwell.Verifier/` stays Hari-only", on Codex's finding that the merge conditions "are text, not checks GitHub enforces".
- [#618 decision 7254198157](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/618#issuecomment-7254198157): point 1 keeps the 15 required-reviewer patterns; point 2, "no path becomes newly agent-mergeable"; point 3, GitHub limits one required reviewer entry to 15 file patterns.
- [#687 decision 7407680918](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/687#issuecomment-7407680918): this item "depends on #691". This pull request adds no agent-mergeable path, so it does not rely on a stronger plan check; each later admission does, and C1's admission rule applies at that time.

F1 (C5) is an efficiency item, not gate work, so decision 7436287725 point 3 does not cover it; its authority is Hari's approval of this plan, and dropping it narrows scope.

Candidate selection: the issue has no split; its only plan comment (7435973387) is the rejected plan, so `plan-pr` plans the whole issue (docs/agents/factory.md "Item lifecycle" step 3). One pull request: one register with its rule, in two files. The gates are separate coherent pieces with their own contracts, so they are follow-up items, as decision 7436287725 point 3 allows.

Implementing tool: no comment on the issue names one, so Claude Code (AGENTS.md "Implementer and reviewer"). Planning on `claude-opus-5-5`; implementation on `claude-sonnet-5-5` (CLAUDE.md "Model bindings").

Read on `main` at the base commit: AGENTS.md GOVERNANCE (lines 13 to 76) and "Code Review Rules"; docs/agents/factory.md "Modes of work", "Outcome responsibility", "Authority reads", "Item lifecycle"; docs/agents/factory-implementation.md in full (lines 1 to 66); `.github/CODEOWNERS`; `.github/workflows/verifier-c5-sizing.yml` lines 1 to 40 and its `permissions` and `secrets` uses; `Directory.Build.props`; `Directory.Packages.props` line 3; `tests/Parchwell.Verifier.Tests/Mutation/stryker-c5-config.json` and the top-level keys of `c5-runtime-qualification.json` and `c5-fast-suite-excluded.json`; issues #17, #683, #687 and #691 (bodies).

## 3. Scope

| Path | Change |
|---|---|
| `docs/agents/factory-implementation.md` | line 3, two phrases (C2); "Escalation" item 1, one sentence (C3); new section "Merge autonomy" after "Ruleset" and before "Sequence to start the factory" (C1) |
| `AGENTS.md` | GOVERNANCE "Merge rule", second bullet, one phrase (C4) |

Outside the diff: the implementing session opens four issues under #687 and posts one comment on #17 (C5) before it opens the pull request, and writes the issue numbers into C1.

Size estimate (2026-12-05, from the literal texts below, not measured): about 50 added or changed lines in 2 files, of which about 45 are the new section; four issue bodies and one comment of about 10 lines each.

Paths that must not change: CLAUDE.md, docs/agents/factory.md, docs/agents/pull-requests.md, docs/agents/factory-control.md, docs/agents/antigravity.md, `.github/` (CODEOWNERS, workflows, template), `scripts/`, `infra/`, `.claude/`, `.codex/`, `.agents/`, `skills-lock.json`, docs/blueprint.md, docs/engineering/, `items/` other than this plan file, `results/`, `scenarios/`, `src/`, `tests/`, `charts/`, and every line of the two files that section 5 does not name. In particular these stay as they are: the closed list of agent-mergeable paths (empty), the 15 required-reviewer patterns in "Ruleset", the live `main-protection` ruleset, and every condition of GOVERNANCE "Merge rule". Hari has no settings step for this pull request.

The issue names CLAUDE.md, docs/agents/factory.md and the ruleset as paths. None needs a change for this pull request: no class is admitted, so the ruleset and its description stay; docs/agents/factory.md "Modes of work" cites "Ruleset" for the list, which this pull request leaves empty. Each admission pull request under C1 changes "Ruleset" and CODEOWNERS.

Both files are Hari-only paths (`/*.md`, `/docs/`), so Hari merges this pull request.

## 4. External contracts

- The section name docs/agents/factory-implementation.md "Merge autonomy", cited by AGENTS.md (C4) and by "Escalation" (C3).
- The labels of the bar conditions (1 to 3), the gates (G1 to G4) and the classes (H1 to H4, A1 to A4) in that section. Later admission pull requests and the follow-up items cite them.
- The admission rule (C1, last paragraph): what an admission pull request must show and who acts.
- Supersession of the #618 decisions, stated once in C1 and repeated here: this pull request supersedes none of them, because it adds no path. An admission pull request under C1 adds the paths of one class to the closed list. Hari's merge of that pull request, under his approval of this plan, is the decision that 7242375979 point 4 requires for those paths, and it supersedes 7254198157 point 2 for those paths only. Decision 7253440818 is not superseded: class H4 keeps `src/Parchwell.Verifier*/` with Hari. Decision 7242812866 is not superseded: class H1 keeps `docs/research/` with Hari. 7254198157 points 1 and 3 hold: every admission keeps at most 15 patterns.
- The gap list in C1 ("Kinds only G1 covers"): the kinds of change in each A class that no deterministic gate catches, which Q1 asks Hari to accept by name.

No Kafka, librdkafka, Confluent.Kafka or Azure Event Hubs behaviour is relied on, so `plan-pr` "Plan rules" rule 1 has nothing to verify and no documentation tool was used. GitHub behaviour the plan relies on (required status checks, the required reviewers rule and its 15-pattern cap) is taken from docs/agents/factory-implementation.md "Ruleset" and decision 7254198157 point 3, as recorded there; the ruleset's pattern syntax for the rewrites in section 9 is not verified here, and C1 makes each admission pull request verify its patterns against the live ruleset. The plan adds no check (rule 2 does not apply), has no deployment assumption (rule 3), and runs no model evaluation (rule 6).

## 5. Changes, with literal text

### C1. docs/agents/factory-implementation.md, new section after "Ruleset" and before "Sequence to start the factory"

Insert, with one blank line before and after. `#<G2>`, `#<G3>`, `#<G4>` and `#<F1>` are replaced by the numbers of the issues opened under C5; no other text changes.

```
## Merge autonomy

This section sets which protected paths agents may merge on automated gates alone, the gate each one needs first, and which paths stay with Hari. Hari has stated that he reads neither plans nor pull request diffs ([issue #696](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/696)), so his approval of a pull request adds no content review; it adds an enforced stop that an agent cannot pass alone. Where an automated gate meets the bar below, it replaces that stop; where none can, the path stays with Hari. Basis: [decision 7436287725](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/696#issuecomment-7436287725) and Hari's approval of the plan for issue #696.

A gate meets the bar for a kind of change when all three hold:

1. Enforced: it is part of a required status check in "Ruleset", or it is a ruleset rule, so a pull request cannot merge while it fails.
2. Independent: the pull request it judges cannot change it. Its code and configuration are on paths that stay with Hari, or it is a reviewer outside the implementing session whose verdict the pull request cannot edit.
3. Shown: a test or a recorded run on `main` shows it rejecting an example of that kind.

| Gate | What it rejects | Meets the bar now | Item |
|---|---|---|---|
| G1 Enforced review | A head commit that has no completed Codex review, an unresolved P0 or P1 Codex finding, or an unresolved High security finding | No: GOVERNANCE "Merge rule" requires it, and no required status check enforces it | #17 |
| G2 Test weakening | In `tests/Parchwell.Verifier*/`, compared with `main`: a deleted test method or test case, a removed or loosened assertion, and an added skip in a .NET or Python test | No: no check exists | #<G2> |
| G3 Mutation gate inputs | In `tests/Parchwell.Verifier.Tests/Mutation/`, compared with `main`: a lowered value under `thresholds` or a removed `mutate` entry in `stryker-c5-config.json`, and each other change to a file that `c5_runtime.py` reads that the item's plan shows can weaken the mutation gate | No: no check exists | #<G3> |
| G4 Build files | In `*.csproj` and `*.sln*`, compared with `main`: every change except adding or removing a `PackageReference` or `ProjectReference`, or a solution entry for a project, that an allowlist under `scripts/` names | No: no check exists; `tests/Parchwell.ArchitectureTests/FoundationTests.cs` asserts some build properties, but it is on a path that is not protected | #<G4> |

Each protected path belongs to the first class below whose paths match it. A protected path that no class matches stays with Hari.

| Class | Paths | Outcome |
|---|---|---|
| H1 Publication | `/results/`, `expected.yaml`, `/README.md`, `/docs/traces/`, `/docs/research/`, and every pull request labelled `verdict` | Stays with Hari: these publish under his name or are linked from published results (GOVERNANCE "Verdict integrity"; [decision 7242812866](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/618#issuecomment-7242812866) point 2) |
| H2 Gate definition | `/AGENTS.md`, `/CLAUDE.md`, `/docs/agents/`, `/docs/engineering/`, `/docs/blueprint.md`, `/.*/`, `/skills-lock.json`, `/scripts/`, `/Directory.*.props`, and the `main-protection` ruleset | Stays with Hari: these define or run the gates, so no gate judges a change to them independently (condition 2); hard safety rule 8 keeps workflows with Hari; `/Directory.*.props` sets the repository-wide build guards and pins the client under test |
| H3 Azure | `/infra/persistent/`, `/infra/ephemeral/identity*.tf`, `/infra/ephemeral/network*.tf` | Stays with Hari: hard safety rules 1 to 3 |
| H4 Verifier source | `/src/Parchwell.Verifier*/` | Stays with Hari: it judges every published result ([decision 7253440818](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/618#issuecomment-7253440818)) |
| A1 Project files | `*.csproj`, `*.sln*` | Agent-mergeable once G1 and G4 meet the bar |
| A2 Mutation machinery | `/tests/Parchwell.Verifier.Tests/Mutation/` | Agent-mergeable once G1, G2 and G3 meet the bar |
| A3 Verifier tests | `/tests/Parchwell.Verifier*/` | Agent-mergeable once G1 and G2 meet the bar |
| A4 Reference documents | `/docs/networking/`, `/CONTEXT.md` | Agent-mergeable once G1 meets the bar |

Kinds only G1 covers. In each A class, these kinds of change pass every deterministic gate above, so after admission an enforced Codex review is their only content review. Hari's approval of the plan for issue #696 accepts each by name; a kind found later that is not listed here keeps its class with Hari until a gate covers it or Hari accepts it by name.

| Class | Kind |
|---|---|
| A1 | An added or removed reference that the allowlist names; changing the allowlist itself is a change under `/scripts/` (H2) |
| A2 | A change to the mutation gate's code that weakens it: `c5_campaign.py`, `c5_companion_artifacts.py`, `c5_equivalence.py`, `c5_projection.py`, `c5_runtime.py` or `c5_workflow.py` |
| A2 | A change to a mutation input file other than those G3 checks, where G3's plan finds no weakening rule for it |
| A3 | A change to a test input or fixture that keeps every assertion but stops the test from exercising its boundary |
| A4 | A wrong or unmeasured statement in `docs/networking/` or `CONTEXT.md` |

A class marked agent-mergeable joins the closed list of agent-mergeable paths in "Ruleset" by one pull request, opened only after every gate it needs meets the bar on `main`. That pull request names, for each gate, the commit on `main` and the test or run that shows condition 3; changes "Ruleset", `.github/CODEOWNERS`, the class's row here, and each other statement that the closed list holds no path (AGENTS.md GOVERNANCE "Merge rule", docs/agents/factory.md "Modes of work", docs/agents/factory-implementation.md "Sequence to start the factory" step 6) to match; and states the required reviewers patterns after the change, at most 15 ([decision 7254198157](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/618#issuecomment-7254198157) point 3), each checked against the live ruleset. A class whose paths cannot be expressed within 15 patterns stays with Hari until another admission frees a pattern. Hari merges that pull request and edits the live ruleset to match; the class is agent-mergeable once a read of the live ruleset shows the new patterns. Hari's merge, under his approval of the plan for issue #696, is the decision that [decision 7242375979](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/618#issuecomment-7242375979) point 4 requires for that class, and supersedes decision 7254198157 point 2 for that class only. A gate that later stops meeting the bar returns every class that needs it to Hari, by a pull request that restores the patterns. The other conditions of GOVERNANCE "Merge rule" still apply to an agent's merge of a listed path; in particular, its third bullet keeps Hari's `## Approval` of each plan whose pull request touches a listed path, and the control session's scope-match control action on each such pull request. Admission removes Hari's approval of each pull request, not of each plan.
```

### C2. docs/agents/factory-implementation.md, line 3

Replace:

```
escalation, the ruleset and the start sequence.
```

with:

```
escalation, the ruleset, merge autonomy and the start sequence.
```

In the same line, replace:

```
Each section here keeps its heading or list place in factory.md
```

with:

```
Each section moved here from factory.md keeps its heading or list place in factory.md
```

Reason for the second change: "Merge autonomy" has no place in factory.md, so the unqualified sentence would be false for it (check 7436164289, P2, on the same situation in the rejected plan).

### C3. docs/agents/factory-implementation.md, "Escalation" item 1

Replace:

```
Rules that paths cannot express are checked by a required status check: new NuGet packages, and changes to assertions in tests.
```

with:

```
No required status check yet rejects a new NuGet package or a loosened or deleted test assertion. "Code Review Rules" has Codex review and the cold review flag a new NuGet package, and a test assertion loosened, deleted or skipped in the same pull request as the code it tests; "Merge autonomy" below plans gates for verifier tests and build files (G2 and G4).
```

This is the literal text of check 7436485841, P2-a.

Reason: the replaced sentence is false on the base commit. `.github/workflows/dotnet-verification.yml`, `scripts/verify-dotnet.sh` and `scripts/check-dotnet-matrix.py` contain no step that inspects package additions or assertion text; the only test-report rule is the rejection of failed, skipped and not-run .NET tests (`scripts/dotnet-verification.proj` lines 42 to 44 and 56). The rejected plan's C7 recorded the grep, and check 7436164289 ("C7's reason grep output matches the base commit") verified it; `main` has not moved since. Issue #683 raises the same claim ("Claim to check"). AGENTS.md GOVERNANCE "Truth and verification" requires the correction.

### C4. AGENTS.md, GOVERNANCE "Merge rule", second bullet

Replace:

```
which holds no path today;
```

with:

```
which holds no path today and gains a path only as docs/agents/factory-implementation.md "Merge autonomy" sets;
```

### C5. Follow-up issues under #687 (outside the diff)

Before it opens the pull request, the implementing session posts the comment on #17 in item 5 below and opens the four issues in items 1 to 4, in this order, each with a body that starts `Tracked by #687. Opened under the merge-autonomy plan of #696.` and then carries the title's content below, the acceptance list, and the line `Paths: Hari-only; Hari merges.` It then replaces `#<G2>`, `#<G3>`, `#<G4>` and `#<F1>` in C1 with their numbers, and posts one comment on #687 that lists the four issues with one line each. It opens no other issue.

1. G2. Title `Gate: reject weakened verifier tests before merge`. Acceptance: a check in the required ".NET verification" status check, with its code under `scripts/` and its step in `.github/workflows/dotnet-verification.yml`, that compares `tests/Parchwell.Verifier*/` with `main` and fails on a deleted test method or test case, a removed or loosened assertion, and an added skip in a .NET or Python test; a negative test for each kind; it reads files through git only, never builds or runs pull request code. It meets bar conditions 1 to 3 of docs/agents/factory-implementation.md "Merge autonomy".
2. G3. Title `Gate: reject weakened mutation gate inputs before merge`. Acceptance: as G2, for `tests/Parchwell.Verifier.Tests/Mutation/`: fails on a lowered value under `thresholds` or a removed `mutate` entry in `stryker-c5-config.json`; the item's plan reads `c5_runtime.py` and names each other input file and key whose change can weaken the mutation gate, with a negative test for each.
3. G4. Title `Gate: reject project file changes outside an allowlist before merge`. Acceptance: as G2, for `*.csproj` and `*.sln*`: fails on every change except adding or removing a `PackageReference` or `ProjectReference`, or a solution entry for a project, that an allowlist file under `scripts/` names; negative tests at least for a changed `Nullable`, `TreatWarningsAsErrors` or `RestorePackagesWithLockFile` property, an added `NoWarn` entry, a removed compile item, and an unlisted package reference.
4. F1. Title `Sizing campaigns without workflow edits`. Body: in 211 merges to `main` since 2026-11-05, 26 of the 35 that were held only by a change under `.github/workflows/` changed only `.github/workflows/verifier-c5-sizing.yml`, to pin a new source commit and its shard rows (counted by the script in the #696 merge-autonomy plan, section 11). Acceptance: the workflow reads its shard rows and their target hashes from a file in the dispatched source commit, so a new sizing campaign changes no file under `.github/workflows/`; it keeps `workflow_dispatch` as its only trigger, `contents: read`, and its `refs/heads/main` guard; its copy under `docs/operations/workflows/` changes byte for byte with it. The item's plan checks, in `tests/Parchwell.Verifier.Tests/Mutation/c5_runtime.py` and the C5 documents, whether any gate relies on the workflow file itself pinning those rows, and keeps that property if one does. The workflow stays with Hari (class H2).
5. G1. One comment on #17, starting `G1 acceptance, from the merge-autonomy plan of #696:` and listing, as the acceptance that docs/agents/factory-implementation.md "Merge autonomy" needs from this issue: (a) a required status check, or a ruleset rule, that meets bar conditions 1 to 3 of that section, its code on Hari-only paths; (b) it fails on a head commit with no completed Codex review, an unresolved P0 or P1 Codex finding, or an unresolved High security finding; (c) the design states how the check, which runs on the merge-group commit, binds to the reviewed pull request head (AGENTS.md "GitHub issues and pull requests": "Required checks run on the merge-group commit. Codex reviews the pull request head."). The comment states that it asks for no change to #17's other items and that Hari decides #17's plan.

## 6. Requirements

- R1. WHEN the pull request merges, THEN docs/agents/factory-implementation.md holds the section "Merge autonomy" with the three bar conditions, the four gate rows, the eight class rows in the order of C1, and the admission paragraph, all as C1's literal text with only the four issue numbers filled in.
- R2. WHEN the pull request merges, THEN the closed list of agent-mergeable paths in "Ruleset" is still empty, the 15 required-reviewer patterns are unchanged, and `.github/CODEOWNERS` is unchanged.
- R3. WHEN the pull request merges, THEN "Escalation" item 1 no longer claims a required status check for new NuGet packages or assertion changes (C3).
- R4. WHEN the pull request merges, THEN AGENTS.md GOVERNANCE "Merge rule" points to "Merge autonomy" for any addition to the closed list (C4).
- R5. WHEN the implementing session opens the pull request, THEN the four issues of C5 exist with the titles and acceptance lists of C5, C1 names their numbers, #687 carries one comment listing them, and #17 carries the G1 comment of C5 item 5.
- R6 (failure path). WHEN the implementer finds that a fact stated in C1's tables or in C3's reason is false on the `main` it builds on, or that a protected path on that `main` falls in no class of C1 other than by the "stays with Hari" default, THEN it stops and hands off under section 15, because C1 is contract wording.
- R7 (failure path). WHEN opening a C5 issue fails, THEN the session leaves the placeholder in no committed text: it hands off under section 15 without opening the pull request.

## 7. Test map

No code changes, so the tests are scripted checks on the pull request head, run as section 13's commands.

| Requirement | Check | Input | Expected |
|---|---|---|---|
| R1 | T1: section heading | head | `grep -c -x '## Merge autonomy' docs/agents/factory-implementation.md` prints `1` |
| R1 | T2: bar conditions | head | `grep -c -E '^(1\. Enforced:|2\. Independent:|3\. Shown:) ' docs/agents/factory-implementation.md` prints `3` |
| R1 | T3: gate rows | head | a script counts lines in the section that start with `| G` followed by a digit: `4` |
| R1 | T4: class rows, in order | head | a script lists the first cell of each line in the section that starts with `| H` or `| A` followed by a digit and a space and a letter: `H1 Publication`, `H2 Gate definition`, `H3 Azure`, `H4 Verifier source`, `A1 Project files`, `A2 Mutation machinery`, `A3 Verifier tests`, `A4 Reference documents` |
| R1, R5 | T5: placeholders filled | head | `grep -c -F '#<G' docs/agents/factory-implementation.md` prints `0` and `grep -c -F '#<F1>' docs/agents/factory-implementation.md` prints `0` |
| R1 | T6: admission paragraph and gap list | head | `grep -c -F 'supersedes decision 7254198157 point 2 for that class only' docs/agents/factory-implementation.md` prints `1`; `grep -c -F 'Admission removes Hari'"'"'s approval of each pull request, not of each plan.' docs/agents/factory-implementation.md` prints `1`; a script counts lines in the section that start with `| A` followed by a digit and ` |`: `5` |
| R2 | T7: unchanged files and rows | `git diff --merge-base origin/main HEAD` | `git diff --quiet --merge-base origin/main HEAD -- .github CLAUDE.md docs/agents/factory.md scripts infra` exits 0; `grep -c -F 'The closed list of agent-mergeable paths is empty, so no path is agent-mergeable.' docs/agents/factory-implementation.md` prints `1` |
| R3 | T8: false sentence gone | head | `grep -c -F 'checked by a required status check: new NuGet packages' docs/agents/factory-implementation.md` prints `0`; `grep -c -F 'plans gates for verifier tests and build files (G2 and G4)' docs/agents/factory-implementation.md` prints `1` |
| R4 | T9: AGENTS.md pointer | head | `grep -c -F 'gains a path only as docs/agents/factory-implementation.md "Merge autonomy" sets' AGENTS.md` prints `1` |
| C2 | T10: section list | head | `grep -c -F 'the ruleset, merge autonomy and the start sequence.' docs/agents/factory-implementation.md` prints `1`; `grep -c -F 'Each section moved here from factory.md keeps' docs/agents/factory-implementation.md` prints `1` |
| Scope | T11: changed files | `git diff --name-only --merge-base origin/main HEAD` | exactly `AGENTS.md` and `docs/agents/factory-implementation.md` |
| R5 | T12: issues | `gh api repos/collaborationwithothers/eventhubs-kafka-dotnet/issues/<n>` for each of the four numbers | each is open, its title equals C5's title, and its body starts `Tracked by #687. Opened under the merge-autonomy plan of #696.`; a script over the comments of #17 finds exactly one whose body starts `G1 acceptance, from the merge-autonomy plan of #696:` |
| R6 | T13: class coverage | the script in section 12, run on the head | prints `unclassified: []` |

## 8. Invariants and safety rules

- No gate, cap, required check, required-reviewer pattern or merge condition is removed or relaxed. Every protected path stays Hari-only after this pull request.
- No hard safety rule changes. Hard safety rule 8 keeps every workflow with Hari (class H2); F1 reduces how often a workflow must change instead of changing who merges it.
- Pull requests labelled `verdict` stay with Hari (class H1; decision 7436287725 point 4).
- Each new rule is stated once, in docs/agents/factory-implementation.md "Merge autonomy"; AGENTS.md and "Escalation" cite it.
- ASCII punctuation only, no em or en dashes (AGENTS.md "Writing standards").

## 9. Why these classes, and what each admission will need

The line between the H classes and the A classes follows bar condition 2 and the cost of a wrong result. H2 holds the gates themselves: if agents could merge a change to the workflow that enforces G1 or to `scripts/`, the gate would judge a change to itself. H4 judges every published result directly, so a wrong change there is a wrong published result without any second failure. An A-class change that weakens a guard does harm only together with a later change that the guard should have caught.

Pattern arithmetic for the admissions, from the 15 patterns of "Ruleset" (an estimate of the rewrites; C1 makes each admission verify them against the live ruleset):
- A1 removes `*.sln*` and `*.csproj`: 15 becomes 13. `/Directory.*.props` stays (H2). The verifier project files stay protected by `Parchwell.Verifier*/` until an A2 or A3 admission narrows that pattern to `/src/Parchwell.Verifier*/`; from then on `tests/Parchwell.Verifier.Tests/Parchwell.Verifier.Tests.csproj` is in A1 by first match and G4 judges it.
- A2 and A3 together replace `Parchwell.Verifier*/` with `/src/Parchwell.Verifier*/`: the count does not change. A3 alone also needs `/tests/Parchwell.Verifier.Tests/Mutation/`: one more. A2 alone needs `/tests/Parchwell.Verifier*/` and a negation of `Mutation/`: one more, plus the negation.
- A4 needs a negation for each of `/docs/networking/` and `/CONTEXT.md`: two more.

So A1 first frees the patterns that A3 or A4 need. Whether a negation pattern under a broader pattern works as `!/docs/operations/` does today is recorded in "Ruleset" for that one case; the admission pull request verifies it for its own.

## 10. Deployment assumptions

None. The change is documentation that sessions read, and four issues; nothing is deployed.

## 11. Evidence on where the waiting is

Counted by script on 2026-12-05 with the merge classification script of the rejected plan (its section 17, at `d6eb37c621f8ec147cdeb59b3e110abf164fafa1`), run as `python3 -I classify.py 2026-11-05` in a full clone at the base commit; check 7436164289 reran it and matched. Of 211 first-parent merges on `main` since 2026-11-05, 175 touched a protected path. In 64 the only protected category was one of two: `.github/workflows/` (35) or verifier tests (29). Every other sole category held 6 merges or fewer (docs/blueprint.md 6, AGENTS.md 3).

A breakdown of those 64, by this script, run the same way:

```python
import collections,sys
exec(open(sys.argv[1]).read().split('total=0')[0].replace("since=sys.argv[1]","since='2026-11-05'"))
c=collections.Counter()
for line in merges:
    h,s=line.split(' ',1)
    files=sh('git','diff','--name-only',h+'^1',h).split()
    cs=set(x for f in files for x in cats(f))
    if cs=={'verifier-tests'}:
        sub=set('/'.join(f.split('/')[:3]) for f in files if f.startswith('tests/Parchwell.Verifier'))
        c['mutation-only' if sub=={'tests/Parchwell.Verifier.Tests/Mutation'} else 'other']+=1
    if cs=={'.github/workflows'}:
        w=set(f for f in files if f.startswith('.github/workflows/'))
        c['wf c5-sizing only' if w=={'.github/workflows/verifier-c5-sizing.yml'} else 'wf other']+=1
print(c)
```

Output: `Counter({'wf c5-sizing only': 26, 'mutation-only': 18, 'other': 11, 'wf other': 9})`. So 26 of the 35 workflow-only holds were edits of the C5 sizing workflow alone, which F1 targets; 18 of the 29 verifier-test-only holds changed only `tests/Parchwell.Verifier.Tests/Mutation/` (class A2) and 11 other verifier tests (class A3). Classes A1 and A4 were the sole protected category of no merge in the period (`sln/csproj` touched 15 merges, always with another protected category, a count that includes `Directory.*.props`; docs/networking/ and CONTEXT.md touched none), so their admission saves little waiting; A1 is still worth doing first because it frees ruleset patterns (section 9). The workflow edits are the latest of a run that continued to 2026-12-04 (`git log -- .github/workflows/verifier-c5-sizing.yml`). These are past counts. How much waiting the plan removes in future is an estimate on this basis, dated 2026-12-05, not a measurement.

## 12. Plan-check questions and class coverage

- (a) Steps whose effort scales with a number unknown at planning time: none. The tables have fixed rows; C5 opens exactly four issues and posts one comment on #17 and one on #687.
- (b) Where the plan is stricter than its parent: no parent plan exists. Against the issue body's point 1, the plan admits no path now, although the issue proposes that ordinary protected paths become agent-mergeable. Reason: no gate meets bar condition 1 today for the content of any protected class, because Codex review is not enforced (G1 row; docs/agents/factory-implementation.md "Escalation", "Verification still tracked by #17"). Admitting a class before G1 would leave only the two required status checks between an agent and its own merge.
- (c) Checks that depend on code, data or behaviour neither on `main` nor in the pull request: none in this pull request. Each admission depends on gates G1 to G4 existing on `main`; C1 makes that the admission condition, not an assumption.

Class coverage, checked by this script at the base commit (it classifies every tracked file that the 15 patterns protect, in C1's row order):

```python
import subprocess,re,fnmatch,collections
files=subprocess.run(['git','ls-tree','-r','--name-only','HEAD'],capture_output=True,text=True,check=True).stdout.split()
def protected(p):
    if p.startswith('docs/') and not p.startswith('docs/operations/'): return True
    if re.match(r'^\.[^/]+/',p): return True
    if '/' not in p and p.endswith('.md'): return True
    if p=='skills-lock.json' or p.startswith('infra/persistent/') or p.startswith('scripts/') or p.startswith('results/'): return True
    if re.match(r'^infra/ephemeral/(identity|network)[^/]*\.tf$',p): return True
    if p.split('/')[-1]=='expected.yaml': return True
    if re.search(r'(^|/)Parchwell\.Verifier[^/]*/',p): return True
    if re.match(r'^Directory\.[^/]*\.props$',p): return True
    if fnmatch.fnmatch(p.split('/')[-1],'*.sln*') or p.endswith('.csproj'): return True
    return False
def cls(p):
    if p.startswith('results/') or p.split('/')[-1]=='expected.yaml' or p=='README.md' or p.startswith('docs/traces/') or p.startswith('docs/research/'): return 'H1'
    if p in('AGENTS.md','CLAUDE.md','docs/blueprint.md','skills-lock.json') or re.match(r'^(docs/agents|docs/engineering|scripts)/',p) or re.match(r'^\.[^/]+/',p) or re.match(r'^Directory\.[^/]*\.props$',p): return 'H2'
    if p.startswith('infra/persistent/') or re.match(r'^infra/ephemeral/(identity|network)[^/]*\.tf$',p): return 'H3'
    if re.match(r'^src/Parchwell\.Verifier[^/]*/',p): return 'H4'
    if fnmatch.fnmatch(p.split('/')[-1],'*.sln*') or p.endswith('.csproj'): return 'A1'
    if p.startswith('tests/Parchwell.Verifier.Tests/Mutation/'): return 'A2'
    if re.match(r'^tests/Parchwell\.Verifier[^/]*/',p): return 'A3'
    if p.startswith('docs/networking/') or p=='CONTEXT.md': return 'A4'
    return None
c=collections.Counter(); un=[]
for p in files:
    if protected(p):
        k=cls(p); c[k]+=1
        if k is None: un.append(p)
print(sorted(c.items(),key=lambda x:str(x[0]))); print('unclassified:',un)
```

Output at the base commit: `[('A1', 11), ('A2', 19), ('A3', 193), ('A4', 2), ('H1', 101), ('H2', 120), ('H3', 16), ('H4', 141)]` and `unclassified: []`.

## 13. Acceptance commands

Run on the pull request head after `git fetch origin main`:

1. The checks T1 to T13 of section 7, each printing its expected value. Evidence: their output in the PR implementation notes.
2. `npm run check:docs`. Evidence: no new warning in a changed file, or a disposition under docs/agents/pull-requests.md rule 8.
3. An ASCII scan of the two changed files: `LC_ALL=C grep -n -P '[^\x00-\x7F]' AGENTS.md docs/agents/factory-implementation.md` prints nothing.

docs/agents/pull-requests.md "Verification gates" step 1 does not apply: no file under `src/` or `tests/`, no build file. The hosted ".NET verification" check runs as the pre-merge gate.

## 14. Deferred work

- D1. A model that adds escalations for semantic risk (decision 7407772422 point 3). Not on the verdict path: no published result depends on it. Responsible: a later proposal under #687, after #17 labels escapes (docs/agents/factory.md "Escapes": "The label does not exist yet"). No workload, no gate blocked.
- D2. Shrinking the thumbs-up list (decision 7407772422 point 4). Not on the verdict path. It is a separate contract (docs/agents/factory.md "Item lifecycle" step 3, the `control-session` skill) and overlaps #688. Responsible: a separate item under #687. No gate blocked.
- D3. The admission pull request of each A class. Later execution, permitted only after the gates that class needs meet the bar on `main` (C1). Responsible: a planning session on #696 for that admission, once the control session of #696 or Hari records that the gates exist. Prerequisites: G1 (#17) for every class, and G4, G3 or G2 for A1, A2 or A3. Completion evidence: the read of the live ruleset that C1 requires. Blocks no verdict gate.

## 15. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract (section 4), a requirement (section 6), a literal text of section 5, or the scope (section 3), including when R6 or R7 applies.

## 16. Sources

- Issue #696 body, decisions 7407772422 and 7436287725 (section 2).
- #618 decisions 7242375979, 7253440818 and 7254198157; #687 decision 7407680918; issues #17, #683 and #691 (bodies), read 2026-12-05.
- Checks 7436062387 and 7436164289 of the rejected plan, for the facts this plan reuses (C2, C3, section 11).
- Files on `main` at `51af6c28b497a3250365f72c9887fb8380fc3dff`, as listed at the end of section 2.

## 17. Open questions for Hari

- Q1. Confirm the four classes that may become agent-mergeable once their gates exist: A1 project files, A2 mutation machinery, A3 verifier tests, A4 reference documents (`docs/networking/`, `CONTEXT.md`). Approving this plan with them accepts by name each row of C1's "Kinds only G1 covers": after admission, an enforced Codex review (G1) is the only content review of those kinds. For A2 that includes the code of the mutation gate itself, all six modules (`c5_campaign.py`, `c5_companion_artifacts.py`, `c5_equivalence.py`, `c5_projection.py`, `c5_runtime.py`, `c5_workflow.py`), which G3 checks only through its inputs. It also accepts that each admission supersedes #618 decision 7254198157 point 2 for that class. What stays with you after admission: your `## Approval` of each plan whose pull request touches an admitted class, and the control session's scope-match control action, under the third bullet of GOVERNANCE "Merge rule"; admission removes your approval of each pull request, not of each plan. This plan does not propose amending that bullet. Because it accepts a risk by name and replaces a confirmed decision, the approval needs a comment carrying `Confirmation: thumbs-up required` (docs/agents/factory.md "Item lifecycle" step 3). Recommendation: confirm all four. Since you do not read the diffs, your approval of these pull requests stops an agent that skips review but checks no content; an enforced G1 does the first and adds a content review. Dropping a class moves it to "Stays with Hari", which narrows scope and needs no new check.
