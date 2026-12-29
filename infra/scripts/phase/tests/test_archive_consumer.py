"""Offline tests for archiving the consumer scenarios C01, C03 and C10 (issue 531 plan, section 6)."""
import sys
if sys.platform == 'darwin':
    sys.exit('infra/scripts/phase/tests/test_archive_consumer.py: not supported on macOS; run ./scripts/mac-checks.sh --python infra/scripts/phase/tests/test_archive_consumer.py')
import copy
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

HERE = Path(__file__).resolve().parent


def load(name, file):
    spec = importlib.util.spec_from_file_location(name, file)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# BlobCLI and Harness are imported unchanged, so the fixture shares the live blob.containers keys,
# the native-monitoring indexes and the pod collection files that main's own tests use.
integration = load('archive_consumer_integration', HERE / 'test_archive_inventory_integration.py')
pack = load('archive_consumer_pack', HERE.parent / 'archive_pack.py')
archive = integration.a
encoded = integration.encoded

DIGEST = 'sha256:' + 'b' * 64
LEAVES = ('ledger.jsonl', 'manifest.json', 'statistics.jsonl', 'request-lifecycle.jsonl', 'capabilities.json')
MEMBERS = ('consumer-subject', 'consumer-witness')


def readiness_record(run, phase, repeat, **fields):
    return {'mode': 'consumer-readiness', 'repeat': repeat, 'job': f'{run}-{phase.lower()}-r{repeat}-consumer-readiness',
            'outcome': 'ready', 'polls': 1, 'elapsed_seconds': 5, 'last_condition': 'ready', **fields}


class Phase:
    """One consumer phase built on the shared Harness, with every expected object present."""

    def __init__(self, scenario='C03', phase='C0', rows=40001, blobs=2, completion=True):
        self.run = f'{scenario.lower()}-42-1'
        self.scenario, self.phase = scenario, phase
        self.h = integration.Harness(scenario, phase, self.run, 'scientific')
        self.h.phase['images']['enrichment'] = {
            'digest': DIGEST, 'reference': f'archive123.azurecr.io/parchwell/enrichment@{DIGEST}'}
        self.pods = {}
        for repeat in range(1, 6):
            for mode in MEMBERS:
                job = self.job(repeat, mode)
                self.pods[(repeat, mode)] = self.h.job(mode, job, repeat=repeat)
                self.member(repeat, mode, rows=rows, blobs=blobs, completion=completion)
            self.h.status['modes'].append(readiness_record(self.run, phase, repeat))
            self.verifier(repeat, 'start-line', ('start-line.json', 'broker-inventory.json', 'start-line-completion.json', 'consumer-start.json'))
            self.loadgen(repeat)
            self.verifier(repeat, 'verify', ('result.json', 'verify-completion.json'))
        self.h.job('judge', f'{self.run}-{phase.lower()}-judge')
        for leaf in ('candidate.json', 'judge-completion.json'):
            self.h.cli.put('verifier', f'{self.run}/{phase}/{leaf}', {'leaf': leaf})

    def job(self, repeat, mode):
        return f'{self.run}-{self.phase.lower()}-r{repeat}-{mode}'

    def root(self, repeat, mode):
        return f'{self.run}/{self.phase}/r{repeat}/consumer/{self.pods[(repeat, mode)]}/'

    def identity(self, repeat, mode):
        return {'run_id': self.run, 'phase': self.phase, 'scenario_id': self.scenario, 'configuration_id': self.phase,
                'repeat_number': repeat, 'role': 'subject' if mode == 'consumer-subject' else 'witness',
                'instance_id': self.pods[(repeat, mode)], 'job_name': self.job(repeat, mode), 'pod_uid': 'uid',
                'source_commit': 'a' * 40}

    def member(self, repeat, mode, rows=40001, blobs=2, completion=True):
        root, identity, pod = self.root(repeat, mode), self.identity(repeat, mode), self.pods[(repeat, mode)]
        self.h.cli.put('consumer-record', root + 'registration.json',
                       {'schema_version': 1, 'kind': 'consumer_registration', **identity, 'pod_name': pod, 'node_name': 'node',
                        'group_id': 'group', 'effective_settings': {}, 'registered_utc': '2026-11-17T00:00:00Z'})
        if completion:
            self.h.cli.put('consumer-record', root + 'completion.json',
                           {'schema_version': 1, 'kind': 'consumer_completion', **identity, 'rows': rows, 'record_blobs': blobs,
                            'messages_processed': rows, 'closed_utc': '2026-11-17T00:00:01Z'})
        for index in range(blobs):
            self.h.cli.put('consumer-record', f'{root}record/{index:06d}.jsonl', b'{"offset":%d}\n' % index)

    def verifier(self, repeat, mode, leaves):
        self.h.job(mode, self.job(repeat, mode), repeat=repeat)
        for leaf in leaves:
            self.h.cli.put('verifier', f'{self.run}/{self.phase}/r{repeat}/{leaf}', {'leaf': leaf})

    def loadgen(self, repeat):
        job = self.job(repeat, 'loadgen')
        pod = self.h.job('loadgen', job, repeat=repeat)
        root = f'{self.run}/{self.phase}/r{repeat}/producer/{pod}/'
        identity = {'scenario_id': self.scenario, 'configuration_id': self.phase, 'run_id': self.run,
                    'instance_id': pod, 'expected_instance_id': pod, 'client_id': pod}
        self.h.cli.put('ledger', root + 'registration.json', {'identity': identity, 'phase': self.phase, 'repeat_number': repeat,
                       'job_name': job, 'pod_name': pod, 'pod_uid': 'uid', 'source_commit': 'a' * 40})
        self.h.cli.put('ledger', root + 'completion.json', b'complete')
        # An empty statistics file passes the archive's statistics scan; the other leaves are opaque.
        body = {leaf: b'' if leaf == 'statistics.jsonl' else b'abc' for leaf in LEAVES}
        artifacts = [{'name': leaf, 'length': len(body[leaf]), 'sha256': integration.sha(body[leaf])} for leaf in LEAVES]
        self.h.cli.put('ledger', root + 'publication/index.json', {
            'schema_version': 1, 'identity': identity, 'worker_status': 'complete', 'bookkeeping_complete': True,
            'worker_complete': True, 'publication_complete': True, 'artifacts': artifacts})
        for leaf in LEAVES:
            self.h.cli.put('ledger', root + 'publication/' + leaf, body[leaf])

    def blob_name(self, repeat, mode, index):
        return f'{self.root(repeat, mode)}record/{index:06d}.jsonl'

    def run_archive(self):
        return self.h.run()

    def close(self):
        self.h.close()


def gaps(manifest, boundary=None, code=None):
    return [g for g in manifest['gaps'] if (boundary is None or g['boundary'] == boundary) and (code is None or g['code'] == code)]


