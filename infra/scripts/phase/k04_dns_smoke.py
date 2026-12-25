"""The K04 DNS smoke: run a subject and a witness consumer four times with CoreDNS query logging on, and count each member's DNS queries.

Each trial applies a subject Job with the trial's `consumer_reconnect` settings and a witness Job on the baseline (scenario K04,
configuration C0), waits until both hold disjoint assignments, runs the load generator once, waits for both members to end, reads each
member's registration marker, processed rows, partition events, consumer errors, pause rows and connection rows, and counts the DNS
queries that came from the member's pod IP address while the trial ran. It changes no worker, scenario or verifier, judges nothing and
publishes no result. The sequence, the bounds and the evidence file are set by plan k04-dns-smoke (issue 1023), sections 3B.1 to 3B.6;
docs/operations/k04-dns-smoke.md describes the evidence. The workflow alone creates and deletes every Job and pod (ADR-020); this module
also changes one ConfigMap and restarts `coredns` (coredns_logging.py), as ADR-020 allows for K04 only.

The module extends the K02 CPU smoke (k02_cpu_smoke.py) and reuses its trial steps, readiness poll, range read and clock unchanged. It
provides its own constants, shapes, row parsing, trial records and commands where the K02 methods read a K02 constant, and it never
patches the K02 module's globals. The evidence holds counts, query types, response codes and three name classes, never a DNS name or an
IP address.
"""
import importlib.util
import ipaddress
import json
import re
import sys
from pathlib import Path


def load_sibling(name, file):
    """A module beside this one, loaded by path as the K02 module loads the C06 module, once per process."""
    module = sys.modules.get(name)
    if module is None:
        spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(file))
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return module


k02 = load_sibling("parchwell_k02_cpu_smoke", "k02_cpu_smoke.py")
dns = load_sibling("parchwell_coredns_logging", "coredns_logging.py")
c06 = k02.c06
CONTAINER, ROW_LIMIT = k02.CONTAINER, k02.ROW_LIMIT
clean = k02.clean
STORAGE_SHAPE = k02.STORAGE_SHAPE
TRIALS = k02.TRIALS
SUBJECT_MODE, WITNESS_MODE, LOADGEN_MODE = k02.SUBJECT_MODE, k02.WITNESS_MODE, k02.LOADGEN_MODE
# The subject's settings, one row per trial (plan k04-dns-smoke 3B.2). The chart schema and the worker admit only these four rows.
SETTING_KEYS = ("broker_address_ttl_ms", "connections_max_idle_ms", "pause_count", "pause_ms")
SETTINGS = {number: dict(zip(SETTING_KEYS, row)) for number, row in
            {1: (1000, 0, 0, 0), 2: (1000, 10000, 5, 20000), 3: (0, 10000, 5, 20000), 4: (1000, 0, 1, 300000)}.items()}
# Policy values of plan section 3B.3, the K02 module's values plus the start read; not measurements.
READINESS_CAP_SECONDS = k02.READINESS_CAP_SECONDS
POLL_INTERVAL_SECONDS = k02.POLL_INTERVAL_SECONDS
MEMBER_END_CAP_SECONDS = k02.MEMBER_END_CAP_SECONDS
FINAL_READ_CAP_SECONDS = k02.FINAL_READ_CAP_SECONDS
TRIAL_WORST_CASE_SECONDS = k02.TRIAL_WORST_CASE_SECONDS + dns.START_READ_CAP_SECONDS
RUN_BUDGET_SECONDS = k02.RUN_BUDGET_SECONDS
REASONS = k02.REASONS + dns.ENABLE_REASONS
LOADGEN_OUTCOMES = k02.LOADGEN_OUTCOMES
RECORD_READS = k02.RECORD_READS
CONDITIONS = k02.CONDITIONS
JOB_ENDS = k02.JOB_ENDS
CONTAINER_STATES = k02.CONTAINER_STATES
DNS_OUTCOMES = ("counted", *dns.LOG_CAUSES, "pod_ip_missing", "pod_ip_shared")
STATE_KEY = "k04_dns_smoke"
# The six K04 registration keys, in the order of plan 3A.5.
REGISTRATION_KEYS = ("cgroup_v2", "cpu_max", "memory_max", "resolv_ndots", "resolv_search_count", "resolv_nameserver_count")
# The member's `settings` keys and the `effective_settings` key each is read from.
EFFECTIVE_SETTINGS = {"broker_address_ttl": "broker.address.ttl", "connections_max_idle": "connections.max.idle.ms"}
BROKER_TEXT_KEYS, BROKER_NUMBER_KEYS = ("source", "state"), ("node_id", "connects", "disconnects")

