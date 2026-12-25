#!/usr/bin/env python3
"""Check that the published-inputs container works, before anything is kept in it.

Run by the manual workflow .github/workflows/published-inputs-smoke.yml. It creates, reads and deletes one synthetic
blob in published-inputs, reads one judge input of each older published phase from run-evidence, and measures the free
disk space. docs/operations/published-inputs-smoke.md describes the checks and the report.
"""
import argparse
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile

# The C18 extract already downloads a public run artifact without sending the token to the redirect target.
_spec = importlib.util.spec_from_file_location(
    'c18_attribution_extract', Path(__file__).resolve().parents[1] / 'phase/c18_attribution_extract.py')
_extract = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_extract)

NEW_CONTAINER = 'published-inputs'
OLD_CONTAINER = 'run-evidence'
MINIMUM_FREE_BYTES = 5_000_000_000  # Policy value: room for one result's inputs and a .NET build.
CALL_SECONDS = 90  # The CLI session wrapper stops a call after 60 seconds.

# The archive manifest of K03 phase C1 names the archive account. Its artifact is the last of the 22 to expire.
ACCOUNT_MANIFEST = (17547942871, 'd557e1301ae17a7233ed9649da71a7d6073a2f56e7ba74acc7f74231cd7da26e')

# One consumer record of repeat 1 for each older published phase, in the order in which the archive deletes them:
# scenario, phase, blob name, bytes, SHA-256. The last three are copied from the phase's archive manifest.
SAMPLES = (
    ('C03', 'C0',
     'v1/a1cf429dc7a57827c2a3d5bb658ae290f5ea9145/44562323424/1/c03-44562323424-1/C0/objects/consumer-record/c03-44562323424-1/C0/r1/consumer/c03-44562323424-1-c0-r1-consumer-subject-7sg4r/record/000000.jsonl',
     61387, 'c06ebf2d9a5072a631796eb035b9900e13b7c20ff6f36a2303cc9419a590c3da'),
    ('C03', 'C1',
     'v1/a1cf429dc7a57827c2a3d5bb658ae290f5ea9145/44562323424/1/c03-44562323424-1/C1/objects/consumer-record/c03-44562323424-1/C1/r1/consumer/c03-44562323424-1-c1-r1-consumer-subject-sczct/record/000000.jsonl',
     72695, '5d908db8715d35df688a941b27a5b78f793d06a2947f4b0d8af133ff8f769078'),
    ('C10', 'C0',
     'v1/f23fa035405cb13699235b03e98f058b3cd6cf25/45074268881/1/c10-45074268881-1/C0/objects/consumer-record/c10-45074268881-1/C0/r1/consumer/c10-45074268881-1-c0-r1-consumer-subject-2d4t6/record/000000.jsonl',
     64908, '6c4f741e042ef956454590e10baca5ce82007a06935f231009cf3bb215c1ea9a'),
    ('C10', 'C1',
     'v1/f23fa035405cb13699235b03e98f058b3cd6cf25/45074268881/1/c10-45074268881-1/C1/objects/consumer-record/c10-45074268881-1/C1/r1/consumer/c10-45074268881-1-c1-r1-consumer-subject-d6kwf/record/000000.jsonl',
     64904, '590c004266d1c4e4f093d87dcb6a5e1db3230658520c8d3eb06277a5f45569a1'),
    ('C01', 'C0',
     'v1/2d370de00059df30506154c1fd504d0f81d237bc/45124695288/1/c01-45124695288-1/C0/objects/consumer-record/c01-45124695288-1/C0/r1/consumer/c01-45124695288-1-c0-r1-consumer-subject-zz6sv/record/000000.jsonl',
     432, '0542f188df5c1cbd94fd3283b17714b3b3b34b1411c3b97d4c10efa68242ddf1'),
    ('C01', 'C1',
     'v1/2d370de00059df30506154c1fd504d0f81d237bc/45124695288/1/c01-45124695288-1/C1/objects/consumer-record/c01-45124695288-1/C1/r1/consumer/c01-45124695288-1-c1-r1-consumer-subject-ckqxz/record/000000.jsonl',
     432, '2cbe8f7e2e39f06d4ef2219ca1c663fadd9ddcbbdd08e8f326efde7170b4e108'),
    ('C18', 'C0',
     'v1/0f16553f64a0a636e0699c58c06b9f7f941dc2d4/46239450604/1/c18-46239450604-1/C0/objects/consumer-record/c18-46239450604-1/C0/r1/consumer/c18-46239450604-1-c0-r1-consumer-subject-cxsrq/record/000000.jsonl',
     64637, '0db52608ba74066294c091add44c7cd5c351571b5190a991eb8c88f9abde71bb'),
    ('C18', 'C1',
     'v1/0f16553f64a0a636e0699c58c06b9f7f941dc2d4/46239450604/1/c18-46239450604-1/C1/objects/consumer-record/c18-46239450604-1/C1/r1/consumer/c18-46239450604-1-c1-r1-consumer-subject-pbvg5/record/000000.jsonl',
     68041, 'e0a4b59d8e6cb5f201ea78cd12b98c5d51293c31b1ff5c7f8e8c42af5ab1d6ed'),
    ('C06', 'C0',
     'v1/e59c6641598022e9530733a679f4a6cc8c275a91/47200909496/1/c06-47200909496-1/C0/objects/consumer-record/c06-47200909496-1/C0/r1/consumer/c06-47200909496-1-c0-r1-consumer-subject-6222v/record/000000.jsonl',
     106838, 'd5e4b0f9e1008408d3c88e582e3c61b9eae8823197daca759295eaae3b63ca67'),
    ('C06', 'C1',
     'v1/e59c6641598022e9530733a679f4a6cc8c275a91/47200909496/1/c06-47200909496-1/C1/objects/consumer-record/c06-47200909496-1/C1/r1/consumer/c06-47200909496-1-c1-r1-consumer-subject-djx6x/record/000000.jsonl',
     69664, '13ba0a4c87ee07df3c5681623e3d3f0e9b7a07be0a0b03af45e1411342353d7c'),
    ('C04', 'C0',
     'v1/d6cecec5e7b76fbfb7d982d499d22a9d1f5605e8/47620005983/1/c04-47620005983-1/C0/objects/consumer-record/c04-47620005983-1/C0/r1/consumer/c04-47620005983-1-c0-r1-consumer-subject-gvgdt/record/000000.jsonl',
     8960, '4124e4ab501eb149343fcf33dd521cddc1b0dd3365b7953c0a08784d717ad6a1'),
    ('C04', 'C1',
     'v1/d6cecec5e7b76fbfb7d982d499d22a9d1f5605e8/47620005983/1/c04-47620005983-1/C1/objects/consumer-record/c04-47620005983-1/C1/r1/consumer/c04-47620005983-1-c1-r1-consumer-subject-26kwl/record/000000.jsonl',
     353939, 'f16beba0d57888c3535aff173d3aba3e0c40fa395b3940388fc960adc4c6e018'),
    ('C02', 'C0',
     'v1/ecf3a1bbbc94548f2064e9bf09e6c87dc330e76b/48003688179/1/c02-48003688179-1/C0/objects/consumer-record/c02-48003688179-1/C0/r1/consumer/c02-48003688179-1-c0-r1-consumer-subject-dw2jw/record/000000.jsonl',
     67403, '2afd84971927baa693821ba7e79b2db360dc93b2db3492e90dd60045d821f654'),
    ('C02', 'C1',
     'v1/ecf3a1bbbc94548f2064e9bf09e6c87dc330e76b/48003688179/1/c02-48003688179-1/C1/objects/consumer-record/c02-48003688179-1/C1/r1/consumer/c02-48003688179-1-c1-r1-consumer-subject-27j5m/record/000000.jsonl',
     70099, 'fc780bdbf175bdf5e2e75b5ab8a01fe1589a6d08a25b61ecfbe579567537fe66'),
    ('C07', 'C0',
     'v1/18801c22692c943cff3c6eebbd8cd1d52b9e1860/48279696553/1/c07-48279696553-1/C0/objects/consumer-record/c07-48279696553-1/C0/r1/consumer/c07-48279696553-1-c0-r1-consumer-overlap-ndjk2/record/000000.jsonl',
     1227863, 'd13c7369b195f75b0532f3fc8dc82fa16da2d8ebe985cca038dc3456f6ad613a'),
    ('C07', 'C1',
     'v1/18801c22692c943cff3c6eebbd8cd1d52b9e1860/48279696553/1/c07-48279696553-1/C1/objects/consumer-record/c07-48279696553-1/C1/r1/consumer/c07-48279696553-1-c1-r1-consumer-overlap-ph99p/record/000000.jsonl',
     1158493, '6ebb682c34c266bc98c74638252396a13754b408085e6b5871e2a8e2dc9e6111'),
    ('C14', 'C0',
     'v1/6e86c9779601b833f6cdada347bc56225400eb28/49096081010/1/c14-49096081010-1/C0/objects/consumer-record/c14-49096081010-1/C0/r1/consumer/c14-49096081010-1-c0-r1-consumer-subject-gftdm/record/000000.jsonl',
     127596, '06ea00677904caaae31dc9785699fd3d50c0a322aca5128ae94d3484691c3a62'),
    ('C14', 'C1',
     'v1/6e86c9779601b833f6cdada347bc56225400eb28/49096081010/1/c14-49096081010-1/C1/objects/consumer-record/c14-49096081010-1/C1/r1/consumer/c14-49096081010-1-c1-r1-consumer-overlap-cwtcd/record/000000.jsonl',
     110042, 'b0b6b25255c6b516195bde7538876ee27639aa957e2da7e4ce384fbfb5bdbf0f'),
    ('K02', 'C0',
     'v1/05cca2dd74dcaf2553fcff49819e0a5553e1059e/50249211496/1/k02-50249211496-1/C0/objects/consumer-record/k02-50249211496-1/C0/r1/consumer/k02-50249211496-1-c0-r1-consumer-subject-8tg7m/record/000000.jsonl',
     309288, '82dbfb90a73247e47b0e78697f03ce09ce52a5d218593178502a656dfbf6a3e5'),
    ('K02', 'C1',
     'v1/05cca2dd74dcaf2553fcff49819e0a5553e1059e/50249211496/1/k02-50249211496-1/C1/objects/consumer-record/k02-50249211496-1/C1/r1/consumer/k02-50249211496-1-c1-r1-consumer-subject-vcv4g/record/000000.jsonl',
     356224, '4cf8477edc29b1b50bedbb27e0768c2b226e3e7dc3258e9fc03db8c46536b3ae'),
    ('K03', 'C0',
     'v1/98de1552251e51ebf25544ce02df58135b6c0de8/51026268123/1/k03-51026268123-1/C0/objects/consumer-record/k03-51026268123-1/C0/r1/consumer/k03-51026268123-1-c0-r1-consumer-subject-8q428/record/000000.jsonl',
     645927, '0caa9a27ef41eacbd57af0f9f90e53c60f8f0a1ced25b12f749de4aac115f629'),
    ('K03', 'C1',
     'v1/98de1552251e51ebf25544ce02df58135b6c0de8/51026268123/1/k03-51026268123-1/C1/objects/consumer-record/k03-51026268123-1/C1/r1/consumer/k03-51026268123-1-c1-r1-consumer-subject-wpbw6/record/000000.jsonl',
     91537, '715226356095e9b0bd49c3d06ece860a6f55e60fa3e5b478ce25d6288ff669e1'),
)