class ConsumerArchiveTests(unittest.TestCase):
    def phase(self, *args, **kwargs):
        fixture = Phase(*args, **kwargs)
        self.addCleanup(fixture.close)
        return fixture

    def test_consumer_manifest_images(self):
        # T1
        for scenario in ('C01', 'C03', 'C10', 'C18', 'C02'):
            for phase in ('C0', 'C1'):
                with self.subTest(scenario=scenario, phase=phase):
                    fixture = self.phase(scenario, phase)
                    code, manifest, receipt = fixture.run_archive()
                    self.assertEqual(0, code)
                    images = manifest['run']['images']
                    self.assertEqual({'loadgen', 'verifier', 'probe', 'enrichment'}, set(images))
                    self.assertIsNone(images['probe'])
                    self.assertEqual(f'archive123.azurecr.io/parchwell/enrichment@{DIGEST}', images['enrichment'])

    def test_image_key_sets_by_scenario(self):
        # T3
        fixture = self.phase()
        code, manifest, _ = fixture.run_archive()
        self.assertEqual(0, code)
        reference = f'archive123.azurecr.io/parchwell/%s@{DIGEST}'
        def variant(scenario, keys, enrichment=None):
            value = copy.deepcopy(manifest)
            value['run']['scenario_id'] = scenario
            value['run']['images'] = {key: (None if key == 'probe' else reference % key) for key in keys}
            if enrichment is not None:
                value['run']['images']['enrichment'] = enrichment
            return value
        four, three = ('loadgen', 'verifier', 'probe', 'enrichment'), ('loadgen', 'verifier', 'probe')
        wrong = f'x.azurecr.io/parchwell/loadgen@{DIGEST}'
        cases = [(variant('C03', four), True), (variant('C03', three), False), (variant('B04', four), False),
                 (variant('B04', three), True), (variant('C03', four, wrong), False),
                 (variant('C06', four), True), (variant('C06', three), False),
                 (variant('C04', four), True), (variant('C04', three), False)]
        for index, (value, accepted) in enumerate(cases):
            with self.subTest(case=index):
                if accepted:
                    archive.validate_manifest(value)
                else:
                    with self.assertRaises(archive.InvalidArchiveConfig):
                        archive.validate_manifest(value)
                self.assertEqual(accepted, pack._context(value['run']))

    def test_missing_enrichment_image_is_a_gap(self):
        # T3, last sentence, and requirement 2: the image is absent or null.
        for null in (False, True):
            with self.subTest(null=null):
                fixture = self.phase()
                if null:
                    fixture.h.phase['images']['enrichment'] = None
                else:
                    del fixture.h.phase['images']['enrichment']
                code, manifest, _ = fixture.run_archive()
                self.assertEqual(1, code)
                self.assertIsNone(manifest['run']['images']['enrichment'])
                self.assertEqual(1, len(gaps(manifest, 'image identity unavailable')))
                self.assertEqual(1, len(manifest['gaps']))

    def test_readiness_projection(self):
        # T4
        run, job = 'c03-42-1', 'c03-42-1-c0-r1-consumer-readiness'
        def project(**fields):
            record = {'mode': 'consumer-readiness', 'repeat': 1, 'job': job, 'outcome': 'ready',
                      'polls': 3, 'elapsed_seconds': 12, 'last_condition': 'ready', **fields}
            for key in [key for key, value in fields.items() if value is KeyError]:
                del record[key]
            return json.loads(archive.project_phase_status({'run_id': run, 'phase': 'C0', 'modes': [record]}))['modes'][0]
        nulls = {key: None for key in ('render', 'apply', 'wait', 'collect', 'delete', 'confirm')}
        for condition in archive.READINESS_CONDITIONS:
            with self.subTest(condition=condition):
                self.assertEqual(condition, project(last_condition=condition)['last_condition'])
        accepted = [({}, 'ready', 3, 12, 'ready'),
                    ({'outcome': 'not_observed', 'polls': 60, 'elapsed_seconds': 300, 'last_condition': 'list_failed'}, 'not_observed', 60, 300, 'list_failed'),
                    ({'outcome': 'not_attempted', 'polls': 0, 'elapsed_seconds': 0, 'last_condition': None}, 'not_attempted', 0, 0, None)]
        for fields, outcome, polls, elapsed, condition in accepted:
            with self.subTest(outcome=outcome):
                self.assertEqual({'job': job, 'mode': 'consumer-readiness', 'repeat': 1, 'outcome': outcome, **nulls,
                                  'polls': polls, 'elapsed_seconds': elapsed, 'last_condition': condition}, project(**fields))
        rejected = [{'polls': -1}, {'polls': True}, {'elapsed_seconds': 1.5}, {'elapsed_seconds': -1}, {'last_condition': 'other'},
                    {'outcome': 'complete'}, {'polls': KeyError}, {'elapsed_seconds': KeyError}, {'last_condition': KeyError}]
        for fields in rejected:
            with self.subTest(fields=fields), self.assertRaises(archive.InvalidArchiveConfig):
                project(**fields)
        with self.assertRaises(archive.InvalidArchiveConfig):
            archive.project_phase_status({'run_id': run, 'phase': 'C0', 'modes': [
                {'mode': 'verify', 'repeat': 1, 'job': 'c03-42-1-c0-r1-verify', 'outcome': 'ready'}]})

    def test_complete_consumer_phase(self):
        # T5
        fixture = self.phase()
        code, manifest, receipt = fixture.run_archive()
        self.assertEqual([], manifest['gaps'])
        self.assertEqual(0, code)
        self.assertTrue(manifest['archive_complete'])
        self.assertEqual(26, len(manifest['expected_units']))
        self.assertEqual([], manifest['captures'])
        objects = {o['source']['name']: o for o in manifest['objects']}
        blob = objects[fixture.blob_name(1, 'consumer-subject', 1)]
        self.assertEqual('consumer_record', blob['kind'])
        self.assertEqual('verified', blob['state'])
        self.assertEqual('v1/' + 'a' * 40 + '/42/1/c03-42-1/C0/objects/consumer-record/' + fixture.blob_name(1, 'consumer-subject', 1),
                         blob['destination_name'])
        start = objects['c03-42-1/C0/r1/consumer-start.json']
        self.assertEqual(('verifier_output', 'verified', True), (start['kind'], start['state'], start['required']))
        kinds = {o['kind'] for o in manifest['objects']}
        self.assertTrue({'consumer_registration', 'consumer_completion', 'consumer_record'} <= kinds)
        self.assertNotIn(fixture.blob_name(1, 'consumer-subject', 2), objects)

    def test_killed_subject_without_completion(self):
        # T6: a self-killed subject writes no completion and, at shutdown only, no native index (plan section 12, D2).
        fixture = self.phase()
        for repeat in range(1, 6):
            subject = 'consumer-subject'
            fixture.member(repeat, subject, blobs=1, completion=False)
            for index in (1,):
                del fixture.h.cli.blobs[('source123', 'consumer-record', fixture.blob_name(repeat, subject, index))]
            del fixture.h.cli.blobs[('source123', 'consumer-record', fixture.root(repeat, subject) + 'completion.json')]
            del fixture.h.cli.blobs[('source123', 'native-monitoring',
                                     f'c03-42-1/C0/{fixture.job(repeat, subject)}/uid/native-monitoring/index.json')]
        code, manifest, receipt = fixture.run_archive()
        self.assertEqual(1, code)
        self.assertFalse(manifest['archive_complete'])
        self.assertEqual([], [g for g in manifest['gaps'] if g['boundary'].startswith('consumer ')])
        for repeat in range(1, 6):
            subject = [o for o in manifest['objects'] if o['source']['name'].startswith(fixture.root(repeat, 'consumer-subject'))]
            self.assertEqual(1, sum(o['kind'] == 'consumer_record' for o in subject))
            self.assertEqual(0, sum(o['kind'] == 'consumer_completion' for o in subject))
        expected = set()
        for repeat in range(1, 6):
            job = fixture.job(repeat, 'consumer-subject')
            expected.add(('source_missing', 'source properties', f'c03-42-1/C0/{job}/uid/native-monitoring/index.json', None))
            expected.add(('monitoring_incomplete', 'native index unavailable', None, job))
        self.assertEqual(expected, {(g['code'], g['boundary'], g['object_name'], g['expected_unit']) for g in manifest['gaps']})

    def native_gaps(self, manifest):
        return {(g['code'], g['boundary'], g['object_name'], g['expected_unit']) for g in manifest['gaps']}

    def test_native_stage_after_deadline_names_the_deadline(self):
        # Issue 549 T1: the native stage runs last, so a spent deadline fails every index with `deadline`.
        for phase in ('C0', 'C1'):
            with self.subTest(phase=phase):
                fixture = self.phase('C03', phase)
                # Start from the real reading: digest() binds its default clock at import, so the patch
                # below does not reach it, and a constant start would fail on a long-running host.
                start = archive.time.monotonic()
                clock = [start]
                original = archive.collect_native_monitoring

                def late(*args, **kwargs):
                    clock[0] = start + archive.ArchiveDeadlineSeconds + 1
                    return original(*args, **kwargs)

                with mock.patch.object(archive.time, 'monotonic', lambda: clock[0]), \
                        mock.patch.object(archive, 'collect_native_monitoring', late):
                    code, manifest, receipt = fixture.run_archive()
                self.assertEqual(1, code)
                self.assertFalse(receipt['archive_complete'])
                self.assertIsNone(receipt['completion'])
                indexes = [o for o in manifest['objects'] if o['kind'] == 'native_monitoring_index']
                self.assertEqual(25, len(indexes))
                self.assertEqual({('failed', 'deadline')}, {(o['state'], o['gap_code']) for o in indexes})
                expected = set()
                for repeat in range(1, 6):
                    for mode in ('consumer-subject', 'consumer-witness', 'loadgen', 'start-line', 'verify'):
                        job = fixture.job(repeat, mode)
                        expected.add(('deadline', 'global deadline', f'c03-42-1/{phase}/{job}/uid/native-monitoring/index.json', None))
                        expected.add(('monitoring_incomplete', 'native index failed: deadline', None, job))
                self.assertEqual(50, len(manifest['gaps']))
                self.assertEqual(expected, self.native_gaps(manifest))
                self.assertEqual([], gaps(manifest, 'native index unavailable'))

    def test_native_index_transport_failure_names_transport(self):
        # Issue 549 T2
        fixture = self.phase()
        job = fixture.job(2, 'consumer-witness')
        path = f'c03-42-1/C0/{job}/uid/native-monitoring/index.json'
        real = fixture.h.cli

        def failing(args, deadline):
            if args[3] == 'show' and args[args.index('--name') + 1] == path:
                return 1, b'', b'AuthorizationPermissionMismatch'
            return real(args, deadline)

        fixture.h.cli = failing
        code, manifest, receipt = fixture.run_archive()
        self.assertEqual(1, code)
        self.assertEqual({('transport', 'properties', path, None),
                          ('monitoring_incomplete', 'native index failed: transport', None, job)}, self.native_gaps(manifest))

    def test_native_index_contract_failure_names_its_code(self):
        # Issue 549 T3
        fixture = self.phase()
        job = fixture.job(3, 'verify')
        path = f'c03-42-1/C0/{job}/uid/native-monitoring/index.json'
        fixture.h.cli.blobs[('source123', 'native-monitoring', path)] = b'{}'
        code, manifest, receipt = fixture.run_archive()
        self.assertEqual(1, code)
        index = next(o for o in manifest['objects'] if o['source']['name'] == path)
        self.assertEqual(('failed', 'monitoring_incomplete'), (index['state'], index['gap_code']))
        self.assertEqual({('monitoring_incomplete', 'native index contract', path, None),
                          ('monitoring_incomplete', 'native index failed: monitoring_incomplete', None, job)},
                         self.native_gaps(manifest))

    def test_native_index_beyond_object_limit_stays_unavailable(self):
        # Issue 549 T6: no object exists for the unit, so the boundary keeps its absent-index meaning.
        fixture = self.phase()
        with mock.patch.object(archive, 'ArchiveMaxObjects', 217):
            code, manifest, receipt = fixture.run_archive()
        job = fixture.job(5, 'verify')
        path = f'c03-42-1/C0/{job}/uid/native-monitoring/index.json'
        self.assertEqual(1, code)
        self.assertFalse(receipt['archive_complete'])
        self.assertEqual(215, len(manifest['objects']))
        self.assertEqual(24, sum(o['kind'] == 'native_monitoring_index' for o in manifest['objects']))
        self.assertNotIn(path, [o['source']['name'] for o in manifest['objects']])
        self.assertEqual({('object_limit', 'data object count', path, None),
                          ('monitoring_incomplete', 'native index unavailable', None, job)}, self.native_gaps(manifest))
        self.assertEqual([], [g for g in manifest['gaps'] if g['boundary'].startswith('native index failed:')])

    def test_extra_record_blob_after_completion_count(self):
        # T7
        fixture = self.phase()
        fixture.member(1, 'consumer-witness', rows=5, blobs=1)
        fixture.h.cli.put('consumer-record', fixture.blob_name(1, 'consumer-witness', 1), b'{}\n')
        code, manifest, receipt = fixture.run_archive()
        name = fixture.blob_name(1, 'consumer-witness', 1)
        self.assertEqual(1, code)
        self.assertFalse(manifest['archive_complete'])
        self.assertEqual([('monitoring_incomplete', 'consumer record inventory', name)],
                         [(g['code'], g['boundary'], g['object_name']) for g in manifest['gaps']])
        self.assertNotIn(name, {o['source']['name'] for o in manifest['objects']})

    def test_missing_record_blob_named_by_completion(self):
        # T8
        fixture = self.phase()
        fixture.member(1, 'consumer-subject', rows=40001, blobs=2)
        name = fixture.blob_name(1, 'consumer-subject', 1)
        del fixture.h.cli.blobs[('source123', 'consumer-record', name)]
        code, manifest, _ = fixture.run_archive()
        self.assertEqual(1, code)
        self.assertEqual([('source_missing', 'source properties', name)],
                         [(g['code'], g['boundary'], g['object_name']) for g in manifest['gaps']])
        self.assertEqual('missing', next(o for o in manifest['objects'] if o['source']['name'] == name)['state'])

    def test_registration_identity_mismatch(self):
        # T9
        for field, value in (('pod_uid', 'other'), ('role', 'witness')):
            with self.subTest(field=field):
                fixture = self.phase()
                root = fixture.root(2, 'consumer-subject')
                key = ('source123', 'consumer-record', root + 'registration.json')
                document = json.loads(fixture.h.cli.blobs[key])
                document[field] = value
                fixture.h.cli.put('consumer-record', root + 'registration.json', document)
                code, manifest, _ = fixture.run_archive()
                self.assertEqual(1, code)
                self.assertEqual([('monitoring_incomplete', 'consumer registration identity', root + 'registration.json')],
                                 [(g['code'], g['boundary'], g['object_name']) for g in manifest['gaps']])
                self.assertEqual('verified', next(o for o in manifest['objects'] if o['source']['name'] == root + 'registration.json')['state'])

    def test_registration_other_identity_fields(self):
        # 8.1: each remaining identity field is checked, and a non-object or oversize document fails the same way.
        mutations = {'run_id': 'c03-42-2', 'phase': 'C1', 'scenario_id': 'C01', 'configuration_id': 'C1', 'repeat_number': 3,
                     'job_name': 'other', 'pod_name': 'other', 'instance_id': 'other', 'source_commit': 'b' * 40, 'kind': 'consumer_completion'}
        for field, value in mutations.items():
            with self.subTest(field=field):
                fixture = self.phase()
                root = fixture.root(1, 'consumer-witness')
                key = ('source123', 'consumer-record', root + 'registration.json')
                document = json.loads(fixture.h.cli.blobs[key])
                document[field] = value
                fixture.h.cli.put('consumer-record', root + 'registration.json', document)
                _, manifest, _ = fixture.run_archive()
                self.assertEqual(1, len(gaps(manifest, 'consumer registration identity')))
        for body in (b'[]', b'x' * 65537):
            with self.subTest(body=body[:4]):
                fixture = self.phase()
                root = fixture.root(1, 'consumer-witness')
                fixture.h.cli.put('consumer-record', root + 'registration.json', body)
                _, manifest, _ = fixture.run_archive()
                self.assertEqual(1, len(gaps(manifest, 'consumer registration identity')))

    def test_completion_wrong_kind(self):
        # T9b
        fixture = self.phase()
        root = fixture.root(2, 'consumer-witness')
        key = ('source123', 'consumer-record', root + 'completion.json')
        document = json.loads(fixture.h.cli.blobs[key])
        document['kind'] = 'consumer_registration'
        fixture.h.cli.put('consumer-record', root + 'completion.json', document)
        _, manifest, _ = fixture.run_archive()
        self.assertEqual([('monitoring_incomplete', 'consumer completion contract', root + 'completion.json')],
                         [(g['code'], g['boundary'], g['object_name']) for g in manifest['gaps']])
        objects = {o['source']['name']: o for o in manifest['objects']}
        self.assertEqual('verified', objects[root + 'record/000000.jsonl']['state'])
        self.assertEqual('verified', objects[root + 'record/000001.jsonl']['state'])

    def test_completion_fields_are_checked(self):
        # 8.2: each completion field and its boundary.
        cases = {'rows': -1, 'messages_processed': True, 'record_blobs': 3, 'run_id': 'other', 'pod_uid': 'other', 'role': 'subject'}
        for field, value in cases.items():
            with self.subTest(field=field):
                fixture = self.phase()
                root = fixture.root(1, 'consumer-witness')
                key = ('source123', 'consumer-record', root + 'completion.json')
                document = json.loads(fixture.h.cli.blobs[key])
                document[field] = value
                fixture.h.cli.put('consumer-record', root + 'completion.json', document)
                _, manifest, _ = fixture.run_archive()
                self.assertEqual(1, len(gaps(manifest, 'consumer completion contract')))
        # A completion that matches registration's pod_name field is not required to carry it.
        fixture = self.phase()
        _, manifest, _ = fixture.run_archive()
        self.assertEqual([], manifest['gaps'])

    def test_record_blob_count_boundaries(self):
        # 8.2: record_blobs is (rows + 39999) // 40000, tested below, at and above each blob boundary and for no rows.
        cases = [(0, 0, True), (0, 1, False), (1, 1, True), (1, 0, False), (39999, 1, True), (40000, 1, True), (40000, 2, False),
                 (40001, 2, True), (40001, 1, False), (80000, 2, True), (80000, 3, False), (80001, 3, True)]
        for rows, blobs, accepted in cases:
            with self.subTest(rows=rows, record_blobs=blobs):
                fixture = self.phase()
                fixture.member(1, 'consumer-witness', rows=rows, blobs=blobs)
                root = fixture.root(1, 'consumer-witness')
                for key in [key for key in fixture.h.cli.blobs if key[1] == 'consumer-record' and key[2].startswith(root + 'record/')]:
                    del fixture.h.cli.blobs[key]
                for index in range(min(blobs, 3) if accepted else 1):
                    fixture.h.cli.put('consumer-record', f'{root}record/{index:06d}.jsonl', b'{}\n')
                _, manifest, _ = fixture.run_archive()
                contract = gaps(manifest, 'consumer completion contract')
                self.assertEqual(0 if accepted else 1, len(contract))
                if accepted:
                    self.assertEqual([], manifest['gaps'])

    def test_invalid_completion_falls_back_to_probe(self):
        # T10
        fixture = self.phase()
        fixture.member(1, 'consumer-subject', rows=5, blobs=1)
        root = fixture.root(1, 'consumer-subject')
        del fixture.h.cli.blobs[('source123', 'consumer-record', root + 'record/000001.jsonl')]
        document = json.loads(fixture.h.cli.blobs[('source123', 'consumer-record', root + 'completion.json')])
        document['record_blobs'] = 3
        fixture.h.cli.put('consumer-record', root + 'completion.json', document)
        _, manifest, _ = fixture.run_archive()
        self.assertEqual([('monitoring_incomplete', 'consumer completion contract', root + 'completion.json')],
                         [(g['code'], g['boundary'], g['object_name']) for g in manifest['gaps']])
        objects = {o['source']['name']: o for o in manifest['objects']}
        self.assertEqual('verified', objects[root + 'record/000000.jsonl']['state'])
        self.assertNotIn(root + 'record/000001.jsonl', objects)
        self.assertFalse(any(g['code'] == 'source_missing' for g in manifest['gaps']))

    def test_missing_first_record_blob(self):
        # T11
        fixture = self.phase()
        fixture.member(1, 'consumer-subject', blobs=0, completion=False)
        root = fixture.root(1, 'consumer-subject')
        for key in [key for key in fixture.h.cli.blobs if key[1] == 'consumer-record' and key[2].startswith(root + 'record/')]:
            del fixture.h.cli.blobs[key]
        del fixture.h.cli.blobs[('source123', 'consumer-record', root + 'completion.json')]
        _, manifest, _ = fixture.run_archive()
        self.assertEqual([('monitoring_incomplete', 'consumer record inventory', root + 'record/000000.jsonl')],
                         [(g['code'], g['boundary'], g['object_name']) for g in manifest['gaps']])

    def test_probe_gap_stops(self):
        # T11b
        fixture = self.phase()
        root = fixture.root(1, 'consumer-subject')
        del fixture.h.cli.blobs[('source123', 'consumer-record', root + 'completion.json')]
        fixture.h.cli.put('consumer-record', root + 'record/000002.jsonl', b'{}\n')
        failing = root + 'record/000001.jsonl'
        original = fixture.h.cli.__call__
        def command(args, deadline):
            if args[3] == 'show' and args[args.index('--name') + 1] == failing:
                fixture.h.cli.calls.append(args)
                return 1, b'', b'ServerBusy'
            return original(args, deadline)
        fixture.h.cli = type('CLI', (), {'__call__': staticmethod(command), 'blobs': fixture.h.cli.blobs,
                                         'calls': fixture.h.cli.calls, 'put': fixture.h.cli.put})()
        _, manifest, _ = fixture.run_archive()
        self.assertEqual([('transport', 'properties', failing)],
                         [(g['code'], g['boundary'], g['object_name']) for g in manifest['gaps']])
        names = {o['source']['name'] for o in manifest['objects']}
        self.assertIn(root + 'record/000000.jsonl', names)
        self.assertNotIn(root + 'record/000002.jsonl', names)
        shown = [args[args.index('--name') + 1] for args in fixture.h.cli.calls if args[3] == 'show']
        self.assertNotIn(root + 'record/000002.jsonl', shown)

    def test_probe_stops_at_the_object_limit(self):
        fixture = self.phase()
        root = fixture.root(1, 'consumer-subject')
        del fixture.h.cli.blobs[('source123', 'consumer-record', root + 'completion.json')]
        for index in range(2, 40):
            fixture.h.cli.put('consumer-record', f'{root}record/{index:06d}.jsonl', b'{}\n')
        original = archive.ArchiveMaxObjects
        archive.ArchiveMaxObjects = 30
        self.addCleanup(setattr, archive, 'ArchiveMaxObjects', original)
        _, manifest, _ = fixture.run_archive()
        limit = [g for g in manifest['gaps'] if g['code'] == 'object_limit']
        self.assertGreaterEqual(len(limit), 1)
        shown = [args[args.index('--name') + 1] for args in fixture.h.cli.calls if args[3] == 'show']
        self.assertLess(sum(name.startswith(root + 'record/') for name in shown), 38)

    def test_missing_readiness_record(self):
        # T12
        fixture = self.phase()
        fixture.h.status['modes'] = [r for r in fixture.h.status['modes'] if not (r['mode'] == 'consumer-readiness' and r['repeat'] == 1)]
        _, manifest, _ = fixture.run_archive()
        self.assertEqual([('monitoring_incomplete', 'missing readiness status', None, 'c03-42-1-c0-r1-consumer-readiness')],
                         [(g['code'], g['boundary'], g['object_name'], g['expected_unit']) for g in manifest['gaps']])
        self.assertFalse(any(u['mode'] == 'consumer-readiness' for u in manifest['expected_units']))

    def test_unstarted_member_job(self):
        # T13
        fixture = self.phase()
        modes = fixture.h.status['modes']
        for record in modes:
            if record.get('repeat') == 5:
                if record['mode'] == 'consumer-readiness':
                    record.update(outcome='not_attempted', polls=None, elapsed_seconds=None, last_condition=None, reason='orchestration_deadline')
                else:
                    record.update(apply=None, collect=None, outcome='not_attempted', reason='orchestration_deadline')
        for mode in MEMBERS + ('start-line', 'verify', 'loadgen'):
            job = fixture.job(5, mode)
            for key in [key for key in fixture.h.cli.blobs if f'/{job}/' in key[2]]:
                del fixture.h.cli.blobs[key]
        for key in [key for key in fixture.h.cli.blobs if key[1] in ('verifier', 'ledger', 'consumer-record') and '/r5/' in key[2]]:
            del fixture.h.cli.blobs[key]
        _, manifest, _ = fixture.run_archive()
        required = {g['expected_unit'] for g in manifest['gaps'] if g['boundary'] == 'required job not started'}
        self.assertEqual({fixture.job(5, mode) for mode in MEMBERS + ('start-line', 'verify')}, required)
        objects = {o['source']['name']: o for o in manifest['objects']}
        for leaf in ('start-line.json', 'broker-inventory.json', 'start-line-completion.json', 'consumer-start.json', 'result.json', 'verify-completion.json'):
            self.assertEqual('not_started', objects[f'c03-42-1/C0/r5/{leaf}']['state'])
        self.assertFalse(any('/r5/consumer/' in name for name in objects))

    def test_unplanned_consumer_record_rejected(self):
        # Requirement 5 is on main; this checks it still holds with readiness records present.
        for extra in ({'mode': 'consumer-subject', 'repeat': 6, 'job': 'c03-42-1-c0-r6-consumer-subject', 'apply': 0, 'collect': 0, 'outcome': 'failed'},
                      readiness_record('c03-42-1', 'C0', 1)):
            with self.subTest(mode=extra['mode'], repeat=extra['repeat']):
                fixture = self.phase()
                fixture.h.status['modes'].append(extra)
                _, manifest, _ = fixture.run_archive()
                self.assertEqual(1, len(gaps(manifest, 'inventory construction')))

    def test_fixed_inventory_scenario_argument(self):
        # Requirement 9: the scenario argument is optional and adds the consumer start snapshot for consumer start-lines only.
        modes = [{'mode': 'start-line', 'repeat': 1, 'apply': 0}]
        plain = archive.ordinary_fixed_inventory('c03-42-1', 'C0', modes)
        self.assertEqual(3, len(plain))
        self.assertEqual(plain, archive.ordinary_fixed_inventory('c03-42-1', 'C0', modes, 'B04'))
        names = [item['name'] for item in archive.ordinary_fixed_inventory('c03-42-1', 'C0', modes, 'C03')]
        self.assertEqual(sorted([item['name'] for item in plain] + ['c03-42-1/C0/r1/consumer-start.json']), names)
        unstarted = archive.ordinary_fixed_inventory('c03-42-1', 'C0', [{'mode': 'start-line', 'repeat': 1, 'apply': None}], 'C03')
        self.assertEqual({'not_started'}, {item['state'] for item in unstarted})
        self.assertEqual(4, len(unstarted))


