#!/usr/bin/env python3
"""The producer subject Job of K03-producer and K03-heap-limit (docs/operations/chart-contract.md "Producer subject Job")."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile

import yaml

from test_chart import CHART, DEFAULTS, FIXTURE, run, with_case


def case(limit=512, stall_mode='after_warmup', configuration='C0'):
    values = deepcopy(FIXTURE)
    values.update(scenario_id='K03-producer', configuration_id=configuration)
    runtime = values['runtime']
    runtime.pop('loadgen_job_name')
    runtime.update(run_id='k03p-1-1', phase=configuration, repeat=2, mode='producer-subject',
                   producer_subject={'memory_limit_mib': limit, 'stall_mode': stall_mode})
    runtime['bounds'] = deepcopy(DEFAULTS)
    return values


def heap_case(queue=229376, percent=49, repeat=2):
    values = case(stall_mode='after_warmup')
    values['scenario_id'] = 'K03-heap-limit'
    values['runtime'].update(repeat=repeat, run_id='k03h-1-1')
    subject = values['runtime']['producer_subject']
    subject['queue_limit_kbytes'] = queue
    if percent is not None:
        subject['heap_limit_percent'] = percent
    return values


def verify_heap(document, values):
    """K03-heap-limit is the K03-producer pod with the queue limit and payload mode on both containers, and the heap limit
    variable on the producer only."""
    [job] = jobs_of(document)
    runtime = values['runtime']
    subject = runtime['producer_subject']
    name = f"k03h-1-1-c0-r{runtime['repeat']}-producer-subject"
    assert job['metadata']['name'] == name
    plain = deepcopy(case(stall_mode=subject['stall_mode']))
    plain['runtime'].update(run_id='k03h-1-1')  # the K03-producer pod to compare with; it counts repeats to 5 only
    publisher, producer = job['spec']['template']['spec']['containers']
    percent = subject.get('heap_limit_percent')
    for container, role in ((publisher, 'publisher'), (producer, 'producer')):
        expected = expected_environment(plain, role, name)
        expected['ProducerSubject__ScenarioId'] = ('value', 'K03-heap-limit')
        expected['ProducerSubject__RepeatNumber'] = ('value', str(runtime['repeat']))
        expected['ProducerSubject__QueueLimitKbytes'] = ('value', str(subject['queue_limit_kbytes']))
        expected['ProducerSubject__PayloadMode'] = ('value', 'new_per_message')
        if role == 'producer' and percent is not None:
            expected['DOTNET_GCHeapHardLimitPercent'] = ('value', {49: '0x31', 10: '0x0A', 90: '0x5A'}[percent])
        assert len(container['env']) == len(environment(container))
        assert environment(container) == expected, role
    with tempfile.TemporaryDirectory() as temporary:
        base = render(Path(temporary), 'base', plain)
        other = jobs_of(base.stdout)[0]['spec']['template']['spec']
    pod = job['spec']['template']['spec']
    assert {k: v for k, v in pod.items() if k != 'containers'} == {k: v for k, v in other.items() if k != 'containers'}
    for mine, theirs in zip(pod['containers'], other['containers']):
        assert {k: v for k, v in mine.items() if k != 'env'} == {k: v for k, v in theirs.items() if k != 'env'}


def heap_refusals():
    for queue in (65535, 1048577):
        yield heap_case(queue=queue)
    for percent in (9, 91):
        yield heap_case(percent=percent)
    yield heap_case(repeat=32)
    values = heap_case()
    del values['runtime']['producer_subject']['queue_limit_kbytes']
    yield values
    for mode in ('judge', 'loadgen'):
        values = heap_case()
        values['runtime']['mode'] = mode
        yield values
    values = heap_case()
    values['runtime']['phase'] = 'C1'
    yield values
    for key, value in (('queue_limit_kbytes', 229376), ('heap_limit_percent', 49)):
        values = case()
        values['runtime']['producer_subject'][key] = value
        yield values


def judge_case(configuration='C0', client_id='00000000-0000-0000-0000-000000000020'):
    """The phase judge Job: no repeat and no subject, and the five repeats' evidence in one value."""
    values = case(configuration=configuration)
    runtime = values['runtime']
    del runtime['repeat'], runtime['producer_subject']
    evidence = [{'repeat': number, 'observed': False, 'pod_name': None, 'pod_uid': None, 'pod_reason': None, 'producer_reason': None,
                 'producer_exit_code': None, 'publisher_reason': None, 'publisher_exit_code': None, 'policy_confirmed': False,
                 'policy_deleted': False, 'policy_late': None} for number in (1, 2, 3, 4, 5)]
    runtime.update(mode='judge', producer_subject_repeats=json.dumps(evidence, separators=(',', ':')))
    runtime['service_accounts']['verifier']['client_id'] = client_id
    return values


