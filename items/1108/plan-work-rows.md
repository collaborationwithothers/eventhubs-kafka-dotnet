Revision: 1

# work-rows: one row per finished piece of work, from the baseline script

This plan covers one pull request. It adds a third output format, `rows`, to `scripts/factory-baseline.py`. The new output holds one row per merged pull request and one row per closed linked issue, each with faults found after merge, Hari's actions, loops, a size group and a tokens field that reads "not measured". The two existing formats and the requests they make stay as they are.

Base commit: `main` at `81d5eb0f3dcd5a6efb2663bd0a0679aed85c7dc3`. Repository citations are read there unless another ref is named.

Terms. A "window" is the set of merged pull requests one run of the script reads: the newest `--limit` merges on the first-parent history of `--rev`. A "window pull request" is one of them. An "item" is an issue that a window pull request links to, as the script already resolves it (`resolve_linked_issue`). A "fix pull request" is a window pull request whose title holds a fix word (section 4.4). "Blame" is `git blame`, which names the commit that last changed a line. A "cold-review record" is a pull request comment that starts with `<!-- cold-review-record:v1 -->`.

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

Recognized decision: [decision 8190254280](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1108#issuecomment-8190254280) on issue #1108, points 1 to 4:

1. Faults found after merge are inferred from later pull requests that fix the same files; no label is needed.
2. The row shows two separate counts: inferred later fixes and recorded escapes.
3. A fault counts in the week its work merged, so it sits on the row of the work that caused it.
4. Size is changed lines (added plus removed) with fixed cut points: under 100, 100 to under 2,000, and 2,000 and over.

Parent issue #1107 adds one binding criterion that applies here: "No new check, gate or required step is added to the factory by this work." This plan adds none: the new format is run by hand or by a later issue's script, and nothing requires it.

Item-level approval: issue #1108 does not carry `ready-for-agent` at planning time. Implementation waits for it under docs/agents/factory.md "Item lifecycle" step 2.

## 2. What planning found

All trials below were run by script on local git history; none is a claim about future weeks.

1. The rule "a later pull request with a fix word in its title, charged to every earlier pull request that changed one of the same files" was tried on the 200 newest merged pull requests at `3612bc4ef389868e6579a8375302ab8ea6f5dc4c` (22.7 days). 11 titles held a fix word. Each fix shared a file with a median of 3 earlier pull requests in the 7 days before it, and at most 16. 33 of 200 pull requests were charged at least once.
2. The sharper rule of section 4.4, which charges only the pull requests that last changed the lines the fix removes or rewrites, was tried on the 200 newest merged pull requests at the base commit. The same count of 11 fix pull requests charged a median of 1 window pull request each, and at most 6. 4 fixes charged exactly one, and 4 charged none because every line they changed was last changed before the window.
3. Decision point 1 says "fix the same files". The rule of section 4.4 is narrower: the same lines, which are always in the same files. It is narrower than the decision's words. It was described to Hari in the session before decision point 2 as a sharpening the plan would make, and it was untested then. Finding 2 is its test. Hari's approval of this plan confirms the narrowing; it is listed again in section 11 (b).
4. The title rule has two known errors that this plan does not remove. It misses a fix whose title has no fix word: pull request #1010, which fixed the one issue labelled `escape` (#1009), is titled "Stop reporting capture_loss for an accepted statistics report (issue 1009)". It counts a title that uses a fix word for something else: pull request #987, "Require executed evidence before a serious review fix is reviewed again (issue 983)", changes a rule. The rows therefore mark this count as inferred and name the fixing pull requests, so a reader can open them.
5. One issue carries the `escape` label (#1009) and its body names no pull request (read through `gh api` on 2026-12-29). Under section 4.5 it is listed as not attributed.
6. `GET repos/{repo}/actions/runs?head_sha={sha}` returns an object with a `workflow_runs` list whose entries carry `event` and `run_attempt`. Read on 2026-12-29 for the head commit `f76a5e537d124d47c138aa70f16002d6e3327b3a` of pull request #1091: `total_count` 2, both entries `event` `pull_request` and `run_attempt` 1. GitHub's REST documentation for this route was not read; the live read is the source.
7. Pull request #1091 has cold-review records for rounds 1 and 2 as comments 8180977840 and 8180978878, each with a `round` field in its JSON block (read on 2026-12-29).
8. On the base commit the 27 tests of `scripts/tests/test_factory_baseline.py` pass (206 s on the planning Mac), `python3 scripts/factory-baseline.py --limit 5 --format json` prints schema `factory-baseline-v1`, and `--format rows` exits 2 as an invalid choice.

## 3. Scope

Files allowed to change:

- `scripts/factory-baseline.py`
- `scripts/tests/test_factory_baseline.py`

Paths that must not change: every other path. In particular no workflow, no file under `docs/`, no skill and no file under `results/` or `scenarios/`.

`scripts/` is a Hari-only path (docs/agents/factory.md "Modes of work"), so Hari merges the pull request.

Size estimate (estimate, basis: the size of comparable additions in the same script and its tests, 2026-12-29): 300 to 450 changed lines in the script and 450 to 700 in the test file, 2 files.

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
| `window` | object: `earliest_merged_at`, `latest_merged_at`, `has_older_merges_beyond_limit` (the boolean `select_merged_prs` already returns) |
| `definitions` | object of strings, section 4.9 |
| `rows` | list of row objects, section 4.3 |
| `not_attributed` | object: `later_fixes` and `escape_issues`, sections 4.4 and 4.5 |

`rows` is ordered by `finished_at` ascending, then `kind` (`item` before `pull_request`), then `number` ascending.

### 4.3 Row

Every row has these keys, in this order:

| Key | Pull request row | Item row |
|---|---|---|
| `kind` | `"pull_request"` | `"item"` |
| `number` | pull request number | issue number |
| `finished_at` | the pull request's `merged_at` | the issue's `closed_at` |
| `linked_issue` | linked issue number or `null` | key absent |
| `pull_requests` | key absent | ascending list of the item's window pull request numbers |
| `size` | section 4.6 | section 4.6 |
| `faults_after_merge` | sections 4.4, 4.5 | sections 4.4, 4.5 |
| `hari_actions` | section 4.7 | section 4.7 |
| `loops` | section 4.8 | section 4.8 |
| `tokens` | `"not measured"` | `"not measured"` |

There is one pull request row per window pull request. There is one item row per linked issue whose `state` is `closed`; an open linked issue has no item row. A closed issue whose `closed_at` is not a timestamp is a payload failure (exit 3).

A value that cannot be read is `null`, and the object that holds it has a `not_read` key: an ascending list of the reason codes this section defines. An object with nothing unreadable has no `not_read` key. No unreadable value is written as 0.

Each of `size`, `hari_actions`, `loops`, and the two objects inside `faults_after_merge` has a `source` key: a non-empty list of strings. Each string is a REST route as the script requests it, without `per_page` and `page`, or a git command line with its commits written as full SHAs.

**Item completeness.** An item's pull requests are complete when `window.has_older_merges_beyond_limit` is `false`, or when the issue's `created_at` is later than `window.earliest_merged_at`. Otherwise an earlier pull request of the item may lie outside the window. Then the item row's `size.changed_lines`, `size.group`, both fault counts, `hari_actions.count` and `loops.count` are `null`, and each of those objects lists `pull_requests_before_window` in `not_read`. The lists of numbers (`fixing_pull_requests`, `issues`) and the `parts` are still given for the window pull requests.

### 4.4 Inferred later fixes

`faults_after_merge.inferred_later_fixes` is an object: `count`, `fixing_pull_requests` (ascending list), `status` (always `"inferred"`), `source`.

1. A fix pull request is a window pull request whose GitHub `title` matches, anywhere, the regular expression `(?i)\b(?:fix|fixes|fixed|correct|corrects|corrected|repair|repairs|repaired|revert|reverts|reverted|regression)\b`.
2. For a fix pull request F with merge commit M and first parent P, the old lines are the lines of every hunk of `git diff -U0 --no-renames P M` whose old range has a count above 0.
3. Each old line is blamed at P with `git blame --first-parent`. With `--first-parent`, a line is attributed to the commit on the first-parent history that brought it in, which for a merged pull request is its merge commit.
4. F charges each window pull request E, other than F, whose merge commit is blamed for at least one old line. F charges E once, however many lines.
5. A pull request row's `count` is the number of fix pull requests that charge it, and `fixing_pull_requests` lists them.
6. An item row's `fixing_pull_requests` is the union over its window pull requests, without the item's own pull requests. Its `count` is the length of that list, or `null` under "Item completeness".
7. A fix pull request that charges no window pull request is listed in `not_attributed.later_fixes` as `{"pull_request": N, "reason": R}`, ascending by N. R is `no_old_lines` when F has no old line, and `outside_window` otherwise.
8. A git failure in steps 2 or 3 is a failure of the run (exit 3).

### 4.5 Recorded escapes

`faults_after_merge.recorded_escapes` is an object: `count`, `issues` (ascending list), `source`.

1. The escape issues are the entries of `repos/{repo}/issues?labels=escape&state=all` that have no `pull_request` key and whose author is trusted under the script's existing `is_trusted_item`.
2. An escape issue names pull request N when its `body` holds `/pull/N` or matches the script's existing `BARE_HASH_RE` with N.
3. A pull request row counts each escape issue that names it, once. An item row counts the union over its window pull requests.
4. An escape issue that names no window pull request is listed in `not_attributed.escape_issues` by number, ascending.
5. When the repository has no `escape` label (the existing `label_missing` case), every row's `count` is `null` with `escape_label_missing` in `not_read`, `issues` is empty, and `not_attributed.escape_issues` is empty.

An issue that names several pull requests counts on each of them. The row lists the issue so the reader can open it.

### 4.6 Size

`size` is an object: `changed_lines`, `group`, `binary_files`, `source`.

- For a pull request row, `changed_lines` is the sum of added and removed lines over `git diff --numstat --no-renames P M`. A file that numstat reports as `-` adds 0 lines and 1 to `binary_files`.
- For an item row, both are sums over its window pull requests.
- `group` is `"small"` for `changed_lines` under 100, `"medium"` for 100 to 1,999, and `"large"` for 2,000 and over.

### 4.7 Hari's actions

`hari_actions` is an object: `count`, `parts`, `source`.

- Pull request row: `count` is the existing `hari_pr_touch_total`. `parts` has `pr_reviews`, `pr_comments` and `merged` (0 or 1), the three existing addends.
- Item row: `count` is the existing `total_hari_touches_across_issue_and_prs`. `parts` has `issue_comments`, `decisions_recorded_by_agent`, `ready_for_agent_labels`, `confirmation_thumbs_up` and `pull_request_actions`, the five existing addends.

The counting rules are the existing ones in `build_report` and `analyze_issue`; this plan changes none.

### 4.8 Loops

`loops` is an object: `count`, `parts`, `source`. `count` is the sum of the parts, or `null` when any part is `null`.

Pull request row parts:

- `cold_review_rounds_after_first`: the number of cold-review records on the pull request (the existing `rounds_recorded`) minus 1. With no record it is `null`, reason `no_cold_review_record`.
- `check_reruns`: over the entries of `workflow_runs` from `repos/{repo}/actions/runs?head_sha={head}` whose `event` is `pull_request`, the sum of `run_attempt` minus 1. `{head}` is the pull request's `head.sha`. With no `head.sha` it is `null`, reason `no_head_commit`. With no such entry it is `null`, reason `no_workflow_runs`. A response that is not an object with a `workflow_runs` list of objects, or an entry whose `run_attempt` is not an integer of at least 1, is a payload failure (exit 3). The route is paged with `per_page=100&page=N` up to `--max-pages`, with the existing incomplete-pagination failure.

Item row parts:

- `plan_revisions_after_first`: over the item's plan comments, the sum of the recorded revision minus 1 (0 with no plan comment).
- `blocking_plan_checks`: the existing `rounds_with_blocking_findings` of the item.
- `cold_review_rounds_after_first` and `check_reruns`: each the sum over the item's window pull requests, or `null` when it is `null` for any of them, with that pull request's reason.

Only the final head commit's runs are read. A check re-run on an earlier push is not counted; the definition text says so.

### 4.9 Definitions

`definitions` has exactly these keys, each a non-empty string: `row`, `finished_at`, `size`, `inferred_later_fixes`, `recorded_escapes`, `hari_actions`, `loops`, `tokens`, `not_read`, `provisional`.

The texts live in one constant of the script and nowhere else in the repository. Each states its rule from this section, including the cut points, the fix-word list and the reason codes. `provisional` states that both fault counts of a row can rise after the row is first printed, because a fix or an escape issue can arrive later. The wording is the implementer's.

### 4.10 Existing formats

With `--format json` or `--format markdown`, the output bytes and the set of `gh api` routes requested are the same as on the base commit for the same repository state. In particular the script requests no `actions/runs` route and runs no `git blame` and no `git diff --numstat` in those formats.

## 5. Requirements

R1. WHEN `--format rows` is given and the run succeeds, THEN stdout is one document of section 4.2 and the exit code is 0.

R2. WHEN the window holds a pull request, THEN `rows` holds exactly one pull request row for it. WHEN a linked issue is closed, THEN `rows` holds exactly one item row for it. WHEN a linked issue is open, THEN `rows` holds no item row for it.

R3. WHEN a row is written, THEN its `size` follows section 4.6, with 99 lines `small`, 100 and 1,999 `medium`, and 2,000 `large`.

R4. WHEN a fix pull request rewrites or removes a line that a window pull request's merge last changed, THEN that pull request's row counts it under section 4.4. WHEN a fix pull request charges no window pull request, THEN it is in `not_attributed.later_fixes` with its reason.

R5. WHEN an escape issue names a window pull request, THEN that row counts it under section 4.5. WHEN it names none, THEN it is in `not_attributed.escape_issues`. WHEN the label is missing, THEN the counts are `null` with `escape_label_missing`.

R6. WHEN a row is written, THEN `hari_actions` follows section 4.7 and equals the existing totals for the same pull request or issue.

R7. WHEN a row is written, THEN `loops` follows section 4.8, and a part that cannot be read is `null` with its reason, and `count` is then `null`.

R8. WHEN an item's pull requests are not complete under section 4.3, THEN the item row's counts are `null` with `pull_requests_before_window`.

R9. WHEN the same repository state and arguments are given twice, THEN the two outputs are byte-identical.

R10. WHEN `--format json` or `--format markdown` is given, THEN section 4.10 holds.

R11. WHEN a git command or a GitHub payload of sections 4.4 to 4.8 fails or is malformed, THEN the exit code is 3, stdout is empty and stderr is one prefixed line.

R12. WHEN a row is written, THEN `tokens` is the string `"not measured"`.

## 6. Invariants and safety

- The script still writes nothing to disk, git or GitHub, uses only the Python standard library, calls `gh api` without `--paginate` and without GraphQL, and makes no model call.
- AGENTS.md hard safety rule 12: issue bodies and comments from authors outside the trusted set are not read as records. Section 4.5 item 1 applies the existing filter.
- AGENTS.md hard safety rule 11: the inferred count is labelled `"status": "inferred"` in every row.
- No existing test is changed, removed or loosened. The plan adds no check that could reject an existing fixture, so plan rule 2 of the `plan-pr` skill has no case here; if an existing test fails, the implementer stops under the stop rule.

## 7. Test map

All tests are new methods of `FactoryBaselineTests` in `scripts/tests/test_factory_baseline.py`, on the file's existing temporary git repository and fake `gh`. Each names one wrong implementation it rejects.

| Test | Requirement | Input | Expected | Rejects |
|---|---|---|---|---|
| `test_rows_document_shape` | R1, R2, R12 | 2 merged pull requests; #1 links closed issue 10, #2 links open issue 11 | `schema` `factory-rows-v1`; top-level keys exactly those of 4.2 in order; 3 rows: 2 `pull_request`, 1 `item` (number 10); every row `tokens` `"not measured"`; `definitions` keys exactly those of 4.9 | an item row for an open issue; tokens as 0 or `null` |
| `test_rows_size_boundaries` | R3 | 4 pull requests changing 99, 100, 1,999 and 2,000 lines; a fifth adding one binary file and 5 text lines | groups `small`, `medium`, `medium`, `large`; fifth: `changed_lines` 5, `binary_files` 1, `small` | `<=` in place of `<` at either cut point; a crash on `-` |
| `test_rows_inferred_later_fixes` | R4 | #1 adds `a.txt` (3 lines); #2 adds `b.txt` (3 lines); #3 "Fix the parser" rewrites line 2 of `a.txt`; #4 "Fix docs" only adds a file; #5 "Prefix cleanup" rewrites line 2 of `b.txt`; #6 "Correct both" rewrites line 1 of `a.txt` and line 1 of `b.txt`; #7 "Revert seed" rewrites a line of a file that the repository's first commit added and no pull request changed | #1: `count` 2, `fixing_pull_requests` [3, 6]; #2: `count` 1, [6]; #3 to #7: `count` 0; `not_attributed.later_fixes` is [{4, `no_old_lines`}, {7, `outside_window`}]; every `status` `inferred` | charging by shared file (#3 and #5 would each be charged by #6); matching "Prefix" (#2 would be charged by #5); charging a fix to itself |
| `test_rows_item_excludes_own_fixes` | R4 | closed issue 10 with #1 and #3 of the case above; closed issue 12 with #2 | item 10: `fixing_pull_requests` [6], `count` 1; item 12: [6], `count` 1 | counting #3 against its own item |
| `test_rows_recorded_escapes` | R5 | escape issue 50, body "caused by #1, see https://github.com/<repo>/pull/2"; escape issue 51, body with no number; escape-labelled pull request 52; escape issue 53 by an untrusted author naming #1 | #1 and #2: `count` 1, `issues` [50]; `not_attributed.escape_issues` [51] | counting the labelled pull request or the untrusted issue |
| `test_rows_escape_label_missing` | R5 | labels route without `escape` | every row: `recorded_escapes.count` `null`, `not_read` [`escape_label_missing`], `issues` [] | writing 0 |
| `test_rows_hari_actions_match_baseline` | R6 | the inputs of `test_hari_touches_labels_reactions_and_plan_weight` with the linked issue closed, run in both formats | each pull request row `count` equals that pull request's `hari_pr_touch_total` in the json report; the item row `count` equals `total_hari_touches_across_issue_and_prs`; `parts` sum to `count` | a second, drifting count |
| `test_rows_loops_pull_request` | R7 | #1: 3 cold-review records; runs `pull_request` attempt 1, `pull_request` attempt 3, `merge_group` attempt 2. #2: no record; runs present, all attempt 1. #3: 1 record; `workflow_runs` empty. #4: 1 record; no `head.sha` | #1: parts 2 and 2, `count` 4. #2: `cold_review_rounds_after_first` `null`, `check_reruns` 0, `count` `null`, `not_read` [`no_cold_review_record`]. #3: 0, `null`, `count` `null`, `not_read` [`no_workflow_runs`]. #4: 0, `null`, `count` `null`, `not_read` [`no_head_commit`] and no `actions/runs` request for it | counting the `merge_group` run; 0 for a missing record |
| `test_rows_loops_item` | R7 | closed issue 10 with #1 and #3 above plus a plan comment at Revision 3 and plan checks: one with a `Blocking findings:` list, one `Blocking findings: none` | `plan_revisions_after_first` 2, `blocking_plan_checks` 1, `cold_review_rounds_after_first` 2, `check_reruns` `null`, `count` `null`, `not_read` [`no_workflow_runs`] | summing a `null` part as 0 |
| `test_rows_item_incomplete` | R8 | `--limit 1` with 2 merged pull requests of closed issue 10, the issue created before both | the item row: `size.changed_lines`, `size.group`, both fault counts, `hari_actions.count`, `loops.count` all `null`, each with `pull_requests_before_window`; `pull_requests` lists the one window pull request | a partial sum shown as the total |
| `test_rows_item_complete_when_created_in_window` | R8 | `--limit 2` with 3 merged pull requests; closed issue 10 created after the older window merge, linked to the newest | the item row's counts are integers and it has no `pull_requests_before_window` | nulling every item whenever older merges exist |
| `test_rows_deterministic` | R9 | one fixture run twice | the two stdout byte strings are equal | set or dict order leaking into lists |
| `test_rows_other_formats_request_no_new_routes` | R10 | one fixture run with `json` and with `markdown` | no logged `gh` call holds `actions/runs`; json top-level keys are exactly the 10 existing ones | row work running in every format |
| `test_rows_malformed_runs_payload` | R11 | `actions/runs` route returns a list; then an entry with `run_attempt` 0 | exit 3, empty stdout, stderr starts `factory-baseline: error: ` (both cases) | treating a bad payload as no runs |

R10's byte equality is also held by the 27 existing tests, which pass unchanged.

## 8. Deployment assumptions

None. The script runs where it runs today, against git and `gh api`. The one new route was read live (section 2, finding 6).

## 9. Acceptance commands

1. `python3 -I -m unittest discover -s scripts/tests -p test_factory_baseline.py -v` exits 0 and reports the 27 existing tests and the 14 new ones as passed. On a Mac the gate-equivalent partial run is `./scripts/mac-checks.sh --python test_factory_baseline.py`.
2. `python3 scripts/factory-baseline.py --limit 50 --format rows > "$TMPDIR/rows.json"` exits 0 in a checkout of `main` with the pull request merged or checked out; a one-line Python read of the file prints schema `factory-rows-v1` and a `pull_request` row count equal to `measured_pull_requests`. The pull request description quotes that line and the `not_attributed` object.
3. `python3 scripts/factory-baseline.py --limit 5 --format json` still prints schema `factory-baseline-v1`.
4. `npm run check:docs` before the cold review, under docs/agents/pull-requests.md rule 8.

## 10. Deferred work

None.

## 11. Plan-check questions

(a) Effort that scales with a number unknown at planning time: the number of fix pull requests in the window and the files each changes, which sets the count of `git blame` runs; and one `actions/runs` request sequence per window pull request. Both are bounded by `--limit` (at most 200) and `--max-pages`. A blame that exceeds the script's existing 60 s git timeout fails the run (exit 3). No further cap is set.

(b) Stricter or broader than the authority: section 4.4 charges by changed lines, which is narrower than decision point 1's "the same files" (section 2, finding 3). Section 4.3 adds "Item completeness", which the issue does not name; it follows from the criterion that an unreadable value is not shown as a number. Section 4.5 item 2 fixes how an escape issue "links" a pull request, which docs/agents/history.md "Escapes" leaves open. Nothing is broader than the issue's outcome.

(c) Tests that depend on code or data outside `main` and the pull request: none. Every test uses the file's fake `gh` and a temporary git repository.

(d) Routes: the `.NET verification` workflow names `test_factory_baseline.py` once (`.github/workflows/dotnet-verification.yml` line 353), and runs it with the planned tests added; the plan changes no existing test. `scripts/tests/test_repository_settings.py` line 311 runs `factory-baseline.py` with `--disposition-cutoff` and no `--format`, then asserts the routes it requested; section 4.10 leaves both unchanged. `scripts/mac-checks.sh --python` accepts a test file of `scripts/tests` (its usage text). `docs/adr/review-map.md` lists both changed files already.

(e) Checks the plan defines: none. The format reports; it accepts or rejects no data beyond the payload-shape failures of section 4.8, whose expected shape is fixed in the script.

(f) none.

## 12. Sources

- Issue #1108 body and [decision 8190254280](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1108#issuecomment-8190254280); issue #1107 body.
- `scripts/factory-baseline.py` and `scripts/tests/test_factory_baseline.py` at the base commit.
- docs/agents/history.md "Escapes" at the base commit.
- Live reads of 2026-12-29 through `gh api`: `repos/{repo}/actions/runs?head_sha=f76a5e537d124d47c138aa70f16002d6e3327b3a`, issue comments 8180977840 and 8180978878, issue #1009, `repos/{repo}/issues?labels=escape&state=all`.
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
section scripts/factory-baseline.py symbol analyze_issue
section scripts/factory-baseline.py symbol check_escape_label
section scripts/factory-baseline.py symbol build_report
section scripts/factory-baseline.py symbol main
section scripts/tests/test_factory_baseline.py lines 23-120
section scripts/tests/test_factory_baseline.py lines 487-633
section scripts/tests/test_factory_baseline.py lines 1560-1685
section scripts/tests/test_repository_settings.py lines 126-132
section scripts/tests/test_repository_settings.py lines 305-314
section docs/agents/history.md heading Escapes
section docs/agents/factory.md heading Modes of work
section docs/agents/pull-requests.md lines 20-20
section AGENTS.md heading Hard safety rules
section AGENTS.md heading Handoffs
section .github/workflows/dotnet-verification.yml lines 350-354
section scripts/mac-checks.sh lines 15-30
section docs/adr/review-map.md lines 150-155
```

## Open questions for Hari

None.

## Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract of section 4, a requirement of section 5 or the scope of section 3, or when an existing test fails.
