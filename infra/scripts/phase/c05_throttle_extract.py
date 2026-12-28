#!/usr/bin/env python3
"""Copy throttle and fetch counters of one finished run out of the evidence archive, for C05.

Run by the manual workflow .github/workflows/c05-throttle-extract.yml, on K03's consumer run 51026268123 only. It
checks each archive manifest and each client statistics object against pinned SHA-256 values and writes the counters
that docs/operations/c05-throttle-extract.md lists. It only reads from Azure.
"""
import argparse
import importlib.util
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import zipfile
import zlib

# The C18 extract already downloads a run artifact without sending the token to the redirect target, and reads one
# archive object with `az` and checks its size and hash. Its failure reasons are the ones this script uses.
_spec = importlib.util.spec_from_file_location(
    'c18_attribution_extract', Path(__file__).resolve().parent / 'c18_attribution_extract.py')
_c18 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_c18)
Failure = _c18.Failure

SOURCE_RUN_ID = '51026268123'
SOURCE_COMMIT = '98de1552251e51ebf25544ce02df58135b6c0de8'
RUN_ID = 'k03-51026268123-1'

# Phase -> (archive-manifest artifact ID, SHA-256 of its archive-manifest.json member).
MANIFESTS = {
    'C0': (17542060369, '9ac1747b83ee3cecaa8be891e7781ab3542daa1736849141e6659200ea1ee799'),
    'C1': (17547942871, 'd557e1301ae17a7233ed9649da71a7d6073a2f56e7ba74acc7f74231cd7da26e'),
}

# The 15 members that left statistics: phase, repeat, role, job and pod UID, bytes, SHA-256.
MEMBERS = (
    ('C0', 1, 'subject', 'k03-51026268123-1-c0-r1-consumer-subject/b7a7afa8-fb2e-46fd-9f8d-ba9d2c341ded',
     3004113, '4ac88de899d1b3b390e3d196a50b8449fcd4d644f0efa106721739cb7225c07b'),
    ('C0', 1, 'witness', 'k03-51026268123-1-c0-r1-consumer-witness/59febd5d-921a-4ad3-b6c6-4dd804830d35',
     3005760, '8007a9dad172d2689bd164f7243ca655fbd7bf8866a731855c8d2533c4c3d025'),
    ('C0', 2, 'subject', 'k03-51026268123-1-c0-r2-consumer-subject/c7b9e48b-efab-4761-8c7c-d297fc94dad9',
     2913473, 'c6f86a9dabeefb021e18be488d1b201ef7065cf0655e0629dd8ca8e1575285f3'),
    ('C0', 2, 'witness', 'k03-51026268123-1-c0-r2-consumer-witness/8232eff0-099c-4237-9572-f495f128cad8',
     3008771, 'c8c5252b6c79c6bc70a44323af183da5e9475a28eab4d92b16d2c129760e0c4b'),
    ('C0', 3, 'subject', 'k03-51026268123-1-c0-r3-consumer-subject/471d1649-6285-4732-9c85-7c7994fa4ff3',
     3009371, '9930882ee2303a84907ff5ffbb94a2533636c0c2cfc5ba848f2910bb4794112a'),
    ('C0', 3, 'witness', 'k03-51026268123-1-c0-r3-consumer-witness/4dd8eb68-24e1-46da-87d6-ee990cca2d08',
     2916995, '5e4498b7383da47bfda2ebdd90970d1c55787e3f990f1f20c4f36ec224001a04'),
    ('C0', 4, 'subject', 'k03-51026268123-1-c0-r4-consumer-subject/48f1369f-dd76-4796-9dfe-d1e86aa802e6',
     3008399, '9fd6a1084531fdd8b11a70352745d8212761aba02071a49ac128e66abf3ef99e'),
    ('C0', 4, 'witness', 'k03-51026268123-1-c0-r4-consumer-witness/6964abda-c668-4834-8deb-3c12d409b7c9',
     3009692, 'ff875c081c03c168f35a6cd3a44501719e87cfde2d7db0140195e2c5de85a6e5'),
    ('C0', 5, 'subject', 'k03-51026268123-1-c0-r5-consumer-subject/47db70fa-a4dd-46e1-b156-0603c521c636',
     2914287, '85e163a98f81ee69b12848bb6f54e9b05d6d7de10ed8753e8b1a91f16a063358'),
    ('C0', 5, 'witness', 'k03-51026268123-1-c0-r5-consumer-witness/01cd9a6f-3be7-4764-a02c-85a5f61b9d03',
     3009703, 'f203076177e8802183e645e3999ade44d6a5fedeecea20afa8233590b2057354'),
    ('C1', 1, 'witness', 'k03-51026268123-1-c1-r1-consumer-witness/e5352497-36c0-4f56-9169-79c0546f7cc5',
     2923730, '7022bd95f7c06911a89b2cad420c390cc95559407bf696c9dab88ade86168f39'),
    ('C1', 2, 'witness', 'k03-51026268123-1-c1-r2-consumer-witness/27c4dff4-a79b-4c58-a3e6-c989e937ae71',
     3021878, '55802bcca5f0d6cab5581ce59fa58bf48ab9b075abc99a01c26c7c13b0e56585'),
    ('C1', 3, 'witness', 'k03-51026268123-1-c1-r3-consumer-witness/f16da4c1-cf01-4895-8040-f5af531ee027',
     2929787, 'e4bc016fab271252ef45518f245f9d985da087d6ce82817acd3704c7b67d2a15'),
    ('C1', 4, 'witness', 'k03-51026268123-1-c1-r4-consumer-witness/37eafc12-b5c1-4199-90d4-868c7654cf65',
     3024785, 'b9923006a16118a0cc02277d300336cd4b41972e137092d75e7db647e44a7240'),
    ('C1', 5, 'witness', 'k03-51026268123-1-c1-r5-consumer-witness/c31e8adb-f767-4b11-b97e-2a96d6b0609d',
     2928778, '79bc3b5819f7914e75ad275da462a2abab9b85f67695bcb957a560a029cfedc5'),
)