# Only these words of the Azure CLI's error text may reach the public report.
SERVICE_CODES = ('ContainerNotFound', 'BlobNotFound', 'BlobAlreadyExists', 'ConditionNotMet',
                 'AuthorizationPermissionMismatch', 'AuthorizationFailure', 'AuthenticationFailed')
# For these three codes the CLI prints a fixed text without the code: get_handler_suppress_some_400 in
# https://github.com/Azure/azure-cli/blob/azure-cli-2.92.0/src/azure-cli/azure/cli/command_modules/storage/__init__.py
CLI_TEXTS = (('You do not have the required permissions needed to perform this operation', 'AuthorizationPermissionMismatch'),
             ('The request may be blocked by network rules of storage account', 'AuthorizationFailure'),
             ('Authentication failure. This may be caused by', 'AuthenticationFailed'))
TIMED_OUT = 124  # The exit code of the CLI session wrapper when it stops a call.
# After these the service may have stored the blob although the create call failed. The blob name is unique to this run
# attempt, so a blob that already exists comes from an earlier try that the storage SDK repeated.
UNCERTAIN_CREATE = ('create_failed_timed_out', 'create_failed_unrecognized',
                    'create_failed_BlobAlreadyExists', 'create_failed_ConditionNotMet')


class Failure(Exception):
    """A failed check. The reason is a fixed word that is safe to publish."""

    def __init__(self, reason):
        super().__init__(reason)
        self.reason = reason


