# Contract: the re-judge command

```text
Parchwell.Verifier --rejudge --inputs <dir> --scenario-root <dir> --runs <published_runs.json>
                   --results <repository results folder> --judge-commit <40 hex> --scenario-commit <40 hex> --out <empty dir>
```

`--inputs` holds both phase folders of one kept input set ([data-model.md](../data-model.md)). The command judges both phases of one result. It finds the result's entry in `--runs` by the run ID in the folder, and takes the pinned fingerprints, `message_list`, the source commit and the published file from that entry.

| Exit code | Meaning |
|---|---|
| 0 | Judged. No rechecked or rebuilt value differs from the published one. |
| 2 | Refused. Bad arguments, a kind that is not covered, an output folder that is not empty, or `--scenario-commit` that is not the run's source commit. |
| 3 | Judged. At least one value differs. |
| 4 | Stopped. The archive manifest does not match its pinned SHA-256; a file is missing, is not listed, or does not match the archive manifest; or the settings file has no pinned fingerprint. The message names the file. |
| 1 | Any other failure. No report is written as complete. |

- Environment variables that start with `Verifier__`, `ProducerSubjectJudge__` or `AZURE_` are ignored. Settings come only from `judge-settings.json`.
- The command opens no network connection.
- It writes `report.json` and `report.md` in `<out>/report/`, and its own judge files in `<out>/private/`. Only `report/` may be published.
- It never writes outside `--out`.
