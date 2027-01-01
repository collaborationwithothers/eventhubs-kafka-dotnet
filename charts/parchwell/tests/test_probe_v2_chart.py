#!/usr/bin/env python3
"""Probe V2's finite stage, identity and evidence-mount contract."""
from copy import deepcopy
from pathlib import Path
import json
import tempfile

import yaml

from test_chart import CHART, ROOT, FIXTURE, DEFAULTS, run, with_case
from test_single_action_chart import case as legacy_case

LIMITS = json.loads((ROOT / 'docs/operations/probe-v2-runtime-limits.json').read_text())
BATCH_3 = json.loads((ROOT / 'docs/operations/probe-v2-batch-3-limits.json').read_text())
BATCH_3_LIMITS = {**LIMITS, 'capture': {**LIMITS['capture'], **BATCH_3['capture']}}
ACCOUNTS = ('loadgen', 'verifier', 'probe', 'enrichment-consumer')


def stages():
    for item in ('B08', 'E01', 'F06'):
        for number in range(12 if item == 'F06' else 2):
            config = f'C{number}'
            if item == 'B08':
                rows = [('action', 'loadgen'), ('read', 'probe')]
            elif item == 'E01':
                rows = [('seed', 'enrichment-consumer'), ('seedread', 'probe'),
                        ('action', 'probe'), ('read', 'probe')]
            elif number < 6:
                rows = [('action', 'loadgen' if number % 2 == 0 else 'probe'), ('read', 'probe')]
            elif number < 9:
                rows = [('seed', 'loadgen' if number == 6 else 'enrichment-consumer'), ('action', 'probe')]
            else:
                rows = [('action', 'enrichment-consumer')]
            yield from ((item, config, stage, role) for stage, role in rows)
            yield item, config, 'judge', 'verifier'


def case(item, config, stage, role, image_smoke=False, namespace_roles=True):
    values = deepcopy(FIXTURE)
    values.update(scenario_id=item, configuration_id=config)
    runtime = values['runtime']
    for key in ('repeat', 'loadgen_job_name'):
        runtime.pop(key)
    runtime.update(run_id='probe-2-1', phase=config, stage=stage, run_kind='smoke',
                   mode='single-action-v2-judge' if stage == 'judge' else 'single-action-v2',
                   action_role=role, image_smoke=image_smoke,
                   probe_namespace_data_roles=namespace_roles, bounds=deepcopy(DEFAULTS))
    runtime['service_accounts'] = {account: {
        'name': account, 'client_id': f'00000000-0000-0000-0000-{ACCOUNTS.index(account) + 1:012d}',
        'subject': f'system:serviceaccount:parchwell:{account}'} for account in ACCOUNTS}
    runtime['blob']['containers']['single_action'] = 'single-action'
    return values


def positive_cases(image_smoke=False):
    return (case(*row, image_smoke=image_smoke) for row in stages())


NATIVE_MODES = (('nativejwt', 'jwt-bearer'), ('nativeimds', 'azure-imds-workload'), ('nativeimdsnode', 'azure-imds-default'))
NATIVE_PRINCIPAL = '33333333-3333-3333-3333-333333333333'


def native_cases():
    cases = []
    for stage, mode in NATIVE_MODES:
        values = case('F06', 'C6', stage, 'loadgen')
        values['runtime'].update(capture_authentication_metadata=True, native_authentication=mode,
                                 native_principal_id=NATIVE_PRINCIPAL)
        cases.append(values)
    return cases


def job_name(values, config=None, stage=None):
    runtime = values['runtime']
    return '-'.join((runtime['run_id'], values['scenario_id'].lower(),
                     (config or values['configuration_id']).lower(), stage or runtime['stage']))


def dependencies(values):
    item, config, stage = values['scenario_id'], values['configuration_id'], values['runtime']['stage']
    number = int(config[1:])
    cross = [job_name(values, f'C{number - 3}', s) for s in ('seed', 'action')] if item == 'F06' and number >= 9 else []
    if stage == 'judge':
        own = [s for i, c, s, _ in stages() if i == item and c == config and s != 'judge']
        return [job_name(values, stage=s) for s in own] + cross
    if item == 'E01':
        own = {'seed': [], 'seedread': ['seed'], 'action': ['seed', 'seedread'],
               'read': ['seed', 'seedread', 'action']}[stage]
        return [job_name(values, stage=s) for s in own]
    if stage == 'read':
        return [job_name(values, stage='action')]
    if item == 'F06' and number >= 6 and stage == 'action':
        return cross or [job_name(values, stage='seed')]
    return []


