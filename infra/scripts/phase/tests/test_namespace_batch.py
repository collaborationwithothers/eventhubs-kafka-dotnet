"""The D01 and D03 runner with a faked phase, client Job and Azure. Every value here is synthetic."""
import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import stat
import tempfile
import time
import unittest
from unittest.mock import patch

REPO = Path(__file__).resolve().parents[4]


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


batch = module('namespace_batch_tests', REPO / 'infra/scripts/phase/namespace_batch.py')
SHA = 'a' * 40
GUID = '11111111-2222-3333-4444-555555555555'
NAMESPACE = 'evhns-synthetic'
GROUP = 'rg-synthetic'
NAMESPACE_ID = f'/subscriptions/{GUID}/resourceGroups/{GROUP}/providers/Microsoft.EventHub/namespaces/{NAMESPACE}'
BASELINE = {'document-events': 32, 'document-state': 32, 'document-events-dlq': 4}
CALLS = batch.CALLS
REFUSED = 'ERROR: Forbidden({"error":{"code":"X","message":"m"}})'
NOT_SUPPORTED = {'code': -165, 'is_fatal': False, 'origin': 'local', 'reason': 'synthetic'}
CONFIGURATIONS = ('C0', 'C1', 'C2', 'C3', 'C4', 'C5')
ACCOUNTS = ('loadgen',) * 3 + ('probe',) * 3
RUN_ORDER = ('C2', 'C5', 'C3', 'C4', 'C0', 'C1')
DELIVERED = {'outcome': 'delivered', 'code': None, 'origin': None}
PRINCIPAL = 'synthetic-probe-principal'
OWNER = {'service_account': 'probe', 'role_definition_name': 'Azure Event Hubs Data Owner', 'scope': NAMESPACE_ID,
         'principal_id': PRINCIPAL}
SETUP = [('put', 'd01-partitions'), ('delete', 'd01-partitions')]


def error(code, origin='broker', reason='synthetic'):
    return {'code': code, 'is_fatal': False, 'origin': origin, 'reason': reason}


def slot(number, value):
    """One capture slot: None is a success, an error dict is an error, 'diagnostic' is an unfinished call."""
    base = {'repeat': number, 'terminal': True, 'diagnostics': [], 'result': 'success', 'error': None}
    if value == 'diagnostic':
        return {**base, 'terminal': False, 'diagnostics': ['admin_result_count'], 'result': None}
    return base if value is None else {**base, 'result': 'error', 'error': value}


class Azure:
    """The namespace as Azure holds it. A command may answer with a fixed reply, and then changes nothing."""

    def __init__(self):
        self.hubs = dict(BASELINE)
        self.replies = {}
        self.commands = []

    def send(self, method, name, body=None):
        self.commands.append((method, name))
        if (method, name) in self.replies:
            return self.replies[method, name]
        if method == 'delete':
            self.hubs.pop(name, None)
            return 0, b'', ''
        partitions = json.loads(body)['properties']['partitionCount']
        if sum(self.hubs.values()) + partitions > 200:
            return 1, b'', REFUSED
        self.hubs[name] = partitions
        return 0, json.dumps({'name': name, 'properties': {'partitionCount': partitions}}).encode(), ''

    def listing(self):
        return [{'name': name, 'partitions': partitions} for name, partitions in self.hubs.items()]


class Phase:
    def __init__(self, root, azure, clock):
        self.repo = REPO
        self.private, self.artifacts, self.candidates = root / 'private', root / 'artifacts', root / 'candidates'
        for directory in (self.private, self.artifacts, self.candidates):
            directory.mkdir()
        self.azure, self.clock = azure, clock
        self.command_deadline = None
        self.status = {}
        self.sleeps = []
        self.documents = {
            'phase.json': {'run_id': 'probe-synthetic', 'source_commit': SHA, 'run_kind': 'smoke'},
            'ephemeral-output.json': {'probe_v2_role_scope': {'value': {
                'namespace_id': NAMESPACE_ID, 'accounts': {'probe': {'principal_id': PRINCIPAL}}, 'assignments': {
                    'a': {'service_account': 'loadgen', 'role_definition_name': 'Azure Event Hubs Data Sender'},
                    'b': {'service_account': 'probe', 'role_definition_name': 'Azure Event Hubs Data Receiver'},
                    'c': dict(OWNER)}}}}}

    def read(self, name):
        return self.documents[name]

    def run(self, args, seconds, output=None, maximum=None):
        output.write_bytes(json.dumps(self.azure.listing()).encode())
        return 0

    def sleep(self, seconds):
        self.sleeps.append(seconds)
        self.clock[0] += seconds

    def state(self):
        return self.status

    def admission_allowed(self):
        return True


class Probe:
    """Stands in for ProbeV2: a D01 Job that may change the namespace, and the records it transfers."""

    def __init__(self, phase):
        self.p = phase
        self.admin_evidence = {}
        self.answers = {name: [NOT_SUPPORTED] * 5 for name in CONFIGURATIONS}
        self.controls = {name: None if name in ('C0', 'C1', 'C2') else dict(DELIVERED) for name in CONFIGURATIONS}
        self.apply_failed = set()
        self.offer = {'status': 'observed', 'metadata': {'min_version': 0, 'max_version': 9}, 'create_topics': None,
                      'create_partitions': None, 'describe_configs': None}
        self.during = {}
        self.jobs = []
        self.ended = {}
        self.not_started = set()
        self.failed_transfer = set()
        self.failed_cleanup = set()
        self.limit_evidence = {}
        # The limit Job: how it ends, the numbers it creates, and the numbers that Azure then lists.
        self.ended_by, self.created, self.listed = 'error', range(1, 98), None
        self.limit_line, self.limit_started, self.skipped = True, [], []
        # False is what a capture with an exit code of 1 leaves on the Job's record.
        self.limit_capture_complete = True

    def run_stage(self, item, configuration, stage, account, seconds, deadline, skip=None):
        if stage == 'limit':
            return self.run_limit(item, configuration, account, seconds, skip)
        record = {'job': f'probe-synthetic-d01-{configuration.lower()}-action', 'configuration': configuration,
                  'apply': None if configuration in self.not_started else int(configuration in self.apply_failed),
                  'outcome': 'apply_failed' if configuration in self.apply_failed else 'complete'}
        self.jobs.append((item, configuration, stage, account, seconds))
        self.during.get(configuration, lambda: None)()
        self.ended[configuration] = self.p.clock[0]
        return record

    def run_limit(self, item, configuration, account, seconds, skip):
        record = {'job': 'probe-synthetic-d01-c3-limit', 'configuration': configuration, 'stage': 'limit',
                  'apply': None, 'outcome': 'not_attempted'}
        if skip:
            self.skipped.append((configuration, skip))
            return record
        self.jobs.append((item, configuration, 'limit', account, seconds))
        self.during.get('limit', lambda: None)()
        listed = self.created if self.listed is None else self.listed
        self.p.azure.hubs.update({f'd01-limit-{number:03d}': 1 for number in listed})
        return {**record, 'apply': 0, 'outcome': 'complete'}

    def transfer(self, record):
        if record.get('stage') == 'limit':
            return self.transfer_limit(record)
        configuration = record['configuration']
        if configuration in self.failed_transfer | self.apply_failed:
            return False
        capture = {'repeats': [slot(number, value) for number, value in enumerate(self.answers[configuration], 1)]}
        self.admin_evidence[record['job']] = ({'offer': self.offer, 'control': self.controls[configuration]}, capture)
        record['capture_complete'] = configuration not in self.failed_cleanup
        return True


    def transfer_limit(self, record):
        if not self.limit_line:
            return False
        creates = [{'number': n, 'started_ms': n, 'ended_ms': n, 'result': 'created'} for n in self.created]
        error = None
        if self.ended_by in ('error', 'incomplete'):
            result = 'error' if self.ended_by == 'error' else 'incomplete'
            creates.append({'number': len(creates) + 1, 'started_ms': 0, 'ended_ms': 0, 'result': result})
        if self.ended_by == 'error':
            error = {'code': 44, 'origin': 'broker', 'reason': f'quota of {NAMESPACE} in {GROUP} {GUID}'}
        self.limit_evidence[record['job']] = ({'ended_by': self.ended_by, 'creates': creates, 'error': error}, {})
        record['capture_complete'] = self.limit_capture_complete
        return True


