# antigravity-models contract-grade plan (issue 964)

Revision r1. Base commit `93b8c55b5cd6c112825aefeb7e91d738193b9215`.

This plan gives Antigravity one table of models per role, and makes its cold review run at high effort now. It then tests, on the reviewer's existing exam, whether medium effort is close enough. Planning and implementation are not tested, because there are too few graded cases; Hari chooses those two settings.

## Goal and authority

The issue body has no `Outcome` section. Its `Acceptance criteria` section reads:

> - `docs/agents/antigravity.md:28` states clearly how Antigravity satisfies `.agents/skills/implement-plan/SKILL.md:19`'s high-effort cold-review requirement (and what to record if it cannot).
> - Verified with `npm run check:docs` and `python3 -I scripts/startup-bytes.py check --rev HEAD` (updating `docs/engineering/startup-budgets.md` in the same PR if byte counts change).

The requirement cited there is now in step 2 of that skill.

Authority, in creation order:

1. [Decision 7986439712](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/964#issuecomment-7986439712): test Helium High against Low for implementation, and Neon High against Medium for planning, plan check and cold review; cover six gaps.
2. [Decision 7986649760](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/964#issuecomment-7986649760): add Neon Medium to the implementation test.
3. [Decision 7987426825](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/964#issuecomment-7987426825): Claude Code does the work.
4. [Decision 8178723151](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/964#issuecomment-8178723151): plan check runs on `Gemini Neon (High)`, with no test first.

What each gap of decision 1 gets:

| Gap | Disposition |
|---|---|
| 1. Cold review inherits the session's effort | Pull request 1 names `Gemini Neon (High)`; the evaluation then tests Medium |
| 2. The comment guard does not run in Antigravity | Not rebuilt. Hari [approved](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1004#issuecomment-8022104463) removing it for every tool (commit `a2ce8b67`). Open question 3 |
| 3. Plan check names no model | Done by commit `b662e603` |
| 4. No table of models | Pull request 1 |
| 5. Plan-check subagent is read-only by instruction only | Pull request 1 states it as a known limit and keeps Hari's `## Approval`. The checker needs a shell to post its comment, so no setting read for this plan removes the limit |
| 6. Fresh context called unverified | Pull request 1 states what the documentation says |

## Scope

Two pull requests, in this order. Neither needs the other.

| | Pull request 1: `antigravity-guide` | Pull request 2: `antigravity-reviewer-exam` |
|---|---|---|
| Files allowed to change | `docs/agents/antigravity.md`, `docs/agents/history.md`, `docs/engineering/startup-budgets.md` | `evals/repo-reviewer/antigravity.py` (new), `evals/repo-reviewer/test_antigravity.py` (new), `evals/repo-reviewer/README.md` |
| Size (estimate, 2026-12-29, from the texts below) | 3 files, 30 lines | 3 files, 550 lines |
| Merged by | Hari (`/docs/`) | The session, under docs/agents/merge-procedure.md; `/evals/` matches no pattern of docs/agents/factory-implementation.md "Ruleset" |

Must not change: `AGENTS.md`, `CLAUDE.md`, `.agents/`, `.claude/`, `.codex/`, `scripts/`, `evals/repo-reviewer/exam.py`, both case archives. The Claude Code and Codex procedures stay as they are. A model for lookups stays with issue 823.

## External contracts

### C1. Model table (pull request 1)

A new section `## Model bindings` in `docs/agents/antigravity.md`, directly after `## Identity`:

```markdown
## Model bindings

| Role | Model | Basis |
|---|---|---|
| Planning | `Gemini Neon (High)` | Hari's choice, not tested |
| Plan check | `Gemini Neon (High)` | Hari's choice, not tested on Gemini |
| Cold review | `Gemini Neon (High)` | The high effort that the `implement-plan` skill asks for |
| Implementation | `Gemini Neon (Medium)` | Hari's choice, not tested |

Hari starts planning and implementing sessions on the model of their row. A session that starts a plan check or a cold review passes the row's name as `Model`, never `inherit`, which takes the calling session's effort. The pull request's "Models" line, or the plan check comment, records the model requested and, where the tool shows it, the model that ran. When the requested model is not available, the session records that, starts no substitute, and hands off under AGENTS.md GOVERNANCE "Handoffs". The per-call `Model` value is observed tool behaviour, not documented ([history.md](history.md)).
```

The Planning and Implementation rows take the values Hari gives to open question 2. The values above are the recommendation.

### C2. Changed sentences (pull request 1)

1. "Before opening a pull request", item 1, third bullet: the words ``with `Model: "inherit"` `` become `with the cold-review model of "Model bindings" as "Model"`. In the quoted tool metadata, the clause about `Model: "inherit"` is deleted. After "is not verified" add: `The documentation does not state that research is read-only (https://antigravity.google/docs/subagents, read 2026-12-29).`
2. "Plan check": `` Pass `Model: "Gemini Neon (High)"`, not `inherit`, which takes the calling session's effort. `` becomes `Pass the plan-check model of "Model bindings".`
3. "Plan check", last sentence, becomes: `The documentation says that each subagent runs "with a clean context window instead of inheriting the parent's conversation history" (https://antigravity.google/docs/subagents, read 2026-12-29). Read-only is still by instruction only, so a plan checked by an Antigravity subagent follows the same rule as Codex under [docs/agents/factory.md](factory.md) "Item lifecycle" step 3 and requires Hari's "## Approval".` (with `## Approval` in backticks, as today)
4. "Hooks" becomes: `` The hooks in `.claude/settings.json` do not run in Antigravity sessions. Before posting any GitHub issue or pull request comment, an Antigravity session checks AGENTS.md hard safety rule 10, which no hook checks in any tool, and GOVERNANCE "Handoffs". ``

`docs/agents/history.md` gains one line under the existing Antigravity plan check entry: what changed, the decision or answer behind each row, and the two documentation pages read.

### C3. `antigravity.py` (pull request 2)

Python 3.12, standard library. It imports `exam.py` from its folder and `seal.py` and `records.py` from `scripts/review-trial/`.

- `antigravity.py run <run>/one --group mistake|clean [--limit N]` reviews the folders that `exam.py prepare` made. The model is the `model` of the `new` entry in `versions.json`: `gemini-4-neon-high` or `gemini-4-neon-medium`. `--limit N` takes the N lowest numbers of the group.
- `antigravity.py score <run> ...` prints the result over any number of run folders.

Command for one review, run by `seal.run` in the numbered folder, with the settings of the `writer` role in `scripts/review-trial/example-settings.json` (hosts, `Library/Keychains`, `local_network`):

```text
agy --no-server --model <model> --new-project --output-format stream-json --print-timeout 25m -p <prompt>
```

Prompt, the same for both efforts:

```text
Your review task is in "<folder>/00-task.txt". Read that file first and follow it, with two changes. You have no shell: use your file-reading tool for everything. Write no file: give the full report as your final answer, ending with the line that starts with "Findings:".
```

Files written: `report.md` in the numbered folder, `<number>.jsonl` (the raw stream) in `<run>/one/streams/`, and `<run>/one/valid.json` in the shape that `exam.py packets` reads: per number `valid`, `by_hand` (always false), `runs`, `reasons`, `minutes`, `new_input`, `reread`, `written`.

Reasons that make a review invalid, literal text:

| Reason | When |
|---|---|
| `exit <code>` | `agy` ended with a code other than 0; 124 is the time limit |
| `unreadable record` | `records.read_record` raises |
| `outside: <tool and path>` | the record's `outside` list is not empty |
| `model <names>, wanted <model>` | the models in the record are not exactly the wanted one |
| `not opened: <files>` | a listed `NN.txt` is named by no tool step |
| `no complete report` | the answer has no line starting `Findings: ` |
| `not run` | the number is in the stage and was not started |

## Requirements

1. WHEN `run` starts, THEN it runs `seal.self_test` once before any review. If that raises, it exits with status 1 and starts no review.
2. WHEN a review ends with no reason, THEN its report is stored and `valid` is true.
3. WHEN a review has a reason, THEN it is repeated once. If it is invalid again, `valid` stays false with the last reasons, and the run goes on.
4. WHEN `run` is started again, THEN it skips each valid number and each number with 2 runs, and keeps all others' entries.
5. WHEN the model or stage folder is missing, or the model is neither of the two of C3, THEN it exits with status 1 and one line that names what is wrong, before any review.
6. WHEN `score` runs, THEN for each case it takes the share of that setting's valid reviews that caught it; the drop is High's share minus Medium's. It prints the mean drop, the 95% interval over pull requests, the number of cases, the rounds per setting, the same for P0 or P1, mean tokens per review, and one line `Result: <row>` from "How the result is decided".
7. WHEN a case has no valid review in either setting, THEN `score` leaves it out and names it.
8. WHEN a run folder is not locked, or the skill hash or case set of two folders of the same set differs, THEN `score` exits with status 1 and prints no result.

## The evaluation

It starts after pull request 2 merges and Hari approves this plan. The implementing session runs it on Hari's Mac.

**Cases.** The 49 past mistakes and the 20 .NET mistakes: 69 distinct cases from 39 pull requests. Each is reviewed 3 times at each effort: 414 reviews.

**(a) The bar.** A case passes when the report raises the known mistake at any severity, graded by the two graders of `evals/repo-reviewer/README.md` step 5, who are told nothing about efforts. Medium is judged against High's own catch rate: it may catch at most 10 in 100 fewer. This is the bar of the [Claude comparison](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1056#issuecomment-8155655546).

**(b) How the result is decided.** The first row that fits applies:

| Row | Condition | Meaning |
|---|---|---|
| `incomplete` | fewer than 3 rounds at either effort, or fewer than 49 cases with a valid review at both | No claim. High stays |
| `medium misses more` | the interval's lower end is above 0 | High stays |
| `close enough` | the interval's upper end is below 0.10 | Hari may choose Medium |
| `no answer` | anything else | High stays |

The interval is the cluster-robust one with Student's t at pull requests minus 1, at 95% confidence, as the [Claude plan](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1056#issuecomment-8152561922) defines it, with its formula source (Cameron and Miller, 2015).

**(c) Number of cases.** Assumed outcome: Medium is truly as good as High. Target: an 80% chance of `close enough`. Simulated on 2026-12-29 with catch chances fitted to two Claude rounds per case; that Gemini behaves alike is an assumption. The chance comes from a probit curve in the square root of the count, which misses the simulated points by at most 1.2 points.

| Rounds at each effort | Cases needed | Chance there | One case fewer | Chance at 69 |
|---|---|---|---|---|
| 2 | 71 | 80.2% | 79.7% | 79.1% |
| **3** | **49** | **80.4%** | **79.6%** | **91.5%** |

Two rounds need more cases than exist, so the plan uses three. If Medium truly misses 10 in 100 more, it still passes about 3% of the time; at 5 in 100 more, 35%. Repeats are not counted as cases.

**(d) Cost (estimate, 2026-12-29).** 414 reviews at the token use of the Claude reviewer (76,625 new input, 163,180 re-read, 11,275 written) are about 104 million tokens on the Antigravity plan. What share of its weekly limit that is, is not known: no record that ties tokens to that limit was found. Step 2 measures it. Grading needs 48 graders on the Claude plan: 4 packets for each round at each effort, read twice. That is at most 8 points of its week until 2027-01-03 and 16 after it, scaled from 18 graders and 147 reviews that together moved the meter 3 points while use counted at half. Those reviews were most of the work, so real use should be well below.

**(e)** The evaluation is not run if that count is unaffordable.

**Steps.**

1. Make 12 run folders with neutral names (`r01` to `r12`): each effort, each case set, three rounds, with `exam.py prepare --model <model> --effort <high|medium>`. Read `agy usage`.
2. Review the 10 lowest-numbered mistakes of the first set at each effort. **Stop and keep High** when either holds: Medium saves less than 10% of weighted tokens (weights 4 for input, 0.2 for cached input, 20 for output, as in the Claude comparison); or the rise of the weekly meter, scaled to 414 reviews, would pass the cap below. Also stop when 3 or more of the 20 are invalid.
3. Finish round 1 at both efforts, then rounds 2 and 3. Read `agy usage` after each folder. When the five-hour limit has less than 10% left, wait for its reset.
4. `exam.py packets --gaps`, grade and `exam.py lock` for each folder, then `antigravity.py score`.
5. Only on `close enough`: in a new run folder for each effort, review the 20 clean changes once with `--group clean` (40 reviews) and settle the serious findings by the exam's rules. They are reported and decide nothing.
6. Post the result here: the row, the cases lost and gained, both intervals, tokens, meter readings, invalid reviews and every departure from this plan.

**Caps.** 30 points of the weekly Gemini limit, 10 points of the Claude week, and 20 repeats of invalid reviews. The first two are proposals for Hari. Exhaustion action for each: `record the gap and continue` to the report with no further reviews. Only complete rounds count.

### Why planning and implementation are not tested

| Role | Cases needed | Cases there are |
|---|---|---|
| Implementation | 287 to 336 builds at each setting for the same 10-in-100 bar, and 72 to 84 even for a bar of 20 in 100. Pass means no serious mistake at the first review; the two verifiers put today's builder at 69% to 76% | 58 graded pull requests ([record](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1056#issuecomment-8190818147)) |
| Planning | Not computable: there is no accepted way to grade one plan pass or fail. Two attempts at a single score failed their agreed check, and by two of three judges 0 of 23 plans had no mistake, so a pass rate would not separate two settings | 23 graded plans ([record](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1056#issuecomment-8187156297)) |

The implementation counts use n = (1.96 + 0.84)^2 x 2p(1 - p) / d^2 for two independent groups. Building the same plans at each setting could lower them; by how much is not measured. Each case is also a full build plus its reviews, at three settings.

So this plan proposes no run for either role (docs/agents/factory-edge-cases.md "Model evaluation sample size").

## Invariants and safety rules

- No tested session writes to GitHub or sees this repository, the answers or the web: `seal.run` closes them.
- The run never reaches Azure and dispatches no workflow.
- An expected answer, a grade or a stored score of the Claude reviewer is never changed.
- The evaluation adopts nothing. Hari decides a changed row.
- Fixture rule: when an existing test's fixture is rejected by a new check, the implementer either changes the fixture so that it passes, keeping every assertion and the boundary it exercises, or, where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what this plan's checks produce. No case is removed and no assertion loosened. The implementation notes list each such change.

## Test map

Pull request 2, in `test_antigravity.py`, with a scripted stand-in for `agy` and the seal replaced, except in T1. Each names a wrong implementation it must reject.

| Test | Input | Expected | Rejects |
|---|---|---|---|
| T1 (R1) | `self_test` raises `SealError` | status 1, 0 reviews started | a run that only warns |
| T2 (R2) | a stream with the wanted model, all files opened, `Findings: none` | `valid` true, `reasons` `[]`, `runs` 1 | a check that never passes |
| T3 (R3) | one stream for each reason of C3 except `not run`, twice | that literal reason alone, `runs` 2, `valid` false, the next number still reviewed | a check that misses one reason |
| T4 (R3) | invalid, then valid | `valid` true, `runs` 2 | a run that keeps the first result |
| T5 (R4) | second start after 1 valid, 1 twice invalid, 1 not run | exactly 1 review started | a restart that repeats everything |
| T6 (R5) | model `gemini-4-neon-low`; a missing stage | status 1, 0 reviews | a run that takes any model |
| T7 (R6) | 30 cases, one per pull request; drops: ten of 2/3, twenty of 0 | drop 0.2222, interval 0.1029 to 0.3416, `medium misses more` | High and Medium swapped |
| T8 (R6) | the same drops, two neighbouring cases per pull request | interval 0.0421 to 0.4024 | an interval that ignores pull requests |
| T9 (R6) | three of 1/3, three of -1/3, twenty-four of 0, one per pull request | drop 0, interval -0.0566 to 0.0566, `close enough` | a rule that needs a drop below 0 |
| T10 (R6) | six of 1/3, three of -1/3, twenty-one of 0, one per pull request | drop 0.0333, interval -0.0348 to 0.1015, `no answer` | a rule that reads the drop, not the interval |
| T11 (R6) | T9 with 2 rounds; T9's 30 cases with 3 rounds | `incomplete` both times | a missing count rule |
| T12 (R7, R8) | a case with no valid review at Medium; an unlocked folder; two skill hashes | the case is named and left out; status 1; status 1 | a gap counted as missed |

T7 to T10 call the interval and row functions with the 49-case minimum passed as a parameter set to 1; T11 uses the real minimum.

Pull request 1 has no code. Its checks are the acceptance commands.

## Deployment assumptions

None of these is shown by a test in this plan. No past Antigravity stream was found on this Mac in a search limited to 25 seconds. Open question 1 asks Hari to accept them; step 2 of the evaluation finds each one within 20 reviews, before the main spend.

- A1. The `init` event of `agy` 1.6.5 names the model by the ID passed to `--model`. If it shows the display name, every review is invalid, and the run stops at step 2.
- A2. `agy` 1.6.5 runs inside the macOS seal and can read files there. `scripts/review-trial/README.md` saw this on 2026-12-27, for the version of that day.
- A3. A tool step names the file it opened. That it showed the whole file is not checked, at either effort.

Live fact read on 2026-12-29: `agy usage` printed 97% of the weekly Gemini limit left, and `agy models` lists both model IDs.

## Plan-check questions

- **(a)** Reviews: 414, plus 40 clean and 20 repeats. Graders: 48, and 2 checkers for the clean changes. The three caps above carry their exhaustion action.
- **(b)** Narrower than decision 1: planning and implementation are not tested, and the guard is not rebuilt. Both wait for Hari below. High for cold review before the test follows the skill's rule, which is in force; open question 4.
- **(c)** A1 to A3 above.
- **(d)** Pull request 1: `scripts/startup-bytes.py` accepts it once the budgets are updated; `npm run check:docs`. Pull request 2: `exam.py packets` reads `valid` per number and `counts` from the clean reports, and `lock` reads only the packets' labels, so neither needs a Claude transcript; no required check runs `evals/`.
- **(e)** The review checks read the wanted model from `versions.json` and the file list from the prepared folder, both written before the review. The score's bar and minimum are constants in the script; pull requests come from `answers.json`.
- **(f)** None. Every rule removed from `docs/agents/antigravity.md` is restated in that file; the removed pointer to issue 726 is not a rule.

## Acceptance commands

| Command | Evidence |
|---|---|
| `npm run check:docs` | no new warning in a changed file |
| `python3 -I scripts/startup-bytes.py check --rev HEAD` | `PASS 15 cells`; only the `antigravity` budgets of planning, implementation and control session change |
| `git grep -n 'Model: "inherit"' -- docs/agents/antigravity.md` | no output (pull request 1) |
| `python3 evals/repo-reviewer/test_antigravity.py` | all pass (pull request 2) |
| `python3 evals/repo-reviewer/test_exam.py` | all pass, file unchanged (pull request 2) |

## Deferred work

| Item | Why later | Who, and when | Done when |
|---|---|---|---|
| The evaluation | It needs pull request 2 on `main` | The session that merges pull request 2, or the next one on this issue | The result is posted here. It blocks only a change of the cold-review row |
| Changing the cold-review row to Medium | Only on `close enough` and Hari's decision | A new plan on this issue | The row and `history.md` are merged by Hari |

## Sources

- https://antigravity.google/docs/subagents, https://antigravity.google/docs/models, https://antigravity.google/docs/hooks, https://antigravity.google/docs/sandbox and https://antigravity.google/docs/cli/commands/effort, read 2026-12-29 with the web-fetch agent.
- `evals/repo-reviewer/README.md`, `eval-design.md` and `exam.py`; `scripts/review-trial/README.md`, `seal.py`, `records.py`, at the base commit.
- Issue comments linked above, and [8159051599](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1056#issuecomment-8159051599) and [8181590664](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1052#issuecomment-8181590664) for the .NET cases.

<details><summary>Simulation behind the case counts</summary>

```python
"""Case count for Neon High against Neon Medium. Needs numpy. usage: count.py <first answers.json> <dotnet answers.json>
Catch chances: a Beta spread fitted to two Claude rounds per case (issue 1056, comments 8142043135, 8159051599;
issue 1052, comment 8181590664). That Gemini behaves alike is an assumption."""
import json, sys, math
import numpy as np
from statistics import NormalDist
BAR = .10
rng = np.random.default_rng(964)
ONCE = {20,28,40,47,66,78,65} | {103,111,112,116,117}
NEVER = {26,37,39,43,44,45,68} | {101,104,105,106,107}
rows = [(a["finding"], a["pr"]) for f in sys.argv[1:] for a in json.load(open(f)).values() if a["group"] == "mistake"]
k = np.array([1 if f in ONCE else 0 if f in NEVER else 2 for f,_ in rows])
_, pr = np.unique([p for _,p in rows], return_inverse=True)
rate = k.mean()/2; luck = (k==1).mean()/2
size = rate*(1-rate)/(rate*(1-rate)-luck)-1; A,B = rate*size,(1-rate)*size
def t975(df):
    z=1.959964
    return z+(z**3+z)/(4*df)+(5*z**5+16*z**3+3*z)/(96*df**2)+(3*z**7+19*z**5+17*z**3-15*z)/(384*df**3)
def interval(d, g):
    m,n=g.max()+1,d.shape[1]; M=np.zeros((m,n)); M[g,np.arange(n)]=1
    x=d.mean(1); se=np.sqrt(m/(m-1)*((d@M.T-M.sum(1)*x[:,None])**2).sum(1))/n
    return x-t975(m-1)*se, x+t975(m-1)*se
def chance(g, rounds, trials, drop=0.):
    n=len(g); p=rng.beta(A,B,(trials,n))
    h=rng.binomial(rounds,p)/rounds; m=rng.binomial(rounds,p*(1-drop/rate))/rounds
    lo,hi=interval(h-m,g); return (hi<BAR).mean(), (lo>0).mean()
if __name__=="__main__":
    print(len(k),"cases",pr.max()+1,"pull requests; caught both/once/never",[(k==v).sum() for v in (2,1,0)],"rate %.3f"%rate)
    for r in (1,2,3,4):
        for d in (0,.05,.10,.20):
            a,b=chance(pr,r,40000,d); print(f"rounds {r} true drop {d:.0%}: close enough {a:.1%}, medium worse {b:.1%}, neither {1-a-b:.1%}")
    N=NormalDist()
    for r in (1,2,3,4):
        xs,ys=[],[]
        for n in range(28,161,12):
            hit=[]
            for _ in range(600):
                g=[];c=0
                while len(g)<n:
                    own=(pr==rng.integers(pr.max()+1)).sum(); g+=[c]*own; c+=1
                hit.append(chance(np.array(g[:n]),r,50)[0])
            xs.append(n);ys.append(np.mean(hit))
        fit=np.polyfit(np.sqrt(xs),[N.inv_cdf(y) for y in ys],1); f=lambda n:N.cdf(float(np.polyval(fit,n**.5)))
        need=next((n for n in range(10,900) if f(n)>=.8),None)
        print(f"rounds {r}: need {need} ({f(need):.1%}; one fewer {f(need-1):.1%}); at 69 {f(69):.1%}; fit miss {max(abs(f(x)-y) for x,y in zip(xs,ys)):.1%}")
    z=N.inv_cdf(.975)+N.inv_cdf(.8); 
    for p in (.69,.76):
        for d in (.10,.20):
            print("builder p",p,"margin",d,"cases per setting",z*z*2*p*(1-p)/d**2)
```

</details>

## Reading list

```reading-list
base 93b8c55b5cd6c112825aefeb7e91d738193b9215
change docs/agents/antigravity.md
change docs/agents/history.md
change docs/engineering/startup-budgets.md
change evals/repo-reviewer/antigravity.py
change evals/repo-reviewer/test_antigravity.py
change evals/repo-reviewer/README.md
section docs/agents/antigravity.md heading Before opening a pull request
section docs/agents/antigravity.md heading Plan check
section docs/agents/antigravity.md heading Hooks
section docs/agents/history.md lines 45-51
section docs/agents/factory-edge-cases.md heading Model evaluation sample size
section docs/agents/factory-implementation.md heading Ruleset
section .agents/skills/implement-plan/SKILL.md heading Steps
section evals/repo-reviewer/README.md heading Run it
section evals/repo-reviewer/exam.py symbol prepare
section evals/repo-reviewer/exam.py symbol packets
section evals/repo-reviewer/exam.py symbol lock
section evals/repo-reviewer/eval-design.md lines 1-60
section scripts/review-trial/seal.py symbol run
section scripts/review-trial/seal.py symbol self_test
section scripts/review-trial/records.py symbol agy
section scripts/review-trial/README.md heading The seal
section scripts/review-trial/example-settings.json lines 30-41
section scripts/startup-bytes.py lines 1-40
section AGENTS.md heading Merge rule
section docs/agents/factory.md heading Item lifecycle
section docs/agents/merge-procedure.md heading Merge rule
section evals/repo-reviewer/test_exam.py lines 1-40
section CLAUDE.md heading Model bindings
section .claude/settings.json lines 1-20
```

## Open questions for Hari

1. **May the cold-review test run?** 414 reviews on the Antigravity plan, with the bar of 10 in 100, caps of 30 points of the Gemini week and 10 of the Claude week, and assumptions A1 to A3 accepted. Recommended: yes. The first 20 reviews show the real cost and can stop it.
2. **Which models for planning and implementation, without a test?** Recommended: `Gemini Neon (High)` for planning, the level Hari chose for the plan check, and `Gemini Neon (Medium)` for implementation, which most earlier Antigravity pull requests used. The alternative is a small pilot, which would show large problems only and could not show that two settings are equally good.
3. **Is the comment guard dropped for Antigravity too?** Recommended: yes, since it was removed for the other tools.
4. **Does cold review go to High now, before the test?** Recommended: yes. The skill already asks for high effort. Decision 1 said to decide after the test, so this needs Hari's word.

## Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope.
