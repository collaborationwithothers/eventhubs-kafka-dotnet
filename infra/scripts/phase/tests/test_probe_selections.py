"""Exercise every probe selection with synthetic services and real phase files."""
from collections import Counter
import contextlib
import copy
import hashlib
import io
import itertools
import json
import os
from pathlib import Path
import struct
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import test_batch_live
import test_phase as fixture
import test_probe_v2 as transport
import test_probe_v2_access as access

phase = fixture.phase
FIRST, SECOND, THIRD = 'probe-batch', 'probe-batch-2', 'probe-batch-3'
ITEMS = {FIRST: ('B01', 'B03', 'B05', 'C08', 'C12', 'F04'),
         SECOND: ('B08', 'E01', 'F06'), THIRD: ('A05', 'A06', 'D01', 'D03')}
CONTROLS = 'authentication-controls'
DEFAULT = (False, False, False)


def selections():
    for kind in ('smoke', 'batch'):
        for batch in (FIRST, SECOND):
            yield batch, kind, 'all', *DEFAULT
            if batch == SECOND and kind == 'smoke':
                for refresh, native in ((False, False), (True, False), (False, True)):
                    yield batch, kind, CONTROLS, True, refresh, native
            else:
                for size in range(1, len(ITEMS[batch]) + 1):
                    for subset in itertools.combinations(ITEMS[batch], size):
                        yield batch, kind, ','.join(subset), *DEFAULT
        for selector in ('A05', 'A06', 'A05,A06', 'D01', 'D03', 'D01,D03'):
            yield THIRD, kind, selector, *DEFAULT


def expected_jobs(items, controls, native):
    if 'F04' in items:
        yield 'F04', 'C2', 'single-action-seed'
    normal = 'action read judge'
    pair = 'single-action single-action-judge'
    for item, numbers, stages in (
            ('B01', range(2), pair), ('B03', range(1, 5), pair), ('B05', [1], pair),
            ('C08', range(2), pair), ('C12', [1, 2], pair), ('F04', range(5), pair),
            ('B08', range(2), normal), ('E01', range(2), 'seed seedread action read judge'),
            ('F06', range(6), normal), ('F06', range(6, 9), 'seed action judge'),
            ('F06', range(9, 12), 'action judge'),
            ('A05', range(3), normal), ('A06', range(2), normal), ('D01', (2, 5, 3, 4, 0, 1), 'action')):
        if item not in items:
            continue
        for number in numbers:
            if controls and number not in (6, 9):
                continue
            for stage in stages.split():
                yield item, f'C{number}', stage
            if native and number == 6:
                for stage in ('nativejwt', 'nativeimds', 'nativeimdsnode'):
                    yield item, 'C6', stage


