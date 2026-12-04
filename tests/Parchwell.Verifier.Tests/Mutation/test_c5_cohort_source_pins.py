"""Every typed cohort's pinned source SHA-256 must match its target file in the tree.

A cohort in c5_workflow.py pins the SHA-256 of the one source file its shards
mutate. When a change edits that file and leaves the pin alone, resolve_cohort
raises "cohort source mismatch" only at run time, inside a sizing run. This test
moves that failure to the unit-test folder that CI already runs.
"""
import hashlib
from pathlib import Path
import shutil
import tempfile
import unittest

import c5_workflow as workflow


ROOT = Path(__file__).resolve().parents[3]
SOURCE_DIR = Path('src/Parchwell.Verifier')
TARGETS = ('Common/Phase/B10FinalProjectionCodec.cs',
           'Common/Results/VerifierResultCodec.cs',
           'Judge/ConsumerPhaseEvidence.cs')


def pin_failures(root, cohorts, shards):
    """Return {owner: reason} for each cohort owner whose pin does not match its target."""
    owners = {}
    for shard, (owner, _) in cohorts.items():
        owners.setdefault(owner, []).append(shard)
    if not owners:
        return {'<none>': 'no cohort owner found'}
    failures = {}
    for owner, owner_shards in owners.items():
        targets = {shards[shard] for shard in owner_shards}
        if len(targets) != 1:
            failures[owner] = f'shards name {len(targets)} targets: {sorted(targets)}'
            continue
        target = next(iter(targets))
        path = root / SOURCE_DIR / target
        if not path.is_file():
            pinned = workflow.cohort_definition(owner)['source_sha256']
            failures[owner] = f'{target}: pinned {pinned}, actual missing'
            continue
        pinned = workflow.cohort_definition(owner)['source_sha256']
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
        if actual != pinned:
            failures[owner] = f'{target}: pinned {pinned}, actual {actual}'
    return failures


class CohortSourcePinTests(unittest.TestCase):
    def tree(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        for target in TARGETS:
            destination = root / SOURCE_DIR / target
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / SOURCE_DIR / target, destination)
        return root

    def test_every_cohort_pin_matches_its_target(self):
        self.assertEqual({}, pin_failures(ROOT, workflow.COHORTS, workflow.SHARDS))

    def test_changed_target_reports_its_owners(self):
        root = self.tree()
        self.assertEqual({}, pin_failures(root, workflow.COHORTS, workflow.SHARDS))
        with (root / SOURCE_DIR / 'Judge/ConsumerPhaseEvidence.cs').open('ab') as handle:
            handle.write(b'\n')
        self.assertEqual({'consumer-phase-evidence-p1', 'consumer-phase-evidence-p2',
                          'consumer-phase-evidence-p3'},
                         set(pin_failures(root, workflow.COHORTS, workflow.SHARDS)))
        with (root / SOURCE_DIR / 'Common/Phase/B10FinalProjectionCodec.cs').open('ab') as handle:
            handle.write(b'\n')
        self.assertEqual({f'b10-final-projection-codec-p{index}' for index in (1, 2, 3)}
                         | {f'consumer-phase-evidence-p{index}' for index in (1, 2, 3)},
                         set(pin_failures(root, workflow.COHORTS, workflow.SHARDS)))

    def test_missing_target_reports_its_owners(self):
        root = self.tree()
        (root / SOURCE_DIR / 'Common/Results/VerifierResultCodec.cs').unlink()
        failures = pin_failures(root, workflow.COHORTS, workflow.SHARDS)
        self.assertEqual({'verifier-result-codec-p2', 'verifier-result-codec-p4'}, set(failures))
        for reason in failures.values():
            self.assertIn('missing', reason)

    def test_owner_with_two_targets_fails(self):
        root = self.tree()
        shards = dict(workflow.SHARDS)
        shards['consumer-phase-evidence-p1-b'] = 'Common/Results/VerifierResultCodec.cs'
        self.assertIn('consumer-phase-evidence-p1', pin_failures(root, workflow.COHORTS, shards))
        copy = root / SOURCE_DIR / 'Judge/ConsumerPhaseEvidenceCopy.cs'
        shutil.copyfile(root / SOURCE_DIR / 'Judge/ConsumerPhaseEvidence.cs', copy)
        shards['consumer-phase-evidence-p1-b'] = 'Judge/ConsumerPhaseEvidenceCopy.cs'
        self.assertEqual({'consumer-phase-evidence-p1'},
                         set(pin_failures(root, workflow.COHORTS, shards)))

    def test_no_owner_fails(self):
        self.assertTrue(pin_failures(ROOT, {}, workflow.SHARDS))


if __name__ == '__main__':
    unittest.main()
