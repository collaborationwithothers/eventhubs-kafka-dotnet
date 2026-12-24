"""scripts/mac-checks.sh with stub `uname`, `sysctl` and `docker` commands (issue 1001 plan, section 6).

No Docker runs. Each test copies the command into a synthetic git repository and records every
`docker` call. The stub answers as Docker Desktop on an ARM Mac did on 2026-12-23.
"""
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest

REPOSITORY = Path(__file__).resolve().parents[3]
COPIED = ('scripts/mac-checks.sh', 'scripts/mac-checks-container.sh', 'scripts/mac-checks.Dockerfile',
          'infra/scripts/lifecycle/install-tools.sh', 'infra/scripts/lifecycle/command.py')
CONTEXT = ('scripts/mac-checks.Dockerfile', 'infra/scripts/lifecycle/install-tools.sh',
           'infra/scripts/lifecycle/command.py')

STUB_DOCKER = r'''#!%(python)s
import json, os, shutil, sys, time
from pathlib import Path

args = sys.argv[1:]
state = Path(os.environ['STUB_STATE'])
with open(state / 'docker.log', 'a') as log:
    log.write(json.dumps(args) + '\n')
command = args[0]
fail = os.environ.get('STUB_FAIL', '')
if command == 'info':
    if fail == 'info':
        sys.exit(1)
    print('linux/aarch64' if '--format' in args else 'Server:')
elif command == 'version':
    print(os.environ.get('STUB_SERVER', 'linux/arm64'))
elif command == 'build':
    shutil.copytree(args[-1], state / 'context', dirs_exist_ok=True)
    sys.exit(1 if fail == 'build' else 0)
elif command == 'create':
    sys.exit(1 if fail == 'create' else 0)
elif command == 'start':
    sys.exit(1 if fail == 'start' else 0)
elif command == 'cp':
    source, target = args[1], args[2]
    if ':' in source:
        sys.exit(1 if fail == 'copy-out' else 0)
    if fail == 'cp':
        sys.exit(1)
    shutil.copytree(source, state / 'input', symlinks=True)
elif command == 'exec':
    line = ' '.join(args)
    if 'mac-checks-container.sh' in line:
        sys.exit(1 if fail == 'prepare' else 0)
    with open(state / 'events', 'a') as events:
        events.write('start\n')
    for match, status, output in json.loads(os.environ.get('STUB_RULES', '[]')):
        if match in line:
            break
    else:
        status, output = 0, 'OK\n'
    if os.environ.get('STUB_BLOCK'):
        (state / 'blocked').touch()
        time.sleep(60)
    with open(state / 'events', 'a') as events:
        events.write('end\n')
    sys.stdout.write(output)
    sys.exit(status)
'''


def guard_message(path):
    return f'{path}: not supported on macOS; run ./scripts/mac-checks.sh --python {path}'


