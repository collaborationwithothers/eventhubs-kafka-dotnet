"""Chart schema checks read committed Kubernetes schemas and never download one (issue #1020)."""
from hashlib import sha256
from pathlib import Path
import os
import re
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[3]
LIFECYCLE = ROOT / 'infra/scripts/lifecycle'
COMMAND = LIFECYCLE / 'kubeconform.sh'
SCHEMA_DIRECTORY = LIFECYCLE / 'kubernetes-schemas'
# The digests repeat SHA256SUMS on purpose: changing a schema and that file together still fails here.
SCHEMAS = {
    'v1.35.0-standalone-strict/configmap-v1.json': 'e0eaddebd677c08aa092b2da2264d86ac4fc34eed112b9fac2945b3f00c1e9b1',
    'v1.35.0-standalone-strict/job-batch-v1.json': '514d04ed5540a4d6354bff1ace0bd5155c98c58bcd33a030d1500427387fa97f',
    'v1.35.0-standalone-strict/serviceaccount-v1.json': '8193d6c3561475c6d3d5c44e1faedb1df53905373d904bc17015694326d659cf',
}
# Matches the tool's own name, not the name of the kubeconform.sh script that wraps it.
EXECUTABLE = re.compile(r'(?<!\w)kubeconform(?!\.sh\b|\w)')
# Every line that may name the tool. None of them validates a manifest, except the script's own exec line.
ALLOWED_LINES = {
    'charts/parchwell/tests/check.sh': ['kubeconform -v 2>&1 | grep -Fq 0.8.0'],
    'infra/scripts/lifecycle/check-offline.sh': ['for tool in shellcheck actionlint helm kubeconform; do'],
    'infra/scripts/lifecycle/install-tools.sh': [
        "('kubeconform', '0.8.0', 'https://github.com/yannh/kubeconform/releases/download/v0.8.0/kubeconform-linux-amd64.tar.gz', '9bc2bffbf71f261128533edaf912153948b7ff238f9a531ae6d34466ec287883', 'kubeconform', ['-v'], r'^v?0\\.8\\.0(?:\\s|$)'),",
        "('kubeconform', '0.8.0', 'https://github.com/yannh/kubeconform/releases/download/v0.8.0/kubeconform-linux-arm64.tar.gz', '1f53fc8e81258197a35e8603054162a5af1de8c5af13746c71ab680d9534ed87', 'kubeconform', ['-v'], r'^v?0\\.8\\.0(?:\\s|$)'),",
    ],
    'infra/scripts/lifecycle/kubeconform.sh': [
        'exec kubeconform -strict -summary -kubernetes-version 1.35.0 -schema-location "$schemas" "$@"'],
    'infra/scripts/tests/test_tools_offline.py': [
        "self.assertEqual([tool[0] for tool in arm64], ['terraform', 'helm', 'actionlint', 'shellcheck', 'kubeconform', 'tflint'])"],
}
VALID = '''apiVersion: v1
kind: ConfigMap
metadata:
  name: synthetic
---
apiVersion: v1
kind: ServiceAccount
metadata:
  name: synthetic
---
apiVersion: batch/v1
kind: Job
metadata:
  name: synthetic
spec:
  template:
    spec:
      restartPolicy: Never
      containers:
        - name: synthetic
          image: synthetic
'''
SECRET = '''apiVersion: v1
kind: Secret
metadata:
  name: synthetic
'''


def schema_problems(directory):
    """Names each schema that is missing, unlisted, or different from its line in SHA256SUMS."""
    recorded = {}
    for line in (directory / 'SHA256SUMS').read_text().splitlines():
        digest, name = line.split('  ', 1)
        recorded[name] = digest
    present = {path.relative_to(directory).as_posix(): sha256(path.read_bytes()).hexdigest()
               for path in directory.rglob('*.json')}
    return sorted(name for name in recorded.keys() | present.keys() if recorded.get(name) != present.get(name))


def executable_lines(text):
    return [line.strip() for line in text.splitlines() if EXECUTABLE.search(line)]


def call_site_problems(texts):
    """Names each file whose lines that name the tool are not exactly its allowed lines."""
    return sorted(path for path, text in texts.items() if executable_lines(text) != ALLOWED_LINES.get(path, []))


