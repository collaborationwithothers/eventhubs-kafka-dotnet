# Quickstart: validate the wider test gate

Prerequisites: Python 3.12 or later, git, and `origin/main` fetched. No .NET build is needed.

1. **Unit tests of the gate.** Expected: all pass.

   ```bash
   python3 -I -m unittest discover -s scripts/tests -p test_check_tests.py -v
   ```

2. **The verifier gate is unchanged.** Expected: no output from the first command, and all tests of the second pass (on Linux; on a Mac use `./scripts/mac-checks.sh --python scripts/tests/test_check_verifier_tests.py`).

   ```bash
   git diff --stat origin/main...HEAD -- scripts/check-verifier-tests.py scripts/tests/test_check_verifier_tests.py
   python3 -I -m unittest discover -s scripts/tests -p test_check_verifier_tests.py
   ```

3. **Routing and wiring.** Expected: all pass.

   ```bash
   python3 -I -m unittest discover -s scripts/tests -p test_gate_route.py
   python3 -m unittest discover -s infra/scripts/phase/tests -p test_workflow.py
   ```

4. **This branch.** Expected: `check-tests: 0 findings`, because the change edits no file under `tests/`.

   ```bash
   python3 -I scripts/check-tests.py
   ```

5. **Replay for SC-004.** For each first-parent merge on `main` in the 30 days before the pull request that changed `tests/`, run the gate with `--base <merge>^1 --head <merge>`. Count the merges with findings, how many of those touched a Hari-only path, and how many touched none. The last number leaves out approvals that another gate caused, so label it an upper bound of new approvals. Put all three counts and the command in the pull request before Hari merges it.
