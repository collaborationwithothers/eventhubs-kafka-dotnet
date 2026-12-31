"""Offline checks for the judge recount: the independent counter, the script around it and its workflow."""
import contextlib
import copy
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock
import zipfile

try:
    import yaml
except ImportError:  # The CI runner has PyYAML; a bare local Python may not. Only the workflow tests need it.
    yaml = None

ROOT = Path(__file__).resolve().parents[3]
WORKFLOW = ROOT / '.github/workflows/judge-recount.yml'
SCRIPT = ROOT / 'infra/scripts/phase/judge_recount.py'
sys.path.insert(0, str(Path(__file__).resolve().parent))
import judge_recount_cases as cases  # noqa: E402

_spec = importlib.util.spec_from_file_location('judge_recount', SCRIPT)
module = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(module)
counter = module.counter

FIELDS = ('status', 'counts', 'counts_by_attempt', 'membership', 'reassignment_microseconds')
UNSET = cases.UNSET


class Repeat(unittest.TestCase):
    """Writes one hand-built repeat to a temporary directory and counts it."""

    def count(self, built, edit=None):
        with tempfile.TemporaryDirectory() as directory:
            built.write(Path(directory) / 'case')
            folder = Path(directory) / 'case' / 'input'
            if edit:
                edit(folder)
            return counter.count_repeat(folder)


def rewrite(folder, name, change):
    path = folder / name
    value = json.loads(path.read_text())
    change(value)
    path.write_text(json.dumps(value))


class CaseTests(unittest.TestCase):
    def test_all_hand_worked_cases(self):
        self.assertEqual(53, len(cases.CASES))
        for name in cases.CASES:
            with self.subTest(case=name), tempfile.TemporaryDirectory() as directory:
                folder, expected = cases.write_case(name, Path(directory))
                got = counter.count_repeat(folder)
                self.assertEqual(expected, {key: got[key] for key in FIELDS})


