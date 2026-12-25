# Quickstart: check the feature

Run from the repository root of the build branch.

1. **Tests**: `python3 -I -m unittest discover -s scripts/tests -p test_review_reading.py -v`. All pass.
2. **A real change**: with a commit that edits `charts/parchwell/templates/serviceaccounts.yaml`, run `python3 -I scripts/adr-reading.py --comparison HEAD~1 --reviewed HEAD --main-rev HEAD`. The list holds ADR-003.
3. **Same list twice**: run `scripts/review-reading.py` on the same change. Its `== decision records ==` section holds the same lines.
4. **Safety nets**: with a commit that adds `newfolder/x.txt`, the list holds all records. With a map whose row for ADR-004 holds another version, every list holds ADR-004. With the map deleted, exit code 3 and the instruction to read every record. In a repository whose `origin/main` has no script, the command of rule 3 prints no list.
5. **Rule texts**: `git grep -n "every ADR in" -- .agents/skills/repo-review docs/agents` finds nothing.
6. **Startup sizes**: after the commit, `python3 -I scripts/startup-bytes.py check --rev HEAD` passes. **Documents**: `npm run check:docs` gives no new warning in a changed file.
7. **Comparison**: the table of research.md R7 with, for each review, the conflict reported or not, the records listed and the bytes read.