def run_az(arguments):
    """Return the exit code and the error text of one Azure CLI call. A stopped call returns TIMED_OUT."""
    try:
        done = subprocess.run(arguments, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=CALL_SECONDS, check=False)
    except subprocess.TimeoutExpired:
        return TIMED_OUT, ''
    return done.returncode, done.stderr.decode('utf-8', 'replace')


def failure_word(code, error):
    if code == TIMED_OUT:
        return 'timed_out'
    for word in SERVICE_CODES:
        if re.search(rf'\b{word}\b', error):
            return word
    return next((word for text, word in CLI_TEXTS if text in error), 'unrecognized')


def read_account(fetch):
    artifact_id, expected = ACCOUNT_MANIFEST
    try:
        manifest = zipfile.ZipFile(io.BytesIO(fetch(artifact_id))).read('archive-manifest.json')
    except (_extract.Failure, zipfile.BadZipFile, KeyError):
        raise Failure('manifest_unavailable') from None
    if hashlib.sha256(manifest).hexdigest() != expected:
        raise Failure('manifest_hash_mismatch')
    try:
        return _extract.account_of(json.loads(manifest))
    except _extract.Failure as failure:
        raise Failure(failure.reason) from None


class Smoke:
    def __init__(self, account, spool, command):
        self.account = account
        self.spool = Path(spool)
        self.command = command

    def az(self, action, container, name, *extra):
        return self.command(['az', 'storage', 'blob', action, '--account-name', self.account, '--container-name', container,
                             '--name', name, *extra, '--auth-mode', 'login', '--only-show-errors'])

    def create(self, name, content):
        source = self.spool / 'source'
        source.write_bytes(content)
        return self.az('upload', NEW_CONTAINER, name, '--file', str(source), '--if-none-match', '*', '--overwrite', 'false')

    def expect_content(self, container, name, size, digest):
        target = self.spool / 'download'
        target.unlink(missing_ok=True)
        code, error = self.az('download', container, name, '--file', str(target))
        if code != 0 or not target.is_file():
            raise Failure('download_failed_' + failure_word(code, error))
        data = target.read_bytes()
        if len(data) != size or hashlib.sha256(data).hexdigest() != digest:
            raise Failure('content_mismatch')

    def check_create(self, name, content):
        code, error = self.create(name, content)
        if code != 0:
            raise Failure('create_failed_' + failure_word(code, error))

    def check_second_create(self, name):
        code, error = self.create(name, b'this content must never be stored\n')
        if code == 0:
            raise Failure('second_create_accepted')
        word = failure_word(code, error)
        if word not in ('BlobAlreadyExists', 'ConditionNotMet'):
            raise Failure('second_create_failed_' + word)

    def check_delete(self, name, missing_ok=False):
        code, error = self.az('delete', NEW_CONTAINER, name)
        word = failure_word(code, error)
        if code != 0 and not (missing_ok and word == 'BlobNotFound'):
            raise Failure('delete_failed_' + word)