# Closed shapes of the evidence file (plan section 3B.5). None is a leaf; a dict is a closed object; a list holds one shape.
HANDLE_SHAPE = dict.fromkeys(("source", "node_id", "connects", "disconnects", "reconnects", "last_state"))
DNS_SHAPE = {"event_hubs": None, "other": None, "unparsed": None, "distinct_search_names": None,
             "rows": [dict.fromkeys(("class", "type", "rcode", "count"))]}
MEMBER_SHAPE = {
    "pod": None, "pod_uid": None, "node": None, "registration": dict.fromkeys(REGISTRATION_KEYS), "record_read": None,
    "processed": {"rows": None, "duration_microseconds_min": None, "duration_microseconds_max": None},
    "partition_events": {"assigned": None, "revoked": None, "lost": None},
    "consumer_errors": {"rows": None, "fatal_rows": None, "codes": [None]},
    "completion_receipt": None, "job_end": None, "container": {"state": None, "reason": None, "exit_code": None},
    "pod_phase": None, "pod_reason": None, "settings": dict.fromkeys(EFFECTIVE_SETTINGS), "pauses": {"started": None, "ended": None},
    "connections": {"reports": None, "handles": [HANDLE_SHAPE]}, "dns": DNS_SHAPE}
TRIAL_SHAPE = {
    "trial": None, "settings": dict.fromkeys(SETTING_KEYS), "outcome": None, "reason": None, "dns_outcome": None, "subject_job": None,
    "witness_job": None,
    "readiness": {"outcome": None, "polls": None, "elapsed_seconds": None, "last_condition": None, "condition_counts": dict.fromkeys(CONDITIONS)},
    "loadgen": {"outcome": None, "started_at": None, "finished_at": None},
    "members": {"subject": MEMBER_SHAPE, "witness": MEMBER_SHAPE}}
COREDNS_SHAPE = {"permissions": dict.fromkeys(name for name, _ in dns.PERMISSIONS), "agent_config_present": None, "custom_state": None,
                 "restart_completed": None, "confirmed": None, "pod_count": None, "image_tags": [None], "log_bytes": None}
BOUNDS = {"trials": len(TRIALS), "settings": [SETTINGS[number] for number in TRIALS], "readiness_cap_seconds": READINESS_CAP_SECONDS,
          "poll_interval_seconds": POLL_INTERVAL_SECONDS, "member_end_cap_seconds": MEMBER_END_CAP_SECONDS,
          "final_read_cap_seconds": FINAL_READ_CAP_SECONDS, "trial_worst_case_seconds": TRIAL_WORST_CASE_SECONDS,
          "run_budget_seconds": RUN_BUDGET_SECONDS, "row_limit": ROW_LIMIT}

container_fields = k02.container_fields


# -- pure helpers -------------------------------------------------------------------------------------------------------


def exit_status(trials):
    """1 when any trial is not observed or its DNS queries were not counted. No reconnect is a finding, not a failure (plan 3B.5)."""
    return int(any(trial["outcome"] != "observed" or trial["dns_outcome"] != "counted" for trial in trials))


def number_or_null(value):
    return value is None or type(value) is int


