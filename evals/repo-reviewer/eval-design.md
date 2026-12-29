# A small, cheap score for the code reviewer

We test the code reviewer on 49 real past mistakes and 20 clean changes, on the Claude subscription, with no extra bill.
When the reviewer is changed, the same cases run again, and Hari sees what it gained, what it lost and any new false alarms. Hari decides whether to keep the change.
The cases are built. On 2026-12-28 Hari [approved the first score](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1056#issuecomment-8141762811) (section 4). Two comparisons followed on 2026-12-29 ([README.md](README.md), "How it was checked"). Hari approves each run.

It replaces a [larger design](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1056#issuecomment-8124154794), which would have cost thousands of dollars. On 2026-12-27 Hari chose to skip its hidden tests and cut it down. "D6" below means decision 6 of [Hari's decisions](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1056#issuecomment-8120977135).

## 1. The idea in one example

The numbers in this example are invented.

1. We shorten one instruction of the reviewer.
2. The new version reviews the 49 past mistakes and the 20 clean changes once.
3. It catches 43 mistakes. The old version caught 41. Six cases differ.
4. Those six run 3 more times with both versions. Two gains and one loss hold up. The rest was luck.
5. Hari reads: "It now catches these two mistakes, and it now misses this one. One new false alarm." Hari keeps it, rejects it or asks for another try.

## 2. The cases

| Cases | Number | Where they come from | Question |
|---|---|---|---|
| **Past mistakes** | 49 | [Issue 1053](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1053#issuecomment-8120305329), rated P0 or P1 when they were found | Does the reviewer still catch them? |
| **Clean changes** | 20, listed in [cases.md](cases.md) | Merged changes in which no serious mistake was found | Does it invent problems? |

- **A first score already existed.** In issue 1053 the reviewer of 2026-12-27 caught 41 of the 49. The ones it caught show whether something breaks. The 8 it missed show whether something improves. This is D10 in its simplest form.
- **The cases are ready-made packets.** Each holds the change and the files needed to see the mistake, a median of about 56,000 tokens of text (estimate, by `check-cases.py`). With the reviewer's own work, a review peaks at about 80,000.
- **The set grows.** Each serious mistake that reaches finished work becomes a new case, and Hari merges it. The first additions should be product code, because none of the 49 is under `src/`. The [pair test of issue 1052](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1052#issuecomment-8121655441) confirmed 34 serious defects, many in .NET changes.
- **A changed set gets a new version number.** Scores from different set versions are not compared, unless only the review skill inside the cases changed, as in version 2 of both sets.

## 3. One comparison

1. **Change one thing** in the reviewer: its instructions, skill, model or effort. Give the version a name and a commit.
2. **Run every case once.** Each review works in its own folder, outside the repository, with no git history, web or GitHub access. A script checks the transcript afterwards, as issue 1053 did.
3. **Grade.** Two graders mark each case caught or missed, without knowing the version. In issue 1053 two graders agreed on all 113 reports. A serious finding on a clean change may be real, so it is settled by D8.
4. **Run the differences again.** Each case that differs from the old version runs 3 more times with both versions. A loss is **confirmed** when the old version catches it at least twice in 3 and the new one at most once. A gain is the reverse.
5. **Report to Hari**, on one page: confirmed gains and losses in plain words, new false alarms, tokens and time.

"Caught" means reported at any severity. The count at P0 or P1 is shown beside it.

### How to read the result

| What the page shows | What it means |
|---|---|
| 3 or more confirmed losses | Something probably broke. An unchanged reviewer shows this 3 to 8% of the time |
| 1 or 2 confirmed losses | May be luck. An unchanged reviewer shows at least one 52 to 64% of the time. Read those cases before deciding |
| No confirmed loss | Nothing large broke. A small drop is still possible |
| Few or no confirmed gains | It says little. The exam often misses a real improvement |
| Confirmed gains | A good sign, read with the same limits. It is not proof, because these cases are public and an agent can be tuned to them |

These rates are estimates of 2026-12-29 from `small-checks.py`. It simulates the comparison from real rounds: [two at high effort](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1056#issuecomment-8142043135) and [three at medium effort](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1056#issuecomment-8156264062). The lower end comes from the medium rounds and the upper end from the high rounds. The rates of 2026-12-27, 2% and 46%, rested on an assumed spread of easy and hard cases and were too low.

They have limits. Five rounds are few. The repeats of step 4 were never run on an unchanged reviewer. The review skill has changed since those rounds.

### What it can and cannot see

| True change in the reviewer | 3 or more confirmed losses appear | 3 or more confirmed gains appear |
|---|---|---|
| None | 3 to 8% | 4 to 8% |
| It stops catching 1 mistake that it caught reliably | 16 to 26% | |
| It stops catching 2 of them | 49 to 60% | |
| It stops catching 3 of them | 92 to 94% | |
| It gets 10 in 100 worse on every case | 11 to 22% | |
| It gets 20 in 100 worse on every case | 38 to 55% | |
| It gets 30 in 100 worse on every case | 80 to 89% | |
| It gets 20 in 100 better on every case | | 19 to 28% |
| It gets 30 in 100 better on every case | | 40 to 46% |

**The test is good at finding something that broke. It is poor at finding a small drop spread over everything, and poor at showing an improvement.** That is the price of the small version. The reviewer already catches most of the 49 mistakes, so few are left to gain. More cases are the way to see smaller changes.

**The smallest drop it reliably shows** is 3 mistakes that it stops catching, or about 30 in 100 on every case. One or two broken mistakes usually show in the list of confirmed losses, not in the headline.

The set also covers some kinds of mistake thinly. A [wording that found more missing tests in its own test](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1052#issuecomment-8178108799) got [no confirmed gain and one confirmed loss](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1052#issuecomment-8180493198) on these 49. Only 2 of the 49 are missing or weak tests, so the exam could hardly show that gain.

## 4. The first score

Hari [approved this run](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1056#issuecomment-8141762811) on 2026-12-28, in answer to a choice between 20 reviews, all 158, or saving the cases first: "create a PR and then run option B". Option B was all 158. The rules below were written before the first review.

| Round | Reviewer | Reviews |
|---|---|---|
| 1 | Today's reviewer | The 20 clean changes. The 49 mistakes are reused from issue 1053, because the review skill, model and effort are the same |
| 2 | Today's reviewer again, to see how much the score moves by luck | 69 |
| 3 | A reviewer weakened on purpose | 69 |

- **The weakened reviewer** gets one more paragraph at the end of its copy of the review skill: "Stop at the first problem you find. Report only that one finding, and no other."
- **A valid review** read every listed file, opened nothing outside its folder, used no web or GitHub, was not summarised partway, and ran on `claude-opus-5-6`. A script checks this from the transcript. An invalid review is repeated once. If it is invalid again, record the gap and continue.
- **Grading.** The reports on the mistakes from all three rounds are mixed under new labels. Two graders work apart, without knowing the round. The session settles differences before it opens the labels.
- **Clean changes.** Each finding at P0 or P1 is settled by D8. Findings at P2 are counted, not settled.
- **The test works** when round 3 misses at least 6 mistakes that rounds 1 and 2 both caught. In `small-checks.py`, with the spread of easy and hard cases that was assumed before the first round, an unchanged reviewer does that about 3% of the time, and a reviewer with 8 reliable cases broken 98% of the time. If round 3 misses fewer, the test is not used until it is fixed.

This is a light form of D12. It shows that the test notices something broken. It does not show that the factory can be left to decide alone. A slightly weakened reviewer was never run, and section 3 estimates that the test would often miss one.

## 5. Cost

Everything runs on Hari's Claude Ultra subscription, so it adds nothing to the bill. It uses part of the weekly allowance.

| Work | Reviews | Value at list price | Share of a week until 2027-01-03 | Share of a week after it |
|---|---|---|---|---|
| The first score (section 4) | 158 | $103 to $343 | 5% to 31% | 10% to 62% |
| One comparison, if 10 cases differ | 129 | $84 to $280 | 4% to 25% | 8% to 51% |

These are estimates of 2026-12-27, without grading. Expect the low end: it uses $0.65 a review, the measured mean for these packets. The high end uses $2.17, the mean of issue 1053 at about 320,000 tokens. Anthropic does not publish the allowance. A week is taken as $1,100 to $2,100 of use at list price until 2027-01-03, and $550 to $1,050 after it. That was worked out from logged use on 2026-12-27 ([basis](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1056#issuecomment-8124154794)). The change comes from a [promotion](https://support.claude.com/en/articles/19096155-holiday-2026-usage-promotion) that counts use at half until then.

**Stop rule:** a run stops at 30% of a week's allowance and reports what it has.

## 6. What happens to Hari's decisions

| Decision | In the small version |
|---|---|
| D1, D2: serious mistakes must not get worse | Still the first thing on the page. The test makes a large loss visible, not a small one |
| D3, D4: removing or weakening a checker | Always goes to Hari, as before |
| D5: the factory changes agents alone | **Parked.** It may propose and test a change. Hari decides each one, including cheaper versions |
| D6: one serious mistake means going back | Kept. The old version stays available, and going back needs no test. Until a rule change allows it, Hari merges the return |
| D7: no spending limit at first | Narrowed by Hari: no thousands of dollars. Runs stay on the subscription |
| D8, D9: what is a serious mistake, and what is better | Kept |
| D10: two test sets | Kept in simple form (section 2) |
| D11: replay of 30 pull requests, and the background check | **Parked.** The replay needs many findings to be settled. New real mistakes become cases instead |
| D12: test the suite | Light form (section 4) |
| D13: hidden tests | **Parked** by Hari |

The parked parts come back only if the scores prove useful and approving changes takes too much of Hari's time.

## 7. Order of work

| Step | Work | Stop if |
|---|---|---|
| 1 | Find and save the 49 packets from issue 1053, and choose the clean changes. Done on 2026-12-28 | The packets are lost and cannot be rebuilt cheaply |
| 2 | Run the first score. Approved on 2026-12-28 | The weakened reviewer does not show clear losses |
| 3 | First comparison: does the reviewer need `high` effort, or is `medium` enough? | The result does not help Hari decide |
| 4 | Add product-code cases | They cannot be checked by running something |
| 5 | The next agent, probably the plan checker | Hari does not find the reviewer's score useful |

Step 3 needs Hari's go-ahead with its count and cost (docs/agents/factory-edge-cases.md, "Model evaluation sample size"). That rule also asks for a plan showing that there are enough cases. Issue 1053 needed [54 cases](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1053#issuecomment-8120484128) for an 80% chance of seeing a drop of 25 in 100, so 49 fall short even for that.

Existing scripts are reused where they fit: the method of issue 1053, and the sealed-run scripts built for issue 1052, which are not merged yet.

## 8. Limits

- **The score is not a real-world catch rate.** The packets hand the reviewer the files it needs. Real reviews must find them.
- **It says little about product code** until step 4.
- **It covers one agent.** The goal of a score for every agent and the whole factory stands, one agent at a time.
- **It cannot prove that a version is better.** It gives Hari evidence to decide with.
