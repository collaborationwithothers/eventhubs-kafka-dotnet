# Build plan: a reusable trial that compares two ways to spend an extra review

This plan, written before the build, turns the method in [reviewer-pair-test.md](reviewer-pair-test.md) into scripts that any Git repository can run. Everything specific to one repository sits in one settings file. The scripts recommend; they never add a reviewer.
It changes no reviewer and no rule, and it does not run the remaining 16 changes. How the build went is in that document under "Second step".

## Where it lives

`scripts/review-trial/`, one folder with no dependency beyond Python 3.11 or later and Git. Another repository copies the folder and writes its own settings. Nothing in the folder may name this repository, its paths, its languages or its commands. A test checks that.

## Steps of a trial

The repository writes `settings.json` and `candidates.json` itself. How to find the commit that a first review saw differs too much between repositories to script.

| Command | What it does | Refuses when |
|---|---|---|
| `draw` | Draws changes in proportion to their kinds, with a seed and a reserve list per kind. The running order spreads every kind evenly, so the first third looks like the whole | A candidate is not confirmed, has no specification or has no difference; too few are left after those used to choose the specialist are skipped; a frozen rule names any drawn or reserve change; there is no spending cap; fewer than 6 changes are planned, unless the settings say `practice` |
| `freeze` | Hashes settings, prompts, scripts and draw, runs the seal self-test for every role, and prints a record to publish before the first review | It was frozen already; the writer or a judge comes from the reviewer's vendor; the two judges are the same model |
| `review` | Builds three copies of each change with neutral names, runs the reviews sealed, and checks each record for leaks. A leaked run is repeated once. After a second leak the change is dropped for every setup and the next reserve of its kind takes its place | The cap would be passed; a frozen input changed; the copied diff differs from the original |
| `next` and `import-review` | The same for reviews that run as subagents. `next` gives one identical launch prompt per copy: "follow task.md in this folder". `import-review` reads the transcript and applies the same leak check, strikes, cap and freeze check | The transcript is missing or belongs to another copy |
| `write` | A model from another vendor turns the reports into neutral claims, merged and shuffled | A reported finding is lost, a quote is not in its report, or the splitting rule is broken |
| `prove` | A model proposes breaks and proofs. The script applies each to a throwaway copy and runs the repository's own test command. Skipped when the settings name no test command | - |
| `judge` | Two models judge every claim, with the proof result, without names or severities | An answer is missing or malformed after one repeat |
| `owner-list` | Prints every disagreement and a random sample of merges in plain words, without saying who raised what. The owner's answers go into `owner.json` | - |
| `checkpoint` | After exactly `early_changes` changes, a number in the settings that is frozen with them (a third of the plan; 0 means no checkpoint): prints only "continue" or "stop", never the score or the mapping | Any other number of changes is complete; a disagreement is open |
| `score` | Applies the rule and writes the report | A disagreement is open, also after a cap stop. The planned changes are not complete, unless the trial stopped by its own rule. A cap stop always gives "not shown" |
| `power` | Simulates the chance of finding a planned lead | - |

## Decisions the first step forced

1. **Defects older than the change do not count in the main score.** The question is what a review of this change finds. A defect counts as "from the change" if the change introduced it, made it worse, or should have closed it under its own specification. The report always shows the score with older defects included.
2. **What one defect is.** Findings are merged, within one report and across reports, when they name the same fault or the same untested requirement, however many cases are missing. One reported finding is split only when a finding of another report covers one of its parts without the others. The script enforces the second half: two defects may not come from exactly the same set of findings.
   To know what one reported finding is, the settings hold a pattern for the line that starts one (`finding_pattern`) and one for a report without any (`clean_pattern`). The script cuts each report at those lines. Every cut piece must have exactly one entry, and a quote may not run past its piece. A report that matches neither pattern stops the trial, because its findings cannot be counted.
