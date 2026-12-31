"""Namespace state record with a faked az command."""
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

REPO = Path(__file__).resolve().parents[4]


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


phase = module('phase_namespace_state_tests', REPO / 'infra/scripts/phase/phase.py')
state = module('namespace_state_tests', REPO / 'infra/scripts/phase/namespace_state.py')
SHA = 'a' * 40
GUID = '00000000-0000-0000-0000-000000000000'
NAMESPACE_ID = f'/subscriptions/{GUID}/resourceGroups/synthetic-group/providers/Microsoft.EventHub/namespaces/synthetic'
HUBS = [{'name': 'document-state', 'partitions': 32}, {'name': 'document-events', 'partitions': 32},
        {'name': 'document-events-dlq', 'partitions': 4}]


class NamespaceStateTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.private, self.artifacts = root / 'private', root / 'artifacts'
        self.private.mkdir()
        self.artifacts.mkdir()
        environment = patch.dict(os.environ, {'PARCHWELL_PRIVATE_DIRECTORY': str(self.private),
                                              'PARCHWELL_ARTIFACT_DIRECTORY': str(self.artifacts),
                                              'PARCHWELL_REPOSITORY': str(REPO)})
        environment.start()
        self.addCleanup(environment.stop)
        (self.private / 'phase.json').write_text(json.dumps({'run_id': 'probe-synthetic', 'source_commit': SHA}))
        self.namespace(NAMESPACE_ID)
        self.p = phase.Phase()
        self.calls = []

    def namespace(self, resource_id):
        (self.private / 'ephemeral-output.json').write_text(json.dumps(
            {'probe_v2_role_scope': {'value': {'namespace_id': resource_id}}}))

    def observe(self, label, hubs, partitions, output=b'[]', code=0):
        def run(args, seconds, output=None, maximum=None):
            self.calls.append((args, seconds, maximum))
            output.write_bytes(listing)
            return code
        listing = output
        with patch.object(self.p, 'run', side_effect=run):
            return state.NamespaceState(self.p).observe(label, hubs, partitions)

    def record(self, label):
        return json.loads((self.artifacts / f'namespace-state-{label}.json').read_text())

    def test_totals_decide_matched_or_mismatched(self):
        listing = json.dumps(HUBS).encode()
        self.assertTrue(self.observe('before', 3, 68, listing))
        record = self.record('before')
        self.assertEqual(1, record.pop('schema_version'))
        self.assertGreater(record.pop('observed_unix_ms'), 0)
        self.assertEqual({'mode': 'namespace_state', 'run_id': 'probe-synthetic', 'source_commit': SHA, 'label': 'before',
                          'status': 'matched', 'reason': None, 'expected': {'event_hub_count': 3, 'partition_count': 68},
                          'event_hub_count': 3, 'partition_count': 68,
                          'event_hubs': sorted(HUBS, key=lambda hub: hub['name'])}, record)
        self.assertNotIn(GUID, json.dumps(record))
        self.assertNotIn('synthetic-group', json.dumps(record))
        self.assertEqual((['az', 'eventhubs', 'eventhub', 'list', '--resource-group', 'synthetic-group', '--namespace-name',
                           'synthetic', '--query', '[].{name:name,partitions:partitionCount}', '--output', 'json'], 60, 1048576),
                         self.calls[0])
        for label, hubs, partitions in (('partitions', 3, 69), ('hubs', 4, 68)):
            with self.subTest(label):
                self.assertFalse(self.observe(label, hubs, partitions, listing))
                self.assertEqual(('mismatched', 'unexpected_state', 3, 68), tuple(
                    self.record(label)[k] for k in ('status', 'reason', 'event_hub_count', 'partition_count')))
        self.assertTrue(self.observe('empty', 0, 0, b'[]'))
        self.assertEqual([], self.record('empty')['event_hubs'])

    def assert_incomplete(self, label, reason, output, code=0):
        self.assertFalse(self.observe(label, 1, 1, output, code))
        record = self.record(label)
        self.assertEqual(('incomplete', reason, None, None, None), tuple(
            record[k] for k in ('status', 'reason', 'event_hub_count', 'partition_count', 'event_hubs')))

    def test_failed_listing_is_incomplete(self):
        valid = b'[{"name":"a","partitions":1}]'
        self.assert_incomplete('exit-1', 'list_failed', valid, 1)
        self.assert_incomplete('exit-124', 'list_failed', valid, 124)
        self.assert_incomplete('too-large', 'list_failed', valid + b' ' * (1048577 - len(valid)))
        self.assertTrue(self.observe('at-the-limit', 1, 1, valid + b' ' * (1048576 - len(valid))))

    def test_partition_count_must_be_an_integer_of_at_least_one(self):
        self.assertTrue(self.observe('one', 1, 1, b'[{"name":"a","partitions":1}]'))
        for label, value in (('zero', 0), ('null', None), ('boolean', True), ('text', '32'), ('float', 1.0)):
            with self.subTest(label):
                self.assert_incomplete(label, 'invalid_list', json.dumps([{'name': 'a', 'partitions': value}]).encode())

    def test_other_list_shapes_are_incomplete(self):
        for label, output in (('object', b'{}'), ('repeated', b'[{"name":"a","partitions":1},{"name":"a","partitions":1}]'),
                              ('extra', b'[{"name":"a","partitions":1,"status":"Active"}]'),
                              ('unnamed', b'[{"name":"","partitions":1}]'), ('nothing', b''), ('text', b'not json')):
            with self.subTest(label):
                self.assert_incomplete(label, 'invalid_list', output)

    def test_observe_waits_for_the_expected_state(self):
        clock = [1000.0]
        matching = json.dumps(HUBS).encode()

        def observe(label, listings, wait_seconds):
            def run(args, seconds, output=None, maximum=None):
                self.calls.append(clock[0])
                output.write_bytes(listings[min(len(self.calls), len(listings)) - 1])
                return 0
            self.calls.clear()
            with patch.object(self.p, 'run', side_effect=run), patch.object(self.p, 'sleep', side_effect=lambda s: clock.__setitem__(0, clock[0] + s)), \
                 patch.object(state.time, 'monotonic', side_effect=lambda: clock[0]):
                return state.NamespaceState(self.p).observe(label, 3, 68, wait_seconds)

        start = clock[0]
        self.assertTrue(observe('third', [b'[]', b'[]', matching], 120))
        self.assertEqual([0, 10, 20], [at - start for at in self.calls])
        self.assertEqual(('matched', 3), (self.record('third')['status'], self.record('third')['event_hub_count']))
        start = clock[0]
        self.assertFalse(observe('never', [b'[]'], 120))
        self.assertEqual(120, clock[0] - start)
        self.assertEqual(('mismatched', 0), (self.record('never')['status'], self.record('never')['event_hub_count']))
        self.assertEqual(['namespace-state-never.json', 'namespace-state-third.json'],
                         sorted(path.name for path in self.artifacts.iterdir()))
        self.assertFalse(observe('once', [b'[]'], 0))
        self.assertEqual(1, len(self.calls))

    def test_existing_label_bad_label_and_malformed_resource_raise_without_a_command(self):
        self.observe('before', 0, 0)
        original = (self.artifacts / 'namespace-state-before.json').read_bytes()
        self.calls.clear()
        with self.assertRaises(ValueError):
            self.observe('before', 1, 1)
        self.assertEqual(original, (self.artifacts / 'namespace-state-before.json').read_bytes())
        for label in ('', 'Before', '-before', 'before-', '../before', 'a' * 41):
            with self.subTest(label=label), self.assertRaises(ValueError):
                self.observe(label, 0, 0)
        for resource in ('synthetic', NAMESPACE_ID + '/eventhubs/a', NAMESPACE_ID.replace(GUID, 'synthetic'),
                         NAMESPACE_ID.replace('synthetic-group', '-group'), NAMESPACE_ID.replace('Microsoft.EventHub', 'Microsoft.Storage')):
            with self.subTest(resource=resource), self.assertRaises(ValueError):
                self.namespace(resource)
                self.observe('other', 0, 0)
        self.assertEqual([], self.calls)
        self.namespace(NAMESPACE_ID)
        self.assertTrue(self.observe('a' * 40, 0, 0))


if __name__ == '__main__':
    unittest.main()
