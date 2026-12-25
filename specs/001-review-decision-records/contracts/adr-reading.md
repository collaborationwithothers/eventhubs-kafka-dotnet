# Contract: `scripts/adr-reading.py`

```text
adr-reading.py --comparison REV (--reviewed REV | --staged) [--main-rev REV]
```

`--main-rev` defaults to `origin/main`. The script reads `docs/adr/review-map.md` and the records from that revision, and the changed files from git: from the merge base of `--comparison` and the reviewed commit (or `HEAD` with `--staged`) to the reviewed commit or the index. It writes no file.

## Output on success, exit code 0

```text
read 2 of 24 records, 5012 bytes, from <commit>
docs/adr/ADR-004.md	2100 bytes	docs/networking/hub-firewall.md: `docs/networking/` (Network layout)
docs/adr/ADR-010.md	2912 bytes	docs/networking/hub-firewall.md: `docs/networking/` (Network layout)
```

- One line for each record, in number order, with tabs between the fields. The numbers above are examples.
- The third field gives the first reason in path order: the row that covers the file, `named in <path>`, `<path> has no row in docs/adr/review-map.md`, or `links not checked since this record changed`.
- When no record applies, the first line is `read 0 of 24 records` and one line for each matching row gives `none`, the row's path and its reason.
- When the change adds or edits a file `docs/adr/ADR-<NNN>.md`, a last line asks for its row under "Records" to be added or checked, with the version that `git hash-object` prints for the changed file.

## Failures, nothing on standard output

| Exit code | When |
|---|---|
| 1 | no file changed |
| 2 | wrong arguments, or a revision that does not exist |
| 3 | not in a git repository, a git command failed, or the table is missing or breaks a rule in data-model.md |

Each failure prints one line on standard error: `adr-reading: error: <what>; read every record in docs/adr/`.

## In `scripts/review-reading.py`

A section `== decision records ==` stands between `== rubric documents ==` and `== governance grep ==` in every run. It holds the output above. The script is taken from `--main-rev`, like the other helpers, and gets the same comparison, reviewed revision or `--staged`, and main revision. If it fails, the section holds `read every record in docs/adr/` and the error goes under `== warnings ==`. The section is not cut by `--max-bytes`, because a list that is cut would hide a record. It is about 2,600 bytes at the median and 3,500 at most (plan check 8063411659, over 60 merges, before the last links were added). The existing warning above 30,000 bytes still counts the whole output.