def expected_env(values):
    runtime = values['runtime']; judge = runtime['stage'] == 'judge'
    prefix = 'ProbeV2Judge__' if judge else 'ProbeV2__'
    role = runtime['action_role']
    # A D01 action makes one admin call, so it has the reader limits. The D01 limit stage makes many calls.
    producer = runtime['stage'] == 'limit' or values['scenario_id'] != 'D01' and (runtime['stage'] == 'seed' or (
        runtime['stage'] == 'action' and (values['scenario_id'] != 'F06' or int(values['configuration_id'][1:]) < 6)))
    fields = dict(ScenarioId=values['scenario_id'], ConfigurationId=values['configuration_id'],
        RunId=runtime['run_id'], SourceCommit=runtime['source_commit'], JobName=job_name(values),
        NamespaceName=runtime['eventhubs']['namespace_name'], ServiceAccount=role,
        WorkloadIdentityClientId=runtime['service_accounts'][role]['client_id'], ScenarioRoot='/app',
        InputRoot='/run/probe-inputs', Stage=runtime['stage'])
    fields.update({'Limits__' + key: value for key, value in runtime['bounds']['probe_v2']['capture'].items()})
    fields.update({'ScenarioLoadOptions__' + key: value for key, value in LIMITS['parsing'].items()})
    if judge:
        fields.update(RunKind=runtime['run_kind'], BlobServiceUri=runtime['blob']['account_url'], VerifierContainer='verifier',
                      LoadGenImage=runtime['loadgen_image'], VerifierImage=runtime['verifier_image'])
        fields.update({'JudgeLimits__' + key: value for key, value in LIMITS['judge'].items()})
    else:
        if runtime.get('capture_authentication_metadata', False):
            fields['CaptureAuthenticationMetadata'] = 'true'
        if runtime.get('test_handler_refresh_path', False):
            fields['TestHandlerRefreshPath'] = 'true'
        if 'native_authentication' in runtime:
            fields['NativeAuthentication'] = runtime['native_authentication']
            fields['NativePrincipalId'] = runtime['native_principal_id']
        fields['ProcessLifetimeSeconds'] = 1920 if producer else 840
    result = {prefix + key: {'value': str(value)} for key, value in fields.items()}
    result.update({
        'NativeMonitoring__BlobEndpoint': {'value': runtime['blob']['account_url']},
        'NativeMonitoring__BlobContainer': {'value': 'native-monitoring'},
        'NativeMonitoring__RunId': {'value': runtime['run_id']},
        'NativeMonitoring__Phase': {'value': runtime['phase']},
        'NativeMonitoring__ScenarioId': {'value': values['scenario_id']},
        'NativeMonitoring__ConfigurationId': {'value': values['configuration_id']},
        'NativeMonitoring__JobName': {'value': job_name(values)},
        'NativeMonitoring__SourceCommit': {'value': runtime['source_commit']},
        'PARCHWELL_SOURCE_COMMIT': {'value': runtime['source_commit']},
        'PARCHWELL_JOB_NAME': {'value': job_name(values)},
        'Telemetry__ConnectionString': {'value': runtime['application_insights_connection_string']},
        'Telemetry__ServiceName': {'value': 'Parchwell.Verifier' if judge else 'Parchwell.LoadGen'},
        'Telemetry__ScenarioId': {'value': values['scenario_id']},
        'Telemetry__RunId': {'value': runtime['run_id']},
    })
    for key in ('PARCHWELL_POD_NAME', 'Telemetry__ServiceInstanceId', prefix + 'PodName'):
        result[key] = {'valueFrom': {'fieldRef': {'fieldPath': 'metadata.name'}}}
    for key in ('PARCHWELL_POD_UID', 'NativeMonitoring__PodUid', prefix + 'PodUid'):
        result[key] = {'valueFrom': {'fieldRef': {'fieldPath': 'metadata.uid'}}}
    return result


