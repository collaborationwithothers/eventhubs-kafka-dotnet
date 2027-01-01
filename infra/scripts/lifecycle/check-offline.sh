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
import hashlib
import json
import re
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


PINNED_CHECKOUT = {
    'id': 'checkout',
    'uses': 'actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1',
    'with': {'ref': '${{ github.sha }}', 'persist-credentials': 'false'},
}


DEDICATED = {
    'c14-fencing-smoke.yml': ('C14 fencing smoke', 'confirm_fencing_smoke'),
    'k02-cpu-smoke.yml': ('K02 CPU smoke', 'confirm_cpu_smoke'),
    'k03-memory-smoke.yml': ('K03 memory smoke', 'confirm_memory_smoke'),
    'k03-producer-smoke.yml': ('K03 producer smoke', 'confirm_producer_smoke'),
    'k03-heap-cluster-trial.yml': ('K03 heap-limit cluster trial', 'confirm_heap_cluster_trial'),
}

# Pins of the reviewed downstream job objects. Hash parsed YAML (not formatting)
# so the full graph, expressions, commands, checkout, cleanup and step order are
# covered without duplicating the protected jobs in the checker.
DOWNSTREAM = {
    'scenario.yml': {
        'probe': '25cde7e1ee15439ab13050c432036c62ccc37914c31b6194d9f3baf13538a9a1',
        'full-C0': '7d69d72a5d361a9955bbbdec21bb1093d98303ac171ac2c56c1f44db94070e21',
        'full-C3': '0c51f5a7fbce2da19cb7152c4cbabcba44d4130b125d99d6591254c5f9fad275',
        'batch': '242bf5b07073789b57e0986b78577a497e67463989c5a5f512f898e3d76912fb',
        'batch-stop': '0ff70c334de9974d9497cfc1b9afc1e57b4ae5ff066218b14a00cdd21d7740b9',
        'resolve': 'd589f8f19b0e768b0cfd7f5aa3d2a6967df034d487728336a172a6532e17e9f6',
    },
    'scenario-smoke.yml': {
        'resolve': 'a07d955e849acfd47f6030f088c21fd04752dd82385a65ead9fe0689a24fc793',
        'smoke': 'ca260ca69121f5760f3677221d596db6b362d239b9dca503ca3d8a7dd50359c3',
        'stop': '30f5e18551eed2e62d42879c9f0d276d8552180e7781a30715b24e5a19144f45',
    },
    'c14-fencing-smoke.yml': {
        'smoke': '0fb1b356141ed81a5aefd62be131b8c3c7df548c2cfc086ef2892a99fb4272e4',
        'stop': '09b1f55888f7207036fd9a6ac278bcf72fe1d36765ee3574d35f6ee8b9eb6e76',
    },
    'k02-cpu-smoke.yml': {
        'smoke': '1f8c1c4928937f2ab51d7fc4df0cbeded056549ee7158877f603f2d895ba9612',
        'stop': '1b81f017e457029e950b90967fd53303748c41afc47d2d6175a5c467f79b2c0e',
    },
    'k03-memory-smoke.yml': {
        'smoke': 'ddfa0a9cea3e5316bf470d341ee4d65ae5b9fbf36c1425c7385dcbee1364f474',
        'stop': '21f521ab00debb90b36c24cd80e913f8f86f6bf13cc4927f298028f68bcba8d3',
    },
    'k03-producer-smoke.yml': {
        'smoke': 'cff3d908e77fbc519acdad979f1b087a82c220a45f7f0cefa9653ce98c35f756',
        'stop': '84735081d772a087fd56c3b05028c2bcb7c65833565c8698241b5b45008d0818',
    },
    'k03-heap-cluster-trial.yml': {
        'smoke': 'fc8d485007391c9dce864083c174b27e4872de485a7b054629856fa5182c0c62',
        'stop': '21c7592e80c7f66c7ca3a2abd3b23f7aa4cad1530f246c2304e5fd5ea8e3b57a',
    },
}