PROCESSED = b'{"schema_version":1,"kind":"processed","row_sequence":0}\n'
KILL_INTENT = b'{"schema_version":1,"kind":"kill_intent","row_sequence":1,"partition":0,"offset":0}\n'


class SelfKillArchiveTests(unittest.TestCase):
    """Issue 510 plan, section 16: the expected absence of a self-killed subject's native-monitoring index."""

    def phase(self, *args, **kwargs):
        fixture = Phase(*args, **kwargs)
        self.addCleanup(fixture.close)
        return fixture

    def kill(self, fixture, repeat, *blobs, index=False):
        """Rewrite one repeat's subject as a killed member: no completion, the given record blobs, no native index."""
        subject = 'consumer-subject'
        fixture.member(repeat, subject, blobs=0, completion=False)
        stored = fixture.h.cli.blobs
        for name in [key for key in stored if key[1] == 'consumer-record'
                     and key[2].startswith(fixture.root(repeat, subject) + 'record/')]:
            del stored[name]
        for number, body in enumerate(blobs):
            stored[('source123', 'consumer-record', fixture.blob_name(repeat, subject, number))] = body
        stored.pop(('source123', 'consumer-record', fixture.root(repeat, subject) + 'completion.json'), None)
        if not index:
            stored.pop(('source123', 'native-monitoring', self.index_name(fixture, repeat, subject)), None)

    def index_name(self, fixture, repeat, mode):
        return f'{fixture.run}/{fixture.phase}/{fixture.job(repeat, mode)}/uid/native-monitoring/index.json'

    def kill_all(self, fixture, *blobs):
        for repeat in range(1, 6):
            self.kill(fixture, repeat, *(blobs or (PROCESSED + KILL_INTENT,)))

    def gap_set(self, manifest):
        return {(g['code'], g['boundary'], g['object_name'], g['expected_unit']) for g in manifest['gaps']}

    def index_of(self, manifest, name):
        return next(o for o in manifest['objects'] if o['source']['name'] == name)

    def assert_absence(self, fixture, manifest, repeat):
        name = self.index_name(fixture, repeat, 'consumer-subject')
        self.assertEqual({
            'kind': 'native_monitoring_index',
            'source': {'container': 'native-monitoring', 'name': name, 'etag': None},
            'destination_name': f'v1/{"a" * 40}/42/1/{fixture.run}/{fixture.phase}/objects/native-monitoring/{name}',
            'required': False, 'repeat': repeat, 'capture_id': None, 'bytes': None, 'sha256': None,
            'destination_etag': None, 'state': 'missing', 'gap_code': 'configured_self_kill'}, self.index_of(manifest, name))

    def assert_two_gaps(self, fixture, manifest, repeat):
        name = self.index_name(fixture, repeat, 'consumer-subject')
        job = fixture.job(repeat, 'consumer-subject')
        self.assertEqual({('source_missing', 'source properties', name, None),
                          ('monitoring_incomplete', 'native index unavailable', None, job)},
                         {g for g in self.gap_set(manifest) if g[2] == name or g[3] == job})

    def test_c10_expected_absence(self):
        # T20
        fixture = self.phase('C10', 'C0')
        self.kill_all(fixture)
        code, manifest, receipt = fixture.run_archive()
        self.assertEqual(0, code)
        self.assertTrue(manifest['archive_complete'])
        self.assertEqual([], manifest['gaps'])
        for repeat in range(1, 6):
            self.assert_absence(fixture, manifest, repeat)
        self.assertEqual(manifest['totals']['expected_objects'], manifest['totals']['verified_objects'])

    def test_c01_expected_absence(self):
        # T21
        fixture = self.phase('C01', 'C1')
        self.kill_all(fixture)
        code, manifest, receipt = fixture.run_archive()
        self.assertEqual(0, code)
        self.assertTrue(manifest['archive_complete'])
        self.assertEqual([], manifest['gaps'])
        for repeat in range(1, 6):
            self.assert_absence(fixture, manifest, repeat)
        self.assertEqual(manifest['totals']['expected_objects'], manifest['totals']['verified_objects'])

    def test_last_row_of_last_blob_decides(self):
        # T22
        fixture = self.phase('C10', 'C0')
        self.kill_all(fixture)
        self.kill(fixture, 1, KILL_INTENT + PROCESSED, PROCESSED + KILL_INTENT)
        code, manifest, receipt = fixture.run_archive()
        self.assertEqual(0, code)
        self.assertTrue(manifest['archive_complete'])
        self.assertEqual([], manifest['gaps'])
        self.assertEqual(manifest['totals']['expected_objects'], manifest['totals']['verified_objects'])
        for repeat in range(1, 6):
            self.assert_absence(fixture, manifest, repeat)

    def test_kill_intent_not_last_row_is_a_gap(self):
        # T23
        fixture = self.phase('C10', 'C0')
        self.kill_all(fixture)
        self.kill(fixture, 1, KILL_INTENT + PROCESSED)
        code, manifest, receipt = fixture.run_archive()
        self.assertEqual(1, code)
        self.assert_two_gaps(fixture, manifest, 1)
        self.assertEqual(2, len(manifest['gaps']))
        index = self.index_of(manifest, self.index_name(fixture, 1, 'consumer-subject'))
        self.assertEqual((True, 'missing', 'source_missing'), (index['required'], index['state'], index['gap_code']))

    def test_unparsable_last_row_is_a_gap(self):
        # T24
        fixture = self.phase('C10', 'C0')
        self.kill_all(fixture)
        self.kill(fixture, 1, b'not json\n')
        code, manifest, receipt = fixture.run_archive()
        self.assertEqual(1, code)
        self.assert_two_gaps(fixture, manifest, 1)
        self.assertEqual(2, len(manifest['gaps']))
        index = self.index_of(manifest, self.index_name(fixture, 1, 'consumer-subject'))
        self.assertEqual((True, 'missing', 'source_missing'), (index['required'], index['state'], index['gap_code']))

    def test_subject_with_completion_is_a_gap(self):
        # T25
        fixture = self.phase('C10', 'C0')
        self.kill_all(fixture)
        self.kill(fixture, 1, PROCESSED + KILL_INTENT)
        identity = fixture.identity(1, 'consumer-subject')
        fixture.h.cli.put('consumer-record', fixture.root(1, 'consumer-subject') + 'completion.json',
                          {'schema_version': 1, 'kind': 'consumer_completion', **identity, 'rows': 2, 'record_blobs': 1,
                           'messages_processed': 1, 'closed_utc': '2026-11-17T00:00:01Z'})
        code, manifest, receipt = fixture.run_archive()
        self.assertEqual(1, code)
        self.assert_two_gaps(fixture, manifest, 1)
        self.assertEqual(2, len(manifest['gaps']))
        index = self.index_of(manifest, self.index_name(fixture, 1, 'consumer-subject'))
        self.assertEqual((True, 'missing', 'source_missing'), (index['required'], index['state'], index['gap_code']))

    def test_witness_index_stays_a_gap(self):
        # T26
        fixture = self.phase('C10', 'C0')
        self.kill_all(fixture)
        del fixture.h.cli.blobs[('source123', 'native-monitoring', self.index_name(fixture, 2, 'consumer-witness'))]
        code, manifest, receipt = fixture.run_archive()
        self.assertEqual(1, code)
        name, job = self.index_name(fixture, 2, 'consumer-witness'), fixture.job(2, 'consumer-witness')
        self.assertEqual({('source_missing', 'source properties', name, None),
                          ('monitoring_incomplete', 'native index unavailable', None, job)}, self.gap_set(manifest))

    def test_registration_identity_gap_keeps_the_index_gap(self):
        # T27
        fixture = self.phase('C10', 'C0')
        self.kill_all(fixture)
        key = ('source123', 'consumer-record', fixture.root(4, 'consumer-subject') + 'registration.json')
        document = json.loads(fixture.h.cli.blobs[key])
        document['instance_id'] = 'other'
        fixture.h.cli.blobs[key] = encoded(document)
        code, manifest, receipt = fixture.run_archive()
        self.assertEqual(1, code)
        self.assertIn(('monitoring_incomplete', 'consumer registration identity', key[2], None), self.gap_set(manifest))
        self.assert_two_gaps(fixture, manifest, 4)
        self.assertEqual(3, len(manifest['gaps']))

    def test_index_transport_failure_stays_the_base_gap(self):
        # T28
        fixture = self.phase('C10', 'C0')
        self.kill_all(fixture)
        name, job = self.index_name(fixture, 3, 'consumer-subject'), fixture.job(3, 'consumer-subject')
        real = fixture.h.cli

        def failing(args, deadline):
            if args[3] == 'show' and args[args.index('--name') + 1] == name:
                return 1, b'', b'AuthorizationPermissionMismatch'
            return real(args, deadline)

        fixture.h.cli = failing
        code, manifest, receipt = fixture.run_archive()
        self.assertEqual(1, code)
        self.assertEqual({('transport', 'properties', name, None),
                          ('monitoring_incomplete', 'native index failed: transport', None, job)}, self.gap_set(manifest))

    def test_present_index_is_retained(self):
        # T29
        fixture = self.phase('C10', 'C0')
        for repeat in range(1, 5):
            self.kill(fixture, repeat, PROCESSED + KILL_INTENT)
        self.kill(fixture, 5, PROCESSED + KILL_INTENT, index=True)
        name = self.index_name(fixture, 5, 'consumer-subject')
        code, manifest, receipt = fixture.run_archive()
        self.assertEqual(0, code)
        self.assertEqual('verified', self.index_of(manifest, name)['state'])
        self.assertEqual([], [o for o in manifest['objects'] if o['source']['name'] == name and o['gap_code'] == 'configured_self_kill'])
        for repeat in range(1, 5):
            self.assert_absence(fixture, manifest, repeat)

    def test_validator_accepts_only_the_expected_absence(self):
        # T30
        fixture = self.phase('C10', 'C0')
        self.kill_all(fixture)
        code, manifest, receipt = fixture.run_archive()
        self.assertEqual(0, code)
        self.assertEqual(receipt['identity'], archive.validate_manifest(copy.deepcopy(manifest)))
        name = self.index_name(fixture, 1, 'consumer-subject')
        changes = (lambda o: o.update(kind='consumer_record'), lambda o: o.update(required=True),
                   lambda o: o.update(state='failed'), lambda o: o.update(bytes=0),
                   lambda o: o['source'].update(etag='"x"'))
        for number, change in enumerate(changes):
            with self.subTest(change=number):
                variant = copy.deepcopy(manifest)
                change(next(o for o in variant['objects'] if o['source']['name'] == name))
                with self.assertRaises(archive.InvalidArchiveConfig):
                    archive.validate_manifest(variant)
        variant = copy.deepcopy(manifest)
        variant['gaps'].append({'code': 'configured_self_kill', 'boundary': 'native index unavailable',
                                'object_name': None, 'expected_unit': fixture.job(1, 'consumer-subject')})
        with self.assertRaises(archive.InvalidArchiveConfig):
            archive.validate_manifest(variant)


