"""No workflow selects the older Event Hubs log format (plan c09-run of issue 1066, 3D.3; criterion 6 of that issue).

When an approved plan adds a workflow that sets the variable, ALLOWED names that workflow as the only one.
"""
from pathlib import Path
import tempfile
import unittest

WORKFLOWS = Path(__file__).resolve().parents[3] / '.github/workflows'
VARIABLE = 'eventhubs_legacy_log_format'  # part of TF_VAR_eventhubs_legacy_log_format_enabled and of a `-var` argument
ALLOWED = []


def naming(directory):
    """The names of the workflow files that hold the variable's name, in any letter case."""
    paths = sorted(path for pattern in ('*.yml', '*.yaml') for path in Path(directory).glob(pattern))
    return [path.name for path in paths if VARIABLE in path.read_text(encoding='utf-8').lower()]


class LogFormatVariableTests(unittest.TestCase):
    def test_only_the_allowed_workflows_name_the_variable(self):
        self.assertTrue(list(WORKFLOWS.glob('*.yml')))
        self.assertEqual(ALLOWED, naming(WORKFLOWS))

    def test_a_workflow_that_sets_the_variable_is_named(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            (directory / 'plain.yml').write_text('env:\n  OTHER: "true"\n', encoding='utf-8')
            (directory / 'sets.yml').write_text('env:\n  TF_VAR_eventhubs_legacy_log_format_enabled: "true"\n', encoding='utf-8')
            (directory / 'passes.yaml').write_text('run: terraform apply -var EventHubs_Legacy_Log_Format_Enabled=true\n', encoding='utf-8')
            self.assertEqual(['passes.yaml', 'sets.yml'], naming(directory))


if __name__ == '__main__':
    unittest.main()
