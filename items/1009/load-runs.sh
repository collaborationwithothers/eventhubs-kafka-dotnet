#!/usr/bin/env bash
# Issue 1009, acceptance criterion 4: 20 fast-tier runs of Parchwell.Kafka.Tests in one linux/arm64
# container with 4 CPUs, as four parallel lanes of five. Runs on an ARM Mac, from the repository root.
#
#   bash load-runs.sh <revision> <new output directory>
#
# Needs an image of scripts/mac-checks.sh (docker image ls parchwell-mac-checks). Do not run two at once:
# the CPU load is part of the measurement. Exit 0: 20 complete runs and no failed test. Exit 1 otherwise.
set -euo pipefail
revision=$(git rev-parse --verify "$1^{commit}")
output=$2
mkdir "$output"
output=$(cd "$output" && pwd)
image=$(docker image ls parchwell-mac-checks --format '{{.Repository}}:{{.Tag}}' | head -n 1)
[[ -n "$image" ]] || { echo "no parchwell-mac-checks image; run ./scripts/mac-checks.sh first" >&2; exit 2; }
name="p1009-load-$$"
trap 'docker rm -f "$name" >/dev/null 2>&1 || true; rm -f "$output/source.bundle"; git update-ref -d "refs/p1009/$$"' EXIT

git update-ref "refs/p1009/$$" "$revision"
git bundle create -q "$output/source.bundle" "refs/p1009/$$"
docker run -d --init --platform linux/arm64 --cpus 4 --name "$name" "$image" sleep infinity >/dev/null
docker cp -q "$output/source.bundle" "$name:/tmp/source.bundle"
docker exec -i "$name" bash -s -- "refs/p1009/$$" <<'IN'
set -euo pipefail
git init -q ~/r && cd ~/r && git fetch -q /tmp/source.bundle "$1" && git checkout -q --detach FETCH_HEAD
project=tests/Parchwell.Kafka.Tests/Parchwell.Kafka.Tests.csproj
dotnet build "$project" --configuration Release -p:RestoreLockedMode=true >/tmp/build.log 2>&1 || { tail -n 40 /tmp/build.log; exit 1; }
mkdir /tmp/lanes
lane() {
    for run in 1 2 3 4 5; do
        directory=/tmp/lanes/$1-$run
        mkdir "$directory"
        status=0
        dotnet test --project "$project" --configuration Release --no-build --minimum-expected-tests 1 \
            --results-directory "$directory" -- --filter-not-trait Tier=Docker Tier=Slow Tier=CGroupV2 \
            --report-xunit-xml --report-xunit-xml-filename results.xml >"$directory/test.log" 2>&1 || status=$?
        echo "$status" >"$directory/exit"
    done
}
SECONDS=0
for number in 1 2 3 4; do lane "$number" & done
wait
echo "lanes: $SECONDS s, $(nproc) CPUs"
IN
docker cp -q "$name:/tmp/lanes" "$output/lanes"
echo "revision $revision, image $image"
python3 -I - "$output/lanes" <<'PY'
import collections, pathlib, sys
import xml.etree.ElementTree as ET

runs = sorted(pathlib.Path(sys.argv[1]).iterdir())
failed_runs, sizes, cases = 0, collections.Counter(), collections.Counter()
for run in runs:
    failed_runs += (run / 'exit').read_text().strip() != '0'
    report = run / 'results.xml'
    tests = list(ET.parse(report).iter('test')) if report.is_file() else []
    sizes[len(tests)] += 1
    for test in tests:
        if test.get('result') == 'Fail':
            message = ' '.join((test.findtext('.//message') or '').split())
            cases[test.get('name').rsplit('.', 1)[-1][:150] + ' | ' + message[:160]] += 1
print(f'{len(runs)} runs, {failed_runs} failed, {sum(cases.values())} failed cases, tests per run {dict(sizes)}')
for case, count in cases.most_common():
    print(count, case, sep=' | ')
sys.exit(0 if len(runs) == 20 and not failed_runs and 0 not in sizes else 1)
PY
