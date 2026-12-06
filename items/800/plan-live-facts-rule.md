# Plan: read live facts from run records before raising them to Hari

Issue: [#800](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/800). Pull request name: `live-facts-rule`. This is the contract-grade plan for that one pull request under docs/agents/factory.md "Item lifecycle" step 3.

Revision 2. Base: `main` at e34c3494dcbe39161a61c0dae24fb7153b0af0f6. Line numbers below are on that commit.

This pull request adds one rule, "Live facts", to docs/agents/factory.md "Item lifecycle" step 1. Before a session tells Hari that a fact about the deployed or configured setup is unknown, it reads this repository's run records, and only a fact those records cannot show reaches Hari. Three skills and two other sentences of factory.md cite the rule; none restates it. It changes only prose, pinned literally below.

## 1. Goal and authority

Goal: stop planning, plan-check and control sessions from sending Hari a question about the live setup that the repository's own records already answer. On #683, the job records held the label the private-network jobs requested (`gh-linux`) and their runner group (`consultwithcloud-azure`), which the plan and its check called unknown. They do not show whether that runner also carries a GitHub-hosted label, the risk Hari accepted by name there, so that part stays with Hari under `L1`.

Authorities, in creation order (factory.md "Item lifecycle" step 3), read in full in this session:

1. #800 body (author `haripraghash-bot`, `author_association` `MEMBER`, created 2026-12-06T17:26:58Z, `updated_at` 2026-12-06T17:27:11Z). It was opened by the #687 control session under Hari's chat instruction "open th eissue and implement it". It asks for one rule, cited by file and section, in four places: factory.md "Item lifecycle" (the deployment-assumption and open-question text, including the step 1 rule on deployed-runtime assumptions), `.agents/skills/plan-pr/SKILL.md` "Plan rules", `.agents/skills/plan-check/SKILL.md`, and `.agents/skills/control-session/SKILL.md`. Limits: text only, no new script, workflow or check; hard safety rule 12 unchanged; one pull request; Hari approves the plan and merges.

No `## Decision` or `## Approval` comment exists on the issue (`python3 scripts/decision-log.py --issue 800`, exit 0, "No decision or approval comments"). The one comment, [control action 7461615216](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/800#issuecomment-7461615216), carries no marker line and is not authority; it records that the control session started this planning session and that the plan returns to Hari.

There is no item plan and no parent plan. The issue body is a governance request; this plan is its contract.

Approval route. The plan is reserved to Hari under docs/agents/factory.md "Control session" "Plan approval": reserved item 1 (the issue has no `ready-for-agent` label event; `issue-context.py catchup` returned `"events": []`) and reserved item 2 (every changed file matches `/docs/` or `/.*/` in the row "Required reviewers" of docs/agents/factory-implementation.md "Ruleset", line 48, and no class A1 to A4 path). Hari approves it and merges the pull request.

Downstream prerequisites (factory.md "Outcome responsibility"): none. The change is prose, runs nothing and gates no run.

## 2. Scope

Files this pull request may change, and only at these places:

- `docs/agents/factory.md`: line 116 (requirement R2), a new line inserted between lines 116 and 117 (R1), line 137 (R3, R4).
- `.agents/skills/plan-pr/SKILL.md`: a new line after line 70 (R5).
- `.agents/skills/plan-check/SKILL.md`: line 20 (R6).
- `.agents/skills/control-session/SKILL.md`: a new paragraph between lines 30 and 32 (R7).

`.claude/skills/plan-pr`, `.claude/skills/plan-check` and `.claude/skills/control-session` are symlinks to the `.agents/skills/` folders (`ls -l .claude/skills`), so they change with them and are not edited.

Must not change: every other line of those four files; `AGENTS.md`, `CLAUDE.md`; every other file under `docs/` and `.agents/`; `.claude/agents/`, `.codex/`; `docs/agents/antigravity.md`; `scripts/`, `.github/`, `src/`, `tests/`, `scenarios/`, `results/`, `infra/`, `charts/`, `items/`.

Completeness of the scope. `git grep -n -i -e "risk by name" -e "deployment assumption" -e "live setting" -- ':!items/'` on the base found the rule's restatable text only in `docs/agents/factory.md` (lines 49, 116, 137, 140, 176) and `.agents/skills/plan-pr/SKILL.md` (lines 22, 23, 31, 58). Lines 49, 140 and 176 of factory.md and lines 22, 23, 31 and 58 of the plan-pr skill name deployment assumptions without setting when they go to Hari, so they keep their text. `docs/operations/c18-stop-smoke.md` matched only on unrelated wording.

## 3. External contracts (published wording)

Each text below is literal. Quotation marks are ASCII `"`. Backticks are literal.

### 3.1 New paragraph `L1`, factory.md, inserted as its own line between line 116 and line 117

The line starts with three spaces, as line 117 does:

```
   **Live facts.** A live fact is the value or state of something deployed or configured outside this repository's files, such as the labels a workflow job requested, the runner name, runner group or GitHub environment it ran with, the image it used, or the conclusion of a run. A job record's labels are those its `runs-on` requested, not every label its runner carries. How deployed code or a service behaves is not a live fact under this paragraph. Before a session states a live fact as unknown, raises it as an open question, lists it as a deployment assumption that waits for Hari, or asks Hari to accept it as a risk, the session reads the records of this repository that may show it, through the GitHub REST API, `gh` or git. Such records include workflow run and job records, run logs and artifacts. The session reads the newest completed run whose records may show the fact, and states each read: the endpoint, run or job ID, or file and commit; the run's date; and the result. A fact that a read shows is stated with that read as its source, as of that run, and is not raised to Hari. Only a fact that the records cannot show goes to Hari, with each read that failed or did not show it, and its error or result. This paragraph widens no read: AGENTS.md hard safety rules 3 and 12 and the session's permissions are unchanged, and a read that they or the session's network refuse is a failed read. A plan check repeats each read that the plan states for a live fact. A live fact raised to Hari without its reads, or one that those reads show, is a blocking finding. Basis: [#800](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/800) and Hari's approval of its plan.
```

### 3.2 Replacement `L2`, factory.md line 116

Old (occurs once on the base):

```
A plan check also lists every assumption about the deployed container, image, chart or runtime that no test in the plan covers. Each such assumption is a blocking finding until a decision or approval by Hari accepts that risk by name.
```

New:

```
A plan check also lists every assumption about the deployed container, image, chart or runtime that no test in the plan covers and no read under "Live facts" below shows. Each such assumption is a blocking finding until a decision or approval by Hari accepts that risk by name.
```

### 3.3 Replacement `L3`, factory.md line 137

Old (occurs once on the base):

```
deployment assumptions, each with an offline test or listed under "Open questions for Hari" until
```

New:

```
deployment assumptions, each with an offline test, a read under step 1 "Live facts" that shows it, or listed under "Open questions for Hari" until
```

### 3.4 Replacement `L4`, factory.md line 137

Old (occurs once on the base):

```
It lists under "Open questions for Hari" everything its authorities leave open, and decides none of them.
```

New:

```
It lists under "Open questions for Hari" everything its authorities leave open, and decides none of them. A live fact enters that list only as step 1 "Live facts" allows.
```

### 3.5 New rule `L5`, `.agents/skills/plan-pr/SKILL.md`, a new last line after line 70

```
8. **Live facts.** When the plan states a live fact as unknown, raises it as an open question, or lists it as a deployment assumption, apply docs/agents/factory.md "Item lifecycle" step 1 "Live facts" first.
```

The file keeps its single trailing newline.

### 3.6 Insertion `L6`, `.agents/skills/plan-check/SKILL.md` line 20

Old (occurs once on the base):

```
an inference the sources do not support is a blocking finding. Done when every field
```

New:

```
an inference the sources do not support is a blocking finding. For each live fact that the plan states as unknown, raises as an open question or lists as a deployment assumption, apply docs/agents/factory.md "Item lifecycle" step 1 "Live facts", which sets what the check repeats and which findings are blocking. Done when every field
```

### 3.7 New paragraph `L7`, `.agents/skills/control-session/SKILL.md`, between line 30 and line 32

Inserted after the paragraph that ends "An item on the ask list is never an engineering choice." and before "Worked cases from issues #404 and #651:", with one blank line before and after it:

```
Before you bring Hari a question about a live fact, or a plan whose open question or deployment assumption concerns one, apply docs/agents/factory.md "Item lifecycle" step 1 "Live facts" yourself. Where that rule keeps the fact from Hari, send your reads to the session that raised it, or send the plan for revision under "Plan revisions" below with them.
```

## 4. Requirements

- R1. WHEN the pull request merges THEN factory.md holds `L1` exactly once, as a whole line, and the line after it starts `   A plan that changes live infrastructure is not approvable until`.
- R2. WHEN the pull request merges THEN factory.md holds the new text of `L2` exactly once and the old text of `L2` nowhere.
- R3. WHEN the pull request merges THEN factory.md holds the new text of `L3` exactly once and the old text of `L3` nowhere.
- R4. WHEN the pull request merges THEN factory.md holds the new text of `L4` exactly once.
- R5. WHEN the pull request merges THEN the plan-pr skill's last line is `L5`, directly after the line that starts `7. **Repeat timeline.**`.
- R6. WHEN the pull request merges THEN the plan-check skill holds the new text of `L6` exactly once, inside the line that starts `3. Check the selected plan`, and the old text of `L6` nowhere.
- R7. WHEN the pull request merges THEN the control-session skill holds `L7` exactly once as its own paragraph, between the paragraph ending "An item on the ask list is never an engineering choice." and the line "Worked cases from issues #404 and #651:".
- R8. WHEN the pull request merges THEN `git diff --name-only` against the base lists exactly the four files of section 2, and every other line of them is unchanged (the acceptance script compares each file with the base after removing the planned texts).
- R9 (failure path). WHEN an old text of section 3 does not occur exactly once on the `main` the implementer builds on, or the anchor lines of R1, R5 or R7 are missing, THEN the implementer changes nothing for that text and stops under section 10.

## 5. Invariants and safety rules

- AGENTS.md hard safety rule 12 and every other AGENTS.md rule are unchanged; no file outside section 2 changes.
- `L1` grants no read: it requires reads that are already permitted and calls every refused read a failed read.
- The step 1 rule that an untested deployed-runtime assumption needs Hari's acceptance by name stays, except for a live fact that a stated read shows (`L2`). A fact about how deployed code or a service behaves keeps that route (`L1`, second sentence).
- Each of the three skills cites factory.md "Item lifecycle" step 1 "Live facts" and does not restate its stopping or gating text (AGENTS.md "Skills", last paragraph).
- ASCII punctuation only in every added line.

## 6. Test map

No code changes, so no unit test applies. Each requirement maps to a check of the acceptance script in section 8, which the implementer runs before the cold review and on the final head:

| Requirement | Check in the script | Input | Expected |
|---|---|---|---|
| R1 | `L1` count and next line | `docs/agents/factory.md` | count 1; next line starts with the R1 prefix |
| R2 | new and old `L2` counts | same | 1 and 0 |
| R3 | new and old `L3` counts | same | 1 and 0 |
| R4 | new `L4` count | same | 1 |
| R5 | last line and the line before it | `.agents/skills/plan-pr/SKILL.md` | last line equals `L5`; previous line starts `7. **Repeat timeline.**` |
| R6 | new and old `L6` counts, enclosing line | `.agents/skills/plan-check/SKILL.md` | 1 and 0; line starts `3. Check the selected plan` |
| R7 | paragraph position | `.agents/skills/control-session/SKILL.md` | the text contains `never an engineering choice.\n\n` + `L7` + `\n\nWorked cases from issues #404 and #651:` exactly once |
| R8 | changed files; each file equals the base after the planned texts are reverted | the four files and the base | exactly the four files; every reverted file equals its base text byte for byte |
| all | ASCII scan of added lines | the diff | no byte above 0x7F |

R9 has no automated test: it is a stop condition, checked by the implementer before editing.

## 7. Deployment assumptions

None. The change is prose and depends on no deployed component.

## 8. Acceptance commands

Run from the repository root on the pull request branch, after `git fetch origin main`. The script is not committed (AGENTS.md "Before opening a pull request" rule 8: agents commit no program output; the script is a check, kept outside the repository).

1. `python3 -I <scratch>/check-800.py e34c3494dcbe39161a61c0dae24fb7153b0af0f6 <plan file>` with the script below, where `<plan file>` is this plan file at the approved commit (`git show <approved commit>:items/800/plan-live-facts-rule.md > <scratch>/plan.md`). The script takes the texts of section 3 from that file, in order. Evidence: the line `check-800: all checks passed` and exit 0. When `main` has moved, pass the merge base instead (`git merge-base HEAD origin/main`), after confirming R9.
2. `npm run check:docs`. Evidence: no warning in the four changed files that is absent on the base; any other warning follows AGENTS.md "Before opening a pull request" rule 8.
3. The required status checks `.NET verification`, `Lifecycle verification` and `Codex review gate` pass on the final head (section 9, question (d)).

```python
import subprocess, sys
base = sys.argv[1]
def show(rev, path):
    return subprocess.run(["git", "show", f"{rev}:{path}"], check=True, capture_output=True, text=True).stdout
F = "docs/agents/factory.md"; P = ".agents/skills/plan-pr/SKILL.md"
C = ".agents/skills/plan-check/SKILL.md"; S = ".agents/skills/control-session/SKILL.md"
import re
src = open(sys.argv[2]).read()
blocks = re.findall(r"```\n(.*?)\n```", src, re.S)
L1, L2o, L2n, L3o, L3n, L4o, L4n, L5, L6o, L6n, L7 = blocks[:11]
fails = []
def need(cond, msg):
    if not cond: fails.append(msg)
f = open(F).read(); p = open(P).read(); c = open(C).read(); s = open(S).read()
fl = f.split("\n")
need(f.count(L1 + "\n") == 1, "R1 count")
if L1 in fl: need(fl[fl.index(L1) + 1].startswith("   A plan that changes live infrastructure is not approvable until"), "R1 next line")
need(f.count(L2n) == 1 and f.count(L2o) == 0, "R2")
need(f.count(L3n) == 1 and f.count(L3o) == 0, "R3")
need(f.count(L4n) == 1, "R4")
pl = p.rstrip("\n").split("\n")
need(pl[-1] == L5 and pl[-2].startswith("7. **Repeat timeline.**") and p.endswith(L5 + "\n") and not p.endswith("\n\n"), "R5")
need(c.count(L6n) == 1 and c.count(L6o) == 0, "R6")
cl = [x for x in c.split("\n") if L6n in x]
need(len(cl) == 1 and cl[0].startswith("3. Check the selected plan"), "R6 line")
need(s.count("never an engineering choice.\n\n" + L7 + "\n\nWorked cases from issues #404 and #651:") == 1, "R7")
names = subprocess.run(["git", "diff", "--name-only", base, "HEAD"], check=True, capture_output=True, text=True).stdout.split()
need(sorted(names) == sorted([F, P, C, S]), f"R8 files {names}")
need(f.replace(L1 + "\n", "", 1).replace(L2n, L2o).replace(L3n, L3o).replace(L4n, L4o) == show(base, F), "R8 factory.md")
need(p.replace(L5 + "\n", "", 1) == show(base, P), "R8 plan-pr")
need(c.replace(L6n, L6o) == show(base, C), "R8 plan-check")
need(s.replace(L7 + "\n\n", "", 1) == show(base, S), "R8 control-session")
diff = subprocess.run(["git", "diff", base, "HEAD", "--", F, P, C, S], check=True, capture_output=True).stdout
need(all(b < 0x80 for line in diff.split(b"\n") if line.startswith(b"+") for b in line), "ASCII")
print("check-800: all checks passed" if not fails else "check-800: FAILED " + "; ".join(fails))
sys.exit(1 if fails else 0)
```

## 9. Plan-check questions (factory.md "Item lifecycle" step 1)

(a) Steps whose effort scales with a number unknown at planning time: none. The edits are seven fixed texts in four files; the acceptance script reads four files.

(b) Where the plan is stricter than its parent plan: there is no parent plan. Against the issue, the plan is narrower in one place: `L1` excludes how deployed code or a service behaves from "live fact", so a single run log cannot replace a test or Hari's acceptance for a behaviour. Reason: the issue's examples are all configured values (runner labels, names, groups, environments, conclusions), and a log of one run shows what happened once, not how a component behaves in general.

(c) Tests or checks that depend on code, data or behaviour neither on `main` nor in the pull request: none. The acceptance script reads only the base commit, the branch head and this plan file.

(d) Routes:
- Required status checks, read from docs/agents/factory-implementation.md "Ruleset" line 51 on the base: `.NET verification`, `Lifecycle verification` and `Codex review gate`. `.agents/skills/*` paths are not on the docs-only allowlist of `scripts/docs-skip-gate.py` lines 136 to 138 (`ROOT_DOCS` or `docs/**/*.md` outside `docs/operations/workflows/`), so `scope-gate` reports `docs_only=false` and the full .NET suite runs (`.github/workflows/dotnet-verification.yml` lines 15 to 38). No test or script reads the three changed skill files or the changed factory.md text: `git grep -l -e "agents/skills" -e "factory.md" -e "SKILL.md" -- tests scripts .github package.json '*.mjs'` lists eight files: `scripts/tests/timeline.test.mjs`, which reads only `.agents/skills/implement-plan/SKILL.md` (line 699); `scripts/check-docs.mjs` line 12, which locates skill folders for the advisory docs check; `scripts/tests/docs-check.test.mjs` lines 114 to 116 and `scripts/tests/test_docs_skip_gate.py` lines 89 and 124, which use such paths as fixture names; `scripts/tests/test_decision_log.py` line 141, a fixture string; and comments in `.github/CODEOWNERS` line 2, `scripts/decision-log.py` and `tests/Parchwell.Scenarios.Tests/ScenarioLoaderTests.cs`. So the route accepts a prose change to these files.
- `docs-advisory.yml` runs `npm run check:docs` (lines 21 to 23); it is advisory, and acceptance command 2 runs it locally.
- The merge route: Hari's approval under the required reviewers rule (judgement, not a route).

## 10. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change any text of section 3, a requirement, or the scope, or when R9 holds.

## 11. Open questions for Hari

None.

## 12. Evidence and sources

- The read the rule asks for works from an agent session. This session read `GET /repos/collaborationwithothers/eventhubs-kafka-dotnet/actions/runs/47678218201/jobs` on 2026-12-06 (run "Destroy-only lifecycle sweeper", created 2026-12-06T17:17:35Z, job `sweep`): `labels` `["gh-linux"]`, `runner_name` `gh-linux-1000037333`, `runner_group_name` `consultwithcloud-azure`, `conclusion` `success`. That job's `runs-on` is `${{ vars.PARCHWELL_RUNNER_LABEL }}` (`.github/workflows/*sweep*.yml` line 17). This shows the label the job requested, which is the value of that variable for that run, and the runner group. It does not show every label the runner carries: GitHub's REST description of a job's `labels` reads "Labels for the workflow job. Specified by the \"runs_on\" attribute in the action's workflow file." (`github/rest-api-description`, `descriptions/api.github.com/api.github.com.json`, branch `main`, read 2026-12-06 by the revision 1 plan check, [comment 7461781732](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/800#issuecomment-7461781732), finding 1). So the #683 risk of a GitHub-hosted label on that runner is not shown by this read; the [#683 approval](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/683#issuecomment-7461581390) accepted it by name.
- Some reads are refused in a cloud session, which is why `L1` names refused reads as failed reads. On 2026-12-06 this session's proxy refused `GET .../actions/variables` and `GET .../environments`, each with HTTP 403 "Access to this GitHub ... path is not permitted through this proxy."
- GitHub REST "List jobs for a workflow run", https://docs.github.com/en/rest/actions/workflow-jobs, API version `2026-03-10`, read 2026-12-06 with a web-fetch subagent: each job has `labels` (array of string), `runner_id`, `runner_name`, `runner_group_id`, `runner_group_name` and `conclusion`; "Anyone with read access to the repository can use this endpoint."
- AGENTS.md hard safety rule 12 (base, line 39): reading this repository's issues, pull requests, files, workflow run logs and workflow artifacts through the GitHub REST API, `gh` or git is not covered by its ban. Hard safety rule 3: agent sessions hold no Azure credentials.
- Plan rules of the plan-pr skill: rule 1 (external behaviour) does not apply, because no Kafka, librdkafka, Confluent.Kafka or Event Hubs behaviour is relied on. Rule 2 does not apply: no check is added or tightened in code. Rule 3 does not apply: no deployment assumption. Rules 6 and 7 do not apply.

## 13. Size estimate

Estimate, 2026-12-06, computed by script by applying the texts of section 3 to the base files and reading `git diff --numstat`: 4 files; 7 lines inserted and 3 deleted in Git's terms (factory.md 2 modified and 1 added, the plan-pr skill 1 added, the plan-check skill 1 modified, the control-session skill 2 added counting the blank line); 2,672 characters added net, mostly `L1`. Size is reported, not enforced.

## 14. Changes since revision 1

Revision 1 was checked in [plan check 7461781732](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/800#issuecomment-7461781732), with two blocking findings.

1. Finding 1: `L1` said a job record shows a job's "runner labels". It shows only the labels the job's `runs-on` requested. `L1`'s examples now say so, with a sentence that states the limit. The goal (section 1) and the first bullet of section 12 now say what the #683 records did and did not show. Design-changing: it changes published wording, so this revision needs a new check.
2. Finding 2: section 13's line count was wrong. It is now computed by script from the revised texts.
3. From the check's non-blocking observations: `L5` and `L7` no longer restate parts of `L1`; `L5` only cites it, and `L7` keeps only the control session's own action. Section 9(d) now lists all eight files its grep returns.
