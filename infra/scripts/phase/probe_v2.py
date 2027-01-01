"""Bounded transport for operational smoke and scientific second-batch evidence."""

import hashlib
import base64
import binascii
import importlib.util
import json
import math
from pathlib import Path
import re
import time

# Each V2 batch's items, and each item's configurations in run order. A batch 2 configuration's stages
# follow from its item and number (see stages). A batch 3 configuration carries its own
# (stage, account, seconds) rows. D03 has none, because it has no Job: namespace_batch.py runs it and D01.
# Rows are not enough for run_kind batch: each item also needs assessment labels (assessment_shape),
# because the final configuration counts as evidence only with a verdict.
NETWORK_STAGES = (("action", "loadgen", 1980), ("read", "probe", 900), ("judge", "verifier", 120))
BATCHES = {
    "probe-batch-2": {"B08": dict.fromkeys(("C0", "C1")), "E01": dict.fromkeys(("C0", "C1")),
                      "F06": dict.fromkeys(f"C{number}" for number in range(12))},
    "probe-batch-3": {"A05": dict.fromkeys(("C0", "C1", "C2"), NETWORK_STAGES),
                      "A06": dict.fromkeys(("C0", "C1"), NETWORK_STAGES),
                      "D01": {**dict.fromkeys(("C0", "C1", "C2"), (("action", "loadgen", 900),)),
                              "C3": (("action", "probe", 900), ("limit", "probe", 1980)),
                              **dict.fromkeys(("C4", "C5"), (("action", "probe", 900),))}, "D03": {}},
}
# The batch 3 items that namespace_batch.py runs and judges, without a verifier Job.
NAMESPACE_ITEMS = ("D01", "D03")
# The configurations whose action stage has a network fault, as scenarios/A05 and A06 declare in network_path.
NETWORK_PATHS = {("A05", "C1"): "blocked", ("A06", "C1"): "public_address"}
# A blocked path is a network policy that is in force at some moment after its read-back. Kubernetes gives
# no signal for that moment, so the 30 s wait is a policy choice and not a measurement.
POLICY_SETTLE_SECONDS = 30
# A configuration whose fault cannot be set up skips its client stages for this reason, and only those.
FAULT_GAPS = ("network_policy_unconfirmed", "public_address_unavailable")
ASSESSMENT_LABELS = {"B08": {"H_partition"}, "E01": {"H_transport"}, "F06": {"H_positive_scope", "H_negative_surface"},
                     "A05": {"H_blocked_path", "H_port_9092"}, "A06": {"H_tcp_open", "H_kafka_refused"}}