class MacChecksCase(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.work = Path(temporary.name).resolve()
        self.repository = self.work / 'repository'
        self.stubs = self.work / 'stubs'
        self.stubs.mkdir()
        for name in COPIED:
            target = self.repository / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(REPOSITORY / name, target)
        for name in ('scripts/tests/test_doc_section.py', 'tests/test_a.py', 'scripts/tests/helper.py'):
            target = self.repository / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text('x\n')
        self.git('init', '--quiet', '--initial-branch=main')
        self.git('add', '-A')
        self.git('commit', '--quiet', '-m', 'base')
        self.git('update-ref', 'refs/remotes/origin/main', 'HEAD')
        self.stub('docker', STUB_DOCKER % {'python': sys.executable})
        self.stub('uname', '#!/bin/sh\nif [ "${1:-}" = -m ]; then echo "${STUB_MACHINE:-arm64}"; else echo "${STUB_SYSTEM:-Darwin}"; fi\n')
        self.stub('sysctl', '#!/bin/sh\n[ "${STUB_ARM64:-1}" = fail ] && exit 1\necho "${STUB_ARM64:-1}"\n')
        self.runs = 0

    def git(self, *arguments, repository=None):
        environment = dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_SYSTEM=os.devnull,
                           GIT_AUTHOR_NAME='t', GIT_AUTHOR_EMAIL='t@example.invalid',
                           GIT_COMMITTER_NAME='t', GIT_COMMITTER_EMAIL='t@example.invalid')
        return subprocess.run(['git', '-C', str(repository or self.repository), *arguments], check=True,
                              capture_output=True, text=True, env=environment).stdout

    def stub(self, name, text):
        path = self.stubs / name
        path.write_text(text)
        path.chmod(0o755)

    def environment(self, state, **extra):
        temporary = state / 'tmp'
        temporary.mkdir(parents=True)
        environment = dict(os.environ, PATH=f'{self.stubs}{os.pathsep}{os.environ["PATH"]}',
                           STUB_STATE=str(state), TMPDIR=str(temporary))
        environment.update({key: str(value) for key, value in extra.items()})
        return environment

    def new_state(self):
        self.runs += 1
        state = self.work / f'run-{self.runs}'
        state.mkdir()
        return state

    def run_command(self, *arguments, repository=None, **extra):
        self.state = self.new_state()
        script = (repository or self.repository) / 'scripts/mac-checks.sh'
        return subprocess.run(['bash', str(script), *arguments], capture_output=True, text=True,
                              env=self.environment(self.state, **extra), timeout=60)

    def calls(self, verb=None):
        log = self.state / 'docker.log'
        calls = [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []
        return [call for call in calls if verb is None or call[0] == verb]

    def checks(self):
        """The command of each check, without the exec prefix."""
        return [' '.join(call[4:]) for call in self.calls('exec') if call[1] == '-w']

    def lines(self, result, prefix='mac-checks: '):
        return [line[len(prefix):] for line in result.stdout.splitlines() if line.startswith(prefix)]


class HostAndUsageTests(MacChecksCase):
    def test_linux_host_is_refused(self):
        result = self.run_command(STUB_SYSTEM='Linux', STUB_MACHINE='aarch64')
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stderr, 'mac-checks: this command is for a Mac; on Linux run the checks directly '
                                        '(docs/engineering/mac-checks.md)\n')
        self.assertEqual(self.calls(), [])

    def test_unsupported_mac_is_refused(self):
        for answer in ('0', 'fail'):
            with self.subTest(sysctl=answer):
                result = self.run_command(STUB_MACHINE='x86_64', STUB_ARM64=answer)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stderr, 'mac-checks: unsupported host Darwin x86_64; an ARM Mac is required\n')
                self.assertEqual(self.calls(), [])
        result = self.run_command('--group', 'chart', STUB_MACHINE='x86_64', STUB_ARM64='1')
        self.assertEqual(result.returncode, 0, result.stderr)

    def assert_stops(self, result, message):
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertEqual(result.stderr, f'mac-checks: {message}\n')
        for verb in ('build', 'create', 'run', 'cp', 'exec'):
            self.assertEqual(self.calls(verb), [], verb)

    def test_each_missing_prerequisite_stops_before_build(self):
        # A PATH that holds only the tools the script uses, less the one under test.
        for missing in ('git', 'docker', 'python3'):
            with self.subTest(missing=missing):
                tools = self.work / f'path-without-{missing}'
                tools.mkdir()
                for name in ('bash', 'dirname', 'git', 'python3'):
                    if name != missing:
                        (tools / name).symlink_to(shutil.which(name))
                for name in ('uname', 'sysctl', 'docker'):
                    if name != missing:
                        (tools / name).symlink_to(self.stubs / name)
                result = self.run_command(PATH=str(tools))
                self.assert_stops(result, f'missing prerequisite: {missing} is not on PATH')
        with self.subTest('not a work tree'):
            plain = self.work / 'plain'
            shutil.copytree(self.repository / 'scripts', plain / 'scripts')
            result = self.run_command(repository=plain, GIT_CEILING_DIRECTORIES=self.work)
            self.assert_stops(result, 'missing prerequisite: run from a clone or worktree of this repository')
        with self.subTest('Docker stopped'):
            result = self.run_command(STUB_FAIL='info')
            self.assert_stops(result, 'missing prerequisite: Docker is not running')
        with self.subTest('amd64 server'):
            result = self.run_command(STUB_SERVER='linux/amd64')
            self.assert_stops(result, 'missing prerequisite: Docker server is linux/amd64; linux/arm64 is required')

    def test_usage_errors(self):
        cases = (['--unknown'], ['--group', 'other'], ['--group'], ['--group', 'chart', '--project', 'P'],
                 ['--python', 'scripts/tests/test_missing.py'], ['--python', '../x/test_a.py'],
                 ['--python', 'tests/test_a.py'], ['--python', 'scripts/tests/helper.py'])
        for arguments in cases:
            with self.subTest(arguments=arguments):
                result = self.run_command(*arguments)
                self.assertEqual(result.returncode, 2)
                self.assertTrue(result.stderr.startswith('mac-checks: '), result.stderr)
                self.assertEqual(self.calls(), [])

    def test_help_works_everywhere(self):
        result = self.run_command('--help', STUB_SYSTEM='Linux')
        self.assertEqual(result.returncode, 0)
        self.assertIn('Usage: ./scripts/mac-checks.sh', result.stdout)