STOP_UID = 'uid'


class StopArchiveTests(unittest.TestCase):
    """Plan c18-workflow-verifier, requirements R8, R15 and R16: a C18 subject that its own stop deleted."""

    FOUR_GAPS = ('job collection failed', 'job collection incomplete', 'pod identities or declarations unavailable', 'missing job pod')

    def phase(self, scenario='C18'):
        fixture = Phase(scenario, 'C0')
        self.addCleanup(fixture.close)
        return fixture

    def stop(self, fixture, repeat=1, pod_uid=STOP_UID, stop_uid=STOP_UID, status_gaps=({'kind': 'no_pods'},), receipt=None,
             pod_stop=None, log=True):
        """Rewrite one repeat's subject as a deleted one: no pod at collection time, and the stop step's three files."""
        mode = 'consumer-subject'
        job, pod = fixture.job(repeat, mode), fixture.pods[(repeat, mode)]
        folder = fixture.h.artifacts / job
        record = next(r for r in fixture.h.status['modes'] if r['job'] == job)
        record.update(collect=1, collect_gap=True)
        (folder / 'pods.json').write_bytes(encoded({'items': []}))
        (folder / (pod + '.containers.worker.log')).unlink()
        (folder / 'collection-status.json').write_bytes(
            encoded({'complete': False, 'smoke_marker_valid': False, 'gaps': list(status_gaps)}))
        document = {'schema_version': 1, 'dialect': 'c18_pod_stop', 'pod': pod, 'pod_uid': pod_uid, 'node': 'node',
                    'start_line_returned_at': '2026-11-28T10:00:00.000Z', 'scheduled_at': '2026-11-28T10:01:00.000Z',
                    'issued_at': '2026-11-28T10:01:00.100Z', 'delete_exit_code': 0,
                    'deletion_timestamp': '2026-11-28T10:01:00Z', 'deletion_grace_period_seconds': 30,
                    'watch_started': True, 'watch_events': 3, 'watch_malformed': False,
                    'terminated': {'exit_code': 1, 'signal': 0, 'reason': 'Error', 'started_at': '2026-11-28T09:58:00Z',
                                   'finished_at': '2026-11-28T10:01:02Z'},
                    'terminated_received_at': '2026-11-28T10:01:01.500Z', 'deleted_received_at': '2026-11-28T10:01:03.000Z',
                    'log_stream_started': True, 'failure_line_reason': None}
        document.update(pod_stop or {})
        (folder / 'pod-stop.json').write_bytes(encoded(document))
        (folder / 'pods.stop.json').write_bytes(encoded({'items': [
            {'metadata': {'name': pod, 'uid': stop_uid}, 'spec': {'containers': [{'name': 'enrichment-consumer'}, {'name': 'other'}]},
             'status': {'phase': 'Running', 'containerStatuses': [{'name': 'enrichment-consumer',
                                                                  'state': {'terminated': {'exitCode': 1}}}]}}]}))
        if log:
            (folder / (pod + '.containers.enrichment-consumer.log')).write_bytes(b'line\n')
        fixture.member(repeat, mode, blobs=1, completion=False)
        fixture.h.cli.blobs.pop(('source123', 'consumer-record', fixture.root(repeat, mode) + 'completion.json'), None)
        if receipt is not None:
            fixture.h.cli.put('consumer-record', fixture.root(repeat, mode) + 'stop-receipt.json', {
                'schema_version': 1, 'kind': 'consumer_stop_receipt', **fixture.identity(repeat, mode), **receipt})
        return job, pod

    def names(self, manifest, kind=None):
        return [o['source']['name'] for o in manifest['objects'] if kind is None or o['kind'] == kind]

    def test_deleted_subject_is_archived_from_the_stop_files(self):
        # R8 and R15, first case.
        fixture = self.phase()
        job, pod = self.stop(fixture)
        with mock.patch.object(archive.Collector, 'consumer_member', autospec=True, side_effect=archive.Collector.consumer_member) as member:
            code, manifest, _ = fixture.run_archive()
        self.assertIn(mock.call(mock.ANY, mock.ANY, 1, 'consumer-subject', job, pod, STOP_UID), member.call_args_list)
        self.assertEqual([], [g for g in manifest['gaps'] if g['boundary'] in self.FOUR_GAPS])
        self.assertEqual([], manifest['gaps'])
        names = self.names(manifest)
        self.assertIn(f'{job}/pods.stop.json', names)
        self.assertNotIn(f'{job}/pods.json', names)
        self.assertIn(f'{job}/{pod}.containers.enrichment-consumer.log', names)
        self.assertEqual([f'{job}/pod-stop.json'], self.names(manifest, 'consumer_pod_stop'))
        self.assertTrue(any(n.endswith(pod + '/registration.json') for n in names))
        self.assertEqual(0, code)

    def test_other_gaps_or_a_different_uid_keep_the_existing_gaps(self):
        # R15, second case: the uid differs; and a collector gap beyond no_pods.
        fixture = self.phase()
        job, pod = self.stop(fixture, stop_uid='other-uid')
        code, manifest, _ = fixture.run_archive()
        boundaries = [g['boundary'] for g in manifest['gaps'] if g['expected_unit'] == job]
        for boundary in self.FOUR_GAPS:
            self.assertIn(boundary, boundaries)
        self.assertNotIn(f'{job}/pods.stop.json', self.names(manifest))
        self.assertEqual(1, code)
        fixture = self.phase()
        job, pod = self.stop(fixture, status_gaps=({'kind': 'no_pods'}, {'kind': 'invalid_pod_json'}))
        _, manifest, _ = fixture.run_archive()
        boundaries = [g['boundary'] for g in manifest['gaps'] if g['expected_unit'] == job]
        self.assertIn('job collection failed', boundaries)
        self.assertIn('job collection incomplete', boundaries)
        self.assertNotIn('missing job pod', boundaries)

    def test_pod_stop_keys_are_closed(self):
        fixture = self.phase()
        job, pod = self.stop(fixture, pod_stop={'extra': 1})
        _, manifest, _ = fixture.run_archive()
        self.assertEqual([], self.names(manifest, 'consumer_pod_stop'))
        self.assertIn(('monitoring_incomplete', 'consumer pod stop contract', job),
                      [(g['code'], g['boundary'], g['expected_unit']) for g in manifest['gaps']])
        self.assertIn('job collection failed', [g['boundary'] for g in manifest['gaps']])

    def test_pod_stop_of_an_unavailable_pod_is_archived(self):
        # The stop step writes this file when it found no single running pod (plan R4, R7): null identity, no watch.
        fixture = self.phase()
        job, pod = self.stop(fixture, pod_stop={
            'pod': None, 'pod_uid': None, 'node': None, 'start_line_returned_at': None, 'scheduled_at': None, 'issued_at': None,
            'delete_exit_code': None, 'deletion_timestamp': None, 'deletion_grace_period_seconds': None, 'watch_started': False,
            'watch_events': 0, 'watch_malformed': False, 'terminated': None, 'terminated_received_at': None,
            'deleted_received_at': None, 'log_stream_started': False})
        (fixture.h.artifacts / job / 'pods.stop.json').unlink()
        _, manifest, _ = fixture.run_archive()
        self.assertEqual([f'{job}/pod-stop.json'], self.names(manifest, 'consumer_pod_stop'))
        boundaries = [g['boundary'] for g in manifest['gaps'] if g['expected_unit'] == job]
        self.assertNotIn('consumer pod stop contract', boundaries)
        self.assertIn('missing job pod', boundaries)

    def test_stop_receipt_is_archived_and_checked(self):
        # R16.
        receipt = {'shutdown_outcome': 'ok', 'rows': 1, 'record_blobs': 1, 'messages_processed': 1}
        fixture = self.phase()
        job, pod = self.stop(fixture, receipt=receipt)
        code, manifest, _ = fixture.run_archive()
        self.assertEqual([fixture.root(1, 'consumer-subject') + 'stop-receipt.json'], self.names(manifest, 'consumer_stop_receipt'))
        self.assertEqual([], [g for g in manifest['gaps'] if 'receipt' in g['boundary']])
        self.assertEqual([], manifest['gaps'])
        fixture = self.phase()
        self.stop(fixture)
        _, manifest, _ = fixture.run_archive()
        self.assertEqual([], self.names(manifest, 'consumer_stop_receipt'))
        self.assertEqual([], manifest['gaps'])
        fixture = self.phase()
        self.stop(fixture)
        name = fixture.root(1, 'consumer-subject') + 'stop-receipt.json'
        fixture.h.cli.put('consumer-record', name, {'schema_version': 1, 'kind': 'consumer_stop_receipt',
                                                    **{**fixture.identity(1, 'consumer-subject'), 'pod_uid': 'other'}, **receipt})
        _, manifest, _ = fixture.run_archive()
        self.assertEqual([('monitoring_incomplete', 'consumer stop receipt contract', name)],
                         [(g['code'], g['boundary'], g['object_name']) for g in manifest['gaps']])

    def test_other_scenarios_do_not_read_the_stop_files(self):
        fixture = self.phase('C03')
        job, pod = self.stop(fixture)
        fixture.h.cli.put('consumer-record', fixture.root(1, 'consumer-subject') + 'stop-receipt.json',
                          {'schema_version': 1, 'kind': 'consumer_stop_receipt'})
        _, manifest, _ = fixture.run_archive()
        self.assertEqual([], self.names(manifest, 'consumer_pod_stop'))
        self.assertEqual([], self.names(manifest, 'consumer_stop_receipt'))
        self.assertIn('missing job pod', [g['boundary'] for g in manifest['gaps']])


SUCCESSOR_UID = 'uid-successor'


class C02StopArchiveTests(StopArchiveTests):
    """Plan c02-run T3-4: a C02 stop phase archives as C18's does, under the dialect `c18_pod_stop` and the run prefix `c02`."""

    def phase(self, scenario='C02'):
        return super().phase(scenario)

    def test_the_stop_dialect_of_c02_is_the_c18_dialect(self):
        self.assertEqual('c18_pod_stop', archive.POD_STOP_DIALECTS['C02'])
        self.assertIn('C02', archive.STOP_SCENARIOS)


class C07StopArchiveTests(StopArchiveTests):
    """Plan c07-run T3-6: a C07 stop phase archives as C18's does, under the dialect `c18_pod_stop` and the run prefix `c07`."""

    def phase(self, scenario='C07'):
        if scenario != 'C07':
            return super().phase(scenario)
        fixture = C07Phase()  # defined below: every repeat also has its overlap Job
        self.addCleanup(fixture.close)
        return fixture

    def test_the_stop_dialect_of_c07_is_the_c18_dialect(self):
        self.assertEqual('c18_pod_stop', archive.POD_STOP_DIALECTS['C07'])
        self.assertIn('C07', archive.STOP_SCENARIOS)
        self.assertIn('C07', archive.CONSUMER_SCENARIOS)
        self.assertIn('C07', archive.OVERLAP_SCENARIOS)


class H02ArchiveAdmissionTests(unittest.TestCase):
    """Plan h02-run Z3: H02 is a consumer scenario of the archive, so its members' evidence is kept, and it has no stop."""

    def test_h02_is_a_consumer_scenario_without_a_stop(self):
        self.assertIn('H02', archive.CONSUMER_SCENARIOS)
        self.assertNotIn('H02', archive.STOP_SCENARIOS)


class C09StopArchiveTests(StopArchiveTests):
    """Plan c09-run W3: a C09 stop phase archives as C18's does, in C0 and C1, under the dialect `c18_pod_stop` and the run prefix `c09`."""

    def phase(self, scenario='C09'):
        return super().phase(scenario)

    def test_c09_is_admitted_with_the_c18_dialect(self):
        self.assertEqual('c18_pod_stop', archive.POD_STOP_DIALECTS['C09'])
        self.assertIn('C09', archive.STOP_SCENARIOS)
        self.assertIn('C09', archive.CONSUMER_SCENARIOS)

    def test_c09_c1_with_a_stop_receipt_and_commit_statistics_rows_has_no_gap(self):
        fixture = Phase('C09', 'C1')
        self.addCleanup(fixture.close)
        self.stop(fixture, receipt={'shutdown_outcome': 'ok', 'rows': 1, 'record_blobs': 1, 'messages_processed': 1})
        name = fixture.root(1, 'consumer-subject') + 'record/000000.jsonl'
        fixture.h.cli.put('consumer-record', name, b'{"kind":"commit_statistics"}\n')
        code, manifest, _ = fixture.run_archive()
        self.assertEqual((0, []), (code, manifest['gaps']))
        self.assertIn(name, self.names(manifest))

    def test_c09_refuses_the_c06_dialect(self):
        fixture = self.phase()
        job, _ = self.stop(fixture, pod_stop={'dialect': 'c06_pod_stop', 'end_confirmed_at': None})
        _, manifest, _ = fixture.run_archive()
        self.assertEqual([], self.names(manifest, 'consumer_pod_stop'))
        self.assertIn(('monitoring_incomplete', 'consumer pod stop contract', job),
                      [(g['code'], g['boundary'], g['expected_unit']) for g in manifest['gaps']])


OVERLAP_START = {'schema_version': 1, 'dialect': 'c07_overlap_start', 'first_pod': None, 'first_pod_uid': STOP_UID, 'overlap_job': None,
                 'start_line_returned_at': '2026-11-28T10:01:40.0000000Z', 'scheduled_at': '2026-11-28T10:02:40.0000000Z',
                 'read_started_at': '2026-11-28T10:02:40.0000000Z', 'read_exit_code': 0, 'first_running': True,
                 'apply_started_at': '2026-11-28T10:02:40.5000000Z', 'apply_exit_code': 0, 'confirmed': True}


