Revision: 2

# work-rows: one row per finished piece of work, from the baseline script

This plan covers one pull request. It adds a third output format, `rows`, to `scripts/factory-baseline.py`. The new output holds one row per merged pull request and one row per closed issue, each with faults found after merge, Hari's actions, loops, a size group and a tokens field that reads "not measured". The two existing formats and the requests they make stay as they are.

Base commit: `main` at `81d5eb0f3dcd5a6efb2663bd0a0679aed85c7dc3`. Repository citations are read there unless another ref is named.

Terms. A "window" is the set of merged pull requests one run of the script reads: the newest `--limit` merges on the first-parent history of `--rev`. A "window pull request" is one of them. A "linked issue" is an issue that a window pull request links to, as the script already resolves it (`resolve_linked_issue`). An "item" is a closed issue that gets a row under section 4.3. A "fix pull request" is a window pull request whose title holds a fix word (section 4.4). "Blame" is `git blame`, which names the commit that last changed a line. A "cold-review record" is a pull request comment that starts with `<!-- cold-review-record:v1 -->`.

## 1. Goal and authority

The issue's `Outcome` and `Acceptance criteria`, quoted from issue #1108:

> ## Outcome
>
> Each merged pull request and each closed item has one row. The row gives faults found after merge, Hari's actions, and loops, each with the source it was read from. It also gives a size group. Tokens are a named field with the value "not measured".
>
> A loop is a repeated step: a second plan revision, a blocking plan check, a second cold-review round or a re-run check.
>
> ## Acceptance criteria
>
> - [ ] The rows come from a deterministic script, with no model call.
> - [ ] The same input gives the same rows.
> - [ ] Each number can be traced to a GitHub record.
> - [ ] Each number and the size groups are defined once, where the script's reader finds them.
> - [ ] A value that cannot be read says so; it is not shown as zero.
> - [ ] The existing output of the baseline script does not change for current users.

Recognized decisions on issue #1108, in creation order:

- [Decision 8190254280](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1108#issuecomment-8190254280): (1) faults found after merge are inferred from later pull requests that fix the same files, with no label needed; (2) the row shows two separate counts, inferred later fixes and recorded escapes; (3) a fault counts in the week its work merged; (4) size is changed lines, added plus removed, with fixed cut points: under 100, 100 to under 2,000, and 2,000 and over.
- [Decision 8192056857](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1108#issuecomment-8192056857): a later fix is charged by same lines. This replaces "the same files" in point 1 above.

Parent issue #1107 adds one binding criterion that applies here: "No new check, gate or required step is added to the factory by this work." This plan adds none: the new format is run by hand or by a later issue's script, and nothing requires it.

Item-level approval: issue #1108 does not carry `ready-for-agent` at planning time. Implementation waits for it under docs/agents/factory.md "Item lifecycle" step 2.

## 2. What planning found

All trials below were run by script on local git history; none is a claim about future weeks. [Plan check 8190716680](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1108#issuecomment-8190716680) repeated findings 1, 2 and 6 and reported the same values.

1. The rule "a later pull request with a fix word in its title, charged to every earlier pull request that changed one of the same files" was tried on the 200 newest merged pull requests at `3612bc4ef389868e6579a8375302ab8ea6f5dc4c` (22.7 days). 11 titles held a fix word. Each fix shared a file with a median of 3 earlier pull requests in the 7 days before it, and at most 16. 33 of 200 pull requests were charged at least once.
2. The rule of section 4.4, which charges only the pull requests that last changed the lines the fix removes or rewrites, was tried on the 200 newest merged pull requests at the base commit. The same count of 11 fix pull requests charged a median of 1 window pull request each, and at most 6. 4 fixes charged exactly one, and 4 charged none because every line they changed was last changed before the window. Decision 8192056857 adopts this rule.
3. The title rule has two known errors that this plan does not remove. It misses a fix whose title has no fix word: pull request #1010, which fixed the one issue labelled `escape` (#1009), is titled "Stop reporting capture_loss for an accepted statistics report (issue 1009)". It counts a title that uses a fix word for something else: pull request #987, "Require executed evidence before a serious review fix is reviewed again (issue 983)", changes a rule. The rows therefore mark this count as inferred and name the fixing pull requests, so a reader can open them.
4. The line rule has two known gaps that this plan does not remove. A fix that only adds lines charges nobody. A fix of lines older than the window charges nobody. Both are listed under `not_attributed` (section 4.4 item 7). Hari was told of both before decision 8192056857, which records it.
5. One issue carries the `escape` label (#1009) and its body names no pull request (read through `gh api` on 2026-12-29). Under section 4.5 it is listed as not attributed.
6. `GET repos/{repo}/actions/runs?head_sha={sha}` returns an object with a `workflow_runs` list whose entries carry `event` and `run_attempt`. Read on 2026-12-29 for the head commit `f76a5e537d124d47c138aa70f16002d6e3327b3a` of pull request #1091: `total_count` 2, both entries `event` `pull_request` and `run_attempt` 1. Plan check 8190716680 read [GitHub's page for the route](https://docs.github.com/en/rest/actions/workflow-runs?apiVersion=2022-11-28) and reports that it lists the `head_sha` filter and an integer `run_attempt`; this planning session did not read that page.
7. `GET repos/{repo}/issues?state=closed&since={timestamp}` returns closed issues and closed pull requests; a pull request entry has a `pull_request` key, and an entry has `closed_at` and `state_reason`. Read on 2026-12-29 with `since=2026-12-28T00:00:00Z` and `per_page=5`: 5 entries, all with a `pull_request` key and all with `updated_at` after the timestamp. Issue #996 reads `state_reason` `not_planned`. That `since` selects by update time is inferred from those 5 entries and is not read from GitHub's documentation; section 4.3 therefore filters by `closed_at` itself.
8. Cold-review records carry a `round` field, and a round can lack a record. Pull request #1091 has records for rounds 1 and 2 (comments 8180977840 and 8180978878, read on 2026-12-29). Plan check 8190716680 reports that pull request #1100 has records for rounds 2 to 5 only and that its description says round 1 is not recorded; this planning session did not read those records.
9. Plan check 8190716680 reports that of 63 issues closed during the window, 9 have no window pull request, and that 5 of 54 linked closed issues closed in a later ISO week than their last merge. This planning session did not recompute these counts; section 4.3 covers both cases whatever the counts are.
10. On the base commit the 27 tests of `scripts/tests/test_factory_baseline.py` pass (206 s on the planning Mac), `python3 scripts/factory-baseline.py --limit 5 --format json` prints schema `factory-baseline-v1`, and `--format rows` exits 2 as an invalid choice.

## 3. Scope

Files allowed to change:

- `scripts/factory-baseline.py`
- `scripts/tests/test_factory_baseline.py`

Paths that must not change: every other path. In particular no workflow, no file under `docs/`, no skill and no file under `results/` or `scenarios/`.

`scripts/` is a Hari-only path (docs/agents/factory.md "Modes of work"), so Hari merges the pull request.

Size estimate (estimate, basis: the size of comparable additions in the same script and its tests, 2026-12-29): 350 to 550 changed lines in the script and 600 to 900 in the test file, 2 files.

Out of scope: the weekly roll-up (#1109), the place Hari opens it (#1110), token attribution (#1111), and any markdown rendering of rows.

## 4. External contracts

Later issues (#1109 first) read the output of this format, so everything in this section is pinned. Code structure, helper names and the wording of definition texts are the implementer's.

### 4.1 Command line

`--format` accepts a third value, `rows`. Every other option keeps its meaning, bounds and default. With `--format rows` the script prints one JSON document followed by one newline, written as `json.dumps(document, indent=2, allow_nan=False)`.

Exit codes are the existing ones: 0 printed, 2 usage error, 3 git, GitHub or payload failure. On 2 and 3 stdout is empty and stderr is one line starting `factory-baseline: error: `.

### 4.2 Document

Keys, in this order:

| Key | Value |
|---|---|
| `schema` | `"factory-rows-v1"` |
| `repository` | as in the baseline report |
| `revision` | as in the baseline report |
| `requested_limit` | as in the baseline report |
| `measured_pull_requests` | as in the baseline report |
| `pull_request_selection_capped` | as in the baseline report |
| `window` | object with exactly `earliest_merged_at`, `latest_merged_at` and `has_older_merges_beyond_limit` (the boolean `select_merged_prs` already returns), in this order |
| `definitions` | object of strings, section 4.9 |
| `rows` | list of row objects, section 4.3 |
| `not_attributed` | object with exactly `later_fixes` and `escape_issues`, in this order, sections 4.4 and 4.5 |

`rows` is ordered by `finished_at` ascending as a time, then `kind` (`item` before `pull_request`), then `number` ascending.

### 4.3 Row

Every row has these keys, in this order:

| Key | Pull request row | Item row |
|---|---|---|
| `kind` | `"pull_request"` | `"item"` |
| `number` | pull request number | issue number |
| `finished_at` | the pull request's `merged_at` | the newest `merged_at` of the item's window pull requests; with none, the issue's `closed_at` |
| `closed_at` | key absent | the issue's `closed_at` |
| `state_reason` | key absent | the issue's `state_reason` string, or `null` when GitHub gives none |
| `linked_issue` | linked issue number or `null` | key absent |
| `pull_requests` | key absent | ascending list of the item's window pull request numbers; may be empty |
| `size` | section 4.6 | section 4.6 |
| `faults_after_merge` | object with exactly `inferred_later_fixes` and `recorded_escapes`, in this order, sections 4.4 and 4.5 | the same |
| `hari_actions` | section 4.7 | section 4.7 |
| `loops` | section 4.8 | section 4.8 |
| `tokens` | `"not measured"` | `"not measured"` |

**Which rows exist.** There is one pull request row per window pull request. There is one item row for each of these issues, and for no other:

1. a linked issue whose `state` is `closed`;
2. an issue, not a pull request, that `repos/{repo}/issues?state=closed&since={window.earliest_merged_at}` returns with `closed_at` at or after `window.earliest_merged_at`, and that is not a linked issue. Such an item has no window pull request.

An open linked issue has no item row. The route of item 2 is requested only when the window holds at least one pull request. A closed issue whose `closed_at` is not a timestamp is a payload failure (exit 3). An item's `finished_at` is its last merge, so that a later reader groups the item into the week its work merged (decision 8190254280 point 3); `closed_at` is kept beside it.

**Unreadable values.** A value that cannot be read is `null`, and the object that holds it has a `not_read` key: an ascending list, without repeats, of the reason codes this section defines. An object with nothing unreadable has no `not_read` key. No unreadable value is written as 0. The reason codes are exactly: `pull_requests_before_window`, `no_pull_request`, `escape_label_missing`, `no_cold_review_record`, `no_head_commit`, `no_workflow_runs`, `plan_check_unclassified`, `plan_revision_unlabelled`.

**Sources.** Each of `size`, `hari_actions`, `loops`, `inferred_later_fixes` and `recorded_escapes` has a `source` key, a list of strings in the order its section gives. A route is written as the script requests it, without `per_page` and `page`. A git command is written with its commits as full SHAs. Reaction routes are not listed.

**Item completeness.** An item's pull requests are complete when `pull_request_selection_capped` is `false`, and in addition either `window.has_older_merges_beyond_limit` is `false` or the issue's `created_at` is later than `window.earliest_merged_at`. Otherwise an earlier pull request of the item may lie outside the window. Then the item row's `size.changed_lines`, `size.group`, `size.binary_files`, both fault counts, `hari_actions.count` and `loops.count` are `null`, and each of those objects lists `pull_requests_before_window` in `not_read`. The lists of numbers (`fixing_pull_requests`, `issues`) and the `parts` are still given for the window pull requests.

**Items with no window pull request.** When a complete item has no window pull request, `size.changed_lines`, `size.group`, `size.binary_files` and both fault counts are `null` with `no_pull_request`, because there is no merged change to measure or to charge. Its `hari_actions` and `loops` are read from the issue alone, and its two pull request loop parts are 0.

**Validity.** Rows describe the repository as GitHub shows it when the script runs, joined to the history of `--rev`. When `--rev` is behind the head of `main`, an issue can read as closed while its newest pull requests are outside the window. The script does not detect this; the `validity` definition states that rows are valid only when `--rev` is the current head of `main`.

### 4.4 Inferred later fixes

`faults_after_merge.inferred_later_fixes` is an object with keys `count`, `fixing_pull_requests` (ascending list), `status` (always `"inferred"`) and `source`, in this order, then `not_read` when it applies.

1. A fix pull request is a window pull request whose GitHub `title` matches, anywhere, the regular expression `(?i)\b(?:fix|fixes|fixed|correct|corrects|corrected|repair|repairs|repaired|revert|reverts|reverted|regression)\b`.
2. For a fix pull request F with merge commit M and first parent P, the old lines are the lines of every hunk of `git diff -U0 --no-renames P M` whose old range has a count above 0.
3. Each old line is blamed at P with `git blame --first-parent`. With `--first-parent`, a line is attributed to the commit on the first-parent history that brought it in, which for a merged pull request is its merge commit.
4. F charges each window pull request E, other than F, whose merge commit is blamed for at least one old line. F charges E once, however many lines.
5. A pull request row's `count` is the number of fix pull requests that charge it, and `fixing_pull_requests` lists them.
6. An item row's `fixing_pull_requests` is the union over its window pull requests, without the item's own pull requests. Its `count` is the length of that list, or `null` under section 4.3.
7. A fix pull request that charges no window pull request is listed in `not_attributed.later_fixes` as an object with keys `pull_request` and `reason`, in this order, ascending by `pull_request`. `reason` is `no_old_lines` when F has no old line, and `outside_window` otherwise.
8. A git failure in steps 2 or 3 is a failure of the run (exit 3).
9. `source` is `repos/{repo}/pulls/{F}` for each entry F of `fixing_pull_requests`, in that order. It is empty when the list is empty.

### 4.5 Recorded escapes

`faults_after_merge.recorded_escapes` is an object with keys `count`, `issues` (ascending list) and `source`, in this order, then `not_read` when it applies.

1. The escape issues are the entries of `repos/{repo}/issues?labels=escape&state=all` that have no `pull_request` key and whose author is trusted under the script's existing `is_trusted_item`.
2. An escape issue names pull request N when its `body` matches `https://github\.com/{repo}/pull/(\d+)` with the repository of `--repo` and the whole run of digits equal to N, or matches the script's existing `BARE_HASH_RE` with N. A link to a pull request of another repository names nothing.
3. A pull request row counts each escape issue that names it, once. An item row counts the union over its window pull requests.
4. An escape issue that names no window pull request is listed in `not_attributed.escape_issues` by number, ascending.
5. When the repository has no `escape` label (the existing `label_missing` case), every row's `count` is `null` with `escape_label_missing` in `not_read`, `issues` is empty, and `not_attributed.escape_issues` is empty.
6. `source` is the one string `repos/{repo}/issues?labels=escape&state=all`.

An issue that names several pull requests counts on each of them. The row lists the issue so the reader can open it.

### 4.6 Size

`size` is an object with keys `changed_lines`, `group`, `binary_files` and `source`, in this order, then `not_read` when it applies.

- For a pull request row, `changed_lines` is the sum of added and removed lines over `git diff --numstat --no-renames P M`. A file that numstat reports as `-` adds 0 lines and 1 to `binary_files`. `source` is that one command.
- For an item row, both are sums over its window pull requests, and `source` lists their commands in ascending pull request order. With no window pull request, `source` is empty.
- `group` is `"small"` for `changed_lines` under 100, `"medium"` for 100 to 1,999, and `"large"` for 2,000 and over.

### 4.7 Hari's actions

`hari_actions` is an object with keys `count`, `parts` and `source`, in this order, then `not_read` when it applies.

- Pull request row: `count` is the existing `hari_pr_touch_total`. `parts` has `pr_reviews`, `pr_comments` and `merged` (0 or 1), in this order, the three existing addends. `source` is `repos/{repo}/pulls/{n}`, `repos/{repo}/pulls/{n}/reviews`, `repos/{repo}/issues/{n}/comments`, `repos/{repo}/pulls/{n}/comments`.
- Item row: `count` is the existing `total_hari_touches_across_issue_and_prs`, computed the same way for an item with no window pull request. `parts` has `issue_comments`, `decisions_recorded_by_agent`, `ready_for_agent_labels`, `confirmation_thumbs_up` and `pull_request_actions`, in this order, the five existing addends. `source` is `repos/{repo}/issues/{n}/comments`, `repos/{repo}/issues/{n}/events`, then the four routes of each window pull request in ascending pull request order.

The counting rules are the existing ones in `build_report` and `analyze_issue`; this plan changes none.

### 4.8 Loops

`loops` is an object with keys `count`, `parts` and `source`, in this order, then `not_read` when it applies. `count` is the sum of the parts, or `null` when any part is `null` or section 4.3 makes it `null`. `not_read` lists the reason of every `null` part.

Pull request row parts, in this order:

- `cold_review_rounds_after_first`: the highest `round` among the pull request's cold-review records, minus 1. A round can lack a record (section 2, finding 8), so the highest round number is used, not the number of records. With no record it is `null`, reason `no_cold_review_record`.
- `check_reruns`: over the entries of `workflow_runs` from `repos/{repo}/actions/runs?head_sha={head}` whose `event` is `pull_request`, the sum of `run_attempt` minus 1. `{head}` is the pull request's `head.sha`. With no `head.sha` it is `null`, reason `no_head_commit`, and the route is not requested. With no such entry it is `null`, reason `no_workflow_runs`. A response that is not an object with a `workflow_runs` list of objects, or an entry whose `run_attempt` is not an integer of at least 1, is a payload failure (exit 3). The route is paged with `per_page=100&page=N` up to `--max-pages`; a full last page is the existing incomplete-pagination failure.

Its `source` is `repos/{repo}/issues/{n}/comments`, then the runs route when it was requested.

Item row parts, in this order:

- `plan_revisions_after_first`: over the item's plan comments, the sum of the revision label minus 1; 0 with no plan comment. When a plan comment has no revision label that `PLAN_REVISION_RE` matches, it is `null`, reason `plan_revision_unlabelled`.
- `blocking_plan_checks`: the number of the item's plan checks that the existing rule classifies as having blocking findings. When any of the item's plan checks is unclassified under that rule, it is `null`, reason `plan_check_unclassified`. For rows, a plan check is a trusted comment whose first heading line is `## Plan check`, or starts with `## Plan check` followed by a character that is not a letter; a heading such as `## Plan checker: ...` is not a plan check. The existing formats keep their prefix test and their counts.
- `cold_review_rounds_after_first` and `check_reruns`: each the sum over the item's window pull requests, or `null` when it is `null` for any of them, with each such pull request's reason. With no window pull request each is 0.

Its `source` is `repos/{repo}/issues/{n}/comments`, then the `source` of each window pull request's `loops` in ascending pull request order.

Only the final head commit's runs are read. A check re-run on an earlier push is not counted; the `loops` definition says so.

### 4.9 Definitions

`definitions` has exactly these keys, in this order, each a non-empty string: `row`, `finished_at`, `size`, `inferred_later_fixes`, `recorded_escapes`, `hari_actions`, `loops`, `tokens`, `not_read`, `provisional`, `validity`.

The texts live in one constant of the script and nowhere else in the repository. Each states its rule from this section, including the cut points, the fix-word list and the reason codes. `provisional` states that both fault counts of a row can rise after the row is first printed, because a fix or an escape issue can arrive later. `validity` states the rule of section 4.3 "Validity". The wording is the implementer's.

### 4.10 Existing formats

With `--format json` or `--format markdown`, the output bytes, the set of `gh api` routes requested and the set of git subcommands run are the same as on the base commit for the same repository state. In particular the script requests no `actions/runs` route and no `issues?state=closed` route, and runs no `git blame` and no `git diff --numstat` in those formats. The keys of each entry of `pull_requests` and of `window` in the json report stay exactly:

- `pull_requests[]`: `number`, `merge_commit`, `created_at`, `merged_at`, `pr_open_to_merge_hours`, `linked_issue`, `changed_files_count`, `touched_governance`, `matched_ruleset_patterns`, `path_classes`, `path_bucket`, `hari_pr_reviews`, `hari_pr_approvals`, `hari_pr_comments`, `hari_merged`, `hari_pr_touch_total`, `vendor_split`, `codex_p0_p1_findings`;
- `window`: `earliest_merged_at`, `latest_merged_at`, `governance_change_prs`.

## 5. Requirements

R1. WHEN `--format rows` is given and the run succeeds, THEN stdout is one document of section 4.2 and the exit code is 0.

R2. WHEN the window holds a pull request, THEN `rows` holds exactly one pull request row for it. WHEN an issue meets "Which rows exist" in section 4.3, THEN `rows` holds exactly one item row for it. WHEN a linked issue is open, THEN `rows` holds no item row for it.

R3. WHEN a row is written, THEN its `size` follows section 4.6, with 99 lines `small`, 100 and 1,999 `medium`, and 2,000 `large`.

R4. WHEN a fix pull request rewrites or removes a line that a window pull request's merge last changed, THEN that pull request's row counts it under section 4.4. WHEN a fix pull request charges no window pull request, THEN it is in `not_attributed.later_fixes` with its reason.

R5. WHEN an escape issue names a window pull request, THEN that row counts it under section 4.5. WHEN it names none, THEN it is in `not_attributed.escape_issues`. WHEN the label is missing, THEN the counts are `null` with `escape_label_missing`.

R6. WHEN a row is written, THEN `hari_actions` follows section 4.7 and equals the existing totals for the same pull request or issue.

R7. WHEN a row is written, THEN `loops` follows section 4.8, and a part that cannot be read is `null` with its reason, and `count` is then `null`.

R8. WHEN an item's pull requests are not complete under section 4.3, THEN the item row's counts are `null` with `pull_requests_before_window`. WHEN a complete item has no window pull request, THEN its size and fault counts are `null` with `no_pull_request`.

R9. WHEN the same repository state and arguments are given twice, THEN the two outputs are byte-identical, and `rows` is in the order of section 4.2.

R10. WHEN `--format json` or `--format markdown` is given, THEN section 4.10 holds.

R11. WHEN a git command or a GitHub payload of sections 4.3 to 4.8 fails or is malformed, THEN the exit code is 3, stdout is empty and stderr is one prefixed line.

R12. WHEN a row is written, THEN `tokens` is the string `"not measured"`.

R13. WHEN a row is written, THEN each `source` list holds exactly the strings its section gives, in that order.

## 6. Invariants and safety

- The script still writes nothing to disk, git or GitHub, uses only the Python standard library, calls `gh api` without `--paginate` and without GraphQL, and makes no model call.
- AGENTS.md hard safety rule 12: comments from authors outside the trusted set are not read as records, and section 4.5 item 1 applies the existing filter to escape issues. An item row for an issue that an untrusted author opened counts only trusted comments, as `analyze_issue` does today.
- AGENTS.md hard safety rule 11: the inferred count is labelled `"status": "inferred"` in every row.
- No existing test is changed, removed or loosened. The plan adds no check that could reject an existing fixture, so plan rule 2 of the `plan-pr` skill has no case here; if an existing test fails, the implementer stops under the stop rule.

## 7. Test map

All tests are new methods of `FactoryBaselineTests` in `scripts/tests/test_factory_baseline.py`, on the file's existing temporary git repository and fake `gh`. Each names one wrong implementation it rejects.

"Rows defaults" below means these inputs, added to the file's default fixture so that nothing is unreadable: the labels route lists `escape`; the escape issues route returns an empty list; the closed-issues route returns an empty list; every pull request has a `head.sha`; every pull request has one cold-review record with `round` 1; every runs route returns one `pull_request` entry with `run_attempt` 1; `merged_by` is the agent account; no comment, review or label event is by Hari.

Two tests need to see git calls. They put a `git` shim first on `PATH` that appends its arguments to a log file and then runs the real git, the way the file's fake `gh` logs its calls.

| Test | Requirement | Input | Expected | Rejects |
|---|---|---|---|---|
| `test_rows_document_shape` | R1, R2, R12 | rows defaults; 2 merged pull requests; #1 links closed issue 10, #2 links open issue 11 | `schema` `factory-rows-v1`; top-level keys exactly those of 4.2 in order; `window` keys exactly the 3 of 4.2; 3 rows: 2 `pull_request`, 1 `item` (number 10); row keys exactly those of 4.3 in order for each kind; every row `tokens` `"not measured"`; `definitions` keys exactly the 11 of 4.9 in order, each a non-empty string | an item row for an open issue; tokens as 0 or `null` |
| `test_rows_size_boundaries` | R3 | rows defaults; 4 pull requests changing 99, 100, 1,999 and 2,000 lines; a fifth adding one binary file and 5 text lines | groups `small`, `medium`, `medium`, `large`; fifth: `changed_lines` 5, `binary_files` 1, `small` | `<=` in place of `<` at either cut point; a crash on `-` |
| `test_rows_inferred_later_fixes` | R4 | rows defaults; #1 adds `a.txt` (3 lines); #2 adds `b.txt` (3 lines); #3 "Fix the parser" rewrites line 2 of `a.txt`; #4 "Fix docs" only adds a file; #5 "Prefix cleanup" rewrites line 2 of `b.txt`; #6 "Correct both" rewrites line 1 of `a.txt` and line 1 of `b.txt`; #7 "Revert seed" rewrites a line of a file that the repository's first commit added and no pull request changed | #1: `count` 2, `fixing_pull_requests` [3, 6]; #2: `count` 1, [6]; #3 to #7: `count` 0; `not_attributed.later_fixes` is [{4, `no_old_lines`}, {7, `outside_window`}]; every `status` `inferred` | charging by shared file (#3 and #5 would each be charged by #6); matching "Prefix" (#2 would be charged by #5); charging a fix to itself |
| `test_rows_item_excludes_own_fixes` | R4 | the case above, with closed issue 10 linked from #1 and #3 and closed issue 12 linked from #2 | item 10: `fixing_pull_requests` [6], `count` 1; item 12: [6], `count` 1 | counting #3 against its own item |
| `test_rows_recorded_escapes` | R5 | rows defaults with pull requests #1, #2 and #10; escape issue 50, body "caused by #1, see https://github.com/<repo>/pull/2"; escape issue 51, body with no number; escape-labelled pull request 52; escape issue 53 by an untrusted author naming #1; escape issue 54, body "https://github.com/<repo>/pull/10 and https://github.com/other/repo/pull/2" | #1 and #2: `count` 1, `issues` [50]; #10: `count` 1, `issues` [54]; `not_attributed.escape_issues` [51] | counting the labelled pull request or the untrusted issue; `/pull/10` charged to #1; another repository's link charged to #2 |
| `test_rows_escape_label_missing` | R5 | rows defaults, but the labels route has no `escape` | every row: `recorded_escapes.count` `null`, `not_read` [`escape_label_missing`], `issues` []; `not_attributed.escape_issues` [] | writing 0 |
| `test_rows_hari_actions_match_baseline` | R6 | the inputs of `test_hari_touches_labels_reactions_and_plan_weight` with the linked issue closed and the rows defaults for the routes it lacks, run in both formats | each pull request row `count` equals that pull request's `hari_pr_touch_total` in the json report; the item row `count` equals `total_hari_touches_across_issue_and_prs`; `parts` sum to `count` | a second, drifting count |
| `test_rows_loops_pull_request` | R7 | rows defaults except: #1: records for rounds 1, 2 and 3; runs `pull_request` attempt 1, `pull_request` attempt 3, `merge_group` attempt 2. #2: no record. #3: `workflow_runs` empty. #4: no `head.sha`. #5: records for rounds 2 and 3 only | #1: parts 2 and 2, `count` 4, no `not_read`. #2: `null`, 0, `count` `null`, `not_read` [`no_cold_review_record`]. #3: 0, `null`, `count` `null`, [`no_workflow_runs`]. #4: 0, `null`, `count` `null`, [`no_head_commit`], and no logged `actions/runs` call for it. #5: `cold_review_rounds_after_first` 2, `count` 2 | counting the `merge_group` run; 0 for a missing record; records minus 1 (#5 would give 1) |
| `test_rows_loops_item` | R7 | closed issue 10 linked from #1 and #3 of the case above, with one plan comment at Revision 3 and two plan checks: one with a `Blocking findings:` list, one `Blocking findings: none` | `plan_revisions_after_first` 2, `blocking_plan_checks` 1, `cold_review_rounds_after_first` 2, `check_reruns` `null`, `count` `null`, `not_read` [`no_workflow_runs`] | summing a `null` part as 0 |
| `test_rows_loops_item_unreadable_plan_records` | R7 | rows defaults; closed issue 10, linked from #1, with a plan comment that has no revision label, a plan check whose only findings line is "Blocking findings: 4", and a comment headed `## Plan checker: notes`; closed issue 12, linked from #2, with a plan comment at Revision 2 and a comment headed `## Plan checker: notes` | item 10: `plan_revisions_after_first` `null`, `blocking_plan_checks` `null`, `count` `null`, `not_read` [`plan_check_unclassified`, `plan_revision_unlabelled`]. Item 12: 1 and 0, `count` 1, no `not_read` | an unlabelled plan as revision 1; an unclassified check as 0; "Plan checker" read as a plan check |
| `test_rows_item_incomplete` | R8 | rows defaults; `--limit 1` with 2 merged pull requests of closed issue 10, the issue created before both | the item row: `size.changed_lines`, `size.group`, `size.binary_files`, both fault counts, `hari_actions.count`, `loops.count` all `null`, each with `pull_requests_before_window`; `pull_requests` lists the one window pull request | a partial sum shown as the total |
| `test_rows_item_incomplete_when_selection_capped` | R8 | rows defaults; a history of 200 first-parent merges whose newest is pull request #1 of closed issue 10 and whose other 199 are not pull request merges; `--limit 2` | `pull_request_selection_capped` `true`; `window.has_older_merges_beyond_limit` `false`; item 10's counts `null` with `pull_requests_before_window` | reading only `has_older_merges_beyond_limit` |
| `test_rows_item_complete_when_created_in_window` | R8 | rows defaults; `--limit 2` with 3 merged pull requests, each adding one 3-line file; closed issue 10 created after the older window merge and linked from the newest only | item 10: `changed_lines` 3, `group` `small`, `binary_files` 0, both fault counts 0, `hari_actions.count` 0, `loops.count` 0, and no `not_read` anywhere in the row | nulling every item whenever older merges exist |
| `test_rows_item_without_pull_request` | R2, R8 | rows defaults; one merged pull request with no linked issue; the closed-issues route returns issue 20 (closed after the merge, `state_reason` `not_planned`, one `## Decision` comment by the agent account), issue 21 closed before the window's earliest merge, and a closed pull request entry 22 | exactly one item row, number 20: `pull_requests` [], `finished_at` equal to its `closed_at`, `state_reason` `not_planned`, `size` values `null` and both fault counts `null` with [`no_pull_request`], `hari_actions.count` 1 with `decisions_recorded_by_agent` 1, `loops.count` 0 with all four parts 0 | no row for a closed issue without a merge; a row for the older issue or for the pull request entry; size shown as 0 and `small` |
| `test_rows_order_and_item_finished_at` | R9 | rows defaults; #1 merged 2026-12-01T01:00:00Z and #2 merged 2026-12-02T01:00:00Z, both linked to closed issue 10, closed 2026-12-09T00:00:00Z; #3 merged 2026-12-02T01:00:00Z with no linked issue | row order: pull request 1, item 10, pull request 2, pull request 3; item 10 `finished_at` 2026-12-02T01:00:00Z and `closed_at` 2026-12-09T00:00:00Z | dating the item by its closing time; ordering by number alone |
| `test_rows_deterministic` | R9 | the inferred-fixes case run twice | the two stdout byte strings are equal | set or dict order leaking into lists |
| `test_rows_sources` | R13 | rows defaults; #1 linked to closed issue 10; #2 "Fix it" rewrites a line of #1; M1 and P1 are the merge commit of #1 and its first parent | #1: `size.source` [`git diff --numstat --no-renames P1 M1`] with full SHAs; `inferred_later_fixes.source` [`repos/<repo>/pulls/2`]; `recorded_escapes.source` [`repos/<repo>/issues?labels=escape&state=all`]; `hari_actions.source` the 4 routes of 4.7 for #1; `loops.source` [`repos/<repo>/issues/1/comments`, `repos/<repo>/actions/runs?head_sha=<head of #1>`]. Item 10: `hari_actions.source` [`repos/<repo>/issues/10/comments`, `repos/<repo>/issues/10/events`] then the 4 routes of #1; `loops.source` [`repos/<repo>/issues/10/comments`] then the 2 strings of #1; `size.source` equal to #1's | an empty list; paging parameters in a route; short SHAs |
| `test_rows_other_formats_unchanged_requests_and_keys` | R10 | one fixture run with `json` and with `markdown`, under the git shim | no logged `gh` call holds `actions/runs` or `state=closed`; no logged git call has `blame` or `--numstat` as an argument; in the json report each `pull_requests[]` entry has exactly the 18 keys of 4.10 and `window` exactly its 3 | row work running in every format; a new key on a pull request record |
| `test_rows_failures` | R11 | four runs with `--format rows`: the runs route returns a list; a runs entry has `run_attempt` 0; a closed linked issue has `closed_at` `null`; the git shim exits 1 for `blame` with a fix pull request in the window | each: exit 3, empty stdout, stderr one line starting `factory-baseline: error: ` | a bad payload read as no runs; a failed blame read as no old lines |

R10's byte equality is held by the 27 existing tests, which pass unchanged, together with the key sets that `test_rows_other_formats_unchanged_requests_and_keys` pins.

## 8. Deployment assumptions

None. The script runs where it runs today, against git and `gh api`. The two new routes were read live (section 2, findings 6 and 7).

## 9. Acceptance commands

1. `python3 -I -m unittest discover -s scripts/tests -p test_factory_baseline.py -v` exits 0 and reports the 27 existing tests and the 19 new ones as passed. On a Mac the gate-equivalent partial run is `./scripts/mac-checks.sh --python test_factory_baseline.py`.
2. `python3 scripts/factory-baseline.py --limit 50 --format rows > "$TMPDIR/rows.json"` exits 0 in a checkout whose `HEAD` is the pull request's head, rebased on the current `main`; a one-line Python read of the file prints schema `factory-rows-v1` and a `pull_request` row count equal to `measured_pull_requests`. The pull request description quotes that line and the `not_attributed` object.
3. `python3 scripts/factory-baseline.py --limit 5 --format json` still prints schema `factory-baseline-v1`.
4. `npm run check:docs` before the cold review, under docs/agents/pull-requests.md rule 8.

## 10. Deferred work

None.

## 11. Plan-check questions

(a) Effort that scales with a number unknown at planning time. Requests: one `actions/runs` sequence per window pull request, one closed-issues sequence per run, and the two existing issue sequences per item with no window pull request; `--limit` (at most 200) and `--max-pages` bound the first two, and `--max-pages` bounds the closed-issues listing that sets the third. `git blame`: one run per file with old lines per fix pull request; no option bounds the number of files a fix changes, and the largest fix in the window had 13 such files (plan check 8190716680). The existing 60 s timeout applies to each git command, and a timeout fails the run (exit 3). No cap is set.

(b) Stricter or broader than the authority:

- Section 4.4 charges by changed lines. Decision 8192056857 adopts this; it is no longer a departure.
- Section 4.3 "Item completeness" and "Items with no window pull request" give `null` where a sum would be partial or empty. The issue does not name these cases; they follow from the criterion that an unreadable value is not shown as zero.
- Section 4.3 dates an item row by its last merge and keeps `closed_at` beside it. This applies decision 8190254280 point 3 to item rows; the Outcome's word "closed" still decides which issues get a row.
- Section 4.3 gives every issue closed in the window a row, with or without a merged pull request, as the Outcome's "each closed item has one row" asks. An issue closed before `window.earliest_merged_at` with no window pull request gets no row; it is outside the window the run reads.
- Section 4.5 item 2 fixes how an escape issue "links" a pull request, which docs/agents/history.md "Escapes" leaves open.
- Section 4.8 reads only the final head commit's runs, so a re-run on an earlier push is not counted. This is narrower than the Outcome's "a re-run check". Plan check 8190716680 found 5 re-runs on final heads and 0 on earlier heads in the window.
- Section 4.8 reads a plan check heading more narrowly than the existing formats do, for rows only.

Nothing is broader than the issue's outcome.

(c) Tests that depend on code or data outside `main` and the pull request: none. Every test uses the file's fake `gh`, a temporary git repository and, for two tests, a logging `git` shim around the real git.

(d) Routes: the `.NET verification` workflow names `test_factory_baseline.py` once (`.github/workflows/dotnet-verification.yml` line 353), in a job limited to 20 minutes (line 251); plan check 8190716680 read 29 s for that step in run 52550359541. It runs the file with the planned tests added, and the plan changes no existing test. `scripts/tests/test_repository_settings.py` line 311 runs `factory-baseline.py` with `--disposition-cutoff` and no `--format`, then asserts the routes it requested; section 4.10 leaves both unchanged. `scripts/mac-checks.sh --python` accepts a test file of `scripts/tests` (its usage text). `docs/adr/review-map.md` lists both changed files already. `.github/CODEOWNERS` line 13 gives `/scripts/` to Hari, so he merges.

(e) Checks the plan defines: none. The format reports; it accepts or rejects no data beyond the payload-shape failures of sections 4.3 and 4.8, whose expected shapes are fixed in the script.

(f) none.

## 12. Sources

- Issue #1108 body, [decision 8190254280](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1108#issuecomment-8190254280), [decision 8192056857](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1108#issuecomment-8192056857) and [plan check 8190716680](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1108#issuecomment-8190716680); issue #1107 body.
- `scripts/factory-baseline.py` and `scripts/tests/test_factory_baseline.py` at the base commit.
- docs/agents/history.md "Escapes" at the base commit.
- Live reads of 2026-12-29 through `gh api`: `repos/{repo}/actions/runs?head_sha=f76a5e537d124d47c138aa70f16002d6e3327b3a`, `repos/{repo}/issues?state=closed&since=2026-12-28T00:00:00Z`, issue comments 8180977840 and 8180978878, issues #996 and #1009, `repos/{repo}/issues?labels=escape&state=all`.
- Trials of section 2, run by script on local git history at the commits named there.

## Reading list

```reading-list
base 81d5eb0f3dcd5a6efb2663bd0a0679aed85c7dc3
change scripts/factory-baseline.py
change scripts/tests/test_factory_baseline.py
section scripts/factory-baseline.py symbol parse_args
section scripts/factory-baseline.py symbol gh_api_list
section scripts/factory-baseline.py symbol select_merged_prs
section scripts/factory-baseline.py symbol changed_files_for_merge
section scripts/factory-baseline.py symbol resolve_linked_issue
section scripts/factory-baseline.py symbol extract_cold_review_records
section scripts/factory-baseline.py symbol parse_plan_comment
section scripts/factory-baseline.py symbol analyze_issue
section scripts/factory-baseline.py symbol check_escape_label
section scripts/factory-baseline.py symbol build_report
section scripts/factory-baseline.py symbol main
section scripts/factory-baseline.py lines 52-66
section scripts/tests/test_factory_baseline.py lines 23-120
section scripts/tests/test_factory_baseline.py lines 487-633
section scripts/tests/test_factory_baseline.py lines 1063-1114
section scripts/tests/test_factory_baseline.py lines 1560-1685
section scripts/tests/test_repository_settings.py lines 126-132
section scripts/tests/test_repository_settings.py lines 305-314
section docs/agents/history.md heading Escapes
section docs/agents/factory.md heading Modes of work
section docs/agents/pull-requests.md lines 20-20
section AGENTS.md heading Hard safety rules
section AGENTS.md heading Handoffs
section .github/workflows/dotnet-verification.yml lines 248-252
section .github/workflows/dotnet-verification.yml lines 350-354
section .github/CODEOWNERS lines 13-13
section scripts/mac-checks.sh lines 15-30
section docs/adr/review-map.md lines 150-155
```

## Open questions for Hari

None.

## Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract of section 4, a requirement of section 5 or the scope of section 3, or when an existing test fails.
