# The code reviewer's exam

This is a fixed exam for the agent that reviews code in this repository. It has 49 real past mistakes that the reviewer should catch, and 20 clean changes where it should stay quiet. Run it before you keep a change to the reviewer, and read one page that says what the change lost and gained. A second set adds 20 past mistakes in .NET product code; today's reviewer caught 13 of them in the [exam of 2026-12-29](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1052#issuecomment-8181590664).

## Files

| File | What it is |
|---|---|
| [eval-design.md](eval-design.md) | Why the exam looks like this, and how to read a result |
| [cases.md](cases.md) | The cases, how they were chosen, and their limits |
| `reviewer-cases-v2.tar.xz` | The cases and the answers |
| [dotnet-cases.md](dotnet-cases.md) | The same for the second set, the .NET cases |
| `reviewer-dotnet-cases-v2.tar.xz` | The .NET cases and their answers |
| `exam.py`, `test_exam.py` | Everything in a run that needs no agent, and its tests |
| `build-cases.py`, `check-cases.py`, `small-checks.py` | Build the archive, check it, and simulate luck |
| `build-dotnet-cases.py`, `check-dotnet-cases.py` | Build and check the archive of the .NET cases |
| `replace-skill.py` | Make a new version of an archive that holds a new review skill |

## What it costs

A run uses the weekly limit of Hari's Claude subscription. Hari approves each run, unless docs/agents/factory-edge-cases.md "Weekly test allowance" lets it run without his approval. Such a run also stops as that section sets. One comparison needs 69 reviews, and 6 more for each case that differs. Agents do the reviews and the grading, and they use nearly all the tokens. `exam.py` uses none.

