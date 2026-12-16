import hashlib
import io
import json
from pathlib import Path
import stat
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError
import zipfile

import c5_campaign
import c5_recovered_artifacts as recovered


class Response(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()


def archive(entries):
    data = io.BytesIO()
    with zipfile.ZipFile(data, 'w') as zipped:
        for name, content in entries:
            zipped.writestr(name, content)
    return data.getvalue()


def artifact(name, number, data=b'zip', *, run_id=11, commit='a' * 40, expired=False):
    return {
        'name': name,
        'id': number,
        'expired': expired,
        'size_in_bytes': len(data),
        'digest': 'sha256:' + hashlib.sha256(data).hexdigest(),
        'workflow_run': {'id': run_id, 'head_sha': commit},
    }


def make_run(run_id, attempt, commit='a' * 40, repo='owner/repo', created_at='2026-01-01T00:00:00Z'):
    return {
        'id': run_id,
        'run_attempt': attempt,
        'path': c5_campaign.PATHS['coordinator'],
        'event': 'workflow_dispatch',
        'head_branch': 'main',
        'head_sha': commit,
        'repository': {'full_name': repo},
        'head_repository': {'full_name': repo},
        'created_at': created_at,
    }


def make_manifest(schema=2, *, shards=('s1', 's2'), origins=None, attempt=2, commit='a' * 40, repo='owner/repo'):
    origins = origins or {'s1': 1, 's2': attempt}
    manifest = {
        'schema': schema,
        'repository': repo,
        'commit': commit,
        'runs': {
            'coordinator': {
                'id': 11,
                'attempt': attempt if schema == 2 else 1,
                'path': c5_campaign.PATHS['coordinator'],
                'created_at': '2026-01-01T00:00:00Z',
            },
        },
        'shards': {
            shard: {
                'target': f'{shard}.cs',
                'run_id': '11',
                'run_attempt': str(origins[shard] if schema == 2 else 1),
            }
            for shard in shards
        },
        'incomplete_reasons': [],
    }
    if schema == 2:
        manifest['runs']['coordinator']['first_created_at'] = '2025-12-31T23:55:00Z'
    return manifest


class RecoveredCatalogTests(unittest.TestCase):
    def test_recovered_catalog_skips_api_when_no_earlier_attempt_shards(self):
        layout = {'coordinator': {'s1': 's1.cs', 's2': 's2.cs'}}
        manifest = make_manifest(schema=2, origins={'s1': 2, 's2': 2}, attempt=2)

        class NeverCalled:
            def request(self, path, consume):
                raise AssertionError(f'unexpected request {path}')

        self.assertEqual(
            recovered.recovered_catalog(NeverCalled(), 'owner/repo', manifest, 'a' * 40, layout),
            ({}, set()),
        )

    def test_recovered_catalog_selects_only_earlier_attempt_coordinator_shards(self):
        layout = {'coordinator': {'s1': 's1.cs', 's2': 's2.cs', 's3': 's3.cs'}}
        manifest = make_manifest(
            schema=2,
            shards=('s1', 's2', 's3'),
            origins={'s1': 1, 's2': 2, 's3': 3},
            attempt=3,
        )
        run = make_run(11, 3)
        a_s1 = artifact('c5-mutation-11-1-s1', 101)
        a_s2 = artifact('c5-mutation-11-2-s2', 102)
        stale_s1 = artifact('c5-mutation-11-2-s1', 103)
        current_s3 = artifact('c5-mutation-11-3-s3', 104)
        pages = iter([
            run,
            {'total_count': 4, 'artifacts': [a_s1, stale_s1, current_s3, a_s2]},
        ])

        class Fake:
            def __init__(self):
                self.paths = []

            def request(self, path, consume):
                self.paths.append(path)
                return json.dumps(next(pages)).encode()

        transport = Fake()
        found, missing = recovered.recovered_catalog(transport, 'owner/repo', manifest, 'a' * 40, layout)
        self.assertEqual(missing, set())
        self.assertEqual(set(found), {'c5-mutation-11-1-s1', 'c5-mutation-11-2-s2'})
        self.assertEqual(
            transport.paths,
            [
                '/repos/owner/repo/actions/runs/11/attempts/3',
                '/repos/owner/repo/actions/runs/11/artifacts?per_page=100&page=1',
            ],
        )

    def test_catalog_rejects_expired_duplicate_or_foreign_artifacts_and_reports_missing(self):
        identity = {'id': 11, 'attempt': 2, 'created_at': '2026-01-01T00:00:00Z'}
        run = make_run(11, 2)
        expected = artifact('c5-mutation-11-1-s1', 101)

        with patch.object(c5_campaign, 'validate_run', return_value=c5_campaign.timestamp(identity['created_at'])):
            class MissingFake:
                def request(self, path, consume):
                    return json.dumps({'total_count': 1, 'artifacts': [artifact('c5-mutation-11-2-s1', 109)]}).encode()

            found, missing = recovered.catalog(MissingFake(), 'owner/repo', identity, 'a' * 40, ['s1'], {'s1': 1})
            self.assertEqual(found, {})
            self.assertEqual(missing, {'c5-mutation-11-1-s1'})

            for rows in (
                [expected, expected],
                [{**expected, 'expired': True}],
                [{**expected, 'id': 0}],
                [{**expected, 'workflow_run': {'id': 12, 'head_sha': 'a' * 40}}],
                [{**expected, 'workflow_run': {'id': 11, 'head_sha': 'b' * 40}}],
            ):
                class BadFake:
                    def request(self, path, consume):
                        return json.dumps({'total_count': len(rows), 'artifacts': rows}).encode()

                with self.subTest(rows=rows), self.assertRaises(ValueError):
                    recovered.catalog(BadFake(), 'owner/repo', identity, 'a' * 40, ['s1'], {'s1': 1})


class DownloadAndExtractTests(unittest.TestCase):
    def test_download_verifies_digest_size_and_extracts(self):
        payload = archive([('receipt.json', b'{}'), ('sub/report.json', b'{"ok":true}')])
        art = artifact('c5-mutation-11-1-s1', 101, payload)

        class Fake:
            def request(self, path, consume):
                return consume(Response(payload), recovered.time.monotonic() + 10)

        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            recovered.download(Fake(), 'owner/repo', art['name'], art, out)
            self.assertTrue((out / art['name'] / 'receipt.json').is_file())
            self.assertEqual((out / art['name'] / 'sub/report.json').read_bytes(), b'{"ok":true}')
            with self.assertRaisesRegex(recovered.DownloadError, 'already exists'):
                recovered.download(Fake(), 'owner/repo', art['name'], art, out)

    def test_download_rejects_digest_and_size_mismatch(self):
        payload = archive([('receipt.json', b'{}')])
        bad_digest = artifact('c5-mutation-11-1-s1', 101, payload)
        bad_digest['digest'] = 'sha256:' + ('0' * 64)
        bad_size = artifact('c5-mutation-11-1-s1', 102, payload)
        bad_size['size_in_bytes'] = len(payload) - 1

        class Fake:
            def request(self, path, consume):
                return consume(Response(payload), recovered.time.monotonic() + 10)

        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            with self.assertRaisesRegex(recovered.DownloadError, 'size or digest mismatch'):
                recovered.download(Fake(), 'owner/repo', bad_digest['name'], bad_digest, out)
            with self.assertRaisesRegex(recovered.DownloadError, 'size mismatch'):
                recovered.download(Fake(), 'owner/repo', bad_size['name'], bad_size, out)

    def test_extract_rejects_traversal_symlink_and_missing_receipt(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            for label, entries, pattern in (
                ('traversal', [('receipt.json', b'{}'), ('../escape.txt', b'x')], 'unsafe or duplicate'),
                ('missing_receipt', [('other.json', b'{}')], 'missing receipt.json'),
            ):
                zip_path = base / f'{label}.zip'
                zip_path.write_bytes(archive(entries))
                dest = base / f'{label}_out'
                dest.mkdir()
                with self.subTest(label=label), self.assertRaisesRegex(recovered.DownloadError, pattern):
                    recovered.extract(zip_path, dest)

            sym_zip = base / 'symlink.zip'
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, 'w') as zipped:
                zipped.writestr('receipt.json', b'{}')
                info = zipfile.ZipInfo('link')
                info.external_attr = (stat.S_IFLNK | 0o777) << 16
                zipped.writestr(info, 'target')
            sym_zip.write_bytes(buf.getvalue())
            sym_dest = base / 'sym_out'
            sym_dest.mkdir()
            with self.assertRaisesRegex(recovered.DownloadError, 'unsafe or duplicate'):
                recovered.extract(sym_zip, sym_dest)

    def test_redirect_rejects_non_https(self):
        handler = recovered.HTTPSRedirect()
        req = recovered.Request('https://api.github.com/x')
        with self.assertRaisesRegex(recovered.DownloadError, 'non-HTTPS redirect'):
            handler.redirect_request(req, None, 302, 'Found', {}, 'http://example.com/archive.zip')


class MainEntrypointTests(unittest.TestCase):
    def test_main_schema_1_is_noop_without_token_or_network(self):
        layout = {'coordinator': {'s1': 's1.cs', 's2': 's2.cs'}}
        manifest = make_manifest(schema=1)
        with tempfile.TemporaryDirectory() as tmp:
            manifest_path = Path(tmp) / 'campaign.json'
            manifest_path.write_text(json.dumps(manifest), encoding='utf-8')
            out_dir = Path(tmp) / 'input'
            with patch.object(c5_campaign, 'matrices', return_value=layout), \
                    patch.dict(c5_campaign.c5_workflow.SHARDS, layout['coordinator'], clear=True), \
                    patch.object(recovered, 'Transport', side_effect=AssertionError('should not contact network')), \
                    patch.dict('os.environ', {}, clear=True), \
                    patch('sys.argv', ['c5_recovered_artifacts.py', '--repository', 'owner/repo',
                                        '--commit', 'a' * 40, '--manifest', str(manifest_path),
                                        '--output-dir', str(out_dir)]):
                self.assertEqual(recovered.main(), 0)
            self.assertFalse(out_dir.exists())

    def test_main_schema_2_downloads_earlier_attempt_and_fails_when_missing(self):
        layout = {'coordinator': {'s1': 's1.cs', 's2': 's2.cs'}}
        manifest = make_manifest(schema=2, origins={'s1': 1, 's2': 2}, attempt=2)
        payload = archive([('receipt.json', b'{"shard":"s1"}')])
        art = artifact('c5-mutation-11-1-s1', 101, payload)
        run = make_run(11, 2)

        class FakeTransport:
            def __init__(self, token):
                self.token = token

            def request(self, path, consume):
                if path.endswith('/attempts/2'):
                    return consume(Response(json.dumps(run).encode()), recovered.time.monotonic() + 10)
                if '/artifacts?' in path:
                    return consume(Response(json.dumps({'total_count': 1, 'artifacts': [art]}).encode()),
                                   recovered.time.monotonic() + 10)
                if path.endswith('/101/zip'):
                    return consume(Response(payload), recovered.time.monotonic() + 10)
                raise AssertionError(f'unexpected path {path}')

        with tempfile.TemporaryDirectory() as tmp:
            manifest_path = Path(tmp) / 'campaign.json'
            manifest_path.write_text(json.dumps(manifest), encoding='utf-8')
            out_dir = Path(tmp) / 'input'
            with patch.object(c5_campaign, 'matrices', return_value=layout), \
                    patch.dict(c5_campaign.c5_workflow.SHARDS, layout['coordinator'], clear=True), \
                    patch.object(recovered, 'Transport', FakeTransport), \
                    patch.dict('os.environ', {'GH_TOKEN': 'synthetic-token'}), \
                    patch('sys.argv', ['c5_recovered_artifacts.py', '--repository', 'owner/repo',
                                        '--commit', 'a' * 40, '--manifest', str(manifest_path),
                                        '--output-dir', str(out_dir)]):
                self.assertEqual(recovered.main(), 0)
            self.assertTrue((out_dir / 'c5-mutation-11-1-s1/receipt.json').is_file())
            self.assertFalse((out_dir / 'c5-mutation-11-2-s2').exists())

            missing_out = Path(tmp) / 'missing_out'

            class EmptyArtifactsTransport(FakeTransport):
                def request(self, path, consume):
                    if '/artifacts?' in path:
                        return consume(Response(json.dumps({'total_count': 0, 'artifacts': []}).encode()),
                                       recovered.time.monotonic() + 10)
                    return super().request(path, consume)

            with patch.object(c5_campaign, 'matrices', return_value=layout), \
                    patch.dict(c5_campaign.c5_workflow.SHARDS, layout['coordinator'], clear=True), \
                    patch.object(recovered, 'Transport', EmptyArtifactsTransport), \
                    patch.dict('os.environ', {'GH_TOKEN': 'synthetic-token'}), \
                    patch('sys.argv', ['c5_recovered_artifacts.py', '--repository', 'owner/repo',
                                        '--commit', 'a' * 40, '--manifest', str(manifest_path),
                                        '--output-dir', str(missing_out)]):
                self.assertEqual(recovered.main(), 1)


if __name__ == '__main__':
    unittest.main()