class FirstMixin:
    batch_name = fixture.PhaseTests.batch_name

    def first(self, args):
        lifecycle = ['bash', 'infra/scripts/lifecycle/lifecycle.sh']
        if args[:5] == ['helm', 'template', 'parchwell', 'charts/parchwell', '--values']:
            self.require(not getattr(self, 'pending', []), 'unfinished first-batch command sequence')
            values = json.loads(Path(args[5]).read_bytes())
            runtime = values['runtime']
            item, config, mode = values['scenario_id'], values['configuration_id'], runtime['mode']
            self.require(runtime['run_id'] == self.run_id and runtime['image_smoke'] is (self.kind == 'smoke'),
                         'unexpected first-batch run identity')
            job = self.batch_name(mode, item, config)
            deadline = fixture.BATCH_DEADLINES[mode]
            self.current = (item, config, mode)
            self.manifest = f'kind: Job\nmetadata:\n  name: "{job}"\nspec:\n  activeDeadlineSeconds: {deadline}\n'
            self.pending = ['apply', 'wait-job', 'collect-job']
            if self.kind == 'batch':
                if mode == 'single-action-seed':
                    self.pending.append('create')
                elif mode == 'single-action-judge':
                    if item == 'F04':
                        self.require(runtime['seed_receipt_configmap'] == self.seed_map, 'missing seed transfer')
                    self.pending.extend(['show', 'download', 'show', 'download'])
            return self.manifest

        self.require(bool(getattr(self, 'pending', [])), 'unexpected first-batch command')
        operation = self.pending.pop(0)
        item, config, mode = self.current
        job = self.batch_name(mode, item, config)
        if operation == 'apply':
            self.require(args[:3] == ['kubectl', 'apply', '-f'] and Path(args[3]).read_text() == self.manifest,
                         f'expected apply of {job}')
            self.jobs.append(self.current)
        elif operation == 'wait-job':
            self.require(args == lifecycle + ['wait-job', job, str(fixture.BATCH_DEADLINES[mode])],
                         f'expected wait for {job}')
        elif operation == 'collect-job':
            self.require(args == lifecycle + ['collect-job', job], f'expected collection of {job}')
            # Reuse only the synthetic collector, after the corresponding Job finished.
            self.fake = fixture.ScriptedCommands()
            if self.kind == 'batch' and mode == 'single-action-seed':
                test_batch_live.BatchLiveTests.seed_artifacts(self)
            self.require(self.fake(phase.Phase(), args, 210) == 0, f'failed collection of {job}')
        elif operation == 'create':
            self.require(args[:3] == ['kubectl', 'create', '-f'], 'expected seed transfer')
            document = json.loads(Path(args[3]).read_bytes())
            self.seed_map = document['metadata']['name']
            self.require(document['kind'] == 'ConfigMap' and self.seed_map == self.run_id + '-f04-seed-receipt'
                         and all(json.loads(document['data'][key])['job_name'] == job
                                 for key in ('receipt.json', 'pod.json')), 'invalid seed transfer')
        else:
            self.require(args[:4] == ['az', 'storage', 'blob', operation], f'expected blob {operation}')
            candidate = len(self.pending) >= 2
            filename = 'candidate.json' if candidate else 'judge-completion.json'
            self.require(args[args.index('--name') + 1] == f'{self.run_id}/single-action/{item}/{config}/{filename}',
                         f'expected {item}/{config}/{filename}')
            builder = (test_batch_live.BatchLiveTests.literal_candidate if candidate
                       else test_batch_live.BatchLiveTests.literal_receipt)
            content = json.dumps(builder(self, item, config)).encode()
            if operation == 'show':
                return {'etag': 'synthetic', 'contentLength': len(content)}
            return self.write_output(Path(args[args.index('--file') + 1]), content)