def destination_name(phase, member):
    return (f'v1/{SOURCE_COMMIT}/{SOURCE_RUN_ID}/1/{RUN_ID}/{phase}/objects/native-monitoring/{RUN_ID}/{phase}/'
            f'{member}/native-monitoring/raw-000001-0000000001.jsonl')


# Phase, repeat, role, destination_name, bytes, SHA-256, as each manifest records them.
OBJECTS = tuple((phase, repeat, role, destination_name(phase, member), size, digest)
                for phase, repeat, role, member, size, digest in MEMBERS)

SOURCES = ('configured', 'learned', 'internal', 'logical')
BROKER_COUNTERS = ('rx', 'rxbytes', 'rxerrs', 'req_timeouts', 'rxcorriderrs', 'disconnects')
WINDOW = ('cnt', 'min', 'max', 'sum')


def read_manifest(phase, fetch):
    artifact_id, expected = MANIFESTS[phase]
    try:
        member = zipfile.ZipFile(io.BytesIO(fetch(artifact_id))).read('archive-manifest.json')
    except (zipfile.BadZipFile, KeyError, OSError, zlib.error, EOFError, NotImplementedError, RuntimeError):
        raise Failure('manifest_hash_mismatch')
    if _c18.sha256(member) != expected:
        raise Failure('manifest_hash_mismatch')
    try:
        return json.loads(member)
    except ValueError:
        raise Failure('manifest_hash_mismatch')


def check_objects(phase, manifest):
    listed = {}
    for entry in manifest.get('objects', []) if isinstance(manifest.get('objects'), list) else []:
        if isinstance(entry, dict):
            listed[entry.get('destination_name')] = entry
    for item_phase, _, _, name, size, digest in OBJECTS:
        if item_phase != phase:
            continue
        entry = listed.get(name)
        if (entry is None or entry.get('bytes') != size or entry.get('sha256') != digest
                or entry.get('gap_code') is not None):
            raise Failure('manifest_object_mismatch')


def _unique_object(pairs):
    value = dict(pairs)
    if len(value) != len(pairs):
        raise ValueError('duplicate key')
    return value


def _load_object(text):
    value = json.loads(text, object_pairs_hook=_unique_object)
    if not isinstance(value, dict):
        raise ValueError('not an object')
    return value


