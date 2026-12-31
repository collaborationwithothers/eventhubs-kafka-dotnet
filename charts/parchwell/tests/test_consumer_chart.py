#!/usr/bin/env python3
"""Consumer member Jobs and consumer verifier modes: shape, environment names and rejected inputs."""
from copy import deepcopy
from pathlib import Path
import json
import re
import shutil
import tempfile

import yaml

from test_chart import (CHART, ROOT, FIXTURE, DEFAULTS, run, with_case, expected_environment, jobname,
                        option_properties, worker_setting_errors)

PAIRS = (('C03', 'C0'), ('C10', 'C1'), ('C01', 'C0'), ('C18', 'C0'), ('C18', 'C1'), ('C06', 'C0'), ('C06', 'C1'), ('C04', 'C0'), ('C04', 'C1'),
         ('C02', 'C0'), ('C02', 'C1'), ('C07', 'C0'), ('C07', 'C1'), ('C14', 'C0'), ('C14', 'C1'))
MEMBERS = ('subject', 'witness')
ENRICHMENT_IMAGE = 'synthetic.azurecr.io/parchwell/enrichment@sha256:' + 'd' * 64
# Runtime values of the C18, C06, C02, C07 and C09 verify Jobs only (plan 5.1; C06: plan c06-run 3C.1; C02: plan c02-run 3A.5; C07: plan c07-run 3A.5; C09: plan c09-run 3B.2): the subject's process end and pod uid, from pod-stop.json.
SUBJECT_END_UTC = '2026-11-28T10:00:02Z'
SUBJECT_POD_UID = '00000000-0000-0000-0000-000000000018'
SUBJECT_VALUES = {'consumer_subject_process_end_utc': SUBJECT_END_UTC, 'consumer_subject_pod_uid': SUBJECT_POD_UID}
SUBJECT_ENV = {'Verifier__ConsumerSubjectProcessEndUtc': ('value', SUBJECT_END_UTC),
               'Verifier__ConsumerSubjectPodUid': ('value', SUBJECT_POD_UID)}
# Runtime values of the C07 verify Job and the C14 C1 verify Job only (plan c07-run 3A.5; plan c14-run 3A.5), from overlap-start.json.
OVERLAP_STARTED_UTC = '2026-12-07T10:01:00Z'
OVERLAP_VALUES = {'consumer_overlap_confirmed': 'true', 'consumer_overlap_started_utc': OVERLAP_STARTED_UTC}
OVERLAP_ENV = {'Verifier__ConsumerOverlapConfirmed': ('value', 'true'),
               'Verifier__ConsumerOverlapStartedUtc': ('value', OVERLAP_STARTED_UTC)}
# Runtime values of the K03 verify Job only (plan k03-run 3C.4), from the members' pods.json: whether each member's container ended OOMKilled.
OOM_VALUES = {'consumer_subject_oom_killed': 'true', 'consumer_witness_oom_killed': 'false'}
OOM_ENV = {'Verifier__ConsumerSubjectOomKilled': ('value', 'true'), 'Verifier__ConsumerWitnessOomKilled': ('value', 'false')}
OPTIONS_FILE = 'src/Parchwell.Enrichment/ConsumerProcessing/ConsumerProcessingOptions.cs'
PROGRAM_FILE = 'src/Parchwell.Enrichment/Program.cs'
# Names the worker reads, in the order of plan section 3.4 rule 5.
WORKER_NAMES = (
    'PARCHWELL_SOURCE_COMMIT', 'PARCHWELL_JOB_NAME', 'PARCHWELL_POD_NAME', 'PARCHWELL_POD_UID', 'PARCHWELL_NODE_NAME',
    'ConsumerProcessing__RunId', 'ConsumerProcessing__ScenarioId', 'ConsumerProcessing__Phase',
    'ConsumerProcessing__RepeatNumber', 'ConsumerProcessing__Role', 'ConsumerProcessing__JobName',
    'ConsumerProcessing__PodName', 'ConsumerProcessing__PodUid', 'ConsumerProcessing__NodeName',
    'ConsumerProcessing__SourceCommit', 'ConsumerProcessing__NamespaceName', 'ConsumerProcessing__BlobEndpoint')
# Verifier modes that the chart still renders unchanged for consumer scenarios.
UNCHANGED_MODES = ('loadgen', 'judge')
SERVICE_ACCOUNTS = ('loadgen', 'verifier', 'enrichment-consumer')
REJECTED_MODES = ('loadgen2', 'loadgen-restart', 'loadgen-successor', 'b10-abrupt-verify', 'b10-sweep-line',
                  'b10-sweep', 'b10-final-sweep', 'single-action', 'single-action-judge', 'single-action-seed',
                  'single-action-v2', 'single-action-v2-judge', 'idle-observation', 'idle-observation-judge')


def run_id_for(item):
    # 29 characters: the longest run ID the schema admits.
    value = f"{item.lower()}-{'1' * 23}-1"
    assert len(value) == 29
    return value


def case(item, configuration, mode, repeat=1):
    values = deepcopy(FIXTURE)
    values.update(scenario_id=item, configuration_id=configuration)
    runtime = values['runtime']
    runtime.update(run_id=run_id_for(item), phase=configuration, mode=mode, repeat=repeat,
                   enrichment_image=ENRICHMENT_IMAGE, bounds=deepcopy(DEFAULTS))
    runtime['loadgen_job_name'] = f"{runtime['run_id']}-{configuration.lower()}-r{repeat}-loadgen"
    runtime['service_accounts']['enrichment-consumer'] = {
        'name': 'enrichment-consumer', 'client_id': 'synthetic-enrichment-consumer'}
    if mode == 'judge':
        runtime.pop('repeat')
        runtime.pop('loadgen_job_name')
    if item in ('C18', 'C06', 'C02', 'C07', 'C09') and mode == 'verify':
        runtime.update(SUBJECT_VALUES)
    if (item == 'C07' or (item, configuration) == ('C14', 'C1')) and mode == 'verify':
        runtime.update(OVERLAP_VALUES)
    if item == 'K03' and mode == 'verify':
        runtime.update(OOM_VALUES)
    return values


def member_cases():
    for item, configuration in PAIRS:
        for member in MEMBERS:
            for repeat in (1, 5):
                yield case(item, configuration, f'consumer-{member}', repeat)
        if item == 'C07':
            # The second subject instance of C07 is a member of its own mode (plan c07-run 3A.5).
            for repeat in (1, 5):
                yield case(item, configuration, 'consumer-overlap', repeat)
        if (item, configuration) == ('C14', 'C0'):
            # The zombie of C14 C0 is a member of its own mode (plan c14-run 3A.5).
            for repeat in (1, 5):
                yield case(item, configuration, 'consumer-zombie', repeat)
        if (item, configuration) == ('C14', 'C1'):
            # The second subject instance of C14 C1 is a member of its own mode (plan c14-run 3A.5).
            for repeat in (1, 5):
                yield case(item, configuration, 'consumer-overlap', repeat)
        if (item, configuration) == ('C06', 'C1'):
            # The C14 fencing smoke borrows C06 C1 and starts a second subject instance of it (plan c14-fencing-smoke 3A.2).
            for repeat in (1, 5):
                yield case(item, configuration, 'consumer-overlap', repeat)


