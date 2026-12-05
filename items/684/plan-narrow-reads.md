# Plan: narrow-reads (issue 684)

Revision: r5. Base commit: `main` at `51af6c28b497a3250365f72c9887fb8380fc3dff`.

This plan changes one file, the `repo-review` skill. A cold review of a governance diff keeps reading AGENTS.md and CLAUDE.md in full. It stops reading the three factory files in full and reads instead the sections the diff touches, the sections those sections cite, and the sections that cite them, found by a recorded `git grep`.

## 1. Goal and authority

Goal: cut what a cold reviewer reads of docs/agents/factory.md, docs/agents/factory-implementation.md and docs/agents/factory-control.md for a diff under `AGENTS.md`, `CLAUDE.md`, `docs/agents/`, `.agents/skills/`, `.claude/` or `.codex/`, and for a diff under `items/`. AGENTS.md and CLAUDE.md stay full reads for governance diffs, so rules in those two files that apply to a diff by its subject, with no citation either way, stay in the read set ([plan check 7433583682](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/684#issuecomment-7433583682), finding 1). Rules in uncited sections of the three factory files are read only when a touched, cited or citing section brings them in.

Authority, in creation order:

- The body of issue 684 (author `haripraghash-bot`, `MEMBER`, created 2026-12-04T07:08:49Z; body text unchanged since creation as quoted here, `updated_at` 2026-12-05T07:11:09Z at the time of reading, moved by comment activity). It proposes the narrowed read, asks the plan to test it against a past governance pull request whose cold review found a cross-section contradiction, and asks the plan to name the sections the `items/` row needs.
- [Decision 7433435180](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/684#issuecomment-7433435180) on issue 684 (2026-12-05, carrying `Confirmation: thumbs-up required`; `python3 scripts/decision-log.py --issue 684` reports the thumbs-up from `haripraghash`, exit 0, run 2026-12-05). Its points, as this revision applies them:
  1. Revise C4: a touched line in docs/agents/pull-requests.md "Rules" adds the key `"Before opening a pull request"`; the hard safety rule key runs case-insensitively as `safety rule`; T5 gets literal counts for both on the base commit. Apply the non-blocking notes of [plan check 7433305420](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/684#issuecomment-7433305420). Applied in C4, I2, T3, T5 and section 9 (a).
  2. Apply that check's finding 2, the line citation of items/412/receipt.md. Applied in T2 and section 11.
  3. Keep the three additions beyond the issue's proposal: cited sections (C4 item 2), AGENTS.md "Skills" for skill diffs, and the four more sections in the `items/` row (C3). AGENTS.md "Skills" is now read for every governance diff, because decision 7433844423 point 1 keeps AGENTS.md in full; C4 no longer names it separately.
  4. Adopt [decision 7404348154](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/687#issuecomment-7404348154) on issue 687 for this item. Decision 7433844423 point 4 replaces the "682 and 683" ordering this point adopted.
  5. Static read-set check only; no live cold-review replay. T2 stays static; no acceptance command runs a reviewer on a past diff.
  6. That revision got a new plan check and went back to Hari.
- [Decision 7433844423](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/684#issuecomment-7433844423) on issue 684 (2026-12-05, Hari's answer in chat to [handoff 7433594207](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/684#issuecomment-7433594207) on revision r3, carrying `Confirmation: thumbs-up required`; `python3 scripts/decision-log.py --issue 684` reports the thumbs-up from `haripraghash`, exit 0, run 2026-12-05). Hari's words: "684: always read AGENTS.md and CLAUDE.md in full, add the two sections, apply the wording fix, wait for 682 only." Its points, as this revision applies them:
  1. Option (b) of check 7433583682 finding 1: the governance row keeps AGENTS.md and CLAUDE.md as full reads, and applies the narrowed read set only to the three factory files. Applied in C2, C4, T2, T5 and section 7. Reading taken: the read set replaces the full read of the three factory files. It still adds the touched, cited and citing sections of other Markdown files under `docs/agents/` and the citing files under `.agents/skills/`, `.claude/` and `.codex/`, as r3 did and as the issue body proposes ("every skill that cites a touched section"). The old rubric did not read those, so they add reads and narrow nothing. The search no longer covers AGENTS.md and CLAUDE.md, which are read in full.
  2. Add factory.md "Authority reads" and "Control session" "Engineering choices" to the `items/` row. Applied in C3.
  3. The precondition wording fix. Applied verbatim in P2 below (P3 in r3).
  4. Implementation waits for the issue 682 collector only, not for issue 683. Applied as the preconditions below; r3's P2 (issue 683 merged) is removed.
  5. That revision got a new plan check and went back to Hari.
- [Decision 7434145933](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/684#issuecomment-7434145933) on issue 684 (2026-12-05, Hari's answer in chat to [handoff 7434078957](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/684#issuecomment-7434078957) on revision r4, carrying `Confirmation: thumbs-up required`; `python3 scripts/decision-log.py --issue 684` reports the thumbs-up from `haripraghash`, exit 0, run 2026-12-05). Hari's words: "684: apply the recommended fallback and the check's notes". Its points, as this revision applies them:
  1. Option (a) of [plan check 7434068894](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/684#issuecomment-7434068894) finding 1: the C4 fallback sentence is split into the two sentences the decision gives, verbatim, and section 8 states that a reviewer that cannot run the search falls back to the old full read. Applied in C4, R9, T1 and sections 8 and 9 (a).
  2. The check's notes: section 9 (b) lists the docs/agents/antigravity.md sections among the added reads; T1 drops R1; I2 and T4 run `npm run check:docs` on the staged file before the working-tree swap of each review round; C4 item 2 states that a citation of a `###` subsection brings in its whole `##` section. Applied in sections 9 (b) and 7, I2, T3, T4 and C4 item 2.
  3. This revision gets a new plan check and goes back to Hari for approval naming its commit. Implementation still waits for the issue 682 collector (decision 7433844423 point 4; preconditions below).
- Comments 7433079258, 7433471984, 7433944454 and 7434155373 are `## Control action` comments that record the start of planning sessions. None carries the engineering-choice or check-cap-extension line, so none is authority.

Precondition for implementation (decision 7433844423 point 4, with decision 7404348154 as decision 7433435180 point 4 adopted it: "the next real item is measured after each before the next starts"). The implementing session builds nothing until both of these hold, each checked by REST and recorded in the PR implementation notes:

- P1. A pull request that closes or names issue 682 and adds the per-session turn and token collector is merged to `main`.
- P2. A comment by an account whose author_association is OWNER, MEMBER or COLLABORATOR, on issue 682, 683 or 687, records a measurement with the issue 682 collector of a session that ran after the P1 pull request merged.

When P1 or P2 does not hold, the implementing session hands off under AGENTS.md GOVERNANCE "Handoffs", naming each failing precondition and the evidence read. On 2026-12-05 issue 682 is open, so P1 does not hold.

The skill is a protected path and a Hari-only path (AGENTS.md GOVERNANCE "Merge rule"; AGENTS.md "Skills": a repository-owned skill changes only through a pull request to Hari). The pull request waits for Hari's merge.

## 2. Scope

Files allowed to change:

- `.agents/skills/repo-review/SKILL.md`

Paths that must not change: every other path. In particular `AGENTS.md`, `CLAUDE.md`, `docs/agents/`, `.claude/agents/repo-reviewer.md`, `.claude/skills/` (symlinks), `.codex/`, `scripts/`, `items/` (other than this plan file on the plan branch) and `.github/`.

Why no other file changes: on `main` at the base commit, `git grep -n -i -E 'repo-review|rubric|in full' -- AGENTS.md CLAUDE.md docs/agents .agents/skills .claude/agents .codex` finds no text that states the cold reviewer reads the factory files in full. AGENTS.md line 103 calls `repo-review` "the rubric" without listing reads. AGENTS.md line 119 says a cold reviewer reads docs/agents/pull-requests.md through the rubric, which stays true (rubric row 1 is unchanged). CLAUDE.md line 46 says the reviewer "reads the rules its skill names, at the versions the skill's step 2 sets", which stays true. docs/agents/antigravity.md line 27 tells the Antigravity reviewer to follow the skill exactly, which stays true. No test asserts the skill's text: `git grep -n 'repo-review' -- scripts tests` finds only a fixture path in `scripts/tests/docs-check.test.mjs` line 116, whose content is a synthetic `S886` string.

## 3. External contracts

The contract is the skill text that every cold reviewer applies. The literal texts below are pinned. The implementer applies them exactly, at the places named, and changes nothing else in the file.

### C1. Step 2, first sentence

Replace, in `## Steps` item 2:

```
For each file in the applicable review scope, find its rows in the rubric below and read every document those rows name.
```

with:

```
For each file in the applicable review scope, find its rows in the rubric below and read every document and section those rows name.
```

The rest of item 2 is unchanged.

### C2. Rubric row for governance paths

Replace the row:

```
| `AGENTS.md`, `CLAUDE.md`, `docs/agents/`, `.agents/skills/`, `.claude/`, `.codex/` | AGENTS.md in full; CLAUDE.md; docs/agents/factory.md, docs/agents/factory-implementation.md and docs/agents/factory-control.md in full |
```

with:

```
| `AGENTS.md`, `CLAUDE.md`, `docs/agents/`, `.agents/skills/`, `.claude/`, `.codex/` | AGENTS.md in full; CLAUDE.md in full; the governance read set ("Governance read set" below) in place of docs/agents/factory.md, docs/agents/factory-implementation.md and docs/agents/factory-control.md in full |
```

### C3. Rubric row for `items/`

Replace the row:

```
| `items/` | docs/agents/factory.md, docs/agents/factory-implementation.md and docs/agents/factory-control.md in full |
```

with:

```
| `items/` | docs/agents/factory.md "Outcome responsibility" with its subsections, "Authority reads", "Decision log", "Item lifecycle", "Control session" "Engineering choices" and "Plan template"; docs/agents/factory-implementation.md "Standing approval"; the `plan-pr` skill's "Plan rules" |
```

Basis for each section, read on `main` at the base commit:

- "Item lifecycle": step 3 defines a contract-grade plan file and its sections (factory.md line 135); step 1 defines plan-text rules and the plan-check questions (line 114).
- "Plan template": the item plan template (lines 177 to 192).
- "Outcome responsibility" with its subsections "Act or ask" and "Deferred work in plans": step 3 requires a `Deferred work` section under "Deferred work in plans" (line 135), and the planning duty is in the table at line 49.
- "Authority reads": the reads a planning session makes and the catch-up that selects decisions and control actions (section from line 70); a plan file's authority list relies on it. Added by decision 7433844423 point 2.
- "Decision log": line 108 says no session writes or updates `items/<issue number>/state.md`. A diff that writes one breaks that rule, so the row must reach it.
- "Control session" "Engineering choices": which `## Control action` answers count as authority for a plan (subsection from line 151). Added by decision 7433844423 point 2.
- factory-implementation.md "Standing approval": plans written under standing approval follow it (factory.md line 137 moves it there).
- the `plan-pr` skill's "Plan rules": plan rules 1 to 6 (skill section from line 48), which the plan-check skill verifies.

The issue named "Item lifecycle" and "Plan template". Decision 7433435180 point 3 kept four more; decision 7433844423 point 2 added two.

### C4. New section "Governance read set"

Insert this section after the rubric table and before `## Report`, with one blank line before and after:

```
## Governance read set

Build this set when the review scope touches a file under `AGENTS.md`, `CLAUDE.md`, `docs/agents/`, `.agents/skills/`, `.claude/` or `.codex/`. AGENTS.md and CLAUDE.md are read in full under the rubric; this set decides what else is read. A section is the text from a line that starts with `## ` to the next such line or the end of the file, its `###` subsections included. Text before the first such line is the file's preamble.

1. Touched sections. In `AGENTS.md`, `CLAUDE.md` and each Markdown file under `docs/agents/`, every section or preamble that holds a line the diff adds, removes or changes: a removed line is located on the comparison revision and an added line on the reviewed revision. Read each touched section of a Markdown file under `docs/agents/`. Every other touched file under `.agents/skills/`, `.claude/` or `.codex/` is read in full.
2. Cited sections. Every section of a Markdown file under `docs/agents/` that a touched section, or a touched file read in full, names by its heading. A citation that names a `###` subsection, by its heading or its link anchor, brings in the whole `##` section that holds it.
3. Citing sections. Every section of each Markdown file under `docs/agents/`, and every file under `.agents/skills/`, `.claude/` and `.codex/`, that contains a search key below. Read a matching section of those Markdown files; read a matching file under the three directories in full. Find the matches with `git grep -n -F -e <key> <revision> -- docs/agents .agents/skills .claude .codex`, run once with `origin/main` as `<revision>` and once with the reviewed revision, using `--cached` in place of `<revision>` when the reviewed revision is the staged index.

The headings of a touched section are its `## ` heading and the `### ` heading of each subsection that holds a line the diff adds, removes or changes, each taken on the comparison revision and on the reviewed revision. Each heading gives two search keys: the heading cut before the first ` (` and written in double quotes, such as `"Item lifecycle"` or `"Merge rule"`; and the cut heading as a link anchor: `#`, then the cut heading in lower case with each space replaced by `-` and every character other than a letter, digit or `-` removed, such as `#item-lifecycle` or `#deferred-work-in-plans`. A touched line in AGENTS.md "Hard safety rules" adds the key `safety rule`, searched without regard to case: add `-i` to the `git grep` command for that key. A touched line in docs/agents/pull-requests.md "Rules" adds the key `"Before opening a pull request"`, because those rules are cited by the AGENTS.md section that holds their numbers. A key is a fixed string, so it also matches longer text, such as `#rules` inside `#ruleset`; keep such a match, which only adds reads. A preamble has no search key. The search keys of a touched file read in full are its path from the repository root and, for a skill or agent definition, its name: the skill's directory name or the agent file's name without its extension, such as `plan-check`.

Apply items 2 and 3 once, to the touched sections and files only, not to the sections they bring in. When a touched section cannot be located, read that file in full. When a search cannot be run or fails, read docs/agents/factory.md, docs/agents/factory-implementation.md and docs/agents/factory-control.md in full and say so in the report. Rubric row 1 and the row for a file that a rule elsewhere cites by name still apply.
```

### C5. Report paragraph

Insert this paragraph in `## Report`, after the paragraph that starts "Identify the review mode" and before the paragraph that starts "Each finding's location":

```
When the scope has a governance read set, list its touched sections, each `git grep` command run with the number of lines it matched, and every section and file read under "Governance read set".
```

## 4. Requirements

- R1. WHEN the pull request is opened THEN `git diff --name-only origin/main...HEAD` prints exactly `.agents/skills/repo-review/SKILL.md`.
- R2. WHEN the skill on the branch is compared with the base commit THEN the only differences are C1 to C5, applied literally at the places named; no other line of the file changes.
- R3. WHEN a governance read set is built for the diff of the issue 412 pull request's first reviewed revision, by the procedure C4 states, together with the full reads of AGENTS.md and CLAUDE.md that C2 keeps, THEN the reads contain the sections that hold the evidence of the two cross-section findings in section 7 ("Test map", T2). WHEN they do not THEN the implementer stops under the stop rule; the plan's design has failed its own test.
- R6. WHEN a touched line sits in a `###` subsection, such as an AGENTS.md GOVERNANCE rule, THEN C4 gives that subsection's heading as search keys, and the citing sections found include those that cite the rule as `GOVERNANCE "<rule>"` (T5).
- R7. WHEN a touched line sits in AGENTS.md "Hard safety rules" THEN the key `safety rule` is searched with `-i` and the citing sections found include those that write "Hard safety rule" or "safety rules" (T5). WHEN a touched line sits in docs/agents/pull-requests.md "Rules" THEN the key `"Before opening a pull request"` is searched and the citing sections found include those that cite those rules as `"Before opening a pull request" rule N` (T5).
- R8. WHEN the review scope touches a governance path THEN the rubric names AGENTS.md in full and CLAUDE.md in full for it, whatever the governance read set contains (C2, T1).
- R9. WHEN a reviewer cannot run a C4 search, or a search fails, THEN the skill directs it to read docs/agents/factory.md, docs/agents/factory-implementation.md and docs/agents/factory-control.md in full and to say so in the report, which is the read the old rubric required (C4, T1).
- R4. WHEN the cold review of this pull request runs THEN it applies the rubric of `origin/main`, with full reads, not the narrowed rubric this pull request introduces (invariant I2).
- R5. WHEN the skill's step 2 sentence about applying the `origin/main` version of a changed document is read on the branch THEN it is unchanged.

## 5. Invariants and safety rules

- I1. Rubric row 1 ("anything") is unchanged: AGENTS.md all of GOVERNANCE, "Code Review Rules", writing standards, docs/agents/pull-requests.md in full and the originating specification stay on every review.
- I2. The pull request that introduces the narrowed rubric is reviewed under the full rubric, in every cold-review round that docs/agents/pull-requests.md rule 8 allows for it. The reviewer agent loads the skill from the working tree (skill step 2, line 13 on `main`), so during each round the implementer keeps the change in the index and the `origin/main` version in the working tree. For each round, in this order: with the change staged and the working tree still holding the branch version, the implementer runs `npm run check:docs`, which reads the working tree (T4); then it writes the `origin/main` version to the working tree with `git show origin/main:.agents/skills/repo-review/SKILL.md > .agents/skills/repo-review/SKILL.md`; then, before spawning the reviewer, `git diff --quiet origin/main -- .agents/skills/repo-review/SKILL.md` exits 0 and `git diff --cached --quiet origin/main -- .agents/skills/repo-review/SKILL.md` exits 1. The review diff is written from the index as CLAUDE.md "Before opening a pull request" item 2 states. After each round's report, the working tree is restored from the index with `git checkout -- .agents/skills/repo-review/SKILL.md`, and a fix made after a round is staged before the next round's checks.
- I3. No safety rule of AGENTS.md GOVERNANCE changes. No workflow, Azure path, expected outcome, verdict or `results/` file is touched.
- I4. The narrowed read never removes a document that a rule elsewhere cites by name: the last rubric row stays.
- I5. For a governance diff, AGENTS.md and CLAUDE.md are never narrowed (decision 7433844423 point 1).

## 6. Plan rules

- Rule 1 (external behaviour): the plan relies on no Kafka, librdkafka, Confluent.Kafka or Azure Event Hubs behaviour. It relies on `git grep -F` matching a fixed string, which is standard Git behaviour on the session's Git.
- Rule 2 (existing tests): the plan adds or tightens no check, so the standing fixture rule has no case. No existing test asserts the skill's text (section 2).
- Rule 3 (live assumptions): none. The plan has no deployment assumption.
- Rule 4 (size estimate): one pull request, 1 file, about 20 added and 3 removed lines. Estimate, from the literal texts above, 2026-12-05.
- Rule 5 (base commit): `51af6c28b497a3250365f72c9887fb8380fc3dff`.
- Rule 6 (model evaluation sample size): the plan runs no model evaluation.

## 7. Test map

No automated test covers skill prose, and this plan adds none. The checks are acceptance commands and one recorded replay.

- T1 (R2, R5, R8, R9, I1, I5). A script reads each literal "replace" text and its replacement from this plan file at its commit, applies them to `git show origin/main:.agents/skills/repo-review/SKILL.md`, inserts C4 and C5 at the places named, and compares the result with the branch file. Expected output: `identical`. Any other output fails R2.
- T2 (R3). Replay on the issue 412 pull request (pull request 413). Comparison revision `4163cd1afcfb4a3564c80f0eda9aff76cb0a9fe0`; reviewed revision `ea97817a92f762421a85ede04433a34617c129a7`, the content its round 1 cold review reviewed (items/412/receipt.md line 32 names "ea978170", a mistyped prefix; the pull request's first commit is `ea97817a92`). The implementer builds the read set by C4, using `4163cd1afcfb4a3564c80f0eda9aff76cb0a9fe0` in place of `origin/main` and `ea97817a92f762421a85ede04433a34617c129a7` as the reviewed revision. Expected values, from a planning-time script on 2026-12-05 (evidence below):
  - Touched sections: `docs/agents/factory.md` preamble, "Authority reads" and "Item lifecycle"; `docs/agents/pull-requests.md` "Rules". Files read in full: `.agents/skills/implement-plan/SKILL.md`, `.agents/skills/plan-check/SKILL.md`, `.agents/skills/plan-pr/SKILL.md`, `.claude/agents/plan-checker.md`; and AGENTS.md and CLAUDE.md under C2.
  - Citing sections and files not already touched include `docs/agents/factory.md` "Execution and review record", "Item state file", "Escalation" and "Measuring the gate", `docs/agents/pull-requests.md` preamble, `.agents/skills/repo-review/SKILL.md` and `.claude/agents/repo-reviewer.md`.
  - Finding round 1 item 4 (items/412/receipt.md line 78, "plan-check skill paraphrased the dry-run gate"): the touched file is the plan-check skill; the rule it breaks is AGENTS.md line 99 at the comparison revision, in "Skills" ("never paraphrases a rule that stops, caps or gates work"). "Skills" is untouched by the diff. It must be in the reads; it is, because C2 reads AGENTS.md in full.
  - Finding round 1 item 1 (line 75, "plan-pr check before plan comment exists"): the contradiction is between the plan-pr skill and factory.md "Item lifecycle" step 3. Both must be in the set; both are touched.
  - Pass: both evidence sections are in the reads. The implementer records the commands, their match counts and the set in the PR implementation notes.
- T3 (I2). For each round, `npm run check:docs` runs before the working-tree swap of I2, and before spawning the cold reviewer the two `git diff --quiet` commands of I2 exit 0 and 1. The implementer records, for each round, that order and both exit statuses in the self-review record.
- T5 (R6, R7). Search keys for touched rules, run on `main` at the base commit `51af6c28b497a3250365f72c9887fb8380fc3dff` with the C4 `git grep` command (paths `docs/agents .agents/skills .claude .codex`). Expected counts and lines:
  - A diff touching a line in AGENTS.md "Merge rule": C4 gives the headings `GOVERNANCE (approved by Hari; ...)` and `Merge rule`, so the keys are `"GOVERNANCE"`, `#governance`, `"Merge rule"` and `#merge-rule`. Key `"Merge rule"` matches 12 lines and `#merge-rule` 0. The 12 include `docs/agents/factory-implementation.md` lines 31 and 68, `docs/agents/factory.md` line 130, `docs/agents/antigravity.md` line 17 and `.agents/skills/control-session/SKILL.md` lines 18, 26 and 82, so factory-implementation.md "Escalation" and "Sequence to start the factory", factory.md "Item lifecycle", antigravity.md "Merging" and the control-session skill are citing.
  - A diff touching a line in AGENTS.md "Hard safety rules": the key `safety rule`, searched with `-i`, matches 22 lines. They include `docs/agents/factory.md` lines 7, 21, 88, 114, 133, 135, 138, 142, 257, 259 and 261, `.agents/skills/repo-review/SKILL.md` line 31 ("safety rules 8 and 9"), `.agents/skills/control-session/SKILL.md` lines 18, 22, 24 and 61, and `.agents/skills/plan-pr/SKILL.md` lines 59 and 65, so factory.md "Hard safety rule 8: basis and decision history" (heading at line 257), the repo-review skill, the control-session skill and the plan-pr skill are citing.
  - A diff touching a line in docs/agents/pull-requests.md "Rules": the key `"Before opening a pull request"` matches 28 lines. They include `docs/agents/factory.md` lines 79, 114, 127, 138, 217, 237, 240 and 241, `docs/agents/factory-implementation.md` lines 17, 19 and 27, `docs/agents/antigravity.md` lines 21, 24 and 26, and `.claude/agents/repo-reviewer.md` lines 3 and 11, so factory.md "Authority reads", "Item lifecycle", "Evidence pack" and "Measuring the gate", factory-implementation.md "Execution and review record" and "Escalation", and the repo-reviewer agent definition are citing. The keys `"Rules"` and `#rules` of that section match 0 lines and 1 line (`docs/agents/factory.md` line 225, `#ruleset`).
  - A diff touching factory.md "Deferred work in plans": the key `#deferred-work-in-plans` matches 2 lines, `docs/agents/factory.md` lines 135 and 179.
  - The implementer runs these five searches and records the commands and counts in the PR implementation notes. A different count is recorded with the matching lines; a missing listed line fails R6 or R7.
- T4. `npm run check:docs`, run with the change staged and the working tree holding the branch version, before the working-tree swap of I2 in each review round, and once more on the final head: no warning on a line this pull request changes.

Planning-time evidence for T2: a scratch script, not committed, computed touched sections from the `git diff` of the two revisions and citing sections from `git grep -n -F` of the keys on both revisions, over `docs/agents .agents/skills .claude .codex`, with `##` sections as defined in C4. Keys: `"Authority reads"`, `#authority-reads`, `"Item lifecycle"`, `#item-lifecycle`, `"Rules"`, `#rules`, `"Before opening a pull request"`, `implement-plan`, `plan-check`, `plan-checker`, `plan-pr` and the four touched file paths. Output: the touched sections and citing sections listed above. The script did not compute cited sections (C4 item 2), so T2 lists lower bounds for the set.

Byte comparison, measured by script on 2026-12-05, one diff only. At the base commit the three factory files total 94,151 bytes (72,764 + 16,787 + 4,600) and AGENTS.md and CLAUDE.md 41,294 (30,288 + 11,006), by `git cat-file -s`. At `ea97817a92f762421a85ede04433a34617c129a7`, before factory-implementation.md and factory-control.md existed, factory.md was 53,908 bytes; its touched and citing sections listed in T2 total 38,880 bytes, before cited sections. Bytes are not tokens, and one diff is not a sample: the saving per review is not measured. "Item lifecycle" alone is a large share of factory.md, so a diff that touches it keeps most of that file in the set.

## 8. Deployment assumptions

None. The plan changes skill prose only and relies on no deployed container, image, chart or runtime. The narrowed read relies on one tool, `git grep -F`, run in the reviewer's own session. `.claude/agents/repo-reviewer.md` grants the Claude reviewer `Bash`. Whether the Antigravity cold reviewer, a `research` subagent described in docs/agents/antigravity.md line 27 as having "read-only tools for exploring the codebase", can run it is not stated there, and `.codex/` holds no reviewer definition. No assumption about it is needed: a reviewer that cannot run the search, or whose search fails, falls back under C4 to the old full read of docs/agents/factory.md, docs/agents/factory-implementation.md and docs/agents/factory-control.md and says so in its report (R9; decision 7434145933 point 1). Such a reviewer gets no saving and loses no coverage against the old rubric.

## 9. Plan-check questions (docs/agents/factory.md "Item lifecycle" step 1)

- (a) Effort that scales with a number unknown at planning time: the T2 replay scales with the number of `git grep` matches, bounded by the four searched paths at two revisions. No cap is needed: it is one replay of one diff. The T5 searches are five fixed searches at one commit with pinned counts. The cold review of this pull request follows docs/agents/pull-requests.md rule 8's budget, in every round (I2). The read set of a future review under C4 also scales with matches, and C4 sets no cap on it: when a key matches a third-party skill file under `.agents/skills/`, that file is read in full. Its worst case is the full read of AGENTS.md, CLAUDE.md and the three factory files that the old rubric required, plus every other Markdown section under `docs/agents/` and every file under `.agents/skills/`, `.claude/` and `.codex/` that matches a key. A reviewer that cannot run the search reads the old rubric's full set (C4 fallback, R9), which is bounded.
- (b) Stricter than the parent: there is no parent plan. Against the issue's proposal, the plan is stricter in five places: it reads AGENTS.md and CLAUDE.md in full (decision 7433844423 point 1); it adds cited sections (C4 item 2), and a citation of a `###` subsection brings in its whole `##` section; its `items/` row names six sections the issue did not (C3); it reads AGENTS.md "Skills" for skill diffs, now through the full read; and it reads the touched, cited and citing sections of docs/agents/antigravity.md, a file the issue's list ("AGENTS.md, CLAUDE.md, factory.md, pull-requests.md and every skill") does not name, by the reading section 1 takes of decision 7433844423 point 1. On `main` at the base commit, docs/agents/antigravity.md is the only Markdown file under `docs/agents/` outside the three factory files and docs/agents/pull-requests.md, which rubric row 1 reads in full. Reasons: rules in AGENTS.md and CLAUDE.md apply to a diff by subject without citations (check 7433583682 finding 1); a touched section's own citations are the rules it relies on, and a wrong citation is a cross-section contradiction that a search for citing sections alone cannot reach; the `items/` additions are in C3. Decisions 7433435180 point 3, 7433844423 points 1 and 2 and 7434145933 point 2 adopt them.
- (c) Tests or checks that depend on code, data or behaviour neither on `main` nor in the pull request: T2 depends on commits `4163cd1afcfb4a3564c80f0eda9aff76cb0a9fe0` and `ea97817a92f762421a85ede04433a34617c129a7`, both reachable from `origin` (fetched in this session; `ea97817a92` is the first commit of pull request 413 per the pull request's commit list), and on items/412/receipt.md on `main`. Preconditions P1 and P2 depend on issue 682 work not yet on `main`; the implementing session checks them by REST and hands off when they fail. No deployment assumption.

## 10. Acceptance commands

1. `git diff --name-only origin/main...HEAD` prints `.agents/skills/repo-review/SKILL.md` only (R1).
2. The T1 script prints `identical` (R2, R5, R8, I1, I5).
3. The T5 searches find the listed lines (R6, R7).
3a. The T2 replay finds factory.md "Item lifecycle" and the plan-pr skill in the set, and AGENTS.md "Skills" in the full AGENTS.md read (R3); commands and counts recorded in the PR implementation notes.
4. The T3 exit statuses 0 and 1 are recorded before the reviewer is spawned (R4, I2).
5. `npm run check:docs` shows no warning on a changed line (T4).
6. Hosted CI and Codex review per docs/agents/pull-requests.md "Verification gates" step 3 and AGENTS.md GOVERNANCE "Merge rule". Docs-only change: "Verification gates" step 1 does not apply.

## 11. Sources

- Issue 684 body; decisions 7433435180, 7433844423 and 7434145933; handoffs 7433315511, 7433594207 and 7434078957; plan checks 7433305420, 7433583682 and 7434068894; comments 7433079258, 7433471984, 7433944454 and 7434155373 (control actions, starts of planning sessions).
- `scripts/check-docs.mjs` at the base commit, lines 14 to 22: it lists tracked Markdown files with `git ls-files` and reads them from the working tree, so it checks the branch version only before the I2 swap.
- `.agents/skills/repo-review/SKILL.md` on `main` at the base commit, lines 13, 23 to 25, 33, 37; unchanged from r3's base `49404c69a453ca54209d9a3318a179aabe442874`.
- docs/agents/factory.md at the base commit, lines 49, 70, 79, 108, 114, 130, 135, 137, 151, 177 to 192, and the T5 lines.
- docs/agents/factory-implementation.md at the base commit, lines 17, 19, 27, 31 and 68; docs/agents/antigravity.md lines 17, 21, 24, 26 and 27; `.codex/` tree listing (`git ls-tree -r --name-only 51af6c28b497a3250365f72c9887fb8380fc3dff -- .codex`).
- `.agents/skills/plan-pr/SKILL.md` at the base commit, "Plan rules" from line 48.
- AGENTS.md at the base commit, lines 103 and 119; at `4163cd1afcfb4a3564c80f0eda9aff76cb0a9fe0`, lines 97 and 99.
- CLAUDE.md at the base commit, line 46.
- items/412/receipt.md at the base commit, lines 31, 32, 75 and 78.
- Pull request 413 commit list (`GET /repos/collaborationwithothers/eventhubs-kafka-dotnet/pulls/413/commits`), read 2026-12-05.
- Issue 687 body, section "Order", and decision 7404348154, adopted on issue 684 by decision 7433435180 point 4 and amended for this item by decision 7433844423 point 4.
- Pull request 418 description, "Least sure about": the earlier narrowing of rubric row 1 (issue 414) named the same risk for non-process diffs.

## 12. Open questions for Hari

None. Decision 7433435180 answered the three questions of revision r2, decision 7433844423 answered the design finding of revision r3's check, and decision 7434145933 answered the design finding of revision r4's check. Section 1 states the reading this revision takes of decision 7433844423 point 1.

## 13. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when precondition P1 or P2 of section 1 does not hold, when it needs to change a contract (C1 to C5), a requirement or the scope, when T2 does not find both evidence sections, or when `main` changes `.agents/skills/repo-review/SKILL.md` after the base commit so that a literal "replace" text in section 3 no longer occurs exactly once.
