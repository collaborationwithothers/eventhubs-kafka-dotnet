"""Tests of the local rehearsal runner (plan for issue 736, pull request 2): the command emulator, the local broker start and the report.

The runner tests use scripted hosts: a small Python program stands in for each rehearsal host class, and `docker` and the certificate
host are replaced. Only `test_rehearsal_jobs_render_with_pinned_helm` needs the pinned `helm` 4.3.1 on PATH; it fails without it.
"""
import sys
if sys.platform == 'darwin':
    sys.exit('infra/scripts/phase/tests/test_rehearsal.py: not supported on macOS; run ./scripts/mac-checks.sh --python infra/scripts/phase/tests/test_rehearsal.py')
import contextlib
import io
import json
import os
import re
import signal
import subprocess
import sys
import tempfile
import textwrap
import time
import unittest
import uuid
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_phase as shared  # noqa: E402  (the phase module and its fixtures only)

import importlib.util  # noqa: E402

REPO = Path(__file__).resolve().parents[4]
phase = shared.phase
SPEC = importlib.util.spec_from_file_location('parchwell_rehearsal_under_test', REPO / 'infra/scripts/phase/rehearsal.py')
rehearsal = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = rehearsal
SPEC.loader.exec_module(rehearsal)

REAL_SLEEP = time.sleep
DIGEST = 'sha256:' + '3' * 64
READY = 'kafka started\n[KafkaRaftServer] Transitioning from RECOVERY to RUNNING\n'

# The stand-in for a rehearsal host. It reads the same environment a host reads (the rendered container environment and the
# PARCHWELL_REHEARSAL_ variables) and the scripted behaviour in the file named by STUB_SCRIPT.
STUB = textwrap.dedent('''
    import json, os, signal, sys, time
    from pathlib import Path
    worker = sys.argv[1]
    script = json.loads(Path(os.environ["STUB_SCRIPT"]).read_text())
    store = Path(os.environ["PARCHWELL_REHEARSAL_STORE"])
    args = json.loads(os.environ["PARCHWELL_REHEARSAL_ARGS"])
    with open(os.environ["STUB_LOG"], "a") as log:
        log.write(json.dumps({"worker": worker, "args": args, "job": os.environ.get("PARCHWELL_JOB_NAME")}) + "\\n")

    def event(partitions):
        return json.dumps({"schema_version": 1, "kind": "partition_event", "instance_id": "x", "row_sequence": 1, "event": "assigned",
                           "partitions": partitions, "event_utc": "2026-12-05T00:00:00.000Z"}) + "\\n"

    if worker == "enrichment" and args == ["--consumer-storage-check"]:
        print("consumer_storage_check result=ok", flush=True)
        sys.exit(0)
    if worker == "enrichment":
        role = os.environ["ConsumerProcessing__Role"]
        phase = os.environ["ConsumerProcessing__Phase"]
        behaviours = script["members"][phase]
        behaviours_roles = [name for name in behaviours if name in ("zombie",)]  # a phase with a zombie splits the witness's partitions with it
        # The overlap Job of C07 runs the subject role; its behaviour is the "overlap" entry when the script has one.
        behaviour = behaviours["overlap"] if "overlap" in os.environ.get("PARCHWELL_JOB_NAME", "") and "overlap" in behaviours else behaviours[role]
        if behaviour == "term":  # ends with exit 0 on SIGTERM, as the production member does after its stop receipt
            signal.signal(signal.SIGTERM, lambda number, frame: sys.exit(0))
        if behaviour == "ignoreterm":
            signal.signal(signal.SIGTERM, signal.SIG_IGN)
        prefix = store / "consumer-record" / os.environ["ConsumerProcessing__RunId"] / phase.upper() / ("r" + os.environ.get("ConsumerProcessing__RepeatNumber", "1")) / "consumer" / os.environ["ConsumerProcessing__PodName"]
        (prefix / "record").mkdir(parents=True, exist_ok=True)
        (prefix / "registration.json").write_text("{}\\n")
        (prefix / "record" / "000000.jsonl").write_text(event(list(range(16)) if role == "subject" else list(range(24, 32)) if role == "zombie" else list(range(16, 24)) if "zombie" in behaviours_roles else list(range(16, 32))))
        commits = script.get("commits", {}).get(role)
        if commits is not None:  # C09: 21 explicit commits on one partition, one statistics report and the client's version line
            def at(seconds):
                return "2026-12-28T12:00:%09.6f0Z" % seconds
            rows = [{"schema_version": 1, "kind": "commit", "instance_id": "x", "row_sequence": 2 + index, "source": "explicit",
                     "outcome": "returned", "error_code": 0, "error_reason": None,
                     "submitted": {"topic": "t", "partition": commits["partition"], "offset": index},
                     "offsets": [{"topic": "t", "partition": commits["partition"], "offset": index, "error_code": 0}],
                     "commit_started_utc": at(index * commits["step"]), "commit_ended_utc": at(index * commits["step"] + 0.01),
                     "event_utc": at(index * commits["step"])} for index in range(21)]
            rows.append({"schema_version": 1, "kind": "commit_statistics", "instance_id": "x", "row_sequence": 30,
                         "report_time": 1798459200 + commits["report_after"], "offset_commit_requests": 21, "throttle_max_ms": 0,
                         "throttle_count": 0, "event_utc": at(0)})
            with (prefix / "record" / "000000.jsonl").open("a") as stream:
                stream.write("".join(json.dumps(row) + "\\n" for row in rows))
            if commits["version"]:
                print("%7|1.0|APIVERSION|x| [thrd:GroupCoordinator]: GroupCoordinator/1:   ApiKey OffsetCommit (8) Versions 0..8",
                      file=sys.stderr, flush=True)
        print("member " + role + " " + behaviour, flush=True)
        if behaviour == "afterload":  # runs until this repeat's load generator has started, so the smoke finds the pod Running
            logs = store.parent / "logs"
            pattern = "*-r" + os.environ.get("ConsumerProcessing__RepeatNumber", "1") + "-loadgen.*.stdout"
            for _ in range(1200):
                if list(logs.glob(pattern)):
                    break
                time.sleep(0.05)
        if behaviour == "kill":
            os.kill(os.getpid(), signal.SIGKILL)
        if behaviour == "afterstart":  # runs until the start line Job has started, so the C04 phase C1 pause preparation finds the pod Running
            logs = store.parent / "logs"
            for _ in range(1200):
                if list(logs.glob("*-start-line.*.stdout")):
                    break
                time.sleep(0.05)
        if behaviour == "paused":  # runs until the runner has resumed it twice (the two C04 phase C1 pauses)
            resumed = []
            signal.signal(signal.SIGCONT, lambda number, frame: resumed.append(number))
            for _ in range(1200):
                if len(resumed) >= 2:
                    break
                time.sleep(0.05)
        if behaviour == "fenced":  # C14 phase C1: runs while the overlap Job is applied, leaves a fenced receipt, then ends by itself with exit 0
            time.sleep(4)
            (prefix / "fenced-receipt.json").write_text("{}\\n")
        if behaviour in ("sleep", "term", "ignoreterm"):
            time.sleep(60)
        sys.exit(1 if behaviour == "fail" else 0)
    if worker == "verifier" and os.environ["Verifier__Mode"] == "consumer-verify":
        phase = os.environ["Verifier__Phase"]
        verdict = script["verify"][phase]
        path = store / "verifier" / os.environ["Verifier__RunId"] / phase.upper() / "r1" / "result.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        consumer = {"status": verdict["consumer"], "reasons": verdict["reasons"]}
        if "k04" in verdict:  # K04: the block the rehearsal judges the configuration from
            consumer["k04"] = verdict["k04"]
        path.write_text(json.dumps({"status": verdict["root"], "consumer": consumer}))
        sys.exit(verdict["code"])
    sys.exit(0)
''')

# The stand-ins for the hosts of K03-producer: a producer that writes its journal, a publisher that uploads it to the store, and a phase
# judge that reads repeat 1's journal there and writes the candidate.
PRODUCER_STUB = textwrap.dedent('''
    import hashlib, json, os, subprocess, sys, time
    from pathlib import Path
    env = os.environ
    if "ProducerSubject__Role" not in env:  # the judge
        run, part = env["Verifier__RunId"], env["Verifier__Phase"]
        store = Path(env["PARCHWELL_REHEARSAL_STORE"])
        found = list((store / "ledger" / run / part / "r1" / "producer-subject").glob("*/journal.jsonl"))
        ending = None
        if found:
            ending = "queuefull_before_oom" if "Local_QueueFull" in found[0].read_text() else "oom_before_queuefull"
        first = {"repeat": 1, "status": "complete_valid" if found else "incomplete", "reasons": [] if found else ["journal_missing"],
                 "ending": env.get("STUB_ENDING") or ending}
        records = [json.loads(line) for line in found[0].read_text().splitlines()] if found else []
        if records and records[0]["scenario_id"] == "K03-heap-limit":  # its own endings, the queue's first rejection and setting
            kinds = [record["kind"] for record in records]
            first.update(ending="survived" if "producer_end" in kinds else "oom_killed",
                         produce={"first_queue_full_ms": 16960 if "synchronous_rejection" in kinds else None})
            if records[0]["effective_settings"]["queue.buffering.max.kbytes"] != "217088":
                first.update(status="configuration_mismatch", reasons=["configuration_mismatch"])
        path = store / "verifier" / run / part / "candidate.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"status": "incomplete", "repeats": [first]}))
        sys.exit(1)  # repeats 2 to 5 are not attempted, so the phase is never complete
    root = Path(env["PARCHWELL_REHEARSAL_OUTPUT_ROOT"])
    journal = root / "journal.jsonl"
    if env["ProducerSubject__Role"] == "producer":
        keys = {"run_id": env["ProducerSubject__RunId"], "scenario_id": env.get("ProducerSubject__ScenarioId", "K03-producer"), "configuration_id": env["ProducerSubject__Phase"],
                "phase": env["ProducerSubject__Phase"],
                "repeat": int(env["ProducerSubject__RepeatNumber"]), "job_name": env["ProducerSubject__JobName"],
                "pod_name": env["ProducerSubject__PodName"], "pod_uid": env["ProducerSubject__PodUid"],
                "source_commit": env["ProducerSubject__SourceCommit"]}
        lines = []
        def add(kind, **more):
            lines.append(json.dumps({"kind": kind, "writer": "main", "sequence": len(lines) + 1,
                                     "written_utc": "2026-01-01T00:00:00.0000000Z", **more}, separators=(",", ":")))
            journal.write_text("".join(line + "\\n" for line in lines))
        heap = "ProducerSubject__QueueLimitKbytes" in env  # K03-heap-limit: the fields its trial judges
        if heap:
            percent, how = env.get("DOTNET_GCHeapHardLimitPercent"), env.get("STUB_HEAP")
            keys.update(cgroup_v2=True, memory_max=536870912,
                        gc_environment={} if percent is None else {"DOTNET_GCHeapHardLimitPercent": percent},
                        effective_settings={"queue.buffering.max.kbytes":
                                            "1" if how == "wrong_queue" else env["ProducerSubject__QueueLimitKbytes"]})
        add("registration", **keys)
        if heap:
            add("terminal", index=-1, error_code="NoError")
        add("window_start")
        def full_queue():
            if how != "no_full_queue":
                add("synchronous_rejection", index=0, error_code="Local_QueueFull")
        if heap and percent is not None and how != "kills_lowered":
            full_queue()
            time.sleep(1.5)  # alive past the scripted kill delay, so only the emulator's guard keeps this producer alive
            add("producer_end")
            sys.exit(0)
        if heap:
            full_queue()
            if percent is not None:
                os.kill(os.getpid(), 9)  # stands for a kernel kill of a lowered producer
            if how == "survives_default":
                add("producer_end")
                sys.exit(0)
        if int(env["ProducerSubject__MemoryLimitMib"]) < 1024:
            time.sleep(60)  # the emulator's scripted kill ends it
        add("synchronous_rejection", index=0, error_code="Local_QueueFull")
        add("producer_end")
        sys.exit(0)
    pid = int(Path(env["PARCHWELL_REHEARSAL_PRODUCER_PID_FILE"]).read_text())
    for _ in range(1200):  # an ended producer that the emulator has not reaped yet shows state Z
        state = subprocess.run(["ps", "-o", "stat=", "-p", str(pid)], capture_output=True, text=True).stdout.strip()
        if not state or state.startswith("Z"):
            break
        time.sleep(0.05)
    if os.environ.get("STUB_PUBLISHES") == "no":
        sys.exit(1)
    content = journal.read_bytes()
    manifest = json.dumps({"journal_status": "published", "journal_bytes": len(content),
                           "journal_sha256": hashlib.sha256(content).hexdigest(), "producer_process": "ended"}).encode()
    prefix = (Path(env["PARCHWELL_REHEARSAL_STORE"]) / "ledger" / env["ProducerSubject__RunId"] / env["ProducerSubject__Phase"]
              / ("r" + env["ProducerSubject__RepeatNumber"]) / "producer-subject" / env["ProducerSubject__PodName"])
    prefix.mkdir(parents=True)
    (prefix / "registration.json").write_text("{}")
    (prefix / "journal.jsonl").write_bytes(content)
    (prefix / "manifest.json").write_bytes(manifest)
    (prefix / "completion.json").write_text(json.dumps({"manifest_sha256": hashlib.sha256(manifest).hexdigest()}))
''')

COUNTED = {'code': 0, 'root': 'complete_valid', 'consumer': 'complete_valid', 'reasons': []}
UNCOUNTED = {'code': 1, 'root': 'complete_valid', 'consumer': 'incomplete', 'reasons': ['consumer_commit_frontier_short']}


def job_text(name, deadline, container, image, args, env, grace=None, resources=None):
    lines = ['apiVersion: batch/v1', 'kind: Job', 'metadata:', f'  name: "{name}"', 'spec:', f'  activeDeadlineSeconds: {deadline}', '  template:',
             '    spec:']
    if grace is not None:
        lines.append(f'      terminationGracePeriodSeconds: {grace}')
    lines += ['      containers:', f'        - name: "{container}"', f'          image: "{image}"', f'          args: {json.dumps(args)}',
              '          env:']
    if resources is not None:
        lines.insert(-1, f'          resources: {json.dumps(resources)}')
    for key, value in env:
        if isinstance(value, dict):
            lines += [f'            - name: {key}', f'              valueFrom: {json.dumps(value)}']
        else:
            lines += [f'            - name: {key}', f'              value: {json.dumps(value)}']
    return '\n'.join(lines) + '\n'


