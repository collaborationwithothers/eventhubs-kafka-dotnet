Revision: 1

# weekly-page: one page per week from the rows, and a cache so a daily build can reach back four weeks

This plan covers two pull requests, in order. The first adds a script that turns a rows document into one short page per week, with last week beside it, and a second file that lists the units behind the page. The second lets the rows run reuse stored GitHub responses, so a daily build can cover four weeks without reading every pull request again.

Base commit: `main` at `544a36926f14e6e08f833cffa2cebfc4bc77c78e`. Repository citations are read there unless another ref is named.

Terms. A "rows document" is the output of `scripts/factory-baseline.py --format rows` (schema `factory-rows-v1`, issue #1108). A "unit" is one row of it: a merged pull request or a closed issue. A "week" is an ISO 8601 week in UTC, Monday to Sunday, written `YYYY-Www` with the ISO year, for example `2026-W53`. A unit belongs to the week of its `finished_at`. A "size group" is the row's `size.group`: `small`, `medium`, `large`, or `null`, which the page calls `not sized`. A value is "readable" when it is not `null`. The "window" is the set of merged pull requests one rows run reads.

## 1. Goal and authority

The issue's `Outcome` and `Acceptance criteria`, quoted from issue #1109:

> ## Outcome
>
> There is one short page per week. For each of the three measured numbers it shows the median this week, the median last week, and the worst unit by name with a link. The numbers are grouped by size of work. Tokens read "not measured".
>
> ## Acceptance criteria
>
> - [ ] The page fits one screen.
> - [ ] No mean is shown without the median.
> - [ ] Each number links to the rows behind it.
> - [ ] The page states the minimum number of units it needs to show a trend.
> - [ ] A week with fewer units than that minimum says so and shows no trend.

Recognized decisions on issue #1109, in creation order:

- [Decision 8200618388](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1109#issuecomment-8200618388): the page is a stored snapshot, rebuilt every day; the current week fills in as work merges.
- [Decision 8200631147](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1109#issuecomment-8200631147): each daily build recomputes the last 4 weeks; an older week keeps the numbers of its last build.
- [Decision 8200661000](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1109#issuecomment-8200661000): the minimum is 5 units per size group per week; a group below it says so and shows no trend.
- [Decision 8200904261](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1109#issuecomment-8200904261): each build keeps the rows it stored before, reads GitHub only for work merged or closed since the last build, and recomputes the fault counts of the last 4 weeks from git history.
- [Decision 8201010526](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1109#issuecomment-8201010526): for faults found after merge the page shows how many units had at least one fault out of all units, not the median; the worst unit is still named. This is an exception to "show the median" for this one number.

Parent issue #1107 adds one binding criterion: "No new check, gate or required step is added to the factory by this work." This plan adds none. The one workflow line it adds runs the new script's own tests, as the workflow does for every script under `scripts/`.

What starts the daily build and where the pages are kept is issue #1110. This plan gives that build its two commands and decides neither point.

Item-level approval: issue #1109 does not carry `ready-for-agent` at planning time. Implementation waits for it under docs/agents/factory.md "Item lifecycle" step 2.

## 2. What planning found

1. Measured on 2026-12-29 at `9e5385d5351d2aa83394f6385e135918e1e386ca`, on the planning Mac, with a `gh` shim that logged each call: `factory-baseline.py --format rows --limit 20` took 100 s and 220 GitHub requests; `--limit 60` took 274 s and 599 requests. The 60 merges spanned 2026-12-25T16:35:54Z to 2026-12-29T21:13:55Z, 4.2 days.
2. Of those 599 requests, 300 were the five per-pull-request routes (`pulls/N`, its `reviews`, `comments` and `commits`, and `issues/N/comments`), 60 were `actions/runs`, 70 were issue routes (`issues/N`, `issues/N/comments`, `issues/N/events`), 13 were reaction routes, and 4 were list routes.
3. `--limit` accepts at most 200 (`MAX_LIMIT`, `scripts/factory-baseline.py` line 31), and `test_cli_bounds` pins that 201 is refused and 200 accepted in the default format (`scripts/tests/test_factory_baseline.py` lines 240 to 262). At the pace of finding 1, 200 merges are about 2 weeks.
4. `gh api rate_limit` read on 2026-12-29 for the agent account: `limit` 5000 for the core resource.
5. Estimate (basis: findings 1 and 3, 2026-12-29): four weeks plus the comparison week is about 500 merges, about 38 minutes and about 5,000 requests for one full recompute. Decision 8200904261 follows from this.
6. Every GitHub request of the script passes through one function, `gh_api_json` (`scripts/factory-baseline.py` line 309); `gh_api_object` and `gh_api_list` call it.
7. GitHub's page for "List repository issues" (https://docs.github.com/en/rest/issues/issues?apiVersion=2022-11-28, read on 2026-12-29 through a fetch subagent) states for `since`: "Only show results that were last updated after the given time." It states that the route returns pull requests too, and that `state` accepts `open`, `closed` and `all`.
8. `GET repos/{repo}/issues?state=all&since=2026-12-29T21:30:00Z` read on 2026-12-29 returned 8 entries, each with `updated_at` after the timestamp: open and closed issues and pull requests, the pull requests with a `pull_request` key.
9. Not shown by any read: whether a review submitted on a pull request moves that pull request's `updated_at`. Pull requests #1081 and #1116 were read for it; in both, a later comment or the merge moved `updated_at` after the review, so they settle nothing. Section 4.8 lists this as a known limit.
10. On the 60 merges of finding 1, 59 pull request rows had 0 inferred later fixes and 1 had 1; loops ranged from 0 to 6 with a median of 1; Hari's actions ranged from 0 to 4 with a median of 2. Of 16 item rows, 5 were incomplete and 1 had no pull request, so 6 had no size group.
11. A prototype of section 4, kept outside the repository, rendered that document: one page of 26 lines for `2026-W53` and a rows file of 94 lines. The literal texts in the test map come from the same prototype.
12. The `.NET verification` job names each script test file in its own step (`.github/workflows/dotnet-verification.yml` lines 336 to 357); a test file with no step does not run there. Commit `fb1cbb42fcfe72d1263f3c0be1d54e0534b0bb38`, by the agent account, added such a step for another script.
13. `scripts/adr-reading.py` lines 4 to 8: where `docs/adr/review-map.md` does not cover a changed file, the reading list is longer, never shorter. A script that the map does not list fails no check.

## 3. Scope

### Pull request 1: weekly-page

Files allowed to change:

- `scripts/factory-weekly.py` (new)
- `scripts/tests/test_factory_weekly.py` (new)
- `.github/workflows/dotnet-verification.yml`: one added step, section 4.7

Size estimate (estimate, basis: the prototype of section 2 finding 11 at about 110 lines without input checks, and the test map, 2026-12-29): 250 to 400 lines in the script, 500 to 800 in the test file, 2 in the workflow; 3 files.

### Pull request 2: rows-cache

Files allowed to change:

- `scripts/factory-baseline.py`
- `scripts/tests/test_factory_baseline.py`

Size estimate (estimate, basis: one wrapper around `gh_api_json`, two options and the test map, 2026-12-29): 120 to 220 lines in the script and 300 to 500 in the test file; 2 files.

### Both

Paths that must not change: every other path. In particular no file under `docs/`, no skill, no file under `results/` or `scenarios/`, and in the workflow no trigger, permission, job or existing step.

`scripts/` and `.github/workflows/` are Hari-only paths (`.github/CODEOWNERS` line 13; AGENTS.md hard safety rule 8), so Hari merges both pull requests. Neither depends on the other to merge green; the order is the order of value: the page first, the reach second.

Out of scope: what runs the daily build, where the pages and the cache directory are kept, and how older weeks are reached from one place (#1110); token attribution (#1111); the five worst sessions (#1112).

## 4. External contracts

Issue #1110 will run these commands and publish these files, and Hari reads the page, so everything in this section is pinned. Code structure and helper names are the implementer's.

### 4.1 Command line of the page script

`python3 -I scripts/factory-weekly.py --rows FILE --out-dir DIR [--weeks N]`

- `--rows` and `--out-dir` are required. `--weeks` is an integer from 1 to 8, default 4.
- The script reads `FILE`, writes files only under `DIR`, and creates `DIR` when it is missing. It calls neither git nor GitHub, reads no clock, and uses only the Python standard library.
- Exit 0: done. Exit 2: usage error. Exit 3: `FILE` cannot be read, is not JSON, or is not a rows document as section 4.2 requires. On 2 and 3 stdout is empty, stderr is one line starting `factory-weekly: error: `, and no file is written or changed.
- The script builds every output text before it writes the first file.

### 4.2 Input

The script accepts a document whose `schema` is exactly `factory-rows-v1` and reads from it: `repository` (must match `^[A-Za-z0-9._-]+/[A-Za-z0-9._-]+$`), `revision` (a string of at least 12 characters), `pull_request_selection_capped` (boolean), `window.earliest_merged_at`, `window.latest_merged_at` (both timestamps of the form `YYYY-MM-DDTHH:MM:SSZ`, or both `null`), `window.has_older_merges_beyond_limit` (boolean), `not_attributed.later_fixes` (objects with an integer `pull_request` and a string `reason` matching `^[a-z_]+$`), `not_attributed.escape_issues` (integers), and of each row: `kind` (`pull_request` or `item`), `number` (integer), `finished_at` (timestamp), `size.changed_lines` and `size.group`, `faults_after_merge.inferred_later_fixes.count` and `.fixing_pull_requests`, `faults_after_merge.recorded_escapes.count` and `.issues`, `hari_actions.count`, `loops.count`, and the `not_read` list of each of those five objects where present. A count is an integer of at least 0 or `null`. `size.group` is one of the three names or `null`. A reason code in `not_read` matches `^[a-z_]+$`.

A document that breaks any of these is refused with exit 3. No other text of the document reaches an output file. The numbers, the repository name, the timestamps and the reason codes are the only input values written.

### 4.3 Which weeks get files

1. With `window.latest_merged_at` `null`, the script writes nothing, prints the one line `no weeks: the rows document holds no merged pull request` and exits 0.
2. The newest week is the week of `window.latest_merged_at`. The candidate weeks are the newest week and the `N - 1` weeks before it.
3. A week is covered when the window holds every pull request merged in it. That is so when `pull_request_selection_capped` and `window.has_older_merges_beyond_limit` are both `false`, or when `window.earliest_merged_at` is earlier than the week's Monday 00:00:00Z. A window that starts exactly at that instant does not cover the week.
4. For each covered candidate week the script writes two files, `DIR/<week>.md` (the page, section 4.4) and `DIR/<week>-rows.md` (the rows file, section 4.5), replacing files of those names. It touches no other file in `DIR`. This is how a week older than the run's reach keeps the numbers of its last build (decision 8200631147).
5. Stdout holds one line per candidate week, newest first: `<week> written <DIR>/<week>.md` or `<week> not covered`.
6. "Last week" on a page is the week before the page's week. It is read from the same document, whether or not it is a candidate week, and is used only when it is covered.

Output files are ASCII, use `\n` line ends and end with one `\n`.

### 4.4 The page

The page of week `W`, with `P` the week before it, has these lines in this order. `<o/r>` is `repository`.

```
# Factory week <W>

Work finished from <Monday of W, YYYY-MM-DD> to <Sunday of W, YYYY-MM-DD> (UTC), beside week <P>. Data up to <window.latest_merged_at>, revision <first 12 characters of revision>.

A figure needs at least 5 units in its size group. Below that the page shows no trend.

## Pull requests

<table or the no-units line>

## Issues

<table or the no-units line>

- Recorded escapes, pull requests with at least one: <A> this week<links>, <B> last week.
- Tokens: not measured.
- Not attributed in this run: <K> later fixes, <E> escape issues ([rows](<W>-rows.md#not-attributed)).
```

**Tables.** `## Pull requests` covers rows of kind `pull_request`, `## Issues` rows of kind `item`. A table starts with the two lines

```
| Size | Units | Faults after merge | Hari's actions | Loops |
|---|---|---|---|---|
```

and has one line per size group, in the order `small`, `medium`, `large`, `not sized`. A size group with no unit in `W` and none in `P` (or `P` not covered) has no line. When no size group has a line, the table is replaced by the one line `No units this week or last week.`

A table line is `| <size> | <T> (<L>) | <faults cell> | <actions cell> | <loops cell> |`. `T` is the number of units of that kind and size group in `W`. `L` is the same for `P`, or `-` when `P` is not covered.

**Cells.** For one cell, the values are the unit values of the metric over the `T` units: `faults_after_merge.inferred_later_fixes.count` for faults, `hari_actions.count` for Hari's actions, `loops.count` for loops. `r` is the number of readable values in `W` and `rp` the number in `P`. A cell is built from these parts, in this order:

1. The figure, as a link: `[<figure>](<W>-rows.md#<fragment>)`. The fragment is `pull-requests-` or `issues-` followed by `small`, `medium`, `large` or `not-sized`.
   - With `r` under 5 the figure is `fewer than 5 units`.
   - Otherwise, for faults it is `<F> of <r>`, with `F` the number of readable values of at least 1.
   - Otherwise, for the other two it is `median <M>`. `M` is the median of the readable values, the mean of the two middle values when `r` is even. It is written as an integer when whole and otherwise with one decimal, for example `1.5`.
2. The comparison, only when `r` is at least 5:
   - ` (last week not covered)` when `P` is not covered;
   - ` (last week fewer than 5 units)` when `rp` is under 5;
   - otherwise ` (last week <F> of <rp>)` for faults and ` (last week <M>)` for the other two, computed over `P` the same way.
3. The worst unit, only when a readable value in `W` is above 0: `; worst [#<n>](<url>): <value>`. It is the unit with the highest value; among equals the latest `finished_at`, then the highest number. `<url>` is `https://github.com/<o/r>/pull/<n>` for a pull request and `https://github.com/<o/r>/issues/<n>` for an issue.
4. The unread count, only when `T - r` is above 0: `; <T - r> not read`.

A group under the minimum therefore says so, shows no figure and no comparison, and still names its worst unit, which is a fact about one unit and not a trend.

**Closing lines.** `A` is the number of pull request rows of `W` whose `recorded_escapes.count` is at least 1, or `not read` when that count is `null` on any pull request row of `W`. `<links>` is empty when `A` is 0 or `not read`; otherwise it is ` (` + the units as `[#<n>](<url>)`, ascending by number, joined by `, ` + `)`. `B` is the same count for `P`, or `not covered` when `P` is not covered. `K` and `E` are the lengths of `not_attributed.later_fixes` and `not_attributed.escape_issues`; they describe the whole run, not one week.

**One screen.** A page has at most 30 lines. The fixed lines and two full tables give 27.

**No mean.** The page and the rows file show no mean other than the median of an even count, which is labelled `median`.

### 4.5 The rows file

```
# Rows of factory week <W>

The units behind [<W>](<W>.md).

```

Then, for `Pull requests` and after it `Issues`, and within each for the size groups in the order of section 4.4, one block for each kind and size group that has a unit in `W`:

```
## <Pull requests or Issues>: <size>

| Unit | Finished | Changed lines | Later fixes | Recorded escapes | Hari's actions | Loops | Not read |
|---|---|---|---|---|---|---|---|
<one line per unit>

```

A unit line is `| [#<n>](<url>) | <finished_at> | <changed lines> | <later fixes> | <escapes> | <actions> | <loops> | <reasons> |`, with the units ordered by `finished_at` as a time, then by number. A `null` value is written `not read`. `<later fixes>` is the count followed, when `fixing_pull_requests` is not empty, by ` (` + its entries as pull request links joined by `, ` + `)`. `<escapes>` is the count followed the same way by the `issues` entries as issue links. `<reasons>` is the reason codes of the row's five objects, without repeats, ascending, joined by `, `, or `-` when there is none.

The file ends with

```
## Not attributed

- Later fixes: <entries or none>
- Escape issues: <entries or none>
```

where a later-fix entry is `[#<n>](<pull request url>) <reason>` and an escape entry is `[#<n>](<issue url>)`, each list in the document's order and joined by `, `.

The heading texts fix the link fragments of section 4.4 under GitHub's heading rule: `## Pull requests: not sized` is `#pull-requests-not-sized`, `## Issues: small` is `#issues-small`, `## Not attributed` is `#not-attributed`.

### 4.6 What the page does not show

- The definitions of the three numbers. They are in the rows document's `definitions` and in `scripts/factory-baseline.py`; the page repeats none.
- Titles and any other free text from GitHub.
- A trend across more than two weeks.

### 4.7 Workflow step

In `.github/workflows/dotnet-verification.yml`, directly after the step `Test the factory baseline script`, pull request 1 adds exactly:

```
      - name: Test the factory weekly script
        run: python3 -I -m unittest discover -s scripts/tests -p test_factory_weekly.py -v
```

### 4.8 Cache of GitHub responses (pull request 2)

Decision 8200904261 asks that a build keep what it stored, read GitHub only for new or changed work, and recompute fault counts from git. Pull request 2 meets it by storing the GitHub responses behind the rows, not the rows. Rows are then built by the existing code from stored and fresh responses alike, so the rows document keeps its schema and every rule of issue #1108, and the fault counts are computed from git on every run as they are today.

**Options.**

- `--cache-dir DIR` is accepted only with `--format rows`. With another format it is a usage error (exit 2).
- With `--format rows`, `--limit` accepts 1 to 600. With the other formats it keeps 1 to 200 and its present error text.
- Without `--cache-dir` the script behaves as on the base commit: it writes no file and makes the same requests.

**Cached routes.** A response is stored when the `gh` call succeeded, the body parsed as JSON and has the shape its caller requires (a list of objects on a paged list route, an object otherwise), and its route, with its `per_page` and `page` parameters where it has them, is one of these. Each stored response has an owner number.

| Route under `repos/{repo}/` | Owner |
|---|---|
| `pulls/{n}`, `pulls/{n}/reviews`, `pulls/{n}/comments`, `pulls/{n}/commits` | `n` |
| `issues/{n}`, `issues/{n}/comments`, `issues/{n}/events` | `n` |
| `actions/runs?head_sha={sha}` | the pull request it is requested for |

No other route is stored. In particular these are requested on every run: `labels`, `issues?labels=escape&state=all`, `issues?state=closed&since=...`, `issues/comments/{id}/reactions`, and the `git/trees`, `git/blobs` and `contents` routes.

**State.** `DIR/state.json` is a JSON object with exactly `schema` (`"factory-baseline-cache-v1"`), `repository` and `changed_since`, in this order. Nothing else about the layout of `DIR` is pinned.

**A run with `--cache-dir`.**

1. A missing `DIR` is created. With no `state.json` the run makes no changed-list request and starts from whatever responses `DIR` holds.
2. A `state.json` that is not such an object, or whose `repository` is not the run's `--repo`, is a failure (exit 3).
3. With a `state.json`, the first GitHub request of the run is the changed list: `repos/{repo}/issues?state=all&since={changed_since}`, paged like every list, with the existing incomplete-pagination failure. For each entry, every stored response owned by its `number` is discarded, whether or not that number is in this run's window.
4. After that, a request for a cached route with a stored response is answered from `DIR` with no `gh` call. A stored response that cannot be read as JSON counts as absent and is requested and stored again.
5. A response is stored when it is received, whole or not at all, so a run that fails later keeps what it read.
6. When the run exits 0, it writes `state.json` with `changed_since` set to the time the run started, from the system clock in UTC, minus 3,600 seconds, as `YYYY-MM-DDTHH:MM:SSZ`. A run that fails leaves `state.json` as it was.

**What follows.** With the same GitHub state, a run with a filled cache prints the same bytes as a run without `--cache-dir`. A first run fills the cache at the cost of a full run; because a failed run keeps what it read, a run that stops on GitHub's request allowance is repeated later and continues from there.

**Known limits.** The rows definitions do not change, so these go into the option's help text and the pull request description, not into `definitions`.

- A change that does not move the `updated_at` of its issue or pull request is not seen. Reactions are therefore never stored. Whether a review alone moves `updated_at` is not shown (section 2, finding 9); a review that does not would stay unread until something else changes that pull request.
- A check re-run after the merge is not seen, because the runs route has no changed list. The rows read only the final head's runs, and a re-run after the merge is rare.
- The 3,600 seconds allow for a clock that differs from GitHub's by up to an hour. A larger difference can hide a change.
- The remedy for any doubt is to delete `DIR`; the next run reads everything again.

## 5. Requirements

Pull request 1:

R1. WHEN the script is given a valid rows document, THEN it writes the two files of each covered candidate week and prints the lines of section 4.3, and exits 0.

R2. WHEN a size group has at least 5 readable values in the week, THEN its cell shows the figure of section 4.4: the share for faults, the median for Hari's actions and loops. WHEN it has fewer, THEN the cell reads `fewer than 5 units` and shows no figure and no comparison.

R3. WHEN last week is covered and has at least 5 readable values, THEN the cell shows last week's figure beside this week's. WHEN last week is not covered or has fewer, THEN the cell says which.

R4. WHEN a readable value in the week is above 0, THEN the cell names the worst unit with its link and value under the tie rule of section 4.4. WHEN none is, THEN it names none.

R5. WHEN a value is `null`, THEN it is left out of the figure and counted as `not read`; it is never read as 0.

R6. WHEN a unit's `finished_at` falls in a week under ISO 8601 in UTC, THEN the unit is in that week's files and in no other.

R7. WHEN a candidate week is not covered under section 4.3, THEN no file is written for it and stdout says `not covered`.

R8. WHEN a page links to the rows file, THEN the fragment names a heading that the rows file of the same week holds whenever that group has a unit in the week, and the rows file follows section 4.5.

R9. WHEN a page is written, THEN it has at most 30 lines, states the minimum of 5, reads `Tokens: not measured.`, and shows no mean other than a labelled median.

R10. WHEN the same document and options are given twice, THEN the files are byte-identical, and files of other names in `DIR` are untouched.

R11. WHEN the input or the options are invalid under sections 4.1 and 4.2, THEN the exit code is 2 or 3 as stated, stdout is empty, stderr is one prefixed line and no file is written or changed.

R12. WHEN the document holds no merged pull request, THEN the script writes nothing, prints the line of section 4.3 item 1 and exits 0.

Pull request 2:

R13. WHEN `--cache-dir` is given with a format other than `rows`, or `--limit` is above 600 with `rows`, THEN the exit code is 2. WHEN `--limit` is 600 with `rows`, THEN it is accepted.

R14. WHEN a run with `--cache-dir` follows a successful one and GitHub reports no change, THEN it requests only the changed list and the routes that are never stored, and prints the same bytes as the first run and as a run without `--cache-dir`.

R15. WHEN the changed list names a number, THEN every stored response it owns is discarded and read again when needed, including when the number is outside the run's window. WHEN it does not name a number, THEN that number's stored responses are used.

R16. WHEN a run with `--cache-dir` fails, THEN `state.json` is unchanged and the responses it stored remain.

R17. WHEN a run with `--cache-dir` exits 0, THEN `state.json` holds the three keys of section 4.8 with `changed_since` one hour before the run's start. WHEN `state.json` is malformed or names another repository, THEN the exit code is 3. WHEN a stored response is unreadable, THEN it is requested again and the run succeeds.

## 6. Invariants and safety

- Neither script makes a model call, and both use only the Python standard library. `factory-weekly.py` reaches neither git nor GitHub.
- `factory-baseline.py` writes only under `--cache-dir`, and only when that option is given. It still calls `gh api` without `--paginate` and without GraphQL.
- AGENTS.md hard safety rule 12: the page script writes no free text from GitHub (section 4.2), so a title or comment by an untrusted author cannot reach a page or a link. The cache stores responses as data; the existing trust filters run on them exactly as on fresh responses.
- AGENTS.md hard safety rule 11: every figure on the page is a count or a median of counts from the rows document. The inferred fault count keeps its `inferred` label in the rows document; the page column is headed `Faults after merge` and the rows file column `Later fixes`.
- AGENTS.md hard safety rule 7: a GitHub response of the cached routes holds no secret of this repository, and the cache directory is not committed by this plan; where it is kept is #1110.
- Existing tests. No existing test is changed, removed or loosened. Pull request 2 adds one check that could meet an existing fixture, the limit of 600 for `rows`, and no existing test passes a limit above 200 with `--format rows`. If an existing test's fixture is rejected by a new check, the implementer does exactly one of: (a) changes the fixture so it passes the new check, keeping every assertion and the boundary the test exercises; (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what this plan's checks produce. The rule never permits removing a case, loosening an assertion or changing a check. The pull request's implementation notes list each such change with the check that forces it.

## 7. Test map

### Pull request 1

All tests are methods of a new class `FactoryWeeklyTests` in `scripts/tests/test_factory_weekly.py`. Each runs `python3 -I scripts/factory-weekly.py` as a subprocess on a rows document that the test writes to a temporary directory. Repository `o/r`; `revision` forty times `a`.

"Unit defaults": a pull request row with size group `small`, 10 changed lines, every count 0, empty lists and no `not_read`. "All covered" means `pull_request_selection_capped` and `has_older_merges_beyond_limit` both `false`.

Fixture F1, all covered, `window.latest_merged_at` `2026-12-26T10:00:00Z`: pull requests #101 to #105 finished at 10:00:00Z on 2026-12-14 to 2026-12-18, with loops 0, 1, 1, 2, 3, Hari's actions 1, 1, 2, 2, 2, later fixes 0, 0, 0, 0, 1; pull requests #111 to #116 finished at 10:00:00Z on 2026-12-21 to 2026-12-26, with loops 0, 0, 1, 2, 2, 5, Hari's actions 2, 2, 2, 2, 2, 4, later fixes 0, 0, 0, 0, 0, 2, and #116 with `fixing_pull_requests` [120, 121].

| Test | Requirement | Input | Expected | Rejects |
|---|---|---|---|---|
| `test_weekly_page_text` | R1, R2, R3, R4 | F1, `--weeks 1` | stdout is `2026-W52 written <DIR>/2026-W52.md`; `2026-W52.md` equals the text below this table, byte for byte | a mean in place of the median (loops would read 1.7); the median for faults; a missing comparison |
| `test_weekly_minimum_units` | R2, R3 | all covered; medium pull requests with loops 1 each: 4 in `2026-W52` and 5 in `2026-W51`; then the same with 5 and 4 | first: the loops cell is `[fewer than 5 units](2026-W52-rows.md#pull-requests-medium); worst [#<n>](...): 1` with no `last week`; second: it starts `[median 1](2026-W52-rows.md#pull-requests-medium) (last week fewer than 5 units)` | `<=` at the minimum; a median under 5 units; a comparison under 5 units |
| `test_weekly_unread_values` | R5 | all covered; in `2026-W52`, 7 item rows of size `small` with loops 3, 3, 3, 3, 3, `null`, `null`; 6 item rows of size `medium` with loops 2, 2, 2, 2, `null`, `null`; 1 item row with size group `null` and every count `null` | small loops cell `[median 3](2026-W52-rows.md#issues-small) (last week fewer than 5 units); worst [#<n>](https://github.com/o/r/issues/<n>): 3; 2 not read`; medium `[fewer than 5 units](2026-W52-rows.md#issues-medium); worst [#<n>](...): 2; 2 not read`; a line `not sized` with `1 (0)` whose loops cell is `[fewer than 5 units](2026-W52-rows.md#issues-not-sized); 1 not read` | `null` read as 0 (small would read median 3 still but with no `not read`, medium would show a median) |
| `test_weekly_week_boundaries` | R6 | all covered; pull requests finished at `2026-12-27T23:59:59Z`, `2026-12-28T00:00:00Z` and `2027-01-03T23:59:59Z`; latest `2027-01-03T23:59:59Z`; `--weeks 2` | files `2026-W53.md`, `2026-W53-rows.md`, `2026-W52.md`, `2026-W52-rows.md` and no other; the `2026-W53` page reads `Work finished from 2026-12-28 to 2027-01-03 (UTC), beside week 2026-W52.` and its small line starts `\| small \| 2 (1) \|` | weeks that start on Sunday; the calendar year in place of the ISO year (`2027-W01`) |
| `test_weekly_coverage` | R7, R3 | `has_older_merges_beyond_limit` `true`; units in `2026-W52` and `2026-W53`; latest in `2026-W53`; `--weeks 2`; run once with `earliest_merged_at` `2026-12-21T00:00:00Z` and once with `2026-12-20T23:59:59Z`; a third run with the first value, `has_older_merges_beyond_limit` `false` and `pull_request_selection_capped` `true` | first and third: stdout `2026-W53 written ...` then `2026-W52 not covered`, no `2026-W52` file, and the `2026-W53` units cell reads `<T> (-)`; with at least 5 units the figure is followed by ` (last week not covered)`, and the escapes line ends `not covered last week.`; second: both weeks written | `<=` at the week start; a partial week shown as whole; reading only one of the two flags |
| `test_weekly_rows_file` | R8 | F1 with `not_attributed.later_fixes` [{4, `no_old_lines`}] and `escape_issues` [1009], and #115 with `loops.count` `null` and `not_read` [`no_workflow_runs`]; `--weeks 1` | `2026-W52-rows.md` holds the heading `## Pull requests: small`; the line `\| [#116](https://github.com/o/r/pull/116) \| 2026-12-26T10:00:00Z \| 10 \| 2 ([#120](https://github.com/o/r/pull/120), [#121](https://github.com/o/r/pull/121)) \| 0 \| 4 \| 5 \| - \|`; the line `\| [#115](https://github.com/o/r/pull/115) \| 2026-12-25T10:00:00Z \| 10 \| 0 \| 0 \| 2 \| not read \| no_workflow_runs \|`; the last four lines `## Not attributed`, blank, `- Later fixes: [#4](https://github.com/o/r/pull/4) no_old_lines` and `- Escape issues: [#1009](https://github.com/o/r/issues/1009)`; and every `#fragment` that the page links to in `2026-W52-rows.md` is the GitHub fragment of a heading in that file | a link to a heading that does not exist; a `null` written as 0 |
| `test_weekly_worst_unit` | R4 | all covered; 5 small pull requests in one week: #1 and #2 with loops 3, #2 finished later; #3 and #4 with Hari's actions 2 and the same `finished_at`; every later-fix count 0 | loops cell ends `; worst [#2](https://github.com/o/r/pull/2): 3`; actions cell ends `; worst [#4](https://github.com/o/r/pull/4): 2`; the faults cell holds no `worst` | the lowest number on a tie; a worst unit with value 0 |
| `test_weekly_closing_lines` | R9 | F1 with #116 and #112 at `recorded_escapes.count` 1; then F1 with #111 at `null` | first: `- Recorded escapes, pull requests with at least one: 2 this week ([#112](https://github.com/o/r/pull/112), [#116](https://github.com/o/r/pull/116)), 0 last week.`; second: `- Recorded escapes, pull requests with at least one: not read this week, 0 last week.`; both pages hold `- Tokens: not measured.` and the minimum line of section 4.4 | a `null` escape count read as 0; tokens as a number |
| `test_weekly_one_screen` | R9 | all covered; one week with a pull request and an item in each of the four size groups, and the same in the week before | the page has exactly 27 lines; neither file holds the word `mean` or `average` in any letter case | a page that grows with the number of units |
| `test_weekly_deterministic_and_keeps_other_files` | R10 | F1, `--weeks 2`, with `DIR` already holding `2026-W40.md` (text `old`) and a stale `2026-W52.md` | after two runs the four written files are byte-identical between the runs, `2026-W40.md` still reads `old`, and `2026-W52.md` is the new page | deleting or rewriting other weeks; set order leaking into the files |
| `test_weekly_failures` | R11 | six runs into a `DIR` holding `keep.md`: `--rows` naming no file; a file that is not JSON; `schema` `factory-rows-v2`; F1 with one row lacking `loops`; F1 with `repository` `o/r](x)`; F1 with a `number` that is the string `1](x)`; and two usage runs, `--weeks 0` and `--weeks 9` | the six: exit 3; the two: exit 2; every run: empty stdout, stderr one line starting `factory-weekly: error: `, and `DIR` holding only `keep.md` | a partly written week; text from the document reaching a link |
| `test_weekly_no_merged_pull_request` | R12 | a document with no rows and both window timestamps `null` | exit 0, stdout exactly `no weeks: the rows document holds no merged pull request`, `DIR` empty or absent | a crash on `null` |

The page that `test_weekly_page_text` expects:

```
# Factory week 2026-W52

Work finished from 2026-12-21 to 2026-12-27 (UTC), beside week 2026-W51. Data up to 2026-12-26T10:00:00Z, revision aaaaaaaaaaaa.

A figure needs at least 5 units in its size group. Below that the page shows no trend.

## Pull requests

| Size | Units | Faults after merge | Hari's actions | Loops |
|---|---|---|---|---|
| small | 6 (5) | [1 of 6](2026-W52-rows.md#pull-requests-small) (last week 1 of 5); worst [#116](https://github.com/o/r/pull/116): 2 | [median 2](2026-W52-rows.md#pull-requests-small) (last week 2); worst [#116](https://github.com/o/r/pull/116): 4 | [median 1.5](2026-W52-rows.md#pull-requests-small) (last week 1); worst [#116](https://github.com/o/r/pull/116): 5 |

## Issues

No units this week or last week.

- Recorded escapes, pull requests with at least one: 0 this week, 0 last week.
- Tokens: not measured.
- Not attributed in this run: 0 later fixes, 0 escape issues ([rows](2026-W52-rows.md#not-attributed)).
```

### Pull request 2

All tests are new methods of `FactoryBaselineTests` in `scripts/tests/test_factory_baseline.py`, on the file's temporary git repository, fake `gh` and `rows_defaults`. "Cache fixture": two merged pull requests, #1 linked to closed issue 10 and #2 with no linked issue; issue 10 has one comment that carries the confirmation marker, so its reactions route is requested. `C` is a new temporary directory. The changed-list route of a run is built by the test from the `changed_since` it reads in `C/state.json`.

| Test | Requirement | Input | Expected | Rejects |
|---|---|---|---|---|
| `test_cache_options` | R13 | `--cache-dir C` with `--format json` and with `--format markdown`; `--format rows --limit 601`; `--format rows --limit 600` on the cache fixture | exit 2, 2, 2, 0; after the first three `C` does not exist | a cache active in the other formats; one bound for every format |
| `test_cache_second_run_requests` | R14 | cache fixture; run A without `--cache-dir`; run B with it; the calls log is cleared; run C with it, the changed list returning `[]` | A, B and C print the same bytes; run A logs no route holding `state=all`; run B logs none either; run C logs exactly: the changed list, the labels route, the escape issues route, the closed-issues route and the reactions route of issue 10's comment | storing nothing; storing the reactions or list routes; a changed-list request on the first run |
| `test_cache_changed_number_is_read_again` | R15 | cache fixture, run with `--cache-dir C`; then `issues/1/comments` gains a comment by Hari and `pulls/2/reviews` gains a review by Hari; the changed list returns entries with numbers 1 and 999; second run | #1's `hari_actions.count` is 1 higher than in the first run; #2's row is unchanged; the second run logs `pulls/1`, its three sub-routes, `issues/1/comments` and #1's runs route, and no route of `pulls/2` or `issues/2` | ignoring the changed list; discarding the whole cache on any change; a failure on a number the cache does not hold |
| `test_cache_discards_outside_window` | R15 | cache fixture; run 1 with `--limit 2`; run 2 with `--limit 1`, the changed list naming the older pull request; run 3 with `--limit 2`, the changed list `[]` | run 3 logs the older pull request's `pulls/{n}` route | discarding only for numbers in the window |
| `test_cache_failed_run` | R16 | cache fixture, run 1 with `--cache-dir C`; then a third merged pull request #3 whose `pulls/3/reviews` route returns a JSON object, which the list reader refuses and the cache does not store; run 2; then the route is corrected; run 3 | run 2 exits 3 and `C/state.json` has the bytes it had after run 1; run 3 exits 0, its changed list carries run 1's `changed_since`, and it logs no call for `repos/<repo>/pulls/3` without a sub-route | moving `changed_since` on a failed run; dropping what a failed run read |
| `test_cache_state` | R17 | cache fixture, one run with `--cache-dir C`, with the test's clock read before and after; then every file under `C` except `state.json` is overwritten with `{`; a second run, changed list `[]`; then `state.json` gets `repository` `other/repo`; a third run; then `state.json` is overwritten with `[]`; a fourth run | after run 1 `state.json` has exactly the keys `schema`, `repository`, `changed_since` in this order, `schema` `factory-baseline-cache-v1`, and `changed_since` between the two clock reads minus 3,600 s, to the second; run 2 exits 0 with run 1's stdout and logs `pulls/1`; runs 3 and 4 exit 3 with one prefixed stderr line | an unreadable stored response served or fatal; another repository's cache used |

The 48 existing tests of the file pass unchanged.

## 8. Deployment assumptions

None. Both scripts run where `factory-baseline.py` runs today. The changed-list route was read live (section 2, finding 8) and its `since` rule is cited (finding 7). The one behaviour no read shows (finding 9) is not assumed: section 4.8 lists it as a known limit with its effect.

## 9. Acceptance commands

Pull request 1:

1. `python3 -I -m unittest discover -s scripts/tests -p test_factory_weekly.py -v` exits 0 and reports the 12 tests as passed.
2. `python3 scripts/factory-baseline.py --limit 60 --format rows > "$TMPDIR/rows.json"` then `python3 -I scripts/factory-weekly.py --rows "$TMPDIR/rows.json" --out-dir "$TMPDIR/weekly" --weeks 2`, in a checkout of the pull request's head rebased on the current `main`, exits 0. The pull request description quotes stdout and the newest page in full.
3. `npm run check:docs` before the cold review, under docs/agents/pull-requests.md rule 8.

Pull request 2:

4. `python3 -I -m unittest discover -s scripts/tests -p test_factory_baseline.py -v` exits 0 and reports the 48 existing tests and the 6 new ones as passed.
5. Two runs of `python3 scripts/factory-baseline.py --limit 60 --format rows --cache-dir "$TMPDIR/cache"` behind a `gh` shim that logs each call, as in section 2 finding 1: both exit 0. The pull request description gives the request count and the seconds of each run, and whether the two outputs are byte-identical; where they differ it names the rows that differ and the GitHub change behind each.
6. `python3 scripts/factory-baseline.py --limit 5 --format json` still prints schema `factory-baseline-v1`.
7. `npm run check:docs` before the cold review.

## 10. Deferred work

None. The daily build itself is issue #1110 and is not part of this plan's goal.

## 11. Plan-check questions

(a) Effort that scales with a number unknown at planning time. The page script: linear in the rows of one document, no request. The cache: the first run costs what a full run costs, about 10 requests per merge (section 2, finding 1), bounded by `--limit` (at most 600) and stopped by GitHub's allowance, after which a repeat continues (section 4.8). A later run requests the changed list, bounded by `--max-pages`, plus the routes of changed and new numbers. `git blame` and `git diff --numstat` run for the whole window on every run as today; with `--limit` 600 that is up to three times today's largest window, with the existing 60 s timeout on each git command. No new cap is set.

(b) Stricter or broader than the authority:

- Decision 8200904261 says "each build keeps the rows it stored before". Section 4.8 stores the GitHub responses behind the rows, not the rows. The effect the decision names is kept: GitHub is read only for new or changed work, and fault counts are recomputed from git. It is also narrower than the limit the decision records: a late comment by Hari on a merged pull request is read again, because the comment moves `updated_at`. Hari's approval of this plan is asked to confirm this reading.
- The same decision says a build reads GitHub "only for work merged or closed since the last build". Section 4.8 also reads the changed list, the routes it never stores, and every number the changed list names. This is broader in requests and exists to keep stored data from going stale.
- Decision 8200631147 says each daily build recomputes the last 4 weeks. Section 4.3 writes a week only when the window covers it, so a run whose `--limit` does not reach 4 weeks writes fewer and says so. `--weeks` defaults to 4 and `--limit` goes to 600 so that the build of #1110 can reach them; the pace of section 2 finding 1 puts 5 weeks at about 500 merges (estimate).
- Decision 8201010526 replaces the median by the share for faults. The Outcome's "median this week, the median last week" therefore holds for two of the three numbers.
- The Outcome names "the three measured numbers". The row holds two fault counts. The table shows the inferred later fixes, and the recorded escapes are one closing line, because one issue carries the `escape` label and a share per size group would be empty every week.
- "Size of work" on the page has a fourth group, `not sized`, for units with no size group, so that no unit is left off the page.
- The minimum of 5 is applied to readable values, not to units, since a figure is computed from readable values only.
- "The page fits one screen" is fixed as at most 30 lines. Table lines are long because each cell carries its links; on a narrow screen the table scrolls sideways.
- Pull requests and issues are two tables, not one. The issue asks for neither.

Nothing else is broader than the issue's outcome.

(c) Tests that depend on code or data outside `main` and the pull request: none. The page tests write their own rows documents. Their shape is the one `build_rows` prints on `main` (`scripts/factory-baseline.py` line 1942) and that `test_rows_document_shape` pins. The cache tests use the file's fake `gh`.

(d) Routes:

- The `.NET verification` job (`.github/workflows/dotnet-verification.yml`, job at line 246, 20 minutes at line 251) runs each named test file. Pull request 1 adds its own step (section 4.7); commit `fb1cbb42fcfe72d1263f3c0be1d54e0534b0bb38` shows such an added step passing the gates. Pull request 2 adds tests to a file the job already runs (line 353).
- `scripts/mac-checks.sh --python` accepts any `test_*.py` of `scripts/tests` (its usage text, lines 15 to 30).
- `scripts/adr-reading.py` does not fail on a file the review map does not list (section 2, finding 13).
- `.github/CODEOWNERS` line 13 gives `/scripts/` to Hari; AGENTS.md hard safety rule 8 gives him the workflow. He merges both.
- `scripts/tests/test_repository_settings.py` runs `factory-baseline.py` without `--format rows` and without `--cache-dir` (lines 305 to 314); section 4.8 leaves that path unchanged.

(e) Checks the plan defines: the input check of section 4.2. Its expected shape, the schema name and the patterns are constants of the script, fixed independently of the document it judges. The cache's `state.json` check compares the stored repository with the run's `--repo`, an argument. Neither takes its rule from the data it judges.

(f) none.

## 12. Sources

- Issue #1109 body and its five decisions; issue #1107 body; issue #1110 body.
- `scripts/factory-baseline.py`, `scripts/tests/test_factory_baseline.py` and `.github/workflows/dotnet-verification.yml` at the base commit.
- GitHub REST documentation, "List repository issues", https://docs.github.com/en/rest/issues/issues?apiVersion=2022-11-28, read on 2026-12-29 through a fetch subagent that quoted the page.
- Live reads of 2026-12-29 through `gh api`: `rate_limit`; `repos/{repo}/issues?state=all&since=2026-12-29T21:30:00Z`; issues and reviews of pull requests #1081 and #1116.
- Measurements and the prototype of section 2, run on the planning Mac outside the repository.

## Reading list

```reading-list
base 544a36926f14e6e08f833cffa2cebfc4bc77c78e
change scripts/factory-weekly.py
change scripts/tests/test_factory_weekly.py
change .github/workflows/dotnet-verification.yml
change scripts/factory-baseline.py
change scripts/tests/test_factory_baseline.py
section scripts/factory-baseline.py lines 28-34
section scripts/factory-baseline.py symbol parse_args
section scripts/factory-baseline.py symbol gh_api_json
section scripts/factory-baseline.py symbol gh_api_object
section scripts/factory-baseline.py symbol gh_api_list
section scripts/factory-baseline.py symbol select_merged_prs
section scripts/factory-baseline.py symbol fetch_workflow_runs
section scripts/factory-baseline.py symbol closed_issues_since
section scripts/factory-baseline.py symbol build_rows
section scripts/factory-baseline.py symbol main
section scripts/tests/test_factory_baseline.py lines 23-48
section scripts/tests/test_factory_baseline.py lines 240-272
section scripts/tests/test_factory_baseline.py lines 2391-2500
section scripts/tests/test_factory_baseline.py lines 2501-2544
section scripts/tests/test_repository_settings.py lines 305-314
section .github/workflows/dotnet-verification.yml lines 246-252
section .github/workflows/dotnet-verification.yml lines 336-357
section .github/CODEOWNERS lines 13-13
section scripts/mac-checks.sh lines 15-30
section scripts/adr-reading.py lines 1-9
section AGENTS.md heading Hard safety rules
section AGENTS.md heading Handoffs
section docs/agents/factory.md heading Modes of work
```

## Open questions for Hari

None.

## Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract of section 4, a requirement of section 5 or the scope of section 3, or when an existing test fails.