class C07Phase(Phase):
    """A C07 phase: every repeat has an overlap Job, a second subject instance with its own name, its own pod and its own folder."""

    def __init__(self, phase='C0', **kwargs):
        super().__init__('C07', phase, **kwargs)
        for repeat in range(1, 6):
            self.add_overlap(repeat)

    def identity(self, repeat, mode):
        value = super().identity(repeat, 'consumer-subject' if mode == 'consumer-overlap' else mode)
        return {**value, 'instance_id': self.pods[(repeat, mode)], 'job_name': self.job(repeat, mode)} if mode == 'consumer-overlap' else value

    def add_overlap(self, repeat):
        job = self.job(repeat, 'consumer-overlap')
        self.pods[(repeat, 'consumer-overlap')] = self.h.job('consumer-overlap', job, repeat=repeat)
        self.member(repeat, 'consumer-overlap')


class OverlapArchiveTests(unittest.TestCase):
    """Plan c07-run 3C.4 and T3-6: a C07 repeat has three consumer members, and the first instance's folder keeps `overlap-start.json`."""
    names = StopArchiveTests.names
    stop = StopArchiveTests.stop

    def phase(self, phase='C0'):
        fixture = C07Phase(phase)
        self.addCleanup(fixture.close)
        return fixture

    def overlap_start(self, fixture, job, **changes):
        document = {**OVERLAP_START, 'first_pod': fixture.pods[(1, 'consumer-subject')], 'overlap_job': fixture.job(1, 'consumer-overlap'), **changes}
        (fixture.h.artifacts / job / 'overlap-start.json').write_bytes(encoded(document))

    def test_c07_phase_archives_three_members_and_the_overlap_start(self):
        fixture = self.phase()
        job, first = self.stop(fixture)
        self.overlap_start(fixture, job)
        with mock.patch.object(archive.Collector, 'consumer_member', autospec=True, side_effect=archive.Collector.consumer_member) as member:
            code, manifest, _ = fixture.run_archive()
        self.assertEqual([], manifest['gaps'])
        self.assertEqual(0, code)
        repeat_one = {call.args[3:6] for call in member.call_args_list if call.args[2] == 1}
        overlap = fixture.pods[(1, 'consumer-overlap')]
        self.assertEqual({('consumer-subject', job, first), ('consumer-overlap', fixture.job(1, 'consumer-overlap'), overlap),
                          ('consumer-witness', fixture.job(1, 'consumer-witness'), fixture.pods[(1, 'consumer-witness')])}, repeat_one)
        self.assertEqual([f'{job}/overlap-start.json'], self.names(manifest, 'consumer_overlap_start'))
        self.assertEqual([f'{job}/pod-stop.json'], self.names(manifest, 'consumer_pod_stop')[:1])
        self.assertTrue(any(n.endswith(f'{overlap}/registration.json') for n in self.names(manifest, 'consumer_registration')))
        self.assertTrue(any(n.endswith(f'{overlap}/completion.json') for n in self.names(manifest, 'consumer_completion')))
        units = [u for u in manifest['expected_units'] if u['repeat'] == 1 and u['mode'] == 'consumer-overlap']
        self.assertEqual([(fixture.job(1, 'consumer-overlap'), overlap)], [(u['job_name'], u['pod_name']) for u in units])
        self.assertEqual('C07', manifest['run']['scenario_id'])

    def test_c07_manifest_in_both_phases(self):
        for phase in ('C0', 'C1'):
            with self.subTest(phase=phase):
                fixture = self.phase(phase)
                code, manifest, _ = fixture.run_archive()
                self.assertEqual(0, code)
                self.assertEqual({'loadgen', 'verifier', 'probe', 'enrichment'}, set(manifest['run']['images']))
                self.assertEqual(f'c07-42-1', manifest['run']['run_id'])

    def test_overlap_start_keys_are_closed(self):
        for label, changes in (('extra key', {'extra': 1}), ('wrong dialect', {'dialect': 'c18_pod_stop'}), ('confirmed not boolean', {'confirmed': 'yes'}),
                               ('read code not integer', {'read_exit_code': '0'})):
            with self.subTest(label):
                fixture = self.phase()
                job, _ = self.stop(fixture)
                self.overlap_start(fixture, job, **changes)
                _, manifest, _ = fixture.run_archive()
                self.assertEqual([], self.names(manifest, 'consumer_overlap_start'))
                self.assertIn(('monitoring_incomplete', 'consumer overlap start contract', job),
                              [(g['code'], g['boundary'], g['expected_unit']) for g in manifest['gaps']])

    def test_a_missing_overlap_job_status_is_a_gap_and_the_other_scenarios_do_not_read_it(self):
        fixture = self.phase()
        fixture.h.status['modes'] = [r for r in fixture.h.status['modes'] if r['mode'] != 'consumer-overlap' or r['repeat'] != 1]
        _, manifest, _ = fixture.run_archive()
        self.assertIn(('monitoring_incomplete', 'missing job status', fixture.job(1, 'consumer-overlap')),
                      [(g['code'], g['boundary'], g['expected_unit']) for g in manifest['gaps']])
        other = Phase('C02', 'C0')
        self.addCleanup(other.close)
        job, _ = self.stop(other)
        (other.h.artifacts / job / 'overlap-start.json').write_bytes(encoded(OVERLAP_START))
        _, manifest, _ = other.run_archive()
        self.assertEqual([], self.names(manifest, 'consumer_overlap_start'))


class C14ZombiePhase(Phase):
    """A C14 phase C0: every repeat has a third member, the zombie, with its own Job, pod and role."""

    def __init__(self, phase='C0', **kwargs):
        super().__init__('C14', phase, **kwargs)
        for repeat in range(1, 6):
            job = self.job(repeat, 'consumer-zombie')
            self.pods[(repeat, 'consumer-zombie')] = self.h.job('consumer-zombie', job, repeat=repeat)
            self.member(repeat, 'consumer-zombie')

    def identity(self, repeat, mode):
        value = super().identity(repeat, 'consumer-witness' if mode == 'consumer-zombie' else mode)
        return {**value, 'role': 'zombie', 'instance_id': self.pods[(repeat, mode)], 'job_name': self.job(repeat, mode)} if mode == 'consumer-zombie' else value


class C14OverlapPhase(Phase):
    """A C14 phase C1: every repeat has an overlap Job, as C07's, and the first instance is not stopped, so it has no stop files."""

    def __init__(self, phase='C1', **kwargs):
        super().__init__('C14', phase, **kwargs)
        for repeat in range(1, 6):
            job = self.job(repeat, 'consumer-overlap')
            self.pods[(repeat, 'consumer-overlap')] = self.h.job('consumer-overlap', job, repeat=repeat)
            self.member(repeat, 'consumer-overlap')

    def identity(self, repeat, mode):
        value = super().identity(repeat, 'consumer-subject' if mode == 'consumer-overlap' else mode)
        return {**value, 'instance_id': self.pods[(repeat, mode)], 'job_name': self.job(repeat, mode)} if mode == 'consumer-overlap' else value


class K02ArchiveTests(unittest.TestCase):
    """Plan k02-run 3C.5 and test W6: K02 is admitted with its six registration keys and its resource and statistics rows, and no gap."""
    KEYS = {'cgroup_v2': True, 'cpu_max': '20000 100000', 'memory_max': '4294967296', 'processor_count': 1,
            'thread_pool_min_worker_threads': 1, 'thread_pool_max_worker_threads': 32767}

    def test_constants(self):
        self.assertIn('K02', archive.CONSUMER_SCENARIOS)
        for name in ('STOP_SCENARIOS', 'OVERLAP_SCENARIOS'):
            self.assertNotIn('K02', getattr(archive, name))

    def test_a_k02_phase_with_resource_rows_and_the_six_keys_has_no_gap(self):
        for selected in ('C0', 'C1'):
            with self.subTest(phase=selected):
                fixture = Phase('K02', selected)
                self.addCleanup(fixture.close)
                for repeat in range(1, 6):
                    for mode in MEMBERS:
                        pod = fixture.pods[(repeat, mode)]
                        fixture.h.cli.put('consumer-record', fixture.root(repeat, mode) + 'registration.json',
                                          {'schema_version': 1, 'kind': 'consumer_registration', **fixture.identity(repeat, mode), 'pod_name': pod,
                                           'node_name': 'node', 'group_id': 'group', **self.KEYS, 'effective_settings': {},
                                           'registered_utc': '2026-11-17T00:00:00Z'})
                        rows = b'{"kind":"resource","row_sequence":1}\n{"kind":"statistics","row_sequence":2}\n'
                        fixture.h.cli.put('consumer-record', fixture.blob_name(repeat, mode, 0), rows)
                code, manifest, _ = fixture.run_archive()
                self.assertEqual(([], 0), (manifest['gaps'], code))
                self.assertEqual(('K02', 'k02-42-1'), (manifest['run']['scenario_id'], manifest['run']['run_id']))
                self.assertEqual({'loadgen', 'verifier', 'probe', 'enrichment'}, set(manifest['run']['images']))


class K03ArchiveTests(unittest.TestCase):
    """Plan k03-run 3C.5, 3C.6 and test W6: K03 is admitted with its five registration keys and its resource rows, and an OOM-killed subject's missing
    native-monitoring index is the expected absence `subject_oom_killed`."""
    KEYS = {'cgroup_v2': True, 'cpu_max': '150000 100000', 'memory_max': '201326592', 'server_gc': False,
            'gc_total_available_memory_bytes': 150994944}
    kill = SelfKillArchiveTests.kill
    index_name = SelfKillArchiveTests.index_name
    index_of = SelfKillArchiveTests.index_of
    gap_set = SelfKillArchiveTests.gap_set

    def phase(self, selected='C1'):
        fixture = Phase('K03', selected)
        self.addCleanup(fixture.close)
        return fixture

    def put_pods(self, fixture, repeat, mode, document):
        folder = fixture.h.artifacts / fixture.job(repeat, mode)
        (folder / 'pods.json').write_bytes(encoded(document))

    def oom_pods(self, fixture, repeat, mode, name='enrichment-consumer', reason='OOMKilled'):
        folder = fixture.h.artifacts / fixture.job(repeat, mode)
        document = json.loads((folder / 'pods.json').read_bytes())
        document['items'][0]['status']['containerStatuses'] = [
            {'name': name, 'state': {'terminated': {'reason': reason, 'exitCode': 137}}}]
        self.put_pods(fixture, repeat, mode, document)

    def test_constants(self):
        self.assertIn('K03', archive.CONSUMER_SCENARIOS)
        for name in ('STOP_SCENARIOS', 'OVERLAP_SCENARIOS'):
            self.assertNotIn('K03', getattr(archive, name))
        self.assertNotIn('subject_oom_killed', archive.GAP_CODES)

    def test_a_k03_phase_with_memory_rows_and_the_five_keys_has_no_gap(self):
        for selected in ('C0', 'C1'):
            with self.subTest(phase=selected):
                fixture = self.phase(selected)
                for repeat in range(1, 6):
                    for mode in MEMBERS:
                        pod = fixture.pods[(repeat, mode)]
                        fixture.h.cli.put('consumer-record', fixture.root(repeat, mode) + 'registration.json',
                                          {'schema_version': 1, 'kind': 'consumer_registration', **fixture.identity(repeat, mode), 'pod_name': pod,
                                           'node_name': 'node', 'group_id': 'group', **self.KEYS, 'effective_settings': {},
                                           'registered_utc': '2026-11-17T00:00:00Z'})
                        row = {'schema_version': 1, 'kind': 'resource', 'instance_id': pod, 'row_sequence': 1, 'memory_current': 1, 'memory_peak': 2,
                               'memory_events_max': 0, 'memory_events_oom': 0, 'memory_events_oom_kill': 0, 'gc_total_memory_bytes': 1,
                               'gc_heap_size_bytes': 1, 'gc_committed_bytes': 1, 'event_utc': '2026-11-17T00:00:00Z'}
                        fixture.h.cli.put('consumer-record', fixture.blob_name(repeat, mode, 0), json.dumps(row).encode() + b'\n')
                code, manifest, _ = fixture.run_archive()
                self.assertEqual(([], 0), (manifest['gaps'], code))
                self.assertEqual(('K03', 'k03-42-1'), (manifest['run']['scenario_id'], manifest['run']['run_id']))
                self.assertEqual({'loadgen', 'verifier', 'probe', 'enrichment'}, set(manifest['run']['images']))

    def assert_oom_absence(self, fixture, manifest, repeat):
        name = self.index_name(fixture, repeat, 'consumer-subject')
        index = self.index_of(manifest, name)
        self.assertEqual((False, 'missing', 'subject_oom_killed', None, None, None),
                         (index['required'], index['state'], index['gap_code'], index['bytes'], index['sha256'], index['destination_etag']))
        self.assertEqual({'kind': 'native_monitoring_index', 'source': {'container': 'native-monitoring', 'name': name, 'etag': None}},
                         {key: index[key] for key in ('kind', 'source')})

    def test_an_oom_killed_subject_has_the_expected_absence_and_no_gap(self):
        fixture = self.phase()
        for repeat in range(1, 6):
            self.kill(fixture, repeat, PROCESSED)
            self.oom_pods(fixture, repeat, 'consumer-subject')
        code, manifest, _ = fixture.run_archive()
        self.assertEqual((0, []), (code, manifest['gaps']))
        for repeat in range(1, 6):
            self.assert_oom_absence(fixture, manifest, repeat)

    def test_each_unmet_condition_keeps_the_gap(self):
        cases = {
            'reason Error': lambda f: self.oom_pods(f, 1, 'consumer-subject', reason='Error'),
            'another container': lambda f: self.oom_pods(f, 1, 'consumer-subject', name='other'),
            'no pods file': lambda f: (f.h.artifacts / f.job(1, 'consumer-subject') / 'pods.json').unlink(),
            'malformed pods file': lambda f: (f.h.artifacts / f.job(1, 'consumer-subject') / 'pods.json').write_bytes(b'{"items": "x"}'),
            'a completion receipt': lambda f: f.member(1, 'consumer-subject', blobs=1, completion=True),
        }
        for label, change in cases.items():
            with self.subTest(label):
                fixture = self.phase()
                self.kill(fixture, 1, PROCESSED)
                self.oom_pods(fixture, 1, 'consumer-subject')
                change(fixture)
                if label == 'a completion receipt':
                    fixture.h.cli.blobs.pop(('source123', 'native-monitoring', self.index_name(fixture, 1, 'consumer-subject')), None)
                code, manifest, _ = fixture.run_archive()
                name = self.index_name(fixture, 1, 'consumer-subject')
                self.assertEqual(1, code)
                self.assertEqual([], [o for o in manifest['objects'] if o['gap_code'] == 'subject_oom_killed'])
                if label in ('reason Error', 'another container', 'a completion receipt'):
                    self.assertEqual({'source_missing'}, {g[0] for g in self.gap_set(manifest) if g[2] == name})

    def test_an_oom_status_on_the_witness_or_another_scenario_keeps_the_gap(self):
        fixture = self.phase()
        self.oom_pods(fixture, 1, 'consumer-witness')
        fixture.h.cli.blobs.pop(('source123', 'native-monitoring', self.index_name(fixture, 1, 'consumer-witness')), None)
        code, manifest, _ = fixture.run_archive()
        self.assertEqual(1, code)
        self.assertIn(('source_missing', 'source properties', self.index_name(fixture, 1, 'consumer-witness'), None), self.gap_set(manifest))
        other = Phase('C02', 'C1')
        self.addCleanup(other.close)
        self.kill(other, 1, PROCESSED)
        self.oom_pods(other, 1, 'consumer-subject')
        code, manifest, _ = other.run_archive()
        name = self.index_name(other, 1, 'consumer-subject')
        self.assertIn(('source_missing', 'source properties', name, None), self.gap_set(manifest))
        self.assertNotEqual('subject_oom_killed', self.index_of(manifest, name)['gap_code'])