class ContainerTests(MacChecksCase):
    def test_platform_is_always_arm64(self):
        result = self.run_command('--group', 'chart', DOCKER_DEFAULT_PLATFORM='linux/amd64')
        self.assertEqual(result.returncode, 0, result.stderr)
        for verb in ('build', 'create'):
            (call,) = self.calls(verb)
            self.assertEqual(call[call.index('--platform') + 1], 'linux/arm64', verb)

    def test_container_gets_no_host_access(self):
        result = self.run_command()
        self.assertEqual(result.returncode, 0, result.stderr)
        banned = ('-v', '--volume', '--mount', '-e', '--env', '--env-file', '--privileged')
        for call in self.calls():
            if call[0] == 'exec':
                # Only the options before the container name are docker's.
                call = call[:next(i for i, word in enumerate(call) if word.startswith('parchwell-mac-checks-'))]
            for index, word in enumerate(call):
                self.assertNotIn(word.split('=')[0], banned, call)
                self.assertFalse(word == '--network=host' or call[index:index + 2] == ['--network', 'host'], call)
        (create,) = self.calls('create')
        self.assertIn('--init', create)

    def test_two_runs_use_distinct_names(self):
        names = []
        for _ in range(2):
            self.run_command('--group', 'chart')
            (create,) = self.calls('create')
            name = create[create.index('--name') + 1]
            self.assertRegex(name, r'^parchwell-mac-checks-[0-9a-f]{12}$')
            self.assertEqual(self.calls('rm'), [['rm', '-f', name]])
            names.append(name)
        self.assertNotEqual(*names)

    def test_interrupt_removes_only_own_container(self):
        for number, status in ((signal.SIGINT, 130), (signal.SIGTERM, 143)):
            with self.subTest(signal=number):
                self.state = self.new_state()
                process = subprocess.Popen(
                    ['bash', str(self.repository / 'scripts/mac-checks.sh'), '--group', 'chart'],
                    stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                    env=self.environment(self.state, STUB_BLOCK=1),
                    preexec_fn=lambda: signal.signal(signal.SIGINT, signal.SIG_DFL))
                self.addCleanup(process.kill)
                deadline = time.monotonic() + 30
                while not (self.state / 'blocked').exists():
                    self.assertLess(time.monotonic(), deadline, 'the stub check never started')
                    time.sleep(0.05)
                process.send_signal(number)
                output, _ = process.communicate(timeout=30)
                self.assertEqual(process.returncode, status)
                self.assertIn('not run: every selected check without a result line above (interrupted)\n', output)
                (create,) = self.calls('create')
                self.assertEqual(self.calls('rm'), [['rm', '-f', create[create.index('--name') + 1]]])

    def test_source_copy_from_a_worktree(self):
        for name in ('changed', 'deleted', 'stashed'):
            (self.repository / name).write_text('base\n')
        (self.repository / '.gitignore').write_text('ignored\n')
        self.git('add', '-A')
        self.git('commit', '--quiet', '-m', 'files')
        self.git('update-ref', 'refs/remotes/origin/main', 'HEAD~1')
        (self.repository / 'stashed').write_text('for the stash\n')
        self.git('stash', 'push', '--quiet')
        worktree = self.work / 'linked'
        self.git('worktree', 'add', '--quiet', '--detach', str(worktree))
        (worktree / 'changed').write_text('new\n')
        (worktree / 'deleted').unlink()
        (worktree / 'untracked dir').mkdir()
        (worktree / 'untracked dir/file').write_text('u\n')
        (worktree / 'ignored').write_text('i\n')
        (worktree / '.DS_Store').write_text('m\n')
        (worktree / 'executable').write_text('#!/bin/sh\n')
        (worktree / 'executable').chmod(0o755)
        (worktree / 'link').symlink_to('changed')
        before = self.git('status', '--porcelain', repository=worktree)
        stashes = self.git('stash', 'list')
        result = self.run_command('--group', 'chart', repository=worktree)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.git('status', '--porcelain', repository=worktree), before)
        self.assertEqual(self.git('stash', 'list'), stashes)
        self.assertEqual(len(stashes.splitlines()), 1)

        # Unpack what was copied, with the script that runs in the container.
        clone = self.work / 'clone'
        staged = self.state / 'input'
        head = self.git('rev-parse', 'HEAD', repository=worktree).strip()
        subprocess.run(['bash', str(staged / 'mac-checks-container.sh'), str(staged), str(clone), head], check=True)
        self.assertEqual((clone / 'changed').read_text(), 'new\n')
        self.assertFalse((clone / 'deleted').exists())
        self.assertFalse((clone / 'ignored').exists())
        self.assertFalse((clone / '.DS_Store').exists())
        self.assertEqual((clone / 'untracked dir/file').read_text(), 'u\n')
        self.assertTrue(os.access(clone / 'executable', os.X_OK))
        self.assertEqual(os.readlink(clone / 'link'), 'changed')
        self.assertEqual(self.git('rev-parse', 'HEAD', repository=clone).strip(), head)
        self.assertEqual(self.git('rev-parse', 'origin/main', repository=clone),
                         self.git('rev-parse', 'origin/main'))