def combined_jobs(filename):
    runner = {'runs-on': 'ubuntu-24.04', 'permissions': {'actions': 'read', 'contents': 'read', 'issues': 'read'}}
    checkout = {**PINNED_CHECKOUT, 'name': 'Check out the main head this run started from'}
    source = {'name': 'Verify the dispatch source', 'id': 'source', 'shell': 'bash',
              'run': 'set -euo pipefail\ntest "$GITHUB_REF" = refs/heads/main\ntest "$(git rev-parse HEAD)" = "$GITHUB_SHA"\n'}
    env = {'GITHUB_TOKEN': '${{ github.token }}', 'ISSUE_NUMBER': '${{ inputs.issue_number }}',
           'DISPATCH_INPUTS': '${{ toJSON(inputs) }}'}
    args = '--issue-number "$ISSUE_NUMBER"'
    outputs = ['proof', 'route_sha256', 'authorized_attempt']
    if filename == 'scenario.yml':
        env.update(SCENARIO='${{ inputs.scenario }}', RUN_KIND='${{ inputs.run_kind }}')
        args += ' --scenario "$SCENARIO" --run-kind "$RUN_KIND"'
    elif filename == 'scenario-smoke.yml':
        env.update(TARGET='${{ inputs.target }}')
        args += ' --target "$TARGET"'
        outputs.append('authorized_target')

    def command(stage):
        return (f'python3 -I scripts/dispatch-budget-gate.py --stage {stage} --workflow {filename} {args} '
                '--github-output "$GITHUB_OUTPUT" --step-summary "$GITHUB_STEP_SUMMARY"')

    required = "steps.preflight.outputs.required == 'true'"
    download = "needs.qualify.outputs.required == 'true'"
    qualify = {
        **runner, 'name': 'Qualify dispatch', 'timeout-minutes': '360',
        'outputs': {
            **{key: '${{ steps.preflight.outputs.' + key + ' }}' for key in
               ('checked_attempt', 'required', 'rehearsal_scenario', 'route_sha256', 'grant_sha256')},
            'binding_sha256': '${{ steps.seal.outputs.binding_sha256 }}',
            'artifact_id': '${{ steps.upload.outputs.artifact-id }}',
        },
        'steps': [
            checkout, source,
            {'name': 'Check the dispatch route and available budget', 'id': 'preflight', 'shell': 'bash',
             'env': env, 'run': command('preflight')},
            {'name': 'Install and verify pinned tools', 'if': required, 'id': 'tools', 'shell': 'bash',
             'run': ('set -euo pipefail\n'
                     'bash infra/scripts/lifecycle/install-tools.sh "$RUNNER_TEMP/parchwell-rehearsal-tools" ci\n'
                     "printf '%s\\n' \"$RUNNER_TEMP/parchwell-rehearsal-tools\" >> \"$GITHUB_PATH\"\n")},
            {'name': 'Set up pinned SDK', 'if': required,
             'uses': 'actions/setup-dotnet@a98b56852c35b8e3190ac28c8c2271da59106c68',
             'with': {'global-json-file': 'global.json'}},
            {'name': 'Build the solution', 'if': required, 'id': 'build', 'shell': 'bash',
             'run': 'dotnet build Parchwell.slnx -c Release'},
            {'name': 'Rehearse the scenario', 'if': required, 'id': 'rehearse', 'shell': 'bash',
             'env': {'PARCHWELL_SCENARIO': '${{ steps.preflight.outputs.rehearsal_scenario }}',
                     'PARCHWELL_REHEARSAL_BUILD': 'Release'},
             'run': ('set -euo pipefail\nPARCHWELL_REHEARSAL_ROOT="$RUNNER_TEMP/rehearsal" '
                     '"$RUNNER_TEMP/parchwell-rehearsal-tools/venv/bin/python" infra/scripts/phase/phase.py rehearse\n')},
            {'name': 'Bind the rehearsal report to this dispatch', 'id': 'seal', 'shell': 'bash',
             'if': required + " && steps.rehearse.outcome == 'success'",
             'env': {'ROUTE_SHA256': '${{ steps.preflight.outputs.route_sha256 }}'},
             'run': 'python3 -I infra/scripts/phase/combined.py seal'},
            {'name': 'Upload the rehearsal evidence', 'id': 'upload', 'if': 'always() && ' + required,
             'uses': 'actions/upload-artifact@ea165f8d65b6e75b540449e92b4886f43607fa02',
             'with': {'name': 'qualify-${{ github.run_id }}-${{ github.run_attempt }}',
                      'path': '${{ runner.temp }}/rehearsal/rehearsal-report.json\n${{ runner.temp }}/rehearsal/binding.json\n',
                      'if-no-files-found': 'error'}},
        ],
    }
    directory = '${{ runner.temp }}/qualification'
    authorize = {
        **runner, 'name': 'Authorize dispatch', 'timeout-minutes': '5', 'needs': ['qualify'],
        'if': "success() && needs.qualify.result == 'success' && needs.qualify.outputs.checked_attempt == github.run_attempt",
        'outputs': {key: '${{ steps.budget.outputs.' + key + ' }}' for key in outputs},
        'steps': [
            checkout, source,
            {'name': 'Check the rehearsal evidence before download', 'id': 'evidence', 'if': download, 'shell': 'bash',
             'env': {key.upper(): '${{ needs.qualify.outputs.' + key + ' }}' for key in
                     ('artifact_id', 'binding_sha256', 'route_sha256', 'grant_sha256', 'rehearsal_scenario')},
             'run': ('set -euo pipefail\n'
                     '[[ "$ARTIFACT_ID" =~ ^[1-9][0-9]*$ ]]\n'
                     '[[ "$BINDING_SHA256" =~ ^[0-9a-f]{64}$ ]]\n'
                     '[[ "$ROUTE_SHA256" =~ ^[0-9a-f]{64}$ ]]\n'
                     '[[ "$GRANT_SHA256" =~ ^[0-9a-f]{64}$ ]]\n'
                     'test -n "$REHEARSAL_SCENARIO"\nmkdir "$RUNNER_TEMP/qualification"\n')},
            {'name': "Download this dispatch's rehearsal evidence", 'id': 'download', 'if': download,
             'uses': 'actions/download-artifact@d3f86a106a0bac45b974a628896c90dbdf5c8093',
             'with': {'artifact-ids': '${{ needs.qualify.outputs.artifact_id }}', 'merge-multiple': 'true', 'path': directory}},
            {'name': 'Check dispatch authorization, rehearsal, and run budget', 'id': 'budget', 'shell': 'bash',
             'env': {**env, 'QUALIFICATION': '${{ toJSON(needs.qualify) }}', 'PROOF_DIR': directory},
             'run': command('authorize')},
        ],
    }
    return {'qualify': qualify, 'authorize': authorize}