class K04ArchiveTests(unittest.TestCase):
    """Plan k04-run 3B.6 and test W6: K04 is admitted with prefix k04, and members with pause, connections and window_ended rows archive
    without a gap."""

    def test_a_k04_phase_with_its_three_new_row_kinds_has_no_gap(self):
        self.assertIn('K04', archive.CONSUMER_SCENARIOS)
        rows = [{'kind': 'pause', 'event': 'started', 'pause_number': 1}, {'kind': 'window_ended'}, {'kind': 'connections', 'brokers': []}]
        for selected in ('C0', 'C1'):
            with self.subTest(phase=selected):
                fixture = Phase('K04', selected)
                self.addCleanup(fixture.close)
                for repeat in range(1, 6):
                    for mode in MEMBERS:
                        pod = fixture.pods[(repeat, mode)]
                        content = b''.join(json.dumps({'schema_version': 1, 'instance_id': pod, 'row_sequence': number,
                                                       'event_utc': '2026-11-17T00:00:00Z', **row}).encode() + b'\n'
                                           for number, row in enumerate(rows, 1))
                        fixture.h.cli.put('consumer-record', fixture.blob_name(repeat, mode, 0), content)
                code, manifest, _ = fixture.run_archive()
                self.assertEqual(([], 0), (manifest['gaps'], code))
                self.assertEqual(('K04', 'k04-42-1'), (manifest['run']['scenario_id'], manifest['run']['run_id']))
        with self.assertRaises(archive.InvalidArchiveConfig):
            archive.manifest_run({'scenario': 'K04', 'phase': 'C2', 'configuration': 'C2'},
                                 {'github_run_id': '42', 'github_run_attempt': 1, 'run_id': 'k04-42-1', 'phase': 'C2', 'source_commit': 'a' * 40})


class K03ProducerArchiveTests(unittest.TestCase):
    """Plan k03-producer-run 3D.5 and test U5: five producer-subject repeats and one judge, four ledger objects per started repeat, and
    no native-monitoring index."""
    LEAVES = ('registration.json', 'journal.jsonl', 'manifest.json', 'completion.json')
    SCENARIO, RUN = 'K03-producer', 'k03-producer-42-1'

    def harness(self, started=(1, 2, 3, 4, 5)):
        run = self.RUN
        h = integration.Harness(self.SCENARIO, 'C1', run, 'scientific')
        self.addCleanup(h.close)
        for repeat in (1, 2, 3, 4, 5):
            job = f'{run}-c1-r{repeat}-producer-subject'
            if repeat not in started:
                h.status['modes'].append({'job': job, 'repeat': repeat, 'mode': 'producer-subject', 'apply': None,
                                          'outcome': 'not_attempted'})
                continue
            pod = h.job('producer-subject', job, repeat=repeat)
            for leaf in self.LEAVES:
                h.cli.put('ledger', f'{run}/C1/r{repeat}/producer-subject/{pod}/{leaf}', {'leaf': leaf})
        h.job('judge', f'{run}-c1-judge')
        for leaf in ('candidate.json', 'judge-completion.json'):
            h.cli.put('verifier', f'{run}/C1/{leaf}', {'leaf': leaf})
        return h

    def archived(self, manifest):
        return sorted(o['source']['name'] for o in manifest['objects'] if o['source']['container'] == 'ledger')

    def test_every_repeat_and_the_judge_are_archived_with_no_gap(self):
        code, manifest, _ = self.harness().run()
        self.assertEqual(([], 0), (manifest['gaps'], code))
        self.assertEqual((self.SCENARIO, self.RUN), (manifest['run']['scenario_id'], manifest['run']['run_id']))
        names = self.archived(manifest)
        self.assertEqual(20, len(names))
        self.assertEqual(sorted(self.LEAVES), sorted(name.rsplit('/', 1)[1] for name in names if '/r3/' in name))
        self.assertEqual([], [o for o in manifest['objects'] if o['source']['container'] == 'native-monitoring'])
        self.assertEqual(6, len(manifest['expected_units']))

    def test_a_repeat_that_was_not_attempted_is_not_started_and_has_no_object(self):
        _, manifest, _ = self.harness(started=(1,)).run()
        self.assertEqual(4, len(self.archived(manifest)))
        self.assertEqual(['not_started'] * 4, [unit['state'] for unit in manifest['expected_units']
                                               if unit['mode'] == 'producer-subject' and unit['repeat'] > 1])
        self.assertEqual([], gaps(manifest, 'expected unit inventory'))
        self.assertEqual([], gaps(manifest, 'missing job status'))


class K03HeapLimitArchiveTests(K03ProducerArchiveTests):
    """Plan k03-heap-limit-run 4.4 and test U4: the units and objects are those of K03-producer."""
    SCENARIO, RUN = 'K03-heap-limit', 'k03-heap-limit-42-1'


class C14ArchiveTests(unittest.TestCase):
    """Plan c14-run 3C.4 and test T3-8: C14 is admitted with its zombie member in phase C0 and the no-stop overlap in phase C1."""
    names = StopArchiveTests.names

    def test_constants(self):
        self.assertIn('C14', archive.CONSUMER_SCENARIOS)
        self.assertIn('C14', archive.OVERLAP_SCENARIOS)
        self.assertNotIn('C14', archive.STOP_SCENARIOS)
        self.assertNotIn('C14', archive.POD_STOP_DIALECTS)
        self.assertEqual('c14_overlap_start', archive.OVERLAP_DIALECTS['C14'])
        self.assertEqual({'C0': False, 'C1': True}, {phase: archive.overlap_phase('C14', phase) for phase in ('C0', 'C1')})
        self.assertEqual({'C0': True, 'C1': False}, {phase: archive.zombie_phase('C14', phase) for phase in ('C0', 'C1')})
        self.assertTrue(archive.overlap_phase('C07', 'C0') and archive.overlap_phase('C07', 'C1'))

    def test_c0_archives_the_zombie_with_its_role(self):
        fixture = C14ZombiePhase()
        self.addCleanup(fixture.close)
        with mock.patch.object(archive.Collector, 'consumer_member', autospec=True, side_effect=archive.Collector.consumer_member) as member:
            code, manifest, _ = fixture.run_archive()
        self.assertEqual([], manifest['gaps'])
        self.assertEqual(0, code)
        repeat_one = {call.args[3:6] for call in member.call_args_list if call.args[2] == 1}
        self.assertEqual({(mode, fixture.job(1, mode), fixture.pods[(1, mode)]) for mode in ('consumer-subject', 'consumer-witness', 'consumer-zombie')}, repeat_one)
        zombie = fixture.pods[(1, 'consumer-zombie')]
        self.assertTrue(any(n.endswith(f'{zombie}/registration.json') for n in self.names(manifest, 'consumer_registration')))
        self.assertTrue(any(n.endswith(f'{zombie}/completion.json') for n in self.names(manifest, 'consumer_completion')))
        units = [u for u in manifest['expected_units'] if u['repeat'] == 1 and u['mode'] == 'consumer-zombie']
        self.assertEqual([(fixture.job(1, 'consumer-zombie'), zombie)], [(u['job_name'], u['pod_name']) for u in units])
        self.assertEqual([], [u for u in manifest['expected_units'] if u['mode'] == 'consumer-overlap'])
        self.assertEqual(('C14', 'c14-42-1'), (manifest['run']['scenario_id'], manifest['run']['run_id']))
        self.assertEqual({'loadgen', 'verifier', 'probe', 'enrichment'}, set(manifest['run']['images']))

    def test_c0_a_zombie_registration_with_another_role_is_a_gap(self):
        fixture = C14ZombiePhase()
        self.addCleanup(fixture.close)
        zombie = fixture.pods[(1, 'consumer-zombie')]
        fixture.h.cli.put('consumer-record', fixture.root(1, 'consumer-zombie') + 'registration.json',
                          {'schema_version': 1, 'kind': 'consumer_registration', **{**fixture.identity(1, 'consumer-zombie'), 'role': 'witness'}, 'pod_name': zombie,
                           'node_name': 'node', 'group_id': 'group', 'effective_settings': {}, 'registered_utc': '2026-11-17T00:00:00Z'})
        _, manifest, _ = fixture.run_archive()
        self.assertIn('consumer registration identity', [g['boundary'] for g in manifest['gaps']])

    def overlap_start(self, fixture, job, **changes):
        document = {**OVERLAP_START, 'dialect': 'c14_overlap_start', 'first_pod': fixture.pods[(1, 'consumer-subject')],
                    'overlap_job': fixture.job(1, 'consumer-overlap'), **changes}
        (fixture.h.artifacts / job / 'overlap-start.json').write_bytes(encoded(document))

    def test_c1_archives_the_overlap_start_with_its_dialect_and_no_pod_stop(self):
        fixture = C14OverlapPhase()
        self.addCleanup(fixture.close)
        job = fixture.job(1, 'consumer-subject')
        self.overlap_start(fixture, job)
        with mock.patch.object(archive.Collector, 'consumer_member', autospec=True, side_effect=archive.Collector.consumer_member) as member:
            code, manifest, _ = fixture.run_archive()
        self.assertEqual([], manifest['gaps'])
        self.assertEqual(0, code)
        repeat_one = {call.args[3] for call in member.call_args_list if call.args[2] == 1}
        self.assertEqual({'consumer-subject', 'consumer-witness', 'consumer-overlap'}, repeat_one)
        self.assertEqual([f'{job}/overlap-start.json'], self.names(manifest, 'consumer_overlap_start'))
        self.assertEqual([], self.names(manifest, 'consumer_pod_stop'))
        self.assertEqual([], [u for u in manifest['expected_units'] if u['mode'] == 'consumer-zombie'])

    def test_c1_the_c07_dialect_is_not_accepted_and_the_c14_dialect_is_not_accepted_for_c07(self):
        fixture = C14OverlapPhase()
        self.addCleanup(fixture.close)
        job = fixture.job(1, 'consumer-subject')
        self.overlap_start(fixture, job, dialect='c07_overlap_start')
        _, manifest, _ = fixture.run_archive()
        self.assertEqual([], self.names(manifest, 'consumer_overlap_start'))
        self.assertIn(('monitoring_incomplete', 'consumer overlap start contract', job),
                      [(g['code'], g['boundary'], g['expected_unit']) for g in manifest['gaps']])
        other = C07Phase('C1')
        self.addCleanup(other.close)
        job, _ = StopArchiveTests.stop(self, other)
        (other.h.artifacts / job / 'overlap-start.json').write_bytes(encoded({**OVERLAP_START, 'dialect': 'c14_overlap_start'}))
        _, manifest, _ = other.run_archive()
        self.assertEqual([], self.names(manifest, 'consumer_overlap_start'))

    def test_c1_the_overlap_start_keys_are_closed(self):
        for label, changes in (('extra key', {'extra': 1}), ('confirmed not boolean', {'confirmed': 'yes'})):
            with self.subTest(label):
                fixture = C14OverlapPhase()
                self.addCleanup(fixture.close)
                job = fixture.job(1, 'consumer-subject')
                self.overlap_start(fixture, job, **changes)
                _, manifest, _ = fixture.run_archive()
                self.assertEqual([], self.names(manifest, 'consumer_overlap_start'))


    def fenced(self, fixture, repeat=1, mode='consumer-subject', **changes):
        """Replace one subject instance's completion receipt with a fenced receipt, as the C14 worker writes it for a fenced instance."""
        fixture.h.cli.blobs.pop(('source123', 'consumer-record', fixture.root(repeat, mode) + 'completion.json'), None)
        identity = fixture.identity(repeat, mode)
        document = {'schema_version': 1, 'kind': 'consumer_fenced_receipt', **identity, 'rows': 40001, 'record_blobs': 2, 'messages_processed': 40001,
                    'error_code': 82, 'error_reason': 'Broker: fenced instance', 'fatal_utc': '2026-11-28T10:02:44.0000000Z',
                    'receipt_written_utc': '2026-11-28T10:02:45.0000000Z', **changes}
        fixture.h.cli.put('consumer-record', fixture.root(repeat, mode) + 'fenced-receipt.json', document)
        return fixture.root(repeat, mode) + 'fenced-receipt.json'

    def test_c1_a_fenced_receipt_is_archived_for_each_subject_instance(self):
        for mode in ('consumer-subject', 'consumer-overlap'):
            with self.subTest(mode):
                fixture = C14OverlapPhase()
                self.addCleanup(fixture.close)
                name = self.fenced(fixture, mode=mode)
                _, manifest, _ = fixture.run_archive()
                self.assertEqual([], manifest['gaps'])
                self.assertEqual([name], self.names(manifest, 'consumer_fenced_receipt'))

    def test_c1_a_malformed_fenced_receipt_is_a_gap(self):
        for label, changes in (('wrong kind identity', {'pod_uid': 'other'}), ('extra key', {'extra': 1}), ('code not integer', {'error_code': '82'}),
                               ('reason not text', {'error_reason': 5}), ('reason too long', {'error_reason': 'x' * 1025}),
                               ('blob count', {'record_blobs': 3}), ('negative rows', {'rows': -1, 'record_blobs': 0}), ('no fatal time', {'fatal_utc': ''})):
            with self.subTest(label):
                fixture = C14OverlapPhase()
                self.addCleanup(fixture.close)
                name = self.fenced(fixture, **changes)
                _, manifest, _ = fixture.run_archive()
                self.assertIn(('monitoring_incomplete', 'consumer fenced receipt contract'), [(g['code'], g['boundary']) for g in manifest['gaps']])

    def test_a_fenced_receipt_is_not_read_for_the_witness_phase_c0_or_other_scenarios(self):
        fixture = C14OverlapPhase()
        self.addCleanup(fixture.close)
        self.fenced(fixture, mode='consumer-witness')
        _, manifest, _ = fixture.run_archive()
        self.assertEqual([], self.names(manifest, 'consumer_fenced_receipt'))
        zombie = C14ZombiePhase()
        self.addCleanup(zombie.close)
        self.fenced(zombie)
        _, manifest, _ = zombie.run_archive()
        self.assertEqual([], self.names(manifest, 'consumer_fenced_receipt'))
        other = C07Phase('C1')
        self.addCleanup(other.close)
        self.fenced(other)
        _, manifest, _ = other.run_archive()
        self.assertEqual([], self.names(manifest, 'consumer_fenced_receipt'))
        self.assertTrue(archive.fenced_phase('C14', 'C1') and not archive.fenced_phase('C14', 'C0') and not archive.fenced_phase('C07', 'C1'))


