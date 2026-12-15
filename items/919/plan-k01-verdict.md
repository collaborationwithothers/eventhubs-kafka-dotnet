# Contract-grade plan: k01-verdict (issue #919)

Revision 1. Base commit: `6bf0272071b87a8fef9f1e3a2051f8c2ed71decb` (`main` on 2026-12-15).

This plan publishes the traced item K01 (probe design for Kafka workers): one new report under `results/K01/` and one changed README.md row, in one pull request labelled `verdict` that Hari merges. The report adds no measurement and no claim beyond the write-up `docs/traces/K01.md` already on `main`. The proposed verdict and every published word are Hari's, so the contract text below is the recommended text, and "Open questions for Hari" asks him to accept or change it.

## Goal and authority

Authorities, in creation order:

- Issue #919 body (author `haripraghash-bot`, `MEMBER`, updated 2026-12-15T08:04:07Z): `Parent items: #911`; `Split entry: K01 verdict`; `Predecessor PRs: #917, #918`. The pull request publishes `results/K01/` and the K01 row of README.md from `docs/traces/K01.md`, is labelled `verdict`, and Hari approves and merges it. The C15 and C17 reports of pull request #910 are the format example. The report adds no measurement and no claim the write-up does not make. The proposed verdict and its wording are Hari's; the plan lists each open point under "Open questions for Hari" and decides none.
- [#919 decision 7728011026](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/919#issuecomment-7728011026) (2026-12-15T08:04:07Z) links and adopts, for this child, #911 decisions 7680251244, 7680346850, 7680363449, 7680390461, 7680406943, 7680537128, 7680682399, 7680779863 and 7688749440, and #912 decision 7725922447. Those that bear on this pull request:
  - [#911 decision 7680346850](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680346850): K01 is retyped from T to D and published as a trace; the trace separates measured numbers from inference; three parts are not tested (K-11 self-sustaining restart cycle, K-12 startup-probe claim, K-13 readiness and `minReadySeconds`). It replaces point 2 of decision 7680251244.
  - [#911 decision 7680406943](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680406943) point 2: the parts not tested are published as not tested; K01's are those decision 7680346850 lists.
  - [#911 decision 7680682399](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680682399) point 3: Hari's `ready-for-agent` label on #911 (event by `haripraghash` at 2026-12-13T21:26:06Z) is the item approval for every child that adopts it; #919 adopts it. Point 4: no standing decision; a plan is approved only by Hari's `## Approval` or by the control session under docs/agents/factory-control.md "Plan approval"; verdicts and protected-path merges stay with Hari; implementation is by Claude Code.
  - [#911 decision 7688749440](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7688749440) point 3 (question 22 of the k-batch-docs plan revision 2 at `f7a2fe82cfce1de9cd035b4a661fca3b075442ce`, answered as recommended): one verdict pull request for K01, after the first pull request of #912 merges, under a child issue; it publishes `results/K01/` and the README row, and Hari merges it.
  - [#912 decision 7725922447](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/912#issuecomment-7725922447): the four wording fixes of the K01 write-up, merged in #918.
- The other adopted decisions set K02, K03 and K04 work and do not bear on this pull request.
- Predecessors: #917 merged at 2026-12-15T06:29:26Z (merge commit `e0762966911a74a7173961ff0acb97478e6f382c`) and #918 merged at 2026-12-15T07:37:57Z (merge commit `6bf0272071b87a8fef9f1e3a2051f8c2ed71decb`, the base commit), read through `GET repos/collaborationwithothers/eventhubs-kafka-dotnet/pulls/{917,918}` on 2026-12-15.
- No thumbs-up is needed: no decision above records a run that AGENTS.md hard safety rule 8 gates, and this plan names none.
- Approval is reserved to Hari: the pull request publishes a verdict (AGENTS.md GOVERNANCE "Verdict integrity"; #911 decision 7680682399 point 4).
- Goal: the pull request reaches `main` through Hari's merge, so that K01 carries a published report and README row proposing a verdict, and README.md no longer lists K01 as "Unpublished.".

## Scope

One pull request, `k01-verdict`. Label: `verdict`. Branch: `claude/919-k01-verdict`.

Files allowed to change:
- new `results/K01/<utc-date>.md`;
- `README.md` line 79 only.

Paths that must not change: every other path, including `docs/traces/K01.md`, `docs/blueprint.md`, every other file under `results/`, `scenarios/`, every `expected.yaml`, `docs/research/`, `docs/adr/`, `src/`, `tests/`, `scripts/`, `infra/`, `charts/`, `.github/`, `items/`, AGENTS.md and CLAUDE.md.

## External contracts

The published text below is contract wording, subject to Hari's answers to the open questions. The implementer copies it byte for byte. Placeholders, filled as stated:
- `<utc-date>`: the UTC date on which the report is written, as `YYYY-MM-DD` (docs/agents/factory-scenarios.md line 18). One value for the file name and the README link.
- `<K01 write-up commit>`: the full 40-character SHA printed by `git log -1 --format=%H origin/main -- docs/traces/K01.md` after `git fetch --unshallow` (when shallow) and a fetch of `main`. At the base commit it prints `9527feeeb041ee27a811184a5136d87a18fcc80f`.

C1. New file `results/K01/<utc-date>.md`, exactly, with `<K01 write-up commit>` filled, ending in one newline:

````
# K01: probe design for Kafka workers

K01 is traced from published results of this repository and the Kubernetes probe documentation, and nothing ran for it. The proposed verdict is `untestable`, for the inventory reason: our members run as Jobs that are never restarted ([#911 decision 7680346850](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680346850)). The [write-up](../../docs/traces/K01.md) records the claims, their pinned sources, the measured gaps in progress from the C03, C04 and C07 results, the three parts not tested, and the trace across design, .NET code, Terraform, security, symptom, detection and runbook.

Proposed verdict: `untestable`.

## Basis

- Inventory: [docs/blueprint.md](../../docs/blueprint.md) section 12 "Inventory amendment 1", row K01, type D.
- Write-up: [docs/traces/K01.md](../../docs/traces/K01.md), last changed on `main` in commit `<K01 write-up commit>`.
- Authority: [#919](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/919) and its [decision 7728011026](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/919#issuecomment-7728011026), which adopts [#911 decision 7680346850](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7680346850), the retype, and [#911 decision 7688749440](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/911#issuecomment-7688749440) point 3, this report.

## Run evidence

Nothing ran for this item. Under the traced-item rule in [docs/agents/factory-scenarios.md](../../docs/agents/factory-scenarios.md) "Evidence pack", its run evidence is not applicable and is absent, not zero.
````

C2. README.md line 79, old:

```
| K01 | Worker probes | Unpublished. | - | [Inventory](docs/blueprint.md#inventory-amendment-1-approved-by-hari-2026-10-12) |
```

new, with `<utc-date>` filled:

```
| K01 | Trace: worker probes | Not run: our members run as Jobs that are never restarted. | untestable | [Report](results/K01/<utc-date>.md) |
```

### Choices this plan makes, under docs/agents/factory.md "Act or ask"

Each is reversible and follows a precedent; each is also inside the text that open questions 2 and 3 put to Hari.

- C1 follows the C15, C17 and K06 reports (results/C15/2026-12-13.md, results/C17/2026-12-13.md, results/K06/2026-10-27.md): a heading `<ID>: <item>`, a three-sentence opening, the `Proposed verdict:` line, `## Basis` with inventory, write-up and authority, and `## Run evidence`.
- The heading takes the write-up's own title (docs/traces/K01.md line 1, "K01: probe design for Kafka workers"), as each precedent report takes its write-up's title.
- The inventory reason is the clause after "because" in the K01 row of docs/blueprint.md section 12 (line 725): "our members run as Jobs that are never restarted". It is cited to decision 7680346850, which the row cites.
- The first sentence names "published results of this repository and the Kubernetes probe documentation", because the row says "traced from the C03, C04 and C07 results and the Kubernetes probe documentation" (line 725) and the write-up cites `kubernetes/website` at a pinned commit (docs/traces/K01.md lines 15, 26 and 44). The precedents say "documentation and design" or "design"; K01's sources are results and documentation.
- The third sentence adds "the measured gaps in progress from the C03, C04 and C07 results" and "the three parts not tested" to the precedents' list, because the write-up holds those sections ("Measured gaps in progress", "Why it is traced, not tested") and decision 7680406943 point 2 has the untested parts published. It repeats no number, so the report states no measurement (issue body; AGENTS.md hard safety rule 11).
- "the claims, their pinned sources" is plural because the write-up states three claims, K-11 to K-13 (docs/traces/K01.md lines 11 to 13). The precedents say "the claim, its pinned sources".
- The run-evidence sentence links docs/agents/factory-scenarios.md, which holds the traced-item rule (line 18). The precedents link docs/agents/factory.md, whose "Evidence pack" heading now only points to that file (docs/agents/factory.md lines 142 to 144).
- The README row follows the traced rows K06 to K10 and C15 to C17 (README.md lines 44 to 46 and 84 to 88): `Trace:` and the guidance name in lower case, `Not run:` with the inventory reason, `untestable`, and a `[Report]` link.

## Requirements

- R1. WHEN the implementer starts, THEN #917 and #918 have merged (`Predecessor PRs:`); WHEN either has not, THEN it does not start and hands off naming it. (Both merged at planning; the check repeats at implementation.)
- R2. WHEN the pull request merges, THEN `results/K01/<utc-date>.md` exists and is byte for byte the C1 text with both placeholders filled, ending in one newline, and no other file under `results/K01/` exists.
- R3. WHEN the pull request is opened, THEN `<K01 write-up commit>` in the report equals the output of `git log -1 --format=%H origin/main -- docs/traces/K01.md`, read after fetching `main` with full history.
- R4. WHEN the pull request merges, THEN README.md holds exactly one line equal to the C2 new line with `<utc-date>` filled, no line equal to the C2 old line, and `<utc-date>` in that line equals the date in the report's file name.
- R5. WHEN the pull request is opened, THEN it carries the label `verdict` (AGENTS.md "Code Review Rules", first rule; GOVERNANCE "Verdict integrity").
- R6. WHEN the pull request's diff is computed against its merge base with `origin/main`, THEN it adds the report of R2, changes one line of README.md, and changes no other file.
- R7. WHEN `npm run check:docs` runs on the head, THEN it reports no warning whose location is in the report or on README.md line 79. Every relative link in C1 and C2 resolves, and all punctuation is ASCII.
- R8 (failure path). WHEN README.md line 79 on `main` differs from the C2 old line, or `docs/traces/K01.md` on `main` has changed after `9527feeeb041ee27a811184a5136d87a18fcc80f`, THEN the implementer stops under the stop rule. A changed write-up may change what the report can say, so R3 alone does not cover it.
- R9. WHEN the pull request is ready, THEN the implementer requests Hari's merge and does not merge it or enable auto-merge (`results/` and `/*.md` are Hari-only paths, docs/agents/factory-implementation.md "Ruleset"; AGENTS.md GOVERNANCE "Merge rule" and "Verdict integrity").

## Invariants and safety rules

- No change to any `expected.yaml`, any scenario, any existing verdict, or any existing file under `results/` (AGENTS.md GOVERNANCE "Verdict integrity"). The pull request adds one new report only, labelled `verdict`.
- No measured number is stated in C1 or C2 (AGENTS.md hard safety rule 11). Numbers stay in the write-up.
- No change to `docs/traces/K01.md` or `docs/blueprint.md`.
- No workflow dispatch; no Azure access.

## Test map

There is no code change, so the tests are acceptance checks run by script on the head.

| Requirement | Check | Input | Expected |
|---|---|---|---|
| R1 | `gh api repos/collaborationwithothers/eventhubs-kafka-dotnet/pulls/917 --jq .merged` and the same for 918 | before starting | `true` each |
| R2 | extract the C1 block from `items/919/plan-k01-verdict.md` at the approved commit by script, fill both placeholders, `cmp` with the new file; `ls results/K01/` | head | no difference; one file |
| R3 | `git log -1 --format=%H origin/main -- docs/traces/K01.md`, compared by script with the commit in the report | head | equal |
| R4 | `grep -cxF` of the filled C2 new line and of the C2 old line in README.md; the date in the line and in the file name compared by script | head | 1; 0; equal |
| R5 | `gh api repos/collaborationwithothers/eventhubs-kafka-dotnet/issues/<PR>/labels --jq '.[].name'` | the pull request | includes `verdict` |
| R6 | `git diff --numstat "$BASE"...HEAD` | the diff | exactly two rows: `1	1	README.md` and `15	0	results/K01/<utc-date>.md` (the C1 block has 15 lines) |
| R7 | `npm run check:docs` | head | no warning located in the report or on README.md line 79 |
| R8 | `sed -n 79p README.md` on `origin/main` compared with the C2 old line; `git log --format=%H 9527feeeb041ee27a811184a5136d87a18fcc80f..origin/main -- docs/traces/K01.md` | before editing | equal; empty output |

R9 is a procedure rule; the pull request description records that it held. The 15 in R6 is the line count of the C1 block in this file, counted by `awk` at planning (`awk '/^````$/{f=!f; next} f' items/919/plan-k01-verdict.md | wc -l` gives 15); the implementer recounts it by script and stops if it differs.

## Search for other text that claims K01 is unpublished or tested

Command, run at the base commit on 2026-12-15:

```
git grep -n -w "K01" origin/main -- . ':!docs/traces/K01.md'
```

Dispositions of every hit:

| Hit | Says or implies unpublished or tested? | This plan |
|---|---|---|
| README.md line 79 (`Unpublished.`) | Implies no result | C2 changes it |
| docs/blueprint.md line 4 (change note naming the K01 retype) | No: history | No change |
| docs/blueprint.md line 725 (row, type D) | No | No change |
| docs/blueprint.md line 738 (K01 note) | No: states K01 is traced | No change |
| docs/research/kubernetes-kafka-clients.md lines 36 to 38 (K-11 to K-13) | No: research catalogue | No change |
| src/Parchwell.Kafka/Configuration/FrozenInventory.cs line 26 | No: inventory membership, which holds D items | No change |

## Deployment assumptions

None. The change is Markdown; no deployed code reads it.

## Plan-check questions

- (a) Steps whose effort scales with a number unknown at planning time: none. One new file and one changed line.
- (b) Stricter than a parent plan: the parent split entry is #911 decision 7688749440 point 3 (k-batch-docs plan revision 2, question 22). This plan adds R8, a stop when the write-up changes after the base commit, which the parent does not state; it keeps the report from describing a write-up it was not written against.
- (c) Tests or checks that depend on code, data or behaviour neither on `main` nor in the pull request: none. The write-up is on `main` at the base commit (last changed in `9527feeeb041ee27a811184a5136d87a18fcc80f`).
- (d) Routes, at the base commit:
  - `Docs skip gate`: `ROOT_DOCS` holds `README.md` (scripts/docs-skip-gate.py line 17), but `is_allowlisted_doc` accepts only root docs and `docs/*.md` (lines 136 to 138), so `results/K01/<utc-date>.md` makes the change not docs-only. The full `.NET verification` and `Lifecycle verification` jobs run (.github/workflows/dotnet-verification.yml jobs `dotnet-verification` from line 234 and `lifecycle-verification` from line 346).
  - `.NET verification` and `Lifecycle verification` (required): evidence that they accept a change of a new `results/<ID>/<date>.md` and README.md rows is pull request #910 (label `verdict`; files `README.md`, `results/C15/2026-12-13.md`, `results/C17/2026-12-13.md`, the same shape as this one). On its head `e10622f0342ec0bfd2efd67a34d5c932485589a2`, `.NET verification` (check run 151218651922, completed 2026-12-13T20:09:23Z), `Lifecycle verification` (151215177206) and every `.NET tests` job were `success`, read through `GET repos/collaborationwithothers/eventhubs-kafka-dotnet/commits/e10622f0342ec0bfd2efd67a34d5c932485589a2/check-runs` on 2026-12-15. No test reads a `results/*.md` file: `git grep -ln -E "results/|README\.md" origin/main -- tests` lists only PhantomSpike and verifier support files, which name their own output folders.
  - `Codex review gate` (required, .github/workflows/dotnet-verification.yml line 421): its outcome follows Codex's review, a judgement, not a route.
  - `docs-advisory` (`npm run test:docs`, `npm run check:docs`; .github/workflows/docs-advisory.yml): scripts/check-docs.mjs lines 15 to 16 check every tracked Markdown file, the new report included. It passed on #910's head (check run 151215127953).
  - AGENTS.md "Code Review Rules", first rule: a change under `results/` outside a pull request labelled `verdict` is P0. R5 sets the label; the label exists (`GET repos/collaborationwithothers/eventhubs-kafka-dotnet/labels/verdict` returned it on 2026-12-15).
  - Required check names, live fact: `GET repos/collaborationwithothers/eventhubs-kafka-dotnet/rules/branches/main` at 2026-12-15T08:06:12Z returned required status checks `.NET verification`, `Lifecycle verification`, `Codex review gate`, and rule types `deletion`, `non_fast_forward`, `pull_request`, `required_status_checks`, `merge_queue`.
- (e) Checks the plan defines: none.

## Acceptance commands

Run from the repository root on the pull request head, with `BASE` set to the merge base of the head with `origin/main`:

```
git fetch --unshallow origin 2>/dev/null; git fetch origin main
git log -1 --format=%H origin/main -- docs/traces/K01.md
git log --format=%H 9527feeeb041ee27a811184a5136d87a18fcc80f..origin/main -- docs/traces/K01.md
git diff --numstat "$BASE"...HEAD
ls results/K01/
grep -cxF '| K01 | Worker probes | Unpublished. | - | [Inventory](docs/blueprint.md#inventory-amendment-1-approved-by-hari-2026-10-12) |' README.md
npm run check:docs
```

In addition: extract the C1 block from this plan file at the approved commit by script, fill the placeholders, and `cmp` it with the new file; `grep -cxF` the filled C2 new line; read the label list of R5.

Evidence: each output above, `cmp` with no output, and the check:docs output with no warning located in a changed line. Each goes in the pull request's self-review record.

## Size estimate

Estimate, 2026-12-15, from the contract text above: 2 files, 15 added lines and 1 changed line.

## Reading list

The new report's path holds a date set at implementation, so it has no `change` entry; `results/K01/` does not exist at the base commit.

```reading-list
base 6bf0272071b87a8fef9f1e3a2051f8c2ed71decb
change README.md
section README.md lines 11-12
section README.md lines 44-46
section README.md lines 79-88
section docs/traces/K01.md lines 1-15
section docs/traces/K01.md heading Measured gaps in progress
section docs/traces/K01.md heading Why it is traced, not tested
section docs/traces/K01.md line 26
section docs/blueprint.md line 4
section docs/blueprint.md lines 717-725
section docs/blueprint.md line 738
section results/C15/2026-12-13.md lines 1-15
section results/C17/2026-12-13.md lines 1-15
section results/K06/2026-10-27.md lines 1-15
section docs/agents/factory-scenarios.md heading Evidence pack
section docs/agents/factory.md lines 138-144
section docs/agents/factory.md heading Act or ask
section docs/agents/factory-planning.md heading Contract-grade plans and plan-check subagents
section docs/agents/factory-control.md heading Plan approval
section docs/agents/factory-implementation.md heading Ruleset
section AGENTS.md heading Code Review Rules
section AGENTS.md heading Verdict integrity
section docs/adr/ADR-017.md lines 1-15
section charts/parchwell/templates/_consumer.tpl lines 30-46
section docs/research/kubernetes-kafka-clients.md lines 36-38
section src/Parchwell.Kafka/Configuration/FrozenInventory.cs lines 18-28
section scripts/docs-skip-gate.py lines 15-18
section scripts/docs-skip-gate.py lines 136-138
section .github/workflows/dotnet-verification.yml lines 15-34
section .github/workflows/dotnet-verification.yml lines 234-240
section .github/workflows/dotnet-verification.yml lines 346-350
section .github/workflows/dotnet-verification.yml lines 421-439
section .github/workflows/docs-advisory.yml lines 1-23
section scripts/check-docs.mjs lines 15-19
section scripts/decision-log.py lines 1-10
section scripts/issue-context.py lines 1-10
section CLAUDE.md heading Merging
```

## Sources

- Plan rule 1 (external behaviour): the plan relies on no Kafka, librdkafka, Confluent.Kafka or Event Hubs behaviour. C1 and C2 state only that nothing ran, the proposed verdict, the inventory reason and what the write-up holds. The inventory reason is the repository's design: ADR-017 sets `backoffLimit: 0` and `restartPolicy: Never` for every Job and rejects Deployments for runs that complete (docs/adr/ADR-017.md lines 8 and 15), and the consumer chart sets both (charts/parchwell/templates/_consumer.tpl lines 33 and 45). No documentation tool was needed.
- Repository files at the base commit, as cited above and in the reading list.
- Issue #919 body and the decisions under "Goal and authority", read through the GitHub REST API on 2026-12-15 with `python3 scripts/issue-context.py catchup --issue 919 --role planning` (complete) and `python3 scripts/decision-log.py --issue 919 --issue 911 --issue 912` (exit 0; 16 decisions and approvals printed).
- The k-batch-docs plan revision 2 question 22, `items/912/plan-k-batch-docs.md` at `f7a2fe82cfce1de9cd035b4a661fca3b075442ce` line 692, and revision 4's `Deferred work` row for this pull request, at `099db2590f12e9897c064095bff8e865a5c8850d` line 803.
- Format precedent: pull request #910, read through `GET repos/collaborationwithothers/eventhubs-kafka-dotnet/pulls/910` and its files on 2026-12-15.

## Open questions for Hari

Each answer goes into the approval; this plan decides none of them.

1. Proposed verdict. Recommended: `untestable`. docs/agents/factory-scenarios.md line 18 says a traced item's report "proposes the verdict `untestable` with the item's section 12 reason", and K06 to K10, C15 and C17 all propose it. Counterpoint: K01 is not untestable in principle. It was retyped by your choice, after you first said "we need to prove this" (#911 decision 7680251244 point 2), because our members run as Jobs. A reader may take "untestable" to mean probes cannot be tested. The reason text in C1 and C2 states the actual reason. Alternative: another verdict, which needs a change to that rule first (a governance change outside this plan).
2. Report text, contract C1. Recommended: the C1 text as written. It differs from the precedents in five places, listed under "Choices": "published results of this repository and the Kubernetes probe documentation", "the claims, their pinned sources", the added "measured gaps" and "three parts not tested", and the link to docs/agents/factory-scenarios.md. Alternative: the precedent wording, "traced from documentation and design" and "the claim, its pinned sources and the trace across ...".
3. README row, contract C2. Recommended: `Trace: worker probes` and `Not run: our members run as Jobs that are never restarted.` Alternative: a shorter reason, for example `Not run: our members are Jobs, not Deployments.`
4. Whether the README row or the report states the write-up's main finding. The write-up's opening says, by inference, that two measured gaps (C04's wait for partitions and C03's takeover after a block) are longer than the 20 s in which a default liveness probe fails three times (docs/traces/K01.md line 3). Recommended: no. No traced row states a finding (README.md lines 84 to 88), and the issue body bars claims beyond the write-up, though this one is in it. Alternative: add one sentence to the C1 opening and to the C2 "Observed" cell, labelled inference, with the numbers as the write-up gives them; that would make the report state measured numbers, which this plan avoids.

## Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope, including any wording in C1 or C2 beyond the two placeholders; when R1 finds a predecessor unmerged; or when R8 finds README.md line 79 or the write-up changed on `main`.
