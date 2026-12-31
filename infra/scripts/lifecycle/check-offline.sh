#!/bin/bash
set -euo pipefail
trap 'printf "%s:%s: exit %s\n" "${0##*/}" "$LINENO" "$?" >&2' ERR
umask 077
if [[ "$(uname -s)" == Darwin && " $* " != *" --terraform-test-paths "* ]]; then
    echo "infra/scripts/lifecycle/check-offline.sh: not supported on macOS; run ./scripts/mac-checks.sh --group chart" >&2
    exit 2
fi
script_directory=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
repository=$(cd "$script_directory/../../.." && pwd)
if [ "${1:-}" != --bounded ]; then
  python3 "$script_directory/command.py" 600 -- bash "$0" --bounded "$@"
  exit 0
fi
shift
cd "$repository"
python=python3
if [ "${1:-}" != --terraform-test-paths ]; then
  : "${PARCHWELL_TOOLS_DIRECTORY:?set the pinned tools installation directory}"
  python="$PARCHWELL_TOOLS_DIRECTORY/venv/bin/python"
  export PATH="$PARCHWELL_TOOLS_DIRECTORY:$PATH"
fi
"$python" - "$repository" "$@" <<'PY'
from pathlib import Path
import sys


def terraform_test_paths(repository):
    for name in ('persistent', 'ephemeral', 'cluster'):
        root = repository / 'infra' / name
        if name == 'cluster' and not root.exists():
            print('C1 future dependency: infra/cluster is absent; cluster checks have not passed')
            continue
        tests = root / 'tests'
        canonical = repository / 'tests/terraform' / name
        if not tests.is_dir() or tests.resolve() != canonical.resolve() or not any(tests.glob('*.tftest.hcl')):
            raise ValueError(f'{name}: root-local tests must resolve to {canonical} and contain *.tftest.hcl; C1 owns cluster prerequisites')


def load_yaml(text):
    import yaml

    class UniqueLoader(yaml.BaseLoader):
        def construct_mapping(self, node, deep=False):
            mapping = {}
            for key_node, value_node in node.value:
                key = self.construct_object(key_node, deep=deep)
                if key in mapping:
                    raise ValueError(f'duplicate YAML mapping key: {key}')
                mapping[key] = self.construct_object(value_node, deep=deep)
            return mapping

    return yaml.load(text, Loader=UniqueLoader)


def check_queue(document, filename):
    expected = {'group': 'parchwell-ephemeral', 'queue': 'max', 'cancel-in-progress': 'false'}
    required = filename in ('cluster-smoke.yml', 'sweeper.yml', 'b10-abrupt-trial.yml', 'archive-smoke.yml', 'c18-stop-smoke.yml', 'c06-static-smoke.yml', 'c14-fencing-smoke.yml', 'k02-cpu-smoke.yml', 'k03-memory-smoke.yml', 'k03-producer-smoke.yml', 'k03-heap-cluster-trial.yml', 'scenario.yml', 'scenario-smoke.yml')
    allowed = required or filename == 'scenario.yml' and isinstance(document.get('concurrency'), dict) and 'queue' in document['concurrency']
    if allowed and document.get('concurrency') != expected:
        raise ValueError(f'{filename}: concurrency must be exactly {expected}')

    def visit(value, path=()):
        if isinstance(value, dict):
            for key, child in value.items():
                if key == 'queue' and not (allowed and path == ('concurrency',) and child == 'max'):
                    raise ValueError(f'{filename}: queue outside checked top-level concurrency')
                visit(child, path + (key,))
        elif isinstance(value, list):
            for child in value:
                visit(child, path + ('[]',))
    visit(document)
    return allowed


