"""The K03 heap-limit trial: run the producer subject in a memory-limited container, without Azure, and record how it ends.

The question is whether a lowered .NET heap limit keeps a producer whose delivery is stalled from being killed for memory.
Each run is one Docker container with no network and a 512 MiB limit. The producer cannot reach a broker, so its queue fills
and stays full. Nothing here is a published result. The design is plan k03-heap-limit-trial (issue 1024, revision 2);
docs/operations/k03-heap-trial.md describes the commands and the evidence.

    k03_heap_trial.py run --group <group> --image <reference> --output <directory>
    k03_heap_trial.py summarise <directory>
"""
import argparse
import importlib.util
import json
import os
import platform
import re
import subprocess
import sys
from datetime import timedelta
from pathlib import Path


def load_smoke():
    """The K03 producer smoke module, loaded by path as the phase modules load each other, for its journal readers."""
    module = sys.modules.get("parchwell_k03_producer_smoke")
    if module is None:
        spec = importlib.util.spec_from_file_location("parchwell_k03_producer_smoke", Path(__file__).with_name("k03_producer_smoke.py"))
        module = importlib.util.module_from_spec(spec)
        sys.modules["parchwell_k03_producer_smoke"] = module
        spec.loader.exec_module(module)
    return module


smoke = load_smoke()

DIALECT = "k03_heap_trial"
MIB = 1048576
POD_LIMIT_MIB = 512
POD_LIMIT_BYTES = POD_LIMIT_MIB * MIB
REPEATS = 3
CPUS = 2
WAIT_SECONDS = 240
COMMAND_SECONDS = 60
# The .NET runtime's default heap limit in a container, as a percent of the container limit (plan source S3).
DEFAULT_HEAP_PERCENT = 75
# gc_total_available_memory_bytes may differ from the expected heap limit by at most this (plan 4.5).
HEAP_TOLERANCE_BYTES = MIB
# The producer's baseline queue limit; the control case keeps it (BaselineSettingsCatalog).
BASELINE_QUEUE_KBYTES = 1048576
HEAP_VARIABLE = "DOTNET_GCHeapHardLimitPercent"
# The K03 producer's load, which the worker accepts as fixed values only (docs/operations/k03-producer-subject.md).
LOAD = {"payload_bytes": 65536, "rate_per_second": 200, "window_seconds": 120}
# The cluster's from_start trial at this limit accepted 7568 messages (run 51425270495, trial 2); 10 percent either side.
CONTROL_ACCEPTED = (6812, 8324)
SYNTHETIC_UUID = "00000000-0000-0000-0000-000000000001"


def case(name, queue_mib=None, percent=None, scenario="K03-heap-limit"):
    return {"case": name, "scenario": scenario, "heap_limit_percent": percent,
            "queue_limit_kbytes": BASELINE_QUEUE_KBYTES if queue_mib is None else queue_mib * 1024}


def queue_group(queue_mib, low, high):
    return (case(f"q{queue_mib}-default", queue_mib), case(f"q{queue_mib}-h{low}", queue_mib, low),
            case(f"q{queue_mib}-h{high}", queue_mib, high))


# The case table of plan 4.3. The two percents of a queue limit are the smallest whole percents whose heap limits are
# at least 24 MiB and at least 36 MiB above it.
GROUPS = {
    "control": (case("control", scenario="K03-producer"), case("q224-h40", 224, 40)),
    "q208": queue_group(208, 46, 48),
    "q216": queue_group(216, 47, 50),
    "q220": queue_group(220, 48, 50),
    "q224": queue_group(224, 49, 51),
    "q228": queue_group(228, 50, 52),
    "q232": queue_group(232, 50, 53),
    "q240": queue_group(240, 52, 54),
}

END_STATES = ("killed", "managed_oom", "completed", "other")
QUEUE_FULL = smoke.QUEUE_FULL
MEMORY_KEYS = ("memory_current", "memory_peak", "memory_stat_anon", "memory_stat_file", "gc_heap_size_bytes",
               "gc_committed_bytes", "gc_total_memory_bytes", "gc_gen0_collections", "gc_gen1_collections",
               "gc_gen2_collections", "msg_cnt", "msg_size", "statistics_age_ms")
