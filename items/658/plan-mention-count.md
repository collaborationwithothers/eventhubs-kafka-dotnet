Revision: r2

# Mention count contract-grade plan

This plan fixes how `scripts/codex-mention-guard.py` counts the Codex mention, so that two separate occurrences are never merged into one. It is one pull request with two changed files: the script and its test suite. It changes no command form the guard recognises, no failure name and no hook setting.

Issue: [#658](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/658). Base commit: `main` at `7be9c2f5975624f772088596d357728051d1249b`. Every repository citation is read there unless another commit is named. At that commit the script is identical to the one at `60b773e46a39999749647be00172bb99f8468708`, the head that pull request 653 merged.

Terms. "The mention" is the at-sign directly followed by `codex`, in any case (`MENTION` in the script). "As written" is the text before the shell removes quotes and backslashes, or before JSON escapes are decoded. "Value" is the text after that step. A mention is "joined" when it shows only in the value, for example `'@co''dex'`. A "string literal" is one quoted string in a JSON text, a property name included.

## Goal and authority

Outcome read from the issue: the body of issue 658 has neither an `Outcome` nor an `Acceptance criteria` heading, so it is all context (docs/agents/factory.md "Item lifecycle" step 3). This plan reads this outcome from it, for approval to confirm:

1. A shell command that holds a literal mention and, separately, a joined mention in the write counts both (Hari's finding 1: "Deduplicate only when both counts refer to the same source text").
2. A JSON body keeps its raw count and adds newly decoded occurrences "per JSON string", from an `--input` file and from a here-document (Hari's finding 2).
3. The regression that stopped the first fix does not return: a write inside a `bash -c` string whose outer quotes join the mention stays blocked.
4. "This issue fixes the counting only; it is not a licence to harden the shell parser further."

The body also reports two reviewer notes without saying whether to fix them: a nested `bash -c` with a here-document, and a repeated JSON key. This plan reads both as covered, because each is a wrong count that the rules in outcomes 1 and 2 already decide. Neither needs a new command form or a parser change. R3 and R4 say why. One further effect is stated here for approval to confirm: when a `bash -c` string holds a GitHub write, a mention that the outer quotes join counts wherever it is in that string, also in a command that is not the write. On `main` such a mention is not counted.

Authority, in creation order:

- The issue body, created 2026-11-29T15:40:10Z by `haripraghash-bot` (`MEMBER`).
- `ready-for-agent`, applied by `haripraghash` on 2026-12-22T21:26:45Z, and the tool comment "Tool: Claude Code" ([7968305042](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/658#issuecomment-7968305042)).

`scripts/decision-log.py --issue 658` reports no decision or approval on the issue. The body links [decision 7258272002](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/646#issuecomment-7258272002), which moved the fix here and accepted the two findings and the two notes as gaps "at that head". There is no item plan and no parent plan.

Hari approves this plan and merges its pull request: `/scripts/` is in the "Required reviewers" row of docs/agents/factory-implementation.md "Ruleset" and in row H2 of docs/agents/factory-merge-autonomy.md "Merge autonomy", so docs/agents/factory-control.md "Plan approval" condition 2 reserves it to him.

## Scope

Files allowed to change:

1. `scripts/codex-mention-guard.py`
2. `scripts/tests/test_codex_mention_guard.py`

Must not change: every other file, in particular `.claude/settings.json`, `.codex/hooks.json`, `AGENTS.md`, `docs/`, `.github/`, and `scripts/record-cold-review.py`, which has its own mention pattern. This plan file and `items/658/count-differential.py` stay on the plan branch.

Out of scope, each unchanged by this plan: every other gap in the gaps list of [pull request 653](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/653), items 1, 2 and 4 and the last two sentences of item 3; and the two checks that look at the raw command text only, which are the block for `gh` behind another word such as `sudo` and the block for a command that cannot be split into words.

## External contracts

Unchanged: the hook input and output (exit 0 allows; exit 2 blocks with the reason on stderr), the six failure names, the two allowed bodies, the lookup, and the order in which the rules apply. They are stated in [the plan for issue 646](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/9a0182e91e9633ca264140d685ec68734dad1e0c/items/646/plan-codex-mention-guard.md), C3 to C6 and R1 to R16.

Changed: for a Bash call, "Mention count" in C4 of that plan is replaced by C1 below. For an MCP call it stays as it is: string values only, at any depth.

### C1. Mention count of a Bash command

The count is the sum of these four parts:

- (a) the mentions in the command text as written;
- (b) for each counted word, the mentions in its value minus the mentions in the word as written;
- (c) for each file a write reads its body from, the mentions in the file's content as written;
- (d) for each JSON text a write sends with `--input`, whether from a file or from a here-document, the sum over every string literal of the mentions in its decoded value minus the mentions in the literal as written. A text that is not valid JSON adds 0.

A counted word is one of:

- every word of a GitHub write's simple command, leading assignments included;
- the word that `bash -c`, `sh -c` or `zsh -c` (or `-lc`) runs, when at least one GitHub write is found in it, at every level of nesting.

"As written" for a word is measured in the text that the word was read from. For a word inside a `bash -c` string, that is the string the inner shell receives, not the outer command text.

Why the parts never overlap: (a) and (c) count what is written. (b) and (d) add only what one step, quote removal or JSON decoding, newly reveals in one word or one literal. Neither step can hide a mention that is already written in full, because the mention holds no quote, backslash or other character that the step removes. So each difference is 0 or more, and a separate occurrence is never subtracted.

## Requirements

R1. WHEN a command holds a literal mention outside the write and a joined mention in the write, THEN both count (C1 parts a and b). Two or more occurrences never pass as one allowed body.

R2. WHEN a JSON body sent with `--input` holds a literal mention in one string literal and an escaped mention in another, THEN both count (C1 parts a or c, and d). This holds for a file and for a here-document, and for property names as well as values.

R3. WHEN a GitHub write is inside a `bash -c` string, at any level, and the quotes of an outer level join a mention in that string, THEN the mention counts once (C1 part b, second kind of counted word). The mention may be in a word or in a here-document of the inner string. The here-document case is the first reviewer note. It follows from counting the word that carries the inner string; no here-document code changes.

R4. WHEN a JSON object repeats a property name, THEN every occurrence's strings count. This is the second reviewer note. It follows from "per JSON string": Python's `json.loads` "ignores all but the last name-value pair for a given name", so counting its default result skips strings. Which value is taken as the body does not change. Which value GitHub uses for a repeated name is not verified, and this plan does not rely on it.

R5. WHEN a write's only mention is a joined or escaped one and the body's value is an allowed body, THEN it counts once and the existing rules decide, as on `main`.

R6. WHEN a `bash -c` string holds no GitHub write, THEN a mention that only its outer quotes join adds nothing, as on `main`. A mention written in full there still counts under C1 part a.

R7. WHEN the change is made, THEN every comment and docstring in the two files that describes the count or names the plan that holds the test rows is true of the new code. The comment above the current `max(...)` and the docstring of `decoded_mentions` are not true after the change.

Existing tests: no existing test's fixture is expected to be rejected; the 82 existing tests pass unchanged on the planning prototype. If one is rejected all the same, the implementer does exactly one of: (a) change the fixture so it passes the new count, keeping every assertion and the boundary the test exercises; or (b) where invalid input is the test's purpose, keep the input and change the expected values to exactly what C1 produces. The rule never permits removing a case, loosening an assertion or changing a check. The PR implementation notes list each change with the part of C1 that forces it.

## Invariants and safety rules

I1. The guard never allows a command that the script at the base commit blocks. A2 checks this on seeded random commands. The first fix, `e125e9e7d2fefa47e895e39dc7667388a9bbac01`, breaks it.

I2. The guard posts and edits nothing, and its only network call stays the one read-only lookup.

I3. Every comment, pull request description and review reply writes the command names without the at-sign (AGENTS.md hard safety rule 10). The hook is live in these sessions, so a `gh` write whose text holds the mention is blocked.

## Test map

Add these 14 methods to `GuardTest` after `test_X26`. Inputs and expected values are literal and fixed. `MENTION`, `REVIEW`, `assert_block` and `assert_allow` exist in the file. `assert_block` without a third argument also asserts that no lookup ran.

```python
# ---- Rows for the mention count (issue 658)

def test_X27(self):
    command = "echo '%s' && gh pr comment 7 --body '@co''dex review'" % MENTION
    self.assert_block(self.bash(command), "codex-mention-form")

def test_X28(self):
    body = '{"%s": 1, "body": "\\u0040codex review"}' % MENTION
    command = "gh api repos/o/r/issues/5/comments --input in.json"
    self.assert_block(self.bash(command, fake_pr="true", files={"in.json": body}), "codex-mention-form")

def test_X29(self):
    body = '{"%s": 1, "body": "\\u0040codex review"}' % MENTION
    command = "gh api repos/o/r/issues/5/comments --input - <<'EOF'\n%s\nEOF" % body
    self.assert_block(self.bash(command, fake_pr="true"), "codex-mention-form")

def test_X30(self):
    self.assert_block(self.bash("bash -c 'gh issue comment 5 --body @co'\"dex\"' hi'"), "codex-mention-issue")

def test_X31(self):
    self.assert_block(self.bash("bash -c \"gh issue comment 5 --body @co\"dex"), "codex-mention-issue")

def test_X32(self):
    self.assert_block(self.bash("bash -c 'gh pr comment 7 --body @co'\"dex\"' please'"), "codex-mention-form")

def test_X33(self):
    command = "echo '%s' && bash -c 'gh pr comment 7 --body \"@co'\"dex\"' review\"'" % MENTION
    self.assert_block(self.bash(command), "codex-mention-form")

def test_X34(self):
    command = "bash -c 'bash -c \"gh issue comment 5 --body @co'\"dex\"'\"'"
    self.assert_block(self.bash(command), "codex-mention-issue")

def test_X35(self):
    command = "bash -c 'gh issue comment 5 --body-file - <<EOF\nhi @co'\"dex\"'\nEOF'"
    self.assert_block(self.bash(command), "codex-mention-issue")

def test_X36(self):
    body = '{"body": "\\u0040codex hi", "body": "%s"}' % REVIEW
    command = "gh api repos/o/r/issues/5/comments --input in.json"
    self.assert_block(self.bash(command, fake_pr="true", files={"in.json": body}), "codex-mention-form")

def test_X37(self):
    body = '{"\\u0040codex": 1, "body": "hi"}'
    command = "gh api repos/o/r/issues/5/comments --input in.json"
    self.assert_block(self.bash(command, fake_pr="true", files={"in.json": body}), "codex-mention-form")

def test_X38(self):
    command = "bash -c 'gh pr comment 7 --body \"@co'\"dex\"' review\"'"
    self.assert_allow(self.bash(command), 0)

def test_X39(self):
    body = '{"body": "\\u0040codex review"}'
    command = "gh api repos/o/r/issues/5/comments --input in.json"
    self.assert_allow(self.bash(command, fake_pr="true", files={"in.json": body}), 1)

def test_X40(self):
    command = "bash -c 'echo @co'\"dex\" && gh pr comment 7 --body '%s'" % REVIEW
    self.assert_allow(self.bash(command), 0)
```

| Row | Requirement | What it shows | Script at the base commit |
|---|---|---|---|
| X27 | R1 | finding 1: literal elsewhere plus joined in the write | allows |
| X28 | R2 | finding 2, from a file | allows |
| X29 | R2 | finding 2, from a here-document | allows |
| X30, X31, X32 | R3 | the three forms of the regression in [handoff 7256981345](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/653#issuecomment-7256981345) | blocks |
| X33 | R1, R3 | finding 1 with the write inside `bash -c` | allows |
| X34 | R3 | two levels of `bash -c` | blocks |
| X35 | R3 | here-document inside `bash -c` | allows |
| X36 | R4 | repeated property name, escaped mention in the dropped value | allows |
| X37 | R2 | escaped mention in a property name only | allows |
| X38 | R5 | control: one joined review command inside `bash -c` | allows |
| X39 | R5 | control: one escaped review command | allows, 1 lookup |
| X40 | R6 | control: joined mention in a `bash -c` string with no write | allows |

R7 has no test; the cold review checks it by reading.

The planning session ran these rows with the 82 existing tests, in a scratch folder, on three versions of the script (2026-12-22, Python 3.14.6, macOS):

| Version | Result |
|---|---|
| script at the base commit | 7 of 96 fail: X27, X28, X29, X33, X35, X36, X37 |
| first fix `e125e9e7` | 7 of 96 fail: X30, X31, X32, X33, X34, X35, X36 |
| throwaway prototype of C1 | 96 of 96 pass |

The prototype is not a deliverable. It shows that C1 can be met without a parser change.

## Deployment assumptions

None is new. The change uses the Python standard library only. `object_pairs_hook`, one way to meet R4, exists since Python 3.1 (Python "json" page). That the hook loads and `python3` is present are D1 and D2 of the plan for issue 646, which Hari accepted by name in [decision 7254982568](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/646#issuecomment-7254982568).

## Acceptance commands

A1. `python3 -I -m unittest discover -s scripts/tests -p test_codex_mention_guard.py`. Evidence: `Ran 96 tests` and `OK`.

A2. In a scratch folder outside the repository, with `old.py` from `git show 7be9c2f5975624f772088596d357728051d1249b:scripts/codex-mention-guard.py` and `count-differential.py` from `git show origin/claude/658-plan:items/658/count-differential.py` (SHA-256 `cb4cb904ba4e23ae9fbf7fb05f7e2658238cef6e960d72b1db77cf6646868427`): `python3 -I count-differential.py old.py <checkout>/scripts/codex-mention-guard.py --seed N` for N = 1, 2, 3 and 4. Evidence: each run prints `old blocks, new allows: 0` and exits 0. The runs are independent and can run at the same time. The planning session's prototype gave 0 on all four seeds; the first fix gave 90 on seed 1.

A3. The new test file against the script at the base commit, in a scratch folder with the same layout. Evidence: exactly X27, X28, X29, X33, X35, X36 and X37 fail, so the new rows test the change.

A4. `git diff --name-only origin/main...HEAD`, after `git fetch origin main`. Evidence: exactly the two files in "Scope".

Hosted CI does not run this test file (see "Deferred work"), so the pull request description carries the output of A1 to A3.

Size estimate (estimate, 2026-12-22; basis: line diffs of the prototype and of its test file): about 35 changed lines in the script and 60 in the tests, 2 files. Comments and docstrings add to it.

## Plan-check questions

(a) Effort that scales with an unknown number: none. A2 is fixed at four runs of 10000 cases.

(b) Stricter or broader than the issue: three places. The two reviewer notes are fixed as a result of C1 (R3, R4), which the outcome above states for approval to confirm. An escaped mention in a property name alone now counts (X37); the issue's rule is "per JSON string", and a literal one there already counts on `main`. A mention that outer quotes join in a command beside the write, in the same `bash -c` string, now counts (C1 part b, R3); the outcome above states it for approval to confirm. R6 keeps one case exactly as it is on `main`.

(c) Tests that depend on code or behaviour outside `main` and the pull request: none. A2's script is on the plan branch, pinned by hash.

(d) Routes:

- The hook entries call the script by path and read only its exit code and stderr: `.claude/settings.json:86-93`, `.codex/hooks.json:4-15`. The path, exit codes and messages do not change.
- The required checks are `.NET verification`, `Lifecycle verification` and `Codex review gate` (branch rules of `main`, read through the REST route `rules/branches/main` on 2026-12-22). `.github/workflows/dotnet-verification.yml:234-441` defines the three jobs. No step names either changed file, and `scripts/pin-search.py` finds no hash of either file. Pull request 653 added the same two files, and its description records that hosted CI passed on its final head.
- `Codex review gate` also depends on Codex's findings, which are a judgement and not a route.

(e) Inputs of the check the plan changes. The check is the comparison of the count with 1 and of the body with the allowed bodies. The allowed bodies and the limit of 1 are constants in the script. The count is read from the call being judged, which is the thing measured and not an expected value. No rule or shape is chosen from the judged data.

(f) none. The plan moves no rule text.

## Deferred work

Running this test file in hosted CI. It is optional and not on the verdict path. The plan for issue 646 already deferred it as a workflow change outside that issue. Evidence: `.github/workflows/dotnet-verification.yml` runs other `scripts/tests` files by name and not this one. Responsible: a later issue, if Hari wants one. Until then A1 is the check. It blocks no gate.

## Sources

- Issue 658, decision 7258272002, handoff 7256981345, and the gaps list of pull request 653, linked above.
- `e125e9e7d2fefa47e895e39dc7667388a9bbac01` on `claude/646-codex-mention-guard-wip`: the first fix.
- GNU Bash Reference Manual 5.3, "Quote Removal" (https://www.gnu.org/software/bash/manual/html_node/Quote-Removal.html, read 2026-12-22): "all unquoted occurrences of the characters" backslash, single quote and double quote "that did not result from one of the above expansions are removed". "Invoking Bash" (https://www.gnu.org/software/bash/manual/html_node/Invoking-Bash.html, read 2026-12-22), `-c`: "Read and execute commands from the first non-option argument command_string, then exit."
- Python "json" page (https://docs.python.org/3/library/json.html, read 2026-12-22), "Repeated Names Within an Object": "By default, this module does not raise an exception; instead, it ignores all but the last name-value pair for a given name", and "The object_pairs_hook parameter can be used to alter this behavior."

The plan relies on no Kafka, librdkafka, Confluent.Kafka or Event Hubs behaviour.

## Reading list

```reading-list
base 7be9c2f5975624f772088596d357728051d1249b
change scripts/codex-mention-guard.py
change scripts/tests/test_codex_mention_guard.py
section scripts/codex-mention-guard.py symbol Word
section scripts/codex-mention-guard.py symbol read_word
section scripts/codex-mention-guard.py symbol Scan
section scripts/codex-mention-guard.py symbol scan_command
section scripts/codex-mention-guard.py symbol json_body
section scripts/codex-mention-guard.py symbol decoded_mentions
section scripts/codex-mention-guard.py symbol resolve_write
section scripts/codex-mention-guard.py symbol decide_write
section scripts/codex-mention-guard.py symbol strings_in
section scripts/codex-mention-guard.py symbol decide_mcp
section scripts/codex-mention-guard.py symbol decide_bash
section scripts/tests/test_codex_mention_guard.py lines 1-115
section scripts/tests/test_codex_mention_guard.py lines 440-500
section scripts/record-cold-review.py lines 50-56
section .claude/settings.json lines 84-95
section .codex/hooks.json lines 1-17
section .github/workflows/dotnet-verification.yml lines 234-441
section scripts/decision-log.py lines 1-20
section scripts/pin-search.py lines 1-20
section AGENTS.md heading Hard safety rules
section docs/agents/factory.md heading Item lifecycle
section docs/agents/factory-implementation.md heading Ruleset
section docs/agents/factory-merge-autonomy.md heading Merge autonomy
section docs/agents/factory-control.md heading Plan approval
```

## Open questions for Hari

None.

## Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract, a requirement or the scope: for example C1, a test row's input or expected value, a failure name, or a third file. It does not fix another gap it finds in the shell parser; it records the gap in the pull request description.
