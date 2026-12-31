"""Read the event hubs and partitions of the run's namespace at one moment (issue 1102).

D01 and D03 need to show what was on the namespace when a client acted. namespace_batch.py calls it.
"""
import importlib.util
from pathlib import Path
import re
import time

LABEL = r"[a-z0-9](?:[a-z0-9-]{0,38}[a-z0-9])?"
# A leading hyphen is refused so that a name cannot be read as an option of the az command.
NAMESPACE_ID = (r"/subscriptions/[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}"
                r"/resourceGroups/(?P<group>[^/\s-][^/\n]*)/providers/Microsoft\.EventHub/namespaces/(?P<name>[A-Za-z][A-Za-z0-9-]*)")
QUERY = "[].{name:name,partitions:partitionCount}"
MAXIMUM = 1048576


def _probe_v2():
    spec = importlib.util.spec_from_file_location("parchwell_probe_v2_for_namespace_state",
                                                  Path(__file__).with_name("probe_v2.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


v2 = _probe_v2()


class NamespaceState:
    def __init__(self, phase, on_listing=None):
        self.p = phase
        # Called with the hubs of every listing that could be read, also of those that a wait replaces.
        self.on_listing = on_listing

    def observe(self, label, expected_event_hubs, expected_partitions, wait_seconds=0):
        """Write namespace-state-<label>.json and return True only when both totals are as expected.

        With wait_seconds above 0 the listing repeats every 10 s until both totals match or that time is
        over. One record is written, of the last listing.
        """
        if not isinstance(label, str) or not re.fullmatch(LABEL, label):
            raise ValueError("namespace_state_label")
        target = self.p.artifacts / f"namespace-state-{label}.json"
        if target.exists():
            raise ValueError("namespace_state_exists")
        frozen = self.p.read("phase.json")
        deployed = v2.unwrap(self.p.read("ephemeral-output.json")["probe_v2_role_scope"])
        match = re.fullmatch(NAMESPACE_ID, str(deployed["namespace_id"]))
        if match is None:
            raise ValueError("namespace_state_resource_id")
        listing = self.p.private / f"namespace-state-{label}-list.json"
        end = time.monotonic() + wait_seconds
        while True:
            listing.unlink(missing_ok=True)
            code = self.p.run(["az", "eventhubs", "eventhub", "list", "--resource-group", match["group"],
                               "--namespace-name", match["name"], "--query", QUERY, "--output", "json"],
                              60, output=listing, maximum=MAXIMUM)
            observed = time.time_ns() // 1_000_000
            hubs = None
            reason = "list_failed"
            try:
                if code == 0:
                    with listing.open("rb") as stream:
                        raw = stream.read(MAXIMUM + 1)
                    if len(raw) <= MAXIMUM:
                        reason = "invalid_list"
                        hubs = self.event_hubs(v2.decode(raw, MAXIMUM))
            except (OSError, ValueError, RecursionError):
                pass
            if hubs is not None and self.on_listing is not None:
                self.on_listing(hubs)
            record = {"schema_version": 1, "mode": "namespace_state", "run_id": frozen["run_id"],
                      "source_commit": frozen["source_commit"], "label": label, "observed_unix_ms": observed,
                      "status": "incomplete", "reason": reason,
                      "expected": {"event_hub_count": expected_event_hubs, "partition_count": expected_partitions},
                      "event_hub_count": None, "partition_count": None, "event_hubs": hubs}
            if hubs is not None:
                count, partitions = len(hubs), sum(hub["partitions"] for hub in hubs)
                matched = count == expected_event_hubs and partitions == expected_partitions
                record.update(status="matched" if matched else "mismatched", reason=None if matched else "unexpected_state",
                              event_hub_count=count, partition_count=partitions)
            if record["status"] == "matched" or time.monotonic() >= end:
                break
            self.p.sleep(10)
        v2.private_json(target, record)
        return record["status"] == "matched"

    @staticmethod
    def event_hubs(value):
        """The listed event hubs sorted by name, or a ValueError when the list is not in the expected form."""
        if (not isinstance(value, list)
                or not all(v2.closed(hub, "name partitions") and isinstance(hub["name"], str) and hub["name"]
                           and v2.integer(hub["partitions"], 1) for hub in value)
                or len({hub["name"] for hub in value}) != len(value)):
            raise ValueError("namespace_state_list")
        return sorted(({"name": hub["name"], "partitions": hub["partitions"]} for hub in value), key=lambda hub: hub["name"])