def producer_job_text(name, runtime):
    """The two-container Job of K03-producer or K03-heap-limit, with the environment the stand-ins read, the memory limit that drives the
    scripted kill and, for a lowered K03-heap-limit producer, the heap limit variable that spares it."""
    subject = runtime['producer_subject']
    limit = subject['memory_limit_mib']
    containers = []
    for role, memory in (('publisher', '1Gi'), ('producer', f'{limit}Mi')):
        values = {'Role': role, 'RunId': runtime['run_id'], 'RepeatNumber': str(runtime['repeat']), 'JobName': name,
                  'SourceCommit': runtime['source_commit'], 'MemoryLimitMib': str(limit), 'Phase': runtime.get('phase', 'C0')}
        if 'queue_limit_kbytes' in subject:
            values.update(ScenarioId='K03-heap-limit', QueueLimitKbytes=str(subject['queue_limit_kbytes']))
        env = [{'name': 'ProducerSubject__' + key, 'value': value} for key, value in values.items()]
        if role == 'producer' and 'heap_limit_percent' in subject:
            env.append({'name': 'DOTNET_GCHeapHardLimitPercent', 'value': f"0x{subject['heap_limit_percent']:02X}"})
        env += [{'name': 'ProducerSubject__' + key, 'valueFrom': {'fieldRef': {'fieldPath': path}}}
                for key, path in (('PodName', 'metadata.name'), ('PodUid', 'metadata.uid'))]
        containers.append({'name': role, 'image': 'rehearsal.invalid/parchwell/loadgen@sha256:' + '1' * 64, 'env': env,
                           'resources': {'limits': {'cpu': '1', 'memory': memory}}})
    return '\n'.join(['apiVersion: batch/v1', 'kind: Job', 'metadata:', f'  name: "{name}"', 'spec:', '  activeDeadlineSeconds: 900',
                      '  template:', '    spec:', f'      containers: {json.dumps(containers)}', ''])


def write_emulated_dns_evidence(instance):
    """A counted k04-dns/r1.json with no query rows, as the repeat's DNS step writes it (plan k04-run 3B.4)."""
    member = {'pod_uid': '00000000-0000-0000-0000-000000000004', 'unparsed': 0, 'distinct_search_names': 0, 'rows': []}
    directory = instance.artifacts / 'k04-dns'
    directory.mkdir()
    (directory / 'r1.json').write_text(json.dumps({'dialect': 'k04_dns_evidence', 'schema_version': 1, 'repeat': 1, 'outcome': 'counted',
                                                   'members': {'subject': member, 'witness': member}}))


class ScriptedEmulator(rehearsal.Emulator):
    """The real emulator with a scripted `helm`: it writes the Job the chart would render, with the fields the stub reads."""

    def __init__(self, *arguments, **options):
        super().__init__(*arguments, **options)
        self.inherited = (*self.inherited, 'STUB_SCRIPT', 'STUB_LOG')

    def helm_template(self, values, seconds):
        document = json.loads(Path(values).read_text())
        runtime = document['runtime']
        mode = runtime['mode']
        name = phase.job_name(runtime['run_id'], runtime['phase'], mode, runtime.get('repeat'))
        if mode == 'producer-subject':
            return 0, producer_job_text(name, runtime).encode()
        worker = {'start-line': 'verifier', 'verify': 'verifier', 'judge': 'verifier', 'loadgen': 'loadgen'}.get(mode, 'enrichment')
        image = f'rehearsal.invalid/parchwell/{worker}@sha256:' + {'loadgen': '1', 'verifier': '2', 'enrichment': '3'}[worker] * 64
        args = {'consumer-storage-check': ['--consumer-storage-check'], 'consumer-subject': ['--consumer-processing'],
                'consumer-witness': ['--consumer-processing'], 'consumer-zombie': ['--consumer-processing'],
                'consumer-overlap': ['--consumer-processing'], 'judge': ['--producer-subject-judge']}.get(mode, [])
        env = [('PARCHWELL_JOB_NAME', name), ('Verifier__Phase', runtime['phase']), ('Verifier__RunId', runtime['run_id']),
               ('Verifier__Mode', 'consumer-verify' if mode == 'verify' else mode), ('LoadGen__ScenarioSourceRoot', '/app'),
               ('ConsumerProcessing__Role', 'subject' if mode == 'consumer-overlap' else mode.removeprefix('consumer-')),  # _consumer.tpl line 11
               ('ConsumerProcessing__Phase', runtime['phase']),
               ('ConsumerProcessing__RepeatNumber', str(runtime.get('repeat', 1))),
               ('ConsumerProcessing__RunId', runtime['run_id']),
               ('ConsumerProcessing__PodName', {'fieldRef': {'fieldPath': 'metadata.name'}})]
        deadline = {'consumer-storage-check': 120, 'consumer-subject': 1800, 'consumer-witness': 1800, 'consumer-zombie': 1800, 'consumer-overlap': 1800, 'start-line': 150, 'loadgen': 1140,
                    'verify': 750, 'judge': 720}[mode]
        text = job_text(name, deadline, 'enrichment-consumer' if worker == 'enrichment' else worker, image, args, env, grace=30)  # values.schema.json: 30
        return 0, text.encode()


class FastPhase(phase.Phase):
    """Phase with short sleeps, so the readiness and end-confirmation polls of the repeat code do not take seconds.

    It also shortens the C04 phase C1 pauses, which the repeat code starts 60 s and 150 s after the start line: `pauses` replaces those delays
    for the repeats it creates (an empty tuple means no pause).
    """
    pauses = ()
    pause_seconds = 1
    stop_length = (0.5, 5.0)
    stop_after = None  # seconds after the start line at which the C18, C06, C02 or C07 stop deletes the pod; None keeps the live value
    overlap_after = None  # seconds after the start line at which the C07 overlap thread reads the first pod; None keeps the live value

    def sleep(self, seconds):
        time.sleep(min(seconds, 0.05))

    def consumer_repeats(self):
        repeats = super().consumer_repeats()
        scope = type(repeats).run.__globals__  # the module globals of the repeat code
        scope['PAUSE_AFTER_START_LINE_SECONDS'] = self.pauses
        scope['PAUSE_SECONDS'] = self.pause_seconds
        scope['PAUSE_STOP_LENGTH_MINIMUM'], scope['PAUSE_STOP_LENGTH_MAXIMUM'] = self.stop_length
        if self.stop_after is not None:
            scope['STOP_AFTER_START_LINE_SECONDS'] = {name: self.stop_after for name in scope['STOP_AFTER_START_LINE_SECONDS']}
        if self.overlap_after is not None:
            scope['OVERLAP_AFTER_START_LINE_SECONDS'] = self.overlap_after
        return repeats


class ScriptedRehearsal(rehearsal.Rehearsal):
    def __init__(self, test, script):
        super().__init__(FastPhase, phase.SCENARIOS, REPO)
        self.test = test
        self.emulator_class = ScriptedEmulator
        self.script = script
        self.docker_calls = []
        self.docker_codes = {}
        self.broker_logs = READY
        self.certificate_code = 0
        self.assembly_present = True

    def docker(self, args, timeout=120):
        self.docker_calls.append(list(args))
        code = self.docker_codes.get(args[0], 0)
        return subprocess.CompletedProcess(args, code, self.broker_logs if args[0] == 'logs' else '', '')

    def host_assembly(self, project, build):
        return Path(self.test.root) / 'assembly.dll' if self.assembly_present else Path(self.test.root) / 'missing.dll'

    def run_certificate_host(self, directory, build):
        if self.certificate_code == 0:
            (directory / 'key.pem').write_text('-----BEGIN PRIVATE KEY-----\nAAAA\n-----END PRIVATE KEY-----\n')
            (directory / 'ca.pem').write_text('-----BEGIN CERTIFICATE-----\nBBBB\n-----END CERTIFICATE-----\n')
        return self.certificate_code

    def host_command(self, worker, assembly):
        if os.environ.get('PARCHWELL_SCENARIO') in ('K03-producer', 'K03-heap-limit'):
            return [sys.executable, str(self.test.producer_stub)]
        return [sys.executable, str(self.test.stub), worker]


class RehearsalTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / 'assembly.dll').touch()
        self.stub = self.root / 'stub.py'
        self.stub.write_text(STUB)
        self.producer_stub = self.root / 'producer_stub.py'
        self.producer_stub.write_text(PRODUCER_STUB)
        self.script_path = self.root / 'script.json'
        self.output = self.root / 'rehearsal'
        environment = patch.dict(os.environ, {'PATH': os.environ.get('PATH', ''), 'PARCHWELL_SCENARIO': 'C01', 'PARCHWELL_REHEARSAL_ROOT': str(self.output),
                                              'PARCHWELL_REHEARSAL_BUILD': 'Release', 'STUB_SCRIPT': str(self.script_path),
                                              'STUB_LOG': str(self.root / 'stub.log')}, clear=True)
        environment.start()
        self.addCleanup(environment.stop)

    def script(self, c0=COUNTED, c1=COUNTED, members=None):
        members = members or {'C0': {'subject': 'exit0', 'witness': 'exit0'}, 'C1': {'subject': 'exit0', 'witness': 'exit0'}}
        self.script_path.write_text(json.dumps({'members': members, 'verify': {'C0': c0, 'C1': c1}}))
        return ScriptedRehearsal(self, None)

    def rehearse(self, runner):
        stderr = io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(stderr):
            code = runner.run()
        report_path = self.output / 'rehearsal-report.json'
        return code, (json.loads(report_path.read_text()) if report_path.is_file() else None), stderr.getvalue()

    # -- R2.1, R2.2 ---------------------------------------------------------------------------------------------------------

    def test_rehearse_counts_each_configuration(self):
        runner = self.script()
        code, report, _ = self.rehearse(runner)
        self.assertEqual(0, code)
        self.assertEqual('pass', report['result'])
        self.assertEqual(['counted', 'counted'], [item['outcome'] for item in report['configurations']])
        self.assertEqual(['C0', 'C1'], [item['configuration'] for item in report['configurations']])
        self.assertEqual(1, report['schema_version'])
        self.assertEqual('C01', report['scenario'])
        self.assertRegex(report['source_commit'], r'^[0-9a-f]{40}$')
        self.assertIsNone(report['failure'])
        starts = [json.loads(line) for line in (self.root / 'stub.log').read_text().splitlines()]
        self.assertEqual(2 + 2, sum(1 for item in starts if item['args'] == ['--consumer-processing']))  # a subject and a witness per configuration

    # -- C14 rehearses the scenario (plan c14-run 3E.2, tests T5-1 and T5-2) ------------------------------------------------

    C14_MEMBERS = {'C0': {'subject': 'exit0', 'witness': 'exit0', 'zombie': 'exit0'},
                   'C1': {'subject': 'fenced', 'witness': 'exit0', 'overlap': 'exit0'}}

    def c14_runner(self, subject_c1='fenced', verdict_c1=COUNTED):
        """A runner for C14 with stand-in hosts: a zombie in C0, and in C1 an overlap host applied while the subject still runs."""
        os.environ['PARCHWELL_SCENARIO'] = 'C14'
        members = {'C0': dict(self.C14_MEMBERS['C0']), 'C1': dict(self.C14_MEMBERS['C1'], subject=subject_c1)}
        runner = self.script(c1=verdict_c1, members=members)
        runner.phase_class = type('OverlappingPhase', (FastPhase,), {'overlap_after': 0.5})
        return runner

    def test_c14_rehearses_c0_and_c1_through_the_repeat_code_and_the_verifier(self):
        """T5-1 (R5-1): both configurations are counted from the verify Job's verdict, with a zombie host in C0 and an overlap host in C1."""
        runner = self.c14_runner()
        code, report, stderr = self.rehearse(runner)
        self.assertEqual((0, 'pass', 'C14', None), (code, report['result'], report['scenario'], report['failure']), stderr)
        self.assertEqual([('C0', 'counted'), ('C1', 'counted')], [(item['configuration'], item['outcome']) for item in report['configurations']])
        self.assertEqual([('complete_valid', 'complete_valid')] * 2, [(item['root_status'], item['consumer_status']) for item in report['configurations']])
        starts = [json.loads(line) for line in (self.root / 'stub.log').read_text().splitlines()]
        jobs = [item['job'] or '' for item in starts if item['args'] == ['--consumer-processing']]
        self.assertEqual(1, sum('consumer-zombie' in job for job in jobs))  # the zombie member runs in C0 only
        self.assertEqual(1, sum('consumer-overlap' in job for job in jobs))  # the overlap member runs in C1 only
        self.assertEqual(2 + 2 + 1 + 1, len(jobs))  # a subject and a witness per configuration, the zombie and the overlap host
        overlap = json.loads(next((self.output / 'C1' / 'artifacts').glob('*-consumer-subject/overlap-start.json')).read_text())
        self.assertEqual('c14_overlap_start', overlap['dialect'])
        self.assertTrue(overlap['first_running'])
        self.assertTrue(overlap['confirmed'])

    def test_c14_with_the_subject_failing_and_an_invalid_verdict_is_not_counted(self):
        invalid = {'code': 1, 'root': 'complete_valid', 'consumer': 'invalid', 'reasons': ['consumer_record_invalid']}
        runner = self.c14_runner(subject_c1='fail', verdict_c1=invalid)
        code, report, _ = self.rehearse(runner)
        self.assertEqual((1, 'fail'), (code, report['result']))
        self.assertEqual(['counted', 'not_counted'], [item['outcome'] for item in report['configurations']])
        self.assertEqual(['consumer_record_invalid'], report['configurations'][1]['reasons'])

    def test_c14_commands_are_all_emulated_forms(self):
        """T5-2 (R5-2): no command of one C0 repeat and one C1 repeat returns the unsupported exit code, and none is recorded as unsupported."""
        runner = self.c14_runner()
        codes = []

        class Recording(runner.emulator_class):
            def dispatch(self, argv, seconds):
                result = super().dispatch(argv, seconds)
                codes.append((argv, result[0]))
                return result

        runner.emulator_class = Recording
        code, report, _ = self.rehearse(runner)
        self.assertEqual((0, None), (code, report["failure"]), report)
        self.assertTrue(codes)
        self.assertEqual([], [argv for argv, exit_code in codes if exit_code == rehearsal.UNSUPPORTED_EXIT])
        self.assertEqual([], [argv for emulator in runner.emulators for argv in emulator.unsupported])
        self.assertTrue({'helm', 'kubectl', 'bash'} <= {argv[0] for argv, _ in codes})

    def test_c14_names_an_unsupported_command_and_the_repeat_is_not_run_to_the_verdict(self):
        """The unsupported-command purpose of the removed smoke test (plan c14-run 5, fixture rule item 3), for a C14 repeat."""
        runner = self.c14_runner()

        class IssuesUnsupported(runner.emulator_class):
            first = True

            def run(self, args, seconds, output=None, maximum=4 * 1024 * 1024):
                if IssuesUnsupported.first:
                    IssuesUnsupported.first = False
                    super().run(['frobnicate'], 1)  # the next command after an unsupported one raises Aborted and unwinds the repeat
                return super().run(args, seconds, output, maximum)

        runner.emulator_class = IssuesUnsupported
        code, report, stderr = self.rehearse(runner)
        self.assertEqual((1, 'fail', 'rehearsal_command_unsupported'), (code, report['result'], report['failure']))
        self.assertEqual('not_run', report['configurations'][0]['outcome'])  # the repeat unwound before its verify record
        self.assertIn('rehearsal_command_unsupported: frobnicate', stderr)

    def test_c14_phases_follow_phase_scenarios(self):
        runner = rehearsal.Rehearsal(phase.Phase, phase.SCENARIOS, REPO)
        self.assertEqual(['C0', 'C1'], runner.phases('C14'))
        self.assertEqual(['C0', 'C1'], runner.phases('C01'))
        self.assertIn('C14', rehearsal.SUPPORTED)
        self.assertIn('C14', phase.SCENARIOS)

    # -- K02 rehearses the scenario (plan k02-run 3E.2, tests H1 and H3) ----------------------------------------------------
    # The tests of the K02 smoke rehearsal that this replaces (plan k02-run 5, fixture rule): the four S9 tests and the real-module test are
    # replaced by the tests below, the fake smoke's codes and evidence file having no counterpart on the scenario path (the verdict of the
    # verify Job counts a configuration, as for C14); the unsupported-command purpose is kept for K02 repeats.

    def k02_runner(self, verdict_c1=COUNTED, subject_c1='exit0'):
        """A runner for K02 with stand-in hosts that end by themselves, and a scripted verdict per configuration."""
        os.environ['PARCHWELL_SCENARIO'] = 'K02'
        members = {'C0': {'subject': 'exit0', 'witness': 'exit0'}, 'C1': {'subject': subject_c1, 'witness': 'exit0'}}
        return self.script(c1=verdict_c1, members=members)

    def test_h1_k02_rehearses_c0_and_c1_through_the_repeat_code_and_the_verifier(self):
        runner = self.k02_runner()
        code, report, stderr = self.rehearse(runner)
        self.assertEqual((0, 'pass', 'K02', None), (code, report['result'], report['scenario'], report['failure']), stderr)
        self.assertEqual([('C0', 'counted'), ('C1', 'counted')], [(item['configuration'], item['outcome']) for item in report['configurations']])
        self.assertEqual([('complete_valid', 'complete_valid')] * 2, [(item['root_status'], item['consumer_status']) for item in report['configurations']])
        self.assertEqual([], [argv for emulator in runner.emulators for argv in emulator.unsupported])
        starts = [json.loads(line) for line in (self.root / 'stub.log').read_text().splitlines()]
        self.assertEqual(2 + 2, sum(1 for item in starts if item['args'] == ['--consumer-processing']))  # a subject and a witness per configuration
        self.assertEqual('K02', os.environ['PARCHWELL_SCENARIO'])

    def test_h1_no_smoke_path_remains(self):
        runner = rehearsal.Rehearsal(phase.Phase, phase.SCENARIOS, REPO)
        self.assertEqual(['C0', 'C1'], runner.phases('K02'))
        self.assertIn('K02', rehearsal.SUPPORTED)
        for name in ('SMOKE_SCENARIO', 'SMOKE_EVIDENCE', 'smoke_module'):
            self.assertFalse(hasattr(rehearsal, name), name)
        # Plan k03-run 3E.2: no scenario has a smoke path; K03 rehearses its scenario, C0 and C1.
        for name in ('SMOKE_SCENARIOS', 'load_smoke_module', 'SMOKE_SCENARIO', 'SMOKE_EVIDENCE', 'smoke_module'):
            self.assertFalse(hasattr(rehearsal, name), name)
        for name in ('smoke', 'smoke_reasons', 'rehearse_smoke'):
            self.assertFalse(hasattr(runner, name), name)
        self.assertEqual(['C0', 'C1'], runner.phases('K03'))
        # Plan k03-producer-run 3E: K03-producer rehearses its scenario too, so no runner method or constant runs a smoke.
        self.assertEqual(['C0', 'C1'], runner.phases('K03-producer'))
        # Plan k03-heap-limit-run 4.5: K03-heap-limit does too, so the trial's rehearsal path is gone.
        self.assertEqual(['C0', 'C1'], runner.phases('K03-heap-limit'))
        for name in ('rehearse_heap_limit', 'HEAP_QUEUE_MIB'):
            self.assertFalse(hasattr(runner, name) or hasattr(rehearsal, name), name)
        # Plan k04-run 3D.1: K04 rehearses its scenario too. The one smoke method left is C09's (plan c09-commit-smoke 3B.6).
        self.assertEqual(['rehearse_commit_smoke'], [name for name in (*dir(runner), *dir(rehearsal)) if 'smoke' in name.lower()])
        self.assertEqual(['C0', 'C1'], runner.phases('K04'))
        for scenario in ('K02', 'K03'):
            os.environ['PARCHWELL_SCENARIO'] = scenario
            members = {name: {'subject': 'exit0', 'witness': 'exit0'} for name in ('C0', 'C1')}
            shutil_rmtree(self.output)
            with patch.object(rehearsal.Rehearsal, 'rehearse_producer', side_effect=AssertionError(scenario)), \
                    patch.object(rehearsal.Rehearsal, 'rehearse_commit_smoke', side_effect=AssertionError(scenario)):
                self.assertEqual(0, self.rehearse(self.script(members=members))[0])

    # -- C09 rehearses its offset commit smoke (plan c09-commit-smoke 3B.6, test S5) -----------------------------------------

    def c09_runner(self, subject=None, witness=None):
        os.environ['PARCHWELL_SCENARIO'] = 'C09'
        good = {'step': 0.1, 'report_after': 3600, 'version': True}
        commits = {'subject': {**good, 'partition': 0, **(subject or {})}, 'witness': {**good, 'partition': 16, **(witness or {})}}
        self.script_path.write_text(json.dumps({'members': {'C1': {'subject': 'afterload', 'witness': 'afterload'}}, 'verify': {},
                                                'commits': commits}))
        return ScriptedRehearsal(self, None)

    def test_s5_c09_rehearses_the_commit_smoke_with_c1_only(self):
        runner = self.c09_runner()
        self.assertEqual(['C1'], runner.phases('C09'))
        code, report, stderr = self.rehearse(runner)
        self.assertEqual((0, 'pass', 'C09', None), (code, report['result'], report['scenario'], report['failure']), stderr)
        self.assertEqual([('C1', 'counted', None)],
                         [(item['configuration'], item['outcome'], item['reasons']) for item in report['configurations']])
        self.assertEqual([], [argv for emulator in runner.emulators for argv in emulator.unsupported])
        evidence = json.loads((self.output / 'C1' / 'artifacts' / 'c09-commit-smoke' / 'c09-commit-smoke.json').read_text())
        self.assertEqual(('open', ['observed', 'observed']), (evidence['gate'], [trial['outcome'] for trial in evidence['trials']]))

    def test_s5_c09_is_not_counted(self):
        cases = ((dict(subject={'step': 0.61}, witness={'step': 0.61}), {'gate_shut', 'throttle_time_unavailable'}),
                 (dict(subject={'report_after': 0}), {'throttle_time_unavailable'}),
                 (dict(witness={'version': False}), {'offset_commit_version_missing'}),
                 (dict(witness={'partition': 0}), {'commit_partitions'}))
        for changes, expected in cases:
            with self.subTest(changes=changes):
                shutil_rmtree(self.output)
                code, report, _ = self.rehearse(self.c09_runner(**changes))
                entry = report['configurations'][0]
                self.assertEqual((1, 'not_counted'), (code, entry['outcome']))
                self.assertEqual(expected, {re.sub(r'^trial_[12]_', '', reason) for reason in entry['reasons']})

    # -- K04 rehearses the scenario (plan k04-run 3D.1, test H1) -------------------------------------------------------------

    @staticmethod
    def k04_verdict(reconnects=5, final_report=True, started=5, ended=5):
        subject = {'pauses': {'started': started, 'ended': ended},
                   'connections': {'final_report': final_report, 'reconnects': reconnects}}
        return dict(COUNTED, k04={'subject': subject, 'witness': {}})

    def k04_runner(self, verdict_c0=None, verdict_c1=None):
        os.environ['PARCHWELL_SCENARIO'] = 'K04'
        members = {name: {'subject': 'exit0', 'witness': 'exit0'} for name in ('C0', 'C1')}
        verify = {'C0': verdict_c0 or self.k04_verdict(), 'C1': verdict_c1 or self.k04_verdict()}
        self.script_path.write_text(json.dumps({'members': members, 'verify': verify}))
        return ScriptedRehearsal(self, None)

    def test_h1_k04_rehearses_c0_and_c1_with_query_logging_on_and_then_off(self):
        runner = self.k04_runner()
        logs_before_members = []

        class Recording(runner.emulator_class):
            def log_queries(self, host, container):
                if container.get('args') == ['--consumer-processing'] and not logs_before_members:
                    logs_before_members.append(self.coredns.log)
                super().log_queries(host, container)

        runner.emulator_class = Recording
        code, report, stderr = self.rehearse(runner)
        self.assertEqual((0, 'pass', 'K04', None), (code, report['result'], report['scenario'], report['failure']), stderr)
        self.assertEqual([('C0', 'counted', []), ('C1', 'counted', [])],
                         [(item['configuration'], item['outcome'], item['reasons']) for item in report['configurations']])
        self.assertEqual([], [argv for emulator in runner.emulators for argv in emulator.unsupported])
        self.assertEqual([None, None], [emulator.coredns.configmap for emulator in runner.emulators])
        for configuration in ('C0', 'C1'):
            status = json.loads((self.output / configuration / 'artifacts' / 'phase-status.json').read_text())
            self.assertIs(True, status['k04_dns']['confirmed'])
        # After the storage check and before any member host starts, the log holds exactly one query line.
        self.assertEqual(1, logs_before_members[0].count(' IN '))
        self.assertIn(f' IN {rehearsal.BLOB_HOST}. ', logs_before_members[0])
        for configuration in ('C0', 'C1'):
            evidence = json.loads((self.output / configuration / 'artifacts' / 'k04-dns' / 'r1.json').read_text())
            self.assertEqual('counted', evidence['outcome'])
            self.assertEqual([rehearsal.MEMBER_QUERY_LINES] * 2,
                             [sum(row['count'] for row in evidence['members'][role]['rows']) for role in ('subject', 'witness')])

    def test_h1_k04_without_five_pauses_reconnects_and_a_final_report_is_not_counted(self):
        cases = (('reconnects_below_five', self.k04_verdict(reconnects=4)), ('reconnects_below_five', self.k04_verdict(reconnects=None)),
                 ('no_final_report', self.k04_verdict(final_report=False)), ('pauses_not_five', self.k04_verdict(ended=4)),
                 ('pauses_not_five', self.k04_verdict(started=4)))
        for reason, verdict in cases:
            with self.subTest(reason=reason, verdict=verdict['k04']['subject']):
                shutil_rmtree(self.output)
                code, report, _ = self.rehearse(self.k04_runner(verdict_c1=verdict))
                self.assertEqual((1, 'fail'), (code, report['result']))
                self.assertEqual([('counted', []), ('not_counted', [reason])],
                                 [(item['outcome'], item['reasons']) for item in report['configurations']])

    def test_h1_k04_with_the_configmap_left_behind_is_not_counted(self):
        class Kept(rehearsal.EmulatedCoreDns):
            def command(self, args):
                if args[1:4] == ['delete', 'configmap', 'coredns-custom']:
                    return 0, b''
                return super().command(args)

        with patch.object(rehearsal, 'EmulatedCoreDns', Kept):
            code, report, _ = self.rehearse(self.k04_runner())
        self.assertEqual((1, 'fail'), (code, report['result']))
        self.assertEqual([('not_counted', ['query_logging_not_off'])] * 2,
                         [(item['outcome'], item['reasons']) for item in report['configurations']])

    def test_h1_k04_with_a_failed_logging_cleanup_is_not_counted(self):
        # The restart that follows the removal fails: the ConfigMap is gone, and only the exit status of the cleanup says so.
        class NoRestart(rehearsal.EmulatedCoreDns):
            def command(self, args):
                if args[1:4] == ['rollout', 'status', 'deployment/coredns'] and self.configmap is None:
                    return 1, b''
                return super().command(args)

        # The cleanup reports success and leaves the ConfigMap: only the check of the ConfigMap says so.
        def reports_success(instance):
            return 0

        for name, patcher in (('exit_status', patch.object(rehearsal, 'EmulatedCoreDns', NoRestart)),
                              ('configmap', patch.object(FastPhase, 'disable_dns_logging', reports_success))):
            with self.subTest(name), patcher:
                shutil_rmtree(self.output)
                code, report, _ = self.rehearse(self.k04_runner())
                self.assertEqual((1, 'fail'), (code, report['result']))
                self.assertEqual([('not_counted', ['query_logging_not_off'])] * 2,
                                 [(item['outcome'], item['reasons']) for item in report['configurations']])

    def test_h1_k04_runs_no_repeat_when_query_logging_is_never_confirmed(self):
        class Silent(rehearsal.EmulatedCoreDns):
            def query(self, address, name, count):
                pass  # the storage check's query never reaches the log

        class ShortConfirm(FastPhase):
            def consumer_repeats(self):
                repeats = super().consumer_repeats()
                repeats.coredns.__func__.__globals__['dns'].CONFIRM_CAP_SECONDS = 1
                return repeats

        runner = self.k04_runner()
        runner.phase_class = ShortConfirm
        module = sys.modules.get('parchwell_coredns_logging')
        cap = None if module is None else module.CONFIRM_CAP_SECONDS
        try:
            with patch.object(rehearsal, 'EmulatedCoreDns', Silent):
                code, report, _ = self.rehearse(runner)
        finally:
            sys.modules['parchwell_coredns_logging'].CONFIRM_CAP_SECONDS = 60 if cap is None else cap
        self.assertEqual((1, 'fail'), (code, report['result']))
        self.assertEqual(['not_run', 'not_run'], [item['outcome'] for item in report['configurations']])

    def test_h1_k04_with_an_invalid_verdict_keeps_its_own_reasons(self):
        invalid = {'code': 1, 'root': 'complete_valid', 'consumer': 'invalid', 'reasons': ['consumer_record_invalid']}
        code, report, _ = self.rehearse(self.k04_runner(verdict_c0=invalid))
        self.assertEqual((1, 'fail'), (code, report['result']))
        self.assertEqual([('not_counted', ['consumer_record_invalid']), ('counted', [])],
                         [(item['outcome'], item['reasons']) for item in report['configurations']])

    def test_h1_a_k04_member_gets_the_cgroup_files_of_its_limits_and_the_storage_check_none(self):
        runner = self.k04_runner()
        seen = []

        class Recording(runner.emulator_class):
            def start_host(self, host, container, label, extra, cgroup_files):
                super().start_host(host, container, label, extra, cgroup_files)
                seen.append((container.get('args'), cgroup_files))

        emulator = Recording(REPO, self.root / 'emulator', None, '127.0.0.1:1', self.root / 'ca.pem', runner.host_command)
        os.environ['PARCHWELL_SCENARIO'] = 'K04'
        written = emulator.write_cgroup('member.0', {'resources': {'limits': {'cpu': '1500m', 'memory': '4Gi'}}})
        self.assertEqual(('150000 100000\n', '4294967296\n'), ((written / 'cpu.max').read_text(), (written / 'memory.max').read_text()))
        self.assertEqual(['cgroup.controllers', 'cpu.max', 'cpu.stat', 'memory.max'], sorted(item.name for item in written.iterdir()))
        runner.emulator_class = Recording
        self.assertEqual(0, self.rehearse(runner)[0])
        self.assertEqual({True}, {flag for args, flag in seen if args == ['--consumer-processing']})
        self.assertEqual({False}, {flag for args, flag in seen if args == ['--consumer-storage-check']})

    def test_h1_k02_with_an_invalid_verdict_is_not_counted(self):
        invalid = {'code': 1, 'root': 'complete_valid', 'consumer': 'invalid', 'reasons': ['consumer_record_invalid']}
        code, report, _ = self.rehearse(self.k02_runner(verdict_c1=invalid, subject_c1='fail'))
        self.assertEqual((1, 'fail'), (code, report['result']))
        self.assertEqual(['counted', 'not_counted'], [item['outcome'] for item in report['configurations']])
        self.assertEqual(['consumer_record_invalid'], report['configurations'][1]['reasons'])

    def test_k02_commands_are_all_emulated_forms(self):
        """No command of one C0 repeat and one C1 repeat returns the unsupported exit code, and none is recorded as unsupported (the purpose of the removed real-module test)."""
        runner = self.k02_runner()
        codes = []

        class Recording(runner.emulator_class):
            def dispatch(self, argv, seconds):
                result = super().dispatch(argv, seconds)
                codes.append((argv, result[0]))
                return result

        runner.emulator_class = Recording
        code, report, _ = self.rehearse(runner)
        self.assertEqual((0, None), (code, report['failure']), report)
        self.assertTrue(codes)
        self.assertEqual([], [argv for argv, exit_code in codes if exit_code == rehearsal.UNSUPPORTED_EXIT])
        self.assertEqual([], [argv for emulator in runner.emulators for argv in emulator.unsupported])

    def test_k02_names_an_unsupported_command_and_the_repeat_is_not_run_to_the_verdict(self):
        runner = self.k02_runner()

        class IssuesUnsupported(runner.emulator_class):
            first = True

            def run(self, args, seconds, output=None, maximum=4 * 1024 * 1024):
                if IssuesUnsupported.first:
                    IssuesUnsupported.first = False
                    super().run(['frobnicate'], 1)  # the next command after an unsupported one raises Aborted and unwinds the repeat
                return super().run(args, seconds, output, maximum)

        runner.emulator_class = IssuesUnsupported
        code, report, stderr = self.rehearse(runner)
        self.assertEqual((1, 'fail', 'rehearsal_command_unsupported'), (code, report['result'], report['failure']))
        self.assertEqual('not_run', report['configurations'][0]['outcome'])
        self.assertIn('rehearsal_command_unsupported: frobnicate', stderr)

    # -- K03 rehearses the scenario (plan k03-run 3E.2, test H1) -------------------------------------------------------------
    # The tests of the K03 memory smoke rehearsal that this replaces (plan k03-run section 5, fixture rule): the two S6 tests of the fake smoke
    # are replaced by the first two tests below, the unsupported-command test by its scenario form, and the real-module test by the
    # emulated-forms test; the failed-collect test has no counterpart, because the scenario path has no collect step and no evidence file (the
    # verdict of the verify Job counts a configuration, as for K02). The W7 test of plan k03-run 3C.7 moved into test_h1_no_smoke_path_remains.

    def k03_runner(self, verdict_c1=COUNTED, subject_c1='exit0'):
        """A runner for K03 with stand-in hosts that end by themselves, a scripted verdict per configuration, and a record of each rendered runtime."""
        os.environ['PARCHWELL_SCENARIO'] = 'K03'
        members = {'C0': {'subject': 'exit0', 'witness': 'exit0'}, 'C1': {'subject': subject_c1, 'witness': 'exit0'}}
        runner = self.script(c1=verdict_c1, members=members)
        rendered = []

        class Recording(runner.emulator_class):
            def helm_template(self, values, seconds):
                rendered.append(json.loads(Path(values).read_text())['runtime'])
                return super().helm_template(values, seconds)

        runner.emulator_class = Recording
        runner.rendered = rendered
        return runner

    def test_h1_k03_rehearses_c0_and_c1_through_the_repeat_code_and_the_verifier(self):
        runner = self.k03_runner()
        code, report, stderr = self.rehearse(runner)
        self.assertEqual((0, 'pass', 'K03', None), (code, report['result'], report['scenario'], report['failure']), stderr)
        self.assertEqual([('C0', 'counted'), ('C1', 'counted')], [(item['configuration'], item['outcome']) for item in report['configurations']])
        self.assertEqual([('complete_valid', 'complete_valid')] * 2, [(item['root_status'], item['consumer_status']) for item in report['configurations']])
        self.assertEqual([], [argv for emulator in runner.emulators for argv in emulator.unsupported])
        starts = [json.loads(line) for line in (self.root / 'stub.log').read_text().splitlines()]
        self.assertEqual(2 + 2, sum(1 for item in starts if item['args'] == ['--consumer-processing']))  # a subject and a witness per configuration
        self.assertEqual('K03', os.environ['PARCHWELL_SCENARIO'])
        # Plan k03-run 3C.3: only the C1 subject renders with the subject memory limit, 192 MiB; the C0 subject and both witnesses keep the chart's.
        limits = {(item['phase'], item['mode']): item.get('consumer_memory_limit_mib') for item in runner.rendered
                  if item['mode'] in ('consumer-subject', 'consumer-witness')}
        self.assertEqual({('C0', 'consumer-subject'): None, ('C0', 'consumer-witness'): None, ('C1', 'consumer-subject'): 192,
                          ('C1', 'consumer-witness'): None}, limits)
        # Plan k03-run 3E.2: the emulator writes no pods.json, so both OOM values of each verify Job are "false".
        endings = [(item['phase'], item['consumer_subject_oom_killed'], item['consumer_witness_oom_killed']) for item in runner.rendered
                   if item['mode'] == 'verify']
        self.assertEqual([('C0', 'false', 'false'), ('C1', 'false', 'false')], endings)

    def test_h1_k03_with_an_invalid_verdict_is_not_counted(self):
        invalid = {'code': 1, 'root': 'complete_valid', 'consumer': 'invalid', 'reasons': ['consumer_stop_invalid']}
        code, report, _ = self.rehearse(self.k03_runner(verdict_c1=invalid, subject_c1='fail'))
        self.assertEqual((1, 'fail'), (code, report['result']))
        self.assertEqual(['counted', 'not_counted'], [item['outcome'] for item in report['configurations']])
        self.assertEqual(['consumer_stop_invalid'], report['configurations'][1]['reasons'])

    def test_k03_commands_are_all_emulated_forms(self):
        """No command of one C0 repeat and one C1 repeat returns the unsupported exit code, and none is recorded as unsupported (the purpose of the removed real-module test)."""
        runner = self.k03_runner()
        codes = []

        class Recording(runner.emulator_class):
            def dispatch(self, argv, seconds):
                result = super().dispatch(argv, seconds)
                codes.append((argv, result[0]))
                return result

        runner.emulator_class = Recording
        code, report, _ = self.rehearse(runner)
        self.assertEqual((0, None), (code, report['failure']), report)
        self.assertTrue(codes)
        self.assertEqual([], [argv for argv, exit_code in codes if exit_code == rehearsal.UNSUPPORTED_EXIT])
        self.assertEqual([], [argv for emulator in runner.emulators for argv in emulator.unsupported])

    def test_k03_names_an_unsupported_command_and_the_repeat_is_not_run_to_the_verdict(self):
        runner = self.k03_runner()

        class IssuesUnsupported(runner.emulator_class):
            first = True

            def run(self, args, seconds, output=None, maximum=4 * 1024 * 1024):
                if IssuesUnsupported.first:
                    IssuesUnsupported.first = False
                    super().run(['frobnicate'], 1)  # the next command after an unsupported one raises Aborted and unwinds the repeat
                return super().run(args, seconds, output, maximum)

        runner.emulator_class = IssuesUnsupported
        code, report, stderr = self.rehearse(runner)
        self.assertEqual((1, 'fail', 'rehearsal_command_unsupported'), (code, report['result'], report['failure']))
        self.assertEqual('not_run', report['configurations'][0]['outcome'])
        self.assertIn('rehearsal_command_unsupported: frobnicate', stderr)

    def test_k03_phases_and_the_scenario_lists(self):
        runner = rehearsal.Rehearsal(phase.Phase, phase.SCENARIOS, REPO)
        self.assertEqual({'C0': 'C0', 'C1': 'C1'}, phase.SCENARIOS['K03'])
        self.assertEqual(['C0', 'C1'], runner.phases('K03'))
        self.assertIn('K03', rehearsal.SUPPORTED)
        self.assertFalse(hasattr(rehearsal, 'SMOKE_SCENARIOS'))
        self.assertEqual(('K02', 'K03', 'K04'), rehearsal.CGROUP_SCENARIOS)

    def test_h1_the_k03_c1_subject_limit_gives_its_memory_max(self):
        """Plan k03-run 3E.2: the C1 subject's rendered limit, 192Mi, gives memory.max 201326592 in its cgroup files."""
        with tempfile.TemporaryDirectory() as directory:
            environment = self.started_environment(directory, 'K03', {'limits': {'cpu': '1500m', 'memory': '192Mi'}, 'requests': {'cpu': '500m'}})
            self.assertEqual('201326592\n', (Path(environment[rehearsal.CGROUP_VARIABLE]) / 'memory.max').read_text())

    def test_s6_the_k03_member_host_gets_the_cgroup_files_with_the_static_memory_files(self):
        with tempfile.TemporaryDirectory() as directory:
            environment = self.started_environment(directory, 'K03', {'limits': {'cpu': '1500m', 'memory': '256Mi'}, 'requests': {'cpu': '500m'}})
            cgroup = Path(environment[rehearsal.CGROUP_VARIABLE])
            self.assertEqual(['cgroup.controllers', 'cpu.max', 'cpu.stat', 'memory.current', 'memory.events', 'memory.max', 'memory.peak'],
                             sorted(path.name for path in cgroup.iterdir()))
            self.assertEqual('268435456\n', (cgroup / 'memory.max').read_text())
            self.assertEqual('0\n', (cgroup / 'memory.current').read_text())
            self.assertEqual('0\n', (cgroup / 'memory.peak').read_text())
            self.assertEqual('low 0\nhigh 0\nmax 0\noom 0\noom_kill 0\noom_group_kill 0\n', (cgroup / 'memory.events').read_text())

    def test_s6_the_k02_member_host_keeps_exactly_its_four_cgroup_files(self):
        with tempfile.TemporaryDirectory() as directory:
            environment = self.started_environment(directory, 'K02', {'limits': {'cpu': '200m', 'memory': '4Gi'}, 'requests': {'cpu': '100m'}})
            cgroup = Path(environment[rehearsal.CGROUP_VARIABLE])
            self.assertEqual(['cgroup.controllers', 'cpu.max', 'cpu.stat', 'memory.max'], sorted(path.name for path in cgroup.iterdir()))

    def test_s6_a_k03_container_that_is_not_a_member_gets_no_cgroup_variable(self):
        with tempfile.TemporaryDirectory() as directory:
            environment = self.started_environment(directory, 'K03', {'limits': {'cpu': '500m', 'memory': '512Mi'}}, args=('--consumer-storage-check',))
            self.assertNotIn(rehearsal.CGROUP_VARIABLE, environment)

    # -- the cgroup files of a K02 member (plan k02-run 3E.2, test H3) -------------------------------------------------------

    def started_environment(self, directory, scenario, resources, args=('--consumer-processing',)):
        """Applies one Job of `scenario` with the given container resources and returns the environment its host process received."""
        dump = Path(directory) / 'environment.json'
        script = f'import json, os; open({str(dump)!r}, "w").write(json.dumps(dict(os.environ)))'
        emulator = self.emulator(directory, [sys.executable, '-c', script])
        path = Path(directory) / 'j-cgroup.yaml'
        path.write_text(job_text('j-cgroup', 60, 'enrichment-consumer', 'rehearsal.invalid/parchwell/enrichment@' + DIGEST, list(args), [],
                                 resources=resources))
        with patch.dict(os.environ, {'PARCHWELL_SCENARIO': scenario}):
            try:
                self.assertEqual(0, emulator.apply(path))
                emulator.processes['j-cgroup'].process.wait(timeout=30)
            finally:
                emulator.stop_all()
        return json.loads(dump.read_text())

    def test_h3_the_runner_writes_cgroup_files_from_the_rendered_limits(self):
        for limit, quota, subject in (('200m', '20000 100000', True), ('1500m', '150000 100000', False)):
            with self.subTest(limit=limit), tempfile.TemporaryDirectory() as directory:
                environment = self.started_environment(directory, 'K02', {'limits': {'cpu': limit, 'memory': '4Gi'}, 'requests': {'cpu': '100m'}})
                cgroup = Path(environment[rehearsal.CGROUP_VARIABLE])
                self.assertEqual(Path(directory) / 'private' / 'cgroup', cgroup.parent)
                self.assertEqual('', (cgroup / 'cgroup.controllers').read_text())
                self.assertEqual(quota + '\n', (cgroup / 'cpu.max').read_text())
                self.assertEqual('4294967296\n', (cgroup / 'memory.max').read_text())
                self.assertEqual('usage_usec 0\nnr_periods 0\nnr_throttled 0\nthrottled_usec 0\n', (cgroup / 'cpu.stat').read_text())

    def test_h3_no_directory_for_a_container_without_a_readable_limit(self):
        for resources in (None, {'requests': {'cpu': '100m'}}, {'limits': {'memory': '4Gi'}}, {'limits': {'cpu': 'x', 'memory': '4Gi'}},
                          {'limits': {'cpu': '200m', 'memory': 'x'}}):
            with self.subTest(resources=resources), tempfile.TemporaryDirectory() as directory:
                environment = self.started_environment(directory, 'K02', resources)
                self.assertNotIn(rehearsal.CGROUP_VARIABLE, environment)
                self.assertFalse((Path(directory) / 'private' / 'cgroup').exists())

    def test_h3_another_scenario_gets_no_cgroup_variable(self):
        with tempfile.TemporaryDirectory() as directory:
            environment = self.started_environment(directory, 'C14', {'limits': {'cpu': '200m', 'memory': '4Gi'}})
            self.assertNotIn(rehearsal.CGROUP_VARIABLE, environment)

    def test_h3_a_container_that_is_not_a_member_gets_no_cgroup_variable(self):
        with tempfile.TemporaryDirectory() as directory:
            environment = self.started_environment(directory, 'K02', {'limits': {'cpu': '500m', 'memory': '512Mi'}}, args=('--consumer-storage-check',))
            self.assertNotIn(rehearsal.CGROUP_VARIABLE, environment)

    def test_h3_the_variable_name_is_the_one_the_rehearsal_host_reads(self):
        host = (REPO / 'tests/Parchwell.Enrichment.Tests/Rehearsal/EnrichmentRehearsalHost.cs').read_text(encoding='utf-8')
        self.assertIn(f'CgroupVariable = "{rehearsal.CGROUP_VARIABLE}";', host)

    def test_h3_quantities(self):
        self.assertEqual([200, 1500, 2000, 500, None, None], [rehearsal.Emulator.cpu_millicores(v) for v in ('200m', '1500m', '2', '0.5', '0m', 'x')])
        self.assertEqual([4294967296, 536870912, 1048576, None], [rehearsal.Emulator.memory_bytes(v) for v in ('4Gi', '512Mi', '1048576', '4G')])

    def test_rehearse_fails_when_one_configuration_not_counted(self):
        runner = self.script(c1=UNCOUNTED)
        code, report, _ = self.rehearse(runner)
        self.assertEqual(1, code)
        self.assertEqual('fail', report['result'])
        self.assertEqual('counted', report['configurations'][0]['outcome'])
        second = report['configurations'][1]
        self.assertEqual({'configuration': 'C1', 'outcome': 'not_counted', 'verify_wait': 1, 'root_status': 'complete_valid',
                          'consumer_status': 'incomplete', 'reasons': ['consumer_commit_frontier_short']}, second)
        self.assertIsNone(report['failure'])

    def test_status_disagreement_is_named(self):
        runner = self.script(c0={'code': 0, 'root': 'complete_valid', 'consumer': 'incomplete', 'reasons': ['x']})
        code, report, _ = self.rehearse(runner)
        self.assertEqual(1, code)
        self.assertEqual('rehearsal_status_disagreement', report['failure'])
        self.assertEqual('not_counted', report['configurations'][0]['outcome'])
        self.assertEqual(['not_run'], [item['outcome'] for item in report['configurations'][1:]])

    # -- R2.3 ---------------------------------------------------------------------------------------------------------------

    def test_unsupported_argv(self):
        with tempfile.TemporaryDirectory() as directory:
            emulator = rehearsal.Emulator(REPO, directory, 'Release', '127.0.0.1:1', Path(directory) / 'ca.pem')
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(97, emulator.run(['kubectl', 'exec', 'x'], 5))
                self.assertEqual(97, emulator.run(['kubectl', 'get', 'pods', '-A'], 5))
            self.assertEqual([['kubectl', 'exec', 'x'], ['kubectl', 'get', 'pods', '-A']], emulator.unsupported)

        class IssuesUnsupported(ScriptedEmulator):
            first = True

            def run(self, args, seconds, output=None, maximum=4 * 1024 * 1024):
                if IssuesUnsupported.first:
                    IssuesUnsupported.first = False
                    super().run(['kubectl', 'exec', 'x'], 5)
                return super().run(args, seconds, output, maximum)

        runner = self.script()
        runner.emulator_class = IssuesUnsupported
        code, report, _ = self.rehearse(runner)
        self.assertEqual(1, code)
        self.assertEqual('rehearsal_command_unsupported', report['failure'])
        self.assertEqual('fail', report['result'])

    # -- R2.4 ---------------------------------------------------------------------------------------------------------------

    def test_configuration_cleanup_on_every_path(self):
        cases = {'success': (COUNTED, {'subject': 'exit0', 'witness': 'exit0'}),
                 'host crash': (UNCOUNTED, {'subject': 'fail', 'witness': 'exit0'})}
        for name, (verdict, members) in cases.items():
            with self.subTest(name):
                shutil_rmtree(self.output)
                runner = self.script(c0=verdict, c1=verdict, members={'C0': members, 'C1': members})
                self.rehearse(runner)
                self.assert_cleaned(runner, 2)

        shutil_rmtree(self.output)

        class IssuesUnsupported(ScriptedEmulator):
            def dispatch(self, args, seconds):
                return (97, b'') if args[:2] == ['kubectl', 'apply'] else super().dispatch(args, seconds)

        runner = self.script()
        runner.emulator_class = IssuesUnsupported
        self.rehearse(runner)
        self.assert_cleaned(runner, 1, hosts=False)

    def assert_cleaned(self, runner, configurations, hosts=True):
        self.assertEqual(configurations, len(runner.emulators))
        for emulator in runner.emulators:
            self.assertEqual({}, emulator.processes)
            self.assertEqual(hosts, bool(emulator.started))
            self.assertTrue(all(host.process.poll() is not None for host in emulator.started))
        removals = [call for call in runner.docker_calls if call[:2] == ['rm', '-f']]
        self.assertEqual(configurations, len(removals))

    def test_f8_the_blob_download_answers_an_inclusive_range(self):
        with tempfile.TemporaryDirectory() as directory:
            emulator = rehearsal.Emulator(REPO, directory, 'Release', '127.0.0.1:1', Path(directory) / 'ca.pem')
            container = emulator.store / 'consumer-record'
            container.mkdir(parents=True)
            (container / 'b.jsonl').write_bytes(b'0123456789')
            target = Path(directory) / 'out'

            def download(start, end, name='b.jsonl', extra=()):
                target.unlink(missing_ok=True)
                command = ['az', 'storage', 'blob', 'download', '--account-name', 'synthetic', '--container-name', 'consumer-record', '--name', name,
                           '--file', str(target), '--auth-mode', 'login', '--start-range', start, '--end-range', end, '--overwrite', 'false',
                           '--only-show-errors', '-o', 'none', *extra]
                with contextlib.redirect_stderr(io.StringIO()):
                    return emulator.run(command, 30)
            for start, end, expected in (('0', '9', b'0123456789'), ('2', '4', b'234')):
                self.assertEqual(0, download(start, end))
                self.assertEqual(expected, target.read_bytes())
            for start, end, name in (('0', '10', 'b.jsonl'), ('5', '4', 'b.jsonl'), ('-1', '3', 'b.jsonl'), ('a', '3', 'b.jsonl'), ('0', '3', 'missing')):
                self.assertEqual(1, download(start, end, name), (start, end, name))
                self.assertFalse(target.exists())
            self.assertEqual(97, download('0', '3', extra=('--if-match', 'x')))
            info = (container / 'b.jsonl').stat()
            command = ['az', 'storage', 'blob', 'download', '--account-name', 'synthetic', '--container-name', 'consumer-record', '--name', 'b.jsonl',
                       '--file', str(target), '--auth-mode', 'login', '--if-match', f'{info.st_mtime_ns:x}-{info.st_size:x}', '--overwrite', 'false',
                       '--only-show-errors', '-o', 'none']
            self.assertEqual(0, emulator.run(command, 30))
            self.assertEqual(b'0123456789', target.read_bytes())

    # -- R2.5, R2.6, the 5.6 remap ------------------------------------------------------------------------------------------

    def job_file(self, directory, name, deadline, env=(), args=('--consumer-processing',), grace=None):
        path = Path(directory) / f'{name}.yaml'
        path.write_text(job_text(name, deadline, 'enrichment-consumer', 'rehearsal.invalid/parchwell/enrichment@' + DIGEST, list(args), list(env), grace))
        return path

    def emulator(self, directory, command):
        return rehearsal.Emulator(REPO, directory, 'Release', '127.0.0.1:1', Path(directory) / 'ca.pem', lambda worker, assembly: command)

    def test_active_deadline_kills(self):
        with tempfile.TemporaryDirectory() as directory:
            emulator = self.emulator(directory, [sys.executable, '-c', 'import time; time.sleep(10)'])
            try:
                path = self.job_file(directory, 'j-deadline', 2)
                self.assertEqual(0, emulator.run(['kubectl', 'apply', '-f', str(path), '--request-timeout=30s'], 60))
                began = time.monotonic()
                self.assertEqual(1, emulator.run(['bash', rehearsal.LIFECYCLE, 'wait-job', 'j-deadline', '8'], 100))
                self.assertLess(time.monotonic() - began, 7)
                host = emulator.processes['j-deadline']
                self.assertEqual(-signal.SIGKILL, host.process.returncode)
            finally:
                emulator.stop_all()

    def test_wait_job_reports_running_after_its_seconds(self):
        with tempfile.TemporaryDirectory() as directory:
            emulator = self.emulator(directory, [sys.executable, '-c', 'import time; time.sleep(10)'])
            try:
                path = self.job_file(directory, 'j-run', 600)
                self.assertEqual(0, emulator.run(['kubectl', 'apply', '-f', str(path), '--request-timeout=30s'], 60))
                self.assertEqual(124, emulator.run(['bash', rehearsal.LIFECYCLE, 'wait-job', 'j-run', '1'], 100))
                self.assertEqual(1, emulator.run(['kubectl', 'apply', '-f', str(path), '--request-timeout=30s'], 60))  # still runs
            finally:
                emulator.stop_all()

    def test_c04_instance_end_confirmed(self):
        kill = [sys.executable, '-c', 'import os, signal; os.kill(os.getpid(), signal.SIGKILL)']
        with tempfile.TemporaryDirectory() as directory:
            emulator = self.emulator(directory, kill)
            consumer = importlib_consumer_repeat()
            try:
                job = 'rh0123456789ab-c0-r1-consumer-subject'
                path = self.job_file(directory, job, 600)
                pods = []
                for _ in range(3):  # three instances under one Job name
                    self.assertEqual(0, emulator.run(['kubectl', 'apply', '-f', str(path), '--request-timeout=30s'], 60))
                    self.assertEqual(1, emulator.run(['bash', rehearsal.LIFECYCLE, 'wait-job', job, '30'], 100))
                    listing = Path(directory) / 'pods.json'
                    command = ['kubectl', 'get', 'pods', '-n', 'parchwell', '-l', f'job-name={job}', '-o', 'json', '--request-timeout=30s']
                    self.assertEqual(0, emulator.run(command, 30, output=listing))
                    items = json.loads(listing.read_text())['items']
                    self.assertEqual(1, len(items))
                    self.assertEqual('Failed', items[0]['status']['phase'])
                    terminated = items[0]['status']['containerStatuses'][0]['state']['terminated']
                    self.assertEqual(137, terminated['exitCode'])
                    self.assertIn('finishedAt', terminated)
                    pods.append(items[0]['metadata']['name'])
                    self.assertTrue(consumer.terminated_state(items[0]) is not None)
                    self.assertEqual(0, emulator.run(['kubectl', 'delete', 'job', job, '-n', 'parchwell', '--ignore-not-found', '--cascade=foreground',
                                                     '--wait=true', '--timeout=90s', '--request-timeout=30s'], 120))
                    self.assertEqual(0, emulator.run(command, 30, output=listing))
                    self.assertEqual({'items': []}, json.loads(listing.read_text()))
                self.assertEqual(3, len(set(pods)))
                self.assertEqual(3, len(list((Path(directory) / 'logs').glob(f'{job}.*.stdout'))))
            finally:
                emulator.stop_all()

    def test_c04_c0_repeat_runs_three_subject_instances(self):
        os.environ['PARCHWELL_SCENARIO'] = 'C04'
        runner = self.script(members={'C0': {'subject': 'kill', 'witness': 'exit0'}, 'C1': {'subject': 'afterstart', 'witness': 'exit0'}})
        code, report, _ = self.rehearse(runner)
        self.assertEqual(0, code, report)
        self.assertEqual('C04', report['scenario'])
        subject_starts = [item for item in map(json.loads, (self.root / 'stub.log').read_text().splitlines()) if item['job'].endswith('r1-consumer-subject')]
        self.assertEqual(3 + 1, len(subject_starts))  # three instances in C0, one subject in C1

    # -- the C02 pod delete (plan c02-run 3E.2, tests R5-T1 to R5-T5) ----------------------------------------------------------

    def wait_for_file(self, path, seconds=20):
        end = time.monotonic() + seconds
        while not Path(path).exists():
            self.assertLess(time.monotonic(), end, f'{path} did not appear')
            REAL_SLEEP(0.02)

    def delete_pod_command(self, pod, *extra):
        return ['kubectl', 'delete', 'pod', pod, '-n', 'parchwell', '--wait=false', *extra, '--request-timeout=30s']

    def watch_command(self, pod):
        return ['kubectl', 'get', 'pod', pod, '-n', 'parchwell', '--watch', '--output-watch-events', '-o', 'json', '--request-timeout=0']

    def test_pod_delete_sends_sigterm_and_the_watch_records_the_end(self):
        """R5-T1: SIGTERM reaches the matching pid, the command returns 0, the Job stays, and the watch holds the deletion event and then the
        terminated event before `wait-job` returns."""
        program = 'import signal, sys, time, pathlib\nsignal.signal(signal.SIGTERM, lambda number, frame: sys.exit(0))\npathlib.Path(sys.argv[1]).write_text("up")\ntime.sleep(30)\n'
        with tempfile.TemporaryDirectory() as directory:
            ready = Path(directory) / 'ready'
            emulator = self.emulator(directory, [sys.executable, '-c', program, str(ready)])
            try:
                path = self.job_file(directory, 'j-stop', 600, grace=30)
                self.assertEqual(0, emulator.run(['kubectl', 'apply', '-f', str(path), '--request-timeout=30s'], 60))
                self.wait_for_file(ready)
                host = emulator.processes['j-stop']
                watch = emulator.start_watch(self.watch_command(host.pod))
                self.assertTrue(watch.started)
                self.assertFalse(watch.malformed)
                self.assertEqual(0, emulator.run(self.delete_pod_command(host.pod), 60))
                self.assertEqual(0, emulator.run(['bash', rehearsal.LIFECYCLE, 'wait-job', 'j-stop', '30'], 100))
                self.assertIn('j-stop', emulator.processes)  # the Job is kept, as the pod of a Job is
                self.assertEqual(0, host.process.returncode)  # the process handled SIGTERM and exited 0
                self.assertEqual(['MODIFIED', 'MODIFIED'], [event['type'] for event in watch.events])
                deleting, ended = (event['object'] for event in watch.events)
                self.assertEqual(host.uid, deleting['metadata']['uid'])
                self.assertEqual(30, deleting['metadata']['deletionGracePeriodSeconds'])
                self.assertRegex(deleting['metadata']['deletionTimestamp'], r'^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$')
                self.assertNotIn('terminated', deleting['status']['containerStatuses'][0]['state'])
                terminated = ended['status']['containerStatuses'][0]['state']['terminated']
                self.assertEqual(0, terminated['exitCode'])
                self.assertEqual(rehearsal.stamp(host.finished_at), terminated['finishedAt'])
                self.assertLess(watch.events[0]['received_at'], watch.events[1]['received_at'])
            finally:
                emulator.stop_all()

    def test_pod_delete_of_an_unknown_pod_fails_and_other_forms_stay_unsupported(self):
        """R5-T2."""
        with tempfile.TemporaryDirectory() as directory:
            emulator = self.emulator(directory, [sys.executable, '-c', 'import time; time.sleep(30)'])
            try:
                self.assertEqual(1, emulator.run(self.delete_pod_command('no-such-pod'), 60))
                self.assertEqual([], emulator.unsupported)
                path = self.job_file(directory, 'j-other', 600, grace=30)
                self.assertEqual(0, emulator.run(['kubectl', 'apply', '-f', str(path), '--request-timeout=30s'], 60))
                pod = emulator.processes['j-other'].pod
                with contextlib.redirect_stderr(io.StringIO()):
                    self.assertEqual(97, emulator.run(self.delete_pod_command(pod, '--grace-period=0'), 60))
                self.assertEqual([self.delete_pod_command(pod, '--grace-period=0')], emulator.unsupported)
                self.assertTrue(emulator.processes['j-other'].running())  # the unsupported form signalled nothing
                emulator.kill(emulator.processes['j-other'])
                self.assertEqual(1, emulator.run(self.delete_pod_command(pod), 60))  # a pod whose process has ended is not a running host
            finally:
                emulator.stop_all()

    def test_pod_delete_without_a_rendered_grace_fails(self):
        with tempfile.TemporaryDirectory() as directory:
            emulator = self.emulator(directory, [sys.executable, '-c', 'import time; time.sleep(30)'])
            try:
                path = self.job_file(directory, 'j-nograce', 600)
                self.assertEqual(0, emulator.run(['kubectl', 'apply', '-f', str(path), '--request-timeout=30s'], 60))
                self.assertEqual(1, emulator.run(self.delete_pod_command(emulator.processes['j-nograce'].pod), 60))
                self.assertTrue(emulator.processes['j-nograce'].running())
            finally:
                emulator.stop_all()

    def test_pod_delete_kills_the_process_group_at_the_grace(self):
        """R5-T3: a process that ignores SIGTERM is killed when the recorded grace has passed, and the terminated event follows."""
        program = 'import signal, sys, time, pathlib\nsignal.signal(signal.SIGTERM, signal.SIG_IGN)\npathlib.Path(sys.argv[1]).write_text("up")\ntime.sleep(30)\n'
        with tempfile.TemporaryDirectory() as directory:
            ready = Path(directory) / 'ready'
            emulator = self.emulator(directory, [sys.executable, '-c', program, str(ready)])
            try:
                path = self.job_file(directory, 'j-grace', 600, grace=1)
                self.assertEqual(0, emulator.run(['kubectl', 'apply', '-f', str(path), '--request-timeout=30s'], 60))
                self.wait_for_file(ready)
                host = emulator.processes['j-grace']
                watch = emulator.start_watch(self.watch_command(host.pod))
                self.assertEqual(0, emulator.run(self.delete_pod_command(host.pod), 60))
                began = time.monotonic()
                self.assertEqual(1, emulator.run(['bash', rehearsal.LIFECYCLE, 'wait-job', 'j-grace', '20'], 100))
                self.assertGreaterEqual(time.monotonic() - began, 0.5)  # it did not end at SIGTERM
                self.assertLess(time.monotonic() - began, 10)
                self.assertEqual(-signal.SIGKILL, host.process.returncode)
                terminated = watch.events[-1]['object']['status']['containerStatuses'][0]['state']['terminated']
                self.assertEqual(137, terminated['exitCode'])
                self.assertEqual(['MODIFIED', 'MODIFIED'], [event['type'] for event in watch.events])
            finally:
                emulator.stop_all()

    def test_logs_hold_stdout_and_stderr_and_the_emulated_stream_copies_them(self):
        """R5-T4."""
        program = 'import sys\nsys.stdout.write("consumer_storage_check result=ok\\n")\nsys.stderr.write("x\\n")\n'
        failing = 'import sys\nsys.stderr.write("consumer_processing_failed reason=consumer_fatal_error scenario_id=C02\\n")\n'
        consumer = importlib_consumer_repeat()
        with tempfile.TemporaryDirectory() as directory:
            emulator = self.emulator(directory, [sys.executable, '-c', program])
            try:
                path = self.job_file(directory, 'j-log', 600, grace=30)
                self.assertEqual(0, emulator.run(['kubectl', 'apply', '-f', str(path), '--request-timeout=30s'], 60))
                self.assertEqual(0, emulator.run(['bash', rehearsal.LIFECYCLE, 'wait-job', 'j-log', '30'], 100))
                output = Path(directory) / 'log.txt'
                self.assertEqual(0, emulator.run(['kubectl', 'logs', 'job/j-log', '-n', 'parchwell', '--request-timeout=30s'], 30, output=output))
                self.assertEqual(b'consumer_storage_check result=ok\nx\n', output.read_bytes())
                self.assertEqual(('ok', ''), consumer.ConsumerRepeats.storage_result(None, 0, output))
                host = emulator.processes['j-log']
                streamed = Path(directory) / 'streamed.log'
                stream = emulator.start_log(['kubectl', 'logs', '-f', '-n', 'parchwell', host.pod, '-c', 'enrichment-consumer', '--limit-bytes=1',
                                             '--request-timeout=0'], streamed)
                self.assertTrue(stream.started)
                stream.stop()
                self.assertEqual(b'consumer_storage_check result=ok\nx\n', streamed.read_bytes())
            finally:
                emulator.stop_all()
        with tempfile.TemporaryDirectory() as directory:
            emulator = self.emulator(directory, [sys.executable, '-c', failing])
            try:
                path = self.job_file(directory, 'j-fail', 600, grace=30)
                self.assertEqual(0, emulator.run(['kubectl', 'apply', '-f', str(path), '--request-timeout=30s'], 60))
                self.assertEqual(0, emulator.run(['bash', rehearsal.LIFECYCLE, 'wait-job', 'j-fail', '30'], 100))  # the stand-in exits 0 after writing its line
                host = emulator.processes['j-fail']
                streamed = Path(directory) / 'failed.log'
                stream = emulator.start_log(['kubectl', 'logs', '-f', '-n', 'parchwell', host.pod, '-c', 'enrichment-consumer', '--limit-bytes=1',
                                             '--request-timeout=0'], streamed)
                stream.stop()
                self.assertEqual('consumer_fatal_error', consumer.ConsumerRepeats.failure_reason(streamed))
            finally:
                emulator.stop_all()

    def test_c02_repeat_deletes_the_subject_by_sigterm(self):
        """R5-1, R5-T1 and R5-T5 end to end: the repeat code's own stop thread deletes the stub subject, the emulated watch confirms its end, the
        stop evidence is written, and the verifier stub's verdict counts the configuration."""
        os.environ['PARCHWELL_SCENARIO'] = 'C02'
        members = {'subject': 'term', 'witness': 'exit0'}
        runner = self.script(members={'C0': members, 'C1': members})
        runner.phase_class = type('StoppingPhase', (FastPhase,), {'stop_after': 0.5})
        code, report, stderr = self.rehearse(runner)
        self.assertEqual(0, code, (report, stderr))
        self.assertEqual('C02', report['scenario'])
        self.assertEqual(['counted', 'counted'], [item['outcome'] for item in report['configurations']])
        for configuration in ('C0', 'C1'):
            document = json.loads(next((self.output / configuration / 'artifacts').glob('*-consumer-subject/pod-stop.json')).read_text())
            self.assertEqual('c18_pod_stop', document['dialect'])
            self.assertEqual(0, document['delete_exit_code'])
            self.assertEqual(30, document['deletion_grace_period_seconds'])
            self.assertTrue(document['watch_started'])
            self.assertEqual(2, document['watch_events'])
            self.assertFalse(document['watch_malformed'])
            self.assertEqual(0, document['terminated']['exit_code'])
            self.assertTrue(document['log_stream_started'])
            self.assertIsNone(document['failure_line_reason'])
            self.assertIsNotNone(document['terminated_received_at'])

    def test_c02_repeat_with_no_running_subject_leaves_the_end_unconfirmed(self):
        """R5-2: a delete form that names no running host returns 1, so the repeat records the stop as unconfirmed and the configuration is not counted."""
        os.environ['PARCHWELL_SCENARIO'] = 'C02'
        members = {'subject': 'afterstart', 'witness': 'exit0'}  # the subject has ended before the stop thread deletes its pod
        runner = self.script(members={'C0': members, 'C1': members})
        runner.phase_class = type('LateStoppingPhase', (FastPhase,), {'stop_after': 2.0})
        code, report, stderr = self.rehearse(runner)
        self.assertEqual(1, code, (report, stderr))
        for configuration in ('C0', 'C1'):
            document = json.loads(next((self.output / configuration / 'artifacts').glob('*-consumer-subject/pod-stop.json')).read_text())
            self.assertEqual(1, document['delete_exit_code'])
            self.assertIsNone(document['deletion_grace_period_seconds'])
        self.assertEqual(['not_counted', 'not_counted'], [item['outcome'] for item in report['configurations']])

    # -- the C07 overlap (plan c07-run 3E.2, tests R5-T1 to R5-T3) ----------------------------------------------------------

    def pods_command(self, job):
        return ['kubectl', 'get', 'pods', '-n', 'parchwell', '-l', f'job-name={job}', '-o', 'json', '--request-timeout=30s']

    def read_pod(self, emulator, job, directory):
        output = Path(directory) / f'{job}-pods.json'
        self.assertEqual(0, emulator.run(self.pods_command(job), 30, output=output))
        items = json.loads(output.read_text())['items']
        self.assertEqual(1, len(items))
        return items[0]

    def test_pod_read_reports_uid_container_state_and_deletion_of_two_hosts(self):
        """R5-T1: two hosts of different Job names. The first's pod read returns Running, its uid, a running container and no deletion time; after
        the delete form names its pod the read returns a deletion time with the process still running, and after the process ends a terminated
        state. The second host's read is unaffected, and the overlap read of the repeat code accepts the first only before the delete."""
        program = 'import signal, sys, time, pathlib\nsignal.signal(signal.SIGTERM, lambda number, frame: time.sleep(5))\npathlib.Path(sys.argv[1]).write_text("up")\ntime.sleep(30)\n'
        consumer = importlib_consumer_repeat()
        with tempfile.TemporaryDirectory() as directory:
            ready = Path(directory) / 'ready'
            emulator = self.emulator(directory, [sys.executable, '-c', program, str(ready)])
            try:
                for name in ('j-first', 'j-overlap'):
                    self.assertEqual(0, emulator.run(['kubectl', 'apply', '-f', str(self.job_file(directory, name, 600, grace=30)), '--request-timeout=30s'], 60))
                self.wait_for_file(ready)
                first, second = emulator.processes['j-first'], emulator.processes['j-overlap']
                self.assertNotEqual(first.pod, second.pod)
                pod = self.read_pod(emulator, 'j-first', directory)
                self.assertEqual((first.pod, first.uid, 'Running'), (pod['metadata']['name'], pod['metadata']['uid'], pod['status']['phase']))
                self.assertNotIn('deletionTimestamp', pod['metadata'])
                self.assertEqual([{'name': 'enrichment-consumer', 'state': {'running': pod['status']['containerStatuses'][0]['state']['running']}}],
                                 pod['status']['containerStatuses'])
                self.assertTrue(consumer.ConsumerRepeats.first_instance_running([pod], first.uid))
                self.assertEqual(0, emulator.run(self.delete_pod_command(first.pod), 60))
                deleting = self.read_pod(emulator, 'j-first', directory)
                self.assertRegex(deleting['metadata']['deletionTimestamp'], r'^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$')
                self.assertEqual(30, deleting['metadata']['deletionGracePeriodSeconds'])
                self.assertIn('running', deleting['status']['containerStatuses'][0]['state'])  # the stand-in ignores SIGTERM for 5 s
                self.assertFalse(consumer.ConsumerRepeats.first_instance_running([deleting], first.uid))
                other = self.read_pod(emulator, 'j-overlap', directory)
                self.assertNotIn('deletionTimestamp', other['metadata'])
                self.assertEqual(second.uid, other['metadata']['uid'])
                emulator.kill(first)
                ended = self.read_pod(emulator, 'j-first', directory)
                self.assertIn('terminated', ended['status']['containerStatuses'][0]['state'])
                self.assertNotIn('running', ended['status']['containerStatuses'][0]['state'])
                self.assertFalse(consumer.ConsumerRepeats.first_instance_running([ended], first.uid))
            finally:
                emulator.stop_all()

    def test_a_watch_records_only_its_own_pod_and_a_stream_copies_only_its_own_host(self):
        """R5-T2: with a watch on the first pod, the second host's end adds no event and the first host's adds its terminated event. A log stream
        copies the output of the host whose pod it names."""
        with tempfile.TemporaryDirectory() as directory:
            emulator = self.emulator(directory, [sys.executable, '-c', 'import os, sys, time; print(os.environ["PARCHWELL_JOB_NAME"], flush=True); time.sleep(30)'])
            try:
                for name in ('j-first', 'j-overlap'):
                    path = self.job_file(directory, name, 600, env=[('PARCHWELL_JOB_NAME', name)], grace=30)
                    self.assertEqual(0, emulator.run(['kubectl', 'apply', '-f', str(path), '--request-timeout=30s'], 60))
                first, second = emulator.processes['j-first'], emulator.processes['j-overlap']
                for host in (first, second):  # each stand-in has printed its Job name before it is ended
                    end = time.monotonic() + 20
                    while not host.stdout.read_bytes():
                        self.assertLess(time.monotonic(), end, 'a host printed nothing')
                        REAL_SLEEP(0.02)
                watch = emulator.start_watch(self.watch_command(first.pod))
                self.assertTrue(watch.started)
                emulator.kill(second)
                self.assertEqual([], watch.events)
                emulator.kill(first)
                self.assertEqual(['MODIFIED'], [event['type'] for event in watch.events])
                self.assertEqual(first.uid, watch.events[0]['object']['metadata']['uid'])
                self.assertIn('terminated', watch.events[0]['object']['status']['containerStatuses'][0]['state'])
                streamed = Path(directory) / 'second.log'
                stream = emulator.start_log(['kubectl', 'logs', '-f', '-n', 'parchwell', second.pod, '-c', 'enrichment-consumer', '--limit-bytes=1',
                                             '--request-timeout=0'], streamed)
                stream.stop()
                self.assertEqual(b'j-overlap\n', streamed.read_bytes())
            finally:
                emulator.stop_all()

    def test_c07_repeat_starts_the_overlap_host_and_deletes_the_first_by_sigterm(self):
        """R5-1 end to end, with the stand-in hosts: the repeat code's own overlap thread reads the first instance's pod, applies the overlap Job as
        a second host while the first runs, the stop thread then deletes the first by SIGTERM, the evidence of both is written, and the verifier
        stand-in's verdict counts the configuration."""
        os.environ['PARCHWELL_SCENARIO'] = 'C07'
        members = {'subject': 'term', 'witness': 'exit0', 'overlap': 'exit0'}
        runner = self.script(members={'C0': members, 'C1': members})
        runner.phase_class = type('OverlappingPhase', (FastPhase,), {'overlap_after': 0.5, 'stop_after': 2.5})
        code, report, stderr = self.rehearse(runner)
        self.assertEqual(0, code, (report, stderr))
        self.assertEqual('C07', report['scenario'])
        self.assertEqual(['counted', 'counted'], [item['outcome'] for item in report['configurations']])
        for configuration in ('C0', 'C1'):
            artifacts = self.output / configuration / 'artifacts'
            overlap = json.loads(next(artifacts.glob('*-consumer-subject/overlap-start.json')).read_text())
            self.assertEqual('c07_overlap_start', overlap['dialect'])
            self.assertTrue(overlap['first_running'])
            self.assertEqual(0, overlap['apply_exit_code'])
            self.assertTrue(overlap['confirmed'])
            stop = json.loads(next(artifacts.glob('*-consumer-subject/pod-stop.json')).read_text())
            self.assertEqual(0, stop['delete_exit_code'])
            self.assertEqual(2, stop['watch_events'])  # the deletion and the end of the first pod only; the overlap host's end is not recorded
            self.assertEqual((stop['pod'], stop['pod_uid']), (overlap['first_pod'], overlap['first_pod_uid']))
            self.assertLess(overlap['apply_started_at'], stop['issued_at'])  # the overlap Job was applied while the first instance still ran
            logs = self.output / configuration / 'logs'
            self.assertEqual(1, len(list(logs.glob('*-consumer-overlap.*.stdout'))))
        starts = [json.loads(line) for line in (self.root / 'stub.log').read_text().splitlines()]
        self.assertEqual(2, sum(1 for item in starts if 'consumer-overlap' in (item['job'] or '')))  # one overlap host per configuration

    def test_environment_paths_remapped(self):
        env = [('A', '/app'), ('B', '/work/loadgen'), ('C', '/application'), ('D', 'x'), ('E', {'fieldRef': {'fieldPath': 'spec.nodeName'}})]
        probe = 'import json, os; print(json.dumps({key: os.environ[key] for key in "ABCDE"}))'
        with tempfile.TemporaryDirectory() as directory:
            emulator = self.emulator(Path(directory) / 'C0', [sys.executable, '-c', probe])
            try:
                path = self.job_file(directory, 'j', 600, env)
                self.assertEqual(0, emulator.run(['kubectl', 'apply', '-f', str(path), '--request-timeout=30s'], 60))
                self.assertEqual(0, emulator.run(['bash', rehearsal.LIFECYCLE, 'wait-job', 'j', '30'], 100))
                output = Path(directory) / 'log.txt'
                self.assertEqual(0, emulator.run(['kubectl', 'logs', 'job/j', '-n', 'parchwell', '--request-timeout=30s'], 30, output=output))
                values = json.loads(output.read_text())
                self.assertEqual(str(REPO / 'tests/Parchwell.Enrichment.Tests/bin/Release/net10.0'), values['A'])
                self.assertEqual(str(Path(directory) / 'C0' / 'work' / 'j' / 'loadgen'), values['B'])
                self.assertTrue(Path(values['B']).is_dir())
                self.assertEqual(['/application', 'x', 'rehearsal-node'], [values['C'], values['D'], values['E']])
            finally:
                emulator.stop_all()

    def test_c04_c1_pauses_run_through_the_emulated_exec(self):
        """C04 phase C1 stops and resumes the subject twice with `kubectl exec` (decision 7444769639). The repeat code's own pause thread runs here
        with shortened delays; the stub subject exits only after it has been resumed twice."""
        os.environ['PARCHWELL_SCENARIO'] = 'C04'
        runner = self.script(members={'C0': {'subject': 'exit0', 'witness': 'exit0'}, 'C1': {'subject': 'paused', 'witness': 'exit0'}})
        runner.phase_class = type('PausingPhase', (FastPhase,), {'pauses': (1, 2)})
        code, report, stderr = self.rehearse(runner)
        self.assertEqual(0, code, (report, stderr))
        self.assertEqual(['counted', 'counted'], [item['outcome'] for item in report['configurations']])
        directory = self.output / 'C1' / 'artifacts'
        document = json.loads(next(directory.glob('*-consumer-subject/pause.json')).read_text())
        self.assertEqual('complete', document['outcome'])
        self.assertEqual([1, 2], [item['index'] for item in document['pauses']])
        for item in document['pauses']:
            self.assertEqual(0, item['stop_exit_code'])
            self.assertTrue(0.5 <= item['stop_length_seconds'] <= 5.0, item)

    def test_exec_emulation_stops_and_resumes_the_host(self):
        module = rehearsal.repeat_module()
        with tempfile.TemporaryDirectory() as directory:
            emulator = self.emulator(directory, [sys.executable, '-c', 'import time; time.sleep(30)'])
            try:
                path = self.job_file(directory, 'j-exec', 600)
                self.assertEqual(0, emulator.run(['kubectl', 'apply', '-f', str(path), '--request-timeout=30s'], 60))
                host = emulator.processes['j-exec']

                def exec_command(script, *rest, pod=None):
                    output = Path(directory) / 'exec.txt'
                    code = emulator.run(['kubectl', 'exec', '-n', 'parchwell', pod or host.pod, '-c', 'enrichment-consumer', '--request-timeout=30s', '--',
                                         'bash', '-c', script, *rest], 60, output=output, maximum=4096)
                    return code, output.read_text()

                def state():
                    return Path(f'/proc/{host.process.pid}/stat').read_text().rsplit(')', 1)[1].split()[0] if sys.platform == 'linux' else None

                code, text = exec_command(module.STOP_SCRIPT)
                self.assertEqual(0, code)
                lines = text.split()
                self.assertEqual(str(host.process.pid), lines[0])
                self.assertRegex(lines[1], r'^[0-9]{10}\.[0-9]{9}$')
                time.sleep(0.2)
                if sys.platform == 'linux':
                    self.assertEqual('T', state())
                code, text = exec_command(module.CONT_SCRIPT, '_', lines[0])
                self.assertEqual(0, code)
                self.assertRegex(text, r'^[0-9]{10}\.[0-9]{9}\n$')
                time.sleep(0.2)
                if sys.platform == 'linux':
                    self.assertEqual('S', state())
                self.assertEqual(3, exec_command(module.CONT_SCRIPT, '_', str(host.process.pid + 1))[0])  # no process matches
                self.assertEqual(3, exec_command(module.STOP_SCRIPT, pod='no-such-pod')[0])
                self.assertEqual(0, exec_command(module.CONT_ANY_SCRIPT)[0])
                with contextlib.redirect_stderr(io.StringIO()):  # any other exec stays unsupported
                    self.assertEqual(97, exec_command('echo hi')[0])
                    self.assertEqual(97, emulator.run(['kubectl', 'exec', '-n', 'parchwell', host.pod, '--', 'ls'], 5))
            finally:
                emulator.stop_all()

    def test_closed_emulator_runs_nothing(self):
        with tempfile.TemporaryDirectory() as directory:
            emulator = self.emulator(directory, [sys.executable, '-c', 'pass'])
            emulator.stop_all()
            path = self.job_file(directory, 'j-closed', 600)
            with self.assertRaises(rehearsal.Aborted):
                emulator.run(['kubectl', 'apply', '-f', str(path), '--request-timeout=30s'], 60)

    def test_certificate_host_that_writes_no_files_fails(self):
        runner = self.script()
        runner.run_certificate_host = lambda directory, build: 0
        code, report, stderr = self.rehearse(runner)
        self.assertEqual(2, code)
        self.assertEqual('rehearsal_certificate_failed', report['failure'])

    def test_missing_result_has_null_reasons(self):
        runner = self.script()
        runner.broker_logs = 'starting\n'
        with patch.object(rehearsal, 'BROKER_READY_SECONDS', 0.3), patch.object(rehearsal.time, 'sleep', lambda seconds: REAL_SLEEP(0.05)):
            code, report, _ = self.rehearse(runner)
        self.assertEqual([None, None], [item['reasons'] for item in report['configurations']])

    # -- R2.7 ---------------------------------------------------------------------------------------------------------------

    def test_failure_names(self):
        def check(name, code, setup=None, report=True):
            shutil_rmtree(self.output)
            runner = self.script()
            if setup:
                setup(runner)
            result, document, stderr = self.rehearse(runner)
            self.assertEqual(code, result, name)
            self.assertIn(name, stderr)
            if report:
                self.assertEqual(name, document['failure'], name)
                self.assertEqual('fail', document['result'])

        check('rehearsal_docker_unavailable', 2, lambda r: r.docker_codes.update(version=1))
        check('rehearsal_host_assembly_missing', 2, lambda r: setattr(r, 'assembly_present', False))
        check('rehearsal_certificate_failed', 2, lambda r: setattr(r, 'certificate_code', 1))
        with patch.object(rehearsal, 'BROKER_READY_SECONDS', 0.3), patch.object(rehearsal.time, 'sleep', lambda seconds: REAL_SLEEP(0.05)):
            check('rehearsal_broker_not_ready', 1, lambda r: setattr(r, 'broker_logs', 'starting\n'))
            check('rehearsal_broker_not_ready', 1, lambda r: r.docker_codes.update(exec=1))
        os.environ['PARCHWELL_SCENARIO'] = 'A01'
        check('rehearsal_scenario_unsupported', 2)
        os.environ['PARCHWELL_SCENARIO'] = 'C01'
        shutil_rmtree(self.output)
        (self.output).mkdir()
        (self.output / 'stale').write_text('x')
        result, document, stderr = self.rehearse(self.script())
        self.assertEqual(2, result)
        self.assertIsNone(document)
        self.assertIn('rehearsal_root_not_empty', stderr)
        self.assertEqual(['stale'], [path.name for path in self.output.iterdir()])  # nothing is written into a root that is not empty

    def test_broker_not_ready_marks_later_configurations_not_run(self):
        runner = self.script()
        runner.broker_logs = 'starting\n'
        with patch.object(rehearsal, 'BROKER_READY_SECONDS', 0.3), patch.object(rehearsal.time, 'sleep', lambda seconds: REAL_SLEEP(0.05)):
            code, report, _ = self.rehearse(runner)
        self.assertEqual(1, code)
        self.assertEqual(['not_run', 'not_run'], [item['outcome'] for item in report['configurations']])
        self.assertEqual(['C0', 'C1'], [item['configuration'] for item in report['configurations']])

    # -- R2.10, 5.7 ---------------------------------------------------------------------------------------------------------

    def test_broker_start_uses_docker_cp(self):
        runner = self.script()
        directory = self.root / 'C0'
        (directory / 'broker').mkdir(parents=True)
        certificate = self.root / 'certificate'
        certificate.mkdir()
        (certificate / 'key.pem').write_text('-----BEGIN PRIVATE KEY-----\nAAAA\n-----END PRIVATE KEY-----\n')
        (certificate / 'ca.pem').write_text('-----BEGIN CERTIFICATE-----\nBBBB\n-----END CERTIFICATE-----\n')
        self.assertTrue(runner.start_broker(directory, 'parchwell-rehearsal-rh1', 'rh1', 40001, certificate))
        calls = runner.docker_calls
        self.assertEqual(['run', 'cp', 'logs', 'exec'], [call[0] for call in calls])
        self.assertNotIn('-v', calls[0])
        self.assertFalse(any(word.startswith('--mount') or word == '--volume' or word.startswith('-v') for word in calls[0]))
        self.assertEqual(['cp', str(directory / 'broker' / 'broker.properties'), 'parchwell-rehearsal-rh1:/tmp/rehearsal-broker.properties'], calls[1])
        self.assertEqual(['-p', '127.0.0.1:40001:9093'], calls[0][4:6])
        self.assertEqual(rehearsal.KAFKA_IMAGE, calls[0][calls[0].index('--entrypoint') + 2])
        self.assertEqual(['exec', 'parchwell-rehearsal-rh1', 'kafka-topics', '--bootstrap-server', 'localhost:9095', '--create', '--topic', 'document-events',
                          '--partitions', '32', '--replication-factor', '1'], calls[3])
        self.assertEqual(0o644, (directory / 'broker' / 'broker.properties').stat().st_mode & 0o777)

    # -- K03-producer (plan k03-producer-run 3E, test U6) ------------------------------------------------------------------

    def producer_runner(self):
        os.environ['PARCHWELL_SCENARIO'] = 'K03-producer'
        os.environ['STUB_PUBLISHES'] = 'yes'
        os.environ['STUB_ENDING'] = ''
        runner = self.script()

        class ProducerEmulator(ScriptedEmulator):
            def __init__(self, *arguments, **options):
                super().__init__(*arguments, **options)
                self.inherited = (*self.inherited, 'STUB_PUBLISHES', 'STUB_ENDING', 'STUB_HEAP')

        runner.emulator_class = ProducerEmulator
        return runner

    def rehearse_producer(self, runner):
        with patch.object(rehearsal, 'KILL_AFTER_SECONDS', 0.3), patch.object(rehearsal, 'KILL_POLL_SECONDS', 0.05):
            return self.rehearse(runner)

    def docker_pauses(self, runner):
        return [call[0] for call in runner.docker_calls if call[0] in ('pause', 'unpause')]

    def producer_records(self, configuration):
        status = json.loads((self.output / configuration / 'artifacts' / 'phase-status.json').read_text())
        return status['modes']

    def test_u6_both_configurations_run_repeat_1_and_the_judge_against_stand_in_hosts(self):
        runner = self.producer_runner()
        code, report, stderr = self.rehearse_producer(runner)
        self.assertEqual((0, 'pass', 'K03-producer', None), (code, report['result'], report['scenario'], report['failure']), (stderr, report))
        self.assertEqual([('C0', 'counted'), ('C1', 'counted')], [(item['configuration'], item['outcome']) for item in report['configurations']])
        self.assertEqual([], [argv for emulator in runner.emulators for argv in emulator.unsupported])
        self.assertEqual(['pause', 'unpause'] * 2, self.docker_pauses(runner))
        for configuration, reason in (('C0', 'Completed'), ('C1', 'OOMKilled')):
            records = self.producer_records(configuration)
            self.assertEqual(['producer-subject'] * 5 + ['judge'], [record['mode'] for record in records])
            self.assertEqual(reason, records[0]['producer_subject']['producer_reason'])
            self.assertEqual(['run_not_started'] * 4, [record['reason'] for record in records[1:5]])
        topics = [call[call.index('--topic') + 1] for call in runner.docker_calls if '--create' in call]
        self.assertEqual(['document-events', 'k03-producer'] * 2, topics)

    def test_u6_the_broker_is_resumed_when_the_repeat_fails_and_neither_configuration_is_counted(self):
        runner = self.producer_runner()
        os.environ['STUB_PUBLISHES'] = 'no'  # every publisher fails, so the judge finds no journal
        code, report, _ = self.rehearse_producer(runner)
        self.assertEqual((1, 'fail'), (code, report['result']))
        self.assertEqual(['not_counted'] * 2, [item['outcome'] for item in report['configurations']])
        self.assertEqual(['journal_missing', 'ending_None'], report['configurations'][0]['reasons'])
        self.assertEqual(['pause', 'unpause'] * 2, self.docker_pauses(runner))

    def test_u6_a_c1_repeat_that_ends_queuefull_before_oom_is_not_counted(self):
        runner = self.producer_runner()
        os.environ['STUB_ENDING'] = 'queuefull_before_oom'
        code, report, _ = self.rehearse_producer(runner)
        self.assertEqual((1, 'fail'), (code, report['result']))
        self.assertEqual(['counted', 'not_counted'], [item['outcome'] for item in report['configurations']])
        self.assertEqual(['ending_queuefull_before_oom'], report['configurations'][1]['reasons'])

    # -- K03-heap-limit (plan k03-heap-limit-run 4.5, test U5) ------------------------------------------------------------

    def heap_rehearsal(self, **environment):
        runner = self.producer_runner()
        os.environ['PARCHWELL_SCENARIO'] = 'K03-heap-limit'
        os.environ.update(environment)
        code, report, stderr = self.rehearse_producer(runner)
        return runner, code, report, stderr

    def heap_outcomes(self, how):
        _, code, report, _ = self.heap_rehearsal(STUB_HEAP=how)
        self.assertEqual((1, 'fail'), (code, report['result']))
        return [(item['configuration'], item['outcome'], item['reasons']) for item in report['configurations']]

    def test_u5_the_heap_limit_rehearsal_is_counted_against_stand_in_hosts(self):
        runner, code, report, stderr = self.heap_rehearsal()
        self.assertEqual((0, 'pass', 'K03-heap-limit', None), (code, report['result'], report['scenario'], report['failure']),
                         (stderr, report))
        self.assertEqual([('C0', 'counted'), ('C1', 'counted')],
                         [(item['configuration'], item['outcome']) for item in report['configurations']])
        self.assertEqual([], [argv for emulator in runner.emulators for argv in emulator.unsupported])
        self.assertEqual(['pause', 'unpause'] * 2, self.docker_pauses(runner))
        for configuration, reason in (('C0', 'OOMKilled'), ('C1', 'Completed')):
            records = self.producer_records(configuration)
            self.assertEqual(['producer-subject'] * 5 + ['judge'], [record['mode'] for record in records])
            self.assertEqual(reason, records[0]['producer_subject']['producer_reason'])
            self.assertEqual(['run_not_started'] * 4, [record['reason'] for record in records[1:5]])

    def test_u5_a_killed_c1_is_not_counted(self):
        self.assertEqual([('C0', 'counted', None), ('C1', 'not_counted', ['ending_oom_killed'])], self.heap_outcomes('kills_lowered'))

    def test_u5_a_surviving_c0_is_not_counted(self):
        self.assertEqual([('C0', 'not_counted', ['ending_survived']), ('C1', 'counted', None)], self.heap_outcomes('survives_default'))

    def test_u5_a_wrong_queue_setting_is_not_counted(self):
        self.assertEqual([(name, 'not_counted', ['configuration_mismatch']) for name in ('C0', 'C1')],
                         self.heap_outcomes('wrong_queue'))

    def test_u5_a_queue_that_never_filled_is_not_counted(self):
        self.assertEqual([(name, 'not_counted', ['queue_never_full']) for name in ('C0', 'C1')], self.heap_outcomes('no_full_queue'))

    def test_s7_a_two_container_job_with_one_failing_host_is_a_failed_job(self):
        runner = self.producer_runner()
        directory = self.root / 'pair'
        (directory / 'artifacts').mkdir(parents=True)
        (directory / 'private').mkdir()
        emulator = ScriptedEmulator(REPO, directory, 'Release', '127.0.0.1:1', directory / 'ca.pem', runner.host_command)
        emulator.broker = lambda verb: 0
        self.addCleanup(emulator.stop_all)
        failing = self.root / 'exit.py'
        failing.write_text('import os, sys\nsys.exit(1 if os.environ["ProducerSubject__Role"] == "producer" else 0)\n')
        emulator.host_command = lambda worker, assembly: [sys.executable, str(failing)]
        rendered = directory / 'private' / 'rendered.yaml'
        runtime = {'run_id': 'rh1', 'repeat': 1, 'source_commit': 'a' * 40, 'producer_subject': {'memory_limit_mib': 4096}}
        rendered.write_text(producer_job_text('pair-job', runtime))
        with patch.object(emulator, 'assembly', lambda worker: directory / 'assembly.dll'):
            self.assertEqual(0, emulator.apply(rendered))
        self.assertEqual(1, emulator.wait_job('pair-job', 30))
        pod = json.loads(emulator.pods('pair-job'))['items'][0]
        self.assertEqual('Failed', pod['status']['phase'])
        self.assertEqual({'producer': 1, 'publisher': 0},
                         {item['name']: item['state']['terminated']['exitCode'] for item in pod['status']['containerStatuses']})

    def test_broker_properties(self):
        runner = self.script()
        certificate = self.root / 'certificate'
        certificate.mkdir()
        (certificate / 'key.pem').write_text('-----BEGIN PRIVATE KEY-----\nAAAA\n-----END PRIVATE KEY-----\n')
        (certificate / 'ca.pem').write_text('-----BEGIN CERTIFICATE-----\nBBBB\n-----END CERTIFICATE-----\n')
        fixture = (REPO / 'tests/Parchwell.Verifier.Tests/Component/OAuthKafkaFixture.cs').read_text()
        self.assertIn(f'KafkaImage = "{rehearsal.KAFKA_IMAGE}"', fixture)
        literal = fixture.split('Configuration(string advertised) => $$"""\n', 1)[1].split('""";', 1)[0]
        expected = {}
        for line in (text for text in literal.splitlines() if text.strip()):
            key, value = line.strip().split('=', 1)
            expected[key] = value
        expected['advertised.listeners'] = 'OAUTH://127.0.0.1:40001,BROKER://localhost:9095'
        expected['log.dirs'] = '/tmp/rehearsal-kafka-data'
        expected['auto.create.topics.enable'] = 'false'
        expected['group.min.session.timeout.ms'] = '6000'
        expected['group.max.session.timeout.ms'] = '300000'
        expected['listener.name.oauth.ssl.keystore.key'] = '-----BEGIN PRIVATE KEY-----\\nAAAA\\n-----END PRIVATE KEY-----\\n'
        expected['listener.name.oauth.ssl.keystore.certificate.chain'] = '-----BEGIN CERTIFICATE-----\\nBBBB\\n-----END CERTIFICATE-----\\n'
        actual = dict(line.split('=', 1) for line in runner.broker_properties(40001, certificate).splitlines())
        self.assertEqual(expected, actual)
        self.assertEqual(len(expected), len(runner.broker_properties(40001, certificate).splitlines()))  # no duplicate key

    # -- R2.9 ---------------------------------------------------------------------------------------------------------------

    def test_rehearsal_jobs_render_with_pinned_helm(self):
        """Renders every rehearsal Job with the real chart and the `helm` on PATH. Without helm every render fails, so the test fails (R2.9)."""
        modes = ('consumer-storage-check', 'consumer-subject', 'consumer-witness', 'consumer-zombie', 'consumer-overlap', 'start-line', 'loadgen', 'verify')
        roles = {'consumer-storage-check': 'enrichment', 'consumer-subject': 'enrichment', 'consumer-witness': 'enrichment', 'consumer-zombie': 'enrichment', 'consumer-overlap': 'enrichment',
                 'start-line': 'verifier', 'loadgen': 'loadgen', 'verify': 'verifier'}
        version = subprocess.run(['helm', 'version', '--short'], capture_output=True, text=True, check=False) if shutil_which('helm') else None
        self.assertIsNotNone(version, 'helm is not on PATH')
        self.assertRegex(version.stdout, r'^v4\.3\.1(\+|\s|$)')
        runner = rehearsal.Rehearsal(phase.Phase, phase.SCENARIOS, REPO)
        runner.report = {'source_commit': 'a' * 40}
        for scenario in rehearsal.SUPPORTED:
            if scenario in ('K03-producer', 'K03-heap-limit'):
                continue  # its Job is not a consumer mode: its own rehearsal renders it with this helm (plan k03-producer-run 3E)
            for configuration in runner.phases(scenario):
                with self.subTest(scenario=scenario, configuration=configuration), tempfile.TemporaryDirectory() as directory:
                    base = Path(directory)
                    for name in ('private', 'artifacts', 'store'):
                        (base / name).mkdir()
                    runner.write_inputs(scenario, configuration, base, 'rh0123456789ab')
                    with patch.dict(os.environ, {'PARCHWELL_SCENARIO': scenario, 'PARCHWELL_PRIVATE_DIRECTORY': str(base / 'private'),
                                                 'PARCHWELL_ARTIFACT_DIRECTORY': str(base / 'artifacts'), 'PARCHWELL_REPOSITORY': str(REPO)}):
                        instance = phase.Phase()
                        emulator = rehearsal.Emulator(REPO, base, 'Release', '127.0.0.1:1', base / 'ca.pem')
                        instance.run = emulator.run
                        for mode in modes:
                            if mode == 'consumer-overlap' and configuration not in OVERLAP_CONFIGURATIONS.get(scenario, ()):
                                continue  # only C07 and C14 phase C1 render an overlap Job
                            if mode == 'consumer-zombie' and (scenario, configuration) != ('C14', 'C0'):
                                continue  # only C14 phase C0 renders a zombie Job
                            if mode == 'verify' and scenario in STOP_SCENARIOS:
                                write_emulated_stop(instance, emulator)  # R5-T5: the verify Job's two runtime values come from the subject's pod-stop.json
                            if mode == 'verify' and configuration in OVERLAP_CONFIGURATIONS.get(scenario, ()):
                                write_emulated_overlap(instance)  # the C07 verify Job's two overlap values come from overlap-start.json (3C.2 O5)
                            if mode == 'verify' and scenario == 'K04':
                                write_emulated_dns_evidence(instance)  # the K04 verify Job's evidence comes from k04-dns/r1.json (plan k04-run 3B.5)
                            deadline = instance.render(mode, 1)
                            self.assertEqual(0, instance.render_code, mode)
                            self.assertIsNotNone(deadline, mode)
                            job = instance.mode_job(instance.read('phase.json'), mode, 1)
                            parsed = emulator.job_of(base / 'private' / f'rendered-{job}.yaml')
                            self.assertEqual(job, parsed['metadata']['name'])
                            image = parsed['spec']['template']['spec']['containers'][0]['image']
                            found = rehearsal.IMAGE_REFERENCE.match(image)
                            self.assertIsNotNone(found, image)
                            self.assertEqual(roles[mode], found.group(1))
                            self.assertIn(found.group(1), rehearsal.HOSTS)
                            if scenario == 'K04' and mode in ('consumer-subject', 'consumer-witness'):
                                written = emulator.write_cgroup(mode, parsed['spec']['template']['spec']['containers'][0])
                                self.assertEqual(('150000 100000\n', '4294967296\n'),
                                                 ((written / 'cpu.max').read_text(), (written / 'memory.max').read_text()))