def verifier_cases():
    for item, configuration in PAIRS:
        for mode in ('start-line', 'verify'):
            yield case(item, configuration, mode)
    for mode in UNCHANGED_MODES:
        yield case('C03', 'C0', mode)


def jobs_of(document):
    return [o for o in yaml.safe_load_all(document) if o and o['kind'] == 'Job']


def job_name(values):
    runtime = values['runtime']
    return f"{runtime['run_id']}-{runtime['phase'].lower()}-r{runtime['repeat']}-{runtime['mode']}"


def member_role(mode):
    # The overlap instance is a second subject: its Job name ends in "overlap", its role is "subject".
    return 'subject' if mode == 'consumer-overlap' else mode.removeprefix('consumer-')


def expected_member_env(values):
    runtime = values['runtime']
    role = member_role(runtime['mode'])
    name = job_name(values)
    pod_name, pod_uid, node_name = ('field', 'metadata.name'), ('field', 'metadata.uid'), ('field', 'spec.nodeName')
    return {
        'NativeMonitoring__BlobEndpoint': ('value', runtime['blob']['account_url']),
        'NativeMonitoring__BlobContainer': ('value', 'native-monitoring'),
        'NativeMonitoring__RunId': ('value', runtime['run_id']),
        'NativeMonitoring__ScenarioId': ('value', values['scenario_id']),
        'NativeMonitoring__JobName': ('value', name),
        'NativeMonitoring__PodUid': pod_uid,
        'NativeMonitoring__SourceCommit': ('value', runtime['source_commit']),
        'NativeMonitoring__Phase': ('value', runtime['phase']),
        'NativeMonitoring__ConfigurationId': ('value', values['configuration_id']),
        'Telemetry__ConnectionString': ('value', runtime['application_insights_connection_string']),
        'Telemetry__ServiceName': ('value', 'Parchwell.Enrichment'),
        'Telemetry__ServiceInstanceId': pod_name,
        'Telemetry__ScenarioId': ('value', values['scenario_id']),
        'Telemetry__RunId': ('value', runtime['run_id']),
        'PARCHWELL_SOURCE_COMMIT': ('value', runtime['source_commit']),
        'PARCHWELL_JOB_NAME': ('value', name),
        'PARCHWELL_POD_NAME': pod_name, 'PARCHWELL_POD_UID': pod_uid, 'PARCHWELL_NODE_NAME': node_name,
        'ConsumerProcessing__RunId': ('value', runtime['run_id']),
        'ConsumerProcessing__ScenarioId': ('value', values['scenario_id']),
        'ConsumerProcessing__Phase': ('value', runtime['phase']),
        'ConsumerProcessing__RepeatNumber': ('value', str(runtime['repeat'])),
        'ConsumerProcessing__Role': ('value', role),
        'ConsumerProcessing__JobName': ('value', name),
        'ConsumerProcessing__PodName': pod_name, 'ConsumerProcessing__PodUid': pod_uid,
        'ConsumerProcessing__NodeName': node_name,
        'ConsumerProcessing__SourceCommit': ('value', runtime['source_commit']),
        'ConsumerProcessing__NamespaceName': ('value', runtime['eventhubs']['namespace_name']),
        'ConsumerProcessing__BlobEndpoint': ('value', runtime['blob']['account_url']),
    }


def verify_member(document, values):
    objects = list(yaml.safe_load_all(document))
    jobs = jobs_of(document)
    assert len(jobs) == 1 and len(objects) == 4
    accounts = [o for o in objects if o['kind'] == 'ServiceAccount']
    assert {o['metadata']['name'] for o in accounts} == set(SERVICE_ACCOUNTS) and len(accounts) == 3
    runtime = values['runtime']
    for account in accounts:
        name = account['metadata']['name']
        assert account['metadata']['annotations']['azure.workload.identity/client-id'] == runtime['service_accounts'][name]['client_id']
        assert account['automountServiceAccountToken'] is False
    job = jobs[0]
    name = job_name(values)
    assert job['metadata']['name'] == name and name.endswith(f"-r{runtime['repeat']}-{runtime['mode']}")
    assert len(name) <= 52 and job['metadata']['namespace'] == 'parchwell'
    labels = {'app.kubernetes.io/name': 'parchwell', 'app.kubernetes.io/instance': runtime['run_id'],
              'parchwell.io/role': 'enrichment-consumer'}
    assert job['metadata']['labels'] == labels
    spec = job['spec']
    assert spec['completions'] == 1 and spec['parallelism'] == 1 and spec['backoffLimit'] == 0
    assert spec['podReplacementPolicy'] == 'Failed' and spec['activeDeadlineSeconds'] == 1800
    assert runtime['bounds']['execution']['consumer_job_seconds'] == 1800
    template = spec['template']
    assert template['metadata']['labels'] == {**labels, 'azure.workload.identity/use': 'true'}
    pod = template['spec']
    assert pod['shareProcessNamespace'] is True and pod['restartPolicy'] == 'Never'
    assert pod['terminationGracePeriodSeconds'] == 30 and pod['automountServiceAccountToken'] is False
    assert pod['serviceAccountName'] == 'enrichment-consumer' and pod['nodeSelector'] == {'workload': 'workload'}
    assert 'tolerations' not in pod and not pod.get('initContainers')
    assert pod['securityContext'] == {'runAsUser': 1654, 'runAsGroup': 1654, 'fsGroup': 1654, 'runAsNonRoot': True,
                                      'seccompProfile': {'type': 'RuntimeDefault'}}
    assert {(v['name'], v.get('emptyDir', {}).get('sizeLimit')) for v in pod['volumes']} == {('work', '8Gi'), ('tmp', None)}
    assert len(pod['containers']) == 1
    container = pod['containers'][0]
    assert container['name'] == 'enrichment-consumer' and container['image'] == runtime['enrichment_image']
    assert container['imagePullPolicy'] == 'IfNotPresent'
    assert container['args'] == ['--consumer-processing'] and 'command' not in container
    assert container['securityContext'] == {'allowPrivilegeEscalation': False, 'readOnlyRootFilesystem': True,
                                            'capabilities': {'drop': ['ALL']}}
    assert container['resources'] == {'requests': {'cpu': '500m', 'memory': '1Gi'}, 'limits': {'cpu': '1500m', 'memory': '4Gi'}}
    assert {(m['name'], m['mountPath']) for m in container['volumeMounts']} == {('work', '/work'), ('tmp', '/tmp')}
    env = container['env']
    names = [entry['name'] for entry in env]
    expected = expected_member_env(values)
    assert len(names) == len(set(names)) == 31 and set(names) == set(expected), set(names) ^ set(expected)
    assert {name for name in names if name.startswith(('ConsumerProcessing__', 'PARCHWELL_'))} == set(WORKER_NAMES)
    assert len(WORKER_NAMES) == 17
    for entry in env:
        kind, value = expected[entry['name']]
        if kind == 'field':
            assert entry['valueFrom']['fieldRef']['fieldPath'] == value, entry['name']
        else:
            assert entry['value'] == value, (entry['name'], entry['value'], value)


