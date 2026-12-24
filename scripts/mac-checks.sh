#!/usr/bin/env bash
# Runs the repository's checks from an ARM Mac in a throwaway linux/arm64 container.
# Contract and options: docs/engineering/mac-checks.md.
#
# The host side (this file) checks prerequisites, builds the image, copies the source into the
# container and runs one check at a time with `docker exec`. The container never sees the Mac's
# files: it builds its own git clone from a bundle and a tar of the uncommitted files.
# This file must run under the stock macOS Bash 3.2, so it uses no mapfile or associative arrays.
set -euo pipefail

repository_root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)

usage() {
    cat <<'USAGE'
Usage: ./scripts/mac-checks.sh [--group dotnet|python|chart|terraform]... [--project <test project>]... [--python <test file>]...

Runs the repository's checks on an ARM Mac in a linux/arm64 container. The result is a partial run.
  (no option)  All four groups: dotnet, python, chart, terraform.
  --group      Only the named group. Repeatable.
  --project    Only the .NET fast tier of the named test project. Repeatable.
  --python     Only the named test_*.py file of scripts/tests, infra/scripts/tests,
               infra/scripts/phase/tests or .claude/hooks/tests. Repeatable.
  --help       Print this text.
--project and --python may be combined with each other, not with --group.
Exit status: 0 passed, 1 a check failed, 2 usage, host or prerequisite, 3 image, copy or container.
See docs/engineering/mac-checks.md.
USAGE
}

say() { printf 'mac-checks: %s\n' "$*"; }
stop() {
    printf 'mac-checks: %s\n' "$1" >&2
    exit "${2:-2}"
}
usage_error() {
    printf 'mac-checks: %s\n' "$1" >&2
    usage >&2
    exit 2
}

# ---------------------------------------------------------------- arguments

group_dotnet=false
group_python=false
group_chart=false
group_terraform=false
groups_given=false
projects=()
python_files=()
while (($# > 0)); do
    case "$1" in
        -h | --help)
            usage
            exit 0
            ;;
        --group)
            (($# >= 2)) || usage_error "--group needs a value"
            case "$2" in
                dotnet) group_dotnet=true ;;
                python) group_python=true ;;
                chart) group_chart=true ;;
                terraform) group_terraform=true ;;
                *) usage_error "unknown group '$2'" ;;
            esac
            groups_given=true
            shift 2
            ;;
        --project)
            (($# >= 2)) || usage_error "--project needs a value"
            projects+=("$2")
            shift 2
            ;;
        --python)
            (($# >= 2)) || usage_error "--python needs a value"
            file=${2#./}
            case "${file%/*}" in
                scripts/tests | infra/scripts/tests | infra/scripts/phase/tests | .claude/hooks/tests) ;;
                *) usage_error "--python '$2' is not directly in a supported test directory" ;;
            esac
            case "${file##*/}" in
                test_*.py) ;;
                *) usage_error "--python '$2' does not match test_*.py" ;;
            esac
            [[ -f "$repository_root/$file" ]] || usage_error "--python '$2' does not exist"
            python_files+=("$file")
            shift 2
            ;;
        *) usage_error "unknown argument '$1'" ;;
    esac
