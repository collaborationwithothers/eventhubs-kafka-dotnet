"""Tests of the K03 heap-limit trial script with a scripted command runner: no Docker and no container."""
from contextlib import redirect_stderr, redirect_stdout
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

PATH = Path(__file__).resolve().parents[1] / "k03_heap_trial.py"
spec = importlib.util.spec_from_file_location("parchwell_k03_heap_trial", PATH)
trial = importlib.util.module_from_spec(spec)
spec.loader.exec_module(trial)

COMMIT = "a" * 40
ID = "00000000-0000-0000-0000-000000000001"


def case(group, name):
    return next(one for one in trial.GROUPS[group] if one["case"] == name)


def registration(one, **changes):
    percent = one["heap_limit_percent"]
    record = {
        "kind": "registration", "writer": "main", "cgroup_v2": True, "memory_max": 536870912, "cpu_max": "200000 100000",
        "server_gc": False, "gc_total_available_memory_bytes": 536870912 * (percent or 75) // 100,
        "gc_environment": {} if percent is None else {"DOTNET_GCHeapHardLimitPercent": f"0x{percent:02X}"},
        "managed_version": "2.16.0.0", "native_version": "2.16.0",
        "effective_settings": {"queue.buffering.max.kbytes": str(one["queue_limit_kbytes"])},
    }
    return {**record, **changes}


def journal(one, *kinds, head=None):
    """The bytes of a journal: the registration record, then one record for each (kind, extra keys), numbered per writer."""
    records = [head or registration(one), {"kind": "window_start", "writer": "main"}]
    records += [{"kind": kind, "writer": "main", **extra} for kind, extra in kinds]
    sequence = {}
    lines = []
    for position, record in enumerate(records):
        sequence[record["writer"]] = sequence.get(record["writer"], 0) + 1
        lines.append(json.dumps({"schema_version": 1, "sequence": sequence[record["writer"]],
                                 "written_utc": f"2026-12-01T00:00:{position:02d}.0000000Z", **record}))
    return ("\n".join(lines) + "\n").encode()


FULL = ("synchronous_rejection", {"index": 1, "error_code": "Local_QueueFull"})
END = ("producer_end", {})


class Runner:
    """Answers the script's commands, writes each container's journal and records every call."""

    def __init__(self, journals=None, state=None, start=0, wait_times_out=(), inspect_fails=()):
        self.calls, self.modes = [], {}
        self.journals, self.state = journals or {}, state or {"ExitCode": 137, "OOMKilled": True}
        self.start, self.wait_times_out, self.inspect_fails = start, wait_times_out, inspect_fails

    def __call__(self, arguments, timeout):
        self.calls.append((list(arguments), timeout))
        if arguments[0] == "git":
            return 0, COMMIT + "\n"
        verb, name = arguments[1], arguments[-1]
        if verb == "run":
            name = arguments[arguments.index("--name") + 1]
            directory = Path(arguments[arguments.index("--volume") + 1].split(":")[0])
            self.modes[name] = directory.stat().st_mode & 0o777
            content = self.journals.get(name)
            if content is not None:
                (directory / "producer-subject").mkdir()
                (directory / "producer-subject" / "journal.jsonl").write_bytes(content)
            return (1 if name in self.start_fails() else 0), ""
        if verb == "wait" and name in self.wait_times_out:
            raise subprocess.TimeoutExpired(arguments, timeout)
        if verb == "inspect":
            return (1, "") if name in self.inspect_fails else (0, json.dumps(self.state))
        return 0, "answer"

    def start_fails(self):
        return self.start if isinstance(self.start, tuple) else ()

    def verbs(self, name):
        return [arguments[1] for arguments, _ in self.calls
                if arguments[0] == "docker" and (name == arguments[-1] or name in arguments)]

    def started(self):
        return [arguments[arguments.index("--name") + 1] for arguments, _ in self.calls if arguments[1:2] == ["run"]]


