#!/bin/bash
# Validates rendered manifests against the schemas committed in kubernetes-schemas/, with no download.
# Options are refused: a caller could otherwise add a remote schema location or skip a kind.
set -euo pipefail
usage() {
  echo 'usage: kubeconform.sh FILE...' >&2
  exit 2
}
[ "$#" -gt 0 ] || usage
for argument in "$@"; do
  case "$argument" in
    -*) usage ;;
  esac
done
schemas=$(cd "$(dirname "${BASH_SOURCE[0]}")/kubernetes-schemas" && pwd)
exec kubeconform -strict -summary -kubernetes-version 1.35.0 -schema-location "$schemas" "$@"
