# docs-drift contract-grade plan (issue #777)

Revision: r1. Base commit: `bb9164cf014081be456a54d707fd9fa7681ec61f` (`main`). One pull request; no split.

Two governance documents disagree with the live state. docs/agents/factory-implementation.md still says the `Codex review gate` is not a required status check, and docs/agents/factory.md still names only Claude Code and Codex as implementing tools. This plan changes five lines in those two files to match the live ruleset and Hari's Antigravity decision, and changes no rule, gate, class or merge condition.

## 1. Goal and authority

- Authority: the issue body of #777 (author `haripraghash-bot`, `MEMBER`, created 2026-12-06T08:07:29Z). It was opened by the #687 control session after Hari raised no objection in chat. `python3 scripts/decision-log.py --issue 777` (exit 0, 2026-12-06): no `## Decision` or `## Approval` comments. The only comment is control action 7454154248, which started this session. The issue is not a child issue: its body has no `Parent items:` line; "Tracked by #687" names no parent plan.
- Sources the issue cites, read in this session: [control action 7446272017](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/17#issuecomment-7446272017) on #17 (`haripraghash-bot`, `MEMBER`, 2026-12-05T22:02:33Z, not edited), which records that Hari added `Codex review gate` to the required status checks of ruleset `main-protection` (24907776); and [#726 decision 7433244066](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/726#issuecomment-7433244066) (`haripraghash`, `MEMBER`, 2026-12-05T06:17:40Z, not edited), Hari's Antigravity decision.
- Goal: the two rows of docs/agents/factory-implementation.md and the two rows of docs/agents/factory.md that the issue names state the live ruleset and the three implementing tools, with sources, and the G1 row states whether G1 meets the bar of "Merge autonomy" conditions 1 to 3, judged from sources (section 2).
- Out of scope, from the issue body: any change to a merge condition. This plan also admits no class of "Merge autonomy" and changes no gate, ruleset rule or closed list.

## 2. Judgement: G1 meets the bar of "Merge autonomy" conditions 1 to 3

docs/agents/factory-implementation.md lines 65 to 69 on the base commit set the bar. Each condition, with its evidence:

1. Enforced. The live ruleset requires the check. Read on 2026-12-06 with `gh api repos/collaborationwithothers/eventhubs-kafka-dotnet/rules/branches/main` (a fresh REST request; the repository was idle): rule `required_status_checks` of ruleset 24907776 lists `.NET verification`, `Lifecycle verification` and `Codex review gate`, each with `integration_id` 15368; rule `merge_queue` has `max_entries_to_merge` 1 and `merge_method` `MERGE`. `gh api repos/collaborationwithothers/eventhubs-kafka-dotnet/rulesets/24907776` gave `updated_at` `2026-12-05T22:02:24.519Z`, which matches control action 7446272017. The job `codex-review-gate` (`.github/workflows/dotnet-verification.yml` lines 287 to 305) runs on `pull_request` and `merge_group`; on `merge_group` the script fails the check (`scripts/codex-review-gate.py` lines 3 to 17, docstring: "In enforce mode (event `merge_group`) ... In report mode (event `pull_request`) it prints the same result and always exits 0"). The merge queue is required ("Ruleset" row "Merge queue", line 52), so a pull request cannot merge while the check fails on its merge-group commit.
2. Independent. The job is under `/.github/`, matched by the required reviewers pattern `/.*/`, and the script and its tests are under `/scripts/`; both are class H2 (line 85) and protected (line 48). The job checks out the pull request head or merge-group commit (line 300), so a pull request that changes the script is judged by its own copy; such a pull request touches `/scripts/` and cannot merge without Hari's approval. That is the "paths that stay with Hari" case of condition 2. The reviewer whose verdict the gate reads is Codex's connector, outside the implementing session; the script counts only comments from `user.id` 199175422 with `user.type` `Bot` (`CODEX_ID`, lines 30 and 261).
3. Shown. `scripts/tests/test_codex_review_gate.py` is run by the step "Test the Codex review gate" of the required `.NET verification` job (workflow lines 217 and 218). It shows a rejection of each kind in the G1 row: no completed review of the head, `test_code_review_in_progress` (lines 289 to 291, `code-review-not-on-head`); an unresolved P0 or P1, `test_p1_on_head_unresolved` (lines 310 to 314, `blocking-finding-raised`) and `test_codex_reports_unresolved_code` (lines 883 to 886, `codex-reports-unresolved`); an unresolved security finding, `test_security_p1_on_head_unresolved` (lines 337 to 340) and `test_security_p2_on_older_unresolved` (lines 347 to 351), which fail whatever the finding's badge, so a High finding is covered. On the base commit, run [47623740596](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/47623740596) (push to `main`) concluded `success`, and its job `.NET verification` reported step "Test the Codex review gate" `success`.

Considered against the judgement. The G1 row says the gate rejects "an unresolved P0 or P1 Codex finding". The gate passes a P0 that Codex raised on an older commit and left unresolved (`test_p0_on_older_unresolved`, lines 322 to 325), and relies on Codex's own later review of the head to report it (`codex-reports-unresolved`). That is the meaning "Escalation" item 2 (line 32) gives "unresolved", by [decision 7441572991](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/749#issuecomment-7441572991), so it is not a gap in this judgement. The plan leaves the row's second cell unchanged.

Consequence the reader should know. With G1 at "Yes", class A4 (`/docs/networking/`, `/CONTEXT.md`) needs no other gate (line 91). An admission pull request for A4 becomes possible under the last paragraph of "Merge autonomy" (line 105). This plan opens none; admission stays a separate pull request that Hari merges, followed by his edit of the live ruleset.

## 3. Scope

Files allowed to change:

- `docs/agents/factory-implementation.md`: lines 51 and 73 on the base commit only.
- `docs/agents/factory.md`: lines 7, 24 and 25 on the base commit only.

Paths that must not change: every other file and every other line of those two files, including AGENTS.md, CLAUDE.md, docs/blueprint.md, docs/agents/antigravity.md, docs/operations/factory-overview/receipt.md, `.github/`, `scripts/` and the section headings of both files.

Both files are protected (`/docs/`, class H2). The pull request touches Hari-only paths only; Hari merges it (AGENTS.md GOVERNANCE "Merge rule"). It is not labelled `verdict`.

Size estimate (estimate, from this plan's text, 2026-12-06): 2 files, 5 lines removed and 5 added.

## 4. External contracts

The published wording of the five lines in section 5 is the only contract. Each new line is pinned exactly below. The one variable is `<READ_DATE>` in C1: the UTC date, as `YYYY-MM-DD`, of the implementer's live read under A1.

## 5. Changes

C1. docs/agents/factory-implementation.md line 51. Replace the whole line

```
| Required status checks | .NET verification and Lifecycle verification; branches need not be up to date, because the merge queue tests each pull request on the latest main | Read from the ruleset on 2026-11-29 (issue #618, decision 7252255809) |
```

with

```
| Required status checks | .NET verification, Lifecycle verification and Codex review gate; branches need not be up to date, because the merge queue tests each pull request on the latest main | Read from the ruleset on <READ_DATE> (`GET /repos/{owner}/{repo}/rules/branches/main`). The first two were read on 2026-11-29 (issue #618, decision 7252255809); Hari added `Codex review gate` on 2026-12-05 ([control action 7446272017](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/17#issuecomment-7446272017) on issue #17) |
```

C2. docs/agents/factory-implementation.md line 73. Replace the whole line

```
| G1 Enforced review | A head commit that has no completed Codex review, an unresolved P0 or P1 Codex finding, or an unresolved High security finding | No: the `Codex review gate` job (#17) checks it, but it is not a required status check in "Ruleset" yet | #17 |
```

with

```
| G1 Enforced review | A head commit that has no completed Codex review, an unresolved P0 or P1 Codex finding, or an unresolved High security finding | Yes. The `Codex review gate` job of `.github/workflows/dotnet-verification.yml` checks it by the rules in `scripts/codex-review-gate.py`, and it is a required status check in "Ruleset" since 2026-12-05 (condition 1); the job is under `/.*/` and the script under `/scripts/`, class H2, so a pull request that changes either needs Hari's approval (condition 2); `scripts/tests/test_codex_review_gate.py`, run in the `.NET verification` check, shows each rejection (condition 3) | #17 |
```

C3. docs/agents/factory.md line 24. Replace the whole line

```
| Tools | Either Claude Code or Codex implements, chosen per issue; Codex reviews every pull request, including its own. Both run on Hari's plans (Claude Max, ChatGPT Pro), not on metered API keys. Decided 2026-10-13, ADR-018 |
```

with

```
| Tools | Claude Code, Codex or Antigravity implements, chosen per issue ("Item lifecycle" step 2); Codex reviews every pull request, including its own. Claude Code and Codex run on Hari's plans (Claude Max, ChatGPT Pro), not on metered API keys. Decided 2026-10-13, ADR-018; Antigravity added on 2026-12-04 by [#726 decision 7433244066](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/726#issuecomment-7433244066) |
```

C4. docs/agents/factory.md line 25. Replace the whole line

```
| Where sessions run | GitHub Actions, unattended, after one reference slice built interactively with Hari. Claude Code only, until a Codex path in Actions exists; Codex implements in sessions Hari starts himself (ADR-018) |
```

with

```
| Where sessions run | GitHub Actions, unattended, after one reference slice built interactively with Hari. Claude Code only, until a Codex path in Actions exists; Codex implements in sessions Hari starts himself (ADR-018); Antigravity implements in sessions outside GitHub Actions (AGENTS.md "Implementer and reviewer") |
```

C5. docs/agents/factory.md line 7. Append, after the line's last sentence "Amended in the pull request for issue #753: ... Hari's merge of that pull request is the approval.", one space and

```
Amended in the pull request for issue #777: the "Decisions taken" rows "Tools" and "Where sessions run", for Antigravity; Hari's merge of that pull request is the approval.
```

Basis of each claim in the new text:

- C1: the live read of section 2 item 1; control action 7446272017; the current row's own 2026-11-29 source.
- C2: section 2.
- C3: factory.md "Item lifecycle" step 2 (line 119 on the base commit) names "Claude Code, Codex or Antigravity"; #726 decision 7433244066 point 1 sets Antigravity's branch prefix and trailer; its date is "2026-12-04" in its own text ("Settled by Hari in an interactive Antigravity session on 2026-12-04"). No source in this repository states which plan Antigravity runs on, so C3 states the plans of Claude Code and Codex only.
- C4: AGENTS.md "Implementer and reviewer" (line 75 on the base commit): "Interactive and implementing agent sessions of all three tools, outside GitHub Actions, act on GitHub as the machine account `haripraghash-bot`". No workflow under `.github/workflows/` names Antigravity (`git grep -n -i antigravity -- .github/workflows` printed nothing, 2026-12-06). Who starts an Antigravity session is not recorded, so C4 does not say.
- C5: the convention of the existing Status line, which records each amendment with its pull request.

## 6. Requirements

- R1. WHEN the implementer's live read under A1 lists exactly `.NET verification`, `Lifecycle verification` and `Codex review gate`, in any order, and no other context THEN line 51 is replaced by C1, with `<READ_DATE>` set to that read's UTC date.
- R2. WHEN the read under A1 lists any other set, or fails THEN the implementer changes neither line 51 nor line 73, makes no commit, and hands off under the stop rule (section 11), quoting the read.
- R3. WHEN R1 holds and A5 passes THEN line 73 is replaced by C2. WHEN A5 fails THEN the implementer changes neither line 51 nor line 73 and hands off under the stop rule, quoting the failing test names.
- R4. Line 24 of docs/agents/factory.md is replaced by C3.
- R5. Line 25 of docs/agents/factory.md is replaced by C4.
- R6. Line 7 of docs/agents/factory.md gains C5 at its end, after one space, and nothing else on it changes.
- R7. WHEN the pull request is opened THEN its diff against `main` changes only the five lines of section 3, as A2 checks.
- R8. WHEN `main` has moved since the base commit THEN the implementer checks that each old line of C1 to C4 and the end of line 7 still read as section 5 quotes them; WHEN any differs THEN it hands off under the stop rule.

## 7. Invariants and safety rules

- No merge condition, gate, class, ruleset rule, required reviewers pattern or entry of the closed list of agent-mergeable paths changes. The second cell of row G1 and every other row of "Merge autonomy" stay as they are.
- AGENTS.md hard safety rules 1 to 12 are untouched; the pull request changes no workflow, dispatches no workflow and reaches no Azure resource.
- No number appears in the new text that is not traceable to a cited source or a read recorded in this plan (AGENTS.md hard safety rule 11).
- ASCII punctuation only (AGENTS.md "Writing standards").

## 8. Test map

Documentation only; each requirement maps to an acceptance command of section 9.

| Requirement | Check | Input | Expected |
|---|---|---|---|
| R1, R2 | A1 | live ruleset | the three contexts of R1, and no other |
| R3 | A5 | `scripts/tests/test_codex_review_gate.py` at the pull request head | exit 0; every test passes |
| R1, R3 to R6 | A2 | the five new lines | each pinned line of section 5 occurs exactly once in its file, with `<READ_DATE>` as recorded |
| R7 | A2 | `git diff --numstat origin/main...HEAD` | exactly two files: factory-implementation.md with 2 added and 2 removed lines, factory.md with 3 added and 3 removed lines |
| R8 | A2 | old lines of section 5 | each occurs 0 times after the change, and once in `origin/main` before it |
| Invariants | A3, A4 | added lines | no non-ASCII byte; `npm run check:docs` warnings in the two files dispositioned |

Standing fixture rule: this plan adds no check and no test, so no existing test changes.

## 9. Acceptance commands

- A1. `gh api repos/collaborationwithothers/eventhubs-kafka-dotnet/rules/branches/main --jq '[.[] | select(.type=="required_status_checks") | .parameters.required_status_checks[].context]'`. Evidence: the printed list and the UTC date of the read, recorded in the PR implementation notes.
- A2. A script, recorded in the PR implementation notes with its output, that reads both files at the pull request head and at `origin/main` and checks: each new line of C1 to C4 occurs exactly once (C1 with the recorded date); line 7 of factory.md ends with the C5 sentence; each old line of C1 to C4 occurs once at `origin/main` and 0 times at the head; `git diff --numstat origin/main...HEAD` lists exactly `docs/agents/factory-implementation.md` with 2 added and 2 removed lines and `docs/agents/factory.md` with 3 added and 3 removed lines.
- A3. `git diff -U0 origin/main...HEAD | grep '^+' | grep -v '^+++' | LC_ALL=C grep -n -P '[^\x00-\x7F]'` prints nothing (exit 1).
- A4. `npm run check:docs`. Evidence: its output; each warning in the two changed files is fixed or dispositioned under AGENTS.md "Before opening a pull request" rule 8.
- A5. `python3 -m unittest discover -s scripts/tests -p test_codex_review_gate.py -v` exits 0. Evidence: the summary line.
- The required status checks `.NET verification`, `Lifecycle verification` and `Codex review gate` pass on the pull request and its merge-group commit.

## 10. Plan-check questions (factory.md "Item lifecycle" step 1)

- (a) Work sized at runtime: the number of `npm run check:docs` warnings in the two changed files. Cap: 10 warnings. Exhaustion action: `push -wip and hand off to the next session`. No other step scales with an unknown count.
- (b) Stricter than the parent plan: there is no parent or item plan; the issue body is the authority. The plan is stricter than the issue in two places: it requires the gate's tests to pass (A5) before row G1 says "Yes", and it stops when the live ruleset differs (R2) instead of writing what it finds, because a changed ruleset would need a new judgement.
- (c) Checks that depend on data neither on `main` nor in the pull request: A1 reads the live ruleset. It is settled by recorded output: the read in section 2 item 1 (2026-12-06) and control action 7446272017 (2026-12-05). A1 re-reads it; R2 stops on any difference. It is not a deployment assumption.
- (d) Routes, at the base commit:
  - `.NET verification` (required): `.github/workflows/dotnet-verification.yml` lines 3 to 9 trigger on every `pull_request` and `merge_group` with no path filter. Its G2 step (line 189) inspects only `tests/Parchwell.Verifier*` (`scripts/check-verifier-tests.py` line 116); its G3 step (lines 175 to 184) inspects the three mutation input files named at `scripts/mutation-gate-inputs.py` lines 76 to 78 and `.cs` moves (line 379); its G4 step (line 150) inspects build files. A change to two Markdown files under `docs/agents/` is outside each, so each accepts it. Run 47623740596 on the base commit concluded `success`.
  - `Lifecycle verification` (required): job `lifecycle-verification` (lines 233 onward) runs pinned offline tool checks that read no file under `docs/agents/`; the same run concluded `success` on the base commit, which also changed no file it reads.
  - `Codex review gate` (required): passes on the merge-group commit when Codex completed code and security reviews of the head with no blocking finding (section 2 item 1). Its pass depends on Codex's review, a judgement; the script itself accepts any file change.
  - Merge queue and required reviewers: the pull request touches Hari-only paths, so it waits for Hari's approval; that is a judgement, not a route.
  - `scripts/check-docs.mjs` (A4): an advisory documentation check, not a required status check (docs/engineering/documentation-checks.md line 34); its warnings follow A4.

## 11. Deployment assumptions

None. The only live state the plan relies on is the ruleset, settled as question (c) states.

## 12. Deferred work

- docs/blueprint.md ADR-018 (lines 567 and 569 on the base commit) describes the two-tool arrangement and does not name Antigravity. Optional, not on any verdict path: the issue scopes this change to factory.md and factory-implementation.md, and docs/blueprint.md is a separate Hari-only document. Responsible: Hari, if he wants it, by a new issue. It blocks no gate.

docs/operations/factory-overview/receipt.md cites the "Where sessions run" row (its lines 80, 84 and 115); its statements stay true after C4, so it needs no change.

## 13. Open questions for Hari

None.

## 14. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope, including when R2, R3 or R8 apply.

## 15. Sources

- Issue #777 body; control action 7454154248 on #777.
- Control action 7446272017 on #17; #726 decision 7433244066; decision 7441572991 on #749 (cited by "Escalation" item 2).
- Live reads, 2026-12-06: `GET /repos/collaborationwithothers/eventhubs-kafka-dotnet/rules/branches/main`, `GET /repos/collaborationwithothers/eventhubs-kafka-dotnet/rulesets/24907776`, `GET /repos/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/47623740596/jobs`.
- Base-commit files: docs/agents/factory-implementation.md lines 32, 48, 51, 52, 65 to 69, 73, 85, 91, 105; docs/agents/factory.md lines 7, 24, 25, 119; AGENTS.md line 75; `.github/workflows/dotnet-verification.yml` lines 3 to 9, 150, 175 to 189, 217, 218, 233, 287 to 305; `scripts/codex-review-gate.py` lines 3 to 17, 30, 261; `scripts/tests/test_codex_review_gate.py` lines 289 to 291, 310 to 314, 322 to 325, 337 to 340, 347 to 351, 883 to 886; `scripts/check-verifier-tests.py` line 116; `scripts/mutation-gate-inputs.py` lines 76 to 78, 379; docs/engineering/documentation-checks.md line 34; docs/operations/factory-overview/receipt.md lines 80, 84, 115; docs/blueprint.md lines 567 and 569.
- Plan rule 1 (external behaviour): the plan relies on no Kafka, librdkafka, Confluent.Kafka or Azure Event Hubs behaviour.
