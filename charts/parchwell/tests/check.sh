#!/bin/bash
set -euo pipefail
if [[ "$(uname -s)" == Darwin ]]; then
    echo "charts/parchwell/tests/check.sh: not supported on macOS; run ./scripts/mac-checks.sh --group chart" >&2
    exit 2
fi
: "${PARCHWELL_TOOLS_DIRECTORY:?set the pinned tools installation directory}"
export PATH="$PARCHWELL_TOOLS_DIRECTORY:$PATH"
python="$PARCHWELL_TOOLS_DIRECTORY/venv/bin/python"
"$python" -c 'import yaml; assert yaml.__version__ == "6.0.3"'
test "$(helm version --template '{{.Version}}')" = v4.3.1
kubeconform -v 2>&1 | grep -Fq 0.8.0
root=$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)
cd "$root"
"$python" charts/parchwell/tests/test_chart.py
"$python" charts/parchwell/tests/test_single_action_chart.py
"$python" charts/parchwell/tests/test_idle_observation_chart.py
"$python" charts/parchwell/tests/test_b10_abrupt_chart.py
"$python" charts/parchwell/tests/test_probe_v2_chart.py
"$python" charts/parchwell/tests/test_producer_subject_chart.py
exec "$python" charts/parchwell/tests/test_consumer_chart.py
