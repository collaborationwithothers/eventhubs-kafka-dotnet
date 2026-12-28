# Reviewer trial

These scripts answer one question for any Git repository: is one ordinary code review plus a specialist better than two ordinary reviews? They run both on past changes, let other models judge the findings, and apply a decision rule that was fixed beforehand. They need Python 3.11 or later and Git, and nothing else.

Copy this folder into a repository to use it. Nothing in it names the repository it came from, and a test checks that.

## How a trial works

Each past change is reviewed three times: twice by the ordinary review (O1, O2) and once by the specialist (S). The pair's lead on a change is the average number of serious defects found by O1 with S and by O2 with S, minus the number found by O1 with O2. The specialist is recommended only when the total lead is above 0 and p is at most 0.05. The p-value says how often a total at least this large would come up if each change's lead had its sign tossed by a coin.

Fewer than 6 changes with a lead other than 0 can never give p at or below 0.05.

## Before you start

Make an empty folder outside the repository. Put two files in it.

`settings.json`: start from [example-settings.json](example-settings.json). Its models, prices, patterns and commands are placeholders.

`candidates.json`: the past changes that may be drawn.

```json
[{"id": "123", "kind": "product code", "reviewed": "<commit>", "base": "<commit>", "confirmed": true,
  "specification": [{"text": "..."}, {"path": "specs/123.md"}, {"file": "docs/plan.md", "at": "<commit>"}],
  "used_to_choose_specialist": false}]
```

- `reviewed` is the commit that the first review saw. Set `confirmed` only after you checked that no review fix is in it, or the defects to be found are already gone.
- `specification` is what the change was meant to do, as text, as a file beside `candidates.json`, or as a file of the repository at a commit. Leave out anything written after the review.
- A change that gave you the idea for the specialist cannot also test it. Mark it `used_to_choose_specialist`.

## Run it

Every command is `python3 trial.py <command> <folder>`; `import-review` and `power` take more, as shown below. Each one can be run again after an interruption and continues where it stopped. Ctrl-C ends the running models and the command at once. The next `review` or `score` charges each stopped review at its expected cost, because its real cost is lost. A review that breaks off by itself is charged the cost in its record, and no less than the expected cost. Only one runs at a time, and a second one waits.

1. `draw`, then `freeze`. Publish the record that `freeze` prints before the first review. `draw` turns every branch name into a commit. After the first review, `freeze --reason` can still accept a repaired pattern, test command or script, and the report prints the reason with every setting and script that changed. That includes how the reviewer is started, so look there for a lowered effort. What the change could have altered is then made again by `write`, `prove` and `judge`: everything after the reviews for a finding pattern, the writer or a shared script, the proofs and judgements for a test command, the prover or `prove.py`, and the judgements for a judge's command. Finished reviews and the changes that the checkpoint has fixed are kept, and the report says so. It refuses a change to what is measured, such as a scope, a judge or the number of changes.
2. `review`, or for subagents `next` and `import-review` (below).
3. `write`, `prove`, `judge`.
4. `owner-list`. The owner answers in `owner.json`: `{"verdicts": {"123-04": "serious"}}`. The answers are `serious`, `not serious`, `older` and `rejected`. Look at the sample of merges too.
5. `checkpoint`, once, after `early_changes` changes. It fixes the verdicts so far. On "continue", repeat from step 2 for the rest.
6. `score` writes `report.md` and `result.json`.

`power <changes> <early> <lead> <spread>` simulates the chance that a trial of that size recommends a specialist that really leads by that much per change.

Do not open `private/` before `score`. It holds which run was the specialist's.

## Settings

| Name | Meaning |
|---|---|
| `changes`, `early_changes`, `seed` | How many changes to draw, after how many the checkpoint comes (0 for none), and the seed of every shuffle |
| `practice` | Allows fewer than 6 changes. The report then says that it proves nothing |
| `authors_trusted` | `freeze` refuses a trial until this is `true`. See "Only for changes from people you trust" |
| `spending_cap_usd` | Covers the reviews. A trial that stops at its cap always reports "not shown" |
| `planned_lead`, `planned_from_earlier_runs` | The lead per change you hope for. The checkpoint stops a trial with less than a 50% chance to find it, unless the number of changes was already planned from measured leads |
| `rules` | Files, at one commit, that replace the old ones in every copy, so that all changes are reviewed under the same rules |
| `mention_patterns` | How a rule file would name a change. `draw` refuses rules that name a candidate |
| `severities`, `serious`, `serious_means` | The levels, which of them count, and how a judge decides |
| `finding_pattern`, `clean_pattern` | The line that starts a finding, and the line of a report with none. The scripts count findings with these. Try them on real reports first: a reviewer may put a backtick or a bold mark before the severity. A report that matches neither stops the trial. So does a line that begins with a severity but does not match, until you correct the pattern or list the line in `not-findings.json` |
| `ordinary_scope`, `specialist_scope`, `report_format`, `review_prompt` | What each review is told. The two tasks differ only in the scope. `review_prompt` may name your own template in place of [prompts/review.md](prompts/review.md) |
| `tests` | Named test commands for `prove`, with patterns that find failed tests and the number of tests run. The command must go on to the last test after one has failed, so use no option such as `-f` or `-x`. `make -k` goes on only with other targets: several test commands in the recipe of one target need a script that runs them all. A run that stops early proves nothing. Leave `tests` out to skip `prove` |
| `reviewer`, `writer`, `prover`, `judges` | The roles, below. The writer and the judges must come from another vendor than the reviewer. With `"judges": []` the owner settles every claim |

