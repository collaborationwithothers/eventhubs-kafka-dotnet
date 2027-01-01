"""Run and judge the D01 and D03 parts of probe-batch-3 (issue 1104).

D01 asks what three Kafka admin calls do on Event Hubs. A client Job makes the calls, and this script
compares the client's answers with Azure's own listing. D03 asks whether one processing unit takes more
than 200 partitions. This script asks Azure itself and no Kafka client runs. A batch also runs the D01 limit
check, in which a client Job creates topics until something stops it. All parts use up the same namespace limits,
so they run one after the other, and each part starts from a checked namespace state.
"""
from http import HTTPStatus
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import time


def sibling(name):
    spec = importlib.util.spec_from_file_location("parchwell_namespace_batch_" + name, Path(__file__).with_name(name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


v2 = sibling("probe_v2")
state = sibling("namespace_state")
command_spec = importlib.util.spec_from_file_location(
    "parchwell_namespace_batch_command", Path(__file__).parents[1] / "lifecycle" / "command.py")
command_module = importlib.util.module_from_spec(command_spec)
command_spec.loader.exec_module(command_module)

# The event hubs of infra/ephemeral/eventhubs.tf. This script never changes or deletes them.
BASELINE = frozenset(("document-events", "document-state", "document-events-dlq"))
# The only event hubs that this script, or a D01 call, may create, and so the only ones it may delete.
# The limit check creates d01-limit-001 to d01-limit-133. The runner never deletes them.
LIMIT_HUB = "d01-limit-"
TEST_HUB = re.compile(r"d01-create-r[1-5]|d01-partitions|d01-limit-(?:00[1-9]|0[1-9][0-9]|1[0-2][0-9]|13[0-3])"
                      r"|d03-r[1-5]-[abc]")
# Worst case seconds of the whole D01 part, of one D03 cycle and of the limit check, from the limits of their steps.
D01_SECONDS = 8940
D03_SECONDS = 1140
LIMIT_SECONDS = 2400
D01_JOB_SECONDS = 900
LIMIT_JOB_SECONDS = 1980
D03_CYCLES = 5
# C3 to C5 run under probe, whose role assignment Microsoft says may take up to 10 minutes. C2 and C5 run first,
# and C3 does not start before this much of the D01 part has passed. So probe creates topics before loadgen tries.
ROLE_WAIT_SECONDS = 600
RUN_ORDER = (2, 5, 3, 4, 0, 1)
# The time an Azure listing gets to show a change before it is judged. No record shows the real delay.
SETTLE_SECONDS = 60
STATE_WAIT_SECONDS = 120
AZ_SECONDS = 60
PRIVATE_BYTES = 65536
TEXT_BYTES = 1024
API_VERSION = "2024-01-01"
CALLS = ("create_topics", "create_partitions", "describe_configs")
TARGETS = ("d01-create", "d01-partitions", "document-events")
# D01 makes the three calls under loadgen (C0 to C2) and again, in the same order, under probe (C3 to C5).
IDENTITIES = ("loadgen", "probe")
# Azure Event Hubs Data Owner, which only probe may hold, and only at the namespace (ADR-003).
OWNER_ROLE = "Azure Event Hubs Data Owner"
# The hubs of one D03 cycle: two fills to 200 partitions, then one more.
FILLS = (("a", 100), ("b", 32))
ATTEMPT = ("c", 1)
# Azure CLI prints a failed request as the HTTP reason phrase and the body in parentheses (azure-cli 2.94.1,
# util.py send_raw_request). Only a real reason phrase counts, so a lost connection is not read as a refusal.
PHRASES = sorted((status.phrase for status in HTTPStatus if status >= 400), key=len, reverse=True)
REFUSAL = re.compile(r"(?:^|ERROR: )(" + "|".join(map(re.escape, PHRASES)) + r")\((.*)\)\s*\Z", re.MULTILINE | re.DOTALL)
GUID = re.compile(r"[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}")


def refusal(text):
    """(status_text, code, message) when the error text is Azure's refusal, otherwise None."""
    match = REFUSAL.search(text)
    if match is None:
        return None
    code = message = None
    try:
        error = v2.decode(match[2].encode(), PRIVATE_BYTES)["error"]
        code = error.get("code") if isinstance(error.get("code"), str) else None
        message = error.get("message") if isinstance(error.get("message"), str) else None
    except (ValueError, KeyError, TypeError, AttributeError, RecursionError):
        pass
    return match[1], code, message


def private_file(path):
    return os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "wb")


def attempt(name, partitions):
    return {"name": name, "partitions": partitions, "outcome": "not_made", "status_text": None, "code": None, "message": None}


def not_taken(label):
    return {"label": label, "status": "not_taken"}


def add(reasons, reason):
    if reason not in reasons:
        reasons.append(reason)


def limit_check():
    """The limit check of a batch before it has run. Its status is set when the outcome is finished."""
    return {"status": "not_attempted", "reason": None, "ended_by": None, "creates": [], "error": None, "created": None,
            "before": not_taken("d01-limit-before"), "after": not_taken("d01-limit-after"), "listed": None,
            "listing_disagrees": None}


def limit_status(check, third, started, unexpected):
    """The status of the limit check from C3's answer and what was recorded. First match wins."""
    if third not in ("succeeded", "not_attempted", "incomplete"):
        return "not_applicable"
    if not started:
        return "not_attempted"
    # A record that was not accepted leaves ended_by null.
    if (check["ended_by"] in ("error", "maximum", "time") and check["after"]["status"] in ("matched", "mismatched")
            and not unexpected):
        return "complete"
    return "incomplete"


def repeat_entry(number, answer, error=None):
    error = error or {}
    return {"repeat": number, "answer": answer, **{key: error.get(key) for key in ("code", "origin", "reason")}}


def repeat_answer(slot):
    """The answer of one repeat from its capture slot. First match wins."""
    if not slot["terminal"] or slot["diagnostics"]:
        return "incomplete"
    if slot["result"] == "success":
        return "succeeded"
    error = slot["error"]
    if error is None:
        return "incomplete"
    code, origin = error["code"], error["origin"]
    if origin != "broker":
        return "not_supported" if code == -165 else "no_answer"
    if code == 35:
        return "not_supported"
    return "not_allowed" if code in (29, 31) else "other_error"


def configuration_answer(started, offered, repeats):
    """(answer, offer_disagrees) of one configuration. First match wins."""
    if not started:
        return "not_attempted", False
    answers = [repeat["answer"] for repeat in repeats]
    if "incomplete" in answers:
        return "incomplete", False
    if (offered is False and set(answers) & {"succeeded", "not_allowed", "other_error"}
            or offered is True and any(repeat["code"] == -165 for repeat in repeats)):
        return "mixed", True
    if set(answers) == {"not_supported"} or offered is False and set(answers) <= {"not_supported", "no_answer"}:
        return "not_supported", False
    if len({(repeat["answer"], repeat["code"]) for repeat in repeats}) == 1:
        return answers[0], False
    return "mixed", False


def permission_answer(answers):
    if set(answers) & {"not_attempted", "incomplete"}:
        return "incomplete"
    if "not_allowed" in answers:
        return "matters"
    if set(answers) & {"no_answer", "other_error", "mixed"}:
        return "unclear"
    return "not_needed"


def listing_disagrees(index, repeats, hubs, changed):
    """Whether Azure's listing after the calls differs from what the client's answers say happened."""
    index %= len(CALLS)
    succeeded = {repeat["repeat"] for repeat in repeats if repeat["answer"] == "succeeded"}
    partitions = {hub["name"]: hub["partitions"] for hub in hubs}
    if index == 0:
        return {number for number in range(1, 6) if f"d01-create-r{number}" in partitions} != succeeded
    if index == 1:
        return partitions.get("d01-partitions") != 1 + max(succeeded, default=0)
    return changed


def permission_of(loadgen, probe):
    """What the Data Owner role does for one call, from its two configurations. First match wins."""
    answers = (loadgen["answer"], probe["answer"])
    if set(answers) & {"not_attempted", "incomplete"}:
        return "incomplete"
    if "mixed" in answers:
        return "mixed"
    if loadgen["listing_disagrees"] is True or probe["listing_disagrees"] is True:
        return "disputed"
    if loadgen["answer"] == "succeeded":
        return "not_needed"
    if probe["answer"] == "succeeded":
        return "decides"
    # Without a delivered control message, the role may not have been in force when the calls ran.
    if probe["control"] is None or probe["control"]["outcome"] != "delivered":
        return "unproven"
    codes = [{repeat["code"] for repeat in entry["repeats"]} for entry in (loadgen, probe)]
    return "no_effect" if answers[0] == answers[1] and codes[0] == codes[1] else "changes_error"


def owner_granted(deployed):
    """Whether the only Data Owner assignment is probe's own, at this namespace."""
    principal = deployed.get("accounts", {}).get("probe", {}).get("principal_id")
    owners = [(entry.get("service_account"), entry.get("principal_id"), entry.get("scope"))
              for entry in deployed["assignments"].values() if entry["role_definition_name"] == OWNER_ROLE]
    return bool(principal) and owners == [("probe", principal, deployed["namespace_id"])]


class NamespaceBatch:
    def __init__(self, probe):
        self.probe = probe
        self.p = probe.p
        # Set once a part may no longer run, to the reason name that every later part gets.
        self.stop = None
        # True after a listing that holds a hub this script does not know, or lacks a baseline hub.
        self.unexpected = False
        self.hubs = None
        self.private_names = ()
        self.sent = 0
        # Set when the limit check's Job was applied.
        self.limit_started = False

    # Text, state and Azure commands.

    def safe(self, value):
        """The value with the namespace, resource group and every GUID replaced, cut at 1024 bytes."""
        if value is None:
            return None
        for name, placeholder in self.private_names:
            value = re.sub(re.escape(name), placeholder, value, flags=re.IGNORECASE)
        return GUID.sub("<id>", value).encode("utf-8", errors="replace")[:TEXT_BYTES].decode("utf-8", errors="ignore")

    def bind(self):
        deployed = v2.unwrap(self.p.read("ephemeral-output.json")["probe_v2_role_scope"])
        self.namespace_id = str(deployed["namespace_id"])
        match = re.fullmatch(state.NAMESPACE_ID, self.namespace_id)
        if match is None:
            raise ValueError("namespace_batch_resource_id")
        names = ((match["name"], "<namespace>"), (match["group"], "<resource-group>"))
        self.private_names = tuple(sorted(names, key=lambda pair: -len(pair[0])))
        return deployed

    def observe(self, label, event_hubs, partitions, wait_seconds=STATE_WAIT_SECONDS):
        """Take one namespace state record. Returns {label, status} and keeps the listed hubs."""
        state.NamespaceState(self.p, self.check_hubs).observe(label, event_hubs, partitions, wait_seconds)
        _, record = v2.read(self.p.artifacts / f"namespace-state-{label}.json", 4194304)
        self.hubs = record["event_hubs"]
        return {"label": label, "status": record["status"]}

    def check_hubs(self, hubs):
        """Latch a listing with an unknown hub or without a baseline hub. A later listing does not clear it."""
        names = {hub["name"] for hub in hubs}
        if not BASELINE <= names or any(not TEST_HUB.fullmatch(name) for name in names - BASELINE):
            self.unexpected = True

    def send(self, method, name, body=None):
        """Run one az rest request. Returns (exit code, stdout, error text). Nothing is printed.

        The command line holds the subscription ID, so this does not go through Phase.run, which prints it.
        """
        url = f"https://management.azure.com{self.namespace_id}/eventhubs/{name}?api-version={API_VERSION}"
        command = ["az", "rest", "--method", method, "--url", url]
        if body is not None:
            command += ["--body", body]
        command += ["--output", "json", "--only-show-errors"]
        seconds = AZ_SECONDS
        if self.p.command_deadline is not None:
            seconds = min(seconds, self.p.command_deadline - time.monotonic())
        if seconds <= 0:
            return None
        directory = self.p.private / "namespace-batch"
        directory.mkdir(mode=0o700, exist_ok=True)
        self.sent += 1
        output, errors = (directory / f"{self.sent}.{name}" for name in ("stdout", "stderr"))
        try:
            # Files and not pipes: a child that outlives the CLI wrapper cannot then hold this call open.
            with private_file(output) as out, private_file(errors) as err:
                process = subprocess.Popen(command, cwd=self.p.repo, start_new_session=True, stdout=out, stderr=err)
                try:
                    code = process.wait(timeout=seconds)
                except subprocess.TimeoutExpired:
                    # SIGTERM first, so that the wrapper can stop the CLI process it started.
                    command_module.stop_group(process)
                    code = 124
                except BaseException:
                    command_module.stop_group(process)
                    raise
        except OSError:
            return 127, b"", ""
        os.truncate(errors, min(errors.stat().st_size, PRIVATE_BYTES))
        with output.open("rb") as stream:
            answer = stream.read(PRIVATE_BYTES)
        # The reply names the resource by its full ID, so it is not kept.
        output.unlink()
        return code, answer, errors.read_bytes().decode("utf-8", errors="replace")

    def change(self, entry, method, body=None):
        """Make one create or delete and fill its attempt record. True when Azure accepted it."""
        result = self.send(method, entry["name"], body)
        if result is None:
            return False
        code, output, errors = result
        entry["outcome"] = "no_answer"
        if code == 0:
            if method == "delete":
                entry["outcome"] = "accepted"
            else:
                try:
                    answer = v2.decode(output, PRIVATE_BYTES)
                    if (answer["name"] == entry["name"] and type(answer["properties"]["partitionCount"]) is int
                            and answer["properties"]["partitionCount"] == entry["partitions"]):
                        entry["outcome"] = "accepted"
                except (ValueError, KeyError, TypeError, RecursionError):
                    pass
        elif code != 124:
            found = refusal(errors)
            if found is not None:
                entry.update(outcome="refused", status_text=self.safe(found[0]), code=self.safe(found[1]),
                             message=self.safe(found[2]))
        return entry["outcome"] == "accepted"

    def create(self, entry):
        body = json.dumps({"properties": {"partitionCount": entry["partitions"], "messageRetentionInDays": 1}},
                          separators=(",", ":"))
        return self.change(entry, "put", body)

    def delete(self, name, deletes):
        entry = attempt(name, None)
        deletes.append(entry)
        self.change(entry, "delete")

    def time_left(self, end, seconds):
        return self.p.admission_allowed() and end - time.monotonic() >= seconds

    # D01.

    def d01_outcome(self, run, commit):
        calls = [(identity, call, target) for identity in IDENTITIES for call, target in zip(CALLS, TARGETS)]
        configurations = [{"configuration_id": f"C{index}", "identity": identity, "call": call, "target": target,
                           "offered": None, "control": None,
                           "answer": "not_attempted", "changed": None, "listing_disagrees": None,
                           "before": not_taken(f"d01-c{index}-before"), "after": not_taken(f"d01-c{index}-after"),
                           "repeats": [repeat_entry(number, "not_attempted") for number in range(1, 6)]}
                          for index, (identity, call, target) in enumerate(calls)]
        return {"schema_version": 3, "mode": "d01_admin_outcome", "run_id": run, "source_commit": commit,
                "complete": False, "reasons": [], "identity": "loadgen", "roles": [], "probe_roles": [],
                "permission_answer": "incomplete", "permissions": [{"call": call, "answer": "incomplete"} for call in CALLS],
                "security_finding": False, "setup": attempt("d01-partitions", 1),
                "probe_setup": attempt("d01-partitions", 1), "deletes": [], "configurations": configurations,
                "run_order": [f"C{index}" for index in RUN_ORDER],
                "limit_check": limit_check() if self.batch() else None}

    def batch(self):
        return self.p.read("phase.json")["run_kind"] == "batch"

    def stop_for(self, reason, reasons):
        self.stop = self.stop or reason
        add(reasons, reason)

    def run_d01(self, outcome, end):
        deployed = self.bind()
        for key, account in (("roles", "loadgen"), ("probe_roles", "probe")):
            outcome[key] = sorted({assignment["role_definition_name"] for assignment in deployed["assignments"].values()
                                   if assignment["service_account"] == account})
        reasons = outcome["reasons"]
        # Before the time check, so that a missing grant is the only reason. It also stops D03.
        if not owner_granted(deployed):
            self.stop_for("grant_missing", reasons)
            return
        if not self.time_left(end, D01_SECONDS):
            add(reasons, "start_cap")
            return
        began = time.monotonic()
        for index in RUN_ORDER:
            if self.stop:
                add(reasons, self.stop)
                return
            if index == 3:
                wait = began + ROLE_WAIT_SECONDS - time.monotonic()
                if wait > 0:
                    self.p.sleep(wait)
            self.run_configuration(outcome, index, outcome["configurations"][index], end)
        if self.stop:
            add(reasons, self.stop)
            return
        outcome["end_status"] = self.observe("d01-end", len(BASELINE), 68)["status"]
        if self.unexpected:
            self.stop_for("unexpected_hub", reasons)
        if outcome["end_status"] != "matched":
            add(reasons, "not_clean")

    def run_configuration(self, outcome, index, entry, end):
        reasons = outcome["reasons"]
        hubs, partitions = 3, 68
        # Both CreatePartitions configurations start from a new hub with 1 partition.
        if entry["call"] == "create_partitions":
            if not self.create(outcome["setup" if entry["identity"] == "loadgen" else "probe_setup"]):
                self.stop_for("target_setup_failed", reasons)
                return
            hubs, partitions = 4, 69
        entry["before"] = self.observe(f"d01-c{index}-before", hubs, partitions)
        before = self.hubs
        if self.unexpected:
            self.stop_for("unexpected_hub", reasons)
        if entry["before"]["status"] != "matched":
            self.stop_for("starting_state", reasons)
        if self.stop:
            return
        deadline = min(end, time.monotonic() + D01_JOB_SECONDS + 120)
        record = self.probe.run_stage("D01", entry["configuration_id"], "action", entry["identity"], D01_JOB_SECONDS,
                                      deadline)
        started = record["apply"] is not None
        if started:
            entry["answer"] = "incomplete"
            entry["repeats"] = [repeat_entry(number, "incomplete") for number in range(1, 6)]
            self.judge(entry, record, deadline)
        if self.p.state().get("safety_stop"):
            self.stop_for("safety_stop", reasons)
        if started:
            self.p.sleep(SETTLE_SECONDS)
            entry["after"] = self.observe(f"d01-c{index}-after", hubs, partitions, 0)
            after = self.hubs
            if self.unexpected:
                self.stop_for("unexpected_hub", reasons)
            if before is not None and after is not None:
                entry["changed"] = before != after
                entry["listing_disagrees"] = listing_disagrees(index, entry["repeats"], after, entry["changed"])
        entry["answer"], disagrees = configuration_answer(started, entry["offered"], entry["repeats"])
        if disagrees:
            add(reasons, "offer_disagrees")
        if not self.stop:
            for hub in [hub["name"] for hub in self.hubs or [] if hub["name"] not in BASELINE]:
                if not hub.startswith(LIMIT_HUB):
                    self.delete(hub, outcome["deletes"])

    def transfer(self, record, deadline):
        previous = self.p.command_deadline
        self.p.command_deadline = deadline
        try:
            return self.probe.transfer(record)
        finally:
            self.p.command_deadline = previous

    def judge(self, entry, record, deadline):
        """Fill the repeats and the offer of one configuration from its transferred records."""
        if record["outcome"] == "not_attempted" or not self.transfer(record, deadline):
            return
        # A capture with a handler or cleanup failure transfers for diagnosis only. It is not accepted evidence.
        if record.get("capture_complete") is not True:
            return
        admin, capture = self.probe.admin_evidence[record["job"]]
        if admin["offer"]["status"] == "observed":
            entry["offered"] = admin["offer"][entry["call"]] is not None
        entry["control"] = admin["control"]
        repeats = []
        for slot in capture["repeats"]:
            error = slot["error"]
            if error is not None:
                error = {**error, "reason": self.safe(error["reason"])}
            repeats.append(repeat_entry(slot["repeat"], repeat_answer(slot), error))
        entry["repeats"] = repeats

    def finish_d01(self, outcome):
        configurations = outcome["configurations"]
        end_status = outcome.pop("end_status", None)
        answers = [entry["answer"] for entry in configurations]
        loadgen, probe = configurations[:len(CALLS)], configurations[len(CALLS):]
        # permission_answer and security_finding speak about loadgen only. A change made by probe is not a finding.
        outcome["permission_answer"] = permission_answer(answers[:len(CALLS)])
        outcome["permissions"] = [{"call": call, "answer": permission_of(*pair)}
                                  for call, pair in zip(CALLS, zip(loadgen, probe))]
        outcome["security_finding"] = (
            any(entry["changed"] is True for entry in loadgen)
            or any(repeat["answer"] == "succeeded" for entry in loadgen[:2] for repeat in entry["repeats"]))
        check = outcome["limit_check"]
        if check is not None:
            check["status"] = limit_status(check, answers[3], self.limit_started, self.unexpected)
        outcome["complete"] = (not set(answers) & {"not_attempted", "incomplete"} and end_status == "matched"
                               and "unexpected_hub" not in outcome["reasons"]
                               and all(entry["after"]["status"] in ("matched", "mismatched") for entry in configurations)
                               and (check is None or check["status"] in ("complete", "not_applicable")))

    # The D01 limit check.

    def run_limit(self, outcome, end):
        """Create topics through Kafka until an error, 133 topics or 30 minutes. It runs after every other part."""
        check, reasons = outcome["limit_check"], outcome["reasons"]
        third = outcome["configurations"][3]["answer"]
        if self.p.state().get("safety_stop"):
            self.stop = self.stop or "safety_stop"
        reason = None
        if third not in ("succeeded", "not_attempted", "incomplete"):
            reason = "create_topics_not_working"
        elif self.stop:
            reason = self.stop
        elif third != "succeeded":
            reason = "create_topics_unknown"
        elif not self.time_left(end, LIMIT_SECONDS):
            reason = "start_cap"
            add(reasons, reason)
        else:
            check["before"] = self.observe("d01-limit-before", len(BASELINE), 68)
            # An earlier listing of the wait can hold an unknown hub although the last one matches.
            if self.unexpected:
                reason = "starting_state"
                self.stop_for("unexpected_hub", reasons)
            if check["before"]["status"] != "matched":
                reason = "starting_state"
                self.stop_for(reason, reasons)
        check["reason"] = reason
        deadline = min(end, time.monotonic() + LIMIT_JOB_SECONDS + 120)
        # A check that does not start still gets its job record, with the reason.
        record = self.probe.run_stage("D01", "C3", "limit", "probe", LIMIT_JOB_SECONDS, deadline, skip=reason)
        if record["apply"] is None:
            return
        self.limit_started = True
        self.judge_limit(check, record, deadline)
        if self.p.state().get("safety_stop"):
            self.stop_for("safety_stop", reasons)
        self.p.sleep(SETTLE_SECONDS)
        created = None if check["created"] is None else {
            f"{LIMIT_HUB}{create['number']:03d}" for create in check["creates"] if create["result"] == "created"}
        expected = len(created or ())
        check["after"] = self.observe("d01-limit-after", len(BASELINE) + expected, 68 + expected, 0)
        if self.unexpected:
            self.stop_for("unexpected_hub", reasons)
        if self.hubs is not None:
            listed = {hub["name"] for hub in self.hubs if hub["name"].startswith(LIMIT_HUB)}
            check["listed"] = len(listed)
            if created is not None:
                check["listing_disagrees"] = listed != created

    def judge_limit(self, check, record, deadline):
        """Fill the check from the limit line. The capture's exit code does not matter for it."""
        if record["outcome"] == "not_attempted" or not self.transfer(record, deadline):
            return
        line, _ = self.probe.limit_evidence[record["job"]]
        error = line["error"]
        if error is not None:
            error = {"code": error["code"], "origin": error["origin"], "reason": self.safe(error["reason"])}
        check.update(ended_by=line["ended_by"], creates=line["creates"], error=error,
                     created=sum(create["result"] == "created" for create in line["creates"]))

    # D03.

    def d03_outcome(self, run, commit):
        cycles = []
        for number in range(1, (D03_CYCLES if self.batch() else 1) + 1):
            hub = f"d03-r{number}-"
            cycles.append({"cycle": number, "status": "incomplete", "reasons": [],
                           "fill": [attempt(hub + suffix, partitions) for suffix, partitions in FILLS],
                           "attempt": attempt(hub + ATTEMPT[0], ATTEMPT[1]), "deletes": [],
                           **{key: not_taken(hub + key) for key in ("start", "full", "after", "clean")}})
        return {"schema_version": 1, "mode": "d03_partition_outcome", "run_id": run, "source_commit": commit,
                "complete": False, "reasons": [], "cycles": cycles}

    def run_d03(self, outcome, end):
        previous = None
        for cycle in outcome["cycles"]:
            if self.stop:
                add(cycle["reasons"], self.stop)
            elif previous is not None and not self.cycle_complete(previous):
                add(cycle["reasons"], "previous_cycle")
            else:
                if previous is not None:
                    self.p.sleep(SETTLE_SECONDS)
                self.run_cycle(cycle, end)
            previous = cycle

    def run_cycle(self, cycle, end):
        reasons = cycle["reasons"]
        label = f"d03-r{cycle['cycle']}-"
        self.bind()
        if not self.time_left(end, D03_SECONDS):
            add(reasons, "start_cap")
            return
        cycle["start"] = self.observe(label + "start", 3, 68)
        if self.unexpected:
            self.stop_for("unexpected_hub", reasons)
        if cycle["start"]["status"] != "matched":
            self.stop_for("starting_state", reasons)
        if self.stop:
            return
        first, second = cycle["fill"]
        if not (self.create(first) and self.create(second)):
            add(reasons, "fill_failed")
        else:
            cycle["full"] = self.observe(label + "full", 5, 200)
            if cycle["full"]["status"] != "matched":
                add(reasons, "not_full")
            elif not self.unexpected:
                self.try_one_more(cycle)
        if self.unexpected:
            self.stop_for("unexpected_hub", reasons)
        else:
            for entry in (cycle["attempt"], second, first):
                if entry["outcome"] != "not_made":
                    self.delete(entry["name"], cycle["deletes"])
        cycle["clean"] = self.observe(label + "clean", 3, 68)
        if self.unexpected:
            self.stop_for("unexpected_hub", reasons)
        if cycle["clean"]["status"] != "matched":
            add(reasons, "not_clean")

    def try_one_more(self, cycle):
        """The one attempt above 200 partitions. It is never repeated."""
        entry = cycle["attempt"]
        self.create(entry)
        if entry["outcome"] == "no_answer":
            add(cycle["reasons"], "attempt_unanswered")
        hubs, partitions = (6, 201) if entry["outcome"] == "accepted" else (5, 200)
        self.p.sleep(SETTLE_SECONDS)
        cycle["after"] = self.observe(f"d03-r{cycle['cycle']}-after", hubs, partitions)
        if cycle["after"]["status"] != "matched":
            add(cycle["reasons"], "after_unexpected")

    @staticmethod
    def cycle_complete(cycle):
        matched = all(cycle[key]["status"] == "matched" for key in ("start", "full", "after", "clean"))
        return matched and cycle["attempt"]["outcome"] in ("accepted", "refused") and not cycle["reasons"]

    def finish_d03(self, outcome):
        previous = None
        for cycle in outcome["cycles"]:
            # An exception in a cycle leaves the later ones, which did not run, without a reason.
            if previous is not None and not self.cycle_complete(previous) and not cycle["reasons"]:
                add(cycle["reasons"], "previous_cycle")
            previous = cycle
            if self.cycle_complete(cycle):
                cycle["status"] = "complete"
            for reason in cycle["reasons"]:
                add(outcome["reasons"], reason)
        outcome["complete"] = all(cycle["status"] == "complete" for cycle in outcome["cycles"])

    # Both items.

    def write(self, name, value):
        for directory in (self.p.artifacts, self.p.candidates):
            v2.private_json(directory / name, value)

    def run(self, items, end):
        """Run the selected items in order. 0 only when each outcome is complete and no call changed anything.

        Each selected item's outcome file is written on every path, so that the candidate upload has a file.
        """
        phase = self.p.read("phase.json")
        parts = {"D01": (self.d01_outcome, self.run_d01, self.finish_d01, "d01-outcome.json"),
                 "D03": (self.d03_outcome, self.run_d03, self.finish_d03, "d03-outcome.json")}
        selected = [(item, parts[item][0](phase["run_id"], phase["source_commit"])) for item in parts if item in items]
        steps = [(item, parts[item][1], outcome) for item, outcome in selected]
        # The limit check fills the namespace and leaves it so, and therefore runs after every other part.
        steps += [("D01 limit check", self.run_limit, outcome) for item, outcome in selected
                  if item == "D01" and outcome["limit_check"] is not None]
        previous = self.p.command_deadline
        self.p.command_deadline = end
        passed = True
        try:
            for name, step, outcome in steps:
                try:
                    step(outcome, end)
                except Exception as exception:  # The text of an exception can hold a private name.
                    print(f"namespace batch {name} failed: {type(exception).__name__}", flush=True)
                    passed = False
        finally:
            self.p.command_deadline = previous
            for item, outcome in selected:
                parts[item][2](outcome)
                self.write(parts[item][3], outcome)
                passed = passed and outcome["complete"] and not outcome.get("security_finding", False)
        return int(not passed)