def render(directory, name, values):
    path = directory / f'{name}.yaml'
    with_case(values, path)
    return run(['helm', 'template', 'synthetic', str(CHART), '--namespace', 'parchwell', '-f', str(path)])


def jobs_of(document):
    return [o for o in yaml.safe_load_all(document) if o and o['kind'] == 'Job']


def expected_environment(values, role, job):
    runtime = values['runtime']
    subject = runtime['producer_subject']
    plain = {
        'Role': role, 'RunId': runtime['run_id'], 'Phase': runtime['phase'],
        'ConfigurationId': values['configuration_id'], 'RepeatNumber': str(runtime['repeat']), 'JobName': job,
        'SourceCommit': runtime['source_commit'], 'NamespaceName': runtime['eventhubs']['namespace_name'],
        'ScenarioId': 'K03-producer', 'Topic': 'k03-producer', 'BlobEndpoint': runtime['blob']['account_url'],
        'BlobContainer': 'ledger', 'StallMode': subject['stall_mode'],
        'MemoryLimitMib': str(subject['memory_limit_mib']),
        'ProcessLifetimeSeconds': '600' if role == 'producer' else '840',
        'PayloadBytes': '65536', 'RatePerSecond': '200', 'WindowSeconds': '120', 'WarmupCapSeconds': '45',
        'WindowDelaySeconds': '150', 'MemoryIntervalMs': '1000', 'PartitionCount': '32',
        'MaxJournalBytes': '67108864', 'MaxRecordBytes': '262144',
    }
    expected = {f'ProducerSubject__{name}': ('value', value) for name, value in plain.items()}
    expected['ProducerSubject__PodName'] = ('field', 'metadata.name')
    expected['ProducerSubject__PodUid'] = ('field', 'metadata.uid')
    return expected


def environment(container):
    return {e['name']: ('value', e['value']) if 'value' in e else ('field', e['valueFrom']['fieldRef']['fieldPath'])
            for e in container['env']}


def verify(document, values):
    jobs = jobs_of(document)
    assert len(jobs) == 1
    job = jobs[0]
    runtime = values['runtime']
    name = f"k03p-1-1-{runtime['phase'].lower()}-r{runtime['repeat']}-producer-subject"
    assert job['metadata']['name'] == name and job['metadata']['namespace'] == 'parchwell'
    spec = job['spec']
    assert {k: spec[k] for k in ('completions', 'parallelism', 'backoffLimit', 'podReplacementPolicy', 'activeDeadlineSeconds')} == {
        'completions': 1, 'parallelism': 1, 'backoffLimit': 0, 'podReplacementPolicy': 'Failed', 'activeDeadlineSeconds': 900}
    assert spec['template']['metadata']['labels']['azure.workload.identity/use'] == 'true'
    assert spec['template']['metadata']['labels']['parchwell.io/role'] == 'loadgen'
    pod = spec['template']['spec']
    assert pod['restartPolicy'] == 'Never' and pod['shareProcessNamespace'] is True
    assert pod['serviceAccountName'] == 'loadgen' and pod['automountServiceAccountToken'] is False
    assert pod['nodeSelector'] == {'workload': 'loadgen'}
    assert pod['tolerations'] == [{'key': 'workload', 'operator': 'Equal', 'value': 'loadgen', 'effect': 'NoSchedule'}]
    assert pod['securityContext'] == {'runAsUser': 1654, 'runAsGroup': 1654, 'fsGroup': 1654, 'runAsNonRoot': True,
                                      'seccompProfile': {'type': 'RuntimeDefault'}}
    assert pod['volumes'] == [{'name': 'work', 'emptyDir': {'sizeLimit': '1Gi'}}, {'name': 'tmp', 'emptyDir': {}}]
    publisher, producer = pod['containers']
    assert [publisher['name'], producer['name']] == ['publisher', 'producer']
    assert producer['command'] == ['/app/Parchwell.LoadGen'] and producer['args'] == ['--k03-producer']
    assert publisher['command'] == ['dotnet', '/app/Parchwell.LoadGen.dll'] and publisher['args'] == ['--k03-publisher']
    limit = f"{runtime['producer_subject']['memory_limit_mib']}Mi"
    assert publisher['resources'] == {'requests': {'cpu': '500m', 'memory': '1Gi'}, 'limits': {'cpu': '1', 'memory': '1Gi'}}
    assert producer['resources'] == {'requests': {'cpu': '1', 'memory': limit}, 'limits': {'cpu': '2', 'memory': limit}}
    for container, role in ((publisher, 'publisher'), (producer, 'producer')):
        assert container['image'] == runtime['loadgen_image']
        assert container['securityContext'] == {'allowPrivilegeEscalation': False, 'readOnlyRootFilesystem': True,
                                                'capabilities': {'drop': ['ALL']}}
        assert container['volumeMounts'] == [{'name': 'work', 'mountPath': '/work'}, {'name': 'tmp', 'mountPath': '/tmp'}]
        assert len(container['env']) == len(environment(container))
        assert environment(container) == expected_environment(values, role, name), role