REGISTRATION_KEYS = ("cgroup_v2", "memory_max", "cpu_max", "server_gc", "gc_total_available_memory_bytes", "gc_environment",
                     "managed_version", "native_version")


def run_command(arguments, timeout):
    """(exit code, standard output) of one command. A command that cannot start has the exit code None."""
    try:
        done = subprocess.run(arguments, capture_output=True, text=True, timeout=timeout)
    except OSError:
        return None, ""
    if done.returncode != 0:
        print(done.stderr[-2000:], file=sys.stderr)
    return done.returncode, done.stdout


def call(runner, arguments, timeout=COMMAND_SECONDS):
    try:
        return runner(arguments, timeout)
    except subprocess.TimeoutExpired:
        return None, ""


def strict_json(data):
    def pairs(items):
        found = dict(items)
        if len(found) != len(items):
            raise ValueError("duplicate key")
        return found

    def constant(_):
        raise ValueError("not finite")

    return json.loads(data, object_pairs_hook=pairs, parse_constant=constant)


# -- one run ------------------------------------------------------------------------------------------------------------


def run_name(one, repeat):
    return f"k03h-{one['case']}-r{repeat}"


def environment(one, repeat, commit):
    """The variables of one run's container (plan 4.3). The identity values are synthetic and reach no service."""
    name = run_name(one, repeat)
    settings = {
        "Role": "producer", "ScenarioId": one["scenario"], "RunId": "k03h-trial", "Phase": "C0", "ConfigurationId": "C0",
        "RepeatNumber": str(repeat), "JobName": name, "PodName": name, "PodUid": "00000000-0000-4000-8000-000000000001",
        "SourceCommit": commit, "NamespaceName": "synthetic-ns", "Topic": "k03-producer",
        "BlobEndpoint": "https://storage.example.invalid", "BlobContainer": "ledger", "StallMode": "from_start",
        "MemoryLimitMib": str(POD_LIMIT_MIB), "PayloadBytes": "65536", "RatePerSecond": "200", "WindowSeconds": "120",
        "WarmupCapSeconds": "45", "WindowDelaySeconds": "150", "MemoryIntervalMs": "1000", "PartitionCount": "32",
        "MaxJournalBytes": "67108864", "MaxRecordBytes": "262144", "ProcessLifetimeSeconds": "600",
    }
    if one["scenario"] == "K03-heap-limit":
        settings["QueueLimitKbytes"] = str(one["queue_limit_kbytes"])
        settings["PayloadMode"] = "new_per_message"
    variables = {"ProducerSubject__" + key: value for key, value in settings.items()}
    if one["heap_limit_percent"] is not None:
        # The runtime reads this variable as hexadecimal (plan source S3).
        variables[HEAP_VARIABLE] = f"0x{one['heap_limit_percent']:02X}"
    variables.update({"AZURE_TENANT_ID": SYNTHETIC_UUID, "AZURE_CLIENT_ID": SYNTHETIC_UUID,
                      "AZURE_FEDERATED_TOKEN_FILE": "/tmp/no-token"})
    return variables


def start_arguments(one, repeat, commit, image, directory):
    arguments = ["docker", "run", "--detach", "--name", run_name(one, repeat), "--network", "none",
                 "--memory", f"{POD_LIMIT_MIB}m", "--memory-swap", f"{POD_LIMIT_MIB}m", "--cpus", str(CPUS),
                 "--user", "1654:1654", "--read-only", "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
                 "--tmpfs", "/tmp", "--volume", f"{directory}:/work"]
    for key, value in environment(one, repeat, commit).items():
        arguments += ["--env", f"{key}={value}"]
    return arguments + ["--entrypoint", "/app/Parchwell.LoadGen", image, "--k03-producer"]