def verify(document, values):
    objects = list(yaml.safe_load_all(document))
    assert len(objects) == 5 and sorted(o['kind'] for o in objects) == ['Job'] + ['ServiceAccount'] * 4
    runtime = values['runtime']; judge = runtime['stage'] == 'judge'; role = runtime['action_role']
    accounts = [o for o in objects if o['kind'] == 'ServiceAccount']
    assert [o['metadata']['name'] for o in accounts] == list(ACCOUNTS)
    for account in accounts:
        name = account['metadata']['name']
        assert account['metadata']['namespace'] == 'parchwell'
        assert account['metadata']['annotations'] == {'azure.workload.identity/client-id': runtime['service_accounts'][name]['client_id']}
        assert account['automountServiceAccountToken'] is False
    job = next(o for o in objects if o['kind'] == 'Job')
    assert job['metadata']['name'] == job_name(values)
    assert job['metadata']['namespace'] == 'parchwell'
    assert job['metadata']['labels'] == {'app.kubernetes.io/name': 'parchwell',
        'app.kubernetes.io/instance': runtime['run_id'], 'parchwell.io/role': role}
    spec = job['spec']; pod = spec['template']['spec']; container = pod['containers'][0]
    assert spec['completions'] == spec['parallelism'] == 1 and spec['backoffLimit'] == 0
    assert spec.get('podReplacementPolicy') == (None if judge else 'Failed')
    env = expected_env(values)
    assert spec['activeDeadlineSeconds'] == (120 if judge else int(env['ProbeV2__ProcessLifetimeSeconds']['value']) + 60)
    assert pod['restartPolicy'] == 'Never' and pod['terminationGracePeriodSeconds'] == 30
    assert pod['serviceAccountName'] == role and pod['automountServiceAccountToken'] is False
    assert pod['nodeSelector'] == {'workload': 'loadgen' if role == 'loadgen' else 'workload'}
    assert pod.get('tolerations', []) == ([{'key': 'workload', 'operator': 'Equal', 'value': 'loadgen', 'effect': 'NoSchedule'}] if role == 'loadgen' else [])
    assert pod['securityContext'] == {'runAsUser': 1654, 'runAsGroup': 1654, 'fsGroup': 1654,
        'runAsNonRoot': True, 'seccompProfile': {'type': 'RuntimeDefault'}}
    assert len(pod['containers']) == 1 and not pod.get('initContainers')
    assert container['name'] == role
    assert container['image'] == runtime['verifier_image' if judge else 'loadgen_image']
    assert container['args'] == ['--image-smoke' if runtime['image_smoke'] else '--single-action-v2-judge' if judge else '--single-action-v2']
    assert 'command' not in container
    assert container['securityContext'] == {'allowPrivilegeEscalation': False, 'readOnlyRootFilesystem': True, 'capabilities': {'drop': ['ALL']}}
    assert container['resources'] == {'requests': {'cpu': '1', 'memory': '2Gi'}, 'limits': {'cpu': '3', 'memory': '12Gi'}}
    actual = {entry['name']: {key: value for key, value in entry.items() if key != 'name'} for entry in container['env']}
    assert len(actual) == len(container['env']) and actual == env, (job_name(values), actual.keys() ^ env.keys())
    volumes = [{'name': 'work', 'emptyDir': {'sizeLimit': '8Gi'}}, {'name': 'tmp', 'emptyDir': {}}]
    mounts = [{'name': 'work', 'mountPath': '/work'}, {'name': 'tmp', 'mountPath': '/tmp'}]
    for index, dependency in enumerate(dependencies(values)):
        name = f'evidence-{index}'
        sources = []
        for part in range(4):
            fields = (['registration.json', 'pod.json'] if part == 0 else []) + [f'capture.json.part{part}']
            sources.append({'configMap': {'name': dependency + '-evidence' + (f'-{part}' if part else ''), 'optional': True,
                'items': [{'key': field, 'path': field} for field in fields]}})
        volumes.append({'name': name, 'projected': {'sources': sources}})
        mounts.append({'name': name, 'mountPath': '/run/probe-inputs/' + dependency, 'readOnly': True})
    if judge and runtime['run_kind'] == 'batch' and values['scenario_id'] == 'F06':
        volumes.append({'name': 'access-check', 'configMap': {'name': runtime['run_id'] + '-v2-access-check', 'optional': True,
            'items': [{'key': 'access-check.json', 'path': 'access-check.json'}]}})
        mounts.append({'name': 'access-check', 'mountPath': '/run/probe-inputs/access', 'readOnly': True})
    if judge:
        volumes.append({'name': 'role-scope', 'configMap': {'name': runtime['run_id'] + '-v2-role-scope', 'optional': True,
            'items': [{'key': 'role-scope.json', 'path': 'role-scope.json'}]}})
        mounts.append({'name': 'role-scope', 'mountPath': '/run/probe-inputs/scope', 'readOnly': True})
    assert pod['volumes'] == volumes and container['volumeMounts'] == mounts


