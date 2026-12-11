# Plan: split docs/agents/factory.md by role, then lower the AGENTS.md ceiling and widen prose retirement

This plan covers the first two pull requests of the prose cuts of issue #826. Pull request 1 moves the rules of `docs/agents/factory.md` that only one role needs into that role's file, and sets the affected startup read budgets to the measured values. Pull request 2 lowers the `AGENTS.md` byte ceiling to the file's current size and widens the cold review's "Prose retirement" search.

The main finding: the decided byte pass mark (each of four role cells drops by at least 15,000 bytes) cannot be met by moving text. A prototype of pull request 1, measured with `scripts/startup-bytes.py`, drops those cells by 84 to 4,229 bytes, because most of "Authority reads" and "Item lifecycle" is needed by two or more roles at startup. Open question 1 asks Hari how to proceed; the plan is not implementable until it is answered.

Revision: r1. Base commit: `6a1c5b03a80a3f6240af03370a3a9a97a662784b` (`main`). Short name: `factory split`.

## 1. Goal and authority

Authority, in creation order (catch-up and `scripts/decision-log.py --issue 826` run 2026-12-11, exit 0, 10 comments, all authors trusted):

1. The body of issue #826 (author `haripraghash-bot`, `MEMBER`, `updated_at` 2026-12-11T06:52:08Z). A proposal; authorizes nothing by itself.
2. [Decision 7580792334](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7580792334): bytes per role at startup are the target; whole files count; ratchet budgets; prose retirement through the cold review; order of work.
3. [Approval 7583856337](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7583856337) and [decision 7596868404](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7596868404): the `fix-it pointers` plan; both of its pull requests merged (865 and 874). They bind nothing here except as the origin of the "Prose retirement" section that pull request 2 widens.
4. [Decision 7597559639](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7597559639): widen "Prose retirement" with heading keys, `docs/engineering/`, and analyzer diagnostic IDs.
5. [Decision 7612631237](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7612631237): first cut is `docs/agents/factory.md`, method per-role split (point 2), `AGENTS.md` ceiling to 19,671 (point 3), this two-pull-request plan with a reading list (point 5), the two-part pass mark (point 7), and the sharing test (point 8).

None of these needs a thumbs-up under docs/agents/factory.md "Item lifecycle" step 3: none authorizes a `parchwell-scenarios` run.

Goal: lower the bytes that the planning, plan-check, implementation and control-session roles read at startup, without moving a rule away from a role that needs it at startup, and record the evidence the pass mark of decision 7612631237 point 7 requires.

### Reading of the sharing test (point 8)

Point 8 says a rule stays in `docs/agents/factory.md` only if two or more roles need it at startup. This plan reads "only if" as a necessary condition: a rule that one role needs moves to that role's file. A rule that only planning and plan check need moves to `docs/agents/factory-planning.md`, which both roles read at startup (`docs/engineering/startup-budgets.md`, cells `planning` and `plan-check`), so neither role loses it. Every other rule needed by two or more roles stays.

"Needs at startup" is judged per block below. A block is needed by a role when that role acts on it in its normal flow, including under docs/agents/factory-implementation.md "Standing approval", where an `implement-plan` session uses the rule `plan-pr` selection follows.

## 2. Findings that shape this plan

### 2.1 The 15,000-byte pass mark is not reachable by moving text

Measured, not estimated. A prototype of pull request 1 (section 5, option A) was built in a scratch worktree at the base commit and measured with `python3 -I scripts/startup-bytes.py measure --rev HEAD`, against the same command at the base commit. A second prototype added option B (section 5.6: also move the nine `Basis:` citation sentences to `docs/agents/history.md`). Differences computed by script:

| Role | Base (Claude Code / Codex / Antigravity) | Option A change | Option A + B change |
|---|---|---|---|
| planning | 116444 / 107992 / 112540 | -2194 / -2194 / -2194 | -3999 / -3999 / -3999 |
| plan-check | 114366 / 106341 / 105142 | -2091 / -2091 / -2124 | -3896 / -3896 / -3929 |
| implementation | 108868 / 100416 / 104964 | -84 / -84 / -84 | -1889 / -1889 / -1889 |
| control-session | 109143 / 100691 / 105239 | -4229 / -4229 / -4229 | -6034 / -6034 / -6034 |
| cold-review | 53542 / 52736 / 52736 | 0 / 0 / 0 | 0 / 0 / 0 |

Why: of the two mixed sections, most blocks are needed by two or more of the four roles (section 4). The text that does belong to one role moves into a file that role also reads at startup, so that role's cell barely changes. Implementation is the clearest case: its moved text (3,782 bytes) lands in `docs/agents/factory-implementation.md`, which it reads, so its cells drop by 84 bytes.

Estimate (2026-12-11, basis: byte counts per block in section 4, not measured): moving every rule that a role needs only when a situation arises (child issues, reader subagents, the optional `issue-context.py` reader, the thumbs-up rule, legacy `implementation-grade` plans) to a file read on demand would add about 7,800 bytes more, still short of 15,000 for planning, plan check and implementation, and it would move the thumbs-up rule away from the control session, which dispatches runs.

Inference: reaching 15,000 needs the shared rules themselves to be reworded shorter, which decision 7612631237 point 2 did not choose.

### 2.2 The token part of the pass mark has a gap and low power

- No control-session transcript exists locally. Of the 19 main-session transcripts in project folders for this repository (oldest 2026-12-05), none invokes the `control-session` skill. So the before-number point 7 requires for the control session cannot be taken from local transcripts.
- Inference: the comparison has low power. A planning session's requests and cache-read tokens vary by more than 40% between the two measured sessions (section 9.2), while the largest drop in section 2.1 (6,034 bytes) is roughly 1,500 tokens per request (estimate: 4 bytes per token, 2026-12-11), under 1% of the per-request context those sessions carry. Three sessions against two or three will be decided mostly by which tasks ran.
- Decision 7612631237 point 7 names no statistic (median, mean or each session) and no action on failure.