def tracked_texts():
    names = subprocess.run(['git', 'ls-files', '-z'], cwd=ROOT, check=True, capture_output=True).stdout.decode().split('\0')
    own = Path(__file__).resolve().relative_to(ROOT).as_posix()
    schemas = SCHEMA_DIRECTORY.relative_to(ROOT).as_posix() + '/'
    return {name: (ROOT / name).read_text(errors='replace') for name in names
            if name and name != own and not name.endswith('.md')
            and not (name.startswith(schemas) and name.endswith('.json')) and (ROOT / name).is_file()}


class KubeconformOfflineTests(unittest.TestCase):
    def validate(self, *arguments):
        # Port 9 on the loopback address refuses connections, so any download attempt fails and shows in the output.
        environment = {key: value for key, value in os.environ.items() if key.lower() != 'no_proxy'}
        for key in ('HTTP_PROXY', 'HTTPS_PROXY', 'http_proxy', 'https_proxy'):
            environment[key] = 'http://127.0.0.1:9'
        return subprocess.run(['bash', str(COMMAND), *arguments], env=environment, capture_output=True, text=True, timeout=60)

    def manifest(self, text):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        path = Path(directory.name) / 'synthetic.yaml'
        path.write_text(text)
        return str(path)

    # Every kind our charts render must validate while the schema host is unreachable.
    def test_valid_manifests_pass_without_a_download(self):
        result = self.validate(self.manifest(VALID))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('Valid: 3', result.stdout)

    # A kind without a committed schema must fail, not be skipped and not be fetched.
    def test_kind_without_a_committed_schema_fails_without_a_download(self):
        result = self.validate(self.manifest(SECRET))
        output = result.stdout + result.stderr
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('could not find schema for Secret', output)
        self.assertNotIn('failed downloading', output)

    # An option could add a remote schema location or skip a kind, so the command takes files only.
    def test_options_and_empty_calls_are_refused(self):
        path = self.manifest(VALID)
        for arguments in ([], ['-skip', 'Job', path], ['-schema-location', 'default', path], [path, '-ignore-missing-schemas']):
            with self.subTest(arguments=arguments):
                result = self.validate(*arguments)
                self.assertEqual((result.returncode, result.stdout, result.stderr), (2, '', 'usage: kubeconform.sh FILE...\n'))

    # A schema changes only together with its recorded digest and this test.
    def test_committed_schemas_match_their_recorded_digests(self):
        self.assertEqual(schema_problems(SCHEMA_DIRECTORY), [])
        self.assertEqual({path.relative_to(SCHEMA_DIRECTORY).as_posix(): sha256(path.read_bytes()).hexdigest()
                          for path in SCHEMA_DIRECTORY.rglob('*.json')}, SCHEMAS)

    def test_changed_missing_and_unlisted_schemas_are_reported(self):
        job = 'v1.35.0-standalone-strict/job-batch-v1.json'
        extra = 'v1.35.0-standalone-strict/secret-v1.json'

        def change(directory):
            data = bytearray((directory / job).read_bytes())
            data[0] ^= 1
            (directory / job).write_bytes(data)

        cases = {'changed': (change, job),
                 'missing': (lambda directory: (directory / job).unlink(), job),
                 'unlisted': (lambda directory: (directory / extra).write_text('{}'), extra)}
        for name, (mutate, expected) in cases.items():
            with self.subTest(name), tempfile.TemporaryDirectory() as temporary:
                copy = Path(temporary) / 'schemas'
                shutil.copytree(SCHEMA_DIRECTORY, copy)
                mutate(copy)
                self.assertEqual(schema_problems(copy), [expected])

    # A direct call to the tool would download schemas again, so only the script may make one.
    def test_only_allowed_lines_name_the_tool(self):
        texts = tracked_texts()
        self.assertEqual(call_site_problems(texts), [])
        self.assertEqual(ALLOWED_LINES.keys() - texts.keys(), set())

    def test_direct_calls_are_reported(self):
        check, offline = 'charts/parchwell/tests/check.sh', 'infra/scripts/lifecycle/check-offline.sh'
        self.assertEqual(call_site_problems({check: 'kubeconform -strict "$file"\n'}), [check])
        self.assertEqual(call_site_problems({offline: ALLOWED_LINES[offline][0] + '; kubeconform x.yaml\n'}), [offline])
        self.assertEqual(call_site_problems({'new.sh': 'kubeconform x.yaml\n'}), ['new.sh'])
        self.assertEqual(call_site_problems({'new.sh': 'bash kubeconform.sh x.yaml\n'}), [])


if __name__ == '__main__':
    unittest.main()