def check_combined(document, filename):
    if set(document) != {'name', 'run-name', 'on', 'permissions', 'concurrency', 'jobs'}:
        raise ValueError(f'{filename}: unexpected workflow keys')
    if filename == 'scenario.yml':
        name, suffix = 'Scenario', ' ${{ inputs.scenario }} (${{ inputs.run_kind }})'
    elif filename == 'scenario-smoke.yml':
        name, suffix = 'Scenario smoke', ' (${{ inputs.target }})'
    else:
        name, suffix = DEDICATED[filename][0], ''
    if document['name'] != name or document['run-name'] != 'V2 ' + name + suffix + ' issue #${{ inputs.issue_number }}':
        raise ValueError(f'{filename}: unexpected workflow name or V2 run-name')
    if document['permissions'] != {'contents': 'read'}:
        raise ValueError(f'{filename}: top-level permissions must be exactly {{contents: read}}')
    jobs = document['jobs']
    local = combined_jobs(filename)
    expected = [*local, *DOWNSTREAM[filename]]
    if not isinstance(jobs, dict) or list(jobs) != expected:
        raise ValueError(f'{filename}: expected jobs in order {expected}')
    for key, contract in local.items():
        if jobs[key] != contract:
            raise ValueError(f'{filename}: job {key} must match the pinned dispatch contract')
    for key, digest in DOWNSTREAM[filename].items():
        job = jobs[key]
        if filename == 'scenario-smoke.yml' and key == 'smoke':
            # This display label may describe the resolved target. Raw target
            # reads here are still forbidden and checked by check_smoke_binding.
            if not isinstance(job, dict) or not isinstance(job.get('steps'), list) or len(job['steps']) < 3:
                raise ValueError(f'{filename}: job smoke is missing its rehearsal guard')
            guard = job['steps'][2]
            if not isinstance(guard, dict) or not isinstance(guard.get('name'), str):
                raise ValueError(f'{filename}: job smoke requires a named rehearsal guard')
            job = {**job, 'steps': [*job['steps'][:2], {**guard, 'name': ''}, *job['steps'][3:]]}
        data = json.dumps(job, sort_keys=True, separators=(',', ':')).encode()
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(f'{filename}: job {key} differs from its reviewed dispatch contract')
    if filename == 'scenario-smoke.yml':
        check_smoke_binding(jobs, filename)