def parse_rows(content, strict_json, found):
    """Append the rows of one record blob to the lists of `found`, in blob order.

    Partition events, consumer errors and processed rows are parsed by the K02 module. `found` also has the lists pauses and connections.
    Raises ValueError for a row the K02 module refuses, or a pause or connections row without the fields the evidence reads.
    """
    for line in content.split(b"\n"):
        if not line:
            continue
        k02.parse_rows(line, strict_json, found)
        row = strict_json(line)  # valid: the K02 parser just read it
        kind = row.get("kind")
        if kind not in ("pause", "connections"):
            continue
        sequence = row.get("row_sequence")
        if type(sequence) is not int:
            raise ValueError("row_sequence")
        if kind == "pause":
            if row.get("event") not in ("started", "ended"):
                raise ValueError("pause")
            found["pauses"].append({"row_sequence": sequence, "event": row["event"]})
            continue
        brokers = row.get("brokers")
        if not isinstance(brokers, list) or not all(
                isinstance(item, dict) and all(number_or_null(item.get(key)) for key in BROKER_NUMBER_KEYS)
                and all(item.get(key) is None or isinstance(item.get(key), str) for key in BROKER_TEXT_KEYS) for item in brokers):
            raise ValueError("connections")
        found["connections"].append({"row_sequence": sequence, "brokers": brokers})


def reconnects(reports):
    """How often one broker handle reconnected, from its reports in row order (plan 3B.5), or None when the counters cannot say.

    A reconnect is an `UP` report whose `disconnects` is higher than in the `UP` report before it. Several between two reports count once,
    so the number is a lower bound. A rise of `disconnects` with no later `UP` report counts nothing.
    """
    for key in ("connects", "disconnects"):
        values = [report.get(key) for report in reports]
        if None in values or any(later < earlier for earlier, later in zip(values, values[1:])):
            return None
    up = [report["disconnects"] for report in reports if report.get("state") == "UP"]
    found = sum(later > earlier for earlier, later in zip(up, up[1:]))
    return None if reports and reports[-1]["connects"] < found + 1 else found


def safe_word(value, pattern):
    """A librdkafka source or state name, or None: nothing else from a statistics string reaches the evidence."""
    return value if isinstance(value, str) and re.fullmatch(pattern, value) else None


def connection_fields(rows):
    """{reports, handles}: one handle per (source, node_id), with its last counters and its reconnects."""
    handles = {}
    for row in sorted(rows, key=lambda item: item["row_sequence"]):
        for broker in row["brokers"]:
            key = (safe_word(broker.get("source"), r"[a-z]{1,32}"), broker.get("node_id"))
            handles.setdefault(key, []).append(broker)
    found = []
    for (source, node_id), reports in sorted(handles.items(), key=lambda item: (item[0][0] or "", item[0][1] if item[0][1] is not None else 0)):
        last = reports[-1]
        found.append({"source": source, "node_id": node_id, "connects": last.get("connects"), "disconnects": last.get("disconnects"),
                      "reconnects": reconnects(reports), "last_state": safe_word(last.get("state"), r"[A-Z_0-9]{1,32}")})
    return {"reports": len(rows), "handles": found}


def registration_fields(registration):
    """The six K04 registration keys of a registration.json object, or None when it was not read or lacks one of them."""
    if not isinstance(registration, dict) or any(key not in registration for key in REGISTRATION_KEYS):
        return None
    return clean({key: registration[key] for key in REGISTRATION_KEYS}, dict.fromkeys(REGISTRATION_KEYS))


def setting_fields(registration):
    """The two settings the trials change, as the member's `effective_settings` shows them: a string of digits, or None."""
    settings = registration.get("effective_settings") if isinstance(registration, dict) else None
    if not isinstance(settings, dict):
        return None
    return {key: safe_word(settings.get(name), r"[0-9]{1,10}") for key, name in EFFECTIVE_SETTINGS.items()}