def batch_3_case(item, limits, namespace_roles=False):
    values = case('B08', 'C0', 'action', 'loadgen', namespace_roles=namespace_roles)
    values['scenario_id'] = item
    values['runtime']['bounds']['probe_v2'] = deepcopy(limits)
    return values


def test_batch_3_items_need_their_own_limit(directory):
    def refusal(values):
        fixture = directory / 'batch-3.yaml'; with_case(values, fixture)
        rendered = run(['helm', 'template', 'synthetic', str(CHART), '-f', str(fixture)])
        assert rendered.returncode != 0, rendered.stdout
        return rendered.stderr
    for item in ('A05', 'A06', 'D03'):
        # An admitted value set reaches the template. D03 has no stage there yet; A05 and A06 render.
        if item.startswith('D'):
            assert 'probe-v2 item mismatch' in refusal(batch_3_case(item, BATCH_3_LIMITS))
        else:
            fixture = directory / 'batch-3.yaml'; with_case(batch_3_case(item, BATCH_3_LIMITS), fixture)
            rendered = run(['helm', 'template', 'synthetic', str(CHART), '-f', str(fixture)])
            assert rendered.returncode == 0, rendered.stderr
        for bad in (batch_3_case(item, LIMITS), batch_3_case(item, BATCH_3_LIMITS, namespace_roles=True)):
            error = refusal(bad)
            assert 'values don\'t meet the specifications' in error and 'item mismatch' not in error, error
    wrong = case('B08', 'C0', 'action', 'loadgen')
    wrong['runtime']['bounds']['probe_v2'] = deepcopy(BATCH_3_LIMITS)
    error = refusal(wrong)
    assert 'values don\'t meet the specifications' in error, error


def d01_case(config='C0', stage='action', role='loadgen'):
    values = case('B08', config, stage, role, namespace_roles=False)
    values['scenario_id'] = 'D01'
    values['runtime']['bounds']['probe_v2'] = deepcopy(BATCH_3_LIMITS)
    return values


def test_d01_action_renders_with_reader_limits(directory):
    fixture = directory / 'd01.yaml'
    for config, role in (('C0', 'loadgen'), ('C1', 'loadgen'), ('C2', 'loadgen'), ('C3', 'probe'), ('C4', 'probe'), ('C5', 'probe')):
        values = d01_case(config, role=role); with_case(values, fixture)
        rendered = run(['helm', 'template', 'synthetic', str(CHART), '-f', str(fixture)])
        assert rendered.returncode == 0, (config, rendered.stderr)
        verify(rendered.stdout, values)
        job = next(o for o in yaml.safe_load_all(rendered.stdout) if o['kind'] == 'Job')
        env = {e['name']: e.get('value') for e in job['spec']['template']['spec']['containers'][0]['env']}
        assert job['spec']['activeDeadlineSeconds'] == 900 and env['ProbeV2__ProcessLifetimeSeconds'] == '840'
        assert not any(v['name'].startswith('evidence-') for v in job['spec']['template']['spec']['volumes'])
        output = directory / 'd01.rendered.yaml'; output.write_text(rendered.stdout)
        checked = run(['bash', 'infra/scripts/lifecycle/kubeconform.sh', str(output)])
        assert checked.returncode == 0, checked.stdout + checked.stderr
    wrong_limit = d01_case(); wrong_limit['runtime']['bounds']['probe_v2'] = deepcopy(LIMITS)
    namespace_roles = d01_case(); namespace_roles['runtime']['probe_namespace_data_roles'] = True
    for bad, expected in ((d01_case('C6', role='probe'), 'configuration mismatch'), (d01_case('C3'), 'mismatch'),
                          (d01_case('C3', stage='read', role='probe'), 'mismatch'), (d01_case(stage='read', role='probe'), 'mismatch'),
                          (d01_case(stage='judge', role='verifier'), 'mismatch'), (d01_case(role='probe'), 'mismatch'),
                          (wrong_limit, "values don't meet the specifications"),
                          (namespace_roles, "values don't meet the specifications")):
        with_case(bad, fixture)
        rendered = run(['helm', 'template', 'synthetic', str(CHART), '-f', str(fixture)])
        assert rendered.returncode != 0 and expected in rendered.stderr, (expected, rendered.stderr)