def check_scenario_dispatch_gate(document, filename):
    jobs = document.get('jobs', {})
    if not isinstance(jobs, dict):
        return

    def env_name_of(job):
        environment = job.get('environment')
        return environment.get('name') if isinstance(environment, dict) else environment

    if not any(isinstance(job, dict) and env_name_of(job) == 'parchwell-scenarios' for job in jobs.values()):
        return

    on = document.get('on')
    if not isinstance(on, dict) or list(on) != ['workflow_dispatch'] or not isinstance(on.get('workflow_dispatch'), dict):
        raise ValueError(f'{filename}: workflow_dispatch must declare required string input issue_number')
    inputs = on['workflow_dispatch'].get('inputs')
    issue_input = inputs.get('issue_number') if isinstance(inputs, dict) else None
    if (not isinstance(issue_input, dict)
            or issue_input.get('type') != 'string'
            or issue_input.get('required') != 'true'
            or not isinstance(issue_input.get('description'), str)
            or 'issue' not in issue_input['description'].lower()):
        raise ValueError(f'{filename}: workflow_dispatch input issue_number must be a required string describing the authorizing issue')

    run_name = document.get('run-name')
    if filename == 'scenario.yml':
        if run_name != 'Scenario ${{ inputs.scenario }} (${{ inputs.run_kind }}) issue #${{ inputs.issue_number }}':
            raise ValueError(f'{filename}: run-name must match the scenario dispatch title format')
    elif not isinstance(run_name, str) or 'issue #${{ inputs.issue_number }}' not in run_name:
        raise ValueError(f'{filename}: run-name must include issue #${{{{ inputs.issue_number }}}}')

    if document.get('permissions') != {'contents': 'read'}:
        raise ValueError(f'{filename}: top-level permissions must be exactly {{contents: read}}')

    authorize = jobs.get('authorize')
    if not isinstance(authorize, dict):
        raise ValueError(f'{filename}: missing pre-environment authorize job')
    if authorize.get('name') != 'Authorize dispatch':
        raise ValueError(f'{filename}: authorize job name must be Authorize dispatch')
    if authorize.get('runs-on') != 'ubuntu-24.04':
        raise ValueError(f'{filename}: authorize job must run on ubuntu-24.04')
    if authorize.get('timeout-minutes') != '5':
        raise ValueError(f'{filename}: authorize job timeout-minutes must be 5')
    if 'environment' in authorize:
        raise ValueError(f'{filename}: authorize job must not declare an environment')
    if authorize.get('permissions') != {'contents': 'read', 'actions': 'read', 'issues': 'read'}:
        raise ValueError(f'{filename}: authorize job permissions must be exactly contents/actions/issues read')
    if authorize.get('outputs') != {'authorized_attempt': '${{ steps.budget.outputs.authorized_attempt }}'}:
        raise ValueError(f'{filename}: authorize job must export authorized_attempt from steps.budget')

    def contains_secret(value):
        if isinstance(value, str):
            return 'secrets.' in value
        if isinstance(value, dict):
            return any(contains_secret(k) or contains_secret(v) for k, v in value.items())
        if isinstance(value, list):
            return any(contains_secret(item) for item in value)
        return False

    if contains_secret(authorize):
        raise ValueError(f'{filename}: authorize job must not reference secrets')

    steps = authorize.get('steps')
    if not isinstance(steps, list) or len(steps) != 2:
        raise ValueError(f'{filename}: authorize job must have exactly checkout and budget steps')
    checkout, budget = steps
    if (not isinstance(checkout, dict)
            or checkout.get('id') != 'checkout'
            or checkout.get('uses') != 'actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1'
            or checkout.get('with') != {'ref': '${{ github.sha }}', 'persist-credentials': 'false'}):
        raise ValueError(f'{filename}: authorize checkout step must use pinned actions/checkout with github.sha and persist-credentials false')

    expected_env = {
        'GITHUB_TOKEN': '${{ github.token }}',
        'ISSUE_NUMBER': '${{ inputs.issue_number }}',
    }
    expected_run = (
        f'python3 -I scripts/dispatch-budget-gate.py --workflow {filename} '
        '--issue-number "$ISSUE_NUMBER" --github-output "$GITHUB_OUTPUT" --step-summary "$GITHUB_STEP_SUMMARY"'
    )
    if filename == 'scenario.yml':
        expected_env['SCENARIO'] = '${{ inputs.scenario }}'
        expected_env['RUN_KIND'] = '${{ inputs.run_kind }}'
        expected_run = (
            'python3 -I scripts/dispatch-budget-gate.py --workflow scenario.yml '
            '--issue-number "$ISSUE_NUMBER" --scenario "$SCENARIO" --run-kind "$RUN_KIND" '
            '--github-output "$GITHUB_OUTPUT" --step-summary "$GITHUB_STEP_SUMMARY"'
        )
    if (not isinstance(budget, dict)
            or budget.get('id') != 'budget'
            or budget.get('shell') != 'bash'
            or budget.get('env') != expected_env
            or str(budget.get('run', '')).strip() != expected_run):
        raise ValueError(f'{filename}: authorize budget step must invoke dispatch-budget-gate.py for {filename} with env inputs')

    for job_id, job in jobs.items():
        if job_id == 'authorize' or not isinstance(job, dict):
            continue
        env_name = env_name_of(job)
        uses_azure_login = any(
            isinstance(step, dict) and str(step.get('uses', '')).startswith('azure/login@')
            for step in (job.get('steps') or [])
        )
        if env_name not in ('parchwell-scenarios', 'parchwell-sweeper') and not uses_azure_login:
            continue
        perms = job.get('permissions')
        if (not isinstance(perms, dict)
                or perms.get('contents') != 'read'
                or perms.get('id-token') != 'write'
                or not set(perms).issubset({'contents', 'id-token', 'actions'})
                or ('actions' in perms and perms['actions'] != 'read')):
            raise ValueError(f'{filename}: job {job_id} must declare job-level OIDC permissions')
        needs = job.get('needs')
        need_list = [needs] if isinstance(needs, str) else list(needs) if isinstance(needs, list) else []
        if 'authorize' not in need_list:
            raise ValueError(f'{filename}: job {job_id} must need authorize')
        condition = job.get('if')
        if not isinstance(condition, str) or 'needs.authorize.outputs.authorized_attempt == github.run_attempt' not in condition:
            raise ValueError(f'{filename}: job {job_id} must guard execution with needs.authorize.outputs.authorized_attempt == github.run_attempt')
        if 'always()' in condition and "needs.authorize.result == 'success'" not in condition:
            raise ValueError(f"{filename}: job {job_id} uses always() without needs.authorize.result == 'success'")