def verify_verifier(document, values):
    objects = list(yaml.safe_load_all(document))
    jobs = jobs_of(document)
    assert len(jobs) == 1 and len(objects) == 4
    assert {o['metadata']['name'] for o in objects if o['kind'] == 'ServiceAccount'} == set(SERVICE_ACCOUNTS)
    job = jobs[0]
    runtime = values['runtime']
    mode = runtime['mode']
    assert job['metadata']['name'] == jobname(values)
    if mode == 'verify':
        assert job['metadata']['name'].endswith('-r1-verify')
    container = job['spec']['template']['spec']['containers'][0]
    env = {entry['name']: entry for entry in container['env']}
    assert len(env) == len(container['env'])
    expected = expected_environment(values)
    if mode in ('start-line', 'verify'):
        expected['Verifier__ConsumerRecordContainer'] = ('value', 'consumer-record')
        if mode == 'verify':
            expected['Verifier__Mode'] = ('value', 'consumer-verify')
            if values['scenario_id'] in ('C18', 'C06', 'C02', 'C07', 'C09'):
                expected.update(SUBJECT_ENV)
            if values['scenario_id'] == 'C07' or (values['scenario_id'], values['configuration_id']) == ('C14', 'C1'):
                expected.update(OVERLAP_ENV)
            if values['scenario_id'] == 'K03':
                expected.update(OOM_ENV)
    assert set(env) == set(expected), set(env) ^ set(expected)
    for name, entry in env.items():
        kind, value = expected[name]
        if kind == 'field':
            assert entry['valueFrom']['fieldRef']['fieldPath'] == value, name
        else:
            assert entry['value'] == value, (name, entry['value'], value)
    if mode in ('start-line', 'verify'):
        assert worker_setting_errors(mode, list(env)) == []
    else:
        assert 'Verifier__ConsumerRecordContainer' not in env
        assert env.get('Verifier__Mode', {}).get('value') != 'consumer-verify'


def worker_option_check():
    """T21: the rendered ConsumerProcessing names are exactly the options class properties."""
    properties = option_properties(OPTIONS_FILE, 'internal sealed class ConsumerProcessingOptions')
    assert properties == {'RunId', 'ScenarioId', 'Phase', 'RepeatNumber', 'Role', 'JobName', 'PodName', 'PodUid',
                          'NodeName', 'SourceCommit', 'NamespaceName', 'BlobEndpoint'}, properties
    options_text = (ROOT / OPTIONS_FILE).read_text()
    deployment = set(re.findall(r'configuration\["(PARCHWELL_[A-Z_]+)"\]', options_text))
    assert deployment == {'PARCHWELL_SOURCE_COMMIT', 'PARCHWELL_JOB_NAME', 'PARCHWELL_POD_NAME', 'PARCHWELL_POD_UID',
                          'PARCHWELL_NODE_NAME'}, deployment
    assert re.search(r'args is \["--consumer-processing"\]', (ROOT / PROGRAM_FILE).read_text())
    return {f'ConsumerProcessing__{name}' for name in properties} | deployment


def storage_check_cases():
    for item, configuration in PAIRS:
        for attempt in (1, 31):
            yield case(item, configuration, 'consumer-storage-check', attempt)


def verify_storage_check(document, values):
    """The check Job runs the Enrichment image under the enrichment-consumer account with the check argument and its own environment."""
    runtime = values['runtime']
    jobs = jobs_of(document)
    assert len(jobs) == 1
    job = jobs[0]
    name = f"{runtime['run_id']}-{runtime['phase'].lower()}-storage-check-a{runtime['repeat']}"
    assert job['metadata']['name'] == name and len(name) <= 63
    assert job['spec']['activeDeadlineSeconds'] == 120 and job['spec']['backoffLimit'] == 0
    pod = job['spec']['template']['spec']
    assert pod['serviceAccountName'] == 'enrichment-consumer' and pod['automountServiceAccountToken'] is False
    assert job['spec']['template']['metadata']['labels']['azure.workload.identity/use'] == 'true'
    assert pod['restartPolicy'] == 'Never' and pod['nodeSelector'] == {'workload': 'workload'}
    container, = pod['containers']
    assert container['image'] == runtime['enrichment_image'] and container['args'] == ['--consumer-storage-check'] and 'command' not in container
    assert container['securityContext']['readOnlyRootFilesystem'] is True and container['securityContext']['allowPrivilegeEscalation'] is False
    env = {e['name']: e['value'] for e in container['env']}
    assert env == {'ConsumerStorageCheck__RunId': runtime['run_id'], 'ConsumerStorageCheck__Phase': runtime['phase'],
                   'ConsumerStorageCheck__JobName': name, 'ConsumerStorageCheck__BlobEndpoint': runtime['blob']['account_url'],
                   'PARCHWELL_JOB_NAME': name}, env
    # The worker binds every property of its Options class (unknown names are rejected) and cross-checks PARCHWELL_JOB_NAME.
    source = (ROOT / 'src/Parchwell.Enrichment/ConsumerProcessing/ConsumerStorageCheck.cs').read_text()
    properties = set(re.findall(r'public string (\w+) \{ get; set; \}', source))
    assert properties == {key.split('__')[1] for key in env if key.startswith('ConsumerStorageCheck__')}, properties
    assert re.findall(r'configuration\["(PARCHWELL_\w+)"\]', source) == ['PARCHWELL_JOB_NAME']
    assert re.search(r'args is \["--consumer-storage-check"\]', (ROOT / PROGRAM_FILE).read_text())


def storage_check_negatives():
    good = case('C03', 'C0', 'consumer-storage-check', 2)

    def mutate(change):
        bad = deepcopy(good)
        change(bad)
        return bad
    return [
        mutate(lambda d: d['runtime'].pop('enrichment_image')),
        mutate(lambda d: d['runtime']['service_accounts'].pop('enrichment-consumer')),
        mutate(lambda d: d['runtime'].pop('repeat')),
        mutate(lambda d: d['runtime'].update(phase='C1')),
        mutate(lambda d: d.update(scenario_id='A01')),
        mutate(lambda d: d.update(scenario_id='C05')),
        mutate(lambda d: (d.update(configuration_id='C2'), d['runtime'].update(phase='C2'))),
    ]


def other_scenario_verify():
    """An A01 verify Job as the ordinary chart accepts it: no enrichment image, no enrichment-consumer account."""
    values = case('A01', 'C0', 'verify')
    values['runtime'].pop('enrichment_image')
    values['runtime']['service_accounts'].pop('enrichment-consumer')
    return values


