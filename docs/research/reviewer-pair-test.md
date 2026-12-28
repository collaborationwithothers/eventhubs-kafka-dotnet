# A repeatable test for which reviewers should check a change

A factory can pay for one extra review of each change. This test finds out how one repository should spend it: on the same reviewer again, or on a specialist that looks at one kind of problem.
Part 1 is the method, which any repository can use. Part 2 holds the settings for this repository, the first trial.
The first 8 of 24 planned changes were run on 2026-12-27: the pair leads, but not by enough to recommend the specialist ("First step: result" below). The reusable scripts are in [scripts/review-trial](../../scripts/review-trial/README.md), and nothing here changes a reviewer, skill or rule.

## Part 1: the method, for any repository

### What a repository supplies

| Setting | Meaning | If the repository has none |
|---|---|---|
| Current reviewer | The agent, model and rules used today | The test cannot run. Start as "A new repository" below describes |
| Candidate specialist | The current reviewer plus one paragraph that narrows its scope | Choose one as described in the next section |
| Past changes | Merged changes, each with a commit from before any review fix | Collect them as work goes on. Leave out a change with no such commit |
| What each change was meant to do | A plan, an issue or a description | Leave that change out |
| Kinds of change | Groups to draw from in proportion to their share of the past changes, such as product code and scripts | Use one group |
| What "serious" means | The repository's own severity rules | Use: gives a wrong result, loses data, opens access, or lets such a fault go unnoticed |
| How to prove a defect | The commands that build, test or plan a copy | Skip to the source and judge steps |
| Judges | Two models from a different vendor than the reviewer | Every finding that running or a trusted source cannot settle, and every severity, goes to the owner |
| Spending cap | The most the reviews may use | The test does not start without one |

### Choosing the specialist

1. List the serious problems that the current reviewer missed and something later caught: another reviewer, a failed run or a fix.
2. Group them by kind, such as missing tests, open access, wrong documents or slow queries.
3. The largest kind names the candidate specialist. The owner breaks a tie.
4. Every change inspected in this step is left out of the test, not only those where something was missed. Otherwise the test would confirm the pattern that suggested it.

One test covers one candidate. A second candidate needs new changes and its own test.

### The runs

Each change is reviewed three times: twice by the current reviewer (O1 and O2) and once by the specialist (S). All the setups come from those three runs.

| Setup | Runs used | Why it is there |
|---|---|---|
| One review | O1, O2 (averaged) | What is done today |
| Two reviews | O1 and O2 together | The fair rival: two runs, like the pair |
| The pair | O1 with S, and O2 with S (averaged) | The idea under test |

- **Draw:** changes are drawn at random from each kind with a recorded seed, along with a reserve list.
- **Sealed copy:** each review gets its own copy of the change, with the specification and the rules. The operating system blocks the repository, the trial's private files and the rest of the owner's folders, except the parts of a tool's own setup that the settings open. The prompt is not what protects them. The copy has no later commits or review comments, a sealed review has no network beyond its tool's own hosts, and no review builds or runs tests. Where a tool can run only as an app's subagent, it is told to run its shell commands through a lock, and this and its file reads are checked afterwards. The report says how many reviews ran that way. Neither way is made to hold hostile text or code, so a trial is only for changes whose authors the owner trusts.
- **Rules:** the reviewer's instructions and the rules it applies are today's, frozen for the whole test, because the question is about today's reviewer. They must not mention a drawn change. The code and design records are those of the change's own commit.
- **Leaks:** after each run, a script also checks the run's record. A review that read anything outside its copy does not count and is repeated once. If it happens again, that change is dropped for every setup and the next reserve of the same kind replaces it, before anyone reads its findings. When a kind has no reserve left, the test goes on with fewer changes and says so.
- **Cap:** if the spending cap is reached before the last change, the result is "not shown".

### Settling the findings

1. A model that did not write the reviews rewrites every finding, at any severity, without its run's name or severity. Duplicates are merged and the list is shuffled. A script checks that no reported finding is lost or counted twice.
   - Two findings are the same when they name the same place and the same fault. A vague mention does not count.
   - One untested requirement is one defect, however many cases are missing. Otherwise a reviewer could score more by splitting one gap into five.
   - A finding that bundles several faults stays one defect. It is split only where a finding of another report covers just one of its parts. Without this rule, whoever splits findings can change the score.
   - Every merge is logged, and the owner sees a random sample.