class CounterEdgeTests(Repeat):
    """Each rule here is one that the 53 cases above do not notice when it is broken."""

    def assert_refused(self, built, reason, edit=None):
        got = self.count(built, edit)
        self.assertEqual(('invalid', [reason]), (got['status'], got['reasons']))

    # Two registrations with one instance ID are one member, not two.
    def test_shared_instance_id_is_not_two_members(self):
        built = cases.base()
        built.subject.instance = built.witness.instance = 'same'
        self.assert_refused(built, 'not_two_members_registered')

    # cooperative-sticky assignments add to what a member holds; here the second one adds nothing.
    def test_cooperative_assignment_adds_to_the_holding(self):
        built = cases.base()
        built.witness.settings['partition.assignment.strategy'] = 'cooperative-sticky'
        built.witness.rows.insert(1, cases.assigned('7'))
        built.witness.first_read = 1
        self.assertEqual('complete_valid', self.count(built)['status'])

    # A start snapshot listing a third member does not describe this two-member group.
    def test_start_snapshot_with_three_members(self):
        def third(folder):
            rewrite(folder, 'consumer-start.json', lambda value: value['members'].append(
                {'instance_id': 'other', 'first_read_last_row_sequence': 0, 'second_read_last_row_sequence': 0}))
        self.assert_refused(cases.base(), 'start_snapshot_missing_or_wrong_members', third)

    # An offset read that reports an overall error cannot authorise counts, whatever its outcome word says.
    def test_offset_read_overall_error(self):
        got = self.count(cases.base(), lambda folder: rewrite(
            folder, 'broker.json', lambda value: value['offset_read'].update(error_code=7)))
        self.assertEqual(('incomplete', ['consumer_commit_evidence_unavailable']), (got['status'], got['reasons']))

    # Membership is only defined for a C03 run that has a slow mode.
    def test_no_membership_without_a_slow_mode(self):
        built = cases.base()
        built.case['slow_mode'] = None
        got = self.count(built)
        self.assertEqual(('complete_valid', None), (got['status'], got['membership']))

    # The command line takes exactly one folder.
    def test_counter_command_line(self):
        with tempfile.TemporaryDirectory() as directory:
            folder, _ = cases.write_case('01_all_once', Path(directory))
            with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(0, counter.main([str(folder)]))
                self.assertEqual(2, counter.main([]))
        self.assertEqual('complete_valid', json.loads(out.getvalue())['status'])

    # The receipt says how many rows were written, so a shorter record has lost its tail.
    def test_receipt_row_count_differs(self):
        self.assert_refused(cases.base(), 'witness_record_row_count_differs_from_receipt', lambda folder: rewrite(
            folder, 'witness/completion.json', lambda value: value.update(rows=value['rows'] + 1)))

    # A required setting that differs means the run did not test the named configuration.
    def test_required_setting_differs(self):
        built = cases.base()
        built.subject.settings['max.poll.interval.ms'] = '300000'
        self.assert_refused(built, 'subject_effective_settings_mismatch')

    # A setting that may be absent still has to be right when present.
    def test_optional_setting_differs(self):
        built = cases.base()
        built.witness.settings['auto.offset.reset'] = 'earliest'
        self.assert_refused(built, 'witness_effective_settings_mismatch')

    # A snapshot taken at the very last row has seen nothing the record lacks.
    def test_start_snapshot_at_the_last_row(self):
        built = cases.base()
        for member in (built.subject, built.witness):
            member.rows.pop()  # the closing revoke
            member.first_read = len(member.rows) - 1
        self.assertEqual('complete_valid', self.count(built)['status'])

    # Offset 0 is a real stored offset, matched by a commit entry of 0.
    def test_stored_offset_zero(self):
        built = cases.base()
        built.partitions[2] = (0, 0)
        built.offsets.append({'partition': 2, 'offset': 0, 'error_code': 0})
        built.witness.rows[0] = cases.assigned('6', 1, 2)
        built.witness.rows.insert(-1, cases.commit('40', (2, 0)))
        self.assertEqual('complete_valid', self.count(built)['status'])

    # Only an assignment that includes the subject's partitions ends the C01 wait.
    def test_reassignment_ignores_other_partitions(self):
        built = cases.killed()
        built.witness.rows.insert(4, cases.assigned('30', 1))
        self.assertEqual(29999999, self.count(built)['reassignment_microseconds'])

    # The witness may be given exactly the subject's partitions and nothing else.
    def test_reassignment_of_exactly_the_held_partitions(self):
        built = cases.killed()
        built.witness.rows[5] = cases.assigned('50.123456', 0)
        self.assertEqual(29999999, self.count(built)['reassignment_microseconds'])

    # An assignment stamped at the same tick as the kill took no time.
    def test_reassignment_at_the_kill_tick(self):
        built = cases.killed(at='20', taken='20')
        self.assertEqual(0, self.count(built)['reassignment_microseconds'])


HOST = 'stfixture01.blob.core.windows.net'
RESULT_FILE = 'judge-recount.json'
RECEIPT_FILE = 'recount-receipt.json'


def digest(data):
    return hashlib.sha256(data).hexdigest()