def negatives():
    def mutate(base, change):
        bad = deepcopy(base)
        change(bad)
        return bad
    good = case('C03', 'C0', 'consumer-subject')
    c18 = case('C18', 'C0', 'consumer-subject')
    witness = case('C10', 'C1', 'consumer-witness', 5)
    bad_cases = [
        mutate(good, lambda d: d.update(scenario_id='A01')),
        mutate(good, lambda d: d.update(scenario_id='B04', configuration_id='C1', runtime={**d['runtime'], 'phase': 'C1'})),
        mutate(good, lambda d: d.update(scenario_id='C05')),
        mutate(good, lambda d: (d.update(configuration_id='C2'), d['runtime'].update(phase='C2'))),
        mutate(good, lambda d: (d.update(configuration_id='C3'), d['runtime'].update(phase='C3'))),
        mutate(good, lambda d: d['runtime'].update(phase='probe')),
        mutate(good, lambda d: d['runtime'].update(phase='C1')),
        mutate(witness, lambda d: d['runtime'].update(phase='C0')),
        mutate(good, lambda d: d['runtime'].pop('enrichment_image')),
        mutate(good, lambda d: d['runtime'].update(enrichment_image='synthetic.azurecr.io/parchwell/enrichment:latest')),
        mutate(good, lambda d: d['runtime']['service_accounts'].pop('enrichment-consumer')),
        mutate(good, lambda d: d['runtime']['service_accounts'].update(probe={'name': 'probe', 'client_id': 'synthetic-probe'})),
        mutate(good, lambda d: d['runtime'].pop('repeat')),
        mutate(good, lambda d: d['runtime'].update(repeat=6)),
        mutate(good, lambda d: d['runtime'].update(loadgen_job_name='other-c0-r1-loadgen')),
        mutate(good, lambda d: d['runtime'].update(image_smoke=True)),
        mutate(c18, lambda d: (d.update(configuration_id='C2'), d['runtime'].update(phase='C2'))),
    ]
    # Every mode of a consumer scenario needs the enrichment image and the three service accounts.
    for mode in ('start-line', 'loadgen', 'verify', 'judge'):
        bad_cases.append(mutate(case('C03', 'C0', mode), lambda d: d['runtime'].pop('enrichment_image')))
        bad_cases.append(mutate(case('C03', 'C0', mode), lambda d: d['runtime']['service_accounts'].pop('enrichment-consumer')))
    # Modes that the consumer scenarios do not use.
    for mode in REJECTED_MODES:
        bad_cases.append(mutate(case('C03', 'C0', mode), lambda d: None))
    bad_cases.append(mutate(case('C03', 'C0', 'b10-sweep'), lambda d: (d['runtime'].pop('repeat'), d['runtime'].pop('loadgen_job_name'))))
    # The two subject values belong to the C18, C06, C02, C07 and C09 verify Jobs only (plan 5.1, V14; c06-run V13; c02-run T1-6; c09-run W2): required there, rejected everywhere else.
    for item in ('C18', 'C06', 'C02', 'C07', 'C09'):
        stop_verify = case(item, 'C0', 'verify')
        for key in SUBJECT_VALUES:
            bad_cases.append(mutate(stop_verify, lambda d, key=key: d['runtime'].pop(key)))
        bad_cases.append(mutate(stop_verify, lambda d: [d['runtime'].pop(key) for key in SUBJECT_VALUES]))
        bad_cases.append(mutate(stop_verify, lambda d: d['runtime'].update(consumer_subject_pod_uid='not-a-uid')))
        bad_cases.append(mutate(stop_verify, lambda d: d['runtime'].update(consumer_subject_process_end_utc='yesterday')))
    for item, configuration, mode in (('C01', 'C0', 'verify'), ('C03', 'C0', 'verify'), ('C10', 'C1', 'verify'),
                                      ('C06', 'C0', 'start-line'), ('C06', 'C1', 'loadgen'), ('C06', 'C0', 'judge'),
                                      ('C06', 'C0', 'consumer-subject'), ('C06', 'C1', 'consumer-witness'),
                                      ('C18', 'C0', 'start-line'), ('C18', 'C0', 'loadgen'), ('C18', 'C0', 'judge'),
                                      ('C18', 'C0', 'consumer-subject'), ('C18', 'C1', 'consumer-witness'),
                                      ('C02', 'C0', 'start-line'), ('C02', 'C0', 'loadgen'), ('C02', 'C0', 'judge'),
                                      ('C02', 'C0', 'consumer-subject'), ('C02', 'C1', 'consumer-witness'),
                                      ('C07', 'C0', 'start-line'), ('C07', 'C0', 'loadgen'), ('C07', 'C0', 'judge'),
                                      ('C07', 'C0', 'consumer-subject'), ('C07', 'C1', 'consumer-witness'), ('C07', 'C1', 'consumer-overlap'),
                                      ('C09', 'C0', 'start-line'), ('C09', 'C0', 'loadgen'), ('C09', 'C0', 'judge'),
                                      ('C09', 'C0', 'consumer-subject'), ('C09', 'C1', 'consumer-witness')):
        bad_cases.append(mutate(case(item, configuration, mode), lambda d: d['runtime'].update(SUBJECT_VALUES)))
        for key, value in SUBJECT_VALUES.items():
            bad_cases.append(mutate(case(item, configuration, mode), lambda d, key=key, value=value: d['runtime'].update({key: value})))
    bad_cases.append(mutate(other_scenario_verify(), lambda d: d['runtime'].update(SUBJECT_VALUES)))
    # c07-run T1-6: the two overlap values are required by the C07 verify Job and rejected everywhere else, and consumer-overlap exists for C07, and for C06 C1 (the C14 fencing smoke), only.
    c07_verify = case('C07', 'C0', 'verify')
    for key in OVERLAP_VALUES:
        bad_cases.append(mutate(c07_verify, lambda d, key=key: d['runtime'].pop(key)))
    bad_cases.append(mutate(c07_verify, lambda d: [d['runtime'].pop(key) for key in OVERLAP_VALUES]))
    bad_cases.append(mutate(c07_verify, lambda d: d['runtime'].update(consumer_overlap_confirmed='maybe')))
    bad_cases.append(mutate(c07_verify, lambda d: d['runtime'].update(consumer_overlap_started_utc='yesterday')))
    for item, configuration, mode in (('C02', 'C0', 'verify'), ('C18', 'C0', 'verify'), ('C06', 'C0', 'verify'), ('C07', 'C0', 'start-line'),
                                      ('C07', 'C1', 'consumer-subject'), ('C07', 'C1', 'consumer-overlap'), ('C07', 'C0', 'judge')):
        bad_cases.append(mutate(case(item, configuration, mode), lambda d: d['runtime'].update(OVERLAP_VALUES)))
        for key, value in OVERLAP_VALUES.items():
            bad_cases.append(mutate(case(item, configuration, mode), lambda d, key=key, value=value: d['runtime'].update({key: value})))
    for item in ('C01', 'C02', 'C03', 'C04', 'C06', 'C10', 'C18'):
        bad_cases.append(mutate(case(item, 'C0', 'consumer-overlap'), lambda d: None))
    # c14-run T1-8: consumer-zombie exists for C14 C0 only, consumer-overlap for C14 C1 only, and the overlap values belong to the C14 C1 verify Job only.
    bad_cases.append(mutate(case('C14', 'C1', 'consumer-zombie'), lambda d: None))
    bad_cases.append(mutate(case('C07', 'C0', 'consumer-zombie'), lambda d: None))
    bad_cases.append(mutate(case('C06', 'C0', 'consumer-zombie'), lambda d: None))
    bad_cases.append(mutate(case('C14', 'C0', 'consumer-overlap'), lambda d: None))
    c14_verify = case('C14', 'C1', 'verify')
    for key in OVERLAP_VALUES:
        bad_cases.append(mutate(c14_verify, lambda d, key=key: d['runtime'].pop(key)))
    bad_cases.append(mutate(c14_verify, lambda d: d['runtime'].update(consumer_overlap_confirmed='maybe')))
    for item, configuration, mode in (('C14', 'C0', 'verify'), ('C14', 'C0', 'start-line'), ('C14', 'C1', 'start-line'), ('C14', 'C0', 'consumer-zombie'),
                                      ('C14', 'C1', 'consumer-overlap'), ('C14', 'C1', 'consumer-witness')):
        bad_cases.append(mutate(case(item, configuration, mode), lambda d: d['runtime'].update(OVERLAP_VALUES)))
    for item, configuration, mode in (('C14', 'C0', 'verify'), ('C14', 'C1', 'verify'), ('C14', 'C0', 'consumer-subject'), ('C14', 'C1', 'consumer-overlap')):
        bad_cases.append(mutate(case(item, configuration, mode), lambda d: d['runtime'].update(SUBJECT_VALUES)))
    # c14-fencing-smoke T1-3: consumer-overlap is admitted for C06 C1 only, and the overlap values stay rejected on its Job.
    bad_cases.append(mutate(case('C06', 'C1', 'consumer-overlap'), lambda d: d['runtime'].update(OVERLAP_VALUES)))
    bad_cases.append(mutate(case('C04', 'C1', 'consumer-overlap'), lambda d: None))
    bad_cases.append(mutate(other_scenario_verify(), lambda d: d['runtime'].update(OVERLAP_VALUES)))
    # The enrichment-consumer account stays rejected for scenarios that are not consumer scenarios.
    a01 = case('A01', 'C0', 'loadgen')
    a01['runtime'].pop('enrichment_image')
    bad_cases.append(a01)
    return bad_cases


