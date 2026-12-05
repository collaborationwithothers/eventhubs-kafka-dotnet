# Plan: narrow-reads (issue 684)

Revision: r3. Base commit: `main` at `49404c69a453ca54209d9a3318a179aabe442874`.

This plan changes one file, the `repo-review` skill. A cold review of a governance diff stops reading AGENTS.md, CLAUDE.md and the factory files in full. It reads instead the sections the diff touches, the sections those sections cite, and the sections that cite them, found by a recorded `git grep`.

## 1. Goal and authority

Goal: cut what a cold reviewer reads for a diff under `AGENTS.md`, `CLAUDE.md`, `docs/agents/`, `.agents/skills/`, `.claude/` or `.codex/`, and for a diff under `items/`, without losing the cross-section contradictions that full reads catch.

Authority, in creation order:

- The body of issue 684 (author `haripraghash-bot`, `MEMBER`, created 2026-12-04T07:08:49Z, `updated_at` 2026-12-05T06:04:07Z at the time of reading). It proposes the narrowed read, asks the plan to test it against a past governance pull request whose cold review found a cross-section contradiction, and asks the plan to name the sections the `items/` row needs.
- [Decision 7433435180](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/684#issuecomment-7433435180) on issue 684 (2026-12-05, Hari's answer in chat to [handoff 7433315511](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/684#issuecomment-7433315511), recorded by `haripraghash-bot`, carrying `Confirmation: thumbs-up required`; `python3 scripts/decision-log.py --issue 684` reports the thumbs-up from `haripraghash`, exit 0, run 2026-12-05). Its points, as this revision applies them:
  1. Revise C4: a touched line in docs/agents/pull-requests.md "Rules" adds the key `"Before opening a pull request"`; the hard safety rule key runs case-insensitively as `safety rule`; T5 gets literal counts for both on the base commit. Apply the non-blocking notes of [plan check 7433305420](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/684#issuecomment-7433305420). Applied in C4, I2, T3, T5 and section 9 (a).
  2. Apply that check's finding 2, the line citation of items/412/receipt.md. Applied in T2 and section 11.
  3. Keep the three additions beyond the issue's proposal: cited sections (C4 item 2), AGENTS.md "Skills" for skill diffs (C4 item 4), and the four more sections in the `items/` row (C3).
  4. Adopt [decision 7404348154](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/687#issuecomment-7404348154) on issue 687 for this item; implementation waits until the issue 682 collector is merged. Applied as the precondition below and in section 13.
  5. Static read-set check only; no live cold-review replay. T2 stays static; no acceptance command runs a reviewer on a past diff.
  6. This revision gets a new plan check and goes back to Hari for approval naming its commit.
- Comments 7433079258 and 7433471984 are `## Control action` comments that record the start of planning sessions. Neither carries the engineering-choice or check-cap-extension line, so neither is authority.

Precondition for implementation (decision 7433435180 point 4). Decision 7404348154, which that point adopts, says each item of issue 687 "lands in its own pull request, in the order this issue lists, and the next real item is measured after each before the next starts". Issue 687 lists issue 682 (catch-up script and per-session turn and token collector) first, issue 683 (fast CI checks) second and this issue third. The implementing session therefore builds nothing until all of these hold, each checked by REST and recorded in the PR implementation notes:

- P1. A pull request that closes or names issue 682 and adds the per-session turn and token collector is merged to `main`.
- P2. A pull request that closes or names issue 683 is merged to `main`, or a `## Decision` on issue 683, 684 or 687 recognized under docs/agents/factory.md "Item lifecycle" step 3 removes issue 683 from the order or places this issue before it.
- P3. A comment by an account in the trusted set of AGENTS.md hard safety rule 12, on issue 682, 683 or 687, records a measurement with the issue 682 collector of a session that ran after the last pull request of P2 merged, or after the P1 pull request merged when P2 holds by decision.

When any of P1 to P3 does not hold, the implementing session hands off under AGENTS.md GOVERNANCE "Handoffs", naming each failing precondition and the evidence read.

The skill is a protected path and a Hari-only path (AGENTS.md GOVERNANCE "Merge rule"; AGENTS.md "Skills": a repository-owned skill changes only through a pull request to Hari). The pull request waits for Hari's merge.

## 2. Scope

Files allowed to change:

- `.agents/skills/repo-review/SKILL.md`

Paths that must not change: every other path. In particular `AGENTS.md`, `CLAUDE.md`, `docs/agents/`, `.claude/agents/repo-reviewer.md`, `.claude/skills/` (symlinks), `.codex/`, `scripts/`, `items/` (other than this plan file on the plan branch) and `.github/`.

Why no other file changes: on `main` at the base commit, `git grep -n -i -E 'repo-review|rubric|in full' -- AGENTS.md CLAUDE.md docs/agents .agents/skills .claude/agents .codex` finds no text that states the cold reviewer reads AGENTS.md, CLAUDE.md or factory.md in full. AGENTS.md line 102 calls `repo-review` "the rubric" without listing reads. AGENTS.md line 118 says a cold reviewer reads docs/agents/pull-requests.md through the rubric, which stays true (rubric row 1 is unchanged). CLAUDE.md line 46 says the reviewer "reads the rules its skill names, at the versions the skill's step 2 sets", which stays true. No test asserts the skill's text: `git grep -n 'repo-review' -- scripts tests` finds only a fixture path in `scripts/tests/docs-check.test.mjs` line 116, whose content is a synthetic `S886` string.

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
| `AGENTS.md`, `CLAUDE.md`, `docs/agents/`, `.agents/skills/`, `.claude/`, `.codex/` | the governance read set ("Governance read set" below) |
```

### C3. Rubric row for `items/`

Replace the row:

```
| `items/` | docs/agents/factory.md, docs/agents/factory-implementation.md and docs/agents/factory-control.md in full |
```

with:

```
| `items/` | docs/agents/factory.md "Outcome responsibility" with its subsections, "Decision log", "Item lifecycle" and "Plan template"; docs/agents/factory-implementation.md "Standing approval"; the `plan-pr` skill's "Plan rules" |
```

Basis for each section, read on `main` at the base commit:

- "Item lifecycle": step 3 defines a contract-grade plan file and its sections (factory.md line 135); step 1 defines plan-text rules and the plan-check questions (line 114).
- "Plan template": the item plan template (lines 177 to 192).
- "Outcome responsibility" with its subsections "Act or ask" and "Deferred work in plans": step 3 requires a `Deferred work` section under "Deferred work in plans" (line 135), and the planning duty is in the table at line 49.
- "Decision log": line 108 says no session writes or updates `items/<issue number>/state.md`. A diff that writes one breaks that rule, so the row must reach it.
- factory-implementation.md "Standing approval": plans written under standing approval follow it (factory.md line 137 moves it there).
- the `plan-pr` skill's "Plan rules": plan rules 1 to 5, which the plan-check skill verifies.

The issue named "Item lifecycle" and "Plan template". The other four are added for the reasons above; see "Open questions for Hari", question 1.

### C4. New section "Governance read set"

Insert this section after the rubric table and before `## Report`, with one blank line before and after:

```
## Governance read set

Build this set when the review scope touches a file under `AGENTS.md`, `CLAUDE.md`, `docs/agents/`, `.agents/skills/`, `.claude/` or `.codex/`. A section is the text from a line that starts with `## ` to the next such line or the end of the file, its `###` subsections included. Text before the first such line is the file's preamble.

1. Touched sections. In `AGENTS.md`, `CLAUDE.md` and each Markdown file under `docs/agents/`, every section or preamble that holds a line the diff adds, removes or changes: a removed line is located on the comparison revision and an added line on the reviewed revision. Every other touched file under `AGENTS.md`, `CLAUDE.md`, `docs/agents/`, `.agents/skills/`, `.claude/` or `.codex/` is read in full.
2. Cited sections. Every section that a touched section, or a touched file read in full, names by its heading, in its own file or another.
3. Citing sections. Every section of `AGENTS.md`, `CLAUDE.md` and each Markdown file under `docs/agents/`, and every file under `.agents/skills/`, `.claude/` and `.codex/`, that contains a search key below. Read a matching section of those Markdown files; read a matching file under the three directories in full. Find the matches with `git grep -n -F -e <key> <revision> -- AGENTS.md CLAUDE.md docs/agents .agents/skills .claude .codex`, run once with `origin/main` as `<revision>` and once with the reviewed revision, using `--cached` in place of `<revision>` when the reviewed revision is the staged index.
4. Skills rules. AGENTS.md "Skills" when the scope touches a file under `.agents/skills/` or `.claude/skills/`.

The headings of a touched section are its `## ` heading and the `### ` heading of each subsection that holds a line the diff adds, removes or changes, each taken on the comparison revision and on the reviewed revision. Each heading gives two search keys: the heading cut before the first ` (` and written in double quotes, such as `"Item lifecycle"` or `"Merge rule"`; and the cut heading as a link anchor: `#`, then the cut heading in lower case with each space replaced by `-` and every character other than a letter, digit or `-` removed, such as `#item-lifecycle` or `#deferred-work-in-plans`. A touched line in AGENTS.md "Hard safety rules" adds the key `safety rule`, searched without regard to case: add `-i` to the `git grep` command for that key. A touched line in docs/agents/pull-requests.md "Rules" adds the key `"Before opening a pull request"`, because those rules are cited by the AGENTS.md section that holds their numbers. A key is a fixed string, so it also matches longer text, such as `#rules` inside `#ruleset`; keep such a match, which only adds reads. A preamble has no search key. The search keys of a touched file read in full are its path from the repository root and, for a skill or agent definition, its name: the skill's directory name or the agent file's name without its extension, such as `plan-check`.

Apply items 2 and 3 once, to the touched sections and files only, not to the sections they bring in. When a touched section cannot be located, or a search fails, read that file in full and say so in the report. Rubric row 1 and the row for a file that a rule elsewhere cites by name still apply.
```

### C5. Report paragraph

Insert this paragraph in `## Report`, after the paragraph that starts "Identify the review mode" and before the paragraph that starts "Each finding's location":

```
When the scope has a governance read set, list its touched sections, each `git grep` command run with the number of lines it matched, and every section and file read under "Governance read set".
```

## 4. Requirements

- R1. WHEN the pull request is opened THEN `git diff --name-only origin/main...HEAD` prints exactly `.agents/skills/repo-review/SKILL.md`.
- R2. WHEN the skill on the branch is compared with the base commit THEN the only differences are C1 to C5, applied literally at the places named; no other line of the file changes.
- R3. WHEN a governance read set is built for the diff of the issue 412 pull request's first reviewed revision, by the procedure C4 states, THEN it contains the sections that hold the evidence of the two cross-section findings in section 7 ("Test map", T2). WHEN it does not THEN the implementer stops under the stop rule; the plan's design has failed its own test.
- R6. WHEN a touched line sits in a `###` subsection, such as an AGENTS.md GOVERNANCE rule, THEN C4 gives that subsection's heading as search keys, and the citing sections found include those that cite the rule as `GOVERNANCE "<rule>"` (T5).
- R7. WHEN a touched line sits in AGENTS.md "Hard safety rules" THEN the key `safety rule` is searched with `-i` and the citing sections found include those that write "Hard safety rule" or "safety rules" (T5). WHEN a touched line sits in docs/agents/pull-requests.md "Rules" THEN the key `"Before opening a pull request"` is searched and the citing sections found include those that cite those rules as `"Before opening a pull request" rule N` (T5).
- R4. WHEN the cold review of this pull request runs THEN it applies the rubric of `origin/main`, with full reads, not the narrowed rubric this pull request introduces (invariant I2).
- R5. WHEN the skill's step 2 sentence about applying the `origin/main` version of a changed document is read on the branch THEN it is unchanged.

## 5. Invariants and safety rules

- I1. Rubric row 1 ("anything") is unchanged: AGENTS.md all of GOVERNANCE, "Code Review Rules", writing standards, docs/agents/pull-requests.md in full and the originating specification stay on every review.
- I2. The pull request that introduces the narrowed rubric is reviewed under the full rubric, in every cold-review round that docs/agents/pull-requests.md rule 8 allows for it. The reviewer agent loads the skill from the working tree (skill step 2, line 13 on `main`), so during each round the implementer keeps the change in the index and the `origin/main` version in the working tree: before spawning the reviewer for each round, `git diff --quiet origin/main -- .agents/skills/repo-review/SKILL.md` exits 0 and `git diff --cached --quiet origin/main -- .agents/skills/repo-review/SKILL.md` exits 1. The review diff is written from the index as CLAUDE.md "Before opening a pull request" item 2 states. After each round's report, the working tree is restored from the index with `git checkout -- .agents/skills/repo-review/SKILL.md`, and a fix made after a round is staged before the next round's checks.
- I3. No safety rule of AGENTS.md GOVERNANCE changes. No workflow, Azure path, expected outcome, verdict or `results/` file is touched.
- I4. The narrowed read never removes a document that a rule elsewhere cites by name: the last rubric row stays.

## 6. Plan rules

- Rule 1 (external behaviour): the plan relies on no Kafka, librdkafka, Confluent.Kafka or Azure Event Hubs behaviour. It relies on `git grep -F` matching a fixed string, which is standard Git behaviour on the session's Git.
- Rule 2 (existing tests): the plan adds or tightens no check, so the standing fixture rule has no case. No existing test asserts the skill's text (section 2).
- Rule 3 (live assumptions): none. The plan has no deployment assumption.
- Rule 4 (size estimate): one pull request, 1 file, about 20 added and 3 removed lines. Estimate, from the literal texts above, 2026-12-05.
- Rule 5 (base commit): `49404c69a453ca54209d9a3318a179aabe442874`.

## 7. Test map

No automated test covers skill prose, and this plan adds none. The checks are acceptance commands and one recorded replay.

- T1 (R1, R2, R5, I1). A script reads each literal "replace" text and its replacement from this plan file at its commit, applies them to `git show origin/main:.agents/skills/repo-review/SKILL.md`, inserts C4 and C5 at the places named, and compares the result with the branch file. Expected output: `identical`. Any other output fails R2.
- T2 (R3). Replay on the issue 412 pull request (pull request 413). Comparison revision `4163cd1afcfb4a3564c80f0eda9aff76cb0a9fe0`; reviewed revision `ea97817a92f762421a85ede04433a34617c129a7`, the content its round 1 cold review reviewed (items/412/receipt.md line 32 names "ea978170", a mistyped prefix; the pull request's first commit is `ea97817a92`). The implementer builds the read set by C4, using `4163cd1afcfb4a3564c80f0eda9aff76cb0a9fe0` in place of `origin/main` and `ea97817a92f762421a85ede04433a34617c129a7` as the reviewed revision. Expected values, from a planning-time script on 2026-12-05 (evidence below):
  - Touched sections: `docs/agents/factory.md` preamble, "Authority reads" and "Item lifecycle"; `docs/agents/pull-requests.md` "Rules". Files read in full: `.agents/skills/implement-plan/SKILL.md`, `.agents/skills/plan-check/SKILL.md`, `.agents/skills/plan-pr/SKILL.md`, `.claude/agents/plan-checker.md`.
  - Citing sections include `AGENTS.md` "Skills" and "Before opening a pull request", and `docs/agents/factory.md` "Execution and review record" and "Item state file".
  - Finding round 1 item 4 (items/412/receipt.md line 78, "plan-check skill paraphrased the dry-run gate"): the touched file is the plan-check skill; the rule it breaks is AGENTS.md line 99 at the comparison revision, in "Skills" ("never paraphrases a rule that stops, caps or gates work"). "Skills" is untouched by the diff. It must be in the set; it enters by item 3 (key `plan-check` matches AGENTS.md line 97) and by item 4.
  - Finding round 1 item 1 (line 75, "plan-pr check before plan comment exists"): the contradiction is between the plan-pr skill and factory.md "Item lifecycle" step 3. Both must be in the set; both are touched.
  - Pass: both evidence sections are in the set. The implementer records the commands, their match counts and the set in the PR implementation notes.
- T3 (I2). Before spawning the cold reviewer for each round, the two `git diff --quiet` commands of I2 exit 0 and 1. The implementer records both exit statuses for each round in the self-review record.
- T5 (R6, R7). Search keys for a touched GOVERNANCE rule, run on `main` at the base commit `49404c69a453ca54209d9a3318a179aabe442874` with the C4 `git grep` command. For a diff touching a line in AGENTS.md "Merge rule", C4 gives the headings `GOVERNANCE (approved by Hari; ...)` and `Merge rule`, so the keys are `"GOVERNANCE"`, `#governance`, `"Merge rule"` and `#merge-rule`. Expected: key `"Merge rule"` matches 14 lines and `#merge-rule` 0, including `CLAUDE.md` line 36, `docs/agents/factory-implementation.md` lines 31 and 68 and `docs/agents/factory.md` line 130, so CLAUDE.md "Merging", factory-implementation.md "Escalation" and "Sequence to start the factory", and factory.md "Item lifecycle" are citing sections. For a diff touching a line in AGENTS.md "Hard safety rules", the key `safety rule`, searched with `-i`, matches 27 lines, including `CLAUDE.md` lines 20, 24 and 57, `docs/agents/factory.md` line 257 (the heading "Hard safety rule 8: basis and decision history") and `.agents/skills/repo-review/SKILL.md` line 31 ("safety rules 8 and 9"), so CLAUDE.md "Model bindings" and "Handoffs", factory.md "Hard safety rule 8: basis and decision history" and the repo-review skill are citing sections. For a diff touching a line in docs/agents/pull-requests.md "Rules", the key `"Before opening a pull request"` matches 33 lines, including `CLAUDE.md` lines 40, 42, 43 and 45, `docs/agents/factory.md` lines 79, 114, 127 and 138, `docs/agents/factory-implementation.md` lines 17, 19 and 27, and `.claude/agents/repo-reviewer.md` lines 3 and 11, so CLAUDE.md "Before opening a pull request", factory.md "Authority reads" and "Item lifecycle", factory-implementation.md "Execution and review record" and "Escalation", and the repo-reviewer agent definition are citing sections. The keys `"Rules"` and `#rules` of that section match 0 lines and 1 line (`docs/agents/factory.md` line 225, `#ruleset`). For a diff touching factory.md "Deferred work in plans", the key `#deferred-work-in-plans` matches 2 lines, `docs/agents/factory.md` lines 135 and 179. The implementer runs these five searches and records the commands and counts in the PR implementation notes; a different count is recorded with the matching lines, and a missing listed line fails R6 or R7.
- T4. `npm run check:docs` on the branch: no warning on a line this pull request changes.

Planning-time evidence for T2: a scratch script, not committed, computed touched sections from `git diff -U0` hunk headers and citing sections from `git grep -n -F` of the keys on both revisions, with `##` sections as defined in C4. Output: touched as listed; keys `"Authority reads"`, `"Item lifecycle"`, `"Rules"`, `implement-plan`, `plan-check`, `plan-checker`, `plan-pr`; citing sections not already touched: `.agents/skills/repo-review/SKILL.md`, AGENTS.md "Before opening a pull request", AGENTS.md "Skills", factory.md "Execution and review record", factory.md "Item state file". The script did not compute cited sections (C4 item 2) or link-anchor keys, so T2 lists only lower bounds for the set. The key `"Before opening a pull request"`, which revision r3 adds for the touched pull-requests.md "Rules", only adds sections to it.

Byte comparison, measured by script on 2026-12-05 at `ea97817a92f762421a85ede04433a34617c129a7`, one diff only: AGENTS.md, CLAUDE.md and factory.md in full total 80,303 bytes. The touched and citing sections of AGENTS.md and factory.md, the factory.md preamble and AGENTS.md GOVERNANCE total 45,971 bytes, before cited sections and before CLAUDE.md sections. Bytes are not tokens, and one diff is not a sample: the saving per review is not measured. "Item lifecycle" alone is a large share of factory.md, so a diff that touches it keeps most of that file in the set.

## 8. Deployment assumptions

None. The plan changes skill prose only and relies on no deployed container, image, chart or runtime. The one tool it relies on, `git grep -F`, runs in the reviewer's own session (`.claude/agents/repo-reviewer.md` grants `Bash`).

## 9. Plan-check questions (docs/agents/factory.md "Item lifecycle" step 1)

- (a) Effort that scales with a number unknown at planning time: the T2 replay scales with the number of `git grep` matches, bounded by the six fixed paths at two revisions. No cap is needed: it is one replay of one diff. The T5 searches are five fixed searches at one commit with pinned counts. The cold review of this pull request follows docs/agents/pull-requests.md rule 8's budget, in every round (I2). The read set of a future review under C4 also scales with matches, and C4 sets no cap on it: when a key matches a third-party skill file under `.agents/skills/`, that file is read in full. Its worst case is every section and file under the six searched paths, which is the full read of AGENTS.md, CLAUDE.md and the factory files that the old rubric required, plus the matching files under `.agents/skills/`, `.claude/` and `.codex/`.
- (b) Stricter than the parent: there is no parent plan. Against the issue's proposal, the plan is stricter in three places: it adds cited sections (C4 item 2), it adds AGENTS.md "Skills" for skill diffs (C4 item 4), and its `items/` row names four sections the issue did not. Reasons: a touched section's own citations are the rules it relies on, and a wrong citation is a cross-section contradiction that a search for citing sections alone cannot reach; "Skills" holds the rule that round 1 item 4 of pull request 413 broke; the `items/` additions are in C3. Decision 7433435180 point 3 keeps all three.
- (c) Tests or checks that depend on code, data or behaviour neither on `main` nor in the pull request: T2 depends on commits `4163cd1afcfb4a3564c80f0eda9aff76cb0a9fe0` and `ea97817a92f762421a85ede04433a34617c129a7`, both reachable from `origin` (fetched in this session; `ea97817a92` is the first commit of pull request 413 per the pull request's commit list), and on items/412/receipt.md on `main`. No deployment assumption.

## 10. Acceptance commands

1. `git diff --name-only origin/main...HEAD` prints `.agents/skills/repo-review/SKILL.md` only (R1).
2. The T1 script prints `identical` (R2, R5, I1).
3. The T5 searches find the listed lines (R6, R7).
3a. The T2 replay finds AGENTS.md "Skills" and factory.md "Item lifecycle" and the plan-pr skill in the set (R3); commands and counts recorded in the PR implementation notes.
4. The T3 exit statuses 0 and 1 are recorded before the reviewer is spawned (R4, I2).
5. `npm run check:docs` shows no warning on a changed line (T4).
6. Hosted CI and Codex review per docs/agents/pull-requests.md "Verification gates" step 3 and AGENTS.md GOVERNANCE "Merge rule". Docs-only change: "Verification gates" step 1 does not apply.

## 11. Sources

- Issue 684 body; decision 7433435180; handoff 7433315511; plan check 7433305420; comments 7433079258 and 7433471984 (control actions, starts of planning sessions).
- `.agents/skills/repo-review/SKILL.md` on `main` at the base commit, lines 13, 23 to 25, 33, 37.
- docs/agents/factory.md at the base commit, lines 49, 68, 108, 114, 135, 137, 177 to 192.
- AGENTS.md at the base commit, lines 102 and 118; at `4163cd1afcfb4a3564c80f0eda9aff76cb0a9fe0`, lines 97 and 99.
- CLAUDE.md at the base commit, line 46.
- items/412/receipt.md at the base commit, lines 31, 32, 75 and 78.
- Pull request 413 commit list (`GET /repos/collaborationwithothers/eventhubs-kafka-dotnet/pulls/413/commits`), read 2026-12-05.
- Issue 687 body, section "Order", and decision 7404348154, adopted on issue 684 by decision 7433435180 point 4.
- Pull request 418 description, "Least sure about": the earlier narrowing of rubric row 1 (issue 414) named the same risk for non-process diffs.

## 12. Open questions for Hari

None. Decision 7433435180 answered the three questions of revision r2: keep the three additions (point 3), adopt the issue 687 order (point 4, the precondition in section 1), and a static check only (point 5).

## 13. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when any precondition P1 to P3 of section 1 does not hold, when it needs to change a contract (C1 to C5), a requirement or the scope, when T2 does not find both evidence sections, or when `main` changes `.agents/skills/repo-review/SKILL.md` after the base commit so that a literal "replace" text in section 3 no longer occurs exactly once.
