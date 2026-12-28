"""Publish pod snapshots without the Application Insights connection string.

A pod snapshot is the JSON that `kubectl get pods -o json` prints. It holds every environment variable of the pod, and the
workflows upload the snapshots as public run artifacts. The pods need the connection string; the artifacts must not hold it.
Each caller therefore saves the raw read in the private directory, which no workflow uploads, and publishes a redacted copy.
"""
import json
import os
from pathlib import Path

REDACTED = "[redacted]"
# The settings that carry the string: the workers' shared telemetry setting, the load generator's own, and the variable that the SDK reads.
CONNECTION_STRING_NAMES = frozenset((
    "Telemetry__ConnectionString", "LoadGen__ApplicationInsightsConnectionString", "APPLICATIONINSIGHTS_CONNECTION_STRING"))
# Every connection string has this field, so the marker also finds the string under a setting name that is added later:
# https://learn.microsoft.com/en-us/azure/azure-monitor/app/connection-strings ("Syntax")
MARKER = "instrumentationkey="


def raw_path(private, job):
    """Where a caller saves the unredacted read of a Job's pods."""
    return Path(private) / (job + ".raw-pods.json")


def redact(value):
    """A copy of a parsed JSON value in which REDACTED replaces each connection string. The argument is not changed."""
    if isinstance(value, dict):
        named = isinstance(value.get("name"), str) and value["name"] in CONNECTION_STRING_NAMES
        return {key: REDACTED if named and key == "value" and isinstance(item, str) else redact(item) for key, item in value.items()}
    if isinstance(value, list):
        return [redact(item) for item in value]
    if isinstance(value, str) and MARKER in value.casefold():
        return REDACTED
    return value


def publish(raw, public):
    """Write the redacted copy of the file `raw` to `public` and return the redacted document.

    Raises ValueError, and writes nothing, when `raw` is not strict JSON: its text could then hold the string in a form that
    redact cannot see. The error never carries the text, because callers record or print it.
    """
    data = Path(raw).read_bytes()
    try:
        document = redact(json.loads(data.decode("utf-8"), object_pairs_hook=_unique, parse_constant=_not_finite))
        text = json.dumps(document, indent=4, allow_nan=False) + "\n"
    except (ValueError, RecursionError):
        raise ValueError("pod snapshot is not strict JSON") from None
    descriptor = os.open(public, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
        os.fchmod(descriptor, 0o600)
        stream.write(text)
    return document


def _unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate key")
    return result


def _not_finite(_constant):
    raise ValueError("non-finite number")