2. Each is settled by the first of these that works:
   - prove it by running something;
   - check a trusted source;
   - two independent judges agree, with evidence;
   - ask the owner in plain words.
3. For a missing test, "prove it" means breaking the code the test should protect and seeing that every relevant test still passes. It is done on the reviewed commit. The break must change behaviour that the specification or the rules require, so that harmless or unreachable code does not count.
4. The judges, not the reviewer, decide whether a confirmed defect is serious. If they disagree, the owner decides.
5. A setup gets credit if any of its runs raised the defect, at any severity.
6. The judges also say whether the change caused the defect or it was there before. Only defects of the change count in the decision. The report shows the same score with the older ones included.

Every confirmed serious defect counts the same, whatever its kind. A proven missing test counts as much as wrong code, because agents change code constantly and a factory depends on tests to notice what they break.

### Decision rule

For each change, take the confirmed serious defects found by the pair, minus those found by two reviews. Apply an exact two-sided sign-flip test at the 5% level over the changes. In plain words: if the two setups were equally good, each change would be as likely to favour either one. The test asks how often chance alone would give a lead this large.

| Result | What it means |
|---|---|
| The pair leads and the test passes | Recommend the specialist |
| Two reviews lead and the test passes | Do not add the specialist. Report what a second review would add. This is rare, because the early stop usually comes first |
| Anything else | Not shown. Keep one reviewer |

- **Early stop:** after the first third of the changes, stop with "not shown" if the pair does not lead in total. That means there is no reason to add the specialist. There is no early stop for success, because looking early for a win makes a false win more likely.
- **The result is a recommendation.** The repository's owner decides whether to add a reviewer.

### How many changes

- The test can never pass with fewer than 6 changes on which the two setups differ. Ties do not count. Even if all 5 of 5 favoured the pair, chance alone would do that about 6 times in 100, counting both directions.
- Above that, simulate the rule with the lead and the variation seen in the repository's earlier runs. Plan for half the lead, because a lead spotted in hindsight usually shrinks. Aim for at least an 80% chance of finding it.
- A repository with no earlier runs uses Part 2's count of 24 as a starting guess and simulates again after the early-stop point. The new simulation uses the variation seen so far and the planned lead, not the lead seen so far. If the chance of finding that lead is below 50%, the test stops as too weak. It may not add changes, because adding them after seeing results makes a false win more likely.

### Where it does not fit yet

- **A very small repository** may never have enough changes for both choosing a specialist and testing it. It keeps the default setup.
- **A Terraform repository** often has no tests to run offline. Its defects are then settled from provider documents and by the judges, and a missing-test specialist makes no sense there.
- **A web app** may need a browser or a database to prove a defect. That must run in a separate copy after the reviews, never in the reviewer's copy.

### A new repository

A new repository has no past changes, so it cannot run this test yet.

1. It starts with one general reviewer, the setup used today.
2. It records from day one what each review found, on which commit, and what was found later.
3. It runs the test once it has enough changes.

A result from another repository may suggest which specialist to try first. It does not count as proof.

### What every run of the test reports

- The result, the lead per change with a 95% range, and the number of valid changes.
- Defects by kind for each setup, so a win on one kind cannot hide a loss on another.
- Results by kind of change, so a win on scripts cannot hide a loss on product code.
- The same comparison counting only which setup led on each change, not by how much. If this disagrees with the main result, a few changes decided it.
- What each setup adds to one review, and the cost of each extra defect.
- Rejected findings, tokens and time for each setup. The first 8 changes were scored before the scripts reported these.
- The largest context of each run, and whether it was summarised partway. In the last experiment that happened to 4 of 6 ordinary reviews and to none of the specialists.
- How many defects found only by the specialist were caught later anyway, where that can be seen. For missing tests it usually cannot.

### When to repeat it

Proposed: when the reviewer's model or instructions change in a way that could alter what it finds, or when the kinds of problem being missed change.

### What was built

The scripts need only Python and git, and the folder can be copied to another repository as it is. Its [README](../../scripts/review-trial/README.md) gives the commands, the settings and the limits.

| Part | Who does it |
|---|---|
| List the usable changes, with their commit and specification | The repository's owner or an agent, in `candidates.json` |
| Draw the changes and record the settings before the first review | Script |
| Make sealed copies, start the reviews, check for leaks, keep to the cap | Script |
| Merge and shuffle the findings | Model, checked by script |
| Propose a proof for each finding | Model. The script runs it |
| Judge each finding | Two models. The owner settles a disagreement that could move the score |
| Score, apply the rule and write the report | Script |