def render(directory, name, values):
    fixture = directory / f'{name}.yaml'
    with_case(values, fixture)
    return run(['helm', 'template', 'synthetic', str(CHART), '--namespace', 'parchwell', '-f', str(fixture)])


def c06_static_render(directory, configuration, mode):
    # R12: a C06 member Job is the C18 Job of the same configuration with the scenario identifiers replaced.
    renders = {}
    for item in ('C18', 'C06'):
        rendered = render(directory, f'equal-{item}-{configuration}-{mode}', case(item, configuration, mode))
        assert rendered.returncode == 0, rendered.stderr
        renders[item] = rendered.stdout
    assert renders['C18'].replace('C18', 'C06').replace('c18', 'c06') == renders['C06'], (configuration, mode)


def c02_stop_render(directory, configuration, mode):
    # c02-run T1-6: a C02 Job is the C18 Job of the same configuration with the scenario identifiers replaced.
    renders = {}
    for item in ('C18', 'C02'):
        rendered = render(directory, f'equal-{item}-{configuration}-{mode}-c02', case(item, configuration, mode))
        assert rendered.returncode == 0, rendered.stderr
        renders[item] = rendered.stdout
    assert renders['C18'].replace('C18', 'C02').replace('c18', 'c02') == renders['C02'], (configuration, mode)


def c07_overlap_render(directory, configuration):
    # c07-run T1-6: the overlap member is the subject member of the same configuration with only its Job name changed; its Role stays subject.
    renders = {}
    for mode in ('consumer-subject', 'consumer-overlap'):
        rendered = render(directory, f'equal-C07-{configuration}-{mode}', case('C07', configuration, mode))
        assert rendered.returncode == 0, rendered.stderr
        renders[mode] = rendered.stdout
    assert renders['consumer-subject'] != renders['consumer-overlap']
    assert renders['consumer-subject'].replace('consumer-subject', 'consumer-overlap') == renders['consumer-overlap'], configuration
    overlap = jobs_of(renders['consumer-overlap'])[0]
    env = {e['name']: e.get('value') for e in overlap['spec']['template']['spec']['containers'][0]['env']}
    assert env['ConsumerProcessing__Role'] == 'subject' and env['ConsumerProcessing__JobName'].endswith('-consumer-overlap')


def c06_overlap_render(directory):
    # c14-fencing-smoke T1-2: the overlap member of C06 C1 is the subject member of the same configuration with only its Job name changed; its Role stays subject.
    renders = {}
    for mode in ('consumer-subject', 'consumer-overlap'):
        rendered = render(directory, f'equal-C06-C1-{mode}-c14', case('C06', 'C1', mode))
        assert rendered.returncode == 0, rendered.stderr
        renders[mode] = rendered.stdout
    assert renders['consumer-subject'] != renders['consumer-overlap']
    assert renders['consumer-subject'].replace('consumer-subject', 'consumer-overlap') == renders['consumer-overlap']
    overlap = jobs_of(renders['consumer-overlap'])[0]
    env = {e['name']: e.get('value') for e in overlap['spec']['template']['spec']['containers'][0]['env']}
    assert env['ConsumerProcessing__Role'] == 'subject' and env['ConsumerProcessing__JobName'].endswith('-consumer-overlap')


def c14_zombie_render(directory):
    # c14-run R1-8: the zombie member is the witness member of the same values with only its Job name and role changed.
    renders = {}
    for mode in ('consumer-witness', 'consumer-zombie'):
        rendered = render(directory, f'equal-C14-C0-{mode}', case('C14', 'C0', mode))
        assert rendered.returncode == 0, rendered.stderr
        renders[mode] = rendered.stdout
    assert renders['consumer-witness'] != renders['consumer-zombie']
    assert renders['consumer-witness'].replace('consumer-witness', 'consumer-zombie').replace('"witness"', '"zombie"') == renders['consumer-zombie']
    zombie = jobs_of(renders['consumer-zombie'])[0]
    env = {e['name']: e.get('value') for e in zombie['spec']['template']['spec']['containers'][0]['env']}
    assert env['ConsumerProcessing__Role'] == 'zombie' and env['ConsumerProcessing__JobName'].endswith('-c0-r1-consumer-zombie')


def c14_overlap_render(directory):
    # c14-run R1-8: the overlap member of C14 C1 is the subject member of the same configuration with only its Job name changed; its Role stays subject.
    renders = {}
    for mode in ('consumer-subject', 'consumer-overlap'):
        rendered = render(directory, f'equal-C14-C1-{mode}', case('C14', 'C1', mode))
        assert rendered.returncode == 0, rendered.stderr
        renders[mode] = rendered.stdout
    assert renders['consumer-subject'] != renders['consumer-overlap']
    assert renders['consumer-subject'].replace('consumer-subject', 'consumer-overlap') == renders['consumer-overlap']
    overlap = jobs_of(renders['consumer-overlap'])[0]
    env = {e['name']: e.get('value') for e in overlap['spec']['template']['spec']['containers'][0]['env']}
    assert env['ConsumerProcessing__Role'] == 'subject' and env['ConsumerProcessing__JobName'].endswith('-consumer-overlap')


def assert_c18_equals_c01(directory, configuration, mode):
    # R8: a C18 member Job is the C01 Job of the same configuration with the scenario identifiers replaced.
    renders = {}
    for item in ('C01', 'C18'):
        rendered = render(directory, f'equal-{item}-{configuration}-{mode}', case(item, configuration, mode))
        assert rendered.returncode == 0, rendered.stderr
        renders[item] = rendered.stdout
    assert renders['C01'].replace('C01', 'C18').replace('c01', 'c18') == renders['C18'], (configuration, mode)


def negatives_c18_c2():
    values = case('C18', 'C0', 'consumer-subject')
    values.update(configuration_id='C2')
    values['runtime'].update(phase='C2')
    return values


def k02_case(mode, limit=None, scenario='K02'):
    values = case(scenario, 'C0', mode)
    if limit is not None:
        values['runtime']['consumer_cpu_limit_millicores'] = limit
    return values