def test_d01_limit_renders_with_producer_limits(directory):
    fixture = directory / 'd01-limit.yaml'
    values = d01_case('C3', stage='limit', role='probe'); with_case(values, fixture)
    rendered = run(['helm', 'template', 'synthetic', str(CHART), '-f', str(fixture)])
    assert rendered.returncode == 0, rendered.stderr
    verify(rendered.stdout, values)
    job = next(o for o in yaml.safe_load_all(rendered.stdout) if o['kind'] == 'Job')
    env = {e['name']: e.get('value') for e in job['spec']['template']['spec']['containers'][0]['env']}
    assert job['spec']['activeDeadlineSeconds'] == 1980 and env['ProbeV2__ProcessLifetimeSeconds'] == '1920'
    assert not any(v['name'].startswith('evidence-') for v in job['spec']['template']['spec']['volumes'])
    output = directory / 'd01-limit.rendered.yaml'; output.write_text(rendered.stdout)
    checked = run(['bash', 'infra/scripts/lifecycle/kubeconform.sh', str(output)])
    assert checked.returncode == 0, checked.stdout + checked.stderr
    other = case('B08', 'C0', 'limit', 'loadgen', namespace_roles=False)
    other['scenario_id'] = 'A05'
    other['runtime']['bounds']['probe_v2'] = deepcopy(BATCH_3_LIMITS)
    for bad in (d01_case('C3', stage='limit'), d01_case('C0', stage='limit', role='probe'), other):
        with_case(bad, fixture)
        rendered = run(['helm', 'template', 'synthetic', str(CHART), '-f', str(fixture)])
        assert rendered.returncode != 0 and 'mismatch' in rendered.stderr, rendered.stderr


# A05 and A06 stay outside positive_cases(), whose count check-loadgen-host.sh pins.
NETWORK_ROWS = (('A05', ('C0', 'C1', 'C2')), ('A06', ('C0', 'C1')))
PUBLIC_ADDRESS = '20.0.0.1'


def network_case(item, config, stage):
    role = {'action': 'loadgen', 'read': 'probe', 'judge': 'verifier'}[stage]
    values = case(item, config, stage, role, namespace_roles=False)
    values['runtime']['bounds']['probe_v2'] = deepcopy(BATCH_3_LIMITS)
    if (item, config, stage) == ('A06', 'C1', 'action'):
        values['runtime']['public_bootstrap_ip'] = PUBLIC_ADDRESS
    return values


def render(directory, values):
    fixture = directory / 'network.yaml'; with_case(values, fixture)
    return run(['helm', 'template', 'synthetic', str(CHART), '-f', str(fixture)])


def pod_spec(directory, values):
    rendered = render(directory, values)
    assert rendered.returncode == 0, rendered.stderr
    jobs = [d for d in yaml.safe_load_all(rendered.stdout) if d and d['kind'] == 'Job']
    assert len(jobs) == 1
    output = directory / 'network.rendered.yaml'; output.write_text(rendered.stdout)
    checked = run(['bash', 'infra/scripts/lifecycle/kubeconform.sh', str(output)])
    assert checked.returncode == 0, checked.stdout + checked.stderr
    return jobs[0]['spec']['template']['spec']


def projected(spec):
    """{dependency job: the keys of its first evidence ConfigMap} of one pod specification."""
    found = {}
    for volume in spec['volumes']:
        if volume['name'].startswith('evidence-'):
            first = volume['projected']['sources'][0]['configMap']
            found[first['name'].removesuffix('-evidence')] = [item['key'] for item in first['items']]
    return found