class C06Phase(Phase):
    """A C06 phase: every repeat has a successor Job. It has the subject Job's name, its own pod, and its files in "<job>.successor"."""

    def __init__(self, phase='C0', **kwargs):
        super().__init__('C06', phase, **kwargs)
        for repeat in range(1, 6):
            self.add_successor(repeat)

    def job(self, repeat, mode):
        return super().job(repeat, 'consumer-subject' if mode == 'consumer-successor' else mode)

    def identity(self, repeat, mode):
        value = {**super().identity(repeat, 'consumer-subject' if mode == 'consumer-successor' else mode), 'instance_id': self.pods[(repeat, mode)]}
        return {**value, 'pod_uid': SUCCESSOR_UID} if mode == 'consumer-successor' else value

    def add_successor(self, repeat):
        job = self.job(repeat, 'consumer-successor')
        pod = f'{job}-successor-pod'
        self.pods[(repeat, 'consumer-successor')] = pod
        self.h.status['modes'].append({'mode': 'consumer-successor', 'job': job, 'item': None, 'configuration': None, 'repeat': repeat,
                                       'apply': 0, 'collect': 0, 'outcome': 'complete'})
        folder = self.h.artifacts / (job + '.successor')
        folder.mkdir()
        (folder / 'pods.json').write_bytes(encoded({'items': [{'metadata': {'name': pod, 'uid': SUCCESSOR_UID}, 'spec': {'containers': [{'name': 'enrichment-consumer'}]},
                                                               'status': {'phase': 'Succeeded', 'containerStatuses': []}}]}))
        (folder / 'collection-status.json').write_bytes(encoded({'complete': True, 'smoke_marker_valid': False, 'gaps': []}))
        (folder / f'{pod}.containers.enrichment-consumer.log').write_bytes(b'')
        self.member(repeat, 'consumer-successor')
        # The successor is a native-client host of its own: its index is under its own pod uid, beside the first instance's.
        identity = {'run_id': self.run, 'phase': self.phase, 'scenario_id': self.scenario, 'configuration_id': self.phase,
                    'job_name': job, 'pod_uid': SUCCESSOR_UID, 'source_commit': 'a' * 40}
        client = {'ordinal': 1, 'role': 'LoadGenProducer', 'client_id': job, 'native_identity': None, 'build_status': 'built', 'report_count': 0,
                  'raw_sources': [], 'diagnostics': [], 'capture_complete': True, 'export_tail_status': 'unknown'}
        self.h.cli.put('native-monitoring', self.index_name(repeat), {'schema_version': 1, 'identity': identity, 'clients': [client],
                                                                     'capture_complete': True, 'diagnostics_truncated': False})

    def index_name(self, repeat):
        return f'{self.run}/{self.phase}/{self.job(repeat, "consumer-successor")}/{SUCCESSOR_UID}/native-monitoring/index.json'


class SuccessorArchiveTests(unittest.TestCase):
    """Plan c06-run 3B.6, requirement W12: a C06 repeat has three consumer members, and the first instance's stop files."""
    names = StopArchiveTests.names
    stop = StopArchiveTests.stop

    def phase(self):
        fixture = C06Phase()
        self.addCleanup(fixture.close)
        return fixture

    def stopped(self, fixture, repeat=1, **kwargs):
        return self.stop(fixture, repeat=repeat, pod_stop={'dialect': 'c06_pod_stop', 'end_confirmed_at': '2026-11-28T10:01:01.600Z', **kwargs})

    def test_c06_phase_archives_three_members(self):
        fixture = self.phase()
        job, first = self.stopped(fixture)
        with mock.patch.object(archive.Collector, 'consumer_member', autospec=True, side_effect=archive.Collector.consumer_member) as member:
            code, manifest, _ = fixture.run_archive()
        self.assertEqual([], manifest['gaps'])
        self.assertEqual(0, code)
        repeat_one = [call.args[3:6] for call in member.call_args_list if call.args[2] == 1]
        successor = fixture.pods[(1, 'consumer-successor')]
        self.assertEqual({('consumer-subject', job, first), ('consumer-successor', job, successor),
                          ('consumer-witness', fixture.job(1, 'consumer-witness'), fixture.pods[(1, 'consumer-witness')])}, set(repeat_one))
        names = self.names(manifest)
        for kind, prefix in (('consumer_registration', 'registration.json'), ('consumer_completion', 'completion.json')):
            self.assertTrue(any(n.endswith(f'{successor}/{prefix}') for n in self.names(manifest, kind)), kind)
        self.assertTrue(any(n.endswith(f'{first}/registration.json') for n in names))
        self.assertTrue(any('/consumer/' + successor + '/record/000000.jsonl' in n for n in names))
        self.assertEqual([f'{job}/pod-stop.json'], [n for n in self.names(manifest, 'consumer_pod_stop') if n.startswith(job + '/')][:1])
        self.assertIn(f'{job}/pods.stop.json', names)
        self.assertIn(f'{job}.successor/pods.json', names)
        self.assertIn(f'{job}.successor/collection-status.json', names)
        self.assertIn(f'{job}.successor/{successor}.containers.enrichment-consumer.log', names)
        self.assertEqual(len(names), len(set(names)))  # the successor's object names never repeat the first instance's
        units = [u for u in manifest['expected_units'] if u['repeat'] == 1 and u['mode'] in ('consumer-subject', 'consumer-successor')]
        self.assertEqual({('consumer-subject', job, first), ('consumer-successor', job, successor)}, {(u['mode'], u['job_name'], u['pod_name']) for u in units})

    def test_c06_manifest_images_in_both_phases(self):
        for phase in ('C0', 'C1'):
            with self.subTest(phase=phase):
                fixture = C06Phase(phase)
                self.addCleanup(fixture.close)
                code, manifest, _ = fixture.run_archive()
                self.assertEqual(0, code)
                self.assertEqual({'loadgen', 'verifier', 'probe', 'enrichment'}, set(manifest['run']['images']))
                self.assertEqual('C06', manifest['run']['scenario_id'])

    def test_c06_successor_native_index_is_archived_and_its_absence_is_a_gap(self):
        fixture = self.phase()
        _, manifest, _ = fixture.run_archive()
        self.assertIn(fixture.index_name(1), self.names(manifest, 'native_monitoring_index'))
        self.assertEqual([], manifest['gaps'])
        fixture = self.phase()
        del fixture.h.cli.blobs[('source123', 'native-monitoring', fixture.index_name(1))]
        code, manifest, _ = fixture.run_archive()
        self.assertEqual(1, code)
        # The missing index is the object's own gap and the unit's gap, as for any other native-client host.
        self.assertEqual([('monitoring_incomplete', fixture.job(1, 'consumer-successor')), ('source_missing', None)],
                         sorted((g['code'], g['expected_unit']) for g in manifest['gaps']))
        self.assertIn(fixture.index_name(1), [g['object_name'] for g in manifest['gaps']])

    def test_c06_second_subject_record_is_invalid(self):
        fixture = self.phase()
        fixture.h.status['modes'].append({'mode': 'consumer-subject', 'repeat': 1, 'job': fixture.job(1, 'consumer-subject'), 'apply': 0, 'collect': 0,
                                          'outcome': 'complete'})
        _, manifest, _ = fixture.run_archive()
        self.assertEqual(1, len(gaps(manifest, 'inventory construction')))

    def test_c06_second_successor_record_is_invalid(self):
        fixture = self.phase()
        fixture.h.status['modes'].append({'mode': 'consumer-successor', 'repeat': 1, 'job': fixture.job(1, 'consumer-subject'), 'apply': 0, 'collect': 0,
                                          'outcome': 'complete'})
        _, manifest, _ = fixture.run_archive()
        self.assertEqual(1, len(gaps(manifest, 'inventory construction')))

    def test_c06_successor_record_with_another_job_is_invalid(self):
        fixture = self.phase()
        next(r for r in fixture.h.status['modes'] if r['mode'] == 'consumer-successor' and r['repeat'] == 1)['job'] = fixture.job(1, 'consumer-witness')
        _, manifest, _ = fixture.run_archive()
        self.assertEqual(1, len(gaps(manifest, 'inventory construction')))

    def test_c06_pod_stop_keys_are_closed_per_dialect(self):
        # The C06 dialect has one more key than the C18 dialect, and each file must carry exactly its dialect's keys.
        for label, pod_stop in (('extra key', {'extra': 1}), ('c06 dialect without end_confirmed_at', {'end_confirmed_at': None}),
                                ('c18 dialect with end_confirmed_at', {'dialect': 'c18_pod_stop'})):
            with self.subTest(label):
                fixture = self.phase()
                job, _ = self.stop(fixture, pod_stop={'dialect': 'c06_pod_stop', 'end_confirmed_at': None, **pod_stop})
                if label.startswith('c06 dialect without'):
                    path = fixture.h.artifacts / job / 'pod-stop.json'
                    document = json.loads(path.read_text())
                    del document['end_confirmed_at']
                    path.write_bytes(encoded(document))
                _, manifest, _ = fixture.run_archive()
                self.assertEqual([], self.names(manifest, 'consumer_pod_stop'))
                self.assertIn(('monitoring_incomplete', 'consumer pod stop contract', job), [(g['code'], g['boundary'], g['expected_unit']) for g in manifest['gaps']])

    def test_a_valid_dialect_of_the_other_scenario_is_a_gap(self):
        # A C06 file with the C18 dialect, and a C18 file with the C06 dialect, are each not the scenario's file.
        for scenario, pod_stop in (('C06', {'dialect': 'c18_pod_stop'}), ('C18', {'dialect': 'c06_pod_stop', 'end_confirmed_at': None})):
            with self.subTest(scenario=scenario):
                fixture = self.phase() if scenario == 'C06' else StopArchiveTests.phase(self)
                job, _ = self.stop(fixture, pod_stop=pod_stop)
                if scenario == 'C06':
                    path = fixture.h.artifacts / job / 'pod-stop.json'
                    document = json.loads(path.read_text())
                    document.pop('end_confirmed_at', None)
                    path.write_bytes(encoded(document))
                _, manifest, _ = fixture.run_archive()
                self.assertEqual([], self.names(manifest, 'consumer_pod_stop'))
                self.assertIn(('monitoring_incomplete', 'consumer pod stop contract', job), [(g['code'], g['boundary'], g['expected_unit']) for g in manifest['gaps']])

    def test_c06_first_instance_stop_receipt_is_archived(self):
        fixture = self.phase()
        self.stopped(fixture, repeat=2)
        fixture.h.cli.put('consumer-record', fixture.root(2, 'consumer-subject') + 'stop-receipt.json', {
            'schema_version': 1, 'kind': 'consumer_stop_receipt', **fixture.identity(2, 'consumer-subject')})
        _, manifest, _ = fixture.run_archive()
        self.assertEqual([fixture.root(2, 'consumer-subject') + 'stop-receipt.json'], self.names(manifest, 'consumer_stop_receipt'))


INSTANCE_UIDS = {'consumer-instance-2': 'uid-instance-2', 'consumer-instance-3': 'uid-instance-3'}


class C04Phase(Phase):
    """A C04 phase C0: every repeat has two more subject instances. They have the subject Job's name, their own pods, and their files in "<job>.i<k>"."""

    def __init__(self, phase='C0', **kwargs):
        super().__init__('C04', phase, **kwargs)
        if phase == 'C0':
            for repeat in range(1, 6):
                for mode in INSTANCE_UIDS:
                    self.add_instance(repeat, mode)

    @staticmethod
    def own(mode):
        return 'consumer-subject' if mode in INSTANCE_UIDS else mode

    def job(self, repeat, mode):
        return super().job(repeat, self.own(mode))

    def identity(self, repeat, mode):
        value = {**super().identity(repeat, self.own(mode)), 'instance_id': self.pods[(repeat, mode)]}
        return {**value, 'pod_uid': INSTANCE_UIDS[mode]} if mode in INSTANCE_UIDS else value

    def add_instance(self, repeat, mode):
        job = self.job(repeat, mode)
        number = mode.rsplit('-', 1)[1]
        pod = f'{job}-i{number}-pod'
        self.pods[(repeat, mode)] = pod
        self.h.status['modes'].append({'mode': mode, 'job': job, 'item': None, 'configuration': None, 'repeat': repeat,
                                       'apply': 0, 'collect': 0, 'outcome': 'failed'})
        folder = self.h.artifacts / f'{job}.i{number}'
        folder.mkdir()
        (folder / 'pods.json').write_bytes(encoded({'items': [{'metadata': {'name': pod, 'uid': INSTANCE_UIDS[mode]}, 'spec': {'containers': [{'name': 'enrichment-consumer'}]},
                                                               'status': {'phase': 'Failed', 'containerStatuses': []}}]}))
        (folder / 'collection-status.json').write_bytes(encoded({'complete': True, 'smoke_marker_valid': False, 'gaps': []}))
        (folder / f'{pod}.containers.enrichment-consumer.log').write_bytes(b'')
        self.member(repeat, mode)
        identity = {'run_id': self.run, 'phase': self.phase, 'scenario_id': self.scenario, 'configuration_id': self.phase,
                    'job_name': job, 'pod_uid': INSTANCE_UIDS[mode], 'source_commit': 'a' * 40}
        client = {'ordinal': 1, 'role': 'LoadGenProducer', 'client_id': job, 'native_identity': None, 'build_status': 'built', 'report_count': 0,
                  'raw_sources': [], 'diagnostics': [], 'capture_complete': True, 'export_tail_status': 'unknown'}
        self.h.cli.put('native-monitoring', self.index_name(repeat, mode), {'schema_version': 1, 'identity': identity, 'clients': [client],
                                                                           'capture_complete': True, 'diagnostics_truncated': False})

    def index_name(self, repeat, mode):
        uid = INSTANCE_UIDS.get(mode, 'uid')
        return f'{self.run}/{self.phase}/{self.job(repeat, mode)}/{uid}/native-monitoring/index.json'

    def kill(self, repeat, mode, row=PROCESSED + KILL_INTENT, index=False):
        """Rewrite one subject instance as a killed member: no completion receipt, one record blob that ends as `row` says, and no native index."""
        self.member(repeat, mode, blobs=0, completion=False)
        stored = self.h.cli.blobs
        for name in [key for key in stored if key[1] == 'consumer-record' and key[2].startswith(self.root(repeat, mode) + 'record/')]:
            del stored[name]
        stored[('source123', 'consumer-record', self.blob_name(repeat, mode, 0))] = row
        stored.pop(('source123', 'consumer-record', self.root(repeat, mode) + 'completion.json'), None)
        if not index:
            stored.pop(('source123', 'native-monitoring', self.index_name(repeat, mode)), None)