class LaterMixin:
    def setup_later(self):
        self.hubs = {'document-events': 32, 'document-state': 32, 'document-events-dlq': 4}
        self.policy, self.policy_events, self.dns_calls = None, [], 0
        self.maps, self.blobs = set(), {}
        self.changes = []
        self.pending = []
        accounts = {name: {k: row[k] for k in ('name', 'client_id', 'subject')}
                    for name, row in transport.ACCOUNTS.items()}
        deployed = {'namespace_id': access.NS, 'topics': access.BINDING['targets'], 'assignments': {},
                    'probe_namespace_data_roles': bool({'E01', 'F06'}.intersection(self.items)),
                    'accounts': {name: {'client_id': row['client_id'],
                                        'principal_id': access.BINDING['principals'].get(name, row['principal_id'])}
                                 for name, row in transport.ACCOUNTS.items()}}
        if 'D01' in self.items:
            deployed['assignments'] = {'probe_namespace_owner': {
                'service_account': 'probe', 'role_definition_name': 'Azure Event Hubs Data Owner',
                'scope': access.NS, 'principal_id': deployed['accounts']['probe']['principal_id']}}
        hubs = {**fixture.EPHEMERAL['eventhubs']['value'], 'namespace_name': 'synthetic-ns',
                'bootstrap_servers': 'synthetic-ns.servicebus.windows.net:9093'}
        ephemeral = {**fixture.EPHEMERAL, 'eventhubs': {'value': hubs}, 'probe_v2_role_scope': {'value': deployed}}
        cluster = {'workload_identity': {'value': {'service_accounts': accounts}}}
        for name, value in [('cluster-output.json', cluster), ('ephemeral-output.json', ephemeral)]:
            self.require(self.write_output(self.private / name, json.dumps(value).encode()) == 0, name)

    def dns(self, request, timeout):
        self.require('A06' in self.items and request.full_url == 'https://cloudflare-dns.com/dns-query',
                     'unexpected DNS lookup')
        self.dns_calls += 1
        # Echo the transaction ID and question, followed by one public IPv4 answer.
        header = request.data[:2] + struct.pack('!5H', 0x8180, 1, 1, 0, 0)
        answer = struct.pack('!HHHIH4B', 0xc00c, 1, 1, 60, 4, 8, 8, 8, 8)
        return io.BytesIO(header + request.data[12:] + answer)

    def process(self, args, *pos, **kwargs):
        self.require(args[:3] == ['az', 'rest', '--method']
                     and args[3] in ('delete', 'put'), 'unexpected direct process')
        name = args[5].split('?')[0].rsplit('/', 1)[1]
        self.require(('D01' in self.items and name == 'd01-partitions') or
                     ('D03' in self.items and name in [f'd03-r{number}-{suffix}' for number in range(1, 6 if self.kind == 'batch' else 2)
                                                       for suffix in 'abc']), 'unexpected namespace target')
        self.changes.append((args[3], name))
        code = 0
        if args[3] == 'delete':
            self.hubs.pop(name, None)
        else:
            count = json.loads(args[args.index('--body') + 1])['properties']['partitionCount']
            if sum(self.hubs.values()) + count > 200:
                kwargs['stderr'].write(b'ERROR: Forbidden({"error":{"code":"X","message":"m"}})')
                code = 1
            else:
                self.hubs[name] = count
                kwargs['stdout'].write(json.dumps({'name': name, 'properties': {'partitionCount': count}}).encode())
        return SimpleNamespace(wait=lambda timeout: code)

    def audit_command(self):
        saved = json.loads((self.private / 'phase.json').read_bytes())
        scope = json.loads((self.private / 'ephemeral-output.json').read_bytes())['probe_v2_role_scope']['value']
        identities = json.loads((self.private / 'persistent-output.json').read_bytes())['workload_identities']['value']
        principals = {a: scope['accounts'][a]['principal_id'] for a in access.audit.ACCOUNTS}
        self.require(all(identities[a]['principal_id'] == pid for a, pid in principals.items()), 'audit identity')
        binding = {'run_id': saved['run_id'], 'source_commit': saved['source_commit'], 'principals': principals,
                   'namespace_id': scope['namespace_id'], 'targets': scope['topics']}
        envelope, projection = access.audit.collect(binding, access.Reader(), wall_clock=iter((1000, 2000)).__next__)
        self.require(json.loads(projection)['status'] == 'complete', 'incomplete synthetic projection')
        return (self.write_output(self.private / 'probe-v2/access-check.json', access.audit.encoded(envelope))
                or self.write_output(self.artifacts / 'probe-v2-access-check.json', projection))

    def judge_blobs(self, item, config, job):
        candidate = transport.candidate(item, config)
        candidate.update(run_id=self.run_id)
        if self.kind == 'batch':
            candidate['diagnostics'] = ['full_experiment']
            if item == 'F06':
                projection = (self.artifacts / 'probe-v2-access-check.json').read_bytes()
                candidate['diagnostics'].append('permission_audit_sha256:' + hashlib.sha256(projection).hexdigest())
            final = {'A05': 'C2', 'A06': 'C1', 'B08': 'C1', 'E01': 'C1', 'F06': 'C11'}
            if config == final[item]:
                labels = {'A05': ('H_blocked_path', 'H_port_9092'), 'A06': ('H_tcp_open', 'H_kafka_refused'),
                          'B08': ('H_partition',), 'E01': ('H_transport',),
                          'F06': ('H_positive_scope', 'H_negative_surface')}
                candidate['item_assessment'] = {'verdict': 'confirmed', 'reason': None,
                                                'hypotheses': dict.fromkeys(labels[item], 'holds')}
        prefix = f'{self.run_id}/single-action-v2/{item}/{config}/'
        raw = json.dumps(candidate).encode()
        receipt = {'schema_version': 2, 'mode': 'single-action-v2-judge', 'run_id': self.run_id,
                   'source_commit': transport.SHA, 'scenario_id': item, 'configuration_id': config, 'job_name': job,
                   'pod_name': job + '-pod', 'pod_uid': 'synthetic-pod-uid', 'handler_exit_code': 0,
                   'cleanup_completed': True, 'candidate_name': prefix + 'candidate.json',
                   'candidate_sha256': hashlib.sha256(raw).hexdigest()}
        self.blobs[prefix + 'candidate.json'] = raw
        self.blobs[prefix + 'judge-completion.json'] = json.dumps(receipt).encode()

    def actor_log(self):
        item, config, stage = self.jobs[-1]
        if stage == 'judge':
            return b'synthetic judge\n'
        identity = transport.registration(item, config, stage, self.actor['role'])
        job = self.actor['job']
        identity.update(run_id=self.run_id, job_name=job, pod_name=job + '-pod')
        capture = transport.capture(identity)
        log = b'PARCHWELL_PROBE_V2_REGISTRATION ' + json.dumps(identity).encode() + b'\n'
        for slot in capture['repeats']:
            slot.update(admission='required', terminal=True, result='success')
            if item == 'A06' and stage == 'action':
                slot['client_error_totals'] = []
            if item == 'D01':
                slot.update(result='error', error={'code': -165, 'is_fatal': False, 'origin': 'local',
                                                   'reason': 'synthetic', 'observed_elapsed_ms': 1, 'sequence': 1})
        if item == 'D01':
            log += transport.admin_line(identity)
        if item in ('A05', 'A06') and stage == 'action':
            connection = {**identity, 'schema_version': 1, 'mode': 'probe_v2_connection',
                          'port': 9092 if (item, config) == ('A05', 'C2') else 9093,
                          'resolution': 'failed', 'address_count': 0, 'attempts': []}
            log += b'PARCHWELL_PROBE_V2_CONNECTION ' + json.dumps(connection).encode() + b'\n'
        return log + b'PARCHWELL_PROBE_V2_CAPTURE ' + json.dumps(capture).encode() + b'\n'

    def render_later(self, path):
        self.require(not self.pending and not self.blobs, 'unfinished previous Job')
        values = json.loads(path.read_bytes())
        item, config, runtime = values['scenario_id'], values['configuration_id'], values['runtime']
        stage = runtime['stage']
        if item != 'D01':
            self.require(self.run_id + '-v2-role-scope' in self.maps, 'missing role scope')
        if item == 'F06' and self.kind == 'batch':
            self.require(self.run_id + '-v2-access-check' in self.maps, 'missing access check')
        if (item, config, stage) == ('A06', 'C1', 'action'):
            self.require(runtime.get('public_bootstrap_ip') == '8.8.8.8', 'resolved address missing')
        self.pending = ['apply', 'wait', 'pods', 'logs']
        if stage != 'judge':
            self.pending.extend(['evidence', 'evidence-1', 'evidence-2', 'evidence-3'])
        name = f"{runtime['run_id']}-{item.lower()}-{config.lower()}-{stage}"
        seconds = 900
        if stage == 'judge':
            seconds = 120
        elif stage == 'seed' or (stage == 'action' and item != 'D01' and not (item == 'F06' and int(config[1:]) >= 6)):
            seconds = 1980
        self.rendered = (item, config, stage, runtime['action_role'], name)
        return f'kind: Job\nmetadata:\n  name: "{name}"\nspec:\n  activeDeadlineSeconds: {seconds}\n'

    def expect(self, operation):
        self.require(bool(self.pending) and self.pending.pop(0) == operation, f'unexpected {operation}')

    def later(self, args):
        if args[:4] == ['az', 'eventhubs', 'eventhub', 'list']:
            return [{'name': name, 'partitions': count} for name, count in self.hubs.items()]
        if args[:3] == ['az', 'storage', 'blob'] and args[3] in ('show', 'download'):
            key = args[args.index('--name') + 1]
            self.require(key in self.blobs, 'unavailable judge blob ' + key)
            if args[3] == 'show':
                return {'contentLength': len(self.blobs[key]), 'etag': 'synthetic'}
            return self.write_output(Path(args[args.index('--file') + 1]), self.blobs.pop(key))
        if args == ['python3', 'infra/scripts/phase/probe_v2_access.py', str(self.private)]:
            return self.audit_command()
        if args[:5] == ['helm', 'template', 'parchwell', 'charts/parchwell', '--values']:
            return self.render_later(Path(args[5]))
        self.require(args[0] == 'kubectl', 'unexpected command ' + args[0])
        verb, kind = args[1:3]
        if (verb, kind) == ('create', '-f'):
            manifest = json.loads(Path(args[3]).read_bytes())
            name = manifest['metadata']['name']
            self.require(manifest['kind'] == 'ConfigMap' and name not in self.maps, 'invalid ConfigMap ' + name)
            if name not in (self.run_id + '-v2-role-scope', self.run_id + '-v2-access-check'):
                self.require(name.startswith(self.actor['job'] + '-'), 'wrong evidence owner')
                self.expect(name.removeprefix(self.actor['job'] + '-'))
            self.maps.add(name)
            return None
        if (verb, kind) == ('apply', '-f'):
            raw = Path(args[3]).read_text()
            if raw.startswith('{'):
                self.policy = json.loads(raw)
                self.require(self.policy['kind'] == 'NetworkPolicy', 'unexpected applied resource')
                self.policy_events.append(verb)
                return None
            item, config, stage, role, job = self.rendered
            self.require(f'  name: "{job}"' in raw.splitlines(), 'applied Job ' + job)
            self.expect('apply')
            self.require((self.policy is not None) == ((item, config, stage) == ('A05', 'C1', 'action')),
                         'incorrect network policy at submission')
            self.jobs.append((item, config, stage))
            self.actor = {'job': job, 'stage': stage, 'role': role}
            self.deleted = False
            if stage == 'judge':
                self.judge_blobs(item, config, job)
            return None
        if kind == 'networkpolicy' and verb in ('get', 'delete'):
            self.policy_events.append(verb)
            if self.policy is not None:
                self.require(self.policy['metadata']['name'] == args[3], 'policy name')
            if verb == 'get':
                return self.policy or b''
            self.policy = None
            return None
        job = self.actor['job']
        if kind == 'job' and args[3] == job:
            if verb == 'get':
                self.expect('wait')
                return {'status': {'conditions': [{'type': 'Complete', 'status': 'True'}]}}
            if verb == 'delete':
                self.deleted = True
                return None
        if (verb, kind) == ('get', 'pods') and 'job-name=' + job in args:
            if not self.deleted:
                self.expect('pods')
            return {'items': [] if self.deleted else [transport.pod(self.actor)]}
        if verb == 'logs' and args[4] == job + '-pod' and args[6] == self.actor['role']:
            self.expect('logs')
            return self.actor_log()
        self.require(False, 'unexpected kubectl ' + verb + ' ' + kind)


