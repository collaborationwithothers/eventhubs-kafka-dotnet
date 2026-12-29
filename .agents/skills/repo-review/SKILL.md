---
name: repo-review
description: Cold review of authored changes against repository rules and the originating specification. Use under docs/agents/pull-requests.md rule 8, on code, Terraform, scenarios, workflows or docs.
---

Review the diff as a stranger to it. Read anything in the repository and any cited source, but judge only what the files say, never the author's intent. docs/agents/pull-requests.md rules 5 and 8 own review inputs, completion, scope, budgets and handoff; use their applicable main versions under step 2.

## Steps

Apply docs/agents/factory.md "Outcome responsibility" to this role.

1. Use the supplied task inputs for the review mode and identified revisions under AGENTS.md "Before opening a pull request" rule 8. For a comprehensive review, read the full diff and list every touched file. For a focused review, identify the changes, unresolved findings and affected context in that rule's scope; the full PR is context. Before reading the diff, check the task under docs/agents/pull-requests.md "Evidence before another review", and stop where it says to. If the review scope is empty, report `Findings: diff is empty` and stop.

   For a review with a frozen diff file, start step 2 with one run of `git show origin/main:scripts/review-reading.py | python3 -I - --diff <diff file> --comparison <comparison revision> (--reviewed <reviewed revision> | --staged)` (when the reviewing subagent has no shell tool, the calling session runs this first and passes its output file). That output is starting reading, not a ceiling: it covers the rubric sections, `CLAUDE.md` and `docs/agents/claude-operations.md` when `governance` matches, the decision records to read ("Decision records" below), the ADR index plus filename list (not full ADR texts), touched-section governance `git grep` hits (bounded with rubric documents by `--max-bytes`, falling back to a heading list for documents that do not fit), and per-file pin counts by kind (run `git show origin/main:scripts/pin-search.py | python3 -I - --rev origin/main -- <path>` on files with `hash` or `path` hits; `basename`-only hits are skipped by default); `Cited sections` in "Governance read set" item 2 stays a manual read, and the reviewer opens the linked plan and any other file, ADR, or section a finding needs. If the script fails, fall back to the manual reads in steps 2 to 4.