class InstanceArchiveTests(unittest.TestCase):
    """Plan c04-run 3C.6, requirement W10: a C04 phase C0 repeat has three subject instances and the witness, and each instance is a configured self-kill."""
    SUBJECTS = ('consumer-subject', *INSTANCE_UIDS)

    def phase(self, factory=C04Phase, *args):
        fixture = factory(*args)
        self.addCleanup(fixture.close)
        return fixture

    def names(self, manifest, kind=None):
        return [o['source']['name'] for o in manifest['objects'] if kind is None or o['kind'] == kind]

    def test_c04_phase_archives_four_members(self):
        fixture = self.phase()
        with mock.patch.object(archive.Collector, 'consumer_member', autospec=True, side_effect=archive.Collector.consumer_member) as member:
            code, manifest, _ = fixture.run_archive()
        self.assertEqual([], manifest['gaps'])
        self.assertEqual(0, code)
        job = fixture.job(1, 'consumer-subject')
        repeat_one = {call.args[3:6] for call in member.call_args_list if call.args[2] == 1}
        self.assertEqual({(mode, job, fixture.pods[(1, mode)]) for mode in self.SUBJECTS} | {('consumer-witness', fixture.job(1, 'consumer-witness'), fixture.pods[(1, 'consumer-witness')])},
                         repeat_one)
        names = self.names(manifest)
        for mode in INSTANCE_UIDS:
            pod, number = fixture.pods[(1, mode)], mode.rsplit('-', 1)[1]
            for kind, leaf in (('consumer_registration', 'registration.json'), ('consumer_completion', 'completion.json')):
                self.assertTrue(any(n.endswith(f'{pod}/{leaf}') for n in self.names(manifest, kind)), (mode, kind))
            self.assertTrue(any('/consumer/' + pod + '/record/000000.jsonl' in n for n in names))
            self.assertIn(f'{job}.i{number}/pods.json', names)
            self.assertIn(f'{job}.i{number}/collection-status.json', names)
            self.assertIn(f'{job}.i{number}/{pod}.containers.enrichment-consumer.log', names)
            self.assertIn(fixture.index_name(1, mode), self.names(manifest, 'native_monitoring_index'))
        self.assertEqual(len(names), len(set(names)))  # an instance's object names never repeat another instance's
        units = {(u['mode'], u['job_name'], u['pod_name']) for u in manifest['expected_units'] if u['repeat'] == 1 and u['mode'] in self.SUBJECTS}
        self.assertEqual({(mode, job, fixture.pods[(1, mode)]) for mode in self.SUBJECTS}, units)
        self.assertEqual('C04', manifest['run']['scenario_id'])
        self.assertEqual({'loadgen', 'verifier', 'probe', 'enrichment'}, set(manifest['run']['images']))

    def test_every_subject_instance_is_a_configured_self_kill(self):
        fixture = self.phase()
        for repeat in range(1, 6):
            for mode in self.SUBJECTS:
                fixture.kill(repeat, mode)
        code, manifest, _ = fixture.run_archive()
        self.assertEqual(0, code)
        self.assertEqual([], manifest['gaps'])
        for repeat in range(1, 6):
            for mode in self.SUBJECTS:
                name = fixture.index_name(repeat, mode)
                index = next(o for o in manifest['objects'] if o['source']['name'] == name)
                self.assertEqual((False, 'missing', 'configured_self_kill'), (index['required'], index['state'], index['gap_code']), (repeat, mode))

    def test_a_missing_instance_index_is_a_gap_unless_the_instance_killed_itself(self):
        fixture = self.phase()
        for repeat in range(1, 6):
            for mode in self.SUBJECTS:
                fixture.kill(repeat, mode)
        fixture.kill(2, 'consumer-instance-3', row=PROCESSED)  # its last row is not the kill-intent row
        fixture.kill(3, 'consumer-instance-2', row=PROCESSED + KILL_INTENT + PROCESSED)  # a row follows the kill-intent row
        fixture.member(4, 'consumer-instance-3', blobs=1, completion=True)  # it has a completion receipt
        fixture.h.cli.blobs.pop(('source123', 'native-monitoring', fixture.index_name(4, 'consumer-instance-3')), None)
        code, manifest, _ = fixture.run_archive()
        self.assertEqual(1, code)
        missing = {g['object_name'] for g in manifest['gaps'] if g['code'] == 'source_missing'}
        self.assertEqual({fixture.index_name(2, 'consumer-instance-3'), fixture.index_name(3, 'consumer-instance-2'),
                          fixture.index_name(4, 'consumer-instance-3')}, missing)
        units = {g['expected_unit'] for g in manifest['gaps'] if g['code'] == 'monitoring_incomplete' and g['boundary'] == 'native index unavailable'}
        self.assertEqual({fixture.job(2, 'consumer-subject'), fixture.job(3, 'consumer-subject'), fixture.job(4, 'consumer-subject')}, units)

    def test_the_witness_index_stays_a_gap(self):
        fixture = self.phase()
        for repeat in range(1, 6):
            for mode in self.SUBJECTS:
                fixture.kill(repeat, mode)
        fixture.h.cli.blobs.pop(('source123', 'native-monitoring', fixture.index_name(1, 'consumer-witness')), None)
        code, manifest, _ = fixture.run_archive()
        self.assertEqual(1, code)
        self.assertEqual([fixture.index_name(1, 'consumer-witness')], [g['object_name'] for g in manifest['gaps'] if g['code'] == 'source_missing'])

    def test_phase_c1_is_an_ordinary_consumer_phase_and_has_no_expected_absence(self):
        fixture = self.phase(C04Phase, 'C1')
        code, manifest, _ = fixture.run_archive()
        self.assertEqual(0, code)
        self.assertEqual({'consumer-subject', 'consumer-witness', 'start-line', 'loadgen', 'verify', 'judge'}, {u['mode'] for u in manifest['expected_units']})
        self.assertEqual('C04', manifest['run']['scenario_id'])
        fixture = self.phase(C04Phase, 'C1')
        fixture.kill(1, 'consumer-subject')  # a phase C1 subject has no configured kill
        code, manifest, _ = fixture.run_archive()
        self.assertEqual(1, code)
        self.assertEqual([fixture.index_name(1, 'consumer-subject')], [g['object_name'] for g in manifest['gaps'] if g['code'] == 'source_missing'])

    def test_a_second_record_of_a_mode_is_invalid(self):
        for mode in ('consumer-subject', 'consumer-instance-2', 'consumer-instance-3'):
            with self.subTest(mode=mode):
                fixture = self.phase()
                fixture.h.status['modes'].append({'mode': mode, 'repeat': 1, 'job': fixture.job(1, 'consumer-subject'), 'apply': 0, 'collect': 0, 'outcome': 'complete'})
                _, manifest, _ = fixture.run_archive()
                self.assertEqual(1, len(gaps(manifest, 'inventory construction')))

    def test_an_instance_record_with_another_job_is_invalid(self):
        fixture = self.phase()
        next(r for r in fixture.h.status['modes'] if r['mode'] == 'consumer-instance-2' and r['repeat'] == 1)['job'] = fixture.job(1, 'consumer-witness')
        _, manifest, _ = fixture.run_archive()
        self.assertEqual(1, len(gaps(manifest, 'inventory construction')))

    def test_an_instance_record_in_phase_c1_or_another_scenario_is_invalid(self):
        for factory, args in ((C04Phase, ('C1',)), (Phase, ('C03', 'C0'))):
            with self.subTest(scenario=factory.__name__):
                fixture = self.phase(factory, *args)
                fixture.h.status['modes'].append({'mode': 'consumer-instance-2', 'repeat': 1, 'job': fixture.job(1, 'consumer-subject'), 'apply': 0, 'collect': 0,
                                                  'outcome': 'complete'})
                _, manifest, _ = fixture.run_archive()
                self.assertEqual(1, len(gaps(manifest, 'inventory construction')))

    def test_a_missing_instance_record_is_a_gap(self):
        fixture = self.phase()
        fixture.h.status['modes'][:] = [r for r in fixture.h.status['modes'] if not (r['mode'] == 'consumer-instance-3' and r['repeat'] == 2)]
        code, manifest, _ = fixture.run_archive()
        self.assertEqual(1, code)
        self.assertIn(('monitoring_incomplete', 'missing job status', fixture.job(2, 'consumer-subject')),
                      [(g['code'], g['boundary'], g['expected_unit']) for g in manifest['gaps']])


def pause_document(**changes):
    """A `pause.json` as the C04 phase C1 workflow step writes it."""
    entry = {'index': 1, 'scheduled_at': '2026-12-05T10:01:00.000Z', 'stop_sent_at': '2026-12-05T10:01:00.100Z', 'stop_exit_code': 0, 'pid': 4242,
             'stop_pod_time': 5160.0, 'stop_length_seconds': 15.0,
             'cont_attempts': [{'sent_at': '2026-12-05T10:01:15.100Z', 'exit_code': 0, 'pod_time': 5175.0}]}
    document = {'dialect': 'c04_pause', 'pod': 'pod-a', 'pod_uid': 'uid-a', 'start_line_returned_at': '2026-12-05T10:00:00.000Z',
                'pauses': [entry, {**entry, 'index': 2, 'scheduled_at': '2026-12-05T10:02:30.000Z'}], 'outcome': 'complete'}
    document.update(changes)
    return document


class PauseArchiveTests(unittest.TestCase):
    """Plan c04-redesign requirement W6: a C04 phase C1 subject's `pause.json` is archived under the kind `consumer_pause`, with closed keys."""
    GAP = ('monitoring_incomplete', 'consumer pause contract')

    def phase(self, factory=C04Phase, *args):
        fixture = factory(*args)
        self.addCleanup(fixture.close)
        return fixture

    def write(self, fixture, document, repeat=1):
        job = fixture.job(repeat, 'consumer-subject')
        (fixture.h.artifacts / job / 'pause.json').write_bytes(encoded(document))
        return job

    def names(self, manifest, kind):
        return [o['source']['name'] for o in manifest['objects'] if o['kind'] == kind]

    def contract_gaps(self, manifest):
        return [(g['code'], g['boundary']) for g in manifest['gaps'] if g['boundary'] == self.GAP[1]]

    def test_a_valid_pause_file_is_archived(self):
        fixture = self.phase(C04Phase, 'C1')
        job = self.write(fixture, pause_document())
        code, manifest, _ = fixture.run_archive()
        self.assertEqual(0, code)
        self.assertEqual([f'{job}/pause.json'], self.names(manifest, 'consumer_pause'))
        self.assertEqual([], manifest['gaps'])

    def test_a_file_for_every_outcome_is_archived(self):
        for outcome in ('complete', 'pause_failed', 'not_run'):
            with self.subTest(outcome=outcome):
                fixture = self.phase(C04Phase, 'C1')
                job = self.write(fixture, pause_document(outcome=outcome))
                _, manifest, _ = fixture.run_archive()
                self.assertEqual([f'{job}/pause.json'], self.names(manifest, 'consumer_pause'))

    def test_no_file_is_not_a_gap(self):
        fixture = self.phase(C04Phase, 'C1')
        code, manifest, _ = fixture.run_archive()
        self.assertEqual((0, [], []), (code, self.names(manifest, 'consumer_pause'), manifest['gaps']))

    def test_another_key_or_dialect_is_a_gap_and_is_not_archived(self):
        top = pause_document()
        top['extra'] = 1
        entry = pause_document()
        entry['pauses'][0]['extra'] = 1
        attempt = pause_document()
        attempt['pauses'][0]['cont_attempts'][0]['extra'] = 1
        missing = pause_document()
        del missing['pod_uid']
        cases = {'top-level key': top, 'entry key': entry, 'attempt key': attempt, 'missing key': missing,
                 'dialect of C06': pause_document(dialect='c06_pod_stop'), 'unknown outcome': pause_document(outcome='unknown'),
                 'one pause': pause_document(pauses=pause_document()['pauses'][:1]), 'index out of order': pause_document(pauses=pause_document()['pauses'][::-1]),
                 'four attempts': pause_document(pauses=[{**pause_document()['pauses'][0], 'cont_attempts': [pause_document()['pauses'][0]['cont_attempts'][0]] * 4},
                                                         pause_document()['pauses'][1]]),
                 'boolean pid': pause_document(pauses=[{**pause_document()['pauses'][0], 'pid': True}, pause_document()['pauses'][1]])}
        for label, document in cases.items():
            with self.subTest(label):
                fixture = self.phase(C04Phase, 'C1')
                job = self.write(fixture, document)
                code, manifest, _ = fixture.run_archive()
                self.assertEqual(1, code)
                self.assertEqual([], self.names(manifest, 'consumer_pause'))
                self.assertEqual([self.GAP], self.contract_gaps(manifest))
                self.assertEqual([job], [g['expected_unit'] for g in manifest['gaps'] if g['boundary'] == self.GAP[1]])

    def test_read_pause_rejects_with_invalid_archive_config(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'pause.json'
            self.assertIsNone(archive.read_pause(path))
            path.write_bytes(encoded(pause_document()))
            self.assertEqual('c04_pause', archive.read_pause(path)['dialect'])
            for document in (pause_document(dialect='c06_pod_stop'), {**pause_document(), 'extra': 1}):
                path.write_bytes(encoded(document))
                with self.assertRaises(archive.InvalidArchiveConfig):
                    archive.read_pause(path)

    def test_phase_c0_and_other_scenarios_do_not_read_the_file(self):
        for factory, args in ((C04Phase, ('C0',)), (Phase, ('C03', 'C1'))):
            with self.subTest(scenario=factory.__name__):
                fixture = self.phase(factory, *args)
                job = self.write(fixture, pause_document())
                _, manifest, _ = fixture.run_archive()
                self.assertEqual([], self.names(manifest, 'consumer_pause'))
                self.assertEqual([], self.contract_gaps(manifest))


if __name__ == '__main__':
    unittest.main()