def check_smoke_binding(jobs, filename):
    attempt = 'needs.authorize.outputs.authorized_attempt == github.run_attempt'
    outputs = (
        'target scenario rehearsal_scenario phase configuration purpose prepare_cmd run_cmd collect_cmd '
        'cleanup_cmd has_cleanup run_id_prefix artifact_subpath artifact_prefix tf_var_k03_producer_topic_enabled '
        'smoke_required_steps smoke_workload_steps stop_required_steps'
    ).split()
    confirm = "${{ inputs.confirm_smoke && 'true' || 'false' }}"
    if jobs['resolve'] != {
        'needs': ['authorize'], 'if': attempt, 'runs-on': 'ubuntu-24.04', 'timeout-minutes': '5',
        'permissions': {'contents': 'read'},
        'outputs': {key: '${{ steps.dispatch.outputs.' + key + ' }}' for key in outputs},
        'env': {'PARCHWELL_SMOKE_TARGET': '${{ needs.authorize.outputs.authorized_target }}',
                'REQUESTED_TARGET': '${{ inputs.target }}', 'PARCHWELL_CONFIRM_SMOKE': confirm},
        'steps': [
            {'name': 'Require the main branch', 'id': 'guard', 'shell': 'bash',
             'run': ('set -euo pipefail\n'
                     'test "$GITHUB_REF" = refs/heads/main\n'
                     'test "$PARCHWELL_CONFIRM_SMOKE" = true\n'
                     'test -n "$PARCHWELL_SMOKE_TARGET"\n'
                     'test "$PARCHWELL_SMOKE_TARGET" = "$REQUESTED_TARGET"\n')},
            {**PINNED_CHECKOUT, 'name': 'Check out the main head this run started from'},
            {'name': 'Resolve smoke target from registry', 'id': 'dispatch', 'shell': 'bash',
             'run': 'python3 -I infra/scripts/phase/phase.py resolve-smoke --github-output "$GITHUB_OUTPUT"'},
        ],
    }:
        raise ValueError(f'{filename}: resolve must compare and resolve the authorized target')
    stop_if = f"always() && needs.authorize.result == 'success' && {attempt} && needs.resolve.result == 'success'"

    # A quoted Actions string can contain closing braces. Keep index access
    # such as github.event['inputs'] visible when skipping string literals.
    expression = re.compile(r"\$\{\{((?:'[^']*'|[^'}]|}(?!}))*?)}}")
    input_token = re.compile(r"\[\s*'inputs'\s*\]|'[^']*'|\binputs\b", re.IGNORECASE)

    def reads_input(value, implicit=False):
        if isinstance(value, dict):
            return any(reads_input(key) or reads_input(child, key == 'if') for key, child in value.items()
                       if (key, child) != ('DISPATCH_INPUTS', '${{ toJSON(inputs) }}'))
        if isinstance(value, list):
            return any(reads_input(child) for child in value)
        if not isinstance(value, str):
            return False
        text = value.replace(confirm, '')
        expressions = [text] if implicit else expression.findall(text)
        return any(not token.startswith("'") for expr in expressions for token in input_token.findall(expr))

    for name, needs, condition, environment in (
        ('smoke', ['authorize', 'resolve'], attempt, 'parchwell-scenarios'),
        ('stop', ['authorize', 'resolve', 'smoke'], stop_if, 'parchwell-sweeper'),
    ):
        job = jobs[name]
        if job.get('needs') != needs or job.get('if') != condition or job.get('environment') != environment:
            raise ValueError(f'{filename}: {name} requires successful authorization and resolution')
        if reads_input(job):
            raise ValueError(f'{filename}: {name} must use resolved outputs for the target')