def test_network_stages(directory):
    """Every stage of A05 and A06 renders with its role, dependencies, host alias and projected connection record."""
    for item, configurations in NETWORK_ROWS:
        for config in configurations:
            for stage in ('action', 'read', 'judge'):
                values = network_case(item, config, stage)
                spec = pod_spec(directory, values)
                assert spec['serviceAccountName'] == values['runtime']['action_role'], (item, config, stage)
                expected = {'action': [], 'read': ['action'], 'judge': ['action', 'read']}[stage]
                keys = projected(spec)
                assert list(keys) == [job_name(values, stage=s) for s in expected], (item, config, stage, keys)
                for name, found in keys.items():
                    connection = ['connection.json'] if name.endswith('-action') else []
                    assert found == ['registration.json', 'pod.json'] + connection + ['capture.json.part0'], (name, found)
                alias = ([{'ip': PUBLIC_ADDRESS, 'hostnames': [f"{values['runtime']['eventhubs']['namespace_name']}.servicebus.windows.net"]}]
                         if (item, config, stage) == ('A06', 'C1', 'action') else None)
                assert spec.get('hostAliases') == alias, (item, config, stage)
    for item, config in (('A05', 'C3'), ('A06', 'C2')):
        rendered = render(directory, network_case(item, config, 'action'))
        assert rendered.returncode != 0 and 'probe-v2 configuration mismatch' in rendered.stderr, rendered.stderr
    other = case('B08', 'C0', 'judge', 'verifier')
    assert all('connection.json' not in found for found in projected(pod_spec(directory, other)).values())


def test_public_bootstrap_ip_is_for_one_stage(directory):
    good = network_case('A06', 'C1', 'action')
    assert pod_spec(directory, good)['hostAliases'][0]['ip'] == PUBLIC_ADDRESS
    missing, invalid = deepcopy(good), deepcopy(good)
    del missing['runtime']['public_bootstrap_ip']
    invalid['runtime']['public_bootstrap_ip'] = '20.0.0.256'
    others = [network_case('A06', 'C0', 'action'), network_case('A06', 'C1', 'read'), network_case('A06', 'C1', 'judge'),
              network_case('A05', 'C1', 'action'), case('B08', 'C0', 'action', 'loadgen'),
              next(v for v in positive_cases() if v['scenario_id'] == 'F06')]
    for values in others:
        values['runtime']['public_bootstrap_ip'] = PUBLIC_ADDRESS
    a01 = deepcopy(FIXTURE)
    a01['runtime']['public_bootstrap_ip'] = PUBLIC_ADDRESS
    for values in (missing, invalid, a01, *others):
        rendered = render(directory, values)
        assert rendered.returncode != 0, (values['scenario_id'], values['configuration_id'], rendered.stdout[:200])