done
focused=false
if ((${#projects[@]} + ${#python_files[@]} > 0)); then
    focused=true
    [[ "$groups_given" == false ]] || usage_error "--group cannot be combined with --project or --python"
elif [[ "$groups_given" == false ]]; then
    group_dotnet=true group_python=true group_chart=true group_terraform=true
fi

# ---------------------------------------------------------------- host and prerequisites

system=$(uname -s)
if [[ "$system" == Linux ]]; then
    stop "this command is for a Mac; on Linux run the checks directly (docs/engineering/mac-checks.md)"
fi
# uname -m prints x86_64 on an ARM Mac when the calling shell is an Intel build, so ask the hardware.
if [[ "$system" != Darwin || "$(sysctl -n hw.optional.arm64 2>/dev/null || true)" != 1 ]]; then
    stop "unsupported host $system $(uname -m); an ARM Mac is required"
fi
for name in git docker python3; do
    command -v "$name" >/dev/null 2>&1 || stop "missing prerequisite: $name is not on PATH"
done
[[ "$(git -C "$repository_root" rev-parse --is-inside-work-tree 2>/dev/null || true)" == true ]] \
    || stop "missing prerequisite: run from a clone or worktree of this repository"
docker info >/dev/null 2>&1 || stop "missing prerequisite: Docker is not running"
server=$(docker version --format '{{.Server.Os}}/{{.Server.Arch}}' 2>/dev/null || true)
[[ "$server" == linux/arm64 ]] || stop "missing prerequisite: Docker server is $server; linux/arm64 is required"

# ---------------------------------------------------------------- state and cleanup

temporary=""
results=""
container=""
owns_container=false
started=false
exec_pid=""
interrupted=false
not_run=()
sha=""
dirty_suffix=""
failed=0

# shellcheck disable=SC2329
print_not_run() {
    local entry
    [[ "$interrupted" == false ]] || say "not run: every selected check without a result line above (interrupted)"
    for entry in ${not_run[@]+"${not_run[@]}"}; do
        say "not run: $entry"
    done
    # Checks no local run includes. Keep in step with docs/engineering/mac-checks.md.
    say "not run: .NET tests with trait Tier=Docker (the container has no Docker daemon)"
    say "not run: .NET tests with trait Tier=Slow (left out of the fast tier)"
    say "not run: .NET tests with trait Tier=CGroupV2 (left out of the fast tier)"
    say "not run: B10 offline image test (only b10-offline-image.yml builds its image)"
    say "not run: Kafka mapping coverage (hosted CI only)"
    say "not run: Worker image smoke (builds linux-x64 images; hosted CI only)"
    say "not run: Docs-skip, build-file, verifier-test, test-matrix, mutation-input, Azure-trigger, startup-budget and Codex gates (hosted CI only)"
    say "not run: C5 runtime qualification check (hosted CI only)"
    say "not run: Documentation checks (need Node and npm; run npm run test:docs and npm run check:docs directly)"
    if [[ "$focused" == true ]]; then
        if ((${#projects[@]} > 0)); then say "not run: rest of group dotnet (not selected)"; else say "not run: group dotnet (not selected)"; fi
        if ((${#python_files[@]} > 0)); then say "not run: rest of group python (not selected)"; else say "not run: group python (not selected)"; fi
        say "not run: group chart (not selected)"
        say "not run: group terraform (not selected)"
    else
        [[ "$group_dotnet" == true ]] || say "not run: group dotnet (not selected)"
        [[ "$group_python" == true ]] || say "not run: group python (not selected)"
        [[ "$group_chart" == true ]] || say "not run: group chart (not selected)"
        [[ "$group_terraform" == true ]] || say "not run: group terraform (not selected)"
    fi
}

# shellcheck disable=SC2329
on_exit() {
    local status=$?
    trap '' INT TERM
    if [[ -n "$exec_pid" ]]; then kill "$exec_pid" 2>/dev/null || true; fi
    if [[ "$started" == true ]]; then
        print_not_run
        [[ -z "$results" ]] || say "logs: $results"
    fi
    if [[ "$owns_container" == true ]]; then
        docker rm -f "$container" >/dev/null 2>&1 || say "could not remove container $container" >&2
    fi
    [[ -z "$temporary" ]] || rm -rf "$temporary"
    if [[ "$started" == true ]]; then
        say "partial run on linux/arm64 at $sha$dirty_suffix; hosted CI remains the merge gate"
    fi
    exit "$status"
}
trap on_exit EXIT
trap 'interrupted=true; exit 130' INT
trap 'interrupted=true; exit 143' TERM

temporary=$(mktemp -d "${TMPDIR:-/tmp}/parchwell-mac-checks-stage.XXXXXXXX")

# ---------------------------------------------------------------- image

# The build context holds exactly these three files; the tag changes when any of them changes.
context_files=(scripts/mac-checks.Dockerfile infra/scripts/lifecycle/install-tools.sh infra/scripts/lifecycle/command.py)
context="$temporary/context"
for file in "${context_files[@]}"; do
    mkdir -p "$context/${file%/*}"
    cp "$repository_root/$file" "$context/$file"
done
tag="parchwell-mac-checks:$(cd "$context" && python3 -c 'import hashlib, sys
digest = hashlib.sha256()
for name in sys.argv[1:]:
    digest.update(open(name, "rb").read())
print(digest.hexdigest()[:12])' "${context_files[@]}")"
docker build --platform linux/arm64 -t "$tag" -f "$context/scripts/mac-checks.Dockerfile" "$context" \
    || stop "image build failed" 3

# ---------------------------------------------------------------- source

# The bundle holds HEAD and its history; the tar holds the uncommitted files that git does not ignore.
stage="$temporary/input"
mkdir "$stage"
stage_source() {
    local refs=(HEAD)
    if git -C "$repository_root" rev-parse --verify --quiet refs/remotes/origin/main >/dev/null; then
        refs+=(refs/remotes/origin/main)
    fi
    git -C "$repository_root" bundle create "$stage/source.bundle" "${refs[@]}" >/dev/null 2>&1 || return 1
    git -C "$repository_root" bundle list-heads "$stage/source.bundle" >"$stage/heads" || return 1
    git --no-optional-locks -C "$repository_root" status --porcelain -z --no-renames --untracked-files=all \
        >"$temporary/status" || return 1
    python3 - "$repository_root" "$temporary/status" "$stage" <<'PY' || return 1
import os
from pathlib import Path
import sys
import tarfile

root, status, stage = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
paths = []
for entry in status.read_bytes().split(b'\0'):
    if not entry:
        continue
    path = os.fsdecode(entry[3:])
    name = os.path.basename(path.rstrip('/'))
    if entry[:2] == b'??' and (name == '.DS_Store' or name.startswith('._')):
        continue
    if path.endswith('/'):
        # An untracked nested repository. It is not part of this worktree's files.
        print(f'mac-checks: not copied: {path} (a nested git repository)', file=sys.stderr)
        continue
    paths.append(path)
(stage / 'paths').write_bytes(b''.join(os.fsencode(path) + b'\0' for path in paths))
with tarfile.open(stage / 'overlay.tar', 'w') as archive:
    for path in paths:
        if os.path.lexists(root / path) and not (root / path).is_dir() or (root / path).is_symlink():
            archive.add(root / path, arcname=path, recursive=False)
PY
    cp "$repository_root/scripts/mac-checks-container.sh" "$stage/" || return 1
    # docker cp leaves the files owned by root; the checks run as another user.
    chmod -R a+rX "$stage"
}
stage_source || stop "source copy failed" 3
sha=$(sed -n 's/ HEAD$//p' "$stage/heads")
[[ -z "$(git --no-optional-locks -C "$repository_root" status --porcelain)" ]] || dirty_suffix=" with uncommitted changes"

# ---------------------------------------------------------------- container

container="parchwell-mac-checks-$(python3 -c 'import secrets; print(secrets.token_hex(6))')"
owns_container=true
docker create --platform linux/arm64 --init --name "$container" "$tag" sleep infinity >/dev/null \
    || { owns_container=false; stop "container start failed" 3; }
docker cp "$stage" "$container:/home/check/input" >/dev/null || stop "source copy failed" 3
docker start "$container" >/dev/null || stop "container start failed" 3
started=true
if ! docker exec "$container" bash /home/check/input/mac-checks-container.sh /home/check/input /home/check/repo "$sha"; then
    [[ "$group_dotnet" == false ]] || not_run+=("group dotnet (source copy failed)")
    [[ "$group_python" == false ]] || not_run+=("group python (source copy failed)")
    [[ "$group_chart" == false ]] || not_run+=("group chart (source copy failed)")
    [[ "$group_terraform" == false ]] || not_run+=("group terraform (source copy failed)")
    ((${#projects[@]} == 0)) || not_run+=("selected test projects (source copy failed)")
    ((${#python_files[@]} == 0)) || not_run+=("selected Python files (source copy failed)")
    stop "source copy failed" 3
fi
results=$(mktemp -d "${TMPDIR:-/tmp}/parchwell-mac-checks.XXXXXXXX")

# ---------------------------------------------------------------- checks

check_number=0
last_status=0
last_log=""

# Prints the number of skipped tests in the last unittest summary of $1, or 0. The summary is the
# OK or FAILED line after "Ran N tests", so buffered output printed after it cannot hide a skip.
skipped_tests() {
    python3 - "$1" <<'PY'
import re
import sys

with open(sys.argv[1], errors='replace') as stream:
    log = stream.read()
summaries = re.findall(r'^Ran \d+ tests? in [\d.]+s\n\n(?:OK|FAILED)(?: \((.*)\))?$', log, re.MULTILINE)
found = re.search(r'(?:^|, )skipped=(\d+)', summaries[-1]) if summaries else None
print(found.group(1) if found else '0')
PY
}

# run_check <kind> <name> <command...>: runs one command in the container and prints its result.
# kind is unittest (skipped tests count as failure) or plain.
run_check() {
    local kind=$1 name=$2
    shift 2
    check_number=$((check_number + 1))
    last_log="$results/$(printf '%02d' "$check_number")-$(printf '%s' "$name" | tr -c 'A-Za-z0-9._-' '-').log"
    local start=$SECONDS
    last_status=0
    # In the background with wait, so an interrupt reaches the trap while the check runs.
    docker exec -w /home/check/repo "$container" "$@" >"$last_log" 2>&1 &
    exec_pid=$!
    wait "$exec_pid" || last_status=$?
    exec_pid=""
    local elapsed=$((SECONDS - start)) skipped=0
    if [[ "$kind" == unittest && "$last_status" -eq 0 ]]; then
        skipped=$(skipped_tests "$last_log")
    fi
    if [[ "$last_status" -ne 0 ]]; then
        say "$name: failed (exit $last_status, $elapsed s)"
        failed=1
    elif [[ "$skipped" != 0 ]]; then
        say "$name: failed (skipped tests: $skipped)"
        last_status=1
        failed=1
    else
        say "$name: passed ($elapsed s)"
    fi
    if [[ "$last_status" -ne 0 ]]; then
        tail -n 80 "$last_log" >&2
    fi
}

python_check() {
    run_check unittest "$@"
    if [[ "$last_status" -ne 0 ]]; then
        say "rerun one failing file alone with ./scripts/mac-checks.sh --python <file>; timing tests can fail on a loaded Mac (docs/engineering/mac-checks.md)"
    fi
}

# Copies the verify-dotnet.sh results directory, whose path its last line names, out of the container.
copy_dotnet_results() {
    local directory
    directory=$(sed -n 's/^Verification logs and reports: //p' "$last_log" | tail -n 1)
    [[ -n "$directory" ]] || return 0
    docker cp "$container:$directory" "$results/${directory##*/}" >/dev/null 2>&1 \
        || say "could not copy the .NET results from $directory"
}

command_py=(python3 infra/scripts/lifecycle/command.py)
unit=(python3 -m unittest discover -s)

if [[ "$group_dotnet" == true ]]; then
    run_check plain "dotnet test-verify-dotnet" ./scripts/test-verify-dotnet.sh
    run_check plain "dotnet verify-dotnet fast tier" ./scripts/verify-dotnet.sh --tier fast
    copy_dotnet_results
fi
if ((${#projects[@]} > 0)); then
    project_arguments=()
    for project in "${projects[@]}"; do project_arguments+=(--project "$project"); done
    run_check plain "dotnet verify-dotnet ${projects[*]}" ./scripts/verify-dotnet.sh --tier fast "${project_arguments[@]}"
    copy_dotnet_results
fi
if [[ "$group_python" == true ]]; then
    python_check "python scripts/tests" "${unit[@]}" scripts/tests -p 'test_*.py'
    python_check "python infra/scripts/tests" "${command_py[@]}" 600 -- "${unit[@]}" infra/scripts/tests -p 'test_*.py'
    python_check "python .claude/hooks/tests" "${unit[@]}" .claude/hooks/tests -p 'test_*.py'
    python_check "python mutation suite" python3 scripts/run-mutation-tests.py --start-dir tests/Parchwell.Verifier.Tests/Mutation --pattern 'test_c5_*.py'
fi
for file in ${python_files[@]+"${python_files[@]}"}; do
    python_check "python $file" "${unit[@]}" "${file%/*}" -p "${file##*/}"
done
if [[ "$group_chart" == true ]]; then
    run_check plain "chart check-offline" "${command_py[@]}" 600 -- bash infra/scripts/lifecycle/check-offline.sh
    run_check plain "chart check-loadgen-host" "${command_py[@]}" 900 -- bash charts/parchwell/tests/check-loadgen-host.sh
fi
if [[ "$group_terraform" == true ]]; then
    run_check plain "terraform fmt" "${command_py[@]}" 600 -- terraform fmt -check -recursive infra tests/terraform
    run_check plain "terraform test paths" "${command_py[@]}" 600 -- bash infra/scripts/lifecycle/check-offline.sh --terraform-test-paths
    for root in persistent ephemeral cluster; do
        chdir="--chdir=infra/$root"
        config="--config=/home/check/repo/.tflint.hcl"
        run_check plain "terraform init $root" "${command_py[@]}" 600 -- terraform "-chdir=infra/$root" init -backend=false -input=false -lockfile=readonly
        if [[ "$last_status" -ne 0 ]]; then
            for step in validate "tflint init" tflint test; do
                not_run+=("terraform $step $root (terraform init failed)")
            done
            continue
        fi
        run_check plain "terraform validate $root" "${command_py[@]}" 600 -- terraform "-chdir=infra/$root" validate
        run_check plain "terraform tflint init $root" "${command_py[@]}" 600 -- tflint "$chdir" "$config" --init
        run_check plain "terraform tflint $root" "${command_py[@]}" 600 -- tflint "$chdir" "$config"
        run_check plain "terraform test $root" "${command_py[@]}" 600 -- terraform "-chdir=infra/$root" test -test-directory=tests -no-color
    done
fi
exit "$failed"