PYTHON_CHECKS = [
    'python3 -m unittest discover -s scripts/tests -p test_*.py',
    'python3 infra/scripts/lifecycle/command.py 600 -- python3 -m unittest discover -s infra/scripts/tests -p test_*.py',
    'python3 -m unittest discover -s .claude/hooks/tests -p test_*.py',
    'python3 scripts/run-mutation-tests.py --start-dir tests/Parchwell.Verifier.Tests/Mutation --pattern test_c5_*.py',
]
BOUNDED = 'python3 infra/scripts/lifecycle/command.py 600 -- '
TFLINT = '--chdir=infra/{root} --config=/home/check/repo/.tflint.hcl'
TERRAFORM_CHECKS = [BOUNDED + 'terraform fmt -check -recursive infra tests/terraform',
                    BOUNDED + 'bash infra/scripts/lifecycle/check-offline.sh --terraform-test-paths']
for _root in ('persistent', 'ephemeral', 'cluster'):
    TERRAFORM_CHECKS += [BOUNDED + command for command in (
        f'terraform -chdir=infra/{_root} init -backend=false -input=false -lockfile=readonly',
        f'terraform -chdir=infra/{_root} validate',
        f'tflint {TFLINT.format(root=_root)} --init',
        f'tflint {TFLINT.format(root=_root)}',
        f'terraform -chdir=infra/{_root} test -test-directory=tests -no-color')]
