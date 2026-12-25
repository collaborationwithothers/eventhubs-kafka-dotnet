# Contract: the manual workflows

All three follow `.github/workflows/c18-attribution-extract.yml`: only `workflow_dispatch`; a first step that requires `refs/heads/main` and checks the shape of the three IDs; the private runner label; the `parchwell-scenarios` environment; pinned actions; the renewable Azure CLI session. Permissions are `contents: read`, `id-token: write` and `actions: read`.

| | `keep-published-inputs.yml` | `rejudge.yml` |
|---|---|---|
| Input | none; it handles every listed run and skips a phase already kept after checking it | `target`: a covered scenario ID or `all-old` |
| Reads | public manifest and pods artifacts, `run-evidence` | `published-inputs` |
| Writes to Azure | `published-inputs`, create-only | nothing |
| Public artifact | the keep table | `report.json` and `report.md` per result |
| Fails when | a phase is not fully kept | a value differs, or a result could not be judged |
| Concurrency | one at a time | one at a time |
| Time limit | 180 minutes (policy; research.md R10) | 180 minutes (policy) |
| Checkout | the run's `main` commit | the same, with full history |

- `published-inputs-smoke.yml` has no input and a 30 minute limit (policy). It writes, re-creates, reads and deletes one synthetic file under `smoke/`, reads one pinned file of each old phase, and publishes a small report: each check, its outcome and the free disk space.
- The keep and re-judge workflows never delete anything in `published-inputs`.
- The storage account's name comes from the archive manifest's `account_host`, checked by the pattern in `c18_attribution_extract.py`. The repository does not state it.
- No step prints a setting, an input row or an ID. A failed scan prints the file name and the kind of problem.
- Under `docs/agents/factory-control.md` "Scenario workflow dispatch", a dispatch needs an approved plan that names it or a decision by Hari.