Everything specific to a repository is in its `settings.json`. The built-in seal works on macOS only. Another system must name its own wrapper command, and none has been tried.

## Part 2: settings for this repository, the first trial

### Why test this here

In the last experiment, one review plus a test specialist found 17 to 20 of 23 known defects, and two ordinary reviews found 11 to 13 ([issue 1052](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1052)). That is hindsight. The pair was picked after the results were in, and seven of the 23 defects were on the list because specialists found them.

**Almost all of the pair's lead comes from those seven.** On the 16 defects listed beforehand, the test specialist added 0.17 defects per change to one ordinary review, and a second ordinary review added 0.67. The pair was behind by 0.5. Those 16 lean the other way, because 13 of them came from earlier ordinary reviews. So the last experiment cannot say which setup is better.

### Settings

| Setting | Value |
|---|---|
| Current reviewer | `repo-reviewer`, unchanged: `claude-opus-5-6`, high effort, `repo-review` skill |
| Candidate specialist | The same, told to concentrate on whether the tests are correct, prove what they claim, and cover the change as the plan and rules require. It is told that an ordinary review covers the whole change. The exact text is written before approval |
| Specification | The approved plan, or the issue text where there is no plan |
| "Serious" | P0 or P1 under AGENTS.md "Code Review Rules" |
| Judges | Two Gemini models |
| Early stop | After 8 changes |
| Spending cap | $300 at list prices for the reviews, repeats included (proposed) |

### Changes

- **Pool:** 33 merged pull requests that added at least 50 lines of code outside tests and whose first full review saw a commit that still exists. Counted on 2026-12-27 from all 611 merged pull requests other than the four already used (991, 1012, 1038 and 1044).
- **Version:** the commit that the first full review saw, before any of its fixes. It comes from the machine-readable review record in 17 cases and from the pull request's own text in 16. Those 16 lines were read by hand.
- **Left out on purpose:** changes whose first review was of uncommitted work, because their first commit may already hold its fixes. Those fixes remove what the ordinary reviewer finds and leave what it misses, which would favour the specialist. Pull requests that only publish results are left out too.
- **Draw:** 11 of the 33 touch the .NET product code and 22 do not. 24 are drawn in that proportion, 8 and 16. Seed 20261227.
- **Not covered:** every change in the pool also changed a test file, so the test says nothing about code changes with no tests at all.

| Kind | Drawn, in running order | Reserve |
|---|---|---|
| .NET product code | 864, 370, 1040, 815, 622, 1027, 1006, 1046 | 931, 1047, 411 |
| Other code | 985, 865, 300, 877, 998, 1014, 272, 502, 1030, 1019, 788, 796, 1008, 868, 757, 635 | 1026, 1036, 891, 867, 850, 1039 |

The first 8 are the first 3 of the first row and the first 5 of the second.

### How this trial differs from the method

- **Leaks are caught, not blocked.** Only shell commands run in an operating-system sandbox, with no network and nothing readable outside the sealed copy. Direct file reads are limited by the prompt and checked by script after each run. A run that opened anything outside its copy does not count.
- **Only the first 8 changes ran, with simple scripts made for them.** The reusable scripts came afterwards.

### First step: result (2026-12-27)