3. **The person or agent running the trial does not write the neutral list.** The `write` model does. It sees the three reports as A, B and C in random order, and is not told that a specialist exists.
4. **Every model runs sealed, not only the reviewer.** The process may read only its own folder, its program and the paths its role names, may write only to a scratch folder, and may reach only the model hosts in the settings, through a small local proxy. A self-test proves that a file outside cannot be read or written and that another host cannot be reached. On macOS it also proves that no app can be started, because the app would run outside the seal. The seal keeps an honest model from the answers and is not made to hold hostile code. So `freeze` refuses every trial until the owner states in the settings that they trust the authors.
   Each run gets an empty home folder, with only the parts its role names linked in, such as the keychain. Earlier transcripts, memories and personal rules of the tool are therefore not there. Tested on 2026-12-27: `agy` signs in this way.
   A recorded read outside the run's folder is a leak, also when a role's path allowed it.
5. **Each copy holds two made-up commits, before and after, and no history.** Its `.git` is new, so no later commit, tag or log can be in it. Today's rules replace the old ones on both sides. A rule file that the change itself edits is kept as the change had it, so the diff is always exactly the original.
6. **A subagent cannot be sealed that way.** Claude Code's command line refused this app's sign-in on 2026-12-27 and said that subagents can use it. It is told to run its shell commands through a locked `box`. Whether it did, and what it read, is checked afterwards from the transcript. The report states which reviews were sealed and which were only checked. Hostile text in a change could make a subagent act with the session's permissions, which is one more reason for that statement.
   A subagent is also given the rules, memory and recent commits of the folder its session started in, and none of that is in its transcript. `next` therefore refuses to run inside the tested repository. Personal rules in the home folder still reach a subagent, and the report says so.
7. **Models are commands in the settings**, each with a declared vendor. Leak checks understand the records of Claude Code and `agy`. For any other tool the seal is the only protection, and the report says so. When a tool reports no cost, the settings' expected cost is charged against the cap.
8. **`prove` compares with a baseline.** The tests run first on an untouched copy, and only new failures count. A control break in tested behaviour must be noticed; otherwise the breaks of that change prove nothing. A break that does not build after one repeat, a failed control and an unproven claim all go on to the judges with that fact stated. The judges see each break and its result.
9. **What the report needs is collected on the way.** The writer gives every defect one of four kinds: missing test, wrong code, document, other. Cost, largest context and mid-run summarising come from the record, or are "unknown". `owner.json` may list specialist-only defects that were caught later anyway.

## The rule, unchanged

Lead of a change = average of |O1 or S| and |O2 or S|, minus |O1 or O2|, over confirmed serious defects. Exact two-sided sign-flip test at 5%. Early stop after the first third if the pair does not lead in total. No early stop for success. No changes are added after results are seen.

## How it is checked

1. **Unit tests** (`scripts/review-trial/tests/`), with made-up repositories and scripted stand-ins for the models. Each refusal in the table above has a test that triggers it.
2. **The first step's data**, with names, places and claims removed. This checks the arithmetic of `score` against published figures: lead 8.5 and p = 0.125 as published, 13.5 and 0.0625 with older defects, and 6.5 when the four extra splits are merged. The published 8.5 used splits that decision 2 now forbids, so the `write` check must refuse them.
3. **A practice trial on a second repository, with real models.** Two changes of a small made-up Python project with planted defects, through every command. The checkpoint comes after the first change, which has a planted gap that only the specialist's scope covers. It tests that the parts work together. It is too small to say anything about reviewers, and `practice` puts that in the report.
4. **An independent review of each step** by Gemini Carbon (High), repeated until it accepts or a disagreement is written down for Hari.

## What this will not show

- That the seal works on Linux. The built-in seal is for macOS. Other systems name their own wrapper command in the settings, and the self-test must pass there too.
- That a repository with a very different shape, such as Terraform only, works without changes.
- Anything new about whether the test specialist is worth adding.