def record_fields(info):
    """The row-derived keys of a member object from one member's record read (`info` of read_record), or their empty values for None."""
    events, errors, processed, pauses, connections = (info[key] if info is not None else []
                                                      for key in ("events", "errors", "processed", "pauses", "connections"))
    durations = [row["microseconds"] for row in processed]
    codes = sorted({row["error_code"] for row in errors if type(row.get("error_code")) is int})
    return {
        "processed": {"rows": len(processed), "duration_microseconds_min": min(durations) if durations else None,
                      "duration_microseconds_max": max(durations) if durations else None},
        "partition_events": {name: sum(1 for row in events if row["event"] == name) for name in ("assigned", "revoked", "lost")},
        "consumer_errors": {"rows": len(errors), "fatal_rows": sum(1 for row in errors if row.get("is_fatal") is True), "codes": codes[:ROW_LIMIT]},
        "completion_receipt": bool(info is not None and info["completion"]),
        "pauses": {name: sum(1 for row in pauses if row["event"] == name) for name in ("started", "ended")},
        "connections": connection_fields(connections)}


def pod_address(value):
    """The pod's IPv4 or IPv6 address in the form CoreDNS logs it, or None."""
    try:
        address = ipaddress.ip_address(value) if isinstance(value, str) else None
    except ValueError:
        return None
    return None if address is None else f"[{address}]" if address.version == 6 else str(address)


def dns_outcome(causes, start, end, addresses):
    """Why a trial's queries are not counted, or "counted": the log causes first, in the order of plan 3B.4, then the pod addresses.

    `start` and `end` map a CoreDNS pod UID to its log at each read. The end read must begin with the start read's complete lines, byte for
    byte. `addresses` maps subject, witness and loadgen to the pod's address.
    """
    causes = set(causes)
    if any(not end[uid].startswith(dns.complete_lines(content)) for uid, content in start.items() if uid in end):
        causes.add("coredns_log_truncated")
    for cause in dns.LOG_CAUSES:
        if cause in causes:
            return cause
    values = [addresses.get(role) for role in ("subject", "witness", "loadgen")]
    if any(value is None for value in values):
        return "pod_ip_missing"
    subject, witness, loadgen = values
    return "pod_ip_shared" if subject == witness or loadgen in (subject, witness) else "counted"


# -- the smoke ----------------------------------------------------------------------------------------------------------