def k02_checks(directory):
    """k02-cpu-smoke R1-11, R1-12 and R1-15: K02 renders in every mode the smoke uses, and the subject CPU limit shapes only the subject's resources."""
    schema = json.loads((CHART / 'values.schema.json').read_text())
    registry = json.loads((CHART / 'scenario-registry.json').read_text())
    assert 'K02' in registry['scenarios']
    runtime_schema = schema['properties']['runtime']['properties']['consumer_cpu_limit_millicores']
    assert runtime_schema == {'type': 'integer', 'minimum': 100, 'maximum': 1500}
    for index, mode in enumerate(('consumer-storage-check', 'consumer-subject', 'consumer-witness', 'loadgen')):
        values = k02_case(mode)
        rendered = render(directory, f'k02-{index}', values)
        assert rendered.returncode == 0, (mode, rendered.stderr)
        if mode in ('consumer-subject', 'consumer-witness'):
            verify_member(rendered.stdout, values)
        for job in jobs_of(rendered.stdout):
            assert job['metadata']['name'].startswith(values['runtime']['run_id']), (mode, job['metadata']['name'])
        output = directory / f'k02-{index}.rendered.yaml'
        output.write_text(rendered.stdout)
        checked = run(['bash', 'infra/scripts/lifecycle/kubeconform.sh', str(output)])
        assert checked.returncode == 0, checked.stdout + checked.stderr
    rendered = render(directory, 'k02-c1-loadgen', {**case('K02', 'C1', 'loadgen')})
    assert rendered.returncode == 0, rendered.stderr
    # M12: the subject's limit is the value and its request is the lower of 500 m and the value; memory stays.
    for limit, request in ((1500, '500m'), (501, '500m'), (500, '500m'), (400, '400m'), (100, '100m')):
        values = k02_case('consumer-subject', limit)
        rendered = render(directory, f'k02-limit-{limit}', values)
        assert rendered.returncode == 0, (limit, rendered.stderr)
        container = jobs_of(rendered.stdout)[0]['spec']['template']['spec']['containers'][0]
        assert container['resources'] == {'requests': {'cpu': request, 'memory': '1Gi'},
                                          'limits': {'cpu': f'{limit}m', 'memory': '4Gi'}}, (limit, container['resources'])
        output = directory / f'k02-limit-{limit}.rendered.yaml'
        output.write_text(rendered.stdout)
        checked = run(['bash', 'infra/scripts/lifecycle/kubeconform.sh', str(output)])
        assert checked.returncode == 0, checked.stdout + checked.stderr
    # Without the value the subject's resources are the chart's own.
    unset = jobs_of(render(directory, 'k02-unset', k02_case('consumer-subject')).stdout)[0]['spec']['template']['spec']['containers'][0]
    assert unset['resources'] == {'requests': {'cpu': '500m', 'memory': '1Gi'}, 'limits': {'cpu': '1500m', 'memory': '4Gi'}}
    # M13: the value is rejected for the witness, for another scenario, and outside 100 to 1500.
    for index, values in enumerate((k02_case('consumer-witness', 400), k02_case('consumer-subject', 400, 'C02'), k02_case('consumer-subject', 99),
                                    k02_case('consumer-subject', 1501), k02_case('consumer-storage-check', 400), k02_case('loadgen', 400))):
        rendered = render(directory, f'k02-negative-{index}', values)
        assert rendered.returncode != 0, index
        assert not jobs_of(rendered.stdout), index


def k03_case(mode, limit=None, scenario='K03'):
    values = case(scenario, 'C0', mode)
    if limit is not None:
        values['runtime']['consumer_memory_limit_mib'] = limit
    return values


def k03_checks(directory):
    """k03-memory-smoke M8: K03 renders in every mode the smoke uses, and the subject memory limit shapes only the subject's memory resources."""
    schema = json.loads((CHART / 'values.schema.json').read_text())
    registry = json.loads((CHART / 'scenario-registry.json').read_text())
    assert 'K03' in registry['scenarios']
    runtime_schema = schema['properties']['runtime']['properties']['consumer_memory_limit_mib']
    assert runtime_schema == {'type': 'integer', 'minimum': 128, 'maximum': 4096}
    for index, mode in enumerate(('consumer-storage-check', 'consumer-subject', 'consumer-witness', 'loadgen')):
        values = k03_case(mode)
        rendered = render(directory, f'k03-{index}', values)
        assert rendered.returncode == 0, (mode, rendered.stderr)
        if mode in ('consumer-subject', 'consumer-witness'):
            verify_member(rendered.stdout, values)
        output = directory / f'k03-{index}.rendered.yaml'
        output.write_text(rendered.stdout)
        checked = run(['bash', 'infra/scripts/lifecycle/kubeconform.sh', str(output)])
        assert checked.returncode == 0, checked.stdout + checked.stderr
    # The request is the lower of 1024 MiB and the value, so it never exceeds the limit; CPU is unchanged.
    for limit, request in ((4096, '1024Mi'), (1024, '1024Mi'), (1023, '1023Mi'), (512, '512Mi'), (256, '256Mi'), (128, '128Mi')):
        values = k03_case('consumer-subject', limit)
        rendered = render(directory, f'k03-limit-{limit}', values)
        assert rendered.returncode == 0, (limit, rendered.stderr)
        container = jobs_of(rendered.stdout)[0]['spec']['template']['spec']['containers'][0]
        assert container['resources'] == {'requests': {'cpu': '500m', 'memory': request},
                                          'limits': {'cpu': '1500m', 'memory': f'{limit}Mi'}}, (limit, container['resources'])
        output = directory / f'k03-limit-{limit}.rendered.yaml'
        output.write_text(rendered.stdout)
        checked = run(['bash', 'infra/scripts/lifecycle/kubeconform.sh', str(output)])
        assert checked.returncode == 0, checked.stdout + checked.stderr
    # Without the value the member's resources are byte-equal to the chart's own.
    unset = jobs_of(render(directory, 'k03-unset', k03_case('consumer-subject')).stdout)[0]['spec']['template']['spec']['containers'][0]
    assert unset['resources'] == {'requests': {'cpu': '500m', 'memory': '1Gi'}, 'limits': {'cpu': '1500m', 'memory': '4Gi'}}
    # The value is rejected for the witness, for the storage check, for the load generator, for K02 and another scenario, and outside 128 to 4096.
    for index, values in enumerate((k03_case('consumer-witness', 512), k03_case('consumer-subject', 512, 'K02'), k03_case('consumer-subject', 512, 'C02'),
                                    k03_case('consumer-subject', 127), k03_case('consumer-subject', 4097), k03_case('consumer-storage-check', 512),
                                    k03_case('loadgen', 512))):
        rendered = render(directory, f'k03-negative-{index}', values)
        assert rendered.returncode != 0, index
        assert not jobs_of(rendered.stdout), index
    # The K02 CPU limit stays K02-only: K03 does not accept it.
    values = k03_case('consumer-subject')
    values['runtime']['consumer_cpu_limit_millicores'] = 400
    assert render(directory, 'k03-cpu-negative', values).returncode != 0


