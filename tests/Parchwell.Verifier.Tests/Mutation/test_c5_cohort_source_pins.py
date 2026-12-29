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
from unittest import mock

import c5_workflow as workflow


ROOT = Path(__file__).resolve().parents[3]
SOURCE_DIR = Path('src/Parchwell.Verifier')
TARGETS = ('Common/Phase/B10FinalProjectionCodec.cs',
           'Common/Results/VerifierResultCodec.cs',
           'Judge/ConsumerPhaseEvidence.cs')


# Native inventories that a Stryker report of the target at that source hash gave, by source SHA-256 of
# Judge/ConsumerPhaseEvidence.cs. A cohort's `inventory_sha256` is the digest of every native mutant identity of
# the whole target, so any edit of the file that adds or removes a mutant changes it, and `resolve_cohort` then
# fails with "cohort native geometry mismatch" only inside a sizing run (run 48975664109 did, at 2ce50cbc).
# Add a pair only from a report: run the cohort's bootstrap invocation (the shard's `config.json` `mutate` entry
# of one cohort mutant), read the report with `workflow.report_records`, and take `native_inventory_digest(rows)`.
NATIVE_INVENTORIES = {
    # C07_S (eae28865).
    '048383816e4e4f50116d492bd27f2e77c8b5837f7e5804286aebe796d20a7c20':
        'a07b52bdb1748b3e05ec9367021212ce4bd27a67a2098588f90aea99b3fb556b',
    # Run 49815758276 on Stryker 5.2.0 (source 2eaba6a8): 1,054 mutants, matching consumer-phase-evidence-p1..p3 cohorts.
    '40fc98fe27b0ed8487feff809a1779712e65f6c31a25e5a13161546b65a02019':
        'bcb22419476f72383f23a2ec7277e7de9353e47fda6845f186a90e555d8b099b',
    # K02 verifier (issue 922): local bootstrap run on Stryker 5.2.0 at 87e65086 (source byte-identical to this pair's file), 1,202 native mutants, report SHA-256 ca7475dd3dabee1532705d904e39d156d8c2f5c37fa91c0f0631a831c3a4ac14 (items/922/plan-k02-run.md 3D.5 M1a).
    '339f7b577b56827171f5db6a3cfcca570285d3963b0616957abd1efea46b10fd':
        '525e7091d8b8c6dbc7720b32de96cf0cbc72e17df0f504b6141accfa46e52c0b',
    # K03 verifier (issue 946): local bootstrap run on Stryker 5.2.0 (source byte-identical to this pair's file), 1,327 native mutants, as recorded in handoff 7907809479 of issue 946 (items/946/plan-k03-run.md 3D.5 M1a).
    '3b613a68f0f71abc1b597647de46284c43f400452903d764242e6eac6488e52e':
        '74955e28393c13d43bf487edfc2fe999b686e2502c2ff69d0583a17a2e56f97e',
    # K04 verifier (issue 1023): local bootstrap run on Stryker 5.2.0 (source byte-identical to this pair's file), 1484 native mutants, report SHA-256 c6aba821b5a9e5c6a47352bf91bfe617c3ed10910741eda1431edcfa82fbf451 (items/1023/plan-k04-run.md 3C.6).
    '78e0db49df6d87750cf0438c721f30b3aed4b0e2c7e4f7d55c2214902c244e35':
        'bbc20abeee6c77b9a58b3a33e4322f3cae0274ad6a33a3aa01a9b9f8b245bfe3',
    # C09 verifier (issue 1066): local bootstrap run on Stryker 5.2.0 (source byte-identical to this pair's file), 1751 native mutants, report SHA-256 96d9f39ec70b7e0d7068ad988f0d443244930f5c981d1a78c0733300cb794629 (items/1066/plan-c09-run.md 3C.6).
    '3235ff3f8cc0005169d89804e344af4702e25fc62b3cecef3c823dbe56adc1e0':
        '5b44c57b05bbaa916380e21ffea593be4b32c021383f88085a59bb508f3ea6d7',
}


def native_inventory_digest(rows):
    """The digest `resolve_cohort` compares with a cohort's `inventory_sha256`, for the rows of one native report."""
    identities = sorted(workflow.identity_json(row) for row in rows)
    return hashlib.sha256(('[' + ','.join(identities) + ']').encode()).hexdigest()


def inventory_failures(cohorts, shards, inventories=None):
    """Return {owner: reason} for each cohort of ConsumerPhaseEvidence.cs whose pin pair has no derived native inventory."""
    inventories = NATIVE_INVENTORIES if inventories is None else inventories
    failures = {}
    owners = {owner for shard, (owner, _) in cohorts.items() if shards[shard] == 'Judge/ConsumerPhaseEvidence.cs'}
    for owner in sorted(owners):
        definition = workflow.cohort_definition(owner)
        source, pinned = definition['source_sha256'], definition['inventory_sha256']
        derived = inventories.get(source)
        if derived is None:
            failures[owner] = f'no native inventory derived for source {source}'
        elif derived != pinned:
            failures[owner] = f'source {source}: pinned inventory {pinned}, derived {derived}'
    return failures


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

    def test_the_target_source_has_a_derived_native_inventory_that_every_cohort_pins(self):
        target = hashlib.sha256((ROOT / SOURCE_DIR / 'Judge/ConsumerPhaseEvidence.cs').read_bytes()).hexdigest()
        self.assertIn(target, NATIVE_INVENTORIES)
        self.assertEqual({}, inventory_failures(workflow.COHORTS, workflow.SHARDS))

    def test_a_source_pin_with_no_derived_inventory_is_reported(self):
        # A source change repins `source_sha256` but not the inventory: the new hash has no derived inventory.
        self.assertIn('consumer-phase-evidence-p1',
                      inventory_failures(workflow.COHORTS, workflow.SHARDS, {k: v for k, v in NATIVE_INVENTORIES.items()
                                                                              if k != workflow.cohort_definition('consumer-phase-evidence-p1')['source_sha256']}))

    def test_an_inventory_pin_that_differs_from_the_derived_one_is_reported(self):
        source = workflow.cohort_definition('consumer-phase-evidence-p2')['source_sha256']
        reasons = inventory_failures(workflow.COHORTS, workflow.SHARDS, {**NATIVE_INVENTORIES, source: 'f' * 64})
        self.assertEqual({'consumer-phase-evidence-p1', 'consumer-phase-evidence-p2', 'consumer-phase-evidence-p3'}, set(reasons))

    def test_the_digest_helper_gives_the_value_resolve_cohort_compares(self):
        rows = [{'id': '1', 'mutatorName': 'String mutation', 'replacement': '""', 'location': {'start': {'line': 1, 'column': 1}, 'end': {'line': 1, 'column': 2}}, 'static': True},
                {'id': '2', 'mutatorName': 'Boolean mutation', 'replacement': 'false', 'location': {'start': {'line': 2, 'column': 1}, 'end': {'line': 2, 'column': 5}}, 'static': False}]
        source = b'class C {}'
        definition = {'source_sha256': hashlib.sha256(source).hexdigest(), 'inventory_sha256': native_inventory_digest(rows), 'identities': {}}
        with mock.patch.object(workflow, 'cohort_definition', return_value=definition):
            self.assertEqual({}, workflow.resolve_cohort(rows, source, 'owner'))
            definition['inventory_sha256'] = native_inventory_digest(rows[:1])
            with self.assertRaises(Exception) as caught:
                workflow.resolve_cohort(rows, source, 'owner')
        self.assertIn('cohort native geometry mismatch', str(caught.exception))


if __name__ == '__main__':
    unittest.main()