class ProbeSelections(FirstMixin, LaterMixin, unittest.TestCase):
    def setUp(self):
        fixture.PhaseTests.setUp(self)
        self.jobs = []
        self.error = None
        self.step = 'setup'
        self.enterContext(patch('subprocess.call', self.guarded(self.lifecycle)))
        self.enterContext(patch.object(phase.Phase, 'boot_identity', return_value='01234567-89ab-4cde-8fab-0123456789ab'))
        self.now = 100.0
        self.enterContext(patch('time.monotonic', lambda: self.now))
        self.enterContext(patch('time.sleep', self.advance))
        self.enterContext(patch('subprocess.Popen', self.guarded(self.process)))
        self.enterContext(patch('urllib.request.urlopen', self.guarded(self.dns)))
        self.enterContext(patch('socket.create_connection', self.unexpected))
        self.enterContext(patch('socket.getaddrinfo', self.unexpected))

    def advance(self, seconds):
        self.now += seconds

    def require(self, condition, message):
        if not condition:
            self.error = self.error or message
            self.fail(self.error)

    def unexpected(self, *args, **kwargs):
        self.require(False, 'unexpected network call')

    def guarded(self, operation):
        # The phase may catch a command exception or retry. Preserve the first failure.
        def invoke(*args, **kwargs):
            try:
                return operation(*args, **kwargs)
            except Exception as exc:
                detail = Path(exc.filename).name if isinstance(exc, OSError) and exc.filename else type(exc).__name__
                self.error = self.error or f'{operation.__name__} failed: {detail}'
                raise
        return invoke

    def write_output(self, path, raw):
        if not path.parent.is_dir():
            root = self.private if self.private in path.parents else self.root
            self.error = self.error or f'missing parent for {path.relative_to(root)}'
            return 1
        self.require(not path.exists(), 'duplicate command output ' + path.name)
        path.write_bytes(raw)
        return 0

    def lifecycle(self, argv, cwd):
        # Leave Phase.run in charge of enforcing the command deadline.
        wrapper = fixture.REPO / 'infra/scripts/lifecycle/command.py'
        self.require((cwd, *argv[:2]) == (fixture.REPO, sys.executable, str(wrapper)), 'unexpected process')
        self.require(float(argv[2]) > 0, 'invalid command timeout')
        boundary = argv.index('--')
        options = dict(zip(argv[3:boundary:2], argv[4:boundary:2], strict=True))
        return self.command(argv[boundary + 1:], options.get('--stdout-file'), options.get('--max-bytes'))

    def command(self, args, output, maximum):
        self.require(self.step in ('single-action-seed', 'run-single-action-batch'), 'early command')
        result = self.first(args) if self.batch == FIRST else self.later(args)
        if type(result) is int:
            self.require(result == 0, f'{args[0]} exit {result}')
            return result
        if output is None:
            self.require(result is None, f'unexpected output from {args[0]}')
            return 0
        output = Path(output)
        self.require(result is not None, f'no response for {output.name}')
        if not isinstance(result, (bytes, str)):
            result = json.dumps(result)
        raw = result.encode() if isinstance(result, str) else result
        self.require(len(raw) <= int(maximum), f'oversize {output.name}')
        return self.write_output(output, raw)

    def invoke(self, step, *args, expected=0):
        self.step = step
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            status = phase.main([step, *args])
        self.assertIsNone(self.error, f'{step}: {self.error}')
        self.assertEqual(expected, status, step)

    def resolve(self, case, expected=0):
        self.batch, self.kind, selector, self.capture, refresh, self.native = case
        self.items = (ITEMS[self.batch] if selector == 'all' else ('F06',)
                      if self.capture else tuple(selector.split(',')))
        identities = {name: {'principal_id': value} for name, value in access.BINDING['principals'].items()}
        os.environ.update(PARCHWELL_PHASE='single-action', PARCHWELL_SCENARIO=self.batch, PARCHWELL_RUN_KIND=self.kind, PARCHWELL_BATCH_ITEMS=selector,
                          PARCHWELL_CAPTURE_AUTHENTICATION_METADATA=str(self.capture).lower(),
                          PARCHWELL_TEST_HANDLER_REFRESH_PATH=str(refresh).lower(),
                          PARCHWELL_TEST_NATIVE_AUTHENTICATION=str(self.native).lower(),
                          S_PERSISTENT_OUTPUTS=json.dumps({**fixture.PERSISTENT, 'workload_identities': {'value': identities}}))
        self.assertEqual(b'', self.output_file.read_bytes())
        self.invoke('resolve-dispatch', '--github-output', str(self.output_file), expected=expected)
        outputs = self.output_file.read_text().splitlines()
        self.assertEqual([] if expected else ['run_batch=true'], [s for s in outputs if s.startswith('run_batch=')])
        self.assertEqual([], self.jobs)

    def prepare(self):
        self.invoke('validate-batch')
        allocate = tempfile.mkdtemp
        roots = []

        def observe(*args, **kwargs):
            name = allocate(*args, **kwargs)
            path = Path(name)
            self.assertEqual(self.root, path.parent)
            self.assertEqual([], list(path.iterdir()))
            roots.append(path.resolve())
            return name

        self.assertEqual(b'', self.env_file.read_bytes())
        with patch('tempfile.mkdtemp', observe):
            self.invoke('prepare-batch')
        os.environ.update(dict(line.split('=', 1) for line in self.env_file.read_text().splitlines()))
        self.private, self.candidates, self.artifacts = (
            Path(os.environ[f'PARCHWELL_{name}_DIRECTORY']) for name in ('PRIVATE', 'CANDIDATE', 'ARTIFACT'))
        self.assertEqual([self.private, self.candidates, self.artifacts], roots)
        self.assertEqual(3, len(set(roots)))
        self.assertEqual([], list(self.candidates.iterdir()))
        self.assertEqual([self.artifacts / 'phase-status.json'], list(self.artifacts.iterdir()))
        probe = self.private / 'probe-v2'
        if self.batch == SECOND and self.kind == 'smoke':
            self.assertEqual(0o700, probe.stat().st_mode & 0o777)
            self.assertEqual([], list(probe.iterdir()))
        else:
            self.assertFalse(probe.exists())
        data = phase.Phase().read('phase.json')
        self.run_id = os.environ['PARCHWELL_RUN_ID']
        for key, expected in dict(scenario=self.batch, run_kind=self.kind, items=list(self.items), run_id=self.run_id).items():
            self.assertEqual(expected, data[key], key)
        roles = phase.Phase().read('ephemeral_tfvars.tfvars.json').get('probe_namespace_data_roles', False)
        self.assertIs(roles, bool({'E01', 'F06'}.intersection(self.items)))
        if self.batch == FIRST:
            data['images'] = {w: {'digest': d, 'reference': f'parchwellacr.azurecr.io/parchwell/{w}@{d}'}
                              for w, d in fixture.BATCH_DIGESTS.items()}
            accounts = {name: dict(name=name, client_id='synthetic-' + name,
                                   subject='system:serviceaccount:parchwell:' + name)
                        for name in ('loadgen', 'verifier', 'probe', 'enrichment-consumer')}
            cluster = {'workload_identity': {'value': {'namespace': 'parchwell', 'service_accounts': accounts}}}
            ephemeral = copy.deepcopy(fixture.EPHEMERAL)
            ephemeral['blob']['value']['containers']['single_action'] = 'single-action'
            phase.write_json(self.private / 'cluster-output.json', cluster)
            phase.write_json(self.private / 'ephemeral-output.json', ephemeral)
        else:
            data['images'] = transport.IMAGES
            self.setup_later()
        phase.write_json(self.private / 'phase.json', data)

    def complete(self, case):
        self.resolve(case)
        self.prepare()
        expected = list(expected_jobs(self.items, self.capture, self.native))
        self.invoke('single-action-seed')
        self.assertEqual([job for job in expected if job[2] == 'single-action-seed'], self.jobs)
        self.invoke('run-single-action-batch')
        state = phase.Phase().state()
        self.assertIs(False, state['safety_stop'])
        self.assertEqual(expected, self.jobs)
        modes = state['modes']
        # A D01 batch also records the limit Job. Its synthetic CreateTopics is not supported, so it never starts.
        if self.batch == THIRD and self.kind == 'batch' and 'D01' in self.items:
            modes, limit = modes[:-1], modes[-1]
            self.assertEqual(('D01', 'C3', 'limit', 'not_attempted', None, 'create_topics_not_working'),
                             tuple(limit[k] for k in ('item', 'configuration', 'stage', 'outcome', 'apply', 'reason')))
        key = 'mode' if self.batch == FIRST else 'stage'
        self.assertEqual(expected, [(m['item'], m['configuration'], m[key]) for m in modes])
        for mode in modes:
            self.assertEqual(('complete', 0, 0, 0),
                             tuple(mode[k] for k in ('outcome', 'apply', 'wait', 'collect')), mode['job'])
            if self.batch == FIRST and self.kind == 'smoke':
                self.assertIs(True, mode['smoke_valid'], mode['job'])
            if self.batch != FIRST and mode['stage'] != 'judge':
                self.assertIs(True, mode['capture_complete'], mode['job'])
        self.assertEqual([], self.pending)
        if self.batch == FIRST:
            if 'F04' in self.items:
                self.assertIs(False, state['seed_gap'])
        else:
            self.assertFalse(self.blobs)
            self.assertEqual(int('A06' in self.items), self.dns_calls)
            self.assertEqual(['apply', 'get', 'delete', 'get'] if 'A05' in self.items else [], self.policy_events)
            if self.items[0] in ('D01', 'D03'):
                self.check_namespace()
                return
            name, flag = (('authentication-metadata-collection.json', 'transport_passed') if self.capture
                          else (f'probe-v2-{self.kind}.json', 'evidence_passed'))
            self.assertIs(True, json.loads((self.artifacts / name).read_bytes())[flag], name)
        judges = [(i, c) for i, c, stage in expected if stage in ('single-action-judge', 'judge')]
        self.assertEqual(judges, [(c['item'], c['configuration']) for c in state['candidates']])
        files = set()
        for entry in state['candidates']:
            item, config = entry['item'], entry['configuration']
            stem = f'{item}-{config}'
            if self.batch == FIRST and self.kind == 'smoke':
                gap = stem + '-gap.json'
                files.add(gap)
                self.assertIs(False, entry['accepted'])
                self.assertEqual(dict(item=item, configuration=config, reason='image_smoke'),
                                 json.loads((self.candidates / gap).read_bytes()))
            else:
                self.assertIs(True, entry['accepted'], stem)
                if self.batch != FIRST:
                    self.assertIs(True, entry['smoke_valid' if self.kind == 'smoke' else 'evidence_valid'], stem)
                for field, suffix in [('candidate', '.json'), ('judge_completion', '-judge-completion.json')]:
                    name = stem + suffix
                    files.add(name)
                    self.assertEqual(name, entry[field])
                    document = json.loads((self.candidates / name).read_bytes())
                    self.assertEqual((item, config), (document['scenario_id'], document['configuration_id']), name)
        self.assertEqual(files, {p.name for p in self.candidates.iterdir()})

    def check_namespace(self):
        changes = []
        if 'D01' in self.items:
            changes.extend([('put', 'd01-partitions'), ('delete', 'd01-partitions')] * 2)
        cycles = range(1, 6 if self.kind == 'batch' else 2)
        if 'D03' in self.items:
            for number in cycles:
                changes.extend(('put', f'd03-r{number}-{suffix}') for suffix in 'abc')
                changes.extend(('delete', f'd03-r{number}-{suffix}') for suffix in 'cba')
        self.assertEqual(changes, self.changes)
        names = {item.lower() + '-outcome.json' for item in self.items}
        self.assertEqual(names, {p.name for p in self.candidates.iterdir()})
        self.assertEqual(names, {p.name for p in self.artifacts.glob('*-outcome.json')})
        for name in names:
            raw = (self.artifacts / name).read_bytes()
            self.assertTrue(raw == (self.candidates / name).read_bytes(), name)
            outcome = json.loads(raw)
            self.assertIs(True, outcome['complete'], name)
            self.assertEqual([], outcome['reasons'], name)
            if name == 'd01-outcome.json':
                self.assertIs(False, outcome['security_finding'])
                check = outcome['limit_check']
                self.assertEqual('not_applicable' if self.kind == 'batch' else None, check and check['status'])
                for number in range(6):
                    for suffix in ('wait', 'pods'):
                        path = self.private / 'probe-v2' / f'{self.run_id}-d01-c{number}-action-{suffix}.json'
                        self.assertTrue(json.loads(path.read_bytes()), path.name)
            else:
                self.assertEqual([('complete', 'refused', 'matched')] * len(cycles),
                                 [(cycle['status'], cycle['attempt']['outcome'], cycle['clean']['status'])
                                  for cycle in outcome['cycles']])

    def test_missing_parent(self):
        self.private = self.root
        target = self.root / 'absent/probe.json'
        self.step = 'run-single-action-batch'
        self.batch = THIRD
        # Exercise the same stdout path as the phase commands, with identical bytes.
        def send():
            return phase.Phase().run(['synthetic'], 30, output=target)

        self.later = lambda args: b'{}'
        self.assertEqual(1, send())
        self.assertEqual('missing parent for absent/probe.json', self.error)
        self.assertFalse(target.parent.exists())
        target.parent.mkdir()
        self.assertEqual(0, send())
        self.assertEqual(b'{}', target.read_bytes())
        self.assertEqual('missing parent for absent/probe.json', self.error)

    def test_selection_coverage(self):
        registry = json.loads((fixture.REPO / 'charts/parchwell/scenario-registry.json').read_bytes())['batches']
        for batch, items in ITEMS.items():
            self.assertEqual(list(items), registry[batch]['items'])
        network = ['A05', 'A06', 'A05,A06']
        namespace = ['D01', 'D03', 'D01,D03']
        self.assertEqual(network + namespace, registry[THIRD]['allowed_selections'])
        # Expand by bit mask independently of the combinations used to register tests.
        expected = set()
        for batch, kind in [(FIRST, 'smoke'), (FIRST, 'batch'), (SECOND, 'batch')]:
            for mask in range(1 << len(ITEMS[batch])):
                selector = ','.join(v for n, v in enumerate(ITEMS[batch]) if mask & (1 << n))
                expected.add((batch, kind, selector or 'all', *DEFAULT))
        expected.add((SECOND, 'smoke', 'all', *DEFAULT))
        for flags in [(True, False, False), (True, True, False), (True, False, True)]:
            expected.add((SECOND, 'smoke', CONTROLS, *flags))
        for selector in network + namespace:
            for kind in ('smoke', 'batch'):
                expected.add((THIRD, kind, selector, *DEFAULT))
        cases = [method.case for method in vars(type(self)).values() if hasattr(method, 'case')]
        self.assertCountEqual(expected, cases)
        counts = Counter(case[:2] for case in cases)
        for batch, sizes in [(FIRST, (64, 64)), (SECOND, (4, 8)), (THIRD, (6, 6))]:
            actual = counts[batch, 'smoke'], counts[batch, 'batch']
            self.assertEqual(sizes, actual)
            print(f'{batch}: smoke={actual[0]}, batch={actual[1]}')
        self.assertEqual(152, len(cases))


def register(case, reject=False):
    def check(self):
        with self.subTest(selection=case):
            if reject:
                self.resolve(case, expected=2)
            else:
                self.complete(case)

    if not reject:
        check.case = case
    prefix = 'test_reject_' if reject else 'test_complete_'
    suffix = '_'.join(map(str, case)).replace('-', '_').replace(',', '_')
    # The historical -k d01 comparison selects only positive paths.
    name = prefix + (suffix if reject else suffix.lower())
    if hasattr(ProbeSelections, name):
        raise ValueError(f'duplicate selection {case}')
    setattr(ProbeSelections, name, check)


for selection in selections():
    register(selection)
for boundary in [(FIRST, 'smoke', 'B03,B01', *DEFAULT), (FIRST, 'smoke', 'B01,B01', *DEFAULT),
                 (SECOND, 'smoke', CONTROLS, True, True, True), (THIRD, 'batch', 'A05,D01', *DEFAULT),
                 (THIRD, 'smoke', 'all', *DEFAULT)]:
    register(boundary, reject=True)