def run(spool, fetch=_extract.fetch_artifact, command=run_az, free_bytes=None, clock=time.monotonic):
    """Run every check and return the report. A failed check does not stop the ones that do not need it."""
    checks = []

    def check(name, action):
        started = clock()
        try:
            action()
            reason = None
        except Failure as failure:
            reason = failure.reason
        checks.append({'name': name, 'passed': reason is None, 'reason': reason, 'seconds': round(clock() - started, 1)})
        return reason is None

    free = shutil.disk_usage(spool).free if free_bytes is None else free_bytes

    def check_disk():
        if free < MINIMUM_FREE_BYTES:
            raise Failure('disk_space_low')

    check('free_disk_space', check_disk)
    account = []
    if check('archive_account', lambda: account.append(read_account(fetch))):
        smoke = Smoke(account[0], spool, command)
        run_id, attempt = os.environ.get('GITHUB_RUN_ID', '0'), os.environ.get('GITHUB_RUN_ATTEMPT', '0')
        name = f'smoke/{run_id}-{attempt}.json'
        content = json.dumps({'kind': 'published_inputs_smoke', 'synthetic': True, 'run': run_id, 'attempt': attempt}).encode() + b'\n'
        if check('create', lambda: smoke.check_create(name, content)):
            check('second_create_refused', lambda: smoke.check_second_create(name))
            check('content_unchanged', lambda: smoke.expect_content(
                NEW_CONTAINER, name, len(content), hashlib.sha256(content).hexdigest()))
            check('delete', lambda: smoke.check_delete(name))
        elif checks[-1]['reason'] in UNCERTAIN_CREATE:
            check('delete', lambda: smoke.check_delete(name, missing_ok=True))
        for scenario, phase, blob, size, digest in SAMPLES:
            check(f'old_input_{scenario}_{phase}',
                  lambda blob=blob, size=size, digest=digest: smoke.expect_content(OLD_CONTAINER, blob, size, digest))
    return {'schema_version': 1, 'kind': 'published_inputs_smoke_report',
            'github_run_id': os.environ.get('GITHUB_RUN_ID', ''), 'github_run_attempt': os.environ.get('GITHUB_RUN_ATTEMPT', ''),
            'source_commit': os.environ.get('GITHUB_SHA', ''), 'passed': all(item['passed'] for item in checks),
            'free_disk_bytes': free, 'checks': checks}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True)
    arguments = parser.parse_args(argv)
    with tempfile.TemporaryDirectory(prefix='published-inputs-smoke-', dir=os.environ.get('RUNNER_TEMP')) as spool:
        report = run(spool)
    out = Path(arguments.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / 'published-inputs-smoke.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    for item in report['checks']:
        print(f"{item['name']} passed={str(item['passed']).lower()} reason={item['reason']} seconds={item['seconds']}")
    return 0 if report['passed'] else 1


if __name__ == '__main__':
    sys.exit(main())