Open question 2 carries these.

## 3. Scope

### 3.1 Pull request 1: files allowed to change

- `docs/agents/factory.md`
- `docs/agents/factory-planning.md`
- `docs/agents/factory-implementation.md`
- `docs/agents/factory-stacked.md`
- `docs/agents/history.md` (the amendment-log entry of R1-8, and section 5.6 only if open question 1 selects it)
- `.agents/skills/plan-pr/SKILL.md`, `.agents/skills/plan-check/SKILL.md`, `.agents/skills/implement-plan/SKILL.md`
- `.claude/agents/plan-checker.md`, `.codex/agents/plan-checker.toml`
- `docs/engineering/startup-budgets.md` (`budget` values only)
- Any further live file that R1-6 requires to change, under R1-6's limits.

### 3.2 Pull request 2: files allowed to change

- `scripts/docs-rules.mjs`
- `scripts/tests/docs-check.test.mjs`
- `docs/engineering/documentation-checks.md`
- `.agents/skills/repo-review/SKILL.md` (`.claude/skills/repo-review` is a symlink to it; checked with `ls -la .claude/skills` on 2026-12-11)
- `docs/engineering/startup-budgets.md` (`budget` values of the three `cold-review` cells only)

### 3.3 Paths that must not change (both pull requests)

- `results/`, `scenarios/`, `items/` (except nothing: no plan or receipt file is edited), `docs/operations/evidence/`, receipts under `docs/operations/`, `src/`, `tests/`, `.github/`.
- `AGENTS.md` and `CLAUDE.md`.
- Any section of `docs/agents/history.md` other than the amendment-log entry and, if selected, the section of 5.6.
- In `docs/engineering/startup-budgets.md`: every line other than `budget` values.

Historical records that cite `docs/agents/factory.md` (receipts, results, item state files) keep their citations. The headings "Authority reads", "Item lifecycle", "Decision log", "Plan template" and "Evidence pack" stay in `docs/agents/factory.md`, so their anchors still resolve.

### 3.4 Out of scope

Rewording any rule (except the antecedent and step-qualifier substitutions pinned in section 5), the `AGENTS.md` and `CLAUDE.md` cuts (decision 7612631237 points 4 and 6), and building a transcript-measuring script into the repository.

## 4. Sharing test record (decision 7612631237 point 8)

Roles: P planning, C plan check, I implementation, K control session. Cold review does not read `docs/agents/factory.md` at startup (`docs/engineering/startup-budgets.md`, `cold-review` cells). Line numbers and bytes are at the base commit, bytes by script (UTF-8, line plus newline).

| Block (lines) | Bytes | Needed at startup by | Why | Disposition |
|---|---|---|---|---|
| Preamble, file map, "as a whole" rule (1-19) | 1,963 | P C I K | Every role resolves citations of `factory.md` through it | Stays; map lines 6 and 7 updated (5.1) |
| Decisions taken (21-31) | 1,900 | P I K | Hari's touchpoints (P, I, K); concurrency cap of 4 implementation sessions (I, K) is stated nowhere else | Stays |
| Modes of work (33-45) | 2,347 | P I K | Protected-path list decides who merges (I, K) and what a plan may touch (P) | Stays |
| Outcome responsibility, Act or ask, Deferred work in plans (47-72) | 6,036 | P C I K | Each subsection names several roles; skills of all four cite it | Stays |
| Authority reads intro (74-77) | 493 | P C I K | Defines the read model | Stays |
| Planning reads row (81) | 689 | P (C cites it: "as in the planning row") | Planning read list | Moves to `factory-planning.md` (5.2) |
| Plan check reads row (82) | 567 | C | Plan-check read list | Moves to `factory-planning.md` |
| Implementation reads row (83) | 1,338 | I | Implementation read list | Moves to `factory-implementation.md` (5.3) |
| Cold review row (84) | 105 | none at startup (restates pull-requests.md rule 8, which cold review reads); I builds the review inputs | Pointer | Moves to `factory-implementation.md` |
| Catch-up and its bullets (86-89) | 1,188 | P C I K | Every role catches up | Stays; line 89 reworded (5.1) |
| Untrusted-author marking (91) | 537 | P C I K | | Stays |
| Newest non-authority comment, edited re-read (93) | 1,005 | P I (and all, for the re-read exception) | | Stays |
| Refresh before publishing (95) | 745 | P C I K | | Stays |
| Child-issue reads (97) | 644 | P I C | | Stays |
| `issue-context.py` helper (99) | 889 | P C I K | Optional reader for all four roles | Stays |
| Reader subagents (101-107) | 2,117 | P C I | | Stays |
| Decision log (109-113) | 2,418 | P I K | Confirmation report before acting | Stays |
| Item lifecycle intro, steps 1 and 2 (115-121) | 595 | P I K | | Stays |
| Step 3 intro, child issue, split creation, Split by scope (122-126) | 2,615 | P C I K | | Stays |
| Step 3 selection paragraph (127), sentences 1-5, 6, 7-9, 12-14, 19 | 1,952 | P C I K (6: P and I, the latter under "Standing approval") | General selection rules | Stays |
| Step 3 selection paragraph (127), sentences 10, 11 | 140 | P | `plan-pr` naming and revision eligibility | Moves to `factory-planning.md` |
| Step 3 selection paragraph (127), sentences 15, 16 | 278 | C | `plan-check` selection | Moves to `factory-planning.md` |
| Step 3 selection paragraph (127), sentences 17, 18 | 534 | I | `implement-plan` selection | Moves to `factory-implementation.md` |
| Authority starts with the issue body (128) | 1,286 | P C I K | | Stays |
| Approval and implementation paragraph (129), sentences 1-18, 20 | 3,901 | P I K (thumbs-up rule: K dispatches runs; I and P act on decisions) | | Stays |
| Same paragraph, sentences 19, 21-27 | 1,202 | I | Verification before implementation, build, review and report | Moves to `factory-implementation.md` |
| Steps 4 Run and 5 Verdict (131-132) | 542 | I K | | Stays |
| Closed-item record (134) | 981 | I K | Collector permission and its limits | Stays |
| Braintrust routine use (136) | 427 | I | Names the implementing session's post-close duty | Moves to `factory-implementation.md` |
| Plan template, Evidence pack pointers (138-144) | 205 | historical anchors | Kept for immutable records (line 15) | Stays |