class Smoke(k02.Smoke):
    """The K02 smoke's trial steps, with CoreDNS query logging and the constants, shapes and evidence of plan k04-dns-smoke section 3B."""

    def coredns(self):
        return dns.CoreDNS(self.p, self.consumer().strict_json, self.monotonic, self.sleep)

    # -- commands ---------------------------------------------------------------------------------------------------

    def prepare(self):
        return self.p.prepare_shared("K04", "C0", "C0", "k04s", purpose="k04_dns_smoke", run_kind="smoke")

    def run(self):
        started = self.monotonic()
        consumer = self.consumer()
        phase = self.p.read("phase.json")
        reason = self.turn_logging_on(consumer)
        if reason is not None:
            trials = [self.not_attempted(number, phase, reason) for number in TRIALS]
            for trial in trials:
                self.save_trial(trial)
            return exit_status(trials)
        trials, exhausted = [], False
        for number in TRIALS:
            if consumer.safety_stop():
                trial = self.not_attempted(number, phase, "safety_stop")
            else:
                exhausted = exhausted or self.monotonic() - started + TRIAL_WORST_CASE_SECONDS > RUN_BUDGET_SECONDS
                trial = self.not_attempted(number, phase, "run_budget_exhausted") if exhausted else self.trial(number, phase)
            self.save_trial(trial)
            trials.append(trial)
        return exit_status(trials)

    def turn_logging_on(self, consumer):
        """Steps 1 to 3 of plan 3B.3: enable query logging, check storage access, confirm logging. The reason no trial may start, or None."""
        reason, record, pods = self.coredns().enable()
        self.save_block("coredns", record)
        self.save_block("coredns_pods", pods)
        if reason is not None:
            return reason
        if not consumer.storage_access():
            return "safety_stop" if consumer.safety_stop() else k02.STORAGE_NOT_READY
        record["confirmed"] = self.coredns().confirm(pods)
        self.save_block("coredns", record)
        return None if record["confirmed"] else "query_logging_not_confirmed"

    def cleanup(self):
        """Turn query logging off. It reads no phase file, so both workflow jobs can run it."""
        return dns.CoreDNS(self.p, json.loads, self.monotonic, self.sleep).disable()

    def collect(self):
        try:
            phase = self.p.read("phase.json")
            try:
                state = self.p.state()
            except (OSError, ValueError, KeyError, TypeError, UnicodeError, self.failure):
                state = {}
            block = state.get(STATE_KEY)
            block = block if isinstance(block, dict) else {}
            saved = {trial["trial"]: trial for trial in block.get("trials", []) if isinstance(trial, dict) and trial.get("trial") in TRIALS}
            trials = [self.not_attempted(number, phase, "run_not_started") if saved.get(number) is None
                      else self.closed(clean(saved[number], TRIAL_SHAPE), number, phase) for number in TRIALS]
            access = state.get("consumer_storage_access") if saved else None
            coredns = block.get("coredns") if isinstance(block.get("coredns"), dict) else {}
            document = {"dialect": "k04_dns_smoke", "schema_version": 1, "run_id": phase["run_id"], "source_commit": phase["source_commit"],
                        "scenario": "K04", "configuration": "C0", "bounds": BOUNDS,
                        "consumer_storage_access": clean(access, STORAGE_SHAPE) if isinstance(access, dict) else None,
                        "coredns": clean(coredns, COREDNS_SHAPE), "trials": trials}
            directory = self.p.artifacts / "k04-dns-smoke"
            directory.mkdir(mode=0o700, exist_ok=True)
            self.write(directory / "k04-dns-smoke.json", json.dumps(document, sort_keys=True, indent=2, allow_nan=False) + "\n")
            return 0
        except (OSError, ValueError, KeyError, TypeError, UnicodeError, self.failure) as error:
            print("k04_dns_smoke collect failed: " + type(error).__name__, flush=True)
            return 1

    def closed(self, trial, number, phase):
        """A saved trial for the evidence file: its number, settings and jobs are this run's, and every enumerated value is one the plan allows."""
        trial["trial"], trial["settings"] = number, dict(SETTINGS[number])
        trial["subject_job"] = self.p.mode_job(phase, SUBJECT_MODE, number)
        trial["witness_job"] = self.p.mode_job(phase, WITNESS_MODE, number)
        if trial["outcome"] not in ("observed", "not_attempted"):
            trial["outcome"], trial["reason"] = "not_attempted", "run_not_started"
        if trial["reason"] not in REASONS:
            trial["reason"] = None if trial["outcome"] == "observed" else "run_not_started"
        if trial["outcome"] == "observed":
            trial["reason"] = None
        if trial["dns_outcome"] not in DNS_OUTCOMES:
            trial["dns_outcome"] = None
        if isinstance(trial["loadgen"], dict) and trial["loadgen"]["outcome"] not in LOADGEN_OUTCOMES:
            trial["loadgen"]["outcome"] = None
        if not isinstance(trial["members"], dict):
            trial["members"] = {"subject": None, "witness": None}
        for member in trial["members"].values():
            if member is None:
                continue
            if member["record_read"] not in RECORD_READS:
                member["record_read"] = None
            if member["job_end"] not in JOB_ENDS:
                member["job_end"] = None
            if isinstance(member["container"], dict) and member["container"]["state"] not in CONTAINER_STATES:
                member["container"]["state"] = None
            if isinstance(member["consumer_errors"], dict):
                member["consumer_errors"]["codes"] = member["consumer_errors"]["codes"][:ROW_LIMIT]
            if trial["dns_outcome"] != "counted":
                member["dns"] = None
        return trial

    # -- records ----------------------------------------------------------------------------------------------------

    def save_block(self, key, value):
        state = self.p.state()
        state.setdefault(STATE_KEY, {})[key] = value
        self.p.save_state(state)

    def save_trial(self, trial):
        saved = self.p.state().get(STATE_KEY, {}).get("trials", [])
        self.save_block("trials", [item for item in saved if item["trial"] != trial["trial"]] + [trial])

    @staticmethod
    def new_trial(number, subject_job, witness_job):
        """A trial with every key of the evidence file: null where no step ran, and the two keys of members, each null."""
        trial = dict.fromkeys(TRIAL_SHAPE)
        trial.update(trial=number, settings=dict(SETTINGS[number]), outcome="not_attempted", subject_job=subject_job,
                     witness_job=witness_job, members={"subject": None, "witness": None})
        return trial

    @staticmethod
    def blank_member(**fields):
        """A member object with every key of the evidence file, null where nothing was recorded."""
        member = dict.fromkeys(MEMBER_SHAPE)
        member.update(fields)
        return member

    # -- steps 1, 3 and 4 -------------------------------------------------------------------------------------------

    def start_members(self, context):
        """Step 1: read the CoreDNS logs, then render and apply the subject Job with the trial's settings and the witness Job with none."""
        context.coredns_pods = self.p.state()[STATE_KEY]["coredns_pods"]
        reader = self.coredns()
        context.start_causes, context.start_logs = reader.capped(dns.START_READ_CAP_SECONDS, reader.read, context.coredns_pods)
        self.note_log_bytes(context.start_logs)
        for mode, job in ((SUBJECT_MODE, context.subject_job), (WITNESS_MODE, context.witness_job)):
            rendered = (self.p.render(mode, context.number, consumer_reconnect=SETTINGS[context.number]) if mode == SUBJECT_MODE
                        else self.p.render(mode, context.number))
            if rendered is None:
                return "render_failed"
            context.pending.append(job)
            if mode == WITNESS_MODE:
                context.witness_apply_started = self.monotonic()
            if self.apply(job):
                return "apply_failed"
        return None

    def read_pods(self, context):
        """Step 3: as the K02 step, and each pod's address. The address stays in memory; it is never saved."""
        reason = super().read_pods(context)
        context.addresses = {"subject": None, "witness": None, "loadgen": None}
        if reason is None:  # from the pod list the K02 step has just read, so step 3 costs no further command
            context.addresses.update(subject=self.listed_ip(context.subject_job), witness=self.listed_ip(context.witness_job))
        return reason

    def listed_ip(self, job):
        """`status.podIP` of the one pod in the Job's last `kubectl get pods` answer (`running_pod` writes it), or None."""
        try:
            items = self.consumer().strict_json((self.p.private / f"{job}-pods.json").read_bytes())["items"]
            return pod_address(items[0]["status"]["podIP"]) if len(items) == 1 else None
        except Exception:  # an unreadable answer is a missing address
            return None

    def loadgen_ip(self, job):
        """The load generator pod's address, from its own `kubectl get pods`, or None."""
        if self.p.run(["kubectl", "get", "pods", "-n", "parchwell", "-l", f"job-name={job}", "-o", "json", "--request-timeout=30s"], 30,
                      output=self.p.private / f"{job}-pods.json", maximum=4 * k02.MIB):
            return None
        return self.listed_ip(job)

    def note_log_bytes(self, logs):
        """`coredns.log_bytes`: the largest total size of the CoreDNS logs that one read returned."""
        if not logs:
            return  # nothing was read, so nothing was measured
        state = self.p.state()
        record = state.setdefault(STATE_KEY, {}).setdefault("coredns", {})
        record["log_bytes"] = max(record.get("log_bytes") or 0, sum(len(content) for content in logs.values()))
        self.p.save_state(state)

    # -- step 6 ---------------------------------------------------------------------------------------------------------

    def read_record(self, prefix, tag):
        """One read of the record prefix, as the K02 method reads it, with this module's rows. Returns (failure, members); it never raises."""
        strict_json = self.consumer().strict_json
        account = self.p.blob_host().split(".")[0]
        listing = self.p.private / f"{tag}-list.json"
        args = ["az", "storage", "blob", "list", "--account-name", account, "--container-name", c06.RECORD_CONTAINER, "--prefix", prefix,
                "--auth-mode", "login", "--num-results", str(c06.LIST_LIMIT), "--only-show-errors", "-o", "json"]
        if self.p.run(args, 60, output=listing, maximum=4 * k02.MIB):
            return "list_failed", {}
        try:
            names = [entry["name"] for entry in strict_json(listing.read_bytes())]
            if not all(isinstance(name, str) and name.startswith(prefix) for name in names):
                return "list_failed", {}
        except Exception:  # a malformed listing is a failed poll, not a crash
            return "list_failed", {}
        listed = {}
        for name in names:
            listed.setdefault(name[len(prefix):].split("/", 1)[0], []).append(name)
        failure, members = None, {}
        for directory in sorted(listed):
            if f"{prefix}{directory}/registration.json" not in listed[directory]:
                continue
            member = {"completion": f"{prefix}{directory}/completion.json" in listed[directory], "failure": None,
                      "events": [], "errors": [], "resource": [], "processed": [], "pauses": [], "connections": []}
            for name in sorted(blob for blob in listed[directory] if re.fullmatch(re.escape(prefix) + c06.RECORD_BLOB, blob)):
                content = self.read_range(name, f"{tag}-record.jsonl", account)
                if content is None:
                    member["failure"] = "download_failed"
                    break
                try:
                    parse_rows(content, strict_json, member)
                except ValueError:
                    member["failure"] = "row_invalid"
                    break
            failure = failure or member["failure"]
            members[directory] = member
        return failure, members

    def final_read(self, context):
        """Step 6: read both members' records and pod status, and the CoreDNS logs, within 300 s of its start; then count the queries."""
        trial = context.trial
        previous = self.p.command_deadline
        self.p.command_deadline = self.monotonic() + FINAL_READ_CAP_SECONDS
        try:
            failure, found = self.read_record(context.prefix, f"{context.subject_job}-final")
            registrations = {}
            for role, directory in (("subject", context.subject_dir), ("witness", context.witness_dir)):
                registrations[role] = (self.read_object(f"{context.prefix}{directory}/registration.json", f"{directory}-registration")
                                       if directory in found else None)
            # Read here, within the final read's 300 s, so the trial's worst case holds; the load generator pod is still listed.
            context.addresses["loadgen"] = self.loadgen_ip(self.p.mode_job(context.phase, LOADGEN_MODE, context.number))
            end_causes, end_logs = self.coredns().read(context.coredns_pods)
        finally:
            self.p.command_deadline = previous
        self.note_log_bytes(end_logs)
        trial["dns_outcome"] = dns_outcome(context.start_causes | end_causes, context.start_logs, end_logs, context.addresses)
        host = self.p.read("ephemeral-output.json")["eventhubs"]["value"]["bootstrap_servers"].rsplit(":", 1)[0]
        for role, directory, job in (("subject", context.subject_dir, context.subject_job), ("witness", context.witness_dir, context.witness_job)):
            member, info = trial["members"][role], found.get(directory)
            member.update(record_fields(info), registration=registration_fields(registrations[role]),
                          settings=setting_fields(registrations[role]),
                          record_read=(failure if failure == "list_failed" else "list_failed" if info is None else info["failure"]),
                          job_end=context.job_ends.get(role))
            if trial["dns_outcome"] == "counted":
                lines = [line for _, uid in context.coredns_pods
                         for line in end_logs[uid][len(dns.complete_lines(context.start_logs[uid])):].split(b"\n") if line]
                member["dns"] = dns.count_queries(lines, context.addresses[role], host)
            pod = self.member_pod(job, member["pod_uid"])
            status = (pod or {}).get("status")
            member.update(container=container_fields(pod, CONTAINER),
                          pod_phase=status.get("phase") if isinstance(status, dict) and isinstance(status.get("phase"), str) else None,
                          pod_reason=status.get("reason") if isinstance(status, dict) and isinstance(status.get("reason"), str) else None)