GROUPS = {
    'dotnet': ['./scripts/test-verify-dotnet.sh', './scripts/verify-dotnet.sh --tier fast'],
    'python': PYTHON_CHECKS,
    'chart': [BOUNDED + 'bash infra/scripts/lifecycle/check-offline.sh',
              'python3 infra/scripts/lifecycle/command.py 900 -- bash charts/parchwell/tests/check-loadgen-host.sh'],
    'terraform': TERRAFORM_CHECKS,
}
FIXED_NOT_RUN = [
    '.NET tests with trait Tier=Docker (the container has no Docker daemon)',
    '.NET tests with trait Tier=Slow (left out of the fast tier)',
    '.NET tests with trait Tier=CGroupV2 (left out of the fast tier)',
    'B10 offline image test (only b10-offline-image.yml builds its image)',
    'Kafka mapping coverage (hosted CI only)',
    'Worker image smoke (builds linux-x64 images; hosted CI only)',
    'Docs-skip, build-file, verifier-test, test-matrix, mutation-input, Azure-trigger, startup-budget and Codex gates (hosted CI only)',
    'C5 runtime qualification check (hosted CI only)',
    'Documentation checks (need Node and npm; run npm run test:docs and npm run check:docs directly)',
]


class CheckTests(MacChecksCase):
    def not_run(self, result):
        return [line[len('not run: '):] for line in self.lines(result) if line.startswith('not run: ')]

    def test_groups_run_the_documented_checks(self):
        result = self.run_command()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.checks(), [command for group in GROUPS.values() for command in group])
        self.assertEqual(len(self.calls('create')), 1)
        events = (self.state / 'events').read_text().split()
        self.assertEqual(events, ['start', 'end'] * len(self.checks()))
        for group, expected in GROUPS.items():
            with self.subTest(group=group):
                self.run_command('--group', group)
                self.assertEqual(self.checks(), expected)
        self.run_command('--project', 'Parchwell.Kafka.Tests', '--python', 'scripts/tests/test_doc_section.py')
        self.assertEqual(self.checks(), [
            './scripts/verify-dotnet.sh --tier fast --project Parchwell.Kafka.Tests',
            'python3 -m unittest discover -s scripts/tests -p test_doc_section.py'])

    def test_failures_do_not_stop_later_checks(self):
        rules = json.dumps([['verify-dotnet.sh --tier', 7, 'broken\n']])
        result = self.run_command('--group', 'dotnet', '--group', 'chart', STUB_RULES=rules)
        self.assertEqual(result.returncode, 1)
        results = [line for line in self.lines(result) if re.search(r': (passed|failed) \(', line)]
        self.assertEqual(len(results), 4)
        self.assertRegex(results[0], r'passed \(\d+ s\)$')
        self.assertRegex(results[1], r'failed \(exit 7, \d+ s\)$')
        self.assertIn('broken', result.stderr)

        rerun = ('rerun one failing file alone with ./scripts/mac-checks.sh --python <file>; '
                 'timing tests can fail on a loaded Mac (docs/engineering/mac-checks.md)')
        rules = json.dumps([['-s scripts/tests', 1, 'FAILED (failures=1)\n']])
        result = self.run_command('--group', 'python', STUB_RULES=rules)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(self.lines(result).count(rerun), 1)
        self.assertEqual(self.checks(), PYTHON_CHECKS)

        rules = json.dumps([['-chdir=infra/ephemeral init', 1, 'no\n']])
        result = self.run_command('--group', 'terraform', STUB_RULES=rules)
        self.assertEqual(result.returncode, 1)
        self.assertEqual([entry for entry in self.not_run(result) if 'init failed' in entry],
                         [f'terraform {step} ephemeral (terraform init failed)'
                          for step in ('validate', 'tflint init', 'tflint', 'test')])
        self.assertIn(TERRAFORM_CHECKS[-1], self.checks())
        self.assertEqual(len(self.checks()), len(TERRAFORM_CHECKS) - 4)

    def test_skipped_tests_fail_the_check(self):
        ran = 'Ran 3 tests in 0.010s\n\n'
        for output, status, expected in ((ran + 'OK (skipped=1)\n', 1, 'failed (skipped tests: 1)'),
                                         (ran + 'OK (skipped=2, expected failures=1)\n', 1, 'failed (skipped tests: 2)'),
                                         (ran + 'OK (skipped=1)\nOK\n', 1, 'failed (skipped tests: 1)'),
                                         (ran + 'OK\n', 0, 'passed')):
            with self.subTest(output=output):
                rules = json.dumps([['test_doc_section', 0, output]])
                result = self.run_command('--python', 'scripts/tests/test_doc_section.py', STUB_RULES=rules)
                self.assertEqual(result.returncode, status, result.stdout)
                self.assertIn(f'python scripts/tests/test_doc_section.py: {expected}', result.stdout)

    def test_not_run_list_and_partial_line(self):
        sha = self.git('rev-parse', 'HEAD').strip()
        partial = f'mac-checks: partial run on linux/arm64 at {sha}; hosted CI remains the merge gate'
        result = self.run_command()
        self.assertEqual(self.not_run(result), FIXED_NOT_RUN)
        self.assertEqual(result.stdout.splitlines()[-1], partial)
        result = self.run_command('--group', 'python')
        self.assertEqual(self.not_run(result), FIXED_NOT_RUN + [
            'group dotnet (not selected)', 'group chart (not selected)', 'group terraform (not selected)'])
        result = self.run_command('--project', 'Parchwell.Kafka.Tests')
        self.assertEqual(self.not_run(result)[len(FIXED_NOT_RUN):], [
            'rest of group dotnet (not selected)', 'group python (not selected)',
            'group chart (not selected)', 'group terraform (not selected)'])
        (self.repository / 'new').write_text('x\n')
        result = self.run_command('--group', 'chart')
        self.assertEqual(result.stdout.splitlines()[-1],
                         partial.replace(sha, f'{sha} with uncommitted changes'))

    def test_infrastructure_failure_exit_status(self):
        for fail, message in (('build', 'image build failed'), ('cp', 'source copy failed'),
                              ('prepare', 'source copy failed'), ('create', 'container start failed'),
                              ('start', 'container start failed')):
            with self.subTest(fail=fail):
                result = self.run_command(STUB_FAIL=fail)
                self.assertEqual(result.returncode, 3)
                self.assertIn(f'mac-checks: {message}\n', result.stderr)
                self.assertNotRegex(result.stdout, r': (passed|failed) \(')
                self.assertEqual(self.checks(), [])
                self.assertEqual(len(self.calls('rm')), 1 if fail in ('cp', 'prepare', 'start') else 0)

    def test_log_copy_failure_keeps_status(self):
        rules = json.dumps([['verify-dotnet.sh --tier', 0, 'Verification logs and reports: /tmp/r.1\n']])
        for fail, messages in (('', 0), ('copy-out', 1)):
            with self.subTest(fail=fail):
                result = self.run_command('--group', 'dotnet', STUB_RULES=rules, STUB_FAIL=fail)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.count('could not copy the .NET results from /tmp/r.1'), messages)
                logs = [line[len('logs: '):] for line in self.lines(result) if line.startswith('logs: ')]
                self.assertEqual(len(list(Path(logs[0]).glob('*.log'))), 2)