def check_workflows(repository):
    expected_triggers = {
        'b10-abrupt-trial.yml': {'workflow_dispatch': {'inputs': {
            'issue_number': {'description': 'Authorizing GitHub issue number', 'type': 'string', 'required': 'true'},
            'confirm_diagnostic_trial': {'description': 'Confirm the single diagnostic-only B10 restart trial',
                                         'type': 'boolean', 'required': 'true', 'default': 'false'}}}},
        'b10-offline-image.yml': {'workflow_dispatch': ''},
        'cluster-smoke.yml': {'workflow_dispatch': {'inputs': {
            'issue_number': {'description': 'Authorizing GitHub issue number', 'type': 'string', 'required': 'true'}}}},
        'wait-timer-test.yml': {'workflow_dispatch': ''},
        'k03-heap-trial.yml': {'workflow_dispatch': ''},
        'archive-smoke.yml': {'workflow_dispatch': {'inputs': {
            'issue_number': {'description': 'Authorizing GitHub issue number', 'type': 'string', 'required': 'true'}}}},
        'scenario.yml': {'workflow_dispatch': {'inputs': {
            'issue_number': {'description': 'Authorizing GitHub issue number', 'type': 'string', 'required': 'true'},
            'scenario': {'description': 'Scenario or batch identifier from charts/parchwell/scenario-registry.json', 'type': 'string', 'required': 'true', 'default': 'A01'},
            'run_kind': {'description': 'Probe batch run kind', 'type': 'choice', 'required': 'true', 'default': 'smoke', 'options': ['smoke', 'batch']},
            'items': {'description': 'Batch items selector (see charts/parchwell/scenario-registry.json)', 'type': 'string', 'required': 'false', 'default': 'all'},
            'capture_authentication_metadata': {'description': 'Collect bounded authentication metadata (selected authentication controls only)', 'type': 'boolean', 'required': 'false', 'default': 'false'},
            'test_handler_refresh_path': {'description': 'Test our handler refresh path with a 5000 ms advertised expiry cap (selected authentication controls only)', 'type': 'boolean', 'required': 'false', 'default': 'false'},
            'test_native_authentication': {'description': 'Build three native librdkafka OIDC producers beside the custom-handler control (selected authentication controls only)', 'type': 'boolean', 'required': 'false', 'default': 'false'}}}},
        'scenario-rehearsal.yml': {'workflow_dispatch': {'inputs': {
            'scenario': {'description': 'Rehearsal-supported scenario from charts/parchwell/scenario-registry.json (no Azure resource is used)', 'type': 'string', 'required': 'true', 'default': 'C01'}}}},
        'scenario-smoke.yml': {'workflow_dispatch': {'inputs': {
            'issue_number': {'description': 'Authorizing GitHub issue number', 'type': 'string', 'required': 'true'},
            'target': {'description': 'Registered smoke target from charts/parchwell/scenario-registry.json', 'type': 'string', 'required': 'true'},
            'confirm_smoke': {'description': 'Confirm the registered scenario smoke, which applies and destroys the ephemeral environment', 'type': 'boolean', 'required': 'true', 'default': 'false'}}}},
        'sweeper.yml': {'workflow_dispatch': '', 'schedule': [{'cron': '*/15 * * * *'}]},
        'dotnet-verification.yml': {'pull_request': '', 'push': {'branches': ['main']}, 'merge_group': {'types': ['checks_requested']}, 'workflow_dispatch': ''},
        'docs-advisory.yml': {'pull_request': {'types': ['opened', 'synchronize', 'reopened', 'ready_for_review']}},
    }
    for path in sorted((repository / '.github/workflows').glob('*.yml')):
        document = load_yaml(path.read_text())
        check_queue(document, path.name)
        if path.name in expected_triggers and document.get('on') != expected_triggers[path.name]:
            raise ValueError(f'{path.name}: unexpected workflow triggers')
        on = document.get('on', {})
        event_names = [on] if isinstance(on, str) else list(on)
        for job in document.get('jobs', {}).values():
            environment = job.get('environment')
            environment_name = environment.get('name') if isinstance(environment, dict) else environment
            if environment_name == 'parchwell-scenarios' and any(event != 'workflow_dispatch' for event in event_names):
                raise ValueError(f'{path.name}: scenario environment job on a trigger other than workflow_dispatch')
        check_scenario_dispatch_gate(document, path.name)
        if path.name == 'cluster-smoke.yml':
            uploads = [step for job in document['jobs'].values() for step in job.get('steps', []) if str(step.get('uses', '')).startswith('actions/upload-artifact@')]
            if len(uploads) != 1 or uploads[0].get('with', {}).get('path') != '${{ env.PARCHWELL_ARTIFACT_DIRECTORY }}':
                raise ValueError('smoke uploads must select only the public artifact directory')
        if path.name == 'archive-smoke.yml':
            uploads = [step for job in document['jobs'].values() for step in job.get('steps', []) if str(step.get('uses', '')).startswith('actions/upload-artifact@')]
            expected = [f'${{{{ env.PARCHWELL_ARTIFACT_DIRECTORY }}}}/archive/{name}' for name in ('archive-smoke.json', 'archive-manifest.json', 'archive-receipt.json')]
            if len(uploads) != 1 or uploads[0].get('with', {}).get('path', '').splitlines() != expected:
                raise ValueError('archive smoke uploads must select exactly the public archive files')
        triggers = document.get('on', {})
        if 'pull_request' in triggers or 'pull_request_target' in triggers or 'merge_group' in triggers:
            jobs = document.get('jobs', {})
            if document.get('permissions', {}).get('id-token') == 'write':
                raise ValueError(f'{path.name}: PR workflow requests Azure identity')
            for job in jobs.values():
                if job.get('permissions', {}).get('id-token') == 'write' or any(str(step.get('uses', '')).startswith('azure/login@') for step in job.get('steps', [])):
                    raise ValueError(f'{path.name}: PR job requests Azure identity')


