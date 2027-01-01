# Documentation checks

Install dependencies with `npm ci --ignore-scripts`, then run `npm run check:docs` before every cold review as required by AGENTS.md rule 8. Handle warning dispositions under AGENTS.md "Before opening a pull request" rule 8; warnings remain advisory in CI. A completed scan does not establish that factual claims are correct or that every possible documentation error was checked.

## Contract

The command scans tracked files with a `.md` extension, ignoring case, except third-party skill directories listed in `skills-lock.json` and paths matching `docs/operations/evidence/**/raw/**`. In that pattern, `**` permits zero or more directory segments; path components are case-sensitive. Raw captures are third-party text kept verbatim as evidence, so they must not be edited to clear warnings. Authored Markdown beside a `raw/` directory remains in the scan. Stage a new document before running the command. Markdown is parsed by remark with its GitHub-flavoured Markdown plugin; we do not maintain a Markdown parser.

| Check | Supported input | Finding |
|---|---|---|
| Punctuation | Markdown text nodes and image descriptions (alt text), including headings and table cells | A non-ASCII character in Unicode's punctuation category |
| Local links | Standard Markdown links, images and link definitions | A local target file or heading does not exist, as reported by remark-validate-links |
| Source definitions | A table row whose first cell is exactly `S` followed by digits, or a list item starting `S` followed by digits and a colon | A source ID is defined more than once in a document |
| Source references | A complete `S` followed by digits in a prose text node | No matching source definition in the document, or in the blueprint when the document defines no sources |
| ADR definitions | A level-three heading in `docs/blueprint.md` starting with `ADR-` and three digits | An ADR ID is defined more than once |
| ADR references | A complete `ADR-` followed by three digits in a prose text node | No matching heading in the local blueprint |
| AGENTS.md size | Root `AGENTS.md` file | UTF-8 byte length exceeds 14085 bytes (limit configured in `scripts/docs-rules.mjs` under [#818 decision 7474759357](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/818#issuecomment-7474759357), [#826 decision 7612631237](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7612631237) point 3, and [#826 decision 7893906398](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7893906398)) |
| Ordered list numbering | Ordered Markdown lists in prose | An item's source number differs from its CommonMark rendered number (start plus zero-based index) |

ADR files live in `docs/adr/`. The ADR index in docs/blueprint.md section 4 keeps one level-three heading per ADR, so those headings are the definitions this table names. The level-one heading of an ADR file is a reference, not a definition.

Source IDs are exact: leading zeros are significant. A complete identifier has no adjacent Unicode letter, combining mark, number or underscore within its text node; the same trailing boundary applies to ADR heading definitions. Identifiers must be contiguous within a text node; do not split one identifier across emphasis or other inline markup. Formatting around an entire identifier is supported. A split definition is not registered; an ordinary reference to it is reported as undefined. Detecting malformed definition syntax itself is outside this version's contract.

Code blocks, inline code, HTML and URL destinations are excluded from identifier and punctuation checks. Autolink text and direct link text that exactly equals its parsed destination are also excluded. Reference-style link labels and other direct link labels are prose, including a URL-like label that differs from its destination; the checker does not guess whether a label is a URL. Image descriptions are checked for punctuation only; link and image title attributes are not checked.

Complete source definition table rows and source definition list paragraphs are declarations, not reference sites; their descriptions are not checked for identifier references. ADR heading declarations are also excluded from identifier-reference scans. Punctuation is still checked in declarations. Non-ASCII letters in names and unit symbols are allowed.

Links are checked through unified-engine, the engine used by the remark CLI, so that headings in other Markdown files are included. External URLs are not requested or validated. Plain-text references such as `file.md "Heading"` are not links and are not checked. Undefined Markdown reference labels and HTML links are outside this version's contract.

Single-plan mode (`node scripts/check-docs.mjs --frail --plan <PLAN> --plan-rev <SHA>`) reads the committed UTF-8 blob `<SHA>:<PLAN>` directly from git without checking out the plan branch and runs the same remark and `scripts/docs-rules.mjs` rules on that blob. Cross-file heading resolution still loads linked local Markdown files from the checkout, and findings in those transitively loaded files are never attributed to the plan. Passing `--frail` exits `1` on any warning or error in `<PLAN>`; omitting `--frail` exits `0` on warnings only. CLI, git, or engine errors write a single `check-docs: error:` line to stderr and exit `2`.

## Boundaries

This version does not check dates, unused source definitions, retired-source semantics, ADR body structure, issue/PR numbers or state, other branches, ADR reservations, or the truth of claims. It neither allocates ADR numbers nor coordinates merges. Use normal review for these responsibilities.

The checkout is the input for the default repository-wide scan; single-plan mode reads `<SHA>:<PLAN>` from git and resolves local link targets against the checkout. After installing the locked dependencies, the check needs neither network access nor GitHub credentials. It does not edit files. In default mode, a nonzero exit means the scan could not complete and warnings alone exit successfully; in single-plan `--frail` mode, warnings in the named plan blob exit `1`, while warnings in linked files are ignored. Tests run separately with `npm run test:docs`.

## Rollout and review

The `docs-advisory` workflow runs the same command and the regression tests. It is not a required status check. Warnings do not fail the CI job; authors must still handle warning dispositions before the cold review under AGENTS.md "Before opening a pull request" rule 8. Installation, test and execution failures remain failures.

Assess findings against this contract. Correct a defect within the supported inputs, record a justified follow-up on the issue, or identify an unsupported input. New capabilities require a scope decision. Do not grow the parser or interpret more prose merely to clear another review comment.

Before proposing a blocking check, record examples of mistakes caught and valid documents rejected during normal use in [issue #42](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/42). Hari decides whether that evidence justifies making it required. Current acceptance tests are regression evidence, not proof of future review savings.

## Startup read budgets

The startup read budget check measures how many bytes each session role reads before it starts work, and fails when that number changes without its budget changing too. It exists so that a cut to one governance file cannot move the same text into another file that every role still reads without the number showing it ([issue #821](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/821)).

What it counts:
- A cell is one session role (planning, plan check, implementation, cold review, control session) under one tool (Claude Code, Codex, Antigravity): 15 cells in all.
- Each cell lists the repository files that role loads at startup or is told to read before work: the instruction files a tool loads, the role's skill file, its subagent definition where it has one, and the files the skill's read sentence names (for the cold review, also the rubric's `anything` row in `.agents/skills/repo-review/SKILL.md`). A file is counted whole, even where a role is pointed at one section of it.
- Task-dependent reads are not counted: the issue catch-up, comments, the files a plan changes, blueprint sections, ADRs, review diffs, and files that the "On-demand documentation map" of AGENTS.md loads only when triggered.
- It does not count the skill and subagent descriptions that a tool lists at startup for every skill and agent in the repository; it counts the whole files that a role loads or is told to read.

Where the data lives: the declared reads and the budgets are in the one JSON block of [startup-budgets.md](startup-budgets.md). Each read carries `loading` and `basis`. `loading` is `verified` when a cited source or the tool loading probe shows that the tool loads or reads the whole file, and `assumption` otherwise. `basis` says which source or probe that is.

How it runs:
- `python3 -I scripts/startup-bytes.py measure --rev HEAD` prints the measured value of each cell (`--details` adds one row per file).
- `python3 -I scripts/startup-bytes.py check --rev HEAD` fails when a cell's measured value differs from its budget, in either direction, when a declared file is missing, not a regular file or not UTF-8, or when a skill's read sentence, or the cold-review rubric's `anything` row, names a file that the role's cells do not count. Each failure line says how to fix it.
- The check runs in the required `.NET verification` job, documentation-only changes included, so a failure blocks the merge.

Changing a counted file: a pull request that changes a counted file sets the affected budgets to the new measured values that `measure` reports. A raise is made in the same pull request as the growth, and a cut lowers the budget in the same pull request as the cut ([#826 decision 7580792334](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7580792334) point 5). The first measured values, the tool loading probe and the before-and-after table for the earlier `AGENTS.md` cut are recorded in the pull request that added this check.

This check fails CI from its first version by Hari's decision ([#826 decision 7580792334](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7580792334) point 5), which is the approval that docs/agents/pull-requests.md rule 5 requires for a blocking documentation check; it did not pass through the advisory stage that "Rollout and review" describes.

The tool loading probe is repeated when a tool updates or when the layout of the documentation map changes (point 8 of the same decision). It may change only `loading` and `basis`, never which files a cell counts.

## Evidence and dependencies

[PR #43](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/pull/43) preserves the superseded implementation and review examples. Its punctuation, undefined-identifier and Markdown-context examples informed the regression tests; its custom parser and online coordination code are not carried over.

Direct tool versions and all transitive resolutions are pinned in `package.json` and `package-lock.json`. The installed upstream documentation describes the parser, CLI and local-link behaviour:

- [remark](https://github.com/remarkjs/remark/blob/5017a27db024db6feec85a3e1e19f8d78a485680/packages/remark/readme.md): Markdown parsing.
- [unified-engine](https://github.com/unifiedjs/unified-engine/blob/8c7633c5d082089eec4db58cf4f02b7f3be3c68b/readme.md): advisory warnings, configuration and cross-file processing.
- [remark-gfm](https://github.com/remarkjs/remark-gfm/blob/109972e8a773bf5dac1d6d2da0776557f36971aa/readme.md): GitHub-flavoured Markdown parsing, including tables.
- [remark-validate-links](https://github.com/remarkjs/remark-validate-links/blob/22799a03c5412aab5dd24e70158b1b71ff6ac971/readme.md): local files and headings; cross-file heading checking requires the CLI.
- [unist-util-visit](https://github.com/syntax-tree/unist-util-visit/blob/5d601df684ca7341646d6b57eb0f20fdfe277bc2/readme.md): traversal of parsed nodes.