class ImageAndGuardTests(MacChecksCase):
    def tag(self):
        self.run_command('--group', 'chart')
        (build,) = self.calls('build')
        return build[build.index('-t') + 1]

    def test_dockerfile_pins(self):
        text = (REPOSITORY / 'scripts/mac-checks.Dockerfile').read_text()
        self.assertEqual(re.findall(r'^FROM .*$', text, re.MULTILINE), [
            'FROM mcr.microsoft.com/dotnet/sdk@sha256:747cbade5bfd918a175ac32f8f1d931edec2c7d0d5397a3de72eaef1ac1f66d2'])
        pins = {
            'https://github.com/astral-sh/python-build-standalone/releases/download/20240415/cpython-3.12.3%2B20240415-aarch64-unknown-linux-gnu-install_only.tar.gz':
                ('ec8126de97945e629cca9aedc80a29c4ae2992c9d69f2655e27ae73906ba187d', '/tmp/python.tar.gz', 'tar -xzf'),
            'https://github.com/jqlang/jq/releases/download/jq-1.7.1/jq-linux-arm64':
                ('4dd2d8a0661df0b22f1bb9a1f9830f06b6f3b8f7d91211a1ef5d7c4f06a8b4a5', '/tmp/jq', 'install -m'),
            'https://github.com/terraform-linters/tflint-ruleset-azurerm/releases/download/v0.32.0/tflint-ruleset-azurerm_linux_arm64.zip':
                ('70510c58a2d550c548645c42a5ff8acc93940a7dd9ce18a5de207c326f5f3cd3', '/tmp/tflint-azurerm.zip', '-m zipfile'),
        }
        self.assertEqual(re.findall(r'https?://\S+', text), list(pins))
        for url, (digest, download, use) in pins.items():
            block = text[text.index(url):]
            check = f'echo "{digest}  {download}" | sha256sum --check --strict'
            self.assertLess(block.index(check), block.index(use), url)
        first = self.tag()
        context = self.state / 'context'
        self.assertEqual(sorted(str(path.relative_to(context)) for path in context.rglob('*') if path.is_file()),
                         sorted(CONTEXT))
        self.assertRegex(first, r'^parchwell-mac-checks:[0-9a-f]{12}$')
        for name in CONTEXT:
            with self.subTest(changed=name):
                path = self.repository / name
                original = path.read_bytes()
                path.write_bytes(original + b'\n')
                self.assertNotEqual(self.tag(), first)
                path.write_bytes(original)

    def test_shell_guards(self):
        self.stub('uname', '#!/bin/sh\necho Darwin\n')
        environment = dict(os.environ, PATH=f'{self.stubs}{os.pathsep}{os.environ["PATH"]}')

        def run(*arguments):
            return subprocess.run(['bash', *arguments], cwd=REPOSITORY, capture_output=True, text=True,
                                  env=environment, timeout=60)

        for path, group in (('scripts/verify-dotnet.sh', 'dotnet'), ('scripts/test-verify-dotnet.sh', 'dotnet'),
                            ('infra/scripts/lifecycle/check-offline.sh', 'chart'),
                            ('charts/parchwell/tests/check.sh', 'chart'),
                            ('charts/parchwell/tests/check-loadgen-host.sh', 'chart')):
            with self.subTest(path=path):
                result = run(path)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stderr,
                                 f'{path}: not supported on macOS; run ./scripts/mac-checks.sh --group {group}\n')
                self.assertEqual(result.stdout, '')
        for arguments in (['infra/scripts/lifecycle/check-offline.sh', '--terraform-test-paths'],
                          ['scripts/verify-dotnet.sh', '--help']):
            with self.subTest(arguments=arguments):
                result = run(*arguments)
                self.assertEqual(result.returncode, 0, result.stderr)

    def test_python_guards(self):
        expected = [f'infra/scripts/phase/tests/test_{name}.py' for name in (
            'archive_boundaries', 'archive_config', 'archive_consumer', 'archive_inventory_integration',
            'archive_projection_schema', 'archive_transfer', 'archive_v2_candidate_projection',
            'probe_v2_access', 'rehearsal', 'workflow')]
        expected += [f'infra/scripts/tests/test_{name}.py' for name in (
            'archive_smoke', 'command', 'lifecycle', 'tools_offline')]
        expected += [f'scripts/tests/test_{name}.py' for name in (
            'azure_cli_session', 'azure_trigger_gate', 'check_verifier_tests', 'mutation_gate_inputs')]
        guarded = []
        for directory in ('scripts/tests', 'infra/scripts/tests', 'infra/scripts/phase/tests', '.claude/hooks/tests'):
            for path in sorted((REPOSITORY / directory).glob('*.py')):
                if path.name != 'test_mac_checks.py' and 'not supported on macOS' in path.read_text():
                    guarded.append(f'{directory}/{path.name}')
        self.assertEqual(sorted(guarded), sorted(expected))
        load = 'import runpy, sys; sys.platform = "darwin"; runpy.run_path(sys.argv[1])'
        for path in expected:
            with self.subTest(path=path):
                result = subprocess.run([sys.executable, '-c', load, path], cwd=REPOSITORY,
                                        capture_output=True, text=True, timeout=60)
                self.assertEqual((result.returncode, result.stdout, result.stderr),
                                 (1, '', guard_message(path) + '\n'))


if __name__ == '__main__':
    unittest.main()
