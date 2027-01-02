"""Synthetic transport regressions; producer integration has its own required fixture command."""
import base64
import copy
import hashlib
import importlib.util
import contextlib
import io
import json
import os
import stat
import subprocess

import yaml
from pathlib import Path
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

REPO = Path(__file__).resolve().parents[4]


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


phase = module('phase_v2_tests', REPO / 'infra/scripts/phase/phase.py')
v2 = module('v2_transport_tests', REPO / 'infra/scripts/phase/probe_v2.py')
SHA = 'a' * 40
IMAGES = {name: {'digest': 'sha256:' + character * 64, 'reference': f'synthetic.azurecr.io/parchwell/{name}@sha256:' + character * 64}
          for name, character in (('loadgen', 'b'), ('verifier', 'c'))}
RUN = 'probe-synthetic'
NS = '/subscriptions/synthetic/resourceGroups/synthetic/providers/Microsoft.EventHub/namespaces/synthetic'
ACCOUNTS = {name: {'name': name, 'client_id': 'client-' + name, 'principal_id': 'principal-' + name,
                   'subject': 'system:serviceaccount:parchwell:' + name} for name in v2.ACCOUNTS}


def registration(item='B08', configuration='C0', stage='action', account='loadgen'):
    job = v2.job_name(RUN, item, configuration, stage)
    return {'schema_version': 2, 'mode': 'single-action-v2', 'synthetic': True, 'run_id': RUN,
            'scenario_id': item, 'configuration_id': configuration, 'stage': stage, 'source_commit': SHA,
            'job_name': job, 'pod_name': job + '-pod', 'pod_uid': 'synthetic-pod-uid', 'service_account': account}


def capture(identity):
    slots = []
    for ordinal in range(1, 6):
        slots.append({'repeat': ordinal, 'admission': 'not_applicable_no_delivery', 'client_id': None, 'action': 'assign_consume',
            'terminal': False, 'elapsed_ms': 0, 'terminal_unix_ms': None, 'settings': {}, 'omitted_keys': [],
            'metadata_partitions': None, 'requested': None, 'delivery': None,
            'read_observation': {'records_seen': 0, 'eof_count': 0, 'record': None}, 'result': None, 'error': None,
            'client_errors': [], 'statistics': [], 'diagnostics': []})
    return {**identity, 'managed_version': '2.16.0', 'native_version': '2.16.0', 'repeats': slots,
            'handler_exit_code': 0, 'cleanup_completed': True, 'host_cleanup_completed': True}


def dropped_error_cases(identity, capacity):
    """Synthetic wire cases shared by transport and the actor log archive, including invalid JSON field forms."""
    def case(rows, token, accepted=False, skipped=False):
        document = capture(identity)
        slot = document['repeats'][0]
        if not skipped:
            slot.update(admission='required', action='create_topics' if identity['scenario_id'] == 'D01' else 'produce_one',
                        client_id=identity['pod_name'] + '-r1', terminal=True, terminal_unix_ms=100, elapsed_ms=50,
                        result='success')
        slot['client_errors'] = [{'code': -195, 'is_fatal': False, 'origin': 'local', 'reason': 'synthetic 10.0.0.1',
                                  'observed_elapsed_ms': n, 'sequence': n} for n in range(1, rows + 1)]
        if token is not None:
            slot['client_errors_dropped'] = 'TOKEN'
        raw = json.dumps(document).replace('"TOKEN"', str(token)).encode()
        return (rows, token, skipped), raw, accepted

    for value in (0, 1, 2, 9223372036854775806, 9223372036854775807):
        yield case(capacity, value, True)
    for invalid in (None, '0, "client_errors_dropped": 0', 'null', 'true', '"1"', '-1', '1.5', '1e0',
                    '9223372036854775808', '0, "unknown": 0'):
        yield case(capacity, invalid)
    for rows in (0, capacity - 1):
        yield case(rows, None, True)
        yield case(rows, 0)
        yield case(rows, 1)
    yield case(capacity + 1, None)
    for rows in (0, capacity):
        yield case(rows, 0, skipped=True)
        yield case(rows, 1, skipped=True)


def admin_record(identity):
    """A valid D01 admin record for the identity's configuration."""
    configuration = identity['configuration_id']
    number = int(configuration[1:])
    call = ('create_topics', 'create_partitions', 'describe_configs')[number % 3]
    repeats = [{'repeat': n, 'call': call,
                'target': (f'd01-create-r{n}', 'd01-partitions', 'document-events')[number % 3],
                'requested_partitions': (1, 1 + n, None)[number % 3],
                'replication_factor': 1 if number % 3 == 0 else None, 'request_timeout_ms': 60000,
                'attempted': True, 'config_entries': None, 'config_entries_truncated': False} for n in range(1, 6)]
    versions = {'min_version': 0, 'max_version': 4}
    control = None if number < 3 else {'outcome': 'delivered', 'code': None, 'origin': None}
    return {**identity, 'schema_version': 2, 'mode': 'probe_v2_admin', 'control': control,
            'offer': {'status': 'observed', 'metadata': versions, 'create_topics': None, 'create_partitions': None,
                      'describe_configs': None}, 'repeats': repeats}


def admin_line(identity, **changes):
    return b'PARCHWELL_PROBE_V2_ADMIN ' + json.dumps({**admin_record(identity), **changes}).encode() + b'\n'


def limit_document(identity, ended_by='error', count=2):
    """A valid D01 limit record whose loop made count creates."""
    creates = [{'number': n, 'started_ms': n, 'ended_ms': n + 1, 'result': 'created'} for n in range(1, count + 1)]
    error = None
    if ended_by == 'error':
        creates[-1]['result'] = 'error'
        error = {'code': 44, 'origin': 'broker', 'reason': 'synthetic quota'}
    return {**identity, 'schema_version': 1, 'mode': 'probe_v2_limit', 'maximum': 133, 'window_ms': 1800000,
            'request_timeout_ms': 60000, 'ended_by': ended_by, 'creates': creates, 'error': error}


def pod(record):
    worker = 'verifier' if record['stage'] == 'judge' else 'loadgen'
    return {'metadata': {'name': record['job'] + '-pod', 'uid': 'synthetic-pod-uid',
                         'ownerReferences': [{'controller': True, 'kind': 'Job', 'name': record['job']}],
                         'annotations': {'azure.workload.identity/client-id': 'private-client'}},
            'spec': {'serviceAccountName': record['role'], 'containers': [{'name': record['role'], 'image': IMAGES[worker]['reference'],
                      'env': [{'name': 'AZURE_TENANT_ID', 'value': 'private-tenant'}, {'name': 'AZURE_CLIENT_ID', 'value': 'private-client'},
                              {'name': 'ProbeV2__WorkloadIdentityClientId', 'value': 'private-client'}, {'name': 'AZURE_SUBSCRIPTION_ID', 'value': 'private-subscription'}]}]},
            'status': {'containerStatuses': [{'name': record['role'], 'imageID': IMAGES[worker]['reference'], 'state': {'terminated': {'exitCode': 0}}}]}}


def candidate(item='B08', configuration='C0'):
    outcome = {'result': 'success', 'error_code': None, 'is_fatal': None, 'origin': None}
    repeats = [{'repeat': i, 'status': 'complete_valid', 'reasons': [], 'outcome_class': outcome, 'broker_count': 0, 'statistics_reference': None,
                'semantic_outcome': {'delivered_partition': None, 'consumed_partition': None, 'key_base64': None, 'value_kind': None, 'value_match': None},
                'delivery': None, 'read_observation': None, 'seed_reference': None, 'control_references': [], 'clients': []} for i in range(1, 6)]
    return {'schema_version': 2, 'mode': 'single-action-v2', 'synthetic': True, 'run_id': RUN, 'scenario_id': item,
            'configuration_id': configuration, 'source_commit': SHA, 'managed_version': '2.16.0', 'native_version': '2.16.0',
            'image_digests': {w: v['digest'] for w, v in IMAGES.items()}, 'status': 'complete_valid', 'repeats': repeats,
            'deterministic': True, 'outcome_class': outcome, 'adr012_counts': 'not_applicable', 'diagnostics': ['smoke_only'],
            'security_finding': False, 'item_assessment': None}


def batch_3_rows(*items):
    """Test-only configurations for batch 3 items. Issues 1103 and 1104 decide the real ones."""
    stages = (('action', 'loadgen', 1980), ('read', 'probe', 900), ('judge', 'verifier', 120))
    return {item: {'C0': stages, 'C1': stages} for item in items}


