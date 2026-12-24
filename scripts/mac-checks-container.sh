#!/usr/bin/env bash
# Runs inside the mac-checks container (scripts/mac-checks.sh). Builds the container's own clone:
# HEAD and its history from the bundle, then the host's uncommitted changes on top.
# Usage: mac-checks-container.sh <input directory> <new repository directory> <HEAD sha>
set -euo pipefail

input=$1
repository=$2
sha=$3

refs=(HEAD)
if grep -q ' refs/remotes/origin/main$' "$input/heads"; then
    refs+=(+refs/remotes/origin/main:refs/remotes/origin/main)
fi
git init --quiet "$repository"
git -C "$repository" fetch --quiet --no-tags "$input/source.bundle" "${refs[@]}"
git -C "$repository" checkout --quiet --detach "$sha"
# Remove every changed path first, so a file that became a directory (or the reverse) unpacks cleanly.
(
    cd "$repository"
    while IFS= read -r -d '' path; do
        rm -rf -- "$path"
        parent=${path%/*}
        if [[ "$parent" != "$path" ]]; then rmdir -p -- "$parent" 2>/dev/null || true; fi
    done <"$input/paths"
)
tar -xpf "$input/overlay.tar" -C "$repository"