STOP_SCENARIOS = ('C18', 'C06', 'C02', 'C07', 'C09')
OVERLAP_CONFIGURATIONS = {'C07': ('C0', 'C1'), 'C14': ('C1',)}  # the configurations that render an overlap Job and give the verify Job its overlap values


def write_emulated_overlap(instance):
    """Write the subject's overlap-start.json with the keys phase.consumer_overlap_start reads, as a confirmed overlap would leave it."""
    job = instance.mode_job(instance.read('phase.json'), 'consumer-subject', 1)
    directory = instance.artifacts / job
    directory.mkdir(parents=True, exist_ok=True)
    (directory / 'overlap-start.json').write_text(json.dumps({'confirmed': True, 'apply_started_at': '2026-12-09T00:01:00.0000000Z',
                                                              'scheduled_at': '2026-12-09T00:01:00.0000000Z'}) + '\n')


def write_emulated_stop(instance, emulator):
    """Write the subject's pod-stop.json the way the repeat code does, from the events the emulated watch holds for an ended pod."""
    repeats = instance.consumer_repeats()
    job = instance.mode_job(instance.read('phase.json'), 'consumer-subject', 1)
    host = rehearsal.HostProcess(job, 'enrichment', 'pod-stop-0', str(uuid.uuid4()), 'rehearsal-node', 'enrichment-consumer', 60, 30)
    host.finished_at = datetime.now(timezone.utc)
    watch = rehearsal.EmulatedWatch(emulator.lock)
    watch.add('MODIFIED', emulator.pod_object(host, 0))
    stop = {'job': job, 'pod': host.pod, 'pod_uid': host.uid, 'node': host.node, 'watch': watch, 'log': None, 'log_path': None,
            'start_line_returned_at': None, 'scheduled_at': None, 'issued_at': None, 'delete_exit_code': 0, 'written': False}
    repeats.stop_observe(stop)
    repeats.stop_write(stop)


def importlib_consumer_repeat():
    source = REPO / 'infra/scripts/phase/consumer_repeat.py'
    spec = importlib.util.spec_from_file_location('consumer_repeat_for_rehearsal', source)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def shutil_rmtree(path):
    import shutil
    shutil.rmtree(path, ignore_errors=True)


def shutil_which(name):
    import shutil
    return shutil.which(name)


class ImagePatternTests(unittest.TestCase):
    def test_image_references_match_the_chart_schema(self):
        schema = json.loads((REPO / 'charts/parchwell/values.schema.json').read_text())
        patterns = set(re.findall(r'"pattern":\s*"(\^\[\^/ \]\+/parchwell/[a-z]+@sha256:\[a-f0-9\]\{64\}\$)"', json.dumps(schema)))
        for worker, digit in rehearsal.IMAGE_DIGITS.items():
            reference = f'rehearsal.invalid/parchwell/{worker}@sha256:' + digit * 64
            self.assertTrue(any(re.fullmatch(pattern, reference) for pattern in patterns), reference)
            self.assertIsNotNone(rehearsal.IMAGE_REFERENCE.match(reference))


if __name__ == '__main__':
    unittest.main()
