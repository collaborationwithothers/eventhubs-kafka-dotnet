# Contract-grade plan: plan-check-reading-tools (issue #827)

This plan builds the three tools that #827 decision 7587253287 point 7 builds first: a script estimate of what a plan check must read (in `scripts/factory-baseline.py`), a section extractor and a pin search (two new scripts), and a compact plain-text output for `scripts/issue-context.py`. They are three independent pull requests that can be built and reviewed at the same time. No rule, skill or `docs/` file changes; the plan-check rule changes of decision points 3 to 5 come later, after these scripts exist and the before-measurement is recorded.

## Goal and authority

- **Issue:** #827, "Keep contract-grade plans concise ...".
- **Set name:** `plan-check-reading-tools`, an ordered set of three pull requests under docs/agents/factory.md "Item lifecycle" step 3 "Split by scope":
  1. `reading-estimate`: the measurement of decision point 2.
  2. `section-and-pin-scripts`: the two scripts of decision point 3.
  3. `compact-catchup`: the compact output of decision point 6.
  The order is a reading order only. No pull request depends on another; each is built from `main` and merges green on its own.
- **Base commit:** `main` at `3cbc5048b580935e45b7c8d391398a7ff856d99d`. Revision 3 moved the base from `bcc55c12936dc4d8ce0c722a16c29f4fb8801651`; between them `main` gained the startup read budget steps of issue 821 (`.github/workflows/dotnet-verification.yml` lines 324-327, the workflow hash, and two step-order assertions in `scripts/tests/test_docs_skip_gate.py`). B-E9, B-E10 and the route answers below are re-read at the new base.
- **Authorities, in creation order** (catch-up by `scripts/issue-context.py catchup --issue 827 --role planning`, exit 0, and `scripts/decision-log.py --issue 827`, exit 0, both on 2026-12-10):
  1. Issue body (author `haripraghash-bot`, `MEMBER`, `updated_at` 2026-12-10T13:16:01Z). A proposal; it authorizes nothing on its own.
  2. [Decision 7587253287](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/827#issuecomment-7587253287) (2026-12-10T13:16:00Z, `haripraghash-bot`, Hari's words from chat). Points 2, 3 (the two scripts only), 6 and 7 bind this plan. Point 3 rejects an LLM reader subagent. Points 3 (rule part), 4 and 5 are out of scope. No `Confirmation: thumbs-up required` line; none is needed (no `parchwell-scenarios` run).
  3. Linked and adopted by that decision: [#827 feasibility comment 7513030590](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/827#issuecomment-7513030590) (point 6, "as ... describes") and [#826 decision 7580792334](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/826#issuecomment-7580792334) (cited for approach; its points do not change this plan's scope).
  4. [Decision 7592792497](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/827#issuecomment-7592792497) (2026-12-10T16:25:58Z, `haripraghash-bot`, Hari's words from chat), answering [handoff 7588119705](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/827#issuecomment-7588119705) on Revision 2. Point 1: a tree-route HTTP 422 maps to `unavailable` / `commit_not_found` and the run continues (A-E2, A-E3, A-E8, A-R3, D1). Point 2: the before-measurement `Deferred work` entry, with its values. Point 3: the Braintrust spot-check is report-only. It adopts check 7588095436 findings 4, 5 and 6, applied in this revision (route answer (d), the Braintrust citation, and C-E3's empty `tool_lines` line). Read by `scripts/issue-context.py refresh --authority-comment 7592792497`, exit 0; the issue body is unchanged since Revision 2.
- **Coordination with #854.** `scripts/factory-baseline.py` is also the planned home of #854 phase 1 (per-layer catch rate). Read on 2026-12-10: [decision 7566034759](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/854#issuecomment-7566034759) approves phase 1 as one new metric group in that script; [decision 7576637482](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/854#issuecomment-7576637482) rejects plan Revision 2 (`items/854/plan-per-layer-catch-rate.md` at `78266c3d3e4f9192df26e96244e1bb6cae7092d6`) and orders instrumentation first; [decision 7577111693](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/854#issuecomment-7577111693) lets phase 1 be re-planned once that instrumentation merges, and says phase 1 counts plan checks from their existing `## Plan check` comments. The instrumentation merged as `fb1cbb42` (issue 861). No phase 1 plan revision after Revision 2 exists on #854 (comment list read 2026-12-10, newest comment 7577111693). Revision 2 adds `summary.per_layer_catch_rate`, a Markdown section between `## Codex P0/P1 findings and dispositions` and `## Repo-wide post_merge_escapes`, and changes `select_merged_prs`. Pull request 1 therefore stays out of all three places (invariant I3) and pins its own keys, which a later #854 plan may read but must not rename. Only textual merge conflicts can arise; their resolution is in "External contracts" A-E5.
- **Merge authority.** Every pull request changes `scripts/` (class H2), and pull request 2 also changes `.github/workflows/`; all are Hari-only paths, so Hari merges each. Implementer: Claude Code (no tool-naming comment on #827; AGENTS.md "Implementer and reviewer").

## Scope

| Pull request | Files allowed to change | Size estimate |
|---|---|---|
| 1 `reading-estimate` | `scripts/factory-baseline.py`, `scripts/tests/test_factory_baseline.py` | 2 files, about 300 to 420 changed lines |
| 2 `section-and-pin-scripts` | new `scripts/doc-section.py`, new `scripts/pin-search.py`, new `scripts/tests/test_doc_section.py`, new `scripts/tests/test_pin_search.py`, `.github/workflows/dotnet-verification.yml` (one step), `infra/scripts/phase/tests/test_workflow.py` (hash and its comment) | 6 files, about 650 to 900 changed lines |
| 3 `compact-catchup` | `scripts/issue-context.py`, `scripts/tests/test_issue_context.py` | 2 files, about 200 to 320 changed lines |

Size estimates: estimate, 2026-12-10, basis: the sizes of `scripts/factory-baseline.py` (1,065 lines), `scripts/record-cold-review.py` and their tests at the base commit, and the 6-file precedent `fb1cbb42`. Size is reported, not enforced.

Paths that must not change, in every pull request: `AGENTS.md`, `CLAUDE.md`, `docs/`, `.agents/`, `.claude/`, `.codex/`, `.github/` (except the one step in pull request 2), `skills-lock.json`, `src/`, `tests/`, `scenarios/`, `results/`, `charts/`, `infra/` (except the hash line and its comment in pull request 2), every file another pull request of this set owns, and the files that `scripts/startup-bytes.py` counts (issue 821, merged at the base; `docs/engineering/startup-budgets.md` lists them, all under the paths above, so no pull request here changes a startup budget). No pull request adds documentation prose; each script documents itself through `--help`.

## External contracts

### Pull request 1: `reading-estimate`

- **A-E1. CLI unchanged.** Every flag, default, bound, exit code and error prefix of `scripts/factory-baseline.py` stays as at the base commit (lines 85-108, 1046-1062). `"schema": "factory-baseline-v1"` stays; the change only adds keys. The script stays read-only, standard library only, `python3 -I` safe, REST only through `gh api` with no `--paginate` and no GraphQL.
- **A-E2. New REST routes.** Only these two, each called at most once per distinct value and cached for the run:
  - `repos/{repo}/git/trees/{commit}?recursive=1`, once per distinct plan commit; `allow_404=True`, and in addition a failure whose stderr matches `HTTP_422_RE = re.compile(rb"(?m)^gh: [^\r\n]* \(HTTP 422\)\r?$")` is treated as not found (GitHub answers 422 for a SHA it does not hold, D1). This 422 rule applies to the tree route only.
  - `repos/{repo}/git/blobs/{blob_sha}`, once per distinct plan blob; `allow_404=True`.
- **A-E3. Per-check record.** For each issue in `issues[]`, the plan checks are exactly the trusted comments already counted by `plan_checks_count` (heading starts `## Plan check`), in their API order. Each gets one record:

  | Key | Type | Value |
  |---|---|---|
  | `comment_id` | int | the comment `id` |
  | `created_at` | str | the comment `created_at` |
  | `plan_path` | str or null | from the locator rule A-E4 |
  | `plan_commit` | str or null | from the locator rule A-E4, lowercase |
  | `status` | str | `measured`, `unresolved` or `unavailable` |
  | `reason` | str or null | null when `measured`; otherwise one of the literal reasons below |
  | `plan_bytes` | int or null | `size` of the plan path's blob entry in the tree |
  | `cited_files` | list of str or null | the counted cited paths, sorted ascending by Python string order |
  | `cited_files_bytes` | int or null | sum of the tree `size` of each path in `cited_files` |
  | `required_reading_bytes` | int or null | `plan_bytes + cited_files_bytes` |

  Literal reasons: `no_plan_file_and_commit_in_check_comment` (`unresolved`); `commit_not_found` (tree route 404 or 422), `tree_truncated` (tree payload `truncated` is `true`), `plan_file_not_in_tree` (no blob entry at `plan_path`), `plan_blob_not_found` (blob route 404), `plan_file_not_utf8` (decoded bytes are not valid UTF-8) (all `unavailable`). For `unresolved` and `unavailable`, every key from `plan_bytes` on is null.
- **A-E4. Locator rule.** Let PATH be `items/[0-9]+/[A-Za-z0-9._/-]+\.md` and SHA be `(?<![0-9A-Fa-f])[0-9A-Fa-f]{40}(?![0-9A-Fa-f])`. Scan the check comment body line by line, in order. For each line L with a PATH match (the first one on L):
  1. if a SHA match lies after the end of that PATH match on L, the first such SHA is the commit;
  2. else, if the next line contains `commit` (case-insensitive) and a SHA match, the first SHA on that next line is the commit;
  3. else, go on to the next line with a PATH match.
  The first line that yields a commit gives `plan_path` (its PATH match) and `plan_commit`. No such line: `unresolved`. A 39- or 41-character hex run is not a SHA. Basis: of 95 trusted `## Plan check` comments posted 2026-12-06 to 2026-12-10, 67 put path and SHA on one line and 14 put `Commit:` on the next line (plan check 7587796323, finding 1; the #826 checks use the second layout).
- **A-E5. Citation rule.** On the plan text (blob `content`, base64 per `encoding: "base64"`, decoded as UTF-8):
  1. For each match of `https://github\.com/{repo}/(?:blob|tree)/[^/\s]+/([^\s)\]"'<>#?]+)`, the group is a candidate.
  2. Every maximal run of `[A-Za-z0-9._/-]+` in the text is a candidate.
  3. Normalize each candidate: remove leading `./` and leading `/` (repeated), then trailing `.`, `,`, `;` and `:` (repeated).
  4. A normalized candidate is counted when it equals the `path` of an entry with `"type": "blob"` in the tree, and is not `plan_path`. Each path counts once.
  Not counted, by this rule: directories, globs, bare basenames that are not repository-root paths, files absent at the plan commit (including files the plan creates), issue comments, decisions and external sources. The label in A-E6 states this.
- **A-E6. Per-issue and summary keys.** Each `issues[]` item gains `plan_check_reading`:
  - `plan_checks`: the A-E3 records.
  - `plan_check_rounds`: int, equal to `plan_checks_count`.
  - `measured_checks`: int.
  - `required_reading_bytes_total`: int, the sum of `required_reading_bytes` over its checks, when it has at least one check and every check is `measured`; otherwise null.

  `summary` gains `plan_check_reading`:
  - `label`: the literal `estimate of required reading, not observed reading: UTF-8 bytes of each checked plan file plus every repository file it names by full path, at the checked commit; excludes directories, issue comments and external sources`.
  - `items_with_plan_checks`, `plan_checks_total`, `plan_checks_measured`, `plan_checks_unresolved`, `plan_checks_unavailable`: ints.
  - `required_reading_bytes_per_check`: `summary_stats` over measured checks.
  - `required_reading_bytes_per_item`: `summary_stats` over non-null `required_reading_bytes_total` values.
  - `plan_check_rounds_per_item`: `summary_stats` over `plan_check_rounds` of items with at least one check.
- **A-E7. Markdown.** One new section, placed directly after the `## Plan weight (linked items)` table and before `## Codex P0/P1 findings and dispositions`:

  ```text
  ## Plan-check required reading (estimate)

  - <label>
  - Plan checks: `<total>` (measured `<m>`, unresolved `<u>`, unavailable `<a>`) across `<items>` items

  | Metric | count | median | p90 | mean | min | max |
  |---|---:|---:|---:|---:|---:|---:|
  | Required reading per check (bytes) | ... |
  | Required reading per item (bytes) | ... |
  | Plan-check rounds per item | ... |
  ```

  Cells use the existing `fmt_val`. Output stays ASCII (existing check at line 1041).
- **A-E8. Failures.** A failure of a new route other than a tree-route 404 or 422 or a blob-route 404, a non-object payload, a tree without a `tree` list, a tree entry whose `path` is not a string or whose `size` (for `"type": "blob"`) is not an int of 0 or more, a `truncated` value that is not a bool, a blob whose `encoding` is not `"base64"`, or whose `content` is not a string, or whose `content` with every `\n` removed fails `base64.b64decode(..., validate=True)`: `RuntimeFailure`, exit 3, stderr prefix `factory-baseline: error: `.

### Pull request 2: `section-and-pin-scripts`

Both scripts: Python 3.12 standard library only, read-only, safe under `python3 -I`, no network. Exit 0 on success, 1 for "no such section" or an ambiguous heading, 2 for a usage error, 3 for a read failure. Every error goes to stderr with the prefix `doc-section: error: ` or `pin-search: error: `; stdout is empty on exit 1 to 3.

- **B-E1. `scripts/doc-section.py` CLI.** `python3 -I scripts/doc-section.py FILE (--heading TEXT | --line N | --lines A-B | --symbol NAME | --list) [--rev REV]`. Exactly one selector. `FILE` is a repository-relative path. Without `--rev` the file is read from the working tree; with `--rev` it is read as `git show <sha>:<FILE>` after `git rev-parse --verify <REV>^{commit}` (unresolvable: exit 2). A missing or non-UTF-8 file: exit 3.
- **B-E2. Markdown sections** (files ending `.md`). A heading is a line matching `^(#{1,6})[ \t]+(.+?)[ \t]*#*[ \t]*$` outside a fenced block; a fence opens or closes on a line whose stripped text starts with three backticks or three tildes. A heading's section runs from its line to the line before the next heading of the same or a smaller level, or to the end of the file. `--heading TEXT` matches the heading text exactly (after the regex), case-sensitive; zero matches or more than one: exit 1, stderr lists each candidate heading with its line number. `--line N`: the section of the nearest heading at or above line N; lines before the first heading form a section titled `(preamble)`. `--list`: one line per heading, `<start>-<end>\t<hashes> <text>`.
- **B-E3. Python symbols** (files ending `.py`). `--symbol NAME` selects the class or function whose dotted qualified name (for example `FactoryBaselineTests.test_cli_bounds`) equals `NAME`, from `ast`; its range runs from its first decorator line, or its `def`/`class` line, to its `end_lineno`. `--line N` selects the innermost function or class containing line N; none: exit 1. Zero or several `--symbol` matches: exit 1 with candidates. `--list` for `.py`: one line per class or function, `<start>-<end>\t<qualified name>`.
- **B-E4. Any file.** `--lines A-B` with 1 <= A <= B <= the file's line count, else exit 2. `--heading` on a non-`.md` file, `--symbol` on a non-`.py` file, or `--line` or `--list` on a file that is neither: exit 2.
- **B-E5. Section output.** First line: `== <FILE> lines <start>-<end> (<source>) ==`, where `<source>` is `worktree` or the resolved 40-character SHA. Then one line per source line: `<line number>\t<line text>`, the text verbatim (no stripping, tabs kept). Output ends with a newline.
- **B-E6. `scripts/pin-search.py` CLI.** `python3 -I scripts/pin-search.py [--rev REV] [--max-lines N] PATH [PATH ...]`. `--rev` defaults to `HEAD`; `--max-lines` defaults to 200, range 1 to 10000. Each `PATH` is repository-relative. The search covers every file tracked at `REV` (`git grep` on the commit, binary files skipped with `-I`), except the `PATH` itself.
- **B-E7. Pin kinds**, in this order, each a fixed-string search:
  1. `path`: the `PATH` string.
  2. `basename`: the last path segment, counted only where the characters before and after the hit are not in `[A-Za-z0-9._-]` (start and end of line count as boundaries); lines already reported as `path` hits for this `PATH` are not repeated.
  3. `sha256`: the lowercase SHA-256 hex digest of the file's bytes at `REV`, matched case-insensitively.
  4. `git-blob`: the file's 40-character git blob id at `REV` (`git rev-parse REV:PATH`), matched case-insensitively.
  A `PATH` absent at `REV` (a file the plan will create): kinds 3 and 4 are skipped and its summary says `absent`.
- **B-E8. Pin output.** For each `PATH` in argument order: hit lines sorted by kind order, then file, then line number, each `<PATH>\t<kind>\t<file>:<line>\t<line text>`, the text verbatim. When a kind has more than `--max-lines` hits for a `PATH`, the first `--max-lines` are printed, then `<PATH>\t<kind>\ttruncated\t<count not printed>`. Then one summary line: `<PATH>\tsummary\t<present|absent>\t<distinct files with any hit> files\t<total hits> hits`. Counts include truncated hits. A path with no hits prints only its summary with `0 files` and `0 hits`. Exit 0 whether or not there are hits.
- **B-E9. CI steps.** In job `dotnet-verification` of `.github/workflows/dotnet-verification.yml`, directly after the step `Test the docs skip gate` and before `Install pinned offline tools`, these two steps, in this order, with no `if:`:

  ```yaml
      - name: Test the section extractor
        run: python3 -I -m unittest discover -s scripts/tests -p test_doc_section.py -v
      - name: Test the pin search
        run: python3 -I -m unittest discover -s scripts/tests -p test_pin_search.py -v
  ```

  No test at the base commit pins the pair `Test the docs skip gate` / `Install pinned offline tools` (search `git grep -n "docs skip gate\|Install pinned offline tools\|index(\"Test the" -- scripts/tests infra/scripts tests/Parchwell.Verifier.Tests/Mutation` at the base commit: hits `infra/scripts/phase/tests/test_workflow.py:865` (a comment), `scripts/tests/test_docs_skip_gate.py:275,285,286,288`, `scripts/tests/test_gate_route.py:406`, `scripts/tests/test_mutation_gate_inputs.py:644` and `scripts/tests/test_run_mutation_tests.py:237`; none pins the step after `Test the docs skip gate` or the step before `Install pinned offline tools`).
- **B-E10. Workflow hash pin.** `infra/scripts/phase/tests/test_workflow.py:870` pins the SHA-256 of `.github/workflows/dotnet-verification.yml` (`39a2dc5ebf0107899f1ac4b4e04973dafbe2a47cf9f5abbfd195b515562b0f00` at the base commit, which equals the SHA-256 of the file there; the comment at line 865 ends with "the startup read budget steps of issue #821."), checked by `test_all_preexisting_workflows_unchanged` (lines 1001-1003). Set it to the SHA-256 of the changed workflow, and append `, and the section extractor and pin search tests of issue #827` before the final period of the comment at line 865, as `fb1cbb42` (issue 861) did.

### Pull request 3: `compact-catchup`

- **C-E1. Flag.** `catchup` and `refresh` each accept `--format {json,compact}`, default `json`. Any other value: exit 2, `issue-context: invalid input`, empty stdout (existing `Parser.error`, line 64).
- **C-E2. Unchanged by format.** The snapshot file bytes, the exit codes, stderr, the read and refresh logic, and the JSON report are the same for both formats. With `--format json` or no flag, stdout is byte-for-byte the base behaviour: `json.dumps(report, ensure_ascii=False) + "\n"`. On exit 2 or 3, stdout is empty in both formats. The snapshot is written before stdout, as now (lines 862-871).
- **C-E3. Compact text.** UTF-8, lines joined by `\n`, ending with `\n`. Built only from the same `report` object. In this order:

  ```text
  issue-context compact v1
  issue: <issue>
  role: <role>
  complete: <true|false>
  snapshot: <snapshot>
  reread_authority: <true|false>
  notice: <notice>
  issues:
    #<number> updated <updated_at> by <login> (<id> <type>) <author_association> <trust>
  comments:
    <id> #<issue> created <created_at> updated <updated_at> by <login> (<id> <type>) <author_association> <trust>
  events:
    #<issue> <id> <event> <label> <created_at> by <login|none>
  candidates:
    <id> #<issue> <kind> heading=<heading>
      plan_links=<a,b|none> revisions=<...|none> commit_shas=<...|none> comment_links=<...|none>
      tool_line: <line>            (one line per tool_lines entry; when tool_lines is empty, exactly one line `      tool_line: none`, six spaces)
  confirmations:
    <id> required=<true|false> status=<status> reaction=<reaction_id|none> at=<reaction_created_at|none>
  changes:
    <kind> #<issue> <id|none>
  reads:
  === read #<issue> <id|issue> <reason> bytes=<UTF-8 byte length of body|null> ===
  <body verbatim>
  === end read #<issue> <id|issue> ===
  ```

  Each list section prints its rows in report array order, or the single line `  none` when empty. A null body prints its header with `bytes=null` followed directly by the end line. A non-null body is printed exactly, then a newline, then the end line; `bytes=` lets a reader find the end even when a body contains the end line's text. List values join with `,`. `<login>`, `<id>` and `<type>` come from each row's `user` (or `actor`) object. Any null value in a row (including `author_association` and `user` fields) prints as `none`.

## Requirements

### Pull request 1

- **A-R1.** WHEN an issue has a `## Plan check` comment whose locator line gives a path and SHA, the tree has a blob at the path, and the blob decodes, THEN its record is `measured` with A-E3 values from A-E5.
- **A-R2.** WHEN a check comment has no locator line under A-E4, THEN its record is `unresolved` with reason `no_plan_file_and_commit_in_check_comment`, and no new route is called for it.
- **A-R3.** WHEN the tree route returns 404 or 422, or `truncated` is true, or the path has no blob entry, or the blob route returns 404, or the content is not UTF-8, THEN the record is `unavailable` with the matching A-E3 reason and the run exits 0.
- **A-R4.** WHEN a payload fails A-E8, THEN exit 3 with the prefix and empty stdout.
- **A-R5.** WHEN two checks name the same commit, or two commits share the plan blob, THEN each route is called once (A-E2).
- **A-R6.** WHEN the run ends, THEN `issues[].plan_check_reading` and `summary.plan_check_reading` hold the A-E6 values, `len(plan_checks) == plan_checks_count` for every issue, and every key the base commit produces is unchanged in name and value.
- **A-R7.** WHEN `--format markdown`, THEN the A-E7 section appears in the A-E7 position and the output is ASCII.

### Pull request 2

- **B-R1.** WHEN `doc-section.py` runs with a selector that matches one section, THEN stdout is exactly the B-E5 output and exit is 0.
- **B-R2.** WHEN a Markdown heading appears inside a fenced block, THEN it is not a heading for any selector.
- **B-R3.** WHEN `--heading` or `--symbol` matches zero or several, or `--line` falls in no Python function or class, THEN exit 1 with candidates on stderr and empty stdout.
- **B-R4.** WHEN selectors are missing or combined, the file type does not fit the selector (B-E4), `--lines` is out of range, or `--rev` does not resolve, THEN exit 2. WHEN the file is missing at the source or not UTF-8, THEN exit 3.
- **B-R5.** WHEN `pin-search.py` runs, THEN its stdout is exactly B-E8 for the B-E7 kinds, never lists the searched file itself, and exits 0 with or without hits.
- **B-R6.** WHEN a kind exceeds `--max-lines`, THEN the truncation line appears and the summary counts every hit.
- **B-R7.** WHEN `--max-lines` is out of range or `--rev` does not resolve, THEN exit 2; WHEN `git grep` fails for another reason, THEN exit 3.
- **B-R8.** WHEN the CI job runs, THEN the B-E9 steps run both test files, and `test_workflow.py` passes with the B-E10 hash.

### Pull request 3

- **C-R1.** WHEN `--format` is absent or `json`, THEN stdout equals the base behaviour byte for byte.
- **C-R2.** WHEN `--format compact`, THEN stdout is C-E3 built from the same report, and the snapshot file equals the one a `--format json` run writes for the same inputs.
- **C-R3.** WHEN a snapshot written by a compact run is refreshed with `--format json`, THEN the refresh succeeds and its report has the same schema and values as refreshing the JSON-mode snapshot.
- **C-R4.** WHEN input is invalid (exit 2) or a read is incomplete (exit 3), THEN stdout is empty and stderr is the existing message, in both formats.

## Invariants and safety rules

- **I1.** No script writes to GitHub, and no script except `issue-context.py` (its existing snapshot) writes to disk. No Azure, no secrets, no workflow trigger change (AGENTS.md hard safety rules 3, 7 and 8).
- **I2.** No LLM, subagent or network call inside `doc-section.py` or `pin-search.py` (decision 7587253287 point 3).
- **I3.** Pull request 1 does not change `select_merged_prs`, any existing key of the report, any existing Markdown section, or the region between `## Codex P0/P1 findings and dispositions` and `## Repo-wide post_merge_escapes`, so that #854 phase 1 can add its group without changing this one.
- **I4.** No pull request edits a file another pull request of this set owns.
- **I5. Standing fixture rule** (plan-pr "Plan rules" rule 2). When an existing test's fixture is rejected by a new check, the implementer does exactly one of: (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce. The rule never permits removing a case, loosening an assertion or changing a check. The PR implementation notes list each change with the check that forces it; the cold review and Codex review check each listed change. At the base commit the only existing `## Plan check` fixture body in `scripts/tests/test_factory_baseline.py` (line 518) is `## Plan check\n\nBlocking findings: none`, which A-E4 makes `unresolved` with no new route call, so no existing fixture is expected to change.
- **I6. Rebase after another merge.** If #821's pull request, or pull request 2 of this set against another workflow change, merges first, the later pull request rebases, recomputes the B-E10 hash from its own resulting workflow bytes, keeps both comment phrases, and keeps every step either change adds.

## Test map

All tests are offline: `factory-baseline` tests use the existing fake `gh` and temporary git repository (`scripts/tests/test_factory_baseline.py:22-46,90-190`); pull request 2 tests build a temporary git repository; `issue-context` tests use the existing fakes of `scripts/tests/test_issue_context.py`.

| Requirement | Test | Inputs | Literal expected values |
|---|---|---|---|
| A-R1, A-R5, A-R6 | `test_plan_check_reading_measured` | One merged PR linked to issue 10. Issue 10 has two trusted `## Plan check` comments naming commit `<C>` = `"a" * 40`: the first with the one line ``Plan file: `items/10/plan-x.md` at commit `<C>` ``, the second with ``Plan file: `items/10/plan-x.md` `` and on the next line ``Commit: `<C>` ``. The blob payload's `content` is `base64.encodebytes(plan text)` (line breaks every 76 characters, as GitHub's content has line breaks). Tree at `<C>`: blobs `items/10/plan-x.md` size 400, `AGENTS.md` size 1000, `scripts/x.py` size 250, `docs/a.md` size 50; tree `docs/adr`. Plan text: `See AGENTS.md. Edit ./scripts/x.py:12 and /scripts/x.py; read https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/main/docs/a.md#L3, docs/adr/ and missing/file.py.` | Each record: `status` `measured`, `plan_bytes` 400, `cited_files` `["AGENTS.md", "docs/a.md", "scripts/x.py"]`, `cited_files_bytes` 1300, `required_reading_bytes` 1700. Item: `plan_check_rounds` 2, `measured_checks` 2, `required_reading_bytes_total` 3400. Tree route and blob route each called exactly once. `summary.plan_check_reading.required_reading_bytes_per_check` `{"count": 2, "median": 1700.0, "p90": 1700.0, "mean": 1700.0, "min": 1700.0, "max": 1700.0}`. |
| A-R5 | `test_plan_check_reading_shared_blob` | One merged PR linked to issue 10; two trusted `## Plan check` comments naming `items/10/plan-x.md` at commits `"a" * 40` and `"b" * 40`; both trees hold `items/10/plan-x.md` with the same blob `sha` and size 400 and no other blob the plan text names; plan text `none`. | Tree route called exactly twice (once per commit), blob route called exactly once, both records `measured` with `plan_bytes` 400, `cited_files` `[]`, `cited_files_bytes` 0, `required_reading_bytes` 400; item `required_reading_bytes_total` 800. |
| A-R2, A-E4 boundary | `test_plan_check_reading_unresolved` | Check bodies: (1) `## Plan check\n\nBlocking findings: none`; (2) path line with a 39-hex SHA; (3) SHA on the line before the path line; (4) path line, then a next line ``Base: `<40 hex>` `` with no word `commit`. | All four `unresolved`, reason `no_plan_file_and_commit_in_check_comment`; no `git/trees` or `git/blobs` call recorded; item `required_reading_bytes_total` null. |
| A-R3 | `test_plan_check_reading_unavailable` | Six issues, one check each: tree 404; tree route `__status__` 1 with stderr `gh: Invalid object requested. SHA must identify a commit or a tree. (HTTP 422)\n`; tree `truncated: true`; plan path absent from tree; blob 404; blob content base64 of `b"\xff\xfe"`. | Reasons in that order: `commit_not_found`, `commit_not_found`, `tree_truncated`, `plan_file_not_in_tree`, `plan_blob_not_found`, `plan_file_not_utf8`; exit 0; `plan_checks_unavailable` 6. |
| A-R4 | `test_plan_check_reading_malformed` | Separate runs: tree entry blob `size` `"10"`; `truncated` `"no"`; blob `encoding` `"utf-8"`; blob `content` `"!!"`; tree route stderr `gh: Server Error (HTTP 500)` exit 1; blob route stderr `gh: Invalid object requested. SHA must identify a commit or a tree. (HTTP 422)` exit 1 (the 422 rule is tree-only). | Each: exit 3, stderr starts `factory-baseline: error: `, stdout empty. |
| A-R6 | `test_plan_check_reading_keys_additive` | The fixture of `test_hari_touches_labels_reactions_and_plan_weight`. | Every key path present at the base commit keeps its value (compared with expected values already asserted there); `plan_check_reading.plan_checks` length equals `plan_checks_count` (1) with status `unresolved`. |
| A-R7 | extend `test_markdown_output` | Existing fixture. | Output contains `## Plan-check required reading (estimate)`, its index is greater than that of `## Plan weight (linked items)` and less than that of `## Codex P0/P1 findings and dispositions`; `out.isascii()` true; contains `- Plan checks: \`0\` (measured \`0\`, unresolved \`0\`, unavailable \`0\`) across \`0\` items`. |
| B-R1, B-R2 | `test_markdown_sections` | File `doc.md`: lines `intro`, `# A`, `text`, "```", `## not a heading`, "```", `## B`, `b1`, `# C`, `c1`. | `--heading B`: header `== doc.md lines 7-8 (worktree) ==`, then `7\t## B`, `8\tb1`. `--heading A`: lines 2-8. `--line 1`: lines 1-1. `--line 5`: lines 2-8. `--list`: `2-8\t# A`, `7-8\t## B`, `9-10\t# C`. |
| B-R1 | `test_python_symbols` | File `m.py` with a decorated method `K.f` (decorator on line 2, `def` on line 3, body ends line 4) and top-level `g` on lines 6-7. | `--symbol K.f`: lines 2-4. `--line 7`: lines 6-7. `--list`: `1-4\tK`, `2-4\tK.f`, `6-7\tg`. |
| B-R1 | `test_rev_source` | Commit `doc.md`, then change it in the worktree. | `--rev HEAD --heading B` prints the committed text with `(<40-hex HEAD SHA>)`. |
| B-R3 | `test_no_match_and_ambiguous` | `--heading Z`; a file with two `## B` headings; `--line 5` in a `.py` file whose line 5 is module level. | Exit 1, stdout empty, stderr lists candidates with line numbers for the ambiguous case. |
| B-R4 | `test_usage_and_read_errors` | No selector; two selectors; `--heading` on `.py`; `--symbol` on `.md`; `--lines 0-1`; `--lines 3-2`; `--lines` past the end; `--rev nosuch`; missing file; file bytes `b"\xff"`. | Exit 2 for the first eight, exit 3 for the last two; stderr starts `doc-section: error: `; stdout empty. |
| B-R5 | `test_pin_kinds` | Repository with `ci/w.yml` (content `x\n`), `t/a.py` containing `ci/w.yml`, `t/b.py` containing `"w.yml"`, `t/c.py` containing `mw.yml`, `t/d.py` containing `73CB3858A687A8494CA3323053016282F3DAD39D42CF62CA4E79DDA2AAC7D9AC` (the SHA-256 of `x\n`, uppercase; computed with `hashlib.sha256(b"x\n").hexdigest()`), `t/e.py` containing the blob id from `git rev-parse HEAD:ci/w.yml`. Run `pin-search.py ci/w.yml`. | Hits: `t/a.py` kind `path` (not repeated as `basename`), `t/b.py` kind `basename`, no hit for `t/c.py`, `t/d.py` kind `sha256`, `t/e.py` kind `git-blob`, none in `ci/w.yml`; summary `ci/w.yml\tsummary\tpresent\t4 files\t4 hits`. |
| B-R5 | `test_absent_path` | `pin-search.py new/file.py` where `t/f.py` contains `new/file.py`. | One `path` hit and `new/file.py\tsummary\tabsent\t1 files\t1 hits`. |
| B-R6 | `test_truncation` | 3 files each containing `ci/w.yml`; `--max-lines 2`. | Two hit lines, then `ci/w.yml\tpath\ttruncated\t1`, summary `3 files\t3 hits`. |
| B-R7 | `test_pin_usage_errors` | `--max-lines 0`; `--max-lines 10001`; `--rev nosuch`; no `PATH`. | Exit 2, stderr starts `pin-search: error: `, stdout empty. |
| B-R8 | `test_workflow.py` (existing, updated hash) and the CI run of the new step | Pull request head. | `test_all_preexisting_workflows_unchanged` passes; the CI log of `.NET verification` shows steps `Test the section extractor` and `Test the pin search`, each running its module. |
| C-R1 | `test_default_format_is_json_bytes` | An existing catch-up fixture, run three ways: no flag, `--format json`, and reading the snapshot. | stdout of the first two identical, and equal to `json.dumps(snapshot["report"], ensure_ascii=False) + "\n"` from the written snapshot. |
| C-R2 | `test_compact_matches_report` | A fixture with one issue body, three comments (a decision, a plan, a continuation with a non-ASCII character and a line `=== end read #7 1 ===` in its body), one label event, one confirmation and one change after a refresh. | First line `issue-context compact v1`; `snapshot:` line equals the report's `snapshot`; one `comments:` row per report comment in order; each read appears with `bytes=` equal to `len(body.encode("utf-8"))` and the exact body between its header and end line; the snapshot file bytes equal those of a `--format json` run on the same fixture. Each `candidates:` row group and each `changes:` row equals the C-E3 rendering of the matching report entry, in report order; the `changes:` section of the compact output after the refresh is not `  none`. |
| C-R2 boundary | `test_compact_empty_sections` | A fixture with no comments and no events. | `comments:` followed by `  none`; `events:` followed by `  none`; `changes:` followed by `  none`. |
| C-R3 | `test_refresh_compact_snapshot` | Catch-up with `--format compact`, then `refresh --snapshot <path>` with no flag. | Exit 0; refreshed report keys equal `REPORT_KEYS`; report equals that of the same steps run with `--format json` on catch-up, except `snapshot`. |
| C-R4 | `test_compact_failures` | `--format yaml`; an incomplete read fixture (an existing 404 route) with `--format compact`. | Exit 2 with `issue-context: invalid input`; exit 3 with `issue-context: incomplete read`; stdout empty in both. |

## Deployment assumptions

- **D1.** GitHub serves `git/trees/{sha}?recursive=1` and `git/blobs/{sha}` for plan commits. Read on 2026-12-10, on a fresh connection, idle: `GET repos/collaborationwithothers/eventhubs-kafka-dotnet/git/trees/78266c3d3e4f9192df26e96244e1bb6cae7092d6?recursive=1` returned `truncated: false`, 1,921 entries, 1,547 blobs, and the blob entry `items/854/plan-per-layer-catch-rate.md` with `size` 37017. For a SHA it does not hold, GitHub's tree route answers HTTP 422, not 404: read on 2026-12-10, fresh connection, idle, `GET repos/collaborationwithothers/eventhubs-kafka-dotnet/git/trees/aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa?recursive=1` gave `gh: Invalid object requested. SHA must identify a commit or a tree. (HTTP 422)`, exit 1 (this session, and check 7588095436 with two more SHAs); the blob route answers 404 for an unknown blob (same check). A commit that GitHub no longer serves, or a mistyped SHA in a check comment, is therefore handled as `unavailable` / `commit_not_found` (A-E2, A-R3; decision 7592792497 point 1), so this assumption affects coverage, not correctness. The before-measurement reports the count.
- **D2.** GitHub's blob payload carries base64 `content` with line breaks. Read on 2026-12-10, fresh connection, idle: `GET repos/collaborationwithothers/eventhubs-kafka-dotnet/git/blobs/ca570e6b375b7d795c269b8db8763603ddbc6478` (this plan's Revision 1 file): strict decoding of the raw `content` fails ("Only base64 data is allowed"); with every `\n` removed, strict decoding gives 42,147 bytes, the blob's tree size. A-E8 and the A-R1 fixture follow this.
- No other deployed or runtime behaviour is assumed. Pull requests 2 and 3 run only locally and in CI on files in the repository.

## Plan-check questions

- **(a) Effort that scales with a runtime number.** Pull request 1's REST calls scale with distinct plan commits in the window; the window is capped by `--limit` (at most 200; the before-measurement uses 100) and each issue's comment listing by `--max-pages`. The before-measurement (Deferred work) is capped at 2 runs, exhaustion `record the gap and continue`. The Braintrust spot-check (Deferred work) is capped at 3 sessions, exhaustion `record the gap and continue`. `pin-search.py` output is capped per kind by `--max-lines`, with counts always printed. No other step scales.
- **(b) Stricter than the parent.** The decision asks for "plain-text" compact output; this plan pins its exact format (C-E3), because sessions read it. It asks for an extractor that prints a section; this plan adds Python symbols, `--lines`, `--list` and `--rev`, so a check can read the section around a change in a test file and at the base commit. It asks for a search of pins "such as hashes, step orders or file lists"; this plan searches path, basename, SHA-256 and git blob id, which find step-order tests through the workflow path they read. Pull request 2 adds a CI step, which the decision does not mention; without it the tests would not run in CI. Pull request 3 adds no CI step (see Deferred work). Decision point 2 says "per plan revision"; this plan measures per plan check, at the revision each check names, because point 1's target is the bytes a check reads and every check round repeats the reading. A revision checked twice counts twice.
- **(c) Tests that depend on code or data not on `main` or in the pull request.** None. Every test is offline. The before-measurement reads live GitHub data; it is acceptance evidence, not a test.
- **(d) Routes.**
  - Required checks `.NET verification`, `Lifecycle verification`, `Codex review gate` (live fact: `GET repos/collaborationwithothers/eventhubs-kafka-dotnet/rules/branches/main`, read by this session on 2026-12-10; its `required_status_checks` rule lists exactly these three contexts). `.NET verification` runs `test_factory_baseline.py` (`.github/workflows/dotnet-verification.yml:320-321`), accepts pull request 1 when its tests pass. For pull request 2 it runs the new step (B-E9); `scripts/tests/test_docs_skip_gate.py:285-297` pins step adjacencies that B-E9 avoids (including the issue 821 pair `Check startup read budgets` / `Test the startup read budget script`), and lines 309-311 compare only text before `jobs:` and the `codex-review-gate` job, which no pull request changes. `scripts/tests/test_gate_route.py:398-410` pins only the step after `Test the mutation gate input check`. `scripts/tests/test_run_mutation_tests.py:233-241` pins only the step after `Test the Codex review gate`. `scripts/tests/test_check_verifier_tests.py:667-683`, `scripts/tests/test_azure_trigger_gate.py:489-500`, `scripts/tests/test_codex_review_gate.py:1288-1300` (the `codex-review-gate` job only) and `tests/Parchwell.Verifier.Tests/Mutation/test_c5_runtime.py:78-85` read the workflow but pin no step next to the B-E9 slot.
  - Docs skip gate: `scripts/docs-skip-gate.py` classifies a change as docs-only only when every path is a root doc or `docs/**.md` (lines 17 and 136-138 at the base commit); none of these pull requests is docs-only, so the full verification runs.
  - `infra/scripts/phase/tests/test_workflow.py:1001-1003` rejects any change to `dotnet-verification.yml` unless line 870 changes with it; B-E10 changes it. The required `Lifecycle verification` check runs this file: its step at `.github/workflows/dotnet-verification.yml:402` discovers `infra/scripts/tests`, and `infra/scripts/tests/test_phase_bridge.py:5-9` loads `infra/scripts/phase/tests` into that discovery.
  - `scripts/tests/test_issue_context.py` has no CI step (`git grep -n test_issue_context -- .github` at the base commit: no hit); pull request 3's tests run in the acceptance commands only.
  - `Lifecycle verification` (`.github/workflows/dotnet-verification.yml:340-414`) runs `infra/scripts/tests` (which includes `infra/scripts/phase/tests` through `test_phase_bridge.py`), `scripts/tests/test_azure_cli_session.py` and `infra/scripts/lifecycle/check-offline.sh`. For pull request 2 it accepts with B-E10: `test_workflow.py` pins the workflow hash; `infra/scripts/tests/test_tools_offline.py:66-75,137-140` and `check-offline.sh:72-120` read only triggers, Azure identity and other jobs' steps; and `check-offline.sh:162-169` runs `actionlint` on the workflow (two plain `run` steps; inferred, not run). Pull requests 1 and 3 change no file these steps read.
  - Codex review gate: judgement-based review, not a route.
  - Later steps that the goal depends on: the plan-check rule change of decision points 3 to 5 will cite these scripts. It is a later plan and not a route of this one.

## Acceptance commands

Each pull request records the command, its head SHA and its result in the pull request description.

- Pull request 1:
  - `python3 -I -m unittest discover -s scripts/tests -p test_factory_baseline.py -v`: all tests pass, including the six new ones.
  - Before-measurement: `python3 -I scripts/factory-baseline.py --rev origin/main --limit 100 --format markdown` at the head, with `origin/main` fetched. The `## Plan-check required reading (estimate)` section and the `## Plan weight (linked items)` section go into the pull request description, with the resolved `main` SHA. This is the before-measurement of decision 7587253287 point 7. Exit 3 is recorded with its stderr and does not block the pull request; the retry and its cap are the `Deferred work` entry "Before-measurement".
- Pull request 2:
  - `python3 -I -m unittest discover -s scripts/tests -p test_doc_section.py -v` and the same with `-p test_pin_search.py`: all pass.
  - `python3 -I scripts/pin-search.py .github/workflows/dotnet-verification.yml` at the base commit: the output includes `infra/scripts/phase/tests/test_workflow.py` with kind `path` or `sha256` and `scripts/tests/test_docs_skip_gate.py`; recorded as the #821 regression example.
  - `python3 -I scripts/doc-section.py docs/agents/factory.md --heading "Authority reads"`: exit 0, header names the section's lines.
  - `python3 -m unittest infra/scripts/phase/tests/test_workflow.py` (needs PyYAML as that test file imports it): passes.
- Pull request 3:
  - `python3 -I -m unittest discover -s scripts/tests -p test_issue_context.py -v`: all pass.
  - `python3 scripts/issue-context.py catchup --issue 827 --role planning --format compact`: exit 0; byte size of stdout compared with the same command without `--format`, both recorded (a measurement, not a gate).

## Deferred work

- **Before-measurement (decision 7587253287 point 7; values from decision 7592792497 point 2).** Not on the verdict path; it is the baseline the later rule change is judged against.
  - Who: the session that implements pull request 1; if it cannot, the next session it names in its handoff.
  - Execution stage: at the pull request 1 head (the acceptance command above); then, only if that run failed, once on `main` after pull request 1 merges.
  - Cap and exhaustion: 2 runs in all; `record the gap and continue` for the scripts of this set.
  - Completion evidence: the `## Plan-check required reading (estimate)` and `## Plan weight (linked items)` Markdown sections posted on #827 with the resolved `main` SHA.
  - Gate it blocks: none of these pull requests. The plan of the plan-check rule changes (decision 7587253287 points 3 to 5) waits until a run succeeds.
- **Braintrust spot-check (decision 7587253287 point 2).** Not on the verdict path; it checks the estimate's trust, not a published result.
  - Who: the session that records the before-measurement, if it can query Braintrust; otherwise the next session or operator with Braintrust access. Execution stage: after pull request 1 merges.
  - What: for at most 3 plan-check sessions that have a `verified` local publisher receipt (docs/operations/factory-braintrust.md "Routine factory use", line 23, and "Publish a closed local session", line 47), report each session's estimate from pull request 1 next to its Braintrust input-token total, with their ratio. Report only, with no pass or fail (decision 7592792497 point 3); a threshold, if any, is set when the rule-change plan uses the estimate.
  - Cap and exhaustion: 3 sessions; `record the gap and continue`. Zero qualifying sessions is a recorded gap.
  - Completion evidence: one comment on #827 with the per-session numbers and the receipt status of each, aggregate only (no private identifiers).
  - Gate it blocks: none of these pull requests. It should precede the plan of the later rule change, which cites the estimate.
- **CI step for `test_issue_context.py` (optional).** The file has never had a CI step. Adding one would touch the same workflow line and hash pin as pull request 2 and #821, so it stays out of this set. Not on the verdict path. Who: any later pull request that already changes `dotnet-verification.yml`. Gate: none.

## Sources

- #827 decision 7587253287, feasibility comment 7513030590, #826 decision 7580792334, #854 decisions 7566034759, 7576637482, 7577111693, #854 plan Revision 2 at `78266c3d3e4f9192df26e96244e1bb6cae7092d6` (links above).
- At base `3cbc5048b580935e45b7c8d391398a7ff856d99d` (unchanged from `bcc55c12936dc4d8ce0c722a16c29f4fb8801651` unless named): `scripts/factory-baseline.py` (lines 136-172 REST helpers, 216-248 selection, 512-558 Codex findings, 602-705 issue analysis, 840-848 plan weight, 889-907 report, 914-1043 Markdown, 1046-1062 exit codes); `scripts/tests/test_factory_baseline.py` (lines 22-46 fake gh, 433-571 plan-weight fixture, 773-795 Markdown test); `scripts/issue-context.py` (lines 62-66 parser error, 555-622 report, 813-872 CLI and output); `.github/workflows/dotnet-verification.yml` (lines 299-327, changed by issue 821; job `lifecycle-verification` 340-414); `scripts/tests/test_docs_skip_gate.py` (lines 275-311, changed by issue 821); `infra/scripts/tests/test_phase_bridge.py` (lines 5-9); `docs/engineering/startup-budgets.md` (line 3); docs/operations/factory-braintrust.md "Routine factory use" (lines 7-30); `scripts/tests/test_gate_route.py` (lines 390-410); `scripts/tests/test_run_mutation_tests.py` (lines 233-241); `infra/scripts/phase/tests/test_workflow.py` (lines 862-873, 1001-1003; hash and comment changed by issue 821); `.agents/skills/plan-check/SKILL.md` step 2; docs/operations/factory-braintrust.md lines 15, 23, 47.
- #821 plan checks 7584060077 and 7584509516 (the step-order and workflow-hash pins found one per round), and #821 plan notes in the shared session notes (files it touches).
- GitHub REST behaviour (trees, blobs): observed by the D1 read above; no documentation lookup was needed for a behaviour the plan relies on beyond what the offline tests pin. No Kafka, librdkafka, Confluent.Kafka or Event Hubs behaviour is relied on (plan-pr "Plan rules" rule 1 has no case).

## Open questions for Hari

None. Revision 2's open question (spot-check tolerance) is answered by decision 7592792497 point 3.

## Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract (A-E*, B-E*, C-E*), a requirement, an invariant or the scope above, including any file outside its pull request's row.