def k03_oom_checks(directory):
    """k03-run W4: a K03 verify Job gets the two OOM values as env values, and the schema refuses every other shape."""
    schema = json.loads((CHART / 'values.schema.json').read_text())
    runtime_schema = schema['properties']['runtime']['properties']
    assert runtime_schema['consumer_subject_oom_killed'] == {'enum': ['true', 'false']}
    assert runtime_schema['consumer_witness_oom_killed'] == {'enum': ['true', 'false']}
    for configuration in ('C0', 'C1'):
        for subject, witness in (('true', 'false'), ('false', 'true'), ('false', 'false')):
            values = case('K03', configuration, 'verify')
            values['runtime'].update(consumer_subject_oom_killed=subject, consumer_witness_oom_killed=witness)
            rendered = render(directory, f'k03-oom-{configuration}-{subject}-{witness}', values)
            assert rendered.returncode == 0, (configuration, rendered.stderr)
            env = {e['name']: e.get('value') for e in jobs_of(rendered.stdout)[0]['spec']['template']['spec']['containers'][0]['env']}
            assert env['Verifier__ConsumerSubjectOomKilled'] == subject and env['Verifier__ConsumerWitnessOomKilled'] == witness
            output = directory / f'k03-oom-{configuration}-{subject}-{witness}.rendered.yaml'
            output.write_text(rendered.stdout)
            checked = run(['bash', 'infra/scripts/lifecycle/kubeconform.sh', str(output)])
            assert checked.returncode == 0, checked.stdout + checked.stderr
    def mutate(base, change):
        bad = deepcopy(base)
        change(bad)
        return bad

    k03_verify = case('K03', 'C0', 'verify')
    bad_cases = [mutate(k03_verify, lambda d, key=key: d['runtime'].pop(key)) for key in OOM_VALUES]
    bad_cases.append(mutate(k03_verify, lambda d: [d['runtime'].pop(key) for key in OOM_VALUES]))
    bad_cases.append(mutate(k03_verify, lambda d: d['runtime'].update(consumer_subject_oom_killed='maybe')))
    bad_cases.append(mutate(k03_verify, lambda d: d['runtime'].update(consumer_witness_oom_killed='maybe')))
    for item, configuration, mode in (('K02', 'C0', 'verify'), ('K03', 'C0', 'consumer-subject'), ('K03', 'C1', 'consumer-witness'),
                                      ('K03', 'C0', 'start-line'), ('K03', 'C0', 'judge'), ('C07', 'C0', 'verify')):
        bad_cases.append(mutate(case(item, configuration, mode), lambda d: d['runtime'].update(OOM_VALUES)))
        for key, value in OOM_VALUES.items():
            bad_cases.append(mutate(case(item, configuration, mode), lambda d, key=key, value=value: d['runtime'].update({key: value})))
    for index, values in enumerate(bad_cases):
        rendered = render(directory, f'k03-oom-negative-{index}', values)
        assert rendered.returncode != 0, index
        assert not jobs_of(rendered.stdout), index


def k04_checks(directory):
    """K04 renders like any consumer scenario, and the schema refuses the retired smoke's consumer_reconnect value (plan k04-run 3D.3)."""
    for index, mode in enumerate(('consumer-storage-check', 'consumer-subject', 'consumer-witness', 'loadgen')):
        values = case('K04', 'C0', mode)
        rendered = render(directory, f'k04-{index}', values)
        assert rendered.returncode == 0, (mode, rendered.stderr)
        if mode in ('consumer-subject', 'consumer-witness'):
            verify_member(rendered.stdout, values)
        output = directory / f'k04-{index}.rendered.yaml'
        output.write_text(rendered.stdout)
        checked = run(['bash', 'infra/scripts/lifecycle/kubeconform.sh', str(output)])
        assert checked.returncode == 0, checked.stdout + checked.stderr
    retired = case('K04', 'C0', 'consumer-subject')
    retired['runtime']['consumer_reconnect'] = {'broker_address_ttl_ms': 1000, 'connections_max_idle_ms': 10000, 'pause_count': 5,
                                                'pause_ms': 20000}
    rendered = render(directory, 'k04-retired', retired)
    assert rendered.returncode != 0
    assert not jobs_of(rendered.stdout)


def k04_dns_checks(directory):
    """k04-run W4: a K04 verify Job gets the DNS evidence as one quoted env value, and the schema refuses every other shape."""
    evidence = '{"schema_version":1,"subject":{"rows":[{"class":"absolute","rcode":"NOERROR","type":"A","count":1}]},"witness":{}}'
    for configuration in ('C0', 'C1'):
        values = case('K04', configuration, 'verify')
        values['runtime']['consumer_dns_evidence'] = evidence
        rendered = render(directory, f'k04-dns-{configuration}', values)
        assert rendered.returncode == 0, (configuration, rendered.stderr)
        env = {e['name']: e.get('value') for e in jobs_of(rendered.stdout)[0]['spec']['template']['spec']['containers'][0]['env']}
        assert env['Verifier__ConsumerDnsEvidence'] == evidence
        output = directory / f'k04-dns-{configuration}.rendered.yaml'
        output.write_text(rendered.stdout)
        checked = run(['bash', 'infra/scripts/lifecycle/kubeconform.sh', str(output)])
        assert checked.returncode == 0, checked.stdout + checked.stderr
    verify = case('K04', 'C0', 'verify')
    negatives = [verify]
    for value in ('{', 'x' * 16385, 1):
        negatives.append(deepcopy(verify))
        negatives[-1]['runtime']['consumer_dns_evidence'] = value
    for item, mode in (('K03', 'verify'), ('K04', 'consumer-subject'), ('K04', 'consumer-witness'), ('K04', 'start-line'), ('K04', 'judge'),
                       ('K04', 'loadgen')):
        values = case(item, 'C0', mode)
        if item == 'K03':
            values['runtime'].update(OOM_VALUES)
        assert render(directory, f'k04-dns-base-{item}-{mode}', values).returncode == 0, (item, mode)
        values['runtime']['consumer_dns_evidence'] = evidence
        negatives.append(values)
    for index, values in enumerate(negatives):
        rendered = render(directory, f'k04-dns-negative-{index}', values)
        assert rendered.returncode != 0, index
        assert not jobs_of(rendered.stdout), index


def c09_checks(directory):
    """C09 renders like any consumer scenario and takes no CPU or memory limit value (plan c09-commit-smoke 3A.8)."""
    for index, mode in enumerate(('consumer-storage-check', 'consumer-subject', 'consumer-witness', 'loadgen')):
        values = case('C09', 'C1', mode)
        rendered = render(directory, f'c09-{index}', values)
        assert rendered.returncode == 0, (mode, rendered.stderr)
        if mode in ('consumer-subject', 'consumer-witness'):
            verify_member(rendered.stdout, values)
        output = directory / f'c09-{index}.rendered.yaml'
        output.write_text(rendered.stdout)
        checked = run(['bash', 'infra/scripts/lifecycle/kubeconform.sh', str(output)])
        assert checked.returncode == 0, checked.stdout + checked.stderr
    # The verify Job of each configuration carries the two stop values (plan c09-run 3B.2, W2).
    for configuration in ('C0', 'C1'):
        values = case('C09', configuration, 'verify')
        rendered = render(directory, f'c09-verify-{configuration}', values)
        assert rendered.returncode == 0, (configuration, rendered.stderr)
        verify_verifier(rendered.stdout, values)
        output = directory / f'c09-verify-{configuration}.rendered.yaml'
        output.write_text(rendered.stdout)
        checked = run(['bash', 'infra/scripts/lifecycle/kubeconform.sh', str(output)])
        assert checked.returncode == 0, checked.stdout + checked.stderr
    for index, (key, value) in enumerate((('consumer_cpu_limit_millicores', 200), ('consumer_memory_limit_mib', 192))):
        values = case('C09', 'C1', 'consumer-subject')
        values['runtime'][key] = value
        rendered = render(directory, f'c09-limit-{index}', values)
        assert rendered.returncode != 0, key
        assert not jobs_of(rendered.stdout), key


