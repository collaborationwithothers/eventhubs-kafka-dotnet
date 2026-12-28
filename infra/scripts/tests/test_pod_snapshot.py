"""Pod snapshots are uploaded as public artifacts, so they must not hold the Application Insights connection string."""
import copy
import importlib.util
import json
from pathlib import Path
import stat
import tempfile
import unittest

SOURCE = Path(__file__).resolve().parents[1] / "lifecycle/pod_snapshot.py"
SPEC = importlib.util.spec_from_file_location("pod_snapshot", SOURCE)
pod_snapshot = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(pod_snapshot)

KEY = "00000000-0000-0000-0000-0000000010ab"
SECRET = "InstrumentationKey=" + KEY + ";IngestionEndpoint=https://telemetry.example.invalid/"
NAMES = ("Telemetry__ConnectionString", "LoadGen__ApplicationInsightsConnectionString", "APPLICATIONINSIGHTS_CONNECTION_STRING")


def evidence_pod():
    """One ended pod with the evidence fields that issue #1055 names, and the string under both names that live pods use."""
    return {"metadata": {"name": "pod-a", "uid": "synthetic-uid"},
            "spec": {"nodeName": "node-1", "containers": [{
                "name": "smoke", "resources": {"limits": {"cpu": "200m", "memory": "192Mi"}},
                "env": [{"name": "Telemetry__ConnectionString", "value": SECRET},
                        {"name": "LoadGen__ApplicationInsightsConnectionString", "value": SECRET},
                        {"name": "PARCHWELL_JOB_NAME", "value": "synthetic-job"}]}]},
            "status": {"phase": "Failed", "containerStatuses": [{
                "name": "smoke", "restartCount": 2, "state": {"terminated": {"exitCode": 137, "reason": "OOMKilled"}}}]}}


class RedactTests(unittest.TestCase):
    def variable(self, kind, variable):
        document = {"items": [{"spec": {kind: [{"name": "worker", "env": [variable]}]}}]}
        return pod_snapshot.redact(document)["items"][0]["spec"][kind][0]["env"][0]

    # A listed name is redacted whatever its value looks like, so a changed string format cannot leak.
    def test_each_name_is_redacted(self):
        for kind in ("containers", "initContainers"):
            for name in NAMES:
                with self.subTest(kind=kind, name=name):
                    self.assertEqual({"name": name, "value": "[redacted]"}, self.variable(kind, {"name": name, "value": "opaque-value"}))
            other = {"name": "Telemetry__RunId", "value": "opaque-value"}
            self.assertEqual(other, self.variable(kind, other))
            reference = {"name": NAMES[0], "valueFrom": {"secretKeyRef": {"name": "synthetic", "key": "synthetic"}}}
            self.assertEqual(reference, self.variable(kind, reference))

    # The content rule covers a setting name that this module does not know yet.
    def test_marker_is_redacted_under_any_name(self):
        for value in (SECRET, SECRET.upper(), "x;instrumentationkey=1"):
            with self.subTest(value=value):
                self.assertEqual({"name": "New__Setting", "value": "[redacted]"},
                                 self.variable("containers", {"name": "New__Setting", "value": value}))
        self.assertEqual({"metadata": {"annotations": {"note": "[redacted]"}}},
                         pod_snapshot.redact({"metadata": {"annotations": {"note": "before " + SECRET + " after"}}}))
        unmarked = {"name": "New__Setting", "value": "InstrumentationKey"}
        self.assertEqual(unmarked, self.variable("containers", unmarked))

    # Results are built from the other fields, so redaction must not touch them.
    def test_only_the_string_changes(self):
        source = {"apiVersion": "v1", "items": [evidence_pod()], "kind": "List"}
        expected = copy.deepcopy(source)
        for variable in expected["items"][0]["spec"]["containers"][0]["env"][:2]:
            variable["value"] = "[redacted]"
        actual = pod_snapshot.redact(source)
        self.assertEqual(expected, actual)
        self.assertEqual(json.dumps(expected), json.dumps(actual))  # key and list order stay too
        self.assertEqual({"apiVersion": "v1", "items": [evidence_pod()], "kind": "List"}, source)


class PublishTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.raw = pod_snapshot.raw_path(temporary.name, "synthetic-job")
        self.public = Path(temporary.name) / "pods.json"

    # Text that does not parse cannot be shown to be clean, so nothing of it is published or quoted in the error.
    def test_publish_refuses_what_it_cannot_parse(self):
        cases = {"text": b"not-json", "empty": b"", "duplicate key": b'{"items":[],"items":[]}', "NaN": b'{"x":NaN}',
                 "Infinity": b'{"x":-Infinity}', "overflow": b'{"x":1e999}', "encoding": b"\xff", "nesting": b"[" * 100000,
                 "closed nesting": b"[" * 100000 + b"]" * 100000, "cut": b'{"items": [' + SECRET.encode()}
        for name, data in cases.items():
            with self.subTest(case=name):
                self.raw.write_bytes(data)
                with self.assertRaises(ValueError) as raised:
                    pod_snapshot.publish(self.raw, self.public)
                self.assertEqual("pod snapshot is not strict JSON", str(raised.exception))
                self.assertFalse(self.public.exists())

    def test_publish_writes_the_redacted_document(self):
        self.raw.write_bytes(b'{"items":[]}')
        self.assertEqual({"items": []}, pod_snapshot.publish(self.raw, self.public))
        self.assertEqual('{\n    "items": []\n}\n', self.public.read_text())
        self.assertEqual(0o600, stat.S_IMODE(self.public.stat().st_mode))
        self.raw.write_text(json.dumps({"items": [evidence_pod()]}))
        document = pod_snapshot.publish(self.raw, self.public)
        self.assertEqual(document, json.loads(self.public.read_text()))
        self.assertNotIn("InstrumentationKey", self.public.read_text())
        self.assertNotIn(KEY, self.public.read_text())


if __name__ == "__main__":
    unittest.main()
