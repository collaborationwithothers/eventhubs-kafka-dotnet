# Plan: equal-products (issue #773)

Revision: r2
Base commit: `d6cecec5e7b76fbfb7d982d499d22a9d1f5605e8` (`main`)

This plan changes one sentence of AGENTS.md GOVERNANCE "What this repo is" so that it names two products of equal priority: the scenario results and the factory that produces them. It keeps "A wrong published result costs more than a slow one." unchanged. No other file changes, because a deterministic search found no other statement on `main` that ranks the factory below the results.

## Changes since r1

r1 was commit `8b2429c644bddf3651f332896fa1d972de812a6f`, pushed but never posted or checked. The issue body was edited, and [decision 7453671969](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/687#issuecomment-7453671969) amended the owners, while r1 was being written. r2 names Antigravity, Claude and Codex as the factory's long-term owners in the goal, R1 and both literal options, adds the amending decision and control action 7453672147 to "Goal and authority", and recounts the size estimate by script.

## Goal and authority

Goal: make the governance text match Hari's correction of 2026-12-06, that the factory is a product of equal priority to the results, built to be reused across his other repositories, with Antigravity, Claude and Codex as its long-term owners.

Authority, in creation order:

1. The issue body of #773 (author `haripraghash-bot`, `author_association` `MEMBER`, created 2026-12-06T07:24:06Z, edited; issue `updated_at` 2026-12-06T07:26:19Z, read 2026-12-06). Its "Proposal" gives the direction: amend AGENTS.md line 18 and any other statement on `main` that ranks the factory below the results; keep "A wrong published result costs more than a slow one." The edited body names "Antigravity, Claude and Codex as its long-term owners".
2. No `## Decision` or `## Approval` comment exists on #773 (`python3 scripts/decision-log.py --issue 773`, exit 0, "No decision or approval comments.", run 2026-12-06).

The issue body links [decision 7453645039](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/687#issuecomment-7453645039) on #687 (author `haripraghash-bot`, `MEMBER`, created 2026-12-06T07:23:53Z, not edited), as amended by [decision 7453671969](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/687#issuecomment-7453671969) on #687 (same author, created 2026-12-06T07:26:10Z, not edited). Under docs/agents/factory.md "Item lifecycle" step 3, a decision posted elsewhere binds only when a decision or approval on this issue links and adopts it, and none does. This plan therefore takes its authority from the issue body, and uses the decisions as the source of Hari's words, which it quotes verbatim. From the first: "The factory is a side product of this repo but factory is of equal prioririty. The reason is you will be the long term owner of this factory which would be reusuable across wide range of software work that I ask you to do across my other repos". From the second, which replaces Claude alone with three owners: "I would change that line from Claude is its long term owner to antigravity, Claude and Codex are their long term owners". The edited issue body states the same correction with the three owners, so no point of the plan depends on the decisions alone.

[Control action 7453652504](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/773#issuecomment-7453652504) records the start of this session, and [control action 7453672147](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/773#issuecomment-7453672147) points this session to the amending decision. Neither carries an authority marker.

Strongest counterargument, stated for Hari. AGENTS.md is read as the public statement of what this repository is. "Its product is the results in `results/`, not the code" tells a reader, and every agent, that effort on the factory is justified only by the results. Equal priority removes that tie-breaker: an agent can now justify factory work that advances no verdict. Two existing rules limit that. The frozen inventory still bounds scenario scope (AGENTS.md GOVERNANCE "Scope"). Factory changes stay governance changes that only Hari merges (AGENTS.md GOVERNANCE "Merge rule"; docs/agents/factory-implementation.md "Ruleset"). The plan does not add a new tie-breaker; whether one is wanted is not asked by the issue and is not decided here.

## Scope

One pull request.

Files allowed to change:

- `AGENTS.md`: line 18 only (the paragraph under `### What this repo is`).

Paths that must not change: every other path, including `CLAUDE.md`, `README.md`, `docs/blueprint.md`, `docs/agents/`, `.agents/skills/`, `.claude/`, `results/` and `scenarios/`.

Why no other statement changes. The search below ran on the base commit:

```sh
git grep -n -i -E "product is|not the code|its product|the product|side product|portfolio|wrong published result" -- ':!items/'
git grep -n -i -E "by-?product|primary (product|output|goal)|secondary|deliverable|the point of (this|the) repo|repo(sitory)? exists|not the factory|factory is (a|the|not)|only product|real product" -- AGENTS.md CLAUDE.md README.md docs/ .agents/ .claude/ .codex/
```

The only hit that ranks the factory against the results is AGENTS.md line 18. The hits considered and left unchanged:

- docs/agents/factory.md line 13: "The factory advances the shortest supported path to a correct published verdict while minimising Hari's involvement and avoidable rework." It states the factory's objective inside this repository. It does not say the factory matters less than the results, so it does not rank them.
- docs/blueprint.md section 1 "Thesis" (line 31): "This repo is for me to validate vendor guidance empirically". It states the scenario purpose in Hari's own words and is silent on the factory. Silence is not a ranking, and docs/blueprint.md is the design authority, which this governance issue does not ask to amend.
- README.md lines 1 to 9 describe the results only. The README is a path of class H1 (published results) in docs/agents/factory-implementation.md "Merge autonomy" and does not rank the factory.
- docs/engineering/dotnet.md line 5 ("the earlier portfolio repo's code") and the other "production" hits name other things.

## External contracts

1. The text of AGENTS.md GOVERNANCE "What this repo is", line 18, which every agent of all three tools reads (AGENTS.md lines 5 to 8). Changed by R1.
2. The sentence "A wrong published result costs more than a slow one." on that line, unchanged in text and place (R2).
3. The heading `### What this repo is`, unchanged; no file on `main` cites it other than AGENTS.md itself (`git grep -n -F 'What this repo is'` prints only AGENTS.md line 16).

## Requirements

R1. WHEN the pull request is opened, THEN AGENTS.md line 18 is exactly the new text in "Literal change", which names two products of equal priority, the results in `results/` and the factory, and states that the factory is built to be reused in Hari's other repositories with Antigravity, Claude and Codex as its long-term owners.

R2. WHEN the pull request is opened, THEN "A wrong published result costs more than a slow one." is still the last sentence of AGENTS.md line 18.

R3. WHEN the pull request is opened, THEN no other line of AGENTS.md changes and no other file changes.

R4. WHEN Hari answers the open question below with option B, THEN the implementer uses the option B text in place of the option A text, and nothing else changes. That answer is a decision that applies to this plan; the revision that applies it is not design-changing only if it copies the option B text exactly.

Failure path: WHEN the old text in "Literal change" does not occur exactly once in AGENTS.md at the implementer's base, THEN the implementer stops under the stop rule.

## Literal change

AGENTS.md line 18. Replace exactly this text:

```text
Its product is the results in `results/`, not the code.
```

Option A (the plan's text unless Hari picks option B), with exactly this text:

```text
It has two products of equal priority: the results in `results/`, and the factory that produces them (docs/agents/factory.md). The factory is built to be reused in Hari's other repositories, with Antigravity, Claude and Codex as its long-term owners.
```

Option B, with exactly this text:

```text
It has two products of equal priority: the results in `results/`, and the factory that produces them (docs/agents/factory.md). The factory is built to be reused in Hari's other repositories, with Antigravity, Claude and Codex as its long-term owners. The scenario harness in `src/` serves the results and is not a product in itself.
```

The full line 18 after option A:

```text
A public portfolio repository under Hari's name. It tests Microsoft's guidance for Kafka clients on Azure Event Hubs, using Confluent.Kafka on .NET 10, and publishes what actually happens. It has two products of equal priority: the results in `results/`, and the factory that produces them (docs/agents/factory.md). The factory is built to be reused in Hari's other repositories, with Antigravity, Claude and Codex as its long-term owners. A wrong published result costs more than a slow one.
```

"The factory" is already defined for readers of AGENTS.md at line 10 ("How the factory runs, step by step, is in docs/agents/factory.md"), so the new text adds no new term.

## Invariants and safety rules

- No hard safety rule, verdict-integrity rule, scope rule or merge rule changes.
- "A wrong published result costs more than a slow one." is unchanged.
- No number is added, so AGENTS.md hard safety rule 11 and the Code Review Rules P1 on untraceable numbers are not engaged.
- ASCII punctuation only.

Existing tests: the plan adds and tightens no check, so the standing fixture rule (plan-pr "Plan rules" rule 2) does not apply.

## Test map

The pull request changes prose only, so each requirement maps to a scripted check run by the implementer, with a literal expected value. `NEW` is the option A text, or the option B text when Hari picks option B.

| Req | Test | Input | Expected |
|---|---|---|---|
| R1 | T1 new text present | `python3 -c` script that reads AGENTS.md and counts occurrences of `NEW` | `1` |
| R1 | T2 old text gone | same script, counting `Its product is the results in` | `0`; on the base commit it is `1` |
| R1, R2 | T3 full line | same script: `lines[17]` (0-based) equals the full line 18 after the chosen option, built as the base line with the old text replaced by `NEW` | `True` |
| R2 | T4 last sentence kept | same script: `lines[17].endswith("A wrong published result costs more than a slow one.")` | `True` |
| R3 | T5 only planned file | `git diff --name-only origin/main...HEAD` | exactly `AGENTS.md` |
| R3 | T6 only planned line | `git diff -U0 origin/main...HEAD -- AGENTS.md \| grep -c '^@@'` | `1` (one hunk, at line 18) |
| R3 | T7 rest unchanged | script: the file with `NEW` replaced back by the old text equals the base commit's AGENTS.md byte for byte | `True` |
| invariant | T8 ASCII | `LC_ALL=C grep -c -P '[^\x00-\x7F]' AGENTS.md` | `0`, as on the base commit (run 2026-12-06) |

## Deployment assumptions

None. The change is prose; nothing deployed reads it.

## Acceptance commands

1. T1 to T8 above, each producing its expected value, recorded in the PR implementation notes with the command.
2. `npm run check:docs`: no warning on AGENTS.md line 18. Warnings elsewhere take one blanket line under docs/agents/pull-requests.md rule 8.
3. The required status checks `.NET verification` and `Lifecycle verification` pass on the final head.

## Plan-check questions

(a) Steps whose effort scales with a number unknown at planning time: none. The change is one fixed text edit.

(b) Where the plan is stricter than its authority: the issue body is the parent direction; there is no item plan. The plan is narrower than the issue's "any other statement" only by its finding that no other statement ranks the factory below the results; "Scope" lists each candidate considered and why it stays. It adds no rule.

(c) Tests or checks that depend on code, data or behaviour neither on `main` nor in the pull request: none.

(d) Routes, on `main` at `d6cecec5e7b76fbfb7d982d499d22a9d1f5605e8`:

- Required status checks `.NET verification` and `Lifecycle verification` (docs/agents/factory-implementation.md line 51). Both are jobs of `.github/workflows/dotnet-verification.yml`, which triggers on `pull_request`, `push` to `main`, `merge_group` and `workflow_dispatch` with no `paths` filter (lines 3 to 9). No test parses the text of AGENTS.md line 18. `git grep -l -F 'AGENTS.md' -- tests scripts src infra .claude/hooks .github` lists files that cite AGENTS.md rules in comments or messages, and one test that reads the file's bytes: `scripts/tests/test_session_usage.py` lines 855 to 856 compute the SHA-256 of AGENTS.md at run time as a rejected input, so any content passes.
- The merge queue, which runs the same required checks on the merge-group commit (AGENTS.md "GitHub issues and pull requests").
- The ruleset's required reviewers rule: AGENTS.md is a Hari-only path (AGENTS.md line 14, "AGENTS.md is a Hari-only path"), so the pull request merges only after Hari's approval. This is the intended route, not an obstacle.
- `npm run check:docs` (`scripts/check-docs.mjs`), run before the cold review under docs/agents/pull-requests.md rule 8 and by the advisory `docs-advisory.yml`. It is advisory, not a required check; acceptance command 2 requires no warning on the changed line.

## Size estimate

Estimate, made 2026-12-06 from the literal change above: 1 file, 1 line changed (AGENTS.md line 18). Option A replaces a 10-word sentence with 38 words (net +28); option B adds 15 more. Counted by script over the literal blocks. Size is reported, not enforced.

## Sources

- AGENTS.md at the base commit: lines 5 to 10, 14, 16 to 18.
- docs/agents/factory.md at the base commit: line 13; "Item lifecycle" step 3 (decisions posted elsewhere).
- docs/agents/factory-implementation.md at the base commit: line 51 ("Ruleset" required status checks); "Merge autonomy" class H1 (line 84).
- docs/blueprint.md at the base commit: section 1 "Thesis", line 31.
- README.md at the base commit: lines 1 to 9.
- `.github/workflows/dotnet-verification.yml` lines 3 to 9; `scripts/tests/test_session_usage.py` lines 855 to 856.
- [Decision 7453645039](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/687#issuecomment-7453645039) and [decision 7453671969](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/687#issuecomment-7453671969) on #687, read 2026-12-06.

External behaviour (plan-pr "Plan rules" rule 1): the plan relies on no Kafka, librdkafka, Confluent.Kafka or Azure Event Hubs behaviour.

## Open questions for Hari

1. The old sentence ends "not the code". It excluded the code from the product. The factory is partly code (scripts, hooks, skills), so that exclusion cannot stay as written. The authorities do not say whether the scenario harness in `src/` should still be stated as not a product. Option A drops the exclusion and says nothing about the harness. Option B adds "The scenario harness in `src/` serves the results and is not a product in itself." Recommendation: option A. The decision is about the factory, and option B would make a new claim about the harness that Hari has not made. The cost of option A: a reader loses the old signal that harness code quality is a means, not an end; docs/engineering/ still binds that code either way.

## Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope, including when the old text in "Literal change" does not occur exactly once at its base.