def parse_reports(data):
    """Return the client reports of one raw statistics object, in report order."""
    lines = data.split(b'\n')
    if lines[-1] == b'':
        lines.pop()
    reports = []
    try:
        for line in lines:
            row = _load_object(line.decode('utf-8'))
            if (set(row) != {'client_ordinal', 'report_ordinal', 'raw'}
                    or type(row['client_ordinal']) is not int or row['client_ordinal'] != 1
                    or type(row['report_ordinal']) is not int or row['report_ordinal'] != len(reports) + 1
                    or not isinstance(row['raw'], str)):
                raise ValueError('row')
            reports.append(_load_object(row['raw']))
    except (ValueError, RecursionError):
        raise Failure('object_parse_failed')
    if not reports:
        raise Failure('object_parse_failed')
    return reports


def _number(container, key, minimum=0):
    value = container.get(key) if isinstance(container, dict) else None
    if type(value) is not int or value < minimum:
        raise Failure('statistics_shape_invalid')
    return value


def _broker(handle, broker):
    if not isinstance(broker, dict) or broker.get('source') not in SOURCES:
        raise Failure('statistics_shape_invalid')
    item = {'handle': handle, 'source': broker['source'], 'nodeid': _number(broker, 'nodeid', -1),
            'req_fetch': _number(broker.get('req'), 'Fetch')}
    for key in BROKER_COUNTERS:
        item[key] = _number(broker, key)
    window = {key: _number(broker.get('throttle'), key) for key in WINDOW}
    if window['cnt'] == 0 and (window['min'] or window['max'] or window['sum']):
        raise Failure('statistics_shape_invalid')
    for key in WINDOW:
        item[f'throttle_{key}'] = window[key]
    return item


def project(reports):
    """Keep only the published counters. A broker's name holds the namespace host name, so a number replaces it."""
    handles, kept, age = {}, [], None
    for ordinal, report in enumerate(reports, start=1):
        brokers = report.get('brokers')
        if report.get('type') != 'consumer' or not isinstance(brokers, dict) or not brokers:
            raise Failure('statistics_shape_invalid')
        item = {'report_ordinal': ordinal}
        for key in ('time', 'age', 'rxmsgs', 'rxmsg_bytes'):
            item[key] = _number(report, key)
        if age is not None and item['age'] <= age:
            raise Failure('statistics_shape_invalid')
        age = item['age']
        item['brokers'] = [_broker(handles.setdefault(name, len(handles) + 1), broker)
                           for name, broker in brokers.items()]
        kept.append(item)
    return kept


def dump(value):
    return json.dumps(value, indent=1, ensure_ascii=True) + '\n'


def extract(out, fetch=_c18.fetch_artifact, command=_c18.run_az):
    """Run every check, then write the two output files. Writes nothing when a check fails."""
    manifests = {phase: read_manifest(phase, fetch) for phase in MANIFESTS}
    accounts = {phase: _c18.account_of(manifests[phase]) for phase in MANIFESTS}
    for phase in MANIFESTS:
        check_objects(phase, manifests[phase])
    members, objects = [], []
    with tempfile.TemporaryDirectory(prefix='c05-throttle-spool-') as spool:
        for phase, repeat, role, name, size, digest in OBJECTS:
            data = _c18.download(accounts[phase], name, size, digest, spool, command)
            reports = project(parse_reports(data))
            members.append({'phase': phase, 'repeat': repeat, 'role': role, 'reports': reports})
            objects.append({'phase': phase, 'repeat': repeat, 'role': role, 'destination_name': name, 'bytes': size,
                            'sha256': digest, 'reports_read': len(reports)})
    rows = {'schema_version': 1, 'kind': 'c05_throttle_rows', 'run_id': RUN_ID, 'members': members}
    receipt = {'schema_version': 1, 'kind': 'c05_throttle_extract_receipt',
               'github_run_id': os.environ.get('GITHUB_RUN_ID', ''),
               'github_run_attempt': int(os.environ.get('GITHUB_RUN_ATTEMPT', '0') or 0),
               'source_commit': os.environ.get('GITHUB_SHA', ''), 'source_run_id': SOURCE_RUN_ID,
               'manifests': [{'phase': phase, 'artifact_id': MANIFESTS[phase][0], 'sha256': MANIFESTS[phase][1]}
                             for phase in MANIFESTS],
               'objects': objects}
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    (out / 'c05-throttle-rows.json').write_text(dump(rows), encoding='utf-8')
    (out / 'extract-receipt.json').write_text(dump(receipt), encoding='utf-8')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True)
    arguments = parser.parse_args(argv)
    try:
        extract(arguments.out)
    except Failure as failure:
        print(f'c05_throttle_extract_failed reason={failure.reason}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