def _load_registry():
    spec = importlib.util.spec_from_file_location("parchwell_registry_probe_v2", Path(__file__).with_name("registry.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_REGISTRY = _load_registry()
BATCH_3_SELECTIONS = _REGISTRY.batch_3_selections()
ITEMS = tuple(BATCHES["probe-batch-2"])
AUTHENTICATION_CONTROLS = (("F06", "C6"), ("F06", "C9"))
NATIVE_STAGES = (("nativejwt", "jwt-bearer"), ("nativeimds", "azure-imds-workload"), ("nativeimdsnode", "azure-imds-default"))
CONFIGURATIONS = tuple((item, configuration) for item, rows in BATCHES["probe-batch-2"].items() for configuration in rows)
ACCOUNTS = ("loadgen", "probe", "enrichment-consumer", "verifier")
TOPICS = ("document-events", "document-state", "document-events-dlq")
DIGEST = r"sha256:[0-9a-f]{64}"
LABEL = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
REGISTRATION_MARKER = b"PARCHWELL_PROBE_V2_REGISTRATION "
CAPTURE_MARKER = b"PARCHWELL_PROBE_V2_CAPTURE "
# A05 and A06 also report how their pod reached the bootstrap host, once: A06 before the action's repeats, A05 after them.
CONNECTION_MARKER = b"PARCHWELL_PROBE_V2_CONNECTION "
CONNECTION_ITEMS = ("A05", "A06")
CONNECTION_BYTES = 65536
# A D01 action also writes one record of what its calls asked for and which calls the broker offers.
ADMIN_MARKER = b"PARCHWELL_PROBE_V2_ADMIN "
ADMIN_BYTES = 262144
# C3 to C5 repeat the calls of C0 to C2 under the probe identity, and each sends one control message first.
ADMIN_CALLS = {"C0": "create_topics", "C1": "create_partitions", "C2": "describe_configs",
               "C3": "create_topics", "C4": "create_partitions", "C5": "describe_configs"}
ADMIN_TOPICS = {"C0": "d01-create", "C1": "d01-partitions", "C2": "document-events",
                "C3": "d01-create", "C4": "d01-partitions", "C5": "document-events"}
# The D01 limit stage writes one line with every create it made. It is not written to a file.
LIMIT_MARKER = b"PARCHWELL_PROBE_V2_LIMIT "
LIMIT_BYTES = 65536
LIMIT_CONSTANTS = (("maximum", 133), ("window_ms", 1800000), ("request_timeout_ms", 60000))
# The result that the last create may have for each way the loop can end. Every earlier create is "created".
LIMIT_LAST_RESULTS = {"error": ("error",), "maximum": ("created",), "time": ("created",),
                      "incomplete": ("created", "incomplete")}
CLIENT_LOG = re.compile(r"probe_v2_client_log(?P<capped>_capped)? scenario_id=\S+ run_id=\S+ configuration_id=\S+ "
                        r"stage=\S+ repeat=(?P<repeat>[1-5]) (?P<text>.*)")
IPV4 = re.compile(r"(?<![0-9])(?<![0-9]\.)(?:(?:25[0-5]|2[0-4][0-9]|1?[0-9]?[0-9])\.){3}(?:25[0-5]|2[0-4][0-9]|1?[0-9]?[0-9])(?![0-9]|\.[0-9])")
# A stdout line that matches is never published. archive.py fails closed on the same pattern.
CREDENTIAL = re.compile(r"""(?i)(?:["']?value_base64["']?\s*[:=]|\b(?:password|client_secret|access_token|connection_string|sharedaccesskey)\s*["']?\s*[:=]|\bbearer\s+[A-Za-z0-9._~+/=-]+)""")
BROKER_FIELDS = ("source", "state", "connects", "disconnects", "tx", "rx", "rxbytes")
IDENTITY_KEYS = "schema_version mode synthetic run_id scenario_id configuration_id stage source_commit job_name pod_name pod_uid service_account".split()
CANDIDATE_KEYS = "schema_version mode synthetic run_id scenario_id configuration_id source_commit managed_version native_version image_digests status repeats deterministic outcome_class adr012_counts diagnostics security_finding item_assessment".split()
RECEIPT_KEYS = "schema_version mode run_id scenario_id configuration_id source_commit job_name pod_name pod_uid candidate_name candidate_sha256 handler_exit_code cleanup_completed".split()


CAPTURE_PART_BYTES = 524288
CAPTURE_PART_COUNT = 4


class TransferLimit(ValueError):
    def __init__(self, limit, observed, allowed):
        super().__init__("v2_transport_limit")
        self.details = {"limit": limit, "observed": observed, "allowed": allowed}


class ConnectionRecordError(ValueError):
    def __init__(self):
        super().__init__("v2_connection_record")


class AdminRecordError(ValueError):
    def __init__(self):
        super().__init__("v2_admin_record")


class LimitRecordError(ValueError):
    def __init__(self):
        super().__init__("v2_limit_record")


def closed(value, keys):
    return isinstance(value, dict) and set(value) == set(keys.split() if isinstance(keys, str) else keys)


def text(value):
    return isinstance(value, str) and bool(value) and "\r" not in value and "\n" not in value


def integer(value, minimum=0):
    return type(value) is int and minimum <= value <= 9223372036854775807


def decode(raw, maximum):
    if not isinstance(raw, bytes) or not 0 < len(raw) <= maximum:
        raise ValueError("v2_input_bytes")
    value = raw.decode("utf-8", errors="strict")
    depth = 0
    quoted = escaped = False
    for character in value:
        if quoted:
            if escaped:
                escaped = False
            elif character == "\\":
                escaped = True
            elif character == '"':
                quoted = False
        elif character == '"':
            quoted = True
        elif character in "[{":
            depth += 1
            if depth > 32:
                raise ValueError("v2_input_depth")
        elif character in "]}":
            depth -= 1
            if depth < 0:
                raise ValueError("v2_input_depth")

    def pairs(items):
        result = {}
        for key, child in items:
            if key in result:
                raise ValueError("v2_duplicate_key")
            result[key] = child
        return result

    def constant(_value):
        raise ValueError("v2_nonfinite")

    return json.loads(value, object_pairs_hook=pairs, parse_constant=constant)


def read(path, maximum):
    with path.open("rb") as stream:
        raw = stream.read(maximum + 1)
    return raw, decode(raw, maximum)


def private_json(path, value):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    encoded = json.dumps(value, separators=(",", ":"), ensure_ascii=True).encode()
    with path.open("wb") as stream:
        path.chmod(0o600)
        stream.write(encoded)
    return encoded


def connection_shape(document):
    attempts = document["attempts"] if closed(document, IDENTITY_KEYS + ["port", "resolution", "address_count", "attempts"]) else None
    if (not isinstance(attempts, list) or type(document["schema_version"]) is not int or document["schema_version"] != 1
            or document["mode"] != "probe_v2_connection" or document["synthetic"] is not True
            or not integer(document["port"], 1) or document["port"] > 65535 or not integer(document["address_count"])):
        return False
    # The client tries the first four distinct addresses, and none when resolution failed.
    if document["resolution"] == "failed":
        if document["address_count"] or attempts:
            return False
    elif document["resolution"] != "resolved" or len(attempts) != min(document["address_count"], 4):
        return False
    return all(closed(attempt, "ordinal address_family address_class outcome elapsed_ms")
               and type(attempt["ordinal"]) is int and attempt["ordinal"] == ordinal
               and attempt["address_family"] in ("ipv4", "ipv6")
               and attempt["address_class"] in ("private", "public", "other")
               and attempt["outcome"] in ("connected", "refused", "timed_out", "unreachable", "failed")
               and integer(attempt["elapsed_ms"])
               for ordinal, attempt in enumerate(attempts, 1))


def connection_record(lines, indexes, expected):
    """The one connection line between the registration and capture lines, checked against the frozen record and pod."""
    try:
        matches = [(index, line[len(CONNECTION_MARKER):].removesuffix(b"\n").removesuffix(b"\r"))
                   for index, line in enumerate(lines) if line.startswith(CONNECTION_MARKER)]
        if len(matches) != 1 or not indexes["registration.json"] < matches[0][0] < indexes["capture.json"]:
            raise ConnectionRecordError()
        document = decode(matches[0][1], CONNECTION_BYTES)
        if not connection_shape(document) or any(document[k] != v for k, v in expected.items()):
            raise ConnectionRecordError()
        return document
    except (ValueError, KeyError, TypeError) as exception:
        raise ConnectionRecordError() from exception


def control_shape(value, configuration):
    if configuration in ("C0", "C1", "C2"):
        return value is None
    if not closed(value, "outcome code origin"):
        return False
    outcome, code, origin = value["outcome"], value["code"], value["origin"]
    if outcome == "delivered":
        return code is None and origin is None
    # A client error code below -1 is a local error. A broker error is -1 or above 0.
    if outcome == "refused":
        return type(code) is int and (code == -1 or code > 0) and origin == "broker"
    if outcome == "no_answer":
        return code is None and origin is None or type(code) is int and code < -1 and origin == "local"
    return False


def admin_shape(document, configuration):
    keys = IDENTITY_KEYS + ["offer", "control", "repeats"]
    if (not closed(document, keys) or type(document["schema_version"]) is not int or document["schema_version"] != 2
            or document["mode"] != "probe_v2_admin" or document["synthetic"] is not True
            or not control_shape(document["control"], configuration)):
        return False
    offer, repeats = document["offer"], document["repeats"]
    offered = ("metadata", "create_topics", "create_partitions", "describe_configs")
    if (not closed(offer, ("status",) + offered) or offer["status"] not in ("observed", "not_observed")
            or offer["status"] == "observed" and offer["metadata"] is None
            or any(offer[key] is not None and not (closed(offer[key], "min_version max_version")
                   and all(integer(value) for value in offer[key].values())) for key in offered)
            or not isinstance(repeats, list) or len(repeats) != 5):
        return False

    def entries(value):
        return value is None or (isinstance(value, list) and len(value) <= 64
            and all(closed(entry, "name value is_default is_read_only is_sensitive")
                    and isinstance(entry["name"], str) and len(entry["name"]) <= 128
                    and (entry["value"] is None or isinstance(entry["value"], str) and len(entry["value"]) <= 256
                         and entry["is_sensitive"] is False)
                    and all(type(entry[key]) is bool for key in ("is_default", "is_read_only", "is_sensitive"))
                    for entry in value))

    call, topic = ADMIN_CALLS[configuration], ADMIN_TOPICS[configuration]
    keys = "repeat call target requested_partitions replication_factor request_timeout_ms attempted config_entries config_entries_truncated"
    for ordinal, repeat in enumerate(repeats, 1):
        target = f"{topic}-r{ordinal}" if call == "create_topics" else topic
        partitions = {"create_topics": 1, "create_partitions": 1 + ordinal, "describe_configs": None}[call]
        factor = 1 if call == "create_topics" else None
        if (not closed(repeat, keys)
                or any(type(repeat[key]) is not type(value) or repeat[key] != value for key, value in
                       (("repeat", ordinal), ("call", call), ("target", target), ("requested_partitions", partitions),
                        ("replication_factor", factor), ("request_timeout_ms", 60000)))
                or type(repeat["attempted"]) is not bool or type(repeat["config_entries_truncated"]) is not bool
                or not entries(repeat["config_entries"])):
            return False
    return True


def admin_record(lines, indexes, expected):
    """The one admin line between the registration and capture lines, checked against the frozen record and pod."""
    try:
        matches = [(index, line[len(ADMIN_MARKER):].removesuffix(b"\n").removesuffix(b"\r"))
                   for index, line in enumerate(lines) if line.startswith(ADMIN_MARKER)]
        if len(matches) != 1 or not indexes["registration.json"] < matches[0][0] < indexes["capture.json"]:
            raise AdminRecordError()
        document = decode(matches[0][1], ADMIN_BYTES)
        if not admin_shape(document, expected["configuration_id"]) or any(document[k] != v for k, v in expected.items()):
            raise AdminRecordError()
        return document
    except (ValueError, KeyError, TypeError) as exception:
        raise AdminRecordError() from exception


def limit_shape(document):
    if (not closed(document, IDENTITY_KEYS + [key for key, _ in LIMIT_CONSTANTS] + ["ended_by", "creates", "error"])
            or type(document["schema_version"]) is not int or document["schema_version"] != 1
            or document["mode"] != "probe_v2_limit" or document["synthetic"] is not True
            or any(type(document[key]) is not int or document[key] != value for key, value in LIMIT_CONSTANTS)):
        return False
    ended_by, creates, error = document["ended_by"], document["creates"], document["error"]
    maximum = dict(LIMIT_CONSTANTS)["maximum"]
    if ended_by not in LIMIT_LAST_RESULTS or not isinstance(creates, list) or len(creates) > maximum:
        return False
    for number, create in enumerate(creates, 1):
        results = LIMIT_LAST_RESULTS[ended_by] if number == len(creates) else ("created",)
        if (not closed(create, "number started_ms ended_ms result") or type(create["number"]) is not int
                or create["number"] != number or not integer(create["started_ms"]) or not integer(create["ended_ms"])
                or create["result"] not in results):
            return False
    # Only a loop that could not go on may have made no create. A loop that ended by maximum made every one.
    if not creates and ended_by != "incomplete" or ended_by == "maximum" and len(creates) != maximum:
        return False
    if ended_by != "error":
        return error is None
    return (closed(error, "code origin reason") and type(error["code"]) is int and error["origin"] in ("local", "broker")
            and isinstance(error["reason"], str) and len(error["reason"].encode()) <= 1024)


def limit_record(lines, indexes, expected):
    """The one limit line between the registration and capture lines, checked against the frozen record and pod."""
    try:
        matches = [(index, line[len(LIMIT_MARKER):].removesuffix(b"\n").removesuffix(b"\r"))
                   for index, line in enumerate(lines) if line.startswith(LIMIT_MARKER)]
        if len(matches) != 1 or not indexes["registration.json"] < matches[0][0] < indexes["capture.json"]:
            raise LimitRecordError()
        document = decode(matches[0][1], LIMIT_BYTES)
        if not limit_shape(document) or any(document[k] != v for k, v in expected.items()):
            raise LimitRecordError()
        return document
    except (ValueError, KeyError, TypeError) as exception:
        raise LimitRecordError() from exception


def address_class(value):
    """The class of one IPv4 address, as the connection check of the client names it."""
    first, second = (int(part) for part in value.split(".")[:2])
    if first == 127 or value == "0.0.0.0" or (first, second) == (169, 254):
        return "other"
    private = first == 10 or first == 172 and 16 <= second <= 31 or (first, second) == (192, 168)
    return "private" if private else "public"


def mask_addresses(value):
    return IPV4.sub(lambda match: f"<{address_class(match.group())}-address>", value)


def client_report(record, identity, slots, lines, namespace=None):
    """What the client of one stage reported, with every IPv4 address replaced by its class.

    A given namespace name is also replaced, with case ignored, in every error reason and log line.
    """
    def mask(value):
        if namespace is not None:
            value = re.sub(re.escape(namespace), "<namespace>", value, flags=re.IGNORECASE)
        return mask_addresses(value)

    logs, capped = {number: [] for number in range(1, 6)}, set()
    for line in lines:
        if not line.startswith(b"probe_v2_client_log"):
            continue
        match = CLIENT_LOG.fullmatch(line.decode("utf-8", errors="replace").rstrip("\r\n"))
        if match is None:
            raise ValueError("v2_client_log")
        number = int(match["repeat"])
        if match["capped"]:
            capped.add(number)
        else:
            logs[number].append("[withheld]" if CREDENTIAL.search(match["text"]) else mask(match["text"]))

    def error(value):
        if value is None:
            return None
        return {**{key: value[key] for key in ("code", "is_fatal", "origin", "observed_elapsed_ms")},
                "reason": mask(value["reason"])}

    def brokers(rows):
        try:
            report = json.loads(base64.b64decode(rows[0]["raw_base64"], validate=True))
            return [{key: broker[key] for key in BROKER_FIELDS} for broker in report["brokers"].values()
                    if broker["source"] in ("configured", "learned")]
        except (IndexError, ValueError, KeyError, TypeError, AttributeError, RecursionError):
            return None

    repeats = []
    for slot in slots:
        terminal, reported = error(slot["error"]), [error(value) for value in slot["client_errors"]]
        times = [value["observed_elapsed_ms"] for value in (terminal, *reported) if value is not None]
        repeats.append({"repeat": slot["repeat"], "result": slot["result"], "elapsed_ms": slot["elapsed_ms"],
                        "error": terminal, "client_errors": reported, "first_error_ms": min(times, default=None),
                        "log_lines": logs[slot["repeat"]], "log_capped": slot["repeat"] in capped,
                        "brokers": brokers(slot["statistics"])})
        if "client_errors_dropped" in slot:
            repeats[-1]["client_errors_dropped"] = slot["client_errors_dropped"]
        if identity["scenario_id"] == "A06":
            totals = slot.get("client_error_totals")
            repeats[-1]["client_error_totals"] = None if totals is None else [
                {**entry, "text": mask_addresses(entry["text"])} for entry in totals]
    return {"schema_version": 1, "mode": "probe_v2_client_report", "synthetic": True,
            **{key: identity[key] for key in ("run_id", "scenario_id", "configuration_id", "source_commit")},
            "job_name": record["job"], "repeats": repeats}


def sibling(name):
    """A module beside this file. This file is itself loaded by path, so a plain import would not find it."""
    spec = importlib.util.spec_from_file_location("parchwell_v2_" + name, Path(__file__).with_name(name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def unix_ms():
    return int(time.time() * 1000)


def final_configuration(item):
    """The configuration whose candidate carries the item's assessment."""
    for items in BATCHES.values():
        if items.get(item):
            return list(items[item])[-1]
    return None


def stages(item, configuration, native=False):
    rows = BATCHES["probe-batch-3"].get(item)
    if rows is not None:
        if configuration not in rows:
            raise ValueError("v2_configuration")
        return rows[configuration]
    number = int(configuration[1:])
    if (item, configuration) not in CONFIGURATIONS:
        raise ValueError("v2_configuration")
    if item == "B08":
        return (("action", "loadgen", 1980), ("read", "probe", 900), ("judge", "verifier", 120))
    if item == "E01":
        return (("seed", "enrichment-consumer", 1980), ("seedread", "probe", 900), ("action", "probe", 1980), ("read", "probe", 900), ("judge", "verifier", 120))
    if number < 6:
        return (("action", "loadgen" if number % 2 == 0 else "probe", 1980), ("read", "probe", 900), ("judge", "verifier", 120))
    seed = (("seed", "loadgen" if number == 6 else "enrichment-consumer", 1980),) if number < 9 else ()
    native_stages = tuple((stage, "loadgen", 900) for stage, _ in NATIVE_STAGES) if native and (item, configuration) == ("F06", "C6") else ()
    return seed + (("action", "probe" if number < 9 else "enrichment-consumer", 900), ("judge", "verifier", 120)) + native_stages


def job_name(run, item, configuration, stage):
    return f"{run}-{item.lower()}-{configuration.lower()}-{stage}"


def unwrap(value):
    return value["value"] if isinstance(value, dict) and "value" in value else value


def actor_log_path(private, job, pod, role):
    return Path(private) / 'probe-v2' / 'raw' / job / f'{pod}.containers.{role}.log'


def public_pod(pod):
    """Redact identity configuration, retaining the observed workload coordinates."""
    hidden = {"AZURE_TENANT_ID", "AZURE_SUBSCRIPTION_ID", "AZURE_CLIENT_ID", "ARM_TENANT_ID", "ARM_SUBSCRIPTION_ID", "ARM_CLIENT_ID", "AZURE_PRINCIPAL_ID", "Telemetry__ConnectionString", "APPLICATIONINSIGHTS_CONNECTION_STRING"}
    for kind in ("containers", "initContainers"):
        for container in pod.get("spec", {}).get(kind, []):
            for variable in container.get("env", []):
                name = variable.get("name", "")
                if (name in hidden or name.endswith("__WorkloadIdentityClientId") or name.endswith("__PrincipalId") or name.endswith("__NativePrincipalId")) and "value" in variable:
                    variable["value"] = "[redacted]"
    annotations = pod.get("metadata", {}).get("annotations", {})
    for name in ("azure.workload.identity/client-id", "azure.workload.identity/tenant-id"):
        if name in annotations:
            annotations[name] = "[redacted]"
    return pod


class ProbeV2:
    def __init__(self, phase):
        self.p = phase
        self.limits = decode((phase.repo / "docs/operations/probe-v2-runtime-limits.json").read_bytes(), 65536)
        self.batch_3_limits = decode((phase.repo / "docs/operations/probe-v2-batch-3-limits.json").read_bytes(), 65536)
        # The admin record and capture of each D01 job that transferred, by job name.
        self.admin_evidence = {}
        # The limit record and capture of the D01 limit job, by job name. It is not written to a file, because
        # its error text can hold a private name.
        self.limit_evidence = {}

    def limits_for(self, item):
        """The runtime limits of one item. The caller takes the item from its own record, never from a capture."""
        if item not in BATCHES["probe-batch-3"]:
            return self.limits
        return {**self.limits, "capture": {**self.limits["capture"], **self.batch_3_limits["capture"]}}

    @staticmethod
    def native(phase):
        return phase.get("test_native_authentication", False) is True

    @staticmethod
    def batch_3_selection(phase):
        items, kind = phase.get("items"), phase.get("run_kind")
        flags = ("capture_authentication_metadata", "test_handler_refresh_path", "test_native_authentication")
        if (kind not in ("smoke", "batch") or any(phase.get(flag, False) is not False for flag in flags)
                or phase.get("probe_v2_selection") not in BATCH_3_SELECTIONS
                or not isinstance(items, list) or items != phase["probe_v2_selection"].split(",")
                or not all(BATCHES["probe-batch-3"][item] or item in NAMESPACE_ITEMS for item in items)):
            raise ValueError("v2_smoke_selection")
        return kind, tuple((item, configuration) for item in items for configuration in BATCHES["probe-batch-3"][item])

    def selection(self, phase=None):
        phase = phase or self.p.read("phase.json")
        if phase.get("scenario") == "probe-batch-3":
            return self.batch_3_selection(phase)
        selected = phase.get("probe_v2_selection", "all")
        capture = phase.get("capture_authentication_metadata", False)
        refresh_test = phase.get("test_handler_refresh_path", False)
        native_test = phase.get("test_native_authentication", False)
        if (phase.get("scenario") != "probe-batch-2" or type(capture) is not bool
                or type(refresh_test) is not bool or type(native_test) is not bool):
            raise ValueError("v2_smoke_selection")
        if refresh_test and not (selected == "authentication-controls" and phase.get("items") == ["F06"]
                                 and phase.get("run_kind") == "smoke" and capture):
            raise ValueError("v2_smoke_selection")
        if native_test and not (selected == "authentication-controls" and phase.get("items") == ["F06"]
                                and phase.get("run_kind") == "smoke" and capture and not refresh_test):
            raise ValueError("v2_smoke_selection")
        items = phase.get("items")
        if (phase.get("run_kind") == "batch" and capture is False
                and isinstance(items, list) and items and items == [item for item in ITEMS if item in items]
                and ((selected == "all" and items == list(ITEMS)) or selected == ",".join(items))):
            return "batch", tuple((item, configuration) for item, configuration in CONFIGURATIONS if item in items)
        if selected == "all" and phase.get("items") == list(ITEMS) and phase.get("run_kind") == "smoke" and capture is False:
            return selected, CONFIGURATIONS
        if (selected == "authentication-controls" and phase.get("items") == ["F06"]
                and phase.get("run_kind") == "smoke" and capture is True):
            return selected, AUTHENTICATION_CONTROLS
        raise ValueError("v2_smoke_selection")

    def values(self, item, configuration, stage, account):
        phase = self.p.read("phase.json")
        ephemeral = self.p.read("ephemeral-output.json")
        persistent = self.p.read("persistent-output.json")
        accounts = unwrap(self.p.read("cluster-output.json")["workload_identity"])["service_accounts"]
        if not any(s == stage and a == account for s, a, _ in stages(item, configuration, self.native(phase))):
            raise ValueError("v2_stage")
        selection, configurations = self.selection(phase)
        runtime = {
            "run_id": phase["run_id"], "phase": configuration, "mode": "single-action-v2-judge" if stage == "judge" else "single-action-v2",
            "source_commit": phase["source_commit"], "run_kind": phase["run_kind"], "stage": stage, "action_role": account, "image_smoke": False,
            "probe_namespace_data_roles": any(i in phase["items"] for i in ("E01", "F06")),
            "loadgen_image": phase["images"]["loadgen"]["reference"], "verifier_image": phase["images"]["verifier"]["reference"],
            "service_accounts": {role: {key: accounts[role][key] for key in ("name", "client_id", "subject")} for role in ACCOUNTS},
            "eventhubs": unwrap(ephemeral["eventhubs"]), "blob": unwrap(ephemeral["blob"]),
            "eventhubs_ip": unwrap(ephemeral["private_endpoint_ips"])["eventhubs"], "blob_ip": unwrap(ephemeral["private_endpoint_ips"])["blob"],
            "application_insights_connection_string": unwrap(persistent["application_insights_connection_string"]),
            "bounds": {"probe_v2": self.limits_for(item)}}
        if selection == "authentication-controls" and (item, configuration) in configurations and stage != "judge":
            runtime["capture_authentication_metadata"] = True
            if phase.get("test_handler_refresh_path", False) and (
                    (item, configuration, stage, account) in (
                        ("F06", "C6", "seed", "loadgen"),
                        ("F06", "C9", "action", "enrichment-consumer"))):
                runtime["test_handler_refresh_path"] = True
            native_modes = dict(NATIVE_STAGES)
            if stage in native_modes:
                runtime["native_authentication"] = native_modes[stage]
                runtime["native_principal_id"] = unwrap(ephemeral["probe_v2_role_scope"])["accounts"]["loadgen"]["principal_id"]
        return {"scenario_id": item, "configuration_id": configuration, "runtime": runtime}

    def scope(self):
        phase = self.p.read("phase.json")
        ephemeral = self.p.read("ephemeral-output.json")
        deployed = unwrap(ephemeral["probe_v2_role_scope"])
        if not closed(deployed, "namespace_id topics accounts assignments probe_namespace_data_roles"):
            raise ValueError("v2_role_shape")
        if (not text(deployed["namespace_id"]) or not closed(deployed["topics"], TOPICS)
                or not closed(deployed["accounts"], ACCOUNTS) or deployed["probe_namespace_data_roles"] is not any(i in phase["items"] for i in ("E01", "F06"))
                or not isinstance(deployed["assignments"], dict)):
            raise ValueError("v2_role_shape")
        cluster_accounts = unwrap(self.p.read("cluster-output.json")["workload_identity"])["service_accounts"]
        for name, identity in deployed["accounts"].items():
            if (not closed(identity, "client_id principal_id") or not all(text(v) for v in identity.values())
                    or identity["client_id"] != cluster_accounts[name]["client_id"]):
                raise ValueError("v2_role_identity")
        if any(not text(value) for value in deployed["topics"].values()):
            raise ValueError("v2_role_topics")
        for assignment in deployed["assignments"].values():
            if not closed(assignment, "service_account role_definition_name scope principal_id") or not all(text(v) for v in assignment.values()):
                raise ValueError("v2_role_assignment")
        confirmation = digest = None
        try:
            if phase["run_kind"] != "smoke":
                raise ValueError("v2_effective_scope_smoke_only")
            raw, candidate = read(self.p.private / "probe-v2/effective-scope.json", 32768)
            if (not closed(candidate, "schema_version namespace_id accounts") or type(candidate["schema_version"]) is not int
                    or candidate["schema_version"] != 2
                    or candidate["namespace_id"] != deployed["namespace_id"] or not closed(candidate["accounts"], "loadgen enrichment-consumer")):
                raise ValueError("v2_effective_scope")
            for name, identity in candidate["accounts"].items():
                if (not closed(identity, "principal_id no_additional_data_access") or identity["no_additional_data_access"] is not True
                        or identity["principal_id"] != deployed["accounts"][name]["principal_id"]):
                    raise ValueError("v2_effective_scope_identity")
            confirmation, digest = candidate, hashlib.sha256(raw).hexdigest()
        except (OSError, ValueError, KeyError, TypeError, UnicodeError):
            pass
        snapshot = {"schema_version": 2, "run_id": phase["run_id"], "source_commit": phase["source_commit"],
                    "namespace_name": unwrap(ephemeral["eventhubs"])["namespace_name"], "deployed": deployed,
                    "effective_scope": confirmation, "effective_scope_sha256": digest}
        encoded = json.dumps(snapshot, separators=(",", ":")).encode()
        decode(encoded, 131072)
        private_json(self.p.private / "probe-v2/role-scope.json", snapshot)
        return self.configmap(phase["run_id"] + "-v2-role-scope", {"role-scope.json": encoded.decode()})

    def configmap(self, name, data, *, binary=False):
        phase = self.p.read("phase.json")
        manifest = {"apiVersion": "v1", "kind": "ConfigMap", "metadata": {"name": name, "namespace": "parchwell",
                    "labels": {"app.kubernetes.io/instance": phase["run_id"]}}, "immutable": True, "binaryData" if binary else "data": data}
        path = self.p.private / "probe-v2" / (name + ".json")
        if path.exists():
            raise ValueError("v2_configmap_already_materialized")
        raw = private_json(path, manifest)
        if len(raw) > 1048576:
            raise TransferLimit("configmap_bytes", len(raw), 1048576)
        return self.p.run(["kubectl", "create", "-f", str(path), "--request-timeout=30s"], 60) == 0

    def pod(self, record):
        _, document = read(self.p.artifacts / record["job"] / "pods.json", 4194304)
        pods = document["items"]
        if not isinstance(pods, list) or len(pods) != 1:
            raise ValueError("v2_pod_count")
        pod = pods[0]
        metadata, spec, status = pod["metadata"], pod["spec"], pod["status"]
        name, uid = metadata["name"], metadata["uid"]
        owners = [o for o in metadata["ownerReferences"] if o.get("controller") is True]
        containers = [c for c in spec["containers"] if c.get("name") == record["role"]]
        statuses = [c for c in status["containerStatuses"] if c.get("name") == record["role"]]
        worker = "verifier" if record["stage"] == "judge" else "loadgen"
        image = self.p.read("phase.json")["images"][worker]
        if (not isinstance(name, str) or not re.fullmatch(LABEL, name) or not text(uid) or spec["serviceAccountName"] != record["role"]
                or len(owners) != 1 or owners[0].get("kind") != "Job" or owners[0].get("name") != record["job"]
                or len(containers) != 1 or containers[0].get("image") != image["reference"] or len(statuses) != 1):
            raise ValueError("v2_pod_identity")
        match = re.search(r"@(sha256:[0-9a-f]{64})$", statuses[0].get("imageID", ""))
        if match is None or match.group(1) != image["digest"]:
            raise ValueError("v2_pod_image")
        envelope = {"schema_version": 2, "job_name": record["job"], "pod_name": name, "pod_uid": uid,
                    "service_account": record["role"], "owner_kind": "Job", "owner_name": record["job"], "image_digest": match.group(1)}
        decode(json.dumps(envelope).encode(), 65536)
        return envelope

    def capture_shape(self, document, item):
        errors = self.limits_for(item)["capture"]["MaxClientErrors"]
        def strings(value):
            return isinstance(value, list) and all(isinstance(v, str) for v in value)

        def binary(value, maximum, nullable=False, limit=None):
            if value is None:
                return nullable
            if not isinstance(value, str):
                return False
            try:
                observed = len(base64.b64decode(value, validate=True))
                if limit is not None and observed > maximum:
                    raise TransferLimit(limit, observed, maximum)
                return observed <= maximum
            except TransferLimit:
                raise
            except (ValueError, binascii.Error):
                return False

        def error(value):
            return value is None or (closed(value, "code is_fatal origin reason observed_elapsed_ms sequence")
                and type(value["code"]) is int and type(value["is_fatal"]) is bool and text(value["origin"])
                and isinstance(value["reason"], str) and len(value["reason"].encode()) <= 1024
                and integer(value["observed_elapsed_ms"]) and integer(value["sequence"]))

        if (not text(document["managed_version"]) or not text(document["native_version"])
                or type(document["handler_exit_code"]) is not int or type(document["cleanup_completed"]) is not bool
                or type(document["host_cleanup_completed"]) is not bool or not isinstance(document["repeats"], list)
                or len(document["repeats"]) != 5):
            return False
        keys = "repeat admission client_id action terminal elapsed_ms terminal_unix_ms settings omitted_keys metadata_partitions requested delivery read_observation result error client_errors statistics diagnostics"
        def total(value):
            return (closed(value, "code is_fatal origin text count first_elapsed_ms last_elapsed_ms")
                and type(value["code"]) is int and type(value["is_fatal"]) is bool and text(value["origin"])
                and isinstance(value["text"], str) and len(value["text"].encode()) <= 1024
                and type(value["count"]) is int and 1 <= value["count"] <= 2147483647
                and integer(value["first_elapsed_ms"]) and integer(value["last_elapsed_ms"]))

        for ordinal, slot in enumerate(document["repeats"], 1):
            if not isinstance(slot, dict) or not isinstance(slot.get("client_errors"), list):
                return False
            attempted = slot.get("admission") == "required"
            expected = keys
            if attempted and len(slot["client_errors"]) == errors:
                expected += " client_errors_dropped"
                if not integer(slot.get("client_errors_dropped")):
                    return False
            if attempted and item == "A06" and document["stage"] == "action":
                expected += " client_error_totals"
                totals = slot.get("client_error_totals")
                if not isinstance(totals, list) or len(totals) > 16 or not all(total(value) for value in totals):
                    return False
            if (not closed(slot, expected) or type(slot["repeat"]) is not int or slot["repeat"] != ordinal or not text(slot["admission"])
                    or slot["client_id"] is not None and not text(slot["client_id"]) or not text(slot["action"]) or type(slot["terminal"]) is not bool
                    or not integer(slot["elapsed_ms"]) or slot["terminal_unix_ms"] is not None and not integer(slot["terminal_unix_ms"])
                    or not isinstance(slot["settings"], dict) or len(slot["settings"]) > 128 or any(not text(k) or not isinstance(v, str) for k, v in slot["settings"].items())
                    or not strings(slot["omitted_keys"]) or not strings(slot["diagnostics"]) or len(slot["diagnostics"]) > 100
                    or slot["metadata_partitions"] is not None and (not isinstance(slot["metadata_partitions"], list) or any(not integer(v) for v in slot["metadata_partitions"]))
                    or slot["result"] is not None and not text(slot["result"]) or not error(slot["error"])
                    or len(slot["client_errors"]) > errors or any(v is None or not error(v) for v in slot["client_errors"])
                    or not isinstance(slot["statistics"], list) or len(slot["statistics"]) > 1):
                return False
            for report in slot["statistics"]:
                if (not closed(report, "sequence observed_elapsed_ms raw_base64") or not integer(report["sequence"])
                        or not integer(report["observed_elapsed_ms"]) or not binary(report["raw_base64"], self.limits["capture"]["MaxStatisticsReportBytes"], limit="statistics_report_bytes")):
                    return False
            requested = slot["requested"]
            if requested is not None and (not closed(requested, "topic partition_mode partition offset key_base64 value_base64")
                    or not text(requested["topic"]) or not text(requested["partition_mode"])
                    or any(requested[k] is not None and not integer(requested[k]) for k in ("partition", "offset"))
                    or not binary(requested["key_base64"], 4096) or not binary(requested["value_base64"], 4096, True)):
                return False
            delivery = slot["delivery"]
            if delivery is not None and (not closed(delivery, "topic partition offset persistence_status error observed_elapsed_ms sequence")
                    or not text(delivery["topic"]) or any(not integer(delivery[k]) for k in ("partition", "offset", "observed_elapsed_ms", "sequence"))
                    or not text(delivery["persistence_status"]) or not error(delivery["error"])):
                return False
            observed = slot["read_observation"]
            if not closed(observed, "records_seen eof_count record") or not integer(observed["records_seen"]) or not integer(observed["eof_count"]):
                return False
            record = observed["record"]
            if record is not None and (not closed(record, "topic partition offset key_base64 value_base64 observed_elapsed_ms sequence")
                    or not text(record["topic"]) or any(not integer(record[k]) for k in ("partition", "offset", "observed_elapsed_ms", "sequence"))
                    or not binary(record["key_base64"], 4096) or not binary(record["value_base64"], 4096, True)):
                return False
        return True

    def transfer(self, record):
        phase = self.p.read("phase.json")
        try:
            pod = self.pod(record)
            path = actor_log_path(self.p.private, record["job"], pod["pod_name"], record["role"])
            maximum = self.limits["execution"]["max_container_log_bytes"]
            with path.open("rb") as stream:
                log = stream.read(maximum + 1)
            if not 0 < len(log) <= maximum:
                raise TransferLimit("container_log_bytes", len(log), maximum)
            lines = log.splitlines(keepends=True)
            found = {}
            indexes = {}
            capture_document = expected = None
            for key, marker, bound in (("registration.json", REGISTRATION_MARKER, self.limits["capture"]["MaxRegistrationBytes"]), ("capture.json", CAPTURE_MARKER, self.limits["capture"]["MaxCaptureBytes"])):
                matches = [(index, line[len(marker):].removesuffix(b"\n").removesuffix(b"\r")) for index, line in enumerate(lines) if line.startswith(marker)]
                if len(matches) != 1:
                    raise ValueError("v2_receipt_count")
                index, raw = matches[0]
                if len(raw) > bound:
                    raise TransferLimit(key + "_bytes", len(raw), bound)
                document = decode(raw, bound)
                expected_keys = IDENTITY_KEYS if key == "registration.json" else IDENTITY_KEYS + ["managed_version", "native_version", "repeats", "handler_exit_code", "cleanup_completed", "host_cleanup_completed"]
                if not closed(document, expected_keys) or type(document["schema_version"]) is not int or document["schema_version"] != 2 or document["mode"] != "single-action-v2" or document["synthetic"] is not True:
                    raise ValueError("v2_receipt_shape")
                expected = {"run_id": phase["run_id"], "scenario_id": record["item"], "configuration_id": record["configuration"],
                            "stage": record["stage"], "source_commit": phase["source_commit"], "job_name": record["job"],
                            "pod_name": pod["pod_name"], "pod_uid": pod["pod_uid"], "service_account": record["role"]}
                if any(document[k] != v for k, v in expected.items()):
                    raise ValueError("v2_receipt_identity")
                if key == "capture.json":
                    if not self.capture_shape(document, record["item"]):
                        raise ValueError("v2_capture_shape")
                    capture_document = document
                found[key] = raw
                indexes[key] = index
            if indexes["registration.json"] >= indexes["capture.json"]:
                raise ValueError("v2_receipt_order")
            connection, reported = None, True
            if record["stage"] == "action" and record["item"] in CONNECTION_ITEMS:
                connection = private_json(self.p.artifacts / record["job"] / "connection.json", connection_record(lines, indexes, expected))
            admin = None
            if record["stage"] == "action" and record["item"] == "D01":
                admin = admin_record(lines, indexes, expected)
                private_json(self.p.artifacts / record["job"] / "admin.json", admin)
            limit = None
            if record["stage"] == "limit" and record["item"] == "D01":
                limit = limit_record(lines, indexes, expected)
            found["pod.json"] = json.dumps(pod, separators=(",", ":")).encode("utf-8")
            decode(found["pod.json"], self.limits["capture"]["MaxPodBytes"])
            capture = found.pop("capture.json")
            if connection is not None:
                # The judge reads the connection record. The report is for the published result only, so a
                # report that cannot be written fails the batch and does not hold back the judge's evidence.
                found["connection.json"] = connection
            if connection is not None or record["item"] == "D01" and record["stage"] in ("action", "limit"):
                try:
                    namespace = (unwrap(self.p.read("ephemeral-output.json")["eventhubs"])["namespace_name"]
                                 if record["item"] == "D01" else None)
                    private_json(self.p.artifacts / record["job"] / "client-report.json",
                                 client_report(record, expected, capture_document["repeats"], lines, namespace))
                except (OSError, ValueError, KeyError, TypeError, UnicodeError, AttributeError):
                    reported = False
            if len(capture) > CAPTURE_PART_BYTES * CAPTURE_PART_COUNT:
                raise TransferLimit("capture_parts_bytes", len(capture), CAPTURE_PART_BYTES * CAPTURE_PART_COUNT)
            transferred = True
            for part in range(CAPTURE_PART_COUNT):
                payload = found.copy() if part == 0 else {}
                payload[f"capture.json.part{part}"] = capture[part * CAPTURE_PART_BYTES:(part + 1) * CAPTURE_PART_BYTES]
                name = record["job"] + "-evidence" + (f"-{part}" if part else "")
                if not self.configmap(name, {key: base64.b64encode(value).decode("ascii") for key, value in payload.items()}, binary=True):
                    transferred = False
                    break
            if transferred:
                record["admitted_client_slots"] = sum(slot["admission"] == "required" for slot in capture_document["repeats"])
                record["capture_complete"] = (capture_document["handler_exit_code"] == 0
                    and capture_document["cleanup_completed"] is True and capture_document["host_cleanup_completed"] is True)
                state = self.p.state()
                for saved in state["modes"]:
                    if saved["job"] == record["job"]:
                        saved.update(admitted_client_slots=record["admitted_client_slots"], capture_complete=record["capture_complete"])
                self.p.save_state(state)
                if admin is not None:
                    self.admin_evidence[record["job"]] = (admin, capture_document)
                if limit is not None:
                    self.limit_evidence[record["job"]] = (limit, capture_document)
            return transferred and reported
        except (OSError, ValueError, KeyError, TypeError, UnicodeError, AttributeError) as exception:
            gap = {"job": record["job"], "reason": "v2_connection_record" if isinstance(exception, ConnectionRecordError)
                   else "v2_admin_record" if isinstance(exception, AdminRecordError)
                   else "v2_limit_record" if isinstance(exception, LimitRecordError) else "v2_evidence_transport"}
            if isinstance(exception, TransferLimit):
                gap.update(exception.details)
            private_json(self.p.artifacts / record["job"] / "v2-transfer-gap.json", gap)
            return False

    def wait(self, job, seconds):
        end = min(time.monotonic() + seconds + 60, self.p.command_deadline)
        path = self.p.private / "probe-v2" / (job + "-wait.json")
        for _ in range(math.ceil((seconds + 60) / 5)):
            if time.monotonic() >= end:
                break
            code = self.p.run(["kubectl", "get", "job", job, "-n", "parchwell", "--ignore-not-found", "-o", "json", "--request-timeout=30s"], 30, output=path, maximum=65536)
            if code:
                return 124 if code == 124 else 2
            try:
                if path.read_bytes().strip():
                    _, value = read(path, 65536)
                    conditions = value.get("status", {}).get("conditions", [])
                    if not isinstance(conditions, list) or any(not isinstance(c, dict) for c in conditions):
                        return 2
                    if any(c.get("type") == "Failed" and c.get("status") == "True" for c in conditions):
                        return 1
                    if any(c.get("type") == "Complete" and c.get("status") == "True" for c in conditions):
                        return 0
            except (OSError, ValueError, TypeError):
                return 2
            remaining = end - time.monotonic()
            if remaining <= 0:
                break
            self.p.sleep(min(5, remaining))
        return 124

    def collect(self, record):
        directory = self.p.artifacts / record["job"]
        directory.mkdir(parents=True, exist_ok=True)
        source = self.p.private / "probe-v2" / (record["job"] + "-pods.json")
        gaps = []
        code = self.p.run(["kubectl", "get", "pods", "-n", "parchwell", "-l", "job-name=" + record["job"], "-o", "json", "--request-timeout=30s"], 30, output=source, maximum=4194304)
        terminated = False
        try:
            if code:
                raise ValueError("pod_read_failed")
            _, data = read(source, 4194304)
            pods = data["items"]
            if not isinstance(pods, list) or len(pods) != 1:
                raise ValueError("pod_count")
            pod = pods[0]
            name = pod["metadata"]["name"]
            if not isinstance(name, str) or not re.fullmatch(LABEL, name):
                raise ValueError("pod_name")
            statuses = [c for c in pod["status"]["containerStatuses"] if c.get("name") == record["role"]]
            terminated = len(statuses) == 1 and isinstance(statuses[0].get("state", {}).get("terminated"), dict)
            public_pod(pod)
            private_json(directory / "pods.json", data)
            path = (actor_log_path(self.p.private, record['job'], name, record['role'])
                    if record.get('stage') != 'judge' else directory / f"{name}.containers.{record['role']}.log")
            path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            maximum = self.limits["execution"]["max_container_log_bytes"]
            code = self.p.run(["kubectl", "logs", "-n", "parchwell", name, "-c", record["role"], "--timestamps=false", f"--limit-bytes={maximum + 1}", "--request-timeout=30s"], 30, output=path, maximum=maximum)
            if code:
                gap = {"kind": "truncated_log" if code == 125 else "log_read_failed", "status": code}
                if code == 125:
                    gap.update(limit="container_log_bytes", observed=maximum + 1, observed_at_least=True, allowed=maximum)
                gaps.append(gap)
        except (OSError, ValueError, KeyError, TypeError, UnicodeError):
            gaps.append({"kind": "pod_collection"})
        private_json(directory / "collection-status.json", {"complete": not gaps, "gaps": gaps})
        return int(bool(gaps)), terminated

    def stop_uncertain(self, job):
        code = self.p.run(["kubectl", "delete", "job", job, "-n", "parchwell", "--ignore-not-found", "--cascade=foreground", "--wait=false", "--request-timeout=30s"], 30)
        if code:
            return False
        path = self.p.private / "probe-v2" / (job + "-confirm.json")
        end = min(time.monotonic() + 90, self.p.command_deadline)
        for _ in range(18):
            if time.monotonic() >= end:
                break
            code = self.p.run(["kubectl", "get", "pods", "-n", "parchwell", "-l", "job-name=" + job, "-o", "json", "--request-timeout=30s"], 30, output=path, maximum=4194304)
            if code:
                return False
            try:
                if read(path, 4194304)[1].get("items") == []:
                    return True
            except (OSError, ValueError, TypeError):
                return False
            remaining = end - time.monotonic()
            if remaining <= 0:
                break
            self.p.sleep(min(5, remaining))
        return False

    def run_stage(self, item, configuration, stage, account, seconds, deadline, skip=None):
        phase = self.p.read("phase.json")
        name = job_name(phase["run_id"], item, configuration, stage)
        record = {"job": name, "repeat": None, "mode": "single-action-v2-judge" if stage == "judge" else "single-action-v2",
                  "item": item, "configuration": configuration, "stage": stage, "role": account, "image_smoke": False,
                  "deadline": seconds, "outcome": "not_attempted", **{k: None for k in ("render", "apply", "wait", "collect", "delete", "confirm")}}
        if stage != "judge":
            record.update(admitted_client_slots=None, capture_complete=False)
        state = self.p.state()
        state["modes"].append(record)
        self.p.save_state(state)

        def save():
            current = self.p.state()
            current["modes"][-1] = record
            self.p.save_state(current)

        previous = self.p.command_deadline
        self.p.command_deadline = deadline
        policy = None
        try:
            if state.get("safety_stop") or skip or deadline - time.monotonic() <= 5:
                record["reason"] = "safety_stop" if state.get("safety_stop") else skip or "orchestration_deadline"
                return record
            # Command output is written into this folder and command.py does not create it.
            (self.p.private / "probe-v2").mkdir(mode=0o700, parents=True, exist_ok=True)
            values_path = self.p.private / ("values-" + name + ".json")
            rendered = self.p.private / ("rendered-" + name + ".yaml")
            values = self.values(item, configuration, stage, account)
            path_kind = NETWORK_PATHS.get((item, configuration)) if stage == "action" else None
            if path_kind == "public_address":
                address = self.public_address(record)
                if address is None:
                    record["reason"] = "public_address_unavailable"
                    return record
                values["runtime"]["public_bootstrap_ip"] = address
            private_json(values_path, values)
            code = self.p.run(["helm", "template", "parchwell", "charts/parchwell", "--values", str(values_path)], 60, output=rendered, maximum=4194304)
            record["render"] = code
            if code:
                record["outcome"] = "render_failed"
                return record
            rendered_text = rendered.read_text()
            found = re.findall(r"^  activeDeadlineSeconds: ([1-9][0-9]*)$", rendered_text, re.MULTILINE)
            if (rendered_text.splitlines().count("kind: Job") != 1 or rendered_text.splitlines().count(f'  name: "{name}"') != 1
                    or found != [str(seconds)]):
                record["outcome"] = "render_failed"
                return record
            if phase["run_kind"] == "batch" and item == "F06" and stage != "judge" and not self.access_admission(consume=True):
                record["reason"] = "permission_evidence_incomplete"
                return record
            if path_kind == "blocked":
                policy = self.new_policy(record)
                if not self.apply_policy(policy):
                    record["reason"] = "network_policy_unconfirmed"
                    return record
                self.p.sleep(POLICY_SETTLE_SECONDS)
            record["apply"] = self.p.run(["kubectl", "apply", "-f", str(rendered), "--request-timeout=30s"], 60)
            save()
            if record["apply"]:
                record["outcome"] = "apply_failed"
                terminated = False
            else:
                record["wait"] = self.wait(name, seconds)
                record["outcome"] = "complete" if record["wait"] == 0 else "failed" if record["wait"] == 1 else "unknown"
                save()
                record["collect"], terminated = self.collect(record)
                if record["collect"]:
                    record["collect_gap"] = True
            if not terminated:
                confirmed = self.stop_uncertain(name)
                record["confirm"] = 0 if confirmed else 1
                if not confirmed:
                    current = self.p.state()
                    current["safety_stop"] = True
                    self.p.save_state(current)
            return record
        except (OSError, ValueError, KeyError, TypeError, UnicodeError):
            record["outcome"] = "unknown"
            if record["apply"] is not None:
                current = self.p.state()
                current["safety_stop"] = True
                self.p.save_state(current)
            return record
        finally:
            # The removal has its own command limits, so a spent configuration deadline does not leave the policy.
            self.p.command_deadline = previous
            if policy is not None and not self.delete_policy(record, policy):
                record["network_policy_deleted"] = False
            save()

    def public_address(self, record):
        """The namespace's public address for one host alias, or None. The record never holds the address."""
        phase, ephemeral = self.p.read("phase.json"), self.p.read("ephemeral-output.json")
        host = unwrap(ephemeral["eventhubs"])["namespace_name"] + ".servicebus.windows.net"
        found = self.lookup_public_address(host)
        private_json(self.p.artifacts / record["job"] / "public-address.json", {
            "schema_version": 1, "mode": "probe_v2_public_address", "run_id": phase["run_id"],
            "source_commit": phase["source_commit"], "job_name": record["job"],
            "status": "resolved" if found["address"] else "failed", "resolver": found["resolver"],
            "answer_count": found["answer_count"], "observed_unix_ms": unix_ms()})
        if found["address"] == unwrap(ephemeral["private_endpoint_ips"])["eventhubs"]:
            return None
        return found["address"]

    @staticmethod
    def lookup_public_address(host):
        return sibling("public_address").lookup(host)

    def new_policy(self, record):
        """The policy that blocks the private endpoint for the pod of exactly this Job, and its empty record."""
        phase = self.p.read("phase.json")
        address = unwrap(self.p.read("ephemeral-output.json")["private_endpoint_ips"])["eventhubs"]
        manifest = sibling("k03_producer_smoke").stall_policy(record["job"], phase["run_id"], address)
        return {"manifest": manifest, "applied_unix_ms": None, "confirmed": False}

    def apply_policy(self, policy):
        """Apply the policy and read it back. True only when the cluster holds the same name and spec."""
        manifest = policy["manifest"]
        name = manifest["metadata"]["name"]
        path = self.p.private / "probe-v2" / (name + ".json")
        found = self.p.private / "probe-v2" / (name + "-applied.json")
        try:
            private_json(path, manifest)
            if self.p.run(["kubectl", "apply", "-f", str(path), "--request-timeout=30s"], 60):
                return False
            policy["applied_unix_ms"] = unix_ms()
            if self.p.run(["kubectl", "get", "networkpolicy", name, "-n", "parchwell", "-o", "json", "--request-timeout=30s"],
                          30, output=found, maximum=1048576):
                return False
            observed = read(found, 1048576)[1]
            policy["confirmed"] = observed["metadata"]["name"] == name and observed["spec"] == manifest["spec"]
        except (OSError, ValueError, KeyError, TypeError, UnicodeError):
            return False
        return policy["confirmed"]

    def delete_policy(self, record, policy):
        """Delete the policy, confirm that it is gone and write its record. False leaves the batch failed."""
        name = policy["manifest"]["metadata"]["name"]
        found = self.p.private / "probe-v2" / (name + "-deleted.json")
        phase = self.p.read("phase.json")
        gone = False
        try:
            self.p.run(["kubectl", "delete", "networkpolicy", name, "-n", "parchwell", "--ignore-not-found", "--wait=true",
                        "--timeout=60s", "--request-timeout=30s"], 60)
            found.unlink(missing_ok=True)
            code = self.p.run(["kubectl", "get", "networkpolicy", name, "-n", "parchwell", "--ignore-not-found", "-o", "json",
                               "--request-timeout=30s"], 30, output=found, maximum=1048576)
            gone = not code and found.is_file() and not found.read_bytes().strip()
        except OSError:
            pass
        try:
            private_json(self.p.artifacts / record["job"] / "network-policy.json", {
                "schema_version": 1, "mode": "probe_v2_network_policy", "run_id": phase["run_id"],
                "source_commit": phase["source_commit"], "job_name": record["job"], "name": name,
                "applied_unix_ms": policy["applied_unix_ms"], "confirmed": policy["confirmed"],
                "deleted_unix_ms": unix_ms() if gone else None, "delete_confirmed": gone})
        except OSError:
            return False
        return gone

    @staticmethod
    def candidate_shape(candidate, run_kind="smoke"):
        def strings(value):
            return isinstance(value, list) and all(isinstance(v, str) for v in value)

        def outcome(value):
            return value is None or (closed(value, "result error_code is_fatal origin") and text(value["result"])
                and (value["error_code"] is None or type(value["error_code"]) is int)
                and (value["is_fatal"] is None or type(value["is_fatal"]) is bool)
                and (value["origin"] is None or text(value["origin"])))

        def statistics(value):
            return value is None or (closed(value, "sequence native_time native_ts raw_sha256")
                and all(integer(value[k]) for k in ("sequence", "native_time", "native_ts"))
                and isinstance(value["raw_sha256"], str) and re.fullmatch(r"[a-f0-9]{64}", value["raw_sha256"]))

        def reference(value):
            return (closed(value, "run_id scenario_id configuration_id stage source_commit job_name pod_uid raw_sha256") and all(text(v) for v in value.values())
                    and re.fullmatch(r"[0-9a-f]{64}", value["raw_sha256"]) is not None)

        def binary(value, nullable=False):
            if value is None:
                return nullable
            if not isinstance(value, str):
                return False
            try:
                return len(base64.b64decode(value, validate=True)) <= 4096
            except (ValueError, binascii.Error):
                return False

        def error(value):
            return value is None or (closed(value, "code is_fatal origin reason observed_elapsed_ms sequence")
                and type(value["code"]) is int and type(value["is_fatal"]) is bool and text(value["origin"])
                and isinstance(value["reason"], str) and len(value["reason"].encode()) <= 1024
                and integer(value["observed_elapsed_ms"]) and integer(value["sequence"]))

        def delivery(value):
            return value is None or (closed(value, "topic partition offset persistence_status error observed_elapsed_ms sequence")
                and text(value["topic"]) and text(value["persistence_status"]) and error(value["error"])
                and all(integer(value[k]) for k in ("partition", "offset", "observed_elapsed_ms", "sequence")))

        def observation(value):
            if value is None:
                return True
            if not closed(value, "records_seen eof_count record") or not integer(value["records_seen"]) or not integer(value["eof_count"]):
                return False
            record = value["record"]
            return record is None or (closed(record, "topic partition offset key_base64 value_base64 observed_elapsed_ms sequence")
                and text(record["topic"]) and binary(record["key_base64"]) and binary(record["value_base64"], True)
                and all(integer(record[k]) for k in ("partition", "offset", "observed_elapsed_ms", "sequence")))

        def semantic(value):
            return (closed(value, "delivered_partition consumed_partition key_base64 value_kind value_match")
                and all(value[k] is None or integer(value[k]) for k in ("delivered_partition", "consumed_partition"))
                and binary(value["key_base64"], True) and value["value_kind"] in (None, "null", "empty", "bytes")
                and (value["value_match"] is None or type(value["value_match"]) is bool))

        if (not closed(candidate, CANDIDATE_KEYS) or candidate["status"] not in ("complete_valid", "invalid", "incomplete")
                or candidate["deterministic"] is not None and type(candidate["deterministic"]) is not bool
                or type(candidate["security_finding"]) is not bool or not strings(candidate["diagnostics"])
                or not outcome(candidate["outcome_class"]) or not ProbeV2.assessment_shape(candidate, run_kind)
                or any(v is not None and not text(v) for v in (candidate["managed_version"], candidate["native_version"]))):
            return False
        repeats = candidate["repeats"]
        if not isinstance(repeats, list) or len(repeats) != 5:
            return False
        for ordinal, repeat in enumerate(repeats, 1):
            if (not closed(repeat, "repeat status reasons outcome_class broker_count statistics_reference semantic_outcome delivery read_observation seed_reference control_references clients")
                    or type(repeat["repeat"]) is not int or repeat["repeat"] != ordinal or repeat["status"] not in ("complete_valid", "invalid", "incomplete")
                    or not strings(repeat["reasons"]) or not outcome(repeat["outcome_class"]) or not statistics(repeat["statistics_reference"])
                    or repeat["broker_count"] is not None and not integer(repeat["broker_count"])
                    or not semantic(repeat["semantic_outcome"]) or not delivery(repeat["delivery"]) or not observation(repeat["read_observation"])
                    or repeat["seed_reference"] is not None and not reference(repeat["seed_reference"])
                    or not isinstance(repeat["control_references"], list) or any(not reference(v) for v in repeat["control_references"])
                    or not isinstance(repeat["clients"], list)):
                return False
            for client in repeat["clients"]:
                if (not closed(client, "client_id stage broker_count statistics_reference") or not text(client["client_id"]) or not text(client["stage"])
                        or client["broker_count"] is not None and not integer(client["broker_count"]) or not statistics(client["statistics_reference"])):
                    return False
        return True

    def candidate(self, record, deadline):
        phase = self.p.read("phase.json")
        item, configuration = record["item"], record["configuration"]
        prefix = f"{phase['run_id']}/single-action-v2/{item}/{configuration}/"
        target = self.p.candidates / f"{item}-{configuration}.json"
        receipt_target = self.p.candidates / f"{item}-{configuration}-judge-completion.json"
        candidate_bytes = self.p.download_blob(prefix + "candidate.json", target, 16777216, deadline)
        receipt_bytes = self.p.download_blob(prefix + "judge-completion.json", receipt_target, 65536, deadline)
        accepted = smoke = evidence = False
        try:
            candidate, receipt = decode(candidate_bytes, 16777216), decode(receipt_bytes, 65536)
            pod = self.pod(record)
            if not self.candidate_shape(candidate, phase["run_kind"]) or not closed(receipt, RECEIPT_KEYS):
                raise ValueError("v2_candidate_shape")
            for document in (candidate, receipt):
                if (type(document["schema_version"]) is not int or document["schema_version"] != 2
                        or any(document[k] != v for k, v in (("run_id", phase["run_id"]), ("scenario_id", item), ("configuration_id", configuration), ("source_commit", phase["source_commit"])))):
                    raise ValueError("v2_candidate_identity")
            images = {worker: phase["images"][worker]["digest"] for worker in ("loadgen", "verifier")}
            if (candidate["image_digests"] != images or any(not re.fullmatch(DIGEST, v) for v in images.values())
                    or candidate["mode"] != "single-action-v2" or candidate["synthetic"] is not True or candidate["adr012_counts"] != "not_applicable"
                    or receipt["mode"] != "single-action-v2-judge" or receipt["candidate_name"] != prefix + "candidate.json"
                    or receipt["candidate_sha256"] != hashlib.sha256(candidate_bytes).hexdigest()
                    or receipt["job_name"] != record["job"] or receipt["pod_name"] != pod["pod_name"] or receipt["pod_uid"] != pod["pod_uid"]
                    or type(receipt["handler_exit_code"]) is not int or receipt["handler_exit_code"] != 0 or receipt["cleanup_completed"] is not True):
                raise ValueError("v2_candidate_receipt")
            diagnostics = candidate["diagnostics"]
            if phase["run_kind"] == "smoke":
                if diagnostics.count("smoke_only") != 1 or "full_experiment" in diagnostics:
                    raise ValueError("v2_candidate_mode")
            elif diagnostics.count("full_experiment") != 1 or "smoke_only" in diagnostics or "smoke_controls_failed" in diagnostics:
                raise ValueError("v2_candidate_mode")
            audit_valid = True
            if phase["run_kind"] == "batch" and item == "F06":
                references = [v for v in diagnostics if v.startswith("permission_audit_sha256:")]
                audit_valid = False
                if references:
                    if len(references) != 1 or not re.fullmatch(r"permission_audit_sha256:[a-f0-9]{64}", references[0]):
                        raise ValueError("v2_candidate_audit")
                    raw, _ = read(self.p.artifacts / "probe-v2-access-check.json", 32768)
                    if references[0] != "permission_audit_sha256:" + hashlib.sha256(raw).hexdigest():
                        raise ValueError("v2_candidate_audit")
                    audit_valid = True
                if not audit_valid and candidate["item_assessment"] is not None and candidate["item_assessment"]["verdict"] is not None:
                    raise ValueError("v2_candidate_audit")
            accepted = True
            evidence = (candidate["status"] == "complete_valid" and candidate["deterministic"] is True
                        and candidate["security_finding"] is False and audit_valid
                        and (candidate["configuration_id"] != final_configuration(item)
                             or candidate["item_assessment"] is not None and candidate["item_assessment"]["verdict"] is not None))
            smoke = (candidate["status"] == "complete_valid" and candidate["deterministic"] is True
                     and candidate["security_finding"] is False and "smoke_only" in candidate["diagnostics"]
                     and "smoke_controls_failed" not in candidate["diagnostics"])
        except (OSError, ValueError, KeyError, TypeError, UnicodeError, AttributeError):
            pass
        state = self.p.state()
        state.setdefault("candidates", []).append({"item": item, "configuration": configuration, "accepted": accepted,
            "smoke_valid": smoke, "evidence_valid": evidence, "candidate": target.name if candidate_bytes else None, "judge_completion": receipt_target.name if receipt_bytes else None})
        self.p.save_state(state)
        if not accepted:
            private_json(self.p.candidates / f"{item}-{configuration}-gap.json", {"item": item, "configuration": configuration, "reason": "v2_candidate_transport"})
        return accepted and (smoke if phase["run_kind"] == "smoke" else evidence)

    @staticmethod
    def admitted_slots(state, run, configurations=CONFIGURATIONS, native=False):
        """Count declared admissions only when every actor capture was transported and completed."""
        expected = {job_name(run, item, configuration, stage) for item, configuration in configurations
                    for stage, _, _ in stages(item, configuration, native) if stage != "judge"}
        actors = [record for record in state["modes"] if record.get("stage") != "judge"]
        if (len(actors) != len(expected) or {record["job"] for record in actors} != expected
                or any(record.get("capture_complete") is not True or type(record.get("admitted_client_slots")) is not int
                       or not 0 <= record["admitted_client_slots"] <= 5 for record in actors)):
            return None
        return sum(record["admitted_client_slots"] for record in actors)

    @staticmethod
    def assessment_shape(candidate, run_kind):
        assessment = candidate["item_assessment"]
        if run_kind == "smoke":
            return assessment is None
        item = candidate["scenario_id"]
        if item not in ASSESSMENT_LABELS or candidate["configuration_id"] != final_configuration(item):
            return assessment is None
        if assessment is None:
            return True
        labels = ASSESSMENT_LABELS[item]
        return (closed(assessment, "verdict hypotheses reason") and assessment["verdict"] in (None, "confirmed", "contradicted", "undocumented", "untestable")
                and closed(assessment["hypotheses"], labels)
                and all(v in ("holds", "contradicted", "recorded_only", "undecided") for v in assessment["hypotheses"].values())
                and (assessment["reason"] is None or text(assessment["reason"])))

    def access_admission(self, consume=False):
        """Check the same-host snapshot immediately before first client submission."""
        phase, state = self.p.read("phase.json"), self.p.state()
        audit = state.get("permission_audit", {})
        if audit.get("blocked"):
            return False
        if audit.get("first_submission_consumed") is True:
            return True
        now = time.monotonic()
        completed = audit.get("completed_monotonic")
        age = (now - completed) * 1000 if type(completed) in (int, float) else None
        valid = (audit.get("status") == "complete" and audit.get("run_id") == phase["run_id"]
                 and audit.get("boot_identity") is not None and audit.get("boot_identity") == self.p.boot_identity() and audit.get("clock") == "monotonic"
                 and type(age) in (int, float) and math.isfinite(age) and 0 <= age <= 60000
                 and isinstance(audit.get("projection_sha256"), str) and re.fullmatch(r"[a-f0-9]{64}", audit["projection_sha256"]))
        if not valid:
            audit["blocked"] = True
        elif consume:
            audit.update(first_submission_consumed=True, submission_age_ms=age)
        state["permission_audit"] = audit
        self.p.save_state(state)
        return bool(valid)

    def collect_access(self, deadline):
        phase = self.p.read("phase.json")
        state = self.p.state()
        if "permission_audit" in state:
            return state["permission_audit"].get("status")
        audit = {"status": "incomplete", "run_id": phase["run_id"], "boot_identity": self.p.boot_identity(),
                 "clock": "monotonic", "first_submission_consumed": False}
        state["permission_audit"] = audit
        self.p.save_state(state)
        previous = self.p.command_deadline
        self.p.command_deadline = deadline
        try:
            code = self.p.run(["python3", "infra/scripts/phase/probe_v2_access.py", str(self.p.private)], 600)
            if code in (124, 137):
                state = self.p.state()
                state["safety_stop"] = True
                self.p.save_state(state)
            audit["completed_monotonic"] = time.monotonic()
            raw, envelope = read(self.p.private / "probe-v2/access-check.json", 131072)
            projection_raw, projection = read(self.p.artifacts / "probe-v2-access-check.json", 32768)
            if (envelope["run_id"] != phase["run_id"] or envelope["source_commit"] != phase["source_commit"]
                    or envelope["projection_sha256"] != hashlib.sha256(projection_raw).hexdigest()
                    or base64.b64decode(envelope["projection_base64"], validate=True) != projection_raw):
                raise ValueError("v2_access_binding")
            audit["projection_sha256"] = envelope["projection_sha256"]
            if "safety_stop" in projection.get("reasons", []):
                state = self.p.state()
                state["safety_stop"] = True
                self.p.save_state(state)
            audit["status"] = projection["status"] if projection["status"] == "mismatch" or code == 0 and projection["status"] == "complete" else "incomplete"
            if not self.configmap(phase["run_id"] + "-v2-access-check", {"access-check.json": raw.decode()}):
                audit["status"] = "incomplete"
        except (OSError, ValueError, KeyError, TypeError, UnicodeError):
            audit["status"] = "incomplete"
        finally:
            self.p.command_deadline = previous
            state = self.p.state()
            state["permission_audit"] = audit
            self.p.save_state(state)
        return audit["status"]

    def run_batch(self):
        phase = self.p.read("phase.json")
        selection, configurations = self.selection(phase)
        items = phase.get("items")
        expected_jobs = sum(len(stages(i, c, self.native(phase))) for i, c in configurations)
        state = self.p.state()
        if phase["scenario"] == "probe-batch-3":
            state["not_selected"] = [item for item in BATCHES["probe-batch-3"] if item not in items]
        elif phase["run_kind"] == "batch":
            state["not_selected"] = [item for item in ITEMS if item not in items]
        elif selection == "authentication-controls":
            state["not_selected"] = [{"item": item, "configuration": configuration}
                                      for item, configuration in CONFIGURATIONS
                                      if (item, configuration) not in configurations]
        else:
            state["not_selected"] = []
        self.p.save_state(state)
        clock = self.p.start_batch_clock()
        phase = self.p.read("phase.json")
        end = phase["batch_started_monotonic"] + 14400
        if phase["scenario"] == "probe-batch-3" and set(items) <= set(NAMESPACE_ITEMS):
            return sibling("namespace_batch").NamespaceBatch(self).run(items, end)
        previous = self.p.command_deadline
        self.p.command_deadline = end
        scope_valid = False
        try:
            scope_valid = self.scope()
        except (OSError, ValueError, KeyError, TypeError, UnicodeError):
            private_json(self.p.artifacts / "v2-scope-gap.json", {"reason": "v2_scope_transport"})
        finally:
            self.p.command_deadline = previous
        passed = clock and scope_valid
        for item, configuration in configurations:
            selected_stages = stages(item, configuration, self.native(phase))
            if phase["run_kind"] == "batch" and item == "F06" and "permission_audit" not in self.p.state():
                if clock and self.p.admission_allowed() and end - time.monotonic() >= 600 + sum(s + 120 for _, _, s in selected_stages):
                    self.collect_access(end)
            reservation = sum(seconds + 120 for _, _, seconds in selected_stages)
            reason = None if clock and self.p.admission_allowed() and end - time.monotonic() >= reservation else "start_cap"
            deadline = min(end, time.monotonic() + reservation)
            fault_gap = None
            for stage, account, seconds in selected_stages:
                skip = reason or (fault_gap if stage != "judge" else None)
                if phase["run_kind"] == "batch" and item == "F06" and stage != "judge":
                    audit = self.p.state().get("permission_audit", {})
                    if audit.get("status") == "mismatch":
                        skip = "permission_configuration_mismatch"
                    elif not self.access_admission():
                        skip = "permission_evidence_incomplete"
                record = self.run_stage(item, configuration, stage, account, seconds, deadline, skip)
                if record.get("reason") in FAULT_GAPS:
                    fault_gap = record["reason"]
                if record["outcome"] != "complete" or record["collect"] != 0 or record.get("network_policy_deleted") is False:
                    passed = False
                if stage == "judge":
                    if record["outcome"] == "not_attempted":
                        self.p.candidate_gap(item, configuration, record.get("reason", "not_attempted"))
                        passed = False
                    elif not self.candidate(record, deadline):
                        passed = False
                elif record["outcome"] != "not_attempted":
                    self.p.command_deadline = deadline
                    try:
                        if not self.transfer(record):
                            passed = False
                    finally:
                        self.p.command_deadline = previous
        state = self.p.state()
        if phase["run_kind"] == "smoke" and selection == "all":
            # Preserve the established full-matrix report and acceptance behavior.
            state["not_selected"] = []
            self.p.save_state(state)
            private_json(self.p.artifacts / "probe-v2-smoke.json", {"schema_version": 2, "mode": "smoke_only", "selected_items": items, "run_id": phase["run_id"],
                "source_commit": phase["source_commit"], "image_digests": {w: phase["images"][w]["digest"] for w in ("loadgen", "verifier")},
                "jobs": len(state["modes"]), "action_slots": len(CONFIGURATIONS) * 5, "maximum_clients": sum(stage != "judge" for i, c in CONFIGURATIONS for stage, _, _ in stages(i, c)) * 5,
                "admitted_client_slots": self.admitted_slots(state, phase["run_id"]),
                "evidence_passed": passed and len(state["modes"]) == 49 and not state.get("safety_stop", False), "cleanup_required": True})
            return int(not passed or len(state["modes"]) != 49 or state.get("safety_stop", False))
        if selection == "authentication-controls":
            selected_jobs = {job_name(phase["run_id"], item, configuration, stage)
                             for item, configuration in configurations for stage, _, _ in stages(item, configuration, self.native(phase))}
            actual_jobs = [record.get("job") for record in state["modes"]]
            expected_candidates = {(item, configuration) for item, configuration in configurations}
            candidates = state.get("candidates", [])
            candidate_keys = [(candidate.get("item"), candidate.get("configuration")) for candidate in candidates]
            complete = (len(actual_jobs) == len(selected_jobs) and set(actual_jobs) == selected_jobs
                        and len(candidate_keys) == len(expected_candidates) and set(candidate_keys) == expected_candidates
                        and all(candidate.get("accepted") is True and candidate.get("smoke_valid") is True for candidate in candidates))
            if not complete or state.get("safety_stop", False):
                passed = False
            state["not_selected"] = [{"item": item, "configuration": configuration}
                                      for item, configuration in CONFIGURATIONS if (item, configuration) not in configurations]
            self.p.save_state(state)
            transport_passed = bool(passed and complete)
            private_json(self.p.artifacts / "authentication-metadata-collection.json", {
                "schema_version": 1, "mode": "authentication_metadata_collection", "selection": "authentication-controls",
                "run_id": phase["run_id"], "source_commit": phase["source_commit"],
                "image_digests": {w: phase["images"][w]["digest"] for w in ("loadgen", "verifier")},
                "configurations": [{"item": item, "configuration": configuration} for item, configuration in AUTHENTICATION_CONTROLS],
                "jobs": len(state["modes"]), "action_slots": 10, "maximum_clients": 30 if self.native(phase) else 15,
                "admitted_client_slots": self.admitted_slots(state, phase["run_id"], AUTHENTICATION_CONTROLS, self.native(phase)),
                "transport_passed": transport_passed, "metadata_assessed": False, "cleanup_required": True})
            return int(not transport_passed)
        private_json(self.p.artifacts / ("probe-v2-smoke.json" if phase["run_kind"] == "smoke" else "probe-v2-batch.json"), {"schema_version": 2, "mode": "smoke_only" if phase["run_kind"] == "smoke" else "full_experiment", "selected_items": items, "run_id": phase["run_id"],
            "source_commit": phase["source_commit"], "image_digests": {w: phase["images"][w]["digest"] for w in ("loadgen", "verifier")},
            "jobs": len(state["modes"]), "action_slots": len(configurations) * 5, "maximum_clients": sum(stage != "judge" for i, c in configurations for stage, _, _ in stages(i, c)) * 5,
            "admitted_client_slots": self.admitted_slots(state, phase["run_id"], configurations),
            "evidence_passed": passed and len(state["modes"]) == expected_jobs and not state.get("safety_stop", False), "cleanup_required": True})
        return int(not passed or len(state["modes"]) != expected_jobs or state.get("safety_stop", False))