class Fixture:
    """One C03 and one C01 configuration with one repeat each, built from the hand-worked cases."""

    def __init__(self, c03='01_all_once', c01='50_c01_same_node_reassignment_floor'):
        self.artifacts, self.objects, self.manifests, self.candidates, self.calls = {}, {}, {}, {}, []
        self.fail_download = False
        for scenario, configuration, name in (('C03', 'C1', c03), ('C01', 'C0', c01)):
            self.add(scenario, configuration, name)

    def add(self, scenario, configuration, name):
        build, expected = cases.CASES[name]
        expected = copy.deepcopy(expected)  # tests edit the judge's answer, and cases share these objects
        built = build()
        for member in (built.subject, built.witness):
            member.instance = f'job-consumer-{member.role}-zz9zz'
        prefix = f'v1/fixture/{scenario}/{configuration}/objects/'
        objects = []

        def put(kind, path, data):
            self.objects[prefix + path] = data
            objects.append({'kind': kind, 'repeat': 1, 'destination_name': prefix + path, 'bytes': len(data),
                            'sha256': digest(data), 'gap_code': None})

        with tempfile.TemporaryDirectory() as directory:
            built.write(Path(directory) / 'case')
            folder = Path(directory) / 'case' / 'input'
            broker = json.loads((folder / 'broker.json').read_text())
            for member in (built.subject, built.witness):
                base = f'consumer-record/run/{configuration}/r1/consumer/{member.instance}/'
                put('consumer_registration', base + 'registration.json',
                    (folder / member.role / 'registration.json').read_bytes())
                if (folder / member.role / 'completion.json').exists():
                    put('consumer_completion', base + 'completion.json',
                        (folder / member.role / 'completion.json').read_bytes())
                for record in sorted((folder / member.role / 'record').iterdir()):
                    put('consumer_record', base + 'record/' + record.name, record.read_bytes())
            put('producer_publication', f'ledger/run/{configuration}/r1/producer/job-loadgen-q/publication/ledger.jsonl',
                (folder / 'ledger.jsonl').read_bytes())
            put('verifier_output', f'verifier/run/{configuration}/r1/consumer-start.json',
                (folder / 'consumer-start.json').read_bytes())
        # "judge-only" stands for the judge's other fields, which the recount must not take.
        result = {'consumer': {'partitions': broker['partitions'], 'offset_read': broker['offset_read'],
                               'counts': 'judge-only', 'group_id': 'judge-only'}}
        put('verifier_output', f'verifier/run/{configuration}/r1/result.json', json.dumps(result).encode())
        consumer = {'status': expected['status'], 'reasons': ['judge-only'], 'group_id': 'judge-only',
                    'counts': expected['counts'], 'membership': expected['membership']}
        if scenario == 'C01':
            consumer['reassignment'] = {'microseconds': expected['reassignment_microseconds'],
                                        'unavailable_reason': None}
        self.manifests[scenario] = {'destination': {'account_host': HOST, 'container': 'run-evidence'},
                                    'objects': objects}
        self.candidates[scenario] = {'repeats': [{'repeat': 1, 'consumer': consumer}]}

    def configurations(self):
        out = []
        for number, scenario in enumerate(('C03', 'C01'), start=1):
            pins = {}
            for offset, key, member, document in ((0, 'manifest', 'archive-manifest.json', self.manifests[scenario]),
                                                  (1, 'candidate', 'candidate.json', self.candidates[scenario])):
                artifact_id = number * 10 + offset
                data = json.dumps(document).encode()
                self.artifacts.setdefault(artifact_id, (member, data))
                pins[key] = (artifact_id, digest(data), len(data))
            out.append({'scenario': scenario, 'configuration': 'C1' if scenario == 'C03' else 'C0',
                        'source_run_id': str(number), **pins})
        return tuple(out)

    def fetch(self, artifact_id):
        member, data = self.artifacts[artifact_id]
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, 'w') as archive:
            archive.writestr(member, data)
        return buffer.getvalue()

    def command(self, arguments):
        self.calls.append(arguments)
        if self.fail_download:
            return 1
        name = arguments[arguments.index('--name') + 1]
        Path(arguments[arguments.index('--file') + 1]).write_bytes(self.objects[name])
        return 0

    def entry(self, scenario, suffix):
        return next(o for o in self.manifests[scenario]['objects'] if o['destination_name'].endswith(suffix))

    def replace(self, scenario, suffix, data):
        """Changes an object and the manifest's record of it, so only its content is wrong."""
        entry = self.entry(scenario, suffix)
        self.objects[entry['destination_name']] = data
        entry.update(bytes=len(data), sha256=digest(data))

    def run(self, served=None):
        """Returns (failure reason or None, the files written). served replaces artifact contents after pinning."""
        with tempfile.TemporaryDirectory() as directory, mock.patch.object(module, 'REPEATS', 1):
            configurations = self.configurations()
            self.artifacts.update(served or {})
            out = Path(directory) / 'out'
            with mock.patch.object(module, 'CONFIGURATIONS', configurations), \
                    contextlib.redirect_stdout(io.StringIO()) as log:
                try:
                    module.recount(out, fetch=self.fetch, command=self.command)
                    reason = None
                except module.Failure as failure:
                    reason = failure.reason
            self.log = log.getvalue()
            self.texts = {path.name: path.read_text() for path in out.iterdir()} if out.exists() else {}
            self.documents = {name: json.loads(text) for name, text in self.texts.items()}
            return reason, sorted(self.texts)

    def repeat(self, index):
        return self.documents[RESULT_FILE]['configurations'][index]['repeats'][0]