### Roles

| Name | Meaning |
|---|---|
| `vendor`, `model`, `command` | The command to run. `{prompt}`, `{folder}` and `{model}` are filled in |
| `record` | How to read what the run did: `claude`, `agy`, or `plain` for a tool whose output is only its answer. The first two need every step in the output, or the leak check sees nothing: run `claude` with `--output-format stream-json --verbose`, and `agy` with `--output-format stream-json` |
| `expected_usd`, `price` | Reviewer only. The first is reserved before each run, and charged when a run reports no cost. The second is USD per million tokens, for records without a cost: `input_tokens`, `cache_creation_input_tokens` (only for `claude`), `cache_read_input_tokens` and `output_tokens`. A cost that is still unknown is shown as unknown |
| `hosts` | The only hosts the run may reach, on port 443 |
| `home` | Parts of your home folder to link into the run's empty one, such as the sign-in. Never name a folder that holds earlier transcripts |
| `readable`, `writable` | More paths to open. The tested repository and the trial's `private` folder stay closed whatever you name here. Nothing checks the rest of what you open |
| `environment`, `set_environment` | Variables to pass on, and variables to set. All others are removed. Pass a key on with `environment`, and write none into the settings: `freeze --reason` prints changed settings into a record that you publish. It hides only the values of `set_environment` |
| `local_network` | Opens every port of this machine to the run, which some tools need for their own helper. Leave it out where you can |
| `timeout_seconds` | 1800 unless set |
| `wrapper` | A command that seals the run on a system without a built-in seal. It gets `{folder}`, `{scratch}` and `{port}` |

## The seal

A reviewer that can open the later history, an earlier transcript or the web may find the answer there. So each run is locked by the operating system: it can read its own folder, its program and the paths its role names, write only to a scratch folder, and reach only the named hosts. `freeze` and `review` first prove this with a file outside, a write outside, the tested repository, the trial's private files and, where hosts are named, one that is not. On macOS they also check that no app can be started, because it would run outside the seal. System folders and other folders outside the home, temporary and mounted areas can still be read there. Afterwards the record is checked too. A review that opened anything outside its folder is thrown away and repeated once. After a second time the change is dropped for every setup and replaced by a reserve of the same kind.

The built-in seal works on macOS only. On another system, name a `wrapper`. `freeze` tests it in the same way.

On macOS a locked program cannot lock another one. A tool that runs its own shell commands in a sandbox therefore cannot run them inside the seal. Its file reading still works. This was seen with `agy` on 2026-12-27.

### Only for changes from people you trust

A trial gives past changes to models and runs their code. Text hidden in a change, its specification or another file of the repository could tell a model to do something else, and the code under test could be hostile itself. The seal is made to keep an honest model from finding the answers. It is not made to hold hostile code: it closes the ways out that are known, and there may be others. It also cannot stop a tool that runs on a vendor's own servers, such as a web search by `agy`. The leak check sees that only after the call was made.

So `freeze` refuses every trial until you set `"authors_trusted": true`. By that you say that you trust everyone who wrote the candidates, their specifications and the rest of the repository at those commits. Nothing can check that statement for you. For changes from strangers, run the whole trial on a machine or account that holds nothing of value.

## Reviews by subagents

Some subscriptions let only an app's own subagents sign in. Set `"run_as": "subagent"` for the reviewer. Start the session in an empty folder outside the repository and outside the trial's folder, because a subagent is given the rules, memory and recent commits of the folder it starts in.

1. `next <folder>` prints one line per review. Give each subagent exactly its line and nothing else. The lines do not show which is the specialist.
2. When it answers DONE, run `import-review <folder> <copy> <transcript file>`. For a subagent that broke off for good, add `--ended`, and leave the transcript out if there is none. For a copy that was never launched, give `--unused` instead of a transcript. `score` waits until every copy is settled, so that no cost is left out.

This is weaker than the seal. The subagent is told to run its shell commands through a lock. Whether it did, and what else it read, is only checked afterwards in the transcript. What it was given at its start is not checked at all. The check finds an honest model that strays. It cannot find one that hides what its shell command reads. The report says how many reviews ran this way.

Trust in the authors matters most here. A subagent has your session's tools and permissions, so hostile text could make it use them, and a check afterwards undoes nothing.

## Limits

- The rule counts defects that some review found. A defect that all three missed stays unseen.
- The splitting rule for findings is checked by script, but whether two findings are the same fault is the writer's judgement. That is why the owner looks at a sample.
- A break that stops a test file from loading can look like a test that noticed it. The scripts see this only when fewer tests are counted than before. A `failure_pattern` that matches failed assertions but not loading errors rules it out, as long as no test fails before the break. If one does, use a pattern that matches both, or a break that cannot be loaded can look like one that no test noticed.
- Two judges can share a mistake. Only a disagreement that could move the score reaches the owner.
- The person who runs the trial could cheat. The published record makes a changed rule visible, not impossible.

## Tests

```bash
python3 tests/run.py
```

They use scripted stand-ins in place of models. `tests/first_trial.json` holds the defects of the first trial without names, places or claims, and the tests reproduce its published figures from it.