2. For each file in the applicable review scope, find its rows in the rubric below and read every document and section those rows name. Where the diff changes one of those documents, or this skill, apply its version on `origin/main` (`git show origin/main:<path>`), so a change to those documents cannot weaken the rules it is reviewed against. This does not protect the reviewer itself: a reviewer definition and this skill load from a checkout, not from `origin/main`, so a branch that edits them, including this step, can change the review. Those files are protected paths (the ruleset's required reviewers rule, which `/.*/` in `.github/CODEOWNERS` mirrors; docs/agents/factory-implementation.md "Ruleset"), so such a change reaches `main` only through Hari's merge. If such a document has no `origin/main` version, apply the branch version and say so in the report. The step is done when every file in scope is matched to at least one row.
3. Check the applicable review scope against every rule in those documents. Read the source behind any factual claim (version-pinned where the repository pins one); judge from the source, never from memory.
4. Compare the changes in scope with the originating specification or selected current approved plan revision and recognized later decisions supplied in the task. Read the sources; use docs/agents/factory.md "Item lifecycle" step 3 for authority recognition. For directly authorized governance work without an approved item plan, use the supplied task brief, issue and authorization without inventing plan approval. Identify missing, partial or incorrect requirements and scope creep with source evidence. Check changed and affected verifier predicates against the approved plan test map, actual tests and docs/engineering/dotnet.md "Testing".
5. Check the applicable scope against itself and the rest of the repository: a change in one place that contradicts a rule, ADR, count or cross-reference elsewhere is a finding.

   Then check the tests, in every language. List each behaviour that the diff adds, changes or extends to a new case: each branch, error path, rejection, limit, ordering and output. For each one, in turn:

   1. Name one small break of the code that a reachable input would expose.
   2. Find the assertion that would fail. Read the test's inputs and assertions, not its name. An expected value taken from the code under test proves nothing.
   3. If none would fail, record a gap: the break, the input and the nearest test.

   Report a gap when docs/engineering/dotnet.md "Testing", docs/agents/pull-requests.md "Rules" or the approved plan requires that test. Report any other gap only if it meets the P2 reporting bar. "Report" below sets severity. This check is done when every listed behaviour has a failing assertion or a gap. Report how many behaviours and gaps you listed.
6. Report after completing the applicable scope. Apply every rule from step 2 to every file in that scope and report the specification comparison result. Use docs/agents/pull-requests.md rule 8 for unsafe focus or exhausted budget.

## Rubric

| The diff touches | Apply |
|---|---|
| anything | AGENTS.md: all of GOVERNANCE (scope and deferred items included), "Code Review Rules", writing standards; docs/agents/session-rules.md in full; docs/agents/pull-requests.md in full; the originating specification supplied in the task; the decision records under "Decision records" below |
| `AGENTS.md`, `CLAUDE.md`, `docs/agents/`, `.agents/skills/`, `.claude/`, `.codex/` | AGENTS.md in full; CLAUDE.md in full; docs/agents/claude-operations.md in full; the governance read set ("Governance read set" below) in place of reading all files under `docs/agents/` in full |
| `items/` | docs/agents/factory.md "Outcome responsibility" with its subsections, "Authority reads", "Decision log" and "Item lifecycle"; docs/agents/factory-planning.md in full; docs/agents/factory-control.md "Engineering choices"; docs/agents/factory-implementation.md "Standing approval"; the `plan-pr` skill's "Plan rules" (and `docs/agents/factory-edge-cases.md` / `docs/agents/factory-scenarios.md` if triggered) |
| `docs/engineering/` | each changed document itself |
| .NET code or tests | docs/engineering/dotnet.md |
| Terraform | docs/engineering/terraform.md |
| Kafka client settings | docs/blueprint.md "Workloads (.NET 10, Confluent.Kafka 2.16.0 pinned)": every setting traceable to an inventory item |
| `scenarios/`, `results/` | AGENTS.md verdict integrity |
| `.github/workflows/` | AGENTS.md safety rules 8 and 9 |
| a deterministic check: a `scripts/*.py` or `scripts/*.mjs` script that a workflow or a hook runs, a .NET analyzer setting or rule, or a test under `tests/Parchwell.ArchitectureTests/` | "Prose retirement" below |
| `docs/adr/` | each changed ADR file; the ADR index in docs/blueprint.md section 4 |
| a file that a rule elsewhere in the repository cites by name | the citing rule |

## Decision records

Read in full, from `origin/main`, every record that the reading script lists under `== decision records ==`. This is the least to read: read any other record that a finding needs, and any record that you are unsure about. When the script prints no list, for whatever reason, read every record in `docs/adr/`.

The list comes from `scripts/adr-reading.py` and the links in `docs/adr/review-map.md`, both from `origin/main`. When the diff changes a link, check it against the text of its record.

## Governance read set

Build this set when the review scope touches a file under `AGENTS.md`, `CLAUDE.md`, `docs/agents/`, `.agents/skills/`, `.claude/` or `.codex/`. AGENTS.md, CLAUDE.md and docs/agents/claude-operations.md are read in full under the rubric; this set decides what else is read. A section is the text from a line that starts with `## ` to the next such line or the end of the file, its `###` subsections included. Text before the first such line is the file's preamble.

1. Touched sections. In `AGENTS.md`, `CLAUDE.md` and each Markdown file under `docs/agents/`, every section or preamble that holds a line the diff adds, removes or changes: a removed line is located on the comparison revision and an added line on the reviewed revision. Read each touched section of a Markdown file under `docs/agents/`. Every other touched file under `.agents/skills/`, `.claude/` or `.codex/` is read in full.
2. Cited sections. Every section of a Markdown file under `docs/agents/` that a touched section, or a touched file read in full, names by its heading. A citation that names a `###` subsection, by its heading or its link anchor, brings in the whole `##` section that holds it.
3. Citing sections. Every section of each Markdown file under `docs/agents/`, and every file under `.agents/skills/`, `.claude/` and `.codex/`, that contains a search key below. Read a matching section of those Markdown files; read a matching file under the three directories in full. Find the matches with `git grep -n -F -e <key> <revision> -- docs/agents .agents/skills .claude .codex`, run once with `origin/main` as `<revision>` and once with the reviewed revision, using `--cached` in place of `<revision>` when the reviewed revision is the staged index.

The headings of a touched section are its `## ` heading and the `### ` heading of each subsection that holds a line the diff adds, removes or changes, each taken on the comparison revision and on the reviewed revision. Each heading gives two search keys: the heading cut before the first ` (` and written in double quotes, such as `"Item lifecycle"` or `"Merge rule"`; and the cut heading as a link anchor: `#`, then the cut heading in lower case with each space replaced by `-` and every character other than a letter, digit or `-` removed, such as `#item-lifecycle` or `#deferred-work-in-plans`. A touched line in AGENTS.md "Hard safety rules" adds the key `safety rule`, searched without regard to case: add `-i` to the `git grep` command for that key. A touched line in docs/agents/pull-requests.md "Rules" or docs/agents/session-rules.md "Rules" adds the key `"Before opening a pull request"`, because those rules are cited by the AGENTS.md section that holds their numbers. A key is a fixed string, so it also matches longer text, such as `#rules` inside `#ruleset`; keep such a match, which only adds reads. A preamble has no search key. The search keys of a touched file read in full are its path from the repository root and, for a skill or agent definition, its name: the skill's directory name or the agent file's name without its extension, such as `plan-check`.

Apply items 2 and 3 once, to the touched sections and files only, not to the sections they bring in. When a touched section cannot be located, read that file in full. When a search cannot be run or fails, read docs/agents/factory.md and its split role files under docs/agents/ (`factory-planning.md`, `factory-implementation.md`, `factory-control.md`, `factory-scenarios.md`, `factory-stacked.md`, `factory-merge-autonomy.md`, `factory-edge-cases.md`, `merge-procedure.md`) in full and say so in the report. Rubric row 1 and the row for a file that a rule elsewhere cites by name still apply.

## Prose retirement

Apply this section when the review scope adds or widens a deterministic check: a new check, or a change after which a check rejects an input that it accepted at the comparison revision. A change that only edits a check's messages, or narrows what it rejects, does not widen it. Basis: [#826 decision 7580792334](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7580792334) point 6.

1. Owning rule. For each such check, the owning rule is the section that its failure output names in a `rule` line, at the reviewed revision. Where its output names none, it is the section that the diff, the check's docstring or the supplied plan cites as the rule the check enforces. Read that section.
2. Search. Run `git grep -n -F -e <key> <revision> -- AGENTS.md CLAUDE.md docs/agents docs/engineering .agents/skills .claude .codex` at the reviewed revision, using `--cached` when the reviewed revision is the staged index, once for each key: the check's script or test path from the repository root; each failure code that the change adds or widens (including .NET analyzer diagnostic IDs), except a generic code (`error`, `usage`) that names no rule; and the owning rule's section heading and link anchor, built the same way as "Governance read set" (heading cut before the first ` (`, in double quotes; anchor form `#` plus the cut heading in lower case with spaces replaced by `-` and every character other than a letter, digit or `-` removed). Read each matching paragraph, and the owning rule's section.
3. Copies. A prose copy is a passage outside the owning rule's own statement that tells an agent to do or avoid what the check now rejects. A passage that only names the check or cites the owning rule, without restating what it rejects, is not a copy. Known limit: a passage that rewords a rule without naming the check or citing its section is found only by reading.
4. Finding. Report each prose copy that the reviewed revision leaves in place as one finding. Locate it on the changed line of the check that adds or widens it, because the copy may sit in an unchanged file, and give the copy's `path:line` as evidence. Severity follows "Report" below.
5. Report. List each check this section applied to, each `git grep` command with the number of lines it matched, and each copy found.

## Report

Identify the review mode and reviewed/comparison revisions. State `Report: complete` only after finishing the applicable scope. Summarize specification coverage with source locations, including any missing, partial or incorrect requirement or scope creep.

When the scope has a governance read set, list its touched sections, each `git grep` command run with the number of lines it matched, and every section and file read under "Governance read set".

List each decision record you read, with the reason that the script gives or your own. If none applied, say so with the script's reason.

Each finding's location is a line the diff adds, removes or changes; unchanged files serve only as evidence. One line per finding, most severe first:

`P0|P1|P2  path:line  rule (document and section)  what is wrong  evidence`

`line` is the line number in the file at the reviewed revision. For a removed line, give the line number in the file at the comparison revision, prefixed `-`.

Severity follows AGENTS.md "Code Review Rules". Anything else that breaks a binding rule is P1, except where docs/agents/pull-requests.md "Evidence before another review" sets the severity. Apply AGENTS.md "Code Review Rules" for the P2 reporting bar. The diff does not show pull request labels, so raise a rule that depends on a label as if the label were absent; docs/agents/pull-requests.md rule 8 says how the author handles it.

Apply docs/agents/pull-requests.md rule 8 for the reporting mode of the prose-only P2-correction review.

After the findings, write exactly one result line: `Findings: none at P0 or P1` or `Findings: <n> at P0 or P1`. Below it, list problems you noticed in unchanged lines under `Pre-existing (not blocking):`.