Sentence numbers in lines 127 and 129 are as `re.split(r'(?<=[.;])\s+(?=[A-Z`(\[])', line)` numbers them from 1.

## 5. External contracts (pinned text)

These texts are read by sessions of every tool and are pinned exactly.

### 5.1 `docs/agents/factory.md`

1. Line 6 ends `the plan template, and planning and plan-check reads and selection.` in place of `and the plan template.`
2. Line 7 ends `escalation, the ruleset, and implementation reads, selection and build.` in place of `escalation, and the ruleset.`
3. Lines 79 to 84 (the table) and the second of the two blank lines 77 and 78 are replaced by one paragraph:

   `Each role's read list is in its role file: planning and plan check in [factory-planning.md "Planning and plan-check reads and selection"](factory-planning.md#planning-and-plan-check-reads-and-selection), implementation and cold review in [factory-implementation.md "Implementation reads, selection and build"](factory-implementation.md#implementation-reads-selection-and-build).`
4. Line 89 becomes `- the comments its role's read list names.`
5. Line 127: delete sentences 10, 11, 15, 16, 17 and 18. Insert, directly before sentence 19, the sentence:

   `How `plan-pr`, `plan-check` and `implement-plan` each select a candidate is in [factory-planning.md "Planning and plan-check reads and selection"](factory-planning.md#planning-and-plan-check-reads-and-selection) and [factory-implementation.md "Implementation reads, selection and build"](factory-implementation.md#implementation-reads-selection-and-build).`
6. Line 129: delete sentences 19 and 21 to 27. Append, as its last sentence:

   `The implementing session's checks before implementation, and how it builds, reviews and reports the pull request, are in [factory-implementation.md "Implementation reads, selection and build"](factory-implementation.md#implementation-reads-selection-and-build).`
7. Lines 135 (blank) and 136 are deleted.

### 5.2 `docs/agents/factory-planning.md`: new last section

Appended after the "Plan template" section, separated by one blank line, exactly:

```markdown
## Planning and plan-check reads and selection

Moved from [factory.md](factory.md) "Authority reads" and "Item lifecycle" step 3, which keep the catch-up, refresh and authority rules these reads and selections use.

**Planning (`plan-pr`) reads:** [factory-planning.md](factory-planning.md), [pull-requests.md "Rules"](pull-requests.md#rules) (rules 1, 2, 4, and 11 to 13), the catch-up, the approved item plan (factory.md "Item lifecycle" steps 1 and 2) or, for a child issue, the parent plan its body or approval links, the docs/blueprint.md sections and the ADRs under docs/adr/ the plan depends on, and on `main` every file the plan will change and the source of each route of question (d) in [factory-planning.md](factory-planning.md#item-lifecycle-step-1-plan-and-plan-check). The plan file at the commit the current plan comment names. For a revision, also the current plan comment and its newest `## Plan check`.