def run_container(runner, one, repeat, commit, image, directory):
    """(timed out, exit code, OOMKilled) of one container, which is removed whatever happens."""
    name = run_name(one, repeat)
    timed_out, exit_code, oom_killed = False, None, None
    try:
        started, _ = call(runner, start_arguments(one, repeat, commit, image, directory))
        if started == 0:
            try:
                runner(["docker", "wait", name], WAIT_SECONDS)
            except subprocess.TimeoutExpired:
                timed_out = True
                call(runner, ["docker", "kill", name])
        status, output = call(runner, ["docker", "inspect", "--format", "{{json .State}}", name])
        if status == 0:
            try:
                state = strict_json(output)
                exit_code, oom_killed = state.get("ExitCode"), state.get("OOMKilled")
            except (ValueError, AttributeError):
                pass
    finally:
        call(runner, ["docker", "rm", "--force", name])
    return timed_out, exit_code, oom_killed


def read_journal(directory):
    """(records, torn, broken) of the run's journal, or None when there is no readable file."""
    try:
        content = (Path(directory) / "producer-subject" / "journal.jsonl").read_bytes()
    except OSError:
        return None
    return smoke.parse_journal(content, strict_json)


def evidence(one, repeat, journal, timed_out, exit_code, oom_killed):
    """The evidence of one run: what the journal holds, how the container ended, and whether the run is valid (plan 4.4, 4.5)."""
    records, torn, broken = journal if journal is not None else ([], False, False)
    registration = records[0] if records and records[0]["kind"] == "registration" else None
    start = next((smoke.parse_time(record.get("written_utc")) for record in records if record["kind"] == "window_start"), None)

    def since_start(record):
        at = smoke.parse_time(record.get("written_utc"))
        return None if start is None or at is None else (at - start) // timedelta(milliseconds=1)

    accepted, rejections, errors, first_full, delivered, out_of_memory, rows = 0, {}, {}, None, False, False, []
    for record in records:
        kind, index = record["kind"], smoke.integer(record.get("index"))
        if kind == "accepted" and index is not None and index >= 0:
            accepted += 1
        elif kind == "synchronous_rejection":
            code = smoke.name_of(record.get("error_code"))
            rejections[code] = rejections.get(code, 0) + 1
            if code == QUEUE_FULL and first_full is None:
                first_full = record
        elif kind == "terminal" and record.get("error_code") == smoke.NO_ERROR:
            delivered = True
        elif kind == "client_error":
            code = smoke.name_of(record.get("error_code"))
            errors[code] = errors.get(code, 0) + 1
        elif kind == "managed_out_of_memory":
            out_of_memory = True
        elif kind == "memory":
            rows.append({key: smoke.integer(record.get(key)) for key in MEMORY_KEYS})

    if oom_killed is True and exit_code == 137:
        end_state = "killed"
    elif exit_code == 70:
        end_state = "managed_oom"
    elif exit_code == 0 and records and records[-1]["kind"] == "producer_end" and not torn:
        end_state = "completed"
    else:
        end_state = "other"

    held = registration or {}
    percent = one["heap_limit_percent"]
    expected_heap = POD_LIMIT_BYTES * (DEFAULT_HEAP_PERCENT if percent is None else percent) // 100
    expected_variables = {} if percent is None else {HEAP_VARIABLE: f"0x{percent:02X}"}
    settings = held.get("effective_settings")
    shown_queue = settings.get("queue.buffering.max.kbytes") if isinstance(settings, dict) else None
    heap = smoke.integer(held.get("gc_total_available_memory_bytes"))
    failed = (
        ("timed_out", timed_out),
        ("end_state_other", end_state == "other"),
        # A kill can cut the last line in half; after any other ending a torn line means the journal is not to be trusted.
        ("journal_unreadable", journal is None or broken or registration is None or smoke.has_gap(records)
         or (torn and end_state != "killed")),
        ("cgroup_mismatch", held.get("cgroup_v2") is not True or held.get("memory_max") != POD_LIMIT_BYTES),
        ("queue_limit_mismatch", shown_queue != str(one["queue_limit_kbytes"])),
        ("heap_limit_mismatch", held.get("gc_environment") != expected_variables or heap is None
         or abs(heap - expected_heap) > HEAP_TOLERANCE_BYTES),
        ("delivered", delivered),
    )
    reasons = [name for name, found in failed if found]
    queue_full = first_full is not None
    return {
        "case": one["case"], "repeat": repeat, "queue_limit_kbytes": one["queue_limit_kbytes"], "heap_limit_percent": percent,
        "valid": not reasons, "reasons": reasons, "end_state": end_state, "queue_full": queue_full,
        "survived": end_state == "completed" and queue_full, "exit_code": exit_code, "oom_killed": oom_killed,
        "accepted": accepted, "rejections": rejections,
        "first_queue_full_ms": None if first_full is None else since_start(first_full),
        "last_record_ms": max((at for at in map(since_start, records) if at is not None), default=None),
        "managed_out_of_memory_record": out_of_memory, "client_errors": errors,
        "registration": {key: held.get(key) for key in REGISTRATION_KEYS},
        "memory": {"rows": len(rows), "last": rows[-1] if rows else dict.fromkeys(MEMORY_KEYS),
                   "maximum": {key: smoke.largest(row[key] for row in rows) for key in MEMORY_KEYS}},
    }