def h02_checks(directory):
    """H02 C0 renders both members, the storage check and verify like any consumer scenario, with no stop value (plan h02-run Z3)."""
    for index, mode in enumerate(('consumer-storage-check', 'consumer-subject', 'consumer-witness', 'verify')):
        values = case('H02', 'C0', mode)
        rendered = render(directory, f'h02-{index}', values)
        assert rendered.returncode == 0, (mode, rendered.stderr)
        if mode in ('consumer-subject', 'consumer-witness'):
            verify_member(rendered.stdout, values)
        if mode == 'verify':
            verify_verifier(rendered.stdout, values)
        output = directory / f'h02-{index}.rendered.yaml'
        output.write_text(rendered.stdout)
        checked = run(['bash', 'infra/scripts/lifecycle/kubeconform.sh', str(output)])
        assert checked.returncode == 0, checked.stdout + checked.stderr


def main():
    schema = json.loads((CHART / 'values.schema.json').read_text())
    registry = json.loads((CHART / 'scenario-registry.json').read_text())
    execution = schema['properties']['runtime']['properties']['bounds']['properties']['execution']['const']
    assert execution['consumer_job_seconds'] == 1800 == DEFAULTS['execution']['consumer_job_seconds']
    assert {'C01', 'C02', 'C03', 'C04', 'C06', 'C07', 'C10', 'C14', 'C18', 'K02', 'K03'} <= set(registry['scenarios'])
    worker_names = worker_option_check()
    assert worker_names == set(WORKER_NAMES), worker_names ^ set(WORKER_NAMES)
    members = list(member_cases())
    verifiers = list(verifier_cases())
    assert len(members) == 70 and len(verifiers) == 32
    with tempfile.TemporaryDirectory(prefix='consumer-chart-') as name:
        directory = Path(name)
        for index, values in enumerate(members + verifiers):
            fixture = directory / f'{index}.yaml'
            with_case(values, fixture)
            lint = run(['helm', 'lint', str(CHART), '-f', str(fixture)])
            assert lint.returncode == 0, (index, lint.stdout, lint.stderr)
            rendered = render(directory, f'{index}', values)
            assert rendered.returncode == 0, (index, rendered.stderr)
            if index < len(members):
                verify_member(rendered.stdout, values)
                job = jobs_of(rendered.stdout)[0]
                rendered_names = {e['name'] for e in job['spec']['template']['spec']['containers'][0]['env']}
                assert {n for n in rendered_names if n.startswith('ConsumerProcessing__') or n.startswith('PARCHWELL_')} == worker_names
            else:
                verify_verifier(rendered.stdout, values)
            output = directory / f'{index}.rendered.yaml'
            output.write_text(rendered.stdout)
            checked = run(['bash', 'infra/scripts/lifecycle/kubeconform.sh', str(output)])
            assert checked.returncode == 0, checked.stdout + checked.stderr
        for configuration in ('C0', 'C1'):
            for member in MEMBERS:
                assert_c18_equals_c01(directory, configuration, f'consumer-{member}')
                c06_static_render(directory, configuration, f'consumer-{member}')
                c02_stop_render(directory, configuration, f'consumer-{member}')
            c02_stop_render(directory, configuration, 'verify')
            c07_overlap_render(directory, configuration)
        c06_overlap_render(directory)
        c14_zombie_render(directory)
        c14_overlap_render(directory)
        k02_checks(directory)
        k04_checks(directory)
        c09_checks(directory)
        h02_checks(directory)
        k04_dns_checks(directory)
        k03_checks(directory)
        k03_oom_checks(directory)
        for index, values in enumerate(storage_check_cases()):
            rendered = render(directory, f'storage-check-{index}', values)
            assert rendered.returncode == 0, (index, rendered.stderr)
            verify_storage_check(rendered.stdout, values)
            output = directory / f'storage-check-{index}.rendered.yaml'
            output.write_text(rendered.stdout)
            checked = run(['bash', 'infra/scripts/lifecycle/kubeconform.sh', str(output)])
            assert checked.returncode == 0, checked.stdout + checked.stderr
        baseline = render(directory, 'a01-verify-baseline', other_scenario_verify())
        assert baseline.returncode == 0, baseline.stderr  # the A01 rejection below is the two values, nothing else
        unregistered = other_scenario_verify()
        unregistered['scenario_id'] = 'Z99'
        unknown = render(directory, 'z99-verify-unregistered', unregistered)
        assert unknown.returncode != 0, unknown.stdout + unknown.stderr
        assert not jobs_of(unknown.stdout), unknown.stdout
        assert 'unknown scenario_id in scenario-registry.json: Z99' in unknown.stderr, unknown.stderr
        for bad_id, expected_error in (('B01', 'single-action scenario B01 rejects mode verify'),
                                       ('B08', 'probe-v2 scenario B08 rejects mode verify')):
            wrong_mode = other_scenario_verify()
            wrong_mode['scenario_id'] = bad_id
            bad_render = render(directory, f'{bad_id.lower()}-verify-rejected', wrong_mode)
            assert bad_render.returncode != 0, bad_render.stdout + bad_render.stderr
            assert not jobs_of(bad_render.stdout), bad_render.stdout
            assert expected_error in bad_render.stderr, bad_render.stderr
        scratch_chart = directory / 'scratch-chart'
        shutil.copytree(CHART, scratch_chart)
        scratch_registry = json.loads((scratch_chart / 'scenario-registry.json').read_text())
        scratch_registry['scenarios']['C99'] = json.loads(json.dumps(scratch_registry['scenarios']['C09']))
        (scratch_chart / 'scenario-registry.json').write_text(json.dumps(scratch_registry, indent=2) + '\n')
        c99_values = case('C99', 'C0', 'consumer-subject')
        c99_file = directory / 'c99.yaml'
        with_case(c99_values, c99_file)
        c99_render = run(['helm', 'template', 'synthetic', str(scratch_chart), '--namespace', 'parchwell', '-f', str(c99_file)])
        assert c99_render.returncode == 0, c99_render.stdout + c99_render.stderr
        c99_jobs = jobs_of(c99_render.stdout)
        assert len(c99_jobs) == 1
        c99_env = {e['name']: e.get('value') for e in c99_jobs[0]['spec']['template']['spec']['containers'][0]['env']}
        assert c99_env['ConsumerProcessing__ScenarioId'] == 'C99'
        bad_cases = negatives() + storage_check_negatives()
        for index, values in enumerate(bad_cases):
            rendered = render(directory, f'negative-{index}', values)
            assert rendered.returncode != 0, index
            assert not jobs_of(rendered.stdout), index
        # R8: C18 with configuration C2 fails on the schema, not on some other render error.
        rejected = render(directory, 'c18-c2', negatives_c18_c2())
        assert rejected.returncode != 0 and "values don't meet the specifications of the schema" in rejected.stderr, rejected.stderr
        # helm 3 and helm 4 word the individual violations differently; both name the field.
        assert 'configuration_id' in rejected.stderr, rejected.stderr
    print(f'consumer chart acceptance passed: {len(members) + len(verifiers)} positive, {len(bad_cases)} negative, '
          f'{len(worker_names)} worker names checked against the options class')


if __name__ == '__main__':
    main()