Read the usage meter before and after a run, and report the share of the week. On 2026-12-28 the weekly meter went from 26% to 28% for 158 reviews, while a promotion counted use at half ([record](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1056#issuecomment-8143476467)). Stop at 30% of a week.

## Run it

Ask a Claude session: "run the reviewer's exam on `<version>`". The session follows these steps. `RUN` is a new folder outside the repository. The script needs Python 3.12 or later.

1. **Prepare.** Change one thing: the skill file, the model or the effort.

   ```bash
   python3 -I evals/repo-reviewer/exam.py prepare "$RUN" --name "shorter skill" --skill path/to/SKILL.md
   ```

   Commit a changed skill first, on any branch, so that the result names a version. Use `--model` or `--effort` for the other two. A change to the agent definition's own text is not covered.
2. **Review.** Start one `repo-reviewer` subagent for each folder, with exactly the prompt that `prepare` prints. Give it the model and effort printed beside its number: in the repeats, half of the reviews use the old version's. The definition in `.claude/agents/repo-reviewer.md` pins both, so step 3 checks what really ran.
3. **Check.** `TRANSCRIPTS` is the session's folder under `~/.claude/projects/`.

   ```bash
   python3 -I evals/repo-reviewer/exam.py check "$RUN/one" "$TRANSCRIPTS"
   ```

   Repeat an invalid review once: delete its `report.md`, then start it again. The check can flag a harmless command. Read it, and if it stayed in its folder, write `{"<number>": {"run": <run>, "why": "<reason>"}}` to `$RUN/one/accepted.json` and check again. `<run>` is the number that `check` prints. This accepts that command in that run, and nothing else. The check finds mistakes and shortcuts. It cannot stop an agent that hides a path on purpose.
4. **Make the packets.** Add `--gaps` only when a repeated review is still invalid.

   ```bash
   python3 -I evals/repo-reviewer/exam.py packets "$RUN/one"
   ```

   It stops when it cannot tell apart the findings of a report on a clean change, for example because a new skill groups or numbers them. It also stops when such a report names a severity outside a finding, which can be a harmless remark, as in 5 of the 60 reports of the first score. Split those by hand as it says. It cannot notice a finding that names no severity.

5. **Grade.** Start two graders for each packet, one on Opus and one on Sonnet. Each reads `grading/rules.txt` and one `packetN.txt`, opens nothing else, and writes `grading/a/packetN.json` or `grading/b/packetN.json`. Two checkers, again one on each model, settle `clean-findings.txt` by `clean-rules.txt`, and write `clean.json` in the same two folders. The checkers may run things and read this repository, as their rules say.
6. **Lock.** Where the graders differ, `lock` stops and lists the cases. Settle them in `settled.json` from the packet, before you open `labels.json`.

   ```bash
   python3 -I evals/repo-reviewer/exam.py lock "$RUN/one"
   ```

7. **Repeat the differences.** `again` prepares 3 more reviews of each case that differs, with both versions. Do steps 2 to 6 for `$RUN/again`. It has no clean changes, so write `[]` to both `clean.json` files or leave them out.

   ```bash
   python3 -I evals/repo-reviewer/exam.py again "$RUN"
   ```

8. **Write the page.** It goes to `$RUN/page.md`. Post it on the issue that proposed the change, with the share of the week used. Hari decides.

   ```bash
   python3 -I evals/repo-reviewer/exam.py page "$RUN"
   ```

## The .NET cases

`prepare --cases dotnet` uses the second set. It is a run of its own, with the same steps. It needs approval like any other run.

- **A comparison.** Steps 1 to 8 apply. It needs 20 reviews, and 6 more for each case that differs. The old version's result there, `DOTNET_MISSED`, comes from one run.
- **When the old version has no score here.** This happens when Hari keeps a new version that was not run on these cases. Run that version alone first: 20 reviews, with no `--skill`, `--model` or `--effort`. `prepare` refuses a changed version until this is done. Skip step 7. The page then gives the first score and the values for `missed`, `serious` and `use`; put them at the top of `exam.py` and link the page beside them.
- **It has no clean changes.** So it cannot show false alarms, and there is nothing for the checkers in step 5.
- **Its page gives no odds of luck.** The estimates of the first set do not hold for 20 other cases.

## When a new version is kept

The old version's result stands at the top of `exam.py`. It is the reviewer of 2026-12-29, from its [exam](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1052#issuecomment-8181590664). When Hari keeps a new version, replace those values with its result and link the page they come from. The .NET values, `DOTNET_MISSED`, `DOTNET_SERIOUS` and `DOTNET_USE`, belong to the same version, so replace them in the same change. If the new version has no result on the .NET cases, set all three to `None`, and run its first score there. The tests of the stored results in `test_exam.py` hold the same values, so update them too, or remove the .NET one while there is no score.

The old skill text is inside both archives, so a changed skill also needs a new version of each, which Hari approves. Make each one from the last version, and delete that version; git history keeps it:

```bash
python3 -I evals/repo-reviewer/replace-skill.py evals/repo-reviewer/reviewer-cases-v2.tar.xz .agents/skills/repo-review/SKILL.md evals/repo-reviewer/reviewer-cases-v3.tar.xz
```

Then put the new names and the hashes that it prints in `exam.py`, the new number in its message "the archive is not version 2" and in the test of that message, the commit of the new skill in `check-cases.py`, and the new name in `check-dotnet-cases.py`. Run both checks and the tests.

## How it was checked

- **The first score again.** `exam.py` packed and scored the 147 real reports of 2026-12-28 and their grades. It gave the same three results, 41, 36 and 22 of 49, with all 147 grades identical.
- **The grading.** Two graders read the 49 reports of round 2 again, with the packets and rules that `exam.py` writes. 97 of their 98 grades matched the first score, severity included. The other is finding 20, on which the graders of the first score also split.
- **What it can see.** `small-checks.py` estimates it from five real rounds: a clear break shows, a small drop or an improvement often does not ([eval-design.md](eval-design.md), section 3).
- **The validity check.** Of the 422 commands in the 158 reviews of the first score, it flags 3. All 3 stayed in their folders. Expect to read a few by hand in each run.
- **The tests.** `python3 evals/repo-reviewer/test_exam.py` runs a whole exam with made-up reviews, and gives the script reviews and grades that are broken on purpose. No workflow runs it. Run it after a change to `exam.py`.
- **Not fully hidden:** graders read whole reports, and a report's own words can hint at the rules that its reviewer followed. Graders are not told that versions exist, and the packets name none.
- **A real run on the .NET cases.** The [first score](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1056#issuecomment-8159051599) went from `prepare` to `page` on 2026-12-28.
- **Two real comparisons on both sets,** from `prepare` through `again` to `page`, on 2026-12-29: [146 more words](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1052#issuecomment-8180493198) and [two cuts](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1052#issuecomment-8181590664). The second ran in a private copy that held the 146-word version as the old one.