# -- a group ------------------------------------------------------------------------------------------------------------


def read_text(path):
    try:
        return Path(path).read_text().strip()
    except OSError:
        return ""


def host_facts(runner):
    """What the machine is. The garbage collector's budgets depend on it, so results are read with these."""
    def docker(*arguments):
        status, output = call(runner, ["docker", *arguments])
        return output.strip() if status == 0 and output.strip() else None

    def first(path, pattern):
        found = re.search(pattern, read_text(path), re.MULTILINE)
        return found.group(1).strip() if found else None

    kib = first("/proc/meminfo", r"^MemTotal:\s+(\d+) kB$")
    return {"kernel": platform.release(), "docker_version": docker("version", "--format", "{{.Server.Version}}"),
            "cgroup_version": docker("info", "--format", "{{.CgroupVersion}}"),
            "cpu_model": first("/proc/cpuinfo", r"^model name\s*:(.*)$"),
            "l3_cache": read_text("/sys/devices/system/cpu/cpu0/cache/index3/size") or None,
            "logical_cpus": os.cpu_count(), "memory_mib": int(kib) // 1024 if kib else None}


def constants():
    return {"pod_limit_mib": POD_LIMIT_MIB, "repeats": REPEATS, "cpus": CPUS, "wait_seconds": WAIT_SECONDS, "load": LOAD,
            "groups": {group: list(cases) for group, cases in GROUPS.items()}}


def run_group(group, image, output, runner):
    """Runs the group's cases, alternating: every case once, then every case again. Returns 0 only when every run is valid."""
    status, found = call(runner, ["git", "rev-parse", "HEAD"])
    commit = found.strip()
    if status != 0 or not re.fullmatch(r"[a-f0-9]{40}", commit):
        print("k03_heap_trial: the checked-out commit cannot be read", file=sys.stderr)
        return 1
    output = Path(output).resolve()
    output.mkdir(parents=True, exist_ok=True)
    host = host_facts(runner)
    runs = []
    for repeat in range(1, REPEATS + 1):
        for one in GROUPS[group]:
            directory = output / run_name(one, repeat)
            directory.mkdir()
            # The container's user 1654 creates /work/producer-subject, and the runner's user is another one.
            directory.chmod(0o777)
            ended = run_container(runner, one, repeat, commit, image, directory)
            result = evidence(one, repeat, read_journal(directory), *ended)
            runs.append(result)
            print(f"{run_name(one, repeat)}: {result['end_state']} valid={result['valid']} {','.join(result['reasons'])}", flush=True)
    document = {"dialect": DIALECT, "schema_version": 1, "source_commit": commit, "group": group, "image": image,
                "constants": constants(), "host": host, "runs": runs}
    (output / f"k03-heap-trial-{group}.json").write_text(json.dumps(document, sort_keys=True, allow_nan=False, indent=1) + "\n")
    return 0 if all(run["valid"] for run in runs) else 1


# -- the table ----------------------------------------------------------------------------------------------------------


def read_groups(directory):
    """{group: document} for every group, all of one commit. Raises ValueError with the reason otherwise."""
    documents = {}
    for path in sorted(Path(directory).rglob("k03-heap-trial-*.json")):
        try:
            document = strict_json(path.read_bytes())
            if document["dialect"] != DIALECT or document["schema_version"] != 1 or not isinstance(document["runs"], list):
                raise ValueError("not an evidence file")
            group, commit = document["group"], document["source_commit"]
            if group not in GROUPS or not isinstance(commit, str):
                raise ValueError("unknown group or commit")
        except (OSError, ValueError, KeyError, TypeError) as error:
            raise ValueError(f"unreadable: {path.name}") from error
        if group in documents:
            raise ValueError(f"repeated group: {group}")
        documents[group] = document
    missing = [group for group in GROUPS if group not in documents]
    if missing:
        raise ValueError("missing group: " + ", ".join(missing))
    if len({document["source_commit"] for document in documents.values()}) != 1:
        raise ValueError("the groups name different commits")
    return documents


def span(values):
    found = [value for value in values if value is not None]
    return "-" if not found else str(min(found)) if min(found) == max(found) else f"{min(found)} to {max(found)}"


def table(documents):
    columns = ("case", "valid", "survived", "killed", "managed_oom", "completed", "least accepted", "greatest accepted",
               "greatest memory_peak MiB", "last gen0", "last gen1", "last gen2", "managed_oom with record")
    lines = ["| " + " | ".join(columns) + " |", "|" + "---|" * len(columns)]
    invalid, control = [], []
    for group, cases in GROUPS.items():
        runs = documents[group]["runs"]
        for one in cases:
            mine = [run for run in runs if run["case"] == one["case"]]
            valid = [run for run in mine if run["valid"]]
            if one["case"] == "control":
                control = valid
            ends = {state: sum(run["end_state"] == state for run in valid) for state in END_STATES}
            accepted = [run["accepted"] for run in valid]
            peak = smoke.largest(run["memory"]["maximum"]["memory_peak"] for run in valid)
            managed = [run for run in valid if run["end_state"] == "managed_oom"]
            cells = (one["case"], len(valid), sum(run["survived"] for run in valid), ends["killed"], ends["managed_oom"],
                     ends["completed"], min(accepted, default="-"), max(accepted, default="-"),
                     "-" if peak is None else f"{peak / MIB:.1f}",
                     *(span(run["memory"]["last"][f"gc_gen{generation}_collections"] for run in valid) for generation in range(3)),
                     f"{sum(run['managed_out_of_memory_record'] for run in managed)} of {len(managed)}" if managed else "-")
            lines.append("| " + " | ".join(map(str, cells)) + " |")
            invalid += [run for run in mine if not run["valid"]]

    def yes(value):
        return "yes" if value else "no"

    lines.append("")
    lines += [f"Invalid: {run['case']} r{run['repeat']}: {', '.join(run['reasons'])}; end_state {run['end_state']}; "
              f"exit code {run['exit_code']}; queue full {yes(run['queue_full'])}; "
              f"managed_out_of_memory record {yes(run['managed_out_of_memory_record'])}" for run in invalid]
    low, high = CONTROL_ACCEPTED
    agrees = len(control) == REPEATS and all(run["end_state"] == "killed" and low <= run["accepted"] <= high for run in control)
    lines.append(f"Control agrees with the cluster ({REPEATS} runs killed, {low} to {high} accepted messages): {yes(agrees)}." +
                 ("" if agrees else " This trial's numbers may not carry over to the cluster."))
    return "\n".join(lines) + "\n"


def summarise(directory):
    try:
        text = table(read_groups(directory))
    except (ValueError, KeyError, TypeError) as error:
        print(f"k03_heap_trial: {error}", file=sys.stderr)
        return 1
    print(text, end="")
    return 0


def main(arguments=None, runner=run_command):
    parser = argparse.ArgumentParser(description="The K03 heap-limit trial (no Azure).")
    commands = parser.add_subparsers(dest="command", required=True)
    one = commands.add_parser("run")
    one.add_argument("--group", required=True, choices=list(GROUPS))
    one.add_argument("--image", required=True)
    one.add_argument("--output", required=True)
    commands.add_parser("summarise").add_argument("directory")
    found = parser.parse_args(arguments)
    if found.command == "run":
        return run_group(found.group, found.image, found.output, runner)
    return summarise(found.directory)


if __name__ == "__main__":
    sys.exit(main())
