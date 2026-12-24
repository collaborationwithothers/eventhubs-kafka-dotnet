# Checks on a Mac

On an ARM Mac, `./scripts/mac-checks.sh` runs the repository's checks in a throwaway linux/arm64 container. The result is always a partial run. Hosted CI remains the merge gate, and on Linux you run the checks directly.

## Prerequisites

- An ARM Mac. An Intel Mac is refused.
- `git`, `python3` and `docker` on `PATH`, and a running Docker server that reports `linux/arm64`.
- A clone or worktree of this repository.
- Network access. The first run downloads the pinned tools. Every run needs NuGet, the Terraform registry, `releases.hashicorp.com` and GitHub for its providers and modules, and the Kubernetes schema host, for the groups that use them.

The command checks the host and the first three before it builds, copies or starts anything.

## Command

```
./scripts/mac-checks.sh [--group dotnet|python|chart|terraform]... [--project <test project>]... [--python <test file>]...
```

- No option runs all four groups, in the order above.
- `--group` runs only the named groups.
- `--project` runs only `./scripts/verify-dotnet.sh --tier fast --project <name>`.
- `--python` runs only one `test_*.py` file that is directly in `scripts/tests`, `infra/scripts/tests`, `infra/scripts/phase/tests` or `.claude/hooks/tests`. The path is relative to the repository root.
- `--project` and `--python` may be combined with each other, not with `--group`.
- `--help` prints the usage.

| Group | What runs |
|---|---|
| `dotnet` | `test-verify-dotnet.sh` and `verify-dotnet.sh --tier fast` |
| `python` | The suites in `scripts/tests`, `infra/scripts/tests` (which loads the phase suite) and `.claude/hooks/tests`, and the mutation suite |
| `chart` | `check-offline.sh` and `check-loadgen-host.sh` |
| `terraform` | `fmt`, the test path check, and for each root `init`, `validate`, TFLint and `test` |

Running all four groups took about 54 minutes in planning (estimate, 2026-12-23: a sum of runs that competed for the same 4 CPUs; [planning runs](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/0559c8a63275ece7316cc05ada7c11d38d30a969/items/1001/plan-mac-checks.md)). Run the groups your change needs.

Exit status: 130 after an interrupt and 143 after termination. Otherwise: 0 every selected check passed; 1 at least one check failed; 2 usage error, unsupported host or missing prerequisite; 3 the image build, the source copy or the container start failed.

A check also fails when it reports a skipped test. The command never retries a check.

## What goes into the container

The container gets its own git clone: `HEAD` with its history, `origin/main` when your clone has it, and your uncommitted changes. An untracked file that git does not ignore is copied into the container. It is never copied into the image. Ignored files and macOS metadata files are not copied.

The container gets no directory of your Mac, no environment variable and no credential. The command removes its own container when it ends, and also on interrupt. Your worktree is not changed.

Logs and the `verify-dotnet.sh` results directory are copied to a new directory under your temporary directory. The command prints its path.

## What a run does not include

Every run names these as not run:

| Not run | Reason |
|---|---|
| .NET tests with trait Tier=Docker | the container has no Docker daemon |
| .NET tests with trait Tier=Slow | left out of the fast tier |
| .NET tests with trait Tier=CGroupV2 | left out of the fast tier |
| B10 offline image test | only `b10-offline-image.yml` builds its image |
| Kafka mapping coverage | hosted CI only |
| Worker image smoke | builds linux-x64 images; hosted CI only |
| Docs-skip, build-file, verifier-test, test-matrix, mutation-input, Azure-trigger, startup-budget and Codex gates | hosted CI only |
| C5 runtime qualification check | hosted CI only |
| Documentation checks | need Node and npm; run `npm run test:docs` and `npm run check:docs` directly |

Groups that the options leave out are named too.

The command does not run `.claude/hooks/tests/require-handoff.test.sh` or `.claude/hooks/tests/start-dockerd.test.sh`. Run them directly; both passed on macOS on 2026-12-23 ([planning runs](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/0559c8a63275ece7316cc05ada7c11d38d30a969/items/1001/plan-mac-checks.md)).

## Versions

The image uses the tool versions of hosted CI, and every download is checked against a SHA-256 in `scripts/mac-checks.Dockerfile` or `infra/scripts/lifecycle/install-tools.sh`. Python is 3.12.3 and jq is 1.7.1. The [GitHub `ubuntu-24.04` runner readme](https://github.com/actions/runner-images/blob/ubuntu24/20261129.29/images/ubuntu/Ubuntu2404-Readme.md) for image 20261129.29.1 lists Python 3.12.3, Git 2.56.1 and jq: 1.7 in its tool list, and Ubuntu package `1.7.1-3ubuntu0.24.04.2` in its package table. Hosted CI follows that image as it changes. Git is the one exception: the container has 2.43.0, from the pinned .NET SDK base image.

The container is linux/arm64 and hosted CI is x86_64.

## Failures that come from the Mac

- `scripts/tests/test_azure_cli_session.py` has cancellation tests that race. In planning on 2026-12-23, one such test failed in each of 2 full runs of `scripts/tests` beside three busy containers, a different test each time, and the file alone passed 7 of 7 runs ([planning runs](https://github.com/collaborationwithothers/eventhubs-kafka-dotnet/blob/0559c8a63275ece7316cc05ada7c11d38d30a969/items/1001/plan-mac-checks.md)). Machine load is the likely cause; that is an inference. Rerun the file alone: `./scripts/mac-checks.sh --python scripts/tests/test_azure_cli_session.py`.
- A check can reach its hosted time limit on a loaded Mac. It is then reported as that check's failure with exit status 124.

## Old images

A change to the Dockerfile or to the installer scripts gives a new image tag. Old images stay until you remove them:

```bash
docker image ls parchwell-mac-checks
```

```bash
docker image rm parchwell-mac-checks:<tag>
```
