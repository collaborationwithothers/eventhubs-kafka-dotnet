"""Only H02's own workload job selects the older Event Hubs log format (plan c09-run of issue 1066, 3D.3; plan h02-run of issue 1078, 3C.4).

scenario.yml is the one workflow that an approved plan names for it: job probe sets the variable, true for scenario H02 only.
"""
from pathlib import Path
import importlib.util
import os
import tempfile
import unittest
from unittest import mock

import yaml

ROOT = Path(__file__).resolve().parents[3]
WORKFLOWS = ROOT / '.github/workflows'
VARIABLE = 'eventhubs_legacy_log_format'  # part of TF_VAR_eventhubs_legacy_log_format_enabled and of a `-var` argument
ENVIRONMENT = 'TF_VAR_eventhubs_legacy_log_format_enabled'
VALUE = '${{ needs.resolve.outputs.legacy_log_format }}'
ALLOWED = ['scenario.yml']


def naming(directory):
    """The names of the workflow files that hold the variable's name, in any letter case."""
    paths = sorted(path for pattern in ('*.yml', '*.yaml') for path in Path(directory).glob(pattern))
    return [path.name for path in paths if VARIABLE in path.read_text(encoding='utf-8').lower()]


def violations(directory):
    """Every way the workflows break the rule: another workflow, a second naming, another job or another value."""
    found = [f'{name}: not allowed' for name in naming(directory) if name not in ALLOWED]
    for name in ALLOWED:
        text = (Path(directory) / name).read_text(encoding='utf-8')
        if text.lower().count(VARIABLE) != 1:
            found.append(f'{name}: names the variable {text.lower().count(VARIABLE)} times')
        jobs = yaml.safe_load(text)['jobs']
        values = {job: body['env'][ENVIRONMENT] for job, body in jobs.items() if ENVIRONMENT in body.get('env', {})}
        if values != {'probe': VALUE}:
            found.append(f'{name}: {values}')
    return found


class LogFormatVariableTests(unittest.TestCase):
    def test_only_the_probe_job_of_the_scenario_workflow_sets_it(self):
        self.assertTrue(list(WORKFLOWS.glob('*.yml')))
        self.assertEqual(ALLOWED, naming(WORKFLOWS))
        self.assertEqual([], violations(WORKFLOWS))

    def test_each_other_use_is_refused(self):
        line = f'      {ENVIRONMENT}: "{VALUE}"\n'
        good = 'jobs:\n  probe:\n    env:\n' + line
        cases = {'a second workflow': {'scenario.yml': good, 'other.yml': good},
                 'true without a condition': {'scenario.yml': good.replace(f'"{VALUE}"', "'true'")},
                 'a second job': {'scenario.yml': good + '  full-C0:\n    env:\n' + line},
                 'another job only': {'scenario.yml': good.replace('probe:', 'full-C0:')}}
        for case, files in {'the allowed use': {'scenario.yml': good}, **cases}.items():
            with self.subTest(case=case), tempfile.TemporaryDirectory() as temporary:
                for name, text in files.items():
                    (Path(temporary) / name).write_text(text, encoding='utf-8')
                self.assertEqual(case in cases, bool(violations(temporary)), violations(temporary))

    def test_a_workflow_that_sets_the_variable_is_named(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            (directory / 'plain.yml').write_text('env:\n  OTHER: "true"\n', encoding='utf-8')
            (directory / 'sets.yml').write_text('env:\n  TF_VAR_eventhubs_legacy_log_format_enabled: "true"\n', encoding='utf-8')
            (directory / 'passes.yaml').write_text('run: terraform apply -var EventHubs_Legacy_Log_Format_Enabled=true\n', encoding='utf-8')
            self.assertEqual(['passes.yaml', 'sets.yml'], naming(directory))

    def test_the_terraform_table_names_the_workflow(self):
        rows = [row for row in (ROOT / 'docs/operations/terraform.md').read_text(encoding='utf-8').splitlines() if f'`{ENVIRONMENT}`' in row]
        self.assertEqual(1, len(rows))
        self.assertIn('`scenario.yml`', rows[0])
        self.assertIn('H02', rows[0])

    def test_only_h02_resolves_legacy_log_format_true(self):
        spec = importlib.util.spec_from_file_location('phase_for_log_format', ROOT / 'infra/scripts/phase/phase.py')
        phase = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(phase)
        for scenario in phase.SCENARIOS:
            with self.subTest(scenario=scenario), tempfile.TemporaryDirectory() as temporary:
                out = Path(temporary) / 'out'
                out.touch()
                with mock.patch.dict(os.environ, {'PARCHWELL_SCENARIO': scenario}, clear=True):
                    self.assertEqual(0, phase.main(['resolve-dispatch', '--github-output', str(out)]))
                parsed = dict(line.split('=', 1) for line in out.read_text(encoding='utf-8').splitlines())
                self.assertEqual('true' if scenario == 'H02' else 'false', parsed['legacy_log_format'])


if __name__ == '__main__':
    unittest.main()