class ScriptTests(unittest.TestCase):
    def assert_fails(self, fixture, reason, served=None):
        self.assertEqual((reason, []), fixture.run(served))
        self.assertEqual('', fixture.log)

    def test_equal_run(self):
        fixture = Fixture()
        self.assertEqual((None, [RESULT_FILE, RECEIPT_FILE]), fixture.run())
        self.assertEqual([True, True], [fixture.repeat(0)['equal'], fixture.repeat(1)['equal']])
        self.assertNotIn('explain', fixture.repeat(0))
        self.assertEqual(29999999, fixture.repeat(1)['counter']['reassignment_microseconds'])
        self.assertEqual('judge_recount scenario=C03 configuration=C1 equal=1 of=1\n'
                         'judge_recount scenario=C01 configuration=C0 equal=1 of=1\n', fixture.log)
        for text in fixture.texts.values():
            text.encode('ascii')

    def test_difference_is_a_finding_with_its_rows(self):
        fixture = Fixture(c03='04_committed_never_processed')
        fixture.candidates['C03']['repeats'][0]['consumer']['counts'] = cases.counts(5, 0, 0, 0)
        self.assertEqual((None, [RESULT_FILE, RECEIPT_FILE]), fixture.run())
        entry = fixture.repeat(0)
        self.assertFalse(entry['equal'])
        explain = entry['explain']
        self.assertEqual({'partition': 1, 'start': 20, 'end': 23, 'stored_offset': 23}, explain['partitions']['entries'][1])
        self.assertEqual({'entries': [{'partition': 1, 'offset': 21, 'rows': [], 'rows_cut': False}], 'cut': False},
                         explain['offsets_without_exactly_one_processed_row'])
        self.assertEqual(4, len(explain['partition_events']['entries']))
        self.assertEqual([('subject', 0, 10)], [(row['role'], row['partition'], row['offset'])
                                                 for row in explain['slow_rows']['entries']])
        self.assertIn('equal=0 of=1', fixture.log)

    def test_offset_processed_twice_lists_both_rows(self):
        fixture = Fixture(c03='02_both_members_process_one')
        fixture.candidates['C03']['repeats'][0]['consumer']['membership']['subject_lost_rows'] = 9
        fixture.run()
        rows = fixture.repeat(0)['explain']['offsets_without_exactly_one_processed_row']['entries'][0]['rows']
        self.assertEqual(['subject', 'witness'], [row['role'] for row in rows])
        self.assertTrue(all(row['processing_started_utc'] and row['processing_ended_utc'] for row in rows))

    def test_reassignment_difference(self):
        fixture = Fixture()
        fixture.candidates['C01']['repeats'][0]['consumer']['reassignment']['microseconds'] += 1
        fixture.run()
        self.assertEqual([True, False], [fixture.repeat(0)['equal'], fixture.repeat(1)['equal']])
        explain = fixture.repeat(1)['explain']
        self.assertEqual(['subject'], [row['role'] for row in explain['kill_rows']['entries']])
        self.assertIsNotNone(explain['kill_rows']['entries'][0]['event_utc'])
        self.assertIs(True, explain['members_on_same_node'])

    def test_different_nodes_are_reported_without_names(self):
        fixture = Fixture(c01='51_c01_different_nodes')
        fixture.candidates['C01']['repeats'][0]['consumer']['reassignment'] = {'microseconds': 1}
        fixture.run()
        self.assertIs(False, fixture.repeat(1)['explain']['members_on_same_node'])
        self.assertNotIn('node-b', ''.join(fixture.texts.values()))

    def test_commit_rows_hold_only_numbers_and_times(self):
        fixture = Fixture(c03='04_committed_never_processed')
        fixture.candidates['C03']['repeats'][0]['consumer']['counts'] = cases.counts(5, 0, 0, 0)
        fixture.run()
        rows = fixture.repeat(0)['explain']['commit_rows']['entries']
        self.assertTrue(rows)
        for row in rows:
            self.assertEqual({'role', 'row_sequence', 'error_code', 'entries', 'event_utc'}, set(row))
            self.assertTrue(row['entries'])
            self.assertTrue(all(set(entry) == {'partition', 'offset', 'error_code'} for entry in row['entries']))

    def test_a_download_is_tried_three_times(self):
        item = {'name': 'n', 'bytes': 1, 'sha256': digest(b'x')}
        for failures, reason in ((0, None), (2, None), (3, 'object_download_failed')):
            calls, pauses = [], []

            def command(arguments):
                calls.append(arguments)
                if len(calls) <= failures:
                    return 1
                Path(arguments[arguments.index('--file') + 1]).write_bytes(b'x')
                return 0

            with self.subTest(failures=failures), tempfile.TemporaryDirectory() as spool:
                if reason:
                    with self.assertRaises(module.Failure) as raised:
                        module.download('a', item, spool, command, pauses.append)
                    self.assertEqual(reason, raised.exception.reason)
                else:
                    self.assertEqual(b'x', module.download('a', item, spool, command, pauses.append))
                self.assertEqual(min(failures + 1, 3), len(calls))
                self.assertEqual([5] * (len(calls) - 1), pauses)

    def test_a_partial_or_missing_file_counts_as_a_failed_try(self):
        item = {'name': 'n', 'bytes': 2, 'sha256': digest(b'xy')}
        # Each try: the exit code of az, and what it leaves in the file (None: no file).
        for tries in (((1, b'x'), (0, b'xy')), ((0, None), (0, b'xy'))):
            remaining = list(tries)

            def command(arguments):
                code, data = remaining.pop(0)
                if data is not None:
                    Path(arguments[arguments.index('--file') + 1]).write_bytes(data)
                return code

            with self.subTest(tries=tries), tempfile.TemporaryDirectory() as spool:
                self.assertEqual(b'xy', module.download('a', item, spool, command, lambda seconds: None))
                self.assertEqual([], remaining)

    def test_second_count_alone_can_differ(self):
        judge = {'status': 'complete_valid', 'counts': cases.counts(5, 0, 0, 0)}
        mine = dict(judge, counts_by_attempt=cases.counts(4, 0, 0, 1))
        self.assertFalse(module.is_equal(judge, mine))

    def test_lists_are_cut_at_the_cap(self):
        with mock.patch.object(module, 'CAP', 1):
            fixture = Fixture(c03='02_both_members_process_one')
            fixture.candidates['C03']['repeats'][0]['consumer']['status'] = 'invalid'
            fixture.run()
        explain = fixture.repeat(0)['explain']
        self.assertEqual((1, True), (len(explain['partitions']['entries']), explain['partitions']['cut']))
        self.assertFalse(explain['offsets_without_exactly_one_processed_row']['cut'])
        self.assertTrue(explain['partition_events']['cut'])

    def test_public_output_holds_no_banned_field(self):
        fixture = Fixture(c03='40_inline_takeover_floor_and_commits_after_lost', c01='53_c01_killed_without_kill_intent')
        for candidate in fixture.candidates.values():
            candidate['repeats'][0]['consumer'].update(status='incomplete', counts=None)
        fixture.run()
        self.assertIn('explain', fixture.repeat(0))
        self.assertIn('explain', fixture.repeat(1))
        public = fixture.log + ''.join(fixture.texts.values())
        for banned in ('tenant-1', 'doc-1', '"a1', 'loadgen-0', 'zz9zz', 'job-', 'node-a', '-uid', 'stfixture01',
                       'blob.core', 'group-run', 'judge-only', 'Broker:', 'session.timeout', 'effective_settings',
                       'instance_id', 'attempt_id', '"key"', 'pod_name', 'node_name', 'destination_name', 'group_id'):
            self.assertNotIn(banned, public)

    def test_receipt(self):
        fixture = Fixture()
        fixture.run()
        receipt = fixture.documents[RECEIPT_FILE]
        self.assertEqual(['schema_version', 'kind', 'github_run_id', 'github_run_attempt', 'source_commit',
                          'configurations'], list(receipt))
        first = receipt['configurations'][0]
        self.assertEqual(len(fixture.manifests['C03']['objects']), len(first['objects']))
        self.assertEqual(['repeat', 'role', 'kind', 'file', 'bytes', 'sha256'], list(first['objects'][0]))
        self.assertNotIn('/', ''.join(item['file'] for item in first['objects']))

    def test_az_only_downloads(self):
        fixture = Fixture()
        fixture.run()
        self.assertEqual(sum(len(m['objects']) for m in fixture.manifests.values()), len(fixture.calls))
        for call in fixture.calls:
            self.assertEqual(['az', 'storage', 'blob', 'download', '--account-name', 'stfixture01', '--container-name',
                              'run-evidence', '--name', call[call.index('--name') + 1], '--file',
                              call[call.index('--file') + 1], '--auth-mode', 'login', '--only-show-errors'], call)

    def test_artifact_hash_mismatch(self):
        for artifact_id, member, reason in ((10, 'archive-manifest.json', 'manifest_hash_mismatch'),
                                            (11, 'candidate.json', 'candidate_hash_mismatch')):
            with self.subTest(reason):
                self.assert_fails(Fixture(), reason, served={artifact_id: (member, b'{}')})

    def test_destination_invalid(self):
        for change in ({'container': 'other'}, {'account_host': 'evil.example.com'}):
            fixture = Fixture()
            fixture.manifests['C03']['destination'].update(change)
            self.assert_fails(fixture, 'manifest_destination_invalid')

    def test_manifest_objects_refused(self):
        def gap(fixture):
            fixture.entry('C03', 'result.json')['gap_code'] = 'x'

        def absent(suffix):
            return lambda fixture: fixture.manifests['C03']['objects'].remove(fixture.entry('C03', suffix))

        def twice(fixture):
            fixture.manifests['C03']['objects'].append(fixture.entry('C03', 'ledger.jsonl'))

        for change in (gap, absent('ledger.jsonl'), absent('zz9zz/registration.json'), absent('000000.jsonl'), twice):
            fixture = Fixture()
            change(fixture)
            self.assert_fails(fixture, 'manifest_object_mismatch')

    def test_download_fails(self):
        fixture = Fixture()
        fixture.fail_download = True
        pause = mock.patch.object(module, 'DOWNLOAD_PAUSE_SECONDS', 0)
        pause.start()
        self.addCleanup(pause.stop)
        self.assert_fails(fixture, 'object_download_failed')

    def test_object_hash_mismatch(self):
        fixture = Fixture()
        name = fixture.entry('C01', 'ledger.jsonl')['destination_name']
        fixture.objects[name] += b'\n'
        self.assert_fails(fixture, 'object_hash_mismatch')

    def test_result_without_broker_values(self):
        fixture = Fixture()
        fixture.replace('C03', 'result.json', b'{"consumer": {}}')
        self.assert_fails(fixture, 'object_parse_failed')

    def test_counter_error_gives_a_fixed_reason(self):
        fixture = Fixture()
        fixture.replace('C03', 'consumer-start.json', b'{"members": [1, 2]}')
        self.assert_fails(fixture, 'count_failed')

    def test_candidate_unexpected_value(self):
        fixture = Fixture()
        fixture.candidates['C03']['repeats'][0]['consumer']['status'] = 'some words'
        self.assert_fails(fixture, 'candidate_parse_failed')

    def test_main_prints_only_a_fixed_reason(self):
        for error, reason in ((module.Failure('count_failed'), 'count_failed'),
                              (RuntimeError('pod-secret'), 'unexpected_error')):
            with mock.patch.object(module, 'recount', side_effect=error), \
                    contextlib.redirect_stderr(io.StringIO()) as stderr:
                self.assertEqual(1, module.main(['--out', '/nonexistent/x']))
            self.assertEqual(f'judge_recount_failed reason={reason}\n', stderr.getvalue())

    def test_pinned_configurations(self):
        self.assertEqual([('C03', 'C0', 14558051290, 14557021737), ('C03', 'C1', 14568811998, 14566219424),
                          ('C01', 'C0', 14870530520, 14867803464), ('C01', 'C1', 14896405743, 14895402374)],
                         [(c['scenario'], c['configuration'], c['manifest'][0], c['candidate'][0])
                          for c in module.CONFIGURATIONS])
        self.assertEqual(5, module.REPEATS)

    @unittest.skipIf(yaml is None, 'PyYAML is not installed')
    def test_case_constants_match_the_scenarios(self):
        for (scenario, configuration), constants in module.CASES.items():
            document = yaml.safe_load((ROOT / f'scenarios/{scenario}/scenario.yaml').read_text())
            processing = document['consumer_processing']
            chosen = processing['configurations'][configuration]
            self.assertEqual({'window_ms': processing['window_ms'], 'kill_count': chosen.get('kill_count'),
                              'slow_mode': chosen.get('slow_message', {}).get('mode')}, constants)
            self.assertEqual(module.REPEATS, document['repeats'])


