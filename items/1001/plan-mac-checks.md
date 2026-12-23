# Plan: run the repository checks in Linux from a Mac with one command

Issue: [#1001](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1001). Set name: `mac-checks`. This is the contract-grade plan for the issue's two pull requests, in order: `arm64-linux-support`, then `mac-checks-command` (docs/agents/factory.md "Item lifecycle" step 3 "Split by scope").

Revision 2. Base: `main` at 70b0b7c33bbba75d9e17ca36563ba0ef66bf0271. Line numbers below are on that commit.

The first pull request makes the existing checks pass on native ARM64 Linux. The second adds `./scripts/mac-checks.sh`, which copies the worktree into a throwaway ARM64 Linux container and runs the checks there. Hosted CI stays the merge gate and does not change.

## 1. Goal and authority

Authority: the issue body (`updated_at` 2026-12-23T10:05:47Z when read). `ready-for-agent` was applied by `haripraghash` on 2026-12-23T10:04:33Z, and [comment 7988305695](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/issues/1001#issuecomment-7988305695) names Claude Code. `scripts/decision-log.py --issue 1001` reports no decision or approval comment. The issue has no parent and no item plan.

The binding sections, quoted:

> **Outcome.** An agent or a person on an ARM Mac can run the repository's focused checks in Linux with one documented command. A failure points to the change or to a named limit of that environment. Hosted CI remains the merge gate, and cloud sessions work as they did before.

Acceptance criteria, each with the requirement that meets it (section 4):

| # | Criterion | Requirements |
|---|---|---|
| AC1 | One documented command runs the .NET fast tier, the Python suites, and the offline chart and Terraform checks on an ARM Mac. | R5, R6, R20 |
| AC2 | The command does not use x86_64 emulation by default. | R1, R9 |
| AC3 | On unchanged `main`, every check the command runs passes, or is named as not run with the reason. No test is dropped silently. | R1 to R4, R14 to R16, R23 |
| AC4 | The command works from a git worktree and leaves the worktree's tracked files unchanged. | R10, R11 |
| AC5 | Tool versions match those hosted CI uses, and every downloaded tool is verified against a checksum pinned in the repository. | R1, R2, R12 |
| AC6 | Running an unsupported check directly on macOS stops with a message that gives the supported command. | R18, R19 |
| AC7 | A missing prerequisite, such as Docker not running, stops the command before any test starts and is named in the message. | R8 |
| AC8 | The instructions that Claude Code, Codex and Antigravity read name the command for sessions on a Mac. | R20 |
| AC9 | Checks that run directly on Linux today, in cloud sessions and hosted CI, still run there with the same commands and need no new container. | R3, R7, R21 |
| AC10 | A local run is reported as partial and never replaces the hosted gate. | R16, R20 |
| AC11 | Two sessions can run the command at the same time on one Mac without sharing build output or container names. | R10, R13 |
| AC12 | No test assertion, expected outcome or result is changed to make an environment pass. | R22 |
| AC13 | No Azure credential, GitHub token or agent sign-in is placed in an image. | R12, R13 |

Three readings and one exception that approval confirms:

- "The Python suites" are the suites hosted CI runs with `unittest discover` or `scripts/run-mutation-tests.py`, taken as whole directories, plus `.claude/hooks/tests`. Whole directories include some files of `scripts/tests` that hosted CI does not run.
- "An unsupported check" is a check that the command runs and that fails on macOS today: the shell entry points in R18 and the Python files in R19. One R18 script, `scripts/test-verify-dotnet.sh`, passes on macOS today. It gets the message too, because it runs `scripts/verify-dotnet.sh`, whose new guard would otherwise fail its cases there without naming the command. A Python file that passes on macOS stays runnable there.
- AC6 is read as covering the checks that start from a file in this repository. The `terraform` group also runs the `terraform` program directly, and on macOS `validate` and `test` fail with Terraform's own checksum error. The repository cannot change that text, so no message of ours appears there. Instead, `docs/engineering/terraform.md` "Rules" names the error and the supported command (R20). The alternative was to add macOS provider hashes, which would make every provider update cover a platform that hosted CI never tests.
- Exception to AC5: Git in the container is 2.43.0, from the pinned base image, while the hosted runner lists 2.56.1. The runner's Git floats with its image and has no version pinned in this repository. Matching it would mean compiling Git from source in the image. Every check that uses Git passed with 2.43.0 (below).

### Measured basis

Planning runs on 2026-12-23, on an ARM Mac with Docker Desktop (4 CPUs, 7.75 GiB), base commit above, in throwaway containers from `mcr.microsoft.com/dotnet/sdk` 10.0.402 (Ubuntu 24.04, linux/arm64). Most runs overlapped other work on the machine, so the times are upper-side single observations, not benchmarks. No output is committed.

| Check, on linux/arm64 | State of the source | Result | Seconds |
|---|---|---|---|
| `verify-dotnet.sh --tier fast` | base | 9 of 2044 `Parchwell.LoadGen.Tests` failed; the other five projects passed (11953 tests), as did every later stage | 457 |
| the same, `--project Parchwell.LoadGen.Tests --project Parchwell.ArchitectureTests` | base with R3 | passed, 2044 load generator tests | 286 |
| `infra/scripts/tests` (includes the phase suite) | base | 1312 passed | 354 |
| `scripts/tests` | base | 981 passed when run alone; one failure in each of 2 runs beside three busy containers (below) | 166 alone |
| `.claude/hooks/tests` and `test-verify-dotnet.sh` | base | 27 passed; checks passed | below 30 |
| mutation suite | base | 708 passed | 603 |
| `check-offline.sh` | base | passed | 364 |
| `check-loadgen-host.sh` | base | passed | 249 |
| Terraform steps, each root | base | `init` passed, `validate` and `test` failed on provider hashes | up to 139 |
| Terraform steps, each root, three at once | base with R2 | all 15 steps passed | 319 to 362 |

The checks of AC6, directly on macOS on the same day, base commit:

| Check, on macOS | Result | What the plan does |
|---|---|---|
| the 67 Python files of the three directories in R19, one run per file | 17 failed | R19 message |
| `.claude/hooks/tests`: 27 Python tests, and both shell tests | passed | nothing needed |
| `run-mutation-tests.py` with the arguments of section 3.5 | 708 passed with 5 workers, 3833 s on a busy machine | nothing needed |
| `terraform fmt`, and `check-offline.sh --terraform-test-paths` | passed | nothing needed |
| `terraform init`, `validate` and `test`, each root | `init` passed; `validate` and `test` failed in all three roots with `does not match any of the checksums recorded in the dependency lock file` | the reading above, and R20 |
| `check-offline.sh`, `check.sh` and `check-loadgen-host.sh` | stopped at once: `PARCHWELL_TOOLS_DIRECTORY` is not set, and the pinned installer that supplies it accepts only Linux x86_64 | R18 message |
| `verify-dotnet.sh --tier fast` | not run in full here; the issue records 147 of 2044 load generator tests failing at `617a5d11` | R18 message |
| `test-verify-dotnet.sh` | passed, 183 s | R18 message, because the guard in the script it tests stops its cases on macOS |

One check at a time is slower to finish than these overlapping runs. The sum of the observed times is about 54 minutes, which is an estimate and an upper-side one, because the runs competed for 4 CPUs. The options of section 3.4 exist for that reason.

What the runs showed, and where the plan uses it:

- The 9 .NET failures are exactly the cgroup capture tests that reach the x64 check at `src/Parchwell.LoadGen/Run/Abrupt/B10AbruptCgroup.cs` line 40. The next line opens the directory with the x64 value of `O_DIRECTORY`. ARM64 has a different value (R3).
- The committed Terraform lock files hold one `h1:` hash per provider, for x64. `terraform init -lockfile=readonly` accepts the ARM64 provider archive through its `zh:` hash, and `validate` then rejects the installed package (R2).
- Two archive tests run fake tools whose first line is `#!/usr/bin/python3`, so Python must exist at that path (R12).
- `scripts/tests/test_azure_cli_session.py` has cancellation tests that race: the test sends SIGTERM as soon as it reads the `command start` marker, and the cleanup record it then expects is missing when the wrapper is slow to start its child. In 2 of 2 full runs of `scripts/tests` beside three other busy containers, one such test failed, a different one each time. The file alone passed 7 of 7 runs, 3 of them without an init process, so I infer machine load, not ARM64 or the container setup (R6, R23).

## 2. Scope

### Pull request 1: `arm64-linux-support`

May change:

- `infra/scripts/lifecycle/install-tools.sh`
- `infra/scripts/tests/test_tools_offline.py` (added tests only)
- `infra/persistent/.terraform.lock.hcl`, `infra/ephemeral/.terraform.lock.hcl`, `infra/cluster/.terraform.lock.hcl` (added `h1:` lines only)
- `src/Parchwell.LoadGen/Run/Abrupt/B10AbruptCgroup.cs` (method `Capture` only)
- `docs/operations/lifecycle.md` (section "Tools and private inputs")
- `docs/engineering/terraform.md` (section "Rules")

### Pull request 2: `mac-checks-command`

May change or create:

- `scripts/mac-checks.sh`, `scripts/mac-checks-container.sh`, `scripts/mac-checks.Dockerfile` (new)
- `infra/scripts/tests/test_mac_checks.py` (new; the hosted `Lifecycle verification` job discovers this directory, so no workflow changes)
- the guard only, in `scripts/verify-dotnet.sh`, `scripts/test-verify-dotnet.sh`, `infra/scripts/lifecycle/check-offline.sh`, `charts/parchwell/tests/check.sh` and `charts/parchwell/tests/check-loadgen-host.sh`, and in the Python files that R19 lists
- `scripts/test-verify-dotnet.sh` also gains one case for the guard
- the `ci` platform message in `infra/scripts/lifecycle/install-tools.sh`
- `docs/engineering/mac-checks.md` (new), `docs/engineering/dotnet-verification.md` (section "Prerequisites and commands"), `docs/engineering/terraform.md` (section "Rules", the macOS sentence), `docs/agents/session-rules.md` (rule 13), `docs/engineering/startup-budgets.md` (the `budget` values that `scripts/startup-bytes.py measure` reports)

### Must not change, in either pull request

`.github/`, `AGENTS.md`, `CLAUDE.md`, `scenarios/`, `results/`, any `.tf` file, any `packages*.lock.json` or project file, `src/Parchwell.Verifier/`, `tests/`, and every existing test assertion.

`AGENTS.md` stays unchanged because it is 14057 bytes and its approved limit is 14085 (`scripts/docs-rules.mjs` `agentsMaxBytes`). `docs/agents/session-rules.md` is the file every role reads in all three tools, so the instruction goes there.

Reserved to Hari: pull request 1 touches `/infra/persistent/` and `/docs/`, and pull request 2 touches `/scripts/` and `/docs/`. The plan is therefore reserved to Hari under docs/agents/factory-control.md "Plan approval" item 2, and Hari merges both pull requests. Changing `infra/persistent/.terraform.lock.hcl` applies nothing: hard safety rule 1 is untouched.

Size (estimate, 2026-12-23, from the file list and the throwaway prototype): pull request 1 about 130 changed lines in 8 files; pull request 2 about 900 changed lines in 32 files, of which the guards are about 100.

## 3. External contracts

### 3.1 ARM64 tool pins (`install-tools.sh`, mode `ci`)

Same versions as the x64 entries. Each SHA-256 was computed from the downloaded file on 2026-12-23. The publisher's checksum file, or for ShellCheck the GitHub release asset digest and for PyYAML the PyPI digest, gives the same value.

| Tool | URL | SHA-256 | Archive member |
|---|---|---|---|
| terraform 1.16.6 | `https://releases.hashicorp.com/terraform/1.16.6/terraform_1.16.6_linux_arm64.zip` | `a750b5a11038f165846b2658c40c88cd7070aa67a61bab431a14ba27928ea9ea` | `terraform` |
| helm 4.3.1 | `https://get.helm.sh/helm-v4.3.1-linux-arm64.tar.gz` | `8cf8f66ecbc252ac8f7f06cca68aba88508ddfde3a6a34feb1678ad1694b4f88` | `linux-arm64/helm` |
| actionlint 1.7.12 | `https://github.com/rhysd/actionlint/releases/download/v1.7.12/actionlint_1.7.12_linux_arm64.tar.gz` | `325e971b6ba9bfa504672e29be93c24981eeb1c07576d730e9f7c8805afff0c6` | `actionlint` |
| shellcheck 0.11.0 | `https://github.com/koalaman/shellcheck/releases/download/v0.11.0/shellcheck-v0.11.0.linux.aarch64.tar.xz` | `12b331c1d2db6b9eb13cfca64306b1b157a86eb69db83023e261eaa7e7c14588` | `shellcheck-v0.11.0/shellcheck` |
| kubeconform 0.8.0 | `https://github.com/yannh/kubeconform/releases/download/v0.8.0/kubeconform-linux-arm64.tar.gz` | `1f53fc8e81258197a35e8603054162a5af1de8c5af13746c71ab680d9534ed87` | `kubeconform` |
| tflint 0.65.0 | `https://github.com/terraform-linters/tflint/releases/download/v0.65.0/tflint_linux_arm64.zip` | `843017c47a98be1de4d88fa038daa293770fe25cd01656c4f08b2e30d1d3b3a0` | `tflint` |
| PyYAML 6.0.3 | `https://files.pythonhosted.org/packages/ed/23/7a778b6bd0b9a8039df8b1b1d80e2e2ad78aa04171592c8a5c43a56a6af4/pyyaml-6.0.3-cp312-cp312-manylinux2014_aarch64.manylinux_2_17_aarch64.manylinux_2_28_aarch64.whl` | `9149cad251584d5fb4981be1ecde53a1ca46c891a79788c0df828d2f166bda28` | (wheel) |

Platform messages, after `install-tools: `:

- mode `live`, not Linux x86_64: `live mode supports Linux x86_64 only; supply pinned Mac prerequisites locally`
- mode `ci`, not Linux x86_64 or aarch64: `ci mode supports Linux x86_64 and aarch64 only`; pull request 2 appends `; on a Mac run ./scripts/mac-checks.sh`

### 3.2 ARM64 provider hashes (all three lock files)

One added line per provider. The values were the same in all three roots when `terraform providers lock -platform=linux_arm64` (Terraform 1.16.6) produced them on 2026-12-23. That command also rewrites `constraints` lines; those rewrites are not committed.

| Provider | Added hash |
|---|---|
| azure/azapi 2.13.0 | `h1:naC78CzNHWv8ORfa3UzhN0SMV8IVDxeCd+LXQA/Zjqg=` |
| azure/modtm 0.3.5 | `h1:HH0+Rs9bzVFBbTjl4h/tdrvZLN2d0O42GB+7pChGVg4=` |
| hashicorp/azurerm 4.81.0 | `h1:uA4c+rHQWo793Bi8xMC+YlC6kVN06oC+bd0WNKn18cE=` |
| hashicorp/random 3.9.1 | `h1:nozfr4CZq73d4HjubKJundX/8A+Mj282oS/hyNfjUPU=` |
| hashicorp/time 0.13.1 | `h1:P9h9GNlrWPECzIvIFjHOhF+HVzpxk0eCcdy1G0fWSHw=` |

### 3.3 Image pins (`scripts/mac-checks.Dockerfile`)

| Input | Pin |
|---|---|
| Base image | `mcr.microsoft.com/dotnet/sdk@sha256:747cbade5bfd918a175ac32f8f1d931edec2c7d0d5397a3de72eaef1ac1f66d2` (tag 10.0.402, the SDK of `global.json`) |
| CPython 3.12.3 | `https://github.com/astral-sh/python-build-standalone/releases/download/20240415/cpython-3.12.3%2B20240415-aarch64-unknown-linux-gnu-install_only.tar.gz`, SHA-256 `ec8126de97945e629cca9aedc80a29c4ae2992c9d69f2655e27ae73906ba187d` |
| jq 1.7.1 | `https://github.com/jqlang/jq/releases/download/jq-1.7.1/jq-linux-arm64`, SHA-256 `4dd2d8a0661df0b22f1bb9a1f9830f06b6f3b8f7d91211a1ef5d7c4f06a8b4a5` |
| TFLint azurerm plugin 0.32.0 | `https://github.com/terraform-linters/tflint-ruleset-azurerm/releases/download/v0.32.0/tflint-ruleset-azurerm_linux_arm64.zip`, SHA-256 `70510c58a2d550c548645c42a5ff8acc93940a7dd9ce18a5de207c326f5f3cd3` |
| The section 3.1 tools | installed by `install-tools.sh <directory> ci`, not listed again |

Python 3.12.3 and jq 1.7.1 are the versions the GitHub `ubuntu-24.04` runner readme lists for image 20261129.29.1. Hosted CI floats with that image. Git is the base image's 2.43.0, while the runner lists 2.56.1. That is the exception in section 1, and the documentation names it.

### 3.4 Command line

```
./scripts/mac-checks.sh [--group dotnet|python|chart|terraform]... [--project <test project>]... [--python <test file>]...
```

- No option: all four groups, in the order `dotnet`, `python`, `chart`, `terraform`.
- `--group`: only the named groups. Repeatable.
- `--project`: runs only `./scripts/verify-dotnet.sh --tier fast --project <name>...`. Repeatable.
- `--python`: runs only that file, as `python3 -m unittest discover -s <its directory> -p <its name>`. Repeatable. The path is relative to the repository root, exists, matches `test_*.py`, and is directly in `scripts/tests`, `infra/scripts/tests`, `infra/scripts/phase/tests` or `.claude/hooks/tests`.
- `--project` and `--python` may be combined with each other, not with `--group`.
- `--help` prints the usage and exits 0 on any platform.

Exit status: 0 every selected check passed; 1 at least one check failed; 2 usage error, unsupported host or missing prerequisite; 3 the image build, the source copy or the container start failed.

### 3.5 Checks in each group

| Group | Commands inside the container, from the repository root |
|---|---|
| `dotnet` | `./scripts/test-verify-dotnet.sh`; `./scripts/verify-dotnet.sh --tier fast` |
| `python` | `unittest discover` with `-p 'test_*.py'` for `scripts/tests`, `infra/scripts/tests` (which loads the phase suite through `test_phase_bridge.py`) and `.claude/hooks/tests`; `python3 scripts/run-mutation-tests.py --start-dir tests/Parchwell.Verifier.Tests/Mutation --pattern 'test_c5_*.py'` |
| `chart` | `command.py 600 -- bash infra/scripts/lifecycle/check-offline.sh`; `command.py 900 -- bash charts/parchwell/tests/check-loadgen-host.sh` |
| `terraform` | `terraform fmt -check -recursive infra tests/terraform`; `check-offline.sh --terraform-test-paths`; then for `persistent`, `ephemeral` and `cluster`: `init`, `validate`, `tflint --init`, `tflint` and `test`, each with the arguments and the 600 s limit of the `Terraform verification` job |

The time limits are the hosted ones (`.github/workflows/dotnet-verification.yml`, jobs `lifecycle-verification` and `terraform-verification`). Both `fmt` and `--terraform-test-paths` run under `command.py 600`. In the `python` group, `infra/scripts/tests` runs under `command.py 600` as in hosted CI. The other three `python` checks, the `dotnet` checks and a `--python` run get no limit: hosted CI sets no per-command limit on those commands, except 60 s on `test_azure_cli_session.py` alone, which is not applied here because that file is sensitive to load (R23).

### 3.6 Messages

Every line the command prints itself starts `mac-checks: `. Prerequisite and usage messages go to standard error.

| Condition | Text after the prefix |
|---|---|
| Host is Linux | `this command is for a Mac; on Linux run the checks directly (docs/engineering/mac-checks.md)` |
| Host is a Mac without ARM64, or another system | `unsupported host <uname -s> <uname -m>; an ARM Mac is required` |
| `git`, `docker` or `python3` not on `PATH` | `missing prerequisite: <name> is not on PATH` |
| Not in a git work tree | `missing prerequisite: run from a clone or worktree of this repository` |
| `docker info` fails | `missing prerequisite: Docker is not running` |
| `docker version --format '{{.Server.Os}}/{{.Server.Arch}}'` does not print `linux/arm64` | `missing prerequisite: Docker server is <os>/<arch>; linux/arm64 is required` |
| A check passes | `<check>: passed (<n> s)` |
| A check fails | `<check>: failed (exit <status>, <n> s)` |
| A check reports skipped tests | `<check>: failed (skipped tests: <n>)` |
| A `python` check fails | the R23 line |
| Always, once a container started | `not run: <name> (<reason>)`, one line per R16 entry |
| Last line, always once a container started | `partial run on linux/arm64 at <sha>; hosted CI remains the merge gate`, with ` with uncommitted changes` after the SHA when there are any |

macOS guards, standard error:

- shell, exit 2: `<repository path>: not supported on macOS; run ./scripts/mac-checks.sh --group <group>`
- Python, exit 1: `<repository path>: not supported on macOS; run ./scripts/mac-checks.sh --python <repository path>`

### 3.7 Rule text (docs/agents/session-rules.md rule 13)

Append to the end of rule 13, after one space:

```
On a Mac, run the repository's checks with `./scripts/mac-checks.sh` ([Checks on a Mac](../engineering/mac-checks.md)) and cite the result as a partial run, never as the gate; on Linux, run them directly.
```

## 4. Requirements

### Pull request 1

- **R1.** WHEN `install-tools.sh <dir> ci` runs on Linux aarch64, THEN it installs the section 3.1 tools and wheel, checking each SHA-256 before extraction and each reported version with the pattern the x64 entry uses. WHEN it runs on Linux x86_64, in either mode, THEN its URLs, digests, order and output are as on the base. WHEN mode `live` runs on aarch64, THEN it stops with the section 3.1 message before any download.
- **R2.** WHEN any root runs `init -backend=false -input=false -lockfile=readonly`, `validate` and `test` on linux/arm64, THEN each exits 0, because its lock file holds the section 3.2 hash. No existing hash, version or constraint line changes.
- **R3.** WHEN `B10AbruptCgroup.Capture` runs on Linux ARM64, THEN it opens the directory with `0x4000 | 0x80000`; on x64 it uses `0x10000 | 0x80000` as today; on any other system or architecture it fails with `b10_abrupt_cgroup_unavailable` as today. The comment cites both kernel headers.
- **R4.** WHEN a provider or tool version changes later, THEN `docs/engineering/terraform.md` "Rules" and `docs/operations/lifecycle.md` "Tools and private inputs" say that both Linux architectures' hashes change in the same pull request, and the R1 and R2 tests fail if one is missing.

### Pull request 2

- **R5.** WHEN the command runs with no option on an ARM Mac with the prerequisites, THEN it runs every check in section 3.5 in one container, one check at a time.
- **R6.** WHEN one check fails, THEN the remaining checks still run, each failure is reported under section 3.6, and the exit status is 1. For `terraform`, a failed `init` skips the rest of that root and names each skipped step as `not run: <step> (terraform init failed)`.
- **R7.** WHEN the host is Linux, THEN the command stops with exit 2 and starts nothing.
- **R8.** WHEN a prerequisite of section 3.6 is missing, THEN the command stops with exit 2 and that message before it builds an image, copies source or starts a container. Prerequisites are checked in the table's order.
- **R9.** WHEN the command builds or runs, THEN it passes `--platform linux/arm64` to both `docker build` and `docker run` (or `docker create`), whatever `DOCKER_DEFAULT_PLATFORM` holds.
- **R10.** WHEN the command copies the source, THEN the container gets its own git clone: `HEAD` with its history, `refs/remotes/origin/main` when the host has it, and the worktree's uncommitted state (changed, deleted and untracked files that git does not ignore, with file modes and symlinks kept, and without macOS metadata files). The host worktree and its git directory are never mounted into the container.
- **R11.** WHEN the command ends for any reason, THEN `git status --porcelain` in the host worktree gives what it gave before it started, unless something else changed the worktree meanwhile. The command creates and drops no stash entry. It does not compare the stash list, because all worktrees of a clone share it.
- **R12.** WHEN the image is built, THEN each download in section 3.3 is checked against its SHA-256 before use; `/usr/bin/python3` and `python3` on `PATH` are the pinned CPython or its virtual environment; checks run as a user other than root; and the build context holds only `scripts/mac-checks.Dockerfile`, `infra/scripts/lifecycle/install-tools.sh` and `infra/scripts/lifecycle/command.py`. The image tag is `parchwell-mac-checks:` and the first 12 hex digits of the SHA-256 over those three files, so a changed input gives a new image.
- **R13.** WHEN a container starts, THEN its name is `parchwell-mac-checks-` and 12 random hex digits; it runs with an init process (`--init`); it gets no bind mount, volume, Docker socket, `--privileged`, `--env`, `--env-file` or host network; and the command removes that container, and no other, when it ends, on interrupt and termination too.
- **R14.** WHEN a `unittest` or mutation check exits 0 but reports a skipped test, THEN the command counts it as failed under section 3.6. The .NET script already rejects skipped tests.
- **R15.** WHEN checks have run, THEN their logs and the `verify-dotnet.sh` results directory are copied to a new directory under the host's temporary directory, and its path is printed. A failed copy is reported and does not change the exit status.
- **R16.** WHEN a container started, THEN the command names each check it did not run, with the reason, and ends with the partial-run line. The fixed list:

  | Name | Reason |
  |---|---|
  | `.NET tests with trait Tier=Docker` | `the container has no Docker daemon` |
  | `.NET tests with trait Tier=Slow` | `left out of the fast tier` |
  | `.NET tests with trait Tier=CGroupV2` | `left out of the fast tier` |
  | `B10 offline image test` | `only b10-offline-image.yml builds its image` |
  | `Kafka mapping coverage` | `hosted CI only` |
  | `Worker image smoke` | `builds linux-x64 images; hosted CI only` |
  | `Docs-skip, build-file, verifier-test, test-matrix, mutation-input, Azure-trigger, startup-budget and Codex gates` | `hosted CI only` |
  | `C5 runtime qualification check` | `hosted CI only` |
  | `Documentation checks` | `need Node and npm; run npm run test:docs and npm run check:docs directly` |

  Each group that the options leave out adds `not run: group <group> (not selected)`. With `--project` or `--python`, all four groups count as left out and the line reads `not run: rest of group <group> (not selected)` for `dotnet` or `python` when part of it ran.
- **R23.** WHEN a `python` check fails, THEN the command also prints `rerun one failing file alone with ./scripts/mac-checks.sh --python <file>; timing tests can fail on a loaded Mac (docs/engineering/mac-checks.md)`. It never retries a check itself, so a failure is never hidden. The documentation names `scripts/tests/test_azure_cli_session.py` as the known case, with the evidence of section 1.
- **R17.** WHEN the image build, the source copy or the container start fails, THEN the exit status is 3 and the message names which one. No check result is printed.
- **R18.** WHEN `scripts/verify-dotnet.sh` (any run except `--help` or a rejected argument), `scripts/test-verify-dotnet.sh`, `infra/scripts/lifecycle/check-offline.sh` without `--terraform-test-paths`, `charts/parchwell/tests/check.sh` or `charts/parchwell/tests/check-loadgen-host.sh` runs where `uname -s` prints `Darwin`, THEN it stops with the section 3.6 shell message before it runs any check. The groups named are `dotnet`, `dotnet`, `chart`, `chart` and `chart`. In `scripts/verify-dotnet.sh` the guard comes after argument parsing and before the `--project` names are checked, because that check uses `shopt -s globstar`, which the macOS Bash 3.2 rejects with exit 1.
- **R19.** WHEN one of the files below is loaded where `sys.platform` is `darwin`, THEN it stops with the section 3.6 Python message before it imports anything but `sys`, so none of its tests run. These are the files that failed on macOS in the planning run, one run per file, with the default temporary directory:

  - `infra/scripts/phase/tests/test_archive_boundaries.py`
  - `infra/scripts/phase/tests/test_archive_config.py`
  - `infra/scripts/phase/tests/test_archive_consumer.py`
  - `infra/scripts/phase/tests/test_archive_inventory_integration.py`
  - `infra/scripts/phase/tests/test_archive_projection_schema.py`
  - `infra/scripts/phase/tests/test_archive_transfer.py`
  - `infra/scripts/phase/tests/test_archive_v2_candidate_projection.py`
  - `infra/scripts/phase/tests/test_probe_v2_access.py`
  - `infra/scripts/phase/tests/test_rehearsal.py`
  - `infra/scripts/tests/test_archive_smoke.py`
  - `infra/scripts/tests/test_command.py`
  - `infra/scripts/tests/test_lifecycle.py`
  - `infra/scripts/tests/test_tools_offline.py`
  - `scripts/tests/test_azure_cli_session.py`
  - `scripts/tests/test_azure_trigger_gate.py`
  - `scripts/tests/test_check_verifier_tests.py`
  - `scripts/tests/test_mutation_gate_inputs.py`

  That is 17 of the 67 files in the three directories, not counting `test_phase_bridge.py`, which only loads the phase suite.

- **R20.** `docs/engineering/mac-checks.md` documents the command, its options, exit statuses, the R16 list, the version difference in section 3.3, how to remove old images, and that the result is a partial run. `docs/agents/session-rules.md` gets the section 3.7 text, `docs/engineering/dotnet-verification.md` "Prerequisites and commands" links the new page for a Mac, `docs/engineering/terraform.md` "Rules" says that on macOS `terraform validate` and `terraform test` stop with a lock file checksum error and that the supported command is `./scripts/mac-checks.sh --group terraform`, and `docs/engineering/startup-budgets.md` holds the values `measure` then reports.
- **R21.** WHEN any guarded script or test file runs on Linux, THEN its behaviour, output and exit status are as on the base.
- **R22.** In both pull requests, no existing assertion, expected value, skip condition or test input changes.

## 5. Invariants and safety rules

- No workflow file changes, so no trigger, permission or required check changes (hard safety rules 8 and 9).
- No Azure sign-in, `terraform apply`, `plan` or backend is used: `init` runs with `-backend=false` (hard safety rules 1 to 3).
- The container gets no host environment variable, home directory or credential (R13). An untracked file that git does not ignore is copied into the container, never into the image. The documentation says so.
- A pass of the command is never cited as the gate (docs/agents/pull-requests.md "Verification gates" is unchanged).
- Standing fixture rule (plan-pr "Plan rules" 2): when an existing test's fixture is rejected by a new check, the implementer does exactly one of: (a) changes the fixture so it passes the new checks, keeping every assertion and the boundary the test exercises; (b) where invalid input is the test's purpose, keeps the input and changes the expected values to exactly what the plan's checks produce. The rule never permits removing a case, loosening an assertion or changing a check. The PR implementation notes list each change with the check that forces it. The cold review and Codex review check each listed change. R22 is narrower, so the expected number of uses is zero, and any use is a stop under section 13.

## 6. Test map

Pull request 1, in `infra/scripts/tests/test_tools_offline.py` unless named:

| Test | Requirement | Input and expected value |
|---|---|---|
| `test_arm64_ci_tools_match_x64_versions` | R1, R4 | The ARM64 table has exactly `terraform helm actionlint shellcheck kubeconform tflint`; each version and version pattern equals the x64 entry's; every URL contains `arm64` or `aarch64`; every digest is 64 lowercase hex digits and differs from the x64 one |
| `test_arm64_live_mode_fails_without_download` | R1 | system `Linux`, machine `aarch64`, mode `live`: `ValueError` with the section 3.1 live message |
| `test_arm64_ci_mode_is_accepted` | R1 | system `Linux`, machine `aarch64`, Python 3.12, mode `ci`: no error; machine `riscv64`: `ValueError` with the section 3.1 ci message |
| existing `test_unsupported_platform_fails_without_download` | R1, R22 | unchanged; its pattern `Linux x86_64 only` matches the live message |
| `test_every_provider_lock_has_both_linux_hashes` | R2, R4 | each of the three lock files: 5 providers, each with exactly 2 distinct `h1:` hashes; and the section 3.2 value is present for each |
| existing `B10AbruptCgroupTests` and `B10AbruptLocalCgroupCaptureTests` | R3, R22 | unchanged; the 9 cases that fail on ARM64 at the base pass there |

Pull request 2, in `infra/scripts/tests/test_mac_checks.py` unless named. The tests put stub `uname` and `docker` commands first on `PATH` and record their arguments, so they need no Docker and run in hosted CI. The stub `docker` answers as Docker Desktop on an ARM Mac did on 2026-12-23: `docker info` exits 0 and `docker info --format '{{.OSType}}/{{.Architecture}}'` prints `linux/aarch64`, while `docker version --format '{{.Server.Os}}/{{.Server.Arch}}'` prints `linux/arm64`. A case that needs another answer says so.

| Test | Requirement | Input and expected value |
|---|---|---|
| `test_linux_host_is_refused` | R7 | `Linux aarch64`: exit 2, the message, no `docker` call |
| `test_unsupported_mac_is_refused` | R8 | `Darwin x86_64`: exit 2, `unsupported host Darwin x86_64; an ARM Mac is required` |
| `test_each_missing_prerequisite_stops_before_build` | R8 | one case per prerequisite row of section 3.6, including a `docker version` that prints `linux/amd64`: exit 2, its literal message, and no `build`, `create`, `run`, `cp` or `exec` call |
| `test_usage_errors` | section 3.4 | unknown option, unknown group, `--group` with `--project`, `--python` for a missing file, for `../x/test_a.py`, and for a file in another directory: exit 2, no `docker` call |
| `test_help_works_everywhere` | section 3.4 | `--help` on `Linux`: exit 0 |
| `test_platform_is_always_arm64` | R9 | `DOCKER_DEFAULT_PLATFORM=linux/amd64` set: the build and the run or create call each hold `--platform linux/arm64` |
| `test_container_gets_no_host_access` | R13 | no recorded call holds `-v`, `--volume`, `--mount`, `-e`, `--env`, `--env-file`, `--privileged` or `--network host`, in either the `--x y` or `--x=y` form; `--init` is present |
| `test_two_runs_use_distinct_names` | R13 | two runs: two names matching `^parchwell-mac-checks-[0-9a-f]{12}$`, not equal; each run removes only its own |
| `test_interrupt_removes_only_own_container` | R13 | SIGINT and SIGTERM while the stub container runs: one removal, of the recorded name |
| `test_source_copy_from_a_worktree` | R10, R11 | a synthetic repository with a linked worktree holding a changed, a deleted, an untracked, an ignored, an executable and a symlink file: the copied tree has the change, lacks the deleted and ignored files, holds the others with mode and link kept; `HEAD` and `origin/main` match; host `git status --porcelain` is the same before and after, and so is the synthetic repository's `git stash list`, which holds one entry |
| `test_groups_run_the_documented_checks` | R5, section 3.5 | stub checks: no option gives the section 3.5 commands of all four groups, in order, none overlapping, in one container; each `--group` gives only its own; `--project Parchwell.Kafka.Tests` and `--python scripts/tests/test_doc_section.py` give exactly the section 3.4 commands |
| `test_failures_do_not_stop_later_checks` | R6, R23 | stub checks that exit 0, 7, 0: three result lines, the second `failed (exit 7, ...)`, exit 1; a failing `python` check adds the R23 line once and is run once; a failing `init` for one root names its four later steps as not run and the next root still runs |
| `test_skipped_tests_fail_the_check` | R14 | check output ending `OK (skipped=1)` with exit 0: `failed (skipped tests: 1)`, exit 1; `OK`: passed |
| `test_not_run_list_and_partial_line` | R16 | no option: exactly the 9 fixed names; `--group python`: those 9 and three `not selected` lines; clean tree: last line without, and changed tree: last line with, ` with uncommitted changes` |
| `test_infrastructure_failure_exit_status` | R17 | stub build, copy and start each fail in turn: exit 3, the failing one named, no result line |
| `test_log_copy_failure_keeps_status` | R15 | the copy out fails: exit status as without the failure, and one message |
| `test_dockerfile_pins` | R12 | the `FROM` line equals section 3.3; each section 3.3 URL is followed by its digest and a check before use; no other `http` URL is present; the context list is exactly the three files; changing one byte of any of them changes the tag |
| `test_shell_guards` | R18, R21 | each of the five scripts with a stub `uname` printing `Darwin`: exit 2 and its literal message; `check-offline.sh --terraform-test-paths` with it: exit 0; `verify-dotnet.sh --help` with it: exit 0 |
| `test_python_guards` | R19 | each listed file run with `sys.platform` set to `darwin` before loading: exit 1, its literal message, and no other output; the list in the test equals the set of files in the four directories that hold the guard text |
| new case in `scripts/test-verify-dotnet.sh` | R18 | stub `uname` printing `Darwin`, once with `--tier fast` and once with `--project No.Such.Project`: exit 2, the section 3.6 message, no `Unknown --project` text, and the stub `dotnet` is never called |
| acceptance commands A8 and A10 | R20 | the documented command and message; startup budgets equal the measured values; the documentation check |

## 7. Deployment assumptions

None waits for Hari. The behaviour that the stub tests cannot show, which is a real ARM64 container on a Mac, is shown by acceptance commands A4 to A9, run by the implementer on an ARM Mac before the pull request opens. The planning runs in section 1 already exercised the image contents, `--init`, the non-root user, the providers and each check group.

Residual limits, stated in the documentation rather than assumed away: the first run needs network access to the pinned hosts, NuGet, the Terraform registry and the Kubernetes schema host; a timing test can fail on a loaded Mac (R23); and a check can reach its hosted time limit on a loaded Mac, which is then reported as that check's failure with exit status 124.

## 8. Acceptance commands

Pull request 1. Run A1 to A3 on native ARM64 Linux, which on a Mac is a throwaway container from the section 3.3 base image. Hosted CI shows the x64 side.

| # | Command | Evidence |
|---|---|---|
| A1 | `bash infra/scripts/lifecycle/install-tools.sh <dir> ci`, then `python3 -m unittest discover -s infra/scripts/tests -p 'test_tools_offline.py'` | exit 0; six versions and `PyYAML 6.0.3` printed |
| A2 | the five Terraform steps of section 3.5 for each root | 15 steps exit 0; `git diff --exit-code` exits 0 |
| A3 | `./scripts/verify-dotnet.sh --tier fast --project Parchwell.LoadGen.Tests --project Parchwell.ArchitectureTests` | exit 0, `Partial verification passed` |

Pull request 2, on an ARM Mac, from a linked git worktree with default `TMPDIR`:

| # | Command | Evidence |
|---|---|---|
| A4 | `./scripts/mac-checks.sh` on the pull request head | exit 0; every section 3.5 check passed; the 9 not-run lines; the partial line; `git status --porcelain` empty before and after |
| A5 | two concurrent runs of `./scripts/mac-checks.sh --group terraform` from two worktrees | both exit 0; two container names; none left in `docker ps -a` |
| A6 | A4 with Docker stopped, only when no other session is using Docker; otherwise with `DOCKER_HOST` set to a socket path that does not exist | exit 2, `Docker is not running`, within 30 s |
| A7 | `./scripts/mac-checks.sh --project Parchwell.Kafka.Tests --python scripts/tests/test_azure_cli_session.py` | exit 0; both checks reported |
| A8 | each R18 script, `/bin/bash scripts/verify-dotnet.sh --project Parchwell.Kafka.Tests`, and one R19 file from each directory, directly on macOS | the literal message |
| A9 | each file of the three Python directories that R19 does not list, one run per file, directly on macOS | same result as on the base commit |
| A10 | `python3 -I scripts/startup-bytes.py check --rev HEAD`; `npm run check:docs` | exit 0; each warning fixed or explained |

A4 is run once when the change is complete and once more only if a review fix changes a file in section 2's first or third bullet for pull request 2. If only `test_azure_cli_session.py` fails, rerun that file alone once with `--python`: a pass is recorded with both results, and a second failure stops the work under section 13. Any other failing check stops the work under section 13.

## 9. Plan-check questions

- **(a) Effort that scales with an unknown number.** A9 covers the unlisted files of three directories, a number known now (section 4 R19 gives the count). Everything else is fixed by this plan. No step loops on findings; A4's repeat rule is in section 8.
- **(b) Stricter or broader than the authority.** Stricter: R14 fails a check on any skipped test, because "No test is dropped silently". Broader: R3 changes production code outside the abrupt-exit image's x64 platform. The alternative was to name 9 tests as not run on every Mac run; the fix is one value, x64 behaviour is unchanged, and it lets those tests run. Broader: `--project` and `--python` serve the Outcome's "focused checks" and give the guard messages a direct command. Narrower: an Intel Mac is refused, because the Outcome names an ARM Mac. Narrower: AC6 gives no message of ours for the `terraform` program run directly, and AC5 has one exception, the Git version. Section 1 states both for approval.
- **(c) Dependence on things not on `main` or in the pull request.** Pull request 2 depends on pull request 1, which merges first. The container checks depend on registries and release hosts, each pinned by digest or lock file; the planning runs downloaded each one.
- **(d) Routes.** On `main` at the base commit:

  | Route | Evidence that it accepts the change |
  |---|---|
  | `.NET verification`, `Lifecycle verification` | `.github/workflows/dotnet-verification.yml`: the lifecycle job discovers `infra/scripts/tests` with `test_*.py`, so the new tests run without a workflow change; its shell check covers `scripts/*.sh` and `infra/scripts` (`infra/scripts/lifecycle/check-offline.sh`, the two `shellcheck` loops), so the new scripts must pass ShellCheck |
  | `Terraform verification` (feeds no required check) | same workflow: `init -lockfile=readonly`; added hashes leave the x64 hash in place |
  | Verifier-test gate | `scripts/check-verifier-tests.py` judges the verifier test paths; none changes |
  | Build-file gate | `scripts/build-file-gate.py` judges project, solution and package lock files; none changes |
  | Mutation input gate | `scripts/mutation-gate-inputs.py` constants `CONFIG`, `QUALIFICATION`, `EXCLUDED`, `PROJECT`, `TEST_ROOT`; none changes |
  | Startup budgets | `scripts/startup-bytes.py check` compares `docs/engineering/startup-budgets.md` with measured bytes; R20 updates both together |
  | Architecture tests | `tests/Parchwell.ArchitectureTests/B10AbruptFailureSiteTests.cs` requires `B10AbruptCgroup.cs` to keep caller information at its failure sites; R3 keeps the same helper, and the planning run passed that project with the change |
  | `docs-advisory` (not required) | `scripts/docs-rules.mjs` checks links and punctuation in the changed documents; A10 runs it |
  | Codex review gate, required reviewers | not affected by content; Hari approves both pull requests |

- **(e) Inputs of each check the plan defines.**

  | Check | Inputs and their source |
  |---|---|
  | Tool, image and provider digests | committed constants in sections 3.1 to 3.3, independent of the downloaded data |
  | ARM64 against x64 table test | the x64 table on `main`, and literal names in the test |
  | Two-hash lock test | the literal counts 5 and 2 and the section 3.2 values in the test |
  | Host and Docker prerequisites | `uname`, the exit status of `docker info`, and the server platform from `docker version`, compared with literals |
  | Skipped-test check | the runner's summary line, compared with zero. The runner writes it, not the tests; `test_skipped_tests_fail_the_check` covers it |
  | macOS guards | `uname -s` or `sys.platform`, compared with a literal |

- **(f) Moved rule text.** `none`: the plan deletes no rule text. It appends one sentence to `docs/agents/session-rules.md`.

## 10. Sources

- Linux v6.11 `O_DIRECTORY` on ARM64, `040000` octal (0x4000): https://raw.githubusercontent.com/torvalds/linux/v6.11/arch/arm64/include/uapi/asm/fcntl.h
- Linux v6.11 generic `O_DIRECTORY` `00200000` (0x10000) and `O_CLOEXEC` `02000000` (0x80000), each under `#ifndef`: https://raw.githubusercontent.com/torvalds/linux/v6.11/include/uapi/asm-generic/fcntl.h
- `--init` runs "an init inside the container that forwards signals and reaps processes", and `--platform`: https://docs.docker.com/reference/cli/docker/container/run/
- Pinning a base image by digest guarantees the same image, and opts out of automatic security fixes: https://docs.docker.com/build/building/best-practices/
- `install_only` archives of python-build-standalone: https://gregoryszorc.com/docs/python-build-standalone/main/running.html
- Runner tool versions: https://github.com/actions/runner-images/blob/main/images/ubuntu/Ubuntu2404-Readme.md
- Claude cloud sessions run Ubuntu 24.04 on x86_64: https://code.claude.com/docs/en/cloud-environments.md
- Documentation was read on 2026-12-23 with WebFetch, `curl` and `gh`. The plan relies on no Kafka, librdkafka or Event Hubs behaviour.

## 11. Reading list

```reading-list
base 70b0b7c33bbba75d9e17ca36563ba0ef66bf0271
change infra/scripts/lifecycle/install-tools.sh
change infra/scripts/tests/test_tools_offline.py
change infra/persistent/.terraform.lock.hcl
change infra/ephemeral/.terraform.lock.hcl
change infra/cluster/.terraform.lock.hcl
change src/Parchwell.LoadGen/Run/Abrupt/B10AbruptCgroup.cs
change docs/operations/lifecycle.md
change docs/engineering/terraform.md
change scripts/verify-dotnet.sh
change scripts/test-verify-dotnet.sh
change infra/scripts/lifecycle/check-offline.sh
change charts/parchwell/tests/check.sh
change charts/parchwell/tests/check-loadgen-host.sh
change docs/engineering/dotnet-verification.md
change docs/agents/session-rules.md
change docs/engineering/startup-budgets.md
change infra/scripts/phase/tests/test_archive_boundaries.py
change infra/scripts/phase/tests/test_archive_config.py
change infra/scripts/phase/tests/test_archive_consumer.py
change infra/scripts/phase/tests/test_archive_inventory_integration.py
change infra/scripts/phase/tests/test_archive_projection_schema.py
change infra/scripts/phase/tests/test_archive_transfer.py
change infra/scripts/phase/tests/test_archive_v2_candidate_projection.py
change infra/scripts/phase/tests/test_probe_v2_access.py
change infra/scripts/phase/tests/test_rehearsal.py
change infra/scripts/tests/test_archive_smoke.py
change infra/scripts/tests/test_command.py
change infra/scripts/tests/test_lifecycle.py
change scripts/tests/test_azure_cli_session.py
change scripts/tests/test_azure_trigger_gate.py
change scripts/tests/test_check_verifier_tests.py
change scripts/tests/test_mutation_gate_inputs.py
change scripts/mac-checks.sh
change scripts/mac-checks-container.sh
change scripts/mac-checks.Dockerfile
change infra/scripts/tests/test_mac_checks.py
change docs/engineering/mac-checks.md
section AGENTS.md heading Hard safety rules
section docs/agents/factory.md heading Item lifecycle
section docs/operations/lifecycle.md heading Tools and private inputs
section docs/engineering/terraform.md heading Rules
section docs/engineering/dotnet-verification.md heading Prerequisites and commands
section docs/engineering/dotnet-verification.md heading Tiers, partial runs and failure reporting
section docs/agents/session-rules.md heading Rules
section docs/agents/pull-requests.md heading Verification gates
section docs/agents/factory-control.md heading Plan approval
section docs/engineering/startup-budgets.md lines 1-30
section src/Parchwell.LoadGen/Run/Abrupt/B10AbruptCgroup.cs lines 34-60
section infra/scripts/lifecycle/install-tools.sh lines 20-50
section infra/scripts/lifecycle/install-tools.sh lines 94-139
section infra/scripts/lifecycle/check-offline.sh lines 1-20
section infra/scripts/lifecycle/check-offline.sh lines 140-185
section infra/scripts/tests/test_tools_offline.py symbol ToolsOfflineTests.test_unsupported_platform_fails_without_download
section infra/scripts/tests/test_phase_bridge.py lines 1-9
section infra/persistent/.terraform.lock.hcl lines 1-25
section infra/ephemeral/.terraform.lock.hcl lines 1-25
section infra/cluster/.terraform.lock.hcl lines 1-25
section scripts/verify-dotnet.sh lines 28-100
section scripts/test-verify-dotnet.sh lines 1-20
section charts/parchwell/tests/check.sh lines 1-10
section charts/parchwell/tests/check-loadgen-host.sh lines 1-10
section scripts/docs-rules.mjs lines 5-8
section scripts/mutation-gate-inputs.py lines 113-120
section scripts/run-mutation-tests.py lines 48-60
section tests/Parchwell.ArchitectureTests/B10AbruptFailureSiteTests.cs lines 1-31
section .github/workflows/dotnet-verification.yml lines 352-426
section .github/workflows/dotnet-verification.yml lines 446-513
section scripts/check-verifier-tests.py lines 1-40
section scripts/build-file-gate.py lines 1-40
section scripts/startup-bytes.py lines 1-40
section global.json lines 1-10
section charts/parchwell/tests/test_loadgen_host.py lines 1-20
section infra/scripts/lifecycle/command.py lines 45-80
section tests/Parchwell.LoadGen.Tests/Abrupt/B10AbruptCgroupTests.cs lines 49-85
section tests/Parchwell.LoadGen.Tests/Abrupt/B10AbruptLocalCgroupCaptureTests.cs lines 1-130
section .github/workflows/b10-offline-image.yml lines 1-20
section .github/workflows/docs-advisory.yml lines 1-23
```

## 12. Open questions for Hari

None

## 13. Stop rule

The implementer stops and hands off under AGENTS.md GOVERNANCE "Handoffs" when it needs to change a contract in section 3, a requirement in section 4 or the scope in section 2, when a check in A4 fails other than as section 8 allows, or when any existing assertion would have to change.