class ProbeV2Tests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.private, self.artifacts, self.candidates = (root / p for p in ('private', 'artifacts', 'candidates'))
        for path in (self.private, self.artifacts, self.candidates):
            path.mkdir()
        self.environment = patch.dict(os.environ, {'PARCHWELL_PRIVATE_DIRECTORY': str(self.private), 'PARCHWELL_ARTIFACT_DIRECTORY': str(self.artifacts),
            'PARCHWELL_CANDIDATE_DIRECTORY': str(self.candidates), 'PARCHWELL_REPOSITORY': str(REPO), 'PARCHWELL_SCENARIO': 'probe-batch-2',
            'PARCHWELL_RUN_KIND': 'smoke', 'PARCHWELL_BATCH_ITEMS': 'all'})
        self.environment.start()
        self.addCleanup(self.environment.stop)
        self.state = {'phase': 'single-action', 'run_id': RUN, 'modes': [], 'candidate': None, 'safety_stop': False}
        self.write(self.artifacts / 'phase-status.json', self.state)
        self.write(self.private / 'phase.json', {'scenario': 'probe-batch-2', 'run_kind': 'smoke', 'items': list(v2.ITEMS),
            'run_id': RUN, 'source_commit': SHA, 'images': IMAGES, 'phase': 'single-action'})
        self.write(self.private / 'cluster-output.json', {'workload_identity': {'value': {'service_accounts': {a: {k: v[k] for k in ('name', 'client_id', 'subject')} for a, v in ACCOUNTS.items()}}}})
        self.write(self.private / 'persistent-output.json', {'application_insights_connection_string': {'value': 'synthetic-telemetry'}})
        deployed = {'namespace_id': NS, 'topics': {t: NS + '/eventhubs/' + t for t in v2.TOPICS},
                    'accounts': {a: {k: ACCOUNTS[a][k] for k in ('client_id', 'principal_id')} for a in v2.ACCOUNTS},
                    'assignments': {}, 'probe_namespace_data_roles': True}
        self.write(self.private / 'ephemeral-output.json', {'eventhubs': {'value': {'namespace_name': 'synthetic', 'bootstrap_servers': 'synthetic.servicebus.windows.net:9093', 'topics': {'events': v2.TOPICS[0], 'state': v2.TOPICS[1], 'dlq': v2.TOPICS[2]}}},
            'blob': {'value': {'account_url': 'https://synthetic.blob.core.windows.net', 'containers': {'verifier': 'verifier'}}},
            'private_endpoint_ips': {'value': {'eventhubs': '10.0.0.4', 'blob': '10.0.0.5'}}, 'probe_v2_role_scope': {'value': deployed}})
        self.p = phase.Phase()
        self.subject = v2.ProbeV2(self.p)
        self.calls = []

    @staticmethod
    def write(path, value):
        path.write_text(json.dumps(value))

    def record(self, stage='action', item='B08', configuration='C0', role=None):
        role = role or ('verifier' if stage == 'judge' else 'loadgen')
        return {'job': v2.job_name(RUN, item, configuration, stage), 'item': item, 'configuration': configuration,
                'stage': stage, 'role': role, 'outcome': 'complete', 'collect': 0}

    def evidence(self, record):
        directory = self.artifacts / record['job']
        directory.mkdir(exist_ok=True)
        self.write(directory / 'pods.json', {'items': [pod(record)]})
        ident = registration(record['item'], record['configuration'], record['stage'], record['role'])
        raw_registration = json.dumps(ident, indent=None, separators=(', ', ': ')).encode()
        raw_capture = json.dumps(capture(ident), separators=(',', ':')).encode()
        log = v2.actor_log_path(self.private, record['job'], record['job'] + '-pod', record['role'])
        log.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        log.write_bytes(v2.REGISTRATION_MARKER + raw_registration + b'\n' + v2.CAPTURE_MARKER + raw_capture + b'\n')
        return log, raw_registration, raw_capture

    def selected_evidence(self, record, skipped_first=False):
        log, raw_registration, raw_capture = self.evidence(record)
        document = json.loads(raw_capture)
        for slot in document['repeats']:
            slot['admission'] = 'required'
        if skipped_first:
            document['repeats'][0]['admission'] = 'skipped'
        log.write_bytes(v2.REGISTRATION_MARKER + raw_registration + b'\n' + v2.CAPTURE_MARKER
                        + json.dumps(document).encode() + b'\n')

    def transported(self, record):
        payload = {}
        capture_parts = []
        for part in range(4):
            name = record['job'] + '-evidence' + (f'-{part}' if part else '')
            path = self.private / 'probe-v2' / (name + '.json')
            raw = path.read_bytes()
            self.assertLessEqual(len(raw), 1048576)
            manifest = json.loads(raw)
            self.assertTrue(manifest['immutable'])
            self.assertEqual(self.p.read('phase.json')['run_id'], manifest['metadata']['labels']['app.kubernetes.io/instance'])
            self.assertEqual(name, manifest['metadata']['name'])
            self.assertNotIn('data', manifest)
            fields = manifest['binaryData']
            expected = {f'capture.json.part{part}'} | ({'registration.json', 'pod.json'} if part == 0 else set())
            self.assertEqual(expected, set(fields))
            decoded = {key: base64.b64decode(value, validate=True) for key, value in fields.items()}
            capture_parts.append(decoded.pop(f'capture.json.part{part}'))
            self.assertLessEqual(len(capture_parts[-1]), 524288)
            payload.update(decoded)
        payload['capture.json'] = b''.join(capture_parts)
        return payload

    def fake(self, args, seconds, output=None, maximum=4194304):
        self.calls.append((args, seconds, output, maximum))
        if output is not None:
            output.write_text('{}')
        return 0

    def test_selection_preserves_smoke_all_and_accepts_scientific_batch(self):
        for kind, items, valid in [('smoke', 'all', True), ('batch', 'all', True), ('smoke', 'B08', False), ('smoke', '', False), ('unknown', 'all', False)]:
            with self.subTest(kind=kind, items=items), patch.dict(os.environ, PARCHWELL_RUN_KIND=kind, PARCHWELL_BATCH_ITEMS=items):
                if valid:
                    self.assertEqual(0, self.p.validate_batch())
                    with patch.dict(os.environ, {'PARCHWELL_PRIVATE_DIRECTORY': ''}), \
                         patch.object(self.p, 'run', side_effect=self.fake), patch.object(self.p, 'read', side_effect=AssertionError('no private input')):
                        self.assertEqual(0, self.p.single_action_seed())
                    self.assertEqual([], self.calls)
                else:
                    with self.assertRaisesRegex(phase.Failure, 'unsupported probe batch selection'):
                        self.p.validate_batch()
                    with self.assertRaises(phase.Failure), patch.object(self.p, 'prepare_shared', side_effect=AssertionError('must validate first')):
                        self.p.prepare_batch()

    def selected_controls(self):
        phase_data = self.p.read('phase.json')
        phase_data.update(run_kind='smoke', items=['F06'], probe_v2_selection='authentication-controls',
                          capture_authentication_metadata=True)
        self.write(self.private / 'phase.json', phase_data)
        os.environ.update(PARCHWELL_BATCH_ITEMS='authentication-controls', PARCHWELL_CAPTURE_AUTHENTICATION_METADATA='true')

    def native_controls(self, principal=None):
        self.selected_controls()
        saved = self.p.read('phase.json')
        saved['test_native_authentication'] = True
        self.write(self.private / 'phase.json', saved)
        if principal is not None:
            ephemeral = self.p.read('ephemeral-output.json')
            ephemeral['probe_v2_role_scope']['value']['accounts']['loadgen']['principal_id'] = principal
            self.write(self.private / 'ephemeral-output.json', ephemeral)

    def test_selected_values_pass_capture_only_to_actor_workers(self):
        self.selected_controls()
        actors = []
        for item, configuration in v2.AUTHENTICATION_CONTROLS:
            for stage, role, _ in v2.stages(item, configuration):
                runtime = self.subject.values(item, configuration, stage, role)['runtime']
                if stage == 'judge':
                    self.assertNotIn('capture_authentication_metadata', runtime)
                else:
                    self.assertIs(runtime['capture_authentication_metadata'], True)
                    actors.append((item, configuration, stage))
        self.assertEqual([('F06', 'C6', 'seed'), ('F06', 'C6', 'action'), ('F06', 'C9', 'action')], actors)
        saved = self.p.read('phase.json')
        saved['capture_authentication_metadata'] = 'true'
        self.write(self.private / 'phase.json', saved)
        with self.assertRaisesRegex(ValueError, 'v2_smoke_selection'):
            self.subject.selection()
        saved['capture_authentication_metadata'] = True
        saved['scenario'] = 'A01'
        self.write(self.private / 'phase.json', saved)
        with self.assertRaisesRegex(ValueError, 'v2_smoke_selection'):
            self.subject.selection()

    def test_handler_refresh_flag_is_frozen_and_only_reaches_two_ordinary_actor_tuples(self):
        self.selected_controls()
        saved = self.p.read('phase.json')
        saved['test_handler_refresh_path'] = True
        self.write(self.private / 'phase.json', saved)
        self.assertEqual(('authentication-controls', v2.AUTHENTICATION_CONTROLS), self.subject.selection())
        enabled = []
        for item, configuration in v2.AUTHENTICATION_CONTROLS:
            for stage, role, _ in v2.stages(item, configuration):
                runtime = self.subject.values(item, configuration, stage, role)['runtime']
                expected = (item, configuration, stage, role) in (
                    ('F06', 'C6', 'seed', 'loadgen'),
                    ('F06', 'C9', 'action', 'enrichment-consumer'))
                self.assertEqual(expected, runtime.get('test_handler_refresh_path', False))
                if expected:
                    self.assertIs(runtime['capture_authentication_metadata'], True)
                    enabled.append((item, configuration, stage, role))
        self.assertEqual([('F06', 'C6', 'seed', 'loadgen'), ('F06', 'C9', 'action', 'enrichment-consumer')], enabled)
        for field, invalid in [('test_handler_refresh_path', 'true'), ('items', ['B08']), ('run_kind', 'batch'),
                               ('capture_authentication_metadata', False), ('probe_v2_selection', 'all')]:
            corrupted = dict(saved)
            corrupted[field] = invalid
            self.write(self.private / 'phase.json', corrupted)
            with self.assertRaisesRegex(ValueError, 'v2_smoke_selection'):
                self.subject.selection()

    def test_selected_batch_is_fixed_dependency_closed_and_separate_from_full_smoke(self):
        self.selected_controls()
        stages_seen = []
        candidate_downloads = []
        candidate_payloads = {}

        def prepare_candidate(record):
            prefix = f"{RUN}/single-action-v2/{record['item']}/{record['configuration']}/"
            raw = json.dumps(candidate(record['item'], record['configuration'])).encode()
            receipt = {'schema_version': 2, 'mode': 'single-action-v2-judge', 'run_id': RUN,
                       'scenario_id': record['item'], 'configuration_id': record['configuration'],
                       'source_commit': SHA, 'job_name': record['job'], 'pod_name': record['job'] + '-pod',
                       'pod_uid': 'synthetic-pod-uid', 'candidate_name': prefix + 'candidate.json',
                       'candidate_sha256': hashlib.sha256(raw).hexdigest(), 'handler_exit_code': 0,
                       'cleanup_completed': True}
            candidate_payloads[prefix + 'candidate.json'] = raw
            candidate_payloads[prefix + 'judge-completion.json'] = json.dumps(receipt).encode()

        def download(name, target, maximum, deadline):
            candidate_downloads.append(name)
            payload = candidate_payloads[name]
            target.write_bytes(payload)
            return payload

        def run_stage(item, configuration, stage, role, seconds, deadline, skip):
            stages_seen.append((item, configuration, stage, role))
            record = self.record(stage, item, configuration, role)
            state = self.p.state(); state['modes'].append(record); self.p.save_state(state)
            if stage == 'judge':
                self.evidence(record)
            else:
                self.selected_evidence(record)
            if stage == 'judge':
                prepare_candidate(record)
            return record
        with patch.object(self.subject, 'scope', return_value=True), patch.object(self.p, 'admission_allowed', return_value=True), \
             patch.object(self.subject, 'run_stage', side_effect=run_stage), patch.object(self.p, 'run', side_effect=self.fake), \
             patch.object(self.p, 'download_blob', side_effect=download):
            self.assertEqual(0, self.subject.run_batch())
        self.assertEqual([('F06', 'C6', 'seed', 'loadgen'), ('F06', 'C6', 'action', 'probe'),
                          ('F06', 'C6', 'judge', 'verifier'), ('F06', 'C9', 'action', 'enrichment-consumer'),
                          ('F06', 'C9', 'judge', 'verifier')], stages_seen)
        state = self.p.state()
        self.assertEqual(5, len(state['modes']))
        self.assertEqual([('F06', 'C6'), ('F06', 'C9')],
                         [(candidate['item'], candidate['configuration']) for candidate in state['candidates']])
        self.assertEqual([f'{RUN}/single-action-v2/{item}/{configuration}/{name}'
                          for item, configuration in v2.AUTHENTICATION_CONTROLS
                          for name in ('candidate.json', 'judge-completion.json')], candidate_downloads)
        self.assertEqual(14, len(state['not_selected']))
        self.assertEqual([(item, configuration) for item, configuration in v2.CONFIGURATIONS
                          if (item, configuration) not in v2.AUTHENTICATION_CONTROLS],
                         [(entry['item'], entry['configuration']) for entry in state['not_selected']])
        report = json.loads((self.artifacts / 'authentication-metadata-collection.json').read_text())
        self.assertEqual({'schema_version', 'mode', 'selection', 'run_id', 'source_commit', 'image_digests', 'configurations',
                          'jobs', 'action_slots', 'maximum_clients', 'admitted_client_slots', 'transport_passed',
                          'metadata_assessed', 'cleanup_required'}, set(report))
        self.assertEqual(5, report['jobs']); self.assertEqual(10, report['action_slots']); self.assertEqual(15, report['maximum_clients'])
        self.assertEqual([{'item': 'F06', 'configuration': 'C6'}, {'item': 'F06', 'configuration': 'C9'}], report['configurations'])
        self.assertEqual(15, report['admitted_client_slots']); self.assertTrue(report['transport_passed'])
        self.assertFalse(report['metadata_assessed']); self.assertTrue(report['cleanup_required'])
        self.assertFalse((self.artifacts / 'probe-v2-smoke.json').exists())

    def test_native_stage_graph_extends_only_the_f06_c6_route_and_only_with_the_flag(self):
        self.assertEqual((('seed', 'loadgen', 1980), ('action', 'probe', 900), ('judge', 'verifier', 120),
                          ('nativejwt', 'loadgen', 900), ('nativeimds', 'loadgen', 900),
                          ('nativeimdsnode', 'loadgen', 900)), v2.stages('F06', 'C6', True))
        self.assertEqual(v2.stages('F06', 'C9'), v2.stages('F06', 'C9', True))
        self.assertEqual((('seed', 'loadgen', 1980), ('action', 'probe', 900), ('judge', 'verifier', 120)), v2.stages('F06', 'C6'))
        self.assertEqual(49, sum(len(v2.stages(item, configuration)) for item, configuration in v2.CONFIGURATIONS))
        self.assertEqual(49, sum(len(v2.stages(item, configuration, False)) for item, configuration in v2.CONFIGURATIONS))

    def test_native_authentication_flag_is_frozen_and_reaches_only_the_three_native_stages(self):
        self.native_controls()
        self.assertEqual(('authentication-controls', v2.AUTHENTICATION_CONTROLS), self.subject.selection())
        modes = {'nativejwt': 'jwt-bearer', 'nativeimds': 'azure-imds-workload', 'nativeimdsnode': 'azure-imds-default'}
        seen = []
        for item, configuration in v2.AUTHENTICATION_CONTROLS:
            for stage, role, _ in v2.stages(item, configuration, True):
                runtime = self.subject.values(item, configuration, stage, role)['runtime']
                if stage in modes:
                    self.assertEqual(modes[stage], runtime['native_authentication'])
                    self.assertEqual('principal-loadgen', runtime['native_principal_id'])
                    self.assertIs(True, runtime['capture_authentication_metadata'])
                    self.assertNotIn('test_handler_refresh_path', runtime)
                    seen.append(stage)
                else:
                    self.assertNotIn('native_authentication', runtime)
                    self.assertNotIn('native_principal_id', runtime)
        self.assertEqual(['nativejwt', 'nativeimds', 'nativeimdsnode'], seen)
        saved = self.p.read('phase.json')
        for field, invalid in [('test_native_authentication', 'true'), ('test_handler_refresh_path', True),
                               ('capture_authentication_metadata', False), ('items', ['B08']),
                               ('run_kind', 'batch'), ('probe_v2_selection', 'all')]:
            corrupted = dict(saved)
            corrupted[field] = invalid
            self.write(self.private / 'phase.json', corrupted)
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, 'v2_smoke_selection'):
                self.subject.selection()

    def test_native_stage_is_rejected_without_the_frozen_flag(self):
        self.selected_controls()
        for stage in ('nativejwt', 'nativeimds', 'nativeimdsnode'):
            with self.subTest(stage=stage), self.assertRaisesRegex(ValueError, 'v2_stage'):
                self.subject.values('F06', 'C6', stage, 'loadgen')

    def test_imds_native_stages_are_scheduled_again_with_the_flag(self):
        self.native_controls()
        for stage, mode in (('nativeimds', 'azure-imds-workload'), ('nativeimdsnode', 'azure-imds-default')):
            with self.subTest(stage=stage):
                self.assertEqual(mode, self.subject.values('F06', 'C6', stage, 'loadgen')['runtime']['native_authentication'])

    def test_native_selected_batch_runs_native_stages_after_the_c6_judge(self):
        self.native_controls()
        stages_seen = []
        candidate_payloads = {}

        def prepare_candidate(record):
            prefix = f"{RUN}/single-action-v2/{record['item']}/{record['configuration']}/"
            raw = json.dumps(candidate(record['item'], record['configuration'])).encode()
            receipt = {'schema_version': 2, 'mode': 'single-action-v2-judge', 'run_id': RUN,
                       'scenario_id': record['item'], 'configuration_id': record['configuration'],
                       'source_commit': SHA, 'job_name': record['job'], 'pod_name': record['job'] + '-pod',
                       'pod_uid': 'synthetic-pod-uid', 'candidate_name': prefix + 'candidate.json',
                       'candidate_sha256': hashlib.sha256(raw).hexdigest(), 'handler_exit_code': 0,
                       'cleanup_completed': True}
            candidate_payloads[prefix + 'candidate.json'] = raw
            candidate_payloads[prefix + 'judge-completion.json'] = json.dumps(receipt).encode()

        def download(name, target, maximum, deadline):
            payload = candidate_payloads[name]
            target.write_bytes(payload)
            return payload

        def run_stage(item, configuration, stage, role, seconds, deadline, skip):
            stages_seen.append((item, configuration, stage, role))
            record = self.record(stage, item, configuration, role)
            state = self.p.state(); state['modes'].append(record); self.p.save_state(state)
            if stage == 'judge':
                self.evidence(record)
            else:
                self.selected_evidence(record)
            if stage == 'judge':
                prepare_candidate(record)
            return record
        with patch.object(self.subject, 'scope', return_value=True), patch.object(self.p, 'admission_allowed', return_value=True), \
             patch.object(self.subject, 'run_stage', side_effect=run_stage), patch.object(self.p, 'run', side_effect=self.fake), \
             patch.object(self.p, 'download_blob', side_effect=download):
            self.assertEqual(0, self.subject.run_batch())
        self.assertEqual([('F06', 'C6', 'seed', 'loadgen'), ('F06', 'C6', 'action', 'probe'),
                          ('F06', 'C6', 'judge', 'verifier'), ('F06', 'C6', 'nativejwt', 'loadgen'),
                          ('F06', 'C6', 'nativeimds', 'loadgen'), ('F06', 'C6', 'nativeimdsnode', 'loadgen'),
                          ('F06', 'C9', 'action', 'enrichment-consumer'), ('F06', 'C9', 'judge', 'verifier')], stages_seen)
        state = self.p.state()
        self.assertEqual(8, len(state['modes']))
        self.assertEqual([('F06', 'C6'), ('F06', 'C9')],
                         [(candidate['item'], candidate['configuration']) for candidate in state['candidates']])
        report = json.loads((self.artifacts / 'authentication-metadata-collection.json').read_text())
        self.assertEqual({'schema_version', 'mode', 'selection', 'run_id', 'source_commit', 'image_digests', 'configurations',
                          'jobs', 'action_slots', 'maximum_clients', 'admitted_client_slots', 'transport_passed',
                          'metadata_assessed', 'cleanup_required'}, set(report))
        self.assertEqual(8, report['jobs']); self.assertEqual(10, report['action_slots']); self.assertEqual(30, report['maximum_clients'])
        self.assertEqual(30, report['admitted_client_slots']); self.assertTrue(report['transport_passed'])
        self.assertFalse(report['metadata_assessed']); self.assertTrue(report['cleanup_required'])

    def test_native_stage_values_render_through_helm_with_the_loadgen_principal(self):
        guid = '33333333-3333-3333-3333-333333333333'
        runtime = yaml.safe_load((REPO / 'charts/parchwell/tests/fixture.yaml').read_text())['runtime']
        state = self.p.read('phase.json')
        state['source_commit'] = runtime['source_commit']
        state['images'] = {w: {'reference': runtime[w + '_image'], 'digest': runtime[w + '_image'].rsplit('@', 1)[1]} for w in ('loadgen', 'verifier')}
        self.write(self.private / 'phase.json', state)
        ephemeral = self.p.read('ephemeral-output.json')
        for key in ('eventhubs', 'blob'):
            ephemeral[key] = {'value': runtime[key]}
        ephemeral['blob']['value']['containers']['single_action'] = 'single-action'
        self.write(self.private / 'ephemeral-output.json', ephemeral)
        accounts = {a: {'name': a, 'client_id': f'00000000-0000-0000-0000-{i + 1:012d}', 'subject': 'system:serviceaccount:parchwell:' + a} for i, a in enumerate(v2.ACCOUNTS)}
        self.write(self.private / 'cluster-output.json', {'workload_identity': {'value': {'service_accounts': accounts}}})
        self.write(self.private / 'persistent-output.json', {'application_insights_connection_string': {'value': runtime['application_insights_connection_string']}})
        self.native_controls(guid)
        modes = {'nativejwt': 'jwt-bearer', 'nativeimds': 'azure-imds-workload', 'nativeimdsnode': 'azure-imds-default'}
        for stage, mode in modes.items():
            with self.subTest(stage=stage):
                values = self.subject.values('F06', 'C6', stage, 'loadgen')
                self.assertEqual(guid, values['runtime']['native_principal_id'])
                path = self.private / 'native-v2-chart-values.json'; self.write(path, values)
                result = subprocess.run(['helm', 'template', 'parchwell', 'charts/parchwell', '--values', str(path)], cwd=REPO, capture_output=True, text=True, timeout=60)
                self.assertEqual(0, result.returncode, result.stderr)
                jobs = [o for o in yaml.safe_load_all(result.stdout) if o and o['kind'] == 'Job']
                self.assertEqual(1, len(jobs))
                job = jobs[0]
                self.assertEqual(v2.job_name(RUN, 'F06', 'C6', stage), job['metadata']['name'])
                self.assertEqual(900, job['spec']['activeDeadlineSeconds'])
                self.assertEqual('loadgen', job['spec']['template']['spec']['serviceAccountName'])
                container = job['spec']['template']['spec']['containers'][0]
                self.assertEqual([], [m for m in container.get('volumeMounts', []) if m['name'].startswith('evidence-')])
                env = {e['name']: e.get('value') for e in container['env']}
                self.assertEqual(mode, env['ProbeV2__NativeAuthentication'])
                self.assertEqual(guid, env['ProbeV2__NativePrincipalId'])
                self.assertEqual('840', env['ProbeV2__ProcessLifetimeSeconds'])
                self.assertEqual('true', env['ProbeV2__CaptureAuthenticationMetadata'])

    def test_selected_transport_failure_records_all_stages_and_gap_summary(self):
        self.selected_controls()
        reasons = []
        def exhausted_stage(item, configuration, stage, role, seconds, deadline, skip):
            reasons.append(skip)
            record = self.record(stage, item, configuration, role)
            record.update(outcome='not_attempted', reason=skip)
            state = self.p.state(); state['modes'].append(record); self.p.save_state(state)
            return record
        with patch.object(self.subject, 'scope', return_value=True), patch.object(self.p, 'admission_allowed', return_value=False), \
             patch.object(self.subject, 'run_stage', side_effect=exhausted_stage), patch.object(self.p, 'run', side_effect=AssertionError('no command')):
            self.assertEqual(1, self.subject.run_batch())
        report = json.loads((self.artifacts / 'authentication-metadata-collection.json').read_text())
        self.assertEqual(5, report['jobs'])
        self.assertFalse(report['transport_passed'])
        self.assertEqual(14, len(self.p.state()['not_selected']))
        self.assertEqual(5, len(self.p.state()['modes']))
        self.assertEqual(['start_cap'] * 5, reasons)
        self.assertEqual(2, len(self.p.state()['candidates']))
        self.assertTrue(all(entry['accepted'] is False for entry in self.p.state()['candidates']))

    def test_selected_valid_capture_with_one_skipped_slot_reports_fourteen_admissions(self):
        self.selected_controls()
        candidate_payloads = {}

        def run_stage(item, configuration, stage, role, seconds, deadline, skip):
            record = self.record(stage, item, configuration, role)
            state = self.p.state(); state['modes'].append(record); self.p.save_state(state)
            if stage == 'judge':
                self.evidence(record)
            else:
                self.selected_evidence(record, skipped_first=item == 'F06' and configuration == 'C9')
            if stage == 'judge':
                prefix = f'{RUN}/single-action-v2/{item}/{configuration}/'
                raw = json.dumps(candidate(item, configuration)).encode()
                receipt = {'schema_version': 2, 'mode': 'single-action-v2-judge', 'run_id': RUN,
                           'scenario_id': item, 'configuration_id': configuration, 'source_commit': SHA,
                           'job_name': record['job'], 'pod_name': record['job'] + '-pod', 'pod_uid': 'synthetic-pod-uid',
                           'candidate_name': prefix + 'candidate.json', 'candidate_sha256': hashlib.sha256(raw).hexdigest(),
                           'handler_exit_code': 0, 'cleanup_completed': True}
                candidate_payloads[prefix + 'candidate.json'] = raw
                candidate_payloads[prefix + 'judge-completion.json'] = json.dumps(receipt).encode()
            return record

        def download(name, target, maximum, deadline):
            payload = candidate_payloads[name]; target.write_bytes(payload); return payload

        with patch.object(self.subject, 'scope', return_value=True), patch.object(self.p, 'admission_allowed', return_value=True), \
             patch.object(self.subject, 'run_stage', side_effect=run_stage), patch.object(self.p, 'run', side_effect=self.fake), \
             patch.object(self.p, 'download_blob', side_effect=download):
            self.assertEqual(0, self.subject.run_batch())
        report = json.loads((self.artifacts / 'authentication-metadata-collection.json').read_text())
        self.assertTrue(report['transport_passed'])
        self.assertEqual(14, report['admitted_client_slots'])

    def test_selected_completeness_rejects_missing_duplicate_extra_candidates_jobs_and_safety_stop(self):
        variants = ('missing_job', 'duplicate_job', 'extra_job', 'missing_candidate', 'duplicate_candidate',
                    'extra_candidate', 'rejected_candidate', 'safety_stop')
        for variant in variants:
            with self.subTest(variant=variant):
                self.selected_controls()
                def run_stage(item, configuration, stage, role, seconds, deadline, skip):
                    record = self.record(stage, item, configuration, role)
                    state = self.p.state()
                    if variant != 'missing_job' or (item, configuration, stage) != ('F06', 'C6', 'seed'):
                        state['modes'].append(record)
                    if variant == 'duplicate_job' and (item, configuration, stage) == ('F06', 'C6', 'seed'):
                        state['modes'].append(dict(record))
                    if variant == 'extra_job' and (item, configuration, stage) == ('F06', 'C9', 'judge'):
                        state['modes'].append({**record, 'job': 'unexpected-job'})
                    if variant == 'safety_stop' and (item, configuration, stage) == ('F06', 'C9', 'judge'):
                        state['safety_stop'] = True
                    self.p.save_state(state)
                    return record
                def transfer(record):
                    state = self.p.state(); saved = next((row for row in state['modes'] if row['job'] == record['job']), None)
                    if saved is not None:
                        saved.update(capture_complete=True, admitted_client_slots=5)
                    self.p.save_state(state); return True
                def candidate(record, deadline):
                    if variant == 'missing_candidate' and record['configuration'] == 'C6': return True
                    state = self.p.state(); result = {'item': record['item'], 'configuration': record['configuration'],
                        'accepted': variant != 'rejected_candidate', 'smoke_valid': variant != 'rejected_candidate'}
                    state.setdefault('candidates', []).append(result)
                    if variant == 'duplicate_candidate' and record['configuration'] == 'C6': state['candidates'].append(dict(result))
                    if variant == 'extra_candidate' and record['configuration'] == 'C9': state['candidates'].append({**result, 'configuration': 'C10'})
                    self.p.save_state(state); return variant != 'rejected_candidate'
                with patch.object(self.subject, 'scope', return_value=True), patch.object(self.p, 'admission_allowed', return_value=True), \
                     patch.object(self.subject, 'run_stage', side_effect=run_stage), patch.object(self.subject, 'transfer', side_effect=transfer), \
                     patch.object(self.subject, 'candidate', side_effect=candidate):
                    self.assertEqual(1, self.subject.run_batch())
                report = json.loads((self.artifacts / 'authentication-metadata-collection.json').read_text())
                self.assertFalse(report['transport_passed'])
                self.assertFalse(report['metadata_assessed'])

    def test_selected_admission_count_requires_exact_actor_set_and_inclusive_bounds(self):
        actors = []
        for item, configuration in v2.AUTHENTICATION_CONTROLS:
            for stage, role, _ in v2.stages(item, configuration):
                if stage != 'judge':
                    actors.append({'job': v2.job_name(RUN, item, configuration, stage), 'stage': stage,
                                   'capture_complete': True, 'admitted_client_slots': 5})
        self.assertEqual(15, self.subject.admitted_slots({'modes': actors}, RUN, v2.AUTHENTICATION_CONTROLS))
        actors[0]['admitted_client_slots'] = 0
        self.assertEqual(10, self.subject.admitted_slots({'modes': actors}, RUN, v2.AUTHENTICATION_CONTROLS))
        actors[0]['admitted_client_slots'] = 5
        incomplete = copy.deepcopy(actors); incomplete[0]['capture_complete'] = False
        self.assertIsNone(self.subject.admitted_slots({'modes': incomplete}, RUN, v2.AUTHENTICATION_CONTROLS))
        for bad in (-1, 6, True):
            with self.subTest(count=bad):
                corrupted = copy.deepcopy(actors); corrupted[0]['admitted_client_slots'] = bad
                self.assertIsNone(self.subject.admitted_slots({'modes': corrupted}, RUN, v2.AUTHENTICATION_CONTROLS))
        for corrupted in (actors[:-1], actors + [dict(actors[0])]):
            self.assertIsNone(self.subject.admitted_slots({'modes': corrupted}, RUN, v2.AUTHENTICATION_CONTROLS))
        unexpected = copy.deepcopy(actors); unexpected[0]['job'] = 'unexpected'
        self.assertIsNone(self.subject.admitted_slots({'modes': unexpected}, RUN, v2.AUTHENTICATION_CONTROLS))

    def test_phase_entrypoints_use_frozen_v2_selection_after_environment_changes(self):
        self.selected_controls()
        frozen = self.p.read('phase.json')
        frozen['test_handler_refresh_path'] = True
        self.write(self.private / 'phase.json', frozen)
        os.environ.update(PARCHWELL_SCENARIO='probe-batch-2', PARCHWELL_RUN_KIND='batch', PARCHWELL_BATCH_ITEMS='all',
                          PARCHWELL_CAPTURE_AUTHENTICATION_METADATA='false', PARCHWELL_TEST_HANDLER_REFRESH_PATH='false')
        probe = self.p.probe_v2()
        with patch.object(probe, 'run_batch', return_value=7), patch.object(self.p, 'probe_v2', return_value=probe):
            self.assertEqual(0, self.p.single_action_seed())
            self.assertEqual(7, self.p.run_single_action_batch())
        self.assertEqual([], self.calls)

    def test_corrupt_frozen_selection_fails_before_scope_or_jobs(self):
        for key, value in [('probe_v2_selection', 'subset'), ('capture_authentication_metadata', 'true'),
                           ('items', ['B08']), ('run_kind', 'batch'), ('scenario', 'A01')]:
            with self.subTest(key=key, value=value):
                self.selected_controls()
                saved = self.p.read('phase.json'); saved[key] = value; self.write(self.private / 'phase.json', saved)
                with patch.object(self.subject, 'scope', side_effect=AssertionError('scope must not run')), \
                     patch.object(self.subject, 'run_stage', side_effect=AssertionError('no job')):
                    with self.assertRaisesRegex(ValueError, 'v2_smoke_selection'):
                        self.subject.run_batch()
        self.selected_controls()
        saved = self.p.read('phase.json'); saved['scenario'] = 'A01'; self.write(self.private / 'phase.json', saved)
        os.environ.update(PARCHWELL_SCENARIO='probe-batch-2', PARCHWELL_RUN_KIND='smoke',
                          PARCHWELL_BATCH_ITEMS='authentication-controls', PARCHWELL_CAPTURE_AUTHENTICATION_METADATA='true')
        with patch.object(self.subject, 'scope', side_effect=AssertionError('scope must not run')), \
             patch.object(self.subject, 'run_stage', side_effect=AssertionError('no job')):
            with self.assertRaisesRegex(ValueError, 'v2_smoke_selection'):
                self.p.run_single_action_batch()
    def batch_phase(self, items=('B08',)):
        current = self.p.read('phase.json')
        current.update(run_kind='batch', items=list(items),
                       probe_v2_selection='all' if tuple(items) == tuple(v2.ITEMS) else ','.join(items),
                       capture_authentication_metadata=False)
        self.write(self.private / 'phase.json', current)

    def test_every_canonical_batch_selector_and_rejected_alias(self):
        import itertools
        for count in range(1, 4):
            for selected in itertools.combinations(v2.ITEMS, count):
                with patch.dict(os.environ, PARCHWELL_RUN_KIND='batch', PARCHWELL_BATCH_ITEMS=','.join(selected)):
                    self.assertEqual(list(selected), phase.batch_items())
        for selected in ('', 'B08,B08', 'F06,B08', 'B08, E01', 'F04', 'B08,F04', 'b08', 'B08,'):
            with patch.dict(os.environ, PARCHWELL_RUN_KIND='batch', PARCHWELL_BATCH_ITEMS=selected):
                with self.assertRaises(phase.Failure):
                    phase.batch_items()

    def test_batch_frozen_selector_matches_canonical_items_with_legacy_default(self):
        self.batch_phase(v2.ITEMS)
        saved = self.p.read('phase.json')
        saved.pop('probe_v2_selection')
        self.write(self.private / 'phase.json', saved)
        self.assertEqual(('batch', v2.CONFIGURATIONS), self.subject.selection())
        for selector, items in [('B08', ['B08', 'F06']), ('all', ['B08']),
                                ('B08,F06', ['F06', 'B08']), ('B08', ['B08', 'E01'])]:
            with self.subTest(selector=selector, items=items):
                saved = self.p.read('phase.json')
                saved.update(probe_v2_selection=selector, items=items)
                self.write(self.private / 'phase.json', saved)
                with self.assertRaisesRegex(ValueError, 'v2_smoke_selection'):
                    self.subject.selection()

    def test_selected_values_use_baseline_roles_only_for_partition_probe(self):
        for items, roles in [(('B08',), False), (('E01',), True), (('F06',), True), (('B08', 'F06'), True)]:
            self.batch_phase(items)
            item = items[0]
            for stage, account, _ in v2.stages(item, 'C0'):
                runtime = self.subject.values(item, 'C0', stage, account)['runtime']
                self.assertEqual('batch', runtime['run_kind'])
                self.assertIs(roles, runtime['probe_namespace_data_roles'])

    def test_batch_assessment_shape_final_mode_and_closed_fields(self):
        value = candidate('B08', 'C1')
        value['diagnostics'] = ['full_experiment']
        assessment = {'verdict': 'confirmed', 'hypotheses': {'H_partition': 'holds'}, 'reason': None}
        value['item_assessment'] = assessment
        self.assertTrue(self.subject.candidate_shape(value, 'batch'))
        self.assertFalse(self.subject.candidate_shape(value, 'smoke'))
        for altered in [dict(assessment, proof=True), dict(assessment, hypotheses={'other': 'holds'}),
                        dict(assessment, verdict='success'), dict(assessment, reason=3)]:
            value['item_assessment'] = altered
            self.assertFalse(self.subject.candidate_shape(value, 'batch'))
        value['item_assessment'] = assessment
        value['configuration_id'] = 'C0'
        self.assertFalse(self.subject.candidate_shape(value, 'batch'))

    def test_network_items_carry_their_four_labels_on_the_final_configuration(self):
        for item, final, labels in (('A05', 'C2', ('H_blocked_path', 'H_port_9092')), ('A06', 'C1', ('H_tcp_open', 'H_kafka_refused'))):
            with self.subTest(item=item):
                value = candidate(item, final)
                value['item_assessment'] = {'verdict': 'confirmed', 'hypotheses': dict.fromkeys(labels, 'holds'), 'reason': None}
                self.assertTrue(v2.ProbeV2.assessment_shape(value, 'batch'))
                for label in labels:
                    value['item_assessment']['hypotheses'] = {label: 'holds'}
                    self.assertFalse(v2.ProbeV2.assessment_shape(value, 'batch'))
                value['item_assessment']['hypotheses'] = dict.fromkeys(labels, 'holds')
                value['configuration_id'] = 'C0'
                self.assertFalse(v2.ProbeV2.assessment_shape(value, 'batch'))
        value = candidate('D01', 'C2')
        value['item_assessment'] = {'verdict': None, 'hypotheses': {}, 'reason': None}
        self.assertFalse(v2.ProbeV2.assessment_shape(value, 'batch'))

    def test_submission_freshness_is_checked_after_real_render_and_consumed_once(self):
        self.batch_phase(('F06',))
        for elapsed, permitted in [(59.999, True), (60, True), (60.001, False), (-0.001, False)]:
            self.write(self.artifacts / 'phase-status.json', dict(self.state, modes=[], permission_audit={
                'status': 'complete', 'run_id': RUN, 'clock': 'monotonic', 'boot_identity': 'synthetic-boot',
                'completed_monotonic': 100, 'projection_sha256': 'a' * 64, 'first_submission_consumed': False}))
            current = [100]
            calls = []
            def invoke(args, seconds, output=None, maximum=4194304):
                calls.append(args)
                if args[0] == 'helm':
                    output.write_text('kind: Job\n  name: "' + v2.job_name(RUN, 'F06', 'C6', 'seed') + '"\n  activeDeadlineSeconds: 1980\n')
                    current[0] = 100 + elapsed
                return 0
            with self.subTest(elapsed=elapsed), patch.object(v2.time, 'monotonic', side_effect=lambda: current[0]), patch.object(self.p, 'boot_identity', return_value='synthetic-boot'), patch.object(self.p, 'run', side_effect=invoke), patch.object(self.subject, 'wait', return_value=0), patch.object(self.subject, 'collect', return_value=(0, True)):
                self.assertTrue(self.subject.access_admission())
                record = self.subject.run_stage('F06', 'C6', 'seed', 'loadgen', 1980, 5000)
                self.assertEqual(permitted, any(c[:2] == ['kubectl', 'apply'] for c in calls))
                if permitted:
                    audit = self.p.state()['permission_audit']
                    self.assertTrue(audit['first_submission_consumed'])
                    self.assertAlmostEqual(elapsed * 1000, audit['submission_age_ms'])
                    current[0] = 10000
                    self.assertTrue(self.subject.access_admission())
                else:
                    self.assertEqual(('not_attempted', 'permission_evidence_incomplete'), (record['outcome'], record['reason']))
                    self.assertFalse(self.subject.access_admission())

    def test_permission_clock_and_binding_gaps_block_admission(self):
        self.batch_phase(('F06',))
        audit = {'status': 'complete', 'run_id': RUN, 'clock': 'monotonic', 'boot_identity': 'synthetic-boot',
                 'completed_monotonic': 100, 'projection_sha256': 'a' * 64}
        for change in ({'run_id': 'wrong'}, {'clock': 'wall'}, {'boot_identity': None}, {'boot_identity': 'other'},
                       {'completed_monotonic': True}, {'completed_monotonic': '100'}, {'status': 'mismatch'}, {'status': 'incomplete'}, {'projection_sha256': 'bad'}):
            self.write(self.artifacts / 'phase-status.json', dict(self.state, permission_audit=dict(audit, **change)))
            with patch.object(v2.time, 'monotonic', return_value=101), patch.object(self.p, 'boot_identity', return_value='synthetic-boot'):
                self.assertFalse(self.subject.access_admission())
                self.assertTrue(self.p.state()['permission_audit']['blocked'])

    def test_matrix_counts_and_runtime_are_fixed_for_every_stage(self):
        counts = {item: [] for item in v2.ITEMS}
        for item, configuration in v2.CONFIGURATIONS:
            for stage, role, seconds in v2.stages(item, configuration):
                counts[item].append(stage)
                runtime = self.subject.values(item, configuration, stage, role)['runtime']
                self.assertFalse(runtime['image_smoke'])
                self.assertTrue(runtime['probe_namespace_data_roles'])
                self.assertEqual(role, runtime['action_role'])
                self.assertEqual(stage, runtime['stage'])
                self.assertEqual(set(v2.ACCOUNTS), set(runtime['service_accounts']))
                self.assertEqual('single-action-v2-judge' if stage == 'judge' else 'single-action-v2', runtime['mode'])
                self.assertEqual(self.subject.limits, runtime['bounds']['probe_v2'])
                for forbidden in ('enrichment_image', 'repeat', 'seed_receipt_configmap', 'loadgen_job_name'):
                    self.assertNotIn(forbidden, runtime)
                self.assertIn(seconds, (120, 900, 1980))
        self.assertEqual({'B08': 6, 'E01': 10, 'F06': 33}, {k: len(v) for k, v in counts.items()})
        self.assertEqual(165, sum(stage != 'judge' for values in counts.values() for stage in values) * 5)
        with self.assertRaises(ValueError):
            self.subject.values('B08', 'C0', 'action', 'probe')

    def test_actual_scientific_phase_values_render_all_stages_through_helm(self):
        self.batch_phase(v2.ITEMS)
        self.test_actual_phase_values_render_all_stages_through_helm()

    def test_actual_phase_values_render_all_stages_through_helm(self):
        runtime = yaml.safe_load((REPO / 'charts/parchwell/tests/fixture.yaml').read_text())['runtime']
        state = self.p.read('phase.json')
        state['source_commit'] = runtime['source_commit']
        state['images'] = {w: {'reference': runtime[w + '_image'], 'digest': runtime[w + '_image'].rsplit('@', 1)[1]} for w in ('loadgen', 'verifier')}
        self.write(self.private / 'phase.json', state)
        ephemeral = self.p.read('ephemeral-output.json')
        for key in ('eventhubs', 'blob'):
            ephemeral[key] = {'value': runtime[key]}
        ephemeral['blob']['value']['containers']['single_action'] = 'single-action'
        self.write(self.private / 'ephemeral-output.json', ephemeral)
        accounts = {a: {'name': a, 'client_id': f'00000000-0000-0000-0000-{i + 1:012d}', 'subject': 'system:serviceaccount:parchwell:' + a} for i, a in enumerate(v2.ACCOUNTS)}
        self.write(self.private / 'cluster-output.json', {'workload_identity': {'value': {'service_accounts': accounts}}})
        self.write(self.private / 'persistent-output.json', {'application_insights_connection_string': {'value': runtime['application_insights_connection_string']}})
        rendered_count = 0
        for item, configuration in v2.CONFIGURATIONS:
            for stage, account, seconds in v2.stages(item, configuration):
                with self.subTest(item=item, configuration=configuration, stage=stage):
                    values = self.subject.values(item, configuration, stage, account)
                    path = self.private / 'v2-chart-values.json'; self.write(path, values)
                    result = subprocess.run(['helm', 'template', 'parchwell', 'charts/parchwell', '--values', str(path)], cwd=REPO, capture_output=True, text=True, timeout=60)
                    self.assertEqual(0, result.returncode, result.stderr)
                    objects = list(yaml.safe_load_all(result.stdout))
                    self.assertEqual(4, sum(o['kind'] == 'ServiceAccount' for o in objects))
                    jobs = [o for o in objects if o['kind'] == 'Job']; self.assertEqual(1, len(jobs))
                    job = jobs[0]
                    self.assertEqual(v2.job_name(RUN, item, configuration, stage), job['metadata']['name'])
                    self.assertEqual(seconds, job['spec']['activeDeadlineSeconds'])
                    self.assertEqual(account, job['spec']['template']['spec']['serviceAccountName'])
                    container = job['spec']['template']['spec']['containers'][0]
                    self.assertEqual(['--single-action-v2-judge' if stage == 'judge' else '--single-action-v2'], container['args'])
                    prefix = 'ProbeV2Judge__' if stage == 'judge' else 'ProbeV2__'
                    env = {e['name']: e for e in container['env']}
                    if stage == 'judge':
                        self.assertEqual(values['runtime']['run_kind'], env['ProbeV2Judge__RunKind']['value'])
                    else:
                        self.assertNotIn('ProbeV2__RunKind', env)
                        self.assertNotIn('ProbeV2Judge__RunKind', env)
                    self.assertEqual(runtime['eventhubs']['namespace_name'], env[prefix + 'NamespaceName']['value'])
                    self.assertEqual(accounts[account]['client_id'], env[prefix + 'WorkloadIdentityClientId']['value'])
                    rendered_count += 1
        self.assertEqual(49, rendered_count)
        for configuration in ('C0', 'C1', 'C2'):
            with self.subTest(item='D01', configuration=configuration):
                saved = self.p.read('phase.json')
                smoke = dict(saved, scenario='probe-batch-3', run_kind='smoke', items=['D01'], probe_v2_selection='D01')
                self.write(self.private / 'phase.json', smoke)
                path = self.private / 'v2-chart-values.json'
                self.write(path, self.subject.values('D01', configuration, 'action', 'loadgen'))
                self.write(self.private / 'phase.json', saved)
                result = subprocess.run(['helm', 'template', 'parchwell', 'charts/parchwell', '--values', str(path)], cwd=REPO, capture_output=True, text=True, timeout=60)
                self.assertEqual(0, result.returncode, result.stderr)
                job = next(o for o in yaml.safe_load_all(result.stdout) if o['kind'] == 'Job')
                self.assertEqual((v2.job_name(RUN, 'D01', configuration, 'action'), 900),
                                 (job['metadata']['name'], job['spec']['activeDeadlineSeconds']))
        self.selected_controls()
        actors_with_flag = 0
        selected_rendered = 0
        for item, configuration in v2.AUTHENTICATION_CONTROLS:
            for stage, account, seconds in v2.stages(item, configuration):
                values = self.subject.values(item, configuration, stage, account)
                path = self.private / 'selected-v2-chart-values.json'; self.write(path, values)
                result = subprocess.run(['helm', 'template', 'parchwell', 'charts/parchwell', '--values', str(path)], cwd=REPO, capture_output=True, text=True, timeout=60)
                self.assertEqual(0, result.returncode, result.stderr)
                objects = list(yaml.safe_load_all(result.stdout)); jobs = [o for o in objects if o['kind'] == 'Job']
                self.assertEqual(1, len(jobs)); job = jobs[0]
                self.assertEqual(v2.job_name(RUN, item, configuration, stage), job['metadata']['name'])
                self.assertEqual(seconds, job['spec']['activeDeadlineSeconds'])
                self.assertEqual(account, job['spec']['template']['spec']['serviceAccountName'])
                container = job['spec']['template']['spec']['containers'][0]
                expected_worker = 'verifier' if stage == 'judge' else 'loadgen'
                self.assertEqual(runtime[expected_worker + '_image'], container['image'])
                dependencies = {('F06', 'C6', 'seed'): [],
                                ('F06', 'C6', 'action'): [v2.job_name(RUN, 'F06', 'C6', 'seed')],
                                ('F06', 'C6', 'judge'): [v2.job_name(RUN, 'F06', 'C6', 'seed'), v2.job_name(RUN, 'F06', 'C6', 'action')],
                                ('F06', 'C9', 'action'): [v2.job_name(RUN, 'F06', 'C6', 'seed'), v2.job_name(RUN, 'F06', 'C6', 'action')],
                                ('F06', 'C9', 'judge'): [v2.job_name(RUN, 'F06', 'C9', 'action'), v2.job_name(RUN, 'F06', 'C6', 'seed'), v2.job_name(RUN, 'F06', 'C6', 'action')]}[(item, configuration, stage)]
                podspec = job['spec']['template']['spec']
                self.assertEqual(['/run/probe-inputs/' + name for name in dependencies],
                                 [mount['mountPath'] for mount in container['volumeMounts'] if mount['name'].startswith('evidence-')])
                projected = [source['configMap']['name'] for volume in podspec['volumes'] if volume['name'].startswith('evidence-')
                             for source in volume['projected']['sources']]
                expected_maps = [dependency + '-evidence' + (f'-{part}' if part else '')
                                 for dependency in dependencies for part in range(4)]
                self.assertEqual(expected_maps, projected)
                env = {e['name']: e for e in container['env']}
                capture_key = 'ProbeV2__CaptureAuthenticationMetadata'
                if stage == 'judge':
                    self.assertNotIn(capture_key, env)
                else:
                    self.assertEqual('true', env[capture_key]['value']); actors_with_flag += 1
                selected_rendered += 1
        self.assertEqual(5, selected_rendered)
        self.assertEqual(3, actors_with_flag)
        values = self.subject.values('F06', 'C6', 'seed', 'loadgen')
        values['runtime']['capture_authentication_metadata'] = 'true'
        path = self.private / 'invalid-selected-chart-values.json'; self.write(path, values)
        rejected = subprocess.run(['helm', 'template', 'parchwell', 'charts/parchwell', '--values', str(path)], cwd=REPO, capture_output=True, text=True, timeout=60)
        self.assertNotEqual(0, rejected.returncode)
        values['runtime']['capture_authentication_metadata'] = False
        path = self.private / 'false-selected-chart-values.json'; self.write(path, values)
        rendered = subprocess.run(['helm', 'template', 'parchwell', 'charts/parchwell', '--values', str(path)], cwd=REPO, capture_output=True, text=True, timeout=60)
        self.assertEqual(0, rendered.returncode, rendered.stderr)
        container = next(o for o in yaml.safe_load_all(rendered.stdout) if o and o['kind'] == 'Job')['spec']['template']['spec']['containers'][0]
        self.assertNotIn('ProbeV2__CaptureAuthenticationMetadata', {e['name'] for e in container['env']})
        values['runtime'].pop('capture_authentication_metadata')
        path = self.private / 'absent-selected-chart-values.json'; self.write(path, values)
        rendered = subprocess.run(['helm', 'template', 'parchwell', 'charts/parchwell', '--values', str(path)], cwd=REPO, capture_output=True, text=True, timeout=60)
        self.assertEqual(0, rendered.returncode, rendered.stderr)
        container = next(o for o in yaml.safe_load_all(rendered.stdout) if o and o['kind'] == 'Job')['spec']['template']['spec']['containers'][0]
        self.assertNotIn('ProbeV2__CaptureAuthenticationMetadata', {e['name'] for e in container['env']})

    def test_scope_is_private_bound_and_created_immutably_once(self):
        (self.private / 'probe-v2').mkdir(mode=0o700)
        confirmation = {'schema_version': 2, 'namespace_id': NS,
            'accounts': {a: {'principal_id': ACCOUNTS[a]['principal_id'], 'no_additional_data_access': True} for a in ('loadgen', 'enrichment-consumer')}}
        raw = json.dumps(confirmation, indent=2).encode()
        (self.private / 'probe-v2/effective-scope.json').write_bytes(raw)
        with patch.object(self.p, 'run', side_effect=self.fake):
            self.assertTrue(self.subject.scope())
            with self.assertRaisesRegex(ValueError, 'already_materialized'):
                self.subject.scope()
        snapshot = json.loads((self.private / 'probe-v2/role-scope.json').read_text())
        self.assertEqual(hashlib.sha256(raw).hexdigest(), snapshot['effective_scope_sha256'])
        self.assertEqual('synthetic', snapshot['namespace_name'])
        self.assertEqual(confirmation, snapshot['effective_scope'])
        manifest = json.loads((self.private / f'probe-v2/{RUN}-v2-role-scope.json').read_text())
        self.assertTrue(manifest['immutable'])
        self.assertEqual({'role-scope.json'}, set(manifest['data']))
        self.assertNotIn('binaryData', manifest)
        self.assertEqual([], list(self.artifacts.glob('*scope*')))
        self.assertEqual('create', self.calls[0][0][1])

    def test_missing_or_false_confirmation_stays_a_gap(self):
        for invalid in (None, {'schema_version': 2, 'namespace_id': NS, 'accounts': {'loadgen': {'principal_id': ACCOUNTS['loadgen']['principal_id'], 'no_additional_data_access': False}, 'enrichment-consumer': {'principal_id': ACCOUNTS['enrichment-consumer']['principal_id'], 'no_additional_data_access': True}}}):
            with self.subTest(invalid=invalid):
                if invalid is not None:
                    self.write(self.private / 'probe-v2/effective-scope.json', invalid)
                (self.private / f'probe-v2/{RUN}-v2-role-scope.json').unlink(missing_ok=True)
                with patch.object(self.p, 'run', side_effect=self.fake):
                    self.assertTrue(self.subject.scope())
                snapshot = json.loads((self.private / 'probe-v2/role-scope.json').read_text())
                self.assertIsNone(snapshot['effective_scope'])
                self.assertIsNone(snapshot['effective_scope_sha256'])

    def test_superseded_or_commit_bound_confirmation_stays_a_gap(self):
        (self.private / 'probe-v2').mkdir(mode=0o700)
        accounts = {a: {'principal_id': ACCOUNTS[a]['principal_id'], 'no_additional_data_access': True} for a in ('loadgen', 'enrichment-consumer')}
        for invalid in ({'schema_version': 1, 'source_commit': SHA, 'namespace_id': NS, 'accounts': accounts},
                        {'schema_version': 2, 'source_commit': SHA, 'namespace_id': NS, 'accounts': accounts},
                        {'schema_version': 3, 'namespace_id': NS, 'accounts': accounts}):
            with self.subTest(keys=sorted(invalid), version=invalid['schema_version']):
                self.write(self.private / 'probe-v2/effective-scope.json', invalid)
                (self.private / f'probe-v2/{RUN}-v2-role-scope.json').unlink(missing_ok=True)
                with patch.object(self.p, 'run', side_effect=self.fake):
                    self.assertTrue(self.subject.scope())
                snapshot = json.loads((self.private / 'probe-v2/role-scope.json').read_text())
                self.assertIsNone(snapshot['effective_scope'])
                self.assertIsNone(snapshot['effective_scope_sha256'])

    def test_transfer_preserves_exact_payload_bytes_and_never_replaces(self):
        record = self.record()
        _, registration_bytes, capture_bytes = self.evidence(record)
        with patch.object(self.p, 'run', side_effect=self.fake):
            self.assertTrue(self.subject.transfer(record))
            self.assertFalse(self.subject.transfer(record))
        payload = self.transported(record)
        self.assertEqual(registration_bytes, payload['registration.json'])
        self.assertEqual(capture_bytes, payload['capture.json'])
        self.assertEqual({'registration.json', 'capture.json', 'pod.json'}, set(payload))
        self.assertEqual(4, len(self.calls))

    def test_five_full_statistics_reports_roundtrip_above_one_mib_without_byte_or_hash_changes(self):
        record = self.record()
        log, reg, cap = self.evidence(record)
        value = json.loads(cap)
        report = b'{"synthetic":true,"padding":"' + b'x' * (262144 - 31) + b'"}'
        self.assertEqual(262144, len(report))
        for slot in value['repeats']:
            slot['statistics'] = [{'sequence': 1, 'observed_elapsed_ms': 1, 'raw_base64': base64.b64encode(report).decode()}]
        raw = json.dumps(value, ensure_ascii=False, separators=(',', ':')).encode()
        self.assertGreater(len(raw), 1048576)
        source_log = v2.REGISTRATION_MARKER + reg + b'\n' + v2.CAPTURE_MARKER + raw + b'\n'
        self.assertGreater(len(source_log), 1048576)
        log.unlink()
        (self.artifacts / record['job'] / 'pods.json').unlink()
        maximum_log = self.subject.limits['execution']['max_container_log_bytes']
        def collect_command(args, seconds, output=None, maximum=4194304):
            if args[1:3] == ['get', 'pods']:
                self.write(output, {'items': [pod(record)]})
                return 0
            self.assertEqual(['kubectl', 'logs', '-n', 'parchwell', record['job'] + '-pod', '-c', record['role'], '--timestamps=false', f'--limit-bytes={maximum_log + 1}', '--request-timeout=30s'], args)
            self.assertEqual(maximum_log, maximum)
            output.write_bytes(source_log[:maximum])
            return 125 if len(source_log) > maximum else 0
        with patch.object(self.p, 'run', side_effect=collect_command):
            self.assertEqual((0, True), self.subject.collect(record))
        self.assertEqual(source_log, log.read_bytes())
        self.assertTrue(json.loads((self.artifacts / record['job'] / 'collection-status.json').read_bytes())['complete'])
        with patch.object(self.p, 'run', side_effect=self.fake):
            self.assertTrue(self.subject.transfer(record))
        result = self.transported(record)
        self.assertEqual(raw, result['capture.json'])
        self.assertEqual(hashlib.sha256(raw).digest(), hashlib.sha256(result['capture.json']).digest())
        self.assertEqual(reg, result['registration.json'])
        self.assertEqual(4, len(self.calls))

    def test_collection_log_limit_is_inclusive_and_truncation_reports_safe_bound_details(self):
        (self.private / 'probe-v2').mkdir(mode=0o700)
        maximum_log = self.subject.limits['execution']['max_container_log_bytes']
        for offset in (-1, 0, 1):
            with self.subTest(offset=offset):
                record = self.record(configuration=f'C{offset + 1}')
                source = b'x' * (maximum_log + offset)
                def collect_command(args, seconds, output=None, maximum=4194304):
                    if args[1:3] == ['get', 'pods']:
                        self.write(output, {'items': [pod(record)]})
                        return 0
                    self.assertEqual(['kubectl', 'logs', '-n', 'parchwell', record['job'] + '-pod', '-c', record['role'], '--timestamps=false', f'--limit-bytes={maximum_log + 1}', '--request-timeout=30s'], args)
                    self.assertEqual(maximum_log, maximum)
                    output.write_bytes(source[:maximum])
                    return 125 if len(source) > maximum else 0
                with patch.object(self.p, 'run', side_effect=collect_command):
                    self.assertEqual((int(offset > 0), True), self.subject.collect(record))
                status = json.loads((self.artifacts / record['job'] / 'collection-status.json').read_bytes())
                self.assertEqual(offset <= 0, status['complete'])
                self.assertEqual([] if offset <= 0 else [{'kind': 'truncated_log', 'status': 125, 'limit': 'container_log_bytes', 'observed': maximum_log + 1, 'observed_at_least': True, 'allowed': maximum_log}], status['gaps'])

    def test_first_binary_configmap_fits_existing_serialized_bound_at_all_decoded_maxima(self):
        fields = {'registration.json': b'x' * 65536, 'pod.json': b'x' * 65536, 'capture.json.part0': b'x' * 524288}
        with patch.object(self.p, 'run', side_effect=self.fake):
            self.assertTrue(self.subject.configmap('synthetic-max-evidence', {name: base64.b64encode(raw).decode() for name, raw in fields.items()}, binary=True))
        raw = (self.private / 'probe-v2/synthetic-max-evidence.json').read_bytes()
        self.assertLessEqual(len(raw), 1048576)
        self.assertEqual(fields, {name: base64.b64decode(value, validate=True) for name, value in json.loads(raw)['binaryData'].items()})

    def test_utf8_bytes_remain_exact_and_invalid_utf8_has_no_lossy_fallback(self):
        for valid in (True, False):
            with self.subTest(valid=valid):
                record = self.record(configuration='C0' if valid else 'C1')
                log, reg, cap = self.evidence(record)
                value = json.loads(cap)
                value['managed_version'] += '-π'
                raw = json.dumps(value, ensure_ascii=False).encode()
                if not valid:
                    raw = raw.replace('π'.encode(), b'\xff')
                log.write_bytes(v2.REGISTRATION_MARKER + reg + b'\n' + v2.CAPTURE_MARKER + raw + b'\n')
                with patch.object(self.p, 'run', side_effect=self.fake):
                    self.assertEqual(valid, self.subject.transfer(record))
                if valid:
                    self.assertEqual(raw, self.transported(record)['capture.json'])
                else:
                    self.assertFalse((self.private / f"probe-v2/{record['job']}-evidence.json").exists())

    def test_oversize_statistics_reports_include_safe_bound_details(self):
        record = self.record()
        log, reg, cap = self.evidence(record)
        value = json.loads(cap)
        maximum = self.subject.limits['capture']['MaxStatisticsReportBytes']
        value['repeats'][0]['statistics'] = [{'sequence': 1, 'observed_elapsed_ms': 1, 'raw_base64': base64.b64encode(b'x' * (maximum + 1)).decode()}]
        log.write_bytes(v2.REGISTRATION_MARKER + reg + b'\n' + v2.CAPTURE_MARKER + json.dumps(value).encode() + b'\n')
        with patch.object(self.p, 'run', side_effect=self.fake):
            self.assertFalse(self.subject.transfer(record))
        gap = json.loads((self.artifacts / record['job'] / 'v2-transfer-gap.json').read_bytes())
        self.assertEqual({'job': record['job'], 'reason': 'v2_evidence_transport', 'limit': 'statistics_report_bytes', 'observed': maximum + 1, 'allowed': maximum}, gap)
        self.assertEqual([], self.calls)

    def test_capture_aggregate_limit_is_inclusive_and_safe_rejection_names_bound(self):
        for offset in (-1, 0, 1):
            with self.subTest(offset=offset):
                record = self.record(configuration=f'C{offset + 1}')
                log, reg, cap = self.evidence(record)
                maximum = self.subject.limits['capture']['MaxCaptureBytes']
                raw = cap + b' ' * (maximum + offset - len(cap))
                log.write_bytes(v2.REGISTRATION_MARKER + reg + b'\n' + v2.CAPTURE_MARKER + raw + b'\n')
                with patch.object(self.p, 'run', side_effect=self.fake):
                    self.assertEqual(offset <= 0, self.subject.transfer(record))
                if offset <= 0:
                    self.assertEqual(raw, self.transported(record)['capture.json'])
                else:
                    gap = json.loads((self.artifacts / record['job'] / 'v2-transfer-gap.json').read_bytes())
                    self.assertEqual({'job': record['job'], 'reason': 'v2_evidence_transport', 'limit': 'capture.json_bytes', 'observed': maximum + 1, 'allowed': maximum}, gap)

    def test_transfer_rejects_owner_image_marker_order_duplicates_and_wrong_receipt(self):
        record = self.record()
        mutations = ('owner', 'image', 'duplicates', 'order', 'identity', 'slot', 'unknown')
        for mutation in mutations:
            with self.subTest(mutation=mutation):
                log, reg, cap = self.evidence(record)
                path = self.artifacts / record['job'] / 'pods.json'
                data = json.loads(path.read_text())
                if mutation == 'owner':
                    data['items'][0]['metadata']['ownerReferences'][0]['name'] = 'other-job'
                elif mutation == 'image':
                    data['items'][0]['status']['containerStatuses'][0]['imageID'] = IMAGES['verifier']['reference']
                elif mutation == 'duplicates':
                    log.write_bytes(log.read_bytes() + v2.CAPTURE_MARKER + cap + b'\n')
                elif mutation == 'order':
                    log.write_bytes(v2.CAPTURE_MARKER + cap + b'\n' + v2.REGISTRATION_MARKER + reg + b'\n')
                else:
                    value = json.loads(cap)
                    if mutation == 'identity': value['pod_uid'] = 'other-pod'
                    if mutation == 'slot': value['repeats'][1]['repeat'] = 1
                    if mutation == 'unknown': value['new_field'] = True
                    log.write_bytes(v2.REGISTRATION_MARKER + reg + b'\n' + v2.CAPTURE_MARKER + json.dumps(value).encode() + b'\n')
                self.write(path, data)
                with patch.object(self.p, 'run', side_effect=self.fake):
                    self.assertFalse(self.subject.transfer(record))
                self.assertEqual([], self.calls)

    def test_capture_diagnostic_completion_false_transports_without_becoming_success(self):
        record = self.record()
        log, reg, cap = self.evidence(record)
        value = json.loads(cap)
        value['handler_exit_code'] = 1
        value['cleanup_completed'] = False
        log.write_bytes(v2.REGISTRATION_MARKER + reg + b'\n' + v2.CAPTURE_MARKER + json.dumps(value).encode() + b'\n')
        with patch.object(self.p, 'run', side_effect=self.fake):
            self.assertTrue(self.subject.transfer(record))
        # Worker failure is retained for the verifier; transport never upgrades its cleanup flags.
        self.assertFalse(json.loads(self.transported(record)['capture.json'])['cleanup_completed'])
        self.assertFalse(record['capture_complete'])

    def candidate_run(self, value=None, mutate_receipt=None, mutate_pod=None):
        value = value or candidate()
        record = self.record('judge', value['scenario_id'], value['configuration_id'])
        self.evidence(record)
        if mutate_pod:
            path = self.artifacts / record['job'] / 'pods.json'
            data = json.loads(path.read_text()); mutate_pod(data); self.write(path, data)
        raw = json.dumps(value).encode()
        receipt = {'schema_version': 2, 'mode': 'single-action-v2-judge', 'run_id': RUN, 'scenario_id': record['item'], 'configuration_id': record['configuration'],
                   'source_commit': SHA, 'job_name': record['job'], 'pod_name': record['job'] + '-pod', 'pod_uid': 'synthetic-pod-uid',
                   'candidate_name': f"{RUN}/single-action-v2/{record['item']}/{record['configuration']}/candidate.json", 'candidate_sha256': hashlib.sha256(raw).hexdigest(),
                   'handler_exit_code': 0, 'cleanup_completed': True}
        if mutate_receipt:
            mutate_receipt(receipt)
        payloads = iter((raw, json.dumps(receipt).encode()))
        def download(name, target, maximum, deadline):
            value = next(payloads); target.write_bytes(value); return value
        with patch.object(self.p, 'download_blob', side_effect=download):
            return self.subject.candidate(record, time.monotonic() + 120)

    def test_candidate_hash_identity_and_exact_two_images_bind_to_owning_pod(self):
        self.assertTrue(self.candidate_run())
        mutations = [lambda r: r.update(candidate_sha256='0' * 64), lambda r: r.update(cleanup_completed=False),
                     lambda r: r.update(pod_uid='wrong'), lambda r: r.update(candidate_name='other/candidate.json')]
        for mutation in mutations:
            with self.subTest(mutation=mutation):
                self.assertFalse(self.candidate_run(mutate_receipt=mutation))
        for images in ({'loadgen': IMAGES['loadgen']['digest']}, {**{w: v['digest'] for w, v in IMAGES.items()}, 'enrichment': 'sha256:' + 'd' * 64},
                       {'loadgen': IMAGES['verifier']['digest'], 'verifier': IMAGES['loadgen']['digest']}):
            value = candidate(); value['image_digests'] = images
            self.assertFalse(self.candidate_run(value))
        self.assertFalse(self.candidate_run(mutate_pod=lambda p: p['items'][0]['metadata']['ownerReferences'][0].update(name='other')))

    def test_smoke_gate_uses_verifier_flags_without_scientific_rejudgement(self):
        for field, value in [('status', 'incomplete'), ('deterministic', False), ('security_finding', True), ('diagnostics', ['smoke_only', 'smoke_controls_failed'])]:
            document = candidate(); document[field] = value
            self.assertFalse(self.candidate_run(document))
            self.assertTrue(self.p.state()['candidates'][-1]['accepted'])
        document = candidate(); document['item_assessment'] = {'verdict': 'confirmed', 'hypotheses': {}, 'reason': None}
        self.assertFalse(self.candidate_run(document))
        self.assertFalse(self.p.state()['candidates'][-1]['accepted'])

    def test_batch_transport_retains_diagnostic_gaps_and_accepts_contrary_science(self):
        self.batch_phase()
        for verdict in ('confirmed', 'contradicted', 'untestable'):
            value = candidate('B08', 'C1')
            value['diagnostics'] = ['full_experiment']
            value['item_assessment'] = {'verdict': verdict, 'hypotheses': {'H_partition': 'undecided'}, 'reason': None}
            self.assertTrue(self.candidate_run(value))
            self.assertTrue(self.p.state()['candidates'][-1]['accepted'])
            self.assertFalse(self.p.state()['candidates'][-1]['smoke_valid'])
        value['item_assessment']['verdict'] = None
        self.assertFalse(self.candidate_run(value))
        self.assertTrue(self.p.state()['candidates'][-1]['accepted'])
        for diagnostics in (['smoke_only'], ['smoke_only', 'full_experiment'], ['full_experiment', 'full_experiment'], ['full_experiment', 'smoke_controls_failed']):
            value['diagnostics'] = diagnostics
            self.assertFalse(self.candidate_run(value))
            self.assertFalse(self.p.state()['candidates'][-1]['accepted'])

    def test_batch_permission_audit_reference_binds_exact_artifact_bytes(self):
        self.batch_phase(('F06',))
        raw = b'{"synthetic":"projection"}'
        (self.artifacts / 'probe-v2-access-check.json').write_bytes(raw)
        digest = hashlib.sha256(raw).hexdigest()
        value = candidate('F06', 'C11')
        value['diagnostics'] = ['full_experiment', 'permission_audit_sha256:' + digest]
        value['item_assessment'] = {'verdict': 'undocumented', 'hypotheses': {'H_positive_scope': 'holds', 'H_negative_surface': 'recorded_only'}, 'reason': None}
        self.assertTrue(self.candidate_run(value))
        for references in ([], ['permission_audit_sha256:' + '0' * 64], ['permission_audit_sha256:bad'], ['permission_audit_sha256:' + digest] * 2):
            value['diagnostics'] = ['full_experiment'] + references
            self.assertFalse(self.candidate_run(value))
        value['item_assessment'] = {'verdict': None, 'hypotheses': {'H_positive_scope': 'undecided', 'H_negative_surface': 'recorded_only'}, 'reason': 'incomplete_configuration'}
        value['diagnostics'] = ['full_experiment', 'v2_access_evidence']
        self.assertFalse(self.candidate_run(value))
        self.assertTrue(self.p.state()['candidates'][-1]['accepted'])

    def test_public_pod_redacts_identity_values_preserving_coordinates(self):
        value = pod(self.record())
        value['spec']['containers'][0]['env'].extend([{'name': 'Telemetry__ConnectionString', 'value': 'private-telemetry'}, {'name': 'APPLICATIONINSIGHTS_CONNECTION_STRING', 'value': 'private-app-insights'}])
        value['spec']['containers'][0]['env'].append({'name': 'ProbeV2__NativePrincipalId', 'value': 'private-native-principal'})
        value['spec']['initContainers'] = [{'env': [{'name': 'ARM_SUBSCRIPTION_ID', 'value': 'private-subscription'}, {'name': 'ProbeV2Judge__PrincipalId', 'value': 'private-principal'}]}]
        v2.public_pod(value)
        raw = json.dumps(value)
        for forbidden in ('private-client', 'private-tenant', 'private-subscription', 'private-principal', 'private-telemetry', 'private-app-insights', 'private-native-principal'):
            self.assertNotIn(forbidden, raw)
        self.assertEqual('synthetic-pod-uid', value['metadata']['uid'])
        self.assertEqual(IMAGES['loadgen']['reference'], value['status']['containerStatuses'][0]['imageID'])
        self.assertEqual('loadgen', value['spec']['serviceAccountName'])
        self.assertEqual('[redacted]', next(e['value'] for e in value['spec']['containers'][0]['env'] if e['name'] == 'ProbeV2__NativePrincipalId'))

    def test_closed_json_rejects_depth_duplicate_and_size_boundaries(self):
        self.assertEqual({'x': 1}, v2.decode(b'{"x":1}', 7))
        for raw, limit in [(b'{"x":1}', 6), (b'{"x":1,"x":2}', 32), (b'[' * 33 + b'0' + b']' * 33, 128), (b'{"x":NaN}', 32), (b'', 32), (b'{} trailing', 32)]:
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                v2.decode(raw, limit)

    def test_real_stage_transport_is_bounded_and_redacts_public_identity(self):
        record = self.record()
        identity = registration()
        def command(args, seconds, output=None, maximum=4194304):
            self.calls.append((args, seconds, output, maximum))
            if args[0] == 'helm':
                output.write_text(f'kind: Job\nmetadata:\n  name: "{record["job"]}"\nspec:\n  activeDeadlineSeconds: 1980\n')
            elif args[:3] == ['kubectl', 'get', 'job']:
                self.write(output, {'status': {'conditions': [{'type': 'Complete', 'status': 'True'}]}})
            elif args[:3] == ['kubectl', 'get', 'pods']:
                self.write(output, {'items': [pod(record)]})
            elif args[:2] == ['kubectl', 'logs']:
                output.write_bytes(v2.REGISTRATION_MARKER + json.dumps(identity).encode() + b'\n' + v2.CAPTURE_MARKER + json.dumps(capture(identity)).encode() + b'\n')
            return 0
        with patch.object(self.p, 'run', side_effect=command):
            result = self.subject.run_stage('B08', 'C0', 'action', 'loadgen', 1980, time.monotonic() + 2100)
            self.assertTrue(self.subject.transfer(result))
        self.assertEqual('complete', result['outcome'])
        self.assertEqual(0, result['collect'])
        self.assertTrue(all(seconds <= 60 for _, seconds, _, _ in self.calls))
        exported = (self.artifacts / record['job'] / 'pods.json').read_text()
        self.assertNotIn('private-client', exported)
        self.assertNotIn('private-tenant', exported)
        private = (self.private / 'probe-v2' / (record['job'] + '-pods.json')).read_text()
        self.assertIn('private-client', private)

    def test_uncertain_job_cleanup_stops_every_later_admission(self):
        record = self.record()
        def command(args, seconds, output=None, maximum=4194304):
            self.calls.append((args, seconds, output, maximum))
            if args[0] == 'helm':
                output.write_text(f'kind: Job\nmetadata:\n  name: "{record["job"]}"\nspec:\n  activeDeadlineSeconds: 1980\n')
            elif args[:2] == ['kubectl', 'apply']:
                return 1
            elif args[:3] == ['kubectl', 'get', 'pods']:
                self.write(output, {'items': [pod(record)]})
            return 0
        with patch.object(self.p, 'run', side_effect=command), patch.object(self.p, 'sleep'):
            result = self.subject.run_stage('B08', 'C0', 'action', 'loadgen', 1980, time.monotonic() + 2100)
            count = len(self.calls)
            later = self.subject.run_stage('B08', 'C0', 'read', 'probe', 900, time.monotonic() + 1020)
        self.assertEqual('apply_failed', result['outcome'])
        self.assertTrue(self.p.state()['safety_stop'])
        self.assertEqual('not_attempted', later['outcome'])
        self.assertEqual('safety_stop', later['reason'])
        self.assertEqual(count, len(self.calls))
        self.assertEqual(18, sum(args[:3] == ['kubectl', 'get', 'pods'] for args, _, _, _ in self.calls))

    def test_rendered_deadline_mismatch_never_applies(self):
        record = self.record()
        def command(args, seconds, output=None, maximum=4194304):
            self.calls.append((args, seconds, output, maximum))
            output.write_text(f'kind: Job\nmetadata:\n  name: "{record["job"]}"\nspec:\n  activeDeadlineSeconds: 1979\n')
            return 0
        with patch.object(self.p, 'run', side_effect=command):
            result = self.subject.run_stage('B08', 'C0', 'action', 'loadgen', 1980, time.monotonic() + 2100)
        self.assertEqual('render_failed', result['outcome'])
        self.assertEqual(1, len(self.calls))
        self.assertIsNone(result['apply'])

    def test_all_stages_have_receipts_even_when_dependencies_fail(self):
        def run_stage(item, configuration, stage, role, seconds, deadline, skip):
            record = self.record(stage, item, configuration, role)
            state = self.p.state(); state['modes'].append(record); self.p.save_state(state)
            return record
        with patch.object(self.subject, 'scope', return_value=True), patch.object(self.p, 'admission_allowed', return_value=True), \
             patch.object(self.subject, 'run_stage', side_effect=run_stage), patch.object(self.subject, 'transfer', return_value=False) as transfer, \
             patch.object(self.subject, 'candidate', return_value=True):
            self.assertEqual(1, self.subject.run_batch())
        self.assertEqual(49, len(self.p.state()['modes']))
        self.assertEqual(33, transfer.call_count)
        report = json.loads((self.artifacts / 'probe-v2-smoke.json').read_text())
        self.assertEqual(list(v2.ITEMS), report['selected_items'])
        self.assertEqual(80, report['action_slots'])
        self.assertEqual(165, report['maximum_clients'])
        self.assertFalse(report['evidence_passed'])

    def test_batch_selected_stage_counts_do_not_schedule_other_items(self):
        import itertools
        counts = {'B08': (6, 10, 20), 'E01': (10, 10, 40), 'F06': (33, 60, 105)}
        for count in range(1, 4):
            for items in itertools.combinations(v2.ITEMS, count):
                self.batch_phase(items)
                self.write(self.artifacts / 'phase-status.json', dict(self.state, modes=[]))
                def run_stage(item, configuration, stage, role, seconds, deadline, skip):
                    record = self.record(stage, item, configuration, role)
                    if stage != 'judge':
                        record.update(capture_complete=True, admitted_client_slots=5)
                    state = self.p.state(); state['modes'].append(record); self.p.save_state(state)
                    return record
                def audit(_deadline):
                    state = self.p.state()
                    state['permission_audit'] = {'status': 'complete'}
                    self.p.save_state(state)
                    return 'complete'
                def candidate(record, deadline):
                    state = self.p.state()
                    state.setdefault('candidates', []).append({'item': record['item'], 'configuration': record['configuration'],
                        'accepted': True, 'smoke_valid': True})
                    self.p.save_state(state)
                    return True
                with self.subTest(items=items), patch.object(self.subject, 'scope', return_value=True), patch.object(self.p, 'admission_allowed', return_value=True), patch.object(self.subject, 'run_stage', side_effect=run_stage), patch.object(self.subject, 'transfer', return_value=True), patch.object(self.subject, 'candidate', side_effect=candidate), patch.object(self.subject, 'collect_access', side_effect=audit) as collector, patch.object(self.subject, 'access_admission', return_value=True):
                    self.assertEqual(0, self.subject.run_batch())
                    self.assertEqual(int('F06' in items), collector.call_count)
                report = json.loads((self.artifacts / 'probe-v2-batch.json').read_text())
                self.assertEqual(sum(counts[i][0] for i in items), report['jobs'])
                self.assertEqual(sum(counts[i][1] for i in items), report['action_slots'])
                self.assertEqual(sum(counts[i][2] for i in items), report['maximum_clients'])
                self.assertEqual(report['maximum_clients'], report['admitted_client_slots'])
                self.assertEqual([i for i in v2.ITEMS if i not in items], self.p.state()['not_selected'])
                self.assertEqual(set(items), {r['item'] for r in self.p.state()['modes']})

    def test_final_configuration_comes_from_the_table(self):
        with patch.dict(v2.BATCHES['probe-batch-3'], batch_3_rows('A05')):
            self.assertEqual(['C1', 'C1', 'C11', 'C1'], [v2.final_configuration(item) for item in ('B08', 'E01', 'F06', 'A05')])

    def test_probe_batch_3_runs_only_selected_items(self):
        for kind, report_name in (('smoke', 'probe-v2-smoke.json'), ('batch', 'probe-v2-batch.json')):
            saved = self.p.read('phase.json')
            saved.update(scenario='probe-batch-3', run_kind=kind, items=['A05'], probe_v2_selection='A05')
            self.write(self.private / 'phase.json', saved)
            self.write(self.artifacts / 'phase-status.json', dict(self.state, modes=[]))
            def run_stage(item, configuration, stage, role, seconds, deadline, skip):
                record = self.record(stage, item, configuration, role)
                if stage != 'judge':
                    record.update(capture_complete=True, admitted_client_slots=5)
                state = self.p.state(); state['modes'].append(record); self.p.save_state(state)
                return record
            with self.subTest(kind=kind), patch.dict(v2.BATCHES['probe-batch-3'], batch_3_rows('A05')), \
                 patch.object(self.subject, 'scope', return_value=True), patch.object(self.p, 'admission_allowed', return_value=True), \
                 patch.object(self.subject, 'run_stage', side_effect=run_stage), patch.object(self.subject, 'transfer', return_value=True), \
                 patch.object(self.subject, 'candidate', return_value=True), patch.object(self.subject, 'collect_access') as audit:
                self.assertEqual(0, self.subject.run_batch())
                audit.assert_not_called()
                values = self.subject.values('A05', 'C0', 'action', 'loadgen')['runtime']
                self.assertIs(False, values['probe_namespace_data_roles'])
                self.assertEqual(32, values['bounds']['probe_v2']['capture']['MaxClientErrors'])
                report = json.loads((self.artifacts / report_name).read_text())
                self.assertEqual((6, 10, 20, ['A05']), tuple(report[key] for key in ('jobs', 'action_slots', 'maximum_clients', 'selected_items')))
                self.assertEqual(['A06', 'D01', 'D03'], self.p.state()['not_selected'])

    def test_error_limit_follows_the_frozen_item(self):
        def document(count, item):
            value = capture(registration(item))
            value['repeats'][0]['client_errors'] = [{'code': 1, 'is_fatal': False, 'origin': 'client', 'reason': 'synthetic',
                                                     'observed_elapsed_ms': n, 'sequence': n} for n in range(count)]
            return value
        for item, count, accepted in (('B08', 8, True), ('B08', 9, False), ('A05', 32, True), ('A05', 33, False)):
            with self.subTest(item=item, count=count):
                self.assertIs(accepted, self.subject.capture_shape(document(count, item), item))
        # A capture that names A05 does not move the limit of a frozen B08 record.
        self.assertFalse(self.subject.capture_shape(document(9, 'A05'), 'B08'))
        # The transfer takes the item from the frozen job record. kubectl is faked, so only the capture decides.
        with patch.dict(v2.BATCHES['probe-batch-3'], batch_3_rows('A05')), patch.object(self.p, 'run', return_value=0):
            for item, count, accepted in (('B08', 8, True), ('B08', 9, False), ('A05', 32, True), ('A05', 33, False)):
                with self.subTest(transferred=item, count=count):
                    record = self.record(item=item)
                    log, raw_registration, _ = self.evidence(record)
                    # An A05 action transfer also needs its connection line.
                    connected = b'' if item != 'A05' else v2.CONNECTION_MARKER + json.dumps({
                        **json.loads(raw_registration), 'schema_version': 1, 'mode': 'probe_v2_connection', 'port': 9092,
                        'resolution': 'failed', 'address_count': 0, 'attempts': []}).encode() + b'\n'
                    log.write_bytes(v2.REGISTRATION_MARKER + raw_registration + b'\n' + connected + v2.CAPTURE_MARKER
                                    + json.dumps(document(count, item)).encode() + b'\n')
                    for manifest in (self.private / 'probe-v2').glob('*-evidence*.json'):
                        manifest.unlink()
                    self.assertIs(accepted, self.subject.transfer(record))

    def test_attempted_error_counts_in_shape_transfer_and_admin_judgement(self):
        runner = v2.sibling('namespace_batch').NamespaceBatch(self.subject)
        for item, capacity in (('B08', 8), ('D01', 32)):
            identity = registration(item)
            for case, raw, accepted in dropped_error_cases(identity, capacity):
                with self.subTest(item=item, case=case), patch.object(self.p, 'run', return_value=0):
                    try:
                        parsed = v2.decode(raw, 2097152)
                    except ValueError as error:
                        self.assertEqual('v2_duplicate_key', str(error))
                        self.assertFalse(accepted)
                    else:
                        self.assertIs(accepted, self.subject.capture_shape(parsed, item))
                    record = self.record(item=item)
                    log, reg, _ = self.evidence(record)
                    extra = admin_line(identity) if item == 'D01' else b''
                    log.write_bytes(v2.REGISTRATION_MARKER + reg + b'\n' + extra + v2.CAPTURE_MARKER + raw + b'\n')
                    directory = self.artifacts / record['job']
                    (directory / 'v2-transfer-gap.json').unlink(missing_ok=True)
                    for manifest in (self.private / 'probe-v2').glob('*-evidence*.json'):
                        manifest.unlink()
                    if item == 'D01':
                        entry = {'call': 'create_topics'}
                        runner.judge(entry, record, time.monotonic() + 60)
                        self.assertEqual(accepted, 'repeats' in entry)
                        if accepted:
                            self.assertEqual('succeeded', entry['repeats'][0]['answer'])
                            first = json.loads((directory / 'client-report.json').read_bytes())['repeats'][0]
                            self.assertEqual(case[1], first.get('client_errors_dropped'))
                            if case[0]:
                                self.assertEqual('<namespace> <private-address>', first['client_errors'][0]['reason'])
                    else:
                        self.assertIs(accepted, self.subject.transfer(record))
                    if accepted:
                        self.assertEqual(raw, self.transported(record)['capture.json'])
                    else:
                        gap = json.loads((directory / 'v2-transfer-gap.json').read_bytes())
                        self.assertEqual('v2_evidence_transport', gap['reason'])
                        self.assertEqual([], list((self.private / 'probe-v2').glob('*-evidence*.json')))

    def test_network_reports_keep_the_conditional_count(self):
        for item in ('A05', 'A06'):
            identity = registration(item)
            for callbacks, dropped in ((31, None), (32, 0), (33, 1)):
                with self.subTest(item=item, callbacks=callbacks):
                    document = capture(identity)
                    slot = document['repeats'][0]
                    slot.update(admission='required', client_errors=[
                        {'code': -195, 'origin': 'local', 'reason': '10.0.0.1', 'is_fatal': False,
                         'sequence': n, 'observed_elapsed_ms': n} for n in range(1, min(callbacks, 32) + 1)])
                    keys = {'repeat', 'result', 'elapsed_ms', 'error', 'client_errors', 'first_error_ms',
                            'log_lines', 'log_capped', 'brokers'}
                    if item == 'A06':
                        keys.add('client_error_totals')
                        slot['client_error_totals'] = [{'code': -195, 'is_fatal': False, 'origin': 'local',
                                                        'text': '10.0.0.1', 'count': callbacks,
                                                        'first_elapsed_ms': 1, 'last_elapsed_ms': callbacks}]
                    if dropped is not None:
                        keys.add('client_errors_dropped')
                        slot['client_errors_dropped'] = dropped
                    self.assertTrue(self.subject.capture_shape(document, item))
                    report = v2.client_report(self.record(item=item), identity, document['repeats'], [])
                    first = report['repeats'][0]
                    self.assertEqual(keys, set(first))
                    self.assertEqual(dropped, first.get('client_errors_dropped'))
                    self.assertEqual(min(callbacks, 32), len(first['client_errors']))
                    self.assertEqual(1, first['first_error_ms'])
                    self.assertNotIn('10.0.0.1', json.dumps(report))
                    self.assertNotIn('client_errors_dropped', report['repeats'][1])

    def test_connection_record_is_required_ordered_and_closed(self):
        def connection(identity):
            return {**identity, 'schema_version': 1, 'mode': 'probe_v2_connection', 'port': 9093, 'resolution': 'resolved',
                    'address_count': 1, 'attempts': [{'ordinal': 1, 'address_family': 'ipv4', 'address_class': 'private',
                                                      'outcome': 'connected', 'elapsed_ms': 3}]}

        def transfer(item, lines_for):
            record = self.record(item=item)
            log, reg, cap = self.evidence(record)
            identity = registration(item, record['configuration'], record['stage'], record['role'])
            registered, captured = v2.REGISTRATION_MARKER + reg + b'\n', v2.CAPTURE_MARKER + cap + b'\n'
            log.write_bytes(b''.join(lines_for(registered, captured, identity)))
            for manifest in (self.private / 'probe-v2').glob('*-evidence*.json'):
                manifest.unlink()
            directory = self.artifacts / record['job']
            for name in ('connection.json', 'v2-transfer-gap.json'):
                (directory / name).unlink(missing_ok=True)
            with patch.object(self.p, 'run', return_value=0):
                return self.subject.transfer(record), directory

        def line(value):
            return v2.CONNECTION_MARKER + json.dumps(value).encode() + b'\n'

        def changed(**values):
            return lambda r, c, i: (r, line({**connection(i), **values}), c)

        def attempt(**values):
            return {'ordinal': 1, 'address_family': 'ipv4', 'address_class': 'private', 'outcome': 'connected',
                    'elapsed_ms': 3, **values}

        five = [attempt(ordinal=n) for n in range(1, 6)]
        with patch.dict(v2.BATCHES['probe-batch-3'], batch_3_rows('A05', 'A06')):
            for item in ('A05', 'A06'):
                ok, directory = transfer(item, changed())
                self.assertTrue(ok)
                self.assertEqual(connection(registration(item, 'C0', 'action', 'loadgen')),
                                 json.loads((directory / 'connection.json').read_text()))
            for name, lines_for in (
                    ('failed resolution', changed(resolution='failed', address_count=0, attempts=[])),
                    ('five addresses, four attempts', changed(address_count=5, attempts=five[:4])),
                    *((f'{key} {value}', changed(attempts=[attempt(**{key: value})])) for key, values in (
                        ('address_family', ('ipv4', 'ipv6')), ('address_class', ('private', 'public', 'other')),
                        ('outcome', ('connected', 'refused', 'timed_out', 'unreachable', 'failed'))) for value in values)):
                with self.subTest(accepted=name):
                    self.assertTrue(transfer('A05', lines_for)[0])
            for name, lines_for in (
                    ('none', lambda r, c, i: (r, c)),
                    ('two', lambda r, c, i: (r, line(connection(i)), line(connection(i)), c)),
                    ('after the capture', lambda r, c, i: (r, c, line(connection(i)))),
                    ('before the registration', lambda r, c, i: (line(connection(i)), r, c)),
                    ('unknown key', changed(host='synthetic')),
                    ('wrong pod', changed(pod_uid='other-pod')),
                    ('five attempts', changed(address_count=5, attempts=five)),
                    ('missing attempt', changed(address_count=2)),
                    ('failed with addresses', changed(resolution='failed')),
                    ('failed with a count only', changed(resolution='failed', attempts=[])),
                    ('failed with an attempt only', changed(resolution='failed', address_count=0)),
                    ('boolean address count', changed(address_count=True)),
                    ('boolean port', changed(port=True)),
                    ('port above the range', changed(port=65536)),
                    ('unknown outcome', changed(attempts=[attempt(outcome='reset')])),
                    ('address in an attempt', changed(attempts=[attempt(address='10.0.0.4')])),
                    ('not JSON', lambda r, c, i: (r, v2.CONNECTION_MARKER + b'{\n', c)),
                    ('over the byte limit', lambda r, c, i: (r, line(connection(i))[:-1] + b' ' * 65536 + b'\n', c)),
                    ('wrong schema version', changed(schema_version=2)),
                    ('boolean schema version', changed(schema_version=True)),
                    ('wrong mode', changed(mode='single-action-v2')),
                    ('not synthetic', changed(synthetic=False)),
                    ('port zero', changed(port=0)),
                    ('text address count', changed(address_count='1')),
                    ('negative address count', changed(resolution='failed', address_count=-1, attempts=[])),
                    ('unknown resolution', changed(resolution='cached')),
                    ('wrong ordinal', changed(attempts=[attempt(ordinal=2)])),
                    ('boolean ordinal', changed(attempts=[attempt(ordinal=True)])),
                    ('unknown family', changed(attempts=[attempt(address_family='unix')])),
                    ('unknown class', changed(attempts=[attempt(address_class='10.0.0.4')])),
                    ('negative time', changed(attempts=[attempt(elapsed_ms=-1)])),
                    ('boolean time', changed(attempts=[attempt(elapsed_ms=True)]))):
                with self.subTest(rejected=name):
                    ok, directory = transfer('A05', lines_for)
                    self.assertFalse(ok)
                    self.assertEqual('v2_connection_record',
                                     json.loads((directory / 'v2-transfer-gap.json').read_text())['reason'])
                    self.assertFalse((directory / 'connection.json').exists())
                    self.assertEqual([], list((self.private / 'probe-v2').glob('*-evidence*.json')))
        ok, directory = transfer('B08', lambda r, c, i: (r, c))
        self.assertTrue(ok)
        self.assertFalse((directory / 'connection.json').exists())
        # Only the action stage of A05 and A06 needs the line.
        with patch.dict(v2.BATCHES['probe-batch-3'], batch_3_rows('A05', 'D01')):
            for item, stage, role in (('A05', 'read', 'probe'), ('D01', 'action', 'loadgen')):
                with self.subTest(without_line=(item, stage)):
                    record = self.record(stage=stage, item=item, role=role)
                    log, raw_registration, raw_capture = self.evidence(record)
                    if item == 'D01':
                        # A D01 action also needs its admin line.
                        log.write_bytes(v2.REGISTRATION_MARKER + raw_registration + b'\n'
                                        + admin_line(registration(item, 'C0', stage, role)) + v2.CAPTURE_MARKER + raw_capture + b'\n')
                    with patch.object(self.p, 'run', return_value=0):
                        self.assertTrue(self.subject.transfer(record))
                    self.assertFalse((self.artifacts / record['job'] / 'connection.json').exists())

    def test_network_table_matches_the_scenario_files(self):
        declared = {}
        for item in ('A05', 'A06'):
            rows = yaml.safe_load((REPO / 'scenarios' / item / 'scenario.yaml').read_text())['probe_v2']['configurations']
            declared.update({(item, configuration): row['network_path'] for configuration, row in rows.items()})
        self.assertEqual(declared, {(item, configuration): v2.NETWORK_PATHS.get((item, configuration), 'private')
                                    for item in ('A05', 'A06') for configuration in v2.BATCHES['probe-batch-3'][item]})
        self.assertLessEqual(set(v2.NETWORK_PATHS), set(declared))

    def network_phase(self, items=('A05',), kind='smoke'):
        saved = self.p.read('phase.json')
        saved.update(scenario='probe-batch-3', run_kind=kind, items=list(items), probe_v2_selection=','.join(items))
        self.write(self.private / 'phase.json', saved)

    def cluster(self, *, apply=0, spec=None, job_apply=0, remaining=False, read_code=0, observed_name=None, delete_read_code=0,
                events=None):
        """A faked kubectl and helm. It records the order of the calls that touch the policy and the Job."""
        events = [] if events is None else events
        applied = {}

        def run(args, _seconds, output=None, maximum=None):
            if args[0] == 'helm':
                values = json.loads(Path(args[-1]).read_text())
                events.append(('render', values['runtime'].get('public_bootstrap_ip')))
                runtime = values['runtime']
                name = v2.job_name(RUN, values['scenario_id'], values['configuration_id'], runtime['stage'])
                seconds = {'action': 1980, 'read': 900, 'judge': 120}[runtime['stage']]
                output.write_text(f'kind: Job\n  name: "{name}"\n  activeDeadlineSeconds: {seconds}\n')
                return 0
            verb, kind = args[1], args[2]
            if verb == 'apply':
                document = Path(args[3]).read_text()
                if document.startswith('{'):
                    applied['policy'] = json.loads(document)
                    events.append(('policy_apply',))
                    return apply
                events.append(('job_apply',))
                return job_apply
            if kind == 'networkpolicy':
                if verb == 'delete':
                    events.append(('policy_delete',))
                    applied['deleted'] = True
                    applied['delete_deadline'] = self.p.command_deadline
                    return 0
                events.append(('policy_read',))
                if applied.get('deleted'):
                    output.write_text(json.dumps(applied['policy']) if remaining else '')
                    return delete_read_code
                else:
                    observed = json.loads(json.dumps(applied['policy']))
                    if spec is not None:
                        observed['spec'] = spec
                    if observed_name is not None:
                        observed['metadata']['name'] = observed_name
                    output.write_text(json.dumps(observed))
                return read_code
            return 0

        return run, applied, events

    def stage(self, configuration='C1', item='A05', *, run, collect=None):
        def collected(record):
            if collect:
                raise OSError('synthetic collection failure')
            run.events.append(('collect',))
            return 0, True
        with patch.object(self.p, 'run', side_effect=run.call), \
             patch.object(self.p, 'sleep', side_effect=lambda seconds: run.events.append(('sleep', seconds))), \
             patch.object(self.subject, 'wait', side_effect=lambda *_: run.events.append(('job_wait',)) or 0), \
             patch.object(self.subject, 'stop_uncertain', return_value=True), \
             patch.object(self.subject, 'collect', side_effect=collected):
            return self.subject.run_stage(item, configuration, 'action', 'loadgen', 1980, time.monotonic() + 3000)

    def faked(self, **options):
        call, applied, events = self.cluster(**options)
        return SimpleNamespace(call=call, applied=applied, events=events)

    def policy_record(self, record):
        return json.loads((self.artifacts / record['job'] / 'network-policy.json').read_text())

    def test_blocked_path_is_in_place_before_the_job_and_removed_after(self):
        self.network_phase()
        fake = self.faked()
        record = self.stage(run=fake)
        self.assertEqual([('render', None), ('policy_apply',), ('policy_read',), ('sleep', 30), ('job_apply',),
                          ('job_wait',), ('collect',), ('policy_delete',), ('policy_read',)], fake.events)
        job = f'{RUN}-a05-c1-action'
        spec = fake.applied['policy']['spec']
        self.assertEqual({'matchLabels': {'batch.kubernetes.io/job-name': job}}, spec['podSelector'])
        self.assertIn({'to': [{'ipBlock': {'cidr': '0.0.0.0/0', 'except': ['10.0.0.4/32']}}]}, spec['egress'])
        saved = self.policy_record(record)
        self.assertEqual({'schema_version', 'mode', 'run_id', 'source_commit', 'job_name', 'name', 'applied_unix_ms',
                          'confirmed', 'deleted_unix_ms', 'delete_confirmed'}, set(saved))
        self.assertEqual((1, 'probe_v2_network_policy', RUN, SHA, job, job + '-stall', True, True),
                         tuple(saved[k] for k in ('schema_version', 'mode', 'run_id', 'source_commit', 'job_name', 'name',
                                                  'confirmed', 'delete_confirmed')))
        self.assertLessEqual(saved['applied_unix_ms'], saved['deleted_unix_ms'])
        self.assertNotIn('network_policy_deleted', record)

    def test_unconfirmed_policy_stops_only_its_configuration(self):
        self.network_phase()
        for name, options, applied_job, deleted in (
                ('policy apply fails', {'apply': 1}, False, True), ('another spec', {'spec': {}}, False, True),
                ('job apply fails', {'job_apply': 1}, True, True), ('collection raises', {'collect_error': True}, True, True),
                ('policy remains', {'remaining': True}, True, False), ('read-back fails', {'read_code': 1}, False, True),
                ('another name', {'observed_name': 'other'}, False, True), ('last read fails', {'delete_read_code': 1}, True, False)):
            with self.subTest(name=name):
                self.write(self.artifacts / 'phase-status.json', dict(self.state, modes=[]))
                fake = self.faked(**{k: v for k, v in options.items() if k != 'collect_error'})
                record = self.stage(run=fake, collect=options.get('collect_error'))
                self.assertIs(applied_job, ('job_apply',) in fake.events)
                self.assertIn(('policy_delete',), fake.events)
                saved = self.policy_record(record)
                self.assertIs(deleted, saved['delete_confirmed'])
                self.assertIs(deleted, saved['deleted_unix_ms'] is not None)
                self.assertIs(name != 'policy apply fails', saved['applied_unix_ms'] is not None)
                self.assertIs(applied_job, saved['confirmed'])
                # The removal runs outside the deadline of the configuration.
                self.assertIsNone(fake.applied['delete_deadline'])
                self.assertEqual(not deleted, record.get('network_policy_deleted') is False)
                if not applied_job:
                    self.assertEqual(('not_attempted', 'network_policy_unconfirmed'), (record['outcome'], record['reason']))
        self.assertFalse(self.p.state()['safety_stop'])

    def run_network_batch(self, items, *, outcome, run_stage):
        self.network_phase(items)
        self.write(self.artifacts / 'phase-status.json', dict(self.state, modes=[]))
        with patch.object(self.subject, 'scope', return_value=True), patch.object(self.p, 'admission_allowed', return_value=True), \
             patch.object(self.subject, 'run_stage', side_effect=run_stage), patch.object(self.subject, 'transfer', return_value=True), \
             patch.object(self.subject, 'candidate', return_value=True):
            self.assertEqual(outcome, self.subject.run_batch())

    def scripted_stage(self, calls, configuration_reason=None, **extra):
        def run_stage(item, configuration, stage, role, seconds, deadline, skip):
            calls.append((item, configuration, stage, skip))
            record = self.record(stage, item, configuration, role)
            if stage != 'judge':
                record.update(capture_complete=True, admitted_client_slots=5)
            if skip:
                record.update(outcome='not_attempted', reason=skip)
            elif configuration_reason and (item, configuration, stage) == configuration_reason[:3]:
                record.update(outcome='not_attempted', reason=configuration_reason[3])
            else:
                record.update(extra.get('record', {}) if (configuration, stage) == ('C1', 'action') else {})
            state = self.p.state(); state['modes'].append(record); self.p.save_state(state)
            return record
        return run_stage

    def test_fault_gap_skips_only_the_read_stage_of_its_configuration(self):
        for item, reason in (('A05', 'network_policy_unconfirmed'), ('A06', 'public_address_unavailable')):
            with self.subTest(item=item):
                calls = []
                self.run_network_batch((item,), outcome=1,
                                       run_stage=self.scripted_stage(calls, (item, 'C1', 'action', reason)))
                skipped = {(c, s): k for _, c, s, k in calls if k}
                self.assertEqual({('C1', 'read'): reason}, skipped)
                self.assertIn((item, 'C1', 'judge', None), calls)
                if item == 'A05':
                    self.assertIn((item, 'C2', 'action', None), calls)

    def test_policy_that_may_remain_fails_the_batch(self):
        self.run_network_batch(('A05',), outcome=0, run_stage=self.scripted_stage([]))
        self.run_network_batch(('A05',), outcome=1,
                               run_stage=self.scripted_stage([], record={'network_policy_deleted': False}))

    def test_only_the_two_fault_stages_change_the_network(self):
        self.network_phase(('A05', 'A06'))
        found = {'address': '20.0.0.1', 'resolver': 'google-https', 'answer_count': 3}
        faults = []
        with patch.object(self.subject, 'lookup_public_address', return_value=found) as lookup:
            for item, rows in (('A05', ('C0', 'C1', 'C2')), ('A06', ('C0', 'C1'))):
                for configuration in rows:
                    for stage, account, seconds in v2.stages(item, configuration):
                        fake = self.faked()
                        self.write(self.artifacts / 'phase-status.json', dict(self.state, modes=[]))
                        with patch.object(self.p, 'run', side_effect=fake.call), patch.object(self.p, 'sleep'), \
                             patch.object(self.subject, 'wait', return_value=0), patch.object(self.subject, 'collect', return_value=(0, True)):
                            self.subject.run_stage(item, configuration, stage, account, seconds, time.monotonic() + 3000)
                        faults += [(item, configuration, stage, event[0], event[1] if len(event) > 1 else None)
                                   for event in fake.events if event[0] == 'policy_apply' or event[0] == 'render' and event[1]]
        self.assertEqual([('A05', 'C1', 'action', 'policy_apply', None), ('A06', 'C1', 'action', 'render', '20.0.0.1')], faults)
        lookup.assert_called_once_with('synthetic.servicebus.windows.net')
        saved = json.loads((self.artifacts / f'{RUN}-a06-c1-action' / 'public-address.json').read_text())
        self.assertEqual({'schema_version', 'mode', 'run_id', 'source_commit', 'job_name', 'status', 'resolver', 'answer_count',
                          'observed_unix_ms'}, set(saved))
        self.assertEqual(('probe_v2_public_address', 'resolved', 'google-https', 3),
                         tuple(saved[k] for k in ('mode', 'status', 'resolver', 'answer_count')))
        self.assertNotIn('20.0.0.1', json.dumps(saved))

    def test_missing_public_address_skips_only_its_configuration(self):
        self.network_phase(('A06',))
        for name, found, status in (
                ('failed lookup', {'address': None, 'resolver': None, 'answer_count': 0}, 'failed'),
                ('private endpoint address', {'address': '10.0.0.4', 'resolver': 'cloudflare-https', 'answer_count': 1}, 'resolved')):
            with self.subTest(name=name), patch.object(self.subject, 'lookup_public_address', return_value=found):
                self.write(self.artifacts / 'phase-status.json', dict(self.state, modes=[]))
                fake = self.faked()
                record = self.stage(item='A06', run=fake)
                self.assertEqual([], fake.events)
                self.assertEqual(('not_attempted', 'public_address_unavailable'), (record['outcome'], record['reason']))
                saved = json.loads((self.artifacts / record['job'] / 'public-address.json').read_text())
                self.assertEqual((status, found['resolver']), (saved['status'], saved['resolver']))

    def test_error_totals_belong_to_a06_actions(self):
        entry = {'code': 29, 'is_fatal': False, 'origin': 'broker', 'text': 'refused.', 'count': 1,
                 'first_elapsed_ms': 1, 'last_elapsed_ms': 2}

        def accepted(item, stage, totals):
            document = capture(registration(item, 'C0', stage))
            for slot in document['repeats']:
                slot['admission'] = 'required'
                if item == 'A06' and stage == 'action':
                    slot['client_error_totals'] = [entry]
            if totals is Ellipsis:
                document['repeats'][2].pop('client_error_totals', None)
            else:
                document['repeats'][2]['client_error_totals'] = totals
            return self.subject.capture_shape(document, item)

        def many(number):
            return [{**entry, 'text': str(index)} for index in range(number)]

        for name, totals, expected in (
                ('valid', [entry], True), ('empty', [], True), ('16 entries', many(16), True),
                ('1024 bytes', [{**entry, 'text': 'x' * 1024}], True), ('no key', ..., False), ('null', None, False),
                ('extra key', [{**entry, 'extra': 1}], False), ('17 entries', many(17), False),
                ('count 0', [{**entry, 'count': 0}], False), ('count true', [{**entry, 'count': True}], False),
                ('count over Int32', [{**entry, 'count': 2147483648}], False),
                ('1025 bytes', [{**entry, 'text': 'x' * 1025}], False),
                ('1026 bytes in 513 characters', [{**entry, 'text': '\u00e9' * 513}], False),
                ('count 2147483647', [{**entry, 'count': 2147483647}], True),
                ('code text', [{**entry, 'code': '29'}], False), ('is_fatal number', [{**entry, 'is_fatal': 0}], False),
                ('origin empty', [{**entry, 'origin': ''}], False), ('text number', [{**entry, 'text': 1}], False),
                ('first negative', [{**entry, 'first_elapsed_ms': -1}], False),
                ('last fraction', [{**entry, 'last_elapsed_ms': 1.5}], False), ('not a list', {}, False),
                ('15 entries', many(15), True), ('1023 bytes', [{**entry, 'text': 'x' * 1023}], True),
                ('count 2147483646', [{**entry, 'count': 2147483646}], True),
                ('times at 0', [{**entry, 'first_elapsed_ms': 0, 'last_elapsed_ms': 0}], True)):
            with self.subTest(name):
                self.assertIs(expected, accepted('A06', 'action', totals))
        for item, stage in (('A05', 'action'), ('A06', 'read'), ('B08', 'action')):
            with self.subTest(item=item, stage=stage):
                self.assertTrue(accepted(item, stage, ...))
                self.assertFalse(accepted(item, stage, [entry]))

    def test_client_report_has_totals_for_a06_only(self):
        document = self.client_slots()
        entry = {'code': -195, 'is_fatal': False, 'origin': 'local', 'text': 'connect to 20.0.0.1:9093 failed',
                 'count': 40, 'first_elapsed_ms': 1, 'last_elapsed_ms': 2}
        document['repeats'][0]['client_error_totals'] = [entry]
        document['repeats'][4]['admission'] = 'not_attempted_cleanup'
        report = v2.client_report(self.record(item='A06', configuration='C1'), registration('A06', 'C1'), document['repeats'], [])
        self.assertEqual([{**entry, 'text': 'connect to <public-address>:9093 failed'}],
                         report['repeats'][0]['client_error_totals'])
        self.assertIsNone(report['repeats'][4]['client_error_totals'])
        self.assertNotIn('20.0.0.1', json.dumps(report))
        other = v2.client_report(self.record(item='A05', configuration='C1'), registration('A05', 'C1'),
                                 self.client_slots()['repeats'], [])
        for repeat in other['repeats']:
            self.assertNotIn('client_error_totals', repeat)

    def client_slots(self):
        document = capture(registration('A05', 'C1'))
        def error(at, reason):
            return {'code': -195, 'is_fatal': False, 'origin': 'client', 'reason': reason, 'observed_elapsed_ms': at, 'sequence': 1}
        report = {'brokers': {
            'a': {'source': 'configured', 'state': 'CONNECT', 'connects': 9, 'disconnects': 8, 'tx': 0, 'rx': 0, 'rxbytes': 0,
                  'nodename': '10.1.2.3:9093'},
            'b': {'source': 'internal', 'state': 'UP', 'connects': 0, 'disconnects': 0, 'tx': 0, 'rx': 0, 'rxbytes': 0}}}
        slot = document['repeats'][0]
        slot.update(result='delivery_error', elapsed_ms=300951, error=error(300950, 'timed out at 10.1.2.3:9093'),
                    client_errors=[error(30005, 'brokers down, ipv4#20.0.0.1:9093.')],
                    statistics=[{'sequence': 1, 'observed_elapsed_ms': 1,
                                 'raw_base64': base64.b64encode(json.dumps(report).encode()).decode()}])
        return document

    def test_client_report_is_closed_and_redacted(self):
        document = self.client_slots()
        context = f'scenario_id=A05 run_id={RUN} configuration_id=C1 stage=action repeat='
        lines = [f'probe_v2_client_log {context}1 FAIL ipv4#10.1.2.3:9093 failed.\n',
                 f'probe_v2_client_log {context}1 FAIL ipv4#20.0.0.1:9093 and 169.254.0.1 failed\n',
                 f'probe_v2_client_log {context}1 SASL access_token=x\n',
                 f'probe_v2_client_log_capped {context}2 \n', 'some other line 10.1.2.3\n']
        record = self.record(item='A05', configuration='C1')
        identity = registration('A05', 'C1')
        report = v2.client_report(record, identity, document['repeats'], [line.encode() for line in lines])
        self.assertEqual({'schema_version', 'mode', 'synthetic', 'run_id', 'scenario_id', 'configuration_id', 'source_commit',
                          'job_name', 'repeats'}, set(report))
        self.assertEqual([1, 2, 3, 4, 5], [entry['repeat'] for entry in report['repeats']])
        first, second = report['repeats'][:2]
        self.assertEqual({'repeat', 'result', 'elapsed_ms', 'error', 'client_errors', 'first_error_ms', 'log_lines',
                          'log_capped', 'brokers'}, set(first))
        self.assertEqual(30005, first['first_error_ms'])
        self.assertEqual({'code', 'is_fatal', 'origin', 'reason', 'observed_elapsed_ms'}, set(first['error']))
        self.assertEqual('timed out at <private-address>:9093', first['error']['reason'])
        self.assertEqual('brokers down, ipv4#<public-address>:9093.', first['client_errors'][0]['reason'])
        self.assertEqual(['FAIL ipv4#<private-address>:9093 failed.',
                          'FAIL ipv4#<public-address>:9093 and <other-address> failed', '[withheld]'], first['log_lines'])
        self.assertEqual([{'source': 'configured', 'state': 'CONNECT', 'connects': 9, 'disconnects': 8, 'tx': 0, 'rx': 0,
                           'rxbytes': 0}], first['brokers'])
        self.assertEqual((False, True, None, None, []), (first['log_capped'], second['log_capped'], second['first_error_ms'],
                                                         second['brokers'], second['client_errors']))
        self.assertNotIn('10.1.2.3', json.dumps(report))
        terminal_only = self.client_slots()['repeats']
        learned = {'brokers': {'a': {'source': 'learned', 'state': 'UP', 'connects': 1, 'disconnects': 0, 'tx': 2, 'rx': 3, 'rxbytes': 4}}}
        terminal_only[0].update(client_errors=[], statistics=[{'raw_base64': base64.b64encode(json.dumps(learned).encode()).decode()}])
        terminal_only[1].update(statistics=[{'raw_base64': base64.b64encode(b'{').decode()}])
        again = v2.client_report(record, identity, terminal_only, [])['repeats']
        self.assertEqual(300950, again[0]['first_error_ms'])
        self.assertEqual(['learned'], [broker['source'] for broker in again[0]['brokers']])
        self.assertIsNone(again[1]['brokers'])
        for address, expected in (('10.0.0.1', 'private'), ('172.15.0.1', 'public'), ('172.16.0.1', 'private'),
                                  ('172.31.255.255', 'private'), ('172.32.0.1', 'public'), ('192.168.0.1', 'private'),
                                  ('127.0.0.1', 'other'), ('0.0.0.0', 'other'), ('169.254.1.1', 'other')):
            self.assertEqual(expected, v2.address_class(address), address)
        with self.assertRaises(ValueError):
            v2.client_report(record, identity, document['repeats'], [b'probe_v2_client_log without context\n'])

    def network_transfer(self, item, blocked_report=False):
        record = self.record(item=item, configuration='C2' if item == 'A05' else 'C0')
        log, raw_registration, _ = self.evidence(record)
        connected = v2.CONNECTION_MARKER + json.dumps({
            **json.loads(raw_registration), 'schema_version': 1, 'mode': 'probe_v2_connection', 'port': 9092,
            'resolution': 'failed', 'address_count': 0, 'attempts': []}).encode() + b'\n' if item == 'A05' else b''
        content = log.read_bytes().splitlines(keepends=True)
        log.write_bytes(content[0] + connected + content[1])
        directory = self.artifacts / record['job']
        if blocked_report:
            (directory / 'client-report.json').mkdir()
        with patch.object(self.p, 'run', return_value=0):
            return self.subject.transfer(record), record, directory

    def test_connection_record_reaches_the_judge(self):
        ok, record, directory = self.network_transfer('A05')
        self.assertTrue(ok)
        first = json.loads((self.private / 'probe-v2' / (record['job'] + '-evidence.json')).read_text())['binaryData']
        self.assertEqual((directory / 'connection.json').read_bytes(), base64.b64decode(first['connection.json']))
        report = json.loads((directory / 'client-report.json').read_text())
        self.assertEqual(('probe_v2_client_report', 'A05', 'C2', record['job']),
                         tuple(report[k] for k in ('mode', 'scenario_id', 'configuration_id', 'job_name')))
        for part in range(1, 4):
            rest = json.loads((self.private / 'probe-v2' / f"{record['job']}-evidence-{part}.json").read_text())['binaryData']
            self.assertNotIn('connection.json', rest)
        ok, record, directory = self.network_transfer('B08')
        self.assertTrue(ok)
        first = json.loads((self.private / 'probe-v2' / (record['job'] + '-evidence.json')).read_text())['binaryData']
        self.assertNotIn('connection.json', first)
        self.assertFalse((directory / 'client-report.json').exists())

    def test_unwritable_client_report_fails_the_batch_but_transfers_the_evidence(self):
        ok, record, _ = self.network_transfer('A05', blocked_report=True)
        self.assertFalse(ok)
        for part in range(4):
            suffix = f'-{part}' if part else ''
            self.assertTrue((self.private / 'probe-v2' / f"{record['job']}-evidence{suffix}.json").is_file())

    def test_admin_record_is_required_ordered_and_closed(self):
        def transfer(item, lines_for, configuration='C0', role=None):
            record = self.record(item=item, configuration=configuration, role=role)
            log, reg, cap = self.evidence(record)
            identity = registration(item, record['configuration'], record['stage'], record['role'])
            log.write_bytes(b''.join(lines_for(v2.REGISTRATION_MARKER + reg + b'\n', v2.CAPTURE_MARKER + cap + b'\n', identity)))
            for manifest in (self.private / 'probe-v2').glob('*-evidence*.json'):
                manifest.unlink()
            directory = self.artifacts / record['job']
            for name in ('admin.json', 'v2-transfer-gap.json'):
                (directory / name).unlink(missing_ok=True)
            self.subject.admin_evidence.clear()
            with patch.object(self.p, 'run', return_value=0):
                return self.subject.transfer(record), directory, record

        def changed(**values):
            return lambda r, c, i: (r, admin_line(i, **values), c)

        def repeats(change):
            def lines(r, c, i):
                value = admin_record(i)['repeats']
                change(value)
                return r, admin_line(i, repeats=value), c
            return lines

        for configuration, role in (('C0', 'loadgen'), ('C1', 'loadgen'), ('C2', 'loadgen'),
                                    ('C3', 'probe'), ('C4', 'probe'), ('C5', 'probe')):
            with self.subTest(accepted=configuration):
                ok, directory, record = transfer('D01', changed(), configuration, role)
                self.assertTrue(ok)
                expected = admin_record(registration('D01', configuration, 'action', role))
                self.assertEqual(expected, json.loads((directory / 'admin.json').read_text()))
                admin, captured = self.subject.admin_evidence[record['job']]
                self.assertEqual((expected, 5), (admin, len(captured['repeats'])))
        sensitive = {'name': 'synthetic', 'value': 'synthetic', 'is_default': True, 'is_read_only': False, 'is_sensitive': True}
        entry = dict(sensitive, is_sensitive=False)
        versions = {'min_version': 0, 'max_version': 4}
        offer = {'status': 'observed', 'metadata': versions, 'create_topics': None, 'create_partitions': None,
                 'describe_configs': None}
        with self.subTest('an offer that was not observed'):
            unobserved = dict(offer, status='not_observed', metadata=None)
            self.assertTrue(transfer('D01', changed(offer=unobserved))[0])
        with self.subTest('entries at the limits'):
            largest = [dict(entry, name='n' * 128, value='v' * 256)] * 64
            self.assertTrue(transfer('D01', repeats(lambda value: value[0].update(config_entries=largest)))[0])
        for name, lines_for in (
                ('none', lambda r, c, i: (r, c)),
                ('two', lambda r, c, i: (r, admin_line(i), admin_line(i), c)),
                ('after the capture', lambda r, c, i: (r, c, admin_line(i))),
                ('before the registration', lambda r, c, i: (admin_line(i), r, c)),
                ('unknown key', changed(host='synthetic')),
                ('wrong pod', changed(pod_uid='other-pod')),
                ('four repeats', repeats(lambda value: value.pop())),
                ('wrong call', repeats(lambda value: value[0].update(call='describe_configs'))),
                ('wrong target', repeats(lambda value: value[1].update(target='d01-create-r1'))),
                ('a value for a sensitive entry', repeats(lambda value: value[0].update(config_entries=[sensitive]))),
                ('65 entries', repeats(lambda value: value[0].update(config_entries=[entry] * 65))),
                ('a name of 129', repeats(lambda value: value[0].update(config_entries=[dict(entry, name='n' * 129)]))),
                ('a value of 257', repeats(lambda value: value[0].update(config_entries=[dict(entry, value='v' * 257)]))),
                ('wrong partitions', repeats(lambda value: value[0].update(requested_partitions=2))),
                ('wrong factor', repeats(lambda value: value[0].update(replication_factor=None))),
                ('wrong timeout', repeats(lambda value: value[0].update(request_timeout_ms=30000))),
                ('attempted not boolean', repeats(lambda value: value[0].update(attempted=1))),
                ('observed without metadata', changed(offer=dict(offer, metadata=None))),
                ('text version', changed(offer=dict(offer, metadata=dict(versions, max_version='4')))),
                ('version key missing', changed(offer=dict(offer, create_topics={'min_version': 0}))),
                ('unknown offer status', changed(offer={'status': 'guessed', 'metadata': None, 'create_topics': None,
                                                        'create_partitions': None, 'describe_configs': None})),
                ('wrong schema version', changed(schema_version=1)),
                ('a control for C0', changed(control={'outcome': 'delivered', 'code': None, 'origin': None})),
                ('not JSON', lambda r, c, i: (r, v2.ADMIN_MARKER + b'{\n', c)),
                ('over the byte limit', lambda r, c, i: (r, admin_line(i)[:-1] + b' ' * 262144 + b'\n', c))):
            with self.subTest(rejected=name):
                ok, directory, record = transfer('D01', lines_for)
                self.assertFalse(ok)
                self.assertEqual('v2_admin_record', json.loads((directory / 'v2-transfer-gap.json').read_text())['reason'])
                self.assertFalse((directory / 'admin.json').exists())
                self.assertEqual({}, self.subject.admin_evidence)
                self.assertEqual([], list((self.private / 'probe-v2').glob('*-evidence*.json')))
        def sent(outcome, code=None, origin=None):
            return changed(control={'outcome': outcome, 'code': code, 'origin': origin})

        for name, lines_for in (('delivered', sent('delivered')), ('refused', sent('refused', 29, 'broker')),
                                ('refused with -1', sent('refused', -1, 'broker')), ('a local error', sent('no_answer', -192, 'local')),
                                ('no report', sent('no_answer'))):
            with self.subTest(accepted_control=name):
                self.assertTrue(transfer('D01', lines_for, 'C3')[0])
        for name, lines_for in (
                ('no control', changed(control=None)),
                ('refused without a code', sent('refused', None, 'broker')),
                ('refused as local', sent('refused', 29, 'local')),
                ('delivered with a code', sent('delivered', 0)),
                ('delivered with an origin', sent('delivered', None, 'broker')),
                ('no answer from the broker', sent('no_answer', 29, 'broker')),
                ('a local code from the broker', sent('no_answer', -192, 'broker')),
                ('a local origin without a code', sent('no_answer', None, 'local')),
                ('a local code without an origin', sent('no_answer', -192)),
                ('refused with a local code', sent('refused', -192, 'broker')),
                ('refused with code -2', sent('refused', -2, 'broker')),
                ('refused with code 0', sent('refused', 0, 'broker')),
                ('a local error with a broker code', sent('no_answer', 29, 'local')),
                ('a local error with code -1', sent('no_answer', -1, 'local')),
                ('a text code', sent('refused', '29', 'broker')),
                ('a boolean code', sent('refused', True, 'broker')),
                ('an unknown outcome', sent('guessed')),
                ('an extra key', changed(control={'outcome': 'delivered', 'code': None, 'origin': None, 'host': 'synthetic'})),
                ('version 1', changed(schema_version=1))):
            with self.subTest(rejected_control=name):
                ok, directory, _ = transfer('D01', lines_for, 'C3')
                self.assertFalse(ok)
                self.assertEqual('v2_admin_record', json.loads((directory / 'v2-transfer-gap.json').read_text())['reason'])
        # A failed handler or cleanup still transfers, and marks the record so that the runner does not judge it.
        for key, value in (('handler_exit_code', 1), ('cleanup_completed', False), ('host_cleanup_completed', False), (None, None)):
            with self.subTest(failed=key):
                def lines_for(r, c, i, key=key, value=value):
                    captured = json.loads(c[len(v2.CAPTURE_MARKER):])
                    captured.update({key: value} if key else {})
                    return r, admin_line(i), v2.CAPTURE_MARKER + json.dumps(captured).encode() + b'\n'
                ok, _, record = transfer('D01', lines_for)
                self.assertEqual((True, key is None), (ok, record['capture_complete']))
        ok, directory, _ = transfer('B08', lambda r, c, i: (r, c))
        self.assertTrue(ok)
        self.assertFalse((directory / 'admin.json').exists())

    def d01_transfer(self, record, lines_for):
        """Transfer one D01 stage whose log is what lines_for returns. Returns (transferred, artifact directory)."""
        log, reg, cap = self.evidence(record)
        identity = registration(record['item'], record['configuration'], record['stage'], record['role'])
        log.write_bytes(b''.join(lines_for(v2.REGISTRATION_MARKER + reg + b'\n', v2.CAPTURE_MARKER + cap + b'\n', identity)))
        for manifest in (self.private / 'probe-v2').glob('*-evidence*.json'):
            manifest.unlink()
        directory = self.artifacts / record['job']
        if (directory / 'v2-transfer-gap.json').exists():
            (directory / 'v2-transfer-gap.json').unlink()
        self.subject.limit_evidence.clear()
        with patch.object(self.p, 'run', return_value=0):
            return self.subject.transfer(record), directory

    def test_d01_c3_has_the_limit_stage_with_the_producer_deadline(self):
        self.assertEqual((('action', 'probe', 900), ('limit', 'probe', 1980)), v2.stages('D01', 'C3'))
        for configuration in ('C0', 'C1', 'C2', 'C4', 'C5'):
            self.assertEqual(['action'], [stage for stage, _, _ in v2.stages('D01', configuration)], configuration)

    def test_limit_record_is_required_ordered_and_closed(self):
        record = self.record(stage='limit', item='D01', configuration='C3', role='probe')

        def line(document):
            return v2.LIMIT_MARKER + json.dumps(document).encode() + b'\n'

        def only(ended_by='error', count=2, change=lambda value: None):
            def lines(r, c, i):
                value = limit_document(i, ended_by, count)
                change(value)
                return r, line(value), c
            return lines

        def sized(size):
            def lines(r, c, i):
                encoded = json.dumps(limit_document(i)).encode()
                return r, v2.LIMIT_MARKER + encoded + b' ' * (size - len(encoded)) + b'\n', c
            return lines

        for name, lines_for in (('error', only()), ('maximum', only('maximum', 133)), ('time', only('time', 4)),
                                ('incomplete', only('incomplete', 3, lambda v: v['creates'][-1].update(result='incomplete'))),
                                ('incomplete after a create', only('incomplete', 3)),
                                ('incomplete without a client', only('incomplete', 0)),
                                ('a reason of 1024 bytes', only(change=lambda v: v['error'].update(reason='r' * 1024))),
                                ('65536 bytes', sized(65536))):
            with self.subTest(accepted=name):
                ok, directory = self.d01_transfer(record, lines_for)
                self.assertTrue(ok)
                document, captured = self.subject.limit_evidence[record['job']]
                self.assertEqual(('probe_v2_limit', 5), (document['mode'], len(captured['repeats'])))
                self.assertFalse((directory / 'limit.json').exists())

        def create(index, **values):
            return lambda v: v['creates'][index].update(values)

        def faulty():
            yield 'no line', lambda r, c, i: (r, c)
            yield 'two lines', lambda r, c, i: (r, line(limit_document(i)), line(limit_document(i)), c)
            yield 'after the capture', lambda r, c, i: (r, c, line(limit_document(i)))
            yield 'before the registration', lambda r, c, i: (line(limit_document(i)), r, c)
            yield 'another pod', only(change=lambda v: v.update(pod_uid='other-pod'))
            yield 'an extra key', only(change=lambda v: v.update(host='synthetic'))
            yield 'wrong schema version', only(change=lambda v: v.update(schema_version=2))
            yield 'wrong maximum', only(change=lambda v: v.update(maximum=134))
            yield 'wrong window', only(change=lambda v: v.update(window_ms=1740000))
            yield 'wrong timeout', only(change=lambda v: v.update(request_timeout_ms=30000))
            yield 'unknown end', only(change=lambda v: v.update(ended_by='stopped'))
            yield 'maximum with 132', only('maximum', 132)
            yield '134 creates', only('time', 134)
            yield 'no error for error', only(change=lambda v: v.update(error=None))
            yield 'an error for time', only('time', 2, lambda v: v.update(error={'code': 1, 'origin': 'local', 'reason': ''}))
            yield 'a gap in number', only(change=create(1, number=3))
            yield 'a created entry after an error entry', only('time', 3, create(1, result='error'))
            yield 'a text time', only(change=create(0, started_ms='1'))
            yield 'a text end time', only(change=create(0, ended_ms='1'))
            yield 'another mode', only(change=lambda v: v.update(mode='probe_v2_admin'))
            yield 'not synthetic', only(change=lambda v: v.update(synthetic=False))
            yield 'a reason that is not text', only(change=lambda v: v['error'].update(reason=['r']))
            yield 'an extra error key', only(change=lambda v: v['error'].update(topic='synthetic'))
            yield 'creates that are not a list', only('incomplete', 0, lambda v: v.update(creates={}))
            yield 'a boolean number', only(change=create(0, number=True))
            yield 'a float constant', only(change=lambda v: v.update(maximum=133.0))
            yield 'a float schema version', only(change=lambda v: v.update(schema_version=1.0))
            yield 'an extra create key', only(change=create(0, topic='synthetic'))
            yield 'a text code', only(change=lambda v: v['error'].update(code='44'))
            yield 'an unknown origin', only(change=lambda v: v['error'].update(origin='construction'))
            yield 'a reason of 1025 bytes', only(change=lambda v: v['error'].update(reason='r' * 1025))
            for ended_by in ('time', 'incomplete'):
                yield ended_by + ' with a last error', only(ended_by, 3, create(-1, result='error'))
            yield 'maximum with a last error', only('maximum', 133, create(-1, result='error'))
            for ended_by, count in (('time', 3), ('maximum', 133)):
                yield ended_by + ' with a last incomplete', only(ended_by, count, create(-1, result='incomplete'))
            for result in ('created', 'incomplete'):
                yield 'error with a last ' + result, only(change=create(-1, result=result))
            for ended_by in ('error', 'maximum', 'time'):
                yield ended_by + ' without creates', only(ended_by, 2, lambda v: v.update(creates=[]))
            yield 'not JSON', lambda r, c, i: (r, v2.LIMIT_MARKER + b'{\n', c)
            yield '65537 bytes', sized(65537)

        for name, lines_for in faulty():
            with self.subTest(rejected=name):
                ok, directory = self.d01_transfer(record, lines_for)
                self.assertFalse(ok)
                self.assertEqual('v2_limit_record', json.loads((directory / 'v2-transfer-gap.json').read_text())['reason'])
                self.assertEqual({}, self.subject.limit_evidence)
                self.assertEqual([], list((self.private / 'probe-v2').glob('*-evidence*.json')))

    def test_d01_reports_hide_the_namespace(self):
        ephemeral = self.p.read('ephemeral-output.json')
        ephemeral['eventhubs']['value']['namespace_name'] = 'pwprivate'
        self.write(self.private / 'ephemeral-output.json', ephemeral)
        reason = 'refused by pwprivate and PwPrivate.servicebus.windows.net'
        masked = 'refused by <namespace> and <namespace>.servicebus.windows.net'

        def lines(r, c, i):
            captured = json.loads(c[len(v2.CAPTURE_MARKER):])
            row = {'code': 44, 'is_fatal': False, 'origin': 'broker', 'reason': reason, 'observed_elapsed_ms': 1, 'sequence': 1}
            captured['repeats'][0].update(error=row, client_errors=[row])
            log = (f"probe_v2_client_log scenario_id={i['scenario_id']} run_id={RUN} "
                   f"configuration_id={i['configuration_id']} stage={i['stage']} repeat=1 FAIL {reason}\n").encode()
            if i['scenario_id'] == 'A05':
                extra = v2.CONNECTION_MARKER + json.dumps({
                    **i, 'schema_version': 1, 'mode': 'probe_v2_connection', 'port': 9093, 'resolution': 'failed',
                    'address_count': 0, 'attempts': []}).encode() + b'\n'
            elif i['stage'] == 'limit':
                extra = v2.LIMIT_MARKER + json.dumps({**limit_document(i), 'error': {
                    'code': 44, 'origin': 'broker', 'reason': reason}}).encode() + b'\n'
            else:
                extra = admin_line(i)
            return r, extra, log, v2.CAPTURE_MARKER + json.dumps(captured).encode() + b'\n'

        # A05 reports stay as they are.
        for item, stage, configuration, role, expected in (
                ('D01', 'limit', 'C3', 'probe', masked), ('D01', 'action', 'C3', 'probe', masked),
                ('A05', 'action', 'C0', 'loadgen', reason)):
            with self.subTest(item=item, stage=stage):
                record = self.record(stage=stage, item=item, configuration=configuration, role=role)
                printed = io.StringIO()
                with contextlib.redirect_stdout(printed), contextlib.redirect_stderr(printed):
                    ok, directory = self.d01_transfer(record, lines)
                self.assertTrue(ok)
                self.assertNotIn('pwprivate', printed.getvalue().lower())
                self.assertFalse((directory / 'limit.json').exists())
                report = (directory / 'client-report.json').read_text()
                self.assertEqual(item == 'A05', 'pwprivate' in report.lower())
                first = json.loads(report)['repeats'][0]
                self.assertEqual((expected, expected, ['FAIL ' + expected]),
                                 (first['error']['reason'], first['client_errors'][0]['reason'], first['log_lines']))

    def test_d01_has_a_client_report(self):
        def lines(r, c, i):
            extra = b''
            if i['stage'] == 'limit':
                extra = v2.LIMIT_MARKER + json.dumps(limit_document(i)).encode() + b'\n'
            if i['stage'] == 'action' and i['scenario_id'] == 'D01':
                extra = admin_line(i)
            return r, extra, c

        for stage in ('action', 'limit'):
            with self.subTest(stage=stage):
                record = self.record(stage=stage, item='D01', configuration='C3', role='probe')
                ok, directory = self.d01_transfer(record, lines)
                self.assertTrue(ok)
                report = json.loads((directory / 'client-report.json').read_text())
                self.assertEqual({'schema_version', 'mode', 'synthetic', 'run_id', 'scenario_id', 'configuration_id',
                                  'source_commit', 'job_name', 'repeats'}, set(report))
                self.assertEqual(('probe_v2_client_report', 'D01', record['job'], 5),
                                 (report['mode'], report['scenario_id'], report['job_name'], len(report['repeats'])))
        other = self.record(item='F06', configuration='C0')
        ok, directory = self.d01_transfer(other, lines)
        self.assertTrue(ok)
        self.assertFalse((directory / 'client-report.json').exists())
        record = self.record(stage='limit', item='D01', configuration='C3', role='probe')
        (self.artifacts / record['job'] / 'client-report.json').unlink()
        (self.artifacts / record['job'] / 'client-report.json').mkdir()
        ok, _ = self.d01_transfer(record, lines)
        self.assertFalse(ok)

    def test_d01_and_d03_run_through_the_namespace_runner(self):
        self.network_phase(('D01', 'D03'))
        calls = []

        class Runner:
            def __init__(self, probe):
                calls.append(probe)

            def run(self, items, end):
                calls.append((items, end - time.monotonic()))
                return 7

        with patch.object(v2, 'sibling', return_value=SimpleNamespace(NamespaceBatch=Runner)), \
             patch.object(self.subject, 'scope') as scope:
            self.assertEqual(7, self.subject.run_batch())
        scope.assert_not_called()
        self.assertIs(self.subject, calls[0])
        self.assertEqual(['D01', 'D03'], calls[1][0])
        self.assertTrue(14300 < calls[1][1] <= 14400)
        self.assertEqual(['A05', 'A06'], self.p.state()['not_selected'])

    def test_d01_and_d03_complete_on_a_run_that_made_no_folder_before(self):
        """The real run_batch, NamespaceBatch and run_stage in one run. Only the commands are faked."""
        self.network_phase(('D01', 'D03'))
        ephemeral = self.p.read('ephemeral-output.json')
        ephemeral['probe_v2_role_scope']['value']['namespace_id'] = (
            '/subscriptions/11111111-2222-3333-4444-555555555555/resourceGroups/synthetic/providers'
            '/Microsoft.EventHub/namespaces/synthetic')
        scope = ephemeral['probe_v2_role_scope']['value']
        scope['assignments']['probe_namespace_owner'] = {
            'service_account': 'probe', 'role_definition_name': 'Azure Event Hubs Data Owner',
            'scope': scope['namespace_id'], 'principal_id': scope['accounts']['probe']['principal_id']}
        self.write(self.private / 'ephemeral-output.json', ephemeral)
        self.assertFalse((self.private / 'probe-v2').exists())
        batch = module('namespace_batch_route', REPO / 'infra/scripts/phase/namespace_batch.py')
        hubs = {'document-events': 32, 'document-state': 32, 'document-events-dlq': 4}
        applied, unwritable, modes = [], [], []

        def account(configuration):
            return 'loadgen' if configuration in ('C0', 'C1', 'C2') else 'probe'

        def command(args, _seconds, output=None, maximum=None):
            if output is not None and not output.parent.is_dir():
                unwritable.append(output.name)
                return 1
            job = applied[-1] if applied else None
            if args[0] == 'az':
                self.write(output, [{'name': name, 'partitions': count} for name, count in hubs.items()])
            elif args[0] == 'helm':
                values = json.loads(Path(args[-1]).read_text())
                name = v2.job_name(RUN, 'D01', values['configuration_id'], 'action')
                output.write_text(f'kind: Job\n  name: "{name}"\n  activeDeadlineSeconds: 900\n')
            elif args[1] == 'apply':
                modes.append(stat.S_IMODE((self.private / 'probe-v2').stat().st_mode) if (self.private / 'probe-v2').is_dir() else None)
                applied.append(('C2', 'C5', 'C3', 'C4', 'C0', 'C1')[len(applied)])
            elif args[1:3] == ['get', 'job']:
                self.write(output, {'status': {'conditions': [{'type': 'Complete', 'status': 'True'}]}})
            elif args[1:3] == ['get', 'pods']:
                self.write(output, {'items': [pod(self.record(item='D01', configuration=job, role=account(job)))]})
            elif args[1] == 'logs':
                identity = registration('D01', job, account=account(job))
                document = capture(identity)
                for slot in document['repeats']:
                    slot.update(terminal=True, result='error', error={
                        'code': -165, 'is_fatal': False, 'origin': 'local', 'reason': 'synthetic', 'observed_elapsed_ms': 1, 'sequence': 1})
                output.write_bytes(v2.REGISTRATION_MARKER + json.dumps(identity).encode() + b'\n' + admin_line(identity)
                                   + v2.CAPTURE_MARKER + json.dumps(document).encode() + b'\n')
            return 0

        def send(_self, method, name, body=None):
            if method == 'delete':
                hubs.pop(name, None)
                return 0, b'', ''
            count = json.loads(body)['properties']['partitionCount']
            if sum(hubs.values()) + count > 200:
                return 1, b'', 'ERROR: Forbidden({"error":{"code":"X","message":"m"}})'
            hubs[name] = count
            return 0, json.dumps({'name': name, 'properties': {'partitionCount': count}}).encode(), ''

        with patch.object(v2, 'sibling', return_value=batch), patch.object(batch.NamespaceBatch, 'send', send), \
             patch.object(self.p, 'run', side_effect=command), patch.object(self.p, 'sleep'):
            code = self.subject.run_batch()
        self.assertEqual([], unwritable)
        self.assertEqual(['C2', 'C5', 'C3', 'C4', 'C0', 'C1'], applied)
        self.assertEqual([0o700] * 6, modes)
        self.assertEqual([('complete', 0, 0, True)] * 6,
                         [tuple(record[k] for k in ('outcome', 'wait', 'collect', 'capture_complete')) for record in self.p.state()['modes']])
        for name in ('d01-outcome.json', 'd03-outcome.json'):
            outcome = json.loads((self.artifacts / name).read_text())
            self.assertEqual((True, []), (outcome['complete'], outcome['reasons']))
        self.assertEqual(0, code)
        self.assertEqual({f'{RUN}-d01-c{n}-action-pods.json' for n in range(6)},
                         {path.name for path in (self.private / 'probe-v2').glob('*-pods.json')})

    def test_no_job_starts_when_the_private_folder_cannot_be_made(self):
        (self.private / 'probe-v2').write_text('a file in the place of the folder')
        with patch.object(self.p, 'run', side_effect=self.fake):
            result = self.subject.run_stage('B08', 'C0', 'action', 'loadgen', 1980, time.monotonic() + 2100)
        self.assertEqual(('unknown', None), (result['outcome'], result['apply']))
        self.assertEqual([], self.calls)
        self.assertFalse(self.p.state()['safety_stop'])
        with patch.object(self.p, 'run', side_effect=self.fake):
            later = self.subject.run_stage('B08', 'C0', 'action', 'loadgen', 1980, time.monotonic() + 2100, 'start_cap')
        self.assertEqual(('not_attempted', 'start_cap'), (later['outcome'], later['reason']))
        self.assertEqual([], self.calls)

    def test_probe_batch_3_frozen_selection_is_checked_again(self):
        frozen = {'scenario': 'probe-batch-3', 'run_kind': 'smoke', 'items': ['A05'], 'probe_v2_selection': 'A05'}
        with patch.dict(v2.BATCHES['probe-batch-3'], batch_3_rows('A05', 'D01')):
            self.assertEqual(('smoke', (('A05', 'C0'), ('A05', 'C1'))), self.subject.selection(frozen))
            for change in ({'run_kind': 'unknown'}, {'capture_authentication_metadata': True}, {'test_handler_refresh_path': True},
                           {'test_native_authentication': True}, {'items': ['A05', 'D01'], 'probe_v2_selection': 'A05,D01'},
                           {'items': ['D01']}):
                with self.subTest(change=change), self.assertRaisesRegex(ValueError, 'v2_smoke_selection'):
                    self.subject.selection({**frozen, **change})
            for kind in ('smoke', 'batch'):
                self.assertEqual((kind, ()), self.subject.selection(
                    {**frozen, 'run_kind': kind, 'items': ['D03'], 'probe_v2_selection': 'D03'}))
        with patch.dict(v2.BATCHES['probe-batch-3'], {'A05': {}}), self.assertRaisesRegex(ValueError, 'v2_smoke_selection'):
            self.subject.selection(frozen)

    def test_access_gap_or_mismatch_blocks_every_f06_client_but_keeps_judges(self):
        self.batch_phase(('F06',))
        for status, reason in [('incomplete', 'permission_evidence_incomplete'), ('mismatch', 'permission_configuration_mismatch')]:
            self.write(self.artifacts / 'phase-status.json', dict(self.state, modes=[]))
            def audit(_deadline):
                state = self.p.state(); state['permission_audit'] = {'status': status}; self.p.save_state(state)
                return status
            with patch.object(self.subject, 'scope', return_value=True), patch.object(self.subject, 'collect_access', side_effect=audit) as collector, patch.object(self.subject, 'run_stage', wraps=self.subject.run_stage) as runner, patch.object(self.p, 'run', side_effect=self.fake), patch.object(self.subject, 'candidate', return_value=False):
                self.assertEqual(1, self.subject.run_batch())
            clients = [r for r in self.p.state()['modes'] if r['stage'] != 'judge']
            self.assertEqual(21, len(clients))
            self.assertTrue(all(r['outcome'] == 'not_attempted' and r['reason'] == reason for r in clients))
            self.assertEqual(1, collector.call_count)

    def test_f06_reservation_starts_after_permission_audit(self):
        self.batch_phase(('F06',))
        phase_data = self.p.read('phase.json')
        phase_data['batch_started_monotonic'] = 1000.0
        self.write(self.private / 'phase.json', phase_data)
        clock = [1000.0]
        first_f06_deadline = []

        def audit(_deadline):
            clock[0] += 300
            state = self.p.state()
            state['permission_audit'] = {'status': 'complete'}
            self.p.save_state(state)
            return 'complete'

        def run_stage(item, configuration, stage, role, seconds, deadline, skip):
            if item == 'F06' and configuration == 'C0' and not first_f06_deadline:
                first_f06_deadline.append(deadline)
            record = self.record(stage, item, configuration, role)
            state = self.p.state(); state['modes'].append(record); self.p.save_state(state)
            return record

        with patch.object(self.p, 'start_batch_clock', return_value=True), \
             patch.object(v2.time, 'monotonic', side_effect=lambda: clock[0]), \
             patch.object(self.subject, 'scope', return_value=True), \
             patch.object(self.p, 'admission_allowed', return_value=True), \
             patch.object(self.subject, 'collect_access', side_effect=audit), \
             patch.object(self.subject, 'run_stage', side_effect=run_stage), \
             patch.object(self.subject, 'transfer', return_value=True), \
             patch.object(self.subject, 'candidate', return_value=True), \
             patch.object(self.subject, 'access_admission', return_value=True):
            self.assertEqual(0, self.subject.run_batch())
        expected_reservation = sum(seconds + 120 for _, _, seconds in v2.stages('F06', 'C0'))
        self.assertEqual([1300.0 + expected_reservation], first_f06_deadline)

    def run_admission_fixture(self, skipped_helper=False, missing_capture=False):
        def run_stage(item, configuration, stage, role, seconds, deadline, skip):
            record = self.record(stage, item, configuration, role)
            state = self.p.state(); state['modes'].append(record); self.p.save_state(state)
            if stage != 'judge':
                log, reg, cap = self.evidence(record)
                document = json.loads(cap)
                for slot in document['repeats']:
                    slot['admission'] = 'required'
                    slot['client_id'] = record['job'] + '-pod-r' + str(slot['repeat'])
                if (item, configuration, stage) == ('B08', 'C0', 'read'):
                    if skipped_helper:
                        document['repeats'][0]['admission'] = 'not_applicable_no_delivery'
                        document['repeats'][0]['client_id'] = None
                    if missing_capture:
                        log.write_bytes(v2.REGISTRATION_MARKER + reg + b'\n')
                        return record
                log.write_bytes(v2.REGISTRATION_MARKER + reg + b'\n' + v2.CAPTURE_MARKER + json.dumps(document).encode() + b'\n')
            return record
        def candidate_ok(record, deadline):
            state = self.p.state(); state.setdefault('candidates', []).append({'item': record['item'], 'configuration': record['configuration'], 'accepted': True, 'smoke_valid': True}); self.p.save_state(state); return True
        with patch.object(self.subject, 'scope', return_value=True), patch.object(self.p, 'admission_allowed', return_value=True), \
             patch.object(self.subject, 'run_stage', side_effect=run_stage), patch.object(self.p, 'run', side_effect=self.fake), \
             patch.object(self.subject, 'candidate', side_effect=candidate_ok):
            self.assertEqual(1 if missing_capture else 0, self.subject.run_batch())
        return json.loads((self.artifacts / 'probe-v2-smoke.json').read_text())

    def test_all_required_transported_slots_report_165_admissions(self):
        report = self.run_admission_fixture()
        self.assertEqual(165, report['admitted_client_slots'])
        self.assertEqual(165, report['maximum_clients'])
        actors = [r for r in self.p.state()['modes'] if r['stage'] != 'judge']
        self.assertEqual(33, len(actors))
        self.assertTrue(all(r['admitted_client_slots'] == 5 and r['capture_complete'] for r in actors))

    def test_skipped_helper_reduces_admissions_without_changing_maximum(self):
        report = self.run_admission_fixture(skipped_helper=True)
        self.assertEqual(164, report['admitted_client_slots'])
        self.assertEqual(165, report['maximum_clients'])
        helper = next(r for r in self.p.state()['modes'] if r['job'] == v2.job_name(RUN, 'B08', 'C0', 'read'))
        self.assertEqual(4, helper['admitted_client_slots'])

    def test_missing_capture_leaves_admitted_slot_total_null(self):
        report = self.run_admission_fixture(missing_capture=True)
        self.assertIsNone(report['admitted_client_slots'])
        self.assertEqual(165, report['maximum_clients'])
        self.assertFalse(report['evidence_passed'])

    def test_admission_exhaustion_records_every_stage_without_execution(self):
        with patch.object(self.subject, 'scope', return_value=True), patch.object(self.p, 'admission_allowed', return_value=False), patch.object(self.p, 'run', side_effect=AssertionError('no command')):
            self.assertEqual(1, self.subject.run_batch())
        records = self.p.state()['modes']
        self.assertEqual(49, len(records))
        self.assertTrue(all(r['outcome'] == 'not_attempted' and r['reason'] == 'start_cap' for r in records))
        self.assertEqual(16, len(self.p.state()['candidates']))


if __name__ == '__main__':
    unittest.main()
