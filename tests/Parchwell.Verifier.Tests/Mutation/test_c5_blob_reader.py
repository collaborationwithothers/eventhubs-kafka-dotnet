import functools
import subprocess
import unittest
from unittest import mock

import c5_runtime as runtime


def historical():
    return 'a346c0b320fe366f48f5d56a88285f063447b312'


def head():
    return runtime.git('rev-parse', 'HEAD').decode().strip()


def show(ref, path):
    return subprocess.run(['git', '-C', str(runtime.REPO), 'show', f'{ref}:{path}'],
                          check=True, stdout=subprocess.PIPE).stdout


class BlobReaderTests(unittest.TestCase):
    def setUp(self):
        self.clear_caches()
        self.addCleanup(self.clear_caches)

    def clear_caches(self):
        runtime._BLOBS.clear()
        runtime._tree.cache_clear()
        runtime.proof_tree.cache_clear()
        runtime.execution_runner.cache_clear()
        runtime._descends_from_with.cache_clear()

    def test_batch_read_equals_git_show(self):
        for ref in (historical(), head()):
            paths = sorted(p for p in runtime.files(ref) if p.startswith('src/Parchwell.Verifier/'))
            self.assertTrue(paths)
            for path in paths:
                with self.subTest(ref=ref, path=path):
                    self.assertEqual(show(ref, path), runtime.blob(ref, path))

    def test_files_equal_git_ls_tree(self):
        names = runtime.git('ls-tree', '-r', '--name-only', '-z', historical())
        self.assertEqual(set(names.decode().rstrip('\0').split('\0')), runtime.files(historical()))

    def test_a_ref_name_reads_like_its_commit(self):
        commit = head()
        by_name = runtime.blob('HEAD', 'global.json')
        # A name can move, so nothing read through it is kept.
        self.assertEqual(0, runtime._tree.cache_info().currsize)
        self.assertEqual({}, runtime._BLOBS)
        self.assertEqual(runtime.blob(commit, 'global.json'), by_name)

    def test_missing_path_and_missing_commit_fail_as_before(self):
        for ref, path in ((historical(), 'no/such/file'), ('0' * 40, 'global.json')):
            with self.subTest(ref=ref, path=path), self.assertRaises(subprocess.CalledProcessError):
                runtime.blob(ref, path)

    def test_replaced_git_is_used(self):
        with mock.patch.object(runtime, 'git', return_value=b'synthetic') as git:
            self.assertEqual(b'synthetic', runtime.blob(historical(), 'global.json'))
        git.assert_called_once_with('show', f'{historical()}:global.json')

    def test_cached_git_uses_the_batch_read(self):
        expected = show(historical(), 'global.json')
        with mock.patch.object(runtime, 'git', functools.cache(runtime.git)), \
             mock.patch.object(subprocess, 'Popen', side_effect=subprocess.Popen) as popen:
            self.assertEqual(expected, runtime.blob(historical(), 'global.json'))
        self.assertEqual([], [c for c in popen.call_args_list if 'show' in c.args[0]])

    def test_a_foreign_batch_answer_is_rejected(self):
        expected = show(historical(), 'global.json')
        real = subprocess.run
        for answer in ('{asked} missing\n', '{other} blob 1\nx\n', '{asked} tree 1\nx\n',
                       '{asked} blob\n', '{asked} blob x\nx\n'):
            def run(command, *args, **kwargs):
                if command[-2:] != ['cat-file', '--batch']:
                    return real(command, *args, **kwargs)
                asked = kwargs['input'].decode().strip()
                output = answer.format(asked=asked, other='0' * 40).encode()
                return subprocess.CompletedProcess(command, 0, output, b'')
            with self.subTest(answer=answer):
                with mock.patch.object(subprocess, 'run', side_effect=run), \
                     self.assertRaises(subprocess.CalledProcessError):
                    runtime.blob(historical(), 'global.json')
                self.assertEqual({}, runtime._BLOBS)
        self.assertEqual(expected, runtime.blob(historical(), 'global.json'))

    def test_a_short_or_failed_batch_answer_is_rejected(self):
        real = subprocess.run
        for code, body in ((0, '{asked} blob 5\nx\n'), (0, '{asked} blob 1\nx'), (1, '{asked} blob 1\nx\n')):
            def run(command, *args, **kwargs):
                if command[-2:] != ['cat-file', '--batch']:
                    return real(command, *args, **kwargs)
                if code and kwargs.get('check'):
                    raise subprocess.CalledProcessError(code, command)
                output = body.format(asked=kwargs['input'].decode().strip()).encode()
                return subprocess.CompletedProcess(command, code, output, b'')
            with self.subTest(code=code, body=body):
                with mock.patch.object(subprocess, 'run', side_effect=run), \
                     self.assertRaises(subprocess.CalledProcessError):
                    runtime.blob(historical(), 'global.json')
                self.assertEqual({}, runtime._BLOBS)

    def test_a_partly_good_batch_answer_keeps_nothing(self):
        real = subprocess.run
        oids = [runtime._tree(historical())[path][1] for path in ('global.json', 'Directory.Build.props')]

        def run(command, *args, **kwargs):
            if command[-2:] != ['cat-file', '--batch']:
                return real(command, *args, **kwargs)
            output = f'{oids[0]} blob 1\nx\n{oids[1]} missing\n'.encode()
            return subprocess.CompletedProcess(command, 0, output, b'')
        with mock.patch.object(subprocess, 'run', side_effect=run), \
             self.assertRaises(subprocess.CalledProcessError):
            runtime._read_blobs(oids)
        self.assertEqual({}, runtime._BLOBS)

    def test_input_maps_starts_a_bounded_number_of_processes(self):
        ref = head()
        self.clear_caches()
        with mock.patch.object(subprocess, 'Popen', side_effect=subprocess.Popen) as popen:
            shared, targets = runtime.input_maps(ref)
        self.assertLess(popen.call_count, 20)
        self.assertGreater(len(shared) + len(targets), 400)

    def test_execution_runner_is_a_function_of_its_bytes(self):
        data = runtime.blob(head(), runtime.RUNNER)
        first = runtime.execution_runner(data)
        self.assertEqual(first, runtime.execution_runner(data))
        self.assertNotEqual(first, runtime.execution_runner(data + b'# one more byte\n'))