@unittest.skipIf(yaml is None, 'PyYAML is not installed')
class WorkflowTests(unittest.TestCase):
    def test_workflow_trigger_and_steps(self):
        document = yaml.load(WORKFLOW.read_text(), Loader=yaml.BaseLoader)
        self.assertEqual('Judge recount issue #${{ inputs.issue_number }}', document['run-name'])
        self.assertEqual(['workflow_dispatch'], list(document['on']))
        self.assertEqual(
            {'inputs': {'issue_number': {'description': 'Authorizing GitHub issue number', 'type': 'string', 'required': 'true'}}},
            document['on']['workflow_dispatch'])
        self.assertEqual({'contents': 'read'}, document['permissions'])
        self.assertEqual(['authorize', 'recount'], list(document['jobs']))
        authorize = document['jobs']['authorize']
        self.assertEqual('Authorize dispatch', authorize['name'])
        self.assertEqual('ubuntu-24.04', authorize['runs-on'])
        self.assertEqual('5', authorize['timeout-minutes'])
        self.assertNotIn('environment', authorize)
        self.assertEqual({'actions': 'read', 'contents': 'read', 'issues': 'read'}, authorize['permissions'])
        self.assertEqual({'authorized_attempt': '${{ steps.budget.outputs.authorized_attempt }}'}, authorize['outputs'])
        self.assertEqual(['checkout', 'budget'], [step['id'] for step in authorize['steps']])
        self.assertIn('--workflow judge-recount.yml', authorize['steps'][1]['run'])
        job = document['jobs']['recount']
        self.assertEqual(['authorize'], job['needs'])
        self.assertEqual('needs.authorize.outputs.authorized_attempt == github.run_attempt', job['if'])
        self.assertEqual({'contents': 'read', 'id-token': 'write', 'actions': 'read'}, job['permissions'])
        self.assertEqual('${{ vars.PARCHWELL_RUNNER_LABEL }}', job['runs-on'])
        self.assertEqual('parchwell-scenarios', job['environment'])
        self.assertEqual('30', job['timeout-minutes'])
        self.assertEqual(['guard', 'checkout', 'login', 'azure_session', 'recount', 'upload'],
                         [step['id'] for step in job['steps']])
        uses = {step['id']: step['uses'] for step in job['steps'] if 'uses' in step}
        self.assertEqual({'checkout': 'actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1',
                          'login': 'azure/login@7184910d9eb2b1c5e48f7073824a90609bb9b6d6',
                          'upload': 'actions/upload-artifact@ea165f8d65b6e75b540449e92b4886f43607fa02'}, uses)
        self.assertIn('python3 infra/scripts/phase/judge_recount.py --out', job['steps'][4]['run'])

    def test_guard_and_session_steps_match_scenario_workflow(self):
        def steps(path, job_name=None):
            document = yaml.load((ROOT / path).read_text(), Loader=yaml.BaseLoader)
            job = document['jobs'][job_name] if job_name else next(iter(document['jobs'].values()))
            return {step['id']: step for step in job['steps'] if 'id' in step}
        own, scenario = steps('.github/workflows/judge-recount.yml', 'recount'), steps('.github/workflows/scenario.yml', 'probe')
        self.assertEqual(scenario['azure_session'], own['azure_session'])
        self.assertEqual(scenario['guard']['run'], own['guard']['run'])


if __name__ == '__main__':
    unittest.main()