Source of the figures in this section: [the result](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1052#issuecomment-8121655441) and [the design and inputs recorded before the first review](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1052#issuecomment-8120502322).

One ordinary review plus the test specialist found more confirmed serious defects than two ordinary reviews: a total lead of 8.5 over 8 changes. **That is not enough to recommend the specialist.** The exact test gives p = 0.125 (a lead this large would arise by chance about 1 time in 8), and the rule needs 0.05. The early stop did not apply, because the pair leads.

| Kind of serious defect | Total | Two ordinary | Ordinary 1 + specialist | Ordinary 2 + specialist |
|---|---|---|---|---|
| Missing or weak test | 24 | 14 | 24 | 23 |
| Wrong code | 4 | 4 | 3 | 4 |
| Document or comment | 6 | 6 | 5 | 6 |
| **All** | **34** | **24** | **32** | **33** |

- **The whole lead is missing tests.** Without them the pair is behind by 1.
- **It is mostly in the .NET changes:** +7 over three of them, +1.5 over the other five. The rule that a behaviour change needs a test is in the .NET standard, so the judges rated the same gap serious in .NET and minor in Python.
- **The specialist alone found none of the 4 wrong-code defects.** It can only add to an ordinary review, not replace one.

What this showed was missing from the method, now in Part 1:

1. **What happens to defects older than the change.** The method did not say. The scoring script, written after the reviews and before any verdict, leaves them out. Counting the 5 that both judges called serious gives a lead of 13.5 and p = 0.0625.
2. **How a bundled finding is split.** The agent split four extra defects out of bundled findings. Unsplit, the lead is 6.5 and p stays 0.125.
3. **Who writes the neutral list.** Here one agent merged the findings, wrote the claims and knew who raised them.

### Second step: the reusable scripts (2026-12-27)

- **The scripts give the published score again** from the first step's 84 defects: lead 8.5, p = 0.125. They would not repeat it exactly in a new trial, because the splitting rule above now refuses the splits that raised the lead from 6.5.
- **They were also tried on a second, made-up repository.** The pull request that adds the scripts records those practice trials and the independent reviews. A practice trial shows that the parts work together, and nothing about which reviewers are better.
- **Known gaps:** the text check of a sealed run's shell commands misses unusual spellings of an opened path and can raise a rare false alarm. Replacing a dropped change, stopping at the cap and settling a disagreement ran in automated tests only.
- **The other 16 changes have not run.**

### Why 24 changes

Simulated estimate, 2026-12-27, 2,000 trials per figure, early stop included. In the last experiment the test specialist added 3.67 defects per change to one ordinary review, and a second ordinary review added 0.67. So the lead was 3.0, from only two changes and almost all from the seven defects described above. 24 is therefore a practical starting count, not one that earlier evidence proves is enough. "Moderate" and "large" are two guesses at how much the results vary between changes.

| Changes | Lead as seen (3.0), moderate | Half (1.5), moderate | A third (1.0), moderate | Lead as seen, large | Half, large |
|---|---|---|---|---|---|
| 12 | 77% | 41% | 21% | 49% | 23% |
| 16 | 92% | 60% | 34% | 69% | 35% |
| 20 | 97% | 72% | 43% | 81% | 45% |
| **24** | **99%** | **80%** | **54%** | **88%** | **54%** |
| 28 | 99% | 85% | 60% | 92% | 64% |

- We plan for half the lead, because a lead spotted in hindsight usually shrinks.
- With no real difference, the rule wrongly favoured the pair in about 1% to 2% of the simulated trials.
- The simulation counts all known defects, not only serious ones. If serious ones are rarer than that, the test is weaker than the table says.

### Cost

Estimate of 2026-12-27, from the mean token use of the last experiment's six ordinary and two test-specialist runs, at [list prices](https://platform.claude.com/docs/en/models/opus-5-6/overview): $5 per million tokens for cache writes, $0.20 for cache reads and $20 for output.

| Item | Estimate |
|---|---|
| One ordinary review | $3.14 |
| One test-specialist review | $2.36 |
| Three reviews of one change | $8.65 |
| First 8 changes | $69 |
| All 24 changes, 72 reviews | $208 |
| Proposed cap on reviews, repeats included | $300 |

- **The first 8 changes cost less than estimated:** $46.22 at list prices for their 24 reviews (same result), not $69.
- The estimate comes from two large changes, so smaller ones may cost less. They may also hold fewer defects, which makes a lead harder to find.
- **Settling the findings is not in these figures.** It is likely the larger job, because every finding must be proved or judged. The first 8 changes did not measure it ([result](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1052#issuecomment-8121655441)), so nobody knows yet what the other 16 would cost to settle.
- Run as subagents, as before, the reviews use the Claude plan's allowance. The dollar figures only measure size.

## What this test cannot show

- **It answers for one repository, one reviewer model and the first review round.** The method can be reused. The answer cannot.
- **The method has been used on one real repository.** The practice project had two small changes and planted faults. Only a second real repository can show that the method carries over.
- **More reviewing may not be worth it at all.** The test compares two ways to spend an extra run. Whether to spend it is a separate choice.
- **The judges are not fully blind.** A finding of the specialist's kind hints at who raised it.
- **The changes are not fully independent.** Several belong to the same family, so the real certainty is lower than stated.

## Before a full run

1. The owner approves the method, the count and the cap.
2. A practice trial of one or two spare changes runs with the repository's own settings, to find wrong test commands and patterns.
3. The record that `freeze` writes is published before the first review, so that the order can be verified.
4. The first 8 changes here were settled under the older rules. Whether a run of the other 16 may be added to them, or all must be settled again, has to be decided before it starts.
