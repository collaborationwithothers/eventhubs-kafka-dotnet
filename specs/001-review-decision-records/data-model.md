# Data Model: the links between records and files

All fields are in `docs/adr/review-map.md`, in the two tables "Records" and "Paths".

## RecordRow

| Field | Rule |
|---|---|
| `RecordRow.number` | three digits; unique; a file `docs/adr/ADR-<number>.md` exists on `main` |
| `RecordRow.version` | 40 lower-case hexadecimal characters: the git blob of the record when its links were checked |
| `RecordRow.scopeWords` | empty, or words separated by commas; compared without regard to case |
| `RecordRow.sentence` | not empty; quoted word for word from the record |

## PathRow

| Field | Rule |
|---|---|
| `PathRow.path` | not empty; unique; a final `/` covers everything below; elsewhere `*` stands for any characters except `/` |
| `PathRow.records` | `none`, `all`, or record numbers separated by spaces; `?` after a number is allowed only when that record has scope words |
| `PathRow.reason` | not empty |

## Minimum set of a change

For each changed path, old and new, the set holds:

1. every record, when no path row covers the path;
2. the records of every path row that covers it, where a number with `?` counts only if the path or the file's text, before or after, holds a scope word;
3. every record that the path or the text names, unless every covering row says `none`.

To this it adds each record on `main` that has no record row or whose version on `main` differs from its row. A record number that is not on `main` is left out: a new record is in the change itself. A change with no changed path is an error.