def verify_judge(document, values):
    jobs = jobs_of(document)
    assert len(jobs) == 1
    job = jobs[0]
    runtime = values['runtime']
    name = f"k03p-1-1-{runtime['phase'].lower()}-judge"
    assert job['metadata']['name'] == name and job['metadata']['namespace'] == 'parchwell'
    spec = job['spec']
    assert {k: spec[k] for k in ('completions', 'parallelism', 'backoffLimit', 'activeDeadlineSeconds')} == {
        'completions': 1, 'parallelism': 1, 'backoffLimit': 0, 'activeDeadlineSeconds': 720}
    pod = spec['template']['spec']
    assert pod['serviceAccountName'] == 'verifier' and pod['nodeSelector'] == {'workload': 'workload'}
    assert pod['securityContext'] == {'runAsUser': 1654, 'runAsGroup': 1654, 'fsGroup': 1654, 'runAsNonRoot': True,
                                      'seccompProfile': {'type': 'RuntimeDefault'}}
    assert pod['volumes'] == [{'name': 'work', 'emptyDir': {'sizeLimit': '8Gi'}}, {'name': 'tmp', 'emptyDir': {}}]
    [container] = pod['containers']
    assert container['image'] == runtime['verifier_image'] and container['args'] == ['--producer-subject-judge']
    assert container['resources'] == {'requests': {'cpu': '1', 'memory': '2Gi'}, 'limits': {'cpu': '3', 'memory': '12Gi'}}
    assert container['securityContext'] == {'allowPrivilegeEscalation': False, 'readOnlyRootFilesystem': True,
                                            'capabilities': {'drop': ['ALL']}}
    names = [item['name'] for item in container['env']]
    assert len(names) == len(set(names))
    assert not [name for name in names if name.startswith(('NativeMonitoring__', 'PARCHWELL_'))]
    given = environment(container)
    assert given['ProducerSubjectJudge__RepeatEvidence'] == ('value', runtime['producer_subject_repeats'])
    assert given['ProducerSubjectJudge__JobName'] == ('value', name)


def heap_judge_case(configuration='C0'):
    """The judge Job of K03-heap-limit: K03-producer's, under its own scenario ID and run ID."""
    values = judge_case(configuration)
    values['scenario_id'] = 'K03-heap-limit'
    values['runtime']['run_id'] = 'k03-heap-limit-1-1'
    return values


def verify_heap_judge(configuration):
    """It differs from K03-producer's judge Job only in names and scenario ID."""
    values = heap_judge_case(configuration)
    other = judge_case(configuration)
    with tempfile.TemporaryDirectory() as temporary:
        mine = render(Path(temporary), 'heap-judge', values)
        theirs = render(Path(temporary), 'producer-judge', other)
    assert mine.returncode == theirs.returncode == 0, (mine.stderr, theirs.stderr)
    expected = theirs.stdout.replace(other['runtime']['run_id'], values['runtime']['run_id']).replace('K03-producer', 'K03-heap-limit')
    assert expected != theirs.stdout
    assert jobs_of(mine.stdout) == jobs_of(expected)
    assert jobs_of(mine.stdout)[0]['metadata']['name'] == f'k03-heap-limit-1-1-{configuration.lower()}-judge'


def heap_judge_refusals():
    values = heap_judge_case()
    values['runtime']['repeat'] = 1
    yield values
    values = heap_judge_case()
    values['runtime']['producer_subject'] = heap_case()['runtime']['producer_subject']
    yield values
    values = heap_judge_case()
    del values['runtime']['producer_subject_repeats']
    yield values
    values = heap_case()
    values['runtime']['producer_subject_repeats'] = judge_case()['runtime']['producer_subject_repeats']
    yield values


