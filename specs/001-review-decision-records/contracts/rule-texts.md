# Contract: the rule texts

## `.agents/skills/repo-review/SKILL.md`

1. In step 1, `the ADR index plus filename list (not full ADR texts)` becomes `the decision records to read ("Decision records" below), the ADR index plus filename list (not full ADR texts)`.
2. In the rubric, the row `anything` gets at its end: `; the decision records under "Decision records" below`.
3. `; every ADR in \`docs/adr/\`` is removed from the rows ".NET code or tests", "Terraform", "Kafka client settings", "`scenarios/`, `results/`" and "`.github/workflows/`". The row "`charts/`, `infra/scripts/`, `scripts/`" is removed, because it holds nothing else.
4. A new section stands after the rubric table, before "Governance read set":

   > ## Decision records
   >
   > Read in full, from `origin/main`, every record that the reading script lists under `== decision records ==`. This is the least to read: read any other record that a finding needs, and any record that you are unsure about. If the script did not run, or its output says so, read every record in `docs/adr/`.
   >
   > The list comes from `scripts/adr-reading.py` and the links in `docs/adr/review-map.md`, both from `origin/main`. When the diff changes a link, check it against the text of its record.

5. In "Report", a new paragraph after the one on the governance read set:

   > List each decision record you read, with the reason that the script gives or your own. If none applied, say so with the script's reason.

## `docs/agents/pull-requests.md` rule 3

`against the ADRs under docs/adr/, docs/engineering/ and the merge rule.` becomes:

> against the decision records that `git show origin/main:scripts/adr-reading.py | python3 -I - --comparison origin/main --staged` lists (every record in docs/adr/ when it fails), docs/engineering/ and the merge rule.

A stacked build uses its stacked base in place of `origin/main` after `--comparison`. The rest of rule 3 stays.

## Unchanged

`AGENTS.md`, `docs/agents/codex.md` and `docs/agents/antigravity.md` need no edit: they send the reviewer to the skill and to rule 8, and Codex's calling session already runs `review-reading.py`.