**Plan check (`plan-check`) reads:** [factory-planning.md](factory-planning.md), [pull-requests.md "Rules"](pull-requests.md#rules) (rules 1, 2, 4, and 11 to 13), the plan file at the commit its prompt names, the selected plan comment, the catch-up, the approved item plan or parent plan as in the planning reads above, every file the plan changes, every source the plan cites, and on `main` the source of each route of question (d) in [factory-planning.md](factory-planning.md#item-lifecycle-step-1-plan-and-plan-check). Not the rest of the thread and not the author's handoffs.

**Selection.** `plan-pr` names a new pull request itself and retains that name when revising its plan. Unapproved or rejected plans remain eligible for revision. When its prompt names a plan file and commit, `plan-check` checks that revision. Otherwise `plan-check` selects the newest plan on the issue whose current revision needs a check under step 1 and has none, whether an item plan under step 1 or a contract-grade plan under factory.md "Item lifecycle" step 3.
```

### 5.3 `docs/agents/factory-implementation.md`: new last section

Appended after the "Merge autonomy" section, separated by one blank line, exactly:

```markdown
## Implementation reads, selection and build

Moved from [factory.md](factory.md) "Authority reads" and "Item lifecycle" step 3, which keep the catch-up, refresh and authority rules these reads and steps use.

**Implementation (`implement-plan`) reads:** [factory-implementation.md](factory-implementation.md), [pull-requests.md](pull-requests.md), the approved plan comment and the plan file at the commit it names, the `## Approval` comment, or the `## Control action` comment under [factory-control.md "Plan approval"](factory-control.md#plan-approval), that approves it if any, the newest `## Plan check` that identifies that plan revision, whichever way it was approved, for its `apply in implementation` findings ([factory-planning.md](factory-planning.md#item-lifecycle-step-1-plan-and-plan-check)), each comment on the issue, or for a child issue on its listed parent items, that names the implementing tool under factory.md "Item lifecycle" step 2, found by script, the time `ready-for-agent` was applied, from the events of the issue or, for a child issue, of its listed parent items, the catch-up, and every file the plan changes. Under [factory-implementation.md "Standing approval"](factory-implementation.md#standing-approval), when no plan is approved, also the current plan comment, the plan file at the commit it names, and the newest `## Plan check` that identifies that revision, for its `apply in revision` findings. For a session that continues a stacked branch, also [factory-stacked.md](factory-stacked.md) and the comment its item 6 names.

**Cold review reads:** The direct review-task inputs under [pull-requests.md](pull-requests.md#rules) rule 8.

**Selection.** Before `implement-plan` accepts a candidate, it verifies the item-level approval and implementing-tool assignment under factory.md "Item lifecycle" step 2 and AGENTS.md "Implementer and reviewer"; if those requirements are not satisfied, it hands off under AGENTS.md GOVERNANCE "Handoffs". `implement-plan` then selects the newest approved contract-grade plan that has a pull request not yet merged, and implements the earliest such pull request in the plan's order, or for a stacked build the pull request that docs/agents/factory-stacked.md "Stacked pull requests" selects.

**Before implementation and build.** Before implementation, the session verifies that the approval, or for standing approval the plan check, identifies the current plan revision and was posted after that plan comment's latest edit; for a contract-grade plan, it names the commit SHA the plan comment currently names, which replaces the posting-time comparison. The implementing session runs the cold review in a fresh-context subagent and uses other subagents only for sizeable, independent work. It follows AGENTS.md in full, including "Before opening a pull request" rules 8, 11 and 13. Authority reads and refreshes follow factory.md "Authority reads". An open question that affects the pull request and has no answer blocks it, and the session hands off. It builds the pull request under docs/agents/factory-implementation.md "Escalation", requests Codex's review in the form AGENTS.md hard safety rule 10 allows, and merges or escalates under the merge rule. Its handoff or completion report links the pull request, the reviewed head commit and the validation evidence when each exists. If work stops before any of these artifacts exists, the handoff names what has not been produced and links the available candidate-selection or blocking-decision evidence instead.

For a factory task on a supported telemetry path, follow [Routine factory use](../operations/factory-braintrust.md#routine-factory-use). The implementing session names a post-close evidence owner in its handoff when it cannot inspect its own closed native session. That owner reports Braintrust capture separately after close; a missing or incomplete capture does not block the task's implementation, review, merge or verdict.
```

The only differences from the moved text are these substitutions, each needed because the text now sits in another file or lost its antecedent: `("Item lifecycle" steps 1 and 2)` to `(factory.md "Item lifecycle" steps 1 and 2)`; `as in the planning row` to `as in the planning reads above`; `It names` to `` `plan-pr` names ``; `a contract-grade plan under step 3` to `a contract-grade plan under factory.md "Item lifecycle" step 3`; `under "Item lifecycle" step 2` and `under step 2` to `under factory.md "Item lifecycle" step 2`; `It then selects` to `` `implement-plan` then selects ``; `It runs the cold review` to `The implementing session runs the cold review`; `follow "Authority reads"` to `follow factory.md "Authority reads"`.

### 5.4 Citation retargets (pinned)

Each replacement is the whole old text to the whole new text; each old text occurs once in its file at the base commit (checked by the prototype script).

| File | Old | New |
|---|---|---|
| `.agents/skills/plan-pr/SKILL.md` | `using its planning reading list,` | `using the planning reads in factory-planning.md "Planning and plan-check reads and selection",` |
| `.agents/skills/plan-check/SKILL.md` | `using its plan-check reading list,` | `using the plan-check reads in factory-planning.md "Planning and plan-check reads and selection",` |
| `.agents/skills/plan-check/SKILL.md` | `and candidate selection under factory.md "Item lifecycle" step 3 is complete.` | `and candidate selection under factory.md "Item lifecycle" step 3 and factory-planning.md "Planning and plan-check reads and selection" is complete.` |
| `.agents/skills/implement-plan/SKILL.md` | `using its implementation reading list,` | `using the implementation reads in factory-implementation.md "Implementation reads, selection and build",` |
| `.agents/skills/implement-plan/SKILL.md` | `Select the plan under factory.md "Item lifecycle" step 3 and derive` | `Select the plan under factory.md "Item lifecycle" step 3 and factory-implementation.md "Implementation reads, selection and build", and derive` |
| `.agents/skills/implement-plan/SKILL.md` | `linking the evidence factory.md "Item lifecycle" step 3 names.` | `linking the evidence factory-implementation.md "Implementation reads, selection and build" names.` |
| `.claude/agents/plan-checker.md` | `commit SHA under docs/agents/factory.md "Item lifecycle" step 3;` | `commit SHA under docs/agents/factory-planning.md "Contract-grade plans and plan-check subagents";` |
| `.codex/agents/plan-checker.toml` | `(docs/agents/factory.md "Item lifecycle" step 3).` | `(docs/agents/factory-planning.md "Contract-grade plans and plan-check subagents").` |
| `docs/agents/factory-stacked.md` | `a session selects as [factory.md "Item lifecycle"](factory.md#item-lifecycle) step 3 sets.` | `a session selects as [factory-implementation.md "Implementation reads, selection and build"](factory-implementation.md#implementation-reads-selection-and-build) sets.` |
| `docs/agents/factory-stacked.md` | `P, as [factory.md "Item lifecycle"](factory.md#item-lifecycle) step 3 sets,` | `P, as [factory-implementation.md "Implementation reads, selection and build"](factory-implementation.md#implementation-reads-selection-and-build) sets,` |
| `docs/agents/factory-stacked.md` | `it builds S as [factory.md "Item lifecycle"](factory.md#item-lifecycle) step 3 sets.` | `it builds S as [factory-implementation.md "Implementation reads, selection and build"](factory-implementation.md#implementation-reads-selection-and-build) sets.` |

### 5.5 Amendment-log entry (`docs/agents/history.md` "Factory amendment log")

Appended to the end of the paragraph that starts `Status: approved by Hari on 2026-10-12.`, after one space:

`Amended in the first prose-cut pull request for issue #826 ([decision 7612631237](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7612631237) points 2 and 8): the planning and plan-check read lists and selection sentences moved from docs/agents/factory.md "Authority reads" and "Item lifecycle" step 3 to docs/agents/factory-planning.md "Planning and plan-check reads and selection"; the implementation and cold-review read lists, the implement-plan selection sentences, the checks before implementation, the build and report sentences and the Braintrust routine-use paragraph moved to docs/agents/factory-implementation.md "Implementation reads, selection and build"; with only references updated; Hari's merge of that pull request is the approval.`

### 5.6 Option B, only if open question 1 selects it

The nine sentences that start `Basis:` in `docs/agents/factory.md` (lines 45, 76, 101, 111, 113, 123, 126, 129, 134 at the base commit) are deleted there and appended to `docs/agents/history.md` as a new last section:

```markdown
## Factory basis citations moved from factory.md

Moved from docs/agents/factory.md in the first prose-cut pull request for issue #826. Each line names the factory.md section the sentence followed.
```

followed by one line per sentence, in file order, `- "<section heading>": <sentence verbatim>`, where `<section heading>` is the `## ` heading of the section that held it (for example `- "Modes of work": Basis: [#138 A3/A4](...)...`). The amendment-log entry of 5.5 then also says `, and its nine "Basis:" citation sentences moved to docs/agents/history.md "Factory basis citations moved from factory.md"` before `; with only references updated`.

## 6. Requirements

### Pull request 1 (`factory split`)

- R1-1. WHEN pull request 1 is built THEN `docs/agents/factory.md` changes exactly as 5.1 states, and nothing else in it changes (5.6 added only under its condition).
- R1-2. WHEN pull request 1 is built THEN `docs/agents/factory-planning.md` and `docs/agents/factory-implementation.md` end with the sections of 5.2 and 5.3, byte for byte, and nothing else in them changes.
- R1-3. WHEN the moved-text check of section 9 runs on the pull request's head THEN it prints `moved-text: PASS`: every sentence deleted from `docs/agents/factory.md` appears in exactly one of the two new sections, after the substitutions listed under 5.3. A sentence it cannot find fails the check with `moved-text: FAIL <sentence>`.
- R1-4. WHEN pull request 1 is built THEN the replacements of 5.4 are made, each once.
- R1-5. WHEN `npm run check:docs` runs on the head THEN it reports no `missing-heading` or `missing-heading-in-file` warning for any file this pull request changes, and no new warning of any kind in those files compared with the base commit.
- R1-6. WHEN the implementer runs `git grep -n -F -e <key> HEAD -- AGENTS.md CLAUDE.md docs/agents docs/engineering .agents .claude .codex scripts` for each key `reading list`, `"Item lifecycle" step 3`, `#item-lifecycle`, `"Authority reads"` and `#authority-reads` THEN each hit whose cited text, at the base commit, is a sentence this pull request moves is retargeted to the new section, in the form 5.4 uses for that file type, and each other hit is left as it is. The pull request's implementation notes list each command, its hit count, and each hit retargeted beyond 5.4. `docs/agents/history.md` and the paths of 3.3 are never edited by this requirement. A hit that would need any change other than a retarget is a stop (section 14).
- R1-7. WHEN `python3 -I scripts/startup-bytes.py measure --rev HEAD` runs on the head THEN each `budget` in `docs/engineering/startup-budgets.md` equals the measured bytes of its cell, `python3 -I scripts/startup-bytes.py check --rev HEAD` prints PASS, and no cell is higher than at the base commit.
- R1-8. WHEN pull request 1 is built THEN `docs/agents/history.md` gains the entry of 5.5, and nothing else in it changes (5.6 added only under its condition).
- R1-9. WHEN pull request 1's description is written THEN it carries a table of all 15 cells, base and head bytes and the difference, computed by script, and the before-measurement of section 10.2 copied unchanged, and states the byte pass mark result under open question 1's answer.

### Pull request 2 (`ceiling and rubric`)

- R2-1. WHEN `scripts/docs-rules.mjs` is read THEN `agentsMaxBytes` is `19671`.
- R2-2. WHEN `AGENTS.md` is 19,671 bytes THEN `npm run check:docs` reports no `agents-size` warning; WHEN it is 19,672 bytes THEN it reports `AGENTS.md is 19672 bytes, exceeding the 19671-byte limit` with rule id `agents-size`, and the scan still exits 0.
- R2-3. WHEN pull request 2 is built THEN line 17 of `docs/engineering/documentation-checks.md` reads exactly:

  `| AGENTS.md size | Root `AGENTS.md` file | UTF-8 byte length exceeds 19671 bytes (limit configured in `scripts/docs-rules.mjs` under [#818 decision 7474759357](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/818#issuecomment-7474759357), lowered by [#826 decision 7612631237](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7612631237) point 3) |`
- R2-4. WHEN pull request 2 is built THEN item 2 of `.agents/skills/repo-review/SKILL.md` "Prose retirement" reads exactly:

  ``2. Search. Run `git grep -n -F -e <key> <revision> -- AGENTS.md CLAUDE.md docs/agents docs/engineering .agents/skills .claude .codex` at the reviewed revision, using `--cached` when the reviewed revision is the staged index, once for each key: the check's script or test path from the repository root; each failure code that the change adds or widens, except a generic code (`error`, `usage`) that names no rule; each .NET analyzer diagnostic ID that the change adds or makes stricter, such as `IDE0130`; and the two search keys of the owning rule's section heading, built as "Governance read set" builds them. Read each matching paragraph, and the owning rule's section. Basis for the heading keys, `docs/engineering` and analyzer IDs: [#826 decision 7597559639](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7597559639).``

  and nothing else in that file changes.
- R2-5. WHEN pull request 2 is built THEN the three `cold-review` `budget` values equal `measure --rev HEAD`, `check --rev HEAD` prints PASS, and no other line of `docs/engineering/startup-budgets.md` changes.
- R2-6. WHEN `AGENTS.md` at pull request 2's base is not 19,671 bytes THEN the implementer stops (section 14).

## 7. Invariants and safety rules

- Move only: no rule's meaning changes. R1-3 checks it mechanically for the moved sentences; the cold review checks the rest.
- No role loses at startup a rule section 4 says it needs: each moved block lands in a file that every role needing it reads at startup (`docs/engineering/startup-budgets.md` read lists).
- No cell grows in pull request 1 (R1-7). Pull request 2 raises only the cold-review cells, in the same pull request as the growth, on a path only Hari merges (decision 7580792334 point 5).
- No file under `results/` or `scenarios/` changes (AGENTS.md GOVERNANCE "Verdict integrity").
- Both pull requests touch Hari-only paths; Hari merges them.

## 8. Standing fixture rule (existing tests)

When an existing test's fixture is rejected by a new check, the implementer does exactly one of: (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce. The rule never permits removing a case, loosening an assertion or changing a check. The implementation notes list each change with the check that forces it; the cold review and Codex review check each listed change. Model: [#404 decision 6830544567](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/404#issuecomment-6830544567) point 2.

Known case: the test `AGENTS.md size check stays quiet at 20480 bytes and warns at 20481 bytes` (`scripts/tests/docs-check.test.mjs:346`) is changed under (b): it becomes `AGENTS.md size check stays quiet at 19671 bytes and warns at 19672 bytes`, with every `20480` replaced by `19671` and every `20481` by `19672`, and the same assertions.

## 9. Test map

| Requirement | Test or check | Inputs | Expected |
|---|---|---|---|
| R1-1, R1-2, R1-4, R1-8 | `git diff --merge-base origin/main HEAD` read against 5.1 to 5.5 | head | only the pinned changes |
| R1-3 | moved-text check (below) | base and head | `moved-text: PASS` |
| R1-5 | `npm run check:docs` | head and base | no new warning in changed files |
| R1-6 | the five `git grep` commands | head | hit counts and dispositions listed |
| R1-7 | `python3 -I scripts/startup-bytes.py check --rev HEAD` | head | PASS; 15 cells not above base |
| R2-1, R2-2 | `npm run test:docs`, case of section 8 | 19,671 and 19,672-byte fixtures | quiet; warning text of R2-2 |
| R2-3, R2-4 | diff read against the pinned lines | head | exact text |
| R2-5 | `python3 -I scripts/startup-bytes.py check --rev HEAD` | head | PASS |

Moved-text check, run from the repository root with no files written:

```bash
python3 -I - <<'EOF'
import re, subprocess
def show(rev, path): return subprocess.run(["git", "show", f"{rev}:{path}"], capture_output=True, text=True, check=True).stdout
def sentences(text, skip=()):
    lines = [l for n, l in enumerate(text.split("\n"), 1) if n not in skip]
    return {s.strip().rstrip(" |") for l in lines for s in re.split(r'(?<=[.;])\s+(?=[A-Z`(\[])', l.strip().lstrip("- ").lstrip("| ")) if s.strip()}
# base lines 6, 7, 79, 80 and 89 are replaced in place by 5.1 items 1 to 4, not moved
base = sentences(show("origin/main", "docs/agents/factory.md"), skip=(6, 7, 79, 80, 89))
head = sentences(show("HEAD", "docs/agents/factory.md"))
dest = show("HEAD", "docs/agents/factory-planning.md") + show("HEAD", "docs/agents/factory-implementation.md")
subs = [('("Item lifecycle" steps 1 and 2)', '(factory.md "Item lifecycle" steps 1 and 2)'), ("as in the planning row", "as in the planning reads above"),
        ("It names", "`plan-pr` names"), ("a contract-grade plan under step 3", 'a contract-grade plan under factory.md "Item lifecycle" step 3'),
        ('under "Item lifecycle" step 2', 'under factory.md "Item lifecycle" step 2'), ("under step 2", 'under factory.md "Item lifecycle" step 2'),
        ("It then selects", "`implement-plan` then selects"), ("It runs the cold review", "The implementing session runs the cold review"),
        ('follow "Authority reads"', 'follow factory.md "Authority reads"')]
bad = []
for s in sorted(base - head):
    for a, b in subs: s = s.replace(a, b)
    for part in [p.strip() for p in s.split(" | ") if p.strip() and not p.strip().startswith("|")]:
        if dest.count(part) != 1: bad.append(part)
print("moved-text: PASS" if not bad else "\n".join("moved-text: FAIL " + b for b in bad))
EOF
```

Rows of the old "Authority reads" table are split on ` | `; their labels (such as `Planning (`plan-pr`)`) end up in the first fragment of each row with the first sentence of the reads, so the check looks each fragment up after the split. Base lines 6, 7, 79, 80 and 89 are skipped because 5.1 replaces them in place. Under option B the nine `Basis:` sentences are checked against `docs/agents/history.md` in the same way, by adding it to `dest`.

## 10. Pass mark and before-measurement (decision 7612631237 point 7)

### 10.1 Bytes

Measured in CI by `python3 -I scripts/startup-bytes.py check --rev HEAD` (`.github/workflows/dotnet-verification.yml:330-331`). The decided mark is a drop of at least 15,000 bytes in each planning, plan-check, implementation and control-session cell, and no cell growing. Section 2.1 shows it cannot be met by this pull request; open question 1.

### 10.2 Tokens and calls: before-numbers, recorded now

Source: local Claude Code main-session transcripts in project folders for this repository, read 2026-12-11 by the script in the appendix (kept outside the repository; a copy is in the issue's side-session notes, not in the repository). A session's role is the one role skill it invokes with the `Skill` tool; a session that invokes two role skills is skipped. Requests are de-duplicated by `message.id`; harness-written `<synthetic>` messages are not counted; no request's lines disagreed. `off-role reads` counts `Read`, `Bash` and `Grep` calls that name a `docs/agents/factory*.md` file the role does not read at startup; recorded only, a crude signal of the failure point 7 names.

| Role | Session start (UTC) | Requests | `cache_read_input_tokens` | `cache_creation_input_tokens` | `input_tokens` | Off-role reads |
|---|---|---|---|---|---|---|
| planning | 2026-12-10T13:17:17Z | 110 | 21906984 | 503636 | 226 | 2 |
| planning | 2026-12-10T20:28:11Z | 77 | 18071382 | 257138 | 162 | 2 |
| implementation | 2026-12-10T18:51:57Z | 29 | 5116051 | 167603 | 64 | 0 |
| implementation | 2026-12-11T05:08:09Z | 25 | 4827241 | 241416 | 56 | 1 |
| implementation | 2026-12-11T05:44:52Z | 44 | 9424315 | 271003 | 96 | 10 |
| plan-check | from [#827 comment 7596642894](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/827#issuecomment-7596642894) | 61 / 58 / 53 | 8003403 / 8243813 / 6748715 | 198621 / 215456 / 201907 | 122 / 116 / 106 | not recorded |
| control-session | none found | - | - | - | - | - |

Medians by script: planning 93.5 requests, 19,989,183 cache-read tokens; implementation 29 and 5,116,051; plan check 58 and 8,003,403.

Selection: the three newest measurable sessions of a role that ended before 2026-12-11T07:00Z, excluding this planning session. Planning has only two. Three older implementation sessions (2026-12-10, started 17:20:30Z within one second of each other) are excluded as not the newest; they also appear to be forks of one session, whose shared early requests would be counted more than once (inference from identical start times). Plan-check before-numbers are subagent transcripts matched to check comments, as #827 recorded them.

These numbers are not a verified publisher receipt (#827 decision 7596495005 point 1); they are labelled interim until #873 lands, as decision 7612631237 point 7 allows.

## 11. Deferred work

- After-measurement of the token part. Evidence: section 10.2 before-numbers. On the verdict path: no; it is a factory-efficiency measure. Responsible: the planning session of the next prose cut of issue #826 (the `AGENTS.md` cut, decision 7612631237 point 4). Stage: after pull request 1 merges, before that session posts its plan. Workload bound: the first 3 measurable sessions of each of the four roles that start after pull request 1's merge commit time, read with the appendix script. Exhaustion action: `record the gap and continue`, naming each role with fewer than 3 sessions. Completion evidence: a table in that plan in the form of 10.2 with the comparison open question 2 sets. Gate it blocks: none on pull request 1 or 2; what a failing result does is open question 2.

## 12. Plan-check questions (docs/agents/factory-planning.md "Item lifecycle step 1: Plan and plan check")

- (a) Effort that scales with a number unknown at planning time: R1-6's search hits (bounded by five `git grep` keys over named paths; 298 pin-search hits for `docs/agents/factory.md` at the base commit, most in paths 3.3 forbids editing); the after-measurement (capped at 3 sessions per role, section 11).
- (b) Stricter than its parent: the parent is decision 7612631237; this plan adds the moved-text check (R1-3) and the "no cell grows" check across all 15 cells, which point 7 states for pull request 1. Reason: a mechanical check is cheaper for Hari's review of a move than reading every moved sentence.
- (c) Dependencies not on `main` and not in the pull request: none for the pull requests. The before-numbers rest on local transcripts, read with the appendix script; checkable against those files.
- (d) Routes:
  - `.NET verification` required check, step "Check startup read budgets": `.github/workflows/dotnet-verification.yml:330-331` at `6a1c5b03` runs `scripts/startup-bytes.py check --rev HEAD`; `docs/engineering/startup-budgets.md:5` states it fails when a budget differs from `measure`. R1-7 and R2-5 set the budgets to the measured values.
  - `docs-advisory` workflow (`.github/workflows/docs-advisory.yml:22-23`): `npm run test:docs` and `npm run check:docs`; not a required check (`docs/engineering/documentation-checks.md:37`). R1-5 and R2-2 make both pass; the section 8 test change keeps `test:docs` passing at the new limit.
  - `.NET verification` step "Test the startup read budget script" (`dotnet-verification.yml:332-333`): runs `scripts/tests/test_startup_bytes.py`, which does not name `docs/agents/factory.md` (`grep -n factory scripts/tests/test_startup_bytes.py`, no hits, 2026-12-11).
  - Next step the goal depends on: the after-measurement (section 11), which reads local transcripts with the appendix script; no repository route.

## 13. Size estimate

Estimate (2026-12-11, basis: the prototype diff and the pinned texts): pull request 1 changes 11 files, about 45 lines added and 30 removed (most lines are long paragraphs). Pull request 2 changes 5 files, about 12 lines added and 12 removed. Size is reported, not enforced.

## 14. Open questions for Hari

1. **Byte pass mark.** Moving one-role rules out of `docs/agents/factory.md` lowers the four cells by 84 to 4,229 bytes, not 15,000 (section 2.1, measured on a prototype). Options:
   - (a) Recommended: split as decided plus option B (move the nine `Basis:` citation sentences to `docs/agents/history.md`, as pull request 819 moved basis sections), and replace the 15,000 mark with: every planning, plan-check, implementation and control-session cell drops, and no cell grows; the drops are recorded in the pull request. Measured on the prototype: -1,889 to -6,034. Reason: it is a pure move that the moved-text check can verify, so review is cheap; the larger saving needs rewording, which deserves its own plan and its own review.
   - (b) Split only as decided (option A), same replacement mark. Measured: -84 to -4,229. Implementation gains almost nothing.
   - (c) Keep 15,000 and add to pull request 1 a rewording of the shared rules of "Authority reads" and "Item lifecycle" to about 11,000 bytes shorter (estimate, from section 2.1). This changes binding rule text and needs its own requirements; it would be a new plan revision.
   - (d) Drop pull request 1 and start with the `AGENTS.md` cut, which all 15 cells read, including cold review; `docs/agents/factory.md` is read by 12.
2. **Token pass mark.** (i) No local control-session transcript exists, so its before-number cannot be taken; options: waive the token part for the control session in this cut (recommended), or hold pull request 1's merge until a control session has run and use it as the before-set. (ii) Which statistic decides "does not rise" and "falls": the median of the three after-sessions against the median of the before-set (recommended, least sensitive to one long task), or every after-session. (iii) What a failure does: report it to Hari in the next cut's plan with the numbers and take no other action (recommended, because the comparison has low power, section 2.2), or revert pull request 1.

## 15. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope: any pinned text of section 5, a file outside section 3, a hit under R1-6 that needs more than a retarget, a cell that would grow in pull request 1, or `AGENTS.md` not 19,671 bytes at pull request 2's base.

## 16. Sources

- Issue #826 decisions and approval listed in section 1.
- [#827 comment 7596642894](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/827#issuecomment-7596642894): plan-check before-numbers and method.
- `docs/engineering/startup-budgets.md` (read lists, budgets) and `scripts/startup-bytes.py` (measure, check) at `6a1c5b03`.
- `scripts/docs-rules.mjs:7` and `scripts/tests/docs-check.test.mjs:346-361` at `6a1c5b03`.
- `.agents/skills/repo-review/SKILL.md` "Governance read set" and "Prose retirement" at `6a1c5b03`.
- `.editorconfig:7` at `6a1c5b03`: `dotnet_diagnostic.IDE0130.severity = error`, the source of the analyzer ID example in R2-4.
- No Kafka, librdkafka, Confluent.Kafka or Azure Event Hubs behaviour is relied on, so plan rule 1 needs no documentation tool.

## 17. Reading list

```reading-list
base 6a1c5b03a80a3f6240af03370a3a9a97a662784b
change docs/agents/factory.md
change docs/agents/factory-planning.md
change docs/agents/factory-implementation.md
change docs/agents/factory-stacked.md
change docs/agents/history.md
change .agents/skills/plan-pr/SKILL.md
change .agents/skills/plan-check/SKILL.md
change .agents/skills/implement-plan/SKILL.md
change .claude/agents/plan-checker.md
change .codex/agents/plan-checker.toml
change docs/engineering/startup-budgets.md
change scripts/docs-rules.mjs
change scripts/tests/docs-check.test.mjs
change docs/engineering/documentation-checks.md
change .agents/skills/repo-review/SKILL.md
section docs/agents/factory.md lines 1-19
section docs/agents/factory.md heading Authority reads
section docs/agents/factory.md heading Item lifecycle
section docs/agents/factory.md heading Modes of work
section docs/agents/factory.md heading Decision log
section docs/agents/factory-planning.md heading Plan template
section docs/agents/factory-implementation.md heading Standing approval
section docs/agents/factory-implementation.md heading Merge autonomy
section docs/agents/factory-stacked.md heading Stacked pull requests
section docs/agents/history.md heading Factory amendment log
section .agents/skills/plan-pr/SKILL.md heading Steps
section .agents/skills/plan-check/SKILL.md heading Steps
section .agents/skills/implement-plan/SKILL.md heading Steps
section .claude/agents/plan-checker.md lines 1-5
section .codex/agents/plan-checker.toml lines 1-5
section docs/engineering/startup-budgets.md lines 1-10
section scripts/docs-rules.mjs lines 1-20
section scripts/docs-rules.mjs lines 80-88
section scripts/tests/docs-check.test.mjs lines 346-361
section docs/engineering/documentation-checks.md line 17
section docs/engineering/documentation-checks.md line 37
section .agents/skills/repo-review/SKILL.md heading Governance read set
section .agents/skills/repo-review/SKILL.md heading Prose retirement
section .github/workflows/dotnet-verification.yml lines 326-334
section .github/workflows/docs-advisory.yml lines 1-23
section scripts/startup-bytes.py lines 1-40
section scripts/tests/test_startup_bytes.py lines 1-20
```

## Appendix: transcript measurement script

Kept outside the repository; run as `python3 -I role_tokens.py ~/.claude/projects '*eventhubs-kafka-dotnet*'`. It prints numbers, dates and roles only.

```python
"""Per-role request and input-token counts from local Claude Code main-session transcripts.

Prints numbers, dates and the role only: no transcript content, path or session id.
A session's role is the role skill it invokes with the Skill tool (plan-pr, plan-check,
implement-plan, control-session); sessions invoking more than one role skill are skipped.
"""
import json, sys, re
from pathlib import Path

ROLE = {"plan-pr": "planning", "implement-plan": "implementation", "control-session": "control-session", "plan-check": "plan-check"}
FIELDS = ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")
FACTORY = re.compile(r"docs/agents/(factory[a-z-]*)\.md")
OWN = {"planning": {"factory", "factory-planning"}, "plan-check": {"factory", "factory-planning"}, "implementation": {"factory", "factory-implementation"}, "control-session": {"factory", "factory-control"}}

def main(root, glob):
    out = []
    for d in Path(root).glob(glob):
        for f in d.glob("*.jsonl"):  # main sessions only; subagents live in <session>/subagents/
            roles, reqs, names, times, bad = set(), {}, [], [], False
            for line in f.read_text(encoding="utf-8", errors="replace").splitlines():
                try: row = json.loads(line)
                except Exception: continue
                if row.get("timestamp"): times.append(row["timestamp"])
                m = row.get("message")
                if row.get("type") != "assistant" or not isinstance(m, dict): continue
                for part in m.get("content") or []:
                    if isinstance(part, dict) and part.get("type") == "tool_use":
                        inp = part.get("input") or {}
                        if part.get("name") == "Skill" and inp.get("skill") in ROLE: roles.add(ROLE[inp["skill"]])
                        if part.get("name") in ("Read", "Bash", "Grep"):
                            names.append(set(FACTORY.findall(json.dumps(inp))))
                if m.get("model") == "<synthetic>": continue
                u = m.get("usage")
                if not u or not m.get("id"): continue
                v = tuple(u.get(k, 0) or 0 for k in FIELDS)
                if reqs.setdefault(m["id"], v) != v: bad = True
            if len(roles) != 1 or not reqs: continue
            role = roles.pop(); off = sum(1 for n in names if n - OWN[role])
            out.append((min(times), max(times), role, len(reqs), *[sum(x[i] for x in reqs.values()) for i in range(3)], off, bad))
    out.sort()
    print("start\tend\trole\trequests\tinput_tokens\tcache_creation\tcache_read\toff_role_factory_tool_calls\tdisagree")
    for r in out: print("\t".join(map(str, r)))

main(sys.argv[1], sys.argv[2])
```