def check_scenario_dispatch_gate(document, filename):
    jobs = document.get('jobs', {})
    if filename in DOWNSTREAM:
        check_combined(document, filename)
        return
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
    if not isinstance(run_name, str) or 'issue #${{ inputs.issue_number }}' not in run_name:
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
    outputs = {'authorized_attempt': '${{ steps.budget.outputs.authorized_attempt }}'}
    if authorize.get('outputs') != outputs:
        raise ValueError(f"{filename}: authorize job must export {', '.join(outputs)} from steps.budget")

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
            or any(checkout.get(key) != value for key, value in PINNED_CHECKOUT.items())):
        raise ValueError(f'{filename}: authorize checkout step must use pinned actions/checkout with github.sha and persist-credentials false')

    expected_env = {
        'GITHUB_TOKEN': '${{ github.token }}',
        'ISSUE_NUMBER': '${{ inputs.issue_number }}',
    }
    expected_run = (
        f'python3 -I scripts/dispatch-budget-gate.py --workflow {filename} '
        '--issue-number "$ISSUE_NUMBER" --github-output "$GITHUB_OUTPUT" --step-summary "$GITHUB_STEP_SUMMARY"'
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
    for filename, (name, confirmation) in DEDICATED.items():
        expected_triggers[filename] = {'workflow_dispatch': {'inputs': {
            'issue_number': {'description': 'Authorizing GitHub issue number', 'type': 'string', 'required': 'true'},
            confirmation: {'description': f'Confirm the {name}, which applies and destroys the ephemeral environment',
                           'type': 'boolean', 'required': 'true', 'default': 'false'}}}}
    for path in sorted((repository / '.github/workflows').glob('*.yml')):
        document = load_yaml(path.read_text())
        check_queue(document, path.name)
        if path.name in expected_triggers and document.get('on') != expected_triggers[path.name]:
            raise ValueError(f'{path.name}: unexpected workflow triggers')
        if path.name in DOWNSTREAM:
            check_scenario_dispatch_gate(document, path.name)
        on = document.get('on', {})
        event_names = [on] if isinstance(on, str) else list(on)
        for job in document.get('jobs', {}).values():
            environment = job.get('environment')
            environment_name = environment.get('name') if isinstance(environment, dict) else environment
            if environment_name == 'parchwell-scenarios' and any(event != 'workflow_dispatch' for event in event_names):
                raise ValueError(f'{path.name}: scenario environment job on a trigger other than workflow_dispatch')
        if path.name not in DOWNSTREAM:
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
    for filename in DOWNSTREAM:
        if not (repository / '.github/workflows' / filename).is_file():
            raise ValueError(f'{filename}: missing combined dispatch workflow')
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