def main():
    schema = json.loads((CHART / 'values.schema.json').read_text())
    accepted = schema['properties']['runtime']['properties']['bounds']['properties']['probe_v2']['enum']
    assert DEFAULTS['probe_v2'] == LIMITS == accepted[0]
    assert accepted[1:] == [BATCH_3_LIMITS]
    cases = list(positive_cases()) + list(positive_cases(True))
    assert len(list(stages())) == 49 and len(cases) == 98
    batch_cases = list(positive_cases())
    for entry in batch_cases:
        entry['runtime']['run_kind'] = 'batch'
    cases.extend(batch_cases)
    cases.append(case('B08', 'C0', 'action', 'loadgen', namespace_roles=False))
    refresh_cases = [case('F06', 'C6', 'seed', 'loadgen'),
                     case('F06', 'C9', 'action', 'enrichment-consumer')]
    for values in refresh_cases:
        values['runtime']['capture_authentication_metadata'] = True
        values['runtime']['test_handler_refresh_path'] = True
    cases.extend(refresh_cases)
    cases.extend(native_cases())
    with tempfile.TemporaryDirectory(prefix='probe-v2-chart-') as name:
        directory = Path(name)
        for index, values in enumerate(cases):
            fixture = directory / f'{index}.yaml'; with_case(values, fixture)
            rendered = run(['helm', 'template', 'synthetic', str(CHART), '-f', str(fixture)])
            assert rendered.returncode == 0, (index, rendered.stderr)
            verify(rendered.stdout, values)
            output = directory / f'{index}.rendered.yaml'; output.write_text(rendered.stdout)
            checked = run(['bash', 'infra/scripts/lifecycle/kubeconform.sh', str(output)])
            assert checked.returncode == 0, checked.stdout + checked.stderr
        negatives = []
        for values in positive_cases():
            bad = deepcopy(values); bad['runtime']['action_role'] = 'probe' if values['runtime']['action_role'] != 'probe' else 'loadgen'; negatives.append(bad)
        legacy = legacy_case('F04', 'C0', 'single-action', 'loadgen', False)
        legacy['runtime']['probe_namespace_data_roles'] = True
        negatives.append(legacy)
        source = case('E01', 'C0', 'action', 'probe')
        refresh_source = deepcopy(refresh_cases[0])
        refresh_invalid = [
            lambda v: v.update(scenario_id='E01'),
            lambda v: v.update(configuration_id='C9'),
            lambda v: v['runtime'].update(stage='action'),
            lambda v: v['runtime'].update(action_role='probe'),
            lambda v: v['runtime'].update(capture_authentication_metadata=False),
            lambda v: v['runtime'].update(run_kind='batch'),
            lambda v: v['runtime'].update(test_handler_refresh_path='true'),
            lambda v: v['runtime'].pop('capture_authentication_metadata'),
        ]
        for mutation in refresh_invalid:
            bad = deepcopy(refresh_source); mutation(bad); negatives.append(bad)
        native_source = native_cases()[0]
        native_invalid = [
            lambda v: (v.update(configuration_id='C9'), v['runtime'].update(phase='C9')),
            lambda v: v.update(scenario_id='E01'),
            lambda v: v['runtime'].update(stage='seed'),
            lambda v: v['runtime'].update(native_authentication='azure-imds-default'),
            lambda v: v['runtime'].update(action_role='probe'),
            lambda v: v['runtime'].update(capture_authentication_metadata=False),
            lambda v: v['runtime'].pop('capture_authentication_metadata'),
            lambda v: v['runtime'].update(test_handler_refresh_path=True),
            lambda v: v['runtime'].update(run_kind='batch'),
            lambda v: v['runtime'].update(native_principal_id='x'),
            lambda v: v['runtime'].pop('native_principal_id'),
            lambda v: v['runtime'].pop('native_authentication'),
        ]
        for mutation in native_invalid:
            bad = deepcopy(native_source); mutation(bad); negatives.append(bad)
        native_on_seed = case('F06', 'C6', 'seed', 'loadgen')
        native_on_seed['runtime'].update(capture_authentication_metadata=True, native_authentication='jwt-bearer',
                                         native_principal_id=NATIVE_PRINCIPAL)
        negatives.append(native_on_seed)
        mutations = [lambda v: v['runtime'].update(stage='unknown'), lambda v: v['runtime'].update(phase='C1'),
            lambda v: v['runtime'].update(probe_namespace_data_roles=False), lambda v: v.update(scenario_id='F04'),
            lambda v: v['runtime'].update(mode='single-action-v2-judge'), lambda v: v['runtime'].update(image_smoke='false')]
        for field in ('repeat', 'loadgen_job_name', 'enrichment_image', 'seed_receipt_configmap', 'dependencies'):
            mutations.append(lambda v, f=field: v['runtime'].update({f: 1}))
        for field in ('stage', 'probe_namespace_data_roles'):
            mutations.append(lambda v, f=field: v['runtime'].pop(f))
        for account in ACCOUNTS:
            mutations.append(lambda v, a=account: v['runtime']['service_accounts'][a].pop('subject'))
            mutations.append(lambda v, a=account: v['runtime']['service_accounts'][a].update(name='wrong-account'))
        for group, fields in LIMITS.items():
            for field in fields:
                mutations.append(lambda v, g=group, f=field: v['runtime']['bounds']['probe_v2'][g].update({f: -1}))
        for mutation in mutations:
            bad = deepcopy(source); mutation(bad); negatives.append(bad)
        for index, values in enumerate(negatives):
            fixture = directory / f'negative-{index}.yaml'; with_case(values, fixture)
            rendered = run(['helm', 'template', 'synthetic', str(CHART), '-f', str(fixture)])
            assert rendered.returncode != 0, (index, rendered.stdout)
        test_batch_3_items_need_their_own_limit(directory)
        test_d01_action_renders_with_reader_limits(directory)
        test_d01_limit_renders_with_producer_limits(directory)
        test_network_stages(directory)
        test_public_bootstrap_ip_is_for_one_stage(directory)
        print(f'probe V2 chart acceptance passed: {len(cases)} positive, {len(negatives)} negative')


if __name__ == '__main__':
    main()