def judge_refusals():
    values = judge_case()
    del values['runtime']['producer_subject_repeats']
    yield values
    values = judge_case()
    values['runtime']['repeat'] = 1
    yield values
    values = case()
    values['runtime']['producer_subject_repeats'] = judge_case()['runtime']['producer_subject_repeats']
    yield values
    values = judge_case()
    values['scenario_id'] = 'K03'
    yield values
    values = judge_case()
    values['runtime']['producer_subject_repeats'] = 'x' * 16385
    yield values


def refusals():
    for limit in (255, 8193):
        yield case(limit=limit)
    values = case()
    values['runtime']['repeat'] = 6  # only K03-heap-limit counts past 5
    yield values
    for key in ('memory_limit_mib', 'stall_mode'):
        values = case()
        del values['runtime']['producer_subject'][key]
        yield values
    values = case()
    values['runtime']['producer_subject']['extra'] = 1
    yield values
    values = case()
    values['runtime']['producer_subject']['stall_mode'] = 'never'
    yield values
    values = case()
    values['scenario_id'] = 'K03'
    yield values
    values = case()
    values['runtime']['mode'] = 'loadgen'
    yield values
    values = case()
    del values['runtime']['producer_subject']
    yield values
    values = case()
    del values['runtime']['repeat']
    yield values
    values = case()
    values['runtime']['phase'] = 'C1'
    yield values
    yield case(configuration='C3')
    values = case()
    values['runtime']['bounds']['producer_subject']['RatePerSecond'] = 201
    yield values
    values = deepcopy(FIXTURE)
    values['runtime']['bounds'] = deepcopy(DEFAULTS)
    values['runtime']['producer_subject'] = {'memory_limit_mib': 512, 'stall_mode': 'after_warmup'}
    yield values


def main():
    with tempfile.TemporaryDirectory() as temporary:
        directory = Path(temporary)
        for index, (limit, stall_mode, configuration) in enumerate(
                (limit, stall_mode, configuration)
                for limit in (512, 4096) for stall_mode in ('after_warmup', 'from_start') for configuration in ('C0', 'C1')):
            values = case(limit, stall_mode, configuration)
            rendered = render(directory, f'subject-{index}', values)
            assert rendered.returncode == 0, rendered.stderr
            verify(rendered.stdout, values)
            output = directory / f'subject-{index}.rendered.yaml'
            output.write_text(rendered.stdout)
            checked = run(['bash', 'infra/scripts/lifecycle/kubeconform.sh', str(output)])
            assert checked.returncode == 0, checked.stdout + checked.stderr
        for limit in (256, 8192):
            rendered = render(directory, f'bound-{limit}', case(limit=limit))
            assert rendered.returncode == 0, (limit, rendered.stderr)
        for configuration in ('C0', 'C1'):
            values = judge_case(configuration)
            rendered = render(directory, f'judge-{configuration}', values)
            assert rendered.returncode == 0, rendered.stderr
            verify_judge(rendered.stdout, values)
            output = directory / f'judge-{configuration}.rendered.yaml'
            output.write_text(rendered.stdout)
            checked = run(['bash', 'infra/scripts/lifecycle/kubeconform.sh', str(output)])
            assert checked.returncode == 0, checked.stdout + checked.stderr
        for configuration in ('C0', 'C1'):
            verify_heap_judge(configuration)
        for index, values in enumerate((heap_case(), heap_case(percent=None), heap_case(queue=65536, percent=10),
                                        heap_case(queue=1048576, percent=90, repeat=31))):
            rendered = render(directory, f'heap-{index}', values)
            assert rendered.returncode == 0, (index, rendered.stderr)
            verify_heap(rendered.stdout, values)
            output = directory / f'heap-{index}.rendered.yaml'
            output.write_text(rendered.stdout)
            checked = run(['bash', 'infra/scripts/lifecycle/kubeconform.sh', str(output)])
            assert checked.returncode == 0, checked.stdout + checked.stderr
        for index, values in enumerate([*refusals(), *judge_refusals(), *heap_refusals(), *heap_judge_refusals()]):
            rendered = render(directory, f'refused-{index}', values)
            assert rendered.returncode != 0, index
            assert not rendered.stdout.strip(), index
    print('producer subject chart checks passed')


if __name__ == '__main__':
    main()