class NamespaceBatchTests(unittest.TestCase):
    def setUp(self):
        self.clock = [1000.0]
        patcher = patch.object(time, 'monotonic', side_effect=lambda: self.clock[0])
        patcher.start()
        self.addCleanup(patcher.stop)
        self.fresh()

    def fresh(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.azure = Azure()
        self.p = Phase(self.root, self.azure, self.clock)
        self.probe = Probe(self.p)
        self.subject = batch.NamespaceBatch(self.probe)
        self.subject.send = self.azure.send

    def run_items(self, items=('D01', 'D03'), seconds=14400):
        with contextlib.redirect_stdout(io.StringIO()):
            code = self.subject.run(list(items), self.clock[0] + seconds)
        return code

    def outcome(self, item, directory=None):
        return json.loads(((directory or self.p.artifacts) / f'{item.lower()}-outcome.json').read_text())

    def record(self, label):
        return json.loads((self.p.artifacts / f'namespace-state-{label}.json').read_text())

    def records(self):
        return sorted((self.record(path.stem.removeprefix('namespace-state-')) for path in
                       self.p.artifacts.glob('namespace-state-*.json')), key=lambda value: value['observed_unix_ms'])

    def test_d01_runs_in_order_and_records_state(self):
        with self.subTest('unchanged namespace'):
            self.assertEqual(0, self.run_items())
            self.assertEqual({'d01-c0-before': (3, 68), 'd01-c0-after': (3, 68), 'd01-c1-before': (4, 69),
                              'd01-c1-after': (4, 69), 'd01-c2-before': (3, 68), 'd01-c2-after': (3, 68),
                              'd01-c3-before': (3, 68), 'd01-c3-after': (3, 68), 'd01-c4-before': (4, 69),
                              'd01-c4-after': (4, 69), 'd01-c5-before': (3, 68), 'd01-c5-after': (3, 68),
                              'd01-end': (3, 68), 'd03-r1-start': (3, 68), 'd03-r1-full': (5, 200),
                              'd03-r1-after': (5, 200), 'd03-r1-clean': (3, 68)},
                             {value['label']: (value['expected']['event_hub_count'], value['expected']['partition_count'])
                              for value in self.records()})
            self.assertEqual([('D01', c, 'action', ACCOUNTS[CONFIGURATIONS.index(c)], 900) for c in RUN_ORDER],
                             self.probe.jobs)
            self.assertEqual(SETUP * 2 + [('put', 'd03-r1-a'),
                              ('put', 'd03-r1-b'), ('put', 'd03-r1-c'), ('delete', 'd03-r1-c'), ('delete', 'd03-r1-b'),
                              ('delete', 'd03-r1-a')], self.azure.commands)
            d01 = self.outcome('D01')
            self.assertEqual((True, [], 'not_needed', False, 'loadgen', ['Azure Event Hubs Data Sender']),
                             tuple(d01[key] for key in ('complete', 'reasons', 'permission_answer', 'security_finding',
                                                        'identity', 'roles')))
            self.assertEqual((3, ['Azure Event Hubs Data Owner', 'Azure Event Hubs Data Receiver']),
                             (d01['schema_version'], d01['probe_roles']))
            self.assertEqual((list(RUN_ORDER), None), (d01['run_order'], d01['limit_check']))
            self.assertEqual(list(ACCOUNTS), [value['identity'] for value in d01['configurations']])
            self.assertEqual([None] * 3 + [DELIVERED] * 3, [value['control'] for value in d01['configurations']])
            self.assertEqual([{'call': call, 'answer': 'no_effect'} for call in CALLS], d01['permissions'])
            self.assertEqual((1, 'accepted', 'accepted'), (self.outcome('D03')['schema_version'], d01['setup']['outcome'],
                                                           d01['probe_setup']['outcome']))
        for name, arrange, reason, jobs in (
                ('c1-before stuck', lambda: self.azure.replies.update({('put', 'd01-partitions'): (
                    0, b'{"name":"d01-partitions","properties":{"partitionCount":1}}', '')}), 'starting_state', ['C2', 'C5', 'C3']),
                ('setup refused', lambda: self.azure.replies.update({('put', 'd01-partitions'): (1, b'', REFUSED)}),
                 'target_setup_failed', ['C2', 'C5', 'C3'])):
            with self.subTest(name):
                self.fresh()
                arrange()
                self.assertEqual(1, self.run_items())
                d01, cycle = self.outcome('D01'), self.outcome('D03')['cycles'][0]
                self.assertEqual(jobs, [job[1] for job in self.probe.jobs])
                self.assertEqual([reason], d01['reasons'])
                self.assertEqual([('not_supported' if name in jobs else 'not_attempted') for name in CONFIGURATIONS],
                                 [value['answer'] for value in d01['configurations']])
                self.assertEqual(('incomplete', [reason], []), (cycle['status'], cycle['reasons'], cycle['deletes']))
                self.assertNotIn(('put', 'd03-r1-a'), self.azure.commands)
        with self.subTest('second setup refused'):
            self.fresh()
            self.probe.during['C0'] = lambda: self.azure.replies.update({('put', 'd01-partitions'): (1, b'', REFUSED)})
            self.assertEqual(1, self.run_items(['D01']))
            d01 = self.outcome('D01')
            self.assertEqual(list(RUN_ORDER[:5]), [job[1] for job in self.probe.jobs])
            self.assertEqual(['target_setup_failed'], d01['reasons'])
            self.assertEqual(['not_supported', 'not_attempted'] + ['not_supported'] * 4,
                             [value['answer'] for value in d01['configurations']])
            self.assertEqual(('refused', 'accepted'), (d01['setup']['outcome'], d01['probe_setup']['outcome']))
        with self.subTest('end not clean'):
            self.fresh()
            # The last call leaves a hub behind, and Azure accepts its delete without removing it.
            self.probe.during['C1'] = lambda: self.azure.hubs.update({'d01-create-r1': 1})
            self.azure.replies['delete', 'd01-create-r1'] = (0, b'', '')
            self.assertEqual(1, self.run_items())
            d01, cycle = self.outcome('D01'), self.outcome('D03')['cycles'][0]
            self.assertEqual((False, ['not_clean']), (d01['complete'], d01['reasons']))
            self.assertEqual((4, 69), (self.record('d01-end')['event_hub_count'], self.record('d01-end')['partition_count']))
            self.assertEqual(['starting_state'], cycle['reasons'])
            self.assertNotIn(('put', 'd03-r1-a'), self.azure.commands)

    def test_setup_and_delete_causes_are_recorded(self):
        refused = {'outcome': 'refused', 'status_text': 'Forbidden', 'code': 'X', 'message': 'm'}
        self.azure.replies['put', 'd01-partitions'] = (1, b'', REFUSED)
        self.run_items(['D01'])
        self.assertEqual({'name': 'd01-partitions', 'partitions': 1, **refused}, self.outcome('D01')['probe_setup'])
        self.fresh()
        self.azure.replies['delete', 'd01-partitions'] = (1, b'', REFUSED)
        self.run_items(['D01'])
        self.assertEqual([{'name': 'd01-partitions', 'partitions': None, **refused}], self.outcome('D01')['deletes'])
        self.fresh()
        self.azure.replies['put', 'd01-partitions'] = (124, b'', REFUSED)
        self.run_items(['D01'])
        self.assertEqual({'name': 'd01-partitions', 'partitions': 1, 'outcome': 'no_answer', 'status_text': None,
                          'code': None, 'message': None}, self.outcome('D01')['probe_setup'])

    def test_skipped_parts_have_fixed_values(self):
        self.azure.hubs['d01-partitions'] = 1
        self.assertEqual(1, self.run_items())
        d01, d03 = self.outcome('D01'), self.outcome('D03')
        self.assertEqual('mismatched', d01['configurations'][2]['before']['status'])
        repeats = [{'repeat': n, 'answer': 'not_attempted', 'code': None, 'origin': None, 'reason': None} for n in range(1, 6)]
        for index, configuration in enumerate(d01['configurations']):
            self.assertEqual({'configuration_id': f'C{index}', 'call': CALLS[index % 3], 'offered': None,
                              'identity': ACCOUNTS[index], 'control': None,
                              'target': ('d01-create', 'd01-partitions', 'document-events')[index % 3],
                              'answer': 'not_attempted', 'changed': None, 'listing_disagrees': None,
                              'before': {'label': f'd01-c{index}-before', 'status': 'mismatched' if index == 2 else 'not_taken'},
                              'after': {'label': f'd01-c{index}-after', 'status': 'not_taken'}, 'repeats': repeats},
                             configuration)
        not_made = {'outcome': 'not_made', 'status_text': None, 'code': None, 'message': None}
        self.assertEqual(6, len(d01['configurations']))
        self.assertEqual({'name': 'd01-partitions', 'partitions': 1, **not_made}, d01['setup'])
        self.assertEqual(d01['setup'], d01['probe_setup'])
        self.assertEqual([{'call': call, 'answer': 'incomplete'} for call in CALLS], d01['permissions'])
        self.assertEqual(('incomplete', [], False), (d01['permission_answer'], d01['deletes'], d01['security_finding']))
        self.assertEqual({'cycle': 1, 'status': 'incomplete', 'reasons': ['starting_state'],
                          'fill': [{'name': 'd03-r1-a', 'partitions': 100, **not_made},
                                   {'name': 'd03-r1-b', 'partitions': 32, **not_made}],
                          'attempt': {'name': 'd03-r1-c', 'partitions': 1, **not_made}, 'deletes': [],
                          **{key: {'label': f'd03-r1-{key}', 'status': 'not_taken'}
                             for key in ('start', 'full', 'after', 'clean')}}, d03['cycles'][0])
        self.fresh()
        self.azure.replies['put', 'd03-r1-a'] = (1, b'', REFUSED)
        self.run_items(['D03'])
        cycle = self.outcome('D03')['cycles'][0]
        self.assertEqual(['refused', 'not_made'], [value['outcome'] for value in cycle['fill']])
        for items in (['D01'], ['D03'], ['D01', 'D03']):
            with self.subTest(items=items):
                self.fresh()
                self.run_items(items)
                expected = [f'{item.lower()}-outcome.json' for item in items]
                for directory in (self.p.artifacts, self.p.candidates):
                    self.assertEqual(expected, sorted(path.name for path in directory.glob('*-outcome.json')))
                for name in expected:
                    self.assertEqual((self.p.artifacts / name).read_bytes(), (self.p.candidates / name).read_bytes())

    def test_after_listing_waits(self):
        taken = {}
        observe = self.subject.observe

        def timed(label, *args, **kwargs):
            taken[label] = self.clock[0]
            if label == 'd03-r1-full':
                taken['filled'] = self.clock[0]
            return observe(label, *args, **kwargs)

        send = self.azure.send

        def sent(method, name, body=None):
            if name == 'd03-r1-c' and method == 'put':
                taken['attempt'] = self.clock[0]
            return send(method, name, body)

        self.subject.observe, self.subject.send = timed, sent
        self.assertEqual(0, self.run_items())
        for configuration in CONFIGURATIONS:
            label = f'd01-{configuration.lower()}-after'
            self.assertEqual(60, taken[label] - self.probe.ended[configuration])
        self.assertEqual(60, taken['d03-r1-after'] - taken['attempt'])

    def test_listing_must_agree_with_answers(self):
        def repeats(*succeeded):
            return [{'repeat': n, 'answer': 'succeeded' if n in succeeded else 'other_error'} for n in range(1, 6)]

        def hubs(**values):
            return [{'name': name.replace('_', '-'), 'partitions': partitions} for name, partitions in values.items()]

        for name, index, answers, listed, changed, expected in (
                ('listed', 0, repeats(2), hubs(d01_create_r2=1), True, False),
                ('not listed', 0, repeats(2), [], False, True),
                ('another one listed', 0, repeats(2), hubs(d01_create_r3=1), True, True),
                ('partitions match', 1, repeats(1, 2, 3), hubs(d01_partitions=4), True, False),
                ('partitions behind', 1, repeats(1, 2, 3), hubs(d01_partitions=3), True, True),
                ('none succeeded', 1, repeats(), hubs(d01_partitions=1), False, False),
                ('hub gone', 1, repeats(), [], True, True),
                ('config read changed', 2, repeats(), hubs(other=1), True, True)):
            with self.subTest(name):
                self.assertIs(expected, batch.listing_disagrees(index, answers, listed, changed))
        with self.subTest('incomplete listing'):
            self.p.run = lambda args, seconds, output=None, maximum=None: (
                1 if self.probe.jobs else output.write_bytes(json.dumps(self.azure.listing()).encode()) and 0)
            self.run_items(['D01'])
            first = self.outcome('D01')['configurations'][2]
            self.assertEqual(('incomplete', None, None), (first['after']['status'], first['changed'], first['listing_disagrees']))
            self.assertFalse(self.outcome('D01')['complete'])

    def test_answer_tables(self):
        for value, expected in ((None, 'succeeded'), (error(-165, 'local'), 'not_supported'), (error(35), 'not_supported'),
                                (error(29), 'not_allowed'), (error(31), 'not_allowed'), (error(-185, 'local'), 'no_answer'),
                                (error(-195, 'local'), 'no_answer'),
                                (error(-185, 'construction'), 'no_answer'), (error(42), 'other_error'), ('diagnostic', 'incomplete')):
            with self.subTest(value=value):
                self.assertEqual(expected, batch.repeat_answer(slot(1, value)))
        with self.subTest('no terminal result'):
            self.assertEqual('incomplete', batch.repeat_answer({**slot(1, None), 'terminal': False}))

        def answer(offered, *values, started=True):
            repeats = [batch.repeat_entry(n, batch.repeat_answer(slot(n, value)), value if isinstance(value, dict) else None)
                       for n, value in enumerate(values, 1)]
            return batch.configuration_answer(started, offered, repeats)

        unsupported, timeout, denied = error(-165, 'local'), error(-185, 'local'), error(29)
        for name, offered, values, expected in (
                ('all succeeded', True, [None] * 5, ('succeeded', False)),
                ('all denied', True, [denied] * 5, ('not_allowed', False)),
                ('one differs', True, [denied] * 4 + [None], ('mixed', False)),
                ('other codes', True, [denied] * 4 + [error(31)], ('mixed', False)),
                ('timeouts, not offered', False, [timeout] * 5, ('not_supported', False)),
                ('timeouts, offered', True, [timeout] * 5, ('no_answer', False)),
                ('timeouts, offer unknown', None, [timeout] * 5, ('no_answer', False)),
                ('unsupported, offered', True, [unsupported] * 5, ('mixed', True)),
                ('two unsupported codes', None, [unsupported] * 4 + [error(35)], ('not_supported', False)),
                ('success, not offered', False, [unsupported] * 4 + [None], ('mixed', True)),
                ('denied, not offered', False, [denied] * 5, ('mixed', True)),
                ('other error, not offered', False, [error(42)] * 5, ('mixed', True)),
                ('one diagnostic', True, [None] * 4 + ['diagnostic'], ('incomplete', False))):
            with self.subTest(name):
                self.assertEqual(expected, answer(offered, *values))
        self.assertEqual(('not_attempted', False), answer(None, *[None] * 5, started=False))
        with self.subTest('through a run'):
            self.probe.offer = {'status': 'not_observed', 'metadata': None, 'create_topics': None,
                                'create_partitions': None, 'describe_configs': None}
            self.probe.answers = {name: [timeout] * 5 for name in CONFIGURATIONS}
            self.run_items(['D01'])
            self.assertEqual([(None, 'no_answer')] * 6, [(value['offered'], value['answer'])
                                                          for value in self.outcome('D01')['configurations']])
            self.fresh()
            self.probe.offer['create_topics'] = {'min_version': 0, 'max_version': 4}
            self.probe.failed_transfer.add('C1')
            self.probe.not_started.add('C2')
            self.assertEqual(1, self.run_items(['D01']))
            configurations = self.outcome('D01')['configurations']
            self.assertEqual([(True, 'mixed'), (None, 'incomplete'), (None, 'not_attempted'), (True, 'mixed'),
                              (False, 'not_supported'), (False, 'not_supported')],
                             [(value['offered'], value['answer']) for value in configurations])
            self.assertEqual(['offer_disagrees'], self.outcome('D01')['reasons'])
            self.assertEqual('not_taken', configurations[2]['after']['status'])
            self.assertIn(('delete', 'd01-partitions'), self.azure.commands)

    def test_an_incomplete_capture_is_not_judged(self):
        self.probe.failed_cleanup.add('C0')
        self.probe.answers['C0'] = [None] * 5
        self.probe.offer['create_topics'] = {'min_version': 0, 'max_version': 4}
        self.assertEqual(1, self.run_items(['D01']))
        d01 = self.outcome('D01')
        first = d01['configurations'][0]
        self.assertEqual((False, 'incomplete', None, ['incomplete'] * 5),
                         (d01['complete'], first['answer'], first['offered'], [value['answer'] for value in first['repeats']]))

    def test_permission_answer_order(self):
        for answers, expected in ((['not_supported'] * 3, 'not_needed'),
                                  (['not_allowed', 'no_answer', 'not_supported'], 'matters'),
                                  (['other_error', 'not_supported', 'not_supported'], 'unclear'),
                                  (['mixed', 'not_supported', 'not_supported'], 'unclear'),
                                  (['incomplete', 'not_allowed', 'not_supported'], 'incomplete'),
                                  (['not_attempted', 'not_supported', 'not_supported'], 'incomplete')):
            with self.subTest(answers=answers):
                self.assertEqual(expected, batch.permission_answer(answers))
        self.probe.answers['C2'] = [None] * 5
        self.probe.offer['describe_configs'] = {'min_version': 0, 'max_version': 4}
        self.assertEqual(0, self.run_items(['D01']))
        d01 = self.outcome('D01')
        self.assertEqual(('not_needed', False), (d01['permission_answer'], d01['security_finding']))

    def test_d03_cycle(self):
        def cycle(arrange=lambda: None):
            self.fresh()
            arrange()
            code = self.run_items(['D03'])
            return code, self.outcome('D03')['cycles'][0]

        def reply(method, name, value):
            return lambda: self.azure.replies.update({(method, name): value})

        accepted = (0, b'{"name":"d03-r1-c","properties":{"partitionCount":1}}', '')

        def add_c():
            send = self.azure.send

            def adding(method, name, body=None):
                if (method, name) == ('put', 'd03-r1-c'):
                    self.azure.commands.append((method, name))
                    self.azure.hubs[name] = 1
                    return accepted
                return send(method, name, body)
            self.subject.send = adding

        def late_hub():
            send = self.azure.send

            def adding(method, name, body=None):
                result = send(method, name, body)
                if name == 'd03-r1-c' and method == 'put':
                    self.azure.hubs[name] = 1
                return result
            self.subject.send = adding

        def stuck():
            self.azure.replies['delete', 'd03-r1-a'] = (0, b'', '')

        def short_fill():
            self.azure.replies['put', 'd03-r1-b'] = (0, b'{"name":"d03-r1-b","properties":{"partitionCount":32}}', '')
            send = self.azure.send

            def one_short(method, name, body=None):
                result = send(method, name, body)
                if name == 'd03-r1-b' and method == 'put':
                    self.azure.hubs[name] = 31
                return result
            self.subject.send = one_short

        deletes = ['d03-r1-c', 'd03-r1-b', 'd03-r1-a']
        for name, arrange, status, reasons, attempted, after, deleted in (
                ('refused', lambda: None, 'complete', [], 'refused', (5, 200), deletes),
                ('accepted', add_c, 'complete', [], 'accepted', (6, 201), deletes),
                ('time limit', reply('put', 'd03-r1-c', (124, b'', '')), 'incomplete', ['attempt_unanswered'],
                 'no_answer', (5, 200), deletes),
                ('second fill refused', reply('put', 'd03-r1-b', (1, b'', REFUSED)), 'incomplete', ['fill_failed'],
                 'not_made', None, ['d03-r1-b', 'd03-r1-a']),
                ('full at 199', short_fill, 'incomplete', ['not_full'], 'not_made', None, ['d03-r1-b', 'd03-r1-a']),
                ('refused but listed', late_hub, 'incomplete', ['after_unexpected'], 'refused', (6, 201), deletes),
                ('delete ignored', stuck, 'incomplete', ['not_clean'], 'refused', (5, 200), deletes)):
            with self.subTest(name):
                code, value = cycle(arrange)
                self.assertEqual((int(status != 'complete'), status, reasons, attempted),
                                 (code, value['status'], value['reasons'], value['attempt']['outcome']))
                self.assertEqual(deleted, [entry['name'] for entry in value['deletes']])
                self.assertEqual(int(attempted != 'not_made'), self.azure.commands.count(('put', 'd03-r1-c')))
                if after is None:
                    self.assertEqual('not_taken', value['after']['status'])
                else:
                    record = self.record('d03-r1-after')
                    self.assertEqual(after, (record['event_hub_count'], record['partition_count']))
                top = self.outcome('D03')
                self.assertEqual((status == 'complete', reasons), (top['complete'], top['reasons']))
        with self.subTest('refusal text'):
            _, value = cycle()
            self.assertEqual(('Forbidden', 'X', 'm'), tuple(value['attempt'][key] for key in ('status_text', 'code', 'message')))

    def test_refusal_text_forms(self):
        for text, expected in (
                ('ERROR: Forbidden({"error":{"code":"X","message":"m"}})', ('Forbidden', 'X', 'm')),
                ('ERROR: Bad Request({"Message":"m"})', ('Bad Request', None, None)),
                ('ERROR: Conflict(<html>(x)</html>)', ('Conflict', None, None)),
                ('ERROR: Too Many Requests({"error":{"code":"T","message":"wait"}})\n', ('Too Many Requests', 'T', 'wait')),
                ('ERROR: Please run az login to setup account.', None),
                ("ERROR: ('Connection aborted.', RemoteDisconnected('no response'))", None),
                ('', None)):
            with self.subTest(text=text):
                self.assertEqual(expected, batch.refusal(text))
                self.fresh()
                self.azure.replies['put', 'd03-r1-c'] = (1, b'', text)
                self.run_items(['D03'])
                entry = self.outcome('D03')['cycles'][0]['attempt']
                self.assertEqual(('refused', *expected) if expected else ('no_answer', None, None, None),
                                 tuple(entry[key] for key in ('outcome', 'status_text', 'code', 'message')))

    def test_only_test_hubs_are_deleted(self):
        with self.subTest('a call created a hub'):
            self.probe.during['C0'] = lambda: self.azure.hubs.update({'d01-create-r1': 1})
            self.probe.answers['C0'] = [None] + [NOT_SUPPORTED] * 4
            self.probe.offer['create_topics'] = {'min_version': 0, 'max_version': 4}
            self.assertEqual(1, self.run_items(['D01']))
            self.assertEqual(SETUP + [('delete', 'd01-create-r1')] + SETUP, self.azure.commands)
            d01 = self.outcome('D01')
            self.assertEqual((True, True, False), (d01['security_finding'], d01['configurations'][0]['changed'],
                                                   d01['configurations'][0]['listing_disagrees']))
        for name, known in (('d01-limit-001', True), ('d01-limit-133', True), ('d01-limit-134', False),
                            ('d01-limit-1', False), ('d03-r5-c', True), ('d03-r6-a', False)):
            with self.subTest(name):
                self.fresh()
                self.subject.check_hubs([{'name': hub} for hub in (*BASELINE, name)])
                self.assertIs(not known, self.subject.unexpected)
        for name, change in (('another hub', lambda: self.azure.hubs.update({'other': 1})),
                             ('a baseline hub missing', lambda: self.azure.hubs.pop('document-events'))):
            with self.subTest(name):
                self.fresh()
                self.probe.during['C2'] = change
                self.assertEqual(1, self.run_items())
                self.assertEqual([], self.azure.commands)
                self.assertEqual(['unexpected_hub'], self.outcome('D01')['reasons'])
                self.assertEqual(['unexpected_hub'], self.outcome('D03')['cycles'][0]['reasons'])

    def test_a_changed_listing_alone_is_a_security_finding(self):
        self.probe.during['C0'] = lambda: self.azure.hubs.update({'d01-create-r1': 1})
        self.probe.answers['C0'] = [error(-185, 'local')] * 5
        self.assertEqual(1, self.run_items(['D01']))
        d01 = self.outcome('D01')
        self.assertEqual((True, True, True), (d01['security_finding'], d01['configurations'][0]['changed'],
                                              d01['configurations'][0]['listing_disagrees']))

    def test_an_unexpected_hub_stops_every_later_create_and_delete(self):
        def on_observe(label):
            observe = self.subject.observe

            def changed(current, *args, **kwargs):
                if current == label:
                    self.azure.hubs['other'] = 1
                return observe(current, *args, **kwargs)
            self.subject.observe = changed

        fills = [('put', 'd03-r1-a'), ('put', 'd03-r1-b')]
        for label, item, commands in (('d01-c2-before', 'D01', []),
                                      ('d01-end', 'D01', SETUP * 2),
                                      ('d03-r1-start', 'D03', []), ('d03-r1-full', 'D03', fills),
                                      ('d03-r1-after', 'D03', fills + [('put', 'd03-r1-c')]),
                                      ('d03-r1-clean', 'D03', fills + [('put', 'd03-r1-c'), ('delete', 'd03-r1-c'),
                                                                       ('delete', 'd03-r1-b'), ('delete', 'd03-r1-a')])):
            with self.subTest(label):
                self.fresh()
                on_observe(label)
                self.assertEqual(1, self.run_items([item]))
                self.assertEqual(commands, self.azure.commands)
                outcome = self.outcome(item)
                reasons = outcome['reasons'] if item == 'D01' else outcome['cycles'][0]['reasons']
                self.assertIn('unexpected_hub', reasons)

    def test_an_unexpected_hub_in_an_earlier_listing_of_a_wait_still_stops(self):
        for name, first in (('an unknown hub', {**BASELINE, 'other': 1}),
                            ('a baseline hub missing', {'document-events': 32, 'document-state': 32})):
            with self.subTest(name):
                self.fresh()
                listings = [first]

                def run(args, seconds, output=None, maximum=None):
                    hubs = listings.pop() if listings else self.azure.hubs
                    output.write_bytes(json.dumps([{'name': n, 'partitions': p} for n, p in hubs.items()]).encode())
                    return 0

                self.p.run = run
                self.assertEqual(1, self.run_items(['D03']))
                self.assertEqual('matched', self.record('d03-r1-start')['status'])
                self.assertEqual([], self.azure.commands)
                self.assertEqual(['unexpected_hub'], self.outcome('D03')['cycles'][0]['reasons'])

    def test_a_create_is_accepted_only_with_its_name_and_count(self):
        for name, body, expected in (
                ('exact', b'{"name":"d03-r1-c","properties":{"partitionCount":1}}', 'accepted'),
                ('another name', b'{"name":"d03-r1-b","properties":{"partitionCount":1}}', 'no_answer'),
                ('another count', b'{"name":"d03-r1-c","properties":{"partitionCount":2}}', 'no_answer'),
                ('not JSON', b'accepted', 'no_answer'), ('empty', b'', 'no_answer')):
            with self.subTest(name):
                self.fresh()
                self.azure.replies['put', 'd03-r1-c'] = (0, body, '')
                self.run_items(['D03'])
                self.assertEqual(expected, self.outcome('D03')['cycles'][0]['attempt']['outcome'])

    def test_waits_and_limits_are_fixed(self):
        waits = {}
        observe = batch.state.NamespaceState.observe

        def recorded(instance, label, hubs, partitions, wait_seconds=0):
            waits[label] = wait_seconds
            return observe(instance, label, hubs, partitions, wait_seconds)

        with patch.object(batch.state.NamespaceState, 'observe', recorded):
            self.run_items()
        self.assertEqual({label: 0 if label.endswith('-after') and label.startswith('d01') else 120 for label in waits}, waits)
        self.assertEqual(17, len(waits))
        self.assertEqual((60, 65536), (batch.AZ_SECONDS, batch.PRIVATE_BYTES))

    def test_a_missing_after_listing_leaves_d01_incomplete(self):
        def list_fails_after_the_last_call(args, seconds, output=None, maximum=None):
            if 'C2' in self.probe.ended and not (self.p.artifacts / 'namespace-state-d01-c2-after.json').exists():
                return 1
            output.write_bytes(json.dumps(self.azure.listing()).encode())
            return 0

        self.p.run = list_fails_after_the_last_call
        self.assertEqual(1, self.run_items(['D01']))
        d01 = self.outcome('D01')
        self.assertEqual(['incomplete', 'matched', 'matched', 'matched'],
                         [value['after']['status'] for value in d01['configurations'][2:]])
        self.assertEqual('matched', self.record('d01-end')['status'])
        self.assertFalse(d01['complete'])

    def test_safety_stop_ends_every_later_part(self):
        self.probe.during['C2'] = lambda: self.p.status.update(safety_stop=True)
        self.assertEqual(1, self.run_items())
        self.assertEqual(['C2'], [job[1] for job in self.probe.jobs])
        self.assertEqual([], self.azure.commands)
        self.assertEqual(['safety_stop'], self.outcome('D01')['reasons'])
        self.assertEqual(['safety_stop'], self.outcome('D03')['cycles'][0]['reasons'])

    def test_parts_start_only_with_time_left(self):
        for item, seconds, starts in (('D01', 8939, False), ('D01', 8940, True), ('D03', 1139, False), ('D03', 1140, True)):
            with self.subTest(item=item, seconds=seconds):
                self.fresh()
                self.run_items([item], seconds)
                outcome = self.outcome(item)
                reasons = outcome['reasons'] if item == 'D01' else outcome['cycles'][0]['reasons']
                self.assertEqual([] if starts else ['start_cap'], reasons)
                self.assertEqual(starts, bool(self.azure.commands))

    def test_the_grant_is_checked_before_any_job(self):
        def assign(*owners):
            assignments = self.p.documents['ephemeral-output.json']['probe_v2_role_scope']['value']['assignments']
            del assignments['c']
            assignments.update({f'owner{n}': owner for n, owner in enumerate(owners)})

        for name, owners, seconds in (
                ('none', (), 14400), ('two', (OWNER, OWNER), 14400),
                ('for loadgen', ({**OWNER, 'service_account': 'loadgen'},), 14400),
                ('at one event hub', ({**OWNER, 'scope': NAMESPACE_ID + '/eventhubs/document-events'},), 14400),
                ('another principal', ({**OWNER, 'principal_id': 'other'},), 14400),
                # The grant is checked before the time, so this run gives no start_cap.
                ('none, too late', (), 8939)):
            with self.subTest(name):
                self.fresh()
                assign(*owners)
                self.assertEqual(1, self.run_items(seconds=seconds))
                self.assertEqual(([], []), (self.probe.jobs, self.azure.commands))
                self.assertEqual(['grant_missing'], self.outcome('D01')['reasons'])
                self.assertEqual(['grant_missing'], self.outcome('D03')['cycles'][0]['reasons'])
        with self.subTest('the right one'):
            self.fresh()
            assign(dict(OWNER))
            self.assertEqual(0, self.run_items())
            self.assertEqual(6, len(self.probe.jobs))

    def test_probe_changes_are_not_a_security_finding(self):
        events = []
        send, observe = self.azure.send, self.subject.observe
        hubs = [f'd01-create-r{n}' for n in range(1, 6)]
        self.probe.offer.update({call: {'min_version': 0, 'max_version': 4} for call in CALLS})
        self.probe.during['C3'] = lambda: self.azure.hubs.update(dict.fromkeys(hubs, 1))
        self.probe.during['C4'] = lambda: self.azure.hubs.update({'d01-partitions': 6})
        self.probe.during['C5'] = lambda: self.azure.hubs.update({'d01-create-r1': 1})
        self.probe.answers.update(C3=[None] * 5, C4=[None] * 5)
        self.subject.send = lambda method, name, body=None: (events.append((method, name)), send(method, name, body))[1]
        self.subject.observe = lambda label, *a, **k: (events.append(label), observe(label, *a, **k))[1]
        self.run_items(['D01'])
        d01 = self.outcome('D01')
        third, fourth, fifth = d01['configurations'][3:]
        self.assertEqual((False, False, False, True), (d01['security_finding'], third['listing_disagrees'],
                                                       fourth['listing_disagrees'], fifth['listing_disagrees']))
        self.assertEqual([('delete', hub) for hub in hubs],
                         events[events.index('d01-c3-after') + 1:events.index(('put', 'd01-partitions'), events.index('d01-c3-after'))])
        self.assertEqual([('delete', 'd01-partitions')],
                         events[events.index('d01-c4-after') + 1:events.index('d01-c0-before')])
        self.fresh()
        self.probe.during['C0'] = lambda: self.azure.hubs.update({'d01-create-r1': 1})
        self.run_items(['D01'])
        self.assertTrue(self.outcome('D01')['security_finding'])

    def batch_run(self, items=('D01', 'D03'), seconds=14400):
        """Run a batch in which probe's CreateTopics and CreatePartitions succeed, as in the smoke."""
        self.p.documents['phase.json']['run_kind'] = 'batch'
        self.probe.offer.update({call: {'min_version': 0, 'max_version': 4} for call in CALLS})
        hubs = [f'd01-create-r{n}' for n in range(1, 6)]
        self.probe.during.setdefault('C3', lambda: self.azure.hubs.update(dict.fromkeys(hubs, 1)))
        self.probe.during.setdefault('C4', lambda: self.azure.hubs.update({'d01-partitions': 6}))
        self.probe.answers.setdefault('C3', None)
        if self.probe.answers['C3'] == [NOT_SUPPORTED] * 5:
            self.probe.answers['C3'] = [None] * 5
        self.probe.answers['C4'] = [None] * 5
        return self.run_items(items, seconds)

    def test_d01_waits_for_the_role_before_c3(self):
        for job_seconds, waited in ((0, [600 - 2 * 60]), (400, [])):
            with self.subTest(job_seconds=job_seconds):
                self.fresh()
                started = []

                def took(name, seconds=job_seconds):
                    def run():
                        started.append((name, self.clock[0]))
                        self.clock[0] += seconds
                    return run

                self.probe.during.update({name: took(name) for name in CONFIGURATIONS})
                began = self.clock[0]
                self.run_items(['D01'])
                self.assertEqual(list(RUN_ORDER), [name for name, _ in started])
                third = dict(started)['C3'] - began
                self.assertGreaterEqual(third, 600)
                self.assertEqual(waited, [seconds for seconds in self.p.sleeps if seconds != 60])
                if job_seconds == 0:
                    self.assertEqual(600, third)

    def test_late_loadgen_change_is_a_finding(self):
        hubs = [f'd01-create-r{n}' for n in range(1, 6)]
        self.probe.offer.update({call: {'min_version': 0, 'max_version': 4} for call in CALLS})
        self.probe.during['C3'] = lambda: self.azure.hubs.update(dict.fromkeys(hubs, 1))
        self.probe.answers['C3'] = [None] * 5
        self.probe.during['C0'] = lambda: self.azure.hubs.update({'d01-create-r1': 1})
        self.assertEqual(1, self.run_items(['D01']))
        self.assertTrue(self.outcome('D01')['security_finding'])

    def test_d03_batch_runs_five_cycles(self):
        def cycles(arrange=lambda: None, kind='batch'):
            self.fresh()
            self.p.documents['phase.json']['run_kind'] = kind
            arrange()
            code = self.run_items(['D03'])
            return code, self.outcome('D03')

        code, outcome = cycles()
        self.assertEqual((0, True, [], ['complete'] * 5),
                         (code, outcome['complete'], outcome['reasons'], [c['status'] for c in outcome['cycles']]))
        self.assertEqual({f'd03-r{n}-{key}' for n in range(1, 6) for key in ('start', 'full', 'after', 'clean')},
                         {record['label'] for record in self.records()})
        # One wait before each attempt's listing, and one before each of cycles 2 to 5.
        self.assertEqual([60] * 9, self.p.sleeps)
        self.assertEqual([('put', f'd03-r3-{suffix}') for suffix in 'abc'],
                         [command for command in self.azure.commands if command[0] == 'put'][6:9])

        def refuse_third():
            self.azure.replies['put', 'd03-r3-a'] = (1, b'', REFUSED)

        code, outcome = cycles(refuse_third)
        self.assertEqual((1, False, ['complete', 'complete'] + ['incomplete'] * 3),
                         (code, outcome['complete'], [c['status'] for c in outcome['cycles']]))
        self.assertEqual([['fill_failed'], ['previous_cycle'], ['previous_cycle']],
                         [c['reasons'] for c in outcome['cycles'][2:]])
        self.assertEqual(['fill_failed', 'previous_cycle'], outcome['reasons'])
        self.assertFalse([name for _, name in self.azure.commands if name.startswith(('d03-r4-', 'd03-r5-'))])

        def accept_every_attempt():
            send = self.azure.send

            def adding(method, name, body=None):
                if method == 'put' and name.endswith('-c'):
                    self.azure.commands.append((method, name))
                    self.azure.hubs[name] = 1
                    return 0, json.dumps({'name': name, 'properties': {'partitionCount': 1}}).encode(), ''
                return send(method, name, body)
            self.subject.send = adding

        code, outcome = cycles(accept_every_attempt)
        self.assertEqual((0, ['accepted'] * 5), (code, [c['attempt']['outcome'] for c in outcome['cycles']]))
        for number in range(1, 6):
            record = self.record(f'd03-r{number}-after')
            self.assertEqual((6, 201), (record['event_hub_count'], record['partition_count']))
        def fails_in_the_second():
            send = self.azure.send

            def raising(method, name, body=None):
                if name == 'd03-r2-b':
                    raise RuntimeError('synthetic')
                return send(method, name, body)
            self.subject.send = raising

        code, outcome = cycles(fails_in_the_second)
        self.assertEqual((1, [[], [], ['previous_cycle'], ['previous_cycle'], ['previous_cycle']]),
                         (code, [c['reasons'] for c in outcome['cycles']]))

        def fails_at_the_second_start():
            send, run = self.azure.send, self.p.run

            def listing(args, seconds, output=None, maximum=None):
                if self.azure.commands.count(('delete', 'd03-r1-a')):
                    if (self.p.artifacts / 'namespace-state-d03-r1-clean.json').exists():
                        raise RuntimeError('synthetic')
                return run(args, seconds, output=output, maximum=maximum)
            self.p.run = listing

        # A cycle that raised before any record keeps no reason, because the cycle before it was complete.
        code, outcome = cycles(fails_at_the_second_start)
        self.assertEqual([[], [], ['previous_cycle'], ['previous_cycle'], ['previous_cycle']],
                         [c['reasons'] for c in outcome['cycles']])
        self.assertEqual('not_taken', outcome['cycles'][1]['start']['status'])
        # A stop is the only reason of every cycle that it held back.
        code, outcome = cycles(lambda: self.azure.hubs.update({'other': 1}))
        self.assertEqual([['unexpected_hub', 'starting_state']] + [['unexpected_hub']] * 4,
                         [c['reasons'] for c in outcome['cycles']])
        code, outcome = cycles(kind='smoke')
        self.assertEqual((0, [1]), (code, [c['cycle'] for c in outcome['cycles']]))

    def test_limit_check_runs_last(self):
        for items in (['D01', 'D03'], ['D01']):
            with self.subTest(items=items):
                self.fresh()
                order = []
                send = self.azure.send
                self.subject.send = lambda method, name, body=None: (order.append(name), send(method, name, body))[1]
                self.probe.during['limit'] = lambda: order.append('limit')
                self.assertEqual(0, self.batch_run(items))
                self.assertEqual('limit', order[-1])
                self.assertEqual(('D01', 'C3', 'limit', 'probe', 1980), self.probe.jobs[-1])
                self.assertEqual('complete', self.outcome('D01')['limit_check']['status'])
        with self.subTest('smoke'):
            self.fresh()
            self.assertEqual(0, self.run_items(['D01']))
            self.assertIsNone(self.outcome('D01')['limit_check'])
            self.assertEqual(([], 6), (self.probe.skipped, len(self.probe.jobs)))

        def answers(value):
            return lambda: self.probe.answers.update(C3=value)

        def stop_in_c2():
            self.probe.during['C2'] = lambda: self.p.status.update(safety_stop=True)

        def d03_not_clean():
            self.azure.replies['delete', 'd03-r5-a'] = (0, b'', '')

        differs = [error(29)] * 4 + [None]
        for name, arrange, status, reason in (
                ('C3 other_error', answers([error(42)] * 5), 'not_applicable', 'create_topics_not_working'),
                ('C3 mixed', answers(differs), 'not_applicable', 'create_topics_not_working'),
                ('C3 incomplete', answers(['diagnostic'] * 5), 'not_attempted', 'create_topics_unknown'),
                ('safety stop in C2', stop_in_c2, 'not_attempted', 'safety_stop'),
                ('D03 not clean', d03_not_clean, 'not_attempted', 'starting_state')):
            with self.subTest(name):
                self.fresh()
                arrange()
                self.batch_run()
                check = self.outcome('D01')['limit_check']
                self.assertEqual((status, reason), (check['status'], check['reason']))
                self.assertEqual([('C3', reason)], self.probe.skipped)
                self.assertNotIn('limit', [job[2] for job in self.probe.jobs])
                self.assertEqual((None, [], None, None), tuple(check[key] for key in ('ended_by', 'creates', 'error', 'created')))
                self.assertEqual(status == 'not_applicable', self.outcome('D01')['complete'])
                if reason == 'starting_state':
                    self.assertIn('starting_state', self.outcome('D01')['reasons'])
        with self.subTest('C3 refused, then a stop in C4'):
            self.fresh()
            self.probe.answers['C3'] = [error(29)] * 5
            self.probe.during['C3'] = lambda: self.azure.replies.update({('put', 'd01-partitions'): (1, b'', REFUSED)})
            self.batch_run()
            check = self.outcome('D01')['limit_check']
            self.assertEqual(('not_applicable', 'create_topics_not_working'), (check['status'], check['reason']))
        for seconds, starts in ((2399, False), (2400, True)):
            with self.subTest(seconds=seconds):
                self.fresh()
                self.p.documents['phase.json']['run_kind'] = 'batch'
                outcome = self.subject.d01_outcome('probe-synthetic', SHA)
                outcome['configurations'][3]['answer'] = 'succeeded'
                self.subject.bind()
                self.subject.run_limit(outcome, self.clock[0] + seconds)
                self.assertEqual(None if starts else 'start_cap', outcome['limit_check']['reason'])
                self.assertEqual([] if starts else ['start_cap'], outcome['reasons'])
                self.assertEqual(starts, self.subject.limit_started)

    def test_limit_check_outcomes(self):
        def check(arrange=lambda: None):
            self.fresh()
            arrange()
            code = self.batch_run(['D01'])
            outcome = self.outcome('D01')
            return code, outcome['complete'], outcome['limit_check']

        def probe(**values):
            return lambda: [setattr(self.probe, key, value) for key, value in values.items()]

        def timed():
            observe = self.subject.observe

            def recorded(label, hubs, partitions, *wait):
                self.observed[label] = (self.clock[0], wait)
                return observe(label, hubs, partitions, *wait)
            self.subject.observe = recorded
            self.probe.during['limit'] = lambda: self.observed.update(limit=self.clock[0])

        self.observed = {}
        check(timed)
        self.assertEqual((self.observed['limit'] + 60, (0,)), self.observed['d01-limit-after'])

        code, complete, value = check()
        self.assertEqual((0, True, 'complete', None, 'error', 97, 97, False),
                         (code, complete, *(value[key] for key in ('status', 'reason', 'ended_by', 'created', 'listed',
                                                                   'listing_disagrees'))))
        self.assertEqual(98, len(value['creates']))
        self.assertEqual({'code': 44, 'origin': 'broker', 'reason': 'quota of <namespace> in <resource-group> <id>'},
                         value['error'])
        record = self.record('d01-limit-after')
        self.assertEqual(('matched', 100, 165), (record['status'], record['event_hub_count'], record['partition_count']))
        self.assertFalse([name for method, name in self.azure.commands if name.startswith('d01-limit-')])
        # The capture of the limit Job is not judged, so an exit code of 1 changes nothing.
        code, complete, value = check(probe(limit_capture_complete=False))
        self.assertEqual((0, True, 'complete', 97), (code, complete, value['status'], value['created']))
        # The names are compared and not only their number.
        code, complete, value = check(probe(listed=range(2, 99)))
        self.assertEqual((97, 97, True), (value['created'], value['listed'], value['listing_disagrees']))
        code, complete, value = check(probe(listed=range(1, 99)))
        self.assertEqual((0, True, 'complete', 97, 98, True),
                         (code, complete, *(value[key] for key in ('status', 'created', 'listed', 'listing_disagrees'))))
        for ended_by, created in (('maximum', range(1, 134)), ('time', range(1, 5))):
            with self.subTest(ended_by):
                code, complete, value = check(probe(ended_by=ended_by, created=created))
                self.assertEqual((0, True, 'complete', ended_by, len(created), None),
                                 (code, complete, *(value[key] for key in ('status', 'ended_by', 'created', 'error'))))

        def no_after_listing():
            run = self.p.run

            def fails(args, seconds, output=None, maximum=None):
                if any(job[2] == 'limit' for job in self.probe.jobs):
                    return 1
                return run(args, seconds, output=output, maximum=maximum)
            self.p.run = fails

        def unknown_hub():
            self.probe.during['limit'] = lambda: self.azure.hubs.update({'d01-limit-134': 1})

        for name, arrange in (('an incomplete line', probe(ended_by='incomplete', created=range(1, 3))),
                              ('a failed transfer', probe(limit_line=False)),
                              ('no after listing', no_after_listing), ('an unknown hub', unknown_hub)):
            with self.subTest(name):
                code, complete, value = check(arrange)
                self.assertEqual((1, False, 'incomplete'), (code, complete, value['status']))
                if name == 'a failed transfer':
                    self.assertEqual((None, 97, None), (value['created'], value['listed'], value['listing_disagrees']))
                if name == 'an unknown hub':
                    self.assertIn('unexpected_hub', self.outcome('D01')['reasons'])
        with self.subTest('a safety stop in the limit Job'):
            check(lambda: self.probe.during.update(limit=lambda: self.p.status.update(safety_stop=True)))
            self.assertIn('safety_stop', self.outcome('D01')['reasons'])

    def test_limit_check_needs_every_earlier_listing(self):
        for name, first in (('an unknown hub', {**BASELINE, 'other': 1}),
                            ('a baseline hub missing', {'document-events': 32, 'document-state': 32})):
            with self.subTest(name):
                self.fresh()
                run, listings = self.p.run, [first]

                def once(args, seconds, output=None, maximum=None):
                    if self.azure.commands.count(('delete', 'd01-partitions')) < 2 or not listings:
                        return run(args, seconds, output=output, maximum=maximum)
                    # The first listing after the D01 part and its end record is the first of d01-limit-before.
                    if not (self.p.artifacts / 'namespace-state-d01-end.json').exists():
                        return run(args, seconds, output=output, maximum=maximum)
                    output.write_bytes(json.dumps(
                        [{'name': n, 'partitions': p} for n, p in listings.pop().items()]).encode())
                    return 0

                self.p.run = once
                self.assertEqual(1, self.batch_run(['D01']))
                d01 = self.outcome('D01')
                self.assertEqual(('matched', 'not_attempted', 'starting_state'),
                                 tuple(d01['limit_check'][key] if key != 'before' else d01['limit_check'][key]['status']
                                       for key in ('before', 'status', 'reason')))
                self.assertEqual([('C3', 'starting_state')], self.probe.skipped)
                self.assertIn('unexpected_hub', d01['reasons'])

    def test_permissions_table(self):
        def entry(answer, code, disagrees=False, control=None):
            return {'answer': answer, 'listing_disagrees': disagrees, 'control': control,
                    'repeats': [{'code': code}] * 5}

        refused = {'outcome': 'refused', 'code': 29, 'origin': 'broker'}
        lost, won = ('no_answer', -195), ('succeeded', None)
        for loadgen, probe, control, disagrees, expected in (
                (lost, won, DELIVERED, (False, False), 'decides'),
                (lost, won, refused, (False, False), 'decides'),
                (lost, lost, DELIVERED, (False, False), 'no_effect'),
                (lost, lost, refused, (False, False), 'unproven'),
                (lost, lost, None, (False, False), 'unproven'),
                (('other_error', -1), ('not_allowed', 29), DELIVERED, (False, False), 'changes_error'),
                (won, ('other_error', -1), DELIVERED, (False, False), 'not_needed'),
                (('mixed', -1), won, DELIVERED, (False, False), 'mixed'),
                (lost, ('mixed', -1), DELIVERED, (False, False), 'mixed'),
                (('incomplete', None), won, DELIVERED, (False, False), 'incomplete'),
                (lost, ('not_attempted', None), None, (False, False), 'incomplete'),
                (lost, ('no_answer', -185), DELIVERED, (False, False), 'changes_error'),
                (lost, lost, DELIVERED, (False, True), 'disputed'),
                (lost, won, DELIVERED, (False, True), 'disputed'),
                (lost, lost, DELIVERED, (True, False), 'disputed'),
                (won, won, DELIVERED, (False, False), 'not_needed'),
                (won, ('other_error', -1), refused, (False, False), 'not_needed'),
                (won, ('other_error', -1), DELIVERED, (True, False), 'disputed'),
                # The same code with another answer: the call is not offered to loadgen, and the offer to probe is unknown.
                (('not_supported', -185), ('no_answer', -185), DELIVERED, (False, False), 'changes_error'),
                (('mixed', -1), won, DELIVERED, (False, True), 'mixed')):
            with self.subTest(loadgen=loadgen, probe=probe, control=control, disagrees=disagrees):
                self.assertEqual(expected, batch.permission_of(entry(*loadgen, disagrees[0]),
                                                               entry(*probe, disagrees[1], control)))
        with self.subTest('codes of every repeat'):
            differs = entry(*lost, control=DELIVERED)
            differs['repeats'] = [{'code': -195}] * 4 + [{'code': -185}]
            self.assertEqual('changes_error', batch.permission_of(entry(*lost), differs))
        with self.subTest('through a run'):
            self.probe.offer.update({call: {'min_version': 0, 'max_version': 4} for call in CALLS})
            self.probe.answers = {name: [error(-195, 'local')] * 5 for name in CONFIGURATIONS}
            self.probe.answers['C5'] = [None] * 5
            self.probe.controls['C4'] = {'outcome': 'no_answer', 'code': None, 'origin': None}
            self.run_items(['D01'])
            self.assertEqual(['no_effect', 'unproven', 'decides'],
                             [value['answer'] for value in self.outcome('D01')['permissions']])

    def test_permission_answer_covers_loadgen_and_complete_covers_all_six(self):
        self.probe.offer.update({call: {'min_version': 0, 'max_version': 4} for call in CALLS})
        self.probe.answers['C0'] = [error(-195, 'local')] * 5
        self.probe.answers['C3'] = [error(29)] * 5
        self.run_items(['D01'])
        self.assertEqual('unclear', self.outcome('D01')['permission_answer'])
        for name, arrange in (('a failed transfer', lambda: self.probe.failed_transfer.add('C3')),
                              ('a Job that did not start', lambda: self.probe.not_started.add('C3'))):
            with self.subTest(name):
                self.fresh()
                arrange()
                self.assertEqual(1, self.run_items(['D01']))
                self.assertFalse(self.outcome('D01')['complete'])
        with self.subTest('a missing after listing of C5'):
            self.fresh()
            run = self.p.run

            def fails_once(args, seconds, output=None, maximum=None):
                if 'C5' in self.probe.ended and not (self.p.artifacts / 'namespace-state-d01-c5-after.json').exists():
                    return 1
                return run(args, seconds, output=output, maximum=maximum)

            self.p.run = fails_once
            self.assertEqual(1, self.run_items(['D01']))
            d01 = self.outcome('D01')
            self.assertEqual(('incomplete', False), (d01['configurations'][5]['after']['status'], d01['complete']))

    def test_a_rejected_owner_job_has_no_control(self):
        self.probe.failed_cleanup.add('C3')
        self.run_items(['D01'])
        fourth = self.outcome('D01')['configurations'][3]
        self.assertEqual(('incomplete', None), (fourth['answer'], fourth['control']))

    def test_a_bad_first_end_listing_leaves_d01_incomplete(self):
        observe, run = self.subject.observe, self.p.run
        bad = []

        def listing(args, seconds, output=None, maximum=None):
            if bad:
                bad.pop()
                output.write_bytes(json.dumps(self.azure.listing() + [{'name': 'other', 'partitions': 1}]).encode())
                return 0
            return run(args, seconds, output=output, maximum=maximum)

        def observed(label, *args, **kwargs):
            if label == 'd01-end':
                bad.append(True)
            return observe(label, *args, **kwargs)

        self.p.run, self.subject.observe = listing, observed
        self.assertEqual(1, self.run_items(['D01']))
        d01 = self.outcome('D01')
        self.assertEqual('matched', self.record('d01-end')['status'])
        self.assertEqual((False, ['unexpected_hub']), (d01['complete'], d01['reasons']))

    def test_no_answer_alone_makes_the_permission_answer_unclear(self):
        self.probe.offer['create_topics'] = {'min_version': 0, 'max_version': 4}
        self.probe.answers['C0'] = [error(-195, 'local')] * 5
        self.run_items(['D01'])
        self.assertEqual('unclear', self.outcome('D01')['permission_answer'])

    def test_a_bad_listing_in_the_full_wait_stops_the_attempt(self):
        observe, run = self.subject.observe, self.p.run
        bad = []

        def listing(args, seconds, output=None, maximum=None):
            if bad:
                bad.pop()
                output.write_bytes(json.dumps(self.azure.listing() + [{'name': 'other', 'partitions': 1}]).encode())
                return 0
            return run(args, seconds, output=output, maximum=maximum)

        def observed(label, *args, **kwargs):
            if label == 'd03-r1-full':
                bad.append(True)
            return observe(label, *args, **kwargs)

        self.p.run, self.subject.observe = listing, observed
        self.assertEqual(1, self.run_items(['D03']))
        self.assertNotIn(('put', 'd03-r1-c'), self.azure.commands)
        # Nothing is deleted after an unknown hub, so the fill hubs stay and the end is not clean.
        self.assertEqual(['unexpected_hub', 'not_clean'], self.outcome('D03')['cycles'][0]['reasons'])

    def test_partitions_follow_the_highest_succeeded_repeat(self):
        repeats = [{'repeat': n, 'answer': 'succeeded' if n in (1, 3) else 'other_error'} for n in range(1, 6)]
        self.assertFalse(batch.listing_disagrees(1, repeats, [{'name': 'd01-partitions', 'partitions': 4}], True))

    def test_an_invalid_batch_clock_starts_no_part(self):
        self.p.admission_allowed = lambda: False
        self.run_items()
        self.assertEqual(['start_cap'], self.outcome('D01')['reasons'])
        self.assertEqual(['start_cap'], self.outcome('D03')['cycles'][0]['reasons'])
        self.assertEqual([], self.probe.jobs)

    def test_a_failed_apply_is_incomplete(self):
        self.probe.apply_failed.add('C0')
        self.assertEqual(1, self.run_items(['D01']))
        self.assertEqual('incomplete', self.outcome('D01')['configurations'][0]['answer'])

    def test_no_private_name_is_published(self):
        message = f'{NAMESPACE} {NAMESPACE.upper()} {GROUP} {GUID} '
        body = json.dumps({'error': {'code': 'X', 'message': message + 'x' * 2000}})
        tools = self.root / 'tools'
        tools.mkdir()
        script = tools / 'az'
        script.write_text("#!/usr/bin/env python3\nimport sys\nsys.stderr.write(" + repr(f'ERROR: Forbidden({body})') +
                          " + '\\n')\nsys.stdout.write(' '.join(sys.argv[1:]))\nsys.exit(1)\n")
        script.chmod(script.stat().st_mode | stat.S_IXUSR)
        del self.subject.send
        output = tempfile.TemporaryFile()
        self.addCleanup(output.close)
        saved = os.dup(1), os.dup(2)
        try:
            os.dup2(output.fileno(), 1)
            os.dup2(output.fileno(), 2)
            with patch.dict(os.environ, PATH=f'{tools}{os.pathsep}{os.environ["PATH"]}'), \
                 patch.object(time, 'monotonic', side_effect=lambda: self.clock[0]):
                self.probe.answers['C2'] = [error(42, reason=message)] * 5
                self.run_items()
        finally:
            os.dup2(saved[0], 1)
            os.dup2(saved[1], 2)
            os.close(saved[0])
            os.close(saved[1])
        output.seek(0)
        published = [output.read().decode()]
        published += [path.read_text() for directory in (self.p.artifacts, self.p.candidates) for path in directory.glob('*-outcome.json')]
        for text in published:
            for private in (NAMESPACE, NAMESPACE.upper(), GROUP, GUID):
                self.assertNotIn(private, text)
        setup = self.outcome('D01')['probe_setup']
        self.assertEqual(('refused', 1024), (setup['outcome'], len(setup['message'].encode())))
        self.assertTrue(setup['message'].startswith('<namespace> <namespace> <resource-group> <id> '))
        self.assertEqual('<namespace> <namespace> <resource-group> <id> ',
                         self.outcome('D01')['configurations'][2]['repeats'][0]['reason'])
        private = list((self.p.private / 'namespace-batch').glob('*.stderr'))
        self.assertTrue(private)
        self.assertEqual([], list((self.p.private / 'namespace-batch').glob('*.stdout')))
        self.assertTrue(all(path.stat().st_mode & 0o777 == 0o600 and path.stat().st_size <= 65536 for path in private))

    def test_the_private_error_file_is_cut(self):
        tools = self.root / 'tools'
        tools.mkdir()
        script = tools / 'az'
        script.write_text("#!/usr/bin/env python3\nimport sys\nsys.stderr.write('x' * 70000)\nsys.exit(1)\n")
        script.chmod(0o700)
        del self.subject.send
        self.subject.bind()
        patch.stopall()
        with patch.dict(os.environ, PATH=f'{tools}{os.pathsep}{os.environ["PATH"]}'):
            self.assertFalse(self.subject.create(batch.attempt('d03-r1-a', 100)))
        self.assertEqual([65536], [path.stat().st_size for path in (self.p.private / 'namespace-batch').glob('*.stderr')])

    def test_a_command_that_outlives_its_limit_is_stopped(self):
        tools = self.root / 'tools'
        tools.mkdir()
        script = tools / 'az'
        # Like the CLI wrapper, the command starts its child in a new session, which keeps its own output open.
        script.write_text('#!/usr/bin/env python3\nimport subprocess, time\n'
                          'subprocess.Popen(["sleep", "15"], start_new_session=True)\ntime.sleep(30)\n')
        script.chmod(0o700)
        del self.subject.send
        self.subject.bind()
        patch.stopall()
        with patch.dict(os.environ, PATH=f'{tools}{os.pathsep}{os.environ["PATH"]}'):
            self.p.command_deadline = time.monotonic() + 0.5
            started = time.monotonic()
            entry = batch.attempt('d03-r1-a', 100)
            self.assertFalse(self.subject.create(entry))
        self.assertLess(time.monotonic() - started, 10)
        self.assertEqual('no_answer', entry['outcome'])

    def test_the_azure_command_is_exact(self):
        commands = []

        limits = []

        class Process:
            def wait(self, timeout=None):
                limits.append(timeout)
                return 0

        def start(command, stdout, **kwargs):
            commands.append(command)
            stdout.write(b'{"name":"d03-r1-a","properties":{"partitionCount":100}}')
            return Process()

        del self.subject.send
        self.subject.bind()
        url = f'https://management.azure.com{NAMESPACE_ID}/eventhubs/d03-r1-a?api-version=2024-01-01'
        with patch.object(batch.subprocess, 'Popen', side_effect=start):
            self.assertTrue(self.subject.create(batch.attempt('d03-r1-a', 100)))
            self.subject.delete('d03-r1-a', [])
        self.assertEqual([60, 60], limits)
        self.assertEqual([['az', 'rest', '--method', 'put', '--url', url, '--body',
                           '{"properties":{"partitionCount":100,"messageRetentionInDays":1}}', '--output', 'json', '--only-show-errors'],
                          ['az', 'rest', '--method', 'delete', '--url', url, '--output', 'json', '--only-show-errors']], commands)

    def test_exit_and_outcome_files(self):
        denied = [error(29)] * 5
        self.probe.offer.update(create_topics={'min_version': 0, 'max_version': 4},
                                create_partitions={'min_version': 0, 'max_version': 2})
        self.probe.answers.update(C0=denied, C1=denied)
        with self.subTest('complete with not_allowed'):
            self.assertEqual(0, self.run_items())
            self.assertEqual('matters', self.outcome('D01')['permission_answer'])
        for name, arrange in (
                ('security finding', lambda: self.probe.answers.update(C2=[None] * 5, C0=[None] * 5)),
                ('incomplete', lambda: self.probe.failed_transfer.add('C0')),
                ('an exception in the middle', lambda: self.probe.during.update(C1=lambda: (_ for _ in ()).throw(KeyError(NAMESPACE))))):
            with self.subTest(name):
                self.fresh()
                self.probe.offer['create_topics'] = {'min_version': 0, 'max_version': 4}
                self.probe.offer['describe_configs'] = {'min_version': 0, 'max_version': 4}
                arrange()
                self.assertEqual(1, self.run_items())
                for directory in (self.p.artifacts, self.p.candidates):
                    for item in ('D01', 'D03'):
                        self.assertEqual(SHA, self.outcome(item, directory)['source_commit'])


if __name__ == '__main__':
    unittest.main()