def validate_registry(repository):
    import importlib.util

    source = repository / 'infra/scripts/phase/registry.py'
    spec = importlib.util.spec_from_file_location('parchwell_registry_offline', source)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.validate_registry(repository)


def main():
    repository = Path(sys.argv[1])
    terraform_test_paths(repository)
    if sys.argv[2:] == ['--terraform-test-paths']:
        return
    if sys.argv[2:]:
        raise ValueError('usage: check-offline.sh [--terraform-test-paths]')
    import yaml
    if yaml.__version__ != '6.0.3':
        raise ValueError('structural checks require pinned PyYAML 6.0.3')
    validate_registry(repository)
    check_workflows(repository)


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError) as error:
        print(f'check-offline: {error}', file=sys.stderr)
        sys.exit(1)
PY
if [ "${1:-}" = --terraform-test-paths ]; then
  exit 0
fi
for tool in shellcheck actionlint helm kubeconform; do
  if ! command -v "$tool" >/dev/null; then
    printf "check-offline: missing executable: %s\n" "$tool" >&2
    exit 1
  fi
done
run() { python3 "$script_directory/command.py" 600 -- "$@"; }
while IFS= read -r -d '' script; do
  run shellcheck -x "$script"
done < <(find infra/scripts -type f -name '*.sh' -print0)
for script in scripts/*.sh; do
  if [ -f "$script" ]; then
    run shellcheck -x "$script"
  fi
done
run actionlint -ignore '^unexpected key "queue" for "concurrency" section\. expected one of "cancel-in-progress", "group"$' .github/workflows/cluster-smoke.yml .github/workflows/sweeper.yml .github/workflows/b10-abrupt-trial.yml .github/workflows/archive-smoke.yml .github/workflows/c18-stop-smoke.yml .github/workflows/c06-static-smoke.yml .github/workflows/c14-fencing-smoke.yml .github/workflows/k02-cpu-smoke.yml .github/workflows/k03-memory-smoke.yml .github/workflows/k03-producer-smoke.yml .github/workflows/k03-heap-cluster-trial.yml .github/workflows/scenario-smoke.yml
for workflow in .github/workflows/*.yml; do
  case "$workflow" in
    .github/workflows/cluster-smoke.yml|.github/workflows/sweeper.yml|.github/workflows/b10-abrupt-trial.yml|.github/workflows/archive-smoke.yml|.github/workflows/c18-stop-smoke.yml|.github/workflows/c06-static-smoke.yml|.github/workflows/c14-fencing-smoke.yml|.github/workflows/k02-cpu-smoke.yml|.github/workflows/k03-memory-smoke.yml|.github/workflows/k03-producer-smoke.yml|.github/workflows/k03-heap-cluster-trial.yml|.github/workflows/scenario-smoke.yml) continue ;;
  esac
  if [ "$workflow" = .github/workflows/scenario.yml ] && "$python" -c 'import sys,yaml; sys.exit("queue" not in yaml.load(open(sys.argv[1]), Loader=yaml.BaseLoader).get("concurrency", {}))' "$workflow"; then
    run actionlint -ignore '^unexpected key "queue" for "concurrency" section\. expected one of "cancel-in-progress", "group"$' "$workflow"
  else
    run actionlint "$workflow"
  fi
done
rendered=$(mktemp -d)
trap 'rm -rf "$rendered"' EXIT
render() {
  python3 "$script_directory/command.py" 120 --stdout-file "$rendered/chart.yaml" --max-bytes 4194304 -- helm template "$@"
  run bash "$script_directory/kubeconform.sh" "$rendered/chart.yaml"
  if [ "$2" = charts/smoke ]; then
    "$python" - "$rendered/chart.yaml" <<'PYSMOKE'
from pathlib import Path
import sys
import yaml

jobs = list(yaml.safe_load_all(Path(sys.argv[1]).read_text()))
assert len(jobs) == 1, 'smoke must render exactly one Job'
job = jobs[0]
assert job['apiVersion'] == 'batch/v1' and job['kind'] == 'Job'
assert job['metadata']['namespace'] == 'parchwell'
spec = job['spec']
for key, value in {'completions': 1, 'parallelism': 1, 'backoffLimit': 0, 'podReplacementPolicy': 'Failed', 'activeDeadlineSeconds': 120}.items():
    assert spec[key] == value, key
pod = spec['template']['spec']
for key, value in {'restartPolicy': 'Never', 'automountServiceAccountToken': False, 'nodeSelector': {'workload': 'workload'}, 'terminationGracePeriodSeconds': 10}.items():
    assert pod[key] == value, key
assert pod['securityContext'] == {'runAsUser': 65532, 'runAsGroup': 65532, 'runAsNonRoot': True, 'seccompProfile': {'type': 'RuntimeDefault'}}
assert len(pod['containers']) == 1
container = pod['containers'][0]
assert container['name'] == 'smoke' and container['image'] == 'busybox:1.37.0'
assert container['command'] == ['/bin/sh', '-c', "printf '%s\\n' parchwell-cluster-smoke-ok"]
assert container['resources'] == {'requests': {'cpu': '10m', 'memory': '16Mi'}, 'limits': {'cpu': '100m', 'memory': '32Mi'}}
assert container['securityContext'] == {'allowPrivilegeEscalation': False, 'readOnlyRootFilesystem': True, 'capabilities': {'drop': ['ALL']}}
assert not pod.get('volumes') and not pod.get('serviceAccountName') and not container.get('volumeMounts')
PYSMOKE
  fi
}
run bash charts/parchwell/tests/check.sh
render parchwell-smoke charts/smoke --namespace parchwell
render parchwell-smoke charts/smoke --namespace parchwell --set-string jobName=synthetic-alternate-smoke
