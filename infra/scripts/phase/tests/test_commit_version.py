"""Tests of the OffsetCommit version reader (plan c09-run of issue 1066, 3D.2). Offline only, with synthetic log lines."""
import contextlib
import importlib.util
import io
import json
import tempfile
import unittest
from pathlib import Path

SPEC = importlib.util.spec_from_file_location('commit_version', Path(__file__).resolve().parents[1] / 'commit_version.py')
commit_version = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(commit_version)


class VersionTests(unittest.TestCase):
    """Plan c09-commit-smoke 3B.4: the smoke's version cases, unchanged."""

    @staticmethod
    def line(handle='GroupCoordinator', versions='0..8'):
        return f'%7|1798459200.000|APIVERSION|c09#consumer-1| [thrd:{handle}]: {handle}:   ApiKey OffsetCommit (8) Versions {versions}\n'

    def test_the_coordinator_line_with_and_without_a_node_id(self):
        expected = {'broker_min': 0, 'broker_max': 8, 'used': 8}
        self.assertEqual(expected, commit_version.offset_commit_version([self.line()]))
        self.assertEqual(expected, commit_version.offset_commit_version([self.line('GroupCoordinator/0')]))
        self.assertEqual(expected, commit_version.offset_commit_version(['nothing\n', self.line()]))

    def test_the_client_uses_at_most_9(self):
        self.assertEqual({'broker_min': 0, 'broker_max': 12, 'used': 9}, commit_version.offset_commit_version([self.line(versions='0..12')]))

    def test_another_handle_or_two_ranges_give_none(self):
        self.assertIsNone(commit_version.offset_commit_version([self.line('sasl_ssl://broker:9093/0')]))
        self.assertIsNone(commit_version.offset_commit_version([self.line(), self.line(versions='0..9')]))


class DirectoryTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def log(self, job, name, text):
        directory = self.root / job
        directory.mkdir(exist_ok=True)
        (directory / name).write_text(text, encoding='utf-8')

    def run_main(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(io.StringIO()):
            code = commit_version.main([str(self.root)])
        return code, output.getvalue()

    def test_two_member_jobs_give_both_names_and_no_host_name(self):
        host = VersionTests.line('sasl_ssl://synthetic.servicebus.windows.net:9093/0')
        self.log('c09-1-1-c1-r1-consumer-subject', 'pod.containers.enrichment-consumer.log', host + VersionTests.line())
        self.log('c09-1-1-c1-r1-consumer-witness', 'pod.containers.enrichment-consumer.stdout.log', host)
        self.log('c09-1-1-c1-r1-consumer-witness', 'pod.containers.enrichment-consumer.stderr.log', 'nothing\n')
        self.log('c09-1-1-c1-r1-loadgen', 'pod.containers.loadgen.log', VersionTests.line())  # not a member Job
        self.log('c09-1-1-c1-r1-consumer-witness', 'pod.json', VersionTests.line())  # not a log file
        code, output = self.run_main()
        self.assertEqual(0, code)
        self.assertEqual({'c09-1-1-c1-r1-consumer-subject': {'broker_min': 0, 'broker_max': 8, 'used': 8},
                          'c09-1-1-c1-r1-consumer-witness': None}, json.loads(output))
        self.assertNotIn('servicebus', output)

    def test_a_directory_without_a_member_job_fails(self):
        self.log('c09-1-1-c1-r1-loadgen', 'pod.containers.loadgen.log', VersionTests.line())
        self.assertEqual((1, '{}\n'), self.run_main())


if __name__ == '__main__':
    unittest.main()