class RunTests(unittest.TestCase):
    def setUp(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.output = Path(holder.name) / "out"

    def run_group(self, group, runner):
        code = trial.main(["run", "--group", group, "--image", "img:1", "--output", str(self.output)], runner)
        return code, json.loads((self.output / f"k03-heap-trial-{group}.json").read_text())

    def expected_arguments(self, name, variables):
        directory = self.output.resolve() / name
        settings = {
            "Role": "producer", "ScenarioId": "K03-heap-limit", "RunId": "k03h-trial", "Phase": "C0", "ConfigurationId": "C0",
            "RepeatNumber": "1", "JobName": name, "PodName": name, "PodUid": "00000000-0000-4000-8000-000000000001",
            "SourceCommit": COMMIT, "NamespaceName": "synthetic-ns", "Topic": "k03-producer",
            "BlobEndpoint": "https://storage.example.invalid", "BlobContainer": "ledger", "StallMode": "from_start",
            "MemoryLimitMib": "512", "PayloadBytes": "65536", "RatePerSecond": "200", "WindowSeconds": "120",
            "WarmupCapSeconds": "45", "WindowDelaySeconds": "150", "MemoryIntervalMs": "1000", "PartitionCount": "32",
            "MaxJournalBytes": "67108864", "MaxRecordBytes": "262144", "ProcessLifetimeSeconds": "600",
            "QueueLimitKbytes": "229376", "PayloadMode": "new_per_message"}
        environment = [f"ProducerSubject__{key}={value}" for key, value in settings.items()] + variables + [
            f"AZURE_TENANT_ID={ID}", f"AZURE_CLIENT_ID={ID}", "AZURE_FEDERATED_TOKEN_FILE=/tmp/no-token"]
        return (["docker", "run", "--detach", "--name", name, "--network", "none", "--memory", "512m", "--memory-swap", "512m",
                 "--cpus", "2", "--user", "1654:1654", "--read-only", "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
                 "--tmpfs", "/tmp", "--volume", f"{directory}:/work"]
                + [part for value in environment for part in ("--env", value)]
                + ["--entrypoint", "/app/Parchwell.LoadGen", "img:1", "--k03-producer"])

    # T1: the container gets exactly the options and environment of plan 4.3, so no Azure value or network can slip in.
    def test_start_arguments_are_exact(self):
        runner = Runner()
        self.run_group("q224", runner)
        starts = {arguments[4]: arguments for arguments, _ in runner.calls if arguments[1:2] == ["run"]}
        self.assertEqual(self.expected_arguments("k03h-q224-default-r1", []), starts["k03h-q224-default-r1"])
        self.assertEqual(self.expected_arguments("k03h-q224-h49-r1", ["DOTNET_GCHeapHardLimitPercent=0x31"]),
                         starts["k03h-q224-h49-r1"])

    # T1: the control case is the unchanged K03-producer scenario with no new setting and no heap variable.
    def test_control_case_has_no_new_setting(self):
        variables = trial.environment(case("control", "control"), 1, COMMIT)
        self.assertEqual("K03-producer", variables["ProducerSubject__ScenarioId"])
        for absent in ("ProducerSubject__QueueLimitKbytes", "ProducerSubject__PayloadMode", "DOTNET_GCHeapHardLimitPercent"):
            self.assertNotIn(absent, variables)

    # T1: the alternating order spreads any drift of the machine over every case.
    def test_runs_alternate_and_directories_are_writable(self):
        previous = os.umask(0o077)
        self.addCleanup(os.umask, previous)
        runner = Runner()
        self.run_group("q208", runner)
        self.assertEqual([f"k03h-q208-{name}-r{repeat}" for repeat in (1, 2, 3) for name in ("default", "h46", "h48")],
                         runner.started())
        self.assertEqual({0o777}, set(runner.modes.values()))

    # The two percents of each queue limit are the policy of plan 4.3: the smallest that leave 24 and 36 MiB.
    def test_percents_leave_the_two_margins(self):
        for group, cases in trial.GROUPS.items():
            if group == "control":
                continue
            queue = cases[0]["queue_limit_kbytes"] * 1024
            for one, margin in zip(cases[1:], (24, 36)):
                smallest = next(percent for percent in range(1, 100) if 536870912 * percent // 100 - queue >= margin * 1048576)
                self.assertEqual(smallest, one["heap_limit_percent"], one["case"])
        self.assertEqual(23, sum(len(cases) for cases in trial.GROUPS.values()))

    # T2: whatever fails, the container is removed, the run is recorded and the next one starts.
    def test_failures_still_remove_and_continue(self):
        first, second, third = (f"k03h-q208-{name}-r1" for name in ("default", "h46", "h48"))
        runner = Runner(start=(first,), wait_times_out=(second,), inspect_fails=(third,))
        code, document = self.run_group("q208", runner)
        self.assertEqual(1, code)
        self.assertEqual(9, len(document["runs"]))
        self.assertEqual(9, len(runner.started()))
        self.assertEqual(["run", "inspect", "rm"], runner.verbs(first))
        self.assertEqual(["run", "wait", "kill", "inspect", "rm"], runner.verbs(second))
        self.assertEqual(["run", "wait", "inspect", "rm"], runner.verbs(third))
        self.assertIn("timed_out", document["runs"][1]["reasons"])
        self.assertIsNone(document["runs"][2]["exit_code"])
        self.assertEqual([240], [timeout for arguments, timeout in runner.calls if arguments[1:] == ["wait", second]])

    # A file is written and the exit code is 0 only when every run is valid.
    def test_valid_group_exits_zero(self):
        journals = {f"k03h-q208-{name}-r{repeat}": journal(case("q208", f"q208-{name}"), FULL)
                    for name in ("default", "h46", "h48") for repeat in (1, 2, 3)}
        code, document = self.run_group("q208", Runner(journals))
        self.assertEqual(0, code)
        self.assertEqual(COMMIT, document["source_commit"])
        self.assertEqual({"dialect", "schema_version", "source_commit", "group", "image", "constants", "host", "runs"}, set(document))
        self.assertEqual({"kernel", "docker_version", "cgroup_version", "cpu_model", "l3_cache", "logical_cpus", "memory_mib"},
                         set(document["host"]))


class EvidenceTests(unittest.TestCase):
    ONE = case("q224", "q224-h49")

    def evidence(self, content, exit_code=137, oom=True, one=None, timed_out=False):
        parsed = None if content is None else trial.smoke.parse_journal(content, trial.strict_json)
        return trial.evidence(one or self.ONE, 1, parsed, timed_out, exit_code, oom)

    def assert_reasons(self, expected, found):
        self.assertEqual(expected, found["reasons"])
        self.assertEqual(not expected, found["valid"])

    # T3: each ending and each reason of plan 4.4 and 4.5.
    def test_endings(self):
        cases = (
            ("killed with a torn line", journal(self.ONE, FULL) + b'{"kind"', 137, True, "killed", []),
            ("137 without a kernel kill", journal(self.ONE), 137, False, "other", ["end_state_other"]),
            ("70 with the record", journal(self.ONE, ("managed_out_of_memory", {})), 70, False, "managed_oom", []),
            ("70 without the record", journal(self.ONE), 70, False, "managed_oom", []),
            ("70 with a torn line", journal(self.ONE) + b'{"kind"', 70, False, "managed_oom", ["journal_unreadable"]),
            ("0 without producer_end", journal(self.ONE), 0, False, "other", ["end_state_other"]),
            ("completed", journal(self.ONE, FULL, END), 0, False, "completed", []),
        )
        for name, content, code, oom, end_state, reasons in cases:
            with self.subTest(name):
                found = self.evidence(content, code, oom)
                self.assertEqual(end_state, found["end_state"])
                self.assert_reasons(reasons, found)
        self.assertTrue(self.evidence(journal(self.ONE, ("managed_out_of_memory", {})), 70, False)["managed_out_of_memory_record"])

    # T3: a producer that fills its queue and then dies has not survived, nor has one whose queue never filled.
    def test_survival_needs_a_full_queue_and_a_finished_window(self):
        died = self.evidence(journal(self.ONE, FULL), 70, False)
        self.assertEqual((True, False), (died["queue_full"], died["survived"]))
        self.assertEqual({"Local_QueueFull": 1}, died["rejections"])
        self.assertEqual(1000, died["first_queue_full_ms"])
        finished = self.evidence(journal(self.ONE, END), 0, False)
        self.assertEqual((False, False), (finished["queue_full"], finished["survived"]))
        both = self.evidence(journal(self.ONE, FULL, END), 0, False)
        self.assertTrue(both["survived"])

    # T3: a run whose journal or settings do not match its case must not count.
    def test_invalid_journals(self):
        gap = journal(self.ONE, FULL, END).replace(b'"sequence": 3', b'"sequence": 4')
        cases = (
            ("no journal", None, ["journal_unreadable", "cgroup_mismatch", "queue_limit_mismatch", "heap_limit_mismatch"]),
            ("a line that is not a record", journal(self.ONE) + b"{}\n", ["journal_unreadable"]),
            ("a gap", gap, ["journal_unreadable"]),
            ("cgroup v1", journal(self.ONE, head=registration(self.ONE, cgroup_v2=False)), ["cgroup_mismatch"]),
            ("memory limit", journal(self.ONE, head=registration(self.ONE, memory_max=536870911)), ["cgroup_mismatch"]),
            ("queue limit", journal(self.ONE, head=registration(self.ONE, effective_settings={"queue.buffering.max.kbytes": "1"})),
             ["queue_limit_mismatch"]),
            ("no heap variable", journal(self.ONE, head=registration(self.ONE, gc_environment={})), ["heap_limit_mismatch"]),
            ("an extra variable", journal(self.ONE, head=registration(
                self.ONE, gc_environment={"DOTNET_GCHeapHardLimitPercent": "0x31", "DOTNET_gcServer": "1"})), ["heap_limit_mismatch"]),
            ("a delivery", journal(self.ONE, ("terminal", {"index": 0, "error_code": "NoError"})), ["delivered"]),
        )
        for name, content, reasons in cases:
            with self.subTest(name):
                self.assert_reasons(reasons, self.evidence(content))

    # T3: the heap limit the runtime reports may differ from the expected one by at most 1 MiB, either way.
    def test_heap_limit_tolerance(self):
        for offset, reasons in ((0, []), (-1048576, []), (1048576, []), (-1048577, ["heap_limit_mismatch"]),
                                (1048577, ["heap_limit_mismatch"])):
            with self.subTest(offset):
                head = registration(self.ONE, gc_total_available_memory_bytes=263066746 + offset)
                self.assert_reasons(reasons, self.evidence(journal(self.ONE, head=head)))

    def test_a_timeout_is_invalid(self):
        found = self.evidence(journal(self.ONE), 137, False, timed_out=True)
        self.assert_reasons(["timed_out", "end_state_other"], found)

    # The memory summary keeps the last row and the greatest value of each of the 13 keys.
    def test_memory_summary(self):
        rows = [("memory", {"memory_peak": 5, "gc_gen0_collections": 1}), ("memory", {"memory_peak": 3, "gc_gen0_collections": 2})]
        memory = self.evidence(journal(self.ONE, *rows))["memory"]
        self.assertEqual(2, memory["rows"])
        self.assertEqual(13, len(memory["last"]))
        self.assertEqual((3, 5), (memory["last"]["memory_peak"], memory["maximum"]["memory_peak"]))


class SummariseTests(unittest.TestCase):
    def setUp(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.directory = Path(holder.name)
        for group in trial.GROUPS:
            self.write(group)

    def run_of(self, one, repeat, **changes):
        content = journal(one, FULL, ("memory", {"memory_peak": 1048576, "gc_gen0_collections": repeat,
                                                 "gc_gen1_collections": 1, "gc_gen2_collections": 1}))
        parsed = trial.smoke.parse_journal(content, trial.strict_json)
        found = trial.evidence(one, repeat, parsed, False, 137, True)
        return {**found, "accepted": 7000 + repeat, **changes}

    def write(self, group, commit=COMMIT, runs=None, name=None):
        runs = runs if runs is not None else [self.run_of(one, repeat) for repeat in (1, 2, 3) for one in trial.GROUPS[group]]
        folder = self.directory / (name or group)
        folder.mkdir(exist_ok=True)
        (folder / f"k03-heap-trial-{group}.json").write_text(json.dumps(
            {"dialect": "k03_heap_trial", "schema_version": 1, "source_commit": commit, "group": group, "runs": runs}))

    def summarise(self):
        with redirect_stdout(io.StringIO()) as printed, redirect_stderr(io.StringIO()):
            code = trial.main(["summarise", str(self.directory)])
        return code, printed.getvalue()

    # T4: one row for each case, and the control line that says whether this trial matches the cluster.
    def test_table_has_every_case(self):
        code, text = self.summarise()
        self.assertEqual(0, code)
        rows = [line for line in text.splitlines() if line.startswith("| ")][1:]
        self.assertEqual(23, len(rows))
        self.assertIn("| control | 3 | 0 | 3 | 0 | 0 | 7001 | 7003 | 1.0 | 1 to 3 | 1 | 1 | - |", text)
        self.assertIn("accepted messages): yes.", text)
        self.assertNotIn("Invalid:", text)

    # T4: an invalid run counts in no total and is listed, so a torn journal after a managed error stays visible.
    def test_invalid_runs_are_listed_not_counted(self):
        one = case("q208", "q208-default")
        runs = [self.run_of(one, 1, valid=False, reasons=["end_state_other"], end_state="other", exit_code=1),
                self.run_of(one, 2, valid=False, reasons=["journal_unreadable"], end_state="managed_oom", exit_code=70),
                self.run_of(one, 3, end_state="managed_oom", managed_out_of_memory_record=True)]
        self.write("q208", runs=runs)
        code, text = self.summarise()
        self.assertEqual(0, code)
        self.assertIn("| q208-default | 1 | 0 | 0 | 1 | 0 | 7003 | 7003 |", text)
        self.assertIn("1 of 1 |", text)
        self.assertIn("Invalid: q208-default r1: end_state_other; end_state other; exit code 1; queue full yes; "
                      "managed_out_of_memory record no", text)
        self.assertIn("Invalid: q208-default r2: journal_unreadable; end_state managed_oom; exit code 70;", text)

    def test_control_disagreement_is_stated(self):
        one = case("control", "control")
        self.write("control", runs=[self.run_of(one, repeat, accepted=8325) for repeat in (1, 2, 3)])
        self.assertIn("accepted messages): no. This trial's numbers may not carry over", self.summarise()[1])

    # T4: a table built from part of a run, or from two commits, would mislead.
    def test_incomplete_input_fails(self):
        def missing():
            (self.directory / "q208" / "k03-heap-trial-q208.json").unlink()

        def repeated():
            self.write("q208", name="again")

        def cut():
            (self.directory / "q208" / "k03-heap-trial-q208.json").write_text('{"dialect": "k03_heap')

        def second_commit():
            self.write("q208", commit="b" * 40)

        for damage in (missing, repeated, cut, second_commit):
            with self.subTest(damage.__name__):
                for group in trial.GROUPS:
                    self.write(group)
                damage()
                self.assertEqual((1, ""), self.summarise())
                if damage is repeated:
                    (self.directory / "again" / "k03-heap-trial-q208.json").unlink()


if __name__ == "__main__":
    unittest.main()
